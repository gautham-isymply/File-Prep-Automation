"""ZPE Revenue pre-load checks, transformations, and CSV output regression tests."""
import csv
from datetime import date
from decimal import Decimal
from pathlib import Path

import pytest
from openpyxl import Workbook
from typer.testing import CliRunner

from factoryprep.cli import app
from factoryprep.config import ConfigError, load_profile
from factoryprep.detect import detect_profile
from factoryprep.engine import format_report, run
from factoryprep.safety import file_hash

HEADERS = load_profile("zpe_revenue")["source_headers"]


def _default_row(overrides=None):
    row = {
        "Billing Document": "SI-1001",
        "Billing Document item": None,
        "Sales Document": "SO-1001",
        "Sales Document Item": None,
        "Billing Doc Date": date(2026, 9, 15),
        "Billing Type": "Invoice",
        "Billing Type Desc": "Invoice",
        "Division": "ZPE",
        "Profit Center": "Products",
        "Company": "ZPE USA",
        "Segment": None,
        "Line of Business": "Hyperscale",
        "Sales Order Type": "External Revenue",
        "ZBURegion/Territory": "NAR",
        "Sale Quantity": 2,
        "Gross Revenue": Decimal("100.123456"),
        "Net Revenue": Decimal("-9.4"),
        "Sales Group": "US Ent.",
    }
    if overrides:
        row.update(overrides)
    return row


def make_revenue_xlsx(path, entries, *, hidden_col=None, extra_cell_beyond_aj=False, extra_header=False):
    book = Workbook()
    book.active.title = "TCD Revenue check"
    book.active.append(["Profit Center", "(All)"])
    sheet = book.create_sheet("DPC DSR Revenue YTD")
    sheet.append([*HEADERS, "Extra Col"] if extra_header else HEADERS)
    if hidden_col:
        sheet.column_dimensions[hidden_col].hidden = True
    for fields in entries:
        row = _default_row(fields)
        values = [row.get(col) for col in HEADERS]
        if extra_cell_beyond_aj:
            values.append("unexpected")
        sheet.append(values)
    book.save(path)
    book.close()


def make_revenue_csv(path, entries):
    with path.open("w", encoding="utf-8-sig", newline="") as f:
        writer = csv.writer(f)
        writer.writerow(HEADERS)
        for fields in entries:
            row = _default_row(fields)
            row["Billing Doc Date"] = (
                row["Billing Doc Date"].strftime("%Y-%m-%d")
                if isinstance(row["Billing Doc Date"], date)
                else row["Billing Doc Date"]
            )
            writer.writerow(["" if row.get(col) is None else row.get(col) for col in HEADERS])


def read_csv_rows(path):
    with path.open("r", encoding="utf-8-sig", newline="") as f:
        return list(csv.reader(f, strict=True))


