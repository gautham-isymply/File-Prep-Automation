"""Compare published files with the weekly manual and independently read source data."""

import csv
import json
import os
import shutil
import subprocess
import sys
from contextlib import closing
from datetime import datetime, timedelta
from decimal import Decimal
from functools import cache
from hashlib import sha256
from pathlib import Path

import pytest
import xlrd
from openpyxl import load_workbook

ROOT = Path(__file__).resolve().parents[1]
SAMPLES = {
    "cbg": "Legrand Starline Invoice #1422 WE 11282026.xlsx",
    "ccb": "2026 DSR Time Data v2.xlsx",
    "gbr": "export-WorkSegments-Weekly Hours.csv",
    "jz": "Labor  In Plant Support 2026 WK 46.xlsx",
    "reno": "Temps-timecards-241122.xlsx",
    "sgp": "Attendance 23 - 29 Nov 2026.xls",
    "taiwan": "Production Hours Update - 20261108.csv",
}
WEEKLY_CODES = {"1000", "1025", "1050", "1075", "1300", "1320", "1330", "1340", "1350"}


def digest(path):
    return sha256(path.read_bytes()).hexdigest()


def cli(*args, code=0):
    result = subprocess.run(
        [sys.executable, str(ROOT / "main.py"), *map(str, args)],
        cwd=ROOT, stdin=subprocess.DEVNULL, capture_output=True, text=True,
        encoding="utf-8", errors="replace", timeout=180, check=False,
    )
    assert result.returncode == code, result.stdout + result.stderr


def read_report(path):
    return json.loads(path.read_text(encoding="utf-8"))


@pytest.fixture(scope="module")
def run_sample(tmp_path_factory):
    if os.getenv("FACTORYPREP_MANUAL_SAMPLES") != "1":
        pytest.skip("set FACTORYPREP_MANUAL_SAMPLES=1 to audit the local data/file samples")

    @cache
    def run(case):
        source = ROOT / "data" / "file" / case / SAMPLES[case]
        assert source.is_file(), f"Missing local manual audit sample: {source}"
        before = digest(source)
        work = tmp_path_factory.mktemp(case)
        staged = Path(shutil.copy2(source, work / source.name))
        try:
            cli("drop", staged, code=2 if case == "ccb" else 0)
        finally:
            assert digest(source) == digest(staged) == before

        results = [read_report(path) for path in work.rglob("*_quality.json")]
        expected_profiles = ["cbg_core", "cbg_starline"] if case == "cbg" else [case]
        assert sorted(report["profile"] for report in results) == expected_profiles
        for report in results:
            assert report["diagnostics"]["source_sha256"] == before
            assert report["status"] == ("FAILED" if case == "ccb" else "PREPARED")
            if case != "ccb":
                assert report["summary"]["errors"] == report["summary"]["warnings"] == 0
        return source, work, {report["profile"]: report for report in results}

    return run


def assert_saved_rows(sheet, expected_rows, formats=None):
    formats = formats or {}
    headers = expected_rows[0]
    for row_number, (saved, expected) in enumerate(zip(sheet.rows, expected_rows, strict=True), 1):
        for column, cell, value in zip(headers, saved, expected, strict=True):
            location = (sheet.title, row_number, column)
            assert cell.data_type not in {"f", "e"}, location
            if type(value) in (float, int):
                assert cell.data_type == "n", location
                assert cell.value == pytest.approx(value, rel=0, abs=1e-9), location
            else:
                assert cell.value == value, location
            if row_number > 1 and value is not None and column in formats:
                assert (cell.data_type, cell.number_format) == formats[column], location


def assert_metric(report, metric, values):
    saved = report["diagnostics"]["filtered_reconciliation_metrics"][metric]
    assert saved["rows"] == len(values), metric
    assert saved["total"] == pytest.approx(sum(values), rel=0, abs=1e-6), metric


def csv_rows(path):
    with path.open(encoding="utf-8-sig", newline="") as stream:
        return list(csv.reader(stream))


