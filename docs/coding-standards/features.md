# Features

Where the code for a feature goes. Ticket IDs, branches, the definition of done, and traces are the [writing-tickets skill](../../.agents/skills/writing-tickets/SKILL.md). This page does not repeat them.

Follow the ticket you were given. A new technical decision that no ADR covers is an ADR first, then the code. A change that follows an existing ADR does not need a new one.

## Where the change goes

Put the rule in the innermost module that can express it.

- A calculation, a parameter parse, or a fit belongs in `app/predictions`.
- A decision about whether a price or an import may proceed belongs in the use-case (`app/services` or `app/ingestion/importer.py`).
- A query belongs in `app/data/repositories.py`.
- A column belongs in `app/data/models.py` and an Alembic migration.
- A status code, an exit code, or a JSON field name belongs in the adapter and its schema.

When import and recalculate both need a rule, write it once in the importer or in `predictions`. When the HTTP route and a later caller would both need a rule, write it in the service.

Call the existing function when a second caller needs the same rule.

## Shape of a feature

A feature that exposes behavior over HTTP looks like this:

1. Schema for the response, or for the error already defined in the HTTP acceptance doc.
2. Repository methods the use-case needs. They return models or simple values, not response schemas.
3. Use-case function. It loads what it needs, applies the gates, calls `predictions`, and returns a typed result or raises a typed error.
4. Route. It accepts the call, calls the use-case, and maps the result or the error onto the status and body in the scenario.
5. Tests that cite the scenario IDs. See [testing](./testing.md).

A feature that exposes behavior through the CLI uses the same middle steps. `app/ingestion/cli.py` parses arguments and exits. It does not contain the import rules.

A feature that only changes the fit has no route. It still has a typed function, a unit test, and, when it publishes ratings, the publish path in [ADR-0002](../specs/architecture/adr/0002-published-ratings.md).

## Adapters stay thin

A route function:

- declares the path, the query, and the response model
- obtains the session and the settings
- calls one use-case function
- maps a typed error onto `{ "detail": { "code", "message" } }` with the status from the scenario

Pydantic checks the shape of a parameter, such as an integer goal grid. The use-case checks the product rule, such as the allowed range, the same club on both sides, an unknown id, and the minimum number of matches. The route maps those results. It does not reimplement them.

## Data changes

A schema change is an Alembic revision plus the SQLAlchemy model. Edit both in the same change. Repositories are the only callers of the new columns. Existing revisions stay as they are; add a new revision.

Write the migration so `alembic upgrade head` on an empty Compose database reaches the new shape.

## Configuration

Add a setting on the settings object, with a default only when [ADR-0004](../specs/architecture/adr/0004-postgresql-system-of-record.md) or the competition file already defines that default. Read `xi`, the seasons, the goal grid, and the minimum match count from the competition configuration. A function parameter overrides configuration only when the HTTP scenario says the caller may pass it, as with `max_goals`.

## Scope

Change the files the ticket needs. A rename, a new helper, or a new dependency is part of the change when the feature uses it. A drive-by cleanup of an unrelated module is a separate ticket.

Ruff is clean on the files you touched, and the tests for the traced scenarios pass. When the implementation shows that a scenario is wrong, update that scenario in the same change and keep its ID.
