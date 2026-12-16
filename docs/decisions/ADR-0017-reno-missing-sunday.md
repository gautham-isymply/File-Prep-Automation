# ADR-0017 — Default Reno Paid Hours for a missing Sunday

**Status** Accepted 2026-12-16. Updates the Sunday treatment in
[ADR-0016](ADR-0016-reno-week-template.md).

The operator confirmed that when the selected Reno timecard has no Sunday date
column, the Sunday template row should contain numeric zero in Paid Hours.
The embedded Reno profile enables this rule for the desktop picker. An actual
Sunday column is validated and summed like any other date. Other missing dates
have blank Paid Hours. The unattended route still requires seven dated columns.

`missing_week_dates` and `MISSING_WEEK_DATES` still identify the missing Sunday.
The quality report records the default separately from source observations.
