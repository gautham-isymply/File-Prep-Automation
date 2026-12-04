# Validation and output gates

## Order of checks

**Reviewed:** 2026-12-04. The sequence below describes the generic single-source
route. FAGL uses explicit three-source manifest validation, exact raw headers,
formula/type checks, guarded palette/summary exclusions, Decimal subtotal/grand
controls and optional complete prepared-reference comparison before an all-company
gate. It then rechecks source/reference/manifest hashes and publishes one workbook.
See the [FAGL runbook](../processes/fagl.md).

Profile selection → config parsing → source reading → sheet/header detection → expected columns/duplicates → value transforms (date/number/time) → negative/null checks → exclusion by explicit rule → manual review/overrides → cross-field totals/continuity → advisory reconciliation metrics → optional reference header comparison → output gate → JSON report.

**Reality check:** helper order inside `tabular.py` is: build/parse rows, apply overrides, flag remaining manual-review values, then cross-field totals, continuity and metrics. The table above is a conceptual pipeline; use code for exact exception paths.

| Severity | Default behavior | `--strict` |
|---|---|---|
| ERROR | blocks candidate output, status FAILED, exit 2 | blocks |
| WARNING | recorded; candidate may be produced | blocks, status FAILED, exit 2 |
| INFO | recorded only | recorded only |

Typical ERRORs: `MISSING_COLUMN`, `FORMAT_MISMATCH`, `DUPLICATE_HEADER`, `NEGATIVE_VALUE`, `EXCEL_CELL_ERROR`, `DESTINATION_COLUMNS_EXTRA`, `OVERRIDE_MATCH_FAILURE`.
Typical WARNINGs: `MISSING_DATES`, `MANUAL_REVIEW_REQUIRED`, `TOTAL_MISMATCH`, `RECONCILIATION_COLUMNS_MISSING`, `PROVISIONAL_SOURCE_SCHEMA`.

The report includes first-class `issues` and generic `diagnostics.filtered_reconciliation_metrics` for tabular processors. It does **not** currently compare source totals to a live BW system. Source-level reconciliation metrics can be absent with a WARNING if source fields are missing.

## Invariants that need reinforcement

- Preserve prior candidate file on failed run but never regard it as current; see `PREVIOUS_OUTPUT_REMAINS` warning.
- Generic `--reference` uses the first nonempty row of a single-sheet template; header sets/order only. FAGL compares ordered company tabs, headers, row values and numeric/text types against a same-period prepared file; stock formats are audited separately.
- Validate source before writing; writing occurs via temporary filename next to target then rename. Report writing happens separately, not in a cross-file transaction.
- Source row number in `Issue.row` is an Excel-sheet row for tabular inputs, not always a stable record key.
- FAGL errors identify the component source and include row context where available; exclusion audits and retained source rows live under per-company diagnostics. No partial company workbook is published.

See [report contract](../quality/REPORT_CONTRACT.md), [operations](../OPERATIONS.md), and [reliability limitations](../RELIABILITY.md).

2026-11-26: ambiguous unformatted duration fractions and missing/mismatched Dayforce source evidence are ERRORs. Reconciliation period/filter warnings omit or qualify diagnostics; they never delete ordinary source rows. See the [report contract](../quality/REPORT_CONTRACT.md).
