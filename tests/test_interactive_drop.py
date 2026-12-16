"""Filename/layout agreement, guided input and noninteractive drop contracts."""
import hashlib
import json
from datetime import date, timedelta

import pytest
import yaml
from openpyxl import Workbook
from typer.testing import CliRunner

from factoryprep import interactive
from factoryprep.cli import app
from factoryprep.config import ConfigError, load_profile
from factoryprep.detect import DetectionError, detect_profile, filename_rule

runner = CliRunner()


def sgp(tmp_path, name="Attendance 23 - 29 Nov 2026.csv"):
    path = tmp_path / name
    path.write_text("DATE,NORM,OT,DAYFORCEUC1\n20261205,8,2,1000\n", encoding="utf-8")
    return path


def reports(tmp_path):
    return [json.loads(p.read_text()) for p in tmp_path.glob("factoryprep/*/*/*_quality.json")]


@pytest.mark.parametrize("profile,name", [
    ("sgp", "Attendance 23 - 29 Nov 2026.xlsx"),
    ("gbr", "export-WorkSegments-Weekly Hours.csv"),
    ("ccb", "2026 DSR Time Data v2.xlsx"),
    ("cbg_core", "Legrand Starline Invoice #1422 WE 11282026.xlsx"),
    ("cbg_starline", "Legrand Starline Invoice #1422 WE 11282026.xlsx"),
    ("reno", "Temps-timecards-241122.xlsx"),
    ("jz", "Labor  In Plant Support 2026 WK 46.xlsx"),
    ("jz", "Labour-In-Plant-Support-2027-WK-1.xlsx"),
    ("taiwan", "Production Hours Update - 20261108.csv"),
    ("dayforce_ccb", "Dayforce_OData 1_CCB.xlsx"),
    ("dayforce_non_ccb", "Dayforce_OData 1_REST_Non_CCB.xlsx"),
])
def test_observed_and_documented_filename_patterns(profile, name, tmp_path):
    assert filename_rule(tmp_path / name, load_profile(profile))


@pytest.mark.parametrize("name", ["Dayforce_OData 1_REST_Non_CCB.xlsx",
                                  "dayforce_non_ccb.csv", "dayforce_ccbextra.xlsx"])
def test_ccb_pattern_does_not_select_non_ccb_or_lookalikes(name, tmp_path):
    assert filename_rule(tmp_path / name, load_profile("dayforce_ccb")) is None


def test_directory_name_is_not_a_filename_rule(tmp_path):
    assert filename_rule(tmp_path / "sgp" / "unknown.csv", load_profile("sgp")) is None


def test_matching_name_does_not_override_wrong_layout(tmp_path):
    source = tmp_path / "sgp_wrong.csv"
    source.write_text("DATEIN,DATEOUT,REGHOURS,O1HOURS,O2HOURS\n05/12/2026,05/12/2026,8,0,0\n")
    with pytest.raises(DetectionError, match="Filename"):
        detect_profile(source)
    result = runner.invoke(app, ["drop", str(source), "--no-interactive"])
    assert result.exit_code == 2
    assert not (tmp_path / "factoryprep").exists()
    result = runner.invoke(app, ["drop", str(source), "--interactive", "--allow-warnings"],
                           input="1\n2026-12-05\n")
    assert result.exit_code == 0, result.output
    assert reports(tmp_path)[0]["profile"] == "gbr"
    assert reports(tmp_path)[0]["diagnostics"]["input_resolution"]["origins"]["profile"] == "operator"


def test_missing_week_reprompts_then_prepares_and_records_origin(tmp_path):
    source = sgp(tmp_path)
    before = source.read_bytes()
    result = runner.invoke(app, ["drop", str(source), "--interactive"],
                           input="\n2026-02-30\n2026-12-06\n2026-12-05\n")
    assert result.exit_code == 0, result.output
    assert result.output.count("Please try again") == 3
    report = reports(tmp_path)[0]
    resolution = report["diagnostics"]["input_resolution"]
    assert resolution["origins"]["profile"] == "filename_and_layout"
    assert resolution["origins"]["week_ending"] == "operator"
    assert resolution["week_ending"] == "2026-12-05"
    assert len(list(tmp_path.glob("factoryprep/sgp/*_WE-2026-12-05_*/*_quality.json"))) == 1
    assert source.read_bytes() == before
    assert "Quality report:" in result.output


