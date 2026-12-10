# CLI acceptance

Command-boundary scenarios that realize FRs. Not requirements — see [requirements](../../requirements/README.md).

## Rules

- One file per capability (mirrors `specs/requirements/fr/<domain>/`)
- Command once at the top of the file
- Each scenario: unique ID, linked FR(s) / NFR(s), then exit code and observable outcome
- No “shall” language; do not restate domain intent
- Pin the outcomes tests assert

## Identifiers

Pattern: `CLI-<DOMAIN>-<CAPABILITY>-###`  
Examples: `CLI-RES-IMP-001`, `CLI-RES-REC-001`

Each capability has its own sequence. Never renumber. Retired IDs stay unused.

Tests and implementation cite the CLI ID (and may also cite the FR). Every CLI ID cites at least one FR.

## Commands

- Import — `python -m app.ingestion.cli import`
- Recalculate — `python -m app.ingestion.cli recalculate`

Exit 0 when the command finishes with current ratings. Exit 1 when there are no finished matches to fit, or when the fit fails.

The Compose form of the same commands is `docker compose run --rm api python -m app.ingestion.cli import` and `docker compose run --rm api python -m app.ingestion.cli recalculate`.

## Domain index

- [results/](./results/index.md) — `CLI-RES-*`
