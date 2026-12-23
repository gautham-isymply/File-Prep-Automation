"""ZPE Revenue pre-load checks, monthly filtering, and CSV preparation."""
from __future__ import annotations

import csv
import re
from collections import Counter, defaultdict
from decimal import ROUND_HALF_UP, Decimal
from pathlib import Path

from ..models import CellValue, Prepared, RawSheet, RunReport
from ..transform import exact_decimal_sum, is_blank, parse_decimal, parse_unambiguous_date

DATE = "Billing Doc Date"
BILLING_DOC = "Billing Document"
SALES_DOC = "Sales Document"
PROFIT_CENTER = "Profit Center"
LOB = "Line of Business"
SEGMENT = "Segment"
REQUIRED_NON_NULL = (PROFIT_CENTER, LOB)
MEASURES = ("Sale Quantity", "Gross Revenue", "Net Revenue")
REVENUE_MEASURES = ("Gross Revenue", "Net Revenue")
METRIC_NAMES = ("quantity", "gross_revenue", "net_revenue")
OPTIONAL = {"ZBURegion/Territory", "Sales Group"}
DEFERRED_LABEL = "Deferred Revenue"
DATE_FORMAT = "yyyymmdd"
FIVE_DP = Decimal("0.00001")
FIVE_DP_RE = re.compile(r"^-?\d+\.\d{5}$")


def _trimmed_values(cells: list[CellValue]) -> list:
    values = [cell.value for cell in cells]
    while values and is_blank(values[-1]):
        values.pop()
    return values


def _header_row_index(sheet: RawSheet, spec: dict) -> int | None:
    expected = spec["source_headers"]
    scan_rows = min(spec.get("header_scan_rows", 1), len(sheet.rows))
    matches = [idx for idx in range(scan_rows) if _trimmed_values(sheet.rows[idx]) == expected]
    return matches[0] if len(matches) == 1 else None


def matches_revenue(sheet: RawSheet, spec: dict) -> bool:
    """Return True when the worksheet contains a unique A–AJ ZPE Revenue header row."""
    return _header_row_index(sheet, spec) is not None


def _totals(rows: list[list], positions: dict[str, int]) -> dict:
    return {
        "rows": len(rows),
        **{
            metric: exact_decimal_sum([row[positions[column]] for row in rows])
            for column, metric in zip(MEASURES, METRIC_NAMES)
        },
    }


def _format_5dp(value: Decimal) -> str:
    quantized = value.quantize(FIVE_DP, rounding=ROUND_HALF_UP)
    if quantized == 0:
        quantized = Decimal("0.00000")
    return format(quantized, "f")


def _normalize_doc_value(value) -> str:
    if isinstance(value, bool) or is_blank(value):
        raise ValueError("Expected a non-blank identifier")
    if isinstance(value, int):
        return str(value)
    if isinstance(value, Decimal):
        if value != value.to_integral_value():
            raise ValueError("Expected a text or integer document identifier")
        return format(value, "f")
    if isinstance(value, str):
        return value
    raise ValueError("Expected a text or integer document identifier")


def _parse_detail_rows(
    sheet: RawSheet, header_idx: int, columns: list[str], positions: dict[str, int], report: RunReport
) -> tuple[list[list], list[int], list[int]]:
    records, origins, blank_rows = [], [], []
    width = len(columns)
    for origin, cells in enumerate(sheet.rows[header_idx + 1:], header_idx + 2):
        if not any(not is_blank(cell.value) for cell in cells):
            blank_rows.append(origin)
            continue
        if any(not is_blank(cell.value) for cell in cells[width:]):
            report.add("ERROR", "REVENUE_EXTRA_DATA", "Unexpected cells beyond AJ", origin)
        row = [cell.value for cell in cells[:width]]
        row.extend([None] * (width - len(row)))
        for index, cell in enumerate(cells[:width]):
            if cell.excel_type in {"f", "e"} or (isinstance(cell.value, Decimal) and not cell.value.is_finite()):
                report.add(
                    "ERROR",
                    "REVENUE_INVALID_CELL",
                    "Expected a value without a formula or error",
                    origin,
                    columns[index],
                )
        for index, value in enumerate(row):
            if isinstance(value, str) and value == "":
                row[index] = None
        for column in (BILLING_DOC, SALES_DOC, DATE, *MEASURES):
            index = positions[column]
            try:
                if column == DATE:
                    row[index] = parse_unambiguous_date(row[index], DATE)
                elif column in MEASURES:
                    row[index] = parse_decimal(row[index])
                else:
                    row[index] = _normalize_doc_value(row[index])
            except (ValueError, TypeError) as exc:
                report.add("ERROR", "REVENUE_INVALID_FIELD", str(exc), origin, column)
        records.append(row)
        origins.append(origin)
    return records, origins, blank_rows


