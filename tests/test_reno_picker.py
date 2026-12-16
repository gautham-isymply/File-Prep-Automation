"""Exercise the desktop drop adapter without requiring a graphical session."""
import json
import sys
from datetime import date
from pathlib import Path

import pytest
from openpyxl import Workbook, load_workbook
from typer.testing import CliRunner

from factoryprep import launcher, reno_picker
from factoryprep.cli import app
from factoryprep.interactive import CancelRun


@pytest.fixture
def timecard(tmp_path):
    path = tmp_path / "Temps-timecards-241122.xlsx"
    book = Workbook()
    book.remove(book.active)
    for week in (49, 47, 50, 48):
        sheet = book.create_sheet(f"2026 wk {week} ")
        sheet.append(["Date:", date.fromisocalendar(2026, week, 1),
                      date.fromisocalendar(2026, week, 3)])
        sheet.append(["Name", "Monday", "Wednesday", "Total"])
        sheet.append(["Synthetic worker", week / 10, 8, week / 10 + 8])
    sheet = book["2026 wk 50 "]
    sheet["A6"], sheet["B6"], sheet["C6"], sheet["D6"] = "Synthetic second", 3, 4, 7
    sheet["C8"] = "Total:"
    sheet["D8"] = 20
    sheet["XFD3"] = "=SUM(B3:C3)"
    sheet["D1048576"] = "=SUM(D8)"
    book.save(path)
    book.close()
    return path


def _drop(source, *args):
    return CliRunner().invoke(app, ["drop", str(source), *args])


def _report(source):
    report_path, = (source.parent / "factoryprep" / "reno").glob("*/*_quality.json")
    return json.loads(report_path.read_text(encoding="utf-8"))


def test_desktop_drop_uses_only_picked_sparse_sheet_and_reports_missing(tmp_path, timecard, monkeypatch):
    before = timecard.read_bytes()

    def choose(name, options):
        assert name == timecard.name
        assert [option.name.strip() for option in options] == [
            "2026 wk 50", "2026 wk 49", "2026 wk 48"]
        assert options[0].dates == (date(2026, 12, 7), date(2026, 12, 9))
        return options[0]

    monkeypatch.setattr(reno_picker, "choose_sheet", choose)
    standard = _drop(timecard)
    assert standard.exit_code == 2 and "full Excel grid" in standard.output
    result = _drop(timecard, "--reno-picker")
    assert result.exit_code == 0, result.output
    assert "WARNING: MISSING_WEEK_DATES" in result.output
    report = _report(timecard)
    assert report["source_sheet"] == "2026 wk 50 "
    assert report["summary"] == {"errors": 0, "warnings": 1, "info": 0}
    assert report["diagnostics"]["missing_week_dates"] == [
        "2026-12-06", "2026-12-08", "2026-12-10", "2026-12-11", "2026-12-12"]
    assert report["diagnostics"]["unmapped_edge_cells"] == ["XFD3", "D1048576"]
    assert {"row": 8, "reason": "unlabeled_total_footer"} in report["diagnostics"]["row_audit"]
    assert report["diagnostics"]["quality_policy"]["nonblocking_warning_codes"] == [
        "MISSING_WEEK_DATES"]
    output = Path(report["output_path"])
    assert output.is_relative_to(tmp_path)
    book = load_workbook(output, read_only=True)
    try:
        rows = list(book.active.values)[1:]
        assert [(row[5].date(), row[6]) for row in rows] == [
            (date(2026, 12, 7), 8), (date(2026, 12, 9), 12)]
    finally:
        book.close()
    assert timecard.read_bytes() == before


def test_picked_sheet_keeps_other_warnings_blocking_and_source_row_numbers(timecard, monkeypatch):
    book = load_workbook(timecard)
    book["2026 wk 50 "]["B6"] = 25
    book["2026 wk 50 "]["D6"] = 29
    book.save(timecard)
    book.close()
    monkeypatch.setattr(reno_picker, "choose_sheet", lambda _, options: options[0])
    result = _drop(timecard, "--reno-picker")
    assert result.exit_code == 2
    report = _report(timecard)
    assert report["output_path"] is None
    assert [(issue["code"], issue["row"]) for issue in report["issues"] if issue["row"] is not None] == [
        ("LONG_SHIFT", 6)]


def test_picker_prepares_an_older_chosen_option(timecard, monkeypatch):
    monkeypatch.setattr(reno_picker, "choose_sheet", lambda _, options: options[1])
    result = _drop(timecard, "--reno-picker")
    assert result.exit_code == 0, result.output
    report = _report(timecard)
    assert report["source_sheet"].strip() == "2026 wk 49"
    assert report["diagnostics"]["weekly_paid_hours"] == 12.9
    assert [item["date"] for item in report["diagnostics"]["source_days"]] == [
        "2026-11-30", "2026-12-02"]


def test_picker_does_not_compare_totals_that_can_cover_an_undated_column(timecard, monkeypatch):
    book = load_workbook(timecard)
    sheet = book["2026 wk 50 "]
    sheet["E2"], sheet["E3"], sheet["D3"] = "Friday", 5, 18
    book.save(timecard)
    book.close()
    monkeypatch.setattr(reno_picker, "choose_sheet", lambda _, options: options[0])
    result = _drop(timecard, "--reno-picker")
    assert result.exit_code == 0, result.output
    report = _report(timecard)
    assert report["diagnostics"]["undated_weekday_columns"] == ["E"]
    assert report["diagnostics"]["weekly_paid_hours"] == 20
    assert [issue["code"] for issue in report["issues"]] == ["MISSING_WEEK_DATES"]


def test_ambiguous_candidate_and_cancellation_publish_nothing(timecard, monkeypatch):
    book = load_workbook(timecard)
    book["2026 wk 50 "]["C1"] = book["2026 wk 50 "]["B1"].value
    book.save(timecard)
    book.close()

    def cancel(_, options):
        assert options[0].problem
        assert not options[1].problem
        raise CancelRun("Reno worksheet selection cancelled")

    monkeypatch.setattr(reno_picker, "choose_sheet", cancel)
    result = _drop(timecard, "--reno-picker")
    assert result.exit_code == 2 and "selection cancelled" in result.output
    assert not (timecard.parent / "factoryprep").exists()


def test_explorer_bare_workbook_enables_desktop_picker(timecard, monkeypatch):
    calls = []
    monkeypatch.setattr(sys, "argv", ["factoryprep.exe", str(timecard)])
    monkeypatch.setattr(launcher, "_owns_console", lambda: True)
    monkeypatch.setattr(launcher, "app", lambda **kwargs: calls.append(kwargs["args"]))
    monkeypatch.setattr("builtins.input", lambda _: "")
    launcher.main()
    assert calls == [["drop", "--reno-picker", str(timecard)]]
