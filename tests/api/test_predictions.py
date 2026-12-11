"""Price a fixture from published ratings."""

import asyncio
from datetime import UTC, date, datetime
from pathlib import Path

import httpx
import pandas as pd
import pytest
from fastapi import FastAPI
from sqlalchemy.orm import Session

from app.config import CompetitionSettings, get_settings
from app.data.models import ModelArtifact, Team, TeamRating
from app.data.repositories import (
    NewArtifact,
    NewMatch,
    NewRawDocument,
    NewTeamRating,
    add_artifact,
    add_competition,
    add_raw_document,
    add_season,
    add_team_ratings,
    current_artifact,
    finished_matches,
    get_competition,
    get_season,
    ratings_for_artifact,
    team_by_name,
    upsert_match,
)
from app.main import create_app
from app.predictions.base import fair_odds
from app.predictions.dixon_coles import DixonColesModel, publish_ratings

IMPORTED_AT = datetime(2026, 12, 11, 12, 0, tzinfo=UTC)
FITTED_AT = datetime(2026, 12, 11, 15, 0, tzinfo=UTC)
LATER = datetime(2026, 12, 11, 16, 0, tzinfo=UTC)
PRICE_KEYS = {
    "match",
    "home_metrics",
    "away_metrics",
    "prediction",
    "data_quality",
}
MATCH_KEYS = {
    "home_team_id",
    "home_team",
    "away_team_id",
    "away_team",
    "competition_id",
    "season_id",
}
METRIC_KEYS = {"attack", "defence", "matches_played"}
PREDICTION_KEYS = {
    "model",
    "expected_home_goals",
    "expected_away_goals",
    "probabilities",
    "fair_odds",
}
OUTCOME_KEYS = {"home_win", "draw", "away_win"}
QUALITY_KEYS = {
    "matches_fitted",
    "seasons_fitted",
    "home_matches_played",
    "away_matches_played",
    "min_matches_required",
    "model_version",
    "as_of",
}


@pytest.mark.postgres
def test_http_prd_fix_001_published_ratings(
    session: Session,
    stored_frame: pd.DataFrame,
    premier_league: CompetitionSettings,
    tmp_path: Path,
) -> None:
    """HTTP-PRD-FIX-001. A published fixture returns clubs, ratings, and fair odds."""
    clubs, artifact = _publish(session, stored_frame, premier_league, tmp_path)
    home = clubs["Arsenal"]
    away = clubs["Man City"]
    application = create_app()
    response = asyncio.run(
        _started_get(
            application,
            f"/api/v1/predictions/{home.team_id}/{away.team_id}",
            {"competition_id": "1", "season_id": "2024"},
        )
    )
    assert response.status_code == 200
    body = response.json()
    _assert_document(body)
    assert body["match"] == {
        "home_team_id": home.team_id,
        "home_team": "Arsenal",
        "away_team_id": away.team_id,
        "away_team": "Man City",
        "competition_id": 1,
        "season_id": 2024,
    }
    _assert_metrics(body, session, artifact, home.team_id, away.team_id)
    assert body["data_quality"]["matches_fitted"] == len(stored_frame)
    assert body["data_quality"]["seasons_fitted"] == [
        "2024-2025",
        "2025-2026",
        "2026-2027",
    ]
    assert body["data_quality"]["min_matches_required"] == 5
    assert body["data_quality"]["model_version"] == "dixon-coles-v1"
    assert body["data_quality"]["as_of"] is None
    assert premier_league.max_goals == 10
    model = DixonColesModel.load(Path(artifact.file_path))
    _assert_matches_model(body, model, premier_league.max_goals)

    for goal_grid in (2, 15):
        bounded = asyncio.run(
            _started_get(
                application,
                f"/api/v1/predictions/{home.team_id}/{away.team_id}",
                {
                    "competition_id": "1",
                    "season_id": "2024",
                    "max_goals": str(goal_grid),
                },
            )
        )
        assert bounded.status_code == 200
        bounded_body = bounded.json()
        _assert_document(bounded_body)
        _assert_matches_model(bounded_body, model, goal_grid)


