"""TKT-WORKFLOW-002: Done starts no work agent, and Done waits for the merge."""

from pathlib import Path

WORKFLOW = Path(__file__).resolve().parents[1] / "docs" / "agent-workflow"

# Each clause is the rule. Every named page has to keep it.
REQUIRED_CLAUSES = (
    (
        "A move to **Done** starts no agent.",
        ("README.md", "doing-the-work.md", "set-it-up.md"),
    ),
    (
        "The routine can update the Linear issue that started the run.",
        ("doing-the-work.md", "set-it-up.md"),
    ),
    (
        "only after the pull request has merged to the default branch",
        ("README.md", "doing-the-work.md", "set-it-up.md"),
    ),
    (
        "Until that merge, it leaves the issue where it is.",
        ("README.md", "doing-the-work.md", "set-it-up.md"),
    ),
    (
        "Stopping inside a run that already started does not meet this.",
        ("set-it-up.md",),
    ),
)


def test_done_status_does_not_start_the_work_agent() -> None:
    hits = [
        f"{page}: {clause}"
        for clause, pages in REQUIRED_CLAUSES
        for page in pages
        if clause not in (WORKFLOW / page).read_text(encoding="utf-8")
    ]
    assert not hits, (
        "The do-the-work pages dropped the Linear Done rule. Restore "
        + "; ".join(hits)
        + "."
    )
