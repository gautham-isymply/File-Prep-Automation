"""Configure-once resolution, no-stdin drops and fail-fast quality gates."""
import hashlib
import json
import shutil
from datetime import date, datetime, time, timedelta
from pathlib import Path

import pytest
import yaml
from openpyxl import Workbook, load_workbook
from openpyxl.styles import PatternFill
from typer.testing import CliRunner

from factoryprep import drop, engine, fagl
from factoryprep.automatic import resolve_automatic
from factoryprep.cli import app
from factoryprep.config import ConfigError, load_profile, load_reporting_period
from factoryprep.io import SourceError, read_book

runner = CliRunner()
ROOT = Path(__file__).resolve().parents[1]


@pytest.fixture(autouse=True)
def no_questions(monkeypatch):
    def forbidden(*args, **kwargs):
        pytest.fail("Unattended processing must never read stdin")
    monkeypatch.setattr("builtins.input", forbidden)


def workbook(tmp_path, name, sheets):
    path = tmp_path / name
    book = Workbook()
    book.remove(book.active)
    for title, rows in sheets.items():
        sheet = book.create_sheet(title)
        for row in rows:
            sheet.append(row)
    book.save(path)
    book.close()
    return path


def audits(tmp_path):
    return [json.loads(p.read_text()) for p in sorted(tmp_path.glob("factoryprep/*/*/*_quality.json"))]


def ccb(tmp_path, **extra):
    rows = [[*load_profile("ccb")["columns"]["required"], "Plant"],
            [date(2026, 1, 7), "3600171000", 65.75, 0, 0, 75.75, "3617"],
            [date(2026, 1, 17), "3600171000", 8, 0, 0, 8, "3617"]]
    return workbook(tmp_path, "2026 DSR Time Data v2.xlsx", {
        "CCB 2026 FTE Data": rows, "CCB 2026 Temp Data": rows, **extra,
    })


def sgp(tmp_path, name="sgp.csv", day="20260110", norm="8"):
    path = tmp_path / name
    path.write_text(f"DATE,NORM,OT,DAYFORCEUC1\n{day},{norm},2,1000\n")
    return path


def test_ccb_drop_resolves_temp_latest_week_and_bundled_correction(tmp_path, monkeypatch):
    source = ccb(tmp_path)
    before = source.read_bytes()
    monkeypatch.chdir(tmp_path)  # Explorer cwd must never locate packaged corrections.
    result = runner.invoke(app, ["drop", str(source)])
    assert result.exit_code == 0, result.output
    report = audits(tmp_path)[0]
    assert report["source_sheet"] == "CCB 2026 Temp Data"
    resolution = report["diagnostics"]["input_resolution"]
    assert resolution["week_ending"] == "2026-01-17"
    assert resolution["origins"]["overrides"] == "config_asset"
    assert resolution["origins"]["week_ending"] == "config_latest_source_week"
    assert Path(resolution["overrides"]).name == "approved_corrections.yaml"
    assert sum(i["code"] == "APPROVED_CORRECTION" for i in report["issues"]) == 1
    book = load_workbook(report["output_path"])
    assert book.active["C2"].value == 75.75
    assert book.active["C3"].value == 8
    assert book.active.max_row == 3  # Older weekly rows are retained.
    book.close()
    assert source.read_bytes() == before
    assert "Choose worksheet" not in result.output
    assert "Path to" not in result.output
    assert "Corrections/evidence:" in result.output
    assert "Paid hours (ZPAIDHRS) = 8.0" in result.output
    assert "Paid hours (ZPAIDHRS) = 83.75" in result.output


def test_configured_sheet_missing_fails_without_asking_or_fallback(tmp_path):
    source = ccb(tmp_path)
    book = load_workbook(source)
    del book["CCB 2026 Temp Data"]
    book.save(source)
    book.close()
    result = runner.invoke(app, ["drop", str(source)])
    assert result.exit_code == 2
    assert "sheet_pattern" in result.output
    assert not (tmp_path / "factoryprep").exists()


