"""Guarded FAGL summary exclusion and seven-field projection; no source mutation."""
from __future__ import annotations

from collections import defaultdict
from decimal import Decimal
from math import isfinite

from ..models import Prepared, RawSheet


def _amount(value, row: int) -> Decimal:
    if type(value) not in (int, float) or not isfinite(value):
        raise ValueError(f"Row {row}: Material Stock must be a finite Excel number")
    return Decimal(str(value))


def prepare_fagl(sheet: RawSheet, spec: dict, company: str, year_month: int) -> Prepared:
    """Only the reviewed raw layout is supported; ambiguity blocks publication."""
    headers = spec["source_headers"]
    if not sheet.rows or [c.value for c in sheet.rows[0]] != headers:
        raise ValueError(f"{sheet.name}: expected exact ordered 17-column FAGL header")
    keep = spec["columns"]["required"]
    columns = spec["output"]["columns"]
    prepared = Prepared(columns, [], company,
                        number_formats=spec["output"]["number_formats"], auto_filter=True)
    colors = spec["exclude_rows"][0]["in"]
    totals = defaultdict(Decimal)
    subtotals = {}
    grand_totals = {}
    audit = []
    source_rows = []
    currency_seen = set()
    for number, cells in enumerate(sheet.rows[1:], 2):
        if len(cells) != len(headers):
            raise ValueError(f"Row {number}: unexpected column count")
        if any(c.excel_type in ("f", "e") for c in cells):
            raise ValueError(f"Row {number}: formula/error cells require a values-only export")
        row = dict(zip(headers, (c.value for c in cells)))
        currency = row["Currency"]
        if not isinstance(currency, str) or not currency.strip() or currency != currency.strip():
            raise ValueError(f"Row {number}: Currency must be nonblank unpadded text")
        currency_seen.add(currency)
        amount = _amount(row["Material Stock"], number)
        first = cells[0]
        if first.fill is not None and first.fill_rgb not in colors:
            raise ValueError(f"Row {number}: unsupported column-A fill; review summary mapping")
        yellow = first.fill_rgb in colors
        # Summary rows have no detail identifiers; account is populated only on subtotals.
        summary = all(row[name] in (None, "") for name in (
            "Valuation Grpg Code", "Plant", "Valuation Class", "Valuation Type", "Material",
            "Division", "Crcy type/val.view", "Business Area", "Profit Center", "Segment",
        ))
        if yellow != summary:
            raise ValueError(f"Row {number}: summary color and structure disagree")
        account = row["G/L Account"]
        if yellow:
            if account not in (None, "") and (
                not isinstance(account, str) or not account.strip()
            ):
                raise ValueError(f"Row {number}: subtotal account must be text")
            target = grand_totals if account in (None, "") else subtotals
            key = currency if target is grand_totals else (currency, account)
            if key in target:
                raise ValueError(f"Row {number}: duplicate summary control")
            target[key] = amount
            audit.append({"row": number, "sheet": sheet.name, "fill_rgb": first.fill_rgb,
                          "reason": "grand_total" if target is grand_totals else "subtotal",
                          "currency": currency, "account": account, "material_stock": str(amount)})
            continue
        for name in keep:
            if name == "Material Stock":
                continue
            value = row[name]
            if not isinstance(value, str) or not value.strip() or value != value.strip():
                raise ValueError(f"Row {number}: {name} must be nonblank unpadded identifier text")
        projected = {name: row[name] for name in keep}
        projected.update({"Year Month": year_month, "Company Code": int(company)})
        prepared.rows.append(projected)
        source_rows.append(number)
        totals[(currency, account)] += amount
    if not prepared.rows:
        raise ValueError("No FAGL detail rows")
    if len(currency_seen) != 1:
        raise ValueError("Expected one consistent currency per company export")
    if set(subtotals) != set(totals):
        raise ValueError("Missing or unexpected G/L subtotal controls")
    # Decimal comparisons allow half a cent for source floating-point encodings.
    tolerance = Decimal("0.005")
    for key, total in totals.items():
        if abs(total - subtotals[key]) > tolerance:
            raise ValueError(f"G/L subtotal mismatch for {key}")
    currency = next(iter(currency_seen))
    total = sum(totals.values(), Decimal(0))
    if set(grand_totals) != {currency} or abs(total - grand_totals[currency]) > tolerance:
        raise ValueError("Grand-total Material Stock mismatch or missing control")
    prepared.source_rows = source_rows
    prepared.diagnostics = {
        "source_sheet": sheet.name, "rows_in": len(sheet.rows) - 1,
        "rows_out": len(prepared.rows), "excluded_rows": len(audit), "row_audit": audit,
        "source_rows": source_rows, "currency": currency, "material_stock": str(total),
        "gl_totals": [{"currency": c, "account": a, "material_stock": str(v)}
                      for (c, a), v in totals.items()],
        "summary_controls_matched": True,
    }
    return prepared
