"""Console comparisons from the current preparation's source evidence only."""
from __future__ import annotations

from collections import defaultdict
from decimal import Decimal

from .models import Issue, RunReport
from .pipelines.reno import CONFIRMED_HOURS, HOLIDAY_HOURS, MISSING_DATES
from .reconcile import GROUPS, combine_components

# Paid first, then the additive OT terms. The profile owns the actual filters.
METRICS = {
    "sgp": ("paid_hours_selected_dayforceuc1", "ot_hours_selected_dayforceuc1"),
    "gbr": ("paid_hours_filtered", "ot1_hours_filtered", "ot2_hours_filtered"),
    "ccb": ("ccb_selected_cost_centers_reg", "ccb_selected_cost_centers_ot1",
            "ccb_selected_cost_centers_ot2"),
    **GROUPS["cbg"], **GROUPS["us"],
}
SCOPE = {
    "sgp": "Plant SGP | Non-US Paid Hours / Non-US OT Hours",
    "gbr": "Plant GBR | Non-US Paid Hours / Non-US OT Hours",
    "ccb": "Segment CCB | Temp Paid Hours / Temp OT Hours",
    "cbg": "Plant CBG | Temp Paid Hours / Temp OT Hours",
    "us": "US Paid Hours / US OT Hours",
}
DUPLICATES = ("External duplicate check: expect 0 groups with count > 1 by date, segment, "
              "plant, profit center and record source (not checked here).")


def report_issues(report: RunReport, concise: bool) -> tuple[list[Issue], list[str]]:
    issues = [issue for severity in ("ERROR", "WARNING", "INFO")
              for issue in report.issues if issue.severity == severity]
    if concise:
        issues = [issue for issue in issues if issue.severity != "INFO" or issue.code in {
            "APPROVED_CORRECTION", "WARNINGS_ALLOWED", "EXTERNAL_REFRESH_ATTESTED"}]
    limit = 8 if concise else 30
    displayed = issues[:limit] + [issue for issue in issues[limit:]
                                  if issue.code in {HOLIDAY_HOURS, CONFIRMED_HOURS, MISSING_DATES}]
    notes = []
    if len(issues) > len(displayed):
        notes.append(f"... {len(issues) - len(displayed)} further issues in JSON report")
    if concise:
        count = sum(issue.severity == "INFO" for issue in report.issues)
        if count:
            notes.append(f"Audit: {count} informational event(s) recorded in JSON report")
    return displayed, notes


def issue_detail(issue: Issue) -> str:
    coordinates = [f"row {issue.row}"] if issue.row is not None else []
    if issue.column:
        coordinates.append(issue.column)
    location = f" ({', '.join(coordinates)})" if coordinates else ""
    return f"{issue.code}{location}: {issue.message}"


def format_report(report: RunReport, *, concise: bool = False) -> str:
    lines = [f"[{report.status}] {report.profile} | source: {report.input_path}",
             (f"Sheet: {report.source_sheet or '?'} | rows: {report.rows_in} -> {report.rows_out}"
              f" | errors: {report.errors} | warnings: {report.warnings}")]
    if report.output_path:
        lines.append(f"Output: {report.output_path}")
    if report.report_path:
        lines.append(f"Quality report: {report.report_path}")
    issues, notes = report_issues(report, concise)
    if issues or notes:
        lines.extend(["", "Issues"])
        lines.extend(f"  {issue.severity}: {issue_detail(issue)}" for issue in issues)
        lines.extend(f"  {note}" for note in notes)
    comparisons = comparison_lines(report)
    if comparisons:
        lines.extend(["", *comparisons])
    return "\n".join(lines)


def _hours(paid, ot) -> str:
    return f"Paid hours (ZPAIDHRS) = {paid} | OT hours (ZOTHRS) = {ot}"


def _period(period: dict) -> str:
    return f"{period['start']} through {period['end']}"


def _terms(profile: str, metrics: dict, rules: list[dict]) -> list[str]:
    names = METRICS[profile]
    columns = {rule["name"]: rule["column"] for rule in rules}
    if any(name not in metrics or name not in columns for name in names):
        return ["UNAVAILABLE - missing reconciliation inputs. See the quality report."]
    parts = []
    for name in names:
        item = metrics[name]
        blanks = f", {item['blank_rows']} blank" if item.get("blank_rows") else ""
        column = columns[name]
        if profile == "cbg_core":
            column += " REG" if name == names[0] else " OT"
        if profile in GROUPS["us"]:
            column += " Reg" if name == names[0] else " OT 1.5"
        parts.append(f"{column} = {item['total']} ({item['rows']} rows{blanks})")
    ot = sum(Decimal(str(metrics[name]["total"])) for name in names[1:])
    if profile in GROUPS["cbg"]:
        return [" | ".join(parts)]
    return [" | ".join(parts), _hours(metrics[names[0]]["total"], ot)]


