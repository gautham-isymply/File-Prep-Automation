"""Prepare and independently reopen the monthly ZPE Revenue CSV."""
from __future__ import annotations

import csv
from collections import Counter, defaultdict
from datetime import date, datetime
from decimal import ROUND_HALF_UP, Decimal, localcontext
from pathlib import Path

from ..models import Prepared, RawSheet, RunReport
from ..transform import parse_decimal
from .zpe import decimal_sum, matches_layout

DATE = "Billing Doc Date"
BILLING = "Billing Document"
SALES = "Sales Document"
MEASURES = ("Sale Quantity", "Gross Revenue", "Net Revenue")
METRICS = ("quantity", "gross", "net")
OPTIONAL_VALUES = {"ZBURegion/Territory", "Sales Group"}
SCALE = Decimal("0.00001")


def _billing_date(value) -> date:
    if isinstance(value, datetime) and value.time() == datetime.min.time():
        return value.date()
    if type(value) is date:
        return value
    raise ValueError("Expected a native Excel date without a time")


def _round(value: Decimal) -> Decimal:
    with localcontext() as context:
        context.prec = max(28, value.adjusted() + 8)
        rounded = value.quantize(SCALE, rounding=ROUND_HALF_UP)
    return rounded if rounded else rounded.copy_abs()


def _totals(values: list[tuple[Decimal, ...]]) -> dict:
    return {"rows": len(values), **{
        metric: format(decimal_sum([row[index] for row in values]), "f")
        for index, metric in enumerate(METRICS)
    }}


def _scopes(values: list[tuple[Decimal, ...]]) -> dict:
    return {
        "all": _totals(values),
        "zero_gross": _totals([row for row in values if not row[1]]),
        "nonzero_gross": _totals([row for row in values if row[1]]),
    }


def _group_controls(records: list[dict], measures: list[tuple[Decimal, ...]]) -> dict:
    controls = {}
    for fields in (("Line of Business",), ("Profit Center",),
                   ("Profit Center", "Line of Business")):
        groups = defaultdict(list)
        for row, values in zip(records, measures, strict=True):
            if values[1]:
                groups[tuple(row[field] for field in fields)].append(values)
        controls[" / ".join(fields)] = [
            {"key": dict(zip(fields, group)), **_totals(values)} for group, values in groups.items()
        ]
    return controls


def _deferred(record: dict, day: date, markers: dict, origin: int, report: RunReport) -> dict | None:
    billing, original = record[BILLING], record[SALES]
    deferred = "Deferred Revenue" in (record["Profit Center"], record["Line of Business"])
    if not deferred and not any(
        isinstance(value, str) and value.lstrip().upper().startswith("MTD")
        for value in (billing, original)
    ):
        return None
    label = markers.get(billing)
    replacement = f"MTD Def. Rev. {label} {day.isoformat()[:7].replace('-', '.')}"
    if (not label or original not in (billing, replacement)
            or record["Profit Center"] != "Deferred Revenue"
            or record["Line of Business"] != "Deferred Revenue"):
        report.add("ERROR", "REVENUE_DEFERRED_CONFLICT",
                   "Expected a recognized Billing Document marker and matching Sales Document "
                   "on a deferred-revenue detail", origin, SALES)
        return None
    record[SALES] = replacement
    return {"row": origin, "trigger": billing, "before": original, "after": replacement}


def _serialize(value) -> str:
    if value is None:
        return ""
    if isinstance(value, Decimal):
        return format(value, "f")
    return str(value)


