# EP-0010 — prepare JZ against the supplied template

**State:** completed (local implementation and template comparison; operational certification remains EP-0001)
**Updated:** 2026-12-01

**Linked debt:** TD-001, TD-003, TD-010

**Owner:** unassigned

## Objective

Prepare the received 2026 weekly JZ matrix as five rows using the user-designated
`Invoiced 2024 Wrk Hrs.xlsx` template, without changing either source workbook.

## Baseline and scope

Bundled JZ accepts staging; custom approved raw cells are also supported.
The received matrix fails header selection. Only JZ prep is in scope; no BW actions.

## Current repository facts

Template tab `2026 WE(02-28)-2026 wk8` contains five rows dated 2026-02-22.
All ten Paid/OT values exactly equal week 8 direct/OT cells of the received matrix.
Paid is direct alone, not direct plus OT. Header is `Profitcenter`; plant names
include `, NM (BUS)` or `, NM (DAT)`. Plant and company codes are numeric.
The manual explicitly names this tab, changing week number, and Sunday dates.

## Unknowns and human decisions

User designated this workbook as the template. The observed 2026 anchor establishes
the weekly sequence only for this source year. Do not extrapolate to other years.
This is local source/template comparison, not downstream type certification.

## Milestones / Progress

- [x] M1 — inspect template and manual, match all ten week 8 source values.
- [x] M2 — weekly extraction guards, mirrored profiles, template output and 21 synthetic cases.
- [x] M3 — reproduce template values/types and data formats; prepare week 46; required checks pass.

## Step-by-step design

Add optional validated `weekly_source` to JZ profile while retaining staging and
custom raw-cell modes. Dispatch exact configured matrix sheet only; require explicit
Saturday, fixed source year, year label, row labels and unique weekly header.
Extract direct/OT separately using configured category rows; reuse numeric guards.
Match template identifiers, numeric codes, headers and date format in JZ output.
Record selected cells, anchor and source hash. Keep auto detection conservative;
operators use `--profile jz`. No new spreadsheet authoring beyond existing prep.

## Verification and acceptance

Synthetic tests cover valid selection, errors, duplicates, wrong labels/year/week,
blank/negative values, source preservation and destination cells/types.
Compare generated week 8 cells A1:H6 to the actual user-designated template,
then prepare week 46 and independently check five rows and totals.
Run `uv run pytest -q`, `uv run python scripts/check_docs.py`,
`uv run ruff check src tests` and `git diff --check`.

## Evidence / execution log

2026-12-01: template SHA-256
`13a2c1833523e87ec3e7348a7789e3b3fbd4fca10941c6d9d577914aafef2894`.
Template has no formulas. All ten week 8 direct/OT values match independently.

Generated week 8 A1:H6: 48/48 values/types and 40/40 data-cell formats match.
The Date text header uses General instead of a date display format; no effect
on header value or data dates. Sheet name/styles are not cloned. Week 46:
five rows, Paid 18717.99 / OT 69.00, date 2026-11-15; independent exact-row
comparison passed. Raw source and template hashes unchanged. Local comparison
JSON and candidates are under ignored `data/jz-review/`.

First run failed due to header normalization comparison; corrected the constant
to use the same normalizer. Focused tests: 20 new guards passed; two old tests
expected previous text codes/short names, updated to the supplied template contract.
Fixed two test lint findings. Final `uv run pytest -q`: 570 passed, 2 skipped
in 17.30s; `uv run ruff check src tests`: PASS. Docs/diff check recorded in log.
Final mixed-sheet regression verifies explicit staging selection takes precedence:
571 passed, 2 skipped in 18.31s; Ruff PASS; docs PASS (60 files / 10 profiles).

## Decisions

2026-12-01: use the explicit week 8 anchor from the manual and supplied template,
rather than ISO week numbering. Week 46 is 2026-11-15 through 2026-11-21.
Keep 2026-only mapping and explicit `--week-ending`; never infer latest week.

## Risks / rollback

Later source revisions must fail label/calendar guards. Revert JZ code/config/tests
to restore previous staged behavior; no original source is overwritten.

## Next step

Obtain sanitized fixture and operational acceptance under EP-0001 / TD-003.
