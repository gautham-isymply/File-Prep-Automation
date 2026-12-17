# Process: CBG Starline SSI (`cbg_starline`)

**[Post-prep comparison](../OPERATIONS.md#post-prep-comparisons)**
**2026-12-17 automatic invoice drop.** The second tab of the shared
workbook is `Starline SSI`, after `Core`. Both must pass for publication.
The filtered Straight Hrs and Overtime Hrs contributions add to Core REG
and OT respectively. See the [query review](../quality/CBG_QUERY_REVIEW.md)
and `diagnostics.combined_cbg` in either warning-free report. Whole-value
charge matching accepts numeric or text codes and preserves punctuation.
AutoFilter is enabled with no rows hidden.

**Manual evidence:** `FactoryInsights_MANUAL_LOAD_Process.docx`, pages 13–16 (preparation), 17–19 (validation)  
**Configuration:** [`config/profiles/cbg_starline.yaml`](../../config/profiles/cbg_starline.yaml) (mirrored in `src/factoryprep/profiles/`)  
**Code:** [`src/factoryprep/pipelines/tabular.py`](../../src/factoryprep/pipelines/tabular.py)  
**Status:** implemented with synthetic tests; not certified on real sources. **No BW integration.**

## Input identification

**Automatic drop (2026-12-11):** The invoice group resolves Core and numbered
SSI tabs without questions. Source W/E Date verifies the filename WE date.
The actual text 11/28/2026 establishes MDY for this supported layout (native/ISO
values remain accepted). Charge Code aliases CHARGECODE for diagnostics while
the raw output header is preserved. BRD=Totals is a content-driven boundary;
W/E Date, charge code and straight/overtime guards must stay blank throughout
all trailers. Later detail or multiple markers fail. The raw Shift column is
removed and BRD displays 0.00. See [readiness](../quality/DROP_READINESS.md).

Starline SSI workbook tab with preamble, week-ending dates, Shift and BRD columns.

**Current required shape:** `W/E Date`, `BRD`. Select the appropriate workbook tab explicitly with `--sheet` if multiple tabs match. Source is read-only.

## Source procedure (manual-derived)

Remove rows above header and below last data; convert `W/E Date` using Text to Columns and semicolon wizard (text says select YMD) then display `m/d/yyyy`; remove `Shift`; format `BRD` numeric. For reconciliation, use `CHARGECODE` 1000/1025/1050/1075/1300/1330, `Straight Hrs` and `Overtime Hrs`.

## Current Python implementation (code-derived)

**Updated 2026-11-26:** The original conservative auto parser remains available in custom profiles; the supported invoice layout now declares MDY from unambiguous received text-date evidence. Empty semicolon suffixes are accepted; nonblank extra content blocks. Shift is removed; BRD and present Straight Hrs/Overtime Hrs fields are numeric. First-column summary detection, exact repeated-header detection, explicit table bounds and skipped-row audit replace any-cell total detection. CHARGECODE totals require a requested week; combined CBG audit requires an approved Core counterpart.

**Output:** `xlsx`; source files are read-only. `--reference` validates destination column names/order only. See [EP-0007](../exec-plans/active/EP-0007-manual-parsing-corrections.md) and [profile contract](../design-docs/PROFILE_CONTRACT.md).

**Explicit single-component preparation only.** `output.validation_sheet: true` adds
`Validation` after `Starline SSI`, showing existing straight/overtime metrics,
contributing row counts, exact charge-code filters, requested period, actual
date scope, source hash and issues. Missing week/columns produce blank
`UNAVAILABLE` values with warnings, rather than zero. A real computed zero is
numeric zero. The summary release originally retained the Charge Code mismatch; the
2026-12-11 alias above resolves it while preserving the raw output label.

Regenerate this single-component snapshot after detail edits. Drop and batch
print Core-plus-SSI totals when both reports pass the pair checks. Use
`reconcile` for saved reports. Destination comparison remains external.
For single-sheet packaging set
`output.validation_sheet: false` in a custom profile. Generic `--reference`
still requires a single-sheet header template; do not pass the whole new
two-sheet output as a reference. See
[EP-0012](../exec-plans/completed/EP-0012-cbg-validation-sheet.md) and
`tests/test_cbg_validation.py` for saved-sheet and quality-gate coverage.

## Quality risks, unknowns and safeguards

**2026-12-03 received-source evidence:** [CBG review](../quality/CBG_WE20261107_REVIEW.md)
finds nine already-tabular SSI rows with native 2026-11-07 dates and no Shift.
The historical run predated the Charge Code alias and lacked filtered metrics.
The current profile reproduces the independent sums
under the existing code list of 62.65 straight / 0 OT. This sample resolves its
own dates, not text-date locale for other exports; no runtime changes made.

The received 11/28/2026 text establishes MDY for this supported layout; other date conventions require explicit reviewed config. Content-driven boundaries are tested; broader locale and destination certification remain open (TD-009). Numeric source errors must be resolved, never silently omitted from sums.

## Operator command

For the inspected 2026-11-21 workbook, use the explicit sheet and file-specific
profile commands in the [review usage](../quality/CBG_WE20261107_REVIEW.md#reproduce-the-reviewed-run).
These exclude its invoice footer and supplementary table, not arbitrary rows.

```bash
uv run factoryprep prepare --profile cbg_starline --input SOURCE.xlsx --week-ending 2026-03-14 --output cbg_starline_prepared.xlsx --report cbg_starline_quality.json
```

Inspect `cbg_starline_quality.json` for `issues`, `status`, row counts and `diagnostics`; **do not** use stale output from a failed run. Warnings block by default. See the [quality gate](../design-docs/QUALITY_GATES.md) for explicit exceptions, overwrite protection and failure handling.

## Automated regression evidence

The [test matrix](../quality/TEST_STRATEGY.md) maps shared file/config guards, per-field failures and profile operations to executable synthetic tests. Malformed supported config structures fail before source parsing; CSV delimiter fallback and damaged Excel-container handling are shared input guards. 2026-11-26 corrections are covered by `tests/test_manual_corrections.py`; these are synthetic fixtures. Real-source certification remains open.

## Certification test (not yet evidenced)

Compare date parse for genuinely ambiguous days from a sanctioned source; verify all data rows, no Shift, numeric BRD and proper W/E date display; source totals match independent manual sums.

**Tracked debt:** TD-001, TD-009. See [debt tracker](../exec-plans/tech-debt-tracker.md), [test strategy](../quality/TEST_STRATEGY.md), [source evidence](../references/MANUAL_EVIDENCE.md).
