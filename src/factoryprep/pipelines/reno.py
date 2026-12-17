"""Reno weekly employee timecards -> seven daily rows for plant 3601."""
from __future__ import annotations

import math
import re
from collections.abc import Callable
from dataclasses import dataclass
from datetime import date, timedelta

from openpyxl.utils.cell import get_column_letter

from ..models import Context, Prepared, RawSheet, RunReport
from ..transform import is_blank, norm, parse_date, parse_number

HOLIDAY_HOURS = "RENO_HOLIDAY_HOURS"
CONFIRMED_HOURS = "RENO_HOURS_CONFIRMED"
MISSING_DATES = "MISSING_WEEK_DATES"
WEEKEND = {6: "Sunday", 5: "Saturday"}
HOURS_NOTE = re.compile(
    r"(?:(?P<before>[^\W\d_]+(?:[ \t]+[^\W\d_]+)*):?[ \t]+)?"
    r"(?P<number>[+-]?[0-9]+(?:[.,][0-9]+)?)(?:[ \t]+(?P<after>[^\W\d_][^\d]*))?"
)


@dataclass(frozen=True)
class RenoHoursSuggestion:
    sheet: str
    cell: str
    text: str
    hours: float


ReviewRenoHours = Callable[[RenoHoursSuggestion], bool]


class MissingWeekDates(ValueError):
    """The requested calendar has no actual source-column coverage."""


def reno_week_dates(saturday: date) -> list[date]:
    return [saturday - timedelta(days=offset) for offset in range(6, -1, -1)]


def _can_default(day: date, profile: dict) -> bool:
    name = WEEKEND.get(day.weekday())
    return bool(name and profile["timecard"].get(f"missing_{name.lower()}_zero"))


def _load_row(profile: dict, day: date, paid: float | None) -> dict:
    defaults = profile["defaults"]
    return {"Segment": defaults["segment"], "Plant": int(defaults["plant"]),
            "Plant name": defaults["plant_name"], "Profitcenter": defaults["profit_center"],
            "Companycode": int(defaults["company_code"]), "Date": day,
            "Paid Hours": paid, "OT Hours": 0.0}


def _finish_week(result: Prepared, profile: dict, report: RunReport, end: date) -> None:
    """Fill absent dates only after combining all eligible source columns."""
    days = reno_week_dates(end)
    present = {row["Date"] for row in result.rows}
    missing = [day for day in days if day not in present]
    result.diagnostics["week_start"] = str(days[0])
    result.diagnostics["missing_week_dates"] = [str(day) for day in missing]
    for name in WEEKEND.values():
        result.diagnostics[f"defaulted_{name.lower()}_paid_hours_date"] = None
    for day in missing:
        if _can_default(day, profile):
            name = WEEKEND[day.weekday()]
            result.rows.append(_load_row(profile, day, 0.0))
            result.diagnostics[f"defaulted_{name.lower()}_paid_hours_date"] = str(day)
            report.add("WARNING", MISSING_DATES,
                       f"Missing date column. Paid Hours for {name} {day} was set to 0. "
                       "OT Hours = 0.", column=str(day))
        else:
            result.rows.append(_load_row(profile, day, None))
            report.add("ERROR", MISSING_DATES, f"Missing required Reno date column for {day}.",
                       column=str(day))
    result.rows.sort(key=lambda row: row["Date"])


def validate_reno_output(prepared: Prepared, ctx: Context, report: RunReport) -> None:
    """Validate the assembled weekly load before the engine can publish it."""
    errors_before = report.errors
    saturday = ctx.week_ending or date.fromisoformat(prepared.diagnostics["week_end"])
    expected_dates = reno_week_dates(saturday)
    dates = [row.get("Date") for row in prepared.rows]
    if saturday.weekday() != 5 or any(type(day) is not date for day in dates) or dates != expected_dates:
        report.add("ERROR", "RENO_OUTPUT_WEEK",
                   f"Expected seven consecutive dates in order, {expected_dates[0]} through {saturday} "
                   f"(Sunday to Saturday). Received: {', '.join(map(str, dates)) or 'no dates'}.",
                   column="Date")
    if prepared.columns != ctx.profile["output"]["columns"]:
        report.add("ERROR", "RENO_OUTPUT_COLUMNS", "Reno requires the load template's exact column order.")
    defaults = ctx.profile["defaults"]
    identifiers = {"Segment": defaults["segment"], "Plant": int(defaults["plant"]),
                   "Plant name": defaults["plant_name"], "Profitcenter": defaults["profit_center"],
                   "Companycode": int(defaults["company_code"])}
    for day, row in zip(dates, prepared.rows, strict=True):
        for column, expected in identifiers.items():
            value = row.get(column)
            if type(value) is not type(expected) or value != expected:
                report.add("ERROR", "RENO_OUTPUT_VALUE",
                           f"{day}: expected {column} to be {expected!r}, got {value!r}.", column=column)
        paid = row.get("Paid Hours")
        if type(paid) not in (int, float) or not math.isfinite(paid) or paid < 0:
            report.add("ERROR", "RENO_OUTPUT_VALUE",
                       f"{day}: Paid Hours requires a finite nonnegative number. "
                       f"Found {paid if paid is not None else 'blank'}. Correct the timecard and rerun.",
                       column="Paid Hours")
        ot = row.get("OT Hours")
        if type(ot) not in (int, float) or ot != 0:
            report.add("ERROR", "RENO_OUTPUT_VALUE",
                       f"{day}: OT Hours requires numeric zero, got {ot!r}.", column="OT Hours")
    prepared.diagnostics["reno_output_gate"] = "PASS" if report.errors == errors_before else "FAILED"


