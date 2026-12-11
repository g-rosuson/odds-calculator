"""Fail when a database query lives outside the repository."""

import ast
from pathlib import Path

_REPOSITORY = "app/data/repositories.py"
_LAYOUT = "docs/coding-standards/layout.md"
_SQL_FUNCTIONS = frozenset({"select", "insert", "update", "delete"})
_SQL_MODULES = frozenset({"sa", "sqlalchemy"})
_SESSION_NAMES = frozenset({"session", "db", "connection"})
_SESSION_METHODS = frozenset(
    {
        "add",
        "add_all",
        "bulk_insert_mappings",
        "bulk_save_objects",
        "delete",
        "execute",
        "get",
        "merge",
        "query",
        "scalar",
        "scalar_one",
        "scalar_one_or_none",
        "scalars",
    }
)


def test_queries_live_in_repositories() -> None:
    repo_root = Path(__file__).resolve().parents[1]
    violations = query_violations(repo_root)
    assert not violations, (
        "A query lives outside app/data/repositories.py. " + " ".join(violations)
    )


def test_query_outside_the_repository_names_the_module_to_edit(tmp_path: Path) -> None:
    _write(
        tmp_path,
        "app/services/prediction_service.py",
        "def load(session):\n    session.execute(statement)\n",
    )
    violations = query_violations(tmp_path)
    assert len(violations) == 1
    message = violations[0]
    assert "app/services/prediction_service.py" in message
    assert "session.execute" in message
    assert _REPOSITORY in message
    assert _LAYOUT in message
    assert "Edit app/services/prediction_service.py" in message


def test_repository_may_query(tmp_path: Path) -> None:
    _write(
        tmp_path,
        _REPOSITORY,
        "from sqlalchemy import select\n\n"
        "def load(session):\n"
        "    session.execute(select(object))\n",
    )
    assert query_violations(tmp_path) == []


def test_mapping_get_is_not_a_query(tmp_path: Path) -> None:
    _write(
        tmp_path,
        "app/services/prediction_service.py",
        "def read(mapping):\n    return mapping.get('code')\n",
    )
    assert query_violations(tmp_path) == []


def query_violations(repo_root: Path) -> list[str]:
    """Return one message per query outside app/data/repositories.py."""
    app_dir = repo_root / "app"
    if not app_dir.is_dir():
        return []
    violations: list[str] = []
    for path in sorted(app_dir.rglob("*.py")):
        display = path.relative_to(repo_root).as_posix()
        if display == _REPOSITORY:
            continue
        try:
            tree = ast.parse(path.read_text(encoding="utf-8"), filename=str(path))
        except SyntaxError as exc:
            violations.append(
                f"{display} could not be parsed ({exc.msg}). Edit {display}."
            )
            continue
        for kind in _query_calls(tree):
            violations.append(
                f"{display} calls {kind}, which is a query outside {_REPOSITORY}. "
                f"Queries belong in {_REPOSITORY} ({_LAYOUT}). Edit {display}."
            )
    return violations


def _query_calls(tree: ast.AST) -> list[str]:
    found: list[str] = []
    for node in ast.walk(tree):
        if not isinstance(node, ast.Call):
            continue
        kind = _call_kind(node.func)
        if kind is not None:
            found.append(kind)
    return found


def _call_kind(func: ast.expr) -> str | None:
    if isinstance(func, ast.Name) and func.id in _SQL_FUNCTIONS:
        return func.id
    if not isinstance(func, ast.Attribute) or not isinstance(func.value, ast.Name):
        return None
    if func.value.id in _SQL_MODULES and func.attr in _SQL_FUNCTIONS:
        return func.attr
    if func.value.id in _SESSION_NAMES and func.attr in _SESSION_METHODS:
        return f"{func.value.id}.{func.attr}"
    return None


def _write(root: Path, relative: str, source: str) -> None:
    path = root / relative
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(source, encoding="utf-8")