def test_multiple_configured_sheet_matches_fail(tmp_path):
    rows = [[*load_profile("ccb")["columns"]["required"], "Plant"],
            [date(2026, 1, 7), "3600171000", 65.75, 0, 0, 75.75, "3617"]]
    source = ccb(tmp_path, **{"CCB 2025 Temp Data": rows})
    result = runner.invoke(app, ["drop", str(source)])
    assert result.exit_code == 2
    assert "multiple compatible worksheets" in result.output


@pytest.mark.parametrize("command", ["drop", "prepare"])
def test_default_commands_infer_unique_source_week(tmp_path, command):
    source = sgp(tmp_path)
    args = [command, str(source)] if command == "drop" else [
        command, "--profile", "sgp", "--input", str(source)]
    result = runner.invoke(app, args)
    assert result.exit_code == 0, result.output
    path = next(tmp_path.rglob("*_quality.json"))
    report = json.loads(path.read_text())
    assert report["diagnostics"]["input_resolution"]["week_ending"] == "2026-01-10"


def test_unique_week_policy_rejects_multiple_windows(tmp_path):
    source = sgp(tmp_path)
    source.write_text(source.read_text() + "20260117,8,2,1000\n")
    result = runner.invoke(app, ["drop", str(source)])
    assert result.exit_code == 2
    assert "span 2 reporting weeks" in result.output
    assert "No week was guessed" in result.output
    assert not (tmp_path / "factoryprep").exists()


def test_supplied_week_overrides_inference(tmp_path):
    source = sgp(tmp_path)
    source.write_text(source.read_text() + "20260117,8,2,1000\n")
    result = runner.invoke(app, ["drop", str(source), "--week-ending", "2026-01-10"])
    assert result.exit_code == 0, result.output
    assert audits(tmp_path)[0]["diagnostics"]["input_resolution"]["origins"]["week_ending"] == "cli"


def test_gbr_infers_from_declared_dmy_source_dates(tmp_path):
    source = tmp_path / "export-WorkSegments-Weekly Hours.csv"
    source.write_text("<DATEIN>,<DATEOUT>,<REGHOURS>,<O1HOURS>,<O2HOURS>,<DEPARTMENT>,<JOBCODEDESC>\n"
                      "09/01/2026,09/01/2026,8,2,0,1000,WORK\n")
    result = runner.invoke(app, ["drop", str(source)])
    assert result.exit_code == 0, result.output
    report = audits(tmp_path)[0]
    assert report["profile"] == "gbr"
    assert report["diagnostics"]["input_resolution"]["week_ending"] == "2026-01-10"


def cbg(tmp_path):
    return workbook(tmp_path, "Legrand Starline Invoice #1 WE 01102026.xlsx", {
        "Starline Core2": [["Pay Rate", "Pay Code", "Hours/Units", "Pay Period End Date", "Department"],
                           [12, "REG", 8, date(2026, 1, 10), "BWP"]],
        "Starline SSI 1": [["W/E Date", "BRD", "CHARGECODE", "Straight Hrs", "Overtime Hrs"],
                           [date(2026, 1, 10), 12, "1000", 8, 2]],
    })


def test_cbg_companion_group_resolves_both_components_without_choice(tmp_path):
    jobs = resolve_automatic(cbg(tmp_path))
    assert [job.profile for job in jobs] == ["cbg_core", "cbg_starline"]
    assert {job.week_ending for job in jobs} == {date(2026, 1, 10)}
    assert all(job.provenance["origins"]["week_ending"] == "filename_date_verified_source" for job in jobs)


