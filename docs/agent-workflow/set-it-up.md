# Set it up

Create the checks first. Then create the two routines. Leave both routines off until a bad change fails those checks on its own.

## Checks

On `main`, require the pull request checks before a merge. The checks are Ruff and pytest, from the `checks` workflow.

Leave auto-merge off until those checks are required and the feature-map driver files exist. After that, an agent may merge its own pull request when the checks pass and the change stays inside the existing rules.

A change under `docs/specs/` still needs a person. `CODEOWNERS` names who that is.

## Linear

Write the issue so an agent can act on it without guessing. Say what done looks like, and name the behavior to run.

## Routine: do the work

Trigger: a Linear issue moves to **In Progress**.

The routine starts one cloud agent for that issue. The agent follows [Doing the work](./doing-the-work.md). It opens the pull request itself. It can comment on the pull request, it can merge when the checks pass, and it can update that Linear issue. After the merge, it moves the issue to **Done**.

It does not run again on later pushes to that pull request. The checks cover those.

## Routine: review a merge

Trigger: a pull request merges to `main`.

The routine starts one cloud agent. The agent follows [Reviewing a merge](./reviewing-a-merge.md). It can open pull requests, comment, and merge a fix when the checks pass.

Create a pull request label named `review-fix`. In the routine, ignore a merge whose pull request has that label. The agent adds it to every fix it opens. Without that skip, each fix merges and starts another review.

## Leave them off until

- The `checks` workflow is required on `main`.
- The feature-map driver files exist and pass.
- `CODEOWNERS` still asks a person to review `docs/specs/`.

Until then an In Progress issue or a merge to `main` would start an agent that cannot reject a bad change.
