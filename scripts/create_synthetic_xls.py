"""Regenerate the nonpersonal BIFF fixture with `uv run --with xlwt ...`."""
from datetime import datetime
from pathlib import Path

import xlwt

root = Path(__file__).resolve().parents[1] / "tests/fixtures"
root.mkdir(exist_ok=True)
book = xlwt.Workbook()
sheet = book.add_sheet("Attendance")
for index, value in enumerate(["DATE", "NORM", "OT", "Dayforce UC1"]):
    sheet.write(0, index, value)
date_style = xlwt.easyxf("pattern: pattern solid, fore_colour light_yellow;", num_format_str="YYYYMMDD")
sheet.write(1, 0, datetime(2026, 1, 10), date_style)
for index, value in enumerate([8.5, 2, "1000"], 1):
    sheet.write(1, index, value)
for index, value in enumerate([20260109, 8, 1, "1000"]):
    sheet.write(2, index, value)
types = book.add_sheet("Types")
types.write(0, 0, "Synthetic types")
types.write(1, 1, True)
types.write(2, 1, datetime(2026, 1, 10), xlwt.easyxf(num_format_str="yyyy-mm-dd"))
types.write(3, 1, 0.5, xlwt.easyxf(num_format_str="hh:mm"))
book.save(str(root / "synthetic_sgp.xls"))
print("Created tests/fixtures/synthetic_sgp.xls with synthetic values only.")