def test_approved_cbg_default_runs_both_and_unconfirmed_contract_still_blocks(tmp_path):
    source = cbg(tmp_path)
    config = tmp_path / "unconfirmed"
    config.mkdir()
    for name in ("cbg_core", "cbg_starline"):
        spec = load_profile(name)
        if name == "cbg_core":
            spec["reconciliation_contract_confirmed"] = False
        (config / f"{name}.yaml").write_text(yaml.safe_dump(spec))
    result = runner.invoke(app, ["drop", str(source), "--config-dir", str(config)])
    assert result.exit_code == 2
    assert "RECONCILIATION_CONTRACT_UNCONFIRMED" in result.output
    assert len(audits(tmp_path)) == 1  # Fail fast before SSI.
    result = runner.invoke(app, ["drop", str(source)])
    assert result.exit_code == 0, result.output
    assert "2 succeeded" in result.output
    assert "Combined CBG | Plant CBG" in result.output
    assert "Paid hours (ZPAIDHRS) = 16.0 | OT hours (ZOTHRS) = 2.0" in result.output
    prepared = [r for r in audits(tmp_path) if r["status"] == "PREPARED"]
    assert {r["profile"] for r in prepared} == {"cbg_core", "cbg_starline"}
    output, = (tmp_path / "factoryprep").rglob("*.xlsx")
    assert {r["output_path"] for r in prepared} == {str(output)}
    assert "ZWPDHRSDT from 20260104 to 20260110 inclusive" in result.output
    assert result.output.count("ZPAIDHRS") == 1
    assert "COUNT checks duplicates" in result.output
    book = load_workbook(output)
    assert book.sheetnames == ["Core", "Starline SSI"]
    assert book["Core"]["A2"].number_format == "0.00"
    assert book["Starline SSI"]["A2"].number_format == "m/d/yyyy"
    assert book["Starline SSI"]["B2"].number_format == "0.00"
    book.close()
    for report in prepared:
        folder = Path(report["output_path"]).parent
        assert folder.parent == tmp_path / "factoryprep" / "cbg"
        combined = report["diagnostics"]["combined_cbg"]
        assert combined["manual_comparison"] == {"paid_hours": 16, "ot_hours": 2}
        assert "_WE-2026-01-10_" in folder.name
        assert f"Results folder: {folder}" in result.output


@pytest.mark.parametrize("failure", ["ssi", "changed", "write"])
def test_cbg_never_publishes_half_an_invoice(tmp_path, monkeypatch, failure):
    from factoryprep import cbg as invoice

    source = cbg(tmp_path)
    if failure == "ssi":
        book = load_workbook(source)
        book["Starline SSI 1"]["D2"] = "invalid"
        book.save(source)
        book.close()
    elif failure == "changed":
        original = invoice.file_hash
        monkeypatch.setattr(invoice, "file_hash", lambda p: "changed" if p == source else original(p))
    else:
        def fail(*args, **kwargs):
            raise OSError("writer failed")
        monkeypatch.setattr(invoice, "write_prepared", fail)
    before = source.read_bytes()
    result = runner.invoke(app, ["drop", str(source)])
    assert result.exit_code == 2, result.output
    assert "No invoice published" in result.output and "ZPAIDHRS" not in result.output
    reports = audits(tmp_path)
    assert len(reports) == 2
    assert all(r["status"] == "FAILED" and not r["output_path"] for r in reports)
    assert not list((tmp_path / "factoryprep").rglob("*.xlsx"))
    assert source.read_bytes() == before


def test_cbg_pair_preserves_detail_distinguishes_scopes_and_rejects_lookalikes(tmp_path):
    week = date(2026, 1, 10)
    source = workbook(tmp_path, "invoice.xlsx", {
        "Starline Core2": [
            ["Pay Rate", "Pay Code", "Hours/Units", "Pay Period End Date", "Department"],
            [10, "REG", 8, week, "BWP"], [10, "OT", 2, week, "powder coating"],
            [10, "R-EG", 99, week, "BWP"], [10, "OT", 99, week, "B.W.P."],
        ],
        "Starline SSI 1": [
            ["W/E Date", "BRD", "Charge Code", "Straight Hrs", "Overtime Hrs", "Shift"],
            [week, 12, 1000, 3, 1, "Day"], [week, 12, "10-00", 99, 99, "Day"],
            [week, 12, "1360", 99, 99, "Day"],
        ],
    })
    result = runner.invoke(app, ["drop", str(source)])
    assert result.exit_code == 0, result.output
    report, other = audits(tmp_path)
    combined = report["diagnostics"]["combined_cbg"]
    assert (combined["paid_hours"], combined["ot_hours"]) == (11, 1)
    assert combined["manual_comparison"] == {"paid_hours": 11, "ot_hours": 3}
    assert combined == other["diagnostics"]["combined_cbg"]
    book = load_workbook(report["output_path"])
    assert book["Core"].max_row == 5
    assert book["Starline SSI"].max_row == 4
    assert book["Starline SSI"].max_column == 5
    assert book["Starline SSI"]["C1"].value == "Charge Code"
    assert book["Starline SSI"]["C3"].value == "10-00"
    book.close()


