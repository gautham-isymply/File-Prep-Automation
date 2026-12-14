"""Read-only unattended-readiness audit; JSON reports only, no candidates."""
from __future__ import annotations

import argparse
import json
from collections import Counter
from pathlib import Path

from factoryprep.automatic import resolve_automatic
from factoryprep.config import load_profile, profiles_directory
from factoryprep.engine import run
from factoryprep.fagl_drop import fagl_group, resolve_fagl_period
from factoryprep.safety import file_hash


def audit(folder: Path, destination: Path) -> dict:
    sources = sorted(p for p in folder.rglob("*") if p.is_file()
                     and p.suffix.lower() in {".xls", ".xlsx", ".xlsm", ".csv", ".tsv"}
                     and not any(part.startswith("factoryprep-") for part in p.parts))
    hashes = {source: file_hash(source) for source in sources}
    destination.mkdir(parents=True, exist_ok=True)
    results = []
    for index, source in enumerate(sources):
        entry = {"source": str(source), "source_sha256": hashes[source], "jobs": []}
        try:
            if fagl_group(source, "auto", None):
                auto = load_profile("fagl")["automation"]
                month, origin, _ = resolve_fagl_period(source, profiles_directory() / "fagl.yaml", auto)
                entry["status"] = "PERIOD_CONFIGURED_NOT_PREPARED"
                entry["year_month"] = month
                entry["period_origin"] = origin
            else:
                requests = resolve_automatic(source)
                for request in requests:
                    fmt = request.spec.get("output", {}).get("format", "xlsx")
                    target = destination / f"{index}_{request.profile}.{fmt}"
                    report_path = destination / f"{index}_{request.profile}_quality.json"
                    result = run(request.profile, source, target, sheet=request.sheet,
                                 week_ending=request.week_ending, overrides=request.overrides,
                                 validate_only=True, report_path=report_path,
                                 input_resolution=request.provenance)
                    entry["jobs"].append({"profile": request.profile, "sheet": request.sheet,
                                          "week_ending": str(request.week_ending), "status": result.status,
                                          "rows_in": result.rows_in, "rows_out": result.rows_out,
                                          "issues": dict(Counter(i.code for i in result.issues)),
                                          "origins": request.provenance["origins"]})
                entry["status"] = "VALIDATED" if all(j["status"] == "VALIDATED" for j in entry["jobs"]) else "FAILED_QUALITY"
        except (ValueError, OSError) as exc:
            entry.update({"status": "FAILED_RESOLUTION", "cause": str(exc)})
        results.append(entry)
    unchanged = all(file_hash(source) == digest for source, digest in hashes.items())
    if not unchanged:
        raise ValueError("Input changed during audit; evidence is not stable")
    evidence = {"read_only": True, "source_hashes_unchanged": unchanged, "files": results}
    (destination / "readiness.json").write_text(json.dumps(evidence, indent=2), encoding="utf-8")
    return evidence


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("folder", type=Path)
    parser.add_argument("destination", type=Path)
    args = parser.parse_args()
    for item in audit(args.folder.resolve(), args.destination.resolve())["files"]:
        print(json.dumps(item))