def _validate_hidden_columns(sheet: RawSheet, width: int, report: RunReport) -> None:
    if not sheet.hidden_columns:
        return
    beyond = [span for span in sheet.hidden_columns if span[1] > width]
    if beyond:
        report.add(
            "ERROR",
            "REVENUE_EXTRA_DATA",
            f"Unexpected hidden column(s) beyond column AJ: {beyond}",
        )
        return
    report.add(
        "INFO",
        "REVENUE_HIDDEN_COLUMNS",
        f"Source worksheet had hidden column range(s) {sheet.hidden_columns}; "
        f"all {width} A–AJ columns are retained in CSV output",
    )


def _validate_vocabularies(
    rows: list[list], origins: list[int], vocabulary: dict[str, list[str]], positions: dict[str, int],
    report: RunReport, diagnostics: dict
) -> None:
    observed = {column: Counter() for column in vocabulary}
    null_required = defaultdict(list)
    bad_values = defaultdict(list)
    for origin, row in zip(origins, rows):
        for column, expected in vocabulary.items():
            value = row[positions[column]]
            normalized = None if is_blank(value) else value
            observed[column][normalized] += 1
            if column in REQUIRED_NON_NULL and is_blank(value):
                null_required[column].append(origin)
            elif normalized not in expected:
                bad_values[column, normalized].append(origin)
    diagnostics["exact_values"] = {
        column: {
            "expected": expected,
            "observed": [{"value": val, "count": count} for val, count in observed[column].items()],
        }
        for column, expected in vocabulary.items()
    }
    diagnostics["null_required"] = {col: rows_list for col, rows_list in null_required.items()}
    for column, row_nums in null_required.items():
        report.add(
            "ERROR",
            "REVENUE_NULL_REQUIRED",
            f"{len(row_nums)} row(s) have NULL/blank values in {column}",
            row_nums[0],
            column,
        )
    for (column, value), row_nums in bad_values.items():
        diagnostics["value_mismatches"].append({"column": column, "observed": value, "rows": row_nums})
        report.add(
            "INFO" if column in OPTIONAL else "ERROR",
            "REVENUE_EXACT_VALUE",
            f"{len(row_nums)} row(s) contain {value!r}. Expected {vocabulary[column]!r}",
            row_nums[0],
            column,
        )


