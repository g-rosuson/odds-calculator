"""Engine and session factory."""

from collections.abc import Iterator
from contextlib import contextmanager
from functools import lru_cache

from sqlalchemy import Engine, create_engine
from sqlalchemy.orm import Session, sessionmaker

from app.config import Settings, get_settings


def get_engine(database_url: str | None = None) -> Engine:
    """Return the engine for a database URL, or the process settings."""
    url = database_url if database_url is not None else get_settings().database_url
    return _engine(url)


def get_session_factory(database_url: str | None = None) -> sessionmaker[Session]:
    """Return a session factory. Objects stay loaded after the caller commits."""
    return sessionmaker(bind=get_engine(database_url), expire_on_commit=False)


@contextmanager
def open_session(settings: Settings | None = None) -> Iterator[Session]:
    """Open a session and close it. The caller commits."""
    database_url = None if settings is None else settings.database_url
    session = get_session_factory(database_url)()
    try:
        yield session
    finally:
        session.close()


@lru_cache(maxsize=4)
def _engine(database_url: str) -> Engine:
    return create_engine(database_url, pool_pre_ping=True)
