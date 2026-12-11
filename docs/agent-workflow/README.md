# Agent workflow

How work starts, how the agent proves it, and how a merge is reviewed.

This follows Lauren Tan, [All Code Is Slop (Except Mine)](https://ai.engineer/talks/O_zcc6Xl12g-all-code-is-slop-except-mine). Trust comes from the code and the checks around the agent. A second agent reading the diff is the weakest check you can add. The next agent copies the code that merged, not the comment on the pull request.

Two events start an agent. Nothing else does.

1. A Linear issue moves to **In Progress**. That starts the agent that does the work. A move to **Done** starts no agent. The same agent moves the issue to **Done** only after the pull request has merged to the default branch. Until that merge, it leaves the issue where it is.
2. A pull request merges to **main**. That starts the agent that reviews what just shipped. Main is production.

Keep both off until a bad change already fails a check on its own. Turning them on earlier only makes more changes that nothing can reject.

## Where the time goes

Spend effort in this order. The top of the list is the part that lasts.

1. Make the wrong edit hard to write. Shape the API and the folders so the easy path is the right one.
2. Catch what the code still allows. Lint and tests fail the pull request.
3. Prove this change did what was asked. Run it. Save the command, the result, and a screenshot or video when there is something to look at.
4. Write a rule only for a judgment a check cannot carry. The next time that rule is the correction, go back to step 1.

When an agent repeats a mistake, remove the option or add a check that fails the next time. Then delete the old copies. A comment that tells the next agent not to do it again does not hold.

## Pages

1. [Doing the work](./doing-the-work.md) — In Progress starts an agent, Done starts no agent, and the agent moves the issue to Done only after merge
2. [Reviewing a merge](./reviewing-a-merge.md) — a merge to main starts the review
3. [Set it up](./set-it-up.md) — create the two routines and the checks
