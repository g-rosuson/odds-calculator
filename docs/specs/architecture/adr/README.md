# Architecture decisions

Decisions for the Premier League odds service. Behavior they imply is specified under [requirements](../../requirements/README.md), [HTTP acceptance](../http/README.md), and [CLI acceptance](../cli/README.md).

- [0001](./0001-dixon-coles-model.md) — Price fixtures with penaltyblog Dixon-Coles
- [0002](./0002-published-ratings.md) — Publish one artifact, and keep as-of fits temporary
- [0003](./0003-idempotent-score-import.md) — Skip a season whose scores have not changed
- [0004](./0004-postgresql-system-of-record.md) — Store scores and ratings in PostgreSQL
