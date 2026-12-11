"""Fail when an import points against the package layout."""

import ast
from pathlib import Path

_LAYERS: tuple[tuple[str, int], ...] = (
    ("app.main", 4),
    ("app.ingestion.cli", 3),
    ("app.ingestion.footballdata_client", 1),
    ("app.ingestion.importer", 2),
    ("app.ingestion", 2),
    ("app.api", 3),
    ("app.services", 2),
    ("app.predictions", 1),
    ("app.data.repositories", 1),
    ("app.data.database", 0),
    ("app.data.models", 0),
    ("app.data", 0),
    ("app.config", 0),
)

_INNER_FRAMEWORKS = frozenset({"argparse", "fastapi", "starlette", "uvicorn"})
_LAYOUT = "docs/coding-standards/layout.md"


def test_app_imports_point_inward() -> None:
    repo_root = Path(__file__).resolve().parents[1]
    violations = import_violations(repo_root)
    assert not violations, (
        "An import points against docs/coding-standards/layout.md. "
        + " ".join(violations)
    )


def test_outward_import_names_the_module_to_edit(tmp_path: Path) -> None:
    _write(
        tmp_path,
        "app/predictions/model.py",
        "from app.api.routes import predictions\n",
    )
    _write(tmp_path, "app/api/routes/predictions.py", "")
    violations = import_violations(tmp_path)
    assert len(violations) == 1
    message = violations[0]
    assert "app/predictions/model.py" in message
    assert "points outward" in message
    assert _LAYOUT in message
    assert "Edit app/predictions/model.py" in message


def test_adapter_may_import_the_use_case(tmp_path: Path) -> None:
    _write(
        tmp_path,
        "app/api/routes/predictions.py",
        "from app.services.prediction_service import price_published_fixture\n",
    )
    _write(tmp_path, "app/services/prediction_service.py", "")
    assert import_violations(tmp_path) == []


def test_repository_may_not_import_fastapi(tmp_path: Path) -> None:
    _write(tmp_path, "app/data/repositories.py", "import fastapi\n")
    violations = import_violations(tmp_path)
    assert len(violations) == 1
    message = violations[0]
    assert "app/data/repositories.py" in message
    assert "fastapi" in message
    assert _LAYOUT in message
    assert "Edit app/data/repositories.py" in message


def test_cli_may_import_the_importer(tmp_path: Path) -> None:
    _write(tmp_path, "app/ingestion/cli.py", "from app.ingestion import importer\n")
    _write(tmp_path, "app/ingestion/importer.py", "")
    assert import_violations(tmp_path) == []


def test_importer_may_not_import_the_cli(tmp_path: Path) -> None:
    _write(tmp_path, "app/ingestion/importer.py", "from app.ingestion import cli\n")
    _write(tmp_path, "app/ingestion/cli.py", "")
    violations = import_violations(tmp_path)
    assert len(violations) == 1
    assert "points outward" in violations[0]
    assert "Edit app/ingestion/importer.py" in violations[0]


def test_relative_import_that_points_outward_fails(tmp_path: Path) -> None:
    _write(tmp_path, "app/predictions/__init__.py", "")
    _write(tmp_path, "app/predictions/model.py", "from ..api import routes\n")
    _write(tmp_path, "app/api/__init__.py", "")
    _write(tmp_path, "app/api/routes.py", "")
    violations = import_violations(tmp_path)
    assert len(violations) == 1
    assert "points outward" in violations[0]
    assert "Edit app/predictions/model.py" in violations[0]


def test_relative_import_of_a_lower_layer_is_allowed(tmp_path: Path) -> None:
    _write(tmp_path, "app/predictions/__init__.py", "")
    _write(tmp_path, "app/predictions/model.py", "from ..config import Settings\n")
    _write(tmp_path, "app/config.py", "")
    assert import_violations(tmp_path) == []


def test_file_outside_the_layout_fails(tmp_path: Path) -> None:
    _write(tmp_path, "app/utils.py", "")
    violations = import_violations(tmp_path)
    assert len(violations) == 1
    assert "app/utils.py" in violations[0]
    assert _LAYOUT in violations[0]


def import_violations(repo_root: Path) -> list[str]:
    """Return one message per import that points against the layout."""
    app_dir = repo_root / "app"
    if not app_dir.is_dir():
        return [
            f"{_display(repo_root, app_dir)} is missing. "
            f"The package layout lives in {_LAYOUT}."
        ]
    violations: list[str] = []
    for path in sorted(app_dir.rglob("*.py")):
        module = _module_name(repo_root, path)
        display = _display(repo_root, path)
        try:
            tree = ast.parse(path.read_text(encoding="utf-8"), filename=str(path))
        except SyntaxError as exc:
            violations.append(
                f"{display} could not be parsed ({exc.msg}). Edit {display}."
            )
            continue
        violations.extend(_violations_in_module(repo_root, display, module, tree))
    return violations


