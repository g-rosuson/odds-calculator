# HTTP — Fixture price

`GET /api/v1/predictions/{home_team_id}/{away_team_id}?competition_id=&season_id=`

Optional query: `max_goals`. Date-specific prices are in [as-of.md](./as-of.md).

## HTTP-PRD-FIX-001 — Published ratings

Both clubs are known, distinct, and each has at least the configured minimum of fitted matches. A current artifact exists. `as_of` is omitted.

- Request:
  - Path: `home_team_id`, `away_team_id` — distinct positive integers of stored clubs
  - Query: `competition_id`, `season_id` — integers of a stored competition and season
  - Query: `max_goals` omitted, or an integer from 1 to 15
- Response:
  - Status: `200`
  - Body:

```text
{
  match: {
    home_team_id: number,
    home_team: string,
    away_team_id: number,
    away_team: string,
    competition_id: number,
    season_id: number
  },
  home_metrics: { attack: number, defence: number, matches_played: number },
  away_metrics: { attack: number, defence: number, matches_played: number },
  prediction: {
    model: "dixon-coles",
    expected_home_goals: number,
    expected_away_goals: number,
    probabilities: { home_win: number, draw: number, away_win: number },
    fair_odds: { home_win: number, draw: number, away_win: number }
  },
  data_quality: {
    matches_fitted: number,
    seasons_fitted: string[],
    home_matches_played: number,
    away_matches_played: number,
    min_matches_required: number,
    model_version: string,
    as_of: null
  }
}
```

  - `match` echoes the requested ids, club names, `competition_id`, and `season_id`
  - `home_metrics.matches_played` equals `data_quality.home_matches_played`; the away pair matches the same way
  - `probabilities.home_win + probabilities.draw + probabilities.away_win` equals 1
  - each `fair_odds` value equals 1 divided by the matching probability
  - `data_quality.model_version` is `dixon-coles-v1`
  - `data_quality.min_matches_required` is 5
  - `data_quality.seasons_fitted` lists the configured season names

Traces:
- [FR-PRD-FIX-001](../../../requirements/fr/predictions/fixture.md)
- [FR-PRD-FIX-002](../../../requirements/fr/predictions/fixture.md)
- [FR-PRD-FIX-003](../../../requirements/fr/predictions/fixture.md)
- [FR-PRD-FIX-004](../../../requirements/fr/predictions/fixture.md)
- [FR-PRD-FIX-005](../../../requirements/fr/predictions/fixture.md)
- [FR-PRD-FIX-006](../../../requirements/fr/predictions/fixture.md)
- [FR-PRD-FIX-011](../../../requirements/fr/predictions/fixture.md)
- [FR-PRD-ASO-004](../../../requirements/fr/predictions/as-of.md)
- [NFR-ACC-FIT-004](../../../requirements/nfr/accuracy/model.md)
- [NFR-ACC-FIT-005](../../../requirements/nfr/accuracy/model.md)
- [NFR-ACC-PRD-001](../../../requirements/nfr/accuracy/model.md)
- [NFR-ACC-PRD-002](../../../requirements/nfr/accuracy/model.md)

## HTTP-PRD-FIX-002 — Unknown competition, season, or club

- Request:
  - Path and query otherwise well formed
  - Values: `competition_id`, `season_id`, `home_team_id`, or `away_team_id` names a row that is not stored
- Response:
  - Status: `404`
  - Body: `{ "detail": { "code": "not_found", "message": string } }`

Traces:
- [FR-PRD-FIX-008](../../../requirements/fr/predictions/fixture.md)

## HTTP-PRD-FIX-003 — Same club both sides

- Request:
  - Path: `home_team_id` and `away_team_id` are the same stored club
  - Query: stored `competition_id` and `season_id`
- Response:
  - Status: `400`
  - Body: `{ "detail": { "code": "invalid_parameters", "message": string } }`

Traces:
- [FR-PRD-FIX-007](../../../requirements/fr/predictions/fixture.md)

## HTTP-PRD-FIX-004 — Bad identifier

- Request:
  - A path id or a required query id is not an integer, or is not positive
- Response:
  - Status: `400`
  - Body: `{ "detail": { "code": "invalid_parameters", "message": string } }`

Traces:
- [FR-PRD-FIX-010](../../../requirements/fr/predictions/fixture.md)

## HTTP-PRD-FIX-005 — Goal grid out of range

- Request:
  - Clubs, competition, and season otherwise valid
  - Query: `max_goals` is not an integer, or is outside 1–15 inclusive
- Response:
  - Status: `400`
  - Body: `{ "detail": { "code": "invalid_parameters", "message": string } }`

Traces:
- [FR-PRD-FIX-010](../../../requirements/fr/predictions/fixture.md)
- [NFR-ACC-FIT-002](../../../requirements/nfr/accuracy/model.md)

## HTTP-PRD-FIX-006 — Missing competition or season

- Request:
  - Path ids well formed
  - Query: `competition_id` or `season_id` absent
- Response:
  - Status: `400`
  - Body: `{ "detail": { "code": "invalid_parameters", "message": string } }`

Traces:
- [FR-PRD-FIX-010](../../../requirements/fr/predictions/fixture.md)

## HTTP-PRD-FIX-007 — Insufficient history

Both clubs are stored. At least one has fewer finished matches in the fitted window than the configured minimum.

- Request:
  - Path and query otherwise valid for HTTP-PRD-FIX-001
  - Values: a stored club below the minimum
- Response:
  - Status: `422`
  - Body: `{ "detail": { "code": "insufficient_history", "message": string } }`

Traces:
- [FR-PRD-FIX-009](../../../requirements/fr/predictions/fixture.md)
- [NFR-ACC-FIT-003](../../../requirements/nfr/accuracy/model.md)

## HTTP-PRD-FIX-008 — No published ratings

`as_of` is omitted. No current artifact exists. The process is running.

- Request:
  - Path and query otherwise valid
- Response:
  - Status: `503`
  - Body: `{ "detail": { "code": "model_unavailable", "message": string } }`

Traces:
- [FR-PRD-FIX-012](../../../requirements/fr/predictions/fixture.md)
- [NFR-REL-API-001](../../../requirements/nfr/reliability/service.md)

## HTTP-PRD-FIX-009 — Ratings published after startup

A current artifact exists. A newer artifact is then published. The process is not restarted.

- Request:
  - Same shape as HTTP-PRD-FIX-001, issued after the newer artifact is current
- Response:
  - Status: `200`
  - Body: same document as HTTP-PRD-FIX-001
  - `home_metrics` and `away_metrics` are the attack, defence, and matches played from the newer artifact

Traces:
- [FR-PRD-FIX-001](../../../requirements/fr/predictions/fixture.md)
- [NFR-REL-API-002](../../../requirements/nfr/reliability/service.md)
