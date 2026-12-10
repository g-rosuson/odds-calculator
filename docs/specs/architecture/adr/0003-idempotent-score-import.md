# ADR-0003 — Skip a season whose scores have not changed

Status: accepted

## Context

Import downloads finished scores and should be safe to run again ([FR-RES-IMP-003](../../requirements/fr/results/import.md), [NFR-REL-RES-001](../../requirements/nfr/reliability/results.md)). A corrected score must update that season and produce new ratings ([FR-RES-IMP-004](../../requirements/fr/results/import.md), [NFR-REL-RES-002](../../requirements/nfr/reliability/results.md)). One season failing to download must not stop the others ([FR-RES-IMP-005](../../requirements/fr/results/import.md)).

## Decision

Import and recalculate are argparse commands: `python -m app.ingestion.cli import` and `python -m app.ingestion.cli recalculate`. Exit 0 when the command finishes with current ratings. Exit 1 when there are no finished matches or the fit fails ([CLI-RES-IMP-003](../cli/results/import.md), [CLI-RES-REC-002](../cli/results/recalculate.md)).

`import` calls `ResultsSource.fetch_season(competition_name, season_name)` for each configured season. The production source is `penaltyblog.scrapers.FootballData` for `ENG Premier League`, using `penaltyblog.scrapers.get_example_team_name_mappings()`. Tests supply a fake `ResultsSource`. A failed download is logged, and the remaining seasons continue ([CLI-RES-IMP-005](../cli/results/import.md)).

Keep rows that have both `goals_home` and `goals_away` ([FR-RES-IMP-002](../../requirements/fr/results/import.md)). The identity of a row is `fixture_key` (the dataframe index), plus `date`, `team_home`, `team_away`, `goals_home`, and `goals_away`.

Hash those rows with SHA-256 over their canonical JSON, sorted by `fixture_key`. The same hash skips that season. A new hash supersedes the previous raw document for the season, upserts clubs by name, and upserts matches on `fixture_key`. One current raw document exists per season.

After every season has been attempted, fit when any season changed or when no current artifact exists ([FR-RES-IMP-006](../../requirements/fr/results/import.md)). `recalculate` fits from stored matches and does not download ([FR-RES-REC-001](../../requirements/fr/results/recalculate.md)).

## Consequences

A second import of an identical score list adds no match and no new current document ([CLI-RES-IMP-001](../cli/results/import.md)). A changed score adds a document and a new artifact ([CLI-RES-IMP-002](../cli/results/import.md)). Club names stored for prediction are the mapped scraper names. The prediction service looks clubs up by id and passes those names to the model ([ADR-0001](./0001-dixon-coles-model.md)).
