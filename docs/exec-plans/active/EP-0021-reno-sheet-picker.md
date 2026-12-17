# EP-0021 — Reno sheet picker and partial weeks

## Objective

An Explorer drop of the Reno workbook opens a three-sheet picker. The selected
tab produces the eight-column Reno template for its full Sunday–Saturday week.
The report identifies dates without source columns.

## Baseline and scope

The shared reader expands Excel's declared rectangle. The local Reno workbook
has formulas at the worksheet limits, and the drop stalls before detection.
TD-031 records the reproduction. The workbook is read-only throughout.

## Current repository facts

[Reno's process contract](../../processes/reno.md) requires seven dated
output rows. The picker uses only its selected sheet. Unattended preparation
can combine dated columns from adjacent sheets.

## Unknowns and human decisions

On 2026-12-14 the operator approved a picker for the newest three tabs and an
output limited to the dates in the chosen tab, with warnings for missing dates.
The receiving schema and status labels beyond the rule below remain unconfirmed.
On 2026-12-16 the operator approved zero hours for holiday matches and requested
a choice between the suggested number and a manual source correction for other
text that contains hours.
Later on 2026-12-16 the operator supplied the eight-column template with
`Profitcenter` and requested seven Sunday–Saturday rows. Use a blank Paid Hours
cell for a date absent from the selected tab because the example's weekend zeros
do not establish hours for missing source dates.
The operator then explicitly approved zero Paid Hours for a Sunday absent from
the selected tab. Other missing dates retain blank Paid Hours.
The operator subsequently supplied the load workbook and asked for a gate on
all seven dates and values. Missing hours outside the approved Sunday default
must block output. The exact February example appears on `Reno 2026 wk 9`.

On 2026-12-17 the operator approved warnings and numeric zero hours for a
missing Sunday or Saturday. This supersedes the Sunday-only rule. Existing
dated cells and weekday gaps retain their validation requirements.

## Milestones / Progress

- [x] Diagnose the real Explorer drop and confirm the requested behavior.
- [x] Implement sparse sheet reading, selection, and the missing-date warning.
- [x] Build and publish the single-file executable in `dist/singlefile`.
- [x] Verify the rebuilt EXE with the same workbook in Explorer for week 50.
- [x] Add and verify holiday warnings and per-cell review of numeric notes in
  automated drops, then publish the rebuilt EXE.
- [x] Match the supplied header and seven-day template, verify blanks and actual
  zero hours independently, and rebuild the operator EXE.
- [x] Verify and publish the zero Paid Hours default for a missing Sunday.
- [x] Gate the load data and compare the saved Reno formatting with the supplied
  workbook before rebuilding the operator EXE.
- [x] Verify missing weekend dates on picked and unattended runs, including
  both ends missing, actual weekend hours, weekday failures and strict mode.
- [ ] Verify that week 48 waits for a separate explicit hours decision in
  Explorer and that declining or closing the review blocks publication (TD-032).

## Step-by-step design

Use the Reno worksheet names to sort the top three weeks and independently
validate their actual date and named weekday columns. Read explicit XLSX rows
without filling the enclosing rectangle. Process the chosen sheet through the
existing Reno hours validation and output writer. Keep the picked period's
missing-date warning non-blocking and retain the selected sheet and dates in JSON.
Render all seven dates from the selected week's calendar. Only mapped dates
contribute actual paid hours to output and weekly totals. Apply the configured
weekend defaults after resolving source columns. Warn and audit each defaulted
date. Keep the latest fully sourced week preference and support Monday–Friday
headers for explicit weeks and when no full week exists. OT stays zero.
Run the load gate on the assembled week before publication. Validate the codes,
dates and numeric hours, and use the supplied tab's formatting for the default
Reno XLSX. Record source problems in JSON even when publication fails.
Match the trimmed holiday label case-insensitively and warn for each zero counted.
When an invalid daily cell contains exactly one plausible numeric hours value,
offer it in the desktop picker with the exact Excel cell and original text. Use
it only for that preparation after confirmation. In unattended runs and on
declines, the cell stays invalid and the report points to the manual fix.

## Verification and acceptance

Exercise a synthetic workbook with edge cells, sorting, absent dates, cancellation
and strict hours validation. Rebuild and drop the named workbook onto the EXE,
select week 50, and independently compare the result with the source columns
and the source hash. Run pytest, docs, Ruff and copied-EXE smoke.
For week 48, independently compare the seven dates, the zero Paid Hours on
November 22, and the six sourced amounts after confirming `C4` as zero in a test
run. Verify every holiday warning, refusal behavior, and unchanged source bytes.
Verify that unrelated warnings still block.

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

2026-12-16 week 48 verification used an isolated copy of the same workbook and
simulated both dialog answers in the drop command. Declining the zero at `C4`
blocked publication with one error and 23 warnings. Approving produced six
calendar rows for November 23–28 with 72, 64, 52, 0, 0 and 0 paid hours. The
report had zero errors and 24 warnings, including all 22 holiday matches. The
original and staged workbook hashes matched the previous failed run.
The rebuilt operator EXE passed standalone smoke across all 12 profiles. A
targeted copied-EXE check verified holiday zeros and rejection of unapproved
numbers from notes under closed stdin. The graphical confirmation is pending
the operator's Explorer check.

2026-12-16 template follow-up: week 48 saved seven dates from November 22–28 and
188 paid hours. November 22 had blank Paid Hours and November 28 retained its
source zero. Week 50 saved seven dates and 378.15 paid hours, with blank Paid
Hours on December 6 and 12. A copied build reproduced the supplied February
22–28 template, including numeric zero on both source-dated weekend rows.
Installed the verified EXE and checked all 14 neighboring file hashes.

2026-12-16 Sunday-default follow-up: copies of weeks 48 and 50 saved numeric zero
on November 22 and December 6. The warnings identified the defaulted dates and
weekly totals stayed at 188 and 378.15. A picked-sheet test preserved actual
Sunday hours. The copied EXE contained the verified logic and default profile,
and the rebuilt operator EXE was installed.

2026-12-16 load gate follow-up: the generated seven-row workbook matched all 64
cells in the supplied `Reno 2026 wk 9!A1:H8` for values, data types and formats.
The comparison also checked font name, size and weight, solid fills, alignment,
column widths, row height, freeze panes and filtering. A copied week 48 passed
with the approved Sunday zero and simulated approval of `C4`, totaling 188 paid
hours. Week 50 blocked even with warnings allowed because December 12 had no
source hours. Both source books retained their hashes.
The copied EXE also reproduced the reference cells and rejected a missing
Saturday. The full suite passed with 1026 tests and 15 skips. The rebuilt
operator EXE was installed with all 16 neighboring hashes preserved.

On 2026-12-17 the picked route prepared a Week 50 copy with warnings and
numeric zero Paid and OT Hours for December 6 and 12. All five weekday
amounts matched independent sums and the weekly total was 378.15. The
original and copied file hashes stayed unchanged. The unattended sample
still used both source sheets for August 16–22 and totaled 178.5 hours.
Automated tests verify strict publication, source-dated weekends, blocking
weekday gaps and a blank Saturday cell.

2026-12-17 computer-use validation dropped a hash-verified copy of the named
workbook onto the installed build's exact EXE copy in Explorer. The picker showed
weeks 50, 49 and 48 with their missing dates. Week 50 saved exactly December
6–12, with numeric zero Paid and OT Hours at both weekends and five weekday
totals matching independent source sums. Paid Hours totaled 378.15. Cancel
closed the picker without creating a result folder. Both source hashes matched.

Two week 48 runs published after the Prepare action, once via a click and once
via Enter. In both runs the quality report recorded `RENO_HOURS_CONFIRMED`
for `C4` without a separate confirmation action in computer use. The review
dialog was not observed. The saved 188-hour outputs are diagnostic evidence
only. The embedded review code uses a Yes/No dialog defaulting to No, so the
cause of the observed behavior is unresolved (TD-032). Local evidence is in
`data/reports/desktop-20261217-144521/verification.json`.

## Decisions

An explicit picker selection identifies one exact source sheet. Missing calendar
dates are shown in the report. Missing weekend dates get zero Paid Hours.
Unresolved weekdays block the output workbook. See
[ADR-0019](../../decisions/ADR-0019-reno-weekends.md).
The default Reno holiday pattern matches only `Holiday` after trimming and
ignoring case. An approved numeric note is local to the current run and the
quality report records the operator's decision.

## Risks / rollback

Check ambiguity before selecting date columns. If the new route needs rollback,
restore the previous EXE and source changes while preserving existing results.

## Next step

Reproduce the week 48 review on the receiving desktop and verify that Yes
publishes with a recorded decision, while No and dismissal block publication.
