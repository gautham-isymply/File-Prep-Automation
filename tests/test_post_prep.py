"""File-side query comparisons, including console output in automatic mode."""
import json
from datetime import date

import pytest
import yaml
from typer.testing import CliRunner

from factoryprep.cli import app
from factoryprep.config import ConfigError, load_profile
from factoryprep.engine import format_report, run
from factoryprep.post_prep import companion_lines

WEEK = date(2026, 3, 14)
runner = CliRunner()


def test_sgp_prepare_and_validation_only_preserve_blanks_and_rows(tmp_path):
    src = tmp_path / "sgp.csv"
    src.write_text("DATE,NORM,OT,DAYFORCEUC1\n20260308,8,,1000 - Direct\n"
                   "20260314,,2,1320\n20260314,50,20,10001\n20260307,3,3,1050\n")
    before = src.read_bytes()
    for cmd in ("validate", "prepare"):
        args = [cmd, "-p", "sgp", "-i", str(src), "--week-ending", str(WEEK)]
        result = runner.invoke(app, args)
        assert result.exit_code == 0, result.output
        assert ("Validation only" if cmd == "validate" else "Post-prep") in result.output
        assert "2026-03-08 through 2026-03-14" in result.output
        assert "NORM = 8.0 (2 rows, 1 blank)" in result.output
        assert "Paid hours (ZPAIDHRS) = 8.0 | OT hours (ZOTHRS) = 2.0" in result.output
        assert "External duplicate check" in result.output and "not checked here" in result.output
        assert "4 -> 4" in result.output and src.read_bytes() == before


def test_gbr_ot_components_and_leave_exclusion(workbook_factory):
    src = workbook_factory("gbr", ["DATEIN", "DATEOUT", "REGHOURS", "O1HOURS", "O2HOURS",
                                   "<DEPARTMENT>", "<JOBCODEDESC>"], [
        [WEEK, WEEK, "08:30", "01:15", "00:30", "1000", "WORK"],
        [WEEK, WEEK, 10, 8, 2, "1000", "PARENTAL LEAVE"],
        [WEEK, WEEK, 8, 3, 1, "9999", "WORK"],
    ])
    report = run("gbr", src, week_ending=WEEK)
    for concise in (False, True):
        text = format_report(report, concise=concise)
        assert "O1HOURS = 1.25" in text and "O2HOURS = 0.5" in text
        assert "Paid hours (ZPAIDHRS) = 8.5 | OT hours (ZOTHRS) = 1.75" in text
        assert "JOBCODEDESC excluding" in text


def test_ccb_open_ended_query_does_not_reuse_the_week_window(workbook_factory):
    src = workbook_factory("ccb", load_profile("ccb")["columns"]["required"], [
        ["12/31/2025", "3600171000", 99, 1, 2, 102],
        ["01/01/2026", "3600171000", 10, 1, 2, 13],
        [WEEK, "3600161001", 8, 2.2, 1.1, 11.3],
        ["03/15/2026", "3600171000", 11, 1, 2, 14],
        [WEEK, "9999", 99, 1, 2, 102],
    ])
    report = run("ccb", src, week_ending=WEEK)
    assert report.rows_out == 5
    week, cumulative = format_report(report).split("Manual CCB query")
    assert "Segment CCB" in week and "ZPAIDHRS) = 8.0 | OT hours (ZOTHRS) = 3.3" in week
    assert "date >= 2026-01-01 | file ends 2026-03-15" in cumulative
    assert "ZPAIDHRS) = 29.0 | OT hours (ZOTHRS) = 9.3" in cumulative


def test_cbg_pivot_and_two_distinct_combined_scopes(workbook_factory, tmp_path):
    core = workbook_factory("core", ["Pay Rate", "Pay Code", "Hours/Units",
                                     "Department", "Pay Period End Date"], [
        [1, "REG", 8, "BWP", WEEK], [1, "OT", 2, "BWP", WEEK],
        [1, "REG", 4, "Powder Coating", WEEK], [1, "OT", 3, "Pre-Wire", WEEK],
        [1, "REG", 1, "Busway Plugs", WEEK], [1, "REG", 99, "OTHER", WEEK],
        [1, "OT", 99, "BWP", 20260307], [1, "OTHER", 99, "BWP", WEEK],
    ])
    ssi = workbook_factory("ssi", ["W/E Date", "BRD", "Charge Code", "Straight Hrs",
                                    "Overtime Hrs"], [[WEEK, 1, "1025", 5, 1],
                                                       [WEEK, 1, "9999", 99, 99]])
    reports = [run("cbg_core", core, week_ending=WEEK),
               run("cbg_starline", ssi, week_ending=WEEK)]
    rendered = format_report(reports[0])
    assert "Manual Core (7 departments, comparison only) | REG = 13.0 | OT = 5.0" in rendered
    assert "Hours/Units REG = 8.0" in rendered
    assert "POWDER COATING" in rendered and "Pre-Wire" in rendered
    combined = "\n".join(companion_lines(reports))
    assert "ZPAIDHRS) = 18.0 | OT hours (ZOTHRS) = 6.0" in combined
    assert "ZPAIDHRS) = 13.0 | OT hours (ZOTHRS) = 3.0" in combined
    saved = tmp_path / "combined.json"
    args = ["reconcile", "--group", "cbg", "--output", str(saved)]
    for path in tmp_path.glob("*_quality.json"):
        args.extend(["--component", str(path)])
    result = runner.invoke(app, args)
    assert result.exit_code == 0 and combined in result.output
    assert json.loads(saved.read_text())["paid_hours"] == 13
    for incomplete in [reports[:1], reports * 2, [reports[0], reports[0]]]:
        assert "UNAVAILABLE" in companion_lines(incomplete)[0]
    reports[0].add("WARNING", "TEST", "Review")
    assert "UNAVAILABLE" in companion_lines(reports)[0]


