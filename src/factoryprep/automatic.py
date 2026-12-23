"""Resolve unattended preparation from explicit policy and source evidence."""
from __future__ import annotations

import re
from collections import defaultdict
from datetime import date, datetime, timedelta
from pathlib import Path

from .config import automation_asset, load_overrides
from .detect import Candidate, inspect_source
from .interactive import ResolvedInput, saturday
from .io import read_book
from .models import RawSheet, RunReport
from .pipelines.reno import calendar_week, reno_header_dates
from .pipelines.tabular import _find_header, _header_mapping, _row_is_summary
from .safety import file_hash
from .table import table_end
from .transform import is_blank, norm, numeric_parser, parse_date


def _source_dates(sheet: RawSheet, spec: dict, column: str, mode: str | None = None) -> list[date]:
    index, _ = _find_header(sheet, spec)
    if index < 0:
        raise ValueError(f"{sheet.name}: cannot locate source date header")
    headers = [str(c.value or "").strip() for c in sheet.rows[index]]
    report = RunReport(spec["id"], "date inference")
    mapping = _header_mapping(headers, spec, report)
    if report.errors:
        raise ValueError(f"{sheet.name}: {next(i.message for i in report.issues if i.severity == 'ERROR')}")
    positions = [i for i, name in mapping.items() if name == column]
    if len(positions) != 1:
        raise ValueError(f"{sheet.name}: automation.period requires source date column {column!r}")
    col = positions[0]
    rule = next((r for r in spec.get("dates", []) if r["column"] == column), {})
    if mode is not None and rule.get("input") is not None and mode != rule["input"]:
        raise ValueError(f"{spec['id']}: automation date input conflicts with dates[{column}].input")
    table = spec.get("table", {})
    last_row, _ = table_end(sheet, index, mapping, spec)
    activity = spec.get("automation", {}).get("period", {}).get("active_hours", [])
    by_name = {name: col for col, name in mapping.items()}
    if any(name not in by_name for name in activity):
        raise ValueError("Period activity rule references a missing hour column")
    parse_numeric = numeric_parser(spec.get("columns", {}))
    dates = []
    active_dates = []
    for number, row in enumerate(sheet.rows[index + 1:], index + 2):
        if not table.get("first_data_row", index + 2) <= number <= last_row:
            continue
        if _row_is_summary(row, spec, mapping):
            continue
        if spec.get("skip_summary_rows") and all(
            i < len(row) and norm(row[i].value) == norm(headers[i]) for i in mapping
        ):
            continue
        value = row[col].value if col < len(row) else None
        if is_blank(value):
            continue  # The processing gate still validates retained rows and blanks.
        if rule.get("split_delimiter") and isinstance(value, str):
            value = value.split(rule["split_delimiter"])[0].strip()
        try:
            parsed = parse_date(value, mode or rule.get("input", "auto"))
        except (ValueError, TypeError) as exc:
            raise ValueError(f"{sheet.name}: invalid {column} at source row {number}: {exc}") from exc
        dates.append(parsed)
        active = False
        for name in activity:
            position = by_name[name]
            hours = row[position].value if position < len(row) else None
            if is_blank(hours):
                continue
            try:
                if parse_numeric(hours) != 0:
                    active = True
            except (ValueError, TypeError, OverflowError) as exc:
                raise ValueError(f"{sheet.name}: invalid {name} at source row {number}: {exc}") from exc
        if active:
            active_dates.append(parsed)
    if not dates:
        raise ValueError(f"{sheet.name}: no usable dates in {column!r}; cannot infer period")
    return active_dates if active_dates else dates


def _week(day: date) -> date:
    return day + timedelta(days=(5 - day.weekday()) % 7)


def _rolling_span(sheet: RawSheet, spec: dict, week: date | None) -> tuple[date, date] | None:
    if week is not None or spec.get("date_continuity", {}).get("scope") != "source_span":
        return None
    try:
        dates = _source_dates(sheet, spec, spec["date_continuity_column"])
    except ValueError:
        # Missing or invalid dates still reach the engine and its quality report.
        return None
    return min(dates), max(dates)


def _reno_end(sheet: RawSheet, spec: dict) -> date:
    matches = [dates for row in sheet.rows[:15] if (dates := reno_header_dates(row, spec))]
    if len(matches) != 1:
        raise ValueError(f"{sheet.name}: expected one unambiguous Reno date header, found {len(matches)}")
    return max(matches[0].values())


