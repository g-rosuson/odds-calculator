# Architecture

How the system satisfies [requirements](../requirements/README.md).

## Layout

- [`http/`](./http/README.md) — API acceptance scenarios
- [`cli/`](./cli/README.md) — import and recalculate acceptance scenarios
- [`client/`](./client/README.md) — UI acceptance (none in this service)
- [`adr/`](./adr/README.md) — architecture decisions

C4 and OpenAPI live alongside this tree as they are introduced.

## Boundaries

A price request enters through the HTTP route, which calls the prediction service. The service applies the gates, reloads published ratings when the current artifact has changed, runs an as-of fit when asked, and turns probabilities into fair odds. The Dixon-Coles module fits, saves, loads, and reads parameters. The import and recalculate commands call the same fit. Repositories own every database query.
