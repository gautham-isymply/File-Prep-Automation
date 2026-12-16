"""Exercise actual source drops with a standalone copied EXE and closed stdin."""
from __future__ import annotations

import argparse
import hashlib
import json
import os
import shutil
import subprocess
import tempfile
import time
from pathlib import Path


def digest(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def reports_beside(members: list[Path]) -> set[Path]:
    return {report for parent in {member.parent for member in members}
            for pattern in ("factoryprep/*/*/*_quality.json", "factoryprep-*/*_quality.json")
            for report in parent.glob(pattern)}


def check(executable: Path, sources: Path, evidence: Path, include_ccb: bool = False) -> dict:
    files = sorted(path for path in sources.rglob("*") if path.is_file()
                   and path.suffix.lower() in {".xls", ".xlsx", ".xlsm", ".csv", ".tsv"}
                   and not any(part.casefold() == "factoryprep" or part.casefold().startswith("factoryprep-")
                               for part in path.relative_to(sources).parts[:-1])
                   and (include_ccb or path.parent.name.casefold() != "ccb"))
    before = {path: digest(path) for path in files}
    monthly = [path for path in files if path.parent.name.casefold() == "fagl"]
    cases = [(path.parent.name, [path]) for path in files if path not in monthly]
    if monthly:
        cases.append(("fagl", monthly))
    evidence.mkdir(parents=True, exist_ok=True)
    results = []
    with tempfile.TemporaryDirectory(prefix="factoryprep-actual-files-") as temporary:
        folder = Path(temporary)
        binary = folder / "factoryprep.exe"
        shutil.copy2(executable, binary)
        assert digest(binary) == digest(executable)
        environment = {key: value for key, value in os.environ.items()
                       if key not in {"PYTHONPATH", "PYTHONHOME"}}
        for name, members in cases:
            prior = reports_beside(members)
            started = time.monotonic()
            result = subprocess.run([str(binary), *map(str, members)], cwd=folder,
                                    env=environment, stdin=subprocess.DEVNULL,
                                    capture_output=True,
                                    text=True, encoding="utf-8", errors="replace",
                                    timeout=180, check=False)
            elapsed = time.monotonic() - started
            current = reports_beside(members)
            reports = []
            for path in sorted(current - prior):
                report = json.loads(path.read_text(encoding="utf-8"))
                reports.append({"path": str(path), "profile": report["profile"],
                                "status": report["status"], "sheet": report.get("source_sheet"),
                                "rows_in": report["rows_in"], "rows_out": report["rows_out"],
                                "summary": report["summary"],
                                "resolution": report.get("diagnostics", {}).get("input_resolution"),
                                "issues": [issue for issue in report["issues"]
                                           if issue["severity"] in ("ERROR", "WARNING")],
                                "output": report.get("output_path")})
            combined = result.stdout + result.stderr
            prompts = [token for token in ("Choose worksheet", "Choose workflow", "skip = skip this file",
                                           "Week-ending date is needed", "Path to approved corrections",
                                           "Path to refresh-evidence", "Please try again", "Press Enter to close")
                       if token in combined]
            (evidence / f"{name}.stdout.txt").write_text(result.stdout, encoding="utf-8")
            (evidence / f"{name}.stderr.txt").write_text(result.stderr, encoding="utf-8")
            item = {"case": name, "sources": list(map(str, members)), "exit_code": result.returncode,
                    "elapsed_seconds": round(elapsed, 3), "prompts": prompts,
                    "reports": reports, "console_log": str(evidence / f"{name}.stdout.txt"),
                    "stderr_log": str(evidence / f"{name}.stderr.txt")}
            results.append(item)
            print(json.dumps(item), flush=True)
        assert sorted(path.name for path in folder.iterdir()) == ["factoryprep.exe"]
    unchanged = all(digest(path) == value for path, value in before.items())
    assert unchanged
    assert not any(case["prompts"] for case in results)
    summary = {"exe": str(executable), "exe_sha256": digest(executable),
               "isolated_files": ["factoryprep.exe"], "stdin": "DEVNULL",
               "sources_unchanged": unchanged, "source_hashes": {str(p): v for p, v in before.items()},
               "cases": results}
    (evidence / "verification.json").write_text(json.dumps(summary, indent=2), encoding="utf-8")
    return summary


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("executable", type=Path)
    parser.add_argument("sources", type=Path)
    parser.add_argument("evidence", type=Path)
    parser.add_argument("--include-ccb", action="store_true")
    args = parser.parse_args()
    check(args.executable.resolve(), args.sources.resolve(), args.evidence.resolve(), args.include_ccb)