def test_gbr_saved_dmy_duration_numbers_and_weekly_totals(run_sample):
    source, _, reports = run_sample("gbr")
    report = reports["gbr"]
    headers, *raw_rows = csv_rows(source)
    date_fields = ("<DATEIN>", "<DATEOUT>")
    hour_fields = ("<REGHOURS>", "<O1HOURS>", "<O2HOURS>")
    formats = dict.fromkeys(date_fields, ("d", "yyyymmdd"))
    formats.update(dict.fromkeys(hour_fields, ("n", "0.00")))
    rows, selected = [], []
    for line in raw_rows:
        row = dict(zip(headers, (value or None for value in line), strict=True))
        for field in date_fields:
            row[field] = datetime.strptime(row[field], "%d/%m/%Y") if row[field] else None
        for field in hour_fields:
            as_clock = datetime.strptime(row[field], "%H:%M")
            row[field] = (60 * as_clock.hour + as_clock.minute) / 60
        if (row["<DEPARTMENT>"] in WEEKLY_CODES
                and (row["<JOBCODEDESC>"] or "").upper() not in {"PTO", "PARENTAL LEAVE", "UNPAID TIME"}
                and datetime(2026, 11, 29) <= row["<DATEIN>"] <= datetime(2026, 12, 5)):
            selected.append(row)
        rows.append(row)

    assert len(rows) == report["rows_out"] == 587
    inactive = [row for row in rows if row["<DATEOUT>"] is None]
    assert len(inactive) == 2 and all(not row[key] for row in inactive for key in hour_fields)
    with closing(load_workbook(report["output_path"], read_only=True)) as book:
        assert book.sheetnames == ["GBR"]
        assert_saved_rows(book["GBR"], [headers, *(tuple(row.values()) for row in rows)], formats)
    for metric, field in zip(("paid", "ot1", "ot2"), hour_fields, strict=True):
        assert_metric(report, f"{metric}_hours_filtered", [row[field] for row in selected])


def sgp_source(path):
    with xlrd.open_workbook(str(path)) as book:
        sheet = book.sheet_by_index(0)
        headers = ["DAYFORCEUC1" if h == "Dayforce UC1" else h for h in sheet.row_values(0)]
        keep = [i for i, h in enumerate(headers) if h not in {
            "SCHEDULED START TIME", "SCHEDULED END TIME",
        }]
        rows = []
        for index in range(1, sheet.nrows):
            row = []
            for i in keep:
                cell = sheet.cell(index, i)
                value = cell.value
                if cell.ctype == xlrd.XL_CELL_DATE:
                    decoded = xlrd.xldate_as_datetime(value, book.datemode)
                    value = decoded.time() if value < 1 else decoded
                row.append(None if value == "" else value)
            rows.append(tuple(row))
    return [headers[i] for i in keep], rows


def test_sgp_saved_calendar_dates_and_all_detail_rows(run_sample):
    source, _, reports = run_sample("sgp")
    report = reports["sgp"]
    headers, rows = sgp_source(source)
    assert len(rows) == report["rows_out"] == 348
    assert report["diagnostics"]["reconciliation_period"] == {
        "start": "2026-11-22", "end": "2026-11-28",
    }
    with closing(load_workbook(report["output_path"], read_only=True)) as book:
        assert book.sheetnames == ["SGP"]
        assert_saved_rows(book["SGP"], [headers, *rows], {"DATE": ("d", "yyyymmdd")})


def test_sgp_manual_reconciliation_on_labeled_dayforce_codes(run_sample):
    source, _, reports = run_sample("sgp")
    report = reports["sgp"]
    headers, rows = sgp_source(source)
    source_rows = [dict(zip(headers, row, strict=True)) for row in rows]
    expected = [row for row in source_rows
                if row["DAYFORCEUC1"].partition(" - ")[0] in WEEKLY_CODES
                and datetime(2026, 11, 22) <= row["DATE"] <= datetime(2026, 11, 28)]
    assert (len(expected), sum(row["NORM"] or 0 for row in expected),
            sum(row["OT"] or 0 for row in expected)) == (209, 1272, 355)
    metrics = report["diagnostics"]["filtered_reconciliation_metrics"]
    for metric, field in (("paid", "NORM"), ("ot", "OT")):
        name = f"{metric}_hours_selected_dayforceuc1"
        assert_metric(report, name, [row[field] or 0 for row in expected])
        assert metrics[name]["blank_rows"] == sum(row[field] is None for row in expected) == 32


