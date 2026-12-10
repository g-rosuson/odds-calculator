# Predictions — HTTP

Realizes [fr/predictions](../../../requirements/fr/predictions/index.md). Writing rules: [HTTP acceptance](../README.md).

## Routes

- Price a fixture — `GET /api/v1/predictions/{home_team_id}/{away_team_id}`

Query:

- `competition_id` — required integer
- `season_id` — required integer, the season start year
- `max_goals` — optional integer
- `as_of` — optional calendar date `YYYY-MM-DD`

## Files

- [fixture.md](./fixture.md) — `HTTP-PRD-FIX-*`
- [as-of.md](./as-of.md) — `HTTP-PRD-ASO-*`