def _dates_in_row(row: list, mode: str = "DMY") -> dict[int, date]:
    if mode == "contiguous_week":
        options = []
        repeated = False
        for locale in ("DMY", "MDY", "YMD"):
            values = _dates_in_row(row, locale)
            ordered = list(values.values())
            repeated |= len(ordered) >= 7 and len(set(ordered)) != len(ordered)
            if (len(ordered) == 7 and ordered == [ordered[0] + timedelta(days=n) for n in range(7)]
                    and values not in options):
                options.append(values)
        if len(options) > 1:
            raise ValueError("Ambiguous Reno contiguous date header; declare a reviewed locale")
        if not options and repeated:
            raise ValueError("Repeated Reno date columns; no source mapping was selected")
        return options[0] if options else {}
    dates: dict[int, date] = {}
    for index, cell in enumerate(row):
        try:
            val = parse_date(cell.value, mode)
        except (ValueError, TypeError, OverflowError):
            continue
        if date(2020, 1, 1) <= val <= date(2100, 12, 31):
            dates[index] = val
    return dates


def reno_header_dates(row: list, profile: dict) -> dict[int, date]:
    """Accept a shorter header only for a uniquely mapped week missing weekend dates."""
    mode = profile["timecard"].get("date_input", "DMY")
    dates = _dates_in_row(row, mode)
    if len(set(dates.values())) >= 7:
        return dates
    mappings = ([_dates_in_row(row, locale) for locale in ("DMY", "MDY", "YMD")]
                if mode == "contiguous_week" else [dates])
    columns = set().union(*mappings)
    if len(columns) not in (5, 6):
        return {}
    options = []
    for mapping in mappings:
        ordered = list(mapping.values())
        if set(mapping) != columns or ordered != sorted(set(ordered)):
            continue
        end = ordered[0] + timedelta(days=(5 - ordered[0].weekday()) % 7)
        days = reno_week_dates(end)
        if (ordered == [day for day in days if day in ordered]
                and all(day in ordered or _can_default(day, profile) for day in days)
                and mapping not in options):
            options.append(mapping)
    if len(options) > 1:
        raise ValueError("Ambiguous Reno date header with missing weekend dates")
    if not options:
        return {}
    # Ignore historical layouts with extra headers (e.g. OFF). They cannot
    # establish a week, but should not disqualify valid tabs in the same book.
    for index, cell in enumerate(row):
        if index and index not in columns and not is_blank(cell.value) and norm(cell.value) not in {
            "total", "totalhrs", "totalhours", "agency", "managernotes", "notes",
        }:
            return {}
    return options[0]


def _hours(value, decimal: str) -> float:
    if decimal != "unique":
        return parse_number(value, decimal)
    if isinstance(value, str) and "." in value and "," in value:
        raise ValueError("Reno hours must not mix decimal and grouping separators")
    values = set()
    for separator in (".", ","):
        try:
            values.add(parse_number(value, separator))
        except (ValueError, TypeError):
            pass
    if len(values) != 1:
        raise ValueError("Reno hours require one numeric interpretation; invalid or ambiguous decimal/grouping")
    return values.pop()


def _suggest_hours(value, decimal: str) -> float | None:
    match = HOURS_NOTE.fullmatch(value.strip()) if isinstance(value, str) else None
    if not match or not (match["before"] or match["after"]):
        return None
    try:
        hours = _hours(match["number"], decimal)
    except ValueError:
        return None
    return hours if 0 <= hours <= 24 else None