@pytest.mark.parametrize("profile,source_sheet,output_sheet,header,end,date_field,numeric,formats", [
    ("cbg_core", "Starline Core2", "Core", 12, 427, "Pay Period End Date",
     {"Pay Rate", "Hours/Units"}, {}),
    ("cbg_starline", "Starline SSI 1422", "Starline SSI", 17, 25, "W/E Date",
     {"BRD", "Straight Hrs", "Overtime Hrs"}, {"W/E Date": ("d", "m/d/yyyy"), "BRD": ("n", "0.00")}),
])
def test_cbg_retained_invoice_cells_and_reconciliation(
    run_sample, profile, source_sheet, output_sheet, header, end, date_field, numeric, formats,
):
    source, _, reports = run_sample("cbg")
    report = reports[profile]
    with closing(load_workbook(source, read_only=True, data_only=True)) as raw:
        fields, *detail = raw[source_sheet].iter_rows(min_row=header, max_row=end, values_only=True)
    keep = [index for index, field in enumerate(fields) if field not in (None, "", "Shift")]
    headers = [fields[index] for index in keep]
    rows = []
    for line in detail:
        row = {fields[i]: None if line[i] == "" else line[i] for i in keep}
        if isinstance(row[date_field], str):
            row[date_field] = datetime.strptime(row[date_field], "%m/%d/%Y")
        for field in numeric:
            row[field] = float(row[field])
        rows.append(row)

    weekly = [r for r in rows if datetime(2026, 11, 22) <= r[date_field] <= datetime(2026, 11, 28)]
    if profile == "cbg_core":
        depts = {"BUSWAY FITTINGS", "BUSWAY STRAIGHTS", "BWP", "SMALL PARTS ASSEMBLY"}
        metrics = [
            ("core_reg_hours", "Core regular hours", [r["Hours/Units"] for r in weekly
             if r["Department"] in depts and r["Pay Code"] == "REG"]),
            ("core_ot_hours", "Core overtime hours", [r["Hours/Units"] for r in weekly
             if r["Department"] in depts and r["Pay Code"] == "OT"]),
        ]
    else:
        codes = {"1000", "1025", "1050", "1075", "1300", "1330"}
        selected = [r for r in weekly if str(r["Charge Code"]) in codes]
        metrics = [
            ("starline_straight_hours_filtered", "SSI straight hours",
             [r["Straight Hrs"] for r in selected]),
            ("starline_overtime_hours_filtered", "SSI overtime hours",
             [r["Overtime Hrs"] for r in selected]),
        ]
    assert len(rows) == report["rows_out"] == end - header
    with closing(load_workbook(report["output_path"], read_only=True)) as book:
        assert book.sheetnames == [output_sheet, "Validation"]
        assert_saved_rows(book[output_sheet], [headers, *(tuple(r.values()) for r in rows)], formats)
        validation = {row[0]: row[1:4] for row in book["Validation"].values if row[0] is not None}
        for metric, label, values in metrics:
            assert_metric(report, metric, values)
            total, count, status = validation[label]
            assert total == pytest.approx(sum(values))
            assert (count, status) == (len(values), "CALCULATED")


def test_cbg_combined_weekly_paid_and_ot(run_sample):
    _, work, _ = run_sample("cbg")
    core, = work.rglob("*_cbg_core_prepared_quality.json")
    starline, = work.rglob("*_cbg_starline_prepared_quality.json")
    output = work / "combined.json"
    cli("reconcile", "--group", "cbg", "--component", core, "--component", starline,
        "--output", output)
    combined = read_report(output)
    assert (combined["paid_hours"], combined["ot_hours"]) == pytest.approx((1949.28, 42.36))


def test_cbg_core_manual_pay_rate_number_display(run_sample):
    _, _, reports = run_sample("cbg")
    with closing(load_workbook(reports["cbg_core"]["output_path"], read_only=True)) as book:
        headers, *rows = book["Core"].rows
        index = [field.value for field in headers].index("Pay Rate")
        formats = {(row[index].data_type, row[index].number_format) for row in rows}
    assert formats == {("n", "0.00")}


