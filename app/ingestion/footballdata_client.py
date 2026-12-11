"""Download finished scores from football-data.co.uk."""

from typing import Protocol

import pandas as pd
from penaltyblog.scrapers import FootballData, get_example_team_name_mappings

# Request failures from the scraper are OSError subclasses.
_DOWNLOAD_ERRORS = (
    pd.errors.EmptyDataError,
    pd.errors.ParserError,
    OSError,
    RuntimeError,
    ValueError,
    KeyError,
)


class SeasonDownloadError(Exception):
    """The scores for one season could not be downloaded."""


class ResultsSource(Protocol):
    """Downloads one season of fixtures. The frame index is the fixture key."""

    def fetch_season(self, competition_name: str, season_name: str) -> pd.DataFrame:
        """Return the season's fixtures."""


class FootballDataClient:
    """penaltyblog FootballData source for a configured competition."""

    def __init__(self) -> None:
        self._team_mappings = get_example_team_name_mappings()

    def fetch_season(self, competition_name: str, season_name: str) -> pd.DataFrame:
        """Download one season. Club names are the mapped scraper names."""
        try:
            scraper = FootballData(
                competition_name,
                season_name,
                self._team_mappings,
            )
            return scraper.get_fixtures()
        except _DOWNLOAD_ERRORS as exc:
            raise SeasonDownloadError(
                f"Could not download {competition_name} {season_name}."
            ) from exc
