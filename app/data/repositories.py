"""Queries for scores, clubs, and published ratings."""

from collections.abc import Sequence
from dataclasses import dataclass
from datetime import date, datetime
from typing import Any

from sqlalchemy import delete, select
from sqlalchemy.orm import Session

from app.data.models import (
    Competition,
    Match,
    ModelArtifact,
    RawDocument,
    Season,
    Team,
    TeamRating,
)


@dataclass(frozen=True)
class NewRawDocument:
    """A downloaded season payload to store."""

    competition_id: int
    season_id: int
    content_hash: str
    payload: list[dict[str, Any]]
    imported_at: datetime


@dataclass(frozen=True)
class NewMatch:
    """A finished match to insert or update."""

    fixture_key: str
    competition_id: int
    season_id: int
    home_team_id: int
    away_team_id: int
    match_date: date
    goals_home: int
    goals_away: int
    raw_document_id: int


@dataclass(frozen=True)
class NewArtifact:
    """A published fit to store as the current artifact."""

    model_version: str
    competition_id: int
    home_advantage: float | None
    rho: float | None
    xi: float
    seasons: list[str]
    match_count: int
    file_path: str
    training_hash: str
    log_likelihood: float | None
    aic: float | None
    fitted_at: datetime


@dataclass(frozen=True)
class NewTeamRating:
    """Attack and defence for one club on an artifact."""

    team_id: int
    attack: float
    defence: float
    matches_played: int


def get_competition(session: Session, competition_id: int) -> Competition | None:
    """Return the competition, or None when it is not stored."""
    return session.get(Competition, competition_id)


def add_competition(session: Session, competition_id: int, name: str) -> Competition:
    """Insert a competition."""
    competition = Competition(competition_id=competition_id, name=name)
    session.add(competition)
    session.flush()
    return competition


def get_season(session: Session, competition_id: int, season_id: int) -> Season | None:
    """Return the season, or None when it is not stored."""
    return session.get(Season, (competition_id, season_id))


def add_season(
    session: Session, competition_id: int, season_id: int, season_name: str
) -> Season:
    """Insert a season. season_id is the start year."""
    season = Season(
        competition_id=competition_id,
        season_id=season_id,
        season_name=season_name,
    )
    session.add(season)
    session.flush()
    return season


def get_team(session: Session, team_id: int) -> Team | None:
    """Return the club, or None when it is not stored."""
    return session.get(Team, team_id)


def team_by_name(session: Session, name: str) -> Team:
    """Return the club with this name, creating it when it is new."""
    team = session.scalar(select(Team).where(Team.name == name))
    if team is not None:
        return team
    team = Team(name=name)
    session.add(team)
    session.flush()
    return team


def current_raw_document(
    session: Session, competition_id: int, season_id: int
) -> RawDocument | None:
    """Return the season's current raw document."""
    return session.scalar(
        select(RawDocument).where(
            RawDocument.competition_id == competition_id,
            RawDocument.season_id == season_id,
            RawDocument.superseded_at.is_(None),
        )
    )


def add_raw_document(session: Session, document: NewRawDocument) -> RawDocument:
    """Insert a raw document. The caller supersedes the previous current row first."""
    row = RawDocument(
        competition_id=document.competition_id,
        season_id=document.season_id,
        content_hash=document.content_hash,
        payload=document.payload,
        imported_at=document.imported_at,
    )
    session.add(row)
    session.flush()
    return row


def supersede_raw_document(
    session: Session, raw_document_id: int, superseded_at: datetime
) -> None:
    """Mark a raw document as no longer current."""
    document = session.get(RawDocument, raw_document_id)
    if document is None:
        raise LookupError(f"Raw document {raw_document_id} is not stored.")
    document.superseded_at = superseded_at
    session.flush()


def delete_season_matches_except(
    session: Session,
    competition_id: int,
    season_id: int,
    fixture_keys: Sequence[str],
) -> None:
    """Remove season matches whose fixture key is not in the new scores."""
    statement = delete(Match).where(
        Match.competition_id == competition_id,
        Match.season_id == season_id,
    )
    if fixture_keys:
        statement = statement.where(Match.fixture_key.not_in(list(fixture_keys)))
    session.execute(statement)
    session.flush()


def upsert_match(session: Session, match: NewMatch) -> Match:
    """Insert a match or update the stored row with this fixture key."""
    row = session.scalar(select(Match).where(Match.fixture_key == match.fixture_key))
    if row is None:
        row = Match(fixture_key=match.fixture_key)
        session.add(row)
    row.competition_id = match.competition_id
    row.season_id = match.season_id
    row.home_team_id = match.home_team_id
    row.away_team_id = match.away_team_id
    row.match_date = match.match_date
    row.goals_home = match.goals_home
    row.goals_away = match.goals_away
    row.raw_document_id = match.raw_document_id
    session.flush()
    return row


def finished_matches(
    session: Session,
    competition_id: int,
    season_ids: Sequence[int],
    *,
    before: date | None = None,
) -> list[Match]:
    """Return stored matches for those seasons, excluding a date when before is set."""
    if not season_ids:
        return []
    statement = select(Match).where(
        Match.competition_id == competition_id,
        Match.season_id.in_(season_ids),
    )
    if before is not None:
        statement = statement.where(Match.match_date < before)
    statement = statement.order_by(Match.match_date, Match.fixture_key)
    return list(session.scalars(statement))


def current_artifact(
    session: Session, competition_id: int, model_version: str
) -> ModelArtifact | None:
    """Return the current artifact for a competition and model version."""
    return session.scalar(
        select(ModelArtifact).where(
            ModelArtifact.competition_id == competition_id,
            ModelArtifact.model_version == model_version,
            ModelArtifact.superseded_at.is_(None),
        )
    )


def add_artifact(session: Session, artifact: NewArtifact) -> ModelArtifact:
    """Insert an artifact. The caller supersedes the previous current row first."""
    row = ModelArtifact(
        model_version=artifact.model_version,
        competition_id=artifact.competition_id,
        home_advantage=artifact.home_advantage,
        rho=artifact.rho,
        xi=artifact.xi,
        seasons=list(artifact.seasons),
        match_count=artifact.match_count,
        file_path=artifact.file_path,
        training_hash=artifact.training_hash,
        log_likelihood=artifact.log_likelihood,
        aic=artifact.aic,
        fitted_at=artifact.fitted_at,
    )
    session.add(row)
    session.flush()
    return row


def supersede_artifact(
    session: Session, model_artifact_id: int, superseded_at: datetime
) -> None:
    """Mark an artifact as no longer current."""
    artifact = session.get(ModelArtifact, model_artifact_id)
    if artifact is None:
        raise LookupError(f"Model artifact {model_artifact_id} is not stored.")
    artifact.superseded_at = superseded_at
    session.flush()


def add_team_ratings(
    session: Session, model_artifact_id: int, ratings: Sequence[NewTeamRating]
) -> list[TeamRating]:
    """Insert one rating row per club for an artifact."""
    rows = [
        TeamRating(
            model_artifact_id=model_artifact_id,
            team_id=rating.team_id,
            attack=rating.attack,
            defence=rating.defence,
            matches_played=rating.matches_played,
        )
        for rating in ratings
    ]
    session.add_all(rows)
    session.flush()
    return rows


def ratings_for_artifact(session: Session, model_artifact_id: int) -> list[TeamRating]:
    """Return the club ratings stored for an artifact."""
    statement = (
        select(TeamRating)
        .where(TeamRating.model_artifact_id == model_artifact_id)
        .order_by(TeamRating.team_id)
    )
    return list(session.scalars(statement))
