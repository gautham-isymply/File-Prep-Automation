"""File-drop adapter; preparation and detection rules stay in the existing engine."""
from __future__ import annotations

from datetime import date
from pathlib import Path

import typer

from . import reno_picker
from .automatic import resolve_automatic
from .cbg import prepare_invoice
from .drop_paths import create_drop_folder
from .engine import format_report, run
from .fagl_drop import fagl_group, prepare_fagl_drop
from .interactive import CancelRun, ResolvedInput, SkipFile, resolve_input, show_summary
from .post_prep import companion_lines
from .terminal import panel, preparing


def prepare_dropped(
    files: list[Path], profile: str, config_dir: Path | None,
    sheet: str | None, week_ending: date | None, strict: bool,
    overrides: Path | None = None, interactive: bool | None = None, *, reno_picker: bool = False,
) -> int:
    run_date = date.today()
    if interactive is not True:
        return _prepare_automatic(files, profile, config_dir, sheet, week_ending, strict, overrides,
                                  run_date, reno_picker)
    if reno_picker:
        raise typer.BadParameter("Choose either --interactive or --reno-picker")
    return _prepare_guided(files, profile, config_dir, sheet, week_ending, strict, overrides,
                           run_date)


def _results_folder(source: Path, request: ResolvedInput, run_date: date) -> Path:
    if request.week_ending:
        period = f"WE-{request.week_ending}"
    elif request.source_span:
        start, end = request.source_span
        period = f"Span-{start}_to_{end}"
    else:
        period = "Unscoped"
    folder = create_drop_folder(source, request.profile, run_date, period)
    typer.echo(f"Results folder: {folder}")
    return folder


def _prepare_automatic(files, profile, config_dir, sheet, week_ending, strict, overrides,
                       run_date, use_reno_picker) -> int:
    succeeded = 0
    monthly_groups = set()
    reports = []
    for index, item in enumerate(files, 1):
        source = item.resolve()
        panel(f"FactoryPrep | File {index} of {len(files)}", f"File: {source}")
        try:
            if not source.is_file() or source.suffix.lower() not in {".xls", ".xlsx", ".xlsm", ".csv", ".tsv"}:
                raise ValueError(f"Input must be an existing XLS/XLSX/XLSM/CSV/TSV file: {source}")
            if fagl_group(source, profile, config_dir):
                if source.parent in monthly_groups:
                    continue
                if overrides or week_ending or sheet:
                    raise ValueError("FAGL drops use automation source mappings and fagl-period.yaml, not hours options")
                monthly_groups.add(source.parent)
                result, report_path = prepare_fagl_drop(source, config_dir, strict, run_date)
                typer.echo(format_report(result, concise=True))
                typer.echo(f"Quality report: {report_path}")
                if result.status == "FAILED":
                    raise ValueError("FAGL quality gate failed; see the causes above and JSON report")
                succeeded += 1
                continue
            selected = (reno_picker.resolve_picked_reno(source, profile, config_dir, sheet, week_ending,
                                                        overrides, run_date) if use_reno_picker else None)
            requests = ([selected] if selected else
                        resolve_automatic(source, profile, config_dir, sheet, week_ending, overrides))
            if [job.profile for job in requests] == ["cbg_core", "cbg_starline"]:
                folder = create_drop_folder(source, "cbg", run_date, f"WE-{requests[0].week_ending}")
                typer.echo(f"Results folder: {folder}")
                with preparing(True):
                    invoice = prepare_invoice(source, requests, folder, config_dir, strict)
                for path, report in invoice.items():
                    typer.echo(format_report(report, concise=True))
                    typer.echo(f"Quality report: {path}")
                if any(report.status == "FAILED" for report in invoice.values()):
                    raise ValueError("CBG invoice failed; see the causes above and JSON reports")
                for line in companion_lines(list(invoice.values())):
                    typer.echo(line)
                succeeded += len(invoice)
                continue
            for request in requests:
                sheet_label = " + ".join(request.provenance.get("sheets", [])) or request.sheet
                typer.echo(f"Resolved: {request.profile} | sheet: {sheet_label} | "
                           f"week ending: {request.week_ending or 'not required'} "
                           f"({request.provenance['origins']['week_ending']})")
                if request.overrides:
                    from .config import load_overrides
                    count = len(load_overrides(request.overrides).get("corrections", []))
                    typer.echo(f"Corrections/evidence: {request.overrides} | {count} correction(s)")
                folder = _results_folder(source, request, run_date)
                fmt = request.spec.get("output", {}).get("format", "xlsx")
                target = folder / f"{source.stem}_{request.profile}_prepared.{fmt}"
                with preparing(True):
                    result = run(
                        profile=request.profile, source=source, output=target, config_dir=config_dir,
                        sheet=request.sheet, week_ending=request.week_ending, strict=strict,
                        overrides=request.overrides, input_resolution=request.provenance,
                        reno_picked=selected is not None,
                        reno_hours_review=reno_picker.confirm_hours if selected is not None else None,
                    )
                typer.echo(format_report(result, concise=True))
                typer.echo(f"Quality report: {target.with_name(target.stem + '_quality.json')}")
                reports.append(result)
                if result.status == "FAILED":
                    raise ValueError(f"{request.profile} quality gate failed; see the causes above and JSON report")
                succeeded += 1
        except (ValueError, OSError, CancelRun, KeyboardInterrupt) as exc:
            for line in companion_lines(reports):
                typer.echo(line)
            typer.echo(f"[FAILED] {exc or 'Cancelled by operator'}", err=True)
            typer.echo(f"Stopped immediately: {succeeded} succeeded; 1 failed; later files/jobs not processed.")
            return 1
    for line in companion_lines(reports):
        typer.echo(line)
    typer.echo(f"Drop complete: {succeeded} succeeded; 0 failed")
    return 0