def test_revenue_xlsx_filtering_transforms_and_5dp_csv(tmp_path):
    source, target = tmp_path / "ZPE_Revenue.xlsx", tmp_path / "ZPE Revenue Load.csv"
    make_revenue_xlsx(
        source,
        [
            {"Billing Document": "SI-OLD", "Sales Document": "SO-OLD", "Billing Doc Date": date(2026, 8, 31)},
            {
                "Billing Document": "MTD PY Regular add back USD",
                "Sales Document": "MTD PY Regular add back USD",
                "Billing Doc Date": date(2026, 9, 1),
                "Profit Center": "Deferred Revenue",
                "Line of Business": "Deferred Revenue",
                "Sales Group": "Def. Rev.",
                "Sale Quantity": 0,
                "Gross Revenue": Decimal("386553.430594"),
                "Net Revenue": Decimal("386553.430595"),
            },
            {
                "Billing Document": "MTD CM back out",
                "Sales Document": "MTD CM back out",
                "Billing Doc Date": date(2026, 9, 30),
                "Profit Center": "Deferred Revenue",
                "Line of Business": "Deferred Revenue",
                "Sales Group": "Def. Rev.",
                "Sale Quantity": 0,
                "Gross Revenue": Decimal("-158900.865774"),
                "Net Revenue": Decimal("-0.000001"),
            },
            {
                "Billing Document": "MTD PM Regular add back USD",
                "Sales Document": "MTD PM Regular add back USD",
                "Billing Doc Date": date(2026, 9, 30),
                "Profit Center": "Deferred Revenue",
                "Line of Business": "Deferred Revenue",
                "Sales Group": "Def. Rev.",
                "Sale Quantity": 0,
                "Gross Revenue": Decimal(13200),
                "Net Revenue": Decimal(13200),
            },
            {
                "Billing Document": "SI-2001",
                "Sales Document": 0,
                "Billing Doc Date": date(2026, 9, 20),
                "Profit Center": "Service",
                "Company": "ZPE EUROPE",
                "Line of Business": "Ent dist",
                "ZBURegion/Territory": "EMEA",
                "Sales Group": "ROW Ent.",
                "Sale Quantity": 1,
                "Gross Revenue": Decimal("1234.5"),
                "Net Revenue": Decimal("-174117.7816704521"),
            },
        ],
        hidden_col="AC",
    )
    before = file_hash(source)
    assert detect_profile(source) == "zpe_revenue"
    result = run("zpe_revenue", source, target, month="202609")
    assert result.status == "PREPARED", result.issues
    assert file_hash(source) == before
    assert result.rows_in == 5
    assert result.rows_out == 4
    data = result.diagnostics
    assert data["target_month"] == "202609"
    assert data["month_origin"] == "explicit"
    assert data["hidden_source_columns"] == [(29, 29)]
    assert data["segment_populated"] == {"value": "ZPE", "rows": 4}
    assert len(data["deferred_revenue_rewrites"]) == 3
    assert data["saved_file"] == "matched"
    assert any(issue.code == "REVENUE_HIDDEN_COLUMNS" and issue.severity == "INFO" for issue in result.issues)

    csv_rows = read_csv_rows(target)
    assert csv_rows[0] == HEADERS
    assert len(csv_rows) == 5  # 1 header + 4 September rows
    idx = {col: i for i, col in enumerate(HEADERS)}

    # Deferred Revenue rows: Billing Document unchanged, Sales Document updated with YYYY.MM
    assert csv_rows[1][idx["Billing Document"]] == "MTD PY Regular add back USD"
    assert csv_rows[1][idx["Sales Document"]] == "MTD Def. Rev. PY 2026.09"
    assert csv_rows[1][idx["Billing Doc Date"]] == "20260901"
    assert csv_rows[1][idx["Gross Revenue"]] == "386553.43059"
    assert csv_rows[1][idx["Net Revenue"]] == "386553.43060"

    assert csv_rows[2][idx["Sales Document"]] == "MTD Def. Rev. CM 2026.09"
    assert csv_rows[2][idx["Gross Revenue"]] == "-158900.86577"
    assert csv_rows[2][idx["Net Revenue"]] == "0.00000"  # -0.000001 rounds without negative zero

    assert csv_rows[3][idx["Sales Document"]] == "MTD Def. Rev. PM 2026.09"
    assert csv_rows[3][idx["Gross Revenue"]] == "13200.00000"

    # Integer 0 Sales Document retained cleanly as '0', Segment='ZPE', 5dp without commas
    assert csv_rows[4][idx["Sales Document"]] == "0"
    assert csv_rows[4][idx["Gross Revenue"]] == "1234.50000"
    assert csv_rows[4][idx["Net Revenue"]] == "-174117.78167"
    assert all(row[idx["Segment"]] == "ZPE" for row in csv_rows[1:])


def test_revenue_csv_input_auto_latest_month_and_ambiguous_years(tmp_path):
    csv_source, target = tmp_path / "revenue.csv", tmp_path / "out.csv"
    make_revenue_csv(
        csv_source,
        [
            {"Billing Document": "SI-08", "Billing Doc Date": date(2026, 8, 10), "Net Revenue": "10.1"},
            {"Billing Document": "SI-09", "Billing Doc Date": date(2026, 9, 10), "Net Revenue": "20.2"},
        ],
    )
    assert detect_profile(csv_source) == "zpe_revenue"
    result = run("zpe_revenue", csv_source, target)
    assert result.status == "PREPARED", result.issues
    assert result.diagnostics["target_month"] == "202609"
    assert result.diagnostics["month_origin"] == "latest_source_date"
    assert result.rows_out == 1
    assert read_csv_rows(target)[1][0] == "SI-09"

    # Multiple years without --month must block
    multi_year = tmp_path / "multi_year.csv"
    make_revenue_csv(
        multi_year,
        [
            {"Billing Doc Date": date(2025, 12, 31)},
            {"Billing Doc Date": date(2026, 1, 5)},
        ],
    )
    blocked = run("zpe_revenue", multi_year, tmp_path / "blocked.csv")
    assert blocked.status == "FAILED"
    assert any(issue.code == "REVENUE_AMBIGUOUS_PERIOD" for issue in blocked.issues)
    assert not (tmp_path / "blocked.csv").exists()
    assert "Inform Damien Joly" in format_report(blocked)


