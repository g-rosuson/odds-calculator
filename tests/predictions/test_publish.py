"""Publish writes the pickle, then one current set of ratings."""

from datetime import UTC, datetime
from pathlib import Path

import pandas as pd
import pytest
from sqlalchemy.orm import Session

from app.config import CompetitionSettings, Settings
from app.data.database import open_session
from app.data.models import ModelArtifact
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
    get_team,
    ratings_for_artifact,
    team_by_name,
    upsert_match,
)
from app.predictions.dixon_coles import (
    DixonColesModel,
    FitFailedError,
    NoFinishedMatchesError,
    publish_ratings,
    training_hash,
)

pytestmark = pytest.mark.postgres

EARLIER = datetime(2026, 12, 1, 12, 0, tzinfo=UTC)
FITTED_AT = datetime(2026, 12, 11, 15, 0, tzinfo=UTC)
LATER = datetime(2026, 12, 11, 16, 0, tzinfo=UTC)
IMPORTED_AT = datetime(2026, 12, 11, 12, 0, tzinfo=UTC)


def test_publish_writes_ratings_and_the_model_file(
    session: Session,
    migrated_database: str,
    stored_frame: pd.DataFrame,
    premier_league: CompetitionSettings,
    tmp_path: Path,
) -> None:
    """FR-FIT-MDL-001. Finished matches become attack and defence for each club.

    FR-FIT-MDL-004 records matches played. FR-FIT-MDL-005 retains home advantage
    and rho. FR-FIT-MDL-006 retains log likelihood and AIC. NFR-ACC-FIT-004
    publishes dixon-coles-v1. The pickle is the saved model.
    """
    _store_frame(session, stored_frame)
    artifact = publish_ratings(
        session,
        premier_league,
        tmp_path,
        fitted_at=FITTED_AT,
    )
    current = current_artifact(
        session,
        premier_league.competition_id,
        premier_league.model_version,
    )
    assert current is not None
    assert current.model_artifact_id == artifact.model_artifact_id
    assert current.model_version == "dixon-coles-v1"
    assert current.xi == premier_league.xi
    assert current.seasons == list(premier_league.seasons)
    assert current.match_count == len(stored_frame)
    assert current.fitted_at == FITTED_AT
    assert current.superseded_at is None
    assert current.training_hash == training_hash(stored_frame)
    expected_path = tmp_path / f"dixon-coles-v1-{current.training_hash}.pkl"
    assert current.file_path == expected_path.as_posix()
    assert expected_path.is_file()

    loaded = DixonColesModel.load(expected_path)
    assert current.home_advantage == pytest.approx(loaded.parameters().home_advantage)
    assert current.rho == pytest.approx(loaded.parameters().rho)
    assert current.log_likelihood is not None
    assert current.aic is not None
    assert current.log_likelihood == pytest.approx(loaded.log_likelihood)
    assert current.aic == pytest.approx(loaded.aic)
    prediction = loaded.predict_fixture("Man City", "Arsenal")
    total = prediction.home_win + prediction.draw + prediction.away_win
    assert total == pytest.approx(1.0, abs=1e-9)

    stored = ratings_for_artifact(session, current.model_artifact_id)
    assert len(stored) == len(loaded.parameters().clubs)
    for rating in stored:
        team = get_team(session, rating.team_id)
        assert team is not None
        strength = loaded.parameters().club(team.name)
        assert rating.attack == pytest.approx(strength.attack)
        assert rating.defence == pytest.approx(strength.defence)
        played = int(
            (
                (stored_frame["team_home"] == team.name)
                | (stored_frame["team_away"] == team.name)
            ).sum()
        )
        assert rating.matches_played == played
    assert loaded.parameters().club("Man City").name == "Man City"

    with open_session(Settings(database_url=migrated_database)) as other:
        published = current_artifact(
            other,
            premier_league.competition_id,
            premier_league.model_version,
        )
        assert published is not None
        assert published.model_artifact_id == current.model_artifact_id


def test_fr_fit_mdl_003_successful_fit_replaces_the_published_set(
    session: Session,
    stored_frame: pd.DataFrame,
    premier_league: CompetitionSettings,
    tmp_path: Path,
) -> None:
    """FR-FIT-MDL-003. A successful fit replaces the previously published set."""
    _store_frame(session, stored_frame)
    first = publish_ratings(
        session,
        premier_league,
        tmp_path,
        fitted_at=FITTED_AT,
    )
    first_id = first.model_artifact_id
    first_hash = first.training_hash
    _change_one_score(session, premier_league)
    second = publish_ratings(
        session,
        premier_league,
        tmp_path,
        fitted_at=LATER,
    )
    current = current_artifact(
        session,
        premier_league.competition_id,
        premier_league.model_version,
    )
    assert current is not None
    assert current.model_artifact_id == second.model_artifact_id
    assert current.model_artifact_id != first_id
    assert current.superseded_at is None
    assert current.training_hash != first_hash
    previous = session.get(ModelArtifact, first_id)
    assert previous is not None
    assert previous.superseded_at == LATER
    assert ratings_for_artifact(session, first_id)
    assert ratings_for_artifact(session, current.model_artifact_id)