def calendar_week(sheets: list[RawSheet], profile: dict, week: date | None = None):
    """Select actual dated columns; never repair native dates or create observations."""
    sources = {}
    omitted = []
    for sheet in sheets:
        headers = [(i, dates) for i, row in enumerate(sheet.rows[:15])
                   if (dates := reno_header_dates(row, profile))]
        if not headers:
            omitted.append({"sheet": sheet.name, "reason": "no_unique_contiguous_date_header"})
            continue
        if len(headers) != 1:
            raise ValueError(f"{sheet.name}: multiple Reno date headers")
        index, dates = headers[0]
        for col, day in dates.items():
            sources.setdefault(day, []).append((sheet, index, col, dates))
    complete = [day for day in sources if day.weekday() == 5
                and all(day - timedelta(days=n) in sources for n in range(7))]
    if week is None:
        eligible = complete or [
            friday + timedelta(days=1) for friday in sources if friday.weekday() == 4
            and all(d in sources or _can_default(d, profile)
                    for d in reno_week_dates(friday + timedelta(days=1)))]
        if not eligible:
            raise MissingWeekDates("MISSING_WEEK_DATES: Reno has no week with all required dates")
        week = max(eligible)
    if week.weekday() != 5:
        raise ValueError("Reno week-ending must be Saturday")
    days = reno_week_dates(week)
    missing = [str(day) for day in days if day not in sources and not _can_default(day, profile)]
    if missing:
        raise MissingWeekDates(f"MISSING_WEEK_DATES: missing actual Reno source date columns: {missing}")
    duplicates = [str(day) for day in days if day in sources and len(sources[day]) != 1]
    if duplicates:
        raise ValueError(f"Ambiguous Reno source columns for dates {duplicates}; no duplicate observations were summed")
    selected = {day: sources[day][0] for day in days if day in sources}
    return week, selected, {"omitted_sheet_layouts": omitted,
                            "later_unselected_dates": [str(day) for day in sorted(sources) if day > week]}


def choose_reno_sheet(sheets: list[RawSheet], ctx: Context) -> tuple[RawSheet, int, dict[int, date]]:
    candidates = []
    for sheet in sheets:
        if ctx.sheet_override and ctx.sheet_override != sheet.name:
            continue
        for i, row in enumerate(sheet.rows[:15]):
            dates = reno_header_dates(row, ctx.profile)
            if dates:
                candidates.append((sheet, i, dates))
    if not candidates:
        raise ValueError("Could not locate a Reno daily date header in first 15 rows")
    if len(candidates) > 1:
        raise ValueError("Multiple Reno timecard sheets detected: use --sheet")
    return candidates[0]


