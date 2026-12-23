"""Unified CLI entry point; all business differences come from YAML profile/plugin."""
from __future__ import annotations

from datetime import date
from pathlib import Path
from typing import Annotated

import typer
import yaml

from .automatic import resolve_automatic
from .config import available_profiles, load_batch_manifest, load_profile, profiles_directory
from .detect import detect_profile
from .drop import prepare_dropped
from .engine import run
from .fagl import run_fagl
from .interactive import CancelRun, SkipFile, resolve_input, show_summary
from .post_prep import combined_lines, companion_lines
from .reconcile import combine_reports
from .safety import same_path
from .terminal import message, preparing, section, show_comparisons, show_report

app = typer.Typer(help="Factory Insights preparation and source-data quality checks (no BW integration)",
                  no_args_is_help=True)


@app.command("prepare-fagl")
def prepare_fagl_command(
    manifest: Annotated[Path, typer.Option("--manifest", help="Three-company source mapping YAML")],
    year_month: Annotated[str, typer.Option("--year-month", help="Explicit reporting month YYYYMM")],
    output: Annotated[Path, typer.Option("--output", "-o", help="New three-tab XLSX workbook")],
    report: Annotated[Path | None, typer.Option("--report")] = None,
    reference: Annotated[Path | None, typer.Option("--reference", help="Exact prepared comparison workbook")] = None,
    overwrite: Annotated[bool, typer.Option("--overwrite", help="Replace an existing output on success")] = False,
    strict: Annotated[bool, typer.Option("--strict/--allow-warnings")] = True,
    validate_only: Annotated[bool, typer.Option("--validate-only")] = False,
):
    """Rebuild all FAGL company tabs; no SAP extraction or loading."""
    try:
        with preparing():
            result = run_fagl(manifest, year_month, output, report, reference,
                              overwrite, strict, validate_only)
    except (ValueError, OSError) as exc:
        message(f"Could not start: {exc}", "bold red", stderr=True)
        raise typer.Exit(2) from exc
    show_report(result)
    if result.status == "FAILED":
        raise typer.Exit(2)


@app.command("profiles")
def profiles(config_dir: Annotated[Path | None, typer.Option(help="Custom directory of YAML profiles")] = None):
    """List available input workflows."""
    try:
        names = available_profiles(config_dir)
        if not names:
            raise ValueError("No profiles found in the requested directory")
        for name in names:
            profile = load_profile(name, config_dir)
            typer.echo(f"{name:20} {profile.get('description','')}")
    except (ValueError, OSError) as exc:
        typer.echo(f"Could not list profiles: {exc}", err=True)
        raise typer.Exit(2) from exc


@app.command("detect")
def detect(input: Annotated[Path, typer.Option("--input", "-i")],
           config_dir: Annotated[Path | None, typer.Option("--config-dir")] = None,
           sheet: Annotated[str | None, typer.Option("--sheet")] = None):
    """Conservatively identify a single matching profile from filename and headers."""
    try:
        typer.echo(detect_profile(input, config_dir, sheet))
    except (ValueError, OSError) as exc:
        typer.echo(f"Could not uniquely detect profile: {exc}", err=True)
        raise typer.Exit(2) from exc


@app.command("describe")
def describe(profile: str, config_dir: Path | None = None):
    """Show a profile's expected columns and preparation rules."""
    try:
        typer.echo(yaml.safe_dump(load_profile(profile, config_dir), sort_keys=False))
    except (ValueError, OSError) as exc:
        typer.echo(f"Could not describe profile: {exc}", err=True)
        raise typer.Exit(2) from exc


def _parse_week_ending(s: str | None) -> date | None:
    if s is None:
        return None
    try:
        import re
        if not re.fullmatch(r"\d{4}-\d{2}-\d{2}", s):
            raise ValueError("not YYYY-MM-DD")
        return date.fromisoformat(s)
    except ValueError as exc:
        raise typer.BadParameter("Use YYYY-MM-DD for --week-ending") from exc


