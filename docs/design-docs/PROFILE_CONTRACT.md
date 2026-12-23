# YAML profile contract — v0.1.0 (implemented subset)

**Canonical reviewed copies:** `config/profiles/*.yaml` plus deployed copies `src/factoryprep/profiles/*.yaml`. Both must be byte-identical. By default `load_profile()` loads the embedded copy; a frozen EXE always uses its embedded default profiles, ignoring adjacent config folders. `--config-dir` selects explicit reviewed profiles for single-source commands and automatic FAGL drops. The dedicated FAGL CLI uses its default deployed profile.

## Structure

| Key | Meaning / implementation |
|---|---|
| `detection.filename_patterns`, `detection.exclude_filename_patterns` | Optional lists of full-match case-insensitive regexes against normalized basename stem (lowercase, punctuation/whitespace collapsed to spaces). Nonempty include list; no duplicate/invalid/empty-name regexes. Excludes win. Rules need compatible headers/processor layout; overlap/conflict requires explicit choice. No folder-name or date/period inference. Supported for single-source profiles, not FAGL. |
| `id`, `description`, `processor`, `metadata` | required identity; `processor` ∈ `tabular`, `reno`, `jz`, `fagl`; only `metadata` permits arbitrary descriptive keys (never processing instructions) |
| `columns.required` | canonical exact semantic headers, alias-aware for input |
| `columns.aliases` | canonical → equivalent labels; normalized by stripping punctuation/case |
| `columns.drop` | columns removed from prepared output, if present |
| `columns.expected` | optional complete schema; extra columns WARN, missing ERROR |
| `columns.numeric` / `negative_forbidden` | parse floats; block negatives for specified columns |
| `columns.numeric_input` | Optional `decimal` for tabular CSV output. Accepts explicit dot-decimal numbers (including exponent notation), preserves source precision and rejects placeholder, currency, grouping and clock text. |
| `columns.allow_dash_zero` | Tabular boolean, default true. Set to false to reject a lone hyphen or em dash in numeric fields during preparation, numeric corrections and active-hours period inference. Blank-cell rules apply independently. |
| `columns.allow_blank` | optional list of numeric/hours columns permitted to have blank/empty cells on unworked/off days |
| `columns.non_null` / `duplicate_keys` | optional strict nulls / duplicate-key WARN |
| `columns.allow_duplicate_headers` | boolean, default false; allows non-rule passthrough columns with repeated or `norm()`-colliding headers to be retained positionally (`Prepared.positional_rows`); rule columns still block on duplicates |
| `dates` | list of `{column, input: DMY|MDY|YMD|auto, excel_format, split_delimiter?, fix_3digit_year_2xx?}`; `fix_3digit_year_2xx` (default false) expands `M/D/2xx` typos to `20xx` with `DATE_TYPO_CORRECTED` warning |
| `time_to_hours`, `hours_encoding` | Per-column `cell_format`, `excel_days` or `decimal_hours`; unformatted fractional values block in cell_format mode |
| `header_scan_rows`, `skip_summary_rows`, `table` | Detection budget; summary labels in first mapped column by default, or declared summary_columns; explicit first_data_row/last_data_row and summary_labels; row-removal audit |
| `exclude_rows` | *actual source row exclusion*, with optional expected label safeguard |
| `reconciliation` | `{name, column, filters}` diagnostics. Optional nonblank `label` names the workbook summary row. Operators include `in`, `exact_in` (whole value, case-insensitive, trimmed, integral numeric codes accepted), `not_in`, `contains_any`, `cost_center_in` (exact `code > label` pairs), and `code_in` (exact numeric codes). Selected nonnumeric cells error. |
| `reconciliation_date_column` | Requested-week diagnostic date predicate; resolved week from automation or --week-ending supplies metrics; never trims output rows |
| `manual_departments` | Optional CBG Core list of distinct department labels for the manual REG/OT comparison. Independent of configured weekly metrics. |
| `comparison_start` | Optional CCB lower bound as quoted ISO date text. Applies the same cost-center filters from that date through the end of the supplied file. |
| `reconciliation_contract_confirmed` | False for incomplete Core filters; blocks combined reconciliation; setting true requires owner-reviewed filters/schema |
| `columns.numeric_if_present` | Validate optional metric fields when present; not a required header |
| `manual_review`, `cross_field_sums`, `date_continuity_column` | warning/anomaly checks |
| `external_refresh` | Requires hash-bound source_evidence attestation in overrides; absent/mismatched evidence blocks; no automatic refresh |
| `source_schema_status: provisional` | risk warning for incomplete raw-source specification |
| `output.format`, `output.sheet`, `output.columns`, `output.date_format` | output destination; explicit fixed columns are used by `reno` and `jz` processors |
| `output.xlsx_layout` | `reno_load` for Reno XLSX, matching the supplied load tab's visual format |
| `source_sheet` | Optional exact input worksheet for single-source profiles. `--sheet` takes precedence. Detection and preparation honor it; absent/incompatible configured tabs fail without fallback. Distinct from `output.sheet`, which only names the generated tab. FAGL uses manifest sheets. |
| `output.number_formats`, `output.preserve_fill_columns`, `output.auto_filter` | Tabular XLSX presentation: canonical column-to-format mapping; static fills follow retained source rows; full-table filter dropdowns without active criteria. Date formats take precedence. CSV has no styling. |
| `clear_values` | Tabular only: list of `{column, values}`; clears exact trimmed cell strings in `values` to blank while retaining rows (`INFO: CLEARED_PLACEHOLDER_VALUE`); duplicates in rule column header are blocked |
| `output.preserve_source_headers` | Boolean, default false. Tabular output retains trimmed source labels/order after canonical validation and reconciliation; row keys and date/number/fill mappings follow the labels. References must use emitted labels. Enabled for GBR to retain angle brackets. |
| `output.validation_sheet` | Boolean, default false; enabled for CBG Core/SSI. Single-source XLSX only, with a detail tab other than Validation. Appends a Validation snapshot of existing report metrics, filters, scope/provenance and issues. Missing metrics stay blank/UNAVAILABLE; unconfirmed or unscoped values stay PROVISIONAL. Regenerate after editing details. Does not create a native PivotTable or alter JSON metrics/quality gates. |
| `defaults`, `category_mapping` | processor-specific Reno/JZ fields |
| `timecard` | Reno date_input, decimal_separator, blank_hours (error/zero), zero_tokens, optional holiday_pattern (full match on trimmed text), optional boolean missing_sunday_zero and missing_saturday_zero for absent date columns on both routes |
| `source_mode`, `raw_source` | JZ staging default; raw_cells requires sheet, approval, week_ending_cell, explicit date_input and categories with distinct label_cell/paid_cell/ot_cell addresses |
| `weekly_source` | Optional JZ exact sheet/year, year_row/week_row, anchor_week/anchor_sunday and category_rows mapping. Requires unique source week and category labels; next row must be OT. Paid is direct alone, OT separate. Bundled anchor supports 2026 only; explicit Saturday required. |
| `companies`, `source_headers` | FAGL ordered company set and exact raw 17-column contract; requires dedicated manifest command, not generic single-file prepare |

