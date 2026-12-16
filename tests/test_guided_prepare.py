"""Guided corrections use reviewed YAML without weakening preparation gates."""
import hashlib
import json
from datetime import date
from pathlib import Path

import pytest
import yaml
from openpyxl import load_workbook
from typer.testing import CliRunner

from factoryprep import cli, interactive
from factoryprep.cli import app
from factoryprep.config import load_profile

runner = CliRunner()
EXAMPLE = Path(__file__).resolve().parents[1] / "config/examples/approved_corrections.yaml"


@pytest.fixture
def ccb_source(workbook_factory):
    return workbook_factory("ccb source", [*load_profile("ccb")["columns"]["required"], "Plant"], [
        [date(2026, 1, 7), "3600171000", 65.75, 0, 0, 75.75, "3617"],
        [date(2026, 1, 8), "3600171000", 8, 0, 0, 8, "3617"],
    ])


def prepared_report(source):
    return json.loads(source.with_name(source.stem + "_ccb_prepared_quality.json").read_text())


def test_prepare_guides_week_and_example_then_changes_one_cell(ccb_source):
    before = hashlib.sha256(ccb_source.read_bytes()).hexdigest()
    result = runner.invoke(app, ["prepare", "--profile", "ccb", "--input", str(ccb_source),
                                 "--interactive"], input=f"2026-01-10\n{EXAMPLE}\n")
    assert result.exit_code == 0, result.output
    report = prepared_report(ccb_source)
    resolution = report["diagnostics"]["input_resolution"]
    assert resolution["origins"]["overrides"] == "operator"
    assert resolution["overrides_sha256"] == hashlib.sha256(EXAMPLE.read_bytes()).hexdigest()
    assert sum(i["code"] == "APPROVED_CORRECTION" for i in report["issues"]) == 1
    assert "65.75 -> 75.75" in result.output
    assert "Ready to prepare" in result.output
    wb = load_workbook(ccb_source.with_name(ccb_source.stem + "_ccb_prepared.xlsx"))
    assert wb.active["C2"].value == 75.75
    assert wb.active["C3"].value == 8
    assert wb.active["F2"].value == 75.75
    wb.close()
    assert hashlib.sha256(ccb_source.read_bytes()).hexdigest() == before


def test_drop_enter_explicitly_selects_existing_repo_example(ccb_source, monkeypatch):
    monkeypatch.chdir(EXAMPLE.parents[2])
    result = runner.invoke(app, ["drop", str(ccb_source), "--interactive"],
                           input="2026-01-10\n\n")
    assert result.exit_code == 0, result.output
    report = json.loads(next(ccb_source.parent.glob("factoryprep/ccb/*/*_quality.json")).read_text())
    assert Path(report["diagnostics"]["input_resolution"]["overrides"]) == EXAMPLE


def test_no_example_in_current_directory_requires_path_or_none(ccb_source, monkeypatch):
    monkeypatch.chdir(ccb_source.parent)
    result = runner.invoke(app, ["prepare", "--profile", "ccb", "--input", str(ccb_source),
                                 "--interactive"], input=f"2026-01-10\n\n{EXAMPLE}\n")
    assert result.exit_code == 0, result.output
    assert "Please try again" in result.output
    assert "Enter to use" not in result.output


def test_none_keeps_values_and_arithmetic_gate(ccb_source):
    result = runner.invoke(app, ["prepare", "--profile", "ccb", "--input", str(ccb_source),
                                 "--interactive"], input="2026-01-10\nnone\n")
    assert result.exit_code == 2, result.output
    report = prepared_report(ccb_source)
    assert report["diagnostics"]["input_resolution"]["origins"]["overrides"] == "operator_none"
    assert not any(i["code"] == "APPROVED_CORRECTION" for i in report["issues"])
    assert not ccb_source.with_name(ccb_source.stem + "_ccb_prepared.xlsx").exists()


@pytest.mark.parametrize("kind", ["wrong_profile", "empty", "malformed", "missing"])
def test_invalid_corrections_retry_before_running(ccb_source, tmp_path, kind):
    path = tmp_path / "bad.yaml"
    content = yaml.safe_load(EXAMPLE.read_text())
    if kind == "wrong_profile":
        content["corrections"][0]["profile"] = "gbr"
    elif kind == "empty":
        content = {"corrections": []}
    elif kind == "malformed":
        content = {"corrections": "invalid"}
    if kind != "missing":
        path.write_text(yaml.safe_dump(content))
    result = runner.invoke(app, ["prepare", "--profile", "ccb", "--input", str(ccb_source),
                                 "--interactive"], input=f"2026-01-10\n{path}\n{EXAMPLE}\n")
    assert result.exit_code == 0, result.output
    assert "Please try again" in result.output