def _filters(rules: list[dict]) -> str:
    labels = {"in": "in", "exact_in": "in", "not_in": "excluding", "cost_center_in": "in",
              "code_in": "code in", "contains_any": "contains any"}
    filters = []
    for rule in rules:
        for condition in rule.get("filters", []):
            for op, label in labels.items():
                if op in condition:
                    values = ", ".join(map(str, condition[op]))
                    text = f"{condition['column']} {label} ({values})"
                    if text not in filters:
                        filters.append(text)
    return " | ".join(filters)


def _weekly(profile: str, d: dict) -> list[str]:
    if not d.get("reconciliation_scoped") or not d.get("reconciliation_period"):
        return ["UNAVAILABLE - weekly comparison requires a date column and --week-ending."]
    group = next((key for key, profiles in GROUPS.items() if profile in profiles), None)
    rules = d.get("reconciliation_rules", [])
    lines = [SCOPE[group or profile] + " | " + _period(d["reconciliation_period"])]
    if group:
        lines.append(f"{profile} contribution only. Compare the combined {group.upper()} total.")
    if group == "cbg" and "reconciliation_period_rows" in d:
        lines.append(f"Detail rows in the query week before filters: {d['reconciliation_period_rows']}")
    if group == "us" and "date_range" in d:
        span = d["date_range"]
        lines.append(f"Export dates before exclusions: {span['min']} through {span['max']}"
                     f" | excluded rows: {d['excluded_rows']}")
    lines.append("Configured filters: " + _filters(rules))
    if "manual_pivot" in d:
        pivot = d["manual_pivot"]
        lines.append("Manual Core pivot | Hours/Units by department and pay code")
        for dept, row in pivot["departments"].items():
            if row["rows"]:
                lines.append(f"  {dept:<23} REG = {row['REG']} | OT = {row['OT']}")
            else:
                lines.append(f"  {dept:<23} no matching rows")
        total = pivot["totals"]
        lines.append(f"Manual Core ({len(pivot['departments'])} departments, comparison only)"
                     f" | REG = {total['REG']} | OT = {total['OT']}")
        lines.append("Configured Core selection")
    lines.extend(_terms(profile, d["filtered_reconciliation_metrics"], rules))
    if "cumulative_comparison" in d:
        check = d["cumulative_comparison"]
        lines.append(f"Manual CCB query | date >= {check['start']} | file ends {check['file_end']}")
        lines.extend(_terms(profile, check["metrics"], rules))
    if profile in {"sgp", "gbr", "ccb"}:
        lines.append(DUPLICATES)
    return lines