def prepare_reno(sheet: RawSheet, header_index: int, date_columns: dict[int, date],
                 ctx: Context, report: RunReport, selected_days: list[date] | None = None,
                 *, source_row_numbers: list[int] | None = None,
                 source_columns: list[int] | None = None,
                 review_hours: ReviewRenoHours | None = None,
                 reconcile_employee_totals: bool = True) -> Prepared:
    week_ending = ctx.week_ending or max(date_columns.values())
    if ctx.week_ending is None and week_ending.weekday() == 4 and len(date_columns) < 7:
        week_ending += timedelta(days=1)
    if ctx.week_ending is None and len(set(date_columns.values())) > 7:
        report.add("ERROR", "WEEK_END_REQUIRED", "Multiple source weeks require --week-ending")
    if week_ending.weekday() != 5:
        report.add("ERROR", "INVALID_WEEK_END", f"Expected Saturday week-ending date, got {week_ending}")
    expected = selected_days if selected_days is not None else reno_week_dates(week_ending)
    col_by_date = {dt: col for col, dt in date_columns.items()}
    if len(col_by_date) != len(date_columns):
        report.add("ERROR", "DUPLICATE_WEEK_DATES", "Repeated dates in Reno timecard header")
    extra = [day for day in col_by_date if day not in expected]
    expected = [day for day in expected if day in col_by_date]
    if extra and selected_days is None:
        report.add("WARNING", "OTHER_WEEK_DATES", f"Other date columns ignored: {extra}")
    totals = {day: 0.0 for day in expected}
    observed = {day: 0 for day in expected}
    contract = ctx.profile.get("timecard", {})
    decimal = contract.get("decimal_separator", ",")
    zero_tokens = {str(t).strip().casefold() for t in contract.get("zero_tokens", [])}
    holiday_pattern = contract.get("holiday_pattern")
    holiday = re.compile(holiday_pattern) if holiday_pattern is not None else None
    audit = []
    populated = 0
    # A timecard may include an employee Total column after the seven dates.
    # Do not treat it as a daily source column; use it to check row arithmetic.
    total_columns = set()
    for i in (header_index, header_index + 1):
        if i >= len(sheet.rows):
            continue
        for k, cell in enumerate(sheet.rows[i]):
            if norm(cell.value) in {"total", "totalhrs", "totalhours"}:
                total_columns.add(k)
    if len(total_columns) > 1:
        report.add("ERROR", "AMBIGUOUS_TOTAL_COLUMN", "Multiple Reno employee Total columns require a reviewed layout")
    total_col = next(iter(total_columns)) if len(total_columns) == 1 else None
    rows_in = 0
    table = ctx.profile.get("table", {})
    first_data_row = table.get("first_data_row", header_index + 2)
    last_data_row = table.get("last_data_row")
    data_rows = sheet.rows[header_index + 1:]
    row_numbers = (source_row_numbers if source_row_numbers is not None
                   else range(header_index + 2, len(sheet.rows) + 1))
    for origin, cells in zip(row_numbers, data_rows, strict=True):
        if origin < first_data_row or (last_data_row is not None and origin > last_data_row):
            audit.append({"row": origin, "reason": "declared_table_boundary"})
            continue
        row_vals = [c.value for c in cells]
        if not any(not is_blank(x) for x in row_vals):
            continue
        first = str(row_vals[0] or "").strip().lower()
        if first in {"name", "total", "totals", "grand total", "agency", "subtotal"}:
            audit.append({"row": origin, "reason": "header_or_summary"})
            continue
        if norm(first) in {"week", "weekending", "weekstarting", "date", "dates"}:
            audit.append({"row": origin, "reason": "date_or_week_header"})
            continue
        rows_in += 1
        if is_blank(row_vals[0]):
            if any(not is_blank(cells[i].value) for i in date_columns if i < len(cells)):
                report.add("ERROR", "EMPLOYEE_IDENTITY_MISSING", "Hours row has no employee label", origin)
            continue
        has_hours = False
        row_daily = []
        for day in expected:
            index = col_by_date.get(day)
            if index is None:
                continue
            if index >= len(cells):
                report.add("ERROR", "MISSING_DAILY_CELL", "Truncated employee row lacks a declared date cell",
                           origin, str(day))
                continue
            value = cells[index].value
            column = source_columns[index] + 1 if source_columns is not None else index + 1
            if is_blank(value):
                if contract.get("blank_hours", "error") == "zero":
                    audit.append({"row": origin, "column": column, "reason": "approved_blank_zero"})
                    observed[day] += 1
                else:
                    report.add("ERROR", "UNRESOLVED_BLANK_HOURS", "Blank employee/day hours need an explicit policy", origin, str(day))
                continue
            try:
                if holiday and isinstance(value, str) and holiday.fullmatch(value.strip()):
                    hours = 0.0
                    address = f"{get_column_letter(column)}{origin}"
                    report.add("WARNING", HOLIDAY_HOURS, f"{address} {value!r} counted as 0 hours",
                               origin, str(day))
                elif str(value).strip().casefold() in zero_tokens:
                    hours = 0.0
                    audit.append({"row": origin, "column": column, "reason": "approved_status_zero"})
                else:
                    if str(value).strip() in {"-", "—"}:
                        raise ValueError("Undeclared zero token")
                    hours = _hours(value, decimal)
            except ValueError as exc:
                address = f"{get_column_letter(column)}{origin}"
                suggested = _suggest_hours(value, decimal)
                if suggested is None:
                    report.add("ERROR", "INVALID_TIMECARD_HOURS",
                               f"{address} {value!r}: {exc}. Correct the hours in the source workbook.",
                               origin, str(day))
                    continue
                suggestion = RenoHoursSuggestion(sheet.name, address, value, suggested)
                if review_hours is None or not review_hours(suggestion):
                    action = ("Confirm the suggestion in the Reno picker or correct the source workbook."
                              if review_hours is None else
                              "Operator chose manual correction. Correct the source workbook and rerun.")
                    report.add("ERROR", "INVALID_TIMECARD_HOURS",
                               f"{address} {value!r}: suggested {suggested:g} hours. {action}",
                               origin, str(day))
                    continue
                hours = suggested
                report.add("WARNING", CONFIRMED_HOURS,
                           f"{address} {value!r}: operator confirmed {hours:g} hours for this run",
                           origin, str(day))
            if hours < 0:
                report.add("ERROR", "NEGATIVE_HOURS", f"Negative Reno hours {hours}", origin, str(day))
            if hours > 24:
                report.add("WARNING", "LONG_SHIFT", f"Hours >24 for one employee/day: {hours}",
                           origin, str(day))
            totals[day] += hours
            observed[day] += 1
            row_daily.append(hours)
            has_hours = True
        if has_hours:
            populated += 1
            if (reconcile_employee_totals and total_col is not None and total_col < len(cells)
                    and not is_blank(cells[total_col].value)):
                try:
                    row_total = _hours(cells[total_col].value, decimal)
                    # A source Total may cover a different date window; never compare unlike periods.
                    if set(date_columns.values()) == set(expected) and abs(row_total - sum(row_daily)) > 0.02:
                        report.add("WARNING", "EMPLOYEE_TOTAL_MISMATCH",
                                   f"Timecard total {row_total} vs daily hours {sum(row_daily)}",
                                   origin, "Total")
                except ValueError:
                    report.add("WARNING", "INVALID_EMPLOYEE_TOTAL",
                               "Could not parse employee Total for reconciliation", origin, "Total")
    if not populated:
        report.add("ERROR", "NO_TIMECARD_DATA", "No employee/day hours found")
    for day, count in observed.items():
        if not count:
            report.add("ERROR", "NO_DAILY_EVIDENCE", "No approved hours observations for date", column=str(day))
    output = ctx.profile.get("output", {})
    columns = output.get("columns", [
        "Segment", "Plant", "Plant name", "Profitcenter", "Companycode", "Date", "Paid Hours", "OT Hours"
    ])
    rows = [_load_row(ctx.profile, day, round(totals[day], 8)) for day in expected]
    result = Prepared(columns, rows, output.get("sheet", "Reno"),
                      {"Date": output.get("date_format", "yyyy-mm-dd")},
                      diagnostics={"weekly_paid_hours": round(sum(totals.values()), 6),
                                   "employee_rows_examined": rows_in,
                                   "employee_rows_with_hours": populated,
                                   "row_audit": audit,
                                   "daily_observations": {str(day): n for day, n in observed.items()},
                                   "week_end": str(week_ending)},
                      xlsx_layout=output.get("xlsx_layout"))
    if selected_days is None:
        _finish_week(result, ctx.profile, report, week_ending)
    return result


