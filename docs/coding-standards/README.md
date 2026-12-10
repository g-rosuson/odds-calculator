# Coding standards

How agents and developers organise and write code in this repository.

Requirements say what the system does. Architecture says how a boundary behaves. These standards say how to write the code that satisfies both. When they disagree, the requirement, the acceptance scenario, or the ADR wins.

Read the ticket, then the pages linked from its traces, before editing.

## Rules that apply to every change

- Implement the ticket. Prove it with the HTTP, CLI, or NFR scenarios that ticket traces. Cite those IDs from the tests.
- Point dependencies inward. Routes and the CLI call a use-case. The use-case calls the model and the repositories. The model and the repositories do not import FastAPI, argparse, or a route.
- Repositories own every database query. This is the [architecture boundary](../specs/architecture/README.md).
- Give every public function a type hint. Format and lint with Ruff before handing the change on.
- Read configuration from the environment and `config/competitions.yml` through the settings object. Keep passwords, URLs, and paths out of call sites.
- Raise a typed error from the use-case. Map it to the [HTTP error body](../specs/architecture/http/README.md) or a CLI exit code in the adapter.
- Keep blocking work synchronous. Database calls and the Dixon-Coles fit block; an `async def` that does not await anything still runs on the event loop.

## Pages

- [Layout](./layout.md) — where a feature's files go, and which way imports point
- [Python](./python.md) — language, typing, errors, and tooling
- [Features](./features.md) — where a feature's code goes
- [Testing](./testing.md) — what a test must show
