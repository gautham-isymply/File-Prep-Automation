# ZPE Revenue monthly CSV

[ExecPlan](../exec-plans/active/EP-0027-zpe-revenue.md) ·
[Manual evidence](../references/ZPE_MANUAL.md#revenue-result-screenshot) ·
[Profile](../../config/profiles/zpe_revenue.yaml) ·
[Tests](../../tests/test_zpe_revenue.py)

## Run

```powershell
$source = 'data/file/ZPE/Revenue/2026.12.16 YTD EOM ZPE Revenue (sent 12-17-2026).xlsx'
uv run factoryprep validate -p zpe_revenue -i $source --month 202612 --report revenue-validation.json
uv run factoryprep prepare -p zpe_revenue -i $source --month 202612 -o 'ZPE Revenue Load.csv'
```

Supply the billing month in `YYYYMM`. Add `--fiscper YYYYPPP` when the
business has confirmed the fiscal period for external comparison. A bare
file drop cannot supply the billing month. Use `prepare` with `--month`.

## Manual and implemented rules

The manual calls for one billing month, Segment `ZPE`, eight-digit billing
dates and five fractional digits on Gross and Net Revenue. Its nonzero-gross
check describes the downstream count.

- Detection and preparation require one exact row-one A–AJ header match.
  The received sheet is `DPC DSR Revenue YTD`. All 36 positions are retained,
  including hidden columns within A–AJ. Hidden columns beyond AJ block
  preparation. Each detail needs a native billing date at E.
  The profile records source rows excluded by billing month.
- Required exact-value checks cover Profit Center, Company, Line of Business
  and Sales Order Type. Region and Sales Group discrepancies are informational.
  Formula cells use saved caches. A selected Excel error, uncached formula or
  unexpected cell type blocks output.
- For an exact deferred marker in A, require deferred Profit Center and LOB
  and a matching marker or canonical replacement in C. The replacement in C
  is `MTD Def. Rev. PY YYYY.MM`, `CM` or `PM`, using the row's billing month.
  A retains its source value. Conflicts block preparation.
- Write E as `YYYYMMDD` and N as `ZPE`. Preserve other source fields and
  leading zeros stored as text. AH and AI use the operator-approved Excel
  ROUND rule to five places with ties away from zero. AG retains its stored
  quantity. The CSV uses the existing UTF-8 BOM and comma-delimited writer.
- Keep zero-gross rows. Report decimal totals for all, zero-gross and
  nonzero-gross rows before and after serialization. Report nonzero-gross
  groups by LOB, Profit Center and their combination. The report contains
  the excluded rows, deferred edits, rounding changes and unresolved checks.
  Preparation reopens the temporary CSV and checks every field and control.

## Local evidence and open checks

The received YTD workbook has 7,386 details. December preparation wrote 363
rows including 83 zero-gross rows. The saved gross and net each sum to
`9003842.44693`. Quantity totals 5,019. The 280 nonzero-gross rows include four
negative amounts and total 5,010 units. An independent comparison matched
all 13,068 detail fields and 36 headers and confirmed the source hash.

The December item keys are blank. Invoice sequence, revenue flag and
full-revenue identity mappings remain open. An approved same-month CSV,
receiving schema and comparison results are still needed. Some earlier
months contain date-formatted numeric zeros in Billing Type and Billing Type
Desc. A selected occurrence blocks until its CSV representation is confirmed.
See [TD-034](../exec-plans/tech-debt-tracker.md#2026-12-21-zpe-manual-and-source-discrepancies).
