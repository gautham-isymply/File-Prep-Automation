# Process: CBG Starline Core2 (`cbg_core`)

**[Post-prep comparison](../OPERATIONS.md#post-prep-comparisons)**
**2026-12-17 automatic invoice drop.** Drop the invoice once for one workbook
with `Core` and `Starline SSI` in that order. Both components must pass before
publication. The two JSON reports include the shared output path, tab name,
weekly row count and, for a clean pair, `diagnostics.combined_cbg`.
Compare the manual seven-department REG/OT pivot plus SSI with the hours
query. The four approved departments remain the configured selection.
See the [query review](../quality/CBG_QUERY_REVIEW.md) for exact figures.
Whole-value filters ignore case and surrounding spaces and retain punctuation.
AutoFilter is enabled with no rows hidden.

**Manual evidence:** `FactoryInsights_MANUAL_LOAD_Process.docx`, pages 12–13 (Core2 preparation; validation pp. 17–18)  
**Configuration:** [`config/profiles/cbg_core.yaml`](../../config/profiles/cbg_core.yaml) (mirrored in `src/factoryprep/profiles/`)  
**Code:** [`src/factoryprep/pipelines/tabular.py`](../../src/factoryprep/pipelines/tabular.py)  
**Status:** implemented with synthetic tests; not certified on real sources. **No BW integration.**

## Input identification

**Automatic drop (2026-12-11):** The invoice filename and configured Core2 tab
resolve the job and WE date, verified against Pay Period End Date. The user
approved BUSWAY FITTINGS, BUSWAY STRAIGHTS, BWP and SMALL PARTS ASSEMBLY in this
chat; REG/OT diagnostics now use those departments and the requested source week.
All other detail rows remain in output. A content-driven numeric-only Bill Amount
footer ends detail only if every configured hour/date/department guard remains
blank throughout the trailer. Its monetary control and detail difference are JSON
diagnostics, not an hours gate or billing certification. The supplied invoice
has a 0.25 monetary difference; no amount is changed. Tests: `test_source_policies.py`,
`test_cbg_validation.py`. See [readiness](../quality/DROP_READINESS.md).

Core2 worksheet embedded in a CBG invoice workbook; headings above actual grid and totals below.

**Current required shape:** `Pay Rate`, `Pay Code`, `Hours/Units`. Select the appropriate workbook tab explicitly with `--sheet` if multiple tabs match. Source is read-only.

## Source procedure (manual-derived)

Copy data only (excluding headings and totals) to a new worksheet named `Core`; format `Pay Rate` as Number. Later reconciliation pivots `Hours/Units` by `Pay Code` REG/OT and filters selected operational departments.

## Current Python implementation (code-derived)

**Updated 2026-11-26:** Header detection now requires Pay Rate, Pay Code and Hours/Units. Pay Rate and Hours/Units are parsed numerically and reject negatives/nonfinite values. Summary detection checks only the first mapped column by default; approved `table.summary_columns` and `table.summary_labels` can make this explicit. Exact repeated headers and skipped-row reasons are audited. `table.first_data_row`/`last_data_row` are explicit worksheet row boundaries; unrecognized trailers fail field validation. REG/OT metrics include numeric text. The bundled contract now includes the four user-approved departments and source-date scope (2026-12-11); missing source metric columns still block by default.

**Output:** `xlsx`; source files are read-only. `--reference` validates destination column names/order only. See [EP-0007](../exec-plans/active/EP-0007-manual-parsing-corrections.md) and [profile contract](../design-docs/PROFILE_CONTRACT.md).

**2026-12-14 Pay Rate display fix:** `output.number_formats` sets Pay Rate to
Excel Number (`0.00`). The writer preserves underlying numeric precision.

**Explicit single-component preparation only.** `output.validation_sheet: true` adds a
`Validation` tab after `Core`. It records the existing REG/OT metric values,
contributing row counts, exact configured filters, requested period, actual date
scope, source hash and issues. Missing metrics have blank values and
`UNAVAILABLE` status; computed zero remains numeric zero. Unconfirmed or unscoped
totals are `PROVISIONAL`. The original summary release lacked approved department/date mapping; the
2026-12-11 contract above supersedes that limitation for the supported layout. No filters or
detail values were changed by this feature.

This is a generated snapshot, as requested, rather than an interactive Excel
PivotTable. Regenerate after detail edits. It does not compare against a loaded
destination or include the separate SSI component. Set
`output.validation_sheet: false` in a custom profile for a single-sheet output.
With this tab enabled, a generated workbook used as `--reference` must first be
reduced to a single-sheet header template (generic reference selection remains
single-sheet only). Source selection and all error/strict/validate-only gates
remain in effect. See [EP-0012](../exec-plans/completed/EP-0012-cbg-validation-sheet.md).

## Quality risks, unknowns and safeguards

The [2026-12-14 local audit](../quality/MANUAL_OUTPUT_AUDIT.md) checked all 415
published detail rows and the weekly REG/OT totals. The corrected output gives
all 415 numeric Pay Rate cells the manual's Number display, closing TD-030.

**2026-12-03 received-source evidence:** [CBG review](../quality/CBG_WE20261107_REVIEW.md)
identifies raw A13:N270, the invoice footer, Pay Period End Date and saved pivot
department selections. The existing Core copy has incorrect invoice-number
formula references, so it is not a complete golden output. That historical review did not change runtime contracts; the 2026-12-11
content-driven footer rule above now supports the current supplied invoice.

Core screenshots remain absent from the original DOCX. Received workbook evidence
and the user's explicit four-department approval now define the recurring diagnostic
scope. Content-driven bounds are regression tested; receiving-schema acceptance,
sanitized fixtures and invoice-identifier comparisons remain open under TD-001/023.

## Operator command

For the inspected 2026-11-21 workbook, use the explicit sheet and file-specific
profile commands in the [review usage](../quality/CBG_WE20261107_REVIEW.md#reproduce-the-reviewed-run).
Its fixed detail bounds are not a general-purpose replacement for this profile.

```bash
uv run factoryprep prepare --profile cbg_core --input SOURCE.xlsx --output cbg_core_prepared.xlsx --report cbg_core_quality.json
```

Inspect `cbg_core_quality.json` for `issues`, `status`, row counts and `diagnostics`; **do not** use stale output from a failed run. Warnings block by default. See the [quality gate](../design-docs/QUALITY_GATES.md) for explicit exceptions, overwrite protection and failure handling.

## Automated regression evidence

The [test matrix](../quality/TEST_STRATEGY.md) maps shared file/config guards, per-field failures and profile operations to executable synthetic tests. Malformed supported config structures fail before source parsing; CSV delimiter fallback and damaged Excel-container handling are shared input guards. 2026-11-26 corrections are covered by `tests/test_manual_corrections.py`; these are synthetic fixtures. Saved summaries, scopes, missing totals, retained details and output gates are covered by `tests/test_cbg_validation.py`. Real-source certification remains open.

## Certification test (not yet evidenced)

Real source with decorative heading, repeated header and totals is transformed into only data rows on exact `Core` sheet; pay-rate values retain precision and approved columns, no dropped data records.

**Tracked debt:** TD-001, TD-015. See [debt tracker](../exec-plans/tech-debt-tracker.md), [test strategy](../quality/TEST_STRATEGY.md), [source evidence](../references/MANUAL_EVIDENCE.md).