def test_ccb_approved_correction_does_not_publish_inconsistent_source(run_sample):
    source, work, reports = run_sample("ccb")
    report = reports["ccb"]
    assert report["output_path"] is None
    assert list(work.rglob("*_prepared.xlsx")) == []
    assert report["rows_out"] == 2622
    with closing(load_workbook(source, read_only=True, data_only=True)) as book:
        sheet = book["CCB 2026 Temp Data"]
        header = next(sheet.values)
        correction = next(sheet.iter_rows(min_row=66, max_row=66, values_only=True))
        inconsistent = next(sheet.iter_rows(min_row=2244, max_row=2244, values_only=True))
    assert correction[header.index("Sum of Reg Hr")] == 65.75
    fields = dict(zip(header, inconsistent, strict=True))
    total = fields["Sum of Total Hr"]
    parts = sum(fields[field] for field in ("Sum of Reg Hr", "Sum of OT1.5 Hr", "Sum of OT2 Hr"))
    assert (total, parts) == pytest.approx((73.0534, 73.5934))
    applied, = [issue for issue in report["issues"] if issue["code"] == "APPROVED_CORRECTION"]
    assert (applied["row"], applied["column"]) == (66, "Sum of Reg Hr")
    assert "from 65.75 to 75.75" in applied["message"]
    warning, = [issue for issue in report["issues"] if issue["severity"] in {"WARNING", "ERROR"}]
    assert (warning["severity"], warning["code"], warning["row"]) == ("WARNING", "TOTAL_MISMATCH", 2244)
    assert "Notes" not in report["columns_out"]


def test_reno_saved_daily_sums_and_template_fields(run_sample):
    source, _, reports = run_sample("reno")
    report = reports["reno"]
    expected = [["Segment", "Plant", "Plant name", "Profitcenter", "Companycode", "Date",
                 "Paid Hours", "OT Hours"]]
    ranges = [("2026  wk34", column, 9) for column in range(3, 9)] + [("2026  wk35", 2, 10)]
    with closing(load_workbook(source, read_only=True, data_only=True)) as book:
        for offset, (sheet, column, last_row) in enumerate(ranges):
            cells = list(book[sheet].iter_rows(min_col=column, max_col=column, max_row=last_row,
                                               values_only=True))
            date = datetime.strptime(cells[0][0], "%m/%d/%Y")
            assert date == datetime(2026, 8, 16) + timedelta(days=offset)
            hours = sum(float(str(value).replace(",", ".")) for (value,) in cells[2:])
            expected.append(["PAC", 3601, "Reno, NV", "PDU", 3600, date, hours, 0])
    with closing(load_workbook(report["output_path"], read_only=True)) as book:
        assert book.sheetnames == ["Reno"]
        assert_saved_rows(book["Reno"], expected, {"Date": ("d", r"yyyy\-mm\-dd;@")})
    assert [row[6] for row in expected[1:]] == [0, 27, 37.5, 36, 36, 24, 18]
    assert report["diagnostics"]["weekly_paid_hours"] == 178.5


def test_jz_saved_five_template_rows_with_paid_and_ot_kept_separate(run_sample):
    source, _, reports = run_sample("jz")
    report = reports["jz"]
    expected = [["Segment", "Plant", "Plant name", "Profitcenter", "Companycode", "Date",
                 "Paid Hours", "OT Hours"]]
    categories = [("Starline", "BUSWAY"), ("Cables", "COP"), ("Fibra", "FIB"),
                  ("Connectors", "RAC"), ("Servertech", "DAT")]
    with closing(load_workbook(source, read_only=True, data_only=True)) as book:
        matrix = book["Markup Calc - Payroll In 2026"]
        week_column, = [c.column for c in matrix[7] if c.value == 46]
        for row, (category, profit) in zip((9, 13, 17, 21, 25), categories, strict=True):
            assert matrix[f"A{row}"].value == f"Direct hours ({category})"
            assert matrix[f"A{row + 1}"].value == "OT"
            segment, plant = ("BUS", 3618) if profit == "BUSWAY" else ("DAT", 3614)
            expected.append([segment, plant, f"Santa Teresa, NM ({segment})", profit, 3600,
                             datetime(2026, 11, 15), matrix.cell(row, week_column).value,
                             matrix.cell(row + 1, week_column).value])
    with closing(load_workbook(report["output_path"], read_only=True)) as book:
        assert book.sheetnames == ["JZ"]
        assert_saved_rows(book["JZ"], expected, {"Date": ("d", r"yyyy\-mm\-dd;@")})
    assert report["diagnostics"]["paid_total"] == pytest.approx(18717.99)
    assert report["diagnostics"]["ot_total"] == 69


