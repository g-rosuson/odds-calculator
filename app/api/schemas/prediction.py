"""Response document for a fixture price."""

from datetime import date
from typing import Literal

from pydantic import BaseModel


class FixtureMatch(BaseModel):
    """The clubs, competition, and season on the request."""

    home_team_id: int
    home_team: str
    away_team_id: int
    away_team: str
    competition_id: int
    season_id: int


class ClubMetrics(BaseModel):
    """Attack, defence, and matches played for one club."""

    attack: float
    defence: float
    matches_played: int


class OutcomeValues(BaseModel):
    """Home win, draw, and away win."""

    home_win: float
    draw: float
    away_win: float


class PricePrediction(BaseModel):
    """Expected goals, probabilities, and fair odds."""

    model: Literal["dixon-coles"]
    expected_home_goals: float
    expected_away_goals: float
    probabilities: OutcomeValues
    fair_odds: OutcomeValues


class DataQuality(BaseModel):
    """Fit window reported with a fixture price."""

    matches_fitted: int
    seasons_fitted: list[str]
    home_matches_played: int
    away_matches_played: int
    min_matches_required: int
    model_version: str
    as_of: date | None


class FixturePrice(BaseModel):
    """A fixture price from published ratings."""

    match: FixtureMatch
    home_metrics: ClubMetrics
    away_metrics: ClubMetrics
    prediction: PricePrediction
    data_quality: DataQuality
