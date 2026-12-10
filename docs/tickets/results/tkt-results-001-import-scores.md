# TKT-RESULTS-001 — Import finished scores

`feat/tkt-results-001-import-scores`

Labels: `feature`

## User story

As an operator, I want a command that collects finished Premier League scores so that ratings publish when a season changes and stay in place when it does not.

## Definition of done

- [ ] Depends on [TKT-MODEL-001](../model/tkt-model-001-fit-dixon-coles.md)
- [ ] `app/ingestion/footballdata_client.py`, `app/ingestion/importer.py`, and `app/ingestion/cli.py` follow [ADR-0003](../../specs/architecture/adr/0003-idempotent-score-import.md). Tests use a fake `ResultsSource` and `tests/fixtures/results.json` (two seasons, enough clubs to fit, one club under five matches)
- [ ] [CLI-RES-IMP-001](../../specs/architecture/cli/results/import.md) through [CLI-RES-IMP-005](../../specs/architecture/cli/results/import.md) pass on Compose Postgres

## Traces

- [FR-RES-IMP-001](../../specs/requirements/fr/results/import.md)
- [FR-RES-IMP-002](../../specs/requirements/fr/results/import.md)
- [FR-RES-IMP-003](../../specs/requirements/fr/results/import.md)
- [FR-RES-IMP-004](../../specs/requirements/fr/results/import.md)
- [FR-RES-IMP-005](../../specs/requirements/fr/results/import.md)
- [FR-RES-IMP-006](../../specs/requirements/fr/results/import.md)
- [FR-RES-IMP-007](../../specs/requirements/fr/results/import.md)
- [FR-RES-IMP-008](../../specs/requirements/fr/results/import.md)
- [NFR-REL-RES-001](../../specs/requirements/nfr/reliability/results.md)
- [NFR-REL-RES-002](../../specs/requirements/nfr/reliability/results.md)
- [NFR-REL-RES-003](../../specs/requirements/nfr/reliability/results.md)
- [CLI-RES-IMP-001](../../specs/architecture/cli/results/import.md)
- [CLI-RES-IMP-002](../../specs/architecture/cli/results/import.md)
- [CLI-RES-IMP-003](../../specs/architecture/cli/results/import.md)
- [CLI-RES-IMP-004](../../specs/architecture/cli/results/import.md)
- [CLI-RES-IMP-005](../../specs/architecture/cli/results/import.md)
- [ADR-0003](../../specs/architecture/adr/0003-idempotent-score-import.md)
