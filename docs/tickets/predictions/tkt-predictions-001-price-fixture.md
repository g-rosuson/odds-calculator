# TKT-PREDICTIONS-001 — Price a fixture from published ratings

`feat/tkt-predictions-001-price-fixture`

Labels: `feature`

## User story

As a caller, I want a fixture price from the published ratings so that I get each club's attack and defence and the fair odds.

## Definition of done

- [x] Depends on [TKT-MODEL-001](../model/tkt-model-001-fit-dixon-coles.md)
- [x] `app/api/routes/predictions.py` calls `app/services/prediction_service.py`, which calls the prediction module, per the [architecture boundaries](../../specs/architecture/README.md). Response fields live in `app/api/schemas/prediction.py`
- [x] The service reloads the pickle when the current artifact id has changed ([NFR-REL-API-002](../../specs/requirements/nfr/reliability/service.md), [ADR-0002](../../specs/architecture/adr/0002-published-ratings.md))
- [x] [HTTP-PRD-FIX-001](../../specs/architecture/http/predictions/fixture.md) through [HTTP-PRD-FIX-009](../../specs/architecture/http/predictions/fixture.md) pass with `httpx.ASGITransport`

## Traces

- [FR-PRD-FIX-001](../../specs/requirements/fr/predictions/fixture.md)
- [FR-PRD-FIX-002](../../specs/requirements/fr/predictions/fixture.md)
- [FR-PRD-FIX-003](../../specs/requirements/fr/predictions/fixture.md)
- [FR-PRD-FIX-004](../../specs/requirements/fr/predictions/fixture.md)
- [FR-PRD-FIX-005](../../specs/requirements/fr/predictions/fixture.md)
- [FR-PRD-FIX-006](../../specs/requirements/fr/predictions/fixture.md)
- [FR-PRD-FIX-007](../../specs/requirements/fr/predictions/fixture.md)
- [FR-PRD-FIX-008](../../specs/requirements/fr/predictions/fixture.md)
- [FR-PRD-FIX-009](../../specs/requirements/fr/predictions/fixture.md)
- [FR-PRD-FIX-010](../../specs/requirements/fr/predictions/fixture.md)
- [FR-PRD-FIX-011](../../specs/requirements/fr/predictions/fixture.md)
- [FR-PRD-FIX-012](../../specs/requirements/fr/predictions/fixture.md)
- [FR-PRD-ASO-004](../../specs/requirements/fr/predictions/as-of.md)
- [NFR-ACC-FIT-002](../../specs/requirements/nfr/accuracy/model.md)
- [NFR-ACC-FIT-003](../../specs/requirements/nfr/accuracy/model.md)
- [NFR-ACC-FIT-004](../../specs/requirements/nfr/accuracy/model.md)
- [NFR-ACC-PRD-001](../../specs/requirements/nfr/accuracy/model.md)
- [NFR-ACC-PRD-002](../../specs/requirements/nfr/accuracy/model.md)
- [NFR-REL-API-001](../../specs/requirements/nfr/reliability/service.md)
- [NFR-REL-API-002](../../specs/requirements/nfr/reliability/service.md)
- [HTTP-PRD-FIX-001](../../specs/architecture/http/predictions/fixture.md)
- [HTTP-PRD-FIX-002](../../specs/architecture/http/predictions/fixture.md)
- [HTTP-PRD-FIX-003](../../specs/architecture/http/predictions/fixture.md)
- [HTTP-PRD-FIX-004](../../specs/architecture/http/predictions/fixture.md)
- [HTTP-PRD-FIX-005](../../specs/architecture/http/predictions/fixture.md)
- [HTTP-PRD-FIX-006](../../specs/architecture/http/predictions/fixture.md)
- [HTTP-PRD-FIX-007](../../specs/architecture/http/predictions/fixture.md)
- [HTTP-PRD-FIX-008](../../specs/architecture/http/predictions/fixture.md)
- [HTTP-PRD-FIX-009](../../specs/architecture/http/predictions/fixture.md)
- [ADR-0002](../../specs/architecture/adr/0002-published-ratings.md)
