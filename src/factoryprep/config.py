"""Configuration discovery and fail-fast config integrity validation."""
from __future__ import annotations

import math
import re
import sys
from datetime import date
from pathlib import Path
from typing import Any

import yaml


class ConfigError(ValueError):
    pass


class UniqueLoader(yaml.SafeLoader):
    """Never let a later YAML key silently replace an earlier instruction."""


def _unique_mapping(loader, node):
    loader.flatten_mapping(node)
    result = {}
    for key_node, value_node in node.value:
        key = loader.construct_object(key_node)
        if not isinstance(key, str) or key in result:
            raise ConfigError("YAML keys must be unique strings")
        result[key] = loader.construct_object(value_node)
    return result


UniqueLoader.add_constructor(yaml.resolver.BaseResolver.DEFAULT_MAPPING_TAG, _unique_mapping)


def _read_yaml(path: Path) -> Any:
    try:
        return yaml.load(path.read_text(encoding="utf-8"), Loader=UniqueLoader)
    except yaml.YAMLError as exc:
        raise ConfigError(f"{path}: invalid YAML: {exc}") from exc


def _mapping(value: Any, location: str) -> dict:
    if not isinstance(value, dict):
        raise ConfigError(f"{location} must be a mapping")
    return value


def _strings(value: Any, location: str) -> None:
    if not isinstance(value, list) or any(
        not isinstance(item, str) or not item.strip() for item in value
    ):
        raise ConfigError(f"{location} must be a list of nonblank strings")


def _text(value: Any, location: str) -> None:
    if not isinstance(value, str) or not value.strip():
        raise ConfigError(f"{location} must be a nonblank string")


def _keys(data: dict, allowed: str, location: str) -> None:
    unknown = data.keys() - set(allowed.split())
    if unknown:
        raise ConfigError(f"{location}: unknown keys {sorted(unknown, key=str)}")


def _rules(data: dict, key: str, location: str) -> list[dict]:
    value = data.get(key, [])
    if not isinstance(value, list):
        raise ConfigError(f"{location}.{key} must be a list")
    for index, item in enumerate(value):
        _mapping(item, f"{location}.{key}[{index}]")
    return value


def _choices(value: Any, location: str) -> None:
    if not isinstance(value, list) or not value:
        raise ConfigError(f"{location} must be a nonempty list of scalar choices")
    if any(type(v) not in (str, int, float) or (isinstance(v, float) and not math.isfinite(v))
           or (isinstance(v, str) and not v.strip()) for v in value):
        raise ConfigError(f"{location} needs nonblank text or finite numbers")


def _scalar(value: Any, location: str) -> None:
    if value is not None and (type(value) not in (str, int, float) or (
        isinstance(value, float) and not math.isfinite(value)
    )):
        raise ConfigError(f"{location} must be finite scalar text/number or null")