def infer_week(source: Path, sheet: RawSheet, spec: dict) -> tuple[date | None, str]:
    period = spec.get("automation", {}).get("period", {})
    strategy = period.get("strategy")
    if not strategy:
        raise ValueError(f"{spec['id']}: configure automation.period before unattended processing")
    if strategy == "none":
        return None, "config_none"
    if strategy == "fixed":
        return saturday(period["value"]), "config_fixed"
    if strategy == "reno_header":
        return _week(_reno_end(sheet, spec)), "source_date_header"
    if strategy == "jz_raw_cell":
        from openpyxl.utils.cell import coordinate_to_tuple

        raw = spec.get("raw_source", {})
        if spec.get("source_mode") != "raw_cells" or sheet.name != raw.get("sheet"):
            raise ValueError("jz_raw_cell period requires a complete reviewed raw_source mapping")
        row, col = coordinate_to_tuple(raw["week_ending_cell"])
        if row > len(sheet.rows) or col > len(sheet.rows[row - 1]):
            raise ValueError(f"Raw JZ week-ending cell {raw['week_ending_cell']} is missing")
        cell = sheet.rows[row - 1][col - 1]
        if cell.excel_type == "e":
            raise ValueError(f"Raw JZ week-ending cell {raw['week_ending_cell']} has an Excel error")
        return saturday(parse_date(cell.value, raw["date_input"]).isoformat()), "source_mapped_week_cell"
    if strategy == "jz_filename_week":
        match = re.fullmatch(period["pattern"], source.stem, re.IGNORECASE)
        calendar = spec.get("weekly_source", {})
        if not match or int(match["year"]) != calendar.get("year"):
            raise ValueError(f"{source.name}: filename year/week must match the configured JZ calendar")
        week = int(match["week"])
        if not 1 <= week <= 53:
            raise ValueError("JZ filename week must be in 1..53")
        day = date.fromisoformat(calendar["anchor_sunday"]) + timedelta(
            weeks=week - calendar["anchor_week"], days=6)
        if sheet.name != calendar["sheet"]:
            raise ValueError("JZ filename-week policy requires the configured weekly matrix sheet")
        header = sheet.rows[calendar["week_row"] - 1]
        if sum(type(c.value) in (int, float) and c.value == week for c in header) != 1:
            raise ValueError(f"JZ filename week {week} has no unique source column")
        return saturday(day.isoformat()), "filename_week_config_calendar"
    if strategy == "filename_date":
        match = re.fullmatch(period["pattern"], source.stem, re.IGNORECASE)
        values = _source_dates(sheet, spec, period["verify_column"], period.get("input")) if period.get("verify_column") else []
        if match:
            try:
                selected = saturday(datetime.strptime(match["date"], period["format"]).date().isoformat())
            except ValueError as exc:
                raise ValueError(f"{source.name}: invalid filename reporting date: {exc}") from exc
            # Historical rows may be retained; the named current period must be present
            # and the source must not contain a newer asserted week-ending value.
            if values and (selected not in values or max(values) != selected):
                raise ValueError(f"{source.name}: filename period {selected} conflicts with source {period['verify_column']}")
            return selected, "filename_date_verified_source" if values else "filename_date"
        if values and len(set(values)) == 1:
            return saturday(values[0].isoformat()), "source_week_ending"
        raise ValueError(f"{source.name}: filename does not declare one period and source dates are ambiguous; "
                         "configure automation.period or supply --week-ending")
    values = _source_dates(sheet, spec, period["column"], period.get("input"))
    if strategy == "source_week_ending":
        if len(set(values)) != 1:
            raise ValueError(f"{sheet.name}: multiple source week-ending dates; configure a fixed period")
        return saturday(values[0].isoformat()), "source_week_ending"
    weeks = {_week(value) for value in values}
    if strategy == "source_unique_week" and len(weeks) != 1:
        raise ValueError(f"{sheet.name}: source dates span {len(weeks)} reporting weeks "
                         f"({min(weeks)} to {max(weeks)}); configure automation.period explicitly "
                         "or supply --week-ending. No week was guessed.")
    origin = "config_latest_source_week" if strategy == "latest_source_week" else "source_unique_week"
    return max(weeks), "active_hours_" + origin if period.get("active_hours") else origin


