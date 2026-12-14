"""Synthetic weekly-matrix guards based on the received layout, no private fixture."""
import hashlib
from datetime import date

import pytest
import yaml
from openpyxl import Workbook, load_workbook

from factoryprep.config import ConfigError, load_profile
from factoryprep.detect import detect_profile
from factoryprep.engine import run


def matrix(tmp_path):
    source = tmp_path / "weekly.xlsx"
    wb = Workbook()
    sh = wb.active
    sh.title = "Markup Calc - Payroll In 2026"
    sh["A6"] = "Invoiced 2026"
    sh["A7"] = "week  hrs"
    sh["I7"] = 8
    sh["AU7"] = 46
    for i, (category, row) in enumerate(load_profile("jz")["weekly_source"]["category_rows"].items()):
        sh.cell(row, 1, category)
        sh.cell(row + 1, 1, "OT")
        sh.cell(row, 9, 100 + i)
        sh.cell(row + 1, 9, 2 + i)
        sh.cell(row, 47, 200 + i)
        sh.cell(row + 1, 47, i)
    wb.save(source)
    return source


def test_weekly_matrix_detection_uses_approved_layout(tmp_path):
    assert detect_profile(matrix(tmp_path)) == "jz"


@pytest.mark.parametrize("week_end,paid,ot,sunday,col", [
    (date(2026, 2, 28), 510, 20, date(2026, 2, 22), "I"),
    (date(2026, 11, 21), 1010, 10, date(2026, 11, 15), "AU"),
])
def test_weekly_template_contract(tmp_path, week_end, paid, ot, sunday, col):
    source = matrix(tmp_path)
    before = hashlib.sha256(source.read_bytes()).hexdigest()
    target = tmp_path / "output.xlsx"
    result = run("jz", source, target, week_ending=week_end, strict=False)
    assert result.status == "PREPARED", result.as_dict()
    assert result.diagnostics["paid_total"] == paid
    assert result.diagnostics["ot_total"] == ot
    assert result.diagnostics["raw_cell_provenance"][0]["paid_cell"] == f"{col}9"
    wb = load_workbook(target)
    sh = wb.active
    assert next(iter(sh.values)) == (
        "Segment", "Plant", "Plant name", "Profitcenter", "Companycode", "Date",
        "Paid Hours", "OT Hours",
    )
    assert sh["B2"].value == 3618 and sh["B2"].data_type == "n"
    assert sh["E2"].value == 3600 and sh["E2"].data_type == "n"
    assert sh["C2"].value == "Santa Teresa, NM (BUS)"
    assert sh["C3"].value == "Santa Teresa, NM (DAT)"
    assert all(sh.cell(r, 6).value.date() == sunday for r in range(2, 7))
    assert sh["F2"].number_format == r"yyyy\-mm\-dd;@"
    wb.close()
    assert hashlib.sha256(source.read_bytes()).hexdigest() == before
    assert result.diagnostics["source_sha256"] == before


@pytest.mark.parametrize("fault", [
    "blank", "negative", "error", "label", "ot_label", "duplicate_week", "missing_week",
    "year", "duplicate_category", "missing_date", "wrong_year", "sheet_override",
])
def test_weekly_blocks_uncertain_sources(tmp_path, fault):
    source = matrix(tmp_path)
    wb = load_workbook(source)
    sh = wb.active
    changes = {
        "blank": ("AU9", None), "negative": ("AU10", -1), "error": ("AU9", "#VALUE!"),
        "label": ("A9", "Indirect hours (Starline)"), "ot_label": ("A10", "Other OT"),
        "duplicate_week": ("AV7", 46), "missing_week": ("AU7", None),
        "year": ("A6", "Invoiced 2025"),
        "duplicate_category": ("A40", "Direct Hours (Starline)"),
    }
    if fault in changes:
        address, value = changes[fault]
        sh[address] = value
    wb.save(source)
    wb.close()
    before = source.read_bytes()
    target = tmp_path / "blocked.xlsx"
    kwargs = {"week_ending": date(2026, 11, 21)}
    if fault == "missing_date":
        kwargs["week_ending"] = None
    if fault == "wrong_year":
        kwargs["week_ending"] = date(2027, 11, 20)
    if fault == "sheet_override":
        kwargs["sheet"] = "Other"
    result = run("jz", source, target, **kwargs)
    assert result.status == "FAILED", result.as_dict()
    assert not target.exists()
    assert source.read_bytes() == before


@pytest.mark.parametrize("key,value", [
    ("year", True), ("anchor_week", 54), ("anchor_sunday", "2026-02-23"),
    ("anchor_sunday", "bad"), ("week_row", 0), ("category_rows", {}),
])
def test_weekly_config_fails_before_read(tmp_path, key, value):
    spec = load_profile("jz")
    spec["weekly_source"][key] = value
    (tmp_path / "jz.yaml").write_text(yaml.safe_dump(spec), encoding="utf-8")
    with pytest.raises(ConfigError):
        run("jz", tmp_path / "absent.xlsx", config_dir=tmp_path)


def test_explicit_staging_sheet_in_mixed_workbook(tmp_path):
    source = matrix(tmp_path)
    wb = load_workbook(source)
    sh = wb.create_sheet("Reviewed staging")
    sh.append(["Category", "Paid Hours", "OT Hours"])
    for category in load_profile("jz")["category_mapping"]:
        sh.append([category, 10, 1])
    wb.save(source)
    wb.close()
    result = run("jz", source, tmp_path / "staged.xlsx", sheet="Reviewed staging",
                 week_ending=date(2026, 11, 21), strict=False)
    assert result.status == "PREPARED", result.as_dict()
    assert result.source_sheet == "Reviewed staging"
    assert result.diagnostics["paid_total"] == 50
    assert "source_week" not in result.diagnostics