Exclusion rules require exactly one of `equals`, `contains`, `in`, or
`cost_center_code`; filter choice lists must be nonempty scalar choices.
Multiple supported operators in one reconciliation filter are combined with AND.
`code_in` takes a nonempty list of digit-only strings. It matches bare numeric
codes or the numeric token in `code - label` text with whitespace on both sides
of the dash and a nonblank label. The comparison uses the full code and leaves
the saved detail intact. SGP uses this operator for `DAYFORCEUC1`.
Fields unsupported by the selected processor fail instead of being ignored.
Reno/JZ output schemas are exact; tabular dates use `dates[].excel_format`.
Reno Plant and Companycode are written as integers. Their defaults accept a
positive integer or digit string. The Reno output gate requires a complete
Sunday–Saturday week with finite numeric Paid Hours and zero OT Hours.
Invalid/overlong configured sheet names fail instead of being truncated.

FAGL's `exclude_rows` rule uses `match: resolved_fill_rgb`, `in: [FFFF99, FFFF00]`
and `require_summary_structure: true`, explicitly declaring summary deletions.
Its processor checks resolved column-A fill and blank detail identifiers together.
The profile's output prepends Year Month/Company Code and applies stock `0.00`.
See the [FAGL runbook](../processes/fagl.md) for supported inputs and failure gates.
The dedicated FAGL CLI uses the default deployed profile and does not accept `--config-dir`; automatic drops do support an explicit config directory.

**Structural guard (2026-11-25):** malformed YAML, invalid nested mappings/lists,
non-string column names, invalid date modes, nonpositive header scan budgets,
non-boolean flags, malformed rule/filter structures, negative/nonfinite sum
tolerances, and incomplete JZ mapping structures raise `ConfigError` before source
parsing. Correction files require a profile, target column, nonempty match mapping,
expected old value and new value. See [config failure tests](../../tests/test_config_failures.py).