def _transform_scoped_rows(
    scoped: list[tuple[int, list]], positions: dict[str, int], spec: dict, report: RunReport, diagnostics: dict
) -> list[list]:
    rewrites = spec["sales_document_rewrites"]
    segment_target = spec["segment_value"]
    rewrite_counts: Counter[tuple[str, str]] = Counter()
    segment_populated = 0
    prepared_rows: list[list] = []

    for origin, source_row in scoped:
        row = list(source_row)
        billing_date = row[positions[DATE]]
        month_dot = billing_date.strftime("%Y.%m")
        sales_doc = row[positions[SALES_DOC]]
        is_deferred = (
            row[positions[PROFIT_CENTER]] == DEFERRED_LABEL
            or row[positions[LOB]] == DEFERRED_LABEL
        )
        if sales_doc in rewrites:
            if not is_deferred:
                report.add(
                    "ERROR",
                    "REVENUE_DEFERRED_CONFLICT",
                    f"Deferred Revenue label {sales_doc!r} appeared on a non-Deferred Revenue row",
                    origin,
                    SALES_DOC,
                )
            updated = f"{rewrites[sales_doc]} {month_dot}"
            row[positions[SALES_DOC]] = updated
            rewrite_counts[(sales_doc, updated)] += 1
        elif is_deferred:
            report.add(
                "ERROR",
                "REVENUE_UNRECOGNIZED_DEFERRED_DOC",
                f"Unrecognized Sales Document {sales_doc!r} on Deferred Revenue row",
                origin,
                SALES_DOC,
            )

        segment = row[positions[SEGMENT]]
        if is_blank(segment):
            row[positions[SEGMENT]] = segment_target
            segment_populated += 1
        elif segment != segment_target:
            report.add(
                "ERROR",
                "REVENUE_UNEXPECTED_SEGMENT",
                f"Unexpected Segment {segment!r}; expected blank or {segment_target!r}",
                origin,
                SEGMENT,
            )

        # Render Sale Quantity without scientific notation and revenues as exact 5-decimal strings.
        qty_idx = positions["Sale Quantity"]
        qty = row[qty_idx]
        row[qty_idx] = format(Decimal(0) if qty == 0 else qty, "f")
        for col in REVENUE_MEASURES:
            idx = positions[col]
            row[idx] = _format_5dp(row[idx])
        prepared_rows.append(row)

    diagnostics["deferred_revenue_rewrites"] = [
        {"from": src, "to": dst, "rows": count}
        for (src, dst), count in rewrite_counts.items()
    ]
    diagnostics["segment_populated"] = {"value": segment_target, "rows": segment_populated}
    return prepared_rows


def prepare_revenue(sheets: list[RawSheet], spec: dict, month: str | None, report: RunReport) -> Prepared:
    """Validate ZPE Revenue A–AJ input, filter to target month, and prepare CSV rows."""
    matches = [sheet for sheet in sheets if matches_revenue(sheet, spec)]
    if len(matches) != 1:
        found = [sheet.name for sheet in matches]
        raise ValueError(f"Expected one worksheet with the exact A–AJ ZPE Revenue layout, found {found}")
    sheet = matches[0]
    header_idx = _header_row_index(sheet, spec)
    assert header_idx is not None
    report.source_sheet = sheet.name
    report.rows_in = len(sheet.rows) - header_idx - 1

    columns = list(spec["source_headers"])
    positions = {column: index for index, column in enumerate(columns)}
    structural_errors = report.errors
    _validate_hidden_columns(sheet, len(columns), report)
    records, origins, blank_rows = _parse_detail_rows(sheet, header_idx, columns, positions, report)

    diagnostics: dict = {
        "hidden_source_columns": sheet.hidden_columns,
        "header_row": header_idx + 1,
        "blank_rows": blank_rows,
        "value_mismatches": [],
        "saved_file": "not checked",
    }

    can_scope = report.errors == structural_errors and bool(records)
    selected: str | None = month
    scoped_pairs: list[tuple[int, list]] = []

    if records and can_scope:
        dates = [row[positions[DATE]] for row in records]
        years = sorted({day.year for day in dates})
        if month is None and len(years) > 1:
            report.add("ERROR", "REVENUE_AMBIGUOUS_PERIOD", "Multiple years in source. Specify --month YYYYMM.")
        elif month is None:
            selected = max(dates).strftime("%Y%m")

        diagnostics["date_span"] = [min(dates).isoformat(), max(dates).isoformat()]
        diagnostics["source_file"] = _totals(records, positions)
        diagnostics["by_year"] = {
            str(year): _totals([r for r, day in zip(records, dates) if day.year == year], positions)
            for year in years
        }
        diagnostics["target_month"] = selected
        diagnostics["month_origin"] = "explicit" if month else "latest_source_date" if selected else None

        if selected:
            scoped_pairs = [
                (origin, row)
                for origin, row, day in zip(origins, records, dates)
                if day.strftime("%Y%m") == selected
            ]
            if not scoped_pairs:
                report.add(
                    "ERROR",
                    "REVENUE_EMPTY_MONTH",
                    f"No rows found for Billing Doc Date month {selected}",
                )
            scoped_rows = [row for _, row in scoped_pairs]
            scoped_origins = [origin for origin, _ in scoped_pairs]
            diagnostics["month"] = _totals(scoped_rows, positions)
            net_idx = positions["Net Revenue"]
            diagnostics["monthly_net_revenue"] = {}
            for column in (LOB, PROFIT_CENTER):
                groups = defaultdict(list)
                for row in scoped_rows:
                    val = None if is_blank(row[positions[column]]) else row[positions[column]]
                    groups[val].append(row[net_idx])
                diagnostics["monthly_net_revenue"][column] = [
                    {
                        "value": value,
                        "rows": len(amounts),
                        "net_revenue": exact_decimal_sum(amounts),
                    }
                    for value, amounts in groups.items()
                ]
            _validate_vocabularies(scoped_rows, scoped_origins, spec["exact_values"], positions, report, diagnostics)
            prepared_rows = _transform_scoped_rows(scoped_pairs, positions, spec, report, diagnostics)
        else:
            _validate_vocabularies(records, origins, spec["exact_values"], positions, report, diagnostics)
            prepared_rows = []
    else:
        prepared_rows = []

    dict_rows = [dict(zip(columns, row)) for row in prepared_rows]
    return Prepared(
        columns=columns,
        rows=dict_rows,
        sheet_name=spec["output"]["sheet"],
        date_formats={DATE: DATE_FORMAT},
        diagnostics=diagnostics,
        source_rows=[origin for origin, _ in scoped_pairs],
        number_formats=spec["output"]["number_formats"],
        positional_rows=prepared_rows,
    )


