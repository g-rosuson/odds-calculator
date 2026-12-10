# Trust pyramid

Where time goes on the agent's environment. The wide base is a decision made once, in code. The tip is a judgment that still needs a written rule.

```text
                    prose
              rules and skills
           ─────────────────────
              verification
        run the service, then
        properties and models
        ─────────────────────────
           static checks
     lint, types, scenario tests
     ─────────────────────────────
         codebase and API
   layout, boundaries, deletions
```

The bottom two layers are deterministic. They behave the same on every change. Verification asks whether the result matches the request. Prose covers what the layers below still leave open.

## Layers in this repository

| Layer | What it owns | Where it lives |
| --- | --- | --- |
| Codebase and API | The shape agents copy. A wrong edit is hard to write. | [Layout](../coding-standards/layout.md), [features](../coding-standards/features.md), [ADRs](../specs/architecture/adr/README.md) |
| Static checks | What the code still permits, caught on every change. | [Python](../coding-standards/python.md) (Ruff, types), [testing](../coding-standards/testing.md) |
| Verification | Whether this change did what the ticket asked. | [Verification](./verification.md) |
| Prose | Judgment a check cannot express yet. | [Coding standards](../coding-standards/README.md), the [ticket skill](../../.agents/skills/writing-tickets/SKILL.md), these pages |

Spend design time from the base upward. A repeated review comment moves down the pyramid. It becomes an API or layout change when the mistake can disappear, or a check whose message tells the author what to fix when the code must still allow the choice.

## The tree is the pattern agents copy

The codebase is one of the largest inputs an agent sees. A workaround left in place is the pattern the next change copies, and each copy teaches the change after that.

Keep the tree as the pattern worth copying:

- Delete the deprecated path, the one-off patch, and the comment that explains why the patch was acceptable.
- Give the next failure a diagnostic that names the root cause and the module that owns the fix.

[Python](../coding-standards/python.md) keeps a comment to a reason the code cannot state, and a `TODO` to a ticket id. A warning meant to stop the next edit belongs in the check, where the edit fails. Tan's team learned this from timers: a `setTimeout` plus a comment that justified it spread until the app lagged. The comment recorded a local decision. The running system paid the combined cost.

Directory names are part of that input. `app/api`, `app/services`, `app/predictions`, `app/ingestion`, and `app/data` tell the agent which side a file is on. Imports point inward, as [layout](../coding-standards/layout.md) draws them. A new top-level package needs a reason those folders cannot carry. Tan's client uses the same idea with two top-level directories, `electron-renderer` and `electron-main`, plus a lint rule that forbids imports between them. The names teach the agent. The check holds the line when the agent misses the name.

## Nuance leaves product code

An API that needs judgment to use well is where repeated mistakes come from. Tan's client framework allows `useEffect` only inside framework APIs, so a reviewer of product code never has to decide whether this effect deserves an exception.

The same move is already the boundary in this repository:

- A product gate lives in the use-case. The route maps a typed error onto status and body.
- A query lives in `app/data/repositories.py`.
- The fit lives in `app/predictions`. Fair odds (`1 / probability`) are computed in the prediction service.
- A blocking call stays synchronous. `async def` is for a body that awaits.

When a review keeps catching the same drift, close it in that module or in a check. The reviewer then has one less decision on the next change.
