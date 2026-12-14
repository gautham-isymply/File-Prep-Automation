# Process: Reno (3601) Temp Timecards (`reno`)

**Manual evidence:** FactoryInsights_MANUAL_LOAD_Process.docx, pp26-28.  
**Config:** [editable YAML](../../config/profiles/reno.yaml), identical to embedded YAML.  
**Code:** [pipeline](../../src/factoryprep/pipelines/reno.py); [calendar tests](../../tests/test_reno_taiwan_calendar.py).  
**Status:** implemented; actual sample validation passes. No production/destination certification or BW integration.

## Manual facts

Sum employee hours for each actual Sunday-Saturday date into seven daily template
rows. Template uses PAC/3601/Reno, NV/PDU/3600 and zero OT. Never shift source dates
or fabricate missing Saturday hours. Source workbook is read-only.

## Implemented automatic contract (2026-12-11)

Temps-timecards filename plus compatible header identifies Reno. Embedded config
uses `timecard.date_input: contiguous_week`, `combine_sheets: true`,
`automation.sheet_selection: calendar_week` and period `reno_calendar`.

Each compatible sheet must have one seven-day contiguous date header in the first
15 rows. Try DMY/MDY/YMD and accept one unique mapping only. Native date cells
never undergo day/month swapping. Noncontiguous layouts are omitted with their
names/reasons in JSON, not repaired. Multiple headers or overlapping selected
source columns fail. Source sheet patterns/explicit sheet selection constrain scope.

Choose the latest complete Sunday-Saturday date coverage across compatible
sheets. Each selected day must have a unique actual source column. Employee
observations come only from that column; no synthetic zeros or blank virtual rows.
Later incomplete dates are recorded in `later_unselected_dates`. Invalid selected
hours fail rather than choosing an older week. Explicit --week-ending requests a
particular complete calendar; --sheet cannot borrow hours from other sheets.

`decimal_separator: unique` supports native numeric values and decimal dot/comma
text only when numeric interpretation is unique. For example 4.5 and 8,75 parse;
1,234 is ambiguous and mixed separators fail. Blank hours and undeclared status
cells still block. Negative hours error and >24 hours warn/block by default.
Employee identities, truncated daily cells, exact header/summary labels and
ambiguous Total-column checks remain. Employee Total is compared only when its
entire source date window equals the selected days. Custom single-sheet DMY/MDY
contracts remain supported with combine_sheets disabled and compatible automation.

## Actual evidence and remaining acceptance

The collected workbook has actual Aug15-21 dates on `2026  wk34` and Aug22-28 on
`2026  wk35`. Latest complete week is **2026-08-16 through 2026-08-22**. Paid daily
sums: **0,27,37.5,36,36,24,18**, total **178.5**, OT0. Aug18 row5/column5 is text
4.5, not an unknown status. Decimal-comma-only config caused the earlier failure.
Older malformed native headers remain unchanged. No filename year/date is asserted.
See [readiness](../quality/DROP_READINESS.md) for final EXE evidence.

Reports record source SHA-256, selected source sheets, dates, columns, header rows,
observation counts, row audit and omitted layouts. Output is seven rows on Reno,
with real Excel dates. Important resolution/result/failure logs remain clean.

Destination type/order approval, sanitized fixtures and wider real-layout/status
acceptance remain TD-001/018. Do not generalize one sample into certification.

## Running

Drag the workbook onto the EXE; no source-sheet/week/correction questions.

```powershell
uv run factoryprep drop SOURCE.xlsx
```

Prepared output and JSON appear in a fresh source-adjacent factoryprep folder.
Errors/warnings block publication by default. See [quality gates](../design-docs/QUALITY_GATES.md),
[ADR-0014](../decisions/ADR-0014-reno-and-taiwan-calendars.md) and
[debt](../exec-plans/tech-debt-tracker.md).
