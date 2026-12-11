"""Postgres session for schema and repository tests."""

import os
from collections.abc import Iterator
from pathlib import Path

import pytest
from alembic import command
from alembic.config import Config
from sqlalchemy import create_engine, text
from sqlalchemy.orm import Session

from app.config import get_settings
from app.data.database import _engine

ROOT = Path(__file__).resolve().parents[2]
DEFAULT_URL = "postgresql+psycopg://odds:odds@localhost:5432/odds"
TRUNCATE = """
TRUNCATE TABLE
    team_rating,
    model_artifact,
    match,
    raw_document,
    team,
    season,
    competition
RESTART IDENTITY CASCADE
"""


@pytest.fixture(scope="session")
def database_url() -> str:
    return os.environ.get("DATABASE_URL", DEFAULT_URL)


@pytest.fixture(scope="session")
def migrated_database(database_url: str) -> Iterator[str]:
    """Apply the scores and ratings migration to the Compose database."""
    os.environ["DATABASE_URL"] = database_url
    get_settings.cache_clear()
    _engine.cache_clear()
    config = Config(str(ROOT / "alembic.ini"))
    command.upgrade(config, "head")
    command.upgrade(config, "head")
    command.check(config)
    yield database_url
    _engine.cache_clear()
    get_settings.cache_clear()


@pytest.fixture
def session(migrated_database: str) -> Iterator[Session]:
    engine = create_engine(migrated_database)
    with Session(engine) as bound:
        yield bound
        bound.rollback()
        bound.execute(text(TRUNCATE))
        bound.commit()
    engine.dispose()
