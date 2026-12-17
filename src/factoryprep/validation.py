"""Project existing source reconciliation evidence into a workbook summary."""
from __future__ import annotations

from .models import Context, Prepared, RunReport


def build_validation_sheet(ctx: Context, report: RunReport) -> Prepared:
    """Use the calculation's results; never reinterpret filters or missing totals."""
    profile = ctx.profile
    diagnostics = report.diagnostics
    rows = []

    def add(check, details, status=None, hours=None, count=None):
        rows.append({"Check": check, "Hours": hours, "Contributing rows": count,
                     "Status": status, "Details": details})

    add("Summary type", "Source validation snapshot. Regenerate after changing detail data; "
        "values do not recalculate in Excel. No destination comparison is performed.")
    add("Profile", profile["id"])
    add("Source file", report.input_path)
    add("Source worksheet", report.source_sheet)
    add("Source SHA-256", diagnostics.get("source_sha256"))
    add("Prepared detail rows", None, count=report.rows_out)
    period = diagnostics.get("reconciliation_period")
    add("Requested period", f"{period['start']} through {period['end']}" if period
        else "No week requested")
    scoped = diagnostics.get("reconciliation_scoped", False)
    confirmed = diagnostics.get("reconciliation_contract_confirmed", True)
    add("Date scope", profile.get("reconciliation_date_column", "No date column configured"),
        "WEEK SCOPED" if scoped else "UNSCOPED")
    add("Filter contract", "Configured filters apply to diagnostics; detail rows are retained.",
        "CONFIRMED" if confirmed else "PROVISIONAL")
    metrics = diagnostics.get("filtered_reconciliation_metrics", {})
    for rule in profile.get("reconciliation", []):
        metric = metrics.get(rule["name"])
        filters = []
        operators = {"in": "in", "exact_in": "in", "not_in": "not in", "contains_any": "contains any",
                     "cost_center_in": "cost center in", "code_in": "numeric code in"}
        for condition in rule.get("filters", []):
            for operator, label in operators.items():
                if operator in condition:
                    values = ", ".join(str(value) for value in condition[operator])
                    filters.append(f"{condition['column']} {label} ({values})")
        details = f"Sum {rule['column']}; " + ("; ".join(filters) or "no filters configured")
        if metric is None:
            status = "UNAVAILABLE"
            if profile.get("reconciliation_date_column") and not ctx.week_ending:
                details += "; requested week required"
            else:
                details += "; see calculation warnings below"
        else:
            status = "CALCULATED" if confirmed and scoped else "PROVISIONAL"
            if metric.get("blank_rows"):
                details += f"; allowed blank rows: {metric['blank_rows']}"
        add(rule.get("label", rule["name"]), details, status,
            metric["total"] if metric is not None else None,
            metric["rows"] if metric is not None else None)
    if not profile.get("reconciliation"):
        add("Reconciliation", "No reconciliation rules configured", "UNAVAILABLE")
    for issue in report.issues:
        location = f" (row {issue.row}, column {issue.column})" if issue.row else (
            f" (column {issue.column})" if issue.column else "")
        add(issue.code, issue.message + location, issue.severity)
    return Prepared(["Check", "Hours", "Contributing rows", "Status", "Details"],
                    rows, "Validation", number_formats={"Hours": "0.00######"},
                    xlsx_layout="validation")