def _prepare_guided(files, profile, config_dir, sheet, week_ending, strict, overrides,
                    run_date) -> int:
    enabled = True
    failed = 0
    skipped = 0
    reports = []
    succeeded = 0
    for index, source in enumerate(files, 1):
        if enabled:
            panel(f"FactoryPrep | File {index} of {len(files)}", f"File: {source}")
        else:
            typer.echo(f"\nFile: {source}")
        try:
            source = source.resolve()
            if not source.is_file() or source.suffix.lower() not in {
                ".xls", ".xlsx", ".xlsm", ".csv", ".tsv",
            }:
                raise ValueError("Drop an existing XLSX, XLSM, CSV or TSV file")
            request = resolve_input(source, profile, config_dir, sheet, week_ending,
                                    overrides, strict, enabled)
            if enabled:
                show_summary(request, strict)
            folder = _results_folder(source, request, run_date)
            fmt = request.spec.get("output", {}).get("format", "xlsx")
            target = folder / f"{source.stem}_{request.profile}_prepared.{fmt}"
            with preparing(enabled):
                result = run(
                    profile=request.profile, source=source, output=target, config_dir=config_dir,
                    sheet=request.sheet, week_ending=request.week_ending, strict=strict,
                    overrides=request.overrides, input_resolution=request.provenance,
                )
            typer.echo(format_report(result))
            reports.append(result)
            typer.echo(f"Quality report: {target.with_name(target.stem + '_quality.json')}")
            failed += result.status == "FAILED"
            succeeded += result.status == "PREPARED"
        except SkipFile:
            skipped += 1
            typer.echo("Skipped this file; no prepared output created.")
        except (CancelRun, KeyboardInterrupt) as exc:
            typer.echo(f"\n{exc or 'Cancelled by operator'}. Remaining files were not processed.")
            typer.echo(f"Drop cancelled: {succeeded} succeeded; {failed} failed; {skipped} skipped")
            return failed + 1
        except (ValueError, OSError) as exc:
            failed += 1
            typer.echo(f"[FAILED] Could not prepare: {exc}", err=True)
    for line in companion_lines(reports):
        typer.echo(line)
    typer.echo(f"Drop complete: {succeeded} succeeded; {failed} failed"
               + (f"; {skipped} skipped" if skipped else ""))
    return failed + skipped
