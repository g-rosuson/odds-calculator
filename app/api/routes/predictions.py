"""HTTP adapter for fixture prices."""

from fastapi import APIRouter

from app.services.prediction_service import price_published_fixture

router = APIRouter()


@router.get("/predictions/{home_team_id}/{away_team_id}")
def price_fixture(
    home_team_id: int,
    away_team_id: int,
    competition_id: int,
    season_id: int,
    max_goals: int | None = None,
) -> None:
    """Price one fixture from published ratings."""
    price_published_fixture(
        home_team_id=home_team_id,
        away_team_id=away_team_id,
        competition_id=competition_id,
        season_id=season_id,
        max_goals=max_goals,
    )
