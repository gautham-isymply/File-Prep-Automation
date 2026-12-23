# ZPE Orders workbook preparation

[ExecPlan](../exec-plans/active/EP-0028-zpe-orders.md) · [Manual evidence](../references/ZPE_MANUAL.md) ·
[Profile](../../config/profiles/zpe_orders.yaml) · [Processor](../../src/factoryprep/pipelines/zpe_orders.py) ·
[Tests](../../tests/test_zpe_orders.py)

## Manual requirements

Copy the Orders detail up to the Month column into YTD. Check the required
values against the source screenshot. Use Number for quantity, gross value
and unit price. Display Order Input Date as m/d/yyyy. Compare row counts
and the three sums for the stage file and selected year, then compare monthly
Gross Value separately by LOB and Profit Center. The manual groups duplicates
by document and item and requires review of remaining fields and measures.

## Run it

```powershell
$source = 'data/file/ZPE/orders/2026.12.16 YTD EOM ZPE Order (Sent 12-17-2026).xlsx'
uv run factoryprep validate -p zpe_orders -i $source --month 202612 --report orders-validation.json
uv run factoryprep prepare -p zpe_orders -i $source --month 202612 -o 'ZPE Orders.xlsx'
```

Validation writes JSON. Preparation also publishes a separate single-sheet
workbook when checks pass. CLI errors return 2. Automatic prepare and drop can
detect the exact ordered XLSX layout. If there is one source year, the latest
Order Input Date supplies the comparison month when omitted. Specify a month
on prepare or validate for a multiple-year input or a different month. Periods
only affect comparisons.

## Implemented behavior

- Require exactly one matching row-one header sequence. Project A–AO by
  position, preserving both Currency Code columns and the original header
  text. Omit AP Month and the summary tabs. Record hidden ranges and include
  all retained columns in the visible YTD sheet. Unexpected columns or
  formulas in retained detail fail.
- Check Profit Center, Line Of Business, SO Type and Company Code against
  the configured exact values. Accept `External revenue` as a source alias
  for `External Revenue` in SO Type. Use the canonical spelling in YTD and
  record the original spelling and affected source rows in JSON. Other
  unrecognized values in those four fields block publication. ZRegion and
  Sales Group differences are listed for review. Preserve identifiers, dates
  and stored numeric values. Number displays show two decimals.
- Report full-file and annual counts and totals, selected-month totals and
  gross by each manual grouping. Decimal sums use the stored XLSX numeric
  literals. A filtered scope never removes rows. Reopen the temporary
  workbook to compare headers, ordered cells, types, formats and visibility
  before publishing.
- Report complete duplicate groups and incomplete keys separately. Unresolved
  complete duplicate groups require review. The report includes the rows,
  differing fields and proposed measure totals where attributes agree. No
  merges are applied. An incomplete key leaves the duplicate comparison
  incomplete. It does not impose a new manual pre-load field requirement.

## Received workbook evidence

On 2026-12-21 the workbook identified above contained 5,098 rows on
`DPC DSR Orders YTD`, January 2 through December 16, 2026. The detail table
has no hidden columns and Month formulas occupy only AP. The other two
sheets contain a formula summary and a pivot table.

| Scope | Rows | Quantity | Gross value | Unit price sum |
|---|---:|---:|---:|---:|
| File and 2026 | 5,098 | 92,025 | 171642135.02727951150151969 | 10251518.82026298638134271 |
| December 2026 through December 16 | 266 | 4,616 | 4620127.22825298822890684 | 609970.38550909790809316 |

The supplied `SO Type` is `External revenue` on 4,919 rows. The user
confirmed the screenshot's exact value, `External Revenue`. The other 179
are `Intercompany`. All 5,098
Sales document item cells are blank, so the manual duplicate check cannot
be completed against the input. `Segment` is also blank throughout.
The first successful preparation used a user-authorized staging correction.
The bundled profile now handles this exact source spelling during preparation.
Receiving schema, blank item mapping and downstream comparisons remain open.
