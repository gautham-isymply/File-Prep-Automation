# EP-0012 — CBG validation values in the generated workbook

**State:** completed
**Updated:** 2026-12-07
**Linked debt:** TD-019/021/022 remain external contract work
**Owner:** unassigned

## Objective

Operators preparing either CBG component can read its existing pivot-equivalent
source totals and limitations on a `Validation` tab in the generated XLSX.
Use the existing `factoryprep prepare` commands with a requested Saturday week.

## Baseline and scope

Before this change, the eleven-profile application wrote CBG totals only to JSON.
Core/SSI stay separate outputs; no BW/destination comparison or source mutation.
Native Excel PivotTable controls are a separate capability from saved summaries.

## Current repository facts

`pipelines/tabular.py:_calculate_metrics` owns filters, weekly selection, numeric
validation and totals. `engine.py` gates output; `io.py:write_prepared` now accepts
supporting sheets. Bundled Core has unconfirmed departments and no weekly date mapping.
Bundled SSI expects CHARGECODE; received samples use Charge Code. Inspected
file-specific example profiles preserve those distinctions.

## Unknowns and human decisions

Recurring department/date/header contracts remain unapproved. Do not infer them.
The user explicitly selected a generated validation summary on 2026-12-07.
Missing calculations must be blank and
marked unavailable, never represented as healthy zeros.

## Milestones / Progress

- [x] M1 — inspect source rules, process docs and existing sample evidence.
- [x] M2 — add optional supporting-sheet writing and CBG validation projection.
- [x] M3 — verify saved sheets, gates, filters, missing checks and source hashes;
  update process/profile/state documentation and run required repository checks.

## Step-by-step design

1. Add `output.validation_sheet` boolean, XLSX-only, default false. Enable in
   both mirrored CBG profiles and inspected example configurations.
   Optional reconciliation `label` provides readable sheet labels while preserving
   JSON metric names. Filter descriptions use readable operator/value lists.
2. Project the existing report metrics into a supporting `Prepared` sheet in
   `validation.py`; include exact filter definitions, scope, period, provenance,
   issue details, and snapshot limitations. Do not recompute business totals.
3. Extend the generic writer with explicitly supplied additional sheets. Keep
   the detail tab first and unchanged; preserve atomic publication/quality gates.
4. Test with synthetic scoped Core/SSI fixtures, missing fields/week, true zeros,
   strict/error/validate-only gates, opt-out and non-CBG output preservation.

## Verification and acceptance

Run targeted CBG tests then `uv run --offline pytest -q`,
`uv run --offline python scripts/check_docs.py`, and
`uv run --offline ruff check src tests`, using local UV_CACHE_DIR. Inspect saved
sheet names, numeric values/types, filters and statuses; compare source hashes.
Engineering acceptance does not certify Excel UI or production contracts.

## Evidence / execution log

- 2026-12-07: inspected docs, profiles, metrics, IO/engine and prior CBG evidence.
  Working tree was clean. No workbook generated or modified yet.
- 2026-12-07: 14 synthetic summary tests cover scoped Core/SSI totals, provisional
  unscoped Core, absent week/columns versus true zero, detail preservation,
  strict/error/validate-only gates, opt-out, malformed configuration and non-CBG
  preservation. One additional shared config test rejects non-text metric labels.
- Regenerated inspected 2026-11-21 source using updated example profiles. Core:
  272 rows, 2617.47 REG / 67.15 OT, provisional. SSI: 8 rows, 112.82 straight /
  0.31 OT. Independent saved comparison against previous outputs: 3822 Core +
  198 SSI cells including headers unchanged in value/type/number format. Summary
  values/counts match JSON; source hash remains
  `8fe792a9ea760fcde4fa972fc4ab9a794d5a25c625c7aac5da6ba822a013226f`.
  Evidence: ignored `data/cbg_20261207_validation/saved_summary_verification.json`.
- Artifact Tool import/inspection/render visually verified both new Validation
  views. Initial dependency junction creation failed with access denied; public
  package resolution directly from the bundled runtime succeeded. No Excel UI
  test, native PivotTable, EXE build or production acceptance was claimed.
- Required checks (local UV_CACHE_DIR): `uv run --offline pytest -q` ->
  631 passed, 2 skipped in 26.58s; `uv run --offline ruff check src tests` ->
  All checks passed; `uv run --offline python scripts/check_docs.py` ->
  PASS, 65 Markdown files / 11 mirrored profiles. All exit 0.

## Decisions

- 2026-12-07: reuse existing calculated metrics to avoid a second interpretation
  of filters. Additional sheets use the repository's existing openpyxl writer.
  Saved summaries must explicitly state that detail edits require regeneration.

## Risks / rollback

An additional tab changes packaging; imports must select the original detail
tab. Set `output.validation_sheet: false` in a custom profile for old packaging.
Source remains read-only; errors/strict warnings still prevent publication.

## Next step

Engineering complete. Recurring CBG source/filter/schema acceptance remains under
EP-0001 and TD-019/021/022/023; do not infer approval from the summary feature.
