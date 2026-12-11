"""Price a fixture from published ratings or from matches before a date."""

import logging
import re
from collections.abc import Mapping, Sequence
from dataclasses import dataclass
from datetime import date
from pathlib import Path
from threading import Lock
from typing import Final, cast

from sqlalchemy.orm import Session

from app.config import CompetitionSettings, Settings, load_competitions
from app.data.models import Competition, Match, ModelArtifact, Season, Team, TeamRating
from app.data.repositories import (
    current_artifact,
    finished_matches,
    get_competition,
    get_season,
    get_team,
    ratings_for_artifact,
)
from app.predictions.base import FairOdds, FixturePrediction, fair_odds
from app.predictions.dixon_coles import (
    DixonColesModel,
    FitFailedError,
    NoFinishedMatchesError,
    fit_temporary,
)

logger = logging.getLogger(__name__)

MIN_GOAL_GRID: Final = 1
MAX_GOAL_GRID: Final = 15
PUBLISHED_MODEL_NAME: Final = "dixon-coles"
CALENDAR_DATE: Final = re.compile(r"^\d{4}-\d{2}-\d{2}$")


class InvalidParametersError(Exception):
    """An identifier, a repeated club, the goal grid, or as_of is invalid."""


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
    as_of: date | None


@dataclass(frozen=True)
class PublishedPrice:
    """A fixture price from published ratings or from a temporary fit."""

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


@dataclass(frozen=True)
class _AcceptedRequest:
    """Clubs, competition, and goal grid after the gates have passed."""

    competition: Competition
    season: Season
    home: Team
    away: Team
    configured: CompetitionSettings
    goal_grid: int


def price_fixture(
    session: Session,
    settings: Settings,
    *,
    home_team_id: int,
    away_team_id: int,
    competition_id: int,
    season_id: int,
    max_goals: int | None,
    as_of: str | None = None,
) -> PublishedPrice:
    """Price one fixture from published ratings, or from matches before as_of."""
    as_of_date = _require_calendar_date(as_of)
    accepted = _accepted_request(
        session,
        settings,
        home_team_id=home_team_id,
        away_team_id=away_team_id,
        competition_id=competition_id,
        season_id=season_id,
        max_goals=max_goals,
    )
    if as_of_date is None:
        return _price_published(session, accepted)
    return _price_as_of(session, accepted, as_of_date)


def _accepted_request(
    session: Session,
    settings: Settings,
    *,
    home_team_id: int,
    away_team_id: int,
    competition_id: int,
    season_id: int,
    max_goals: int | None,
) -> _AcceptedRequest:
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
    goal_grid = configured.max_goals if max_goals is None else max_goals
    return _AcceptedRequest(
        competition=competition,
        season=season,
        home=home,
        away=away,
        configured=configured,
        goal_grid=goal_grid,
    )


def _price_published(session: Session, accepted: _AcceptedRequest) -> PublishedPrice:
    """Price from the current artifact, reloading the pickle when it changed."""
    configured = accepted.configured
    artifact = current_artifact(
        session,
        accepted.competition.competition_id,
        configured.model_version,
    )
    if artifact is None:
        raise ModelUnavailableError("No published ratings are available.")
    home_rating, away_rating = _require_history(
        accepted.home,
        accepted.away,
        ratings_for_artifact(session, artifact.model_artifact_id),
        configured.min_matches,
    )
    predicted = _published_model(artifact).predict_fixture(
        accepted.home.name,
        accepted.away.name,
        max_goals=accepted.goal_grid,
    )
    return _priced(
        accepted.home,
        accepted.away,
        accepted.season.season_id,
        accepted.competition.competition_id,
        _metrics(home_rating),
        _metrics(away_rating),
        predicted,
        fair_odds(predicted),
        DataQuality(
            matches_fitted=artifact.match_count,
            seasons_fitted=[str(name) for name in artifact.seasons],
            home_matches_played=home_rating.matches_played,
            away_matches_played=away_rating.matches_played,
            min_matches_required=configured.min_matches,
            model_version=artifact.model_version,
            as_of=None,
        ),
    )


