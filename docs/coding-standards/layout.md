# Layout

Where code lives. The package is `app` at the repository root, managed with uv. Python is 3.12 or newer.

```text
app/
  main.py                 factory, /api/v1, exception handlers, lifespan
  config.py               pydantic-settings and the competitions file
  api/
    routes/               HTTP adapters, one module per capability
    schemas/              request and response models for those routes
  services/               use-cases that orchestrate gates, the model, and repositories
  predictions/            Dixon-Coles fit, save, load, and predict
  ingestion/
    footballdata_client.py
    importer.py           score-import use-case
    cli.py                argparse adapter
  data/
    database.py           engine and session factory
    models.py             SQLAlchemy models
    repositories.py       queries
config/competitions.yml
tests/                    mirrors app/; not imported by app
```

Add a file when a capability needs it. Extend the module that already owns that job. A new top-level package needs a reason that the folders above cannot carry.

## What each layer owns

| Layer | Owns | Does not own |
| --- | --- | --- |
| `api/routes`, `ingestion/cli.py` | Parsing the call, status codes, exit codes, the wire body | Queries, the fit, product gates |
| `api/schemas` | The JSON shape for one capability | Tables, domain rules |
| `services`, `ingestion/importer.py` | The use-case: what is allowed, what is saved, what is returned | HTTP status, `sys.exit`, SQL strings |
| `predictions` | Fitting, loading, parameter names, probabilities | Club lookup, the fair-odds response document |
| `data/repositories.py` | Every query and write | Committing a multi-step use-case on its own, HTTP |
| `data/models.py` | Tables and relationships | Business decisions |
| `config.py` | Settings and the competition file | Feature logic |

Fair odds are `1 / probability`. Compute them in the prediction service, which is the use-case that builds the response. The library call stays in `predictions`.

Import and recalculate are use-cases in `ingestion/importer.py`. They call `predictions` and the repositories. They do not grow a second service class that only forwards to the importer.

## Imports

Dependencies point inward:

```text
api, ingestion.cli
        │
        ▼
services, ingestion.importer
        │
        ▼
predictions, data.repositories
        │
        ▼
data.models, config
```

A module imports the layer below it, or a sibling it collaborates with inside the same layer. `data` does not import `services`. `predictions` does not import `api`. Tests import `app` and do not live under it.

## Sessions and settings

Create the engine and the session factory in `app/data/database.py`. Create settings once in `app/config.py`. Pass a session into a repository or a use-case. A route or command obtains the session at the edge and closes it there.

A use-case that changes several rows commits once, after the successful path. The order of the pickle write and that transaction is [ADR-0002](../specs/architecture/adr/0002-published-ratings.md). Follow that ADR when publishing ratings.

## Names of modules

File names are lowercase words separated by underscores. One capability per route module, matching the ticket domain: predictions live in `app/api/routes/predictions.py`. Shared helpers that exist for one caller stay in that caller's module until a second caller needs them.
