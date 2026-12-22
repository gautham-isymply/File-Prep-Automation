"""Independently compare this collected sample's saved EXE outputs to source cells.

This is a sample evidence check, not a runtime profile or a destination contract.
It deliberately uses the inspected source ranges, not production boundary helpers.
"""
from __future__ import annotations

import argparse
import csv
import hashlib
import json
import math
from datetime import date, datetime, timedelta
from pathlib import Path

import xlrd
from openpyxl import load_workbook


def normal(value):
    if isinstance(value, datetime):
        return value.date()
    return None if value == "" else value


def equal(actual, expected):
    actual, expected = normal(actual), normal(expected)
    if type(expected) in (int, float):
        return type(actual) in (int, float) and math.isclose(actual, expected, abs_tol=1e-9)
    return actual == expected


def verify(manifest: Path, reference: Path) -> dict:
    evidence = json.loads(manifest.read_text(encoding="utf-8"))
    results = []
    for case in evidence["cases"]:
        for entry in case["reports"]:
            if entry["status"] != "PREPARED":
                continue
            profile = entry["profile"]
            report = json.loads(Path(entry["path"]).read_text(encoding="utf-8"))
            source = Path(report["input_path"])
            checked = 0
            totals = {}
            if profile == "taiwan":
                with source.open(encoding="utf-8-sig", newline="") as stream:
                    raw_rows = list(csv.DictReader(stream))
                with Path(entry["output"]).open(encoding="utf-8-sig", newline="") as stream:
                    reader = csv.DictReader(stream)
                    assert reader.fieldnames == ["Date", "Earn_Hours", "Paid_Hours", "Overtime_Hours"]
                    rows = list(reader)
                assert len(rows) == len(raw_rows) == 7
                for actual, original in zip(rows, raw_rows, strict=True):
                    assert datetime.strptime(actual["Date"], "%m/%d/%Y").date() == date.fromisoformat(original["Date"])
                    for name in ("Earn_Hours", "Paid_Hours", "Overtime_Hours"):
                        assert math.isclose(float(actual[name]), float(original[name]), abs_tol=1e-10)
                        totals[name] = totals.get(name, 0) + float(original[name])
                    checked += 4
                assert report["diagnostics"]["date_continuity"]["missing_dates"] == []
                results.append({"profile": profile, "output": entry["output"], "checked_cells": checked,
                                "independent_totals": totals})
                continue
            output = load_workbook(entry["output"], data_only=True)
            if profile == "fagl":
                accepted = load_workbook(reference, data_only=True)
                assert output.sheetnames == accepted.sheetnames == ["3600", "5600", "7600"]
                for sheet in output:
                    other = accepted[sheet.title]
                    assert (sheet.max_row, sheet.max_column) == (other.max_row, other.max_column)
                    for row, old in zip(sheet, other, strict=True):
                        for cell, original in zip(row, old, strict=True):
                            assert equal(cell.value, original.value), (profile, sheet.title, cell.coordinate)
                            assert cell.data_type == original.data_type
                            assert cell.number_format == original.number_format
                            checked += 1
                accepted.close()
            elif profile == "reno":
                raw = load_workbook(source, data_only=True)
                assert output.active.max_row == 8 and output.active.max_column == 8
                current_layout = "reno_output_gate" in report["diagnostics"]
                plant, company = (3601, 3600) if current_layout else ("3601", "3600")
                if current_layout:
                    assert report["diagnostics"]["reno_output_gate"] == "PASS"
                    assert output.active["F2"].number_format == r"yyyy\-mm\-dd;@"
                amounts = []
                for offset, (sheet, col, last) in enumerate([
                    ("2026  wk34", col, 9) for col in range(3, 9)
                ] + [("2026  wk35", 2, 10)]):
                    expected_day = date(2026, 8, 16) + timedelta(days=offset)
                    assert datetime.strptime(raw[sheet].cell(1, col).value, "%m/%d/%Y").date() == expected_day
                    total = sum(float(str(raw[sheet].cell(row, col).value).replace(",", "."))
                                for row in range(3, last + 1))
                    expected = ["PAC", plant, "Reno, NV", "PDU", company, expected_day, total, 0]
                    actual = [cell.value for cell in output.active[offset + 2]]
                    assert all(equal(a, e) for a, e in zip(actual, expected, strict=True))
                    provenance = report["diagnostics"]["source_days"][offset]
                    assert (provenance["sheet"], provenance["column"], provenance["observations"]) == (sheet, col, last - 2)
                    amounts.append(total)
                    checked += 8
                assert amounts == [0, 27, 37.5, 36, 36, 24, 18]
                assert sum(amounts) == report["diagnostics"]["weekly_paid_hours"] == 178.5
                totals = {"paid": sum(amounts), "ot": 0}
                raw.close()
            elif profile == "jz":
                raw = load_workbook(source, data_only=True)
                matrix = raw["Markup Calc - Payroll In 2026"]
                cols = [cell.column for cell in matrix[7] if cell.value == 46]
                assert len(cols) == 1
                paid, ot = [], []
                for outrow, srcrow in enumerate([9, 13, 17, 21, 25], 2):
                    p, o = matrix.cell(srcrow, cols[0]).value, matrix.cell(srcrow + 1, cols[0]).value
                    assert equal(output.active.cell(outrow, 7).value, p)
                    assert equal(output.active.cell(outrow, 8).value, o)
                    assert normal(output.active.cell(outrow, 6).value) == date(2026, 11, 15)
                    paid.append(p)
                    ot.append(o)
                    checked += 3
                totals = {"paid": sum(paid), "ot": sum(ot)}
                assert math.isclose(totals["paid"], 18717.99) and totals["ot"] == 69
                raw.close()
            else:
                if profile == "gbr":
                    with source.open(encoding="utf-8-sig", newline="") as stream:
                        values = list(csv.reader(stream))
                    headers, rows = values[0], values[1:]
                    dates = {"<DATEIN>": "%d/%m/%Y", "<DATEOUT>": "%d/%m/%Y"}
                    numeric = {"<REGHOURS>", "<O1HOURS>", "<O2HOURS>"}
                elif profile == "sgp":
                    raw = xlrd.open_workbook(str(source))
                    sheet = raw.sheet_by_index(0)
                    headers = sheet.row_values(0)
                    rows = []
                    for i in range(1, sheet.nrows):
                        row = []
                        for cell in sheet.row(i):
                            value = cell.value
                            if cell.ctype == xlrd.XL_CELL_DATE:
                                parsed = xlrd.xldate_as_datetime(value, raw.datemode)
                                value = parsed.time() if value < 1 else parsed.date()
                            row.append(value)
                        rows.append(row)
                    headers = ["DAYFORCEUC1" if h == "Dayforce UC1" else h for h in headers]
                    dates, numeric = {"DATE": "%Y%m%d"}, {"NORM", "OT"}
                    raw.release_resources()
                else:
                    raw = load_workbook(source, data_only=True)
                    core = profile == "cbg_core"
                    sheet = raw["Starline Core2" if core else "Starline SSI 1422"]
                    header, start, end = (12, 13, 427) if core else (17, 18, 25)
                    headers = [cell.value for cell in sheet[header]]
                    keep = [i for i, h in enumerate(headers) if h not in (None, "", "Shift")]
                    rows = [[row[i].value for i in keep] for row in sheet.iter_rows(min_row=start, max_row=end)]
                    headers = [headers[i] for i in keep]
                    dates = {"Pay Period End Date" if core else "W/E Date": "%m/%d/%Y"}
                    numeric = {"Pay Rate", "Hours/Units"} if core else {"BRD", "Straight Hrs", "Overtime Hrs"}
                    raw.close()
                detail = output[report["diagnostics"]["output_sheet"]] if profile.startswith("cbg_") else output.active
                actual_rows = list(detail.values)
                assert list(actual_rows[0]) == headers, profile
                assert len(actual_rows) - 1 == len(rows) == entry["rows_out"]
                for index, (actual, original) in enumerate(zip(actual_rows[1:], rows, strict=True), 2):
                    for name, value, expected in zip(headers, actual, original, strict=True):
                        expected = normal(expected)
                        if expected is not None and name in dates and not isinstance(expected, date):
                            expected = datetime.strptime(str(expected).removesuffix(".0"), dates[name]).date()
                        elif expected is not None and name in numeric:
                            if profile == "gbr" and ":" in str(expected):
                                parts = list(map(float, str(expected).split(":")))
                                expected = parts[0] + parts[1] / 60 + (parts[2] / 3600 if len(parts) == 3 else 0)
                            else:
                                expected = float(expected)
                        assert equal(value, expected), (profile, index, name)
                        checked += 1
                if profile.startswith("cbg_"):
                    assert output.sheetnames == ["Core", "Starline SSI"]
                    selected = []
                    for row in actual_rows[1:]:
                        record = dict(zip(headers, row))
                        dt = normal(record[next(iter(dates))])
                        if not date(2026, 11, 22) <= dt <= date(2026, 11, 28):
                            continue
                        if profile == "cbg_core" and record["Department"] in {
                            "BUSWAY FITTINGS", "BUSWAY STRAIGHTS", "BWP", "SMALL PARTS ASSEMBLY"
                        }:
                            selected.append(record)
                        if profile == "cbg_starline" and str(record["Charge Code"]) in {
                            "1000", "1025", "1050", "1075", "1300", "1330"
                        }:
                            selected.append(record)
                    totals = ({"core_reg_hours": sum(r["Hours/Units"] for r in selected if r["Pay Code"] == "REG"),
                               "core_ot_hours": sum(r["Hours/Units"] for r in selected if r["Pay Code"] == "OT")}
                              if profile == "cbg_core" else
                              {"starline_straight_hours_filtered": sum(r["Straight Hrs"] for r in selected),
                               "starline_overtime_hours_filtered": sum(r["Overtime Hrs"] for r in selected)})
                    metrics = report["diagnostics"]["filtered_reconciliation_metrics"]
                    assert all(math.isclose(value, metrics[name]["total"], abs_tol=1e-8)
                               for name, value in totals.items())
            output.close()
            results.append({"profile": profile, "output": entry["output"], "checked_cells": checked,
                            "independent_totals": totals})
    assert {r["profile"] for r in results} == {"sgp", "gbr", "cbg_core", "cbg_starline", "jz", "fagl", "reno", "taiwan"}
    for source, digest in evidence["source_hashes"].items():
        assert hashlib.sha256(Path(source).read_bytes()).hexdigest() == digest
    result = {"checks": results, "all_source_hashes_unchanged": True,
              "scope": "local sample cells; no destination certification"}
    target = manifest.with_name("saved_output_verification.json")
    target.write_text(json.dumps(result, indent=2), encoding="utf-8")
    return result


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("verification", type=Path)
    parser.add_argument("accepted_fagl", type=Path)
    args = parser.parse_args()
    print(json.dumps(verify(args.verification, args.accepted_fagl)))
