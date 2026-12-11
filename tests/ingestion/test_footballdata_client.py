"""The production score source is penaltyblog FootballData."""

import subprocess
import sys
from pathlib import Path

import pandas as pd
import pytest

from app.ingestion.footballdata_client import FootballDataClient, SeasonDownloadError

ROOT = Path(__file__).resolve().parents[2]


def test_adr_0003_client_uses_footballdata_mappings(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """ADR-0003. FootballData receives the example team-name mappings."""
    mappings = {"Manchester City": ["Man City"]}
    captured: dict[str, object] = {}

    class Stub:
        def __init__(
            self,
            competition: str,
            season: str,
            team_mappings: object = None,
        ) -> None:
            captured["args"] = (competition, season, team_mappings)

        def get_fixtures(self) -> pd.DataFrame:
            return pd.DataFrame({"team_home": ["Manchester City"]})

    monkeypatch.setattr("app.ingestion.footballdata_client.FootballData", Stub)
    monkeypatch.setattr(
        "app.ingestion.footballdata_client.get_example_team_name_mappings",
        lambda: mappings,
    )
    frame = FootballDataClient().fetch_season("ENG Premier League", "2024-2025")
    assert captured["args"] == ("ENG Premier League", "2024-2025", mappings)
    assert frame["team_home"].tolist() == ["Manchester City"]


def test_client_turns_a_download_failure_into_season_download_error(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """A failed download is a season error the importer can continue past."""

    class Stub:
        def __init__(self, *_args: object, **_kwargs: object) -> None:
            pass

        def get_fixtures(self) -> pd.DataFrame:
            raise ConnectionError("offline")

    monkeypatch.setattr("app.ingestion.footballdata_client.FootballData", Stub)
    with pytest.raises(SeasonDownloadError) as raised:
        FootballDataClient().fetch_season("ENG Premier League", "2025-2026")
    assert isinstance(raised.value.__cause__, ConnectionError)


def test_cli_module_exposes_import() -> None:
    """The operator command is python -m app.ingestion.cli import."""
    completed = subprocess.run(
        [sys.executable, "-m", "app.ingestion.cli", "--help"],
        check=False,
        capture_output=True,
        text=True,
        cwd=ROOT,
    )
    assert completed.returncode == 0
    assert "import" in completed.stdout
