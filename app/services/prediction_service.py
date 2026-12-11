"""Price a fixture from published ratings."""

from collections.abc import Sequence
from dataclasses import dataclass
from pathlib import Path
from threading import Lock
from typing import Final, cast

from sqlalchemy.orm import Session

from app.config import CompetitionSettings, Settings, load_competitions
from app.data.models import Competition, ModelArtifact, Season, Team, TeamRating
from app.data.repositories import (
    current_artifact,
    get_competition,
    get_season,
    get_team,
    ratings_for_artifact,
)
from app.predictions.base import FairOdds, FixturePrediction, fair_odds
from app.predictions.dixon_coles import DixonColesModel

MIN_GOAL_GRID: Final = 1
MAX_GOAL_GRID: Final = 15
PUBLISHED_MODEL_NAME: Final = "dixon-coles"


class InvalidParametersError(Exception):
    """A club is repeated, an id is not positive, or the goal grid is out of range."""


class NotFoundError(Exception):
    """The competition, season, or club is not stored."""


class InsufficientHistoryError(Exception):
    """A club has fewer finished matches than the configured minimum."""


class ModelUnavailableError(Exception):
    """No current ratings are published."""


@dataclass(frozen=True)
class ClubMetrics:
    """Attack, defence, and matches played for one club."""

    attack: float
    defence: float
    matches_played: int


@dataclass(frozen=True)
class OutcomeValues:
    """Home win, draw, and away win."""

    home_win: float
    draw: float
    away_win: float


@dataclass(frozen=True)
class FixtureMatch:
    """The clubs, competition, and season on the request."""

    home_team_id: int
    home_team: str
    away_team_id: int
    away_team: str
    competition_id: int
    season_id: int


@dataclass(frozen=True)
class PricePrediction:
    """Expected goals, probabilities, and fair odds."""

    model: str
    expected_home_goals: float
    expected_away_goals: float
    probabilities: OutcomeValues
    fair_odds: OutcomeValues


@dataclass(frozen=True)
class DataQuality:
    """Fit window reported with a fixture price."""

    matches_fitted: int
    seasons_fitted: list[str]
    home_matches_played: int
    away_matches_played: int
    min_matches_required: int
    model_version: str
    as_of: None


@dataclass(frozen=True)
class PublishedPrice:
    """A fixture price taken from the current artifact."""

    match: FixtureMatch
    home_metrics: ClubMetrics
    away_metrics: ClubMetrics
    prediction: PricePrediction
    data_quality: DataQuality


@dataclass(frozen=True)
class _LoadedModel:
    """The pickle already read for one artifact file."""

    artifact_id: int
    file_path: str
    model: DixonColesModel


_loaded: _LoadedModel | None = None
_loaded_guard = Lock()


def price_published_fixture(
    session: Session,
    settings: Settings,
    *,
    home_team_id: int,
    away_team_id: int,
    competition_id: int,
    season_id: int,
    max_goals: int | None,
) -> PublishedPrice:
    """Price one fixture from the current artifact, reloading it when it changed."""
    _require_request(
        home_team_id,
        away_team_id,
        competition_id,
        season_id,
        max_goals,
    )
    competition = _require_competition(session, competition_id)
    season = _require_season(session, competition.competition_id, season_id)
    home = _require_club(session, home_team_id)
    away = _require_club(session, away_team_id)
    configured = _require_configured(settings, competition.competition_id)
    artifact = current_artifact(
        session,
        competition.competition_id,
        configured.model_version,
    )
    if artifact is None:
        raise ModelUnavailableError("No published ratings are available.")
    home_rating, away_rating = _require_history(
        home,
        away,
        ratings_for_artifact(session, artifact.model_artifact_id),
        configured.min_matches,
    )
    goal_grid = configured.max_goals if max_goals is None else max_goals
    predicted = _published_model(artifact).predict_fixture(
        home.name,
        away.name,
        max_goals=goal_grid,
    )
    return _price(
        home,
        away,
        season.season_id,
        competition.competition_id,
        home_rating,
        away_rating,
        artifact,
        configured,
        predicted,
        fair_odds(predicted),
    )


def _require_request(
    home_team_id: int,
    away_team_id: int,
    competition_id: int,
    season_id: int,
    max_goals: int | None,
) -> None:
    if min(home_team_id, away_team_id, competition_id, season_id) < 1:
        raise InvalidParametersError(
            "Club, competition, and season identifiers must be positive integers."
        )
    if home_team_id == away_team_id:
        raise InvalidParametersError(
            "The home club and the away club must be different."
        )
    if max_goals is not None and not MIN_GOAL_GRID <= max_goals <= MAX_GOAL_GRID:
        raise InvalidParametersError(
            f"max_goals must be an integer from {MIN_GOAL_GRID} to {MAX_GOAL_GRID}."
        )