@pytest.mark.postgres
@pytest.mark.parametrize(
    ("competition_id", "season_id", "home_name", "away_name"),
    [
        (2, 2024, "Arsenal", "Man City"),
        (1, 2025, "Arsenal", "Man City"),
        (1, 2024, None, "Man City"),
        (1, 2024, "Arsenal", None),
    ],
)
def test_http_prd_fix_002_unknown_competition_season_or_club(
    session: Session,
    stored_frame: pd.DataFrame,
    competition_id: int,
    season_id: int,
    home_name: str | None,
    away_name: str | None,
) -> None:
    """HTTP-PRD-FIX-002. An unknown competition, season, or club is not_found."""
    clubs = _store_frame(session, stored_frame)
    session.commit()
    home_id = 999_999 if home_name is None else clubs[home_name].team_id
    away_id = 999_998 if away_name is None else clubs[away_name].team_id
    response = asyncio.run(
        _started_get(
            create_app(),
            f"/api/v1/predictions/{home_id}/{away_id}",
            {"competition_id": str(competition_id), "season_id": str(season_id)},
        )
    )
    assert response.status_code == 404
    detail = _detail(response)
    assert detail["code"] == "not_found"
    assert detail["message"]


@pytest.mark.postgres
def test_http_prd_fix_003_same_club(
    session: Session,
) -> None:
    """HTTP-PRD-FIX-003. The same stored club on both sides is invalid_parameters."""
    club = _seed_club(session, "Arsenal")
    session.commit()
    response = asyncio.run(
        _started_get(
            create_app(),
            f"/api/v1/predictions/{club.team_id}/{club.team_id}",
            {"competition_id": "1", "season_id": "2024"},
        )
    )
    assert response.status_code == 400
    detail = _detail(response)
    assert detail["code"] == "invalid_parameters"
    assert detail["message"]


@pytest.mark.parametrize(
    ("path", "params"),
    [
        (
            "/api/v1/predictions/abc/2",
            {"competition_id": "1", "season_id": "2024"},
        ),
        (
            "/api/v1/predictions/1/abc",
            {"competition_id": "1", "season_id": "2024"},
        ),
        (
            "/api/v1/predictions/1/2",
            {"competition_id": "nope", "season_id": "2024"},
        ),
        (
            "/api/v1/predictions/1/2",
            {"competition_id": "1", "season_id": "nope"},
        ),
    ],
)
def test_http_prd_fix_004_identifier_not_an_integer(
    path: str, params: dict[str, str]
) -> None:
    """HTTP-PRD-FIX-004. A non-integer identifier is invalid_parameters."""
    response = asyncio.run(_started_get(create_app(), path, params))
    assert response.status_code == 400
    detail = _detail(response)
    assert detail["code"] == "invalid_parameters"
    assert detail["message"]


@pytest.mark.postgres
@pytest.mark.usefixtures("session")
@pytest.mark.parametrize(
    ("path", "params"),
    [
        (
            "/api/v1/predictions/0/2",
            {"competition_id": "1", "season_id": "2024"},
        ),
        (
            "/api/v1/predictions/-1/2",
            {"competition_id": "1", "season_id": "2024"},
        ),
        (
            "/api/v1/predictions/1/0",
            {"competition_id": "1", "season_id": "2024"},
        ),
        (
            "/api/v1/predictions/1/-2",
            {"competition_id": "1", "season_id": "2024"},
        ),
        (
            "/api/v1/predictions/1/2",
            {"competition_id": "0", "season_id": "2024"},
        ),
        (
            "/api/v1/predictions/1/2",
            {"competition_id": "-1", "season_id": "2024"},
        ),
        (
            "/api/v1/predictions/1/2",
            {"competition_id": "1", "season_id": "0"},
        ),
        (
            "/api/v1/predictions/1/2",
            {"competition_id": "1", "season_id": "-4"},
        ),
    ],
)
def test_http_prd_fix_004_identifier_not_positive(
    path: str, params: dict[str, str]
) -> None:
    """HTTP-PRD-FIX-004. An identifier that is not positive is invalid_parameters."""
    response = asyncio.run(_started_get(create_app(), path, params))
    assert response.status_code == 400
    detail = _detail(response)
    assert detail["code"] == "invalid_parameters"
    assert detail["message"]


