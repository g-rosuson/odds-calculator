"""Stored match frame and the Premier League configuration."""

from datetime import date
from pathlib import Path

import pandas as pd
import pytest

from app.config import CompetitionSettings, load_competitions

ROOT = Path(__file__).resolve().parents[2]
FRAME_PATH = ROOT / "tests" / "fixtures" / "dixon_coles_frame.csv"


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
