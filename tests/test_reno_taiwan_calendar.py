"""Actual-layout calendar contracts without invented dates or hours."""
import json
from datetime import date, timedelta

import pytest
import yaml
from openpyxl import Workbook, load_workbook
from typer.testing import CliRunner

from factoryprep.automatic import resolve_automatic
from factoryprep.cli import app
from factoryprep.config import ConfigError, load_profile
from factoryprep.engine import run
from factoryprep.models import CellValue
from factoryprep.pipelines.reno import _dates_in_row, _hours


def timecards(tmp_path, fault=None):
    path = tmp_path / "Temps-timecards-241122.xlsx"
    book = Workbook()
    book.remove(book.active)
    for offset, title in [(0, "First"), (7, "Second")]:
        sheet = book.create_sheet(title)
        days = [date(2026, 8, 15) + timedelta(days=offset + n) for n in range(7)]
        # Different encodings per source sheet, both uniquely contiguous.
        sheet.append(["Date:", *[d.strftime("%d/%m/%Y" if offset == 0 else "%m/%d/%Y") for d in days]])
        sheet.append(["Name", "Sat", "Sun", "Mon", "Tue", "Wed", "Thu", "Fri", "Total"])
        sheet.append(["Synthetic", 1, 2, "4.5", "3,25", 5, 6, 7, 28.75])
    if fault in {"blank", "invalid", "negative", "ambiguous"}:
        book["First"]["E3"] = {"blank": None, "invalid": "term", "negative": -1, "ambiguous": "1,234"}[fault]
    if fault == "duplicate":
        book.copy_worksheet(book["Second"]).title = "Duplicate"
    if fault == "missing_saturday":
        del book["Second"]
    book.save(path)
    book.close()
    return path


def test_reno_cross_sheet_real_dates_and_mixed_numeric_text(tmp_path, monkeypatch):
    monkeypatch.setattr("builtins.input", lambda *a: pytest.fail("No input allowed"))
    source = timecards(tmp_path)
    before = source.read_bytes()
    job, = resolve_automatic(source)
    assert job.sheet is None
    assert job.week_ending == date(2026, 8, 22)
    assert job.provenance["sheets"] == ["First", "Second"]
    target = tmp_path / "prepared.xlsx"
    report = run("reno", source, target, week_ending=job.week_ending, input_resolution=job.provenance)
    assert report.status == "PREPARED" and report.warnings == report.errors == 0
    book = load_workbook(target)
    rows = list(book.active.values)[1:]
    assert [row[5].date() for row in rows] == [date(2026, 8, 16) + timedelta(days=n) for n in range(7)]
    assert [row[6] for row in rows] == [2, 4.5, 3.25, 5, 6, 7, 1]
    assert all(row[7] == 0 for row in rows)
    assert len(report.diagnostics["source_days"]) == 7
    assert report.diagnostics["source_days"][-1]["column"] == 2
    assert report.diagnostics["later_unselected_dates"] == [str(date(2026, 8, 23) + timedelta(days=n)) for n in range(6)]
    # Employee Total covers Sat-Fri; never compared against unlike partial days.
    assert "EMPLOYEE_TOTAL_MISMATCH" not in {i.code for i in report.issues}
    book.close()
    assert source.read_bytes() == before


@pytest.mark.parametrize("fault,code", [("blank", "UNRESOLVED_BLANK_HOURS"),
                                       ("invalid", "INVALID_TIMECARD_HOURS"),
                                       ("negative", "NEGATIVE_HOURS"),
                                       ("ambiguous", "INVALID_TIMECARD_HOURS"),
                                       ("duplicate", "PREPARATION_FAILURE"),
                                       ("missing_saturday", "MISSING_WEEK_DATES")])
def test_reno_calendar_never_fills_or_sums_ambiguous_evidence(tmp_path, fault, code):
    source = timecards(tmp_path, fault)
    target = tmp_path / "blocked.xlsx"
    report = run("reno", source, target, week_ending=date(2026, 8, 22), strict=False)
    assert report.status == "FAILED" and not target.exists()
    assert code in {issue.code for issue in report.issues}
    if fault in {"blank", "invalid", "negative", "ambiguous"}:
        assert any("[First]" in issue.message and issue.row == 3 for issue in report.issues)


