"""Fit, save, load, and publish Dixon-Coles ratings."""

import hashlib
import json
import logging
from collections.abc import Mapping, Sequence
from dataclasses import dataclass
from datetime import UTC, date, datetime
from pathlib import Path
from typing import Any, Final

import pandas as pd
from penaltyblog.models import DixonColesGoalModel, dixon_coles_weights
from sqlalchemy.orm import Session

from app.config import CompetitionSettings
from app.data.models import Match, ModelArtifact, Team
from app.data.repositories import (
    NewArtifact,
    NewTeamRating,
    add_artifact,
    add_team_ratings,
    current_artifact,
    finished_matches,
    get_team,
    supersede_artifact,
)
from app.predictions.base import (
    DEFAULT_MAX_GOALS,
    FRAME_COLUMNS,
    FixturePrediction,
    GoalsModel,
    ParsedParameters,
    model_float,
    parse_parameters,
)

logger = logging.getLogger(__name__)

MINIMIZER_OPTIONS: Final[dict[str, Any]] = {
    "maxiter": 3000,
    "gtol": 1e-8,
    "ftol": 1e-9,
    "disp": False,
}


class FitFailedError(Exception):
    """The Dixon-Coles fit did not produce ratings."""


class NoFinishedMatchesError(Exception):
    """There are no finished matches to fit."""


class DixonColesModel(GoalsModel):
    """Fit and predict with penaltyblog's Dixon-Coles model."""

    def __init__(self) -> None:
        self._library: DixonColesGoalModel | None = None
        self._parameters: ParsedParameters | None = None
        self._weights: tuple[float, ...] | None = None

    def fit(self, frame: pd.DataFrame, *, xi: float) -> ParsedParameters:
        """Estimate attack, defence, home advantage, and rho."""
        _require_frame(frame)
        if frame.empty:
            raise NoFinishedMatchesError("No finished matches are available to fit.")
        dates = [_as_date(value) for value in frame["match_date"].tolist()]
        weights = match_weights(dates, xi=xi)
        try:
            library = DixonColesGoalModel(
                frame["goals_home"].to_numpy(),
                frame["goals_away"].to_numpy(),
                frame["team_home"].to_numpy(),
                frame["team_away"].to_numpy(),
                weights=weights,
            )
            library.fit(
                use_gradient=True,
                minimizer_options=dict(MINIMIZER_OPTIONS),
            )
        except ValueError as exc:
            raise FitFailedError("Dixon-Coles fit failed.") from exc
        if not library.fitted:
            raise FitFailedError("Dixon-Coles fit failed.")
        return self._remember(library)

    def save(self, path: Path) -> None:
        """Pickle the fitted model."""
        library = self._require_library()
        path.parent.mkdir(parents=True, exist_ok=True)
        # Replace into place so a reader never opens a partial pickle.
        temporary = path.with_name(f"{path.name}.tmp")
        try:
            library.save(str(temporary))
            temporary.replace(path)
        finally:
            temporary.unlink(missing_ok=True)

    @classmethod
    def load(cls, path: Path) -> "DixonColesModel":
        """Load a fitted model from a pickle."""
        library = DixonColesGoalModel.load(str(path))
        model = cls()
        model._remember(library)
        return model

    def parameters(self) -> ParsedParameters:
        """Return the parsed attack, defence, home advantage, and rho."""
        if self._parameters is None:
            raise FitFailedError("The model has not been fitted.")
        return self._parameters

    def predict_fixture(
        self,
        home_name: str,
        away_name: str,
        max_goals: int = DEFAULT_MAX_GOALS,
    ) -> FixturePrediction:
        """Price one fixture. Probabilities come from a normalised goal grid."""
        library = self._require_library()
        grid = library.predict(
            home_name,
            away_name,
            max_goals=max_goals,
            normalize=True,
        )
        return FixturePrediction(
            expected_home_goals=model_float(grid.home_goal_expectation),
            expected_away_goals=model_float(grid.away_goal_expectation),
            home_win=model_float(grid.home_win),
            draw=model_float(grid.draw),
            away_win=model_float(grid.away_win),
        )

    @property
    def log_likelihood(self) -> float | None:
        """Log likelihood reported by the fit, when it has one."""
        library = self._library
        if library is None or library.loglikelihood is None:
            return None
        return model_float(library.loglikelihood)

    @property
    def aic(self) -> float | None:
        """AIC reported by the fit, when it has one."""
        library = self._library
        if library is None or library.aic is None:
            return None
        return model_float(library.aic)

    @property
    def weights(self) -> tuple[float, ...]:
        """Match weights used for the fit, in frame order."""
        if self._weights is None:
            raise FitFailedError("The model has not been fitted.")
        return self._weights

    def _remember(self, library: DixonColesGoalModel) -> ParsedParameters:
        self._library = library
        self._parameters = parse_parameters(library.get_params())
        self._weights = tuple(model_float(weight) for weight in library.weights)
        return self._parameters

    def _require_library(self) -> DixonColesGoalModel:
        if self._library is None:
            raise FitFailedError("The model has not been fitted.")
        return self._library


