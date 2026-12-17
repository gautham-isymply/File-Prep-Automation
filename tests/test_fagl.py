"""Synthetic multi-source contracts; real business workbooks stay outside git."""
import hashlib
import json
from pathlib import Path

import pytest
import yaml
from openpyxl import Workbook, load_workbook
from openpyxl.styles import PatternFill
from openpyxl.styles.colors import COLOR_INDEX
from typer.testing import CliRunner

from factoryprep.cli import app
from factoryprep.config import ConfigError, load_fagl_manifest, load_profile
from factoryprep.engine import format_report, run
from factoryprep.fagl import run_fagl


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


@pytest.fixture
def exports(tmp_path):
    spec = load_profile("fagl")
    entries = []
    for code, currency in (("3600", "USD"), ("5600", "EUR"), ("7600", "TWD")):
        path = tmp_path / f"{code}.xlsx"
        wb = Workbook()
        sh = wb.active
        sh.title = "Raw"
        sh.append(spec["source_headers"])
        base = ["0131000", "0001", code + "01", "03000", "", "001-ABC", "",
                "10", currency, 1.235, 1.235, 0, 0, 0, "", "PDU", "PAC"]
        for stock in (1.235, -0.235, 0, 0):
            row = base.copy()
            row[9] = row[10] = stock
            sh.append(row)
        subtotal = ["0131000", "", "", "", "", "", "", "", currency,
                    1, 1, 0, 0, 0, "", "", ""]
        sh.append(subtotal)
        grand = subtotal.copy()
        grand[0] = ""
        sh.append(grand)
        if code == "5600":
            # Custom palette differs from Excel defaults and from the real samples.
            colors = list(COLOR_INDEX)
            colors[20], colors[21] = "00FFFF99", "00FFFF00"
            wb._colors = colors
            for row, color in ((6, 20), (7, 21)):
                sh.cell(row, 1).fill = PatternFill("solid", fgColor=color_index(color))
        else:
            sh["A6"].fill = PatternFill("solid", fgColor="FFFF99")
            sh["A7"].fill = PatternFill("solid", fgColor="FFFF00")
        wb.create_sheet("Cleaned copy").append(["Ignore this sheet"])
        wb.save(path)
        wb.close()
        entries.append({"company": code, "input": path.name, "sheet": "Raw"})
    manifest = tmp_path / "run.yaml"
    manifest.write_text(yaml.safe_dump({"sources": entries}), encoding="utf-8")
    return manifest, tmp_path / "prepared.xlsx"


def color_index(index):
    from openpyxl.styles import Color

    return Color(indexed=index)


def change_cell(manifest, address, value=None, fill=None):
    source = manifest.parent / "5600.xlsx"
    wb = load_workbook(source)
    cell = wb["Raw"][address]
    if fill is None:
        cell.value = value
    else:
        cell.fill = fill
    wb.save(source)
    wb.close()


def test_consolidation_preserves_types_values_order_and_sources(exports):
    manifest, output = exports
    paths = [manifest, *manifest.parent.glob("[357]*.xlsx")]
    before = {p: digest(p) for p in paths}
    result = run_fagl(manifest, "202611", output)
    assert result.status == "PREPARED", result.as_dict()
    assert (result.rows_in, result.rows_out) == (18, 12)
    rendered = format_report(result, concise=True)
    assert "Material Stock | 202611" in rendered and "ZPAIDHRS" not in rendered
    for company, currency in zip(("3600", "5600", "7600"), ("USD", "EUR", "TWD")):
        assert f"{company} | {currency} 1.000 | 4 rows" in rendered
    assert {p: digest(p) for p in paths} == before
    wb = load_workbook(output, data_only=False)
    assert wb.sheetnames == ["3600", "5600", "7600"]
    for code in wb.sheetnames:
        sheet = wb[code]
        assert sheet.max_row == 5
        assert tuple(c.value for c in sheet[2]) == (
            202611, int(code), "0131000", code + "01", "03000", "001-ABC",
            {"3600": "USD", "5600": "EUR", "7600": "TWD"}[code], 1.235, "PDU",
        )
        assert sheet["C2"].data_type == "s"
        assert sheet["H2"].number_format == "0.00"
        assert sheet["H3"].value == -0.235
        assert list(sheet.values)[3] == list(sheet.values)[4]  # Duplicates retained.
        component = result.diagnostics["companies"][code]
        assert component["material_stock"] == "1.000"
        assert component["summary_controls_matched"]
        assert [r["row"] for r in component["row_audit"]] == [6, 7]
        assert component["source_rows"] == [2, 3, 4, 5]
    wb.close()
    report = json.loads(output.with_name("prepared_quality.json").read_text())
    assert report["status"] == "PREPARED"
    assert not list(output.parent.glob(".fagl-*"))