@pytest.mark.parametrize("max_goals", ["nope", "1.5"])
def test_http_prd_fix_005_goal_grid_not_an_integer(max_goals: str) -> None:
    """HTTP-PRD-FIX-005. A non-integer goal grid is invalid_parameters."""
    response = asyncio.run(
        _started_get(
            create_app(),
            "/api/v1/predictions/1/2",
            {"competition_id": "1", "season_id": "2024", "max_goals": max_goals},
        )
    )
    assert response.status_code == 400
    detail = _detail(response)
    assert detail["code"] == "invalid_parameters"
    assert detail["message"]


@pytest.mark.postgres
@pytest.mark.usefixtures("session")
@pytest.mark.parametrize("max_goals", ["0", "16", "-1"])
def test_http_prd_fix_005_goal_grid_outside_1_to_15(max_goals: str) -> None:
    """HTTP-PRD-FIX-005. A goal grid outside 1 to 15 is invalid_parameters."""
    response = asyncio.run(
        _started_get(
            create_app(),
            "/api/v1/predictions/1/2",
            {"competition_id": "1", "season_id": "2024", "max_goals": max_goals},
        )
    )
    assert response.status_code == 400
    detail = _detail(response)
    assert detail["code"] == "invalid_parameters"
    assert detail["message"]


@pytest.mark.parametrize(
    "params",
    [
        {"season_id": "2024"},
        {"competition_id": "1"},
        {},
    ],
)
def test_http_prd_fix_006_missing_competition_or_season(
    params: dict[str, str],
) -> None:
    """HTTP-PRD-FIX-006. A missing competition or season is invalid_parameters."""
    response = asyncio.run(
        _started_get(create_app(), "/api/v1/predictions/1/2", params)
    )
    assert response.status_code == 400
    detail = _detail(response)
    assert detail["code"] == "invalid_parameters"
    assert detail["message"]


@pytest.mark.postgres
def test_http_prd_fix_007_insufficient_history(
    session: Session,
    premier_league: CompetitionSettings,
) -> None:
    """HTTP-PRD-FIX-007. A club below the minimum fitted matches is rejected."""
    home = _seed_club(session, "Arsenal")
    away = team_by_name(session, "Ipswich")
    artifact = _insert_artifact(
        session,
        premier_league,
        [
            NewTeamRating(home.team_id, 1.1, -0.4, 10),
            NewTeamRating(away.team_id, 0.2, 0.3, 4),
        ],
    )
    session.commit()
    assert artifact.model_artifact_id
    response = asyncio.run(
        _started_get(
            create_app(),
            f"/api/v1/predictions/{home.team_id}/{away.team_id}",
            {"competition_id": "1", "season_id": "2024"},
        )
    )
    assert response.status_code == 422
    detail = _detail(response)
    assert detail["code"] == "insufficient_history"
    assert detail["message"]


@pytest.mark.postgres
def test_http_prd_fix_008_no_published_ratings(
    session: Session,
    premier_league: CompetitionSettings,
) -> None:
    """HTTP-PRD-FIX-008. No current artifact returns model_unavailable.

    The process still starts and answers the request.
    """
    home = _seed_club(session, "Arsenal")
    away = team_by_name(session, "Chelsea")
    session.commit()
    assert (
        current_artifact(
            session,
            premier_league.competition_id,
            premier_league.model_version,
        )
        is None
    )
    response = asyncio.run(
        _started_get(
            create_app(),
            f"/api/v1/predictions/{home.team_id}/{away.team_id}",
            {"competition_id": "1", "season_id": "2024"},
        )
    )
    assert response.status_code == 503
    detail = _detail(response)
    assert detail["code"] == "model_unavailable"
    assert detail["message"]


