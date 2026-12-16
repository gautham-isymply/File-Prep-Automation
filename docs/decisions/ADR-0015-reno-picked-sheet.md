# ADR-0015 — Operator-selected Reno timecard sheet

**Status** Accepted 2026-12-14 for the Reno desktop drop.

The source may contain multiple weekly tabs and genuine formulas at Excel's
worksheet limits. The operator needs to pick the week, including a sheet with
fewer than seven dated columns. The XLSX reader should not materialize the empty
grid surrounding those cells.

The Explorer launcher enables a desktop picker for recognized Reno XLSX/XLSM
workbooks. The picker ranks named weeks and shows the actual dates for the latest
three tabs. Preparation projects the selected sheet's validated columns directly
from explicit XLSX rows. Reports retain original worksheet coordinates and the
selected date coverage. Missing date columns on this route are a non-blocking
quality warning. The established unattended complete-week contract in
[ADR-0014](ADR-0014-reno-and-taiwan-calendars.md) still applies to scripted drops.

The warning exception applies to calendar coverage only. No dates or employee
hours are created for missing cells. Unknown hours status text remains subject to
the existing quality gates. See the [Reno runbook](../processes/reno.md).