def prepare_reno_calendar(sheets: list[RawSheet], ctx: Context, report: RunReport) -> Prepared:
    eligible = [sheet for sheet in sheets if ctx.sheet_override is None or sheet.name == ctx.sheet_override]
    pattern = ctx.profile.get("automation", {}).get("sheet_pattern")
    if pattern and ctx.sheet_override is None:
        eligible = [sheet for sheet in eligible if re.fullmatch(pattern, sheet.name)]
    week, selected, audit = calendar_week(eligible, ctx.profile, ctx.week_ending)
    groups = {}
    for day, (sheet, index, col, dates) in selected.items():
        groups.setdefault(sheet.name, (sheet, index, dates, []))[3].append(day)
    rows, sources, row_audit = [], [], []
    examined = populated = 0
    result = None
    for sheet, index, dates, days in groups.values():
        local = RunReport(report.profile, report.input_path)
        local_ctx = Context(ctx.profile, week, sheet.name, ctx.overrides, ctx.strict, ctx.reference)
        result = prepare_reno(sheet, index, dates, local_ctx, local, selected_days=days)
        for issue in local.issues:
            issue.message = f"[{sheet.name}] {issue.message}"
        report.issues.extend(local.issues)
        report.rows_in += max(0, len(sheet.rows) - index - 1)
        rows.extend(result.rows)
        examined += result.diagnostics["employee_rows_examined"]
        populated += result.diagnostics["employee_rows_with_hours"]
        row_audit.extend({"sheet": sheet.name, **item} for item in result.diagnostics["row_audit"])
        for day in days:
            sources.append({"date": str(day), "sheet": sheet.name, "header_row": index + 1,
                            "column": selected[day][2] + 1,
                            "observations": result.diagnostics["daily_observations"][str(day)]})
    report.source_sheet = " + ".join(groups)
    result.rows = rows
    result.diagnostics = {"week_end": str(week),
                          "weekly_paid_hours": round(sum(row["Paid Hours"] for row in rows), 6),
                          "employee_rows_examined": examined, "employee_rows_with_hours": populated,
                          "source_days": sources, "row_audit": row_audit, **audit}
    _finish_week(result, ctx.profile, report, week)
    return result
