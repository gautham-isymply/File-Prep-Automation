"""Revenue month selection, exact CSV values and fail-closed checks."""
import csv
from datetime import date
from xml.etree import ElementTree
from zipfile import ZipFile

import pytest
from openpyxl import Workbook
from typer.testing import CliRunner

from factoryprep.cli import app
from factoryprep.config import load_profile
from factoryprep.engine import run
from factoryprep.io import write_prepared
from factoryprep.safety import file_hash

SPEC = load_profile("zpe_revenue")
HEADERS = SPEC["source_headers"]


def _workbook(path, entries, *, headers=HEADERS, ambiguous=False, hidden="AG"):
    book = Workbook()
    book.active.append(["Pivot summary"])
    sheet = book.create_sheet("DPC DSR Revenue YTD")
    sheet.append(headers)
    sheet.column_dimensions[hidden].hidden = True
    for number, fields in enumerate(entries, 1):
        row = {
            "Billing Document": f"{number:06d}", "Sales Document": f"{number:08d}",
            "Billing Doc Date": date(2026, 9, 1), "Profit Center": "Products",
            "Company": "ZPE USA", "Line of Business": "Ent dist",
            "Sales Order Type": "External Revenue", "ZBURegion/Territory": "NAR",
            "Sales Group": "US Ent.", "Sale Quantity": 1, "Gross Revenue": 1, "Net Revenue": 1,
        }
        row.update(fields)
        sheet.append([row.get(column) for column in headers])
    if ambiguous:
        book.copy_worksheet(sheet)
    book.save(path)
    book.close()


def _csv_records(path):
    with path.open(encoding="utf-8-sig", newline="") as stream:
        reader = csv.DictReader(stream, strict=True)
        assert reader.fieldnames == HEADERS
        return list(reader)


def test_normal_cli_with_month_scope_and_zero_gross(tmp_path):
    source, output = tmp_path / "source.xlsx", tmp_path / "ZPE Revenue Load.csv"
    name = 'Customer, "Inc."\nSecond line'
    _workbook(source, [
        {"Billing Doc Date": date(2025, 9, 30)},
        {"Gross Revenue": 1000.1, "Net Revenue": 900, "Sale Quantity": 2, "Sold to Name": name},
        {"Gross Revenue": 0, "Net Revenue": 7},
        {"Billing Doc Date": date(2026, 9, 30), "Gross Revenue": -10, "Net Revenue": -8,
         "Profit Center": "Service", "Line of Business": "Hyperscale"},
        {"Billing Doc Date": date(2026, 10, 1)},
    ])
    before = file_hash(source)
    runner = CliRunner()
    args = ["-p", "auto", "-i", str(source), "--month", "202609", "--fiscper", "2026008"]
    validated = runner.invoke(app, ["validate", *args, "--output", str(output)])
    assert validated.exit_code == 0, validated.output
    assert "Saved CSV verification: pending" in validated.output
    assert not output.exists()
    prepared = runner.invoke(app, ["prepare", *args, "-o", str(output)])
    assert prepared.exit_code == 0, prepared.output
    assert "Nonzero gross | 2 rows | Gross 990.10000 | Net 892.00000 | Quantity 3" in prepared.output
    assert file_hash(source) == before
    rows = _csv_records(output)
    assert [row["Billing Document"] for row in rows] == ["000002", "000003", "000004"]
    assert [row["Billing Doc Date"] for row in rows] == ["20260901", "20260901", "20260930"]
    assert [row["Gross Revenue"] for row in rows] == ["1000.10000", "0.00000", "-10.00000"]
    assert rows[0]["Sold to Name"] == name
    assert {row["Segment"] for row in rows} == {"ZPE"}
    report = run("zpe_revenue", source, output, month="202609", validate_only=True,
                 fiscper="2026008")
    audited = report.diagnostics
    assert audited["fiscper"] == "2026008"
    assert audited["csv_totals"]["all"] == {
        "rows": 3, "gross": "990.10000", "net": "899.00000", "quantity": "4",
    }
    assert [row["gross"] for row in audited["eligible_groups"]["Profit Center"]] == [
        "1000.10000", "-10.00000",
    ]
    assert [row["row"] for row in audited["excluded_rows"]] == [2, 6]
    assert audited["hidden_source_columns"] == [(33, 33)]
    assert any(issue.code == "REVENUE_HIDDEN_COLUMNS" for issue in report.issues)


def test_hidden_column_outside_layout_blocks_publication(tmp_path):
    source, output = tmp_path / "source.xlsx", tmp_path / "revenue.csv"
    _workbook(source, [{}], hidden="AK")

    result = run("zpe_revenue", source, output, month="202609")

    assert result.status == "FAILED"
    assert any(issue.code == "REVENUE_EXTRA_DATA" for issue in result.issues)
    assert not output.exists()


@pytest.mark.parametrize("month", ["202605", "202609"])
def test_rewrite_only_confirmed_deferred_documents(tmp_path, month):
    source, output = tmp_path / "source.xlsx", tmp_path / "prepared.csv"
    day = date(int(month[:4]), int(month[4:]), 1)
    markers = SPEC["deferred_markers"]
    _workbook(source, [
        {"Billing Document": marker, "Sales Document": marker, "Billing Doc Date": day,
         "Profit Center": "Deferred Revenue", "Line of Business": "Deferred Revenue"}
        for marker in markers
    ])
    report = run("zpe_revenue", source, output, month=month)
    assert report.status == "PREPARED", report.issues
    records = _csv_records(output)
    assert [row["Billing Document"] for row in records] == list(markers)
    assert [row["Sales Document"] for row in records] == [
        f"MTD Def. Rev. {code} {month[:4]}.{month[4:]}" for code in markers.values()
    ]
    assert len(report.diagnostics["deferred_rewrites"]) == 3
    assert report.diagnostics["external_checks"]["full"]["missing"][-1] == "confirmed FISCPER"