**Fail-closed preflight (2026-12-07):** duplicate/non-string YAML keys and unknown
keys at supported instruction levels fail, including corrections and refresh evidence.
Tabular/JZ profiles require nonempty required headers; duplicate column/rule names,
foreign processor options and unsupported tabular output.columns fail. Reno requires
complete defaults and its exact output schema. Descriptive extension data belongs
under `metadata`. Source-dependent alias conflicts, missing transform/check columns
and correction matches are checked during preparation. This does not certify every
business relationship or a destination type contract ([TD-002](../exec-plans/tech-debt-tracker.md)).

## Automatic preparation policy (2026-12-10)

`automation` is strictly validated; unsupported or ignored fields fail. It is
consumed by automatic prepare/drop, with explicit CLI values taking precedence.

| Field | Meaning |
|---|---|
| `sheet_pattern` | Case-sensitive full regex on compatible actual source tab names; absent matches fail without fallback. Exact source_sheet or CLI sheet takes precedence. |
| `sheet_selection` | `unique` (default), or Reno-only `latest_date_header`; ties fail. Latest is an explicit config policy using actual source dates. |
| `group` | Explicit companion group permitting multiple compatible workflows. Core/SSI share cbg_invoice; unrelated overlap fails. |
| `period.strategy` | One of the strategies below; a missing rule fails when automatic resolution needs a period. |
| `overrides` | Asset filename relative to the parent of the profile directory. Embedded profiles use packaged assets; an editable checkout uses config/examples. No absolute/drive/rooted/traversal paths or templates. |
| `evidence` | Source-relative path template; only `{stem}` is supported. Dayforce uses `{stem}.evidence.yaml`, validated against source SHA-256. Cannot be combined with overrides. |

| Period strategy | Supported fields and behavior |
|---|---|
| `source_unique_week` | `column`, optional `input` locale; map source dates into Sunday–Saturday windows and require one window. |
| `latest_source_week` | Same fields; explicitly select latest source window without trimming tabular rows. No wall-clock inference. |
| `source_week_ending` | `column`, optional `input`; require exactly one actual Saturday date. |
| `filename_date` | Raw-stem `pattern` with named date group and strptime `format`; optional `verify_column` and its `input` locale. Source must include the named period and no newer week-ending assertion. With no filename match, one unique source week-ending may supply the period. |
| `jz_filename_week` | `pattern` with named year/week; use configured weekly_source calendar, exact sheet/year and unique matching week column. |
| `jz_raw_cell` | No extra fields; read exact raw_source.week_ending_cell with its date_input and require Saturday. Requires complete reviewed raw mapping; never infers Paid/OT cells. |
| `reno_header` | Derive the week from one date header. Only enabled weekend defaults can fill missing dates. |
| `fixed` | `value` must be an actual Saturday in strict YYYY-MM-DD form. |
| `none` | No extra fields; profiles needing a week still block under their existing gate. |

Inference respects dates[].input and split_delimiter; conflicting automation
locale fails. Core declares MDY for optional Pay Period End Date transformation and period
verification; missing metric/date evidence still warns and blocks by default.

FAGL's automation schema is separate: exactly three `source_files` keyed
3600/5600/7600 with distinct plain filenames, `source_sheet`, `period_file` and
optional `year_month` and `source_periods`. A source_periods entry has year_month
and all three source_sha256 company hashes; only the identical set selects that
month, and conflicting explicit months fail. Duplicate/conflicting bindings are
invalid. Default year_month is null. Set actual YYYYMM in config
or a source-folder sidecar containing only year_month; both must agree when
present. The adapter builds a manifest and calls run_fagl. Config, period, source
and generated-manifest bytes are protected and audited.

See [all-flow readiness](../quality/DROP_READINESS.md) for actual defaults and
unresolved source/business evidence. Overrides never waive exact-row/old-value
checks or authorize fabricated data. Both profile copies and packaged YAML assets
stay identical; check_docs.py enforces the mirrors.

## Example: SGP mapping

```yaml
id: sgp
processor: tabular
columns:
  required: [DATE, NORM, OT]
  drop: [SCHEDULED START TIME, SCHEDULED END TIME]
  numeric: [NORM, OT]
dates:
  - {column: DATE, input: YMD, excel_format: yyyymmdd}
output: {format: xlsx, sheet: SGP}
```

This is illustrative; the *entire* actual profile includes aliases, negative-hour rules, and advisory reconciliations. For change review, inspect `config/profiles/sgp.yaml`.

## Compatibility and rule precedence

Automatic prepare/drop resolution uses the strict `automation` policy below.
Interactive choices occur only with explicit --interactive; unresolved automatic
workflow/header/date mappings fail. Explicit prepare --no-interactive preserves
CLI-only operation, and validate/batch/detect never ask questions.

