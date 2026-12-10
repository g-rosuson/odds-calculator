# TKT-PLATFORM-002 — Persist scores and ratings

`chore/tkt-platform-002-schema-and-repositories`

Labels: `chore`

## User story

As a developer, I want scores, clubs, and published ratings in Postgres so that import and pricing share one system of record.

## Definition of done

- [ ] Depends on [TKT-PLATFORM-001](./tkt-platform-001-scaffold-service.md)
- [ ] `app/data/database.py`, `app/data/models.py`, and one Alembic migration create the tables in [ADR-0004](../../specs/architecture/adr/0004-postgresql-system-of-record.md)
- [ ] `app/data/repositories.py` owns every query, per the [architecture boundaries](../../specs/architecture/README.md)
- [ ] `alembic upgrade head` applies that migration on the Compose Postgres 16 database

## Traces

- [ADR-0004](../../specs/architecture/adr/0004-postgresql-system-of-record.md)

Shared infrastructure. No FR names a table.
