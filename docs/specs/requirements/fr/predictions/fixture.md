# Fixture price

Price a home club against an away club, and reject a price the ratings cannot support.

- **FR-PRD-FIX-001** — The system shall price a home club against an away club for a stored competition and a stored season.
- **FR-PRD-FIX-002** — The season on a price request shall identify a stored season by its start year. A price taken from the published ratings shall use every finished match in the configured seasons.
- **FR-PRD-FIX-003** — The system shall return the home club's and the away club's attack, defence, and matches played.
- **FR-PRD-FIX-004** — The system shall return the expected goals for each side and the probabilities of a home win, a draw, and an away win.
- **FR-PRD-FIX-005** — The system shall return fair odds for a home win, a draw, and an away win. Each fair odd shall be the reciprocal of the matching probability.
- **FR-PRD-FIX-006** — The system shall report the number of matches fitted, the seasons fitted, each club's matches played, the minimum matches required, the model version, and the as-of date when the caller supplied one.
- **FR-PRD-FIX-007** — The system shall reject a price when the home club and the away club are the same club.
- **FR-PRD-FIX-008** — The system shall reject a price when the competition, the season, or either club is unknown.
- **FR-PRD-FIX-009** — The system shall reject a price when either club has fewer finished matches in the window used for the answer than the configured minimum ([NFR-ACC-FIT-003](../../nfr/accuracy/model.md)).
- **FR-PRD-FIX-010** — The system shall reject a price when a club, competition, or season identifier is missing or is not a positive integer, when the requested goal grid is outside the allowed range, or when a supplied as-of value is not a calendar date.
- **FR-PRD-FIX-011** — When the caller omits the goal grid, the system shall use the configured default ([NFR-ACC-FIT-002](../../nfr/accuracy/model.md)).
- **FR-PRD-FIX-012** — The system shall refuse to price a fixture from published ratings when no current ratings exist. The service shall still start while that is true.
