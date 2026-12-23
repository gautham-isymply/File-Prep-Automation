# Process: SGP attendance (`sgp`)

**[Post-prep comparison](../OPERATIONS.md#post-prep-comparisons)**
Compare weekly NORM and OT for selected DAYFORCEUC1 codes. The console includes matched rows and blank counts. Blanks contribute no hours.

**Manual evidence:** `FactoryInsights_MANUAL_LOAD_Process.docx`, pages 1–3 (preparation on pp. 1–2; source reconciliation on p. 3)  
**Configuration:** [`config/profiles/sgp.yaml`](../../config/profiles/sgp.yaml) (mirrored in `src/factoryprep/profiles/`)  
**Code:** [`src/factoryprep/pipelines/tabular.py`](../../src/factoryprep/pipelines/tabular.py)  
**Status:** implemented and verified on the local attendance sample. Receiving schema and production certification remain open.

## Input identification

**Automatic drop (2026-12-11):** Attendance filename and layout select SGP,
including native read-only XLS. `automation.period.active_hours: [NORM, OT]`
uses nonzero-hour DATE values to infer one reporting week; zero/blank-only padding
is ignored only for inference. The local sample retains all 348 rows, including
49 Sunday padding rows. Invalid hours fail and identify the source field and row.
If every row is inactive,
all source dates must still identify one week. Positive hours spanning weeks fail.
Dayforce UC1 aliases DAYFORCEUC1. See [readiness](../quality/DROP_READINESS.md)
and `tests/test_source_policies.py`.

Attendance file, Excel; the manual depicts a `DATE` column and asks to save in Excel format.

**Current required shape:** `DATE`, `NORM`, `OT`. Select the appropriate workbook tab explicitly with `--sheet` if multiple tabs match. Source is read-only.

## Source procedure (manual-derived)

Change `DATE` display to `YYYYMMDD`; remove `SCHEDULED START TIME` and `SCHEDULED END TIME` when present. The manual later filters `DAYFORCEUC1` to 1000, 1025, 1050, 1075, 1300, 1320, 1330, 1340, 1350 to validate NORM and OT totals.

## Current Python implementation (code-derived)

**Updated 2026-11-26:** Requires DATE/NORM/OT, parses configured YMD dates and retains real Excel date cells displayed as `yyyymmdd`; removes only the two scheduled-time columns. Numeric hours reject negatives, nonfinite values and ambiguous decimal-comma text, while `allow_blank: [NORM, OT]` allows blank attendance cells on off/unworked days. With `--week-ending`, DAYFORCEUC1 reconciliation covers Sunday through Saturday. Without a week, weekly metrics are omitted with a warning; rows are retained. Reports include source hash, date range and a row-removal ledger.

**2026-12-14 reconciliation fix:** `code_in` matches the full numeric code from a
bare code or `code - label` text such as `1025 - Plugs`. The filter keeps the
original Dayforce cell values and all rows in the saved workbook. It applies to
both NORM and OT inside the requested Sunday–Saturday week.

**2026-12-16 validation:** A dash in NORM or OT blocks preparation. Numeric zero
and actual blanks retain their existing behavior. The two scheduled-time columns
are recognized by their normalized names, including title case.

**Output:** `xlsx`; source files are read-only. `--reference` validates destination column names/order only. See [EP-0007](../exec-plans/active/EP-0007-manual-parsing-corrections.md) and [profile contract](../design-docs/PROFILE_CONTRACT.md).

## Quality risks, unknowns and safeguards

Real source/target cell types and complete schema remain unverified. Diagnostic filters never trim source rows. Header references check names/order only.

The [2026-12-14 local audit](../quality/MANUAL_OUTPUT_AUDIT.md) verified all 348
saved rows and date displays. The corrected diagnostic matches 209 source rows
with 1,272 paid / 355 OT hours, closing TD-029 for the documented layout.
The rebuilt EXE reproduced that result in File Explorer and with closed stdin.
See the [desktop verification](../exec-plans/completed/EP-0024-sgp-drop.md).

## Operator command

In Explorer, drag the attendance file onto `factoryprep.exe`. The console shows
the selected sheet, inferred week ending, result paths, and the final
Enter-to-close prompt. The XLSX and quality JSON appear in a fresh
`factoryprep\sgp\<run-date>_WE-<week-ending>_<run-id>` folder beside the source.
An ambiguous week or malformed period evidence stops the drop during preflight.
Once preparation starts, a quality-gate failure writes the JSON without a new XLSX.

```powershell
uv run factoryprep drop 'Attendance 23 - 29 Nov 2026.xls'
```

To prepare a specific week explicitly:

```bash
uv run factoryprep prepare --profile sgp --input SOURCE.xlsx --week-ending 2026-03-14 --output sgp_prepared.xlsx --report sgp_quality.json
```

Inspect `sgp_quality.json` for `issues`, `status`, row counts and `diagnostics`; **do not** use stale output from a failed run. Warnings block by default. See the [quality gate](../design-docs/QUALITY_GATES.md) for explicit exceptions, overwrite protection and failure handling.

## Automated regression evidence

The [test matrix](../quality/TEST_STRATEGY.md) maps shared file/config guards, per-field failures and profile operations to executable synthetic tests. Malformed supported config structures fail before source parsing; CSV delimiter fallback and damaged Excel-container handling are shared input guards. 2026-11-26 corrections are covered by `tests/test_manual_corrections.py`; these are synthetic fixtures. Real-source certification remains open.

## Certification test (not yet evidenced)

A real attendance workbook yields exactly expected source rows minus only the two optional scheduled-time columns; DATE display and NORM/OT totals match manually prepared output; wrong/ambiguous headers and negative hours error.

**Tracked debt:** TD-001, TD-015. See [debt tracker](../exec-plans/tech-debt-tracker.md), [test strategy](../quality/TEST_STRATEGY.md), [source evidence](../references/MANUAL_EVIDENCE.md).

**2026-11-30 reconciliation fix:** Configured `allow_blank` hours remain blank in output and are omitted from diagnostic sums. Metrics retain the selected-row count and add `blank_rows` when blanks are present; an all-blank metric sums to 0 without filling source/output cells. Other invalid values still block.