def _validate_structure(data: dict, location: str) -> None:
    """Reject misspelled instructions rather than quietly using defaults."""
    _keys(data, "id description processor columns dates time_to_hours hours_encoding table "
          "header_scan_rows skip_summary_rows reconciliation reconciliation_date_column "
          "reconciliation_contract_confirmed manual_review cross_field_sums manual_departments comparison_start "
          "date_continuity_column date_continuity external_refresh source_schema_status output metadata "
          "defaults timecard source_mode raw_source weekly_source category_mapping exclude_rows "
          "clear_values companies source_headers exact_values so_type_aliases deferred_markers detection source_sheet automation",
          location)
    if "automation" in data:
        _validate_automation(data["automation"], location, data.get("processor", "tabular"))
    if "source_sheet" in data:
        _text(data["source_sheet"], f"{location}.source_sheet")
    if "detection" in data:
        detection = _mapping(data["detection"], f"{location}.detection")
        _keys(detection, "filename_patterns exclude_filename_patterns", f"{location}.detection")
        if not detection.get("filename_patterns"):
            raise ConfigError(f"{location}.detection needs nonempty filename_patterns")
        for key, patterns in detection.items():
            _strings(patterns, f"{location}.detection.{key}")
            if len(patterns) != len(set(patterns)):
                raise ConfigError(f"{location}.detection.{key}: duplicate patterns")
            for pattern in patterns:
                try:
                    expression = re.compile(pattern, re.IGNORECASE)
                except re.error as exc:
                    raise ConfigError(f"{location}.detection.{key}: invalid regex: {exc}") from exc
                if expression.fullmatch(""):
                    raise ConfigError(f"{location}.detection.{key}: patterns must not match empty names")
    if "metadata" in data:
        _mapping(data["metadata"], f"{location}.metadata")
    if "manual_departments" in data:
        departments = data["manual_departments"]
        _strings(departments, "manual_departments")
        keys = {re.sub("[^a-z0-9]+", "", d.lower()) for d in departments}
        if (data["id"] != "cbg_core" or not departments or "" in keys
                or len(keys) != len(departments)):
            raise ConfigError("manual_departments requires distinct CBG Core departments")
    if "comparison_start" in data:
        start = data["comparison_start"]
        _text(start, "comparison_start")
        if data["id"] != "ccb" or not data.get("reconciliation_date_column"):
            raise ConfigError("comparison_start requires a CCB reconciliation date column")
        try:
            if date.fromisoformat(start).isoformat() != start:
                raise ValueError
        except ValueError as exc:
            raise ConfigError("comparison_start needs YYYY-MM-DD") from exc
    columns = _mapping(data.get("columns", {}), f"{location}.columns")
    _keys(columns, "required drop expected numeric negative_forbidden non_null duplicate_keys "
          "allow_blank allow_blank_when_inactive allow_duplicate_headers aliases numeric_if_present "
          "numeric_input allow_dash_zero",
          f"{location}.columns")
    for key in ("required", "drop", "expected", "numeric", "negative_forbidden",
                "non_null", "duplicate_keys", "allow_blank"):
        if key in columns:
            _strings(columns[key], f"{location}.columns.{key}")
    aliases = _mapping(columns.get("aliases", {}), f"{location}.columns.aliases")
    for key in ("numeric_if_present",):
        if key in columns:
            _strings(columns[key], f"{location}.columns.{key}")
    if "allow_duplicate_headers" in columns and type(columns["allow_duplicate_headers"]) is not bool:
        raise ConfigError(f"{location}.columns.allow_duplicate_headers must be boolean")
    if "allow_dash_zero" in columns and type(columns["allow_dash_zero"]) is not bool:
        raise ConfigError(f"{location}.columns.allow_dash_zero must be boolean")
    encodings = _mapping(data.get("hours_encoding", {}), f"{location}.hours_encoding")
    inactive = _mapping(columns.get("allow_blank_when_inactive", {}), f"{location}.columns.allow_blank_when_inactive")
    if "time_to_hours" in data:
        _strings(data["time_to_hours"], f"{location}.time_to_hours")
    numeric_fields = set(columns.get("numeric", []) + columns.get("numeric_if_present", []) + data.get("time_to_hours", []))
    active_hours = data.get("automation", {}).get("period", {}).get("active_hours", [])
    if not set(active_hours) <= numeric_fields:
        raise ConfigError("Period active_hours must reference declared numeric/hour fields")
    for target, activity in inactive.items():
        _text(target, f"{location}.columns.allow_blank_when_inactive")
        _strings(activity, f"{location}.columns.allow_blank_when_inactive.{target}")
        if (not activity or len(set(activity)) != len(activity) or target in activity
                or not set(activity) <= numeric_fields or target in columns.get("allow_blank", [])):
            raise ConfigError("Conditional blanks require distinct declared hour/numeric fields and no unconditional blank rule")
    for column, encoding in encodings.items():
        if column not in data.get("time_to_hours", []) or encoding not in (
            "cell_format", "decimal_hours", "excel_days"
        ):
            raise ConfigError(f"{location}.hours_encoding needs a time_to_hours column and valid units")
    table = _mapping(data.get("table", {}), f"{location}.table")
    _keys(table, "first_data_row last_data_row summary_columns summary_labels end_before", f"{location}.table")
    if "end_before" in table:
        rule = _mapping(table["end_before"], f"{location}.table.end_before")
        _keys(rule, "column equals numeric_only blank_columns required tolerance check_sum", f"{location}.table.end_before")
        _text(rule.get("column"), f"{location}.table.end_before.column")
        if ("equals" in rule) == bool(rule.get("numeric_only")):
            raise ConfigError("Table end requires exactly one equals or numeric_only mode")
        if "equals" in rule:
            _text(rule["equals"], f"{location}.table.end_before.equals")
        for key in ("numeric_only", "required", "check_sum"):
            if key in rule and type(rule[key]) is not bool:
                raise ConfigError(f"Table end {key} must be boolean")
        if "check_sum" in rule and not rule.get("numeric_only"):
            raise ConfigError("Table end check_sum requires numeric_only mode")
        _strings(rule.get("blank_columns"), f"{location}.table.end_before.blank_columns")
        if not rule["blank_columns"] or rule["column"] in rule["blank_columns"]:
            raise ConfigError("Table end requires nonempty separate trailer guard columns")
        if "tolerance" in rule and (not rule.get("numeric_only") or type(rule["tolerance"]) not in (int, float)
                                    or not math.isfinite(rule["tolerance"]) or rule["tolerance"] < 0):
            raise ConfigError("Table end tolerance requires a nonnegative finite number in numeric_only mode")
    for key in ("first_data_row", "last_data_row"):
        if key in table and (type(table[key]) is not int or table[key] <= 0):
            raise ConfigError(f"{location}.table.{key} must be a positive integer")
    if table.get("last_data_row", float("inf")) < table.get("first_data_row", 1):
        raise ConfigError(f"{location}.table row range is reversed")
    for key in ("summary_columns", "summary_labels"):
        if key in table:
            _strings(table[key], f"{location}.table.{key}")
    for key in ("reconciliation_date_column", "source_mode"):
        if key in data:
            _text(data[key], f"{location}.{key}")
    if "reconciliation_contract_confirmed" in data and type(data["reconciliation_contract_confirmed"]) is not bool:
        raise ConfigError(f"{location}.reconciliation_contract_confirmed must be boolean")
    reno = _mapping(data.get("timecard", {}), f"{location}.timecard")
    _keys(reno, "date_input decimal_separator blank_hours zero_tokens combine_sheets "
          "picker_week_pattern holiday_pattern missing_sunday_zero missing_saturday_zero", f"{location}.timecard")
    if "picker_week_pattern" in reno:
        pattern = reno["picker_week_pattern"]
        _text(pattern, f"{location}.timecard.picker_week_pattern")
        try:
            expression = re.compile(pattern)
        except re.error as exc:
            raise ConfigError(f"{location}.timecard.picker_week_pattern invalid regex: {exc}") from exc
        if set(expression.groupindex) != {"year", "week"} or expression.fullmatch(""):
            raise ConfigError("timecard.picker_week_pattern requires named year and week groups")
    if "holiday_pattern" in reno:
        field = f"{location}.timecard.holiday_pattern"
        _text(reno["holiday_pattern"], field)
        try:
            holiday = re.compile(reno["holiday_pattern"])
        except re.error as exc:
            raise ConfigError(f"{field} invalid regex: {exc}") from exc
        if holiday.fullmatch(""):
            raise ConfigError(f"{field} must not match blank hours")
    for key, choices in {"date_input": ("DMY", "MDY", "YMD", "auto", "contiguous_week"),
                         "decimal_separator": (".", ",", "unique"),
                         "blank_hours": ("error", "zero")}.items():
        if key in reno and reno[key] not in choices:
            raise ConfigError(f"{location}.timecard.{key} must be one of {choices}")
    if "zero_tokens" in reno:
        _strings(reno["zero_tokens"], f"{location}.timecard.zero_tokens")
    for key in ("missing_sunday_zero", "missing_saturday_zero"):
        if key in reno and type(reno[key]) is not bool:
            raise ConfigError(f"timecard.{key} must be boolean")
    if "combine_sheets" in reno and type(reno["combine_sheets"]) is not bool:
        raise ConfigError("timecard.combine_sheets must be boolean")
    if reno.get("combine_sheets") and reno.get("date_input") != "contiguous_week":
        raise ConfigError("Combined Reno calendar requires contiguous_week date headers")
    if data.get("automation", {}).get("sheet_selection") == "calendar_week" and not reno.get("combine_sheets"):
        raise ConfigError("calendar_week selection requires timecard.combine_sheets")
    if "date_continuity" in data:
        continuity = _mapping(data["date_continuity"], f"{location}.date_continuity")
        _keys(continuity, "scope excluded_weekdays", f"{location}.date_continuity")
        if data.get("processor", "tabular") != "tabular" or not data.get("date_continuity_column"):
            raise ConfigError("date_continuity requires a tabular date_continuity_column")
        if continuity.get("scope", "source_span") != "source_span":
            raise ConfigError("date_continuity.scope must be source_span; explicit week overrides the span")
        excluded = continuity.get("excluded_weekdays", [])
        if (not isinstance(excluded, list) or any(type(day) is not int or not 0 <= day <= 6 for day in excluded)
                or len(set(excluded)) != len(excluded) or len(excluded) == 7):
            raise ConfigError("date_continuity.excluded_weekdays requires distinct weekday integers 0..6, not all seven")
    for key, names in aliases.items():
        _text(key, f"{location}.columns.aliases key")
        _strings(names, f"{location}.columns.aliases.{key}")
    output = _mapping(data.get("output", {}), f"{location}.output")
    _keys(output, "format sheet columns date_format number_formats preserve_fill_columns xlsx_layout "
          "auto_filter preserve_source_headers validation_sheet", f"{location}.output")
    for column, fmt in _mapping(output.get("number_formats", {}),
                                f"{location}.output.number_formats").items():
        _text(column, f"{location}.output.number_formats column")
        _text(fmt, f"{location}.output.number_formats format")
    if "preserve_fill_columns" in output:
        _strings(output["preserve_fill_columns"], f"{location}.output.preserve_fill_columns")
    if "auto_filter" in output and type(output["auto_filter"]) is not bool:
        raise ConfigError(f"{location}.output.auto_filter must be boolean")
    if "preserve_source_headers" in output and type(output["preserve_source_headers"]) is not bool:
        raise ConfigError(f"{location}.output.preserve_source_headers must be boolean")
    if "validation_sheet" in output and type(output["validation_sheet"]) is not bool:
        raise ConfigError(f"{location}.output.validation_sheet must be boolean")
    if output.get("format", "xlsx") not in ("xlsx", "csv"):
        raise ConfigError(f"{location}: output format must be xlsx or csv")
    if "xlsx_layout" in output and (
        data.get("processor") != "reno" or output.get("format", "xlsx") != "xlsx"
        or output["xlsx_layout"] != "reno_load"
    ):
        raise ConfigError(f"{location}.output.xlsx_layout must be reno_load for Reno XLSX")
    for key in ("sheet", "date_format"):
        if key in output:
            _text(output[key], f"{location}.output.{key}")
    if output.get("validation_sheet") and (
        output.get("format", "xlsx") != "xlsx"
        or output.get("sheet", "").lower() == "validation"
        or data.get("processor") == "fagl"
    ):
        raise ConfigError(f"{location}.output.validation_sheet needs single-source XLSX "
                          "and a detail sheet other than Validation")
    if "columns" in output:
        _strings(output["columns"], f"{location}.output.columns")
    if "header_scan_rows" in data:
        count = data["header_scan_rows"]
        if type(count) is not int or count <= 0:
            raise ConfigError(f"{location}.header_scan_rows must be a positive integer")
    for key in ("skip_summary_rows", "external_refresh"):
        if key in data and type(data[key]) is not bool:
            raise ConfigError(f"{location}.{key} must be a boolean")
    if "time_to_hours" in data:
        _strings(data["time_to_hours"], f"{location}.time_to_hours")
    for key in ("description", "date_continuity_column", "source_schema_status"):
        if key in data:
            _text(data[key], f"{location}.{key}")
    for rule in _rules(data, "dates", location):
        _keys(rule, "column input excel_format split_delimiter if_present fix_3digit_year_2xx", f"{location}.dates")
        if "if_present" in rule and type(rule["if_present"]) is not bool:
            raise ConfigError("dates.if_present must be boolean")
        _text(rule.get("column"), f"{location}.dates.column")
        if rule.get("input", "auto") not in ("auto", "DMY", "MDY", "YMD"):
            raise ConfigError(f"{location}.dates.input must be auto, DMY, MDY or YMD")
        for key in ("excel_format", "split_delimiter"):
            if key in rule:
                _text(rule[key], f"{location}.dates.{key}")
        if "fix_3digit_year_2xx" in rule and type(rule["fix_3digit_year_2xx"]) is not bool:
            raise ConfigError(f"{location}.dates.fix_3digit_year_2xx must be boolean")
    for rule in _rules(data, "exclude_rows", location):
        allowed = "column equals contains in cost_center_code expect_label expect_label_contains"
        if data.get("processor") == "fagl":
            allowed += " match require_summary_structure"
        if data.get("processor") == "zpe_revenue":
            allowed = "column outside_reporting_month"
        _keys(rule, allowed, f"{location}.exclude_rows")
        _text(rule.get("column"), f"{location}.exclude_rows.column")
        if sum(key in rule for key in (
            "equals", "contains", "in", "cost_center_code", "outside_reporting_month"
        )) != 1:
            raise ConfigError(f"{location}.exclude_rows needs exactly one matching operator")
        if "in" in rule:
            _choices(rule["in"], f"{location}.exclude_rows.in")
        if "equals" in rule:
            _scalar(rule["equals"], f"{location}.exclude_rows.equals")
        for key in ("contains", "expect_label_contains"):
            if key in rule:
                _text(rule[key], f"{location}.exclude_rows.{key}")
        for key in ("cost_center_code", "expect_label"):
            if key in rule:
                _text(rule[key], f"{location}.exclude_rows.{key}")
        if "cost_center_code" in rule and not rule["cost_center_code"].isdigit():
            raise ConfigError(f"{location}.cost_center_code must contain only digits")
    for rule in _rules(data, "manual_review", location):
        _keys(rule, "column equals message", f"{location}.manual_review")
        _text(rule.get("column"), f"{location}.manual_review.column")
        if "equals" not in rule:
            raise ConfigError(f"{location}.manual_review needs equals")
        _scalar(rule["equals"], f"{location}.manual_review.equals")
        if "message" in rule:
            _text(rule["message"], f"{location}.manual_review.message")
    for rule in _rules(data, "clear_values", location):
        _keys(rule, "column values", f"{location}.clear_values")
        _text(rule.get("column"), f"{location}.clear_values.column")
        _strings(rule.get("values"), f"{location}.clear_values.values")
        if not rule["values"] or len(set(rule["values"])) != len(rule["values"]):
            raise ConfigError(f"{location}.clear_values.values must be nonempty and unique")
    for rule in _rules(data, "cross_field_sums", location):
        _keys(rule, "parts total tolerance", f"{location}.cross_field_sums")
        _strings(rule.get("parts"), f"{location}.cross_field_sums.parts")
        if not rule["parts"] or len(set(rule["parts"])) != len(rule["parts"]):
            raise ConfigError(f"{location}.cross_field_sums.parts must be nonempty and unique")
        _text(rule.get("total"), f"{location}.cross_field_sums.total")
        tolerance = rule.get("tolerance", 0.02)
        if (type(tolerance) not in (int, float) or not math.isfinite(tolerance)
                or tolerance < 0):
            raise ConfigError(f"{location}.cross_field_sums.tolerance must be finite and nonnegative")
    filter_operators = ("in", "exact_in", "not_in", "contains_any", "cost_center_in", "code_in")
    for rule in _rules(data, "reconciliation", location):
        _keys(rule, "name label column filters", f"{location}.reconciliation")
        _text(rule.get("name"), f"{location}.reconciliation.name")
        if "label" in rule:
            _text(rule["label"], f"{location}.reconciliation.label")
        _text(rule.get("column"), f"{location}.reconciliation.column")
        for filt in _rules(rule, "filters", f"{location}.reconciliation"):
            _keys(filt, " ".join(("column", *filter_operators)), f"{location}.filters")
            _text(filt.get("column"), f"{location}.reconciliation.filters.column")
            if not any(key in filt for key in filter_operators):
                raise ConfigError(f"{location}.reconciliation.filters needs a supported operator")
            for key in filter_operators:
                if key in filt:
                    _choices(filt[key], f"{location}.reconciliation.filters.{key}")
            if "contains_any" in filt:
                _strings(filt["contains_any"], f"{location}.contains_any")
            if "cost_center_in" in filt:
                _strings(filt["cost_center_in"], f"{location}.cost_center_in")
                if any(not re.fullmatch(r"\s*\d+\s*>\s*\S.*", s) for s in filt["cost_center_in"]):
                    raise ConfigError(f"{location}.cost_center_in needs code > label entries")
            if "code_in" in filt and any(
                not isinstance(code, str) or not re.fullmatch(r"[0-9]+", code)
                for code in filt["code_in"]
            ):
                raise ConfigError(f"{location}.code_in needs digit-only strings")
    if data.get("reconciliation_date_column") and data["reconciliation_date_column"] not in {
        rule["column"] for rule in data.get("dates", [])
    }:
        raise ConfigError(f"{location}.reconciliation_date_column needs a declared date transform")
    if data.get("source_schema_status", "provisional") not in ("provisional", "confirmed"):
        raise ConfigError(f"{location}.source_schema_status must be provisional or confirmed")
    processor = data.get("processor", "tabular")
    if "allow_dash_zero" in columns and processor != "tabular":
        raise ConfigError(f"{location}.columns.allow_dash_zero requires the tabular processor")
    if "numeric_input" in columns and (
        columns["numeric_input"] != "decimal" or processor != "tabular" or output.get("format") != "csv"
    ):
        raise ConfigError(f"{location}.columns.numeric_input supports decimal for tabular CSV output")
    if processor == "reno":
        _keys(data, "id description processor metadata defaults timecard table output "
              "source_schema_status external_refresh detection source_sheet automation", location)
        _keys(table, "first_data_row last_data_row", f"{location}.table")
        _keys(output, "format sheet columns date_format validation_sheet xlsx_layout", f"{location}.output")
    elif processor == "fagl":
        _keys(data, "id description processor metadata companies source_headers columns exclude_rows output automation", location)
        _keys(columns, "required", f"{location}.columns")
        _keys(output, "format columns number_formats", f"{location}.output")
    elif processor == "zpe_orders":
        _keys(data, "id description processor source_headers exact_values so_type_aliases output detection "
              "source_sheet automation header_scan_rows", location)
        _keys(output, "format sheet number_formats", f"{location}.output")
        _validate_zpe_orders(data, output, location)
    elif processor == "zpe_revenue":
        _keys(data, "id description processor source_headers exact_values deferred_markers exclude_rows "
              "output detection source_sheet automation header_scan_rows", location)
        _keys(output, "format", f"{location}.output")
        _validate_zpe_revenue(data, output, location)
    elif processor == "jz":
        _keys(output, "format sheet columns date_format validation_sheet", f"{location}.output")
    elif "date_format" in output:
        raise ConfigError(f"{location}: tabular dates use dates[].excel_format, not output.date_format")
    groups = {"reno": ("defaults", "timecard"),
              "jz": ("source_mode", "raw_source", "weekly_source", "category_mapping"),
              "fagl": ("companies",),
              "zpe_orders": ("so_type_aliases",), "zpe_revenue": ("deferred_markers",)}
    for owner, keys in groups.items():
        if processor != owner and any(key in data for key in keys):
            raise ConfigError(f"{location}: {owner} options cannot be used by {processor}")
    if "exact_values" in data and processor not in {"zpe_orders", "zpe_revenue"}:
        raise ConfigError(f"{location}: exact_values requires a ZPE processor")
    if "source_headers" in data and processor not in {"fagl", "zpe_orders", "zpe_revenue"}:
        raise ConfigError(f"{location}: source_headers requires FAGL or a ZPE processor")
    if "clear_values" in data and processor != "tabular":
        raise ConfigError(f"{location}: clear_values is only supported by tabular")
    for key in ("required", "drop", "expected", "numeric", "numeric_if_present",
                "negative_forbidden", "non_null", "duplicate_keys", "allow_blank"):
        items = columns.get(key, [])
        if len(items) != len(set(items)):
            raise ConfigError(f"{location}.columns.{key} contains duplicates")
    for rules, key in ((data.get("dates", []), "column"),
                       (data.get("reconciliation", []), "name"),
                       (data.get("clear_values", []), "column")):
        names = [rule[key] for rule in rules]
        if len(names) != len(set(names)):
            raise ConfigError(f"{location}: duplicate rule {key}")
    if processor in ("tabular", "jz") and not columns.get("required"):
        raise ConfigError(f"{location}: nonempty columns.required is required")
    if processor == "tabular" and "columns" in output:
        raise ConfigError(f"{location}: tabular output.columns is unsupported; use a reference")
    if "columns" in output and len(output["columns"]) != len(set(output["columns"])):
        raise ConfigError(f"{location}.output.columns contains duplicates")
    if "sheet" in output and (len(output["sheet"]) > 31 or any(
        c in output["sheet"] for c in "[]:*?/\\"
    ) or output["sheet"].startswith("'") or output["sheet"].endswith("'")):
        raise ConfigError(f"{location}.output.sheet must be an exact valid Excel sheet name")
    if processor == "reno":
        defaults = _mapping(data.get("defaults"), f"{location}.defaults")
        _keys(defaults, "segment plant plant_name profit_center company_code", "defaults")
        for key in ("segment", "plant_name", "profit_center"):
            _text(defaults.get(key), f"{location}.defaults.{key}")
        for key in ("plant", "company_code"):
            code = defaults.get(key)
            if type(code) is not int and not (isinstance(code, str) and re.fullmatch(r"[0-9]+", code)):
                raise ConfigError(f"{location}.defaults.{key} must be a positive integer code")
            if int(code) <= 0:
                raise ConfigError(f"{location}.defaults.{key} must be a positive integer code")
        if output.get("columns") != ["Segment", "Plant", "Plant name", "Profitcenter",
                                     "Companycode", "Date", "Paid Hours", "OT Hours"]:
            raise ConfigError(f"{location}: Reno requires its exact output columns")
    if data.get("processor") == "jz":
        if "raw_source" in data and data.get("source_mode") != "raw_cells":
            raise ConfigError(f"{location}: raw_source requires source_mode: raw_cells")
        if data.get("source_mode", "staging") not in ("staging", "raw_cells"):
            raise ConfigError(f"{location}.source_mode must be staging or raw_cells")
        mappings = _mapping(data.get("category_mapping"), f"{location}.category_mapping")
        if not mappings or not output.get("columns"):
            raise ConfigError(f"{location}: jz needs category_mapping and output.columns")
        if output["columns"] != ["Segment", "Plant", "Plant name", "Profitcenter", "Companycode",
                                  "Date", "Paid Hours", "OT Hours"]:
            raise ConfigError(f"{location}: JZ requires its exact output columns")
        for category, spec in mappings.items():
            _text(category, f"{location}.category_mapping key")
            _mapping(spec, f"{location}.category_mapping.{category}")
            _keys(spec, "segment plant plant_name profit_center company_code", "category_mapping")
            for key in ("segment", "plant", "plant_name", "profit_center", "company_code"):
                if not isinstance(spec.get(key), (str, int)) or isinstance(spec.get(key), bool):
                    raise ConfigError(f"{location}.category_mapping.{category}.{key} is required")
        if "weekly_source" in data:
            weekly = _mapping(data["weekly_source"], f"{location}.weekly_source")
            _keys(weekly, "sheet year anchor_week anchor_sunday year_row week_row category_rows source_schema_status", "weekly_source")
            if weekly.get("source_schema_status", "provisional") not in ("provisional", "confirmed"):
                raise ConfigError("weekly_source.source_schema_status must be provisional or confirmed")
            _text(weekly.get("sheet"), f"{location}.weekly_source.sheet")
            for key in ("year", "anchor_week", "year_row", "week_row"):
                if type(weekly.get(key)) is not int or weekly[key] < 1:
                    raise ConfigError(f"{location}.weekly_source.{key} must be positive integer")
            if weekly["anchor_week"] > 53:
                raise ConfigError("weekly_source.anchor_week must be within 1..53")
            try:
                anchor = date.fromisoformat(weekly["anchor_sunday"])
            except (KeyError, TypeError, ValueError) as exc:
                raise ConfigError("weekly_source.anchor_sunday needs ISO date text") from exc
            if anchor.weekday() != 6 or anchor.year != weekly["year"]:
                raise ConfigError("weekly_source anchor must be Sunday in the configured year")
            rows = _mapping(weekly.get("category_rows"), "weekly_source.category_rows")
            if rows.keys() != mappings.keys() or any(
                type(r) is not int or r < 1 for r in rows.values()
            ):
                raise ConfigError("weekly_source must map all categories to positive row integers")
            used = [r + offset for r in rows.values() for offset in (0, 1)]
            if len(set(used)) != len(used) or {weekly["year_row"], weekly["week_row"]} & set(used):
                raise ConfigError("weekly_source category/OT/header rows must be distinct")
        if data.get("source_mode") == "raw_cells":
            raw = _mapping(data.get("raw_source"), f"{location}.raw_source")
            _keys(raw, "sheet approval week_ending_cell date_input categories", "raw_source")
            for key in ("sheet", "approval", "week_ending_cell"):
                _text(raw.get(key), f"{location}.raw_source.{key}")
            if raw.get("date_input") not in ("DMY", "MDY", "YMD"):
                raise ConfigError(f"{location}.raw_source.date_input must be explicit")
            cells = _mapping(raw.get("categories"), f"{location}.raw_source.categories")
            if cells.keys() != mappings.keys():
                raise ConfigError(f"{location}.raw_source must map exactly all categories")
            addresses = [raw["week_ending_cell"]]
            for category, item in cells.items():
                _mapping(item, f"{location}.raw_source.{category}")
                _keys(item, "label_cell paid_cell ot_cell", "raw_source.categories")
                for key in ("label_cell", "paid_cell", "ot_cell"):
                    _text(item.get(key), f"{location}.raw_source.{category}.{key}")
                    addresses.append(item[key])
            if any(not re.fullmatch(r"[A-Z]{1,3}[1-9][0-9]*", a) for a in addresses):
                raise ConfigError(f"{location}.raw_source requires A1 cell addresses")
            if len(addresses) != len(set(addresses)):
                raise ConfigError(f"{location}.raw_source cell addresses must be distinct")


