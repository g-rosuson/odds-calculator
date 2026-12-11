# Reviewing a merge

A pull request merged to `main` starts this. `main` is production.

This pass reviews the behavior that just shipped. It does not read the diff and decide it is happy. The checks already did that before the merge. What is left is to run the product the way a user would, and to open a fix for each bug that run finds.

The agent that did the work is the one that moves the Linear issue to **Done**. This pass leaves that issue where it is.

## What the agent does

1. Skip the run when the merged pull request carries the `review-fix` label. Those merges are fixes from this same pass. Starting again on them would never stop.
2. Run every behavior a user can reach, including the paths that should fail. Those commands are the feature map. [Doing the work](./doing-the-work.md) says the proof has to match that behavior. If a driver file in that map is missing, stop and open nothing.
3. Open one pull request per bug. Label it `review-fix`.
4. Put the same proof on it: the command, the result, and a screenshot or video when there is something to look at.
5. Merge the fix when the checks pass and the proof matches the bug.

A fix that adds a new requirement, a new architecture decision, a new package, a new dependency direction, or a new error code waits for a person. A fix that touches `docs/specs/` waits for a person. So does a proof that fails, or a proof for a different behavior than the bug.

## What a person looks at

The proof, when the checks cannot judge the change. Most product changes do not need a person to read the code. The code is already inside rules that reject the known mistakes, and the pull request did not merge until the checks passed.
