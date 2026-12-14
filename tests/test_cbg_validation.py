"""Saved CBG summaries must agree with report evidence and retain detail data."""
import hashlib
from datetime import date

import pytest
import yaml
from openpyxl import load_workbook

from factoryprep.config import ConfigError, load_profile
from factoryprep.engine import run

WEEK = date(2026, 3, 14)


def custom(tmp_path, profile, **changes):
    spec = load_profile(profile)
    spec.update(changes)
    (tmp_path / f"{profile}.yaml").write_text(yaml.safe_dump(spec), encoding="utf-8")
    return spec


def saved_rows(path):
    wb = load_workbook(path, data_only=True)
    try:
        assert wb.sheetnames[-1] == "Validation"
        return {r[0]: r[1:] for r in wb["Validation"].iter_rows(min_row=2, values_only=True)}
    finally:
        wb.close()


def test_scoped_core_summary_preserves_details_and_uses_report_totals(workbook_factory, tmp_path):
    src = workbook_factory("core", ["Pay Rate", "Pay Code", "Hours/Units", "Date", "Department"], [
        [12, "REG", "8.125", 20260314, "SELECTED"], [12, "OT", "2", 20260308, "SELECTED"],
        [12, "REG", 99, 20260307, "SELECTED"], [12, "REG", 99, 20260315, "SELECTED"],
        [12, "REG", 99, 20260314, "OTHER"], [12, "SDR", 77, 20260314, "SELECTED"],
    ])
    before = hashlib.sha256(src.read_bytes()).hexdigest()
    spec = load_profile("cbg_core")
    for rule in spec["reconciliation"]:
        rule["filters"] = [f for f in rule["filters"] if f["column"] != "Department"]
        rule["filters"].append({"column": "Department", "in": ["SELECTED"]})
    custom(tmp_path, "cbg_core", dates=[{"column": "Date", "input": "YMD"}],
           reconciliation_date_column="Date", reconciliation=spec["reconciliation"],
           reconciliation_contract_confirmed=True)
    out = tmp_path / "out.xlsx"
    report = run("cbg_core", src, out, config_dir=tmp_path, week_ending=WEEK)
    assert report.status == "PREPARED" and report.rows_out == 6
    rows = saved_rows(out)
    assert rows["Core regular hours"][:3] == (8.125, 1, "CALCULATED")
    assert rows["Core overtime hours"][:3] == (2, 1, "CALCULATED")
    assert 'Department in (SELECTED)' in rows["Core regular hours"][3]
    assert rows["Requested period"][3] == "2026-03-08 through 2026-03-14"
    assert rows["Source SHA-256"][3] == before
    assert rows["Date scope"][2] == "WEEK SCOPED"
    assert "Regenerate" in rows["Summary type"][3]
    assert report.diagnostics["filtered_reconciliation_metrics"]["core_reg_hours"]["total"] == 8.125
    wb = load_workbook(out)
    assert wb.sheetnames == ["Core", "Validation"]
    assert wb["Core"].max_row == 7 and wb["Core"].max_column == 5
    assert wb["Core"]["C2"].value == 8.125
    assert wb["Validation"].freeze_panes == "A2"
    assert all(c.data_type != "f" for row in wb["Validation"] for c in row)
    wb.close()
    assert hashlib.sha256(src.read_bytes()).hexdigest() == before


def test_unconfirmed_core_totals_remain_provisional_with_requested_week(workbook_factory, tmp_path):
    src = workbook_factory("core", ["Pay Rate", "Pay Code", "Hours/Units", "Department", "Pay Period End Date"],
                           [[12, "REG", 8, "BWP", 20260314]])
    custom(tmp_path, "cbg_core", reconciliation_contract_confirmed=False)
    out = tmp_path / "out.xlsx"
    assert run("cbg_core", src, out, config_dir=tmp_path, week_ending=WEEK, strict=False).status == "PREPARED"
    rows = saved_rows(out)
    assert rows["Core regular hours"][:3] == (8, 1, "PROVISIONAL")
    assert rows["Core overtime hours"][:3] == (0, 0, "PROVISIONAL")
    assert rows["Date scope"][2] == "WEEK SCOPED"
    assert rows["Filter contract"][2] == "PROVISIONAL"
    assert rows["RECONCILIATION_CONTRACT_UNCONFIRMED"][2] == "WARNING"