def test_cbg_filename_conflicting_with_source_date_fails_before_output(tmp_path):
    source = cbg(tmp_path)
    renamed = source.with_name(source.name.replace("01102026", "01172026"))
    source.rename(renamed)
    result = runner.invoke(app, ["drop", str(renamed)])
    assert result.exit_code == 2
    assert "conflicts with source" in result.output
    assert not (tmp_path / "factoryprep").exists()


def test_cbg_wrong_explicit_week_cannot_publish_false_zero(tmp_path):
    source = cbg(tmp_path)
    result = runner.invoke(app, ["drop", str(source), "--week-ending", "2026-02-28"])
    assert result.exit_code == 2
    assert "no detail for the week ending 2026-02-28" in result.output
    assert not list((tmp_path / "factoryprep").rglob("*.xlsx"))


def test_cbg_renamed_invoice_falls_back_only_to_unique_week_ending(tmp_path):
    source = cbg(tmp_path)
    renamed = source.with_name("invoice.xlsx")
    source.rename(renamed)
    jobs = resolve_automatic(renamed)
    assert len(jobs) == 2
    assert all(job.week_ending == date(2026, 1, 10) for job in jobs)


def test_reno_chooses_latest_source_header_then_validates_all_days(tmp_path):
    source = workbook(tmp_path, "Temps-timecards-241122.xlsx", {
        "Old": [["Name", *[date(2026, 1, 4) + timedelta(days=n) for n in range(7)]], ["Synthetic A", *([8] * 7)]],
        "New": [["Name", *[date(2026, 1, 11) + timedelta(days=n) for n in range(7)]], ["Synthetic B", *([8] * 7)]],
    })
    result = runner.invoke(app, ["drop", str(source)])
    assert result.exit_code == 0, result.output
    report = audits(tmp_path)[0]
    assert report["source_sheet"] == "New"
    assert report["diagnostics"]["input_resolution"]["week_ending"] == "2026-01-17"


def test_reno_saturday_friday_header_defaults_only_the_missing_ending_saturday(tmp_path):
    source = workbook(tmp_path, "reno.xlsx", {
        "Timecard": [["Name", *[date(2026, 1, 3) + timedelta(days=n) for n in range(7)]], ["Synthetic", *([8] * 7)]],
    })
    result = runner.invoke(app, ["drop", str(source)])
    assert result.exit_code == 0, result.output
    assert "WARNING: MISSING_WEEK_DATES" in result.output
    assert "Saturday 2026-01-10 was set to 0" in result.output
    report, = audits(tmp_path)
    assert report["diagnostics"]["weekly_paid_hours"] == 48
    assert report["diagnostics"]["defaulted_sunday_paid_hours_date"] is None
    assert report["diagnostics"]["defaulted_saturday_paid_hours_date"] == "2026-01-10"


def test_taiwan_uses_confirmed_rolling_span_and_retains_observed_sunday(tmp_path):
    source = tmp_path / "Production Hours Update - 20260104.csv"
    source.write_text("Date,Earn_Hours,Paid_Hours,Overtime_Hours\n" + "".join(
        f"01/{day:02}/2026,8,8,0\n" for day in range(4, 11)))
    result = runner.invoke(app, ["drop", str(source)])
    assert result.exit_code == 0, result.output
    report = audits(tmp_path)[0]
    assert report["diagnostics"]["input_resolution"]["week_ending"] is None
    assert report["rows_out"] == 7
    assert report["diagnostics"]["date_continuity"]["observed_excluded_dates"] == ["2026-01-04"]
    folder = Path(report["output_path"]).parent
    assert folder.parent == tmp_path / "factoryprep" / "taiwan"
    assert "_Span-2026-01-04_to_2026-01-10_" in folder.name


