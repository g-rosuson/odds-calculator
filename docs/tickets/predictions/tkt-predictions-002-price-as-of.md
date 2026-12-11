# TKT-PREDICTIONS-002 — Price as of a past date

`feat/tkt-predictions-002-price-as-of`

Labels: `feature`

## User story

As a caller, I want a fixture priced as of a past date so that the answer uses earlier matches and the published ratings stay as they are.

## Definition of done

- [x] Depends on [TKT-PREDICTIONS-001](./tkt-predictions-001-price-fixture.md)
- [x] The prediction service fits a temporary model from stored matches dated before `as_of` and does not publish it ([ADR-0002](../../specs/architecture/adr/0002-published-ratings.md))
- [x] [HTTP-PRD-ASO-001](../../specs/architecture/http/predictions/as-of.md), [HTTP-PRD-ASO-002](../../specs/architecture/http/predictions/as-of.md), and [HTTP-PRD-ASO-003](../../specs/architecture/http/predictions/as-of.md) pass with `httpx.ASGITransport`

## Traces

- [FR-PRD-ASO-001](../../specs/requirements/fr/predictions/as-of.md)
- [FR-PRD-ASO-002](../../specs/requirements/fr/predictions/as-of.md)
- [FR-PRD-ASO-003](../../specs/requirements/fr/predictions/as-of.md)
- [FR-PRD-FIX-009](../../specs/requirements/fr/predictions/fixture.md)
- [FR-PRD-FIX-010](../../specs/requirements/fr/predictions/fixture.md)
- [NFR-REL-FIT-003](../../specs/requirements/nfr/reliability/ratings.md)
- [NFR-ACC-FIT-003](../../specs/requirements/nfr/accuracy/model.md)
- [HTTP-PRD-ASO-001](../../specs/architecture/http/predictions/as-of.md)
- [HTTP-PRD-ASO-002](../../specs/architecture/http/predictions/as-of.md)
- [HTTP-PRD-ASO-003](../../specs/architecture/http/predictions/as-of.md)
- [ADR-0002](../../specs/architecture/adr/0002-published-ratings.md)
