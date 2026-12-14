"""Combine successful, scoped source audits without loading any destination."""
from __future__ import annotations

import json
import math
import re
from datetime import date, timedelta
from pathlib import Path

from .config import validate_source_evidence
from .safety import file_hash, same_path, write_json

GROUPS = {
    "us": {
        "dayforce_ccb": ("us_ccb_reg_hours", "us_ccb_ot_hours"),
        "dayforce_non_ccb": ("us_non_ccb_reg_hours", "us_non_ccb_ot_hours"),
    },
    "cbg": {
        "cbg_core": ("core_reg_hours", "core_ot_hours"),
        "cbg_starline": ("starline_straight_hours_filtered", "starline_overtime_hours_filtered"),
    },
}


def _unique_object(pairs):
    result = {}
    for key, value in pairs:
        if key in result:
            raise ValueError(f"Duplicate JSON key {key}")
        result[key] = value
    return result


def _read_component(path: Path) -> dict:
    report = json.loads(path.read_text(encoding="utf-8"), object_pairs_hook=_unique_object)
    if not isinstance(report, dict):
        raise TypeError("Component report must be a JSON object")
    issues, summary = report.get("issues"), report.get("summary")
    if not isinstance(issues, list) or not isinstance(summary, dict):
        raise TypeError("Component needs explicit issues and summary evidence")
    counts = {"ERROR": 0, "WARNING": 0, "INFO": 0}
    for issue in issues:
        if not isinstance(issue, dict) or issue.get("severity") not in counts:
            raise ValueError("Component issue severity must be ERROR, WARNING or INFO")
        counts[issue["severity"]] += 1
    if any(type(summary.get(key)) is not int or summary[key] != counts[severity]
           for key, severity in (("errors", "ERROR"), ("warnings", "WARNING"), ("info", "INFO"))):
        raise ValueError("Component summary must agree with its issue list")
    if counts["ERROR"] or counts["WARNING"] or report.get("status") not in {"PREPARED", "VALIDATED"}:
        raise ValueError("Failed component or warning-bearing component cannot be reconciled")
    if not isinstance(report.get("profile"), str) or not isinstance(report.get("diagnostics"), dict):
        raise TypeError("Component needs profile and diagnostics")
    if not isinstance(report.get("input_path"), str) or not report["input_path"].strip():
        raise ValueError("Component needs an input path")
    return report


def combine_reports(group: str, reports: list[Path], output: Path) -> dict:
    if group not in GROUPS:
        raise ValueError("Reconciliation group must be us or cbg")
    expected = GROUPS[group]
    if len(reports) != len(expected):
        raise ValueError("Exactly two component reports are required")
    components = {}
    period = None
    protected = list(reports)
    report_hashes = {p: file_hash(p) for p in reports}
    for path in reports:
        report = _read_component(path)
        profile = report["profile"]
        if profile not in expected or profile in components:
            raise ValueError("Expected exactly one report per component profile")
        diagnostics = report["diagnostics"]
        source_hash = diagnostics.get("source_sha256", "")
        if not isinstance(source_hash, str) or not re.fullmatch(r"[a-fA-F0-9]{64}", source_hash):
            raise ValueError("Component needs a valid source SHA-256")
        if diagnostics.get("reconciliation_contract_confirmed") is not True or diagnostics.get("reconciliation_scoped") is not True:
            raise ValueError("Component needs confirmed filters and a scoped date column")
        window = diagnostics["reconciliation_period"]
        if not isinstance(window, dict) or set(window) != {"start", "end"} or any(
            not isinstance(v, str) or not re.fullmatch(r"\d{4}-\d{2}-\d{2}", v)
            for v in window.values()
        ):
            raise ValueError("Component period needs exact start/end ISO dates")
        start, end = date.fromisoformat(window["start"]), date.fromisoformat(window["end"])
        if end.weekday() != 5 or end - start != timedelta(days=6):
            raise ValueError("Component period must be Sunday through Saturday")
        if period is not None and window != period:
            raise ValueError("Component periods differ")
        period = window
        if group == "us":
            refresh = diagnostics.get("refresh_evidence")
            if (not isinstance(refresh, dict) or not isinstance(refresh.get("sha256"), str)
                    or refresh["sha256"].lower() != source_hash.lower()):
                raise ValueError("Both US exports require source-bound refresh evidence")
            # Reuse the attestation schema without trusting a matching hash alone.
            validate_source_evidence(refresh)
        metrics = diagnostics["filtered_reconciliation_metrics"]
        totals = [metrics[name]["total"] for name in expected[profile]]
        if any(type(t) not in (int, float) or not math.isfinite(t) or t < 0 for t in totals):
            raise ValueError("Component totals must be finite nonnegative numbers")
        for name in expected[profile]:
            if type(metrics[name].get("rows")) is not int or metrics[name]["rows"] < 0:
                raise ValueError("Component metric needs a nonnegative row count")
        components[profile] = {"paid_hours": totals[0], "ot_hours": totals[1],
                               "source_sha256": diagnostics["source_sha256"],
                               "report": str(path)}
        for key in ("input_path", "output_path"):
            if report.get(key):
                protected.append(Path(report[key]))
    if any(same_path(output, p) for p in protected):
        raise ValueError("Combined report must not overwrite inputs, outputs or component reports")
    result = {"group": group, "status": "RECONCILED", "period": period,
              "components": components,
              "paid_hours": round(sum(c["paid_hours"] for c in components.values()), 6),
              "ot_hours": round(sum(c["ot_hours"] for c in components.values()), 6)}
    if any(not math.isfinite(result[key]) for key in ("paid_hours", "ot_hours")):
        raise ValueError("Combined totals must be finite")
    for path, digest in report_hashes.items():
        if file_hash(path) != digest:
            raise ValueError("Component report changed during reconciliation")
    write_json(output, result)
    return result