Explicit profile > `auto` when ambiguity exists. Sheet precedence is `--sheet` > profile `source_sheet` > compatible layout selection. Guided runs ask only when this still leaves multiple source sheets. `output.sheet` never selects source scope. Row-removal rules apply only through `exclude_rows`, not `reconciliation`. `--reference` can re-order output headers if and only if its column set matches; no type checks. Reviewed YAML correction files use `corrections` items with `{profile, match, column, expected_old, new_value}`; a correction must match exactly one row and old value.

**2026-11-26 correction contracts:** replacements are revalidated for numeric/date/nonnegative/non_null constraints. Comma decimals require an explicit local numeric convention; ordinary numeric parsing permits properly grouped thousands but rejects ambiguous `8,75` and nonfinite values. Dayforce exclusion uses exact cost_center_code plus expect_label; bare code or wrong label blocks. Source hashes and external attestations are audit evidence, not source-owner certification. See [operations](../OPERATIONS.md) for configuration examples and [EP-0007](../exec-plans/active/EP-0007-manual-parsing-corrections.md) for unresolved contracts.

Configured `columns.allow_blank` fields also permit blanks in reconciliation: blank values are omitted from sums, selected `rows` still includes them, and `blank_rows` records their count when present. Output cells remain blank.


## Conditional source policies (2026-12-11)

- `automation.period.active_hours`: nonempty declared numeric/hour fields, supported
  by source_unique_week/latest_source_week/source_week_ending. Only dates with any
  nonzero configured hour participate; all-zero files fall back to every date.
  No output rows are removed. Invalid hours fail; provenance records the policy.
- `columns.allow_blank_when_inactive`: target column to distinct numeric/hour fields.
  Blank survives only when all parsed fields are exactly zero after corrections;
  missing/invalid/nonzero hours block. No replacement value is written.
- `dates[].if_present`: optional boolean; absent optional date fields skip the
  transform, while reconciliation still reports missing evidence.
- `table.end_before`: column plus exactly one equals label or numeric_only=true,
  and nonempty separate blank_columns trailer guards. Missing optional marker
  falls back to normal field validation; required=true makes it mandatory. Multiple
  markers or nonblank guard data at/after the marker fail. Bounds apply identically
  during inference and processing; skipped rows and marker evidence are audited.
  Numeric-only means the entire row has only that populated cell. check_sum=true
  enforces the detail sum with finite nonnegative tolerance (default 0.02); false
  records a monetary diagnostic without adding an hours-independent billing gate.
- `weekly_source.source_schema_status`: route-specific JZ status; defaults to the
  global source_schema_status. A confirmed weekly route never relaxes raw/staging
  mappings or their provisional gates.

[Source-policy tests](../../tests/test_source_policies.py) exercise retention and
unsafe variants. These are supported-layout contracts, not destination acceptance.


## Reno/Taiwan calendar contracts (2026-12-11)

Reno timecard.date_input=contiguous_week tries DMY/MDY/YMD on an entire header,
requiring one unique ordered seven-day mapping or a shorter week missing only
permitted weekend dates. Native dates are never swapped.
Repeated source dates and multiple headers fail; noncontiguous layouts are audited
as omitted. timecard.combine_sheets=true requires this mode. Automation
sheet_selection=calendar_week and period.strategy=reno_calendar must be paired;
they prefer the latest fully sourced Sunday–Saturday week across sheets. If none
exists they select the latest week missing only permitted weekend dates.
Explicit sheet/pattern restricts scope. An explicit week fixes the period.
Selected hours failure never falls back to older weeks.
Native numeric hours and decimal dot/comma text use decimal_separator=unique only
if a single interpretation exists. Mixed separators/ambiguous grouping fail.
Existing DMY/MDY/YMD/auto, decimal dot/comma and single-sheet routes remain available
with matching automation and combine_sheets disabled.

Tabular date_continuity requires date_continuity_column and accepts scope=source_span
and excluded_weekdays (distinct integers0..6, Monday0; never all seven). Missing
excluded weekdays are exempt; observed rows on those days remain validated and
retained. An explicit CLI week requests that window instead of observed min/max.
Default absent policy retains every calendar-day requirement. Taiwan embeds
period.strategy=none and excluded_weekdays=[6] under explicit user confirmation
of a rolling production export. No filler rows or zero hours are created.

See [ADR-0014](../decisions/ADR-0014-reno-and-taiwan-calendars.md) and
[calendar regressions](../../tests/test_reno_taiwan_calendar.py).
