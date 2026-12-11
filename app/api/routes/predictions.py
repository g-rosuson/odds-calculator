"""HTTP adapter for fixture prices."""

from collections.abc import Iterator
from dataclasses import asdict
from typing import Annotated

from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.api.schemas.prediction import FixturePrice
from app.config import Settings, get_settings
from app.data.database import open_session
from app.services.prediction_service import PublishedPrice
from app.services.prediction_service import price_fixture as price_requested_fixture

router = APIRouter()


def _request_session() -> Iterator[Session]:
    """Open a session for one request and close it."""
    with open_session() as session:
        yield session


SessionDep = Annotated[Session, Depends(_request_session)]
SettingsDep = Annotated[Settings, Depends(get_settings)]


@router.get("/predictions/{home_team_id}/{away_team_id}")
def price_fixture(
    home_team_id: int,
    away_team_id: int,
    competition_id: int,
    season_id: int,
    session: SessionDep,
    settings: SettingsDep,
    max_goals: int | None = None,
    as_of: str | None = None,
) -> FixturePrice:
    """Price one fixture from published ratings, or from matches before as_of."""
    return _wire(
        price_requested_fixture(
            session,
            settings,
            home_team_id=home_team_id,
            away_team_id=away_team_id,
            competition_id=competition_id,
            season_id=season_id,
            max_goals=max_goals,
            as_of=as_of,
        )
    )


def _wire(price: PublishedPrice) -> FixturePrice:
    return FixturePrice.model_validate(asdict(price))
