"""ADR-0004 tables exist after alembic upgrade head."""

from collections.abc import Iterator
from datetime import UTC, date, datetime

import pytest
from sqlalchemy import Engine, create_engine, inspect, text
from sqlalchemy.engine import Inspector
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.data.models import Match, Team
from app.data.repositories import (
    NewArtifact,
    NewRawDocument,
    NewTeamRating,
    add_artifact,
    add_competition,
    add_raw_document,
    add_season,
    add_team_ratings,
    team_by_name,
)

pytestmark = pytest.mark.postgres

EXPECTED_COLUMNS = {
    "competition": {"competition_id", "name"},
    "season": {"competition_id", "season_id", "season_name"},
    "team": {"team_id", "name"},
    "match": {
        "match_id",
        "fixture_key",
        "competition_id",
        "season_id",
        "home_team_id",
        "away_team_id",
        "match_date",
        "goals_home",
        "goals_away",
        "raw_document_id",
    },
    "raw_document": {
        "raw_document_id",
        "competition_id",
        "season_id",
        "content_hash",
        "payload",
        "imported_at",
        "superseded_at",
    },
    "model_artifact": {
        "model_artifact_id",
        "model_version",
        "competition_id",
        "home_advantage",
        "rho",
        "xi",
        "seasons",
        "match_count",
        "file_path",
        "training_hash",
        "log_likelihood",
        "aic",
        "fitted_at",
        "superseded_at",
    },
    "team_rating": {
        "model_artifact_id",
        "team_id",
        "attack",
        "defence",
        "matches_played",
    },
}

IDENTITY_COLUMNS = {
    "team": "team_id",
    "match": "match_id",
    "raw_document": "raw_document_id",
    "model_artifact": "model_artifact_id",
}

NULLABLE_COLUMNS = {
    "competition": set(),
    "season": set(),
    "team": set(),
    "match": set(),
    "raw_document": {"superseded_at"},
    "model_artifact": {
        "home_advantage",
        "rho",
        "log_likelihood",
        "aic",
        "superseded_at",
    },
    "team_rating": set(),
}

FOREIGN_KEYS = {
    "season": {"competition"},
    "raw_document": {"season"},
    "match": {"season", "team", "raw_document"},
    "model_artifact": {"competition"},
    "team_rating": {"model_artifact", "team"},
}


@pytest.fixture
def engine(migrated_database: str) -> Iterator[Engine]:
    bound = create_engine(migrated_database)
    yield bound
    bound.dispose()


def test_adr_0004_upgrade_creates_the_scores_and_ratings_tables(
    engine: Engine,
) -> None:
    """ADR-0004. Postgres 16 holds the scores, clubs, and ratings tables."""
    with engine.connect() as connection:
        version = connection.execute(text("SHOW server_version")).scalar_one()
    assert str(version).startswith("16.")

    inspector = inspect(engine)
    tables = set(inspector.get_table_names()) - {"alembic_version"}
    assert tables == set(EXPECTED_COLUMNS)
    for table, columns in EXPECTED_COLUMNS.items():
        actual = {column["name"] for column in inspector.get_columns(table)}
        assert actual == columns
        for column in inspector.get_columns(table):
            assert column["nullable"] == (column["name"] in NULLABLE_COLUMNS[table])

    for table, column_name in IDENTITY_COLUMNS.items():
        column = _column(inspector, table, column_name)
        assert column.get("identity") is not None
    assert _column(inspector, "competition", "competition_id").get("identity") is None
    assert _column(inspector, "season", "season_id").get("identity") is None

    for table, referred in FOREIGN_KEYS.items():
        actual = {key["referred_table"] for key in inspector.get_foreign_keys(table)}
        assert actual == referred

    assert ("name",) in _unique_columns(inspector, "competition")
    assert ("name",) in _unique_columns(inspector, "team")
    assert ("fixture_key",) in _unique_columns(inspector, "match")
    primary_key = inspector.get_pk_constraint("team_rating")["constrained_columns"]
    assert set(primary_key) == {"model_artifact_id", "team_id"}


def test_adr_0004_one_current_raw_document_per_season(session: Session) -> None:
    """ADR-0004. A second current raw document for a season is rejected."""
    _season(session)
    add_raw_document(session, _document())
    with pytest.raises(IntegrityError):
        add_raw_document(session, _document(content_hash="b" * 64))
    session.rollback()


