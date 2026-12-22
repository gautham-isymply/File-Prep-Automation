from __future__ import annotations

import copy
import csv
from pathlib import Path

import pytest
from typer.testing import CliRunner

from factoryprep.cli import app
from factoryprep.config import ConfigError, _validate_structure, load_profile
from factoryprep.detect import detect_profile
from factoryprep.engine import run

ANA_HEADERS = [
    "ID", "Sales Document Type", "Sales Document", "Purchase Order Number", "Description",
    "Name 1", "Name of the ship-to party", "Status", "X-plant matl status", "Delivery block",
    "Billing block", "Item Category", "Created On", "Goods Issue Date", "Commit Date",
    "Operation", "Workorder", "Notes", "Updated Date", "Original Updated Date",
    "Item (SD)", "Order Quantity", "Material", "Description", "Net price",
    "Net Value", "Plant", "Shipping Point/Receiving Pt", "Storage Location", "Sales Group",
    "Created By", "Profit Center",
]


def _ana_row(**overrides: str) -> list[str]:
    values = {
        "ID": "1001_10",
        "Sales Document Type": "ZOR",
        "Sales Document": "1001",
        "Purchase Order Number": "PO-1001",
        "Description_first": "Header text",
        "Name 1": "Customer A \u2013 West",
        "Name of the ship-to party": "Ship To A",
        "Status": "C",
        "X-plant matl status": " ",
        "Delivery block": "",
        "Billing block": "",
        "Item Category": "ZTAN",
        "Created On": "3/14/2026",
        "Goods Issue Date": "4/1/2026",
        "Commit Date": "4/5/2026",
        "Operation": "OP10",
        "Workorder": "WO100",
        "Notes": "***",
        "Updated Date": "3/20/2026",
        "Original Updated Date": "3/18/2026",
        "Item (SD)": "10",
        "Order Quantity": "5",
        "Material": "MAT-1",
        "Description_second": "Item text",
        "Net price": "10.00",
        "Net Value": "50.00",
        "Plant": "4018",
        "Shipping Point/Receiving Pt": "4018",
        "Storage Location": "0001",
        "Sales Group": "S01",
        "Created By": "USER1",
        "Profit Center": "CAB",
    }
    values.update(overrides)
    out: list[str] = []
    seen_desc = 0
    for header in ANA_HEADERS:
        if header == "Description":
            seen_desc += 1
            out.append(values["Description_first"] if seen_desc == 1 else values["Description_second"])
        else:
            out.append(values[header])
    return out


def _write_csv(path: Path, rows: list[list[str]], *, encoding: str = "cp1252") -> None:
    with path.open("w", newline="", encoding=encoding) as handle:
        csv.writer(handle).writerows(rows)


def _read_csv(path: Path) -> list[list[str]]:
    with path.open("r", newline="", encoding="utf-8-sig") as handle:
        return list(csv.reader(handle))


def test_ana_prep_drops_profit_center_clears_exact_notes_and_allows_optional_blank_dates(tmp_path):
    src = tmp_path / "ANA-DailyOpenOrders_(7).csv"
    out = tmp_path / "out.csv"
    _write_csv(
        src,
        [
            ANA_HEADERS,
            _ana_row(ID="1001_10", Notes="***", **{"Commit Date": "", "Updated Date": "", "Original Updated Date": ""}),
            _ana_row(ID="1002_10", Notes=" ... "),
            _ana_row(ID="1003_10", Notes="****MOVE INTO FEB****"),
            _ana_row(ID="1004_10", Notes="***CZ-00214 / RZ-00045 / RZ-00046"),
            _ana_row(ID="1005_10", Notes="1 open, PENDING REVIEW WITH CS"),
        ],
    )

    report = run("ana", src, out, report_path=tmp_path / "quality.json")

    assert report.status == "PREPARED"
    assert report.warnings == 0
    assert any(i.code == "DROPPED_COLUMN" and i.column == "Profit Center" for i in report.issues)
    cleared = [i for i in report.issues if i.code == "CLEARED_PLACEHOLDER_VALUE"]
    assert [(i.row, i.column, i.severity) for i in cleared] == [
        (2, "Notes", "INFO"),
        (3, "Notes", "INFO"),
    ]

    rows = _read_csv(out)
    assert len(rows) == 6
    assert len(rows[0]) == 31
    assert "Profit Center" not in rows[0]
    assert rows[0][4] == "Description"
    assert rows[0][23] == "Description"

    notes_idx = rows[0].index("Notes")
    created_idx = rows[0].index("Created On")
    gi_idx = rows[0].index("Goods Issue Date")
    commit_idx = rows[0].index("Commit Date")
    updated_idx = rows[0].index("Updated Date")
    orig_updated_idx = rows[0].index("Original Updated Date")

    assert rows[1][created_idx] == "03/14/2026"
    assert rows[1][gi_idx] == "04/01/2026"
    assert rows[1][commit_idx] == ""
    assert rows[1][updated_idx] == ""
    assert rows[1][orig_updated_idx] == ""
    assert rows[1][notes_idx] == ""
    assert rows[1][4] == "Header text"
    assert rows[1][23] == "Item text"
    assert "\u2013" in rows[1][rows[0].index("Name 1")]
    assert rows[2][notes_idx] == ""
    assert rows[3][notes_idx] == "****MOVE INTO FEB****"
    assert rows[4][notes_idx] == "***CZ-00214 / RZ-00045 / RZ-00046"
    assert rows[5][notes_idx] == "1 open, PENDING REVIEW WITH CS"


