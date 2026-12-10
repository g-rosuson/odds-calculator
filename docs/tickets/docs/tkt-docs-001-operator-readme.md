# TKT-DOCS-001 — Document operator commands

`docs/tkt-docs-001-operator-readme`

Labels: `docs`

## User story

As an operator, I want the README to show the fit, the import and recalculate commands, and a price request so that I can run the service without reading the source.

## Definition of done

- [ ] Depends on [TKT-RESULTS-002](../results/tkt-results-002-recalculate-ratings.md) and [TKT-PREDICTIONS-002](../predictions/tkt-predictions-002-price-as-of.md)
- [ ] README states the fit inputs, `xi`, and fair odds as the reciprocal of probability, and links [FR-FIT-MDL-001](../../specs/requirements/fr/model/fit.md), [NFR-ACC-FIT-001](../../specs/requirements/nfr/accuracy/model.md), and [FR-PRD-FIX-005](../../specs/requirements/fr/predictions/fixture.md)
- [ ] README gives the import and recalculate commands from [CLI acceptance](../../specs/architecture/cli/README.md) and a curl example for [HTTP-PRD-FIX-001](../../specs/architecture/http/predictions/fixture.md)

## Traces

- [FR-FIT-MDL-001](../../specs/requirements/fr/model/fit.md)
- [FR-PRD-FIX-005](../../specs/requirements/fr/predictions/fixture.md)
- [NFR-ACC-FIT-001](../../specs/requirements/nfr/accuracy/model.md)
- [CLI acceptance](../../specs/architecture/cli/README.md)
- [HTTP-PRD-FIX-001](../../specs/architecture/http/predictions/fixture.md)
