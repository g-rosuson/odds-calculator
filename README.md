# Odds calculator

Price a Premier League fixture from published Dixon-Coles ratings.

## Fit

The fit estimates attack and defence for each club from every finished match in the configured seasons ([FR-FIT-MDL-001](docs/specs/requirements/fr/model/fit.md)). Those seasons, and `xi`, are in `config/competitions.yml`.

A match weight is exp(−0.001 × the number of days since that match). `xi` is `0.001` ([NFR-ACC-FIT-001](docs/specs/requirements/nfr/accuracy/model.md)).

Fair odds for a home win, a draw, and an away win are the reciprocal of the matching probability, `1 / probability` ([FR-PRD-FIX-005](docs/specs/requirements/fr/predictions/fixture.md)).

## Run

```bash
docker compose up
```

The API listens on port 8000.

### Import

Download finished scores and fit ratings ([CLI acceptance](docs/specs/architecture/cli/README.md)):

```bash
python -m app.ingestion.cli import
```

```bash
docker compose run --rm api python -m app.ingestion.cli import
```

### Recalculate

Fit ratings from the scores already stored. This command does not download:

```bash
python -m app.ingestion.cli recalculate
```

```bash
docker compose run --rm api python -m app.ingestion.cli recalculate
```

Exit 0 when the command finishes with current ratings. Exit 1 when there are no finished matches to fit, or when the fit fails.

### Price a fixture

Request published ratings with `as_of` omitted ([HTTP-PRD-FIX-001](docs/specs/architecture/http/predictions/fixture.md)):

```bash
curl "http://localhost:8000/api/v1/predictions/1/2?competition_id=1&season_id=2024"
```

`1` and `2` are stored club ids. `competition_id` `1` is the Premier League. `season_id` is the season start year.
