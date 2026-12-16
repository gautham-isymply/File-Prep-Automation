# ADR-0016 — Reno Sunday–Saturday output template

**Status** Accepted 2026-12-16. Supersedes the partial output shape in
[ADR-0015](ADR-0015-reno-picked-sheet.md).

## Context

The operator supplied a Reno template with eight columns, including
`Profitcenter`, and one row for each date from Sunday through Saturday. The
desktop picker previously omitted rows for absent source date columns.

## Decision

All Reno outputs use the exact supplied column names. For the desktop route,
spread the actual daily totals across the seven calendar dates of the selected
week. Where the tab has no date column, include the date with blank Paid Hours
and keep `MISSING_WEEK_DATES` visible. OT Hours uses the template's fixed zero.
The [unattended calendar](ADR-0014-reno-and-taiwan-calendars.md) still requires an
actual source column for every date before preparation can publish.

## Consequences and evidence

A true zero from the timecard can be distinguished from a blank calendar row.
Missing dates add no paid hours, source observations or worksheet coordinates.
See [EP-0021](../exec-plans/active/EP-0021-reno-sheet-picker.md) for verification.