def _validate_zpe_orders(data: dict, output: dict, location: str) -> None:
    headers = data.get("source_headers")
    _strings(headers, f"{location}.source_headers")
    repeated = {name for name in headers if headers.count(name) > 1}
    measures = {" Order Qty ", "Gross value", "Unit price"}
    fields = {"Profit Center", "Line Of Business", "SO Type", "Company Code", "ZRegion", "Sales Group"}
    required = fields | measures | {"Sales Document", "Sales document item", "Order Input Date"}
    if (len(headers) != 42 or headers[-1] != "Month" or headers.count("Currency Code") != 2
            or repeated != {"Currency Code"} or not required <= set(headers[:-1])):
        raise ConfigError(f"{location}: expected 41 ZPE Orders fields, two Currency Code columns and Month at AP")
    exact_values = _mapping(data.get("exact_values"), f"{location}.exact_values")
    if set(exact_values) != fields:
        raise ConfigError(f"{location}: exact_values must cover the six ZPE Orders value checks")
    for field, choices in exact_values.items():
        _strings(choices, f"{location}.exact_values.{field}")
        if not choices or len(choices) != len(set(choices)):
            raise ConfigError(f"{location}: exact_values.{field} needs distinct choices")
    alias_location = f"{location}.so_type_aliases"
    so_types = exact_values["SO Type"]
    for source, target in _mapping(data.get("so_type_aliases", {}), alias_location).items():
        _text(source, alias_location)
        _text(target, alias_location)
        if source in so_types or target not in so_types or source.casefold() != target.casefold():
            raise ConfigError(f"{alias_location}: expected a case variant mapped to a canonical SO Type")
    if (output.get("sheet") != "YTD" or output.get("format") != "xlsx"
            or set(output.get("number_formats", {})) != measures or data.get("header_scan_rows", 1) != 1):
        raise ConfigError(f"{location}: ZPE Orders requires a row-one header and formatted YTD XLSX")