def test_taiwan_csv_dates_and_measure_values_match_source(run_sample):
    source, _, reports = run_sample("taiwan")
    report = reports["taiwan"]
    source_header, *raw = csv_rows(source)
    header, *saved = csv_rows(Path(report["output_path"]))
    assert source_header == header == ["Date", "Earn_Hours", "Paid_Hours", "Overtime_Hours"]
    assert len(raw) == len(saved) == 7
    for (original_date, *original_hours), (date, *hours) in zip(raw, saved, strict=True):
        assert datetime.strptime(date, "%m/%d/%Y") == datetime.fromisoformat(original_date)
        assert list(map(Decimal, hours)) == list(map(Decimal, original_hours))
        assert all(Decimal(value) >= 0 for value in hours)
    assert [row[0] for row in saved] == [f"12/{day:02}/2026" for day in (8, 7, 5, 4, 3, 2, 1)]
    assert report["diagnostics"]["date_continuity"]["missing_dates"] == []


def test_dayforce_synthetic_saved_month_and_combined_week(
    workbook_factory, refresh_evidence, tmp_path,
):
    headers = ["Cost_Center", "Pay_Date", "Location", "Pay_Category", "Normal"]
    yesterday, sunday, saturday = (datetime(2026, 3, day) for day in (7, 8, 14))
    reports = []
    cases = [
        ("dayforce_ccb", "Dayforce_CCB", "1000 > Direct Labor", "DPC CCB", 8, 1.25),
        ("dayforce_non_ccb", "Dayforce_Non_CCB", "1025 > Plugs", "DPC BUS", 7, 2.5),
    ]
    for profile, sheet, cost, location, regular, overtime in cases:
        detail = [[cost, sunday, location, "Reg", regular],
                  [cost, saturday, location, "OT 1.5", overtime],
                  [cost, yesterday, location, "Reg", 99],
                  [cost, saturday, "OTHER", "Reg", 50],
                  [cost, saturday, location, "OT 2", 11]]
        receiving = ["3600172100 > Receiving Farmingdale", saturday, location, "Reg", 15]
        source = workbook_factory(profile, headers, [*detail, receiving])
        before = digest(source)
        output = tmp_path / f"{profile}_out.xlsx"
        report_path = tmp_path / f"{profile}.json"
        cli("prepare", "--profile", profile, "--input", source, "--output", output,
            "--report", report_path, "--week-ending", "2026-03-14",
            "--overrides", refresh_evidence(source))
        assert digest(source) == before
        report = read_report(report_path)
        assert report["status"] == "PREPARED"
        assert report["diagnostics"]["date_range"]["min"] == "2026-03-07"
        suffix = profile.removeprefix("dayforce_")
        assert_metric(report, f"us_{suffix}_reg_hours", [regular])
        assert_metric(report, f"us_{suffix}_ot_hours", [overtime])
        retained = detail if profile == "dayforce_ccb" else [*detail, receiving]
        with closing(load_workbook(output, read_only=True)) as book:
            assert book.sheetnames == [sheet]
            assert_saved_rows(book[sheet], [headers, *retained], {"Pay_Date": ("d", "m/d/yyyy")})
        reports.extend(["--component", report_path])
    combined = tmp_path / "us_week.json"
    cli("reconcile", "--group", "us", *reports, "--output", combined)
    result = read_report(combined)
    assert (result["paid_hours"], result["ot_hours"]) == (15, 3.75)