@pytest.mark.parametrize("kind,code", [("no_match", "OVERRIDE_MATCH_FAILURE"),
                                      ("duplicate", "OVERRIDE_MATCH_FAILURE"),
                                      ("wrong_old", "OVERRIDE_OLD_VALUE_MISMATCH"),
                                      ("negative", "INVALID_CORRECTION_VALUE")])
def test_correction_guard_failures_block_candidate(ccb_source, tmp_path, kind, code):
    content = yaml.safe_load(EXAMPLE.read_text())
    fix = content["corrections"][0]
    if kind == "no_match":
        fix["match"]["Plant"] = "wrong"
    elif kind == "duplicate":
        wb = load_workbook(ccb_source)
        wb.active.append([cell.value for cell in wb.active[2]])
        wb.save(ccb_source)
        wb.close()
    elif kind == "wrong_old":
        fix["expected_old"] = 65.8
    else:
        fix["new_value"] = -1
    path = tmp_path / "reviewed.yaml"
    path.write_text(yaml.safe_dump(content))
    result = runner.invoke(app, ["prepare", "--profile", "ccb", "--input", str(ccb_source),
                                 "--interactive"], input=f"2026-01-10\n{path}\n")
    assert result.exit_code == 2, result.output
    assert code in result.output
    assert not ccb_source.with_name(ccb_source.stem + "_ccb_prepared.xlsx").exists()


@pytest.mark.parametrize("answer", ["cancel\n", "skip\n", "", "\x03"])
def test_cancel_at_corrections_writes_nothing(ccb_source, answer):
    result = runner.invoke(app, ["prepare", "--profile", "ccb", "--input", str(ccb_source),
                                 "--interactive"], input=f"2026-01-10\n{answer}")
    assert result.exit_code == 2, result.output
    assert not list(ccb_source.parent.glob("*_prepared*"))


@pytest.mark.parametrize("enabled", [True, False])
def test_supplied_values_never_reprompt(ccb_source, monkeypatch, enabled):
    def forbidden():
        pytest.fail("Complete CLI values must not prompt")
    monkeypatch.setattr("builtins.input", forbidden)
    result = runner.invoke(app, ["prepare", "--profile", "ccb", "--input", str(ccb_source),
                                 "--week-ending", "2026-01-10", "--overrides", str(EXAMPLE),
                                 "--interactive" if enabled else "--no-interactive"])
    assert result.exit_code == 0, result.output


def test_prepare_default_uses_config_without_questions(ccb_source, monkeypatch):
    wb = load_workbook(ccb_source)
    wb.active.title = "CCB 2026 Temp Data"
    wb.save(ccb_source)
    wb.close()
    def forbidden():
        pytest.fail("Automatic prepare must not ask questions")
    monkeypatch.setattr("builtins.input", forbidden)
    result = runner.invoke(app, ["prepare", "--profile", "ccb", "--input", str(ccb_source)])
    assert result.exit_code == 0, result.output
    assert prepared_report(ccb_source)["source_sheet"] == "CCB 2026 Temp Data"


def test_redirected_prepare_never_reads_stdin(ccb_source, monkeypatch):
    def forbidden():
        pytest.fail("Redirected prepare must not read stdin")
    monkeypatch.setattr("builtins.input", forbidden)
    result = runner.invoke(app, ["prepare", "--profile", "ccb", "--input", str(ccb_source)])
    assert result.exit_code == 2, result.output
    assert "Please try again" not in result.output
    assert "sheet_pattern" in result.output
    assert not list(ccb_source.parent.glob("*_prepared*"))


def test_correction_changed_after_selection_blocks_publication(ccb_source, tmp_path, monkeypatch):
    path = tmp_path / "approved.yaml"
    path.write_bytes(EXAMPLE.read_bytes())
    original = cli.show_summary
    def changed(request, strict):
        original(request, strict)
        path.write_bytes(path.read_bytes() + b"\n# changed\n")
    monkeypatch.setattr(cli, "show_summary", changed)
    result = runner.invoke(app, ["prepare", "--profile", "ccb", "--input", str(ccb_source),
                                 "--interactive"], input=f"2026-01-10\n{path}\n")
    assert result.exit_code == 2, result.output
    assert "changed after input selection" in result.output
    assert not ccb_source.with_name(ccb_source.stem + "_ccb_prepared.xlsx").exists()


