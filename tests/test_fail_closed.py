"""Public boundaries: fail by default, preserve inputs, and reject incomplete evidence."""
import json
import os
from datetime import date, timedelta

import pytest
import yaml
from openpyxl import load_workbook
from typer.testing import CliRunner

from factoryprep.cli import app
from factoryprep.config import ConfigError, load_batch_manifest, load_overrides, load_profile
from factoryprep.engine import run
from factoryprep.reconcile import combine_reports

WEEK = date(2026, 3, 14)


@pytest.fixture
def clean_source(workbook_factory):
    return workbook_factory("clean", ["DATE", "NORM", "OT", "DAYFORCEUC1"],
                            [[20260314, 8, 2, "1000"]])


@pytest.mark.parametrize("validate_only", [False, True])
def test_default_warning_gate_and_recorded_explicit_exception(workbook_factory, tmp_path, validate_only):
    source = workbook_factory("unscoped", ["DATE", "NORM", "OT"], [[20260314, 8, 2]])
    output = tmp_path / "candidate.xlsx"
    blocked = run("sgp", source, output, validate_only=validate_only)
    assert blocked.status == "FAILED" and blocked.errors == 0 and blocked.warnings > 0
    assert not output.exists()
    allowed = run("sgp", source, output, strict=False, validate_only=validate_only)
    assert allowed.status == ("VALIDATED" if validate_only else "PREPARED")
    assert allowed.diagnostics["quality_policy"] == {"warnings_block": False}
    assert "WARNINGS_ALLOWED" in {issue.code for issue in allowed.issues}
    assert output.exists() is not validate_only


@pytest.mark.parametrize("command", ["prepare", "validate", "drop", "batch"])
def test_cli_defaults_block_warnings_with_explicit_opt_out(command, workbook_factory, tmp_path):
    source = workbook_factory("unscoped", ["DATE", "NORM", "OT"], [[20260314, 8, 2]])
    args = [command, "--profile", "sgp", "--input", str(source)]
    if command == "drop":
        args = [command, str(source), "--profile", "sgp"]
    elif command == "batch":
        manifest = tmp_path / "batch.yaml"
        manifest.write_text(yaml.safe_dump({"jobs": [
            {"profile": "sgp", "input": str(source), "strict": False}]}))
        args = [command, "--manifest", str(manifest)]
    runner = CliRunner()
    assert runner.invoke(app, args).exit_code == 2
    allowed = runner.invoke(app, [*args, "--allow-warnings"])
    assert allowed.exit_code == 0, allowed.output
    assert "WARNINGS_ALLOWED" in allowed.output


@pytest.mark.parametrize("strict", [True, False])
def test_warning_override_never_bypasses_errors(workbook_factory, tmp_path, strict):
    source = workbook_factory("bad", ["DATE", "NORM", "OT"], [[20260314, -8, 2]])
    output = tmp_path / "blocked.xlsx"
    assert run("sgp", source, output, strict=strict).status == "FAILED"
    assert not output.exists()


@pytest.mark.parametrize("field", ["strict", "validate_only", "overwrite", "week_ending"])
def test_api_rejects_truthy_policy_strings(clean_source, tmp_path, field):
    with pytest.raises(ValueError):
        run("sgp", clean_source, tmp_path / "blocked.xlsx", **{field: "false"})
    assert not (tmp_path / "blocked.xlsx").exists()


@pytest.mark.parametrize("destination", ["output", "report"])
@pytest.mark.parametrize("input_kind", ["source", "reference", "overrides", "profile"])
@pytest.mark.parametrize("alias", [False, True])
def test_every_input_path_is_protected(clean_source, tmp_path, destination, input_kind, alias):
    spec = load_profile("sgp")
    profile = tmp_path / "sgp.yaml"
    profile.write_text(yaml.safe_dump(spec))
    reference = tmp_path / "reference.csv"
    reference.write_text("DATE,NORM,OT,DAYFORCEUC1\n")
    overrides = tmp_path / "corrections.yaml"
    overrides.write_text("corrections: []\n")
    protected = {"source": clean_source, "reference": reference,
                 "overrides": overrides, "profile": profile}[input_kind]
    before = protected.read_bytes()
    path = protected
    if alias:
        (tmp_path / "folder").mkdir()
        path = tmp_path / "folder" / ".." / protected.name
    kwargs = {"config_dir": tmp_path, "reference": reference, "overrides": overrides,
              "week_ending": WEEK, "overwrite": True}
    if destination == "report":
        with pytest.raises(ValueError, match="Report must differ"):
            run("sgp", clean_source, tmp_path / "out.xlsx", report_path=path, **kwargs)
    else:
        result = run("sgp", clean_source, path, report_path=tmp_path / "audit.json", **kwargs)
        assert result.status == "FAILED"
        assert "IN_PLACE_OVERWRITE" in {issue.code for issue in result.issues}
    assert protected.read_bytes() == before


