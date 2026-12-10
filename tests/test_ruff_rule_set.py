"""Fails when the enabled Ruff rules drop a code the Python standard requires."""

import tomllib
from pathlib import Path

REQUIRED_RUFF_RULES = frozenset({"B", "E", "F", "I", "UP"})
PYPROJECT_PATH = Path(__file__).resolve().parents[1] / "pyproject.toml"


def test_ruff_rule_set_does_not_shrink() -> None:
    selected = _selected_ruff_rules(PYPROJECT_PATH)
    missing = sorted(REQUIRED_RUFF_RULES - selected)
    assert not missing, (
        "Ruff rule set shrank; "
        f"missing {', '.join(missing)}. "
        "Restore those codes in pyproject.toml under [tool.ruff.lint] select."
    )


def _selected_ruff_rules(pyproject_path: Path) -> set[str]:
    document = tomllib.loads(pyproject_path.read_text(encoding="utf-8"))
    lint = document.get("tool", {}).get("ruff", {}).get("lint", {})
    select = set(_as_rule_list(lint.get("select", [])))
    ignore = set(_as_rule_list(lint.get("ignore", [])))
    if "ALL" in select:
        select |= REQUIRED_RUFF_RULES
    return select - ignore


def _as_rule_list(value: object) -> list[str]:
    if isinstance(value, str):
        return [value]
    if isinstance(value, list):
        return [str(code) for code in value]
    return []