def match_weights(match_dates: Sequence[date], *, xi: float) -> list[float]:
    """Return exp(-xi * days since the latest match) for each date."""
    if not match_dates:
        return []
    weights = dixon_coles_weights(list(match_dates), xi=xi)
    return [model_float(weight) for weight in weights]


def training_hash(frame: pd.DataFrame) -> str:
    """Return the SHA-256 of a frame. Identical matches share a hash."""
    _require_frame(frame)
    rows = [
        {
            "match_date": _as_date(row.match_date).isoformat(),
            "team_home": str(row.team_home),
            "team_away": str(row.team_away),
            "goals_home": int(row.goals_home),
            "goals_away": int(row.goals_away),
        }
        for row in frame.itertuples(index=False)
    ]
    rows.sort(
        key=lambda row: (
            row["match_date"],
            row["team_home"],
            row["team_away"],
            row["goals_home"],
            row["goals_away"],
        )
    )
    payload = json.dumps(rows, separators=(",", ":"), ensure_ascii=False)
    return hashlib.sha256(payload.encode("utf-8")).hexdigest()


def artifact_path(artifact_dir: Path, model_version: str, training_digest: str) -> Path:
    """Return the pickle path for a model version and training hash."""
    return artifact_dir / f"{model_version}-{training_digest}.pkl"


@dataclass(frozen=True)
class TemporaryFit:
    """Ratings held in memory. No pickle and no ratings row were written."""

    model: DixonColesModel
    parameters: ParsedParameters
    club_ids: dict[str, int]
    counts: dict[str, int]
    training_digest: str


def fit_temporary(
    session: Session,
    matches: Sequence[Match],
    *,
    xi: float,
) -> TemporaryFit:
    """Fit ratings from these stored matches. Does not publish them."""
    if not matches:
        raise NoFinishedMatchesError("No finished matches are available to fit.")
    frame, club_ids, counts = _training_rows(session, matches)
    model = DixonColesModel()
    parameters = model.fit(frame, xi=xi)
    _require_same_clubs(parameters, club_ids)
    return TemporaryFit(
        model=model,
        parameters=parameters,
        club_ids=club_ids,
        counts=counts,
        training_digest=training_hash(frame),
    )


def publish_ratings(
    session: Session,
    competition: CompetitionSettings,
    artifact_dir: Path,
    *,
    fitted_at: datetime | None = None,
) -> ModelArtifact:
    """Write the pickle, then commit the new current ratings for the competition."""
    matches = finished_matches(
        session,
        competition.competition_id,
        competition.season_ids(),
    )
    if not matches:
        raise NoFinishedMatchesError("No finished matches are available to publish.")
    try:
        fitted = fit_temporary(session, matches, xi=competition.xi)
    except FitFailedError:
        logger.exception("Fit failed for competition %s", competition.competition_id)
        raise
    path = artifact_path(
        artifact_dir, competition.model_version, fitted.training_digest
    )
    # The file lands before the transaction, so a failed commit cannot publish it.
    fitted.model.save(path)
    when = _fitted_at(fitted_at)
    try:
        with session.begin_nested():
            artifact = _insert_current(
                session,
                competition,
                fitted.parameters,
                fitted.club_ids,
                fitted.counts,
                path,
                fitted.training_digest,
                len(matches),
                when,
                fitted.model.log_likelihood,
                fitted.model.aic,
            )
        session.commit()
    except Exception:
        # Undo the rating writes so the previous artifact stays current.
        session.rollback()
        raise
    return artifact