def test_fr_fit_mdl_007_no_finished_matches_leaves_ratings(
    session: Session,
    migrated_database: str,
    premier_league: CompetitionSettings,
    tmp_path: Path,
) -> None:
    """FR-FIT-MDL-007. No finished matches leaves the published ratings in place."""
    previous_id = _baseline(session, premier_league)
    with pytest.raises(NoFinishedMatchesError):
        publish_ratings(session, premier_league, tmp_path, fitted_at=FITTED_AT)
    _assert_still_current(
        session,
        migrated_database,
        premier_league,
        previous_id,
    )
    assert list(tmp_path.glob("*.pkl")) == []


def test_fr_fit_mdl_007_no_matches_publishes_nothing(
    session: Session,
    premier_league: CompetitionSettings,
    tmp_path: Path,
) -> None:
    """FR-FIT-MDL-007. No finished matches and no prior ratings publishes nothing."""
    with pytest.raises(NoFinishedMatchesError):
        publish_ratings(session, premier_league, tmp_path, fitted_at=FITTED_AT)
    assert (
        current_artifact(
            session,
            premier_league.competition_id,
            premier_league.model_version,
        )
        is None
    )
    assert list(tmp_path.glob("*.pkl")) == []


def test_nfr_rel_fit_002_failed_fit_leaves_published_ratings(
    session: Session,
    migrated_database: str,
    stored_frame: pd.DataFrame,
    premier_league: CompetitionSettings,
    tmp_path: Path,
) -> None:
    """NFR-REL-FIT-002. A failed fit leaves the published ratings in place."""
    previous_id = _baseline(session, premier_league)
    _store_frame(session, stored_frame)
    _change_one_score(session, premier_league, goals_home=-1)
    with pytest.raises(FitFailedError):
        publish_ratings(session, premier_league, tmp_path, fitted_at=FITTED_AT)
    _assert_still_current(
        session,
        migrated_database,
        premier_league,
        previous_id,
    )
    assert list(tmp_path.glob("*.pkl")) == []


def test_adr_0002_failed_transaction_keeps_the_previous_ratings(
    session: Session,
    migrated_database: str,
    stored_frame: pd.DataFrame,
    premier_league: CompetitionSettings,
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """ADR-0002. The pickle is written before the transaction.

    A failed transaction leaves the previously published ratings current.
    """
    previous_id = _baseline(session, premier_league)
    _store_frame(session, stored_frame)

    def fail(*_args: object, **_kwargs: object) -> None:
        raise RuntimeError("team ratings were not stored")

    monkeypatch.setattr("app.predictions.dixon_coles.add_team_ratings", fail)
    with pytest.raises(RuntimeError, match="team ratings were not stored"):
        publish_ratings(session, premier_league, tmp_path, fitted_at=FITTED_AT)
    assert len(list(tmp_path.glob("*.pkl"))) == 1
    assert list(tmp_path.glob("*.tmp")) == []
    _assert_still_current(
        session,
        migrated_database,
        premier_league,
        previous_id,
    )


def _assert_still_current(
    session: Session,
    database_url: str,
    competition: CompetitionSettings,
    artifact_id: int,
) -> None:
    current = current_artifact(
        session,
        competition.competition_id,
        competition.model_version,
    )
    assert current is not None
    assert current.model_artifact_id == artifact_id
    assert current.superseded_at is None
    with open_session(Settings(database_url=database_url)) as other:
        published = current_artifact(
            other,
            competition.competition_id,
            competition.model_version,
        )
        assert published is not None
        assert published.model_artifact_id == artifact_id
        assert published.superseded_at is None


def _baseline(session: Session, competition: CompetitionSettings) -> int:
    _ensure_competition(session)
    arsenal = team_by_name(session, "Arsenal")
    artifact = add_artifact(
        session,
        NewArtifact(
            model_version=competition.model_version,
            competition_id=competition.competition_id,
            home_advantage=0.2,
            rho=-0.05,
            xi=competition.xi,
            seasons=list(competition.seasons),
            match_count=1,
            file_path=f"data/models/{competition.model_version}-{'a' * 64}.pkl",
            training_hash="a" * 64,
            log_likelihood=-10.0,
            aic=24.0,
            fitted_at=EARLIER,
        ),
    )
    add_team_ratings(
        session,
        artifact.model_artifact_id,
        [NewTeamRating(arsenal.team_id, 1.0, -1.0, 1)],
    )
    artifact_id = artifact.model_artifact_id
    session.commit()
    return artifact_id


def _ensure_competition(session: Session) -> None:
    if get_competition(session, 1) is None:
        add_competition(session, 1, "ENG Premier League")
    if get_season(session, 1, 2024) is None:
        add_season(session, 1, 2024, "2024-2025")


def _store_frame(session: Session, frame: pd.DataFrame) -> None:
    _ensure_competition(session)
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
    for index, row in enumerate(frame.itertuples(index=False)):
        home = team_by_name(session, str(row.team_home))
        away = team_by_name(session, str(row.team_away))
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


def _change_one_score(
    session: Session,
    competition: CompetitionSettings,
    *,
    goals_home: int | None = None,
) -> None:
    matches = finished_matches(
        session,
        competition.competition_id,
        competition.season_ids(),
    )
    first = matches[0]
    updated = first.goals_home + 1 if goals_home is None else goals_home
    upsert_match(
        session,
        NewMatch(
            fixture_key=first.fixture_key,
            competition_id=first.competition_id,
            season_id=first.season_id,
            home_team_id=first.home_team_id,
            away_team_id=first.away_team_id,
            match_date=first.match_date,
            goals_home=updated,
            goals_away=first.goals_away,
            raw_document_id=first.raw_document_id,
        ),
    )
