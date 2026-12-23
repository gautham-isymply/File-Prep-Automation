# EP-0024 — Finalize the SGP desktop drop

- **State:** completed (local engineering and desktop verification)
- **Updated:** 2026-12-16
- **Linked debt:** TD-001, TD-015, TD-027, TD-029
- **Owner:** unassigned

## Objective

Drop the SGP attendance workbook on the EXE and get the weekly XLSX and quality
report in a fresh results folder, with source values and all attendance rows preserved.

## Baseline and scope

Use the existing SGP attendance route, approved active-hours weekly inference,
and diagnostic Dayforce code filter. Verify the standalone build and Explorer
gesture on local copies of the original XLS export.

## Current repository facts

`Attendance 23 - 29 Nov 2026.xls` has 348 rows. The active reporting week ends
November 28, 2026. Earlier comparison found 209 selected rows with 1,272 paid
and 355 overtime hours. The numeric parser currently accepts dash placeholders as
zero. Scheduled-time drops match canonical column names; a title-case header
currently passes through when it has no configured alias.

## Unknowns and human decisions

The receiving schema, approved sanitized fixtures and receiving-desktop signoff
remain open. Continue using the manual-derived Excel date display and the
documented diagnostic filter.

## Milestones / Progress

- [x] Inspect the current implementation, manual-derived rules and local sample evidence.
- [x] Reject placeholder hours and apply scheduled-time column rules to header variants.
- [x] Run repository checks, verify the rebuilt EXE and compare the saved XLSX independently.
- [x] Verify the Explorer gesture and publish the tested EXE.

## Step-by-step design

Configure the SGP profile to reject dash placeholders in numeric hours. Apply the
same rule during active-hours period inference and row validation, including
reviewed corrections. Map the two optional scheduled-time labels to their
canonical drop names. Keep real blanks and numeric zero distinct.

## Verification and acceptance

Run pytest, the local SGP sample comparison, docs, Ruff and the standalone EXE
smoke. Verify saved rows and dates, hour types and values, weekly diagnostics,
and matching source hashes for the standalone and Explorer drop. Test malformed
hours and optional scheduled columns with synthetic examples.

## Evidence / execution log

2026-12-16. Pytest returned 1,036 passed and 15 skipped. Both opt-in SGP sample
tests, the docs and Ruff checks, the PyInstaller build, and the standalone smoke
passed. The scenarios with nonnumeric OT, default period inference and an
explicit week all stopped before workbook publication.

The closed-stdin and Explorer drops of the local XLS selected the week ending
November 28. Both wrote 348 rows with zero errors or warnings. The Explorer
console showed the two result paths and the Enter-to-close prompt. All 6,631
saved cell values, types and formats agreed between the two XLSX files.
Independent comparison with the XLS checked every cell and all 348 DATE formats.
The single binary serialization difference was in `LATE` (less than 6e-17),
which matched the prior prepared workbook. NORM and OT values and all 49 retained
Sunday rows matched the source. The 209 selected rows reconciled to 1,272 paid
and 355 OT hours. The source hashes matched. The tested EXE was installed in
`dist/singlefile`. Evidence is in `data/reports/sgp-final/`.

## Decisions

2026-12-16. A dash placeholder blocks SGP preparation. An empty hour cell is
still handled under the existing approved blank-cell policy.

## Risks / rollback

Drops write new folders and read sources without altering them. Keep the previous
EXE until the new executable and local sample pass.

## Next step

Use the rebuilt executable for local preparation. Receiving schema, approved
fixtures and receiving-desktop acceptance stay open under TD-001/015/027.
