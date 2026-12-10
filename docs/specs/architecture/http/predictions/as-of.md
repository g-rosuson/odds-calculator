# HTTP — As-of price

`GET /api/v1/predictions/{home_team_id}/{away_team_id}?competition_id=&season_id=&as_of=`

The published-ratings document is [HTTP-PRD-FIX-001](./fixture.md). This file covers the calendar-date query only.

## HTTP-PRD-ASO-001 — Date-specific price

Stored clubs, competition, and season. `as_of` is a calendar date. Enough finished matches dated before that day exist to fit, and both clubs meet the minimum inside that window. The temporary fit uses those stored matches and does not require a current artifact.

- Request:
  - Path and required query: same as [HTTP-PRD-FIX-001](./fixture.md)
  - Query: `as_of` = `YYYY-MM-DD`
- Response:
  - Status: `200`
  - Body: the HTTP-PRD-FIX-001 document, with `data_quality.as_of` equal to the requested date
  - Probabilities sum to 1, and each fair odd is 1 divided by the matching probability
  - After the response, the current artifact id is the same as before the request

Traces:
- [FR-PRD-ASO-001](../../../requirements/fr/predictions/as-of.md)
- [FR-PRD-ASO-002](../../../requirements/fr/predictions/as-of.md)
- [FR-PRD-FIX-004](../../../requirements/fr/predictions/fixture.md)
- [FR-PRD-FIX-005](../../../requirements/fr/predictions/fixture.md)
- [FR-PRD-FIX-006](../../../requirements/fr/predictions/fixture.md)
- [NFR-REL-FIT-003](../../../requirements/nfr/reliability/ratings.md)
- [NFR-ACC-PRD-001](../../../requirements/nfr/accuracy/model.md)
- [NFR-ACC-PRD-002](../../../requirements/nfr/accuracy/model.md)

## HTTP-PRD-ASO-002 — Bad calendar date

- Request:
  - Path and required query otherwise valid
  - Query: `as_of` is not a calendar date `YYYY-MM-DD`
- Response:
  - Status: `400`
  - Body: `{ "detail": { "code": "invalid_parameters", "message": string } }`

Traces:
- [FR-PRD-FIX-010](../../../requirements/fr/predictions/fixture.md)

## HTTP-PRD-ASO-003 — Date-specific fit fails

`as_of` is a valid calendar date. The temporary fit cannot be produced, including when no finished match is dated before that day.

- Request:
  - Path and required query otherwise valid
  - Query: `as_of` = `YYYY-MM-DD` for which the fit fails
- Response:
  - Status: `500`
  - Body: `{ "detail": { "code": "internal_error", "message": string } }`
  - After the response, the current artifact id is the same as before the request

Traces:
- [FR-PRD-ASO-003](../../../requirements/fr/predictions/as-of.md)
- [NFR-REL-FIT-003](../../../requirements/nfr/reliability/ratings.md)
