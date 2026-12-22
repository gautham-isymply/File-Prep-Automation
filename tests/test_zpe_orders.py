"""ZPE Orders layout, manual literals and saved-value regression tests."""
from contextlib import closing
from datetime import date
from decimal import Decimal
from zipfile import ZipFile

import pytest
from openpyxl import Workbook, load_workbook
from typer.testing import CliRunner

from factoryprep.cli import app
from factoryprep.config import load_profile
from factoryprep.detect import detect_profile
from factoryprep.engine import run
from factoryprep.io import read_book
from factoryprep.safety import file_hash

HEADERS = load_profile("zpe_orders")["source_headers"]


def make_orders(path, entries, *, shift=False):
    book = Workbook()
    book.active.title = "TCD Orders check"
    book.active.append(["Orders", "=1+2"])
    sheet = book.create_sheet("DPC DSR Orders YTD")
    sheet.append([*HEADERS[:-1], "Unknown", "Month"] if shift else HEADERS)
    sheet.column_dimensions["AC"].hidden = True
    for index, fields in enumerate(entries, 2):
        row = dict(zip(["Sales Document", "Sales document item"], [f"SO-{index:04d}", "000010"]))
        row.update({
            "Order Input Date": date(2026, 7, 1), "Profit Center": "Products",
            "Line Of Business": "Hyperscale", "Company Code": "ZPE USA",
            "SO Type": "External Revenue", "ZRegion": "NAR", "Sales Group": "US Ent.",
            " Order Qty ": 1, "Unit price": 5, "Gross value": 5, "Currency Code": "USD",
            "Month": f"=MONTH(C{index})",
        })
        row.update(fields)
        sheet.append([row.get(column) for column in HEADERS])
        sheet.cell(index, 40).value = "EUR"
    book.save(path)


def test_orders_saved_projection_and_scoped_totals(tmp_path):
    source, target = tmp_path / "orders.xlsx", tmp_path / "ytd.xlsx"
    make_orders(source, [
        {"Order Input Date": date(2025, 12, 31)},
        {"Order Input Date": date(2026, 6, 30), " Order Qty ": 2, "Unit price": 6, "Gross value": 12},
        {" Order Qty ": 3, "Unit price": 7, "Gross value": 21},
        {"Profit Center": "Service", " Order Qty ": 4, "Unit price": "8.00123456789012345",
         "Gross value": 32},
    ])
    before = file_hash(source)
    assert detect_profile(source) == "zpe_orders"
    result = run("zpe_orders", source, target, month="202607")
    assert result.status == "PREPARED", result.issues
    assert file_hash(source) == before
    data = result.diagnostics
    assert data["hidden_source_columns"] == [(29, 29)]
    assert data["source_file"] == {
        "rows": 4, "gross_value": "70", "quantity": "10", "unit_price": "26.00123456789012345",
    }
    assert data["by_year"]["2026"]["gross_value"] == "65"
    assert data["month"]["gross_value"] == "53"
    assert data["monthly_gross"]["Profit Center"] == [
        {"value": "Products", "rows": 1, "gross_value": "21"},
        {"value": "Service", "rows": 1, "gross_value": "32"},
    ]
    assert data["monthly_gross"]["Line Of Business"][0]["gross_value"] == "53"
    assert data["saved_file"] == "matched"
    with ZipFile(target) as archive:
        xml = archive.read("xl/worksheets/sheet1.xml")
        assert b'8.00123456789012345' in xml
    with closing(load_workbook(target)) as workbook:
        sheet = workbook["YTD"]
        assert sheet.max_column == 41
        assert [cell.value for cell in sheet[1]] == HEADERS[:-1]
        assert sheet["AL2"].value == "USD" and sheet["AN2"].value == "EUR"
        assert sheet["B2"].value == "000010"
        assert sheet["C2"].number_format == "m/d/yyyy"
        assert sheet["AM5"].data_type == "n" and sheet["AM5"].number_format == "0.00"
        assert all(not column.hidden for column in sheet.column_dimensions.values())
    assert read_book(target, exact_xlsx=True).sheets[0].rows[4][38].value == Decimal("8.00123456789012345")


