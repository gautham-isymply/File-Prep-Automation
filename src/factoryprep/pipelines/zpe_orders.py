"""ZPE Orders A–AO projection and source-side reconciliation."""
from __future__ import annotations

import re
from collections import Counter, defaultdict
from datetime import date, datetime
from decimal import Decimal, localcontext
from pathlib import Path

from ..io import read_book
from ..models import Prepared, RawSheet, RunReport
from ..transform import is_blank, parse_date, parse_decimal

DATE = "Order Input Date"
SO_TYPE = "SO Type"
MEASURES = (" Order Qty ", "Gross value", "Unit price")
METRIC_NAMES = ("quantity", "gross_value", "unit_price")
KEY = ("Sales Document", "Sales document item")
OPTIONAL = {"ZRegion", "Sales Group"}
DATE_FORMAT = "m/d/yyyy"


def _headers(sheet: RawSheet) -> list:
    values = [cell.value for cell in sheet.rows[0]] if sheet.rows else []
    while values and values[-1] is None:
        values.pop()
    return values


def matches_orders(sheet: RawSheet, spec: dict) -> bool:
    return _headers(sheet) == spec["source_headers"]


def _date(value) -> date:
    if isinstance(value, datetime) and (value.hour or value.minute or value.second or value.microsecond):
        raise ValueError("Order Input Date contains a time")
    if isinstance(value, date) or isinstance(value, str) and re.fullmatch(
        r"(?:[0-9]{4}-[0-9]{2}-[0-9]{2}|[0-9]{8})", value
    ):
        return parse_date(value)
    raise ValueError("Expected a native Excel date or unambiguous YYYY-MM-DD or YYYYMMDD text")


def _sum(values: list[Decimal]) -> str:
    if not values:
        return "0"
    with localcontext() as context:
        context.prec = max(1, max(value.adjusted() for value in values)
                           - min(value.as_tuple().exponent for value in values)
                           + len(str(len(values))) + 2)
        return format(sum(values, Decimal(0)), "f")


def _totals(rows: list[list], positions: dict[str, int]) -> dict:
    return {"rows": len(rows), **{
        metric: _sum([row[positions[column]] for row in rows])
        for column, metric in zip(MEASURES, METRIC_NAMES)
    }}


def _duplicate_evidence(rows, origins, columns, positions, report) -> dict:
    keys = defaultdict(list)
    incomplete = []
    key_indexes = [positions[column] for column in KEY]
    measure_indexes = [positions[column] for column in MEASURES[:2]]
    for origin, row in zip(origins, rows):
        key = tuple(row[index] for index in key_indexes)
        if any(is_blank(value) for value in key):
            incomplete.append(origin)
        else:
            keys[key].append((origin, row))
    duplicates = []
    for key, members in keys.items():
        if len(members) < 2:
            continue
        attributes = {tuple(value for i, value in enumerate(row) if i not in measure_indexes)
                      for _, row in members}
        measures = {tuple(row[i] for i in measure_indexes) for _, row in members}
        classification = ("attribute_conflict" if len(attributes) > 1
                          else "identical" if len(measures) == 1 else "different_measures")
        evidence = {"key": list(key), "rows": [origin for origin, _ in members],
                    "classification": classification,
                    "differing_columns": [{"position": i + 1, "header": column}
                                          for i, column in enumerate(columns)
                                          if len({row[i] for _, row in members}) > 1]}
        if len(attributes) == 1:
            evidence["review"] = "retain_identical_record" if len(measures) == 1 else "review_measure_sum"
            evidence["current"] = _totals([row for _, row in members], positions)
            proposed = _totals([members[0][1]], positions)
            if len(measures) > 1:
                for metric in METRIC_NAMES[:2]:
                    proposed[metric] = evidence["current"][metric]
            evidence["proposed"] = proposed
        duplicates.append(evidence)
    if incomplete:
        report.add("INFO", "ORDERS_INCOMPLETE_DUPLICATE_KEY",
                   f"{len(incomplete)} row(s) lack a complete document and item key")
    if duplicates:
        report.add("ERROR", "ORDERS_DUPLICATE_KEYS",
                   f"{len(duplicates)} complete duplicate group(s) need a corrected or reviewed source")
    return {"key": list(KEY), "incomplete_rows": incomplete, "groups": duplicates,
            "status": "duplicates" if duplicates else "incomplete" if incomplete else "clear"}


