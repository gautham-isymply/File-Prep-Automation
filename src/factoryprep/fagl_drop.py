"""Unattended FAGL adapter with explicit company filenames and source-bound month."""
from datetime import date
from pathlib import Path

import yaml

from .config import load_profile, load_reporting_period, profiles_directory
from .drop_paths import create_drop_folder
from .fagl import run_fagl
from .safety import file_hash, same_path
from .terminal import message, preparing


def fagl_group(source: Path, profile: str, config_dir: Path | None) -> bool:
    if profile not in ("auto", "fagl"):
        return False
    try:
        spec = load_profile("fagl", config_dir)
    except ValueError:
        # A custom directory may intentionally define hours workflows only.
        if profile == "fagl":
            raise
        return False
    names = spec.get("automation", {}).get("source_files", {})
    return profile == "fagl" or source.name.casefold() in {n.casefold() for n in names.values()}


def prepare_fagl_drop(source: Path, config_dir: Path | None, strict: bool, run_date: date):
    profile_path = (config_dir or profiles_directory()) / "fagl.yaml"
    profile_hash = file_hash(profile_path)
    spec = load_profile("fagl", config_dir)
    auto = spec.get("automation", {})
    if not auto:
        raise ValueError("FAGL: configure automation.source_files, source_sheet and period_file")
    expected = {profile_path: profile_hash}
    month, origin, period_hashes = resolve_fagl_period(source, profile_path, auto)
    expected.update(period_hashes)
    entries = []
    for company, name in auto["source_files"].items():
        path = source.parent / name
        if not path.is_file():
            raise ValueError(f"FAGL missing company {company} source: {path}; all three exports are required")
        if any(same_path(path, existing) for existing in expected if existing != path):
            raise ValueError("FAGL company sources must be distinct and cannot alias configuration/evidence")
        digest = file_hash(path)
        if path in expected and expected[path] != digest:
            raise ValueError(f"FAGL source changed during period resolution: {path}")
        expected[path] = digest
        entries.append({"company": company, "input": str(path), "sheet": auto["source_sheet"]})
    if not any(same_path(source, Path(entry["input"])) for entry in entries):
        raise ValueError("Dropped FAGL file is not one of the configured company exports")
    folder = create_drop_folder(source, "fagl", run_date, f"Month-{month[:4]}-{month[4:]}")
    manifest = folder / "resolved-fagl-run.yaml"
    manifest.write_text(yaml.safe_dump({"sources": entries}, sort_keys=False), encoding="utf-8")
    target = folder / "FAGL_MM_RECON.xlsx"
    report = target.with_name(target.stem + "_quality.json")
    message(f"Resolved: FAGL | companies: 3600/5600/7600 | month: {month} ({origin})")
    message(f"Results folder: {folder}")
    with preparing(True):
        result = run_fagl(manifest, month, target, report, strict=strict,
                          config_dir=config_dir, expected_hashes=expected, period_source=origin)
    return result, report


def resolve_fagl_period(source: Path, profile_path: Path, auto: dict):
    period_path = source.parent / auto["period_file"]
    expected = {}
    configured_month = str(auto["year_month"]) if auto.get("year_month") is not None else None
    bound_month = None
    bindings = auto.get("source_periods", [])
    if bindings:
        paths = {code: source.parent / name for code, name in auto["source_files"].items()}
        if all(path.is_file() for path in paths.values()):
            hashes = {code: file_hash(path) for code, path in paths.items()}
            for binding in bindings:
                if all(hashes[code] == binding["source_sha256"][code].lower() for code in paths):
                    bound_month = str(binding["year_month"])
                    expected.update({path: hashes[code] for code, path in paths.items()})
    if period_path.is_file():
        period_hash = file_hash(period_path)
        month = load_reporting_period(period_path)
        expected[period_path] = period_hash
        origin = "source_sidecar_config"
        if configured_month and configured_month != month:
            raise ValueError(f"FAGL month conflicts between {profile_path} and {period_path}")
    elif configured_month:
        month, origin = configured_month, "profile_config"
    elif bound_month:
        month, origin = bound_month, "config_source_fingerprints"
    else:
        raise ValueError(f"FAGL reporting month is not in the raw exports. Set automation.year_month "
                         f"in {profile_path}, or create {period_path} with year_month: 'YYYYMM'; "
                         "no month was guessed.")
    if bound_month and month != bound_month:
        raise ValueError("FAGL configured month conflicts with the evidenced source-set period")
    return month, origin, expected
