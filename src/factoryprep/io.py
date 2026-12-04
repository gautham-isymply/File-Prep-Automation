"""Read Excel and CSV safely; write new files without mutating originals."""
from __future__ import annotations

import csv
from copy import copy
from datetime import date, datetime
from pathlib import Path
from typing import Any
from zipfile import BadZipFile

from openpyxl import Workbook, load_workbook

from .models import CellValue, Prepared, RawSheet, SourceBook


class SourceError(ValueError):
    pass


def read_book(path: Path, *, data_only: bool = True,
              sheet: str | None = None) -> SourceBook:
    if not path.is_file():
        raise SourceError(f"Input does not exist: {path}")
    extension = path.suffix.lower()
    if extension in {".xlsx", ".xlsm"}:
        # Cached values by default; FAGL exposes formulas for rejection. Never execute Excel.
        try:
            workbook = load_workbook(path, data_only=data_only, read_only=True, keep_links=False)
        except BadZipFile as exc:
            raise SourceError(f"Invalid or damaged Excel workbook: {path}") from exc
        sheets: list[RawSheet] = []
        try:
            for sh in workbook.worksheets:
                if sheet is not None and sh.title != sheet:
                    continue
                rows = [[CellValue(c.value, c.number_format, c.data_type,
                                   copy(c.fill) if c.fill and c.fill.patternType else None,
                                   _fill_rgb(c, workbook))
                         for c in row]
                        for row in sh.iter_rows()]
                sheets.append(RawSheet(sh.title, rows))
        finally:
            workbook.close()
        return SourceBook(path, sheets)
    if extension in {".csv", ".tsv"}:
        with path.open("r", encoding="utf-8-sig", newline="") as f:
            sample = f.read(4096)
            f.seek(0)
            try:
                dialect = csv.Sniffer().sniff(sample, delimiters=",;\t|")
                delimiter = dialect.delimiter
            except csv.Error:
                # Quoted delimiters can confuse Sniffer's multi-row frequency
                # heuristic. Retry the header before assuming comma/tab.
                header = next((line for line in sample.splitlines() if line.strip()), "")
                try:
                    delimiter = csv.Sniffer().sniff(header, delimiters=",;\t|").delimiter
                except csv.Error:
                    delimiter = "\t" if extension == ".tsv" else ","
            rows = [[CellValue(v, "General", "s") for v in row]
                    for row in csv.reader(f, delimiter=delimiter)]
        return SourceBook(path, [RawSheet("CSV", rows)])
    raise SourceError(f"Unsupported input {extension}. Export .xls to .xlsx first.")


def _fill_rgb(cell, workbook) -> str | None:
    """Resolve solid RGB/indexed fills, honoring custom workbook palettes."""
    fill = cell.fill
    if not fill or fill.patternType != "solid":
        return None
    color = fill.fgColor
    if color.tint:
        return None
    if color.type == "rgb":
        return color.rgb[-6:].upper()
    if color.type == "indexed" and 0 <= color.indexed < len(workbook._colors):
        return workbook._colors[color.indexed][-6:].upper()
    return None


def write_prepared_sheets(sheets: list[Prepared], path: Path) -> None:
    """Write an explicitly ordered workbook; callers own the publication gate."""
    if not sheets or len({s.sheet_name for s in sheets}) != len(sheets):
        raise SourceError("Prepared sheets must be nonempty and uniquely named")
    path.parent.mkdir(parents=True, exist_ok=True)
    wb = Workbook()
    wb.remove(wb.active)
    try:
        for prepared in sheets:
            sh = wb.create_sheet(prepared.sheet_name)
            sh.append(prepared.columns)
            sh.freeze_panes = "A2"
            for row_number, record in enumerate(prepared.rows, 2):
                sh.append([_excel_value(record.get(c)) for c in prepared.columns])
                for column_number, name in enumerate(prepared.columns, 1):
                    cell = sh.cell(row_number, column_number)
                    # Identifiers beginning with '=' must remain literal strings.
                    if isinstance(record.get(name), str):
                        cell.data_type = "s"
                    fmt = prepared.number_formats.get(name)
                    if fmt:
                        cell.number_format = fmt
            if prepared.auto_filter:
                sh.auto_filter.ref = sh.dimensions
            from openpyxl.utils import get_column_letter

            for index, name in enumerate(prepared.columns, 1):
                sh.column_dimensions[get_column_letter(index)].width = max(16, len(name) + 2)
        wb.save(path)
    finally:
        wb.close()


def read_reference_columns(path: Path, sheet: str | None = None) -> list[str]:
    book = read_book(path)
    matches = [s for s in book.sheets if s.name == sheet] if sheet else book.sheets
    if len(matches) != 1:
        raise SourceError("Reference has multiple sheets; choose a specific sheet or provide a single-sheet template")
    sh = matches[0]
    for row in sh.rows:
        vals = [str(c.value).strip() if c.value is not None else "" for c in row]
        if any(vals):
            return [v for v in vals if v]
    raise SourceError("Reference template contains no header")


def write_prepared(prepared: Prepared, path: Path, output_format: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    if output_format == "csv":
        with path.open("w", encoding="utf-8-sig", newline="") as f:
            writer = csv.writer(f)
            writer.writerow(prepared.columns)
            for row in prepared.rows:
                writer.writerow([_csv_value(row.get(c), prepared.date_formats.get(c))
                                 for c in prepared.columns])
    else:
        wb = Workbook()
        sh = wb.active
        sh.title = prepared.sheet_name[:31]
        sh.append(prepared.columns)
        sh.freeze_panes = "A2"
        for record in prepared.rows:
            sh.append([_excel_value(record.get(c)) for c in prepared.columns])
        if prepared.auto_filter:
            sh.auto_filter.ref = sh.dimensions
        for index, name in enumerate(prepared.columns, 1):
            fmt = prepared.date_formats.get(name, prepared.number_formats.get(name))
            if fmt:
                for row in sh.iter_rows(min_row=2, min_col=index, max_col=index):
                    row[0].number_format = fmt
            for row_index, fills in enumerate(prepared.cell_fills, 2):
                if name in fills:
                    sh.cell(row_index, index).fill = copy(fills[name])
        wb.save(path)


def _excel_value(value: Any) -> Any:
    if isinstance(value, date) and not isinstance(value, datetime):
        return datetime(value.year, value.month, value.day)
    return value


def _csv_value(value: Any, excel_format: str | None) -> Any:
    if value is None:
        return ""
    if isinstance(value, (datetime, date)):
        if excel_format == "yyyymmdd":
            return value.strftime("%Y%m%d")
        if excel_format in {"m/d/yyyy", "mm/dd/yyyy", "mm/dd/yy"}:
            return value.strftime("%m/%d/%Y")
        return value.strftime("%Y-%m-%d")
    return value