def _validate_zpe_revenue(data: dict, output: dict, location: str) -> None:
    headers = data.get("source_headers")
    _strings(headers, f"{location}.source_headers")
    fields = {"Profit Center", "Company", "Line of Business", "Sales Order Type",
              "ZBURegion/Territory", "Sales Group"}
    if (len(headers) != 36 or len(set(headers)) != 36 or not fields <= set(headers)
            or headers[:5] != ["Billing Document", "Billing Document item", "Sales Document",
                               "Sales Document Item", "Billing Doc Date"]
            or headers[13] != "Segment"
            or headers[32:] != ["Sale Quantity", "Gross Revenue", "Net Revenue", "Sales Group"]):
        raise ConfigError(f"{location}: expected the 36 positional ZPE Revenue headers")
    vocabulary = _mapping(data.get("exact_values"), f"{location}.exact_values")
    if set(vocabulary) != fields:
        raise ConfigError(f"{location}: exact_values must cover the six Revenue pre-checks")
    for field, choices in vocabulary.items():
        _choices(choices, f"{location}.exact_values.{field}")
        _strings(choices, f"{location}.exact_values.{field}")
    markers = _mapping(data.get("deferred_markers"), f"{location}.deferred_markers")
    if markers != {"MTD PY Regular add back USD": "PY", "MTD CM back out": "CM",
                   "MTD PM Regular add back USD": "PM"}:
        raise ConfigError(f"{location}: expected the three exact Revenue deferred markers")
    if data.get("exclude_rows") != [{"column": "Billing Doc Date", "outside_reporting_month": True}]:
        raise ConfigError(f"{location}: exclude_rows must declare the Billing Doc Date month filter")
    if output.get("format") != "csv" or data.get("header_scan_rows", 1) != 1:
        raise ConfigError(f"{location}: ZPE Revenue requires row-one headers and CSV output")


