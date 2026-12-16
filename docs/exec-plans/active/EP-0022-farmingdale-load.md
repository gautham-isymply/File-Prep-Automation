# EP-0022 — Farmingdale open-orders load (`farmingdale`)

**State:** active; synthetic + standalone EXE tests pass; real-destination signoff open  
**Updated:** 2026-12-16\
**Linked debt:** TD-001  
**Owner:** unassigned

## Objective

Automate preparation of the Farmingdale SAP open-orders CSV export via `uv run factoryprep prepare --profile farmingdale --input SOURCE.csv --output farmingdale_prepared.csv --report farmingdale_quality.json` (and `validate` / `drop` / bare `factoryprep.exe` file drop). Drops `Profit Center`, validates and normalizes all four MDY date columns (`Doc Date`, `Goods Issue Date`, `Original Promise Date`, `New Target Ship Date` with blank cells allowed in `New Target Ship Date`), auto-corrects 3-digit `2xx` year typos (e.g., `5/13/226` → `5/13/2026`) with a logged `WARNING`, preserves all 47 remaining positional columns including duplicate headers (`Description` twice, `Status` and `STATUS`), and writes normalized `.csv`.

## Baseline and scope

FactoryPrep 0.1.0 with 11 existing profiles on `main` (`sgp`, `gbr`, `cbg_core`, `cbg_starline`, `ccb`, `reno`, `jz`, `dayforce_ccb`, `dayforce_non_ccb`, `taiwan`, `fagl`). In scope: `farmingdale` YAML profile (mirrored and embedded in `factoryprep.exe` with `automation` and `detection` rules), opt-in positional duplicate-passthrough header support, opt-in 3-digit `2xx` year typo correction with audit warning, runbook, standalone EXE smoke checks, and automated tests. Out of scope: SAP BW, email, Power BI, and Excel AutoFilter styling (output is `.csv` per operator choice).

## Current repository facts

- `src/factoryprep/pipelines/tabular.py` (`_header_mapping`, `prepare_tabular`) rejects any duplicate or `norm()`-colliding header with `DUPLICATE_HEADER` and stores row records keyed by column name in `Prepared.rows`.
- `src/factoryprep/io.py` (`write_prepared`, `_csv_value`) writes CSV rows by looking up `row.get(c)` for `c in prepared.columns` and formats dates with `m/d/yyyy` / `mm/dd/yyyy` as `%m/%d/%Y`.
- `src/factoryprep/transform.py` (`parse_date`) rejects 3-digit years such as `5/13/226` with `ValueError`.
- `src/factoryprep/automatic.py` (`infer_week`) requires every profile run unattended via `drop` or bare EXE file drop to declare `automation.period`.
- User-supplied reference CSV has 48 columns: `Profit Center` at Col AK (37), `Doc Date` at Col G (7), `Goods Issue Date` at Col H (8), `Original Promise Date` at Col AL (38, becomes Col AK after dropping `Profit Center`), `New Target Ship Date` at Col AP (42, becomes Col AO after dropping `Profit Center`), duplicate `Description` at Col M (13) and Col AG (33), and `Status` (Col AB) + `STATUS` (Col AM).

## Unknowns and human decisions

- **User-confirmed (2026-12-03):**
  1. Keep all 47 columns after dropping `Profit Center` with exact original positional headers (`Description` twice, `Status` and `STATUS`).
  2. Auto-correct 3-digit `2xx` year typos (such as `5/13/226` → `5/13/2026`) and log a warning.
  3. Output `.csv` format.
- **Unverified / open (TD-001):**
  - No formal downstream destination schema/template file was provided beyond the user's screenshots and raw CSV snippet.
  - Note: one screenshot in the manual instructions shows headers (`Workon...`, `Notes`, `Updated`, `Original`, `Item`) from a different table illustrating Excel's date-hierarchy filter (`5/13/226` vs `2026`/`2025`), while the written column letters (`AK` `Profit Center`, `G`, `H`, `AK`, `AO`) match the 48-column Farmingdale CSV after dropping `Profit Center`.

## Milestones / Progress

- [x] M1 — inspect user screenshots, reference CSV, and existing tabular/IO pipeline.
- [x] M2 — implement opt-in `allow_duplicate_headers` positional output and `fix_3digit_year_2xx` date typo warning/correction; add mirrored `farmingdale.yaml`.
- [x] M3 — add unit, matrix, and reference-CSV tests; update runbooks, profile contract, state, and execution log; run full test, docs, and lint checks.
- [x] M4 — merge `main` into `farmingdale`, add `automation`/`detection` policy (`period: {strategy: none}`), renumber ExecPlan from `EP-0011` to `EP-0020`, expand `scripts/smoke_exe.py`, and rebuild/verify standalone `factoryprep.exe`.
- [x] M5 — integrate Farmingdale with the Reno picker and profile-specific drop results folders.

## Step-by-step design

