"""Evidence-based automatic policies retain source detail and fail on unsafe variants."""
import hashlib
import json
from datetime import date

import pytest
import yaml
from openpyxl import load_workbook
from typer.testing import CliRunner

from factoryprep.automatic import resolve_automatic
from factoryprep.cli import app
from factoryprep.config import ConfigError, load_profile
from factoryprep.engine import run
from factoryprep.fagl_drop import resolve_fagl_period
from factoryprep.models import CellValue, RawSheet
from factoryprep.table import table_end


@pytest.mark.parametrize("hours,ok", [(0, True), (1, False), (-1, False), (None, False), ("bad", False)])
def test_blank_clockout_requires_every_hour_to_be_zero(workbook_factory, tmp_path, hours, ok):
    source = workbook_factory("gbr", ["DATEIN", "DATEOUT", "REGHOURS", "O1HOURS", "O2HOURS",
                                       "DEPARTMENT", "JOBCODEDESC"],
                              [["14/03/2026", None, hours, 0, 0, "1000", "WORK"]])
    before = source.read_bytes()
    target = tmp_path / "prepared.xlsx"
    result = run("gbr", source, target, week_ending=date(2026, 3, 14))
    assert (result.status == "PREPARED") == ok
    if ok:
        book = load_workbook(target)
        assert book.active["B2"].value is None
        assert result.rows_out == 1
        assert "INACTIVE_BLANK_PRESERVED" in {i.code for i in result.issues}
        book.close()
    else:
        assert "NULL_VALUE" in {i.code for i in result.issues}
        assert not target.exists()
    assert source.read_bytes() == before


def test_correction_cannot_bypass_clockout_guard(workbook_factory, tmp_path):
    source = workbook_factory("gbr", ["DATEIN", "DATEOUT", "REGHOURS", "O1HOURS", "O2HOURS",
                                       "DEPARTMENT", "JOBCODEDESC"],
                              [["14/03/2026", None, 0, 0, 0, "1000", "WORK"]])
    fixes = tmp_path / "fixes.yaml"
    fixes.write_text(yaml.safe_dump({"corrections": [{"profile": "gbr", "match": {"REGHOURS": 0.0},
                                                    "column": "REGHOURS", "expected_old": 0.0, "new_value": 8}]}))
    result = run("gbr", source, tmp_path / "blocked.xlsx", week_ending=date(2026, 3, 14), overrides=fixes)
    assert result.status == "FAILED"
    assert "NULL_VALUE" in {i.code for i in result.issues}


@pytest.mark.parametrize("padding", [0, 1, "bad"])
def test_zero_padding_affects_period_only_and_is_retained(workbook_factory, tmp_path, padding):
    source = workbook_factory("sgp", ["DATE", "NORM", "OT", "DAYFORCEUC1"],
                              [[20261128, 8, 0, "1000"], [20261129, padding, 0, "1000"]])
    if padding != 0:
        with pytest.raises(ValueError):
            resolve_automatic(source)
        return
    job, = resolve_automatic(source)
    assert job.week_ending == date(2026, 11, 28)
    target = tmp_path / "prepared.xlsx"
    result = run(job.profile, source, target, week_ending=job.week_ending)
    assert result.status == "PREPARED" and result.rows_out == 2
    book = load_workbook(target)
    assert book.active["B3"].value == 0
    assert book.active["A3"].value.date() == date(2026, 11, 29)
    book.close()


def test_all_zero_multiple_windows_are_still_ambiguous(workbook_factory):
    source = workbook_factory("sgp", ["DATE", "NORM", "OT"], [[20261128, 0, 0], [20261129, 0, 0]])
    with pytest.raises(ValueError, match="span 2 reporting weeks"):
        resolve_automatic(source)


@pytest.mark.parametrize("placeholder", ["-", "—"])
def test_sgp_drop_blocks_dash_in_overtime_with_or_without_explicit_week(
    workbook_factory, tmp_path, placeholder,
):
    headers = ["DATE", "NORM", "OT", "DAYFORCEUC1"]
    bad = workbook_factory("sgp-bad", headers, [[20261128, 8, placeholder, "1000"]])
    later = workbook_factory("sgp-later", headers, [[20261128, 8, 0, "1000"]])
    source_bytes = bad.read_bytes()
    args = ["drop", str(bad), str(later)]
    runner = CliRunner()
    automatic = runner.invoke(app, args)
    assert automatic.exit_code == 2, automatic.output
    assert "invalid OT at source row 2: dash placeholder" in automatic.output
    assert "later files/jobs not processed" in automatic.output
    assert not (tmp_path / "factoryprep").exists()

    explicit = runner.invoke(app, [*args, "--week-ending", "2026-11-28", "--allow-warnings"])
    assert explicit.exit_code == 2 and "later files/jobs not processed" in explicit.output
    report, = tmp_path.glob("factoryprep/sgp/*/*_quality.json")
    records = json.loads(report.read_text())
    assert records["status"] == "FAILED"
    assert any(item["code"] == "FORMAT_MISMATCH" and item["column"] == "OT" for item in records["issues"])
    assert not list(report.parent.glob("*.xlsx"))
    assert bad.read_bytes() == source_bytes


