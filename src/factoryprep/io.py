"""Read Excel and CSV safely; write new files without mutating originals."""
from __future__ import annotations

import csv
import math
from contextlib import contextmanager
from copy import copy
from datetime import date, datetime
from decimal import Decimal, InvalidOperation
from io import StringIO
from pathlib import Path
from struct import error as StructError
from typing import Any
from xml.etree.ElementTree import ParseError, iterparse
from zipfile import BadZipFile

from openpyxl import Workbook, load_workbook
from openpyxl.worksheet._reader import WorkSheetParser

from .models import CellValue, Prepared, RawSheet, SourceBook

XLSX_LAST_ROW = 1_048_576
XLSX_LAST_COLUMN = 16_384


class SourceError(ValueError):
    pass


@contextmanager
def open_xlsx(path: Path, *, data_only: bool = True):
    try:
        workbook = load_workbook(path, data_only=data_only, read_only=True, keep_links=False)
    except BadZipFile as exc:
        raise SourceError(f"Invalid or damaged Excel workbook: {path}") from exc
    try:
        yield workbook
    finally:
        workbook.close()


def sparse_xlsx_rows(sheet, *, max_row: int | None = None):
    """Reuse openpyxl's read-only decoder without synthesizing missing rows or cells."""
    workbook = sheet.parent
    with sheet._get_source() as stream:
        parser = WorkSheetParser(stream, sheet._shared_strings, data_only=workbook.data_only,
                                 epoch=workbook.epoch, date_formats=workbook._date_formats,
                                 timedelta_formats=workbook._timedelta_formats)
        previous = 0
        for index, cells in parser.parse():
            if max_row is not None and index > max_row:
                break
            row = {c["column"] - 1: CellValue(c["value"], excel_type=c["data_type"]) for c in cells}
            if index <= previous or len(row) != len(cells):
                raise SourceError(f"Duplicate or out-of-order cells in {sheet.title!r}, row {index}")
            previous = index
            yield index, row


def _xlsx_metadata(sheet) -> tuple[dict[str, Decimal], list[tuple[int, int]], set[str]]:
    """Read stored numeric literals and column visibility from the worksheet XML."""
    numbers = {}
    hidden = []
    uncached = set()
    try:
        with sheet._get_source() as stream:
            for _, element in iterparse(stream, events=("end",)):
                tag = element.tag.rsplit("}", 1)[-1]
                if tag == "col" and element.get("hidden") in {"1", "true"}:
                    hidden.append((int(element.attrib["min"]), int(element.attrib["max"])))
                elif tag == "c":
                    value = element.find("{*}v")
                    if (sheet.parent.data_only and (value is None or value.text is None)
                            and element.find("{*}f") is not None):
                        uncached.add(element.attrib["r"])
                    if element.get("t", "n") == "n" and value is not None and value.text:
                        numbers[element.attrib["r"]] = Decimal(value.text)
                    element.clear()
                elif tag == "row":
                    element.clear()
    except (InvalidOperation, ParseError) as exc:
        raise SourceError(f"Could not read exact values from sheet {sheet.title!r}") from exc
    return numbers, hidden, uncached


def read_book(path: Path, *, data_only: bool = True,
              sheet: str | None = None, exact_xlsx: bool = False) -> SourceBook:
    if not path.is_file():
        raise SourceError(f"Input does not exist: {path}")
    extension = path.suffix.lower()
    if exact_xlsx and extension != ".xlsx":
        raise SourceError("This layout requires an XLSX workbook")
    if extension == ".xls":
        return _read_xls(path, data_only=data_only, sheet=sheet)
    if extension in {".xlsx", ".xlsm"}:
        # Cached values by default; FAGL exposes formulas for rejection. Never execute Excel.
        sheets: list[RawSheet] = []
        with open_xlsx(path, data_only=data_only) as workbook:
            for sh in workbook.worksheets:
                if sheet is not None and sh.title != sheet:
                    continue
                if sh.max_row == XLSX_LAST_ROW and sh.max_column == XLSX_LAST_COLUMN:
                    raise SourceError(f"Worksheet {sh.title!r} ({sh.calculate_dimension()}) spans the "
                                      "full Excel grid. For a Reno timecard, "
                                      "use the desktop sheet picker.")
                numbers, hidden, uncached = _xlsx_metadata(sh) if exact_xlsx else ({}, [], set())
                rows = [[CellValue(numbers[c.coordinate] if exact_xlsx and c.data_type == "n"
                                   and c.value is not None else c.value, c.number_format,
                                   "f" if uncached and getattr(c, "coordinate", "") in uncached
                                   else c.data_type,
                                   copy(c.fill) if c.fill and c.fill.patternType else None,
                                   _fill_rgb(c, workbook))
                         for c in row]
                        for row in sh.iter_rows()]
                sheets.append(RawSheet(sh.title, rows, hidden))
        return SourceBook(path, sheets)
    if extension in {".csv", ".tsv"}:
        text = _read_delimited_text(path)
        with StringIO(text, newline="") as f:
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
            try:
                rows = [[CellValue(v, "General", "s") for v in row]
                        for row in csv.reader(f, delimiter=delimiter, strict=True)]
            except csv.Error as exc:
                raise SourceError(f"Malformed delimited input: {exc}") from exc
        return SourceBook(path, [RawSheet("CSV", rows)])
    raise SourceError(f"Unsupported input {extension}. Export .xls to .xlsx first.")