def _violations_in_module(
    repo_root: Path, display: str, module: str, tree: ast.AST
) -> list[str]:
    if _layer(module) is None and module != "app":
        return [
            f"{display} is outside the layout in {_LAYOUT}. "
            "Put the code in the module that owns that job."
        ]
    violations: list[str] = []
    for imported in _imported_modules(repo_root, module, tree):
        violation = _violation_for_import(display, module, imported)
        if violation is not None:
            violations.append(violation)
    return violations


def _violation_for_import(display: str, module: str, imported: str) -> str | None:
    top_level = imported.split(".", 1)[0]
    if top_level in _forbidden_frameworks(module):
        return (
            f"{display} imports {imported}, which points against {_LAYOUT}. "
            "FastAPI, Starlette, argparse, and uvicorn stay in the adapter "
            "(app/api, app/ingestion/cli.py, or app/main.py). "
            f"Edit {display}."
        )
    if not imported.startswith("app"):
        return None
    if imported == "app":
        if module == "app":
            return (
                f"{display} imports {imported}. "
                f"Wire the application from app/main.py. Edit {display}."
            )
        return None
    imported_layer = _layer(imported)
    if imported_layer is None:
        return (
            f"{display} imports {imported}, which is outside the layout in {_LAYOUT}. "
            f"Edit {display}."
        )
    importer_layer = _layer(module)
    if module == "app" or importer_layer is None or importer_layer < imported_layer:
        return (
            f"{display} imports {imported}, which points outward against {_LAYOUT}. "
            "A module may import the same layer or a layer below it. "
            f"Edit {display}."
        )
    return None


def _forbidden_frameworks(module: str) -> frozenset[str]:
    if module == "app.main" or module.startswith("app.main."):
        return frozenset()
    if module == "app.api" or module.startswith("app.api."):
        return frozenset({"argparse", "uvicorn"})
    if module == "app.ingestion.cli" or module.startswith("app.ingestion.cli."):
        return frozenset({"fastapi", "starlette", "uvicorn"})
    return _INNER_FRAMEWORKS


def _layer(module: str) -> int | None:
    for prefix, rank in _LAYERS:
        if module == prefix or module.startswith(prefix + "."):
            return rank
    return None


def _imported_modules(repo_root: Path, current: str, tree: ast.AST) -> list[str]:
    imported: list[str] = []
    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            imported.extend(alias.name for alias in node.names)
            continue
        if not isinstance(node, ast.ImportFrom):
            continue
        if node.module is None and node.level == 0:
            continue
        base = _resolve_base(repo_root, current, node.level, node.module)
        if node.names[0].name == "*":
            imported.append(base)
            continue
        for alias in node.names:
            candidate = f"{base}.{alias.name}" if base else alias.name
            if candidate.startswith("app") and _is_app_module(repo_root, candidate):
                imported.append(candidate)
            else:
                imported.append(base or alias.name)
    return imported


def _resolve_base(repo_root: Path, current: str, level: int, module: str | None) -> str:
    if level == 0:
        return module or ""
    parts = current.split(".")
    if not _is_package(repo_root, current):
        parts = parts[:-1]
    if level > 1:
        parts = parts[: -(level - 1)]
    if module:
        parts.extend(module.split("."))
    return ".".join(parts)


def _is_package(repo_root: Path, module: str) -> bool:
    if module == "":
        return True
    return (repo_root.joinpath(*module.split(".")) / "__init__.py").is_file()


def _is_app_module(repo_root: Path, module: str) -> bool:
    if not module.startswith("app"):
        return False
    parts = module.split(".")
    file_path = repo_root.joinpath(*parts).with_suffix(".py")
    package_path = repo_root.joinpath(*parts) / "__init__.py"
    return file_path.is_file() or package_path.is_file()


def _module_name(repo_root: Path, path: Path) -> str:
    parts = list(path.relative_to(repo_root).with_suffix("").parts)
    if parts[-1] == "__init__":
        parts = parts[:-1]
    return ".".join(parts)


def _display(repo_root: Path, path: Path) -> str:
    try:
        return path.relative_to(repo_root).as_posix()
    except ValueError:
        return path.as_posix()


def _write(root: Path, relative: str, source: str) -> None:
    path = root / relative
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(source, encoding="utf-8")