def test_reno_explicit_sheet_cannot_borrow_other_sheet_without_permission(tmp_path):
    source = timecards(tmp_path)
    with pytest.raises(ValueError, match="MISSING_WEEK_DATES"):
        resolve_automatic(source, sheet="First", week_ending=date(2026, 8, 22))


def test_native_noncontiguous_dates_are_never_transposed():
    row = [CellValue("Date:"), *[CellValue(date(2026, month, 8)) for month in range(1, 8)]]
    assert _dates_in_row(row, "contiguous_week") == {}


def test_repeated_header_dates_fail_instead_of_falling_back_to_older_week():
    days = [date(2026, 8, 16) + timedelta(days=n) for n in range(7)]
    days[-1] = days[-2]
    with pytest.raises(ValueError, match="Repeated Reno date"):
        _dates_in_row([CellValue("Date:"), *map(CellValue, days)], "contiguous_week")


@pytest.mark.parametrize("value,expected", [("4.5", 4.5), ("8,75", 8.75), (0.67, 0.67), ("0", 0)])
def test_unique_decimal_requires_one_interpretation(value, expected):
    assert _hours(value, "unique") == expected


@pytest.mark.parametrize("value", ["1,234", "1,000.5", "term", "NaN", None, True])
def test_ambiguous_or_invalid_decimal_never_becomes_hours(value):
    with pytest.raises(ValueError):
        _hours(value, "unique")


def taiwan(tmp_path, missing=None, extra=None):
    path = tmp_path / "Production Hours Update - 20261108.csv"
    days = [date(2026, 12, n) for n in (8, 7, 5, 4, 3, 2, 1) if n != missing]
    if extra:
        days.append(extra)
    path.write_text("Date,Earn_Hours,Paid_Hours,Overtime_Hours\n" + "".join(
        f"{day},103.735833333333,152,6\n" for day in days), encoding="utf-8")
    return path


def test_taiwan_rolling_export_skips_required_sunday_but_retains_observed_sunday(tmp_path, monkeypatch):
    monkeypatch.setattr("builtins.input", lambda *a: pytest.fail("No input allowed"))
    source = taiwan(tmp_path, extra=date(2026, 12, 6))
    before = source.read_bytes()
    result = CliRunner().invoke(app, ["drop", str(source)])
    assert result.exit_code == 0, result.output
    report = json.loads(next(tmp_path.glob("factoryprep/taiwan/*/*_quality.json")).read_text())
    assert report["rows_out"] == 8
    assert report["diagnostics"]["input_resolution"]["week_ending"] is None
    assert report["diagnostics"]["date_continuity"] == {
        "scope": "source_span", "start": "2026-12-01", "end": "2026-12-08",
        "excluded_weekdays": [6], "observed_excluded_dates": ["2026-12-06"], "missing_dates": []}
    assert source.read_bytes() == before


def test_taiwan_missing_working_day_and_duplicate_date_still_block(tmp_path):
    source = taiwan(tmp_path, missing=4, extra=date(2026, 12, 7))
    target = tmp_path / "blocked.csv"
    report = run("taiwan", source, target)
    assert report.status == "FAILED" and not target.exists() and report.rows_out == 7
    assert {"MISSING_DATES", "DUPLICATE_DATE"} <= {i.code for i in report.issues}
    assert report.diagnostics["date_continuity"]["missing_dates"] == ["2026-12-04"]


@pytest.mark.parametrize("profile,section,changes", [
    ("taiwan", "date_continuity", {"excluded_weekdays": [True]}),
    ("taiwan", "date_continuity", {"excluded_weekdays": [6, 6]}),
    ("taiwan", "date_continuity", {"excluded_weekdays": list(range(7))}),
    ("taiwan", "date_continuity", {"excluded_weekdays": [7]}),
    ("taiwan", "date_continuity", {"scope": "filename"}),
    ("reno", "timecard", {"combine_sheets": "true"}),
    ("reno", "timecard", {"date_input": "auto"}),
    ("reno", "automation", {"period": {"strategy": "reno_header"}}),
])
def test_calendar_contracts_reject_malformed_or_conflicting_settings(tmp_path, profile, section, changes):
    spec = load_profile(profile)
    spec[section].update(changes)
    (tmp_path / f"{profile}.yaml").write_text(yaml.safe_dump(spec))
    with pytest.raises(ConfigError):
        load_profile(profile, tmp_path)
