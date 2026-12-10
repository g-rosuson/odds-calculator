# TKT-WORKFLOW-001 — Gate pull requests and start the agent cycle

`chore/tkt-workflow-001-agent-cycle`

Labels: `chore`

## User story

As a maintainer, I want Ruff and pytest to gate every pull request so that a cloud agent can land a ticket.

## Definition of done

- [ ] `pyproject.toml` is a uv project for Python >=3.12. Dev dependencies are Ruff and pytest. Ruff line length is 88 and the enabled rules are `E`, `F`, `I`, `UP`, and `B`, as [Python](../../coding-standards/python.md) specifies. Runtime libraries stay on [TKT-PLATFORM-001](../platform/tkt-platform-001-scaffold-service.md).
- [ ] A test fails if that Ruff rule set shrinks.
- [ ] `.github/workflows/checks.yml` runs on pull requests and on pushes to the default branch: `uv sync`, `uv run ruff format --check`, `uv run ruff check`, `uv run pytest`.
- [ ] `CODEOWNERS` requires a review for `docs/specs/`.
- [ ] You, after this change is on the default branch: require that Actions check before merge. Leave auto-merge off until the feature-map test files in [verification](../../workflows/verification.md) exist and pass.
- [ ] You, in the Grok Build Automations editor, after `docs/workflows/` is on the default branch: create the ticket agent. Trigger is a pull request opened on a branch whose name contains `tkt-`. It does not also run on later pushes. It follows the [inner loop](../../workflows/inner-loop.md), pushes to that branch, and comments the proof from [verification](../../workflows/verification.md).
- [ ] You, in the same editor: create the release walk. Trigger is a pull request merged to the default branch. If a driver path in [verification](../../workflows/verification.md) is missing, it stops and opens nothing. Otherwise it opens one fix pull request per failure, as the [outer loop](../../workflows/outer-loop.md) describes, and leaves a fix that touches `docs/specs/` for a person.

## Traces

- None. The gate is shared infrastructure and does not change a product requirement.
