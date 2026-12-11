"""CLI-RES-IMP-001 through CLI-RES-IMP-005 on Compose Postgres."""

import json
import logging
from datetime import date
from pathlib import Path

import pandas as pd
import pytest
from sqlalchemy.orm import Session

from app.config import CompetitionSettings, get_settings, load_competitions
from app.data.database import _engine
from app.data.models import ModelArtifact, RawDocument
from app.data.repositories import (
    current_artifact,
    current_raw_document,
    finished_matches,
    get_team,
    ratings_for_artifact,
)
from app.ingestion.cli import main
from app.ingestion.footballdata_client import SeasonDownloadError
from app.ingestion.importer import finished_scores, season_content_hash

pytestmark = pytest.mark.postgres

ROOT = Path(__file__).resolve().parents[2]
RESULTS = ROOT / "tests" / "fixtures" / "results.json"
MODEL_VERSION = "dixon-coles-v1"


def test_cli_res_imp_002_first_import_publishes_ratings(
    session: Session,
    migrated_database: str,
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """CLI-RES-IMP-002. No current artifact: store clubs, matches, and ratings.

    FR-RES-IMP-001 collects each configured season. FR-RES-IMP-002 drops a
    match unless both scores are present. Clubs are stored by name.
    """
    competition = _competition()
    frames = _frames()
    source = FakeResultsSource(frames)
    code = _run(monkeypatch, migrated_database, tmp_path, source)
    assert code == 0
    assert source.calls == _expected_calls(competition)

    _assert_matches(session, competition, frames)
    _assert_one_club_per_name(session, competition)
    documents = _assert_current_hashes(session, competition, frames)
    assert len(documents) == len(competition.seasons)
    artifact = _current(session, competition)
    assert artifact.match_count == _finished_count(frames)
    _assert_luton_played_four(session, artifact.model_artifact_id)
    assert (tmp_path / Path(artifact.file_path).name).is_file()


def test_cli_res_imp_001_unchanged_scores_keep_the_current_artifact(
    session: Session,
    migrated_database: str,
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """CLI-RES-IMP-001. The same scores add no match and keep the artifact.

    NFR-REL-RES-001. The current score document for each season stays current.
    """
    competition = _competition()
    frames = _frames()
    assert (
        _run(monkeypatch, migrated_database, tmp_path, FakeResultsSource(frames)) == 0
    )
    before_matches = _match_identity(session, competition)
    before_documents = _assert_current_hashes(session, competition, frames)
    before_artifact = _current(session, competition).model_artifact_id

    code = _run(monkeypatch, migrated_database, tmp_path, FakeResultsSource(frames))
    assert code == 0
    assert _match_identity(session, competition) == before_matches
    assert _assert_current_hashes(session, competition, frames) == before_documents
    assert _current(session, competition).model_artifact_id == before_artifact


def test_cli_res_imp_002_changed_scores_publish_a_new_artifact(
    session: Session,
    migrated_database: str,
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """CLI-RES-IMP-002. A changed score supersedes that season and the artifact.

    NFR-REL-RES-002. One current score document remains for the changed season.
    FR-FIT-MDL-003. The previous artifact is no longer current.
    """
    competition = _competition()
    frames = _frames()
    assert (
        _run(monkeypatch, migrated_database, tmp_path, FakeResultsSource(frames)) == 0
    )
    previous_id = _current(session, competition).model_artifact_id
    previous_documents = _assert_current_hashes(session, competition, frames)
    changed_key = "2024-08-17-arsenal-chelsea"
    dropped_key = "2024-10-15-brighton-newcastle-united"
    updated = _copy(frames)
    updated["2024-2025"].loc[changed_key, "goals_home"] = 4
    updated["2024-2025"] = updated["2024-2025"].drop(index=dropped_key)

    code = _run(monkeypatch, migrated_database, tmp_path, FakeResultsSource(updated))
    assert code == 0
    _assert_matches(session, competition, updated)
    documents = _assert_current_hashes(session, competition, updated)
    assert documents[2024] != previous_documents[2024]
    assert documents[2025] == previous_documents[2025]
    assert documents[2026] == previous_documents[2026]
    previous = session.get(RawDocument, previous_documents[2024])
    assert previous is not None
    assert previous.superseded_at is not None
    current = _current(session, competition)
    assert current.model_artifact_id != previous_id
    replaced = session.get(ModelArtifact, previous_id)
    assert replaced is not None
    assert replaced.superseded_at is not None
    assert current.superseded_at is None


def test_cli_res_imp_003_no_finished_matches_publishes_nothing(
    session: Session,
    migrated_database: str,
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """CLI-RES-IMP-003. No finished match publishes no current artifact."""
    code = _run(
        monkeypatch,
        migrated_database,
        tmp_path,
        FakeResultsSource(_unfinished()),
    )
    assert code == 1
    assert _current_or_none(session, _competition()) is None
    assert list(tmp_path.glob("*.pkl")) == []


def test_cli_res_imp_003_no_finished_matches_keeps_the_published_artifact(
    session: Session,
    migrated_database: str,
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """CLI-RES-IMP-003. No finished match leaves the published artifact current.

    FR-RES-IMP-008. FR-FIT-MDL-007. NFR-REL-FIT-002.
    """
    competition = _competition()
    assert (
        _run(monkeypatch, migrated_database, tmp_path, FakeResultsSource(_frames()))
        == 0
    )
    artifact_id = _current(session, competition).model_artifact_id
    pickle_count = len(list(tmp_path.glob("*.pkl")))

    code = _run(
        monkeypatch,
        migrated_database,
        tmp_path,
        FakeResultsSource(_unfinished()),
    )
    assert code == 1
    kept = _current(session, competition)
    assert kept.model_artifact_id == artifact_id
    assert kept.superseded_at is None
    assert len(list(tmp_path.glob("*.pkl"))) == pickle_count


def test_cli_res_imp_004_failed_fit_keeps_the_published_artifact(
    session: Session,
    migrated_database: str,
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """CLI-RES-IMP-004. A failed fit leaves the published artifact current.

    FR-RES-IMP-008. NFR-REL-FIT-002.
    """
    competition = _competition()
    frames = _frames()
    assert (
        _run(monkeypatch, migrated_database, tmp_path, FakeResultsSource(frames)) == 0
    )
    artifact_id = _current(session, competition).model_artifact_id
    broken = _copy(frames)
    broken["2024-2025"].loc["2024-08-17-arsenal-chelsea", "goals_home"] = -1

    code = _run(monkeypatch, migrated_database, tmp_path, FakeResultsSource(broken))
    assert code == 1
    current = _current(session, competition)
    assert current.model_artifact_id == artifact_id
    assert current.superseded_at is None


def test_cli_res_imp_005_failed_download_keeps_unchanged_scores(
    session: Session,
    migrated_database: str,
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
    caplog: pytest.LogCaptureFixture,
) -> None:
    """CLI-RES-IMP-005. One failed download is logged and the other seasons stay.

    The collected seasons are unchanged, so the exit code follows CLI-RES-IMP-001.
    NFR-REL-RES-003.
    """
    competition = _competition()
    frames = _frames()
    assert (
        _run(monkeypatch, migrated_database, tmp_path, FakeResultsSource(frames)) == 0
    )
    before_matches = _match_identity(session, competition)
    before_documents = _assert_current_hashes(session, competition, frames)
    artifact_id = _current(session, competition).model_artifact_id
    source = FakeResultsSource(frames, failing={"2026-2027"})

    with caplog.at_level(logging.ERROR):
        code = _run(monkeypatch, migrated_database, tmp_path, source)
    assert code == 0
    assert ("ENG Premier League", "2024-2025") in source.calls
    assert ("ENG Premier League", "2025-2026") in source.calls
    assert ("ENG Premier League", "2026-2027") in source.calls
    _assert_download_logged(caplog, "2026-2027")
    assert _match_identity(session, competition) == before_matches
    assert _assert_current_hashes(session, competition, frames) == before_documents
    assert _current(session, competition).model_artifact_id == artifact_id


def test_cli_res_imp_005_failed_download_still_publishes_a_change(
    session: Session,
    migrated_database: str,
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
    caplog: pytest.LogCaptureFixture,
) -> None:
    """CLI-RES-IMP-005. A failed season stays, and a changed season still publishes.

    The exit code follows CLI-RES-IMP-002. NFR-REL-RES-003.
    """
    competition = _competition()
    frames = _frames()
    assert (
        _run(monkeypatch, migrated_database, tmp_path, FakeResultsSource(frames)) == 0
    )
    previous_id = _current(session, competition).model_artifact_id
    previous_documents = _assert_current_hashes(session, competition, frames)
    updated = _copy(frames)
    updated["2024-2025"].loc["2024-08-17-arsenal-chelsea", "goals_home"] = 5
    source = FakeResultsSource(updated, failing={"2025-2026"})

    with caplog.at_level(logging.ERROR):
        code = _run(monkeypatch, migrated_database, tmp_path, source)
    assert code == 0
    _assert_download_logged(caplog, "2025-2026")
    assert ("ENG Premier League", "2026-2027") in source.calls
    documents = _assert_current_hashes(session, competition, updated, skipped={2025})
    assert documents[2024] != previous_documents[2024]
    assert documents[2025] == previous_documents[2025]
    _assert_matches(session, competition, updated, skipped_seasons={2025})
    _assert_matches(session, competition, frames, skipped_seasons={2024, 2026})
    assert _current(session, competition).model_artifact_id != previous_id


class FakeResultsSource:
    """In-memory ResultsSource. A named season raises instead of downloading."""

    def __init__(
        self,
        seasons: dict[str, pd.DataFrame],
        failing: set[str] | None = None,
    ) -> None:
        self._seasons = seasons
        self._failing = failing or set()
        self.calls: list[tuple[str, str]] = []

    def fetch_season(self, competition_name: str, season_name: str) -> pd.DataFrame:
        self.calls.append((competition_name, season_name))
        if season_name in self._failing:
            raise SeasonDownloadError(
                f"Could not download {competition_name} {season_name}."
            )
        frame = self._seasons.get(season_name)
        if frame is None:
            return _empty_frame()
        return frame.copy()


def _run(
    monkeypatch: pytest.MonkeyPatch,
    database_url: str,
    artifact_dir: Path,
    source: FakeResultsSource,
) -> int:
    monkeypatch.setenv("DATABASE_URL", database_url)
    monkeypatch.setenv("ARTIFACT_DIR", str(artifact_dir))
    get_settings.cache_clear()
    _engine.cache_clear()
    try:
        return main(["import"], source=source)
    finally:
        get_settings.cache_clear()
        _engine.cache_clear()


def _competition() -> CompetitionSettings:
    return load_competitions(ROOT / "config" / "competitions.yml").competitions[0]


def _frames() -> dict[str, pd.DataFrame]:
    document = json.loads(RESULTS.read_text(encoding="utf-8"))
    frames: dict[str, pd.DataFrame] = {}
    for season_name, rows in document["seasons"].items():
        frame = pd.DataFrame(rows)
        frames[season_name] = frame.set_index("fixture_key")
    return frames


def _copy(frames: dict[str, pd.DataFrame]) -> dict[str, pd.DataFrame]:
    return {season_name: frame.copy() for season_name, frame in frames.items()}


def _unfinished() -> dict[str, pd.DataFrame]:
    frame = pd.DataFrame(
        [
            {
                "date": "2024-08-17",
                "team_home": "Arsenal",
                "team_away": "Chelsea",
                "goals_home": None,
                "goals_away": 1,
            }
        ],
        index=pd.Index(["pending"], name="fixture_key"),
    )
    return {"2024-2025": frame}


def _empty_frame() -> pd.DataFrame:
    return pd.DataFrame(
        columns=["date", "team_home", "team_away", "goals_home", "goals_away"]
    )


def _expected_calls(competition: CompetitionSettings) -> list[tuple[str, str]]:
    return [(competition.name, season_name) for season_name in competition.seasons]


def _finished_count(frames: dict[str, pd.DataFrame]) -> int:
    return sum(len(finished_scores(frame)) for frame in frames.values())


def _expected_match(row: pd.Series) -> tuple[str, str, date, int, int]:
    return (
        str(row["team_home"]),
        str(row["team_away"]),
        date.fromisoformat(str(row["date"])[:10]),
        int(row["goals_home"]),
        int(row["goals_away"]),
    )


def _finished_index(frame: pd.DataFrame) -> dict[str, tuple[str, str, date, int, int]]:
    expected: dict[str, tuple[str, str, date, int, int]] = {}
    for key, row in frame.iterrows():
        if pd.isna(row["goals_home"]) or pd.isna(row["goals_away"]):
            continue
        expected[str(key)] = _expected_match(row)
    return expected


def _refresh(session: Session) -> None:
    """Reload rows written by the import command's own session."""
    session.expire_all()


def _assert_matches(
    session: Session,
    competition: CompetitionSettings,
    frames: dict[str, pd.DataFrame],
    skipped_seasons: set[int] | None = None,
) -> None:
    _refresh(session)
    skipped = skipped_seasons or set()
    for season_name, season_id in zip(
        competition.seasons,
        competition.season_ids(),
        strict=True,
    ):
        if season_id in skipped:
            continue
        frame = frames.get(season_name, _empty_frame())
        expected = _finished_index(frame)
        actual: dict[str, tuple[str, str, date, int, int]] = {}
        for match in finished_matches(session, competition.competition_id, [season_id]):
            home = get_team(session, match.home_team_id)
            away = get_team(session, match.away_team_id)
            assert home is not None
            assert away is not None
            actual[match.fixture_key] = (
                home.name,
                away.name,
                match.match_date,
                match.goals_home,
                match.goals_away,
            )
        assert actual == expected


def _assert_one_club_per_name(
    session: Session,
    competition: CompetitionSettings,
) -> None:
    _refresh(session)
    seen: dict[str, int] = {}
    for season_id in competition.season_ids():
        for match in finished_matches(session, competition.competition_id, [season_id]):
            for team_id in (match.home_team_id, match.away_team_id):
                team = get_team(session, team_id)
                assert team is not None
                previous = seen.setdefault(team.name, team.team_id)
                assert previous == team.team_id


def _assert_current_hashes(
    session: Session,
    competition: CompetitionSettings,
    frames: dict[str, pd.DataFrame],
    skipped: set[int] | None = None,
) -> dict[int, int]:
    _refresh(session)
    ignored = skipped or set()
    documents: dict[int, int] = {}
    for season_name, season_id in zip(
        competition.seasons,
        competition.season_ids(),
        strict=True,
    ):
        document = current_raw_document(
            session,
            competition.competition_id,
            season_id,
        )
        assert document is not None
        assert document.superseded_at is None
        if season_id not in ignored:
            frame = frames.get(season_name, _empty_frame())
            assert document.content_hash == season_content_hash(finished_scores(frame))
        documents[season_id] = document.raw_document_id
    return documents


def _match_identity(
    session: Session,
    competition: CompetitionSettings,
) -> list[tuple[int, str, int, int]]:
    _refresh(session)
    rows: list[tuple[int, str, int, int]] = []
    for season_id in competition.season_ids():
        for match in finished_matches(session, competition.competition_id, [season_id]):
            rows.append(
                (match.match_id, match.fixture_key, match.goals_home, match.goals_away)
            )
    return rows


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


def _assert_luton_played_four(session: Session, model_artifact_id: int) -> None:
    _refresh(session)
    played = {
        _require_team_name(session, rating.team_id): rating.matches_played
        for rating in ratings_for_artifact(session, model_artifact_id)
    }
    assert played["Luton"] == 4
    assert sum(count >= 5 for count in played.values()) >= 6


def _require_team_name(session: Session, team_id: int) -> str:
    team = get_team(session, team_id)
    assert team is not None
    return team.name


def _assert_download_logged(caplog: pytest.LogCaptureFixture, season_name: str) -> None:
    matches = [
        record
        for record in caplog.records
        if record.levelno >= logging.ERROR and season_name in record.getMessage()
    ]
    assert matches
    assert "download failed" in matches[0].getMessage()
    assert matches[0].exc_info is not None
