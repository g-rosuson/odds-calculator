# HTTP acceptance

API-boundary scenarios that realize FRs. Not requirements — see [requirements](../../requirements/README.md).

OpenAPI is the machine-readable contract when it is added. These docs are the human-readable, ID-traced scenarios for tests and implementation.

## Rules

- One file per capability (mirrors `specs/requirements/fr/<domain>/`)
- Route once at the top of the file (or section)
- Each scenario: unique ID, linked FR(s) / NFR(s), then status + assertable body shape
- No “shall” language; do not restate domain intent
- This service has no UI client — see [client acceptance](../client/README.md)
- Pin fields tests assert; leave a later OpenAPI document to repeat the full schema

## Identifiers

Pattern: `HTTP-<DOMAIN>-<CAPABILITY>-###`  
Examples: `HTTP-PRD-FIX-001`, `HTTP-PRD-ASO-001`

Each capability has its own sequence. Never renumber. Retired IDs stay unused.

Tests and implementation cite the HTTP ID (and may also cite the FR). Every HTTP ID cites at least one FR.

## Response bodies

Success is the prediction document. There is no success wrapper.

`as_of` is a calendar date `YYYY-MM-DD`, or `null` when the caller omitted it. Probabilities, odds, ratings, and expected goals are JSON numbers.

Error body, for every error status below:

```text
{ "detail": { "code": string, "message": string } }
```

`message` is a non-empty string. `code` is one of:

- `invalid_parameters` — status 400
- `not_found` — status 404
- `insufficient_history` — status 422
- `model_unavailable` — status 503
- `internal_error` — status 500

Status 422 is `insufficient_history` only. A malformed parameter is 400 `invalid_parameters`.

## Domain index

Each `http/<domain>/index.md` lists canonical routes and links to scenario files only. Do not repeat these rules there.

- [predictions/](./predictions/index.md) — `HTTP-PRD-*`
