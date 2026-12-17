# Process: Farmingdale open orders (`farmingdale`)

**[Post-prep comparison](../OPERATIONS.md#post-prep-comparisons)**
The weekly hours manual does not cover open orders. The console reports prepared detail rows. It makes no assumption about unique order keys or hours.

**Manual evidence:** User-provided step screenshots (`2. Open the downloaded file` / `3. Save the File once done`) and 48-column SAP open-orders CSV snippet (2026-12-03)  
**Configuration:** [`config/profiles/farmingdale.yaml`](../../config/profiles/farmingdale.yaml) (mirrored in `src/factoryprep/profiles/`)  
**Code:** [`src/factoryprep/pipelines/tabular.py`](../../src/factoryprep/pipelines/tabular.py)  
**Status:** implemented with synthetic + reference-CSV tests; not certified against a formal downstream destination template. **No BW integration.**

## Input identification

SAP open-orders CSV (or XLSX/XLSM/TSV) export for Farmingdale (`Plant` `3617`, `Shipping Point/Receiving Pt` `FAR1`), containing 48 columns including `Sales Order`, `Doc Date` (Col G), `Goods Issue Date` (Col H), `Profit Center` (Col AK), `Original Promise Date` (Col AL), and `New Target Ship Date` (Col AP).

**Current required shape:** `Sales Order`, `Doc Date`, `Goods Issue Date`, `Profit Center`, `Original Promise Date`, `New Target Ship Date`. Duplicate passthrough headers in the raw SAP export (`Description` at Col M and Col AG; `Status` at Col AB and `STATUS` at Col AM) are preserved positionally via `columns.allow_duplicate_headers: true`. Source files are read-only.

## Source procedure (manual-derived)

1. Open the downloaded file.
2. Delete the `Profit Center` column (Col AK; after deletion, `Original Promise Date` shifts to Col AK and `New Target Ship Date` shifts to Col AO).
3. Check all four date columns (Col G, H, AK, and AO) so dates are valid and properly formatted (for example, correcting 3-digit year typos such as `5/13/226` and `5/7/226` by adding `0` → `5/13/2026` and `5/7/2026`).
4. Save the file.

## Current Python implementation (code-derived)

- **Dropped column:** `Profit Center` is removed from the output (logged as `INFO: DROPPED_COLUMN`), leaving 47 columns in source order when given the 48-column reference layout.
- **Positional duplicate headers:** `columns.allow_duplicate_headers: true` and `output.preserve_source_headers: true` retain exact original header labels and positions for non-rule passthrough columns (`Description` twice, `Status`, `STATUS`). Duplicate required, dropped, or date columns still block with `DUPLICATE_HEADER`.
- **Date parsing & typo auto-correction:** `Doc Date`, `Goods Issue Date`, `Original Promise Date`, and `New Target Ship Date` parse as **MDY** and write as `MM/DD/YYYY` strings in the output CSV. `New Target Ship Date` permits blank cells (`columns.allow_blank`).
- **3-digit `2xx` year typo handling:** Each date rule enables `fix_3digit_year_2xx: true`, which expands strings matching `M/D/2xx` or `M-D-2xx` (such as `5/13/226` → `5/13/2026`) and records `WARNING: DATE_TYPO_CORRECTED` with row and column in the JSON quality report. Impossible dates (such as `2/30/226`) still fail with `FORMAT_MISMATCH`. Running with `--strict` blocks output when any `DATE_TYPO_CORRECTED` warning is emitted.
- **Automation & EXE drop:** Configured with `automation.sheet_selection: unique` and `automation.period: {strategy: none}` (open-orders export; no weekly period required), plus `detection.filename_patterns: ['farmingdale(?: .+)?', 'far dailyopenorders(?: .+)?']` (falling back to required-header layout matching). CSV input supports UTF-8, UTF-16 BOM, and Windows-1252 (`cp1252`) SAP/Excel exports. Bare file drops onto `factoryprep.exe` run unattended: clean exports publish immediately, while exports with `2xx` year typos emit `WARNING: DATE_TYPO_CORRECTED` and block under default `--strict` unless `--allow-warnings` is supplied.
- **Output:** `csv` (per user selection; note CSV does not embed Excel date types or AutoFilter dropdowns).

## Quality risks, unknowns and safeguards

- No formal downstream destination template/schema has been provided (TD-001).
- One manual screenshot displays column headers (`Workon...`, `Notes`, `Updated`, `Original`, `Item`) from a different table to illustrate Excel's date-hierarchy filter, whereas the written column letters (`AK` `Profit Center`, `G`, `H`, `AK`, `AO`) match the 48-column Farmingdale CSV after dropping `Profit Center`.
- Only `2xx` 3-digit years (`200`–`299` → `2000`–`2099`) are auto-corrected; other malformed dates block with `FORMAT_MISMATCH`.

## Operator command

```bash
uv run factoryprep prepare --profile farmingdale --input SOURCE.csv --output farmingdale_prepared.csv --report farmingdale_quality.json
```

Inspect `farmingdale_quality.json` for `issues` (including any `DATE_TYPO_CORRECTED` warnings), `status`, and row counts; **do not** use stale output from a failed run. `--strict` (default) treats all warnings as blocking; pass `--allow-warnings` when permitting audited `DATE_TYPO_CORRECTED` fixes.

A file drop saves the result and quality report beside the source under
`factoryprep/farmingdale/<run-date>_Unscoped_<run-id>/`.

## Automated regression evidence

Covered by `tests/test_farmingdale.py`, `tests/test_validation_matrix.py`, and `scripts/smoke_exe.py` (see [EP-0022](../exec-plans/active/EP-0022-farmingdale-load.md)). Real destination acceptance remains open under TD-001.

**Tracked debt:** TD-001. See [debt tracker](../exec-plans/tech-debt-tracker.md), [test strategy](../quality/TEST_STRATEGY.md).
