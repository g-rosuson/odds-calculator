"""Settings and the competition file."""

from pathlib import Path

import pytest
from pydantic import ValidationError

from app.config import CompetitionSettings, Settings, load_competitions


def test_nfr_acc_fit_005_premier_league_configuration() -> None:
    """NFR-ACC-FIT-005. competition_id 1, name ENG Premier League, three seasons.

    NFR-ACC-FIT-001 pins xi 0.001. NFR-ACC-FIT-002 pins max_goals 10.
    NFR-ACC-FIT-003 pins min_matches 5. NFR-ACC-FIT-004 pins model_version
    dixon-coles-v1. A season id is the start year of its name.
    """
    document = load_competitions(Path("config/competitions.yml"))
    assert len(document.competitions) == 1
    competition = document.competitions[0]
    assert competition.competition_id == 1
    assert competition.name == "ENG Premier League"
    assert competition.seasons == ["2024-2025", "2025-2026", "2026-2027"]
    assert competition.season_ids() == [2024, 2025, 2026]
    assert competition.xi == 0.001
    assert competition.min_matches == 5
    assert competition.max_goals == 10
    assert competition.model_version == "dixon-coles-v1"


def test_adr_0004_settings_defaults(monkeypatch: pytest.MonkeyPatch) -> None:
    """ADR-0004. DATABASE_URL, ARTIFACT_DIR, and COMPETITIONS_FILE defaults."""
    monkeypatch.delenv("DATABASE_URL", raising=False)
    monkeypatch.delenv("ARTIFACT_DIR", raising=False)
    monkeypatch.delenv("COMPETITIONS_FILE", raising=False)
    settings = Settings()
    assert settings.database_url == "postgresql+psycopg://odds:odds@localhost:5432/odds"
    assert settings.artifact_dir == Path("data/models")
    assert settings.competitions_file == Path("config/competitions.yml")


def test_season_name_must_include_its_start_year() -> None:
    with pytest.raises(ValidationError):
        CompetitionSettings(
            competition_id=1,
            name="ENG Premier League",
            seasons=["Premier League"],
            xi=0.001,
            min_matches=5,
            max_goals=10,
            model_version="dixon-coles-v1",
        )
