"""Allocate an isolated results folder under a source's profile directory."""

from datetime import date
from pathlib import Path
from tempfile import mkdtemp

RESULTS_DIRECTORY = "factoryprep"


def create_drop_folder(source: Path, profile: str, run_date: date, period: str) -> Path:
    parent = source.parent / RESULTS_DIRECTORY / profile
    parent.mkdir(parents=True, exist_ok=True)
    return Path(mkdtemp(prefix=f"{run_date}_{period}_", dir=parent))