def test_taiwan_unreadable_span_still_writes_a_quality_report(tmp_path):
    source = tmp_path / "taiwan.csv"
    source.write_text("Date,Earn_Hours,Paid_Hours,Overtime_Hours\ninvalid,8,8,0\n")
    result = runner.invoke(app, ["drop", str(source)])
    assert result.exit_code == 2, result.output
    report_path, = tmp_path.glob("factoryprep/taiwan/*_Unscoped_*/*_quality.json")
    report = json.loads(report_path.read_text())
    assert report["status"] == "FAILED" and report["output_path"] is None
    assert report["summary"]["errors"] > 0


@pytest.mark.parametrize("name,code,location", [
    ("dayforce_ccb", "1000 > Direct Labor", "DPC CCB"),
    ("dayforce_non_ccb", "1025 > Plugs", "DPC BUS"),
])
def test_dayforce_uses_source_bound_evidence_sidecar(tmp_path, name, code, location):
    source = tmp_path / f"{name}.csv"
    source.write_text("Cost_Center,Pay_Date,Location,Pay_Category,Normal\n"
                      f"{code},01/10/2026,{location},Reg,8\n")
    evidence = source.with_name(source.stem + ".evidence.yaml")
    evidence.write_text(yaml.safe_dump({"source_evidence": {
        "sha256": hashlib.sha256(source.read_bytes()).hexdigest(),
        "refreshed_at": "2026-01-11T09:00:00+05:30", "approved_by": "synthetic owner"}}))
    result = runner.invoke(app, ["drop", str(source)])
    assert result.exit_code == 0, result.output
    assert audits(tmp_path)[0]["diagnostics"]["input_resolution"]["origins"]["overrides"] == "source_sidecar"
    evidence.write_text(evidence.read_text().replace("sha256:", "sha256: wrong #"))
    result = runner.invoke(app, ["drop", str(source)])
    assert result.exit_code == 2


def test_missing_dayforce_evidence_reports_exact_configured_path(tmp_path):
    source = tmp_path / "dayforce_ccb.csv"
    source.write_text("Cost_Center,Pay_Date,Location,Pay_Category,Normal\n"
                      "1000 > Direct Labor,01/10/2026,DPC CCB,Reg,8\n")
    result = runner.invoke(app, ["drop", str(source)])
    assert result.exit_code == 2
    assert "dayforce_ccb.evidence.yaml" in result.output
    assert not (tmp_path / "factoryprep").exists()


def jz(tmp_path, year="2026", week="8"):
    rows = [[None] * 9 for _ in range(26)]
    rows[5][0] = "Invoiced 2026"
    rows[6][0], rows[6][8] = "week hrs", 8
    for label, index in load_profile("jz")["weekly_source"]["category_rows"].items():
        rows[index - 1][0], rows[index - 1][8] = label, 100
        rows[index][0], rows[index][8] = "OT", 2
    return workbook(tmp_path, f"Labor In Plant Support {year} WK {week}.xlsx", {
        "Markup Calc - Payroll In 2026": rows})


def test_jz_uses_configured_calendar_and_filename_week(tmp_path):
    source = jz(tmp_path)
    request = resolve_automatic(source)[0]
    assert request.week_ending == date(2026, 2, 28)
    result = runner.invoke(app, ["drop", str(source), "--allow-warnings"])
    assert result.exit_code == 0, result.output
    assert audits(tmp_path)[0]["diagnostics"]["paid_total"] == 500


@pytest.mark.parametrize("year,week,reason", [("2027", "8", "configured JZ calendar"),
                                             ("2026", "9", "no unique source column")])
def test_jz_never_guesses_calendar_or_last_populated_column(tmp_path, year, week, reason):
    result = runner.invoke(app, ["drop", str(jz(tmp_path, year, week))])
    assert result.exit_code == 2
    assert reason in result.output
    assert not (tmp_path / "factoryprep").exists()