def _execute(profile: str, input: Path, output: Path | None, config_dir: Path | None,
             sheet: str | None, week_ending: str | None, reference: Path | None,
             overrides: Path | None, strict: bool, report: Path | None,
             validate_only: bool, overwrite: bool = False,
             interactive: bool | None = False, month: str | None = None,
             fiscper: str | None = None) -> None:
    enabled = interactive is True
    automatic = interactive is None and not validate_only
    try:
        parsed_week = _parse_week_ending(week_ending)
        resolution = None
        if enabled:
            request = resolve_input(input, profile, config_dir, sheet, parsed_week,
                                    overrides, strict, True)
            profile, sheet, parsed_week, overrides = (
                request.profile, request.sheet, request.week_ending, request.overrides)
            resolution = request.provenance
            show_summary(request, strict)
        elif automatic:
            requests = resolve_automatic(input, profile, config_dir, sheet, parsed_week, overrides)
            if len(requests) != 1:
                raise ValueError("This file has multiple configured companion workflows; use drop FILE to prepare them all")
            request = requests[0]
            profile, sheet, parsed_week, overrides = (
                request.profile, request.sheet, request.week_ending, request.overrides)
            resolution = request.provenance
            sheet_label = " + ".join(resolution.get("sheets", [])) or sheet
            message(f"Resolved: {profile} | sheet: {sheet_label} | week ending: {parsed_week or 'not required'}", "cyan")
        with preparing(announce=enabled):
            result = run(profile=profile, source=input, output=output, config_dir=config_dir,
                         sheet=sheet, week_ending=parsed_week,
                         reference=reference, overrides=overrides, strict=strict,
                         validate_only=validate_only, report_path=report, overwrite=overwrite,
                         input_resolution=resolution, month=month, fiscper=fiscper)
    except (SkipFile, CancelRun, KeyboardInterrupt) as exc:
        message(str(exc) or "Preparation skipped or cancelled; no prepared output created.", "yellow")
        raise typer.Exit(2) from exc
    except (ValueError, OSError) as exc:
        message(f"Could not start: {exc}", "bold red", stderr=True)
        raise typer.Exit(2) from exc
    show_report(result, concise=automatic)
    if result.status == "FAILED":
        raise typer.Exit(2)


@app.command("prepare")
def prepare(
    profile: Annotated[str, typer.Option("--profile", "-p", help="Workflow ID, e.g. gbr, or auto to detect")],
    input: Annotated[Path, typer.Option("--input", "-i", help="Original source workbook/CSV")],
    output: Annotated[Path | None, typer.Option("--output", "-o")] = None,
    config_dir: Annotated[Path | None, typer.Option("--config-dir")] = None,
    sheet: Annotated[str | None, typer.Option("--sheet")] = None,
    week_ending: Annotated[str | None, typer.Option("--week-ending", help="Saturday YYYY-MM-DD")] = None,
    reference: Annotated[Path | None, typer.Option("--reference", help="Real destination header template")] = None,
    overrides: Annotated[Path | None, typer.Option("--overrides", help="Reviewed corrections and source evidence YAML")] = None,
    strict: Annotated[bool, typer.Option("--strict/--allow-warnings", help="Warnings block by default")] = True,
    report: Annotated[Path | None, typer.Option("--report", help="Path for JSON quality report")] = None,
    overwrite: Annotated[bool, typer.Option("--overwrite", help="Replace existing output after checks pass")] = False,
    interactive: Annotated[bool | None, typer.Option("--interactive/--no-interactive", help="Legacy guided questions / explicit CLI-only inputs; default: automatic config resolution")] = None,
    month: Annotated[str | None, typer.Option("--month", help="ZPE reporting month in YYYYMM")] = None,
    fiscper: Annotated[str | None, typer.Option("--fiscper", help="Confirmed Revenue fiscal period YYYYPPP")] = None,
):
    """Validate, normalize and generate a candidate prepared file (no BW loading)."""
    _execute(profile, input, output, config_dir, sheet, week_ending, reference,
             overrides, strict, report, False, overwrite, interactive, month, fiscper)


@app.command("validate")
def validate(
    profile: Annotated[str, typer.Option("--profile", "-p")],
    input: Annotated[Path, typer.Option("--input", "-i")],
    output: Annotated[Path | None, typer.Option("--output", help="Output name used to locate report")] = None,
    config_dir: Annotated[Path | None, typer.Option("--config-dir")] = None,
    sheet: Annotated[str | None, typer.Option("--sheet")] = None,
    week_ending: Annotated[str | None, typer.Option("--week-ending")] = None,
    reference: Annotated[Path | None, typer.Option("--reference")] = None,
    overrides: Annotated[Path | None, typer.Option("--overrides")] = None,
    strict: Annotated[bool, typer.Option("--strict/--allow-warnings")] = True,
    report: Annotated[Path | None, typer.Option("--report")] = None,
    month: Annotated[str | None, typer.Option("--month", help="ZPE reporting month in YYYYMM")] = None,
    fiscper: Annotated[str | None, typer.Option("--fiscper", help="Confirmed Revenue fiscal period YYYYPPP")] = None,
):
    """Run every check, produce JSON report, but do not create prepared output."""
    _execute(profile, input, output, config_dir, sheet, week_ending, reference,
             overrides, strict, report, True, month=month, fiscper=fiscper)


