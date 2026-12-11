"""Repositories own the queries for scores, clubs, and ratings."""

from datetime import UTC, date, datetime

import pytest
from sqlalchemy.orm import Session

from app.config import Settings
from app.data.database import open_session
from app.data.models import RawDocument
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
    delete_season_matches_except,
    finished_matches,
    get_competition,
    get_team,
    ratings_for_artifact,
    supersede_artifact,
    supersede_raw_document,
    team_by_name,
    upsert_match,
)

pytestmark = pytest.mark.postgres

IMPORTED_AT = datetime(2026, 12, 11, 12, 0, tzinfo=UTC)
FITTED_AT = datetime(2026, 12, 11, 13, 0, tzinfo=UTC)
SUPERSEDED_AT = datetime(2026, 12, 11, 14, 0, tzinfo=UTC)


def test_repository_does_not_commit(session: Session) -> None:
    """A repository write stays uncommitted so the use-case can commit once."""
    add_competition(session, 1, "ENG Premier League")
    session.rollback()
    assert get_competition(session, 1) is None


def test_open_session_rolls_back_when_the_caller_does_not_commit(
    migrated_database: str,
) -> None:
    settings = Settings(database_url=migrated_database)
    with open_session(settings) as session:
        add_competition(session, 41, "Temp League")
    with open_session(settings) as session:
        assert get_competition(session, 41) is None


def test_team_by_name_returns_the_same_club(session: Session) -> None:
    """ADR-0003. A club is recognised by its name."""
    first = team_by_name(session, "Arsenal")
    second = team_by_name(session, "Arsenal")
    other = team_by_name(session, "Chelsea")
    assert first.team_id == second.team_id
    assert get_team(session, first.team_id) == first
    assert other.team_id != first.team_id


def test_upsert_match_updates_the_stored_fixture(session: Session) -> None:
    """ADR-0003. A fixture key updates the stored match instead of adding one."""
    document = _document(session)
    home = team_by_name(session, "Arsenal")
    away = team_by_name(session, "Chelsea")
    created = upsert_match(
        session,
        _match(home.team_id, away.team_id, document.raw_document_id, goals_home=1),
    )
    updated = upsert_match(
        session,
        _match(home.team_id, away.team_id, document.raw_document_id, goals_home=3),
    )
    stored = finished_matches(session, 1, [2024])
    assert updated.match_id == created.match_id
    assert updated.goals_home == 3
    assert [match.fixture_key for match in stored] == ["fx-1"]


def test_current_raw_document_is_the_row_that_is_not_superseded(
    session: Session,
) -> None:
    """ADR-0004. Superseding a raw document leaves the new row current."""
    first = _document(session, content_hash="a" * 64)
    assert current_raw_document(session, 1, 2024) == first
    supersede_raw_document(session, first.raw_document_id, SUPERSEDED_AT)
    second = add_raw_document(session, _payload(content_hash="b" * 64))
    assert current_raw_document(session, 1, 2024) == second
    assert first.superseded_at == SUPERSEDED_AT


def test_missing_raw_document_cannot_be_superseded(session: Session) -> None:
    with pytest.raises(LookupError):
        supersede_raw_document(session, 999, SUPERSEDED_AT)


def test_delete_season_matches_except_keeps_the_named_fixtures(
    session: Session,
) -> None:
    """ADR-0003. A changed season drops fixtures that are no longer finished."""
    document = _document(session)
    home = team_by_name(session, "Arsenal")
    away = team_by_name(session, "Chelsea")
    upsert_match(
        session,
        _match(
            home.team_id, away.team_id, document.raw_document_id, fixture_key="keep"
        ),
    )
    upsert_match(
        session,
        _match(
            home.team_id,
            away.team_id,
            document.raw_document_id,
            fixture_key="drop",
            match_date=date(2024, 8, 18),
        ),
    )
    delete_season_matches_except(session, 1, 2024, ["keep"])
    assert [match.fixture_key for match in finished_matches(session, 1, [2024])] == [
        "keep"
    ]
    delete_season_matches_except(session, 1, 2024, [])
    assert finished_matches(session, 1, [2024]) == []


