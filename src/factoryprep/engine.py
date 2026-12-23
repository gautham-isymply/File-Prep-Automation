"""Orchestration: never write output if an ERROR is present."""
from __future__ import annotations

import json
import re
from copy import deepcopy
from datetime import date
from pathlib import Path

from .config import _reporting_month, load_overrides, load_profile, profiles_directory
from .detect import detect_profile
from .io import read_book, read_reference_columns, write_prepared
from .models import Context, Prepared, RunReport
from .pipelines.jz import prepare_jz, prepare_raw_jz, prepare_weekly_jz
from .pipelines.reno import (
    CONFIRMED_HOURS,
    HOLIDAY_HOURS,
    MISSING_DATES,
    MissingWeekDates,
    ReviewRenoHours,
    choose_reno_sheet,
    prepare_reno,
    prepare_reno_calendar,
    validate_reno_output,
)
from .pipelines.tabular import prepare_tabular, select_tabular_sheet
from .pipelines.zpe_orders import prepare_orders, verify_saved_orders
from .pipelines.zpe_revenue import prepare_revenue, verify_saved_revenue
from .post_prep import comparison_lines
from .reno_sheet import prepare_picked_reno
from .safety import file_hash, publish, same_path, temporary_path, write_json
from .validation import build_validation_sheet


