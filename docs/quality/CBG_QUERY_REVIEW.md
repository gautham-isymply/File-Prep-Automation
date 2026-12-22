# CBG hours and duplicate checks

## What the manual asks

The CBG section of `FactoryInsights_MANUAL_LOAD_Process.docx`, pages 12–19,
contains two different checks.

1. **Hours**. Compare the sums of `ZPAIDHRS` and `ZOTHRS` for plant `CBG`
   and segment types `Temp Paid Hours` and `Temp OT Hours`. Set both inclusive
   `ZWPDHRSDT` bounds to the invoice week. The example uses February 22–28,
   2026. Use the dates printed under **Combined CBG** for other weeks.
2. **Duplicates**. The query headed **Post Load Data Validation** groups by
   date, segment, plant, profit center and segment type. It returns groups
   with more than one row. It has no plant or date restriction. An empty
   result is expected. Its counts cannot be compared to hours.

For the manual Core pivot, select Busway Fittings, Busway Straights, BWP,
Powder Coating, Small Parts Assembly, Pre-Wire and Busway Plugs. Sum
`Hours/Units` separately for REG and OT. For SSI select only charge codes
1000, 1025, 1050, 1075, 1300 and 1330. Add Straight Hrs to REG and Overtime Hrs
to OT. Do not add OT again to Paid or use Total Hrs.

## Independent local checks on 2026-12-17

Hours below come from raw detail, with a Sunday through Saturday date check.
The November 7 workbook's saved pivot and combined cells also agree.

| Week in 2026 | Core REG | Core OT | SSI straight | SSI OT | Paid | OT |
|---|---:|---:|---:|---:|---:|---:|
| Nov 1–7 | 1,466.10 | 27.92 | 62.65 | 0.00 | 1,528.75 | 27.92 |
| Nov 15–21 | 2,617.47 | 67.15 | 112.82 | 0.31 | 2,730.29 | 67.46 |
| Nov 22–28 | 1,870.92 | 42.36 | 78.36 | 0.00 | 1,949.28 | 42.36 |
| Nov 29–Dec 5 | 2,467.74 | 125.70 | 92.03 | 0.00 | 2,559.77 | 125.70 |

## Differences and remaining evidence

- The approved Core scope omits Powder Coating, Pre-Wire and Busway Plugs.
  None occurs in these four invoices. Both selections agree on every week.
  Separate component totals previously displayed query measure names.
  Only the combined result should be compared to the hours query.
- Weekly comparisons use Core Pay Period End Date and SSI W/E Date. The
  November 7 pivot has all dates selected. The November 21 and December 5
  files include 9 and 30.75 earlier Warehouse REG hours respectively.
  These rows stay in the workbook and fall outside both selections.
  The December 5 Core Pay Date for current rows is December 11. The date
  mapped into the destination needs external verification.
- The SSI wizard says YMD but its preview shows 03/14/2026. The supported
  US input uses MDY and saves Excel dates displayed as `m/d/yyyy`. The
  number formats for Core Pay Rate and SSI BRD are `0.00`. Shift, preambles,
  totals and supplementary billing rows are absent from detail.
- The old filter stripped punctuation from codes and labels. Whole-value
  comparisons prevent false matches such as `10-00` for `1000`. No such
  discrepancy was found on these invoices. Ordinary filters retain detail.
- This check has no destination data. To isolate the reported discrepancy
  record the actual date bounds, both sums, whether both tabs were loaded
  once, and any CBG duplicate groups for that period. See
  [TD-033](../exec-plans/tech-debt-tracker.md).
