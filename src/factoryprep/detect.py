"""Filename hints checked against supported source layouts; ambiguity stays explicit."""
from __future__ import annotations

import re
from dataclasses import dataclass, field
from datetime import date, timedelta
from pathlib import Path

from .config import available_profiles, load_profile, profiles_directory
from .io import read_book
from .models import RawSheet
from .pipelines.zpe_orders import matches_orders
from .pipelines.zpe_revenue import matches_revenue
from .safety import file_hash
from .transform import norm


class DetectionError(ValueError):
    pass


@dataclass
class Candidate:
    profile: str
    sheet: str
    score: int
    spec: dict = field(repr=False)
    profile_sha256: str = ""
    derived_week: date | None = None


@dataclass
class Detection:
    candidates: list[Candidate]
    filename_rules: dict[str, str]
    source_sha256: str

    def preferred(self) -> tuple[list[Candidate], str | None, str]:
        """Return candidates, a conflict requiring human choice, and provenance."""
        if not self.candidates:
            raise DetectionError(
                "No source profile matched the supported layout. Check the file or use a reviewed "
                "--config-dir. FAGL requires prepare-fagl with a three-company manifest."
            )
        if self.filename_rules:
            named = [c for c in self.candidates if c.profile in self.filename_rules]
            if len(self.filename_rules) == 1 and named:
                return named, None, "filename_and_layout"
            return self.candidates, (
                f"Filename matches {', '.join(self.filename_rules)}, but "
                "the filename and available workflows do not identify one compatible config."
            ), "operator"
        # Required-column counts do not establish business precedence between workflows.
        return self.candidates, None, "layout"


def filename_rule(path: Path, spec: dict) -> str | None:
    """Full-match regex against normalized basename stem, never the parent folder."""
    stem = re.sub(r"[^a-z0-9]+", " ", path.stem.casefold()).strip()
    rules = spec.get("detection", {})
    if any(re.fullmatch(p, stem, re.IGNORECASE)
           for p in rules.get("exclude_filename_patterns", [])):
        return None
    return next((p for p in rules.get("filename_patterns", [])
                 if re.fullmatch(p, stem, re.IGNORECASE)), None)


def inspect_source(path: Path, config_dir: Path | None = None,
                   sheet: str | None = None, profile: str = "auto") -> Detection:
    digest = file_hash(path)
    book = read_book(path)
    sheets = [s for s in book.sheets if sheet is None or s.name == sheet]
    if not sheets:
        raise DetectionError(f"Sheet {sheet!r} not present in workbook")
    candidates = []
    rules = {}
    root = config_dir or profiles_directory()
    for name in available_profiles(config_dir) if profile == "auto" else [profile]:
        # load_profile validates names before a profile path is used for hashing.
        spec = load_profile(name, config_dir)
        profile_path = root / f"{name}.yaml"
        profile_digest = file_hash(profile_path)
        if load_profile(name, config_dir) != spec:
            raise DetectionError("Profile changed during detection; retry with stable configuration")
        if spec.get("processor") == "fagl":
            if profile != "auto":
                raise DetectionError("FAGL requires prepare-fagl with a three-company manifest")
            continue
        if (profile != "auto" and sheet is None and spec.get("source_sheet")
                and not any(sh.name == spec["source_sheet"] for sh in sheets)):
            raise DetectionError(f"Configured source_sheet {spec['source_sheet']!r} not present; "
                                 f"available: {[sh.name for sh in sheets]}. "
                                 "Review the config or supply --sheet explicitly.")
        if rule := filename_rule(path, spec):
            rules[name] = rule
        for sh in sheets:
            if sheet is None and spec.get("source_sheet") and sh.name != spec["source_sheet"]:
                continue
            match = _match_sheet(sh, spec)
            if match is not None:
                score, week = match
                candidates.append(Candidate(name, sh.name, score, spec, profile_digest, week))
    if file_hash(path) != digest:
        raise DetectionError("Source changed during detection; retry with a stable export")
    return Detection(candidates, rules, digest)


def detect_profile(path: Path, config_dir: Path | None = None,
                   sheet: str | None = None) -> str:
    choices, conflict, _ = inspect_source(path, config_dir, sheet).preferred()
    profiles = sorted({c.profile for c in choices})
    if conflict:
        raise DetectionError(conflict + " Use --profile and --sheet explicitly.")
    if len(profiles) == 1:
        return profiles[0]
    raise DetectionError(f"Ambiguous matching workflows {profiles}; use --profile explicitly")


def _match_sheet(sheet: RawSheet, spec: dict) -> tuple[int, date | None] | None:
    if spec.get("processor") == "zpe_orders":
        return (len(spec["source_headers"]), None) if matches_orders(sheet, spec) else None
    if spec.get("processor") == "zpe_revenue":
        return (len(spec["source_headers"]), None) if matches_revenue(sheet, spec) else None
    if spec.get("processor") == "reno":
        from .pipelines.reno import reno_header_dates

        for row in sheet.rows[:15]:
            dates = set(reno_header_dates(row, spec).values())
            if dates:
                end = max(dates)
                if len(dates) < 7:
                    return len(dates), end + timedelta(days=(5 - end.weekday()) % 7)
                single_week = dates == {end - timedelta(days=n) for n in range(7)}
                return 7, end if single_week and end.weekday() == 5 else None
        return None
    if spec.get("processor") == "jz":
        if spec.get("source_mode") == "raw_cells":
            from openpyxl.utils.cell import coordinate_to_tuple

            raw = spec["raw_source"]
            if sheet.name != raw["sheet"]:
                return None
            try:
                for category, cells in raw["categories"].items():
                    row, col = coordinate_to_tuple(cells["label_cell"])
                    if norm(sheet.rows[row - 1][col - 1].value) != norm(category):
                        return None
            except IndexError:
                return None
            return len(raw["categories"]), None
        weekly = spec.get("weekly_source")
        if weekly and sheet.name == weekly["sheet"]:
            def first(row):
                return sheet.rows[row - 1][0].value

            try:
                if (first(weekly["year_row"]) == f"Invoiced {weekly['year']}"
                        and norm(first(weekly["week_row"])) == norm("week hrs")
                        and all(norm(first(row)) == norm(category) and norm(first(row + 1)) == "ot"
                                for category, row in weekly["category_rows"].items())):
                    return len(weekly["category_rows"]), None
            except IndexError:
                pass
            return None
    columns = spec.get("columns", {})
    required = columns.get("required", [])
    accepted = [{norm(key), *(norm(a) for a in columns.get("aliases", {}).get(key, []))}
                for key in required]
    for row in sheet.rows[:spec.get("header_scan_rows", 40)]:
        names = {norm(c.value) for c in row if c.value is not None}
        if required and all(names & aliases for aliases in accepted):
            return len(required), None
    return None
