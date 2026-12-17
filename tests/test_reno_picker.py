"""Exercise the desktop drop adapter without requiring a graphical session."""
import json
import sys
from contextlib import closing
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
        days = [date.fromisocalendar(2026, week, day) for day in range(1, 7)]
        mon, tue, wed, thu, fri, sat = days
        sheet.append(["Date:", mon, None, tue, wed, None, thu, fri, sat])
        sheet.append(["Name", "Monday", None, "Tuesday", "Wednesday", "Total",
                      "Thursday", "Friday", "Saturday"])
        sheet.append(["Synthetic worker", week / 10, None, 0, 8, week / 10 + 8, 0, 0, 0])
    sheet = book["2026 wk 50 "]
    for index, value in enumerate(["Synthetic second", 3, None, 0, 4, 7, 0, 0, 0], 1):
        sheet.cell(6, index, value)
    sheet["E8"] = "Total:"
    sheet["F8"] = 20
    sheet["XFD3"] = "=SUM(B3:E3)"
    sheet["F1048576"] = "=SUM(F8)"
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
        assert options[0].dates == tuple(date(2026, 12, day) for day in range(7, 13))
        return options[0]

    monkeypatch.setattr(reno_picker, "choose_sheet", choose)
    standard = _drop(timecard)
    assert standard.exit_code == 2 and "full Excel grid" in standard.output
    result = _drop(timecard, "--reno-picker")
    assert result.exit_code == 0, result.output
    assert "WARNING: MISSING_WEEK_DATES" in result.output
    assert "Paid Hours for Sunday 2026-12-06 was set to 0" in result.output
    report = _report(timecard)
    assert report["source_sheet"] == "2026 wk 50 "
    assert report["summary"] == {"errors": 0, "warnings": 1, "info": 0}
    assert report["diagnostics"]["missing_week_dates"] == ["2026-12-06"]
    assert report["diagnostics"]["defaulted_sunday_paid_hours_date"] == "2026-12-06"
    assert report["rows_out"] == 7
    assert report["diagnostics"]["daily_observations"] == {f"2026-12-{day:02d}": 2 for day in range(7, 13)}
    assert report["diagnostics"]["unmapped_edge_cells"] == ["XFD3", "F1048576"]
    assert report["diagnostics"]["reno_output_gate"] == "PASS"
    assert {"row": 8, "reason": "unlabeled_total_footer"} in report["diagnostics"]["row_audit"]
    assert report["diagnostics"]["quality_policy"]["nonblocking_warning_codes"] == [
        "MISSING_WEEK_DATES", "RENO_HOLIDAY_HOURS", "RENO_HOURS_CONFIRMED"]
    output = Path(report["output_path"])
    assert output.is_relative_to(tmp_path)
    book = load_workbook(output)
    try:
        header, *rows = book.active.values
        assert header == ("Segment", "Plant", "Plant name", "Profitcenter", "Companycode",
                          "Date", "Paid Hours", "OT Hours")
        assert all(row[:5] == ("PAC", 3601, "Reno, NV", "PDU", 3600) for row in rows)
        assert [row[5].date() for row in rows] == [date(2026, 12, day) for day in range(6, 13)]
        assert [row[6] for row in rows] == [0, 8, 0, 12, 0, 0, 0]
        assert [row[7] for row in rows] == [0] * 7
        sheet = book.active
        assert sheet.freeze_panes is None and sheet.auto_filter.ref is None
        assert sheet["A1"].font.bold and sheet["A1"].fill.fgColor.rgb == "FFFFFF00"
        assert sheet["B2"].data_type == sheet["E2"].data_type == "n"
        assert sheet["F2"].number_format == r"yyyy\-mm\-dd;@"
        assert sheet["G2"].number_format == sheet["H2"].number_format == "General"
    finally:
        book.close()
    assert timecard.read_bytes() == before


def test_picker_defaults_both_missing_weekend_days_in_strict_mode(timecard, monkeypatch):
    book = load_workbook(timecard)
    book["2026 wk 50 "]["I1"] = None
    book.save(timecard)
    book.close()
    monkeypatch.setattr(reno_picker, "choose_sheet", lambda _, options: options[0])

    before = timecard.read_bytes()
    result = _drop(timecard, "--reno-picker")
    assert result.exit_code == 0, result.output
    assert result.output.count("WARNING: MISSING_WEEK_DATES") == 2
    assert "Paid Hours for Saturday 2026-12-12 was set to 0" in result.output
    report = _report(timecard)
    assert report["diagnostics"]["reno_output_gate"] == "PASS"
    assert report["diagnostics"]["missing_week_dates"] == ["2026-12-06", "2026-12-12"]
    assert report["diagnostics"]["defaulted_saturday_paid_hours_date"] == "2026-12-12"
    assert report["diagnostics"]["weekly_paid_hours"] == 20
    assert len(report["diagnostics"]["source_days"]) == 5
    with closing(load_workbook(report["output_path"], read_only=True)) as output:
        rows = list(output.active.values)[1:]
        assert [r[5].date() for r in rows] == [date(2026, 12, n) for n in range(6, 13)]
        assert [r[6:] for r in rows] == [(v, 0) for v in (0, 8, 0, 12, 0, 0, 0)]
    assert timecard.read_bytes() == before