def _validate_automation(value: Any, location: str, processor: str) -> None:
    location += ".automation"
    auto = _mapping(value, location)
    if processor == "fagl":
        _keys(auto, "source_files source_sheet period_file year_month source_periods", location)
        for key in ("source_sheet", "period_file"):
            _text(auto.get(key), f"{location}.{key}")
        sources = _mapping(auto.get("source_files"), f"{location}.source_files")
        if set(sources) != {"3600", "5600", "7600"}:
            raise ConfigError(f"{location}.source_files requires exactly 3600/5600/7600")
        names = [*sources.values(), auto["period_file"]]
        for name in names:
            _text(name, f"{location}.filename")
            if Path(name).name != name or name in (".", ".."):
                raise ConfigError(f"{location}: source/period filenames must be plain basenames")
        if len({name.casefold() for name in names}) != len(names):
            raise ConfigError(f"{location}: source and period filenames must be distinct")
        if auto.get("year_month") is not None:
            _reporting_month(auto["year_month"], location)
        seen = set()
        for binding in _rules(auto, "source_periods", location):
            _keys(binding, "year_month source_sha256", f"{location}.source_periods")
            _reporting_month(binding.get("year_month"), location)
            hashes = _mapping(binding.get("source_sha256"), location)
            if set(hashes) != set(sources) or any(not isinstance(h, str) or not re.fullmatch(r"[a-fA-F0-9]{64}", h) for h in hashes.values()):
                raise ConfigError("FAGL source period requires exact SHA-256 for all three companies")
            key = tuple(hashes[c].lower() for c in sorted(sources))
            if key in seen:
                raise ConfigError("Duplicate/conflicting FAGL source-period fingerprints")
            seen.add(key)
        return
    _keys(auto, "sheet_pattern sheet_selection group period overrides evidence", location)
    for key in ("sheet_pattern", "group", "overrides", "evidence"):
        if key in auto:
            _text(auto[key], f"{location}.{key}")
    if "sheet_pattern" in auto:
        try:
            expression = re.compile(auto["sheet_pattern"])
        except re.error as exc:
            raise ConfigError(f"{location}.sheet_pattern invalid regex: {exc}") from exc
        if expression.fullmatch(""):
            raise ConfigError(f"{location}.sheet_pattern cannot match an empty name")
    if auto.get("sheet_selection", "unique") not in ("unique", "latest_date_header", "calendar_week"):
        raise ConfigError(f"{location}.sheet_selection must be unique, latest_date_header or calendar_week")
    if auto.get("sheet_selection") in ("latest_date_header", "calendar_week") and processor != "reno":
        raise ConfigError(f"{location}.date-header/calendar selection is only supported for Reno")
    if auto.get("sheet_selection") == "calendar_week" and _mapping(auto.get("period"), f"{location}.period").get("strategy") != "reno_calendar":
        raise ConfigError("calendar_week selection requires reno_calendar period")
    if "overrides" in auto and "evidence" in auto:
        raise ConfigError(f"{location}: declare overrides or evidence, not both")
    for key in ("overrides", "evidence"):
        if key in auto:
            # Assets may be config-relative subpaths, never shell expressions/templates.
            path = Path(auto[key])
            if path.anchor or path.drive or ".." in path.parts or re.match(r"^[A-Za-z]:|^[\\/]", auto[key]):
                raise ConfigError(f"{location}.{key} must stay within its config/source directory")
            if key == "evidence" and any(
                part not in ("stem",) for part in re.findall(r"\{([^{}]*)\}", auto[key])
            ):
                raise ConfigError(f"{location}.evidence only supports the {{stem}} placeholder")
            remaining = auto[key].replace("{stem}", "") if key == "evidence" else auto[key]
            if "{" in remaining or "}" in remaining:
                raise ConfigError(f"{location}.{key} contains an unsupported placeholder")
    period = _mapping(auto.get("period"), f"{location}.period")
    _keys(period, "strategy column pattern format value verify_column input active_hours", f"{location}.period")
    strategy = period.get("strategy")
    allowed = {"source_unique_week", "latest_source_week", "source_week_ending",
               "filename_date", "jz_filename_week", "jz_raw_cell", "reno_header", "reno_calendar", "fixed", "none"}
    if strategy not in allowed:
        raise ConfigError(f"{location}.period.strategy must be one of {sorted(allowed)}")
    fields = {
        "source_unique_week": "column input active_hours", "latest_source_week": "column input active_hours",
        "source_week_ending": "column input active_hours", "filename_date": "pattern format verify_column input",
        "jz_filename_week": "pattern", "jz_raw_cell": "", "reno_header": "", "reno_calendar": "", "fixed": "value", "none": "",
    }
    _keys(period, "strategy " + fields[strategy], f"{location}.period")
    if "active_hours" in period:
        _strings(period["active_hours"], f"{location}.period.active_hours")
        if not period["active_hours"] or len(set(period["active_hours"])) != len(period["active_hours"]):
            raise ConfigError("Period active_hours must be nonempty distinct column names")
    if "input" in period and period["input"] not in ("MDY", "DMY", "YMD", "auto"):
        raise ConfigError(f"{location}.period.input must be MDY, DMY, YMD or auto")
    if strategy == "filename_date" and "input" in period and not period.get("verify_column"):
        raise ConfigError(f"{location}.period.input requires verify_column")
    if strategy in {"source_unique_week", "latest_source_week", "source_week_ending"}:
        _text(period.get("column"), f"{location}.period.column")
    if strategy in {"filename_date", "jz_filename_week"}:
        _text(period.get("pattern"), f"{location}.period.pattern")
        try:
            expression = re.compile(period["pattern"], re.IGNORECASE)
        except re.error as exc:
            raise ConfigError(f"{location}.period.pattern invalid regex: {exc}") from exc
        required = {"date"} if strategy == "filename_date" else {"year", "week"}
        if not required <= expression.groupindex.keys():
            raise ConfigError(f"{location}.period.pattern needs named groups {sorted(required)}")
    if strategy == "filename_date":
        _text(period.get("format"), f"{location}.period.format")
    if strategy == "fixed":
        _text(period.get("value"), f"{location}.period.value")
        try:
            from datetime import date
            if not re.fullmatch(r"[0-9]{4}-[0-9]{2}-[0-9]{2}", period["value"]):
                raise ValueError("not YYYY-MM-DD")
            if date.fromisoformat(period["value"]).weekday() != 5:
                raise ValueError("not Saturday")
        except ValueError as exc:
            raise ConfigError(f"{location}.period.value requires a Saturday YYYY-MM-DD") from exc
    if strategy in ("jz_filename_week", "jz_raw_cell") and processor != "jz":
        raise ConfigError(f"{location}.{strategy} requires JZ")
    if strategy in ("reno_header", "reno_calendar") and processor != "reno":
        raise ConfigError(f"{location}.{strategy} requires Reno")
    if strategy == "reno_calendar" and auto.get("sheet_selection") != "calendar_week":
        raise ConfigError("reno_calendar period requires calendar_week sheet selection")
    for key in ("verify_column",):
        if key in period:
            _text(period[key], f"{location}.period.{key}")