def prepare_revenue(sheets: list[RawSheet], spec: dict, month: str, fiscper: str | None,
                    report: RunReport) -> Prepared:
    matches = [sheet for sheet in sheets if matches_layout(sheet, spec)]
    if len(matches) != 1:
        raise ValueError(f"Expected one worksheet with the exact A–AJ Revenue layout, "
                         f"found {[sheet.name for sheet in matches]}")
    sheet = matches[0]
    report.source_sheet = sheet.name
    columns = spec["source_headers"]
    report.rows_in = len(sheet.rows) - 1
    if any(end > len(columns) for _, end in sheet.hidden_columns):
        report.add("ERROR", "REVENUE_EXTRA_DATA", "Unexpected hidden columns beyond AJ")
    elif sheet.hidden_columns:
        report.add("INFO", "REVENUE_HIDDEN_COLUMNS", "Hidden source columns within A–AJ are retained")
    date_column = spec["exclude_rows"][0]["column"]
    date_index = columns.index(date_column)
    diagnostics = {
        "billing_month": month, "fiscper": fiscper, "saved_csv": "pending",
        "hidden_source_columns": sheet.hidden_columns, "blank_rows": [],
        "excluded_rows": [], "deferred_rewrites": [], "value_mismatches": [],
        "rounding": {"digits": 5, "ties": "away_from_zero", "changes": []},
        "external_checks": {
            "stage": {"status": "not checked", "missing": ["same-load results", "receiving field mapping"]},
            "full": {"status": "not checked", "missing": ["same-period results", "receiving field mapping"]
                     + ([] if fiscper else ["confirmed FISCPER"])},
        },
    }
    records, origins, source_measures, csv_measures = [], [], [], []
    bad_values = defaultdict(list)
    observed = {field: Counter() for field in spec["exact_values"]}
    incomplete_keys = []
    for origin, cells in enumerate(sheet.rows[1:], 2):
        if not any(cell.value is not None or cell.excel_type in {"f", "e"} for cell in cells):
            diagnostics["blank_rows"].append(origin)
            continue
        errors_before = report.errors
        if any(cell.value is not None or cell.excel_type in {"f", "e"} for cell in cells[len(columns):]):
            report.add("ERROR", "REVENUE_EXTRA_DATA", "Unexpected cells beyond AJ", origin)
        try:
            billed = _billing_date(cells[date_index].value if len(cells) > date_index else None)
        except ValueError as exc:
            report.add("ERROR", "REVENUE_INVALID_DATE", str(exc), origin, date_column)
            continue
        iso = billed.isoformat()
        if iso[:7].replace("-", "") != month:
            diagnostics["excluded_rows"].append({"row": origin, "billing_date": iso})
            continue

        record = dict.fromkeys(columns)
        for field, cell in zip(columns, cells):
            value = cell.value
            if (cell.excel_type in {"f", "e"} or
                    isinstance(value, Decimal) and not value.is_finite() or
                    field != DATE and value is not None and not isinstance(value, (str, Decimal))):
                report.add("ERROR", "REVENUE_INVALID_CELL",
                           "Expected a cached value with a supported source type", origin, field)
            record[field] = value
        for field, choices in spec["exact_values"].items():
            value = record[field]
            observed[field][value] += 1
            if value not in choices:
                bad_values[field, value].append(origin)

        if record["Segment"] not in (None, "", "ZPE"):
            report.add("ERROR", "REVENUE_SEGMENT_CONFLICT", "Expected empty Segment or ZPE", origin, "Segment")
        audit = _deferred(record, billed, spec["deferred_markers"], origin, report)
        if audit is not None:
            diagnostics["deferred_rewrites"].append(audit)
        try:
            amounts = tuple(parse_decimal(record[field]) for field in MEASURES)
        except (TypeError, ValueError) as exc:
            report.add("ERROR", "REVENUE_INVALID_MEASURE", str(exc), origin)
            continue
        if report.errors > errors_before:
            continue
        serialized = (amounts[0], _round(amounts[1]), _round(amounts[2]))
        for field, before, after in zip(MEASURES, amounts, serialized, strict=True):
            if before != after:
                diagnostics["rounding"]["changes"].append(
                    {"row": origin, "column": field, "before": str(before), "after": str(after)}
                )
        if any(record[key] in (None, "") for key in (BILLING, SALES, "Sales Document Item")):
            incomplete_keys.append(origin)
        record.update(zip(MEASURES, serialized, strict=True))
        record.update({date_column: iso.replace("-", ""), "Segment": "ZPE"})
        records.append({key: _serialize(value) for key, value in record.items()})
        origins.append(origin)
        source_measures.append(amounts)
        csv_measures.append(serialized)

    for (field, value), rows in bad_values.items():
        diagnostics["value_mismatches"].append({"column": field, "observed": value, "rows": rows})
        report.add("INFO" if field in OPTIONAL_VALUES else "ERROR", "REVENUE_EXACT_VALUE",
                   f"{len(rows)} row(s) contain {value!r}. Expected {spec['exact_values'][field]!r}",
                   rows[0], field)
    diagnostics.update({
        "exact_values": {
            field: {"expected": choices, "observed": [
                {"value": value, "rows": count} for value, count in observed[field].items()
            ]} for field, choices in spec["exact_values"].items()
        },
        "duplicate_checks": {
            "stage": {"status": "not checked", "unmapped_fields": ["ZBINVSEQ", "ZREVFLKID"],
                      "rows_missing_document_or_item": incomplete_keys},
            "full": {"status": "not checked", "unmapped_fields": ["ZBREVENID"]},
        },
        "source_totals": _scopes(source_measures),
        "csv_totals": _scopes(csv_measures),
        "eligible_groups": _group_controls(records, csv_measures),
        "gross_scope_changes": [number for number, source, saved in
                                zip(origins, source_measures, csv_measures, strict=True)
                                if bool(source[1]) != bool(saved[1])],
    })
    return Prepared(columns, records, sheet.name, diagnostics=diagnostics, source_rows=origins)


def verify_saved_revenue(path: Path, prepared: Prepared) -> None:
    """Verify exact serialized cells and recompute controls from the candidate."""
    with path.open(encoding="utf-8-sig", newline="") as stream:
        reader = csv.reader(stream, strict=True)
        if next(reader, None) != prepared.columns:
            raise ValueError("Saved Revenue CSV headers differ from the source layout")
        records, amounts = [], []
        for number, (row, expected) in enumerate(zip(reader, prepared.rows, strict=True), 2):
            if row != [expected[column] for column in prepared.columns]:
                raise ValueError(f"Saved Revenue CSV differs at row {number}")
            record = dict(zip(prepared.columns, row, strict=True))
            records.append(record)
            amounts.append(tuple(Decimal(record[column]) for column in MEASURES))
    if (_scopes(amounts) != prepared.diagnostics["csv_totals"]
            or _group_controls(records, amounts) != prepared.diagnostics["eligible_groups"]):
        raise ValueError("Saved Revenue CSV controls differ from the source projection")
    prepared.diagnostics["saved_csv"] = "matched"