def test_dayforce_batch_and_drop_use_only_same_week_attested_pairs(
    workbook_factory, tmp_path, refresh_evidence,
):
    jobs = []
    for profile, code, loc in [("dayforce_ccb", "1000 > Direct Labor", "DPC CCB"),
                               ("dayforce_non_ccb", "1025 > Plugs", "DPC PAC")]:
        src = workbook_factory(profile, ["Pay_Date", "Cost_Center", "Location", "Pay_Category",
                                         "Normal"], [[WEEK, code, loc, "Reg", 8],
                                                     [WEEK, code, loc, "OT 1.5", 1.5],
                                                     [WEEK, code, loc, "OT 2", 42],
                                                     [20260307, code, loc, "Reg", 1]])
        evidence = src.with_suffix(".evidence.yaml")
        evidence.write_bytes(refresh_evidence(src).read_bytes())
        jobs.append({"profile": profile, "input": str(src), "overrides": str(evidence),
                     "week_ending": str(WEEK)})
    manifest = tmp_path / "jobs.yaml"
    manifest.write_text(yaml.safe_dump({"jobs": jobs}))
    for args in [["batch", "--manifest", str(manifest)],
                 ["drop", *(j["input"] for j in jobs), "--week-ending", str(WEEK)]]:
        result = runner.invoke(app, args)
        assert result.exit_code == 0, result.output
        assert "Export dates before exclusions: 2026-03-07 through 2026-03-14" in result.output
        assert "Combined US | US Paid Hours / US OT Hours" in result.output
        assert "ZPAIDHRS) = 16.0 | OT hours (ZOTHRS) = 3.0" in result.output
    jobs[0]["week_ending"] = "2026-03-07"
    for job in jobs:
        job["overwrite"] = True
    manifest.write_text(yaml.safe_dump({"jobs": jobs}))
    result = runner.invoke(app, ["batch", "--manifest", str(manifest)])
    assert result.exit_code == 0 and result.output.count("Combined US UNAVAILABLE") == 2
    assert "Combined US |" not in result.output


def test_taiwan_rolling_and_requested_week_decimal_values(tmp_path):
    src = tmp_path / "taiwan.csv"
    src.write_text("Date,Earn_Hours,Paid_Hours,Overtime_Hours\n20260307,2,3,1\n" + "".join(
        f"202603{day:02d},0.10000000000001,8,0.1\n" for day in range(9, 15)))
    report = run("taiwan", src, week_ending=WEEK)
    text = format_report(report)
    assert "File 2026-03-07 through 2026-03-14 | 7 rows" in text
    assert "Earned hours = 2.60000000000006 | Paid hours (ZPAIDHRS) = 51" in text
    assert "Selected week 2026-03-08 through 2026-03-14 | 6 rows" in text
    assert "Earned hours = 0.60000000000006 | Paid hours (ZPAIDHRS) = 48" in text
    assert "OT hours (ZOTHRS) = 0.6" in text


def test_template_totals_and_rows(workbook_factory):
    src = workbook_factory("reno", ["Name", *[f"{d:02d}/03/2026" for d in range(8, 15)]],
                           [["A", 0, 3, 4, 5, 6, 7, 0], ["B", 0, 1, 1, 1, 1, 1, 0]])
    text = format_report(run("reno", src, week_ending=WEEK))
    assert "2026-03-09 | 3601 / PDU | Paid = 4.0" in text
    assert "ZPAIDHRS) = 30.0 | OT hours (ZOTHRS) = 0.0" in text
    src = workbook_factory("jz", ["Category", "Paid Hours", "OT Hours"],
                           [[cat, 8, 1] for cat in load_profile("jz")["category_mapping"]])
    text = format_report(run("jz", src, week_ending=WEEK, strict=False))
    assert "PROVISIONAL" in text and "Plant 3618, 3614" in text
    assert "3614 / FIB" in text and "ZPAIDHRS) = 40.0 | OT hours (ZOTHRS) = 5.0" in text


def test_missing_metrics_and_failures_never_show_placeholder_totals(workbook_factory):
    src = workbook_factory("sgp", ["DATE", "NORM", "OT"], [[WEEK, 8, 0]])
    for week in (None, WEEK):
        allowed = format_report(run("sgp", src, week_ending=week, strict=False, validate_only=True))
        assert "PROVISIONAL" in allowed and "UNAVAILABLE" in allowed
        assert "ZPAIDHRS" not in allowed
    failed = format_report(run("sgp", src, week_ending=WEEK))
    assert "FAILED" in failed and "ZPAIDHRS" not in failed and "Post-prep" not in failed


@pytest.mark.parametrize("profile,key,value", [
    ("ccb", "comparison_start", "2026-02-29"), ("sgp", "comparison_start", "2026-01-01"),
    ("cbg_core", "manual_departments", ["BWP", "bwp"]), ("ccb", "manual_departments", ["BWP"]),
])
def test_reject_invalid_comparison_settings(profile, key, value, tmp_path):
    spec = load_profile(profile)
    spec[key] = value
    (tmp_path / f"{profile}.yaml").write_text(yaml.safe_dump(spec))
    with pytest.raises(ConfigError, match=key):
        load_profile(profile, tmp_path)
