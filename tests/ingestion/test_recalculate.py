"""CLI-RES-REC-001 and CLI-RES-REC-002 on Compose Postgres."""

import ast
import json
from datetime import UTC, datetime
from pathlib import Path

import pandas as pd
import pytest
from sqlalchemy.orm import Session

from app.config import CompetitionSettings, get_settings, load_competitions
from app.data.database import _engine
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
    current_raw_document,
    finished_matches,
    get_competition,
    get_season,
    get_team,
    ratings_for_artifact,
    team_by_name,
    upsert_match,
)
from app.ingestion.cli import main
from app.ingestion.importer import finished_scores, score_payload, season_content_hash
from app.predictions.base import FRAME_COLUMNS
from app.predictions.dixon_coles import DixonColesModel

ROOT = Path(__file__).resolve().parents[2]
RESULTS = ROOT / "tests" / "fixtures" / "results.json"
MODEL_VERSION = "dixon-coles-v1"
IMPORTED_AT = datetime(2026, 12, 11, 12, 0, tzinfo=UTC)
_DOWNLOAD_NAMES = frozenset(
    {
        "fetch_season",
        "FootballData",
        "FootballDataClient",
        "ResultsSource",
        "import_scores",
    }
)


def test_recalculate_does_not_reference_a_download() -> None:
    """FR-RES-REC-001. Recalculate fits from stored matches and does not download."""
    functions = {
        "app/ingestion/importer.py": (
            "recalculate_ratings",
            "_publish_stored_ratings",
        ),
        "app/ingestion/cli.py": ("_run_recalculate",),
    }
    for relative, names in functions.items():
        tree = ast.parse((ROOT / relative).read_text(encoding="utf-8"))
        for name in names:
            called = _names_in_function(tree, name)
            overlap = called & _DOWNLOAD_NAMES
            assert not overlap, f"{relative} {name} references {sorted(overlap)}"