def profiles_directory() -> Path:
    # Development editable install and wheel installations both contain profiles.
    embedded = Path(__file__).parent / "profiles"
    return embedded if embedded.is_dir() else Path(__file__).resolve().parents[2] / "config/profiles"


def automation_asset(name: str, config_dir: Path | None = None) -> Path:
    root = config_dir or profiles_directory()
    if root.resolve() == (Path(__file__).parent / "profiles").resolve():
        checkout = Path(__file__).resolve().parents[2]
        if not getattr(sys, "frozen", False) and (checkout / "pyproject.toml").is_file():
            return checkout / "config/examples" / name
        return Path(__file__).parent / "assets" / name
    return root.parent / name


def load_reporting_period(path: Path) -> str:
    data = _read_yaml(path)
    if not isinstance(data, dict) or set(data) != {"year_month"}:
        raise ConfigError(f"{path}: requires only year_month: 'YYYYMM'")
    return _reporting_month(data["year_month"], str(path))


def _reporting_month(value: Any, location: str) -> str:
    value = str(value)
    if not re.fullmatch(r"[0-9]{6}", value) or not (
        1 <= int(value[:4]) <= 9999 and 1 <= int(value[4:]) <= 12
    ):
        raise ConfigError(f"{location}: set year_month to the export's actual YYYYMM; cannot infer it")
    return value