@pytest.mark.parametrize("fault", ["writer", "source", "reference", "overrides", "profile", "concurrent"])
def test_publication_failures_preserve_existing_files(clean_source, tmp_path, monkeypatch, fault):
    from factoryprep import engine

    profile = tmp_path / "sgp.yaml"
    profile.write_text(yaml.safe_dump(load_profile("sgp")))
    reference = tmp_path / "reference.csv"
    reference.write_text("DATE,NORM,OT,DAYFORCEUC1\n")
    overrides = tmp_path / "fixes.yaml"
    overrides.write_text("corrections: []\n")
    output = tmp_path / "candidate.xlsx"
    if fault != "concurrent":
        output.write_bytes(b"previous candidate")
    writer = engine.write_prepared

    def change_during_write(prepared, path, fmt, **kwargs):
        writer(prepared, path, fmt, **kwargs)
        if fault == "writer":
            raise OSError("synthetic write failure")
        paths = {"source": clean_source, "reference": reference,
                 "overrides": overrides, "profile": profile}
        if fault in paths:
            p = paths[fault]
            p.write_bytes(p.read_bytes() + b"\n")
        if fault == "concurrent":
            output.write_bytes(b"other run")

    monkeypatch.setattr(engine, "write_prepared", change_during_write)
    result = run("sgp", clean_source, output, config_dir=tmp_path, reference=reference,
                 overrides=overrides, week_ending=WEEK, overwrite=fault != "concurrent")
    assert result.status == "FAILED" and result.output_path is None
    assert output.read_bytes() == (b"other run" if fault == "concurrent" else b"previous candidate")
    assert not list(tmp_path.glob(".factoryprep-*"))
    assert json.loads((tmp_path / "candidate_quality.json").read_text())["status"] == "FAILED"


def test_existing_output_requires_explicit_overwrite(clean_source, tmp_path):
    output = tmp_path / "output.xlsx"
    output.write_bytes(b"previous")
    result = run("sgp", clean_source, output, week_ending=WEEK)
    assert result.status == "FAILED"
    assert "OUTPUT_EXISTS" in {issue.code for issue in result.issues}
    assert output.read_bytes() == b"previous"
    assert run("sgp", clean_source, output, week_ending=WEEK, overwrite=True).status == "PREPARED"


@pytest.mark.parametrize("headers,row", [
    (["DATE", "NORM", "OT", None], [20260314, 8, 2, "lost"]),
    (["DATE", "NORM", "OT"], [20260314, 8, 2, "overflow"]),
])
def test_unheaded_data_never_disappears(headers, row, workbook_factory, tmp_path):
    source = workbook_factory("unheaded", headers, [row])
    result = run("sgp", source, tmp_path / "blocked.xlsx", strict=False)
    assert result.status == "FAILED"
    assert "UNHEADED_DATA" in {issue.code for issue in result.issues}


@pytest.mark.parametrize("rule", [
    {"columns": {"non_null": ["Absent"]}},
    {"columns": {"negative_forbidden": ["Absent"]}},
    {"columns": {"duplicate_keys": ["Absent"]}},
    {"manual_review": [{"column": "Absent", "equals": 1}]},
    {"exclude_rows": [{"column": "Absent", "equals": 1}]},
    {"date_continuity_column": "Absent"},
    {"cross_field_sums": [{"parts": ["Absent"], "total": "NORM"}]},
])
def test_declared_checks_require_their_columns(clean_source, tmp_path, rule):
    spec = load_profile("sgp")
    if "columns" in rule:
        spec["columns"].update(rule["columns"])
    else:
        spec.update(rule)
    (tmp_path / "sgp.yaml").write_text(yaml.safe_dump(spec))
    result = run("sgp", clean_source, tmp_path / "blocked.xlsx", config_dir=tmp_path, strict=False)
    assert result.status == "FAILED"
    assert "CHECK_COLUMN_MISSING" in {issue.code for issue in result.issues}


