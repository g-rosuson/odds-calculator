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
- [ ] You, after this change is on the default branch: require that Actions check before merge. Leave auto-merge off until the checks are required and the feature-map driver files named in [Set it up](../../agent-workflow/set-it-up.md) exist and pass.
- [ ] You, in the Grok Build Automations editor, after `docs/agent-workflow/` is on the default branch: create the ticket agent. Trigger is a Linear issue moved to Ready. It follows [Doing the work](../../agent-workflow/doing-the-work.md), opens the pull request, comments the proof, and does not run again on later pushes.
- [ ] You, in the same editor: create the release walk. Trigger is a pull request merged to the default branch. It follows [Reviewing a merge](../../agent-workflow/reviewing-a-merge.md). If the command for that behavior is missing, it stops and opens nothing. A fix that touches `docs/specs/` waits for a person.

## Traces

- None. The gate is shared infrastructure and does not change a product requirement.