def _require_competition(session: Session, competition_id: int) -> Competition:
    competition = get_competition(session, competition_id)
    if competition is None:
        raise NotFoundError(f"Competition {competition_id} is not stored.")
    return competition


def _require_season(session: Session, competition_id: int, season_id: int) -> Season:
    season = get_season(session, competition_id, season_id)
    if season is None:
        raise NotFoundError(
            f"Season {season_id} is not stored for competition {competition_id}."
        )
    return season


def _require_club(session: Session, team_id: int) -> Team:
    team = get_team(session, team_id)
    if team is None:
        raise NotFoundError(f"Club {team_id} is not stored.")
    return team


def _require_configured(settings: Settings, competition_id: int) -> CompetitionSettings:
    for competition in load_competitions(settings.competitions_file).competitions:
        if competition.competition_id == competition_id:
            return competition
    raise ModelUnavailableError("No published ratings are available.")


def _require_history(
    home: Team,
    away: Team,
    ratings: Sequence[TeamRating],
    minimum: int,
) -> tuple[TeamRating, TeamRating]:
    home_rating = _qualified(ratings, home, minimum)
    away_rating = _qualified(ratings, away, minimum)
    short = [
        club.name
        for club, rating in ((home, home_rating), (away, away_rating))
        if rating is None
    ]
    if short:
        names = ", ".join(short)
        raise InsufficientHistoryError(
            f"{names} has fewer than {minimum} finished matches in the fitted window."
        )
    return cast(TeamRating, home_rating), cast(TeamRating, away_rating)


def _qualified(
    ratings: Sequence[TeamRating], club: Team, minimum: int
) -> TeamRating | None:
    rating = _rating_for(ratings, club.team_id)
    if rating is None or rating.matches_played < minimum:
        return None
    return rating


def _rating_for(ratings: Sequence[TeamRating], team_id: int) -> TeamRating | None:
    for rating in ratings:
        if rating.team_id == team_id:
            return rating
    return None


def _published_model(artifact: ModelArtifact) -> DixonColesModel:
    """Reload the pickle when the current artifact id has changed.

    The file path is part of the key so a recycled artifact id cannot keep
    the previous pickle.
    """
    global _loaded
    artifact_id = artifact.model_artifact_id
    file_path = artifact.file_path
    with _loaded_guard:
        if (
            _loaded is not None
            and _loaded.artifact_id == artifact_id
            and _loaded.file_path == file_path
        ):
            return _loaded.model
        loaded = DixonColesModel.load(Path(file_path))
        _loaded = _LoadedModel(
            artifact_id=artifact_id,
            file_path=file_path,
            model=loaded,
        )
        return loaded


def _price(
    home: Team,
    away: Team,
    season_id: int,
    competition_id: int,
    home_rating: TeamRating,
    away_rating: TeamRating,
    artifact: ModelArtifact,
    configured: CompetitionSettings,
    predicted: FixturePrediction,
    odds: FairOdds,
) -> PublishedPrice:
    return PublishedPrice(
        match=FixtureMatch(
            home_team_id=home.team_id,
            home_team=home.name,
            away_team_id=away.team_id,
            away_team=away.name,
            competition_id=competition_id,
            season_id=season_id,
        ),
        home_metrics=_metrics(home_rating),
        away_metrics=_metrics(away_rating),
        prediction=PricePrediction(
            model=PUBLISHED_MODEL_NAME,
            expected_home_goals=predicted.expected_home_goals,
            expected_away_goals=predicted.expected_away_goals,
            probabilities=OutcomeValues(
                home_win=predicted.home_win,
                draw=predicted.draw,
                away_win=predicted.away_win,
            ),
            fair_odds=OutcomeValues(
                home_win=odds.home_win,
                draw=odds.draw,
                away_win=odds.away_win,
            ),
        ),
        data_quality=DataQuality(
            matches_fitted=artifact.match_count,
            seasons_fitted=[str(name) for name in artifact.seasons],
            home_matches_played=home_rating.matches_played,
            away_matches_played=away_rating.matches_played,
            min_matches_required=configured.min_matches,
            model_version=artifact.model_version,
            as_of=None,
        ),
    )


def _metrics(rating: TeamRating) -> ClubMetrics:
    return ClubMetrics(
        attack=float(rating.attack),
        defence=float(rating.defence),
        matches_played=rating.matches_played,
    )