def comparison_lines(report: RunReport) -> list[str]:
    profile, d = report.profile, report.diagnostics
    if "csv_totals" in d and report.status in {"PREPARED", "VALIDATED"}:
        lines = [f"ZPE Revenue | Billing month {d['billing_month']}"]
        for title, key in (("All CSV rows", "all"), ("Zero gross", "zero_gross"),
                           ("Nonzero gross", "nonzero_gross")):
            total = d["csv_totals"][key]
            lines.append(f"  {title} | {total['rows']} rows | Gross {total['gross']} | "
                         f"Net {total['net']} | Quantity {total['quantity']}")
        lines.append(f"Excluded outside billing month: {len(d['excluded_rows'])} rows")
        for fields, groups in d["eligible_groups"].items():
            if groups:
                lines.append(f"Nonzero gross by {fields}")
            for group in groups:
                label = " / ".join(group["key"].values())
                lines.append(f"  {label} | {group['rows']} rows | Gross {group['gross']} | "
                             f"Net {group['net']} | Quantity {group['quantity']}")
        missing = d["duplicate_checks"]["stage"]["rows_missing_document_or_item"]
        if missing:
            lines.append(f"Duplicate evidence: {len(missing)} rows missing document or item fields")
        lines.append(f"Saved CSV verification: {d['saved_csv']} | Destination comparisons pending")
        return lines
    if "source_file" in d and "duplicate_keys" in d:
        lines = ["ZPE Orders | Source controls"]
        if report.status == "FAILED":
            lines.append("Preparation blocked. Totals describe the source file.")
        scopes = [("Entire file", d["source_file"])]
        scopes.extend((year, totals) for year, totals in d["by_year"].items())
        if d["comparison_month"]:
            scopes.append((d["comparison_month"], d["month"]))
        for label, values in scopes:
            lines.append(f"  {label} | {values['rows']} rows | Quantity {values['quantity']} | "
                         f"Gross {values['gross_value']} | Unit price sum {values['unit_price']}")
        for field, groups in d.get("monthly_gross", {}).items():
            for group in groups:
                lines.append(f"  {field} {group['value']} | Gross {group['gross_value']}")
        keys = d["duplicate_keys"]
        lines.append(f"Duplicate check | {len(keys['groups'])} complete duplicate groups | "
                     f"{len(keys['incomplete_rows'])} rows with incomplete key")
        lines.append("Destination comparisons pending.")
        return lines
    if report.status not in {"PREPARED", "VALIDATED"} or report.errors:
        return ["Comparison unavailable - preparation or validation failed."]
    label = "Post-prep" if report.status == "PREPARED" else "Validation only"
    lines = [f"{label} | Source values for comparison (no destination queried)"]
    if report.warnings or d.get("reconciliation_contract_confirmed") is False:
        lines.append("PROVISIONAL - review warnings and filter scope before comparing.")
    if profile in METRICS:
        lines.extend(_weekly(profile, d))
    elif profile in {"reno", "jz"}:
        hours = d["template_hours"]
        plants = ", ".join(dict.fromkeys(str(r["plant"]) for r in hours))
        lines.append(f"Plant {plants} | Temp Paid Hours / Temp OT Hours"
                     f" | {d['week_start']} through {d['week_end']}")
        for r in hours:
            lines.append(f"  {r['date']} | {r['plant']} / {r['profit_center']}"
                         f" | Paid = {r['paid']} | OT = {r['ot']}")
        if profile == "reno":
            lines.append(_hours(d["weekly_paid_hours"], sum(r["ot"] for r in hours)))
        else:
            lines.append(_hours(d["paid_total"], d["ot_total"]))
        lines.append(DUPLICATES)
    elif profile == "taiwan":
        span = d["date_range"]
        for key, scope in [("file_hours", f"File {span['min']} through {span['max']}"),
                           ("week_hours", "Selected week")]:
            if key in d:
                item = d[key]
                if key == "week_hours":
                    scope += " " + _period(d["reconciliation_period"])
                lines.append(f"{scope} | {item['rows']} rows")
                lines.append(f"Earned hours = {item['Earn_Hours']} | "
                             + _hours(item["Paid_Hours"], item["Overtime_Hours"]))
    elif profile == "fagl":
        lines.append(f"Material Stock | {d['year_month']} | company and currency")
        for company, info in d["companies"].items():
            lines.append(f"  {company} | {info['currency']} {info['material_stock']}"
                         f" | {info['rows_out']} rows | {info['excluded_rows']} summaries excluded")
    elif profile == "farmingdale":
        lines.append(f"Open orders | {report.rows_out} detail rows | No hours query in the manual.")
    return lines


def combined_lines(result: dict) -> list[str]:
    group = result["group"]
    lines = [f"Combined {group.upper()} | {SCOPE[group]} | {_period(result['period'])}"]
    if "manual_comparison" in result:
        alt = result["manual_comparison"]
        if (alt["paid_hours"], alt["ot_hours"]) == (result["paid_hours"], result["ot_hours"]):
            lines.append("Configured Core + SSI and manual Core + SSI agree.")
        else:
            lines.extend(["Configured Core + SSI", _hours(result["paid_hours"], result["ot_hours"])])
        lines.append("Manual hours query | Core REG + SSI Straight Hrs | Core OT + SSI Overtime Hrs")
        lines.append(_hours(alt["paid_hours"], alt["ot_hours"]))
    else:
        lines.append(_hours(result["paid_hours"], result["ot_hours"]))
    if group == "cbg":
        period = result["period"]
        lines.append("ZWPDHRSDT from " + period["start"].replace("-", "") + " to "
                     + period["end"].replace("-", "") + " inclusive. Use SUM for hours.")
        lines.append("The manual's post-load COUNT checks duplicates across all plants and dates.")
        lines.append(DUPLICATES)
    return lines


def companion_lines(reports: list[RunReport]) -> list[str]:
    """Never pick a partner by file order, or scan old reports on disk."""
    pairs = defaultdict(list)
    for report in reports:
        for group, profiles in GROUPS.items():
            if report.profile in profiles:
                end = report.diagnostics.get("reconciliation_period", {}).get("end")
                pairs[group, end].append(report)
    lines = []
    for (group, end), members in pairs.items():
        try:
            result = combine_components(group, [(r.input_path, r.as_dict()) for r in members])
        except (ValueError, KeyError, TypeError) as exc:
            lines.append(f"Combined {group.upper()} UNAVAILABLE | week ending {end or 'unknown'}"
                         f" | {exc}. Use reconcile --group {group} with a matching pair.")
        else:
            lines.extend(combined_lines(result))
    return lines
