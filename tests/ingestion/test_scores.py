"""Canonical score rows and the recorded results fixture."""

import json
from collections import Counter
from pathlib import Path

import pandas as pd

from app.ingestion.importer import finished_scores, season_content_hash

ROOT = Path(__file__).resolve().parents[2]
RESULTS = ROOT / "tests" / "fixtures" / "results.json"


def test_results_fixture_has_two_seasons_and_one_short_club() -> None:
    """The shared score list has two seasons and one club under five matches."""
    document = json.loads(RESULTS.read_text(encoding="utf-8"))
    assert list(document["seasons"]) == ["2024-2025", "2025-2026"]
    counts: Counter[str] = Counter()
    unfinished = 0
    for rows in document["seasons"].values():
        for row in rows:
            if row["goals_home"] is None or row["goals_away"] is None:
                unfinished += 1
                continue
            counts[row["team_home"]] += 1
            counts[row["team_away"]] += 1
    assert unfinished >= 1
    under_five = [name for name, played in counts.items() if played < 5]
    assert under_five == ["Luton"]
    assert counts["Luton"] == 4
    assert sum(played >= 5 for played in counts.values()) >= 6


def test_finished_scores_keep_rows_with_both_scores() -> None:
    """FR-RES-IMP-002. A row is kept only when both scores are present."""
    frame = pd.DataFrame(
        [
            {
                "fixture_key": "b",
                "date": "2024-08-18",
                "team_home": "Chelsea",
                "team_away": "Arsenal",
                "goals_home": 0,
                "goals_away": 1,
            },
            {
                "fixture_key": "pending",
                "date": "2024-08-19",
                "team_home": "Arsenal",
                "team_away": "Liverpool",
                "goals_home": 1,
                "goals_away": None,
            },
            {
                "fixture_key": "a",
                "date": "2024-08-17",
                "team_home": "Arsenal",
                "team_away": "Chelsea",
                "goals_home": 2,
                "goals_away": 0,
            },
        ]
    ).set_index("fixture_key")
    scores = finished_scores(frame)
    assert [score.fixture_key for score in scores] == ["a", "b"]
    assert scores[0].goals_home == 2
    assert scores[0].match_date.isoformat() == "2024-08-17"


def test_adr_0003_same_scores_share_a_hash() -> None:
    """ADR-0003. The hash is SHA-256 of the canonical JSON, sorted by fixture key."""
    rows = finished_scores(_sample())
    reversed_rows = list(reversed(rows))
    assert season_content_hash(reversed_rows) == season_content_hash(rows)
    changed = finished_scores(_sample(goals_home=9))
    assert season_content_hash(changed) != season_content_hash(rows)
    assert season_content_hash([]) == season_content_hash([])


def _sample(goals_home: int = 2) -> pd.DataFrame:
    frame = pd.DataFrame(
        [
            {
                "fixture_key": "b",
                "date": "2024-08-18",
                "team_home": "Chelsea",
                "team_away": "Arsenal",
                "goals_home": 0,
                "goals_away": 1,
            },
            {
                "fixture_key": "a",
                "date": "2024-08-17",
                "team_home": "Arsenal",
                "team_away": "Chelsea",
                "goals_home": goals_home,
                "goals_away": 0,
            },
        ]
    )
    return frame.set_index("fixture_key")
