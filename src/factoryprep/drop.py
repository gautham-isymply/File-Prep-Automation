"""File-drop adapter; preparation and detection rules stay in the existing engine."""
from __future__ import annotations

from datetime import date
from pathlib import Path

import typer

from . import reno_picker
from .automatic import resolve_automatic
from .cbg import prepare_invoice
from .drop_paths import create_drop_folder
from .engine import run
from .fagl_drop import fagl_group, prepare_fagl_drop
from .interactive import CancelRun, ResolvedInput, SkipFile, resolve_input, show_summary
from .post_prep import companion_lines
from .terminal import message, panel, preparing, show_comparisons, show_report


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
    message(f"Results folder: {folder}", "cyan")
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
                result = prepare_fagl_drop(source, config_dir, strict, run_date)
                show_report(result, concise=True)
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
                message(f"Results folder: {folder}", "cyan")
                with preparing(announce=True):
                    invoice = prepare_invoice(source, requests, folder, config_dir, strict)
                for report in invoice.values():
                    show_report(report, concise=True)
                if any(report.status == "FAILED" for report in invoice.values()):
                    raise ValueError("CBG invoice failed; see the causes above and JSON reports")
                show_comparisons(companion_lines(list(invoice.values())))
                succeeded += len(invoice)
                continue
            for request in requests:
                sheet_label = " + ".join(request.provenance.get("sheets", [])) or request.sheet
                if request.source_span:
                    start, end = request.source_span
                    period = f"source dates: {start} through {end}"
                else:
                    origin = request.provenance["origins"]["week_ending"]
                    period = f"week ending: {request.week_ending or 'not required'} ({origin})"
                message(f"Resolved: {request.profile} | sheet: {sheet_label} | {period}", "cyan")
                if request.overrides:
                    from .config import load_overrides
                    count = len(load_overrides(request.overrides).get("corrections", []))
                    message(f"Corrections/evidence: {request.overrides} | {count} correction(s)", "cyan")
                folder = _results_folder(source, request, run_date)
                fmt = request.spec.get("output", {}).get("format", "xlsx")
                target = folder / f"{source.stem}_{request.profile}_prepared.{fmt}"
                with preparing(announce=True):
                    result = run(
                        profile=request.profile, source=source, output=target, config_dir=config_dir,
                        sheet=request.sheet, week_ending=request.week_ending, strict=strict,
                        overrides=request.overrides, input_resolution=request.provenance,
                        reno_picked=selected is not None,
                        reno_hours_review=reno_picker.confirm_hours if selected is not None else None,
                    )
                show_report(result, concise=True)
                reports.append(result)
                if result.status == "FAILED":
                    raise ValueError(f"{request.profile} quality gate failed; see the causes above and JSON report")
                succeeded += 1
        except (ValueError, OSError, CancelRun, KeyboardInterrupt) as exc:
            show_comparisons(companion_lines(reports))
            message(f"[FAILED] {exc or 'Cancelled by operator'}", "bold red", stderr=True)
            message(f"Stopped immediately: {succeeded} succeeded; 1 failed; later files/jobs not processed.",
                    "bold red")
            return 1
    show_comparisons(companion_lines(reports))
    message(f"Drop complete: {succeeded} succeeded; 0 failed", "bold green")
    return 0


def _prepare_guided(files, profile, config_dir, sheet, week_ending, strict, overrides,
                    run_date) -> int:
    failed = 0
    skipped = 0
    reports = []
    succeeded = 0
    for index, source in enumerate(files, 1):
        panel(f"FactoryPrep | File {index} of {len(files)}", f"File: {source}")
        try:
            source = source.resolve()
            if not source.is_file() or source.suffix.lower() not in {
                ".xls", ".xlsx", ".xlsm", ".csv", ".tsv",
            }:
                raise ValueError("Drop an existing XLSX, XLSM, CSV or TSV file")
            request = resolve_input(source, profile, config_dir, sheet, week_ending,
                                    overrides, strict, True)
            show_summary(request, strict)
            folder = _results_folder(source, request, run_date)
            fmt = request.spec.get("output", {}).get("format", "xlsx")
            target = folder / f"{source.stem}_{request.profile}_prepared.{fmt}"
            with preparing(announce=True):
                result = run(
                    profile=request.profile, source=source, output=target, config_dir=config_dir,
                    sheet=request.sheet, week_ending=request.week_ending, strict=strict,
                    overrides=request.overrides, input_resolution=request.provenance,
                )
            show_report(result)
            reports.append(result)
            failed += result.status == "FAILED"
            succeeded += result.status == "PREPARED"
        except SkipFile:
            skipped += 1
            message("Skipped this file; no prepared output created.", "yellow")
        except (CancelRun, KeyboardInterrupt) as exc:
            message(f"\n{exc or 'Cancelled by operator'}. Remaining files were not processed.", "yellow")
            message(f"Drop cancelled: {succeeded} succeeded; {failed} failed; {skipped} skipped", "bold yellow")
            return failed + 1
        except (ValueError, OSError) as exc:
            failed += 1
            message(f"[FAILED] Could not prepare: {exc}", "bold red", stderr=True)
    show_comparisons(companion_lines(reports))
    message(f"Drop complete: {succeeded} succeeded; {failed} failed"
            + (f"; {skipped} skipped" if skipped else ""),
            "bold red" if failed else ("bold yellow" if skipped else "bold green"))
    return failed + skipped