@app.command("batch")
def batch(manifest: Annotated[Path, typer.Option("--manifest", help="YAML containing jobs list")],
          strict: Annotated[bool, typer.Option("--strict/--allow-warnings")] = True):
    """Prepare multiple files sequentially, each with its own YAML profile."""
    try:
        jobs = load_batch_manifest(manifest)
        protected = [manifest]
        writes = []
        for job in jobs:
            root = Path(job["config_dir"]) if job.get("config_dir") else None
            source = Path(job["input"])
            if job["profile"] == "auto":
                job["profile"] = detect_profile(source, root, job.get("sheet"))
            spec = load_profile(job["profile"], root)
            if spec.get("processor") == "fagl":
                raise ValueError("FAGL requires prepare-fagl")
            fmt = spec.get("output", {}).get("format", "xlsx")
            target = Path(job["output"]) if job.get("output") else source.with_name(
                f"{source.stem}_{job['profile']}_prepared.{fmt}")
            audit = Path(job["report"]) if job.get("report") else target.with_name(
                target.stem + "_quality.json")
            job["output"], job["report"] = str(target), str(audit)
            protected.extend([source, (root or profiles_directory()) / f"{job['profile']}.yaml"])
            protected.extend(Path(job[k]) for k in ("reference", "overrides") if job.get(k))
            writes.extend([target, audit])
        if any(same_path(a, b) for i, a in enumerate(writes) for b in writes[i + 1:]):
            raise ValueError("Batch output/report paths must be unique across all jobs")
        if any(same_path(a, b) for a in writes for b in protected):
            raise ValueError("Batch output/report must not overwrite any declared input or manifest")
    except (ValueError, OSError) as exc:
        message(f"Could not start batch: {exc}", "bold red", stderr=True)
        raise typer.Exit(2) from exc
    failed = 0
    reports = []
    for index, job in enumerate(jobs, 1):
        section(f"Job {index}/{len(jobs)}")
        try:
            with preparing():
                result = run(profile=job["profile"], source=Path(job["input"]),
                             output=Path(job["output"]),
                             config_dir=Path(job["config_dir"]) if job.get("config_dir") else None,
                             sheet=job.get("sheet"),
                             week_ending=_parse_week_ending(job.get("week_ending")),
                             reference=Path(job["reference"]) if job.get("reference") else None,
                             overrides=Path(job["overrides"]) if job.get("overrides") else None,
                             strict=strict or job.get("strict", True),
                             overwrite=job.get("overwrite", False), protected_paths=protected,
                             report_path=Path(job["report"]))
            show_report(result)
            reports.append(result)
            if result.status == "FAILED":
                failed += 1
        except (ValueError, OSError, KeyError) as exc:
            failed += 1
            message(f"Job {index}: ERROR: {exc}", "bold red", stderr=True)
    show_comparisons(companion_lines(reports))
    message(f"Batch complete: {len(jobs) - failed} succeeded; {failed} failed",
            "bold red" if failed else "bold green")
    if failed:
        raise typer.Exit(2)


@app.command("drop")
def drop(
    files: Annotated[list[Path], typer.Argument(help="One or more source files")],
    profile: Annotated[str, typer.Option("--profile", "-p")] = "auto",
    config_dir: Annotated[Path | None, typer.Option("--config-dir")] = None,
    sheet: Annotated[str | None, typer.Option("--sheet")] = None,
    week_ending: Annotated[str | None, typer.Option("--week-ending")] = None,
    strict: Annotated[bool, typer.Option("--strict/--allow-warnings")] = True,
    overrides: Annotated[Path | None, typer.Option("--overrides", help="Reviewed corrections/refresh evidence YAML")] = None,
    interactive: Annotated[bool | None, typer.Option("--interactive/--no-interactive", help="Legacy guided questions; default: automatic, no questions")] = None,
    reno_picker: Annotated[bool, typer.Option("--reno-picker", help="Choose a recent Reno XLSX/XLSM sheet in a desktop window")] = False,
):
    """Resolve from files/config and prepare without questions; stop at the first failure."""
    if prepare_dropped(files, profile, config_dir, sheet, _parse_week_ending(week_ending),
                       strict, overrides, interactive, reno_picker=reno_picker):
        raise typer.Exit(2)


@app.command("reconcile")
def reconcile(
    group: Annotated[str, typer.Option("--group")],
    reports: Annotated[list[Path], typer.Option("--component", help="Repeat for each component quality JSON")],
    output: Annotated[Path, typer.Option("--output", "-o")],
):
    """Combine two approved weekly CBG or US source audits."""
    try:
        result = combine_reports(group, reports, output)
    except (ValueError, OSError, KeyError, TypeError) as exc:
        message(f"Cannot reconcile: {exc}", "bold red", stderr=True)
        raise typer.Exit(2) from exc
    message(f"[{result['status']}] {group}: paid={result['paid_hours']}, OT={result['ot_hours']}",
            "bold green")
    message(f"Output: {output}")
    show_comparisons(combined_lines(result))


if __name__ == "__main__":
    app()