@pytest.mark.parametrize("address,value,fill", [
    ("F2", None, None), ("J2", "1.235", None), ("J2", "=1+1", None),
    ("J2", "#VALUE!", None), ("J7", 100, None), ("J6", 2, None),
    ("I2", "EUR ", None), ("I2", "USD", None), ("A1", "Wrong", None),
    ("A2", None, PatternFill("solid", fgColor="FFFF99")),
    ("A6", None, PatternFill()),
    ("A6", None, PatternFill("solid", fgColor="00FF00")),
    ("A6", None, PatternFill("solid", fgColor=color_index(64))),
])
def test_bad_source_blocks_all_tabs_and_keeps_previous_output(exports, address, value, fill):
    manifest, output = exports
    output.write_bytes(b"previous result")
    change_cell(manifest, address, value, fill)
    result = run_fagl(manifest, "202611", output, overwrite=True)
    assert result.status == "FAILED", result.as_dict()
    assert output.read_bytes() == b"previous result"
    assert any(i.code == "FAGL_SOURCE_INVALID" and Path(i.source).name == "5600.xlsx"
               for i in result.issues)
    assert not list(output.parent.glob(".fagl-*"))


@pytest.mark.parametrize("month", ["202600", "202613", "20261", "000011", "2026-11", "202611 "])
def test_invalid_month_is_reported(exports, month):
    manifest, output = exports
    result = run_fagl(manifest, month, output)
    assert result.status == "FAILED"
    assert not output.exists()


@pytest.mark.parametrize("fault", ["missing", "duplicate", "alias", "unsupported", "sheet"])
def test_manifest_or_sheet_failure(exports, fault):
    manifest, output = exports
    data = yaml.safe_load(manifest.read_text())
    if fault == "missing":
        data["sources"].pop()
    elif fault == "duplicate":
        data["sources"][2]["company"] = "3600"
    elif fault == "alias":
        data["sources"][2]["input"] = data["sources"][0]["input"]
    elif fault == "unsupported":
        data["sources"][2]["company"] = "9000"
    else:
        data["sources"][2]["sheet"] = "Absent"
    manifest.write_text(yaml.safe_dump(data))
    if fault == "sheet":
        assert run_fagl(manifest, "202611", output).status == "FAILED"
    else:
        with pytest.raises(ConfigError):
            run_fagl(manifest, "202611", output)
    assert not output.exists()


def test_duplicate_yaml_keys_rejected(exports):
    manifest, _ = exports
    manifest.write_text("sources: []\nsources: []\n")
    with pytest.raises(ConfigError, match="unique"):
        load_fagl_manifest(manifest)


@pytest.mark.parametrize("protected", ["manifest", "source", "reference", "output"])
def test_report_alias_never_overwrites_protected_files(exports, protected):
    manifest, output = exports
    reference = manifest.parent / "reference.xlsx"
    reference.write_bytes(b"reference sentinel")
    path = {"manifest": manifest, "source": manifest.parent / "3600.xlsx",
            "reference": reference, "output": output}[protected]
    if not path.exists():
        path.write_bytes(b"output sentinel")
    before = digest(path)
    with pytest.raises(ValueError, match="Report path"):
        run_fagl(manifest, "202611", output, report_path=path, reference=reference)
    assert digest(path) == before


def test_output_input_alias_and_single_file_route_rejected(exports):
    manifest, _ = exports
    source = manifest.parent / "3600.xlsx"
    before = digest(source)
    with pytest.raises(ValueError, match="Output must differ"):
        run_fagl(manifest, "202611", source)
    with pytest.raises(ValueError, match="prepare-fagl"):
        run("fagl", source)
    assert digest(source) == before


def test_validate_overwrite_reference_and_new_month(exports):
    manifest, output = exports
    assert run_fagl(manifest, "202611", output, validate_only=True).status == "VALIDATED"
    assert not output.exists()
    assert run_fagl(manifest, "202611", output).status == "PREPARED"
    reference = output.with_name("reference.xlsx")
    reference.write_bytes(output.read_bytes())
    change_cell(manifest, "J2", 1.235)  # Save a changed export without changing values.
    result = run_fagl(manifest, "202611", output, reference=reference, overwrite=True, strict=True)
    assert result.status == "PREPARED", result.as_dict()
    assert result.diagnostics["reference_comparison"]["cells_compared"] == 108
    assert run_fagl(manifest, "202611", output).status == "FAILED"  # Explicit overwrite.
    assert run_fagl(manifest, "202612", output, reference=reference, overwrite=True).status == "FAILED"
    result = run_fagl(manifest, "202612", output, overwrite=True)
    assert result.status == "PREPARED"
    wb = load_workbook(output)
    assert all(wb[s]["A2"].value == 202612 for s in wb.sheetnames)
    wb.close()


