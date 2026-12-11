"""Fit interface: parameter names, fixture probabilities, and fair odds."""

from abc import ABC, abstractmethod
from collections.abc import Mapping
from dataclasses import dataclass
from pathlib import Path
from typing import Any, Final, Self

import numpy as np
import pandas as pd

DEFAULT_MAX_GOALS: Final = 10
FRAME_COLUMNS: Final = (
    "match_date",
    "team_home",
    "team_away",
    "goals_home",
    "goals_away",
)


@dataclass(frozen=True)
class ClubStrength:
    """Attack and defence for one club."""

    name: str
    attack: float
    defence: float


@dataclass(frozen=True)
class ParsedParameters:
    """Attack and defence for each club, plus home advantage and rho."""

    clubs: tuple[ClubStrength, ...]
    home_advantage: float
    rho: float

    def club(self, name: str) -> ClubStrength:
        """Return the club's attack and defence."""
        for strength in self.clubs:
            if strength.name == name:
                return strength
        raise KeyError(name)


@dataclass(frozen=True)
class FixturePrediction:
    """Expected goals and the home-win, draw, and away-win probabilities."""

    expected_home_goals: float
    expected_away_goals: float
    home_win: float
    draw: float
    away_win: float


@dataclass(frozen=True)
class FairOdds:
    """Reciprocals of the home-win, draw, and away-win probabilities."""

    home_win: float
    draw: float
    away_win: float


class GoalsModel(ABC):
    """Fit, save, load, and price a fixture."""

    @abstractmethod
    def fit(self, frame: pd.DataFrame, *, xi: float) -> ParsedParameters:
        """Estimate parameters from a frame of finished matches."""

    @abstractmethod
    def save(self, path: Path) -> None:
        """Write the fitted model to a pickle."""

    @classmethod
    @abstractmethod
    def load(cls, path: Path) -> Self:
        """Load a fitted model from a pickle."""

    @abstractmethod
    def parameters(self) -> ParsedParameters:
        """Return the parsed attack, defence, home advantage, and rho."""

    @abstractmethod
    def predict_fixture(
        self,
        home_name: str,
        away_name: str,
        max_goals: int = DEFAULT_MAX_GOALS,
    ) -> FixturePrediction:
        """Price one fixture from the fitted model."""


def model_float(value: Any) -> float:
    """Cast a NumPy model scalar to float."""
    if isinstance(value, np.ndarray):
        flat = np.ravel(value)
        if flat.size != 1:
            raise ValueError("Expected one model scalar.")
        return float(flat[0])
    return float(value)


def fair_odd(probability: float) -> float:
    """Return 1 divided by the probability."""
    return 1.0 / probability


def fair_odds(prediction: FixturePrediction) -> FairOdds:
    """Return 1 divided by each outcome probability."""
    return FairOdds(
        home_win=fair_odd(prediction.home_win),
        draw=fair_odd(prediction.draw),
        away_win=fair_odd(prediction.away_win),
    )


def parse_parameters(params: Mapping[str, Any]) -> ParsedParameters:
    """Split each club key on the first underscore."""
    attacks: dict[str, float] = {}
    defences: dict[str, float] = {}
    home_advantage: float | None = None
    rho: float | None = None
    for key, value in params.items():
        number = model_float(value)
        if key == "home_advantage":
            home_advantage = number
            continue
        if key == "rho":
            rho = number
            continue
        kind, separator, name = key.partition("_")
        if separator != "_" or kind not in {"attack", "defence"} or not name:
            raise ValueError(f"Unexpected parameter {key}.")
        if kind == "attack":
            attacks[name] = number
        else:
            defences[name] = number
    if home_advantage is None or rho is None:
        raise ValueError("Fitted parameters are missing home_advantage or rho.")
    if set(attacks) != set(defences):
        raise ValueError("Attack and defence do not cover the same clubs.")
    clubs = tuple(
        ClubStrength(name=name, attack=attacks[name], defence=defences[name])
        for name in sorted(attacks)
    )
    return ParsedParameters(clubs=clubs, home_advantage=home_advantage, rho=rho)