@pytest.mark.parametrize("week,header,expected", [
    (WEEK, "CHARGECODE", (4.5, 1, "CALCULATED")),
    (None, "CHARGECODE", (None, None, "UNAVAILABLE")),
    (WEEK, "Charge Code", (4.5, 1, "CALCULATED")),
    (WEEK, "Unknown code", (None, None, "UNAVAILABLE")),
])
def test_ssi_summary_missing_is_not_zero(workbook_factory, tmp_path, week, header, expected):
    src = workbook_factory("ssi", ["W/E Date", "BRD", header, "Straight Hrs", "Overtime Hrs"], [
        [20260314, 1, "1000", "4.5", 0],
        [20260307, 1, "1000", 99, 0],
        [20260314, 1, "1360", 99, 0],
    ])
    out = tmp_path / "out.xlsx"
    assert run("cbg_starline", src, out, week_ending=week, strict=False).status == "PREPARED"
    rows = saved_rows(out)
    assert rows["SSI straight hours"][:3] == expected
    if expected[0] is not None:
        assert rows["SSI overtime hours"][:3] == (0, 1, "CALCULATED")
    else:
        code = "RECONCILIATION_WEEK_REQUIRED" if week is None else "RECONCILIATION_COLUMNS_MISSING"
        assert rows[code][2] == "WARNING"
    wb = load_workbook(out)
    assert wb.sheetnames == ["Starline SSI", "Validation"]
    assert wb.worksheets[0].max_row == 4
    wb.close()


@pytest.mark.parametrize("mode", ["strict", "validate_only", "invalid"])
def test_summary_respects_output_gates(workbook_factory, tmp_path, mode):
    src = workbook_factory("core", ["Pay Rate", "Pay Code", "Hours/Units"],
                           [[12, "REG", "bad" if mode == "invalid" else 8]])
    out = tmp_path / "out.xlsx"
    kwargs = {mode: True} if mode != "invalid" else {}
    kwargs.setdefault("strict", False)  # Exercise strict and validate-only independently.
    report = run("cbg_core", src, out, **kwargs)
    assert report.status == ("VALIDATED" if mode == "validate_only" else "FAILED")
    assert not out.exists()


def test_disabled_summary_matches_original_detail_values(workbook_factory, tmp_path):
    src = workbook_factory("core", ["Pay Rate", "Pay Code", "Hours/Units"], [[12, "REG", 8]])
    enabled, disabled = tmp_path / "enabled.xlsx", tmp_path / "disabled.xlsx"
    assert run("cbg_core", src, enabled, strict=False).status == "PREPARED"
    spec = load_profile("cbg_core")
    spec["output"]["validation_sheet"] = False
    custom(tmp_path, "cbg_core", output=spec["output"])
    assert run("cbg_core", src, disabled, config_dir=tmp_path, strict=False).status == "PREPARED"
    a, b = load_workbook(enabled), load_workbook(disabled)
    assert b.sheetnames == ["Core"]
    assert list(a["Core"].values) == list(b["Core"].values)
    a.close()
    b.close()


@pytest.mark.parametrize("changes", [
    {"validation_sheet": "true"}, {"validation_sheet": True, "format": "csv"},
    {"validation_sheet": True, "sheet": "VALIDATION"},
    {"validation_sheet": True, "sheet": []},
])
def test_invalid_supporting_sheet_config_fails_before_read(tmp_path, changes):
    spec = load_profile("cbg_core")
    custom(tmp_path, "cbg_core", output={**spec["output"], **changes})
    with pytest.raises(ConfigError, match="validation_sheet|output.sheet"):
        run("cbg_core", tmp_path / "not-opened.xlsx", config_dir=tmp_path)


def test_non_cbg_output_keeps_single_sheet(workbook_factory, tmp_path):
    src = workbook_factory("sgp", ["DATE", "NORM", "OT"], [[20260314, 8, 0]])
    out = tmp_path / "sgp-out.xlsx"
    assert run("sgp", src, out, strict=False).status == "PREPARED"
    wb = load_workbook(out)
    assert wb.sheetnames == ["SGP"]
    wb.close()