def test_complete_options_never_prompt(tmp_path, monkeypatch):
    source = sgp(tmp_path)
    def forbidden():
        pytest.fail("A fully specified run prompted")
    monkeypatch.setattr("builtins.input", forbidden)
    result = runner.invoke(app, ["drop", str(source), "--interactive", "--week-ending", "2026-12-05"])
    assert result.exit_code == 0, result.output
    assert reports(tmp_path)[0]["diagnostics"]["input_resolution"]["origins"]["week_ending"] == "cli"


def test_source_week_without_terminal_is_inferred_without_reading_stdin(tmp_path, monkeypatch):
    source = sgp(tmp_path)
    monkeypatch.setattr(interactive, "is_interactive", lambda: False)
    def forbidden():
        pytest.fail("Noninteractive execution tried to read stdin")
    monkeypatch.setattr("builtins.input", forbidden)
    result = runner.invoke(app, ["drop", str(source), "--no-interactive"])
    assert result.exit_code == 0, result.output
    assert reports(tmp_path)[0]["diagnostics"]["input_resolution"]["week_ending"] == "2026-12-05"


def test_terminal_default_has_no_questions(tmp_path, monkeypatch):
    source = sgp(tmp_path)
    def forbidden():
        pytest.fail("Automatic drop must not ask questions")
    monkeypatch.setattr("builtins.input", forbidden)
    result = runner.invoke(app, ["drop", str(source)])
    assert result.exit_code == 0, result.output


@pytest.mark.parametrize("answer", ["cancel\n", "", "\x03"])
def test_cancel_and_eof_do_not_loop_or_process_later_files(tmp_path, answer):
    first = sgp(tmp_path, "first.csv")
    second = sgp(tmp_path, "second.csv")
    result = runner.invoke(app, ["drop", str(first), str(second), "--interactive"], input=answer)
    assert result.exit_code == 2, result.output
    assert "Drop cancelled" in result.output
    assert not (tmp_path / "factoryprep").exists()
    assert str(second) not in result.output


def test_skip_continues_and_period_is_resolved_per_file(tmp_path):
    files = [sgp(tmp_path, name) for name in ("first.csv", "second.csv", "third.csv")]
    result = runner.invoke(app, ["drop", *map(str, files), "--interactive"],
                           input="skip\n2026-12-05\n2026-12-12\n")
    assert result.exit_code == 2, result.output
    assert "2 succeeded; 0 failed; 1 skipped" in result.output
    assert {r["diagnostics"]["input_resolution"]["week_ending"] for r in reports(tmp_path)} == {
        "2026-12-05", "2026-12-12"}


def test_multiple_worksheets_choose_exact_name_without_losing_answers(tmp_path):
    source = tmp_path / "2026 DSR Time Data v2.xlsx"
    wb = Workbook()
    wb.active.title = "FTE"
    wb.create_sheet("Temp")
    for sheet in wb:
        sheet.append(load_profile("ccb")["columns"]["required"])
        sheet.append([date(2026, 12, 5), "3600161001", 8, 2, 0, 10])
    wb.save(source)
    result = runner.invoke(app, ["drop", str(source), "--interactive"],
                           input="9\nTemp\n2026-12-05\nnone\n")
    assert result.exit_code == 0, result.output
    assert reports(tmp_path)[0]["source_sheet"] == "Temp"
    assert reports(tmp_path)[0]["diagnostics"]["input_resolution"]["origins"]["sheet"] == "operator"


def test_reno_single_complete_source_week_needs_no_period_question(tmp_path):
    source = tmp_path / "Temps-timecards-241122.xlsx"
    wb = Workbook()
    wb.active.append(["Name", *[date(2026, 11, 29) + timedelta(days=n) for n in range(7)]])
    wb.active.append(["Synthetic person", *([8] * 7)])
    wb.save(source)
    result = runner.invoke(app, ["drop", str(source), "--interactive"])
    assert result.exit_code == 0, result.output
    assert reports(tmp_path)[0]["diagnostics"]["input_resolution"]["origins"]["week_ending"] == "source_date_header"