1. `src/factoryprep/models.py`: add optional `positional_rows: list[list[Any]] | None = None` to `Prepared` so callers with unique headers behave unchanged while positional duplicate headers write exact cell values per column index.
2. `src/factoryprep/config.py`: validate optional `columns.allow_duplicate_headers` (boolean) and `dates[].fix_3digit_year_2xx` (boolean) in `_validate_structure` and whitelist both keys in `_keys`.
3. `src/factoryprep/transform.py`: add `fix_three_digit_year(value)` that rewrites `(\d{1,2})([/-])(\d{1,2})\2(2\d{2})` to `20\4` when enabled and returns `(corrected_str, original_str)` when changed.
4. `src/factoryprep/pipelines/tabular.py`: when `columns.allow_duplicate_headers` is true, allow non-rule passthrough columns with repeated or `norm()`-colliding names to map to unique internal keys while tracking display labels and emitting `positional_rows` when output labels repeat; still reject duplicate rule/required/drop/date/numeric/alias/conditional-blank columns with `DUPLICATE_HEADER`. Apply `fix_3digit_year_2xx` before `parse_date` when declared on a date rule, logging `WARNING` `DATE_TYPO_CORRECTED` if `parse_date` succeeds.
5. `src/factoryprep/io.py` & `src/factoryprep/engine.py`: update `write_prepared` to iterate `prepared.positional_rows` when present (preserving multi-sheet support); update `_validate_reference` to handle duplicate headers when `allow_duplicate_headers` is enabled.
6. `config/profiles/farmingdale.yaml` and `src/factoryprep/profiles/farmingdale.yaml`: byte-identical YAML profile with `automation: {sheet_selection: unique, period: {strategy: none}}` and `detection.filename_patterns`.
7. `docs/processes/farmingdale.md`, `docs/processes/index.md`, `docs/design-docs/PROFILE_CONTRACT.md`, `docs/quality/REPORT_CONTRACT.md`, `docs/progress/CURRENT_STATE.md`, `docs/progress/EXECUTION_LOG.md`.
8. `tests/test_farmingdale.py`, `tests/test_profiles.py`, `tests/test_validation_matrix.py`, `tests/test_config_failures.py`, `scripts/smoke_exe.py`.

## Verification and acceptance

- `uv run pytest -q` passes with zero failures (including `test_farmingdale.py` covering the reference CSV structure, `Profit Center` drop, positional duplicate `Description` and `Status`/`STATUS`, blank `New Target Ship Date`, `5/13/226` / `5/7/226` auto-correction + `DATE_TYPO_CORRECTED` warning, `--strict` blocking warnings, `drop` unattended policy, and unrecoverable invalid dates like `2/30/226` still failing with `FORMAT_MISMATCH`).
- `uv run python scripts/check_docs.py` passes (all Markdown links, mirrored profiles, runbook index).
- `uv run ruff check src tests scripts/smoke_exe.py` passes cleanly.
- `scripts/build_exe.ps1` builds `dist/singlefile/factoryprep.exe` and passes `scripts/smoke_exe.py` including Farmingdale bare EXE drop and typo gate checks.

## Evidence / execution log

- 2026-12-03: Plan authored after inspecting user screenshots, 48-column CSV snippet, and existing tabular/IO modules.
- 2026-12-03: Implemented `Prepared.positional_rows`, `columns.allow_duplicate_headers`, `dates[].fix_3digit_year_2xx`, mirrored `farmingdale.yaml`, `docs/processes/farmingdale.md`, and `tests/test_farmingdale.py`. Full test suite: `607 passed, 3 skipped in 18.56s`; Ruff: PASS; `scripts/check_docs.py`: PASS (62 Markdown files / 11 profiles); sample 8-row reference CSV CLI run: `PREPARED` (47 columns, `Profit Center` removed, positional `Description` x2 and `Status`/`STATUS` preserved). Real destination template acceptance remains open under TD-001.
- 2026-12-14: Merged `main` into `farmingdale`, adapted config keys/automation/default-strict tests, renumbered plan to `EP-0020`, rebuilt `dist/singlefile/factoryprep.exe`, and verified with full pytest, docs, Ruff, and expanded standalone EXE smoke suite.
- 2026-12-16: Integrated `bdb0741` and verified Farmingdale CLI drops under `factoryprep/farmingdale/*_Unscoped_*`. Pytest **1006 passed, 15 skipped**. Documentation, Ruff, and the standalone smoke suite against `dist/farmingdale-integrated/factoryprep.exe` passed.

## Decisions

- 2026-12-03: Opt-in `columns.allow_duplicate_headers` and `dates[].fix_3digit_year_2xx` keep all existing profiles' strict duplicate-header and 4-digit/2-digit date rules untouched.
- 2026-12-14: Configured `automation.period: {strategy: none}` (open-orders export has no weekly reporting window) and retained `DATE_TYPO_CORRECTED` as a default-blocking `WARNING` (requiring `--allow-warnings` to publish typo-repaired exports).
- 2026-12-16: Renumbered Farmingdale to EP-0022 because the completed drop-folder plan already used EP-0020.

## Risks / rollback

- Positional duplicate headers could mask an unintended duplicate in a non-rule column if someone enables `allow_duplicate_headers: true` accidentally; mitigated by defaulting it to `false` and continuing to block duplicates on any required/drop/date/numeric/reconciliation column.
- Rollback is removing `farmingdale.yaml` and reverting the opt-in flags.

## Next step

Open PR from `farmingdale` into `main` and obtain formal downstream destination schema/template signoff under TD-001.