def _insert_current(
    session: Session,
    competition: CompetitionSettings,
    parameters: ParsedParameters,
    club_ids: Mapping[str, int],
    counts: Mapping[str, int],
    path: Path,
    digest: str,
    match_count: int,
    fitted_at: datetime,
    log_likelihood: float | None,
    aic: float | None,
) -> ModelArtifact:
    current = current_artifact(
        session,
        competition.competition_id,
        competition.model_version,
    )
    if current is not None:
        supersede_artifact(session, current.model_artifact_id, fitted_at)
    artifact = add_artifact(
        session,
        NewArtifact(
            model_version=competition.model_version,
            competition_id=competition.competition_id,
            home_advantage=parameters.home_advantage,
            rho=parameters.rho,
            xi=competition.xi,
            seasons=list(competition.seasons),
            match_count=match_count,
            file_path=path.as_posix(),
            training_hash=digest,
            log_likelihood=log_likelihood,
            aic=aic,
            fitted_at=fitted_at,
        ),
    )
    add_team_ratings(
        session,
        artifact.model_artifact_id,
        [
            NewTeamRating(
                team_id=club_ids[club.name],
                attack=club.attack,
                defence=club.defence,
                matches_played=counts[club.name],
            )
            for club in parameters.clubs
        ],
    )
    return artifact


def _training_rows(
    session: Session,
    matches: Sequence[Match],
) -> tuple[pd.DataFrame, dict[str, int], dict[str, int]]:
    rows: list[dict[str, object]] = []
    club_ids: dict[str, int] = {}
    counts: dict[str, int] = {}
    for match in matches:
        home = _require_team(session, match.home_team_id)
        away = _require_team(session, match.away_team_id)
        club_ids[home.name] = home.team_id
        club_ids[away.name] = away.team_id
        counts[home.name] = counts.get(home.name, 0) + 1
        counts[away.name] = counts.get(away.name, 0) + 1
        rows.append(
            {
                "match_date": match.match_date,
                "team_home": home.name,
                "team_away": away.name,
                "goals_home": match.goals_home,
                "goals_away": match.goals_away,
            }
        )
    frame = pd.DataFrame(rows, columns=list(FRAME_COLUMNS))
    return frame, club_ids, counts


def _require_team(session: Session, team_id: int) -> Team:
    team = get_team(session, team_id)
    if team is None:
        raise LookupError(f"Team {team_id} is not stored.")
    return team


def _require_same_clubs(
    parameters: ParsedParameters,
    club_ids: Mapping[str, int],
) -> None:
    names = {club.name for club in parameters.clubs}
    if names != set(club_ids):
        raise FitFailedError("Fitted clubs do not match the stored matches.")


def _require_frame(frame: pd.DataFrame) -> None:
    missing = [name for name in FRAME_COLUMNS if name not in frame.columns]
    if missing:
        joined = ", ".join(missing)
        raise ValueError(f"Match frame is missing {joined}.")


def _as_date(value: object) -> date:
    if isinstance(value, datetime):
        return value.date()
    if isinstance(value, date):
        return value
    raise TypeError(f"Match date {value!r} is not a date.")


def _fitted_at(fitted_at: datetime | None) -> datetime:
    when = datetime.now(UTC) if fitted_at is None else fitted_at
    if when.tzinfo is None:
        raise ValueError("fitted_at must be timezone-aware.")
    return when