def load_profile(name: str, config_dir: Path | None = None) -> dict[str, Any]:
    root = config_dir or profiles_directory()
    if not isinstance(name, str) or not name.replace("_", "").replace("-", "").isalnum():
        raise ConfigError("Profile may only contain letters, digits, hyphens and underscores")
    path = root / f"{name}.yaml"
    if not path.is_file():
        raise ConfigError(f"Unknown profile '{name}'. Available: {', '.join(available_profiles(root))}")
    data = _read_yaml(path)
    if not isinstance(data, dict) or data.get("id") != name:
        raise ConfigError(f"{path}: profile must be a mapping with id: {name}")
    if data.get("processor", "tabular") not in ("tabular", "reno", "jz", "fagl", "zpe_orders", "zpe_revenue"):
        raise ConfigError(f"{path}: unknown processor '{data.get('processor')}'")
    _validate_structure(data, str(path))
    if data.get("processor") == "fagl":
        if data.get("companies") != ["3600", "5600", "7600"]:
            raise ConfigError("FAGL requires ordered companies 3600, 5600, 7600")
        _strings(data.get("source_headers"), "fagl.source_headers")
        headers = data["source_headers"]
        required = data.get("columns", {}).get("required", [])
        if len(headers) != 17 or len(set(headers)) != 17 or not set(required) <= set(headers):
            raise ConfigError("FAGL requires 17 distinct source headers including retained fields")
        if data.get("output", {}).get("columns") != ["Year Month", "Company Code", *required]:
            raise ConfigError("FAGL output must prepend Year Month and Company Code")
        rules = data.get("exclude_rows", [])
        if rules != [{"column": "G/L Account", "in": ["FFFF99", "FFFF00"],
                      "match": "resolved_fill_rgb", "require_summary_structure": True}]:
            raise ConfigError("FAGL requires guarded yellow summary exclusion rules")
    return data


