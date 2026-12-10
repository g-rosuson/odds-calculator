# Requirements

Functional and non-functional requirements for the Premier League odds service.

- How to write and trace: [software-requirements-specification](../../software-docs/software-requirements-specification.md)
- Doc stack: [software-documentation](../../software-docs/software-documentation.md)
- HTTP acceptance (not requirements): [architecture/http](../architecture/http/README.md)
- CLI acceptance (not requirements): [architecture/cli](../architecture/cli/README.md)
- Client acceptance (not requirements): [architecture/client](../architecture/client/README.md)

FRs state **what** the system shall do. NFRs state **how well**. Routes, status codes, exit codes, and storage layout belong in architecture docs, not here.

## Layout

- `fr/<domain>/` — business capability (results, model, predictions)
- `nfr/<attribute>/` — quality attribute (accuracy, reliability)

## Domains

- [fr/results](./fr/results/index.md) — `FR-RES-*`
- [fr/model](./fr/model/index.md) — `FR-FIT-*`
- [fr/predictions](./fr/predictions/index.md) — `FR-PRD-*`
- [nfr/accuracy/model.md](./nfr/accuracy/model.md) — `NFR-ACC-FIT-*`, `NFR-ACC-PRD-*`
- [nfr/reliability/results.md](./nfr/reliability/results.md) — `NFR-REL-RES-*`
- [nfr/reliability/ratings.md](./nfr/reliability/ratings.md) — `NFR-REL-FIT-*`
- [nfr/reliability/service.md](./nfr/reliability/service.md) — `NFR-REL-API-*`

## Identifiers

- Functional: `FR-<DOMAIN>-<CAPABILITY>-###` — e.g. `FR-RES-IMP-001`, `FR-PRD-FIX-001`
- Non-functional: `NFR-<ATTR>-<DOMAIN>-###` — e.g. `NFR-ACC-FIT-001`, `NFR-REL-API-001`

Organize by business domain and capability. Do not create `FR-HTTP-*` or flat `FR-001` sequences. Technical boundaries cite FRs from architecture acceptance.

Each FR capability — and each NFR attribute+domain pair — has its own sequence. Next free number only; never renumber; retired IDs stay unused.

## Writing

Short prose lists. **Shall** for mandatory behavior. No tables in requirement documents.