def _read_delimited_text(path: Path) -> str:
    """Decode UTF-8/UTF-16 CSV/TSV exports, falling back to Windows-1252 for ANSI SAP/Excel exports."""
    raw = path.read_bytes()
    if raw.startswith((b"\xff\xfe", b"\xfe\xff")):
        try:
            return raw.decode("utf-16")
        except UnicodeDecodeError as exc:
            raise SourceError(f"Unsupported or unreadable UTF-16 text encoding in {path}: {exc}") from exc
    for encoding in ("utf-8-sig", "cp1252"):
        try:
            return raw.decode(encoding)
        except UnicodeDecodeError:
            continue
    raise SourceError(f"Unsupported or unreadable text encoding in {path}")


def _read_xls(path: Path, *, data_only: bool, sheet: str | None) -> SourceBook:
    """Read cached BIFF values without opening Excel or altering the workbook."""
    import xlrd
    from openpyxl.styles import PatternFill
    from xlrd.compdoc import CompDocError

    if not data_only:
        raise SourceError("Legacy XLS only exposes cached values; formula inspection requires XLSX")
    try:
        reader_log = StringIO()
        book = xlrd.open_workbook(path, formatting_info=True, on_demand=True, logfile=reader_log)
        sheets = []
        try:
            if reader_log.getvalue().strip():
                raise ValueError(f"Legacy reader warning: {reader_log.getvalue().strip()}")
            for sh in book.sheets():
                if sheet is not None and sh.name != sheet:
                    continue
                rows = []
                for row_index in range(sh.nrows):
                    row = []
                    for col in range(sh.ncols):
                        cell = sh.cell(row_index, col)
                        value, kind = cell.value, "n"
                        if cell.ctype in (xlrd.XL_CELL_EMPTY, xlrd.XL_CELL_BLANK):
                            value = None
                        elif cell.ctype == xlrd.XL_CELL_DATE:
                            parsed = xlrd.xldate_as_datetime(value, book.datemode)
                            value, kind = (parsed.time() if value < 1 else parsed), "d"
                        elif cell.ctype == xlrd.XL_CELL_ERROR:
                            value, kind = xlrd.error_text_from_code.get(value, "#VALUE!"), "e"
                        elif cell.ctype == xlrd.XL_CELL_BOOLEAN:
                            value, kind = bool(value), "b"
                        elif cell.ctype == xlrd.XL_CELL_TEXT:
                            kind = "s"
                        xf = book.xf_list[cell.xf_index]
                        fmt = book.format_map.get(xf.format_key)
                        rgb = book.colour_map.get(xf.background.pattern_colour_index)
                        fill_rgb = ("".join(f"{v:02X}" for v in rgb)
                                    if rgb and xf.background.fill_pattern == 1 else None)
                        fill = PatternFill("solid", fgColor=fill_rgb) if fill_rgb else None
                        row.append(CellValue(value, fmt.format_str if fmt else "General",
                                             kind, fill, fill_rgb))
                    rows.append(row)
                sheets.append(RawSheet(sh.name, rows))
            if reader_log.getvalue().strip():
                raise ValueError(f"Legacy reader warning: {reader_log.getvalue().strip()}")
        finally:
            book.release_resources()
        return SourceBook(path, sheets)
    except (xlrd.XLRDError, CompDocError, StructError, ValueError, IndexError,
            EOFError, AssertionError, OverflowError, TypeError) as exc:
        raise SourceError(f"Invalid or unsupported legacy XLS workbook: {path}: {exc}") from exc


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


def read_reference_columns(path: Path, sheet: str | None = None, *, strip: bool = True) -> list[str]:
    book = read_book(path)
    matches = [s for s in book.sheets if s.name == sheet] if sheet else book.sheets
    if len(matches) != 1:
        raise SourceError("Reference has multiple sheets; choose a specific sheet or provide a single-sheet template")
    sh = matches[0]
    for row in sh.rows:
        vals = [str(c.value) if c.value is not None else "" for c in row]
        if strip:
            vals = [value.strip() for value in vals]
        if any(vals):
            while vals and not vals[-1]:
                vals.pop()
            if any(not v for v in vals):
                raise SourceError("Reference header contains a blank column")
            return vals
    raise SourceError("Reference template contains no header")