@pytest.mark.postgres
def test_http_prd_fix_009_ratings_published_after_startup(
    monkeypatch: pytest.MonkeyPatch,
    session: Session,
    stored_frame: pd.DataFrame,
    premier_league: CompetitionSettings,
    tmp_path: Path,
) -> None:
    """HTTP-PRD-FIX-009. A newer artifact is served without restarting the process."""
    clubs, first = _publish(session, stored_frame, premier_league, tmp_path)
    home = clubs["Arsenal"]
    away = clubs["Man City"]
    loaded: list[str] = []
    real_load = DixonColesModel.load.__func__

    def spy(cls: type[DixonColesModel], path: Path) -> DixonColesModel:
        loaded.append(str(path))
        return real_load(cls, path)

    monkeypatch.setattr(
        "app.services.prediction_service.DixonColesModel.load",
        classmethod(spy),
    )
    application = create_app()
    path = f"/api/v1/predictions/{home.team_id}/{away.team_id}"
    params = {"competition_id": "1", "season_id": "2024"}
    first_response = asyncio.run(_started_get(application, path, params))
    second_response = asyncio.run(_started_get(application, path, params))
    assert first_response.status_code == 200
    assert second_response.status_code == 200
    assert len(loaded) == 1
    _assert_metrics(first_response.json(), session, first, home.team_id, away.team_id)
    _assert_metrics(second_response.json(), session, first, home.team_id, away.team_id)

    _change_one_score(session, premier_league)
    second = publish_ratings(
        session,
        premier_league,
        tmp_path,
        fitted_at=LATER,
    )
    third_response = asyncio.run(_started_get(application, path, params))
    assert third_response.status_code == 200
    assert second.model_artifact_id != first.model_artifact_id
    assert len(loaded) == 2
    assert loaded[0] != loaded[1]
    body = third_response.json()
    _assert_document(body)
    _assert_metrics(body, session, second, home.team_id, away.team_id)
    fresh = real_load(DixonColesModel, Path(second.file_path))
    _assert_matches_model(body, fresh, premier_league.max_goals)
    assert body["home_metrics"]["attack"] != pytest.approx(
        first_response.json()["home_metrics"]["attack"]
    )


@pytest.mark.postgres
def test_http_prd_aso_001_date_specific_price(
    monkeypatch: pytest.MonkeyPatch,
    session: Session,
    stored_frame: pd.DataFrame,
    premier_league: CompetitionSettings,
    tmp_path: Path,
) -> None:
    """HTTP-PRD-ASO-001. A past date uses earlier matches and does not publish."""
    as_of = date(2024, 9, 17)
    earlier = stored_frame.loc[stored_frame["match_date"] < as_of].reset_index(
        drop=True
    )
    assert len(earlier) < len(stored_frame)
    clubs = _store_frame(session, stored_frame)
    session.commit()
    home = clubs["Arsenal"]
    away = clubs["Man City"]
    _use_artifact_dir(monkeypatch, tmp_path)
    try:
        application = create_app()
        path = f"/api/v1/predictions/{home.team_id}/{away.team_id}"
        params = {
            "competition_id": "1",
            "season_id": "2024",
            "as_of": as_of.isoformat(),
        }
        first = asyncio.run(_started_get(application, path, params))
        assert first.status_code == 200
        body = first.json()
        _assert_as_of_price(body, earlier, premier_league, home, away, as_of)
        assert (
            current_artifact(
                session,
                premier_league.competition_id,
                premier_league.model_version,
            )
            is None
        )
        assert list(tmp_path.glob("*.pkl")) == []

        artifact = publish_ratings(
            session,
            premier_league,
            tmp_path,
            fitted_at=FITTED_AT,
        )
        artifact_id = artifact.model_artifact_id
        file_bytes = Path(artifact.file_path).read_bytes()
        ratings = _rating_rows(session, artifact_id)
        published = DixonColesModel.load(Path(artifact.file_path))
        published_price = published.predict_fixture(
            home.name,
            away.name,
            max_goals=premier_league.max_goals,
        )
        second = asyncio.run(_started_get(application, path, params))
        assert second.status_code == 200
        priced = second.json()
        _assert_as_of_price(priced, earlier, premier_league, home, away, as_of)
        assert priced["prediction"]["expected_home_goals"] != pytest.approx(
            published_price.expected_home_goals
        )
        session.expire_all()
        current = current_artifact(
            session,
            premier_league.competition_id,
            premier_league.model_version,
        )
        assert current is not None
        assert current.model_artifact_id == artifact_id
        assert Path(current.file_path).read_bytes() == file_bytes
        assert _rating_rows(session, artifact_id) == ratings
        assert list(tmp_path.glob("*.pkl")) == [Path(artifact.file_path)]
    finally:
        get_settings.cache_clear()


