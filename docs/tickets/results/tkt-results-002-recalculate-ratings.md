# TKT-RESULTS-002 — Recalculate from stored matches

`feat/tkt-results-002-recalculate-ratings`

Labels: `feature`

## User story

As an operator, I want to refit ratings from scores already stored so that I can rebuild the current artifact without downloading again.

## Definition of done

- [x] Depends on [TKT-RESULTS-001](./tkt-results-001-import-scores.md)
- [x] `python -m app.ingestion.cli recalculate` fits from stored matches and does not download, per [ADR-0003](../../specs/architecture/adr/0003-idempotent-score-import.md)
- [x] [CLI-RES-REC-001](../../specs/architecture/cli/results/recalculate.md) and [CLI-RES-REC-002](../../specs/architecture/cli/results/recalculate.md) pass on Compose Postgres

## Traces

- [FR-RES-REC-001](../../specs/requirements/fr/results/recalculate.md)
- [FR-RES-REC-002](../../specs/requirements/fr/results/recalculate.md)
- [FR-RES-REC-003](../../specs/requirements/fr/results/recalculate.md)
- [FR-FIT-MDL-001](../../specs/requirements/fr/model/fit.md)
- [NFR-REL-FIT-001](../../specs/requirements/nfr/reliability/ratings.md)
- [NFR-REL-FIT-002](../../specs/requirements/nfr/reliability/ratings.md)
- [CLI-RES-REC-001](../../specs/architecture/cli/results/recalculate.md)
- [CLI-RES-REC-002](../../specs/architecture/cli/results/recalculate.md)
- [ADR-0003](../../specs/architecture/adr/0003-idempotent-score-import.md)