def test_fail_fast_preserves_success_and_stops_later_files(tmp_path):
    good = sgp(tmp_path, "first.csv")
    bad = sgp(tmp_path, "bad.csv", norm="-8")
    later = sgp(tmp_path, "later.csv")
    result = runner.invoke(app, ["drop", str(good), str(bad), str(later)])
    assert result.exit_code == 2
    assert "NEGATIVE_VALUE" in result.output
    assert "1 succeeded; 1 failed" in result.output
    assert {r["status"] for r in audits(tmp_path)} == {"PREPARED", "FAILED"}
    assert not any(Path(r["input_path"]).name == later.name for r in audits(tmp_path))


def test_error_cause_is_visible_before_informational_events():
    report = engine.RunReport("sgp", "source")
    for n in range(40):
        report.add("INFO", "DETAIL", str(n))
    report.add("ERROR", "ROOT_CAUSE", "Invalid source number", 2, "NORM")
    rendered = engine.format_report(report, concise=True)
    assert "ROOT_CAUSE" in rendered
    assert "DETAIL" not in rendered
    assert "40 informational" in rendered


def test_external_asset_changed_after_resolution_is_rejected(tmp_path, monkeypatch):
    source = ccb(tmp_path)
    config = tmp_path / "profiles"
    config.mkdir()
    (config / "ccb.yaml").write_text(yaml.safe_dump(load_profile("ccb")))
    asset = tmp_path / "approved_corrections.yaml"
    shutil.copyfile(ROOT / "config/examples/approved_corrections.yaml", asset)
    def changed(**kwargs):
        asset.write_text(asset.read_text() + "\n# changed after preflight\n")
        return engine.run(**kwargs)
    monkeypatch.setattr(drop, "run", changed)
    result = runner.invoke(app, ["drop", str(source), "--config-dir", str(config)])
    assert result.exit_code == 2
    assert "changed after input selection" in result.output
    assert not list(tmp_path.glob("factoryprep/*/*/*prepared.xlsx"))


def test_unknown_dayforce_names_remain_ambiguous(tmp_path):
    source = tmp_path / "unknown.csv"
    source.write_text("Cost_Center,Pay_Date,Location,Pay_Category,Normal\n"
                      "1000 > Direct Labor,01/10/2026,DPC CCB,Reg,8\n")
    result = runner.invoke(app, ["drop", str(source)])
    assert result.exit_code == 2
    assert "Ambiguous matching workflows" in result.output


@pytest.mark.parametrize("automation", [
    [], {}, {"period": {"strategy": "guess"}},
    {"period": {"strategy": "none", "column": "ignored"}},
    {"period": {"strategy": "fixed", "value": "2026-01-11"}},
    {"period": {"strategy": "source_unique_week"}},
    {"period": {"strategy": "filename_date", "pattern": "[", "format": "%Y%m%d"}},
    {"period": {"strategy": "filename_date", "pattern": "[0-9]+", "format": "%Y%m%d"}},
    {"period": {"strategy": "none"}, "sheet_selection": "latest_date_header"},
    {"period": {"strategy": "none"}, "sheet_pattern": "["},
    {"period": {"strategy": "none"}, "overrides": "../escape.yaml"},
    {"period": {"strategy": "none"}, "evidence": "{unknown}.yaml"},
    {"period": {"strategy": "none"}, "evidence": "{stem.yaml"},
    {"period": {"strategy": "none"}, "overrides": "fix.yaml", "evidence": "refresh.yaml"},
])
def test_invalid_automation_fails_closed(tmp_path, automation):
    spec = load_profile("sgp")
    spec["automation"] = automation
    (tmp_path / "sgp.yaml").write_text(yaml.safe_dump(spec))
    with pytest.raises(ConfigError):
        load_profile("sgp", tmp_path)


def test_readonly_legacy_xls_preserves_types_formats_and_source(tmp_path):
    source = tmp_path / "sgp.xls"
    shutil.copyfile(ROOT / "tests/fixtures/synthetic_sgp.xls", source)
    before = source.read_bytes()
    book = read_book(source)
    assert book.sheets[0].rows[1][0].value == datetime(2026, 1, 10)
    assert book.sheets[0].rows[1][0].fill_rgb is not None
    types = book.sheets[1]
    assert types.rows[1][1].value is True
    assert types.rows[3][1].value == time(12)
    result = runner.invoke(app, ["drop", str(source)])
    assert result.exit_code == 0, result.output
    assert audits(tmp_path)[0]["diagnostics"]["input_resolution"]["week_ending"] == "2026-01-10"
    assert source.read_bytes() == before
    with pytest.raises(SourceError, match="cached values"):
        read_book(source, data_only=False)


