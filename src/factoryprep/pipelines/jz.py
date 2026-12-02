"""JZ business units from a structured source extraction, configurable label map.

The received 2026 weekly matrix is bound to the user-designated week 8 template.
Other sources require staging or explicitly approved raw-cell mappings.
"""
from __future__ import annotations

from datetime import date, timedelta

from ..models import CellValue, Context, Prepared, RawSheet, RunReport
from ..transform import norm, parse_date
from .tabular import prepare_tabular


def prepare_weekly_jz(sheets: list[RawSheet], ctx: Context, report: RunReport) -> Prepared:
    """Read the evidenced 2026 matrix; never infer hours or an unconfigured calendar."""
    from openpyxl.utils.cell import get_column_letter

    spec = ctx.profile["weekly_source"]
    options = [s for s in sheets if s.name == spec["sheet"]]
    if len(options) != 1 or (ctx.sheet_override and ctx.sheet_override != spec["sheet"]):
        raise ValueError("Weekly JZ requires the exact configured source sheet")
    sheet = options[0]
    report.source_sheet = sheet.name
    if ctx.week_ending is None or ctx.week_ending.weekday() != 5:
        raise ValueError("Weekly JZ requires an explicit Saturday --week-ending")
    anchor = date.fromisoformat(spec["anchor_sunday"])
    sunday = ctx.week_ending - timedelta(days=6)
    if sunday.year != spec["year"]:
        raise ValueError("Weekly JZ calendar is approved only for the configured year")
    week = spec["anchor_week"] + (sunday - anchor).days // 7
    if not 1 <= week <= 53:
        raise ValueError("Weekly JZ selected week is outside 1..53")

    def cell(row, col):
        if row > len(sheet.rows) or col > len(sheet.rows[row - 1]):
            raise ValueError("Weekly JZ source cell is missing")
        item = sheet.rows[row - 1][col - 1]
        if item.excel_type == "e":
            raise ValueError("Weekly JZ source cell contains an Excel error")
        return item

    if cell(spec["year_row"], 1).value != f"Invoiced {spec['year']}":
        raise ValueError("Weekly JZ source year label mismatch")
    if norm(cell(spec["week_row"], 1).value) != norm("week hrs"):
        raise ValueError("Weekly JZ week header label mismatch")
    header = sheet.rows[spec["week_row"] - 1]
    columns = [i for i, c in enumerate(header, 1)
               if type(c.value) in (int, float) and c.value == week]
    if len(columns) != 1:
        raise ValueError("Weekly JZ requires one unique matching source week column")
    col = columns[0]
    staging = [[CellValue(v) for v in ("Category", "Paid Hours", "OT Hours")]]
    provenance = []
    for category, row in spec["category_rows"].items():
        if norm(cell(row, 1).value) != norm(category):
            raise ValueError(f"Weekly JZ direct category label mismatch at A{row}")
        if sum(norm(r[0].value) == norm(category) for r in sheet.rows if r) != 1:
            raise ValueError("Weekly JZ requires unique direct category labels")
        if norm(cell(row + 1, 1).value) != "ot":
            raise ValueError(f"Weekly JZ OT label mismatch at A{row + 1}")
        staging.append([CellValue(category), cell(row, col), cell(row + 1, col)])
        provenance.append({"category": category, "sheet": sheet.name,
                           "paid_cell": f"{get_column_letter(col)}{row}",
                           "ot_cell": f"{get_column_letter(col)}{row + 1}"})
    report.rows_in = len(staging) - 1
    prepared = prepare_jz(RawSheet(sheet.name, staging), 0, ctx, report)
    prepared.diagnostics.update({"raw_cell_provenance": provenance, "source_week": week,
                                 "calendar_anchor": spec["anchor_sunday"],
                                 "anchor_week": spec["anchor_week"],
                                 "paid_rule": "direct_hours_excluding_separate_ot"})
    return prepared