@pytest.mark.postgres
@pytest.mark.usefixtures("session")
@pytest.mark.parametrize(
    "as_of",
    [
        "yesterday",
        "2024-13-01",
        "2024/09/16",
        "20240916",
        "2024-9-16",
        "2024-02-31",
    ],
)
def test_http_prd_aso_002_bad_calendar_date(as_of: str) -> None:
    """HTTP-PRD-ASO-002. A value that is not YYYY-MM-DD is invalid_parameters."""
    response = asyncio.run(
        _started_get(
            create_app(),
            "/api/v1/predictions/1/2",
            {"competition_id": "1", "season_id": "2024", "as_of": as_of},
        )
    )
    assert response.status_code == 400
    detail = _detail(response)
    assert detail["code"] == "invalid_parameters"
    assert detail["message"]


@pytest.mark.postgres
def test_http_prd_aso_003_date_specific_fit_fails(
    monkeypatch: pytest.MonkeyPatch,
    session: Session,
    stored_frame: pd.DataFrame,
    premier_league: CompetitionSettings,
    tmp_path: Path,
) -> None:
    """HTTP-PRD-ASO-003. No finished match before the date returns internal_error."""
    clubs = _store_frame(session, stored_frame)
    session.commit()
    artifact = publish_ratings(
        session,
        premier_league,
        tmp_path,
        fitted_at=FITTED_AT,
    )
    artifact_id = artifact.model_artifact_id
    file_bytes = Path(artifact.file_path).read_bytes()
    ratings = _rating_rows(session, artifact_id)
    home = clubs["Arsenal"]
    away = clubs["Man City"]
    _use_artifact_dir(monkeypatch, tmp_path)
    try:
        response = asyncio.run(
            _started_get(
                create_app(),
                f"/api/v1/predictions/{home.team_id}/{away.team_id}",
                {
                    "competition_id": "1",
                    "season_id": "2024",
                    "as_of": "2024-08-17",
                },
            )
        )
        assert response.status_code == 500
        detail = _detail(response)
        assert detail["code"] == "internal_error"
        assert detail["message"]
        session.expire_all()
        current = current_artifact(
            session,
            premier_league.competition_id,
            premier_league.model_version,
        )
        assert current is not None
        assert current.model_artifact_id == artifact_id
        assert Path(current.file_path).read_bytes() == file_bytes
        assert _rating_rows(session, artifact_id) == ratings
    finally:
        get_settings.cache_clear()


