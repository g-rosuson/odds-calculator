# Python

Conventions for this codebase. Style follows PEP 8, docstrings follow PEP 257, and types follow PEP 484. Ruff is the formatter and the linter, so its output is the layout of record.

## Tooling

- Format with `uv run ruff format`. Lint with `uv run ruff check`.
- Line length is 88. Target is Python 3.12.
- Enable Ruff's `E`, `F`, `I`, `UP`, and `B` rules: pycodestyle, pyflakes, isort, pyupgrade, and bugbear. Add Ruff as a dev dependency when the project does not have it yet.
- Imports are three groups, each separated by a blank line: the standard library, third-party packages, then `app`.

Ruff chooses quote style and trailing commas. Write new code so the formatter leaves it unchanged.

## Names

- Modules, functions, variables, and arguments: `snake_case`.
- Classes, including exceptions and Pydantic models: `PascalCase`.
- Module-level constants: `UPPER_SNAKE_CASE`.
- Use complete words. `home_team_id` is the name. An abbreviation is fine only when the surrounding domain already uses it, as `xi` and `rho` do in the model.
- A boolean reads as a predicate: `is_current`, `has_both_scores`.

## Types

Annotate every public function, including tests when the annotation clarifies a fixture. Use the forms Python 3.12 accepts:

- `list[str]`, `dict[str, int]`, and `tuple[int, ...]`
- `X | None` for an optional value
- `datetime.date` for a match date and for `as_of`
- timezone-aware `datetime` in UTC for `imported_at` and `fitted_at`

Return a dataclass or a Pydantic model once a result has more than two fields. The object returned by `predict_fixture` is a typed result, not an untyped dictionary.

Model outputs are JSON numbers. Cast NumPy scalars with `float` at the edge of `predictions`, as [ADR-0001](../specs/architecture/adr/0001-dixon-coles-model.md) requires. Do that cast in one place.

Prefer a `Final` constant or the competition settings over a repeated literal. The model version, `xi`, the goal grid, and the minimum match count come from configuration.

## Functions

A function does one job, and its name says what that job is. Extract a step when the reader has to scroll to find the outcome. Three similar lines are easier to read than a helper used once.

- Pass arguments explicitly. A mutable default argument is a bug; use `None` and create the list or dict inside the function.
- Compare to `None` with `is`.
- Use f-strings for text that includes values.
- Use `pathlib.Path` for filesystem paths, including the artifact directory.
- A comprehension may map or filter. A comprehension that branches, mutates, or calls a side effect is a `for` loop.

## Errors

Raise a specific exception defined next to the use-case that detects the condition. The message is for logs and for the HTTP `message` field. The adapter chooses the status code and the error `code`.

- A missing club, season, or competition is a not-found error.
- A bad identifier, a repeated club, a goal grid outside the allowed range, or a value that is not a calendar date is an invalid-parameters error.
- A club below the minimum match count is an insufficient-history error.
- A price that needs published ratings when none exist is a model-unavailable error.
- A fit that fails is an internal error at the HTTP edge and exit code 1 at the CLI.

Catch that typed error in the adapter. A bare `except` is not allowed. `except Exception` belongs only in the process boundary that must turn an unexpected failure into `internal_error` or exit code 1. That boundary logs the traceback and leaves it off the response body.

The importer returns a result to `cli.py`. `cli.py` is the module that exits.

## Data access

Use SQLAlchemy 2 style: `Mapped` annotations on models, `select()` in repositories, and `Session` passed in. Build filters with SQLAlchemy expressions. String-built SQL is not a query style in this repository.

Pydantic models describe settings and the wire. SQLAlchemy models describe tables. A route does not return a table row. A repository does not return a response schema.

## FastAPI

Declare a route with `def` when the body talks to the database or runs a fit. Use `async def` only when the body awaits. Inject the session and the settings with `Depends`. Keep path and query declarations on the route, and keep the product decision in the service those parameters are passed to.

## Comments and logging

A comment says why a step is there when the code cannot. It does not restate the next line. Commented-out code does not stay in the file. A `TODO` names the ticket that will resolve it.

One logger per module, from `logging.getLogger(__name__)`. Log a failed season download and a failed fit. Log the operation and the identifier, and leave the database URL, passwords, and full payloads out of the log.

Public modules and public classes get a one-line docstring that says what they are for. Skip a docstring that repeats the signature.
