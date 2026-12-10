# Outer loop

A walk of the running service that finds bugs and opens a fix for each one. It starts when a pull request merges to the default branch, after the [inner loop](./inner-loop.md) is sound for the features it will touch. A walk over a weak inner loop repeats bad edits and spends more tokens on each repair.

If any driver path in the [feature map](./verification.md) is missing, stop and open nothing. Auto-merge stays off until those test files exist and pass. Until then, the ticket agent runs the driver rows that already exist before the pull request merges.

## Preconditions

- A repeated mistake already fails a check, or the API can no longer express it.
- Copies of the old pattern are gone from the tree.
- The feature-map driver runs, and the proof matches the scenario.
- Product code follows [layout](../coding-standards/layout.md): dependencies point inward, repositories own queries, adapters stay thin.

## Release walk

When a pull request merges to the default branch:

1. Start one cloud agent against that commit.
2. Run every row of the [feature map](./verification.md), including the failing paths those scenario files name: no finished matches, an unknown club, insufficient history, a missing artifact, a repeated import, a changed score.
3. Open one fix pull request per bug. The fix goes through the inner loop and the same GitHub Actions gate.
4. Leave a fix that touches `docs/specs/` for a person. Merge a fix that stays inside an existing ADR and an existing scenario once Actions passes and auto-merge is on.

Tan's team merges those fixes because the change inherits the framework rules and the agent has exercised it. Most product code no longer needs a deep read. Use that bar here for a fix that stays inside an existing ADR and an existing scenario.

## A person still reads

`CODEOWNERS` on `docs/specs/` requires a person for a requirement, an acceptance scenario, or an ADR. The agent also stops for a person on:

- A new top-level package, a new dependency direction, or a new error `code`.
- A failing proof, or a proof for a different feature than the one where the bug appeared.

## Signals

Read the rate of change beside the outcomes a caller can see.

| Signal | Read it as |
| --- | --- |
| Pull requests merged | How much is landing |
| Revert rate | How many of those merges were taken back. Tan's team held near 0.5% while volume rose. A bug repaired in a later pull request stays out of this rate, so read it with the next rows. |
| Feature-map failures | Import, recalculate, price, and as-of scenarios that fail on the walk |
| Accuracy and reliability | [NFR-ACC](../specs/requirements/nfr/accuracy/model.md), [results](../specs/requirements/nfr/reliability/results.md), [ratings](../specs/requirements/nfr/reliability/ratings.md), [service](../specs/requirements/nfr/reliability/service.md) |

The talk watches startup, typing, and switching chats, because those are the interactions an Electron client has to protect. This service protects a finished import that leaves current ratings, a recalculate that refits from stored scores, and a price whose document matches the traced scenario. Those are the rows to keep correct as more changes land.
