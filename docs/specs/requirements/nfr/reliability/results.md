# Results reliability

How reliably score collection keeps a single current copy of each season. Functional import behavior is under `fr/results/import.md`.

- **NFR-REL-RES-001** — Importing the same finished scores a second time shall add no match and shall leave the current scores for that season in place.
- **NFR-REL-RES-002** — When a season's scores change, the system shall keep a single current copy of that season and shall publish a new set of ratings.
- **NFR-REL-RES-003** — A failed download for one season shall leave the scores already held for the other seasons in place.
