# EP-0020 — Find drop results by profile and reporting period

**State:** completed\
**Updated:** 2026-12-14\
**Related debt:** TD-012, TD-027\
**Owner:** unassigned

## Objective

After dropping a file onto the EXE, find its candidate and quality report under
the source directory's `factoryprep` folder by profile, local run date and period.

## Baseline and scope

Automatic, guided and monthly drops allocate random source-adjacent directories.
Change the destination chosen by the drop adapters. Command-driven `prepare`,
`validate`, `batch`, `prepare-fagl` and reconciliation paths retain their contracts.
File contents, workbook preparation rules and source protection stay in the engine.

## Current repository facts

`drop.py` resolves every CBG companion before creating results. Each job has
a profile and optional Saturday. `fagl_drop.py` resolves explicit YYYYMM before
processing its one company group. Rolling Taiwan validation uses the source span.

## Unknowns and human decisions

Use the workstation's local date for the run and the resolver's Saturday for a
weekly job. A monthly job shows its resolved month. A rolling job shows readable
source endpoints when available. A job with no usable period displays `Unscoped`.

## Milestones / Progress

- [x] Locate automatic, guided, monthly and verification consumers of the old paths.
- [x] Implement the shared path allocation and test exact layout and repeat runs.
- [x] Run local tests, rebuild the standalone EXE and verify actual drop paths.

## Step-by-step design

Allocate a fresh leaf under `factoryprep/<profile>` with an ISO run date, period
label and unique suffix. Print the final path for each job. For a rolling report,
reuse the resolver's already-read source dates for naming when they can be read.
Preserve the engine's normal validation and report path on invalid rolling input.
Update the scripts and tests that look for generated files. The actual-file
harness can read the historical layout when running an earlier EXE.

## Verification and acceptance

Test weekly, two-profile CBG, rolling, monthly, repeat and strict failures. Check
that output paths in JSON resolve to their own folders, sources remain unchanged,
and validation failures produce reports without workbooks. Run pytest, Ruff, docs
checks and the standalone smoke suite. Validate the paths with the actual samples.

## Evidence / execution log

The previous layout was verified in the 2026-12-14 weekly audit. The new folder
depth exposed a Windows rename failure on two Dayforce tests. A direct probe
confirmed that the extended path form fixes the rename. A full-suite run also
exposed an intermittent sharing violation. Long Windows publication now uses
the extended form with a bounded retry for sharing violations. Reports retain
regular filenames.

The real-sample suite and other pytest checks passed with 973 passed and 3
skipped. Documentation, profile mirror checks, Ruff, and the rebuilt standalone
smoke suite passed. The actual rerun produced eight files and a CCB failure
report in the nine expected profile and period folders. The independent check
matched 253,027 saved cells, all ten original source hashes and 18 files from the
first run. Evidence is in `data/reports/drop_layout_20261214/final/`.

## Decisions

2026-12-14 — Use one reusable profile directory per input directory so existing
access boundaries and per-source ownership do not change. A unique leaf preserves
earlier attempts, including same-day reruns. Month and span labels do not invent
a week ending.

## Risks / rollback

Long source names and paths can interact with Windows path limits. Keep the root
short and verify the longest collected names. Existing random result directories
are historical. If needed, use explicit `prepare` output paths while reverting
the drop adapter change.

## Next step

The verified EXE is available at `dist/singlefile/factoryprep.exe`.
