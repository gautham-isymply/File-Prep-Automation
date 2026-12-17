# Process: Reno (3601) Temp Timecards (`reno`)

**[Post-prep comparison](../OPERATIONS.md#post-prep-comparisons)**
Compare the seven template dates and weekly paid and OT totals for plant 3601. Review any weekend defaults, holidays and approved hours alongside the totals.

**Manual evidence:** FactoryInsights_MANUAL_LOAD_Process.docx, pp26-28.  
**Config:** [editable YAML](../../config/profiles/reno.yaml), identical to embedded YAML.  
**Code:** [pipeline](../../src/factoryprep/pipelines/reno.py), [selected sheet](../../src/factoryprep/reno_sheet.py), [calendar tests](../../tests/test_reno_taiwan_calendar.py), and [picker tests](../../tests/test_reno_picker.py).

**Status:** implemented; actual sample validation passes. No production/destination certification or BW integration.

## Manual facts

Sum employee hours for each actual Sunday-Saturday date into seven daily template
rows. The template uses PAC/3601/Reno, NV/PDU/3600 and zero OT.

## Operator weekend rule (2026-12-17)

For each missing Sunday or Saturday date column, FactoryPrep adds a dated
template row with numeric zero in both Paid Hours and OT Hours. Each added
row prints a `MISSING_WEEK_DATES` warning and is identified in the quality
report. These warnings allow publication even in strict mode. The source
workbook stays read-only.

The bundled profile enables `timecard.missing_sunday_zero` and
`timecard.missing_saturday_zero`. Both the picker and unattended preparation
use the actual weekend hours when present. A missing weekday or invalid hours
under an existing date still block the workbook. See the
[report fields](../quality/REPORT_CONTRACT.md).

## Operator template (2026-12-16)

Output columns in order are `Segment`, `Plant`, `Plant name`, `Profitcenter`,
`Companycode`, `Date`, `Paid Hours`, and `OT Hours`. Every prepared workbook has
seven rows dated Sunday through Saturday. Use `Profitcenter` in any custom Reno
profile's `output.columns` as well.

The supplied `Invoiced 2024 Wrk Hrs (1).xlsx` workbook's `Reno 2026 wk 9!A1:H8`
matches the February 22–28 example. The default output matches its numeric Plant
and Companycode cells, date format `yyyy\-mm\-dd;@`, General-format numeric hours,
yellow header, alignments and explicit column widths. It uses the stable `Reno`
output tab name for each week. The template is read-only reference evidence.

The output gate checks the exact header order and one real date for each day
of the resolved Sunday–Saturday week, in order. It also checks the configured
identifiers and labels, numeric nonnegative finite Paid Hours, and numeric zero
OT Hours. A failed check blocks publication even when warnings are allowed.
See `RENO_OUTPUT_WEEK`, `RENO_OUTPUT_COLUMNS` and `RENO_OUTPUT_VALUE` in JSON.

## Implemented automatic contract

Temps-timecards filename plus compatible header identifies Reno. Embedded config
uses `timecard.date_input: contiguous_week`, `combine_sheets: true`,
`automation.sheet_selection: calendar_week` and period `reno_calendar`.

Each compatible sheet must have one date header in the first 15 rows. It can span
seven consecutive dates or an ordered week with only weekend dates absent.
Try DMY/MDY/YMD and accept one unique mapping only. Native date cells
never undergo day/month swapping. Noncontiguous layouts are omitted with their
names/reasons in JSON, not repaired. Multiple headers or overlapping selected
source columns fail. Source sheet patterns/explicit sheet selection constrain scope.

Prefer the latest fully sourced Sunday–Saturday week across compatible sheets.
If none exists, use the latest week with all weekdays and only permitted weekend
gaps. Use `--week-ending` to request a particular Saturday or `--sheet` to
restrict the source. Apply weekend defaults only after combining eligible
columns. Employee observations come solely from those columns. Later dates
appear in `later_unselected_dates`. Invalid selected hours block preparation.

`decimal_separator: unique` supports native numeric values and decimal dot/comma
text only when numeric interpretation is unique. For example 4.5 and 8,75 parse;
1,234 is ambiguous and mixed separators fail. `timecard.holiday_pattern` matches
the whole trimmed cell case-insensitively (`Holiday`). Each match counts as zero
hours and prints a non-blocking `RENO_HOLIDAY_HOURS` warning with the Excel cell
and date. Blank hours and other undeclared statuses still block. Negative hours
error and >24 hours warn/block by default.
Employee identities, truncated daily cells, exact header/summary labels and
ambiguous Total-column checks remain. Employee Total is compared only when its
entire source date window equals the selected days. Custom single-sheet DMY/MDY
contracts remain supported with combine_sheets disabled and compatible automation.

When an invalid hours cell contains one unambiguous 0–24 decimal-hours value
with a text note, the report gives the cell, original text and suggested value.
Unattended runs require manual correction of the source or approval in the desktop
picker before the candidate can be prepared.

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
mapping. Weekend defaults apply within the chosen tab only.
If a note has a suggested number,
the picker asks whether to use it for this preparation. For `0 walked out`,
choose Yes to use 0 hours or No to fix the source workbook manually and rerun.
Approval produces a non-blocking `RENO_HOURS_CONFIRMED` warning and the report
records the exact cell, original text and approved hours. FactoryPrep reads the
source workbook without editing it. Other warnings and errors retain their
configured gates. The selected sheet, missing dates, and per-date observations
are recorded in JSON. A weekday column without a date also disables the employee
Total comparison because its scope may include undated hours. Unattended CLI
drops use the automatic contract above.

## Actual evidence and remaining acceptance

A read-only check on a copy of `2026 wk 50` produced warnings for December 6
and 12 and saved zero hours for both dates. December 7–11 contributed 62.4,
75.75, 72, 88 and 80 paid hours, totaling **378.15**. OT totaled zero.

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
[ADR-0017](../decisions/ADR-0017-reno-missing-sunday.md),
[ADR-0018](../decisions/ADR-0018-reno-load-gate.md),
[ADR-0019](../decisions/ADR-0019-reno-weekends.md) and
[debt](../exec-plans/tech-debt-tracker.md).
