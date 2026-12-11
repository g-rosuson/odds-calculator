"""SQLAlchemy models for scores, clubs, and published ratings."""

from datetime import date, datetime
from typing import Any

from sqlalchemy import (
    DateTime,
    Double,
    ForeignKey,
    ForeignKeyConstraint,
    Identity,
    Index,
    MetaData,
    Text,
    text,
)
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column

NAMING_CONVENTION = {
    "ix": "ix_%(column_0_label)s",
    "uq": "uq_%(table_name)s_%(column_0_name)s",
    "ck": "ck_%(table_name)s_%(constraint_name)s",
    "fk": "fk_%(table_name)s_%(column_0_name)s_%(referred_table_name)s",
    "pk": "pk_%(table_name)s",
}


class Base(DeclarativeBase):
    """Declarative base for the scores and ratings tables."""

    metadata = MetaData(naming_convention=NAMING_CONVENTION)


class Competition(Base):
    """A competition whose scores and ratings are stored."""

    __tablename__ = "competition"

    competition_id: Mapped[int] = mapped_column(primary_key=True)
    name: Mapped[str] = mapped_column(Text, unique=True)


class Season(Base):
    """A competition season. season_id is the start year."""

    __tablename__ = "season"

    competition_id: Mapped[int] = mapped_column(
        ForeignKey("competition.competition_id"),
        primary_key=True,
    )
    season_id: Mapped[int] = mapped_column(primary_key=True)
    season_name: Mapped[str] = mapped_column(Text)


class Team(Base):
    """A club, recognised by name."""

    __tablename__ = "team"

    team_id: Mapped[int] = mapped_column(Identity(), primary_key=True)
    name: Mapped[str] = mapped_column(Text, unique=True)


class RawDocument(Base):
    """One downloaded season payload. One current row per season."""

    __tablename__ = "raw_document"
    __table_args__ = (
        ForeignKeyConstraint(
            ["competition_id", "season_id"],
            ["season.competition_id", "season.season_id"],
            name="fk_raw_document_season",
        ),
        Index(
            "uq_raw_document_current_season",
            "competition_id",
            "season_id",
            unique=True,
            postgresql_where=text("superseded_at IS NULL"),
        ),
    )

    raw_document_id: Mapped[int] = mapped_column(Identity(), primary_key=True)
    competition_id: Mapped[int]
    season_id: Mapped[int]
    content_hash: Mapped[str] = mapped_column(Text)
    payload: Mapped[list[dict[str, Any]]] = mapped_column(JSONB)
    imported_at: Mapped[datetime] = mapped_column(DateTime(timezone=True))
    superseded_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))


class Match(Base):
    """A finished match. fixture_key is the imported row identity."""

    __tablename__ = "match"
    __table_args__ = (
        ForeignKeyConstraint(
            ["competition_id", "season_id"],
            ["season.competition_id", "season.season_id"],
            name="fk_match_season",
        ),
        Index("ix_match_season", "competition_id", "season_id"),
    )

    match_id: Mapped[int] = mapped_column(Identity(), primary_key=True)
    fixture_key: Mapped[str] = mapped_column(Text, unique=True)
    competition_id: Mapped[int]
    season_id: Mapped[int]
    home_team_id: Mapped[int] = mapped_column(ForeignKey("team.team_id"))
    away_team_id: Mapped[int] = mapped_column(ForeignKey("team.team_id"))
    match_date: Mapped[date]
    goals_home: Mapped[int]
    goals_away: Mapped[int]
    raw_document_id: Mapped[int] = mapped_column(
        ForeignKey("raw_document.raw_document_id")
    )


class ModelArtifact(Base):
    """A published fit. One current row per competition and model version."""

    __tablename__ = "model_artifact"
    __table_args__ = (
        Index(
            "uq_model_artifact_current",
            "competition_id",
            "model_version",
            unique=True,
            postgresql_where=text("superseded_at IS NULL"),
        ),
    )

    model_artifact_id: Mapped[int] = mapped_column(Identity(), primary_key=True)
    model_version: Mapped[str] = mapped_column(Text)
    competition_id: Mapped[int] = mapped_column(
        ForeignKey("competition.competition_id")
    )
    home_advantage: Mapped[float | None] = mapped_column(Double)
    rho: Mapped[float | None] = mapped_column(Double)
    xi: Mapped[float] = mapped_column(Double)
    seasons: Mapped[list[str]] = mapped_column(JSONB)
    match_count: Mapped[int]
    file_path: Mapped[str] = mapped_column(Text)
    training_hash: Mapped[str] = mapped_column(Text)
    log_likelihood: Mapped[float | None] = mapped_column(Double)
    aic: Mapped[float | None] = mapped_column(Double)
    fitted_at: Mapped[datetime] = mapped_column(DateTime(timezone=True))
    superseded_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))


class TeamRating(Base):
    """Attack and defence for one club on one artifact."""

    __tablename__ = "team_rating"

    model_artifact_id: Mapped[int] = mapped_column(
        ForeignKey("model_artifact.model_artifact_id"),
        primary_key=True,
    )
    team_id: Mapped[int] = mapped_column(ForeignKey("team.team_id"), primary_key=True)
    attack: Mapped[float] = mapped_column(Double)
    defence: Mapped[float] = mapped_column(Double)
    matches_played: Mapped[int]