def test_picker_blocks_missing_weekday_even_when_warnings_allowed(timecard, monkeypatch):
    book = load_workbook(timecard)
    book["2026 wk 50 "]["H1"] = None
    book.save(timecard)
    book.close()
    monkeypatch.setattr(reno_picker, "choose_sheet", lambda _, options: options[0])
    result = _drop(timecard, "--reno-picker", "--allow-warnings")
    assert result.exit_code == 2 and "2026-12-11: Paid Hours requires" in result.output
    report = _report(timecard)
    assert report["output_path"] is None
    assert report["diagnostics"]["reno_output_gate"] == "FAILED"
    assert not list((timecard.parent / "factoryprep").rglob("*.xlsx"))


def test_picker_preserves_paid_hours_when_sunday_is_in_the_source(timecard, monkeypatch):
    book = load_workbook(timecard)
    sheet = book["2026 wk 50 "]
    sheet["C1"], sheet["C2"] = sheet["B1"].value, sheet["B2"].value
    sheet["B1"], sheet["B2"] = date(2026, 12, 6), "Sunday"
    sheet["C3"], sheet["C6"] = sheet["B3"].value, sheet["B6"].value
    sheet["B3"], sheet["F3"] = 1.5, 14.5
    sheet["B6"], sheet["F6"] = 2.5, 9.5
    book.save(timecard)
    book.close()
    monkeypatch.setattr(reno_picker, "choose_sheet", lambda _, options: options[0])

    result = _drop(timecard, "--reno-picker")
    assert result.exit_code == 0, result.output
    report = _report(timecard)
    assert report["diagnostics"]["defaulted_sunday_paid_hours_date"] is None
    assert report["diagnostics"]["daily_observations"]["2026-12-06"] == 2
    output = load_workbook(report["output_path"], read_only=True)
    try:
        sunday = next(output["Reno"].iter_rows(min_row=2, max_row=2, values_only=True))
        assert (sunday[5].date(), sunday[6]) == (date(2026, 12, 6), 4)
    finally:
        output.close()


def test_picked_sheet_keeps_other_warnings_blocking_and_source_row_numbers(timecard, monkeypatch):
    book = load_workbook(timecard)
    book["2026 wk 50 "]["B6"] = 25
    book["2026 wk 50 "]["F6"] = 29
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
        "2026-11-30", *(f"2026-12-0{day}" for day in range(1, 6))]


def test_picker_does_not_compare_totals_that_can_cover_an_undated_column(timecard, monkeypatch):
    book = load_workbook(timecard)
    sheet = book["2026 wk 50 "]
    sheet["J2"], sheet["J3"], sheet["F3"] = "Friday", 5, 18
    book.save(timecard)
    book.close()
    monkeypatch.setattr(reno_picker, "choose_sheet", lambda _, options: options[0])
    result = _drop(timecard, "--reno-picker")
    assert result.exit_code == 0, result.output
    report = _report(timecard)
    assert report["diagnostics"]["undated_weekday_columns"] == ["J"]
    assert report["diagnostics"]["weekly_paid_hours"] == 20
    assert [issue["code"] for issue in report["issues"]] == ["MISSING_WEEK_DATES"]


@pytest.mark.parametrize("approve", [True, False])
def test_picker_warns_for_every_holiday_and_reviews_a_numeric_note(timecard, monkeypatch, approve):
    book = load_workbook(timecard)
    sheet = book["2026 wk 50 "]
    sheet["E3"], sheet["F3"] = "0 walked out", 0
    sheet["E6"], sheet["F6"] = 4, 4
    for row in range(3, 14):
        sheet[f"A{row}"], sheet[f"B{row}"] = "Worker", " Holiday " if row % 2 else "hOLIDAY"
        for column in "DGHI":
            sheet[f"{column}{row}"] = 0
        if row not in {3, 6}:
            sheet[f"E{row}"], sheet[f"F{row}"] = 0, 0
    book.save(timecard)
    book.close()
    before = timecard.read_bytes()
    monkeypatch.setattr(reno_picker, "choose_sheet", lambda _, options: options[0])

    def confirm(suggestion):
        assert (suggestion.sheet, suggestion.cell, suggestion.text, suggestion.hours) == (
            "2026 wk 50 ", "E3", "0 walked out", 0)
        return approve

    monkeypatch.setattr(reno_picker, "confirm_hours", confirm)
    result = _drop(timecard, "--reno-picker")
    assert result.output.count("WARNING: RENO_HOLIDAY_HOURS") == 11
    assert "Paid Hours for Sunday 2026-12-06 was set to 0" in result.output
    assert timecard.read_bytes() == before
    report = _report(timecard)
    holidays = [issue for issue in report["issues"] if issue["code"] == "RENO_HOLIDAY_HOURS"]
    assert [issue["message"].split()[0] for issue in holidays] == [f"B{row}" for row in range(3, 14)]
    assert report["diagnostics"]["daily_observations"]["2026-12-07"] == 11
    if approve:
        assert result.exit_code == 0, result.output
        assert "WARNING: RENO_HOURS_CONFIRMED" in result.output
        output = load_workbook(report["output_path"], read_only=True)
        try:
            assert [row[6] for row in list(output.active.values)[1:]] == [
                0, 0, 0, 4, 0, 0, 0]
        finally:
            output.close()
    else:
        assert result.exit_code == 2 and "Operator chose manual correction" in result.output
        assert report["output_path"] is None
        assert not list((timecard.parent / "factoryprep").rglob("*.xlsx"))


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
