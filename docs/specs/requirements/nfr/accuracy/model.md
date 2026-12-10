# Model accuracy

Measurable fit and price rules. Functional fit and pricing behavior is under `fr/model/` and `fr/predictions/`.

## Fit window

- **NFR-ACC-FIT-001** — The weight of a match shall be exp(−0.001 × the number of days since that match).
- **NFR-ACC-FIT-002** — The default goal grid shall be 10. A caller-supplied goal grid shall be an integer from 1 to 15 inclusive.
- **NFR-ACC-FIT-003** — The minimum number of finished matches required to price a club shall be 5, counted in the window used for that answer.
- **NFR-ACC-FIT-004** — The published model version shall be `dixon-coles-v1`.
- **NFR-ACC-FIT-005** — The competition configuration shall name competition id 1, competition name `ENG Premier League`, and seasons `2024-2025`, `2025-2026`, and `2026-2027`. A season's identifier shall be the start year of its name.

## Prices

- **NFR-ACC-PRD-001** — Each returned fair odd shall equal 1 divided by the matching probability.
- **NFR-ACC-PRD-002** — The returned home-win, draw, and away-win probabilities shall sum to 1.
