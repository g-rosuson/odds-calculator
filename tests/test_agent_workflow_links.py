"""Fail when a document still points at the removed docs/workflows tree."""

from pathlib import Path

DOCS_ROOT = Path(__file__).resolve().parents[1] / "docs"
REMOVED_WORKFLOW_LINKS = (
    "docs/workflows",
    "workflows/verification.md",
    "workflows/inner-loop.md",
    "workflows/outer-loop.md",
    "workflows/trust-pyramid.md",
    "workflows/README.md",
)


def test_docs_point_at_agent_workflow_not_the_removed_directory() -> None:
    hits = [
        f"{path.relative_to(DOCS_ROOT.parents[0])}: {needle}"
        for path in sorted(DOCS_ROOT.rglob("*.md"))
        for needle in REMOVED_WORKFLOW_LINKS
        if needle in path.read_text(encoding="utf-8")
    ]
    assert not hits, (
        "A document still points at docs/workflows, which was removed. "
        "Point it at docs/agent-workflow. Edit " + "; ".join(hits) + "."
    )