def test_adr_0004_one_current_artifact_per_competition_and_version(
    session: Session,
) -> None:
    """ADR-0004. A second current artifact for one version is rejected."""
    _season(session)
    add_artifact(session, _artifact())
    with pytest.raises(IntegrityError):
        add_artifact(session, _artifact(training_hash="b" * 64))
    session.rollback()


def test_adr_0004_another_model_version_may_be_current(session: Session) -> None:
    """ADR-0004. The current-artifact rule is per competition and version."""
    _season(session)
    first = add_artifact(session, _artifact())
    second = add_artifact(session, _artifact(model_version="dixon-coles-v2"))
    assert first.model_artifact_id != second.model_artifact_id


def test_adr_0004_club_names_are_unique(session: Session) -> None:
    """ADR-0004. Team.name is unique."""
    team_by_name(session, "Arsenal")
    session.add(Team(name="Arsenal"))
    with pytest.raises(IntegrityError):
        session.flush()
    session.rollback()


def test_adr_0004_fixture_keys_are_unique(session: Session) -> None:
    """ADR-0004. Match.fixture_key is unique."""
    _season(session)
    document = add_raw_document(session, _document())
    home = team_by_name(session, "Arsenal")
    away = team_by_name(session, "Chelsea")
    _add_match(session, "fx-1", home.team_id, away.team_id, document.raw_document_id)
    _add_match(session, "fx-1", home.team_id, away.team_id, document.raw_document_id)
    with pytest.raises(IntegrityError):
        session.flush()
    session.rollback()


def test_adr_0004_ratings_are_unique_per_artifact_and_club(session: Session) -> None:
    """ADR-0004. TeamRating is unique on artifact and club."""
    _season(session)
    club = team_by_name(session, "Arsenal")
    stored = add_artifact(session, _artifact())
    rating = [NewTeamRating(club.team_id, 1.25, 0.5, 6)]
    add_team_ratings(session, stored.model_artifact_id, rating)
    with pytest.raises(IntegrityError):
        add_team_ratings(session, stored.model_artifact_id, rating)
    session.rollback()


def test_partial_unique_indexes_cover_current_rows(engine: Engine) -> None:
    """ADR-0004. Only a row with superseded_at unset counts as current."""
    with engine.connect() as connection:
        definitions = {
            row.indexname: row.indexdef
            for row in connection.execute(
                text(
                    "SELECT indexname, indexdef FROM pg_indexes "
                    "WHERE schemaname = 'public'"
                )
            )
        }
    raw_index = definitions["uq_raw_document_current_season"]
    artifact_index = definitions["uq_model_artifact_current"]
    assert "UNIQUE" in raw_index
    assert "superseded_at IS NULL" in raw_index
    assert "UNIQUE" in artifact_index
    assert "superseded_at IS NULL" in artifact_index


def _season(session: Session) -> None:
    add_competition(session, 1, "ENG Premier League")
    add_season(session, 1, 2024, "2024-2025")


def _document(content_hash: str = "a" * 64) -> NewRawDocument:
    return NewRawDocument(
        competition_id=1,
        season_id=2024,
        content_hash=content_hash,
        payload=[{"fixture_key": "fx-1"}],
        imported_at=datetime(2026, 12, 11, tzinfo=UTC),
    )


def _artifact(
    training_hash: str = "a" * 64,
    model_version: str = "dixon-coles-v1",
) -> NewArtifact:
    return NewArtifact(
        model_version=model_version,
        competition_id=1,
        home_advantage=0.25,
        rho=-0.125,
        xi=0.001,
        seasons=["2024-2025"],
        match_count=1,
        file_path="data/models/dixon-coles-v1-a.pkl",
        training_hash=training_hash,
        log_likelihood=None,
        aic=None,
        fitted_at=datetime(2026, 12, 11, tzinfo=UTC),
    )


def _add_match(
    session: Session,
    fixture_key: str,
    home_team_id: int,
    away_team_id: int,
    raw_document_id: int,
) -> None:
    session.add(
        Match(
            fixture_key=fixture_key,
            competition_id=1,
            season_id=2024,
            home_team_id=home_team_id,
            away_team_id=away_team_id,
            match_date=date(2024, 8, 17),
            goals_home=2,
            goals_away=1,
            raw_document_id=raw_document_id,
        )
    )


def _column(inspector: Inspector, table: str, name: str) -> dict[str, object]:
    columns = inspector.get_columns(table)
    return next(column for column in columns if column["name"] == name)


def _unique_columns(inspector: Inspector, table: str) -> set[tuple[str, ...]]:
    constraints = inspector.get_unique_constraints(table)
    return {tuple(constraint["column_names"]) for constraint in constraints}