def test_shared_cbg_name_requires_workflow_choice(tmp_path):
    source = tmp_path / "Legrand Starline Invoice #1422 WE 11282026.xlsx"
    wb = Workbook()
    wb.active.title = "Core"
    wb.active.append(["Pay Rate", "Pay Code", "Hours/Units"])
    wb.active.append([15, "REG", 8])
    wb.create_sheet("SSI").append(["W/E Date", "BRD"])
    wb["SSI"].append([date(2026, 12, 5), 15])
    wb.save(source)
    result = runner.invoke(app, ["drop", str(source), "--interactive", "--allow-warnings"],
                           input="cbg_starline\n2026-12-05\n")
    assert result.exit_code == 0, result.output
    assert reports(tmp_path)[0]["profile"] == "cbg_starline"


def test_dayforce_asks_for_existing_source_bound_evidence(tmp_path):
    source = tmp_path / "Dayforce_OData 1_CCB.csv"
    source.write_text("Cost_Center,Pay_Date,Location,Pay_Category,Normal\n"
                      "1000 > Direct Labor,12/05/2026,DPC CCB,Reg,8\n")
    evidence = tmp_path / "refresh evidence.yaml"
    evidence.write_text(yaml.safe_dump({"source_evidence": {
        "sha256": hashlib.sha256(source.read_bytes()).hexdigest(),
        "refreshed_at": "2026-12-06T09:00:00+05:30", "approved_by": "synthetic test"}}))
    bad = tmp_path / "wrong.yaml"
    bad.write_text("corrections: []\n")
    result = runner.invoke(app, ["drop", str(source), "--interactive"],
                           input=f'2026-12-05\n{bad}\n"{evidence}"\n')
    assert result.exit_code == 0, result.output
    resolution = reports(tmp_path)[0]["diagnostics"]["input_resolution"]
    assert resolution["origins"]["overrides"] == "operator"
    assert resolution["overrides_sha256"] == hashlib.sha256(evidence.read_bytes()).hexdigest()


def test_source_changed_while_answering_blocks_output(tmp_path, monkeypatch):
    source = sgp(tmp_path)
    def answer():
        source.write_text(source.read_text().replace(",8,2,", ",9,2,"))
        return "2026-12-05"
    monkeypatch.setattr("builtins.input", answer)
    result = runner.invoke(app, ["drop", str(source), "--interactive"])
    assert result.exit_code == 2
    assert "changed after input selection" in result.output
    assert reports(tmp_path)[0]["status"] == "FAILED"
    assert not list(tmp_path.glob("factoryprep/*/*/*.xlsx"))


@pytest.mark.parametrize("detection", [
    [], {}, {"filename_patterns": []}, {"filename_patterns": ["["]},
    {"filename_patterns": [".*"]}, {"filename_patterns": ["sgp", "sgp"]},
    {"filename_patterns": ["sgp"], "typo": True}, {"filename_patterns": [1]},
])
def test_invalid_detection_config_fails_before_source_read(tmp_path, detection):
    spec = load_profile("sgp")
    spec["detection"] = detection
    (tmp_path / "sgp.yaml").write_text(yaml.safe_dump(spec))
    with pytest.raises(ConfigError):
        load_profile("sgp", tmp_path)


def test_excluded_filename_rule_can_fall_back_to_layout(tmp_path):
    spec = load_profile("sgp")
    spec["detection"]["exclude_filename_patterns"] = ["sgp prepared"]
    assert filename_rule(tmp_path / "sgp_prepared.xlsx", spec) is None


def test_damaged_legacy_xls_has_clear_error(tmp_path):
    source = tmp_path / "Attendance 23 - 29 Nov 2026.xls"
    source.write_bytes(b"synthetic legacy placeholder")
    result = runner.invoke(app, ["drop", str(source), "--interactive"])
    assert result.exit_code == 2
    assert "Invalid or unsupported legacy XLS" in result.output
    assert not (tmp_path / "factoryprep").exists()
