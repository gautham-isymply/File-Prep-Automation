"""Local path identity and atomic single-file publication primitives."""
from __future__ import annotations

import hashlib
import json
import os
import time
from pathlib import Path
from tempfile import NamedTemporaryFile


def same_path(a: Path, b: Path) -> bool:
    return (str(a.resolve()).casefold() == str(b.resolve()).casefold()
            or (a.exists() and b.exists() and a.samefile(b)))


def file_hash(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def temporary_path(target: Path) -> Path:
    target.parent.mkdir(parents=True, exist_ok=True)
    with NamedTemporaryFile(prefix=".factoryprep-", suffix=target.suffix,
                            dir=target.parent, delete=False) as handle:
        return Path(handle.name)


def _extended_windows_path(path: str) -> Path:
    if path.startswith(("\\\\?\\", "\\\\.\\")):
        return Path(path)
    if path.startswith("\\\\"):
        return Path("\\\\?\\UNC\\" + path[2:])
    return Path("\\\\?\\" + path)


def _publish_long_windows_path(source: str, destination: str, overwrite: bool) -> None:
    temporary = _extended_windows_path(source)
    target = _extended_windows_path(destination)
    move = temporary.replace if overwrite else temporary.rename
    for delay in (0.05, 0.1, 0.2, 0.4):
        try:
            move(target)
        except OSError as exc:
            if getattr(exc, "winerror", None) != 32:
                raise
            # A local scanner can briefly lock the ZIP immediately after it closes.
            time.sleep(delay)
        else:
            return
    move(target)


def publish(temporary: Path, target: Path, overwrite: bool = False) -> None:
    if os.name == "nt":
        source_name, target_name = os.path.abspath(temporary), os.path.abspath(target)
        if max(len(source_name), len(target_name)) >= 260:
            _publish_long_windows_path(source_name, target_name, overwrite)
            return
    if overwrite:
        temporary.replace(target)
    elif os.name == "nt":
        temporary.rename(target)
    else:
        os.link(temporary, target)


def write_json(path: Path, value: dict) -> None:
    """Avoid a truncated report on serialization/write failure; still separate from output."""
    content = json.dumps(value, indent=2, default=str, allow_nan=False)
    temporary = temporary_path(path)
    try:
        temporary.write_text(content, encoding="utf-8")
        publish(temporary, path, overwrite=True)
    finally:
        temporary.unlink(missing_ok=True)
