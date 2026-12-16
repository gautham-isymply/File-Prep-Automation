"""Shared guided preparation input collection; processing never prompts."""
from __future__ import annotations

import re
import sys
from collections.abc import Callable
from dataclasses import dataclass
from datetime import date
from pathlib import Path
from typing import TypeVar

import typer

from .config import load_overrides
from .detect import inspect_source
from .safety import file_hash
from .terminal import choices_table, console, message, panel

T = TypeVar("T")


class SkipFile(Exception):
    pass


class CancelRun(Exception):
    pass


def is_interactive() -> bool:
    return bool(sys.stdin and sys.stdout and sys.stdin.isatty() and sys.stdout.isatty())


def saturday(value: str) -> date:
    if not re.fullmatch(r"\d{4}-\d{2}-\d{2}", value):
        raise ValueError("Use YYYY-MM-DD, for example 2026-12-05")
    try:
        parsed = date.fromisoformat(value)
    except ValueError as exc:
        raise ValueError("Enter a real calendar date in YYYY-MM-DD format") from exc
    if parsed.weekday() != 5:
        raise ValueError("The week-ending date must be a Saturday")
    return parsed


def ask(question: str, validate: Callable[[str], T], enabled: bool, option: str) -> T:
    if not enabled:
        raise ValueError(f"{question} Supply {option}, or use --interactive to answer questions.")
    while True:
        console().print(f"{question} (skip = skip this file; cancel = stop): ",
                        end="", soft_wrap=True)
        try:
            value = input().strip()
        except (EOFError, OSError, KeyboardInterrupt) as exc:
            raise CancelRun("Input ended; cancelled without completing this file") from exc
        if value.casefold() == "skip":
            raise SkipFile
        if value.casefold() == "cancel":
            raise CancelRun("Cancelled by operator")
        try:
            return validate(value)
        except (ValueError, OSError) as exc:
            message(f"Please try again: {exc}", "yellow")


def choose(label: str, choices: list[tuple[str, str]], enabled: bool,
           option: str, force: bool = False) -> str:
    if len(choices) == 1 and not force:
        return choices[0][0]
    choices_table(label, choices)

    def validate(value):
        if value.isascii() and value.isdigit() and 1 <= int(value) <= len(choices):
            return choices[int(value) - 1][0]
        if value in {key for key, _ in choices}:
            return value
        raise ValueError(f"Enter a number from 1 to {len(choices)}, or an exact name from the list")

    return ask(f"Choose {label.lower()} by number or exact name", validate, enabled, option)


@dataclass
class ResolvedInput:
    profile: str
    sheet: str | None
    week_ending: date | None
    overrides: Path | None
    spec: dict
    provenance: dict
    source_span: tuple[date, date] | None = None


def show_summary(request: ResolvedInput, strict: bool) -> None:
    panel("Ready to prepare", "\n".join([
        f"Workflow: {request.profile}", f"Worksheet: {request.sheet}",
        f"Week ending: {request.week_ending or 'not supplied'}",
        f"Corrections / evidence: {request.overrides or 'none'}",
        f"Quality gate: {'errors and warnings block' if strict else 'errors block; warnings allowed'}",
    ]))