def resolve_automatic(source: Path, profile: str = "auto", config_dir: Path | None = None,
                      sheet: str | None = None, week_ending: date | None = None,
                      overrides: Path | None = None) -> list[ResolvedInput]:
    """Return every explicitly configured companion job; never read stdin."""
    detection = inspect_source(source, config_dir, sheet, profile)
    candidates = detection.candidates
    origin = "cli" if profile != "auto" else "layout"
    if profile == "auto" and detection.filename_rules:
        candidates = [c for c in candidates if c.profile in detection.filename_rules]
        missing = set(detection.filename_rules) - {c.profile for c in candidates}
        if missing:
            raise ValueError(f"Filename matches {sorted(missing)}, but its configured source layout/sheet is missing. "
                             "Check the file and profile; no fallback workflow was selected.")
        origin = "filename_and_layout"
    if not candidates:
        raise ValueError("No compatible source worksheet found; check the filename, headers and configured source_sheet")
    groups = defaultdict(list)
    for candidate in candidates:
        groups[candidate.profile].append(candidate)
    if len(groups) > 1:
        companion = {c.spec.get("automation", {}).get("group") for c in candidates}
        if len(companion) != 1 or None in companion:
            raise ValueError(f"Ambiguous matching workflows {sorted(groups)}; configure distinct filename/sheet rules. "
                             "No questions or fallback selections are made.")
    book = read_book(source)
    jobs = []
    for name, matches in sorted(groups.items()):
        spec = matches[0].spec
        auto = spec.get("automation", {})
        sheet_origin = "cli" if sheet is not None else "config" if spec.get("source_sheet") else "layout"
        if sheet is None and not spec.get("source_sheet") and auto.get("sheet_pattern"):
            matches = [c for c in matches if re.fullmatch(auto["sheet_pattern"], c.sheet)]
            sheet_origin = "config_sheet_pattern"
            if not matches:
                raise ValueError(f"{name}: configured automation.sheet_pattern {auto['sheet_pattern']!r} "
                                 f"matched no compatible worksheet; available: {[s.name for s in book.sheets]}")
        calendar = auto.get("sheet_selection") == "calendar_week"
        selected_sheets = []
        if calendar:
            names = {candidate.sheet for candidate in matches}
            eligible = [raw for raw in book.sheets if raw.name in names]
            week, selected, _ = calendar_week(eligible, spec, week_ending)
            selected_sheets = list(dict.fromkeys(value[0].name for value in selected.values()))
            resolved_sheet = sheet or spec.get("source_sheet")
            week_origin = "cli" if week_ending is not None else "source_latest_complete_calendar_week"
            if week_ending is None and len(selected) < 7:
                week_origin = "source_latest_week_with_weekend_defaults"
            sheet_origin = "cli" if sheet else "config_calendar_week"
        elif len(matches) > 1 and auto.get("sheet_selection") == "latest_date_header":
            ends = {c.sheet: _reno_end(next(s for s in book.sheets if s.name == c.sheet), spec) for c in matches}
            newest = max(ends.values())
            matches = [c for c in matches if ends[c.sheet] == newest]
            sheet_origin = "config_latest_date_header"
        if not calendar and len(matches) != 1:
            raise ValueError(f"{name}: multiple compatible worksheets {[c.sheet for c in matches]}; "
                             "set source_sheet or automation.sheet_pattern in config")
        chosen: Candidate = matches[0]
        raw = next(s for s in book.sheets if s.name == chosen.sheet)
        if calendar:
            pass
        elif week_ending is not None:
            week, week_origin = saturday(week_ending.isoformat()), "cli"
        else:
            week, week_origin = infer_week(source, raw, spec)
        if not calendar:
            resolved_sheet = chosen.sheet
        asset = overrides
        asset_origin = "cli" if asset else "not_required"
        if asset is None and auto.get("overrides"):
            asset = automation_asset(auto["overrides"], config_dir)
            asset_origin = "config_asset"
        if asset is None and auto.get("evidence"):
            asset = source.parent / auto["evidence"].replace("{stem}", source.stem)
            asset_origin = "source_sidecar"
        digest = None
        if asset is not None:
            asset = asset.resolve()
            if not asset.is_file():
                raise ValueError(f"{name}: required corrections/evidence YAML not found: {asset}. "
                                 "Update automation.overrides/evidence in config; no path question is asked.")
            digest = file_hash(asset)
            content = load_overrides(asset)
            if any(fix["profile"] != name for fix in content.get("corrections", [])):
                raise ValueError(f"{asset}: every correction must target {name}")
            if spec.get("external_refresh"):
                evidence = content.get("source_evidence")
                if not evidence or evidence["sha256"].lower() != detection.source_sha256:
                    raise ValueError(f"{asset}: refresh evidence SHA-256 does not match the saved source; refresh/save externally")
            if file_hash(asset) != digest:
                raise ValueError(f"Corrections/evidence changed during resolution: {asset}")
        elif spec.get("external_refresh"):
            raise ValueError(f"{name}: configure automation.evidence or supply --overrides; refresh evidence is mandatory")
        provenance = {
            "profile": name, "sheet": resolved_sheet, "week_ending": str(week) if week else None,
            "overrides": str(asset) if asset else None,
            "origins": {"profile": origin, "sheet": sheet_origin, "week_ending": week_origin,
                        "overrides": asset_origin},
            "filename_rules": detection.filename_rules, "source_sha256": detection.source_sha256,
            "profile_sha256": chosen.profile_sha256,
            "period_policy": auto.get("period", {}),
        }
        if calendar:
            provenance["sheets"] = selected_sheets
        if digest:
            provenance["overrides_sha256"] = digest
        jobs.append(ResolvedInput(name, resolved_sheet, week, asset, spec, provenance,
                                  source_span=_rolling_span(raw, spec, week)))
    if file_hash(source) != detection.source_sha256:
        raise ValueError("Source changed during automatic resolution; retry with a stable export")
    return jobs
