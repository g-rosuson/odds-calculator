# Doing the work

A Linear issue moved to **In Progress** starts this. A move to **Done** starts no agent. The branch does not exist yet. The move is the start.

One agent takes that issue. If several issues are In Progress and they do not depend on each other, each one gets its own agent.

## Before the pull request

On every ticket, finish each definition-of-done item and change it to `- [x]` in the ticket file when it is done. Do that before you open the pull request.

## What the agent does

1. Read the issue. It should say what done looks like, and which behavior to run.
2. Do the work on a new branch.
3. Open a pull request.
4. Comment the proof on that pull request.
5. Merge when the checks pass and the change stays inside the rules that already exist.
6. Move that Linear issue to **Done** only after the pull request has merged to the default branch. The routine can update the Linear issue that started the run. Until that merge, it leaves the issue where it is.

The proof is three things:

- The command it ran.
- The result. Say the status or the exit code, and the error code when it failed.
- A screenshot or a short video when there is something to look at.

A green check for a different behavior does not count. The proof has to match the issue.

## When it waits

The agent pings a person and does not merge when the change adds something the checks do not cover:

- A new requirement, or a change to what an existing one means.
- A new architecture decision.
- A new top-level package, a new dependency direction, or a new error code.

The person approves that change, or sends it back. The agent does not talk another agent into calling it done. Until that merge, it leaves the issue where it is.

## When a mistake comes back

Fix the one change, then stop the same mistake from landing again. Remove the bad option, or add a check that fails the next time someone writes it. Delete the old copies in the tree. A note on the pull request is not that check. The next agent never reads it.
