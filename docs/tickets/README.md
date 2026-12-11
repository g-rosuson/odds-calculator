# Tickets

Work slices that break the SRS into implementable units. Not a status board — no open/done fields. Completion lives in git / PRs.

Implement a ticket by [coding standards](../coding-standards/README.md).

How to author tickets: [`.agents/skills/writing-tickets/SKILL.md`](../../.agents/skills/writing-tickets/SKILL.md).  
For FR / HTTP / CLIENT IDs, prose, and where a behavior belongs in the SRS stack, follow [`.agents/skills/writing-docs/SKILL.md`](../../.agents/skills/writing-docs/SKILL.md).

## Layout

```text
docs/tickets/
├── README.md
└── <domain>/
    └── tkt-<domain>-###-<slug>.md
```

- One ticket per file
- Domain folder matches the ID domain (`platform`, `model`, `results`, …)
- Filename: lowercase id + short kebab slug

## ID

`TKT-<DOMAIN>-###` — e.g. `TKT-RESULTS-001`

Per-domain sequence. Next free only. Never renumber. Retired IDs stay unused.

## Labels

Purpose only. Inline after the branch line:

| Label     | Use                                     |
| --------- | --------------------------------------- |
| `feature` | New or extended product behavior        |
| `fix`     | Correct broken behavior                 |
| `chore`   | Non-user-facing / shared infrastructure |
| `docs`    | Specs or guides only                    |
| `spike`   | Time-boxed investigation                |

## Shape

```markdown
# TKT-<DOMAIN>-### — Short title

`feat/tkt-<domain>-###-<slug>`

Labels: `feature`

## User story

As a …, I want … so that ….

## Definition of done

- [ ] …
- [ ] …

## Traces

- [FR-…](../../specs/requirements/…)
```

- **Branch** — `<prefix>/tkt-<domain>-###-<slug>` directly under the title. Prefix from the label: `feature` → `feat`, otherwise the label (`fix`, `chore`, `docs`, `spike`)
- **User story** — one short As a / I want / so that (or equivalent)
- **DoD** — checklist for this slice; link acceptance scenarios instead of rewriting them
- **Traces** — relative links to FR (required when product-facing); HTTP/CLI when relevant
- No status, assignees, or estimates in the body

## Implementation order

Build down the list. Later tickets assume the earlier ones in their dependency line.

1. [TKT-WORKFLOW-001](./workflow/tkt-workflow-001-agent-cycle.md) — Ruff and pytest gate, then the two automations
2. [TKT-WORKFLOW-002](./workflow/tkt-workflow-002-linear-done.md) — move the Linear issue to Done after the work merges
3. [TKT-PLATFORM-001](./platform/tkt-platform-001-scaffold-service.md) — process, settings, Compose
4. [TKT-PLATFORM-002](./platform/tkt-platform-002-schema-and-repositories.md) — tables and repositories
5. [TKT-MODEL-001](./model/tkt-model-001-fit-dixon-coles.md) — fit and publish ratings
6. [TKT-RESULTS-001](./results/tkt-results-001-import-scores.md) — download scores and fit when they change
7. [TKT-RESULTS-002](./results/tkt-results-002-recalculate-ratings.md) — refit from stored scores
8. [TKT-PREDICTIONS-001](./predictions/tkt-predictions-001-price-fixture.md) — price from published ratings
9. [TKT-PREDICTIONS-002](./predictions/tkt-predictions-002-price-as-of.md) — price as of a past date
10. [TKT-DOCS-001](./docs/tkt-docs-001-operator-readme.md) — operator commands

## Domains

- [workflow](./workflow/) — `TKT-WORKFLOW-*`
- [platform](./platform/) — `TKT-PLATFORM-*`
- [model](./model/) — `TKT-MODEL-*`
- [results](./results/) — `TKT-RESULTS-*`
- [predictions](./predictions/) — `TKT-PREDICTIONS-*`
- [docs](./docs/) — `TKT-DOCS-*`