def verify_saved_revenue(path: Path, prepared: Prepared) -> None:
    """Verify the saved ZPE Revenue CSV matches expected headers, YYYYMMDD dates, Segment, and 5-decimal format."""
    with path.open("r", encoding="utf-8-sig", newline="") as f:
        rows = list(csv.reader(f, strict=True))
    if not rows or rows[0] != prepared.columns:
        raise ValueError("Saved ZPE Revenue CSV headers differ from expected A–AJ layout")
    actual = rows[1:]
    expected = prepared.positional_rows or []
    if len(actual) != len(expected):
        raise ValueError("Saved ZPE Revenue CSV row count differs from prepared rows")
    positions = {column: idx for idx, column in enumerate(prepared.columns)}
    date_idx = positions[DATE]
    segment_idx = positions[SEGMENT]
    revenue_indexes = {positions[col]: col for col in REVENUE_MEASURES}

    for row_num, (saved_row, exp_row) in enumerate(zip(actual, expected), 2):
        if len(saved_row) != len(prepared.columns):
            raise ValueError(f"Saved ZPE Revenue CSV width differs at row {row_num}")
        for col_idx, (column, saved_val, exp_val) in enumerate(zip(prepared.columns, saved_row, exp_row)):
            if col_idx == date_idx:
                expected_str = exp_val.strftime("%Y%m%d")
                if not re.fullmatch(r"\d{8}", saved_val) or saved_val != expected_str:
                    raise ValueError(f"Saved ZPE Revenue Billing Doc Date differs at row {row_num}")
                continue
            expected_str = "" if exp_val is None else str(exp_val)
            if saved_val != expected_str:
                raise ValueError(f"Saved ZPE Revenue CSV cell differs at row {row_num}, column {column!r}")
            if col_idx in revenue_indexes and not FIVE_DP_RE.fullmatch(saved_val):
                raise ValueError(
                    f"Saved ZPE Revenue {revenue_indexes[col_idx]} is not formatted to 5 decimal places at row {row_num}"
                )
        if not saved_row[segment_idx]:
            raise ValueError(f"Saved ZPE Revenue Segment is blank at row {row_num}")
    prepared.diagnostics["saved_file"] = "matched"