def test_formula_looking_strings_remain_literal_xlsx_text(workbook_factory, tmp_path):
    source = workbook_factory("literal", ["DATE", "NORM", "OT", "DAYFORCEUC1", "=Header"],
                              [[20260314, 8, 2, "1000", "=1+1"]])
    wb = load_workbook(source)
    wb.active["E1"].data_type = wb.active["E2"].data_type = "s"
    wb.save(source)
    wb.close()
    output = tmp_path / "literal-output.xlsx"
    assert run("sgp", source, output, week_ending=WEEK).status == "PREPARED"
    wb = load_workbook(output, data_only=False)
    assert [(wb.active[c].value, wb.active[c].data_type) for c in ("E1", "E2")] == [
        ("=Header", "s"), ("=1+1", "s")]
    wb.close()


@pytest.mark.parametrize("kind", ["profile", "overrides", "batch"])
@pytest.mark.parametrize("text", ["id: sgp\nid: sgp\n", "1: value\n", "root: {key: 1, key: 2}\n"])
def test_yaml_duplicate_or_nonstring_keys_never_override(kind, text, tmp_path):
    path = tmp_path / "sgp.yaml"
    path.write_text(text)
    with pytest.raises(ConfigError, match="unique strings"):
        if kind == "profile":
            load_profile("sgp", tmp_path)
        elif kind == "overrides":
            load_overrides(path)
        else:
            load_batch_manifest(path)


@pytest.mark.parametrize("field", ["typo", "columns.typo", "output.typo", "table.typo",
                                    "dates.0.typo", "reconciliation.0.typo",
                                    "reconciliation.0.filters.0.typo"])
def test_unknown_profile_instructions_fail_before_source_read(field, tmp_path, monkeypatch):
    spec = load_profile("sgp")
    spec["table"] = {}
    target = spec
    for part in field.split(".")[:-1]:
        target = target[int(part)] if isinstance(target, list) else target[part]
    target["typo"] = True
    (tmp_path / "sgp.yaml").write_text(yaml.safe_dump(spec))
    monkeypatch.setattr("factoryprep.engine.read_book", lambda *a: pytest.fail("Source was read"))
    with pytest.raises(ConfigError, match="unknown keys"):
        run("sgp", tmp_path / "never.xlsx", config_dir=tmp_path)


@pytest.mark.parametrize("job", [None, [], "job", {}, {"profile": "sgp"},
    {"profile": "sgp", "input": "source.xlsx", "strict": "false"},
    {"profile": "sgp", "input": "source.xlsx", "overwrite": 1},
    {"profile": "sgp", "input": "source.xlsx", "week_ending": "20260314"},
    {"profile": "sgp", "input": "source.xlsx", "week_ending": "2026-03-13"},
    {"profile": "sgp", "input": "source.xlsx", "week_ending": "2026-02-30"},
    {"profile": "sgp", "input": "source.xlsx", "reprot": "ignored.json"},
])
def test_malformed_later_batch_job_prevents_earlier_publication(clean_source, tmp_path, job):
    output = tmp_path / "must-not-exist.xlsx"
    manifest = tmp_path / "batch.yaml"
    manifest.write_text(yaml.safe_dump({"jobs": [
        {"profile": "sgp", "input": str(clean_source), "output": str(output),
         "week_ending": "2026-03-14"}, job]}))
    result = CliRunner().invoke(app, ["batch", "--manifest", str(manifest)])
    assert result.exit_code == 2 and "Could not start batch" in result.output
    assert not output.exists()


@pytest.mark.parametrize("collision", ["input", "report", "output", "manifest"])
def test_batch_cross_job_paths_are_preflighted(clean_source, tmp_path, collision):
    manifest = tmp_path / "batch.yaml"
    first = {"profile": "sgp", "input": str(clean_source), "output": str(tmp_path / "first.xlsx")}
    second = {"profile": "sgp", "input": str(clean_source), "output": str(tmp_path / "second.xlsx")}
    if collision == "input":
        first["output"] = str(clean_source)
    elif collision == "manifest":
        first["report"] = str(manifest)
    else:
        second[collision] = first["output"]
    manifest.write_text(yaml.safe_dump({"jobs": [first, second]}))
    before = manifest.read_bytes(), clean_source.read_bytes()
    result = CliRunner().invoke(app, ["batch", "--manifest", str(manifest)])
    assert result.exit_code == 2 and "Could not start batch" in result.output
    assert before == (manifest.read_bytes(), clean_source.read_bytes())
    assert not (tmp_path / "first.xlsx").exists()