@pytest.mark.parametrize(
    ("overrides", "expected_code"),
    [
        ({"Profit Center": None}, "REVENUE_NULL_REQUIRED"),
        ({"Line of Business": None}, "REVENUE_NULL_REQUIRED"),
        ({"Profit Center": "Consulting"}, "REVENUE_EXACT_VALUE"),
        ({"Line of Business": "Retail"}, "REVENUE_EXACT_VALUE"),
        ({"Sales Order Type": "External revenue"}, "REVENUE_EXACT_VALUE"),
        ({"Company": "ZPE UK"}, "REVENUE_EXACT_VALUE"),
        ({"Segment": "OTHER"}, "REVENUE_UNEXPECTED_SEGMENT"),
        ({"Profit Center": "Deferred Revenue", "Line of Business": "Deferred Revenue", "Sales Document": "SO-99"}, "REVENUE_UNRECOGNIZED_DEFERRED_DOC"),
        ({"Sales Document": "MTD CM back out", "Profit Center": "Products"}, "REVENUE_DEFERRED_CONFLICT"),
        ({"Billing Doc Date": "09/15/2026"}, "REVENUE_INVALID_FIELD"),
        ({"Net Revenue": "not-a-number"}, "REVENUE_INVALID_FIELD"),
    ],
)
def test_revenue_blocking_validation_rules(tmp_path, overrides, expected_code):
    source, target = tmp_path / "bad.xlsx", tmp_path / "bad_out.csv"
    make_revenue_xlsx(source, [overrides])
    result = run("zpe_revenue", source, target, month="202609")
    assert result.status == "FAILED"
    assert any(issue.severity == "ERROR" and issue.code == expected_code for issue in result.issues)
    assert not target.exists()


def test_revenue_optional_review_fields_do_not_block_strict_or_info(tmp_path):
    source, target = tmp_path / "review.xlsx", tmp_path / "review_out.csv"
    make_revenue_xlsx(
        source,
        [{"ZBURegion/Territory": "APAC", "Sales Group": "New Group"}],
    )
    result = run("zpe_revenue", source, target, month="202609", strict=True)
    assert result.status == "PREPARED", result.issues
    info_cols = {issue.column for issue in result.issues if issue.severity == "INFO" and issue.code == "REVENUE_EXACT_VALUE"}
    assert info_cols == {"ZBURegion/Territory", "Sales Group"}


def test_revenue_extra_columns_and_formula_and_empty_month_block(tmp_path):
    extra_hdr_src = tmp_path / "extra_hdr.xlsx"
    make_revenue_xlsx(extra_hdr_src, [{}], extra_header=True)
    extra_hdr_res = run("zpe_revenue", extra_hdr_src, tmp_path / "extra_hdr_out.csv", month="202609")
    assert extra_hdr_res.status == "FAILED"
    assert not (tmp_path / "extra_hdr_out.csv").exists()

    extra_src = tmp_path / "extra.xlsx"
    make_revenue_xlsx(extra_src, [{}], extra_cell_beyond_aj=True)
    extra_res = run("zpe_revenue", extra_src, tmp_path / "extra_out.csv", month="202609")
    assert extra_res.status == "FAILED"
    assert any(issue.code == "REVENUE_EXTRA_DATA" for issue in extra_res.issues)

    formula_src = tmp_path / "formula.xlsx"
    make_revenue_xlsx(formula_src, [{"Net Revenue": "=1+2"}])
    formula_res = run("zpe_revenue", formula_src, tmp_path / "formula_out.csv", month="202609")
    assert formula_res.status == "FAILED"
    assert any(issue.code == "REVENUE_INVALID_CELL" for issue in formula_res.issues)

    empty_src = tmp_path / "empty_month.xlsx"
    make_revenue_xlsx(empty_src, [{"Billing Doc Date": date(2026, 9, 1)}])
    empty_res = run("zpe_revenue", empty_src, tmp_path / "empty_out.csv", month="202610")
    assert empty_res.status == "FAILED"
    assert any(issue.code == "REVENUE_EMPTY_MONTH" for issue in empty_res.issues)


def test_revenue_reference_headers_cli_validate_and_config_errors(tmp_path):
    source = tmp_path / "rev.xlsx"
    make_revenue_xlsx(source, [{"Billing Doc Date": date(2026, 9, 5)}])

    good_ref = tmp_path / "good_ref.csv"
    with good_ref.open("w", encoding="utf-8", newline="") as f:
        csv.writer(f).writerow(HEADERS)
    bad_ref = tmp_path / "bad_ref.csv"
    with bad_ref.open("w", encoding="utf-8", newline="") as f:
        csv.writer(f).writerow([*HEADERS[:-1], "Wrong Header"])

    assert run("zpe_revenue", source, tmp_path / "ok.csv", month="202609", reference=good_ref).status == "PREPARED"
    failed_ref = run("zpe_revenue", source, tmp_path / "bad.csv", month="202609", reference=bad_ref)
    assert failed_ref.status == "FAILED"
    assert any(issue.code == "DESTINATION_COLUMN_ORDER" for issue in failed_ref.issues)

    runner = CliRunner()
    res = runner.invoke(
        app,
        ["validate", "-p", "zpe_revenue", "-i", str(source), "--month", "202609",
         "--report", str(tmp_path / "rev_report.json")],
    )
    assert res.exit_code == 0, res.output
    assert "ZPE Revenue | Source controls" in res.output

    bad_cfg = tmp_path / "zpe_revenue.yaml"
    profile_text = Path("config/profiles/zpe_revenue.yaml").read_text(encoding="utf-8")
    bad_cfg.write_text(profile_text.replace("format: csv", "format: xlsx"), encoding="utf-8")
    with pytest.raises(ConfigError):
        load_profile("zpe_revenue", tmp_path)
