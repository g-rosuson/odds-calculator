# Testing

Tests show that a traced scenario or a numeric rule holds. Pytest is the runner. Assertions are plain `assert`.

Run the slice with `uv run pytest` and the paths you changed. The full suite is `uv run pytest`.

## Where tests live

Tests live in `tests/` and mirror the package they exercise:

```text
tests/
  fixtures/results.json
  predictions/test_dixon_coles.py
  ingestion/test_import.py
  ingestion/test_recalculate.py
  api/test_predictions.py
```

The importable application does not contain tests. A fixture file of recorded scores lives in `tests/fixtures`. A pytest fixture that builds a session or a client lives in `conftest.py` next to the tests that use it.

## Names

Name the test after the behavior: `test_unchanged_season_keeps_the_current_artifact`. Put the traced ID in the test name or in the docstring, for example `test_http_prd_fix_008_no_artifact` or a docstring that starts with `HTTP-PRD-FIX-008`. A reader can find the scenario from the test without opening the assertion.

One test, one behavior. Arrange the inputs, call the function or the client, then assert the outcome the scenario names.

## Which kind of test

- Unit tests call `predictions` or a pure helper. They do not open a database. Use them for the reciprocal of a probability, probabilities that sum to 1, parameter names that contain spaces, and a shared hash for identical frames.
- Import and recalculate tests that need rows use Compose Postgres and a fake `ResultsSource`. Mark them so a unit run can skip them, and keep the mark in `pyproject.toml`.
- API tests use `httpx.ASGITransport` against the application factory. They do not start uvicorn and they do not bind a port.

Fake the port at the edge of the unit under test. `ResultsSource` is the port for downloads. A unit test of the importer uses a fake source. A test of the repository uses a real session. Mocking the function you just wrote hides the behavior the test is there to show.

## What to assert

Assert the outcome the scenario records: the status, the error `code`, the exit code, and the fields that scenario says to pin. Assert the full response document for the success scenario. Leave incidental fields, such as a log line, unasserted unless the scenario requires that line. The failed-download scenario requires a log record, so that test asserts the record.

Compare floats by the rule in the scenario. A probability total uses a tight tolerance. A fair odd equals `1 / probability` within the same tolerance. Do not round the value before asserting.

## Database tests

Each integration test starts from the migrated schema and rolls back or truncates the rows it wrote. Tests do not depend on the order they run in. A second test that needs an artifact arranges that artifact itself, or uses a fixture that does.

The recorded results fixture is the shared score list. Extend it when a scenario needs a case the file cannot represent, and keep the existing seasons valid for the tests that already use them.

## Failures

A test that fails is a failed change. Skip a test only with a reason that names the missing ticket, and only when the scenario is not part of the current slice. A skipped test is not a passing scenario.