def test_rounding_ties_and_audited_scope_change(tmp_path):
    source, output = tmp_path / "source.xlsx", tmp_path / "prepared.csv"
    _workbook(source, [
        {"Gross Revenue": 1.234565, "Net Revenue": -1.234565},
        {"Gross Revenue": -0.000004, "Net Revenue": 3.000005},
    ])
    report = run("zpe_revenue", source, output, month="202609")
    assert report.status == "PREPARED", report.issues
    assert [(row["Gross Revenue"], row["Net Revenue"]) for row in _csv_records(output)] == [
        ("1.23457", "-1.23457"), ("0.00000", "3.00001"),
    ]
    assert report.diagnostics["gross_scope_changes"] == [3]
    assert len(report.diagnostics["rounding"]["changes"]) == 4
    assert report.diagnostics["csv_totals"]["zero_gross"]["net"] == "3.00001"


@pytest.mark.parametrize(("changes", "code"), [
    ({"Billing Doc Date": "09/01/2026"}, "REVENUE_INVALID_DATE"),
    ({"Billing Doc Date": "10/01/2026"}, "REVENUE_INVALID_DATE"),
    ({"Sales Order Type": "External revenue"}, "REVENUE_EXACT_VALUE"),
    ({"Profit Center": "Products "}, "REVENUE_EXACT_VALUE"),
    ({"Line of Business": "Ent Dist"}, "REVENUE_EXACT_VALUE"),
    ({"Company": ""}, "REVENUE_EXACT_VALUE"),
    ({"Segment": "DAT"}, "REVENUE_SEGMENT_CONFLICT"),
    ({"Sales Document": "MTD CM back out"}, "REVENUE_DEFERRED_CONFLICT"),
    ({"Billing Document": "MTD CM back out", "Sales Document": "0000000123",
      "Profit Center": "Deferred Revenue", "Line of Business": "Deferred Revenue"},
     "REVENUE_DEFERRED_CONFLICT"),
    ({"Gross Revenue": "=1+2"}, "REVENUE_INVALID_CELL"),
])
def test_bad_detail_blocks_publication(tmp_path, changes, code):
    source, output = tmp_path / "source.xlsx", tmp_path / "prepared.csv"
    _workbook(source, [{}, changes])
    report = run("zpe_revenue", source, output, month="202609", strict=False)
    assert report.status == "FAILED"
    assert any(issue.code == code for issue in report.issues)
    assert not output.exists()


def test_read_cached_formula_without_recalculation(tmp_path):
    workbook, source, output = (tmp_path / name for name in ("uncached.xlsx", "cached.xlsx", "out.csv"))
    stored_value = "9007199254740993.123455"
    _workbook(workbook, [{"Gross Revenue": f"={stored_value}"}])
    with ZipFile(workbook) as before, ZipFile(source, "w") as after:
        for name in before.namelist():
            content = before.read(name)
            if name == "xl/worksheets/sheet2.xml":
                root = ElementTree.fromstring(content)
                value = root.find(".//{*}c[@r='AH2']/{*}v")
                assert value is not None and value.text is None
                value.text = stored_value
                content = ElementTree.tostring(root)
            after.writestr(name, content)
    report = run("zpe_revenue", source, output, month="202609")
    assert report.status == "PREPARED", report.issues
    assert _csv_records(output)[0]["Gross Revenue"] == "9007199254740993.12346"
    assert report.diagnostics["source_totals"]["all"]["gross"] == stored_value


def test_period_and_positional_sheet_gates(tmp_path):
    source, output = tmp_path / "source.xlsx", tmp_path / "prepared.csv"
    _workbook(source, [{}], ambiguous=True)
    with pytest.raises(ValueError, match="requires --month"):
        run("zpe_revenue", source, output)
    with pytest.raises(ValueError, match="YYYYMM"):
        run("zpe_revenue", source, output, month="202613")
    assert run("zpe_revenue", source, output, month="202609").status == "FAILED"
    _workbook(source, [{}], headers=[*HEADERS[:32], "Unknown", *HEADERS[32:]])
    assert run("zpe_revenue", source, output, month="202609").status == "FAILED"
    _workbook(source, [{"Billing Doc Date": date(2026, 8, 31)}])
    assert run("zpe_revenue", source, output, month="202609").status == "FAILED"
    assert not output.exists()


def test_saved_verification_rejects_offsetting_cell_changes(tmp_path, monkeypatch):
    source, output = tmp_path / "source.xlsx", tmp_path / "prepared.csv"
    _workbook(source, [{"Gross Revenue": 5}, {"Gross Revenue": 3}])

    def corrupt(prepared, path, *args, **kwargs):
        write_prepared(prepared, path, *args, **kwargs)
        content = path.read_bytes()
        path.write_bytes(content.replace(b",5.00000,", b",4.00000,")
                         .replace(b",3.00000,", b",4.00000,"))

    monkeypatch.setattr("factoryprep.engine.write_prepared", corrupt)
    report = run("zpe_revenue", source, output, month="202609")
    assert report.status == "FAILED"
    assert any("differs at row 2" in issue.message for issue in report.issues)
    assert not output.exists()