@pytest.fixture
def us_reports(workbook_factory, tmp_path, refresh_evidence):
    paths = []
    for profile, location in (("dayforce_ccb", "DPC CCB"), ("dayforce_non_ccb", "DPC BUS")):
        label = "Direct Labor" if profile == "dayforce_ccb" else "Direct Labour"
        source = workbook_factory(profile, ["Cost_Center", "Pay_Date", "Location", "Pay_Category", "Normal"],
                                   [[f"1000 > {label}", 20260314, location, "Reg", 8]])
        report = tmp_path / f"{profile}.json"
        result = run(profile, source, tmp_path / f"{profile}-out.xlsx", week_ending=WEEK,
                     overrides=refresh_evidence(source), report_path=report)
        assert result.status == "PREPARED", result.as_dict()
        paths.append(report)
    return paths


@pytest.mark.parametrize("fault", ["issues", "summary", "severity", "counts", "warning",
    "contract", "scoped", "period", "hash", "refresh", "owner", "timestamp", "total",
    "negative", "boolean", "rows", "source", "duplicate_json"])
def test_reconciliation_rejects_incomplete_or_inconsistent_evidence(us_reports, tmp_path, fault):
    path = us_reports[0]
    report = json.loads(path.read_text())
    diagnostics = report["diagnostics"]
    metric = diagnostics["filtered_reconciliation_metrics"]["us_ccb_reg_hours"]
    if fault in ("issues", "summary"):
        del report[fault]
    elif fault == "severity":
        report["issues"] = [{"severity": "unknown"}]
    elif fault == "counts":
        report["summary"]["warnings"] = False
    elif fault == "warning":
        report["issues"].append({"severity": "WARNING"})
        report["summary"]["warnings"] += 1
    elif fault in ("contract", "scoped"):
        diagnostics["reconciliation_contract_confirmed" if fault == "contract" else "reconciliation_scoped"] = "true"
    elif fault == "period":
        diagnostics["reconciliation_period"]["end"] = "20260314"
    elif fault == "hash":
        diagnostics["source_sha256"] = "bad"
    elif fault == "refresh":
        diagnostics["refresh_evidence"]["sha256"] = []
    elif fault == "owner":
        diagnostics["refresh_evidence"]["approved_by"] = ""
    elif fault == "timestamp":
        diagnostics["refresh_evidence"]["refreshed_at"] = "2026-03-14"
    elif fault in ("total", "negative", "boolean"):
        metric["total"] = {"total": float("nan"), "negative": -1, "boolean": True}[fault]
    elif fault == "rows":
        metric["rows"] = -1
    elif fault == "source":
        del report["input_path"]
    path.write_text(json.dumps(report))
    if fault == "duplicate_json":
        path.write_text(path.read_text().replace('"status": "PREPARED"',
            '"status": "FAILED", "status": "PREPARED"'))
    output = tmp_path / "combined.json"
    output.write_bytes(b"previous audit")
    with pytest.raises((ValueError, KeyError, TypeError)):
        combine_reports("us", us_reports, output)
    assert output.read_bytes() == b"previous audit"


def test_warning_free_components_reconcile_and_protect_hardlinks(us_reports, tmp_path):
    output = tmp_path / "combined.json"
    result = combine_reports("us", us_reports, output)
    assert result["paid_hours"] == 16 and result["ot_hours"] == 0
    alias = tmp_path / "alias.json"
    try:
        os.link(us_reports[0], alias)
    except PermissionError:
        pytest.skip("Host sandbox disallows hard-link creation; exact/relative aliases are covered")
    with pytest.raises(ValueError, match="overwrite"):
        combine_reports("us", us_reports, alias)


