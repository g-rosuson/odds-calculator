# CLI — Import

`python -m app.ingestion.cli import`

Fetches each configured season, then fits when any season changed or when no current ratings exist.

## CLI-RES-IMP-001 — Scores unchanged

A current artifact exists. Every configured season downloads, and each season's finished scores match the scores already held.

- Exit code: `0`
- No match is added
- The current score document for each season stays current
- The current artifact id is unchanged

Traces:
- [FR-RES-IMP-003](../../../requirements/fr/results/import.md)
- [FR-RES-IMP-007](../../../requirements/fr/results/import.md)
- [NFR-REL-RES-001](../../../requirements/nfr/reliability/results.md)

## CLI-RES-IMP-002 — Scores changed

At least one season's finished scores differ from the scores already held, or no current artifact exists. The fit succeeds.

- Exit code: `0`
- Clubs are stored by name
- Matches for a changed season match the new scores
- One current score document remains for that season
- A new current artifact is published, and the previous artifact is no longer current

Traces:
- [FR-RES-IMP-001](../../../requirements/fr/results/import.md)
- [FR-RES-IMP-002](../../../requirements/fr/results/import.md)
- [FR-RES-IMP-004](../../../requirements/fr/results/import.md)
- [FR-RES-IMP-006](../../../requirements/fr/results/import.md)
- [FR-RES-IMP-007](../../../requirements/fr/results/import.md)
- [FR-FIT-MDL-003](../../../requirements/fr/model/fit.md)
- [NFR-REL-RES-002](../../../requirements/nfr/reliability/results.md)

## CLI-RES-IMP-003 — No finished matches

The collected seasons contain no match with both scores.

- Exit code: `1`
- No current artifact is published
- Any previously published artifact stays current

Traces:
- [FR-RES-IMP-008](../../../requirements/fr/results/import.md)
- [FR-FIT-MDL-007](../../../requirements/fr/model/fit.md)
- [NFR-REL-FIT-002](../../../requirements/nfr/reliability/ratings.md)

## CLI-RES-IMP-004 — Fit fails

Finished matches are present. The fit fails.

- Exit code: `1`
- The previously published artifact stays current

Traces:
- [FR-RES-IMP-008](../../../requirements/fr/results/import.md)
- [NFR-REL-FIT-002](../../../requirements/nfr/reliability/ratings.md)

## CLI-RES-IMP-005 — One season fails to download

The download for one configured season fails. The other seasons download.

- The failure is logged
- Seasons that downloaded are still collected
- Scores already held for a season that failed to download stay in place
- Exit code follows CLI-RES-IMP-001, CLI-RES-IMP-002, CLI-RES-IMP-003, or CLI-RES-IMP-004 from the seasons that were collected and from whether the fit then runs

Traces:
- [FR-RES-IMP-005](../../../requirements/fr/results/import.md)
- [NFR-REL-RES-003](../../../requirements/nfr/reliability/results.md)
