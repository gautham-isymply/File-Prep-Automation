# Process: Taiwan production-hours CSV (`taiwan`)

**[Post-prep comparison](../OPERATIONS.md#post-prep-comparisons)**
Compare earned, paid and overtime totals across the whole file. An explicit week adds separate weekly sums. Observed Sundays contribute, and absent Sundays add no rows.

**Manual evidence:** FactoryInsights_MANUAL_LOAD_Process.docx, pp36-39.  
**Config:** [editable YAML](../../config/profiles/taiwan.yaml), identical to embedded YAML.  
**Code:** [tabular pipeline](../../src/factoryprep/pipelines/tabular.py); [calendar tests](../../tests/test_reno_taiwan_calendar.py).  
**Status:** implemented; actual sample validation passes. No production/destination certification or BW integration.

## Manual facts and explicit approval

Check dates, nulls, negative values and missing dates; retain earned, paid and
OT measures. SAP/BW/PBI actions are outside scope. The user confirmed on2026-12-11:
**Rolling export; Sundays excluded.** This is an approved business rule, not a
calendar inferred from a missing row.

## Implemented automatic contract

Production Hours filename plus required Date/Earn_Hours/Paid_Hours/Overtime_Hours
headers identifies the flow. Source dates are authoritative; no filename, current
week or guessed reporting Saturday is used. Embedded automation period is none.
`date_continuity: {scope: source_span, excluded_weekdays: [6]}` validates every
required date between actual minimum and maximum; Monday=0, Sunday=6. An explicit
CLI --week-ending requests that entire week instead; the same Sunday exclusion
applies. The default drop needs no period input.

Only absent Sundays are exempt from continuity. Observed Sunday rows remain
retained and undergo all date/numeric checks. Missing working dates and repeated
dates still warn/block by default. No row is synthesized, deduplicated or removed.
All three hour measures require explicit decimals with a dot as the decimal
separator. The CSV retains the precision supplied in the source. Blank fields,
negative values, nonfinite values, dash placeholders and clock text block the
run. Date accepts native/ISO values and the configured MDY text convention.
The CSV uses a UTF-8 BOM and `MM/DD/YYYY` dates. Source files stay read-only.

## Actual evidence and remaining acceptance

The collected CSV contains seven descending-date rows: December8,7,5,4,3,2,1,
2026. December6 is Sunday. Under the confirmed rolling calendar every required
working day is present. All seven rows are retained with unchanged numeric
measures; no Sunday zero row is added. The November filename is stale and supplies
no reporting date. See [readiness](../quality/DROP_READINESS.md) for final EXE evidence.

`diagnostics.date_continuity` records scope, start/end, excluded weekdays,
observed excluded dates and missing required dates. Source hash/date range and
normal quality gates remain. Destination schema/CSV precision acceptance and
sanitized fixtures stay open under TD-008/001; no production certification.

## Running

Drag the CSV onto `factoryprep.exe` in Explorer. The console shows the resolved
source date span, then the output and quality report paths. It waits for Enter
after the run so the result stays visible. Taiwan preparation has no prompts.

```powershell
uv run factoryprep drop SOURCE.csv
```

Prepared CSV and JSON appear in `factoryprep\taiwan` beside the source. The
run folder shows the local run date and the source date span, or the explicitly
requested week ending.
A quality-gate failure saves the JSON with `FAILED` status. Errors and warnings
block CSV publication by default. See [quality gates](../design-docs/QUALITY_GATES.md),
[ADR-0014](../decisions/ADR-0014-reno-and-taiwan-calendars.md) and
[debt](../exec-plans/tech-debt-tracker.md).
