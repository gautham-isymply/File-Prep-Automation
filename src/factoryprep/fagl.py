"""Three-source FAGL orchestration; one gated workbook, additive source diagnostics."""
from __future__ import annotations

import hashlib
import os
import re
from pathlib import Path
from tempfile import NamedTemporaryFile

from .config import load_fagl_manifest, load_profile, profiles_directory
from .io import read_book, write_prepared_sheets
from .models import Prepared, RunReport
from .pipelines.fagl import prepare_fagl
from .safety import write_json


def _hash(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def _same(a: Path, b: Path) -> bool:
    return (str(a.resolve()).casefold() == str(b.resolve()).casefold()
            or (a.exists() and b.exists() and a.samefile(b)))


def _compare_reference(sheets: list[Prepared], reference: Path) -> dict:
    book = read_book(reference, data_only=False)
    if [s.name for s in book.sheets] != [s.sheet_name for s in sheets]:
        raise ValueError("Reference must have exactly ordered tabs 3600, 5600, 7600")
    compared = 0
    formats_different = 0
    for prepared, sheet in zip(sheets, book.sheets):
        if not sheet.rows or [c.value for c in sheet.rows[0]] != prepared.columns:
            raise ValueError(f"Reference {sheet.name}: column names/order mismatch")
        if len(sheet.rows) != len(prepared.rows) + 1:
            raise ValueError(f"Reference {sheet.name}: row count mismatch")
        for row_number, (record, cells) in enumerate(zip(prepared.rows, sheet.rows[1:]), 2):
            if len(cells) != len(prepared.columns):
                raise ValueError(f"Reference {sheet.name}: column count mismatch")
            for name, cell in zip(prepared.columns, cells):
                value = record[name]
                kind = "s" if isinstance(value, str) else "n"
                if cell.value != value or cell.excel_type != kind:
                    raise ValueError(f"Reference {sheet.name} row {row_number}: {name} value/type mismatch")
                compared += 1
                if name == "Material Stock" and cell.excel_format != "0.00":
                    formats_different += 1
    return {"values_and_types_match": True, "cells_compared": compared,
            "stock_format_differences": formats_different,
            "output_stock_format": "0.00"}


def run_fagl(manifest: Path, year_month: str, output: Path,
             report_path: Path | None = None, reference: Path | None = None,
             overwrite: bool = False, strict: bool = True,
             validate_only: bool = False, config_dir: Path | None = None,
             expected_hashes: dict[Path, str] | None = None,
             period_source: str = "operator_assertion") -> RunReport:
    """Validate every company before publishing; unsafe report paths fail before writes."""
    if any(type(flag) is not bool for flag in (strict, validate_only, overwrite)):
        raise ValueError("strict, validate_only and overwrite must be booleans")
    manifest, output = Path(manifest).resolve(), Path(output).resolve()
    reference = Path(reference).resolve() if reference else None
    report_path = (Path(report_path).resolve() if report_path else
                   output.with_name(output.stem + "_quality.json"))
    # Parse mappings before creating any files: a malformed manifest cannot be trusted
    # to enumerate protected sources. Startup failures are surfaced by the CLI.
    manifest_hash = _hash(manifest)
    sources = load_fagl_manifest(manifest)
    profile_path = (config_dir or profiles_directory()) / "fagl.yaml"
    protected = [manifest, profile_path, *(p for p, _ in sources.values())]
    protected.extend((expected_hashes or {}).keys())
    if reference:
        protected.append(reference)
    if any(_same(report_path, p) for p in [*protected, output]):
        raise ValueError("Report path must differ from manifest, inputs, reference and output")
    if any(_same(output, p) for p in protected):
        raise ValueError("Output must differ from manifest, inputs and reference")
    if output.suffix.lower() != ".xlsx":
        raise ValueError("FAGL output must end in .xlsx")
    result = RunReport("fagl", str(manifest))
    if period_source not in {"operator_assertion", "source_sidecar_config", "profile_config", "config_source_fingerprints"}:
        raise ValueError("Unsupported FAGL period provenance")
    result.diagnostics = {"year_month": year_month, "period_source": period_source,
                          "manifest_sha256": manifest_hash, "companies": {},
                          "quality_policy": {"warnings_block": strict}}
    if not strict:
        result.add("INFO", "WARNINGS_ALLOWED", "Operator explicitly allowed warnings for this candidate")
    if expected_hashes:
        result.diagnostics["automation_inputs"] = {str(p): digest for p, digest in expected_hashes.items()}
    temporary = None
    hashes = dict(expected_hashes or {})
    try:
        for path, digest in hashes.items():
            if _hash(path) != digest:
                raise ValueError(f"Configuration/source changed after drop resolution: {path}")
        if not re.fullmatch(r"[0-9]{6}", year_month) or not (
            1 <= int(year_month[:4]) <= 9999 and 1 <= int(year_month[4:]) <= 12
        ):
            raise ValueError("Reporting month must be YYYYMM with a valid year/month")
        if output.exists() and not overwrite and not validate_only:
            raise ValueError("Output already exists; choose a fresh path or use --overwrite")
        hashes[profile_path] = _hash(profile_path)
        spec = load_profile("fagl", config_dir)
        sheets = []
        for code in spec["companies"]:
            source, sheet_name = sources[code]
            component = RunReport("fagl", str(source))
            info = {"input_path": str(source), "source_sheet": sheet_name}
            result.diagnostics["companies"][code] = info
            try:
                digest = _hash(source)
                if source in hashes and hashes[source] != digest:
                    raise ValueError(f"Source changed after drop resolution: {source}")
                hashes[source] = digest
                info["source_sha256"] = hashes[source]
                book = read_book(source, data_only=False, sheet=sheet_name)
                if len(book.sheets) != 1:
                    raise ValueError(f"Declared source sheet {sheet_name!r} not found")
                prepared = prepare_fagl(book.sheets[0], spec, code, int(year_month))
                sheets.append(prepared)
                info.update(prepared.diagnostics)
                result.rows_in += prepared.diagnostics["rows_in"]
                result.rows_out += len(prepared.rows)
            except (OSError, ValueError, KeyError, TypeError) as exc:
                component.add("ERROR", "FAGL_SOURCE_INVALID", str(exc))
            result.issues.extend(component.issues)
        result.columns_out = spec["output"]["columns"]
        if reference and not result.errors:
            hashes[reference] = _hash(reference)
            comparison = _compare_reference(sheets, reference)
            comparison.update({"path": str(reference), "sha256": hashes[reference]})
            result.diagnostics["reference_comparison"] = comparison
            if comparison["stock_format_differences"]:
                result.add("INFO", "FAGL_REFERENCE_FORMAT_DIFFERENCE",
                           "Reference stock formats differ; output uses manual-required 0.00")
        if not result.errors and not (strict and result.warnings) and not validate_only:
            output.parent.mkdir(parents=True, exist_ok=True)
            with NamedTemporaryFile(prefix=".fagl-", suffix=".xlsx", dir=output.parent,
                                    delete=False) as handle:
                temporary = Path(handle.name)
            if any(_same(temporary, p) for p in [*protected, report_path, output]):
                raise ValueError("Temporary file aliases a protected path")
            write_prepared_sheets(sheets, temporary)
        # Recheck all known source bytes immediately before publication/validation success.
        hashes[manifest] = manifest_hash
        for path, digest in hashes.items():
            if _hash(path) != digest:
                raise ValueError(f"Source changed during preparation: {path}")
        if not result.errors and not (strict and result.warnings):
            if not validate_only:
                if overwrite:
                    temporary.replace(output)
                elif os.name == "nt":
                    # Windows rename refuses an existing target, unlike POSIX rename.
                    temporary.rename(output)
                else:
                    # Hard-link publication is atomic and fails if another run created
                    # the target since our initial check. Temp is on the same volume.
                    os.link(temporary, output)
                result.output_path = str(output)
            result.status = "VALIDATED" if validate_only else "PREPARED"
    except (OSError, ValueError, KeyError, TypeError) as exc:
        result.add("ERROR", "FAGL_PREPARATION_FAILURE", str(exc))
    finally:
        if temporary and temporary.exists():
            temporary.unlink()
        if result.status == "FAILED" and output.exists():
            result.add("WARNING", "PREVIOUS_OUTPUT_REMAINS",
                       "Existing output was not replaced; do not treat it as this run's result")
        write_json(report_path, result.as_dict())
        result.report_path = report_path
    return result