def run(profile: str, source: Path, output: Path | None = None,
        config_dir: Path | None = None, sheet: str | None = None,
        week_ending: date | None = None, reference: Path | None = None,
        overrides: Path | None = None, strict: bool = True,
        validate_only: bool = False, report_path: Path | None = None,
        overwrite: bool = False, protected_paths: list[Path] | None = None,
        input_resolution: dict | None = None, *, reno_picked: bool = False,
        reno_hours_review: ReviewRenoHours | None = None,
        staged_sheets: list[Prepared] | None = None, month: str | None = None,
        fiscper: str | None = None) -> RunReport:
    """When staging, the caller owns publication of both workbook and reports."""
    if staged_sheets is not None and not validate_only:
        raise ValueError("Staging requires validate_only")
    if any(type(flag) is not bool for flag in (strict, validate_only, overwrite)):
        raise ValueError("strict, validate_only and overwrite must be booleans")
    if week_ending is not None and type(week_ending) is not date:
        raise ValueError("week_ending must be a date")
    source = Path(source)
    if profile == "auto":
        profile = detect_profile(source, config_dir, sheet)
    spec = load_profile(profile, config_dir)
    orders = spec.get("processor") == "zpe_orders"
    revenue = spec.get("processor") == "zpe_revenue"
    if month is not None:
        if not (orders or revenue):
            raise ValueError("--month applies to ZPE Orders and Revenue")
        month = _reporting_month(month, profile)
    if revenue and month is None:
        raise ValueError("ZPE Revenue requires --month YYYYMM for the billing month")
    if fiscper is not None:
        if not revenue:
            raise ValueError("--fiscper applies to ZPE Revenue")
        if (not isinstance(fiscper, str) or not re.fullmatch(r"[0-9]{7}", fiscper)
                or fiscper[:4] == "0000" or fiscper[4:] == "000"):
            raise ValueError("--fiscper must be YYYYPPP with a nonzero fiscal year and period")
    if spec.get("processor") == "fagl":
        raise ValueError("FAGL requires prepare-fagl with a three-company manifest")
    if reno_picked and (profile != "reno" or sheet is None or week_ending is None):
        raise ValueError("A Reno picker run requires a Reno sheet and week ending")
    if reno_hours_review is not None and not reno_picked:
        raise ValueError("Reviewing Reno hours requires the desktop sheet picker")
    if sheet is None:
        sheet = spec.get("source_sheet")
    fmt = spec.get("output", {}).get("format", "xlsx")
    target = output or source.with_name(f"{source.stem}_{profile}_prepared.{fmt}")
    report_file = report_path or target.with_name(target.stem + "_quality.json")
    result = RunReport(profile, str(source))
    resolution = deepcopy(input_resolution) if input_resolution is not None else None
    if resolution is not None:
        result.diagnostics["input_resolution"] = resolution
    profile_path = (config_dir or profiles_directory()) / f"{profile}.yaml"
    protected = [source, profile_path, *(protected_paths or [])]
    protected.extend(p for p in (reference, overrides) if p is not None)
    if any(same_path(report_file, p) for p in [*protected, target]):
        raise ValueError("Report must differ from all inputs and candidate output")
    # A safe report can describe an invalid output path; no protected input is written.
    unsafe_output = any(same_path(target, p) for p in protected)
    tmp = None
    try:
        hashes = {p: file_hash(p) for p in (source, profile_path, reference, overrides) if p}
        if resolution is not None:
            expected = {source: resolution["source_sha256"],
                        profile_path: resolution["profile_sha256"]}
            if overrides:
                expected[overrides] = resolution["overrides_sha256"]
            if any(hashes[p] != digest for p, digest in expected.items()):
                raise ValueError("Source, profile or evidence changed after input selection; retry the file")
        ctx = Context(spec, week_ending, sheet, load_overrides(overrides), strict, reference)
        corrections = ctx.overrides.get("corrections", [])
        if any(fix["profile"] != profile for fix in corrections):
            result.add("ERROR", "UNUSED_CORRECTION", "Every supplied correction must target this profile")
        if unsafe_output:
            result.add("ERROR", "IN_PLACE_OVERWRITE", "Output must differ from every input/evidence path")
        if target.exists() and not overwrite and not validate_only and not unsafe_output:
            result.add("ERROR", "OUTPUT_EXISTS", "Choose a fresh output or explicitly allow overwrite")
        if not strict:
            result.add("INFO", "WARNINGS_ALLOWED", "Operator explicitly allowed warnings for this candidate")
        if target.suffix.lower() != f".{fmt}":
            result.add("ERROR", "OUTPUT_EXTENSION_MISMATCH",
                       f"Profile creates {fmt.upper()}; output path must end in .{fmt}")
        if week_ending and week_ending.weekday() != 5:
            result.add("ERROR", "INVALID_WEEK_END", "Global week-ending must be a Saturday")
        source_hash = hashes[source]
        book = None if reno_picked else read_book(
            source, data_only=not orders, sheet=sheet if orders or revenue else None,
            exact_xlsx=orders or revenue,
        )
        if file_hash(source) != source_hash:
            raise ValueError("Source changed while being read; retry with a stable export")
        refresh = ctx.overrides.get("source_evidence")
        weekly = spec.get("weekly_source")
        use_weekly = bool(spec.get("processor") == "jz" and spec.get("source_mode") != "raw_cells" and weekly and (
            not sheet or sheet == weekly["sheet"]
        ) and any(s.name == weekly["sheet"] for s in book.sheets))
        schema_status = weekly.get("source_schema_status", spec.get("source_schema_status")) if use_weekly else spec.get("source_schema_status")
        if schema_status == "provisional":
            result.add("WARNING", "PROVISIONAL_SOURCE_SCHEMA",
                       "Selected source route retains a provisional contract; review source/template evidence and mapping.")
        if corrections and spec.get("processor") == "reno":
            result.add("ERROR", "UNSUPPORTED_CORRECTION", "This extraction route does not apply row corrections")
        if spec.get("external_refresh"):
            if refresh and refresh["sha256"].lower() == source_hash:
                result.add("INFO", "EXTERNAL_REFRESH_ATTESTED",
                           "Source owner attests refreshed export; Python did not refresh it")
            elif refresh:
                result.add("ERROR", "SOURCE_EVIDENCE_MISMATCH", "Refresh evidence does not match source bytes")
            else:
                result.add("ERROR", "EXTERNAL_REFRESH_NOT_PERFORMED",
                       "Excel linked/Power Query data is NOT refreshed by this program; "
                       "supply an already refreshed export")
        if orders:
            if week_ending is not None:
                result.add("ERROR", "ORDERS_WEEK_UNSUPPORTED", "Use --month for ZPE Orders")
            if overrides:
                result.add("ERROR", "ORDERS_OVERRIDES_UNSUPPORTED", "ZPE Orders does not apply overrides")
            prepared = prepare_orders(book.sheets, spec, month, result)
        elif revenue:
            if week_ending is not None:
                result.add("ERROR", "REVENUE_WEEK_UNSUPPORTED", "Use --month for ZPE Revenue")
            if overrides:
                result.add("ERROR", "REVENUE_OVERRIDES_UNSUPPORTED", "ZPE Revenue does not apply overrides")
            prepared = prepare_revenue(book.sheets, spec, month, fiscper, result)
        elif reno_picked:
            prepared = prepare_picked_reno(source, ctx, result, reno_hours_review)
        elif spec.get("processor") == "jz" and spec.get("source_mode") == "raw_cells":
            prepared = prepare_raw_jz(book.sheets, ctx, result)
        elif use_weekly:
            prepared = prepare_weekly_jz(book.sheets, ctx, result)
        elif spec.get("processor") == "reno":
            if spec.get("timecard", {}).get("combine_sheets"):
                prepared = prepare_reno_calendar(book.sheets, ctx, result)
            else:
                selected, index, dates = choose_reno_sheet(book.sheets, ctx)
                result.source_sheet = selected.name
                result.rows_in = max(0, len(selected.rows) - index - 1)
                prepared = prepare_reno(selected, index, dates, ctx, result)
        else:
            selected, index = select_tabular_sheet(book.sheets, ctx, result)
            result.source_sheet = selected.name
            result.rows_in = max(0, len(selected.rows) - index - 1)
            processor = prepare_jz if spec.get("processor") == "jz" else prepare_tabular
            prepared = processor(selected, index, ctx, result)
        result.rows_out = len(prepared.rows)
        result.columns_out = prepared.columns
        result.diagnostics = prepared.diagnostics
        if use_weekly:
            result.diagnostics["source_schema_policy"] = {"route": "weekly_source", "status": schema_status,
                                                         "year": weekly["year"]}
        if resolution is not None:
            result.diagnostics["input_resolution"] = resolution
        result.diagnostics["quality_policy"] = {"warnings_block": strict}
        nonblocking_warnings = {MISSING_DATES} if spec.get("processor") == "reno" else set()
        if spec.get("processor") == "reno" and spec.get("timecard", {}).get("holiday_pattern"):
            nonblocking_warnings.add(HOLIDAY_HOURS)
        if reno_hours_review is not None:
            nonblocking_warnings.add(CONFIRMED_HOURS)
        if nonblocking_warnings:
            result.diagnostics["quality_policy"]["nonblocking_warning_codes"] = sorted(nonblocking_warnings)
        result.diagnostics["source_sha256"] = source_hash
        if spec.get("external_refresh"):
            result.diagnostics["refresh_evidence"] = refresh if refresh and refresh["sha256"].lower() == source_hash else None
        if not prepared.rows:
            result.add("ERROR", "EMPTY_OUTPUT", "No usable rows in prepared output")
        if reference and (orders or revenue):
            if read_reference_columns(reference, strip=False) != prepared.columns:
                msg = ("Expected the exact 41 YTD headers, including their spelling, spaces and order"
                       if orders else
                       "Expected the exact 36 A–AJ ZPE Revenue headers, including their spelling, spaces and order")
                result.add("ERROR", "DESTINATION_COLUMN_ORDER", msg)
        elif reference and prepared.columns:
            expected = read_reference_columns(reference)
            _validate_reference(
                prepared,
                expected,
                result,
                allow_duplicates=bool(spec.get("columns", {}).get("allow_duplicate_headers", False)),
            )
            result.columns_out = prepared.columns
        if spec.get("processor") == "reno":
            validate_reno_output(prepared, ctx, result)
        if spec.get("processor") in {"reno", "jz"} and not result.errors:
            result.diagnostics["template_hours"] = [
                {"date": str(row["Date"]), "plant": row["Plant"],
                 "profit_center": row["Profitcenter"], "paid": row["Paid Hours"],
                 "ot": row["OT Hours"]} for row in prepared.rows
            ]
        # A report containing nonfinite totals is not usable evidence. Check before publication.
        try:
            json.dumps(result.as_dict(), default=str, allow_nan=False)
        except ValueError:
            result.diagnostics = {"quality_policy": {"warnings_block": strict},
                                  "source_sha256": source_hash}
            result.add("ERROR", "INVALID_DIAGNOSTICS", "Nonfinite diagnostic totals were discarded")
        blocked = bool(result.errors or (strict and any(
            issue.severity == "WARNING" and issue.code not in nonblocking_warnings
            for issue in result.issues)))
        if not blocked and not validate_only:
            tmp = temporary_path(target)
            extra_sheets = [build_validation_sheet(ctx, result)] if spec.get(
                "output", {}).get("validation_sheet", False) else []
            write_prepared(prepared, tmp, fmt, additional_sheets=extra_sheets)
            if orders:
                verify_saved_orders(tmp, prepared)
            elif revenue:
                verify_saved_revenue(tmp, prepared)
        for path, digest in hashes.items():
            if file_hash(path) != digest:
                raise ValueError(f"Input/evidence changed during preparation: {path}")
        if not blocked and not validate_only:
            publish(tmp, target, overwrite)
            result.output_path = str(target)
        if not blocked and staged_sheets is not None:
            staged_sheets.append(prepared)
        result.status = "FAILED" if blocked else ("VALIDATED" if validate_only else "PREPARED")
    except (OSError, ValueError, KeyError, TypeError) as exc:
        result.add("ERROR", "MISSING_WEEK_DATES" if isinstance(exc, MissingWeekDates) else "PREPARATION_FAILURE", str(exc))
        result.status = "FAILED"
    finally:
        if tmp:
            tmp.unlink(missing_ok=True)
        if result.status == "FAILED" and target.exists() and not unsafe_output:
            result.add("WARNING", "PREVIOUS_OUTPUT_REMAINS",
                       f"Old output at {target} was NOT replaced; do not treat it as this run's result")
        if staged_sheets is None:
            write_json(report_file, result.as_dict())
    return result


