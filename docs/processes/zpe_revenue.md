# ZPE Revenue monthly CSV preparation

[ExecPlan](../exec-plans/active/EP-0031-zpe-revenue.md) · [Manual evidence](../references/ZPE_MANUAL.md) ·
[Profile](../../config/profiles/zpe_revenue.yaml) · [Processor](../../src/factoryprep/pipelines/zpe_revenue.py) ·
[Tests](../../tests/test_zpe_revenue.py)

## Manual requirements

Filter `Billing Doc Date` (`E`) to the current month, verify no NULL values in
`Profit Center` (`L`) and `Line of Business` (`AD`), validate the allowed value
tables, review/unhide hidden columns without keeping unexpected extra columns,
rewrite Deferred Revenue `Sales Document` (`C`) labels using `Billing Doc Date`
as `YYYY.MM` while leaving `Billing Document` (`A`) unchanged, populate `Segment`
(`N`) with `'ZPE'`, format `Billing Doc Date` as `YYYYMMDD`, format `Gross Revenue`
(`AH`) and `Net Revenue` (`AI`) to five decimal places (`-` for negative, no
thousands separators), and save as `.csv`. Any failed pre-load check blocks
output and requires escalating to Damien Joly before reloading.

## Run it

```powershell
$source = 'ZPE_Revenue_AI_Ready.xlsx'
uv run factoryprep validate -p zpe_revenue -i $source --month 202609 --report revenue-validation.json
uv run factoryprep prepare -p zpe_revenue -i $source --month 202609 -o 'ZPE Revenue Load.csv'
```

Validation writes JSON. Preparation publishes a separate UTF-8 CSV when checks
pass. CLI errors return 2. Automatic prepare and drop detect the exact 36-column
A–AJ XLSX/XLSM/CSV/TSV layout. When `--month` is omitted and valid dates span one
source year, the latest `Billing Doc Date` month (`YYYYMM`) is selected; multiple
years require an explicit `--month`.

## Implemented behavior

- Require a unique A–AJ 36-column header match within `header_scan_rows` on
  exactly one sheet/CSV table, ignoring summary tabs such as `TCD Revenue check`.
  Unexpected extra columns or non-blank cells beyond `AJ` and formulas/errors block.
  Hidden columns within `A–AJ` are audited as `INFO` and all 36 columns are retained.
- Filter output rows to the resolved `YYYYMM` month. Fail with `REVENUE_EMPTY_MONTH`
  when zero rows match, or `REVENUE_AMBIGUOUS_PERIOD` when multiple years appear
  without `--month`.
- Enforce non-NULL `Profit Center` and `Line of Business` (`REVENUE_NULL_REQUIRED`)
  and exact configured values for `Profit Center`, `Line of Business`,
  `Sales Order Type` and `Company` (`ERROR`); record `ZBURegion/Territory` and
  `Sales Group` differences as `INFO` review.
- Rewrite the three Deferred Revenue `Sales Document` labels (`MTD PY Regular add back USD`,
  `MTD CM back out`, `MTD PM Regular add back USD`) with `YYYY.MM` from each row's
  `Billing Doc Date`, leaving `Billing Document` intact. Unrecognized `Sales Document`
  values on Deferred Revenue rows or conflicting labels block output.
- Populate blank `Segment` cells with `'ZPE'`; unexpected non-blank values fail.
- Export `Billing Doc Date` as `YYYYMMDD`, format `Gross Revenue` and `Net Revenue`
  as exact 5-decimal strings rounded half-up without thousands separators, and
  re-verify every saved CSV cell before publication.

## Received workbook evidence

The local `ZPE_Revenue_AI_Ready.xlsx` workbook contains summary tab
`TCD Revenue check` (11 rows) and detail tab `DPC DSR Revenue YTD` (1,262 rows
spanning `2026-01` through `2026-12`, all 36 A–AJ headers on row 1, no hidden
columns, no formulas, `Segment` blank throughout, 17 integer `0` cells in
`Sales Document`, and 99 Deferred Revenue rows using the three expected labels).
Running September (`--month 202609`) produced 472 prepared CSV rows matching the
summary tab's September Net Revenue totals by Line of Business and grand total
(`8856603.88751356589960` Decimal vs `8856603.887513563` Excel pivot float).
Receiving PBI CSV schema signoff remains open under [TD-036](../exec-plans/tech-debt-tracker.md).