def test_finished_matches_filter_by_season_and_date(session: Session) -> None:
    """ADR-0002. An as-of read keeps matches dated before that calendar date."""
    document = _document(session)
    add_season(session, 1, 2025, "2025-2026")
    home = team_by_name(session, "Arsenal")
    away = team_by_name(session, "Chelsea")
    upsert_match(
        session,
        _match(
            home.team_id,
            away.team_id,
            document.raw_document_id,
            fixture_key="early",
            match_date=date(2024, 8, 17),
        ),
    )
    upsert_match(
        session,
        _match(
            home.team_id,
            away.team_id,
            document.raw_document_id,
            fixture_key="later",
            match_date=date(2024, 8, 18),
        ),
    )
    later_document = add_raw_document(
        session,
        NewRawDocument(
            competition_id=1,
            season_id=2025,
            content_hash="c" * 64,
            payload=[],
            imported_at=IMPORTED_AT,
        ),
    )
    upsert_match(
        session,
        _match(
            home.team_id,
            away.team_id,
            later_document.raw_document_id,
            fixture_key="next-season",
            match_date=date(2025, 8, 16),
            season_id=2025,
        ),
    )

    selected = finished_matches(session, 1, [2024], before=date(2024, 8, 18))
    assert [match.fixture_key for match in selected] == ["early"]
    assert finished_matches(session, 1, []) == []
    assert {
        match.fixture_key for match in finished_matches(session, 1, [2024, 2025])
    } == {
        "early",
        "later",
        "next-season",
    }


def test_publish_replaces_the_current_artifact_and_stores_ratings(
    session: Session,
) -> None:
    """ADR-0002. Superseding an artifact leaves one current row and its ratings."""
    _competition(session)
    arsenal = team_by_name(session, "Arsenal")
    chelsea = team_by_name(session, "Chelsea")
    first = add_artifact(session, _artifact(training_hash="a" * 64))
    add_team_ratings(
        session,
        first.model_artifact_id,
        [NewTeamRating(arsenal.team_id, 1.0, 1.0, 1)],
    )
    supersede_artifact(session, first.model_artifact_id, SUPERSEDED_AT)
    second = add_artifact(
        session,
        _artifact(training_hash="b" * 64, log_likelihood=-12.5, aic=30.0),
    )
    add_team_ratings(
        session,
        second.model_artifact_id,
        [
            NewTeamRating(chelsea.team_id, 0.5, 1.5, 4),
            NewTeamRating(arsenal.team_id, 1.25, 0.5, 6),
        ],
    )

    current = current_artifact(session, 1, "dixon-coles-v1")
    assert current == second
    assert current is not None
    assert current.home_advantage == 0.25
    assert current.rho == -0.125
    assert current.log_likelihood == -12.5
    assert current.aic == 30.0
    assert current.seasons == ["2024-2025"]
    assert first.superseded_at == SUPERSEDED_AT
    stored = ratings_for_artifact(session, second.model_artifact_id)
    assert [
        (row.team_id, row.attack, row.defence, row.matches_played) for row in stored
    ] == [
        (arsenal.team_id, 1.25, 0.5, 6),
        (chelsea.team_id, 0.5, 1.5, 4),
    ]


def test_missing_artifact_cannot_be_superseded(session: Session) -> None:
    with pytest.raises(LookupError):
        supersede_artifact(session, 999, SUPERSEDED_AT)


def _competition(session: Session) -> None:
    add_competition(session, 1, "ENG Premier League")
    add_season(session, 1, 2024, "2024-2025")


def _document(session: Session, content_hash: str = "a" * 64) -> RawDocument:
    _competition(session)
    return add_raw_document(session, _payload(content_hash=content_hash))


def _payload(content_hash: str) -> NewRawDocument:
    return NewRawDocument(
        competition_id=1,
        season_id=2024,
        content_hash=content_hash,
        payload=[{"fixture_key": "fx-1", "goals_home": 1, "goals_away": 0}],
        imported_at=IMPORTED_AT,
    )


def _match(
    home_team_id: int,
    away_team_id: int,
    raw_document_id: int,
    *,
    fixture_key: str = "fx-1",
    goals_home: int = 1,
    match_date: date = date(2024, 8, 17),
    season_id: int = 2024,
) -> NewMatch:
    return NewMatch(
        fixture_key=fixture_key,
        competition_id=1,
        season_id=season_id,
        home_team_id=home_team_id,
        away_team_id=away_team_id,
        match_date=match_date,
        goals_home=goals_home,
        goals_away=0,
        raw_document_id=raw_document_id,
    )


def _artifact(
    training_hash: str,
    *,
    log_likelihood: float | None = None,
    aic: float | None = None,
) -> NewArtifact:
    return NewArtifact(
        model_version="dixon-coles-v1",
        competition_id=1,
        home_advantage=0.25,
        rho=-0.125,
        xi=0.001,
        seasons=["2024-2025"],
        match_count=2,
        file_path=f"data/models/dixon-coles-v1-{training_hash}.pkl",
        training_hash=training_hash,
        log_likelihood=log_likelihood,
        aic=aic,
        fitted_at=FITTED_AT,
    )
