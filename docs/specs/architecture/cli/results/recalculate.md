# CLI — Recalculate

`python -m app.ingestion.cli recalculate`

Fits from finished matches already held. Does not download scores.

## CLI-RES-REC-001 — Fit succeeds

Stored finished matches exist. The fit succeeds.

- Exit code: `0`
- A new current artifact is published
- Attack, defence, home advantage, and rho match a fit of those same matches

Traces:
- [FR-RES-REC-001](../../../requirements/fr/results/recalculate.md)
- [FR-RES-REC-002](../../../requirements/fr/results/recalculate.md)
- [FR-FIT-MDL-001](../../../requirements/fr/model/fit.md)
- [FR-FIT-MDL-003](../../../requirements/fr/model/fit.md)
- [NFR-REL-FIT-001](../../../requirements/nfr/reliability/ratings.md)

## CLI-RES-REC-002 — No matches or fit fails

No finished matches are stored, or the fit fails.

- Exit code: `1`
- Any previously published artifact stays current

Traces:
- [FR-RES-REC-003](../../../requirements/fr/results/recalculate.md)
- [FR-FIT-MDL-007](../../../requirements/fr/model/fit.md)
- [NFR-REL-FIT-002](../../../requirements/nfr/reliability/ratings.md)
