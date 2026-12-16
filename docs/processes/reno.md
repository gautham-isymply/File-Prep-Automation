# Process: Reno (3601) Temp Timecards (`reno`)

**Manual evidence:** FactoryInsights_MANUAL_LOAD_Process.docx, pp26-28.  
**Config:** [editable YAML](../../config/profiles/reno.yaml), identical to embedded YAML.  
**Code:** [pipeline](../../src/factoryprep/pipelines/reno.py), [selected sheet](../../src/factoryprep/reno_sheet.py), [calendar tests](../../tests/test_reno_taiwan_calendar.py), and [picker tests](../../tests/test_reno_picker.py).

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

## Operator-selected desktop contract (2026-12-14)

An Explorer drop of a configured Reno XLSX/XLSM opens a picker. Tab names in
`YYYY wk NN` form rank by their labeled year and week. The three newest options
show each actual date and any missing date in the labeled Sunday–Saturday week.
The user chooses one exact tab. A tab with an ambiguous native or text date,
weekday label, or week mapping is unavailable. Cancel closes the picker without
preparing the workbook.

The selected route reads explicit cells and preserves worksheet coordinates.
Daily values come from the chosen sheet's named employee rows and mapped date
columns. A blank-name `Total` footer with no other dated value is audited. Distant
auxiliary cells at the sheet limits are recorded when they are outside the timecard
mapping. Only source dates produce output rows. `MISSING_WEEK_DATES` is a visible,
non-blocking quality warning on this route. Other warnings and errors retain their
configured gates. The selected sheet, missing dates, and per-date observations
are recorded in JSON. A weekday column without a date also disables the employee
Total comparison because its scope may include undated hours. Unattended CLI
drops use the complete-calendar contract above.

## Actual evidence and remaining acceptance

The collected workbook has actual Aug15-21 dates on `2026  wk34` and Aug22-28 on
`2026  wk35`. Latest complete week is **2026-08-16 through 2026-08-22**. Paid daily
sums: **0,27,37.5,36,36,24,18**, total **178.5**, OT0. Aug18 row5/column5 is text
4.5, not an unknown status. Decimal-comma-only config caused the earlier failure.
Older malformed native headers remain unchanged. No filename year/date is asserted.
See [readiness](../quality/DROP_READINESS.md) for final EXE evidence.

Reports record source SHA-256, selected source sheets, dates, columns, header rows,
observation counts and row audit. Both routes output real Excel dates on `Reno`.

Destination type/order approval, sanitized fixtures and wider real-layout/status
acceptance remain TD-001/018. Do not generalize one sample into certification.

## Running

Drag the workbook onto the EXE and choose a sheet, or open the same picker with
`uv run factoryprep drop SOURCE.xlsx --reno-picker` on the desktop.

```powershell
uv run factoryprep drop SOURCE.xlsx
```

Prepared output and JSON appear in `factoryprep\reno` beside the source, under
a fresh folder labeled with the run date and selected week ending.
See [quality gates](../design-docs/QUALITY_GATES.md),
[ADR-0014](../decisions/ADR-0014-reno-and-taiwan-calendars.md),
[ADR-0015](../decisions/ADR-0015-reno-picked-sheet.md) and
[debt](../exec-plans/tech-debt-tracker.md).
