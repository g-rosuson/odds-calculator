"""Operator commands for importing scores and refitting ratings."""

import argparse
import logging
import sys
from collections.abc import Sequence

from app.config import get_settings, load_competitions
from app.data.database import open_session
from app.ingestion.footballdata_client import FootballDataClient, ResultsSource
from app.ingestion.importer import ImportResult, import_scores, recalculate_ratings

logger = logging.getLogger(__name__)


def main(
    argv: Sequence[str] | None = None,
    source: ResultsSource | None = None,
) -> int:
    """Run an ingestion command. Returns the process exit code."""
    logging.basicConfig(
        level=logging.INFO,
        format="%(levelname)s %(name)s: %(message)s",
    )
    parser = argparse.ArgumentParser(prog="python -m app.ingestion.cli")
    subcommands = parser.add_subparsers(dest="command", required=True)
    subcommands.add_parser("import", help="Download finished scores and fit ratings")
    subcommands.add_parser("recalculate", help="Fit ratings from stored scores")
    args = parser.parse_args(list(argv) if argv is not None else None)
    if args.command == "import":
        return _run_import(source)
    if args.command == "recalculate":
        return _run_recalculate()
    return 1


def _run_import(source: ResultsSource | None) -> int:
    settings = get_settings()
    competitions = load_competitions(settings.competitions_file).competitions
    client = FootballDataClient() if source is None else source
    try:
        with open_session(settings) as session:
            result = import_scores(
                session,
                competitions,
                settings.artifact_dir,
                client,
            )
    except Exception:
        logger.exception("Import failed")
        return 1
    return _exit_code(result)


def _run_recalculate() -> int:
    settings = get_settings()
    competitions = load_competitions(settings.competitions_file).competitions
    try:
        with open_session(settings) as session:
            result = recalculate_ratings(
                session,
                competitions,
                settings.artifact_dir,
            )
    except Exception:
        logger.exception("Recalculate failed")
        return 1
    return _exit_code(result)


def _exit_code(result: ImportResult) -> int:
    if result.succeeded:
        return 0
    return 1


if __name__ == "__main__":
    sys.exit(main())