@pytest.mark.postgres
def test_cli_res_rec_001_stored_matches_publish_a_new_artifact(
    session: Session,
    migrated_database: str,
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """CLI-RES-REC-001. Stored matches publish ratings and nothing is downloaded.

    FR-RES-REC-001 refits without downloading. FR-RES-REC-002 exits 0 when the
    fit publishes. FR-FIT-MDL-003 replaces the previous set. NFR-REL-FIT-001
    reproduces attack, defence, home advantage, and rho.
    """
    competition = _competition()
    _store_finished_scores(session, competition)
    before_matches = _match_identity(session, competition)
    before_documents = _current_documents(session, competition)
    assert before_matches
    assert _current_or_none(session, competition) is None

    assert _run(monkeypatch, migrated_database, tmp_path) == 0
    assert _match_identity(session, competition) == before_matches
    assert _current_documents(session, competition) == before_documents
    first = _current(session, competition)
    assert first.match_count == len(before_matches)
    assert Path(first.file_path).is_file()
    _assert_matches_fit(session, competition, first)

    assert _run(monkeypatch, migrated_database, tmp_path) == 0
    assert _match_identity(session, competition) == before_matches
    assert _current_documents(session, competition) == before_documents
    second = _current(session, competition)
    assert second.model_artifact_id != first.model_artifact_id
    assert second.superseded_at is None
    replaced = session.get(ModelArtifact, first.model_artifact_id)
    assert replaced is not None
    assert replaced.superseded_at is not None
    _assert_same_ratings(session, replaced, second)
    _assert_matches_fit(session, competition, second)


@pytest.mark.postgres
def test_cli_res_rec_002_no_finished_matches_publishes_nothing(
    session: Session,
    migrated_database: str,
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """CLI-RES-REC-002. No finished match exits 1 and publishes nothing.

    FR-RES-REC-003. FR-FIT-MDL-007.
    """
    assert _run(monkeypatch, migrated_database, tmp_path) == 1
    assert _current_or_none(session, _competition()) is None
    assert list(tmp_path.glob("*.pkl")) == []


@pytest.mark.postgres
def test_cli_res_rec_002_no_finished_matches_keeps_the_published_artifact(
    session: Session,
    migrated_database: str,
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """CLI-RES-REC-002. No finished match leaves the published artifact current.

    FR-RES-REC-003. NFR-REL-FIT-002.
    """
    competition = _competition()
    artifact_id = _publish_placeholder(session, competition)

    assert _run(monkeypatch, migrated_database, tmp_path) == 1
    _assert_placeholder_stays(session, competition, artifact_id)
    assert list(tmp_path.glob("*.pkl")) == []


@pytest.mark.postgres
def test_cli_res_rec_002_failed_fit_keeps_the_published_artifact(
    session: Session,
    migrated_database: str,
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """CLI-RES-REC-002. A failed fit leaves the published artifact current.

    FR-RES-REC-003. NFR-REL-FIT-002.
    """
    competition = _competition()
    _store_finished_scores(session, competition)
    artifact_id = _publish_placeholder(session, competition)
    _set_one_score(session, competition, goals_home=-1)

    assert _run(monkeypatch, migrated_database, tmp_path) == 1
    _assert_placeholder_stays(session, competition, artifact_id)
    assert list(tmp_path.glob("*.pkl")) == []


@pytest.mark.postgres
def test_cli_res_rec_002_failed_fit_publishes_nothing(
    session: Session,
    migrated_database: str,
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """CLI-RES-REC-002. A failed fit publishes no current artifact.

    FR-RES-REC-003.
    """
    competition = _competition()
    _store_finished_scores(session, competition)
    _set_one_score(session, competition, goals_home=-1)

    assert _run(monkeypatch, migrated_database, tmp_path) == 1
    assert _current_or_none(session, competition) is None
    assert list(tmp_path.glob("*.pkl")) == []


class FakeResultsSource:
    """Records a download. Recalculate must not call it."""

    def __init__(self) -> None:
        self.calls: list[tuple[str, str]] = []

    def fetch_season(self, competition_name: str, season_name: str) -> pd.DataFrame:
        self.calls.append((competition_name, season_name))
        raise AssertionError("recalculate downloaded scores")


def _run(
    monkeypatch: pytest.MonkeyPatch,
    database_url: str,
    artifact_dir: Path,
) -> int:
    monkeypatch.setenv("DATABASE_URL", database_url)
    monkeypatch.setenv("ARTIFACT_DIR", str(artifact_dir))
    get_settings.cache_clear()
    _engine.cache_clear()
    downloads: list[str] = []

    def forbidden(*_args: object, **_kwargs: object) -> None:
        downloads.append("download")
        raise AssertionError("recalculate downloaded scores")

    monkeypatch.setattr("app.ingestion.footballdata_client.FootballData", forbidden)
    monkeypatch.setattr(
        "app.ingestion.footballdata_client.FootballDataClient.fetch_season",
        forbidden,
    )
    monkeypatch.setattr("app.ingestion.cli.FootballDataClient", forbidden)
    source = FakeResultsSource()
    try:
        code = main(["recalculate"], source=source)
    finally:
        get_settings.cache_clear()
        _engine.cache_clear()
    assert downloads == []
    assert source.calls == []
    return code


def _competition() -> CompetitionSettings:
    return load_competitions(ROOT / "config" / "competitions.yml").competitions[0]


def _frames() -> dict[str, pd.DataFrame]:
    document = json.loads(RESULTS.read_text(encoding="utf-8"))
    frames: dict[str, pd.DataFrame] = {}
    for season_name, rows in document["seasons"].items():
        frame = pd.DataFrame(rows)
        frames[season_name] = frame.set_index("fixture_key")
    return frames


def _store_finished_scores(
    session: Session,
    competition: CompetitionSettings,
) -> None:
    if get_competition(session, competition.competition_id) is None:
        add_competition(session, competition.competition_id, competition.name)
    for season_name, season_id in zip(
        competition.seasons,
        competition.season_ids(),
        strict=True,
    ):
        frame = _frames().get(season_name)
        if frame is None:
            continue
        if get_season(session, competition.competition_id, season_id) is None:
            add_season(session, competition.competition_id, season_id, season_name)
        rows = finished_scores(frame)
        document = add_raw_document(
            session,
            NewRawDocument(
                competition_id=competition.competition_id,
                season_id=season_id,
                content_hash=season_content_hash(rows),
                payload=score_payload(rows),
                imported_at=IMPORTED_AT,
            ),
        )
        for row in rows:
            home = team_by_name(session, row.team_home)
            away = team_by_name(session, row.team_away)
            upsert_match(
                session,
                NewMatch(
                    fixture_key=row.fixture_key,
                    competition_id=competition.competition_id,
                    season_id=season_id,
                    home_team_id=home.team_id,
                    away_team_id=away.team_id,
                    match_date=row.match_date,
                    goals_home=row.goals_home,
                    goals_away=row.goals_away,
                    raw_document_id=document.raw_document_id,
                ),
            )
    session.commit()


def _set_one_score(
    session: Session,
    competition: CompetitionSettings,
    *,
    goals_home: int,
) -> None:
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
            goals_home=goals_home,
            goals_away=first.goals_away,
            raw_document_id=first.raw_document_id,
        ),
    )
    session.commit()


def _publish_placeholder(session: Session, competition: CompetitionSettings) -> int:
    if get_competition(session, competition.competition_id) is None:
        add_competition(session, competition.competition_id, competition.name)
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
            fitted_at=IMPORTED_AT,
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


def _assert_placeholder_stays(
    session: Session,
    competition: CompetitionSettings,
    artifact_id: int,
) -> None:
    kept = _current(session, competition)
    assert kept.model_artifact_id == artifact_id
    assert kept.superseded_at is None
    assert kept.home_advantage == pytest.approx(0.2)
    assert kept.rho == pytest.approx(-0.05)
    ratings = ratings_for_artifact(session, artifact_id)
    assert len(ratings) == 1
    assert ratings[0].attack == pytest.approx(1.0)
    assert ratings[0].defence == pytest.approx(-1.0)


def _assert_matches_fit(
    session: Session,
    competition: CompetitionSettings,
    artifact: ModelArtifact,
) -> None:
    frame = _stored_frame(session, competition)
    fitted = DixonColesModel().fit(frame, xi=competition.xi)
    assert artifact.home_advantage == pytest.approx(fitted.home_advantage)
    assert artifact.rho == pytest.approx(fitted.rho)
    stored = _ratings_by_club(session, artifact.model_artifact_id)
    assert set(stored) == {club.name for club in fitted.clubs}
    for club in fitted.clubs:
        attack, defence = stored[club.name]
        assert attack == pytest.approx(club.attack)
        assert defence == pytest.approx(club.defence)


def _assert_same_ratings(
    session: Session,
    previous: ModelArtifact,
    current: ModelArtifact,
) -> None:
    assert previous.home_advantage == pytest.approx(current.home_advantage)
    assert previous.rho == pytest.approx(current.rho)
    previous_ratings = _ratings_by_club(session, previous.model_artifact_id)
    current_ratings = _ratings_by_club(session, current.model_artifact_id)
    assert set(previous_ratings) == set(current_ratings)
    for name, (attack, defence) in previous_ratings.items():
        current_attack, current_defence = current_ratings[name]
        assert attack == pytest.approx(current_attack)
        assert defence == pytest.approx(current_defence)


def _stored_frame(session: Session, competition: CompetitionSettings) -> pd.DataFrame:
    _refresh(session)
    rows: list[dict[str, object]] = []
    for match in finished_matches(
        session,
        competition.competition_id,
        competition.season_ids(),
    ):
        home = get_team(session, match.home_team_id)
        away = get_team(session, match.away_team_id)
        assert home is not None
        assert away is not None
        rows.append(
            {
                "match_date": match.match_date,
                "team_home": home.name,
                "team_away": away.name,
                "goals_home": match.goals_home,
                "goals_away": match.goals_away,
            }
        )
    return pd.DataFrame(rows, columns=list(FRAME_COLUMNS))


def _ratings_by_club(
    session: Session,
    model_artifact_id: int,
) -> dict[str, tuple[float, float]]:
    _refresh(session)
    ratings: dict[str, tuple[float, float]] = {}
    for rating in ratings_for_artifact(session, model_artifact_id):
        team = get_team(session, rating.team_id)
        assert team is not None
        ratings[team.name] = (rating.attack, rating.defence)
    return ratings


def _match_identity(
    session: Session,
    competition: CompetitionSettings,
) -> list[tuple[str, str, str, int, int]]:
    _refresh(session)
    rows: list[tuple[str, str, str, int, int]] = []
    for match in finished_matches(
        session,
        competition.competition_id,
        competition.season_ids(),
    ):
        home = get_team(session, match.home_team_id)
        away = get_team(session, match.away_team_id)
        assert home is not None
        assert away is not None
        rows.append(
            (
                match.fixture_key,
                home.name,
                away.name,
                match.goals_home,
                match.goals_away,
            )
        )
    return rows


def _current_documents(
    session: Session,
    competition: CompetitionSettings,
) -> dict[int, int]:
    _refresh(session)
    documents: dict[int, int] = {}
    for season_id in competition.season_ids():
        document = current_raw_document(
            session,
            competition.competition_id,
            season_id,
        )
        if document is None:
            continue
        assert document.superseded_at is None
        documents[season_id] = document.raw_document_id
    return documents


def _current(session: Session, competition: CompetitionSettings) -> ModelArtifact:
    artifact = _current_or_none(session, competition)
    assert artifact is not None
    return artifact


def _current_or_none(
    session: Session,
    competition: CompetitionSettings,
) -> ModelArtifact | None:
    _refresh(session)
    return current_artifact(
        session,
        competition.competition_id,
        MODEL_VERSION,
    )


def _refresh(session: Session) -> None:
    """Reload rows written by the recalculate command's own session."""
    session.expire_all()


def _names_in_function(tree: ast.Module, function_name: str) -> set[str]:
    for node in tree.body:
        if isinstance(node, ast.FunctionDef) and node.name == function_name:
            names: set[str] = set()
            for child in ast.walk(node):
                if isinstance(child, ast.Name):
                    names.add(child.id)
                elif isinstance(child, ast.Attribute):
                    names.add(child.attr)
            return names
    raise AssertionError(f"{function_name} is missing")
