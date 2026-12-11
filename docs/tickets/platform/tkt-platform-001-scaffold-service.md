# TKT-PLATFORM-001 — Scaffold the service

`chore/tkt-platform-001-scaffold-service`

Labels: `chore`

## User story

As an operator, I want Compose to boot the API and Postgres so that the service accepts traffic before any ratings exist.

## Definition of done

- [x] Add the runtime libraries named in [ADR-0004](../../specs/architecture/adr/0004-postgresql-system-of-record.md) to the uv project from [TKT-WORKFLOW-001](../workflow/tkt-workflow-001-agent-cycle.md). Python stays >=3.12.
- [x] An import check in the Actions workflow fails when an import points against [layout](../../coding-standards/layout.md).
- [x] `app/main.py` factory mounts `/api/v1`, uses the error body in [HTTP acceptance](../../specs/architecture/http/README.md), and the process starts with no artifact ([FR-PRD-FIX-012](../../specs/requirements/fr/predictions/fixture.md))
- [x] `app/config.py` and `config/competitions.yml` supply the settings and competition values in [ADR-0004](../../specs/architecture/adr/0004-postgresql-system-of-record.md) and [NFR-ACC-FIT-005](../../specs/requirements/nfr/accuracy/model.md)
- [x] Compose `db` and `api` match [ADR-0004](../../specs/architecture/adr/0004-postgresql-system-of-record.md): Postgres 16 healthcheck, `alembic upgrade head`, then uvicorn, with the repo mounted so `data/models` persists
- [x] Alembic is initialized. The schema revision is [TKT-PLATFORM-002](./tkt-platform-002-schema-and-repositories.md)

## Traces

- [FR-PRD-FIX-012](../../specs/requirements/fr/predictions/fixture.md)
- [NFR-REL-API-001](../../specs/requirements/nfr/reliability/service.md)
- [NFR-ACC-FIT-005](../../specs/requirements/nfr/accuracy/model.md)
- [ADR-0004](../../specs/architecture/adr/0004-postgresql-system-of-record.md)