def fagl_sources(tmp_path):
    spec = load_profile("fagl")
    paths = []
    for company, currency in (("3600", "USD"), ("5600", "EUR"), ("7600", "TWD")):
        path = workbook(tmp_path, f"{company}.XLSX", {"Sheet1": [spec["source_headers"],
            ["0131000", "0001", company + "01", "03000", "", "001-ABC", "", "10", currency,
             1.235, 1.235, 0, 0, 0, "", "PDU", "PAC"],
            ["0131000", "", "", "", "", "", "", "", currency, 1.235, 1.235, 0, 0, 0, "", "", ""],
            ["", "", "", "", "", "", "", "", currency, 1.235, 1.235, 0, 0, 0, "", "", ""],
        ]})
        book = load_workbook(path)
        book.active["A3"].fill = PatternFill("solid", fgColor="FFFF99")
        book.active["A4"].fill = PatternFill("solid", fgColor="FFFF00")
        book.save(path)
        book.close()
        paths.append(path)
    return paths


def test_fagl_drop_groups_companies_once_and_uses_explicit_period_sidecar(tmp_path):
    paths = fagl_sources(tmp_path)
    (tmp_path / "fagl-period.yaml").write_text("year_month: '202611'\n")
    before = {p: p.read_bytes() for p in paths}
    result = runner.invoke(app, ["drop", *map(str, paths)])
    assert result.exit_code == 0, result.output
    assert "1 succeeded" in result.output
    report = audits(tmp_path)[0]
    assert report["diagnostics"]["year_month"] == "202611"
    assert report["diagnostics"]["period_source"] == "source_sidecar_config"
    folder = Path(report["output_path"]).parent
    assert folder.parent == tmp_path / "factoryprep" / "fagl"
    assert "_Month-2026-11_" in folder.name
    assert (folder / "resolved-fagl-run.yaml").is_file()
    book = load_workbook(report["output_path"])
    assert book.sheetnames == ["3600", "5600", "7600"]
    book.close()
    assert {p: p.read_bytes() for p in paths} == before


def test_fagl_missing_month_never_uses_today_or_folder_date(tmp_path):
    paths = fagl_sources(tmp_path)
    result = runner.invoke(app, ["drop", str(paths[0])])
    assert result.exit_code == 2
    assert "fagl-period.yaml" in result.output
    assert "no month was guessed" in result.output
    assert not (tmp_path / "factoryprep").exists()


def test_fagl_missing_company_fails_before_output(tmp_path):
    paths = fagl_sources(tmp_path)
    paths[-1].unlink()
    (tmp_path / "fagl-period.yaml").write_text("year_month: '202611'\n")
    result = runner.invoke(app, ["drop", str(paths[0])])
    assert result.exit_code == 2
    assert "missing company 7600" in result.output
    assert not (tmp_path / "factoryprep").exists()


def test_fagl_changed_month_config_blocks_publication(tmp_path, monkeypatch):
    paths = fagl_sources(tmp_path)
    period = tmp_path / "fagl-period.yaml"
    period.write_text("year_month: '202611'\n")
    original = fagl.write_prepared_sheets
    def changed(*args, **kwargs):
        original(*args, **kwargs)
        period.write_text("year_month: '202612'\n")
    monkeypatch.setattr(fagl, "write_prepared_sheets", changed)
    result = runner.invoke(app, ["drop", str(paths[0])])
    assert result.exit_code == 2
    assert "Source changed during preparation" in result.output
    assert not list(tmp_path.glob("factoryprep/fagl/*/FAGL_MM_RECON.xlsx"))


@pytest.mark.parametrize("value", [None, "", "202613", True, "26-11", "000011"])
def test_month_sidecar_rejects_unknown_or_invalid_period(tmp_path, value):
    path = tmp_path / "fagl-period.yaml"
    path.write_text(yaml.safe_dump({"year_month": value}))
    with pytest.raises(ConfigError, match="actual YYYYMM"):
        load_reporting_period(path)