@pytest.mark.parametrize("profile,field,value", [
    ("sgp", "columns.required", []),
    ("sgp", "columns.numeric", ["NORM", "NORM"]),
    ("sgp", "output.columns", ["DATE"]),
    ("sgp", "output.date_format", "yyyymmdd"),
    ("sgp", "output.sheet", "X" * 32),
    ("sgp", "output.sheet", "bad/name"),
    ("sgp", "output.sheet", "'bad"),
    ("sgp", "source_schema_status", "confrimed"),
    ("sgp", "timecard", {}),
    ("sgp", "dates", [{"column": "DATE"}, {"column": "DATE"}]),
    ("sgp", "cross_field_sums", [{"parts": [], "total": "NORM"}]),
    ("sgp", "cross_field_sums", [{"parts": ["OT", "OT"], "total": "NORM"}]),
    ("sgp", "exclude_rows", [{"column": "NORM", "equals": 1, "in": [2]}]),
    ("sgp", "exclude_rows", [{"column": "NORM", "equals": {"value": 8}}]),
    ("sgp", "manual_review", [{"column": "NORM", "equals": True}]),
    ("sgp", "reconciliation.0.filters.0.in", []),
    ("sgp", "reconciliation.0.filters.0.in", [True]),
    ("sgp", "reconciliation.0.filters.0.in", [{"code": "1000"}]),
    ("reno", "defaults", {"segment": "PAC"}),
    ("reno", "output.columns", ["Paid Hours"]),
    ("reno", "output.auto_filter", True),
    ("reno", "reconciliation", []),
    ("jz", "output.columns", ["Paid Hours"]),
    ("jz", "output.number_formats", {"Paid Hours": "0.00"}),
    ("jz", "raw_source", {}),
    ("fagl", "output.sheet", "Ignored"),
])
def test_invalid_or_ignored_profile_instructions_are_rejected(profile, field, value, tmp_path):
    spec = load_profile(profile)
    target = spec
    for part in field.split(".")[:-1]:
        target = target[int(part)] if isinstance(target, list) else target[part]
    target[field.split(".")[-1]] = value
    (tmp_path / f"{profile}.yaml").write_text(yaml.safe_dump(spec))
    with pytest.raises(ConfigError):
        load_profile(profile, tmp_path)


def test_corrections_cannot_match_absent_null_keys_or_other_profiles(clean_source, tmp_path):
    fixes = tmp_path / "fixes.yaml"
    for profile, match, issue in (("sgp", {"Absent": None}, "OVERRIDE_MATCH_FAILURE"),
                                  ("ccb", {"NORM": 8.0}, "UNUSED_CORRECTION")):
        fixes.write_text(yaml.safe_dump({"corrections": [
            {"profile": profile, "match": match, "column": "NORM", "expected_old": 8.0, "new_value": 9}]}))
        result = run("sgp", clean_source, tmp_path / "blocked.xlsx", overrides=fixes, week_ending=WEEK)
        assert result.status == "FAILED" and issue in {i.code for i in result.issues}
        assert not (tmp_path / "blocked.xlsx").exists()


def test_correction_created_duplicates_block_by_default(workbook_factory, tmp_path):
    source = workbook_factory("employees", ["DATE", "NORM", "OT", "DAYFORCEUC1", "Employee"],
                              [[20260314, 8, 2, "1000", "A"], [20260314, 8, 2, "1000", "B"]])
    spec = load_profile("sgp")
    spec["columns"]["duplicate_keys"] = ["Employee"]
    (tmp_path / "sgp.yaml").write_text(yaml.safe_dump(spec))
    fixes = tmp_path / "fixes.yaml"
    fixes.write_text(yaml.safe_dump({"corrections": [{"profile": "sgp", "match": {"Employee": "B"},
        "column": "Employee", "expected_old": "B", "new_value": "A"}]}))
    result = run("sgp", source, tmp_path / "blocked.xlsx", config_dir=tmp_path,
                 overrides=fixes, week_ending=WEEK)
    assert result.status == "FAILED" and "DUPLICATE_KEY" in {i.code for i in result.issues}
    assert not (tmp_path / "blocked.xlsx").exists()


def test_malformed_csv_produces_failed_report(tmp_path):
    source = tmp_path / "malformed.csv"
    source.write_text('DATE,NORM,OT\n20260314,8,"unterminated\n')
    result = run("sgp", source, tmp_path / "blocked.xlsx")
    assert result.status == "FAILED"
    assert any(i.code == "PREPARATION_FAILURE" and "Malformed" in i.message for i in result.issues)
    assert json.loads((tmp_path / "blocked_quality.json").read_text())["status"] == "FAILED"


