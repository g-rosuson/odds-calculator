# Inner loop

What happens on one change, and what happens when that change needs a correction. Finish this loop before any [release walk](./outer-loop.md).

## On a pull request

A cloud agent starts when a pull request opens on a branch whose name contains `tkt-`. It pushes to that same branch. It does not start again on its own later commits.

1. Read the ticket, then the pages linked from its traces, then the [coding standards](../coding-standards/README.md).
2. Implement inside the boundaries those pages name. A technical decision no ADR covers becomes an ADR first, then the code.
3. Format and lint with Ruff. Run the [driver](./verification.md) for every feature the change touches, when that row's test file exists.
4. Comment the proof on the pull request: feature name, command, scenario ids, and the outcome the scenario names.

GitHub Actions runs Ruff and pytest. The pull request merges when those checks pass. Stop without merging when the diff adds an ADR, an error `code`, or a top-level package. `CODEOWNERS` on `docs/specs/` requires a person for a requirement, an acceptance scenario, or an ADR.

## When a correction is needed

Do these in order.

1. Name the mistake in one sentence, and name the feature it affects.
2. Remove the choice when an API or a layout change can. Put the rule in the module [features](../coding-standards/features.md) assigns. When the choice has to remain, add a check that fails on the next occurrence. The message names the root cause and the module to edit. A test cites the scenario id, as [testing](../coding-standards/testing.md) requires.
3. Delete or rewrite every remaining copy of the old pattern, including a comment that justifies it. Leftover code is the example the next agent will copy.
4. Re-run the driver for that feature and keep the output.
5. Add one sentence to a standard or a skill only when steps 2–4 cannot carry the judgment. The next time that sentence is the correction, return to step 2.

Tan's order for a repeated mistake is the same sequence: a lint rule that stops new occurrences, then a cleanup of the old examples, then a verification path strong enough to show the behavior. Prose is the remainder.

## What a review reads

GitHub Actions reads Ruff and pytest. The pull request comment carries the proof that the traced scenario holds, and names any new constraint: a check, a boundary, or an ADR.

A person reads the design when the change adds a dependency direction, a requirement, an error `code`, or a top-level package.

## Where the tokens go

Once the boundaries exist, most of a session is verification. Tan describes a working split of about 70% of tokens on checking a change and about 20–30% on writing it. Match that split here. The boundaries are already chosen, and the long part is running the feature map.
