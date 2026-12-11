# TKT-WORKFLOW-002 — Move the Linear issue to Done when the work merges

`chore/tkt-workflow-002-linear-done`

Labels: `chore`

## User story

As a maintainer, I want the agent that lands an issue to move that Linear issue to Done so that In Progress is work that has not merged.

## Definition of done

- [x] Depends on [TKT-WORKFLOW-001](./tkt-workflow-001-agent-cycle.md). The ticket agent already exists.
- [ ] Moving an issue to **Done** starts no agent.
- [ ] The do-the-work routine can update the Linear issue that started it.
- [ ] You, in the Grok Build Automations editor: that agent moves the issue to **Done** only after its pull request has merged to the default branch, as [Doing the work](../../agent-workflow/doing-the-work.md) describes. Until that merge, it leaves the issue where it is.

## Traces

- None. Moving the Linear issue is shared workflow and does not change a product requirement.
