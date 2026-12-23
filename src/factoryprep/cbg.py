"""Publish the two detail sheets of one resolved CBG invoice together."""
from __future__ import annotations

from pathlib import Path

from .config import profiles_directory
from .engine import run
from .interactive import ResolvedInput
from .io import write_prepared
from .models import Prepared, RunReport
from .reconcile import combine_components
from .safety import file_hash, publish, temporary_path, write_json


def prepare_invoice(source: Path, jobs: list[ResolvedInput], folder: Path,
                    config_dir: Path | None, strict: bool) -> dict[Path, RunReport]:
    """Stage both components under the normal gates. Only publish in a fresh drop folder."""
    if [job.profile for job in jobs] != ["cbg_core", "cbg_starline"]:
        raise ValueError("Expected Core and Starline SSI in that order")
    if not jobs[0].week_ending or jobs[0].week_ending != jobs[1].week_ending:
        raise ValueError("Core and Starline SSI must have the same week ending")
    target = folder / f"{source.stem}_cbg_prepared.xlsx"
    reports: dict[Path, RunReport] = {}
    sheets: list[Prepared] = []
    hashes = {source: jobs[0].provenance["source_sha256"]}
    tmp = None
    try:
        for job in jobs:
            path = folder / f"{source.stem}_{job.profile}_prepared_quality.json"
            hashes[(config_dir or profiles_directory()) / f"{job.profile}.yaml"] = job.provenance["profile_sha256"]
            if job.overrides:
                hashes[job.overrides] = job.provenance["overrides_sha256"]
            report = run(job.profile, source, target, config_dir, job.sheet, job.week_ending,
                         overrides=job.overrides, strict=strict, validate_only=True,
                         report_path=path, input_resolution=job.provenance, staged_sheets=sheets)
            reports[path] = report
            if report.status == "FAILED":
                raise ValueError(f"{job.profile} failed its quality gate")
            if report.diagnostics["source_sha256"] != hashes[source]:
                raise ValueError("Core and SSI source hashes differ")
            if report.diagnostics.get("reconciliation_period_rows") == 0:
                raise ValueError(f"{job.sheet} has no detail for the week ending {job.week_ending}")
            sheets[-1].xlsx_layout = "invoice_detail"
            report.diagnostics["output_sheet"] = sheets[-1].sheet_name

        if not any(r.warnings for r in reports.values()):
            combined = combine_components("cbg", [(str(p), r.as_dict()) for p, r in reports.items()])
            for report in reports.values():
                report.diagnostics["combined_cbg"] = combined
        tmp = temporary_path(target)
        write_prepared(sheets[0], tmp, "xlsx", additional_sheets=sheets[1:])
        for path, digest in hashes.items():
            if file_hash(path) != digest:
                raise ValueError(f"Input changed during invoice preparation: {path}")
        publish(tmp, target)
        for report in reports.values():
            report.status = "PREPARED"
            report.output_path = str(target)
    except (ValueError, OSError, KeyError, TypeError) as exc:
        if not reports:
            raise
        for report in reports.values():
            report.status = "FAILED"
            report.diagnostics.pop("combined_cbg", None)
            report.add("ERROR", "CBG_INVOICE_FAILED", f"No invoice published. {exc}")
    finally:
        if tmp:
            tmp.unlink(missing_ok=True)
        for path, report in reports.items():
            write_json(path, report.as_dict())
            report.report_path = path
    return reports
