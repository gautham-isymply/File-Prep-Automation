"""Exercise file-drop safety and the shared executable/installed launcher."""
import json
import sys
from datetime import date
from pathlib import Path
from types import SimpleNamespace

import pytest
from typer.testing import CliRunner

from factoryprep import launcher
from factoryprep.cli import app

runner = CliRunner()


def test_drop_multiple_files_and_repeat_preserve_sources(workbook_factory, tmp_path):
    files = [workbook_factory(name, ["DATE", "NORM", "OT"], [[20260314, 8, 2]])
             for name in ("first input", "second input")]
    originals = [p.read_bytes() for p in files]
    profile_dir = tmp_path / "factoryprep" / "sgp"
    start_date = date.today()
    previous_reports = {}
    for _ in range(2):
        result = runner.invoke(app, ["drop", *map(str, files), "--allow-warnings"])
        assert result.exit_code == 0, result.output
        assert "2 succeeded; 0 failed" in result.output
        assert all(path.read_bytes() == content for path, content in previous_reports.items())
        previous_reports = {p: p.read_bytes() for p in profile_dir.glob("*/*_quality.json")}
    reports = list(previous_reports)
    assert len(reports) == 4
    assert len({p.parent for p in reports}) == 4
    for path in reports:
        run_date, period, suffix = path.parent.name.split("_", 2)
        assert run_date in {str(start_date), str(date.today())}
        assert period == "WE-2026-03-14" and suffix
        report = json.loads(path.read_text())
        assert report["status"] == "PREPARED"
        assert Path(report["output_path"]).parent == path.parent
    assert [p.read_bytes() for p in files] == originals


def test_drop_first_failure_stops_later_files(workbook_factory, tmp_path):
    good = workbook_factory("good", ["DATE", "NORM", "OT"], [[20260314, 8, 2]])
    bad = workbook_factory("bad", ["DATE", "NORM", "OT"], [[20260314, -8, 2]])
    result = runner.invoke(app, ["drop", str(tmp_path / "missing.csv"), str(bad), str(good), "--allow-warnings"])
    assert result.exit_code == 2, result.output
    assert "0 succeeded; 1 failed; later files/jobs not processed" in result.output
    assert not (tmp_path / "factoryprep").exists()


def test_drop_ambiguous_detection_requires_explicit_profile(tmp_path):
    from factoryprep.config import load_profile

    headers = load_profile("dayforce_ccb")["columns"]["required"]
    source = tmp_path / "ambiguous.csv"
    source.write_text(",".join(headers) + "\n", encoding="utf-8")
    result = runner.invoke(app, ["drop", str(source)])
    assert result.exit_code == 2
    assert "Ambiguous" in result.output
    assert not (tmp_path / "factoryprep").exists()


def test_drop_explicit_profile_and_strict_gate(workbook_factory, tmp_path):
    source = workbook_factory("input", ["DATE", "NORM", "OT"], [[20260314, 8, 2]])
    result = runner.invoke(app, ["drop", str(source), "--profile", "sgp", "--strict"])
    assert result.exit_code == 2
    assert "FAILED" in result.output
    report, = (tmp_path / "factoryprep" / "sgp").glob("*_WE-2026-03-14_*/*_quality.json")
    assert json.loads(report.read_text())["output_path"] is None
    assert not list(report.parent.glob("*.xlsx"))


@pytest.mark.skipif(sys.platform != "win32", reason="Windows extended publication paths")
def test_nested_drop_publishes_under_long_windows_path(tmp_path, monkeypatch):
    folder = tmp_path / ("exports-" + "x" * max(1, 220 - len(str(tmp_path))))
    folder.mkdir()
    source = folder / "sgp.csv"
    source.write_text("DATE,NORM,OT,DAYFORCEUC1\n20260314,8,2,1000\n")
    before = source.read_bytes()
    rename = Path.rename
    sharing_violations = []

    def briefly_locked(candidate, target):
        if not sharing_violations:
            sharing_violations.append(candidate)
            raise OSError(13, "Temporary sharing violation", str(candidate), 32)
        return rename(candidate, target)

    monkeypatch.setattr(Path, "rename", briefly_locked)
    result = runner.invoke(app, ["drop", str(source)])
    assert result.exit_code == 0, result.output
    assert len(sharing_violations) == 1
    audit_path, = folder.glob("factoryprep/sgp/*_WE-2026-03-14_*/*_quality.json")
    output = Path(json.loads(audit_path.read_text())["output_path"])
    assert len(str(output)) >= 260 and output.is_file()
    assert output.parent == audit_path.parent
    assert source.read_bytes() == before


@pytest.mark.parametrize("args,expected", [
    ([], ["--help"]),
    (["profiles"], ["profiles"]),
    (["prepare", "--help"], ["prepare", "--help"]),
    (["C:/folder with spaces/file.xlsx"], ["drop", "C:/folder with spaces/file.xlsx"]),
])
def test_launcher_dispatch(args, expected, monkeypatch):
    calls = []
    monkeypatch.setattr(sys, "argv", ["factoryprep.exe", *args])
    monkeypatch.setattr(launcher, "app", lambda **kwargs: calls.append(kwargs))
    monkeypatch.setattr(launcher, "_owns_console", lambda: False)
    launcher.main()
    assert calls == [{"args": expected, "prog_name": "factoryprep"}]


def test_explorer_console_pauses_even_on_failed_command(monkeypatch):
    pauses = []
    monkeypatch.setattr(sys, "argv", ["factoryprep.exe", "profiles"])
    monkeypatch.setattr(launcher, "_owns_console", lambda: True)
    monkeypatch.setattr("builtins.input", lambda prompt: pauses.append(prompt))

    def fail(**kwargs):
        raise SystemExit(2)

    monkeypatch.setattr(launcher, "app", fail)
    with pytest.raises(SystemExit, match="2"):
        launcher.main()
    assert len(pauses) == 1


@pytest.mark.parametrize("ids,bootloader,expected", [
    ([123], False, True),
    ([123, 456], True, True),
    ([123, 456], False, False),
    ([123, 456, 789], True, False),
    ([], False, False),
])
def test_console_ownership_accounts_for_onefile_bootloader(ids, bootloader, expected, monkeypatch):
    def console_list(buffer, size):
        for index, pid in enumerate(ids):
            buffer[index] = pid
        return len(ids)

    monkeypatch.setattr(sys, "platform", "win32")
    monkeypatch.setattr(sys, "frozen", True, raising=False)
    monkeypatch.setattr(launcher.os, "getppid", lambda: 456)
    monkeypatch.setattr(launcher, "_parent_is_bootloader", lambda: bootloader)
    monkeypatch.setattr(launcher.ctypes, "windll", SimpleNamespace(
        kernel32=SimpleNamespace(GetConsoleProcessList=console_list)), raising=False)
    assert launcher._owns_console() is expected