@pytest.mark.postgres
def test_fr_prd_fix_009_as_of_window_minimum(
    session: Session,
    stored_frame: pd.DataFrame,
    premier_league: CompetitionSettings,
    tmp_path: Path,
) -> None:
    """FR-PRD-FIX-009. Fewer than five matches before as_of is insufficient_history."""
    as_of = date(2024, 9, 16)
    clubs = _store_frame(session, stored_frame)
    ipswich = team_by_name(session, "Ipswich")
    document_id = finished_matches(
        session,
        premier_league.competition_id,
        premier_league.season_ids(),
    )[0].raw_document_id
    opponents = (
        (date(2024, 8, 17), "Arsenal"),
        (date(2024, 8, 18), "Chelsea"),
        (date(2024, 8, 19), "Liverpool"),
        (date(2024, 8, 20), "Man City"),
        (date(2024, 10, 16), "Newcastle"),
        (date(2024, 10, 17), "Brighton"),
    )
    for index, (match_date, opponent) in enumerate(opponents):
        upsert_match(
            session,
            NewMatch(
                fixture_key=f"ipswich-{index}",
                competition_id=1,
                season_id=2024,
                home_team_id=ipswich.team_id,
                away_team_id=clubs[opponent].team_id,
                match_date=match_date,
                goals_home=1,
                goals_away=0,
                raw_document_id=document_id,
            ),
        )
    session.commit()
    artifact = publish_ratings(
        session,
        premier_league,
        tmp_path,
        fitted_at=FITTED_AT,
    )
    artifact_id = artifact.model_artifact_id
    file_bytes = Path(artifact.file_path).read_bytes()
    home = clubs["Arsenal"]
    application = create_app()
    path = f"/api/v1/predictions/{home.team_id}/{ipswich.team_id}"
    published = asyncio.run(
        _started_get(
            application,
            path,
            {"competition_id": "1", "season_id": "2024"},
        )
    )
    assert published.status_code == 200
    response = asyncio.run(
        _started_get(
            application,
            path,
            {
                "competition_id": "1",
                "season_id": "2024",
                "as_of": as_of.isoformat(),
            },
        )
    )
    assert response.status_code == 422
    detail = _detail(response)
    assert detail["code"] == "insufficient_history"
    assert "Ipswich" in detail["message"]
    session.expire_all()
    current = current_artifact(
        session,
        premier_league.competition_id,
        premier_league.model_version,
    )
    assert current is not None
    assert current.model_artifact_id == artifact_id
    assert Path(current.file_path).read_bytes() == file_bytes


def _assert_document(body: dict[str, object]) -> None:
    assert set(body) == PRICE_KEYS
    match = body["match"]
    home_metrics = body["home_metrics"]
    away_metrics = body["away_metrics"]
    prediction = body["prediction"]
    quality = body["data_quality"]
    assert isinstance(match, dict)
    assert isinstance(home_metrics, dict)
    assert isinstance(away_metrics, dict)
    assert isinstance(prediction, dict)
    assert isinstance(quality, dict)
    assert set(match) == MATCH_KEYS
    assert set(home_metrics) == METRIC_KEYS
    assert set(away_metrics) == METRIC_KEYS
    assert set(prediction) == PREDICTION_KEYS
    probabilities = prediction["probabilities"]
    odds = prediction["fair_odds"]
    assert isinstance(probabilities, dict)
    assert isinstance(odds, dict)
    assert set(probabilities) == OUTCOME_KEYS
    assert set(odds) == OUTCOME_KEYS
    assert set(quality) == QUALITY_KEYS
    assert prediction["model"] == "dixon-coles"
    total = (
        float(probabilities["home_win"])
        + float(probabilities["draw"])
        + float(probabilities["away_win"])
    )
    assert total == pytest.approx(1.0, abs=1e-9)
    for outcome in ("home_win", "draw", "away_win"):
        assert float(odds[outcome]) == pytest.approx(
            1.0 / float(probabilities[outcome]),
            abs=1e-9,
        )
    assert home_metrics["matches_played"] == quality["home_matches_played"]
    assert away_metrics["matches_played"] == quality["away_matches_played"]