def _price_as_of(
    session: Session, accepted: _AcceptedRequest, as_of: date
) -> PublishedPrice:
    """Fit matches dated before as_of. Leave the published ratings in place."""
    configured = accepted.configured
    matches = finished_matches(
        session,
        accepted.competition.competition_id,
        configured.season_ids(),
        before=as_of,
    )
    try:
        fitted = fit_temporary(session, matches, xi=configured.xi)
    except NoFinishedMatchesError:
        logger.error(
            "As-of fit found no finished matches for competition %s before %s",
            accepted.competition.competition_id,
            as_of.isoformat(),
        )
        raise
    except FitFailedError:
        logger.exception(
            "As-of fit failed for competition %s before %s",
            accepted.competition.competition_id,
            as_of.isoformat(),
        )
        raise
    home_played, away_played = _require_window_history(
        accepted.home,
        accepted.away,
        fitted.counts,
        configured.min_matches,
    )
    try:
        home_strength = fitted.parameters.club(accepted.home.name)
        away_strength = fitted.parameters.club(accepted.away.name)
    except KeyError as exc:
        logger.exception(
            "As-of fit failed for competition %s before %s",
            accepted.competition.competition_id,
            as_of.isoformat(),
        )
        raise FitFailedError("Dixon-Coles fit failed.") from exc
    predicted = fitted.model.predict_fixture(
        accepted.home.name,
        accepted.away.name,
        max_goals=accepted.goal_grid,
    )
    return _priced(
        accepted.home,
        accepted.away,
        accepted.season.season_id,
        accepted.competition.competition_id,
        ClubMetrics(
            attack=home_strength.attack,
            defence=home_strength.defence,
            matches_played=home_played,
        ),
        ClubMetrics(
            attack=away_strength.attack,
            defence=away_strength.defence,
            matches_played=away_played,
        ),
        predicted,
        fair_odds(predicted),
        DataQuality(
            matches_fitted=len(matches),
            seasons_fitted=_seasons_in_window(configured, matches),
            home_matches_played=home_played,
            away_matches_played=away_played,
            min_matches_required=configured.min_matches,
            model_version=configured.model_version,
            as_of=as_of,
        ),
    )


def _require_calendar_date(value: str | None) -> date | None:
    if value is None:
        return None
    if CALENDAR_DATE.fullmatch(value) is None:
        raise InvalidParametersError("as_of must be a calendar date YYYY-MM-DD.")
    try:
        return date.fromisoformat(value)
    except ValueError:
        raise InvalidParametersError(
            "as_of must be a calendar date YYYY-MM-DD."
        ) from None


def _require_window_history(
    home: Team,
    away: Team,
    counts: Mapping[str, int],
    minimum: int,
) -> tuple[int, int]:
    home_played = counts.get(home.name, 0)
    away_played = counts.get(away.name, 0)
    short = [
        club.name
        for club, played in ((home, home_played), (away, away_played))
        if played < minimum
    ]
    if short:
        names = ", ".join(short)
        raise InsufficientHistoryError(
            f"{names} has fewer than {minimum} finished matches in the fitted window."
        )
    return home_played, away_played


def _seasons_in_window(
    configured: CompetitionSettings, matches: Sequence[Match]
) -> list[str]:
    present = {match.season_id for match in matches}
    return [
        name
        for name, season_id in zip(
            configured.seasons, configured.season_ids(), strict=True
        )
        if season_id in present
    ]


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


def _priced(
    home: Team,
    away: Team,
    season_id: int,
    competition_id: int,
    home_metrics: ClubMetrics,
    away_metrics: ClubMetrics,
    predicted: FixturePrediction,
    odds: FairOdds,
    quality: DataQuality,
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
        home_metrics=home_metrics,
        away_metrics=away_metrics,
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
        data_quality=quality,
    )


def _metrics(rating: TeamRating) -> ClubMetrics:
    return ClubMetrics(
        attack=float(rating.attack),
        defence=float(rating.defence),
        matches_played=rating.matches_played,
    )
