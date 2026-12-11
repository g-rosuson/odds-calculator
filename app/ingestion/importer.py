"""Collect finished scores, and fit ratings from scores already stored."""

import hashlib
import json
import logging
from collections.abc import Sequence
from dataclasses import dataclass
from datetime import UTC, date, datetime
from pathlib import Path
from typing import Any

import pandas as pd
from sqlalchemy.orm import Session

from app.config import CompetitionSettings
from app.data.repositories import (
    NewMatch,
    NewRawDocument,
    add_competition,
    add_raw_document,
    add_season,
    current_artifact,
    current_raw_document,
    delete_season_matches_except,
    get_competition,
    get_season,
    supersede_raw_document,
    team_by_name,
    upsert_match,
)
from app.ingestion.footballdata_client import ResultsSource, SeasonDownloadError
from app.predictions.dixon_coles import (
    FitFailedError,
    NoFinishedMatchesError,
    publish_ratings,
)

logger = logging.getLogger(__name__)

_SCORE_COLUMNS = ("date", "team_home", "team_away", "goals_home", "goals_away")


@dataclass(frozen=True)
class FinishedScore:
    """One finished match taken from a downloaded season."""

    fixture_key: str
    match_date: date
    team_home: str
    team_away: str
    goals_home: int
    goals_away: int


@dataclass(frozen=True)
class ImportResult:
    """Whether the command finished with current ratings.

    Success is false when a required fit had no finished matches or failed.
    Import and recalculate both return this result.
    """

    succeeded: bool


def import_scores(
    session: Session,
    competitions: Sequence[CompetitionSettings],
    artifact_dir: Path,
    source: ResultsSource,
) -> ImportResult:
    """Collect each configured season, then fit when scores changed or none exist."""
    failed = False
    for competition in competitions:
        changed = _collect_competition(session, competition, source)
        artifact = current_artifact(
            session,
            competition.competition_id,
            competition.model_version,
        )
        if not changed and artifact is not None:
            continue
        if not _publish_stored_ratings(session, competition, artifact_dir):
            failed = True
    return ImportResult(succeeded=not failed)


def recalculate_ratings(
    session: Session,
    competitions: Sequence[CompetitionSettings],
    artifact_dir: Path,
) -> ImportResult:
    """Fit from the finished matches already stored. Does not download scores."""
    failed = False
    for competition in competitions:
        if not _publish_stored_ratings(session, competition, artifact_dir):
            failed = True
    return ImportResult(succeeded=not failed)


def _publish_stored_ratings(
    session: Session,
    competition: CompetitionSettings,
    artifact_dir: Path,
) -> bool:
    """Publish ratings from stored matches. False when none exist or the fit fails."""
    try:
        publish_ratings(session, competition, artifact_dir)
    except (NoFinishedMatchesError, FitFailedError):
        return False
    return True


def finished_scores(frame: pd.DataFrame) -> list[FinishedScore]:
    """Keep rows that have both scores. The frame index is the fixture key."""
    if frame.empty:
        return []
    missing = [name for name in _SCORE_COLUMNS if name not in frame.columns]
    if missing:
        joined = ", ".join(missing)
        raise ValueError(f"Score frame is missing {joined}.")
    rows: list[FinishedScore] = []
    for fixture_key, row in frame.iterrows():
        goals_home = _goals(row["goals_home"])
        goals_away = _goals(row["goals_away"])
        if goals_home is None or goals_away is None:
            continue
        team_home = str(row["team_home"]).strip()
        team_away = str(row["team_away"]).strip()
        if not team_home or not team_away:
            continue
        rows.append(
            FinishedScore(
                fixture_key=str(fixture_key),
                match_date=_match_date(row["date"]),
                team_home=team_home,
                team_away=team_away,
                goals_home=goals_home,
                goals_away=goals_away,
            )
        )
    rows.sort(key=lambda row: row.fixture_key)
    return rows


