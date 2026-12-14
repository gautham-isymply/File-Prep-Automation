"""Local path identity and atomic single-file publication primitives."""
from __future__ import annotations

import hashlib
import json
import os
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


def publish(temporary: Path, target: Path, overwrite: bool = False) -> None:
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