def load_fagl_manifest(path: Path) -> dict[str, tuple[Path, str]]:
    """Explicit company mapping; relative inputs resolve beside the manifest."""
    data = _read_yaml(path)
    if not isinstance(data, dict) or set(data) != {"sources"}:
        raise ConfigError("FAGL manifest requires only a sources list")
    if not isinstance(data["sources"], list):
        raise ConfigError("FAGL sources must be a list")
    sources = {}
    for item in data["sources"]:
        if not isinstance(item, dict) or set(item) != {"company", "input", "sheet"}:
            raise ConfigError("Each FAGL source requires company, input and sheet only")
        code = str(item["company"])
        if code not in ("3600", "5600", "7600") or code in sources:
            raise ConfigError("FAGL company must be unique and one of 3600, 5600, 7600")
        _text(item["input"], "FAGL input")
        _text(item["sheet"], "FAGL sheet")
        source = (path.resolve().parent / item["input"]).resolve()
        if source.suffix.lower() != ".xlsx":
            raise ConfigError("FAGL sources must be .xlsx exports")
        sources[code] = (source, item["sheet"])
    if set(sources) != {"3600", "5600", "7600"}:
        raise ConfigError("FAGL requires exactly all three companies")
    paths = [source for source, _ in sources.values()]
    if len({str(p).casefold() for p in paths}) != 3 or any(
        a.exists() and b.exists() and a.samefile(b)
        for i, a in enumerate(paths) for b in paths[i + 1:]
    ):
        raise ConfigError("Each FAGL company requires a different source file")
    return sources


def available_profiles(root: Path | None = None) -> list[str]:
    return sorted(p.stem for p in (root or profiles_directory()).glob("*.yaml"))


def validate_source_evidence(value: Any) -> None:
    import re
    from datetime import datetime

    evidence = _mapping(value, "source_evidence")
    _keys(evidence, "sha256 refreshed_at approved_by", "source_evidence")
    for key in ("sha256", "refreshed_at", "approved_by"):
        _text(evidence.get(key), f"source_evidence.{key}")
    if not re.fullmatch(r"[a-fA-F0-9]{64}", evidence["sha256"]):
        raise ConfigError("source_evidence.sha256 must be a SHA-256 hex digest")
    try:
        refreshed = datetime.fromisoformat(evidence["refreshed_at"])
        if refreshed.tzinfo is None:
            raise ValueError("timezone missing")
    except ValueError as exc:
        raise ConfigError("source_evidence.refreshed_at needs an ISO timestamp with timezone") from exc


def load_overrides(path: Path | None) -> dict[str, Any]:
    if path is None:
        return {}
    content = _read_yaml(path)
    if not isinstance(content, dict) or not isinstance(content.get("corrections", []), list):
        raise ConfigError("Overrides must be YAML mapping containing a corrections list")
    _keys(content, "corrections source_evidence", str(path))
    if "source_evidence" in content:
        validate_source_evidence(content["source_evidence"])
    for fix in _rules(content, "corrections", str(path)):
        _keys(fix, "profile column match expected_old new_value", "corrections")
        for key in ("profile", "column"):
            _text(fix.get(key), f"{path}.corrections.{key}")
        if not _mapping(fix.get("match"), f"{path}.corrections.match"):
            raise ConfigError(f"{path}.corrections.match must not be empty")
        if not {"expected_old", "new_value"} <= fix.keys():
            raise ConfigError(f"{path}.corrections needs expected_old and new_value")
        for key in fix["match"]:
            _text(key, "corrections.match column")
        for value in [*fix["match"].values(), fix["expected_old"], fix["new_value"]]:
            if isinstance(value, (dict, list, set, bool)) or (
                isinstance(value, float) and not math.isfinite(value)
            ):
                raise ConfigError("Correction values must be finite scalar values or null")
    return content


def load_batch_manifest(path: Path) -> list[dict]:
    """Validate the entire manifest before any job can publish output.

    Relative paths retain the CLI's working-directory convention.
    """
    data = _read_yaml(path)
    if not isinstance(data, dict) or not isinstance(data.get("jobs"), list):
        raise ConfigError("Manifest needs a jobs: list")
    _keys(data, "jobs", "batch")
    if not data["jobs"]:
        raise ConfigError("Manifest jobs: list must not be empty")
    for index, job in enumerate(data["jobs"], 1):
        location = f"batch job {index}"
        _mapping(job, location)
        _keys(job, "profile input output config_dir sheet week_ending reference overrides "
              "strict report overwrite", location)
        for key in ("profile", "input"):
            _text(job.get(key), f"{location}.{key}")
        for key in ("output", "config_dir", "sheet", "week_ending", "reference", "overrides", "report"):
            if key in job:
                _text(job[key], f"{location}.{key}")
        for key in ("strict", "overwrite"):
            if key in job and type(job[key]) is not bool:
                raise ConfigError(f"{location}.{key} must be boolean")
        if "week_ending" in job:
            import re
            from datetime import date
            if not re.fullmatch(r"\d{4}-\d{2}-\d{2}", job["week_ending"]):
                raise ConfigError(f"{location}.week_ending requires YYYY-MM-DD text")
            try:
                week = date.fromisoformat(job["week_ending"])
            except ValueError as exc:
                raise ConfigError(f"{location}.week_ending is invalid") from exc
            if week.weekday() != 5:
                raise ConfigError(f"{location}.week_ending must be Saturday")
    return data["jobs"]