def footer(rows, **changes):
    rule = {"column": "Control", "numeric_only": True, "blank_columns": ["Hours"], **changes}
    raw = RawSheet("synthetic", [[CellValue(value) for value in row] for row in rows])
    return table_end(raw, 0, {0: "Hours", 1: "Control"}, {"table": {"end_before": rule}})


def test_numeric_footer_keeps_money_diagnostic_and_supports_explicit_sum_gate():
    rows = [["Hours", "Control"], [8, 10], [2, 20], [None, 30.25]]
    end, evidence = footer(rows, check_sum=False)
    assert end == 3 and evidence["difference"] == "0.25"
    assert not evidence["sum_check_enforced"]
    with pytest.raises(ValueError, match="does not match detail sum"):
        footer(rows, check_sum=True)
    assert footer(rows[:-1] + [[None, 30]], check_sum=True)[0] == 3


@pytest.mark.parametrize("trailer", [[[8, None]], [[None, 30]], [[8, 4]]])
def test_footer_never_silently_discards_later_detail_or_duplicate_markers(trailer):
    with pytest.raises(ValueError, match="discarded|found 2"):
        footer([["Hours", "Control"], [8, 30], [None, 30], *trailer])


def test_label_footer_alias_preserves_raw_header_and_validates_trailers(workbook_factory, tmp_path):
    headers = ["W/E Date", "BRD", "Charge Code", "Straight Hrs", "Overtime Hrs"]
    rows = [["11/28/2026", 1, "1000", 4.5, 0], [None, "Totals", None, None, None],
            [None, "Sales Tax:", None, None, None]]
    source = workbook_factory("ssi", headers, rows)
    target = tmp_path / "prepared.xlsx"
    result = run("cbg_starline", source, target, week_ending=date(2026, 11, 28))
    assert result.status == "PREPARED" and result.rows_out == 1
    book = load_workbook(target)
    assert book.active["C1"].value == "Charge Code"
    book.close()
    bad = workbook_factory("ssi-bad", headers, [*rows, ["11/28/2026", 1, "1000", 9, 0]], sheet="Starline SSI")
    with pytest.raises(ValueError, match="would be discarded"):
        resolve_automatic(bad, "cbg_starline")


def test_fagl_month_binding_is_exact_and_cannot_conflict(tmp_path):
    auto = load_profile("fagl")["automation"]
    hashes = {}
    for company, name in auto["source_files"].items():
        path = tmp_path / name
        path.write_bytes(company.encode())
        hashes[company] = hashlib.sha256(path.read_bytes()).hexdigest()
    auto["source_periods"] = [{"year_month": "202611", "source_sha256": hashes}]
    source = tmp_path / auto["source_files"]["3600"]
    assert resolve_fagl_period(source, tmp_path / "fagl.yaml", auto)[:2] == (
        "202611", "config_source_fingerprints")
    auto["year_month"] = "202612"
    with pytest.raises(ValueError, match="conflicts with the evidenced"):
        resolve_fagl_period(source, tmp_path / "fagl.yaml", auto)
    auto["year_month"] = None
    source.write_bytes(b"changed")
    with pytest.raises(ValueError, match="no month was guessed"):
        resolve_fagl_period(source, tmp_path / "fagl.yaml", auto)


@pytest.mark.parametrize("profile,path,value", [
    ("sgp", ("automation", "period", "active_hours"), ["DATE"]),
    ("sgp", ("columns", "allow_dash_zero"), "false"),
    ("gbr", ("columns", "allow_blank_when_inactive"), {"DATEOUT": ["MISSING"]}),
    ("cbg_core", ("table", "end_before", "check_sum"), "false"),
    ("jz", ("weekly_source", "source_schema_status"), "maybe"),
    ("fagl", ("automation", "source_periods"), [{"year_month": "202611", "source_sha256": {}}]),
])
def test_invalid_source_policy_fails_before_reading(tmp_path, profile, path, value):
    spec = load_profile(profile)
    node = spec
    for key in path[:-1]:
        node = node[key]
    node[path[-1]] = value
    (tmp_path / f"{profile}.yaml").write_text(yaml.safe_dump(spec))
    with pytest.raises(ConfigError):
        load_profile(profile, tmp_path)