def _validate_reference(
    prepared: Prepared,
    expected: list[str],
    report: RunReport,
    allow_duplicates: bool = False,
) -> None:
    from collections import Counter

    if not allow_duplicates and len(expected) != len(set(expected)):
        report.add("ERROR", "INVALID_REFERENCE", "Destination reference contains duplicate columns")
        return
    expected_counts = Counter(expected)
    actual_counts = Counter(prepared.columns)
    missing = [x for x in expected_counts if expected_counts[x] > actual_counts[x]]
    unexpected = [x for x in actual_counts if actual_counts[x] > expected_counts[x]]
    if missing:
        report.add("ERROR", "DESTINATION_COLUMNS_MISSING", f"Template requires {missing}")
    if unexpected:
        report.add("ERROR", "DESTINATION_COLUMNS_EXTRA", f"Not expected by template: {unexpected}")
    if not missing and not unexpected and prepared.columns != expected:
        if len(prepared.columns) != len(set(prepared.columns)):
            report.add("ERROR", "DESTINATION_COLUMN_ORDER",
                       "Cannot safely reorder duplicate columns; template order must match")
            return
        report.add("INFO", "DESTINATION_COLUMN_ORDER", "Reordered output to reference template")
        prepared.columns = expected


def format_report(r: RunReport, *, concise: bool = False) -> str:
    lines = [f"[{r.status}] {r.profile} | source: {r.input_path}",
             (f"Sheet: {r.source_sheet or '?'} | rows: {r.rows_in} -> {r.rows_out} | "
              f"errors: {r.errors} | warnings: {r.warnings}")]
    if r.output_path:
        lines.append(f"Output: {r.output_path}")
    issues = r.issues
    limit = 30
    if concise:
        issues = [i for level in ("ERROR", "WARNING") for i in r.issues if i.severity == level]
        issues += [i for i in r.issues if i.code in {
            "APPROVED_CORRECTION", "WARNINGS_ALLOWED", "EXTERNAL_REFRESH_ATTESTED"}]
        limit = 8
    displayed = issues[:limit] + [i for i in issues[limit:]
                                  if i.code in {HOLIDAY_HOURS, CONFIRMED_HOURS, MISSING_DATES}]
    for issue in displayed:
        location = f" (row {issue.row}, {issue.column})" if issue.row else (
            f" ({issue.column})" if issue.column else "")
        lines.append(f"  {issue.severity}: {issue.code}{location}: {issue.message}")
    if len(issues) > len(displayed):
        lines.append(f"  ... {len(issues) - len(displayed)} further issues in JSON report")
    if concise:
        count = sum(i.severity == "INFO" for i in r.issues)
        if count:
            lines.append(f"  Audit: {count} informational event(s) recorded in JSON report")
    lines.extend(comparison_lines(r))
    return "\n".join(lines)