def test_fagl_can_take_month_directly_from_profile(tmp_path):
    paths = fagl_sources(tmp_path)
    config = tmp_path / "profiles"
    config.mkdir()
    spec = load_profile("fagl")
    spec["automation"]["year_month"] = "202611"
    (config / "fagl.yaml").write_text(yaml.safe_dump(spec))
    result = runner.invoke(app, ["drop", str(paths[0]), "--config-dir", str(config)])
    assert result.exit_code == 0, result.output
    assert audits(tmp_path)[0]["diagnostics"]["period_source"] == "profile_config"


def test_fagl_conflicting_profile_and_sidecar_month_fails(tmp_path):
    paths = fagl_sources(tmp_path)
    config = tmp_path / "profiles"
    config.mkdir()
    spec = load_profile("fagl")
    spec["automation"]["year_month"] = "202612"
    (config / "fagl.yaml").write_text(yaml.safe_dump(spec))
    (tmp_path / "fagl-period.yaml").write_text("year_month: '202611'\n")
    result = runner.invoke(app, ["drop", str(paths[0]), "--config-dir", str(config)])
    assert result.exit_code == 2
    assert "month conflicts" in result.output
    assert not (tmp_path / "factoryprep").exists()


@pytest.mark.parametrize("length", [0, 8, 128, 1024])
def test_truncated_legacy_file_is_a_clear_source_error(tmp_path, length):
    source = tmp_path / "sgp.xls"
    source.write_bytes((ROOT / "tests/fixtures/synthetic_sgp.xls").read_bytes()[:length])
    with pytest.raises(SourceError, match="legacy XLS"):
        read_book(source)


def test_frozen_application_uses_embedded_defaults_despite_adjacent_config(tmp_path, monkeypatch):
    import sys

    from factoryprep.config import automation_asset, profiles_directory
    config = tmp_path / "config/profiles"
    config.mkdir(parents=True)
    (config / "ccb.yaml").write_text("invalid adjacent config\n")
    (config.parent / "approved_corrections.yaml").write_text("invalid adjacent corrections\n")
    monkeypatch.setattr(sys, "frozen", True, raising=False)
    monkeypatch.setattr(sys, "executable", str(tmp_path / "factoryprep.exe"))
    assert profiles_directory() == ROOT / "src/factoryprep/profiles"
    assert automation_asset("approved_corrections.yaml") == ROOT / "src/factoryprep/assets/approved_corrections.yaml"
    assert load_profile("ccb")["id"] == "ccb"


@pytest.mark.parametrize("day,success", [(date(2026, 1, 10), True), (date(2026, 1, 11), False), (None, False)])
def test_reviewed_jz_raw_mapping_infers_its_week_cell(tmp_path, day, success):
    spec = load_profile("jz")
    spec["source_mode"] = "raw_cells"
    spec["source_schema_status"] = "confirmed"  # Synthetic reviewed contract only.
    spec["automation"]["period"] = {"strategy": "jz_raw_cell"}
    labels = list(spec["category_mapping"])
    spec["raw_source"] = {"sheet": "Raw", "approval": "synthetic mapping", "date_input": "YMD",
                          "week_ending_cell": "A1", "categories": {
        label: {"label_cell": f"A{n}", "paid_cell": f"B{n}", "ot_cell": f"C{n}"}
        for n, label in enumerate(labels, 2)}}
    config = tmp_path / "profiles"
    config.mkdir()
    (config / "jz.yaml").write_text(yaml.safe_dump(spec))
    source = workbook(tmp_path, "jz.xlsx", {"Raw": [[day], *[[label, 100, 2] for label in labels]]})
    result = runner.invoke(app, ["drop", str(source), "--config-dir", str(config)])
    assert result.exit_code == (0 if success else 2), result.output
    if success:
        assert audits(tmp_path)[0]["diagnostics"]["input_resolution"]["origins"]["week_ending"] == "source_mapped_week_cell"
    else:
        assert not (tmp_path / "factoryprep").exists()
