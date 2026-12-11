# TKT-MODEL-001 — Fit and publish Dixon-Coles ratings

`feat/tkt-model-001-fit-dixon-coles`

Labels: `feature`

## User story

As an operator, I want finished matches turned into one current rating set so that each club has attack, defence, and a saved model file.

## Definition of done

- [x] Depends on [TKT-PLATFORM-002](../platform/tkt-platform-002-schema-and-repositories.md)
- [x] `app/predictions/base.py` and `app/predictions/dixon_coles.py` fit, save, load, and parse parameters as in [ADR-0001](../../specs/architecture/adr/0001-dixon-coles-model.md)
- [x] Publish writes the pickle, then one transaction supersedes the previous artifact and inserts team ratings, as in [ADR-0002](../../specs/architecture/adr/0002-published-ratings.md)
- [x] A fit with no finished matches, or a fit that fails, leaves any previously published ratings in place ([FR-FIT-MDL-007](../../specs/requirements/fr/model/fit.md), [NFR-REL-FIT-002](../../specs/requirements/nfr/reliability/ratings.md))
- [x] Unit tests cite [ADR-0001](../../specs/architecture/adr/0001-dixon-coles-model.md) for spaced parameter names, [NFR-ACC-PRD-001](../../specs/requirements/nfr/accuracy/model.md), and [NFR-ACC-PRD-002](../../specs/requirements/nfr/accuracy/model.md). One real fit on a stored frame returns probabilities that sum to 1

## Traces

- [FR-FIT-MDL-001](../../specs/requirements/fr/model/fit.md)
- [FR-FIT-MDL-002](../../specs/requirements/fr/model/fit.md)
- [FR-FIT-MDL-003](../../specs/requirements/fr/model/fit.md)
- [FR-FIT-MDL-004](../../specs/requirements/fr/model/fit.md)
- [FR-FIT-MDL-005](../../specs/requirements/fr/model/fit.md)
- [FR-FIT-MDL-006](../../specs/requirements/fr/model/fit.md)
- [FR-FIT-MDL-007](../../specs/requirements/fr/model/fit.md)
- [NFR-ACC-FIT-001](../../specs/requirements/nfr/accuracy/model.md)
- [NFR-ACC-FIT-004](../../specs/requirements/nfr/accuracy/model.md)
- [NFR-ACC-PRD-001](../../specs/requirements/nfr/accuracy/model.md)
- [NFR-ACC-PRD-002](../../specs/requirements/nfr/accuracy/model.md)
- [NFR-REL-FIT-002](../../specs/requirements/nfr/reliability/ratings.md)
- [ADR-0001](../../specs/architecture/adr/0001-dixon-coles-model.md)
- [ADR-0002](../../specs/architecture/adr/0002-published-ratings.md)