def resolve_input(source: Path, profile: str, config_dir: Path | None,
                  sheet: str | None, week_ending: date | None, overrides: Path | None,
                  strict: bool, enabled: bool) -> ResolvedInput:
    detection = inspect_source(source, config_dir, sheet, profile)
    if profile == "auto":
        candidates, conflict, origin = detection.preferred()
    else:
        candidates, conflict, origin = detection.candidates, None, "cli"
        if not candidates:
            raise ValueError(f"Selected profile {profile!r} has no compatible worksheet; "
                             "check --sheet, source headers or the reviewed --config-dir")
    if conflict:
        typer.echo(conflict)
    names = sorted({c.profile for c in candidates})
    if len(names) > 1 and not enabled:
        raise ValueError(f"Ambiguous matching workflows {names}; supply --profile and --sheet")
    descriptions = {c.profile: c.spec.get("description", c.profile) for c in candidates}
    selected = choose("Workflow", [(n, f"{n} - {descriptions[n]}") for n in names],
                      enabled, "--profile PROFILE", force=bool(conflict))
    profile_origin = "operator" if len(names) > 1 or conflict else origin
    typer.echo(f"Detected workflow: {selected} - {descriptions[selected]}")
    matching = [c for c in candidates if c.profile == selected]
    if len(matching) > 1:
        message("Several worksheets match. Choose the source scope for this run "
                "(for example FTE or Temp); only that worksheet will be prepared.")
    selected_sheet = choose("Worksheet", [(c.sheet, c.sheet) for c in matching],
                            enabled, "--sheet NAME")
    chosen = next(c for c in matching if c.sheet == selected_sheet)
    spec = chosen.spec
    typer.echo(f"Worksheet: {selected_sheet}")
    origins = {"profile": profile_origin,
               "sheet": "cli" if sheet is not None else (
                   "config" if spec.get("source_sheet") else (
                       "operator" if len(matching) > 1 else "layout"))}
    if week_ending is not None:
        week_ending = saturday(week_ending.isoformat())
        origins["week_ending"] = "cli"
    elif chosen.derived_week is not None:
        week_ending = chosen.derived_week
        origins["week_ending"] = "source_date_header"
        typer.echo(f"Week ending: {week_ending} (one complete source week)")
    else:
        needs_week = bool(spec.get("reconciliation_date_column") or
                          spec.get("date_continuity_column") or
                          spec.get("processor") in {"jz", "reno"})
        # --allow-warnings retains the established optional weekly diagnostics in scripts.
        if needs_week and (enabled or strict or spec.get("processor") in {"jz", "reno"}):
            message("The reporting week controls weekly checks; monthly source rows are retained.")
            week_ending = ask("Week-ending date is needed for this run. Enter Saturday (YYYY-MM-DD)",
                              saturday, enabled, "--week-ending YYYY-MM-DD")
            origins["week_ending"] = "operator"
        else:
            origins["week_ending"] = "not_supplied"

    override_hash = None

    def overrides_path(value: str) -> Path:
        nonlocal override_hash
        if not value.strip():
            raise ValueError("Enter the path to an existing corrections/evidence YAML file")
        path = Path(value.strip().strip('"')).expanduser().resolve()
        digest = file_hash(path)
        content = load_overrides(path)
        corrections = content.get("corrections", [])
        if any(fix["profile"] != selected for fix in corrections):
            raise ValueError(f"Every correction must target the selected profile {selected}")
        if spec.get("external_refresh"):
            evidence = content.get("source_evidence")
            if not evidence or evidence["sha256"].lower() != detection.source_sha256:
                raise ValueError("Refresh evidence must contain source_evidence matching this saved file's SHA-256")
        if file_hash(path) != digest:
            raise ValueError("Corrections/evidence changed while reading; retry with a stable file")
        override_hash = digest
        if enabled:
            message(f"Reviewed corrections file: {path}", "cyan")
            for fix in corrections:
                keys = ", ".join(f"{key}={value}" for key, value in fix["match"].items())
                message(f"  {keys}: {fix['column']} {fix['expected_old']} -> {fix['new_value']}")
            if corrections:
                message("Each correction must match exactly one row and its expected old value. "
                        "Total hours are preserved; arithmetic warnings still block.")
        return path

    if overrides is not None:
        overrides = overrides_path(str(overrides))
        origins["overrides"] = "cli"
    elif spec.get("external_refresh"):
        typer.echo("This workflow needs an already refreshed export and its source-owner evidence. "
                   "The application does not refresh Excel.")
        overrides = ask("Path to refresh-evidence YAML", overrides_path, enabled, "--overrides FILE")
        origins["overrides"] = "operator"
    elif enabled and spec.get("manual_review"):
        example = Path("config/examples/approved_corrections.yaml")
        suggestion = example if example.is_file() else None
        panel("Reviewed corrections", "Choose your approved row-keyed YAML, or enter none to keep "
              "source hours. The repository example contains illustrative keys and values; "
              "review them against the selected source before use.")

        def corrections_path(value: str) -> Path | None:
            if value.casefold() == "none":
                return None
            if not value and suggestion:
                value = str(suggestion)
            path = overrides_path(value)
            if not load_overrides(path).get("corrections"):
                raise ValueError("Choose YAML with at least one reviewed correction, or enter none")
            return path

        default = f"; Enter to use {suggestion}" if suggestion else ""
        overrides = ask(f"Path to approved corrections YAML (or none{default})",
                        corrections_path, enabled, "--overrides FILE")
        origins["overrides"] = "operator" if overrides else "operator_none"
    else:
        origins["overrides"] = "not_required"
    provenance = {"profile": selected, "sheet": selected_sheet,
                  "week_ending": str(week_ending) if week_ending else None,
                  "overrides": str(overrides) if overrides else None,
                  "origins": origins, "filename_rules": detection.filename_rules,
                  "source_sha256": detection.source_sha256,
                  "profile_sha256": chosen.profile_sha256}
    if overrides is not None:
        provenance["overrides_sha256"] = override_hash
    return ResolvedInput(selected, selected_sheet, week_ending, overrides, spec, provenance)
