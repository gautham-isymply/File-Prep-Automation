# EP-0021 — ANA open-orders load (`ana`)

**State:** active; synthetic + standalone EXE tests pass; real-destination signoff open  
**Updated:** 2026-12-15  
**Linked debt:** TD-001  
**Owner:** unassigned

## Objective

Automate preparation of the ANA SAP open-orders CSV export via `uv run factoryprep prepare --profile ana --input SOURCE.csv --output ana_prepared.csv --report ana_quality.json` (and `validate` / `drop` / bare `factoryprep.exe` file drop). Drops `Profit Center` (`Col AF`), validates and normalizes all five MDY date columns (`Created On`, `Goods Issue Date`, `Commit Date`, `Updated Date`, `Original Updated Date` with blanks allowed in `Commit Date`, `Updated Date`, and `Original Updated Date`), auto-corrects 3-digit `2xx` year typos (e.g., `5/13/226` → `5/13/2026`) with `WARNING: DATE_TYPO_CORRECTED`, clears exact `'...'` and `'***'` cell values in `Notes` (`Col R`) to blank with `INFO: CLEARED_PLACEHOLDER_VALUE` while keeping all rows and non-placeholder notes, preserves all 31 remaining positional columns including duplicate `Description` (`Col E` and `Col X`), and writes UTF-8-SIG `.csv`.

## Baseline and scope

FactoryPrep 0.1.0 with 12 existing profiles on `farmingdale` (`sgp`, `gbr`, `cbg_core`, `cbg_starline`, `ccb`, `reno`, `jz`, `dayforce_ccb`, `dayforce_non_ccb`, `taiwan`, `fagl`, `farmingdale`). In scope: tabular `clear_values` rule support (`config.py` + `tabular.py`), mirrored `ana.yaml` profile (embedded in `factoryprep.exe` with `automation` and `detection` rules), runbook, standalone EXE smoke checks, and automated tests. Out of scope: SAP BW, email, Power BI, and Excel AutoFilter styling (output is `.csv`).

## Current repository facts

- Real user export (`ANA-DailyOpenOrders_(7).csv`, `cp1252`) contains 32 columns: `Description` at Col E (5) and Col X (24), `Created On` (Col M / 13), `Goods Issue Date` (Col N / 14), `Commit Date` (Col O / 15), `Notes` (Col R / 18), `Updated Date` (Col S / 19), `Original Updated Date` (Col T / 20), and `Profit Center` (Col AF / 32).
- `farmingdale` already establishes `allow_duplicate_headers`, `fix_3digit_year_2xx`, `cp1252` CSV input, `automation.period: {strategy: none}`, and positional CSV output.
- Before this change, `tabular.py` had no cell-value clearing rule for exact placeholder tokens like `'...'` and `'***'` in text columns such as `Notes`.

## Human decisions

- **User-confirmed (2026-12-15):**
  1. Target current branch `farmingdale` (alongside Farmingdale updates prior to PR into `main`).
  2. In `Notes` (`Col R`), clear only the cell value to blank (keep the order row), matching exact trimmed `'...'` or `'***'` only (preserving real annotations like `'****MOVE INTO FEB****'` and `'***CZ-00214 / RZ-00045 / RZ-00046'`), logging `INFO` so clean exports succeed unattended under default `strict=True`.
  3. Permit blank cells in `Commit Date`, `Updated Date`, and `Original Updated Date`; require non-blank MDY dates in `Created On` and `Goods Issue Date`.

## Milestones / Progress

- [x] M1 — inspect ANA procedure screenshots, real CSV (`ANA-DailyOpenOrders_(7).csv`), and resolve rule ambiguities with user.
- [x] M2 — implement `clear_values` config schema validation and tabular `INFO: CLEARED_PLACEHOLDER_VALUE` processing; add mirrored `ana.yaml`.
- [x] M3 — add `tests/test_ana.py`, update `test_profiles.py` / `test_validation_matrix.py`, update process/contract/plan docs, and expand `scripts/smoke_exe.py`.
- [x] M4 — rebuild standalone `dist/singlefile/factoryprep.exe` and verify all tests, docs checks, lint, and EXE smoke suite.

## Risks / rollback

- Enabling `clear_values` on non-text columns accidentally is mitigated by restricting `clear_values` to `processor: tabular`, validating non-empty unique strings in `config.py`, and running placeholder clearing before standard `is_blank` / `NULL_VALUE` validation so non-nullable columns cannot silently become blank.
- Rollback is removing `ana.yaml` and reverting `clear_values`.

## Next step

Rebuild `factoryprep.exe`, run full pytest/check_docs/ruff/smoke verification, update `CURRENT_STATE.md` and `EXECUTION_LOG.md`, and push `farmingdale` for PR into `main`.