def test_choice_names_are_literal_rich_text(capsys, monkeypatch):
    monkeypatch.setattr("builtins.input", lambda: "1")
    selected = interactive.choose("Worksheet", [("[red]FTE[/red]", "[red]FTE[/red]")],
                                  True, "--sheet", force=True)
    assert selected == "[red]FTE[/red]"
    assert "[red]FTE[/red]" in capsys.readouterr().out


@pytest.fixture
def configured_ccb(ccb_source, tmp_path):
    wb = load_workbook(ccb_source)
    wb.active.title = "FTE"
    wb.copy_worksheet(wb.active).title = "Temp"
    wb.save(ccb_source)
    wb.close()
    config = tmp_path / "profiles"
    config.mkdir()
    spec = load_profile("ccb")
    spec["source_sheet"] = "Temp"
    (config / "ccb.yaml").write_text(yaml.safe_dump(spec))
    return ccb_source, config


@pytest.mark.parametrize("command", ["prepare", "drop"])
def test_config_source_sheet_is_used_without_question(configured_ccb, command):
    source, config = configured_ccb
    args = ["--profile", "ccb", "--config-dir", str(config), "--interactive"]
    args = [command, "--input", str(source), *args] if command == "prepare" else [
        command, str(source), *args]
    result = runner.invoke(app, args, input=f"2026-01-10\n{EXAMPLE}\n")
    assert result.exit_code == 0, result.output
    assert "Choose worksheet" not in result.output
    report = prepared_report(source) if command == "prepare" else json.loads(
        next(source.parent.glob("factoryprep/ccb/*/*_quality.json")).read_text())
    assert report["source_sheet"] == "Temp"
    assert report["diagnostics"]["input_resolution"]["origins"]["sheet"] == "config"


def test_cli_sheet_overrides_config(configured_ccb):
    source, config = configured_ccb
    result = runner.invoke(app, ["prepare", "--profile", "ccb", "--input", str(source),
                                 "--config-dir", str(config), "--sheet", "FTE", "--interactive"],
                           input=f"2026-01-10\n{EXAMPLE}\n")
    assert result.exit_code == 0, result.output
    assert prepared_report(source)["source_sheet"] == "FTE"
    assert prepared_report(source)["diagnostics"]["input_resolution"]["origins"]["sheet"] == "cli"


@pytest.mark.parametrize("guided", [True, False])
def test_missing_configured_sheet_never_falls_back(configured_ccb, guided):
    source, config = configured_ccb
    path = config / "ccb.yaml"
    spec = yaml.safe_load(path.read_text())
    spec["source_sheet"] = "Absent"
    path.write_text(yaml.safe_dump(spec))
    result = runner.invoke(app, ["prepare", "--profile", "ccb", "--input", str(source),
                                 "--config-dir", str(config), "--week-ending", "2026-01-10",
                                 "--overrides", str(EXAMPLE),
                                 "--interactive" if guided else "--no-interactive"])
    assert result.exit_code == 2, result.output
    assert not source.with_name(source.stem + "_ccb_prepared.xlsx").exists()


def test_scripted_auto_detection_and_prepare_honor_source_sheet(configured_ccb):
    source, config = configured_ccb
    result = runner.invoke(app, ["detect", "--input", str(source), "--config-dir", str(config)])
    assert result.exit_code == 0, result.output
    assert result.output.strip() == "ccb"
    result = runner.invoke(app, ["prepare", "--profile", "auto", "--input", str(source),
                                 "--config-dir", str(config), "--week-ending", "2026-01-10",
                                 "--overrides", str(EXAMPLE), "--no-interactive"])
    assert result.exit_code == 0, result.output
    assert prepared_report(source)["source_sheet"] == "Temp"


@pytest.mark.parametrize("value", [None, "", " ", [], True, 123])
def test_source_sheet_config_rejects_invalid_values(tmp_path, value):
    from factoryprep.config import ConfigError
    spec = load_profile("ccb")
    spec["source_sheet"] = value
    (tmp_path / "ccb.yaml").write_text(yaml.safe_dump(spec))
    with pytest.raises(ConfigError, match="source_sheet"):
        load_profile("ccb", tmp_path)
