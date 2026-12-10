# ADR-0004 — Store scores and ratings in PostgreSQL

Status: accepted

## Context

Import, fit, and price requests share one set of clubs, matches, and published ratings. The fitted model itself is a pickle ([ADR-0002](./0002-published-ratings.md)). The database has to say which pickle is current, and it has to keep the scores the fit used.

## Decision

PostgreSQL 16, SQLAlchemy 2, and one Alembic migration. Repositories own every query. The application is Python 3.12 or newer, managed with uv. Runtime libraries are FastAPI, uvicorn, penaltyblog, pandas, numpy, scipy, SQLAlchemy, Alembic, psycopg, pydantic-settings, and PyYAML.

Settings, via pydantic-settings:

- `DATABASE_URL`, default `postgresql+psycopg://odds:odds@localhost:5432/odds`
- `ARTIFACT_DIR`, default `data/models`
- `COMPETITIONS_FILE`, default `config/competitions.yml`

The competition file holds the values required by [NFR-ACC-FIT-001](../../requirements/nfr/accuracy/model.md) through [NFR-ACC-FIT-005](../../requirements/nfr/accuracy/model.md): competition id, competition name, seasons, `xi`, `min_matches`, `max_goals`, and `model_version`.

Tables:

- **Competition** — `competition_id` primary key, `name` unique.
- **Season** — primary key `(competition_id, season_id)`, plus `season_name`. `season_id` is the start year.
- **Team** — `team_id` identity primary key, `name` unique.
- **Match** — `match_id` identity primary key, `fixture_key` unique, foreign keys to season and both clubs, `match_date`, `goals_home`, `goals_away`, `raw_document_id`.
- **RawDocument** — competition, season, `content_hash`, `payload` JSONB, `imported_at`, `superseded_at`. One row per season has `superseded_at` unset.
- **ModelArtifact** — `model_version`, `competition_id`, `home_advantage`, `rho`, `xi`, `seasons` JSONB, `match_count`, `file_path`, `training_hash`, `log_likelihood`, `aic`, `fitted_at`, `superseded_at`. One row per competition and version has `superseded_at` unset.
- **TeamRating** — `model_artifact_id`, `team_id`, `attack`, `defence`, `matches_played`. Unique on artifact and club.

Compose runs `db` (Postgres 16, user, password, and database `odds`, with a volume and a healthcheck) and `api`. The API command is `alembic upgrade head`, then `uvicorn app.main:app --host 0.0.0.0 --port 8000`. The repo is mounted so `data/models` persists. Import from Compose with `docker compose run --rm api python -m app.ingestion.cli import`.

## Consequences

The pickle is the model. PostgreSQL is the scores, the club ratings, and the pointer to the current file. Losing the database row without the file, or the file without the row, leaves the artifact unusable until import or recalculate publishes again. Schema changes go through a further migration; this decision covers the initial migration only.
