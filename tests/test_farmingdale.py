"""Tests for the Farmingdale SAP open-orders preparation workflow (`farmingdale`)."""
from __future__ import annotations

import csv
import hashlib
from pathlib import Path

import pytest
from typer.testing import CliRunner

from factoryprep.cli import app
from factoryprep.detect import detect_profile
from factoryprep.engine import run
from factoryprep.io import SourceError, read_book

FARMINGDALE_48_HEADERS = [
    "Sales Order", "Sales Document Type", "PO#", "Sold-to party", "LOOKUP",
    "Name 1", "Doc Date", "Goods Issue Date", "Order Qty", "Conf Qty",
    "Item (SD)", "Material", "Description", "Plant", "Item category",
    "Type", "Storage Location", "Shipping Point/Receiving Pt",
    "Planning strategy group", "Procurement type", "X-plant matl status",
    "Reason for rejection", "Delivery block", "Billing block", "Division",
    "Net Price", "Net Value", "Status", "Order reason", "Created by",
    "Name of the ship-to party", "Product hierarchy", "Description",
    "Customer material number", "Time", "Delay status", "Profit Center",
    "Original Promise Date", "STATUS", "Owner", "Action",
    "New Target Ship Date", "VIA", "State", "Zip Code", "Country", "SC",
    "Shipping Conditions",
]


def _make_48col_row(**overrides: str) -> list[str]:
    row = [""] * len(FARMINGDALE_48_HEADERS)
    defaults = {
        0: "245905",
        1: "ZORD",
        2: "4516512954",
        5: "Jabil",
        6: "08/07/26",
        7: "12/01/26",
        8: "1300",
        9: "0",
        11: "AS-BPTF-01-BK",
        12: "BLANK PANELS 19 1RU T/L FLAT",
        13: "3617",
        17: "FAR1",
        25: "8.74",
        26: "11,362.00",
        27: "A",
        31: "0010003000100060",
        32: "PROD HIER DESC",
        36: "CAB",
        37: "12/31/27",
        38: "RTS",
        39: "BOB",
        41: "",
        42: "LTL",
        43: "KY",
        44: "41042",
        45: "US",
        46: "COL",
        47: "Collect - ORIG",
    }
    for idx, val in defaults.items():
        row[idx] = val
    for col_name, val in overrides.items():
        row[FARMINGDALE_48_HEADERS.index(col_name)] = val
    return row


def _write_csv(path: Path, headers: list[str], rows: list[list[str]]) -> Path:
    with path.open("w", encoding="utf-8", newline="") as handle:
        writer = csv.writer(handle)
        writer.writerow(headers)
        writer.writerows(rows)
    return path


def test_farmingdale_drops_profit_center_keeps_positional_duplicates_and_fixes_typos(tmp_path):
    row1 = _make_48col_row()
    row2 = _make_48col_row(**{
        "Sales Order": "263833",
        "Doc Date": "5/7/226",
        "Goods Issue Date": "12/04/26",
        "Profit Center": "CON",
        "Original Promise Date": "5/13/226",
        "New Target Ship Date": "12/03/26",
    })
    row2[12] = "DUAL SLIDING DOOR"
    row2[32] = "CONTAINMENT GROUP"
    row2[27] = "B"
    row2[38] = "ON TRACK"

    src = _write_csv(tmp_path / "export-WorkSegments-FAR1.csv", FARMINGDALE_48_HEADERS, [row1, row2])
    source_sha = hashlib.sha256(src.read_bytes()).hexdigest()
    target = tmp_path / "farmingdale_prepared.csv"

    assert detect_profile(src) == "farmingdale"

    report = run("farmingdale", src, target, strict=False)
    assert report.status == "PREPARED", report.as_dict()
    assert report.rows_in == report.rows_out == 2
    assert hashlib.sha256(src.read_bytes()).hexdigest() == source_sha

    typo_warnings = [i for i in report.issues if i.code == "DATE_TYPO_CORRECTED"]
    assert [(i.row, i.column) for i in typo_warnings] == [
        (3, "Doc Date"),
        (3, "Original Promise Date"),
    ]

    with target.open("r", encoding="utf-8-sig", newline="") as handle:
        out_rows = list(csv.reader(handle))

    expected_headers = [h for h in FARMINGDALE_48_HEADERS if h != "Profit Center"]
    assert len(expected_headers) == 47
    assert out_rows[0] == expected_headers
    assert "Profit Center" not in out_rows[0]
    # Verify Col G (6), Col H (7), Col AK (36), and Col AO (40) after dropping Profit Center
    assert out_rows[0][6] == "Doc Date"
    assert out_rows[0][7] == "Goods Issue Date"
    assert out_rows[0][36] == "Original Promise Date"
    assert out_rows[0][40] == "New Target Ship Date"

    # Row 1: blank New Target Ship Date allowed, duplicate Description values preserved positionally
    assert out_rows[1][6] == "08/07/2026"
    assert out_rows[1][7] == "12/01/2026"
    assert out_rows[1][12] == "BLANK PANELS 19 1RU T/L FLAT"
    assert out_rows[1][27] == "A"
    assert out_rows[1][32] == "PROD HIER DESC"
    assert out_rows[1][36] == "12/31/2027"
    assert out_rows[1][37] == "RTS"
    assert out_rows[1][40] == ""

    # Row 2: 3-digit 2xx typos expanded to 2026, distinct Description & Status/STATUS preserved
    assert out_rows[2][6] == "05/07/2026"
    assert out_rows[2][7] == "12/04/2026"
    assert out_rows[2][12] == "DUAL SLIDING DOOR"
    assert out_rows[2][27] == "B"
    assert out_rows[2][32] == "CONTAINMENT GROUP"
    assert out_rows[2][36] == "05/13/2026"
    assert out_rows[2][37] == "ON TRACK"
    assert out_rows[2][40] == "12/03/2026"