def test_ana_three_digit_year_typo_blocks_strict_and_fixes_when_allowed(tmp_path):
    src = tmp_path / "ANA-DailyOpenOrders_(8).csv"
    strict_out = tmp_path / "strict.csv"
    relaxed_out = tmp_path / "relaxed.csv"
    _write_csv(
        src,
        [
            ANA_HEADERS,
            _ana_row(
                **{
                    "Commit Date": "5/13/226",
                    "Original Updated Date": "5/7/226",
                }
            ),
        ],
    )

    blocked = run("ana", src, strict_out, report_path=tmp_path / "strict_quality.json")
    assert blocked.status == "FAILED"
    assert not strict_out.exists()
    typos = [i for i in blocked.issues if i.code == "DATE_TYPO_CORRECTED"]
    assert {(i.row, i.column) for i in typos} == {(2, "Commit Date"), (2, "Original Updated Date")}

    allowed = run("ana", src, relaxed_out, report_path=tmp_path / "relaxed_quality.json", strict=False)
    assert allowed.status == "PREPARED"
    rows = _read_csv(relaxed_out)
    assert rows[1][rows[0].index("Commit Date")] == "05/13/2026"
    assert rows[1][rows[0].index("Original Updated Date")] == "05/07/2026"


@pytest.mark.parametrize("required_date_col", ["Created On", "Goods Issue Date"])
def test_ana_blocks_blank_required_dates(tmp_path, required_date_col):
    src = tmp_path / "ana_missing_req_date.csv"
    out = tmp_path / "out.csv"
    _write_csv(src, [ANA_HEADERS, _ana_row(**{required_date_col: ""})])

    report = run("ana", src, out, report_path=tmp_path / "quality.json")
    assert report.status == "FAILED"
    assert any(i.code == "NULL_VALUE" and i.column == required_date_col for i in report.issues)


@pytest.mark.parametrize("protected_col", ["Notes", "Profit Center", "Created On", "Original Updated Date"])
def test_ana_rejects_duplicate_protected_column(tmp_path, protected_col):
    src = tmp_path / "ana_dup_protected.csv"
    out = tmp_path / "out.csv"
    headers = [*ANA_HEADERS, protected_col]
    row = [*_ana_row(), "extra"]
    _write_csv(src, [headers, row])

    report = run("ana", src, out, report_path=tmp_path / "quality.json")
    assert report.status == "FAILED"
    assert any(i.code == "DUPLICATE_HEADER" and i.column == protected_col for i in report.issues)


def test_ana_drop_cli_unattended_with_real_style_filename_and_cp1252(tmp_path):
    src = tmp_path / "ANA-DailyOpenOrders_(7).csv"
    _write_csv(
        src,
        [
            ANA_HEADERS,
            _ana_row(Notes="***", **{"Commit Date": "", "Updated Date": "", "Original Updated Date": ""}),
        ],
    )
    assert detect_profile(src) == "ana"

    result = CliRunner().invoke(app, ["drop", str(src)])
    assert result.exit_code == 0, result.output
    prepared = list(tmp_path.glob("factoryprep/ana/*_Unscoped_*/*_ana_prepared.csv"))
    assert len(prepared) == 1
    rows = _read_csv(prepared[0])
    assert "Profit Center" not in rows[0]
    assert rows[1][rows[0].index("Notes")] == ""


def test_clear_values_config_validation():
    base = load_profile("ana")

    bad_key = copy.deepcopy(base)
    bad_key["clear_values"] = [{"column": "Notes", "values": ["***"], "extra": True}]
    with pytest.raises(ConfigError):
        _validate_structure(bad_key, "ana")

    empty_vals = copy.deepcopy(base)
    empty_vals["clear_values"] = [{"column": "Notes", "values": []}]
    with pytest.raises(ConfigError):
        _validate_structure(empty_vals, "ana")

    dup_vals = copy.deepcopy(base)
    dup_vals["clear_values"] = [{"column": "Notes", "values": ["***", "***"]}]
    with pytest.raises(ConfigError):
        _validate_structure(dup_vals, "ana")

    dup_cols = copy.deepcopy(base)
    dup_cols["clear_values"] = [
        {"column": "Notes", "values": ["***"]},
        {"column": "Notes", "values": ["..."]},
    ]
    with pytest.raises(ConfigError):
        _validate_structure(dup_cols, "ana")


@pytest.mark.parametrize("name", [
    "ANA-DailyOpenOrders.csv", "ANA-DailyOpenOrders_(7).csv",
    "ana_dailyopenorders_2026-12-17.csv",
])
def test_ana_filename_convention(name):
    from factoryprep.detect import filename_rule

    assert filename_rule(Path(name), load_profile("ana")) is not None


def test_ana_filename_does_not_match_unrelated_prefix():
    from factoryprep.detect import filename_rule

    assert filename_rule(Path("banana-DailyOpenOrders.csv"), load_profile("ana")) is None
