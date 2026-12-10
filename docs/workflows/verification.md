# Verification

How an agent shows that a change matches the request, and how a reviewer reads that show.

The agent runs the service with the same drivers a person uses. The surfaces a caller can exercise are the HTTP API and the ingestion CLI. Pytest is the reusable driver ([testing](../coding-standards/testing.md)). Use the commands below on every ticket. Reusing the driver keeps each run comparable, and the driver itself can be tested.

## Feature map

The map is the service from the caller's point of view. Use these names in the ticket, the prompt, and the proof, so "price that match" and "the odds endpoint" resolve to the same row.

| Feature | Caller reaches it by | Driver | Proof |
| --- | --- | --- | --- |
| Import scores | `python -m app.ingestion.cli import` | `uv run pytest tests/ingestion/test_import.py` | Exit code and current ratings in [import](../specs/architecture/cli/results/import.md) (`CLI-RES-IMP-*`) |
| Recalculate ratings | `python -m app.ingestion.cli recalculate` | `uv run pytest tests/ingestion/test_recalculate.py` | Exit code and refit in [recalculate](../specs/architecture/cli/results/recalculate.md) (`CLI-RES-REC-*`) |
| Price a fixture | `GET /api/v1/predictions/{home_team_id}/{away_team_id}` | `uv run pytest tests/api/test_predictions.py` | Status and body in [fixture](../specs/architecture/http/predictions/fixture.md) (`HTTP-PRD-FIX-*`) |
| Price as of a date | Same route with `as_of=YYYY-MM-DD` | `uv run pytest tests/api/test_predictions.py` | Status and body in [as-of](../specs/architecture/http/predictions/as-of.md) (`HTTP-PRD-ASO-*`) |
| Fit the model | Import, recalculate, and an as-of price all call it | `uv run pytest tests/predictions/test_dixon_coles.py` | [Fit](../specs/requirements/fr/model/fit.md) and [model accuracy](../specs/requirements/nfr/accuracy/model.md) |

The Compose form of the two commands is in [CLI acceptance](../specs/architecture/cli/README.md). An API test uses `httpx.ASGITransport` and leaves the port unbound.

A change to one row runs that row's driver. A change to the fit runs **Fit the model** and each caller whose scenario depends on published ratings.

Shared words:

- "price that match" → **Price a fixture**
- "what were the odds then" → **Price as of a date**
- "pull the latest scores" → **Import scores**
- "rebuild ratings from what we stored" → **Recalculate ratings**

## Proof

Attach, with the change:

- The scenario ids the tests cite.
- The command from the map.
- The outcome the scenario names: status or exit code, the error `code` on failure, and the fields the scenario pins.

Name the feature in the hand-off. A green run of a different row leaves the requested behavior unshown.

When one ticket crosses import, publish, and price, add a short list of states and which action leads to which state, beside the command output. Tan reviews that picture next to a recording so a wrong guess about what happens next is easy to point at. For a single feature, the traced scenario is that picture. The states worth drawing in this service are the ones in [ADR-0002](../specs/architecture/adr/0002-published-ratings.md): no artifact, pickle written, current row committed, as-of fit held in memory.

## Properties one example leaves open

A scenario test shows the path it arranges. Some rules have to hold on more paths than the ones already written down.

Property checks the suite already owes:

- [NFR-ACC-PRD-001](../specs/requirements/nfr/accuracy/model.md) — each fair odd equals `1 / probability`.
- [NFR-ACC-PRD-002](../specs/requirements/nfr/accuracy/model.md) — home, draw, and away probabilities sum to 1.
- Identical score frames share a hash ([testing](../coding-standards/testing.md)).

A model of the flow, in the spirit of the talk's TLA+ checks, belongs when the rule is about order across steps and one arranged test covers one interleaving. The two candidates are the pickle-then-commit order in [ADR-0002](../specs/architecture/adr/0002-published-ratings.md) and a second import of the same scores in [ADR-0003](../specs/architecture/adr/0003-idempotent-score-import.md). A proof of the fit itself, in the spirit of the talk's Lean checks, belongs when a numeric property of the model keeps slipping past examples. Either one sits beside a run of the feature the caller asked for. Tan treats those techniques as an extra layer that has already found bugs, and as one tool among the others.

## What a reviewer opens

Pytest output for the rows the change touches, the scenario ids inside those tests, and the state list when the change crosses rows. In the talk, the same slot is filled by a screenshot, a video, or a statechart, because that product is a client UI. Here the artifact is the traced command output.
