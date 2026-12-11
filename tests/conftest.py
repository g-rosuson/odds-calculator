"""Postgres session for tests that use the database."""

import os
from collections.abc import Iterator
from datetime import date
from pathlib import Path

import pandas as pd
import pytest
from alembic import command
from alembic.config import Config
from sqlalchemy import create_engine, text
from sqlalchemy.orm import Session

from app.config import CompetitionSettings, get_settings, load_competitions
from app.data.database import _engine

ROOT = Path(__file__).resolve().parents[1]
FRAME_PATH = ROOT / "tests" / "fixtures" / "dixon_coles_frame.csv"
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


def load_stored_frame() -> pd.DataFrame:
    """Return the stored finished-match frame."""
    frame = pd.read_csv(FRAME_PATH)
    frame["match_date"] = [
        date.fromisoformat(value) for value in frame["match_date"].astype(str)
    ]
    return frame


@pytest.fixture(scope="module")
def stored_frame() -> pd.DataFrame:
    return load_stored_frame()


@pytest.fixture(scope="module")
def premier_league() -> CompetitionSettings:
    document = load_competitions(ROOT / "config" / "competitions.yml")
    return document.competitions[0]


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
