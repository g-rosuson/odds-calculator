# As-of price

Price a fixture from matches played before a calendar date, without changing the published ratings.

- **FR-PRD-ASO-001** — When the caller supplies a calendar date, the system shall price the fixture from finished matches whose match date is before that date.
- **FR-PRD-ASO-002** — A date-specific price shall leave the published ratings unchanged.
- **FR-PRD-ASO-003** — When a date-specific fit fails, the system shall fail the price and shall leave the published ratings unchanged.
- **FR-PRD-ASO-004** — When the caller omits the date, the system shall price the fixture from the published ratings ([FR-PRD-FIX-001](./fixture.md)).
