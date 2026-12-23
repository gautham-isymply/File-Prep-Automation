# JSON report contract and issue taxonomy

## Post-prep source comparisons

The [console checks](../OPERATIONS.md#post-prep-comparisons) use the same
`filtered_reconciliation_metrics` as the weekly audit. `reconciliation_rules`
records the metric definitions. CCB adds `cumulative_comparison` with start,
file end and filtered metrics. Core adds `manual_pivot` with department rows,
REG and OT totals. When present, the saved CBG reconciliation adds a separate
`manual_comparison` for those totals plus SSI. Top-level paid and OT fields
continue to use the configured selection.

Paired CBG drops share one `output_path`. Each report names its own
`diagnostics.output_sheet`. The weekly detail count before metric filters
is `reconciliation_period_rows` when the date column is available. Clean
pairs include the same reconciliation object in `diagnostics.combined_cbg`.
Warning-bearing pairs have no combined comparison. A failed pair publishes
no workbook and marks attempted components failed.

Reno and JZ add `template_hours` with dates, plants, profit centers and the
two measures. Taiwan records `file_hours` and, when requested, `week_hours`
with row counts and decimal strings. A failed report may contain intermediate
diagnostics. Only successful runs print comparison values.

## FAGL consolidation extension (2026-12-04)

`prepare-fagl` retains `RunReport` fields; `input_path` is the explicit manifest,
`source_sheet` is null for the multi-source run, and counts aggregate successfully
parsed companies (a failed run may therefore have partial diagnostic counts).
`diagnostics.companies[code]` identifies actual input path/hash/sheet, raw/detail/
excluded counts, source row numbers, per-row exclusion reasons/resolved colors,
currency, Decimal stock total and G/L totals. No cross-currency sum is reported.
Component issues carry actual source paths. `year_month` is an operator assertion.
`manifest_sha256` and optional `reference_comparison` supply provenance.
The reference compares all rows/values/numeric-text types, unlike existing header
checks; stock format differences are separately counted INFO. `FAGL_SOURCE_INVALID`
or `FAGL_PREPARATION_FAILURE` block the whole workbook. Startup mapping/unsafe-path
failures exit before a report can safely be written. A failed run may retain an
earlier workbook, reported as `PREVIOUS_OUTPUT_REMAINS`.

Automatic FAGL drops also record `automation_inputs` (config/period/source paths
and expected hashes). `period_source` is `profile_config`, `source_sidecar_config`
or `config_source_fingerprints`. The explicit manifest command records `operator_assertion`.
These describe operator-configured month/company assignments, not independently
verified raw-export periods. Config/period changes block publication too.

## Existing single-source contract

### Automatic/guided preparation input provenance (2026-12-10)

Drops and default/guided prepare add `diagnostics.input_resolution`: selected `profile`, `sheet`, optional
`week_ending`/`overrides` path, `origins`, matched `filename_rules`, source/profile
SHA-256 and optional overrides SHA-256. Origins distinguish CLI, filename plus
layout, layout, operator, a single complete Reno source date header and absent
optional values. `config` records a profile's `source_sheet` selection;
`operator_none` records an explicit decision to use no corrections.
Automatic origins also include config_sheet_pattern, config_latest_date_header,
source_unique_week, config_latest_source_week, source_week_ending,
filename_date_verified_source, filename_week_config_calendar,
source_mapped_week_cell, config_fixed/config_none, config_asset and source_sidecar.
Source/profile/evidence changes after resolution block preparation.
The report contains resolved inputs, not a raw terminal transcript. Detection,
missing-input, skip and cancellation before engine execution have terminal outcomes
but no quality report. Existing successful/failed engine runs keep normal reporting.
CLI-only prepare (--no-interactive), validate/batch/detect do not add this diagnostic.
Automatic console logs prioritize ERROR/WARNING causes and important audited
corrections/exceptions, with other INFO events counted and retained in full JSON.

**Implementation:** `models.RunReport`, `engine.run`, `pipelines/*.py`. Default path: `<prepared_stem>_quality.json` beside target file, or `--report` override. This is an observed v0.1.0 shape, not a versioned external API.

For a drop that reaches the engine, the run folder contains its quality JSON.
On success, `output_path` identifies the prepared file in that folder. On
quality-gate failure, `status` is `FAILED` and `output_path` is null. See the
[drop folder examples](../OPERATIONS.md#find-drop-results).

```json
{
  "profile": "sgp",
  "input_path": "SOURCE.xlsx",
  "output_path": "SGP_prepared.xlsx",
  "issues": [{"severity": "INFO", "code": "DROPPED_COLUMN", "message": "...", "column": "SCHEDULED END TIME", "source": "SOURCE.xlsx"}],
  "diagnostics": {"filtered_reconciliation_metrics": {}, "excluded_rows": 0},
  "source_sheet": "Sheet1",
  "rows_in": 12,
  "rows_out": 12,
  "columns_out": ["DATE", "NORM", "OT"],
  "status": "PREPARED",
  "summary": {"errors": 0, "warnings": 0, "info": 1}
}
```

Illustrative values above; do not assume real row counts or diagnostics. `status`: `FAILED`, `VALIDATED`, or `PREPARED`. `output_path` is absent/null for validate-only or failed. The `issues[].row` is an Excel sheet row where supplied. `source` carries input path and may be sensitive.

## Code families

| Concern | Issue codes / search terms |
|---|---|
| Input/schema | `MISSING_COLUMN`, `DUPLICATE_HEADER`, `EXPECTED_COLUMN_MISSING`, `UNEXPECTED_COLUMN`, `TRANSFORM_COLUMN_MISSING` |
| Value correctness | `FORMAT_MISMATCH`, `NULL_VALUE`, `NEGATIVE_VALUE`, `EXCEL_CELL_ERROR`, `AMBIGUOUS_TIME_FRACTION`, `LARGE_HOURS_VALUE` |
| Data consistency | `TOTAL_MISMATCH`, `MISSING_DATES`, `DUPLICATE_KEY`, `EMPLOYEE_TOTAL_MISMATCH` |
| Business labels | `UNKNOWN_BUSINESS_LABEL`, `MISSING_BUSINESS_CATEGORY`, `EXCLUDED_ROW_LABEL_MISMATCH` |
| Controlled correction | `MANUAL_REVIEW_REQUIRED`, `APPROVED_CORRECTION`, `DATE_TYPO_CORRECTED`, `CLEARED_PLACEHOLDER_VALUE`, `OVERRIDE_MATCH_FAILURE`, `OVERRIDE_OLD_VALUE_MISMATCH` |
| Destination | `DESTINATION_COLUMNS_MISSING`, `DESTINATION_COLUMNS_EXTRA`, `DESTINATION_COLUMN_ORDER` |
| Environment/limits | `EXTERNAL_REFRESH_NOT_PERFORMED`, `PROVISIONAL_SOURCE_SCHEMA`, `PREVIOUS_OUTPUT_REMAINS`, `PREPARATION_FAILURE` |

Actual codes should be enumerated from source when extending this document (`rg -o '"[A-Z][A-Z_]+"' src/factoryprep`). Not every warning proves a bad source; they identify risks requiring review. WARNINGs block by default. Explicit `--allow-warnings` records `WARNINGS_ALLOWED`; successful generic/FAGL processing records `diagnostics.quality_policy.warnings_block`. ERRORs always block.

## 2026-11-26 source audit extensions

Successful parsing adds `diagnostics.source_sha256`, tabular `row_audit` (worksheet row/reason; excluded Dayforce hours where supplied), `date_range` (valid source dates before exclusions), optional `reconciliation_period` with start/end, `reconciliation_scoped` and `reconciliation_contract_confirmed`. Report fields remain compatible; consumers must tolerate added diagnostics. `refresh_evidence` records a matching source-owner attestation or null. Raw JZ adds mapped sheet/cell provenance and mapping approval. Missing/failed metric components are omitted rather than represented by a misleading zero; an empty successfully filtered population legitimately totals zero.

New blocking conditions include `SOURCE_EVIDENCE_MISMATCH`, missing `EXTERNAL_REFRESH_NOT_PERFORMED` evidence, `UNRESOLVED_BLANK_HOURS`, `NO_DAILY_EVIDENCE`, `INVALID_CORRECTION_VALUE`, `INVALID_RECONCILIATION_VALUE`, and `AMBIGUOUS_TIME_FRACTION`. `RECONCILIATION_WEEK_REQUIRED` omits unscoped weekly metrics; `RECONCILIATION_CONTRACT_UNCONFIRMED` flags provisional Core totals. `DUPLICATE_DATE` warns without row deletion.

`reconcile --group us|cbg --component A.json --component B.json --output COMBINED.json` produces a separate `{group, status: RECONCILED, period, components, paid_hours, ot_hours}` source audit. Each component includes its source hash, report path, paid and OT totals. Exactly the two expected successful, warning-free profiles, explicit issues/summary with consistent counts, identical Sunday–Saturday windows, literal boolean confirmed/scoped flags, finite nonnegative totals and metric row counts, valid hashes and (for US) complete source-bound refresh attestations are required. Duplicate JSON keys and changing component files are rejected. The command refuses to overwrite any declared source, candidate or component report. It validates report evidence and adds totals; it does not compare a destination or independently verify the truth of an owner attestation.


## 2026-12-11 calendar diagnostics

The Reno desktop picker records the exact worksheet, dated source columns
and auxiliary `unmapped_edge_cells`. The Reno quality policy
lists `MISSING_WEEK_DATES` among `nonblocking_warning_codes`. The warning remains
in the warning count and issue list even when output is prepared.
`rows_out` counts the seven Sunday–Saturday template rows. Dates without source
columns appear in `missing_week_dates`. Each defaulted weekend date produces
one warning and a row with zero Paid and OT Hours. The fields
`defaulted_sunday_paid_hours_date` and `defaulted_saturday_paid_hours_date`
hold the corresponding date or null when the default did not apply.
Missing required dates still block publication.
`source_days` and `daily_observations` contain only dates mapped to source columns.

`reno_output_gate` records `PASS` or `FAILED` for the assembled rows. A failure
adds a blocking issue for the exact template order (`RENO_OUTPUT_COLUMNS`),
Sunday–Saturday date sequence (`RENO_OUTPUT_WEEK`), or an invalid identifier or
hours value (`RENO_OUTPUT_VALUE`). Reports for earlier source failures may have
no assembled output to check.

Reno lists `RENO_HOLIDAY_HOURS` as non-blocking when its holiday pattern is
configured. The desktop review also allows `RENO_HOURS_CONFIRMED`. Each issue
includes the Excel cell in its message, original cell text, counted hours,
worksheet row and date. A numeric suggestion without approval retains
`INVALID_TIMECARD_HOURS` and blocks publication.

Reno multi-sheet source_sheet joins selected sheet names; input_resolution.sheet
is null for combined selection, with sheets listing actual selected names. Each
source_days entry records date, sheet, header_row, column and observations. Reports
also record later_unselected_dates, omitted_sheet_layouts, sheet-qualified row_audit
and weekly_paid_hours. Selected cell failures include sheet in their cause text.
No observation is synthesized and repeated selected source columns fail.

Tabular date_continuity records scope (source_span/requested_week), start/end,
excluded_weekdays, observed_excluded_dates and missing_dates. Exclusion is only a
required-calendar rule; observed rows remain in output. Other flows retain their
existing every-day continuity unless explicitly configured otherwise.

### ZPE Orders controls

The [Orders runbook](../processes/zpe_orders.md) describes the exact XLSX layout.
`exact_values` records canonical strings and raw observed counts.
`so_type_normalizations` records the observed and output spellings and original
row numbers for configured SO Type aliases. `value_mismatches` adds original
row numbers for unrecognized values. `source_file`, `by_year`, `month` and
`monthly_gross` use decimal strings for quantities and amounts. These values
may be available even when the exact-value gate fails. `duplicate_keys`
records complete groups and incomplete rows. `external_checks` remains
pending, and `saved_file` records whether the temporary workbook matched
the local projection before publication.

### ZPE Revenue controls

The [Revenue runbook](../processes/zpe_revenue.md) defines the 36-column CSV.
`billing_month` records the requested calendar month, while `fiscper` records
an optional operator-supplied fiscal period. `excluded_rows` contains each
out-of-month source row and billing date. `deferred_rewrites` and
`rounding.changes` record source coordinates and before/after values.
`source_totals` and `csv_totals` use exact decimal strings and split records
into all, zero-gross and nonzero-gross scopes. `gross_scope_changes` identifies
rows whose membership changed on rounding. `eligible_groups` uses saved CSV
amounts and the nonzero-gross scope. `saved_csv` changes from `pending` to
`matched` after the temporary file's detail and controls pass. External and
duplicate checks list the missing destination inputs and mappings.