@pytest.mark.parametrize(("column", "value"), [
    ("SO Type", "external revenue"), ("SO Type", "External revenue "), ("SO Type", None),
    ("Profit Center", None), ("Line Of Business", "Ent Dist"),
    ("Company Code", "ZPE USA "), ("Profit Center", "SRVC-ZPE"),
])
def test_orders_checks_manual_literals_without_cleanup(tmp_path, column, value):
    source, target = tmp_path / "orders.xlsx", tmp_path / "ytd.xlsx"
    make_orders(source, [{column: value, "Sales document item": None}])
    result = run("zpe_orders", source, target, strict=False)
    assert result.status == "FAILED"
    assert not target.exists()
    assert result.diagnostics["value_mismatches"] == [
        {"column": column, "observed": value, "rows": [2]},
    ]
    assert result.diagnostics["duplicate_keys"]["status"] == "incomplete"


def test_orders_normalizes_only_configured_so_type_spelling(tmp_path):
    source, target = tmp_path / "orders.xlsx", tmp_path / "ytd.xlsx"
    make_orders(source, [{"SO Type": "External revenue"}, {}, {"SO Type": "Intercompany"},
                         {"SO Type": "External revenue"}])
    before = file_hash(source)

    result = run("zpe_orders", source, target)

    assert result.status == "PREPARED", result.issues
    assert result.errors == result.warnings == 0
    assert [(issue.severity, issue.code) for issue in result.issues] == [
        ("INFO", "ORDERS_SO_TYPE_NORMALIZED"),
    ]
    assert result.diagnostics["exact_values"]["SO Type"]["observed"] == [
        {"value": "External revenue", "count": 2},
        {"value": "External Revenue", "count": 1},
        {"value": "Intercompany", "count": 1},
    ]
    assert result.diagnostics["so_type_normalizations"] == [
        {"observed": "External revenue", "output": "External Revenue", "rows": [2, 5]},
    ]
    assert result.diagnostics["value_mismatches"] == []
    with closing(load_workbook(target)) as workbook:
        assert [cell.value for cell in workbook["YTD"]["AF"]] == [
            "SO Type", "External Revenue", "External Revenue", "Intercompany", "External Revenue",
        ]
    assert file_hash(source) == before


def test_orders_shifted_month_and_ambiguous_date(tmp_path):
    source, target = tmp_path / "orders.xlsx", tmp_path / "ytd.xlsx"
    make_orders(source, [{}], shift=True)
    assert run("zpe_orders", source, target).status == "FAILED"
    make_orders(source, [{"Order Input Date": "03/04/2026"}])
    result = run("zpe_orders", source, target)
    assert any(issue.code == "ORDERS_INVALID_FIELD" for issue in result.issues)
    assert not target.exists()


@pytest.mark.parametrize(("changes", "classification"), [
    ({}, "identical"),
    ({"Gross value": 7}, "different_measures"),
    ({"Unit price": 9}, "attribute_conflict"),
])
def test_orders_duplicate_branch(tmp_path, changes, classification):
    source, target = tmp_path / "orders.xlsx", tmp_path / "ytd.xlsx"
    make_orders(source, [{"Sales Document": "SO-0003"}, changes])
    result = run("zpe_orders", source, target)
    assert result.status == "FAILED"
    assert result.diagnostics["duplicate_keys"]["groups"][0]["classification"] == classification
    assert not target.exists()


def test_orders_normal_cli(tmp_path):
    source, target = tmp_path / "orders.xlsx", tmp_path / "ytd.xlsx"
    make_orders(source, [{}])
    common = ["-p", "auto", "-i", str(source), "--month", "202607", "-o", str(target)]
    runner = CliRunner()
    validation_args = ["-p", "zpe_orders", "-i", str(source), "--month", "202607",
                       "--output", str(target)]
    validation = runner.invoke(app, ["validate", *validation_args])
    assert validation.exit_code == 0, validation.output
    assert not target.exists()
    preparation = runner.invoke(app, ["prepare", *common])
    assert preparation.exit_code == 0, preparation.output
    assert target.exists()
