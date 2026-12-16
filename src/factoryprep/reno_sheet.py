"""Read and prepare one operator-selected Reno timecard worksheet."""
from __future__ import annotations

import re
from dataclasses import dataclass
from datetime import date
from pathlib import Path

from openpyxl.utils.cell import get_column_letter

from .io import XLSX_LAST_COLUMN, XLSX_LAST_ROW, open_xlsx, sparse_xlsx_rows
from .models import CellValue, Context, Prepared, RawSheet, RunReport
from .pipelines.reno import ReviewRenoHours, _dates_in_row, prepare_reno, reno_week_dates
from .transform import is_blank, norm

MISSING_PICKED_DATES = "MISSING_WEEK_DATES"
WEEKDAY_LABELS = ("monday", "tuesday", "wednesday", "thursday", "friday", "saturday", "sunday")
WEEKDAY_ALIASES = tuple({day, day[:3]} for day in WEEKDAY_LABELS)
WEEKDAY_NAMES = set.union(*WEEKDAY_ALIASES)
BLANK = CellValue(None)


@dataclass(frozen=True)
class RenoSheetOption:
    name: str
    week: date
    dates: tuple[date, ...] = ()
    problem: str = ""

    @property
    def missing(self) -> list[str]:
        return [str(day) for day in reno_week_dates(self.week) if day not in self.dates]


def _sheet_week(name: str, pattern: str) -> date | None:
    match = re.fullmatch(pattern, name.strip())
    if match is None:
        return None
    try:
        return date.fromisocalendar(int(match["year"]), int(match["week"]), 6)
    except (ValueError, TypeError) as exc:
        raise ValueError(f"{name!r} has an invalid Reno week label") from exc


def _header(rows: dict[int, dict[int, CellValue]], week: date) -> tuple[int, dict[int, date]]:
    candidates = [index for index, cells in rows.items()
                  if index <= 15 and norm(cells.get(0, BLANK).value) == "date"]
    if len(candidates) != 1:
        raise ValueError("Expected one Reno Date header in the first 15 rows")
    index = candidates[0]
    labels = rows.get(index + 1, {})
    if norm(labels.get(0, BLANK).value) != "name":
        raise ValueError("Expected the Name and weekday labels immediately after the Date header")

    columns = sorted(column for column in rows[index] if column != 0)
    cells = [rows[index][column] for column in columns]
    possible = [_dates_in_row(cells, locale) for locale in ("DMY", "MDY", "YMD")]
    dated = {offset for mapping in possible for offset in mapping}
    options = []
    expected = reno_week_dates(week)
    for mapping in possible:
        dates = list(mapping.values())
        if not dates or set(mapping) != dated or dates != sorted(set(dates)):
            continue
        if any(day not in expected for day in dates):
            continue
        mapped = {columns[offset]: day for offset, day in mapping.items()}
        if any(norm(labels.get(col, BLANK).value) not in WEEKDAY_ALIASES[day.weekday()]
               for col, day in mapped.items()):
            continue
        if mapped not in options:
            options.append(mapped)
    if len(options) != 1:
        raise ValueError("Date columns must map uniquely to their weekday labels and the named week")
    # A missing date is an absent header. A populated but unreadable header is ambiguous.
    missing_headers = [get_column_letter(col + 1) for col, label in labels.items()
                       if norm(label.value) in WEEKDAY_NAMES
                       and col not in options[0] and not is_blank(rows[index].get(col, BLANK).value)]
    if missing_headers:
        raise ValueError(f"Could not read Reno date header columns: {', '.join(missing_headers)}")
    return index, options[0]


def recent_reno_sheets(source: Path, pattern: str) -> list[RenoSheetOption]:
    with open_xlsx(source) as book:
        ranked = [(week, name) for name in book.sheetnames
                  if (week := _sheet_week(name, pattern)) is not None]
        options = []
        for week, name in sorted(ranked, reverse=True)[:3]:
            try:
                header_rows = dict(sparse_xlsx_rows(book[name], max_row=16))
                _, dates = _header(header_rows, week)
            except ValueError as exc:
                options.append(RenoSheetOption(name, week, problem=str(exc)))
            else:
                options.append(RenoSheetOption(name, week, tuple(dates.values())))
        return options