def _assert_as_of_price(
    body: dict[str, object],
    earlier: pd.DataFrame,
    competition: CompetitionSettings,
    home: Team,
    away: Team,
    as_of: date,
) -> None:
    _assert_document(body)
    match = body["match"]
    quality = body["data_quality"]
    assert isinstance(match, dict)
    assert isinstance(quality, dict)
    assert match["home_team_id"] == home.team_id
    assert match["home_team"] == home.name
    assert match["away_team_id"] == away.team_id
    assert match["away_team"] == away.name
    assert match["competition_id"] == competition.competition_id
    assert match["season_id"] == 2024
    assert quality["as_of"] == as_of.isoformat()
    assert quality["matches_fitted"] == len(earlier)
    assert quality["seasons_fitted"] == ["2024-2025"]
    assert quality["min_matches_required"] == competition.min_matches
    assert quality["model_version"] == competition.model_version
    assert quality["home_matches_played"] == _played(earlier, home.name)
    assert quality["away_matches_played"] == _played(earlier, away.name)
    model = DixonColesModel()
    model.fit(earlier, xi=competition.xi)
    parameters = model.parameters()
    home_strength = parameters.club(home.name)
    away_strength = parameters.club(away.name)
    home_metrics = body["home_metrics"]
    away_metrics = body["away_metrics"]
    assert isinstance(home_metrics, dict)
    assert isinstance(away_metrics, dict)
    assert home_metrics["attack"] == pytest.approx(home_strength.attack)
    assert home_metrics["defence"] == pytest.approx(home_strength.defence)
    assert away_metrics["attack"] == pytest.approx(away_strength.attack)
    assert away_metrics["defence"] == pytest.approx(away_strength.defence)
    _assert_matches_model(body, model, competition.max_goals)


def _played(frame: pd.DataFrame, name: str) -> int:
    return int(((frame["team_home"] == name) | (frame["team_away"] == name)).sum())


def _rating_rows(
    session: Session, artifact_id: int
) -> list[tuple[int, float, float, int]]:
    return [
        (row.team_id, float(row.attack), float(row.defence), row.matches_played)
        for row in ratings_for_artifact(session, artifact_id)
    ]


def _use_artifact_dir(monkeypatch: pytest.MonkeyPatch, artifact_dir: Path) -> None:
    monkeypatch.setenv("ARTIFACT_DIR", str(artifact_dir))
    get_settings.cache_clear()


def _assert_matches_model(
    body: dict[str, object], model: DixonColesModel, max_goals: int
) -> None:
    match = body["match"]
    prediction = body["prediction"]
    assert isinstance(match, dict)
    assert isinstance(prediction, dict)
    predicted = model.predict_fixture(
        str(match["home_team"]),
        str(match["away_team"]),
        max_goals=max_goals,
    )
    odds = fair_odds(predicted)
    assert prediction["expected_home_goals"] == pytest.approx(
        predicted.expected_home_goals
    )
    assert prediction["expected_away_goals"] == pytest.approx(
        predicted.expected_away_goals
    )
    probabilities = prediction["probabilities"]
    returned_odds = prediction["fair_odds"]
    assert isinstance(probabilities, dict)
    assert isinstance(returned_odds, dict)
    assert probabilities["home_win"] == pytest.approx(predicted.home_win)
    assert probabilities["draw"] == pytest.approx(predicted.draw)
    assert probabilities["away_win"] == pytest.approx(predicted.away_win)
    assert returned_odds["home_win"] == pytest.approx(odds.home_win)
    assert returned_odds["draw"] == pytest.approx(odds.draw)
    assert returned_odds["away_win"] == pytest.approx(odds.away_win)


def _assert_metrics(
    body: dict[str, object],
    session: Session,
    artifact: ModelArtifact,
    home_team_id: int,
    away_team_id: int,
) -> None:
    home = _rating(session, artifact.model_artifact_id, home_team_id)
    away = _rating(session, artifact.model_artifact_id, away_team_id)
    home_metrics = body["home_metrics"]
    away_metrics = body["away_metrics"]
    assert isinstance(home_metrics, dict)
    assert isinstance(away_metrics, dict)
    assert home_metrics["attack"] == pytest.approx(home.attack)
    assert home_metrics["defence"] == pytest.approx(home.defence)
    assert home_metrics["matches_played"] == home.matches_played
    assert away_metrics["attack"] == pytest.approx(away.attack)
    assert away_metrics["defence"] == pytest.approx(away.defence)
    assert away_metrics["matches_played"] == away.matches_played


