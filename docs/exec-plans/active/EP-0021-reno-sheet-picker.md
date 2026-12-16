# EP-0021 — Reno sheet picker and partial weeks

## Objective

An Explorer drop of the Reno workbook opens a three-sheet picker. The selected
tab produces one row per actual date, with missing dates shown and reported.

## Baseline and scope

The shared reader expands Excel's declared rectangle. The local Reno workbook
has formulas at the worksheet limits, and the drop stalls before detection.
TD-031 records the reproduction. The workbook is read-only throughout.

## Current repository facts

[Reno's process contract](../../processes/reno.md) and existing unattended
calendar route require seven actual dates. The selected-sheet route is an
explicit exception for the operator's chosen tab.

## Unknowns and human decisions

On 2026-12-14 the operator approved a picker for the newest three tabs and an
output limited to the dates in the chosen tab, with warnings for missing dates.
The receiving schema and interpretation of status text remain unconfirmed.

## Milestones / Progress

- [x] Diagnose the real Explorer drop and confirm the requested behavior.
- [x] Implement sparse sheet reading, selection, and the missing-date warning.
- [x] Build and publish the single-file executable in `dist/singlefile`.
- [ ] Verify the rebuilt EXE with the same workbook in Explorer.

## Step-by-step design

Use the Reno worksheet names to sort the top three weeks and independently
validate their actual date and named weekday columns. Read explicit XLSX rows
without filling the enclosing rectangle. Process the chosen sheet through the
existing Reno hours validation and output writer. Make only the picked period's
missing-date warning non-blocking and retain the selected sheet and dates in JSON.

## Verification and acceptance

Exercise a synthetic workbook with edge cells, sorting, absent dates, cancellation
and strict hours validation. Rebuild and drop the named workbook onto the EXE,
select week 50, and independently compare the result with the source columns
and the source hash. Run pytest, docs, Ruff and copied-EXE smoke.

## Evidence / execution log

2026-12-14 diagnosis: week 50 has dates December 7–11 and formulas at XFD5:XFD13
and G1048576. The previous baseline checks passed with 962 pytest passes.

2026-12-14 source-level validation of `dist/singlefile/Temps-timecards-241122.xlsx`
found weeks 50, 49 and 48. Week 50 validated five days with 378.15 paid hours and
one missing-date warning for December 6 and 12. Week 49 validated five days with
336.75 paid hours and one missing-date warning. Week 48 still has unapproved hours
text and fails the existing gate. The source hash stayed unchanged. The rebuilt
single-file EXE was placed in `dist/singlefile` for the operator's desktop test.
Pytest reported 968 passes and 14 skips. Ruff, docs and copied-EXE smoke passed.

## Decisions

An explicit picker selection identifies one exact source sheet. Missing calendar
dates create a quality warning and no output row.

## Risks / rollback

Check ambiguity before selecting date columns. If the new route needs rollback,
restore the previous EXE and source changes while preserving existing results.

## Next step

The operator will test the Explorer drop and report the result. Verify the saved
dates, amounts, and quality warning for the selected tab before closing this plan.
