"""Command-line interface for Migration Assistant."""

import argparse

from migration_assistant import __version__


def main() -> None:
    """Entry point for the ``migration`` command."""
    parser = argparse.ArgumentParser(
        prog="migration",
        description="Migration Assistant - Legacy code migration planning and test-loop copilot.",
    )
    parser.add_argument(
        "--version",
        action="version",
        version=f"migration-assistant {__version__}",
    )
    parser.parse_args()
