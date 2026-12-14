# EP-0017 — Ship only the executable with embedded configuration

**State:** completed  
**Updated:** 2026-12-11  
**Linked debt:** TD-027 (desktop acceptance only)  
**Owner:** unassigned

## Objective

The standard build produces one factoryprep.exe with all eleven profiles and
approved corrections embedded, without exporting a config folder. Copying the
EXE alone works; stale adjacent YAML cannot silently override its defaults.

## Baseline and scope

EP-0016 already bundles profiles/assets but scripts/build_exe.ps1 also copies
editable YAML beside the EXE, and frozen discovery prefers that folder. Preserve
explicit --config-dir/--overrides, numerical behavior, sources and quality gates.
No BW or integrations; no new source/destination certification.

## Current repository facts

factoryprep.spec bundles src/factoryprep/profiles and assets in one EXE.
profiles_directory currently discovers adjacent config/profiles automatically.
The copied-EXE smoke already proves embedded CCB corrections work without files.
dist/updated contains the prior EXE/config release and is kept as historical output.

## Unknowns and human decisions

User explicitly requests EXE-only output. Runtime evidence (Dayforce refresh,
actual FAGL month) remains source-specific input, not fabricated build data.
Use fresh dist/singlefile as the standard destination; do not delete older configs
that the operator might have edited.

## Milestones / Progress

- [x] M1 — inspect distribution, discovery, smoke and documentation.
- [x] M2 — remove export/default adjacent discovery; update meaningful regressions.
- [x] M3 — required checks, EXE-only inventory and copied-EXE smoke.

## Step-by-step design

1. Build defaults to dist/singlefile, checks profile/asset mirrors before packaging
   and exports no YAML. PyInstaller continues embedding all profiles/assets.
2. Default profiles_directory always uses embedded profiles; explicit config-dir
   and overrides remain intentional operator options. Test stale adjacent files.
3. Update current distribution docs and record ADR-0012, without editing accepted
   historical ADRs/completed plans or changing any load's numerical semantics.

## Verification and acceptance

uv run pytest -q; uv run python scripts/check_docs.py; uv run ruff check src tests;
scripts/build_exe.ps1. Fresh release directory must contain exactly factoryprep.exe.
Standalone copy outside checkout must list all eleven profiles, apply embedded
CCB correction with EOF stdin and ignore a conflicting adjacent config folder;
explicit --config-dir must still work. Source preservation/gates stay covered.

## Evidence / execution log

2026-12-11 — inspection confirms embedding already exists; export and implicit
adjacent precedence cause the unnecessary external dependency/confusion.

## Decisions

2026-12-11 — full regression PASS: 900 passed, 3 skipped in 103.21s. Fresh
dist/singlefile inventory contains only factoryprep.exe (18067131 bytes), with no
external config folder. Standalone smoke is still running; final result below.

2026-12-11 — focused automatic/executable tests: 74 passed in 9.28s; Ruff PASS;
documentation PASS (76 Markdown files / 11 profiles and two packaged assets).
Full pytest and standard singlefile build/standalone smoke are in progress.

Embedded defaults are deterministic. Updating shipped defaults requires rebuilding.
Source repo YAML remains readable and mirrored; deployment is a single artifact.

## Risks / rollback

Final evidence 2026-12-11: standard build and extended standalone smoke PASS.
Copied EXE lists all eleven profiles and applies embedded CCB corrections outside
the checkout with EOF stdin. Conflicting adjacent config is ignored; explicit
--config-dir still works. Fresh dist/singlefile contains exactly one file:
factoryprep.exe, 18067131 bytes, SHA-256
fb96618732110ad0e33d05fa3475d4f680f20d11f48eeb366c4f193ac0a1abe0.
Full pytest: 900 passed, 3 skipped in 103.21s; Ruff PASS; docs PASS (76 Markdown
files / 11 mirrored profiles and two packaged assets). No new real-source or
receiving-desktop certification; prior release folders remain untouched.

Operators who depended on implicit external overrides must now opt in explicitly.
Old release folders remain untouched. Reverting discovery and build exports would
restore prior behavior; do so only under a new explicit distribution decision.

## Next step

Engineering acceptance is complete. Distribute only dist/singlefile/factoryprep.exe;
update mirrored source settings/assets and rebuild to change embedded defaults.