def prepare_orders(sheets: list[RawSheet], spec: dict, month: str | None,
                   report: RunReport) -> Prepared:
    matches = [sheet for sheet in sheets if matches_orders(sheet, spec)]
    if len(matches) != 1:
        found = [sheet.name for sheet in matches]
        raise ValueError(f"Expected one worksheet with the exact A–AP Orders layout, found {found}")
    sheet = matches[0]
    report.source_sheet = sheet.name
    report.rows_in = len(sheet.rows) - 1
    columns = spec["source_headers"][:-1]
    positions = {column: index for index, column in enumerate(columns)}
    records, origins, blank_rows = [], [], []
    bad_values = defaultdict(list)
    vocabulary = spec["exact_values"]
    observed = {column: Counter() for column in vocabulary}
    so_type_aliases = spec.get("so_type_aliases", {})
    normalized_so_types = defaultdict(list)
    structural_errors = report.errors
    for origin, cells in enumerate(sheet.rows[1:], 2):
        if not any(cell.value is not None for cell in cells):
            blank_rows.append(origin)
            continue
        if any(cell.value is not None for cell in cells[len(columns) + 1:]):
            report.add("ERROR", "ORDERS_EXTRA_DATA", "Unexpected cells beyond AP", origin)
        row = [cell.value for cell in cells[:len(columns)]]
        row.extend([None] * (len(columns) - len(row)))
        for index, cell in enumerate(cells[:len(columns)]):
            if cell.excel_type in {"f", "e"} or isinstance(cell.value, Decimal) and not cell.value.is_finite():
                report.add("ERROR", "ORDERS_INVALID_CELL", "Expected a value without a formula or error",
                           origin, columns[index])
        for column in (*KEY, DATE, *MEASURES):
            index = positions[column]
            try:
                if column == DATE:
                    row[index] = _date(row[index])
                elif column in MEASURES:
                    row[index] = parse_decimal(row[index])
                elif column == KEY[1] and is_blank(row[index]):
                    pass
                elif not isinstance(row[index], str) or is_blank(row[index]):
                    raise ValueError("Expected an identifier stored as text")
            except (ValueError, TypeError) as exc:
                report.add("ERROR", "ORDERS_INVALID_FIELD", str(exc), origin, column)
        for column, expected in vocabulary.items():
            index = positions[column]
            value = row[index]
            observed[column][value] += 1
            if column == SO_TYPE and value in so_type_aliases:
                normalized_so_types[value].append(origin)
                value = row[index] = so_type_aliases[value]
            if value not in expected:
                bad_values[column, value].append(origin)
        records.append(row)
        origins.append(origin)

    diagnostics = {
        "excluded_column": {"header": "Month", "column": "AP"},
        "hidden_source_columns": sheet.hidden_columns,
        "blank_rows": blank_rows,
        "exact_values": {column: {"expected": expected, "observed": [
            {"value": value, "count": count}
            for value, count in observed[column].items()
        ]} for column, expected in vocabulary.items()},
        "so_type_normalizations": [],
        "value_mismatches": [],
        "external_checks": "not checked",
        "saved_file": "not checked",
    }
    can_compare = report.errors == structural_errors
    for value, rows in normalized_so_types.items():
        canonical = so_type_aliases[value]
        diagnostics["so_type_normalizations"].append({"observed": value, "output": canonical, "rows": rows})
        report.add("INFO", "ORDERS_SO_TYPE_NORMALIZED",
                   f"Mapped {value!r} to {canonical!r} in {len(rows)} row(s)", rows[0], SO_TYPE)
    for (column, value), rows in bad_values.items():
        diagnostics["value_mismatches"].append({"column": column, "observed": value, "rows": rows})
        report.add("INFO" if column in OPTIONAL else "ERROR", "ORDERS_EXACT_VALUE",
                   f"{len(rows)} row(s) contain {value!r}. Expected {vocabulary[column]!r}", rows[0], column)
    if records and can_compare:
        dates = [row[positions[DATE]] for row in records]
        years = sorted({day.year for day in dates})
        if month is None and len(years) > 1:
            report.add("ERROR", "ORDERS_AMBIGUOUS_PERIOD", "Multiple years in source. Specify --month YYYYMM.")
        selected = month if month is not None or len(years) > 1 else max(dates).strftime("%Y%m")
        diagnostics["date_span"] = [min(dates).isoformat(), max(dates).isoformat()]
        diagnostics["source_file"] = _totals(records, positions)
        diagnostics["by_year"] = {
            str(year): _totals([r for r, day in zip(records, dates) if day.year == year], positions)
            for year in years
        }
        diagnostics["comparison_month"] = selected
        diagnostics["month_origin"] = "explicit" if month else "latest_source_date" if selected else None
        diagnostics["duplicate_keys"] = _duplicate_evidence(records, origins, columns, positions, report)
        fields = ["Profit Center", "Line Of Business", "ZRegion", "Company Code", "Sales Group"]
        combinations = Counter(tuple(row[positions[field]] for field in fields) for row in records)
        diagnostics["source_category_combinations"] = {
            "fields": fields, "observed": [{"values": values, "rows": count}
                                           for values, count in combinations.items()]
        }
        if selected:
            scoped = [row for row, day in zip(records, dates) if day.strftime("%Y%m") == selected]
            diagnostics["month"] = _totals(scoped, positions)
            gross = positions["Gross value"]
            diagnostics["monthly_gross"] = {}
            for column in ("Line Of Business", "Profit Center"):
                groups = defaultdict(list)
                for row in scoped:
                    groups[row[positions[column]]].append(row[gross])
                diagnostics["monthly_gross"][column] = [
                    {"value": value, "rows": len(amounts), "gross_value": _sum(amounts)}
                    for value, amounts in groups.items()
                ]
    return Prepared(columns, [dict(zip(columns, row)) for row in records], spec["output"]["sheet"],
                    date_formats={DATE: DATE_FORMAT}, diagnostics=diagnostics, source_rows=origins,
                    number_formats=spec["output"]["number_formats"], positional_rows=records,
                    exact_xlsx_numbers=True)


def verify_saved_orders(path: Path, prepared: Prepared) -> None:
    sheets = read_book(path, data_only=False, exact_xlsx=True).sheets
    if (len(sheets) != 1 or sheets[0].name != prepared.sheet_name
            or _headers(sheets[0]) != prepared.columns or sheets[0].hidden_columns):
        raise ValueError("Saved Orders workbook has unexpected sheets, headers or hidden columns")
    actual = sheets[0].rows[1:]
    expected = prepared.positional_rows
    if len(actual) != len(expected):
        raise ValueError("Saved Orders detail row count differs from the source projection")
    for index, (cells, values) in enumerate(zip(actual, expected), 2):
        for column, cell, value in zip(prepared.columns, cells, values, strict=True):
            saved = cell.value
            if isinstance(value, date) and not isinstance(value, datetime) and isinstance(saved, datetime):
                saved = saved.date()
            formatter = prepared.date_formats.get(column, prepared.number_formats.get(column))
            if (type(saved) is not type(value) or saved != value or cell.excel_type in {"f", "e"}
                    or formatter and cell.excel_format != formatter):
                raise ValueError(f"Saved Orders cell differs at row {index}, column {column!r}")
    prepared.diagnostics["saved_file"] = "matched"