def prepare_picked_reno(source: Path, ctx: Context, report: RunReport,
                        review_hours: ReviewRenoHours | None = None) -> Prepared:
    timecard = ctx.profile["timecard"]
    pattern = timecard["picker_week_pattern"]
    name, week = ctx.sheet_override, ctx.week_ending
    if not name or week is None or _sheet_week(name, pattern) != week:
        raise ValueError("The selected Reno sheet does not match the requested week")
    with open_xlsx(source) as book:
        if name not in book.sheetnames:
            raise ValueError(f"Selected Reno sheet {name!r} is missing")
        raw = dict(sparse_xlsx_rows(book[name]))

    header, dates = _header({index: row for index, row in raw.items() if index <= 16}, week)
    labels = raw[header + 1]
    undated = [get_column_letter(col + 1) for col, label in labels.items()
               if col not in dates and norm(label.value) in WEEKDAY_NAMES]
    total_columns = {col for row in (raw[header], labels) for col, cell in row.items()
                     if norm(cell.value) in {"total", "totalhrs", "totalhours"}}
    columns = sorted({0, *dates, *total_columns})
    table_columns = set(columns)
    daily_columns = {0, *dates}
    mapped = {i: dates[col] for i, col in enumerate(columns) if col in dates}
    rows = [[raw[index].get(col, BLANK) for col in columns] for index in (header, header + 1)]
    row_numbers = [header + 1]
    audit, edge_cells = [], []
    for index, cells in raw.items():
        for col in cells:
            if (col == XLSX_LAST_COLUMN - 1 and col not in table_columns) or (
                index == XLSX_LAST_ROW and col not in daily_columns and is_blank(cells.get(0, BLANK).value)
            ):
                edge_cells.append(f"{get_column_letter(col + 1)}{index}")
        if index <= header + 1:
            continue
        if is_blank(cells.get(0, BLANK).value):
            daily = [cells[col].value for col in dates if col in cells and not is_blank(cells[col].value)]
            if len(daily) == 1 and norm(daily[0]) == "total":
                audit.append({"row": index, "reason": "unlabeled_total_footer"})
                continue
            if not daily:
                continue
        rows.append([cells.get(col, BLANK) for col in columns])
        row_numbers.append(index)

    week_days = reno_week_dates(week)
    days = set(dates.values())
    sunday = week_days[0]
    defaulted_sunday = sunday not in days and timecard.get("missing_sunday_zero", False)
    missing = [str(day) for day in week_days if day not in days]
    if missing:
        detail = [f"{name.strip()} is missing date columns for {', '.join(missing)}."]
        if defaulted_sunday:
            detail.append(f"Paid Hours for Sunday {sunday} was set to 0 by the Reno Sunday rule.")
        if not defaulted_sunday or len(missing) > 1:
            detail.append("Each remaining date needs source hours before a workbook can be published.")
        report.add("WARNING", MISSING_PICKED_DATES, " ".join(detail))
    result = prepare_reno(RawSheet(name, rows), 0, mapped, ctx, report, sorted(days),
                          output_days=week_days,
                          source_row_numbers=row_numbers, source_columns=columns,
                          review_hours=review_hours, reconcile_employee_totals=not undated)
    if defaulted_sunday:
        result.rows[0]["Paid Hours"] = 0.0
    report.source_sheet = name
    report.rows_in = result.diagnostics["employee_rows_examined"]
    result.diagnostics["row_audit"].extend(audit)
    result.diagnostics.update({
        "week_start": str(sunday),
        "missing_week_dates": missing,
        "defaulted_sunday_paid_hours_date": str(sunday) if defaulted_sunday else None,
        "source_days": [{"date": str(day), "sheet": name, "header_row": header,
                         "column": col + 1,
                         "observations": result.diagnostics["daily_observations"][str(day)]}
                        for col, day in dates.items()],
        "unmapped_edge_cells": edge_cells,
        "undated_weekday_columns": undated,
    })
    return result
