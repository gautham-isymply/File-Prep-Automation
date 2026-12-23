"""Shared positional workbook and exact-decimal controls for ZPE."""
from decimal import Decimal, localcontext

from ..models import RawSheet


def matches_layout(sheet: RawSheet, spec: dict) -> bool:
    return ordered_headers(sheet) == spec["source_headers"]


def ordered_headers(sheet: RawSheet) -> list:
    values = [cell.value for cell in sheet.rows[0]] if sheet.rows else []
    while values and values[-1] is None:
        values.pop()
    return values


def decimal_sum(values: list[Decimal]) -> Decimal:
    if not values:
        return Decimal(0)
    with localcontext() as context:
        context.prec = max(1, max(value.adjusted() for value in values)
                           - min(value.as_tuple().exponent for value in values)
                           + len(str(len(values))) + 2)
        return sum(values, Decimal(0))
