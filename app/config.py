"""Settings and the competition file."""

import re
from functools import lru_cache
from pathlib import Path

import yaml
from pydantic import BaseModel, ConfigDict, field_validator
from pydantic_settings import BaseSettings, SettingsConfigDict

_SEASON_NAME = re.compile(r"^(?P<start>\d{4})-(?P<end>\d{4})$")


class Settings(BaseSettings):
    """Process settings from the environment."""

    model_config = SettingsConfigDict(extra="ignore")

    database_url: str = "postgresql+psycopg://odds:odds@localhost:5432/odds"
    artifact_dir: Path = Path("data/models")
    competitions_file: Path = Path("config/competitions.yml")


class CompetitionSettings(BaseModel):
    """One competition's identity and fit window."""

    model_config = ConfigDict(extra="forbid")

    competition_id: int
    name: str
    seasons: list[str]
    xi: float
    min_matches: int
    max_goals: int
    model_version: str

    @field_validator("seasons")
    @classmethod
    def seasons_name_a_start_year(cls, seasons: list[str]) -> list[str]:
        for season_name in seasons:
            season_start_year(season_name)
        return seasons

    def season_ids(self) -> list[int]:
        return [season_start_year(season_name) for season_name in self.seasons]


class CompetitionsFile(BaseModel):
    """Competitions named by the competitions file."""

    model_config = ConfigDict(extra="forbid")

    competitions: list[CompetitionSettings]


def season_start_year(season_name: str) -> int:
    """Return the start year of a season name."""
    match = _SEASON_NAME.fullmatch(season_name)
    if match is None:
        raise ValueError(f"Season {season_name!r} does not start with a year.")
    return int(match.group("start"))


def load_competitions(path: Path) -> CompetitionsFile:
    """Read the competition file."""
    document = yaml.safe_load(path.read_text(encoding="utf-8"))
    return CompetitionsFile.model_validate(document)


@lru_cache(maxsize=1)
def get_settings() -> Settings:
    """Return the process settings."""
    return Settings()