def prepare_raw_jz(sheets: list[RawSheet], ctx: Context, report: RunReport) -> Prepared:
    """Extract only explicitly reviewed cell mappings; never infer the HC split."""
    from openpyxl.utils.cell import coordinate_to_tuple

    spec = ctx.profile["raw_source"]
    options = [s for s in sheets if s.name == spec["sheet"]]
    if len(options) != 1 or (ctx.sheet_override and ctx.sheet_override != spec["sheet"]):
        raise ValueError("Raw JZ requires the exact configured source sheet")
    sheet = options[0]
    report.source_sheet = sheet.name

    def cell(address):
        row, col = coordinate_to_tuple(address)
        if row > len(sheet.rows) or col > len(sheet.rows[row - 1]):
            raise ValueError(f"Raw JZ mapped cell {address} is missing")
        item = sheet.rows[row - 1][col - 1]
        if item.excel_type == "e":
            raise ValueError(f"Raw JZ mapped cell {address} contains an Excel error")
        return item

    actual_week = parse_date(cell(spec["week_ending_cell"]).value, spec["date_input"])
    if actual_week != ctx.week_ending:
        raise ValueError("Raw JZ source week does not match --week-ending")
    rows = [[CellValue(v) for v in ("Category", "Paid Hours", "OT Hours")]]
    provenance = []
    for category, mapping in spec["categories"].items():
        if norm(cell(mapping["label_cell"]).value) != norm(category):
            raise ValueError(f"Raw JZ category label mismatch at {mapping['label_cell']}")
        rows.append([CellValue(category), cell(mapping["paid_cell"]), cell(mapping["ot_cell"])])
        provenance.append({"category": category, "sheet": sheet.name, **mapping})
    report.rows_in = len(rows) - 1
    prepared = prepare_jz(RawSheet(sheet.name, rows), 0, ctx, report)
    prepared.diagnostics["raw_cell_provenance"] = provenance
    prepared.diagnostics["mapping_approval"] = spec["approval"]
    return prepared


def prepare_jz(sheet: RawSheet, header_index: int, ctx: Context,
               report: RunReport) -> Prepared:
    source = prepare_tabular(sheet, header_index, ctx, report)
    if report.errors:
        return source
    if ctx.week_ending is None:
        report.add("ERROR", "WEEK_END_REQUIRED", "JZ requires --week-ending YYYY-MM-DD")
        return source
    if ctx.week_ending.weekday() != 5:
        report.add("ERROR", "INVALID_WEEK_END", "JZ week end must be Saturday")
        return source
    sunday = ctx.week_ending - timedelta(days=6)
    mappings = ctx.profile.get("category_mapping", {})
    output = []
    matched: set[str] = set()
    for record, origin in zip(source.rows, source.source_rows):
        raw = record["Category"]
        key = next((k for k in mappings if norm(raw) == norm(k)), None)
        if key is None:
            report.add("ERROR", "UNKNOWN_BUSINESS_LABEL", f"Unmapped category {raw!r}",
                       origin, "Category")
            continue
        if key in matched:
            report.add("ERROR", "DUPLICATE_BUSINESS_CATEGORY",
                       f"Multiple source rows for {key!r}; no implicit aggregation", origin, "Category")
            continue
        matched.add(key)
        spec = mappings[key]
        output.append({"Segment": spec["segment"], "Plant": spec["plant"],
                       "Plant name": spec["plant_name"], "Profitcenter": spec["profit_center"],
                       "Companycode": spec["company_code"], "Date": sunday,
                       "Paid Hours": record["Paid Hours"], "OT Hours": record["OT Hours"]})
    for category in mappings:
        if category not in matched:
            report.add("ERROR", "MISSING_BUSINESS_CATEGORY",
                       f"JZ source lacks required group: {category}", column="Category")
    columns = ctx.profile["output"]["columns"]
    return Prepared(columns, output, ctx.profile.get("output", {}).get("sheet", "JZ"),
                    {"Date": ctx.profile.get("output", {}).get("date_format", "m/d/yyyy")},
                    diagnostics={"week_start": str(sunday), "week_end": str(ctx.week_ending),
                                 "categories_matched": len(matched),
                                 "paid_total": round(sum(x["Paid Hours"] for x in output if isinstance(x["Paid Hours"], (float, int))), 6),
                                 "ot_total": round(sum(x["OT Hours"] for x in output if isinstance(x["OT Hours"], (float, int))), 6)})