def write_prepared(prepared: Prepared, path: Path, output_format: str, *,
                   additional_sheets: list[Prepared] | None = None) -> None:
    sheets = [prepared, *(additional_sheets or [])]
    names = [item.sheet_name[:31].lower() for item in sheets]
    if len(set(names)) != len(names):
        raise SourceError("Prepared sheet names must be unique")
    if output_format == "csv" and additional_sheets:
        raise SourceError("CSV cannot contain additional sheets")
    path.parent.mkdir(parents=True, exist_ok=True)
    row_iter = (
        prepared.positional_rows
        if prepared.positional_rows is not None
        else [[row.get(c) for c in prepared.columns] for row in prepared.rows]
    )
    if output_format == "csv":
        with path.open("w", encoding="utf-8-sig", newline="") as f:
            writer = csv.writer(f)
            writer.writerow(prepared.columns)
            for values in row_iter:
                writer.writerow([_csv_value(val, prepared.date_formats.get(col))
                                 for col, val in zip(prepared.columns, values)])
    else:
        wb = Workbook()
        wb.remove(wb.active)
        try:
            for item in sheets:
                sh = wb.create_sheet(item.sheet_name[:31])
                sh.append(item.columns)
                if item.xlsx_layout != "reno_load":
                    sh.freeze_panes = "A2"
                item_rows = (
                    item.positional_rows
                    if item.positional_rows is not None
                    else [[record.get(c) for c in item.columns] for record in item.rows]
                )
                for values in item_rows:
                    sh.append([_excel_value(val) for val in values])
                for row in sh:
                    for cell in row:
                        if item.exact_xlsx_numbers and isinstance(cell.value, Decimal):
                            # openpyxl's default numeric formatter uses 16 significant digits.
                            # Give it the exact lexical value and explicitly write a numeric cell.
                            cell.value = str(cell.value)
                            cell.data_type = "n"
                        elif isinstance(cell.value, str):
                            cell.data_type = "s"
                if item.auto_filter:
                    sh.auto_filter.ref = sh.dimensions
                for index, name in enumerate(item.columns, 1):
                    fmt = item.date_formats.get(name, item.number_formats.get(name))
                    if fmt:
                        for row in sh.iter_rows(min_row=2, min_col=index, max_col=index):
                            row[0].number_format = fmt
                    for row_index, fills in enumerate(item.cell_fills, 2):
                        if name in fills:
                            sh.cell(row_index, index).fill = copy(fills[name])
                if item.xlsx_layout == "validation":
                    _format_supporting_sheet(sh)
                elif item.xlsx_layout == "invoice_detail":
                    for column in sh.columns:
                        width = max(len(str(cell.value)) for cell in column)
                        sh.column_dimensions[column[0].column_letter].width = min(48, max(14, width + 4))
                elif item.xlsx_layout == "reno_load":
                    _format_reno_load_sheet(sh)
            wb.save(path)
        finally:
            wb.close()


def _format_reno_load_sheet(sh) -> None:
    """Match the supplied Reno load tab's header and column presentation."""
    from openpyxl.styles import Alignment, Font, PatternFill

    sh.sheet_format.defaultColWidth = 8.85546875
    sh.sheet_format.defaultRowHeight = 14.45
    sh.column_dimensions["E"].width = 12.28515625
    sh.column_dimensions["F"].width = 13.85546875

    header = Font(name="Calibri", size=11, bold=True)
    fill = PatternFill("solid", fgColor="FFFFFF00")
    body = Font(name="Calibri", size=11)
    plant_name = Font(name="Calibri", size=11, color="FF242424")
    paid = Font(name="Aptos Narrow", size=11)
    left = Alignment(horizontal="left")
    for cell in sh[1]:
        cell.font = header
        cell.fill = fill
    for row in sh.iter_rows(min_row=2):
        for cell in row:
            cell.font = body
        row[2].font = plant_name
        row[6].font = paid
    for column in ("B", "E", "F"):
        for cell in sh[column]:
            cell.alignment = left
    sh["C1"].alignment = left
    sh["F1"].number_format = sh["F2"].number_format


def _format_supporting_sheet(sh) -> None:
    """Keep supporting tables readable and their strings literal."""
    from openpyxl.styles import Alignment, Font, PatternFill
    from openpyxl.utils import get_column_letter

    for cell in sh[1]:
        cell.font = Font(bold=True, color="FFFFFF")
        cell.fill = PatternFill("solid", fgColor="24465C")
    for column in sh.columns:
        width = min(100, max(18, max(len(str(c.value or "")) for c in column) + 2))
        sh.column_dimensions[get_column_letter(column[0].column)].width = width
    for row in sh.iter_rows(min_row=2):
        for cell in row:
            cell.alignment = Alignment(vertical="top", wrap_text=True)
            if isinstance(cell.value, str):
                cell.data_type = "s"
        # Explicit height: Excel does not reliably auto-fit wrapped cells on load.
        lines = max(math.ceil(len(str(c.value or "")) / max(
            1, sh.column_dimensions[c.column_letter].width - 3)) for c in row)
        sh.row_dimensions[row[0].row].height = max(30, 16 * lines)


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