def test_cli_success_validate_and_failure(exports):
    manifest, output = exports
    runner = CliRunner()
    args = ["prepare-fagl", "--manifest", str(manifest), "--year-month", "202611",
            "--output", str(output)]
    assert runner.invoke(app, [*args, "--validate-only"]).exit_code == 0
    assert not output.exists()
    assert runner.invoke(app, args).exit_code == 0
    assert runner.invoke(app, args).exit_code == 2


@pytest.mark.parametrize("fault", ["type", "value", "headers", "order", "count", "format"])
def test_reference_comparison_checks_full_contract(exports, fault):
    manifest, output = exports
    assert run_fagl(manifest, "202611", output).status == "PREPARED"
    reference = output.with_name("reference.xlsx")
    wb = load_workbook(output)
    sheet = wb["3600"]
    if fault == "type":
        sheet["B2"] = "3600"
    elif fault == "value":
        sheet["H2"] = 99
    elif fault == "headers":
        sheet["A1"] = "Period"
    elif fault == "order":
        wb.move_sheet("7600", offset=-2)
    elif fault == "count":
        sheet.delete_rows(5)
    else:
        sheet["H2"].number_format = "General"
    wb.save(reference)
    wb.close()
    before = digest(output)
    result = run_fagl(manifest, "202611", output, reference=reference, overwrite=True)
    if fault == "format":
        assert result.status == "PREPARED", result.as_dict()
        assert result.diagnostics["reference_comparison"]["stock_format_differences"] == 1
        assert result.warnings == 0
    else:
        assert result.status == "FAILED"
        assert digest(output) == before


@pytest.mark.parametrize("fault", ["writer", "source_changed", "concurrent_target"])
def test_publication_failures_clean_temp_and_preserve_existing_files(exports, monkeypatch, fault):
    import factoryprep.fagl as module

    manifest, output = exports
    writer = module.write_prepared_sheets

    def failing_writer(sheets, temporary):
        writer(sheets, temporary)
        if fault == "writer":
            raise OSError("simulated write failure")
        if fault == "source_changed":
            source = manifest.parent / "3600.xlsx"
            source.write_bytes(source.read_bytes() + b"changed externally")
        else:
            output.write_bytes(b"concurrent result")

    monkeypatch.setattr(module, "write_prepared_sheets", failing_writer)
    if fault != "concurrent_target":
        output.write_bytes(b"previous result")
    result = run_fagl(manifest, "202611", output, overwrite=fault != "concurrent_target")
    assert result.status == "FAILED"
    assert output.read_bytes() == (b"concurrent result" if fault == "concurrent_target"
                                   else b"previous result")
    assert not list(output.parent.glob(".fagl-*"))


def test_replaced_manifest_input_paths_rebuild_all_tabs(exports, tmp_path):
    manifest, output = exports
    first = run_fagl(manifest, "202611", output)
    assert first.status == "PREPARED"
    wb = load_workbook(tmp_path / "3600.xlsx")
    sheet = wb["Raw"]
    sheet["J2"] = 2.235
    sheet["J6"] = sheet["J7"] = 2
    new_source = tmp_path / "new-3600.xlsx"
    wb.save(new_source)
    wb.close()
    data = yaml.safe_load(manifest.read_text())
    data["sources"][0]["input"] = new_source.name
    manifest.write_text(yaml.safe_dump(data))
    result = run_fagl(manifest, "202612", output, overwrite=True)
    assert result.status == "PREPARED", result.as_dict()
    wb = load_workbook(output)
    assert wb["3600"]["H2"].value == 2.235
    assert all(wb[code]["A2"].value == 202612 for code in wb.sheetnames)
    wb.close()


def test_missing_source_is_reported_and_no_partial_output(exports):
    manifest, output = exports
    (manifest.parent / "7600.xlsx").unlink()
    result = run_fagl(manifest, "202611", output)
    assert result.status == "FAILED"
    assert not output.exists()


def test_report_cannot_replace_bundled_fagl_profile(exports):
    from factoryprep.config import profiles_directory

    manifest, output = exports
    profile = profiles_directory() / "fagl.yaml"
    before = profile.read_bytes()
    with pytest.raises(ValueError, match="Report path must differ"):
        run_fagl(manifest, "202611", output, report_path=profile)
    assert profile.read_bytes() == before and not output.exists()