def test_farmingdale_strict_blocks_typo_warnings_and_rejects_impossible_dates(tmp_path):
    row_typo = _make_48col_row(**{"Original Promise Date": "5/13/226"})
    src_typo = _write_csv(tmp_path / "typo.csv", FARMINGDALE_48_HEADERS, [row_typo])
    strict_target = tmp_path / "strict.csv"
    strict_report = run("farmingdale", src_typo, strict_target, strict=True)
    assert strict_report.status == "FAILED"
    assert any(i.code == "DATE_TYPO_CORRECTED" for i in strict_report.issues)
    assert not strict_target.exists()

    row_bad = _make_48col_row(**{"Original Promise Date": "2/30/226"})
    src_bad = _write_csv(tmp_path / "bad.csv", FARMINGDALE_48_HEADERS, [row_bad])
    bad_target = tmp_path / "bad_out.csv"
    bad_report = run("farmingdale", src_bad, bad_target)
    assert bad_report.status == "FAILED"
    assert any(i.code == "FORMAT_MISMATCH" and i.column == "Original Promise Date" for i in bad_report.issues)
    assert not any(i.code == "DATE_TYPO_CORRECTED" for i in bad_report.issues)
    assert not bad_target.exists()


@pytest.mark.parametrize("rule_col", ["Doc Date", "Profit Center"])
def test_farmingdale_still_blocks_duplicate_rule_columns(tmp_path, rule_col):
    headers = [*FARMINGDALE_48_HEADERS, rule_col]
    row = [*_make_48col_row(), "EXTRA"]
    src = _write_csv(tmp_path / "dup_rule.csv", headers, [row])
    target = tmp_path / "out.csv"
    report = run("farmingdale", src, target)
    assert report.status == "FAILED"
    assert any(i.code == "DUPLICATE_HEADER" and i.column == rule_col for i in report.issues)
    assert not target.exists()


def test_farmingdale_reference_check_supports_duplicate_description(workbook_factory, tmp_path):
    src = _write_csv(tmp_path / "src.csv", FARMINGDALE_48_HEADERS, [_make_48col_row()])
    expected_headers = [h for h in FARMINGDALE_48_HEADERS if h != "Profit Center"]
    good_ref = workbook_factory("good_ref", expected_headers, [])
    ok = run("farmingdale", src, tmp_path / "ok.csv", reference=good_ref)
    assert ok.status == "PREPARED", ok.as_dict()

    reordered_headers = expected_headers[::-1]
    bad_order_ref = workbook_factory("bad_order_ref", reordered_headers, [])
    blocked = run("farmingdale", src, tmp_path / "blocked.csv", reference=bad_order_ref)
    assert blocked.status == "FAILED"
    assert any(i.code == "DESTINATION_COLUMN_ORDER" for i in blocked.issues)


def test_farmingdale_automatic_drop_works_prompt_free_and_blocks_typos_until_allowed(tmp_path):
    runner = CliRunner()
    clean = _write_csv(tmp_path / "farmingdale open orders.csv", FARMINGDALE_48_HEADERS, [_make_48col_row()])
    before_clean = clean.read_bytes()
    ok = runner.invoke(app, ["drop", str(clean)])
    assert ok.exit_code == 0, ok.output
    assert "week ending: not required (config_none)" in ok.output
    assert "Open orders | 1 detail rows" in ok.output and "ZPAIDHRS" not in ok.output
    prepared_csv = next(tmp_path.glob("factoryprep/farmingdale/*_Unscoped_*/*_farmingdale_prepared.csv"))
    with prepared_csv.open("r", encoding="utf-8-sig", newline="") as handle:
        out_rows = list(csv.reader(handle))
    assert len(out_rows[0]) == 47
    assert "Profit Center" not in out_rows[0]
    assert clean.read_bytes() == before_clean

    typo_row = _make_48col_row(**{"Original Promise Date": "5/13/226"})
    typo_src = _write_csv(tmp_path / "export-WorkSegments-FAR1.csv", FARMINGDALE_48_HEADERS, [typo_row])
    blocked = runner.invoke(app, ["drop", str(typo_src)])
    assert blocked.exit_code == 2
    assert "DATE_TYPO_CORRECTED" in blocked.output

    allowed = runner.invoke(app, ["drop", str(typo_src), "--allow-warnings"])
    assert allowed.exit_code == 0, allowed.output
    assert "1 succeeded" in allowed.output


def test_farmingdale_reads_cp1252_far_dailyopenorders_csv_with_endash(tmp_path):
    runner = CliRunner()
    row = _make_48col_row(**{"Name 1": "Acme \u2013 North"})
    src = tmp_path / "FAR-DailyOpenOrders (65).csv"
    with src.open("w", encoding="cp1252", newline="") as handle:
        writer = csv.writer(handle)
        writer.writerow(FARMINGDALE_48_HEADERS)
        writer.writerow(row)
    raw = src.read_bytes()
    assert b"\x96" in raw

    result = runner.invoke(app, ["drop", str(src)])
    assert result.exit_code == 0, result.output
    prepared_csv = next(tmp_path.glob("factoryprep/farmingdale/*_Unscoped_*/*_farmingdale_prepared.csv"))
    with prepared_csv.open("r", encoding="utf-8-sig", newline="") as handle:
        out_rows = list(csv.reader(handle))
    assert out_rows[1][5] == "Acme \u2013 North"
    assert src.read_bytes() == raw

    bad_encoding = tmp_path / "bad_bytes.csv"
    bad_encoding.write_bytes(b"Sales Order,Doc Date\n1,08/07/26\x81\n")
    with pytest.raises(SourceError, match="text encoding"):
        read_book(bad_encoding)
