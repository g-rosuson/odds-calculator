# Workflows

How an agent changes this repository so the code stays trustworthy as the number of changes grows.

The method follows Lauren Tan, [All Code Is Slop (Except Mine)](https://ai.engineer/talks/O_zcc6Xl12g-all-code-is-slop-except-mine) (AI Engineer, November 2026). Trust comes from the environment the agent works in: constraints in the code, checks that fail closed, and proof that the change did what was asked.

Requirements say what the system does. Architecture says how a boundary behaves. Coding standards say how to write the code. Tickets name the slice. These pages say how to spend a correction, a review, and a release.

## How a change runs

Two Grok Build automations start cloud agents. There is no separate harness.

- **Ticket agent.** A pull request opened on a branch whose name contains `tkt-` starts it. It implements the ticket, pushes to that branch, and comments the proof. GitHub Actions runs Ruff and pytest. The pull request merges when those checks pass.
- **Release walk.** A pull request merged to the default branch starts it, once every feature-map test file exists. Until then the walk stops and opens nothing.

Auto-merge stays off until those test files exist and pass. `CODEOWNERS` on `docs/specs/` requires a person for a requirement, an acceptance scenario, or an ADR.

## Pages

Read in order. Later pages assume the earlier ones.

1. [Trust pyramid](./trust-pyramid.md) — where engineering time goes
2. [Inner loop](./inner-loop.md) — what to do each time an agent is corrected
3. [Verification](./verification.md) — feature map, drivers, and the proof a reviewer reads
4. [Outer loop](./outer-loop.md) — release walk and merge, after the inner loop is sound

## Order of investment

1. Make the wrong edit hard to express.
2. Catch the edits the code still allows.
3. Prove the behavior the ticket asked for.
4. Write prose only for judgment the checks cannot carry.
5. Automate a release walk once steps 1–4 hold for every feature that walk touches.

A release walk repeats the inner loop. The inner loop has to be sound first, or the walk spends its tokens repairing copies of the same mistake.