def season_content_hash(rows: Sequence[FinishedScore]) -> str:
    """SHA-256 of the canonical score JSON, sorted by fixture key."""
    encoded = json.dumps(
        score_payload(rows),
        separators=(",", ":"),
        ensure_ascii=False,
        sort_keys=True,
    )
    return hashlib.sha256(encoded.encode("utf-8")).hexdigest()


def score_payload(rows: Sequence[FinishedScore]) -> list[dict[str, Any]]:
    """Canonical rows for the hash and the stored raw document."""
    return [
        {
            "fixture_key": row.fixture_key,
            "date": row.match_date.isoformat(),
            "team_home": row.team_home,
            "team_away": row.team_away,
            "goals_home": row.goals_home,
            "goals_away": row.goals_away,
        }
        for row in sorted(rows, key=lambda row: row.fixture_key)
    ]


def _collect_competition(
    session: Session,
    competition: CompetitionSettings,
    source: ResultsSource,
) -> bool:
    changed = False
    for season_name, season_id in zip(
        competition.seasons,
        competition.season_ids(),
        strict=True,
    ):
        try:
            frame = source.fetch_season(competition.name, season_name)
        except SeasonDownloadError:
            # One season must not stop the others. Its stored scores stay.
            logger.exception(
                "Season download failed for competition %s season %s",
                competition.competition_id,
                season_name,
            )
            continue
        _ensure_competition(session, competition)
        _ensure_season(session, competition.competition_id, season_id, season_name)
        if _store_season_if_changed(session, competition, season_id, frame):
            changed = True
        # Commit this season before the next download. A later failure keeps it.
        session.commit()
    return changed


def _store_season_if_changed(
    session: Session,
    competition: CompetitionSettings,
    season_id: int,
    frame: pd.DataFrame,
) -> bool:
    rows = finished_scores(frame)
    payload = score_payload(rows)
    digest = season_content_hash(rows)
    current = current_raw_document(session, competition.competition_id, season_id)
    if current is not None and current.content_hash == digest:
        return False
    imported_at = datetime.now(UTC)
    if current is not None:
        supersede_raw_document(session, current.raw_document_id, imported_at)
    document = add_raw_document(
        session,
        NewRawDocument(
            competition_id=competition.competition_id,
            season_id=season_id,
            content_hash=digest,
            payload=payload,
            imported_at=imported_at,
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
    delete_season_matches_except(
        session,
        competition.competition_id,
        season_id,
        [row.fixture_key for row in rows],
    )
    return True


def _ensure_competition(session: Session, competition: CompetitionSettings) -> None:
    if get_competition(session, competition.competition_id) is None:
        add_competition(session, competition.competition_id, competition.name)


def _ensure_season(
    session: Session,
    competition_id: int,
    season_id: int,
    season_name: str,
) -> None:
    if get_season(session, competition_id, season_id) is None:
        add_season(session, competition_id, season_id, season_name)


def _goals(value: object) -> int | None:
    if _is_missing(value):
        return None
    if isinstance(value, bool):
        raise TypeError(f"Score {value!r} is not a number.")
    if isinstance(value, int):
        return value
    if isinstance(value, float):
        if not value.is_integer():
            raise TypeError(f"Score {value!r} is not a whole number.")
        return int(value)
    if isinstance(value, str):
        return int(value)
    item = getattr(value, "item", None)
    if callable(item):
        return _goals(item())
    raise TypeError(f"Score {value!r} is not a number.")


def _is_missing(value: object) -> bool:
    if value is None:
        return True
    if isinstance(value, str) and not value.strip():
        return True
    return bool(pd.isna(value))


def _match_date(value: object) -> date:
    if isinstance(value, datetime):
        return value.date()
    if isinstance(value, date):
        return value
    if isinstance(value, str):
        return date.fromisoformat(value[:10])
    raise TypeError(f"Match date {value!r} is not a date.")
