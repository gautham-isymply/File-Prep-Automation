"""Content-driven table ends with explicit guards against discarded source detail."""
from decimal import Decimal

from .models import RawSheet
from .transform import is_blank, norm, parse_number


def table_end(sheet: RawSheet, header: int, mapping: dict[int, str], profile: dict):
    table = profile.get("table", {})
    last = table.get("last_data_row", len(sheet.rows))
    rule = table.get("end_before")
    if not rule:
        return last, None
    positions = {name: index for index, name in mapping.items()}
    column = positions.get(rule["column"])
    if column is None:
        if rule.get("required", False):
            raise ValueError(f"Table end column {rule['column']!r} is missing")
        return last, None
    candidates = []
    for number, row in enumerate(sheet.rows[header + 1:], header + 2):
        value = row[column].value if column < len(row) else None
        if rule.get("numeric_only"):
            if is_blank(value) or any(not is_blank(cell.value) for i, cell in enumerate(row) if i != column):
                continue
            try:
                parse_number(value)
            except (TypeError, ValueError):
                continue
        elif norm(value) != norm(rule["equals"]):
            continue
        candidates.append(number)
    if not candidates and not rule.get("required", False):
        return last, None
    if len(candidates) != 1:
        raise ValueError(f"{sheet.name}: expected one configured table-end marker, found {len(candidates)}")
    marker = candidates[0]
    for name in rule["blank_columns"]:
        if name not in positions:
            raise ValueError(f"{sheet.name}: cannot verify table trailer without {name!r}")
        index = positions[name]
        for number, row in enumerate(sheet.rows[marker - 1:], marker):
            if index < len(row) and not is_blank(row[index].value):
                raise ValueError(f"{sheet.name}: source detail in {name!r} at row {number} "
                                 "would be discarded by the configured table end")
    evidence = {"row": marker, "column": rule["column"], "guard_columns": rule["blank_columns"]}
    if rule.get("numeric_only"):
        total = Decimal(0)
        for number, row in enumerate(sheet.rows[header + 1:marker - 1], header + 2):
            value = row[column].value if column < len(row) else None
            if is_blank(value):
                continue
            if all(i < len(row) and norm(row[i].value) == norm(sheet.rows[header][i].value) for i in mapping):
                continue
            try:
                total += Decimal(str(parse_number(value)))
            except (ValueError, TypeError) as exc:
                raise ValueError(f"{sheet.name}: cannot verify numeric footer; invalid {rule['column']} at row {number}") from exc
        control = Decimal(str(parse_number(sheet.rows[marker - 1][column].value)))
        if rule.get("check_sum") and abs(control - total) > Decimal(str(rule.get("tolerance", 0.02))):
            raise ValueError(f"{sheet.name}: numeric footer {control} does not match detail sum {total}")
        evidence.update({"source_control": str(control), "detail_sum": str(total),
                         "difference": str(control - total), "sum_check_enforced": rule.get("check_sum", False)})
    return min(last, marker - 1), evidence