def test_reference_reordering_updates_report_and_rejects_blank_headers(clean_source, tmp_path):
    reference = tmp_path / "ref.csv"
    reference.write_text("OT,NORM,DATE,DAYFORCEUC1\n")
    result = run("sgp", clean_source, tmp_path / "out.xlsx", reference=reference, week_ending=WEEK)
    assert result.status == "PREPARED" and result.columns_out == ["OT", "NORM", "DATE", "DAYFORCEUC1"]
    reference.write_text("OT,,NORM,DATE,DAYFORCEUC1\n")
    assert run("sgp", clean_source, tmp_path / "blocked.xlsx", reference=reference,
               week_ending=WEEK).status == "FAILED"
    assert not (tmp_path / "blocked.xlsx").exists()


def test_nonfinite_aggregate_blocks_even_with_warning_exception(workbook_factory, tmp_path):
    source = workbook_factory("overflow", ["DATE", "NORM", "OT", "DAYFORCEUC1"],
                              [[20260314, 1e308, 0, "1000"], [20260314, 1e308, 0, "1000"]])
    result = run("sgp", source, tmp_path / "blocked.xlsx", week_ending=WEEK, strict=False)
    assert result.status == "FAILED"
    assert "INVALID_RECONCILIATION_VALUE" in {issue.code for issue in result.issues}
    assert not (tmp_path / "blocked.xlsx").exists()


@pytest.mark.parametrize("command", ["profiles", "describe"])
@pytest.mark.parametrize("invalid", [False, True])
def test_inspection_commands_fail_actionably_on_missing_or_invalid_profiles(command, invalid, tmp_path):
    if invalid:
        (tmp_path / "sgp.yaml").write_text("id: sgp\nignore_my_typo: true\n")
    args = [command, *(["sgp"] if command == "describe" else []), "--config-dir", str(tmp_path)]
    result = CliRunner().invoke(app, args)
    assert result.exit_code == 2 and "Could not" in result.output


def test_atomic_report_write_preserves_prior_report_on_serialization_failure(tmp_path):
    from factoryprep.safety import write_json

    report = tmp_path / "report.json"
    report.write_bytes(b"previous evidence")
    with pytest.raises(ValueError):
        write_json(report, {"unusable": float("nan")})
    assert report.read_bytes() == b"previous evidence"
    assert not list(tmp_path.glob(".factoryprep-*"))


@pytest.mark.parametrize("employee", ["Weekley, Sam", "Date, Alex"])
def test_reno_employee_names_cannot_be_silently_treated_as_headers(employee, workbook_factory, tmp_path):
    days = [WEEK - timedelta(days=i) for i in range(6, -1, -1)]
    source = workbook_factory("reno", ["Name", *days], [[employee, *([1] * 7)]])
    result = run("reno", source, tmp_path / "out.xlsx", week_ending=WEEK)
    assert result.status == "PREPARED" and result.diagnostics["weekly_paid_hours"] == 7


def test_reno_truncated_row_blocks_even_if_other_employees_cover_every_day(tmp_path):
    source = tmp_path / "reno.csv"
    source.write_text("Name," + ",".join(f"{day:02d}/03/2026" for day in range(8, 15))
                      + "\nComplete,1,1,1,1,1,1,1\nTruncated,1,1,1,1,1,1\n")
    result = run("reno", source, tmp_path / "blocked.xlsx", week_ending=WEEK, strict=False)
    assert result.status == "FAILED" and "MISSING_DAILY_CELL" in {i.code for i in result.issues}
    assert not (tmp_path / "blocked.xlsx").exists()


def test_reno_multiple_total_columns_require_explicit_layout(workbook_factory, tmp_path):
    days = [WEEK - timedelta(days=i) for i in range(6, -1, -1)]
    source = workbook_factory("reno", ["Name", *days, "Total", "Total Hours"],
                              [["Employee", *([1] * 7), 7, 99]])
    result = run("reno", source, tmp_path / "blocked.xlsx", week_ending=WEEK, strict=False)
    assert result.status == "FAILED" and "AMBIGUOUS_TOTAL_COLUMN" in {i.code for i in result.issues}
    assert not (tmp_path / "blocked.xlsx").exists()