def _rating(session: Session, artifact_id: int, team_id: int) -> TeamRating:
    for rating in ratings_for_artifact(session, artifact_id):
        if rating.team_id == team_id:
            return rating
    raise AssertionError(f"Club {team_id} has no rating on artifact {artifact_id}.")


def _publish(
    session: Session,
    frame: pd.DataFrame,
    competition: CompetitionSettings,
    artifact_dir: Path,
) -> tuple[dict[str, Team], ModelArtifact]:
    clubs = _store_frame(session, frame)
    artifact = publish_ratings(
        session,
        competition,
        artifact_dir,
        fitted_at=FITTED_AT,
    )
    return clubs, artifact


def _seed_club(session: Session, name: str) -> Team:
    if get_competition(session, 1) is None:
        add_competition(session, 1, "ENG Premier League")
    if get_season(session, 1, 2024) is None:
        add_season(session, 1, 2024, "2024-2025")
    return team_by_name(session, name)


def _insert_artifact(
    session: Session,
    competition: CompetitionSettings,
    ratings: list[NewTeamRating],
) -> ModelArtifact:
    artifact = add_artifact(
        session,
        NewArtifact(
            model_version=competition.model_version,
            competition_id=competition.competition_id,
            home_advantage=0.2,
            rho=-0.05,
            xi=competition.xi,
            seasons=list(competition.seasons),
            match_count=14,
            file_path=f"data/models/{competition.model_version}-{'b' * 64}.pkl",
            training_hash="b" * 64,
            log_likelihood=-10.0,
            aic=24.0,
            fitted_at=FITTED_AT,
        ),
    )
    add_team_ratings(session, artifact.model_artifact_id, ratings)
    return artifact


def _store_frame(session: Session, frame: pd.DataFrame) -> dict[str, Team]:
    if get_competition(session, 1) is None:
        add_competition(session, 1, "ENG Premier League")
    if get_season(session, 1, 2024) is None:
        add_season(session, 1, 2024, "2024-2025")
    document = add_raw_document(
        session,
        NewRawDocument(
            competition_id=1,
            season_id=2024,
            content_hash="d" * 64,
            payload=[],
            imported_at=IMPORTED_AT,
        ),
    )
    clubs: dict[str, Team] = {}
    for index, row in enumerate(frame.itertuples(index=False)):
        home = team_by_name(session, str(row.team_home))
        away = team_by_name(session, str(row.team_away))
        clubs[home.name] = home
        clubs[away.name] = away
        upsert_match(
            session,
            NewMatch(
                fixture_key=f"fx-{index}",
                competition_id=1,
                season_id=2024,
                home_team_id=home.team_id,
                away_team_id=away.team_id,
                match_date=row.match_date,
                goals_home=int(row.goals_home),
                goals_away=int(row.goals_away),
                raw_document_id=document.raw_document_id,
            ),
        )
    return clubs


def _change_one_score(session: Session, competition: CompetitionSettings) -> None:
    matches = finished_matches(
        session,
        competition.competition_id,
        competition.season_ids(),
    )
    first = matches[0]
    upsert_match(
        session,
        NewMatch(
            fixture_key=first.fixture_key,
            competition_id=first.competition_id,
            season_id=first.season_id,
            home_team_id=first.home_team_id,
            away_team_id=first.away_team_id,
            match_date=first.match_date,
            goals_home=first.goals_home + 5,
            goals_away=first.goals_away,
            raw_document_id=first.raw_document_id,
        ),
    )


def _detail(response: httpx.Response) -> dict[str, str]:
    body = response.json()
    assert set(body) == {"detail"}
    detail = body["detail"]
    assert set(detail) == {"code", "message"}
    assert isinstance(detail["code"], str)
    assert isinstance(detail["message"], str)
    return detail


async def _started_get(
    application: FastAPI, path: str, params: dict[str, str]
) -> httpx.Response:
    async with application.router.lifespan_context(application):
        transport = httpx.ASGITransport(app=application)
        async with httpx.AsyncClient(
            transport=transport, base_url="http://test"
        ) as client:
            return await client.get(path, params=params)
