# Process: JZ-BUS and JZ-DAT (`jz`)

**[Post-prep comparison](../OPERATIONS.md#post-prep-comparisons)**
Review the five Sunday rows by plant and profit center. Compare the combined paid and OT totals for plants 3618 and 3614. The comparison consumes the mapped template fields and never splits raw HC hours.

**Manual evidence:** `FactoryInsights_MANUAL_LOAD_Process.docx`, pages 29–31 (preparation pp. 29–30)  
**Configuration:** [`config/profiles/jz.yaml`](../../config/profiles/jz.yaml) (mirrored in `src/factoryprep/profiles/`)  
**Code:** [`src/factoryprep/pipelines/jz.py`](../../src/factoryprep/pipelines/jz.py)  
**Status:** received 2026 weekly matrix, normalized staging and approved custom
raw-cell extraction supported. Local template comparison passed; certification
remains provisional. **No BW integration.**

**2026-12-01 template verification:** user designated `Invoiced 2024 Wrk Hrs.xlsx`.
Its `2026 WE(02-28)-2026 wk8` tab matches all ten week 8 source hours exactly:
Paid Hours is direct hours alone; OT is copied separately. Generated A1:H6 values
and types match all 48 template cells; all 40 data-cell formats match. See
[review evidence](../quality/JZ_WK46_REVIEW.md) and
[EP-0010](../exec-plans/completed/EP-0010-jz-template.md).

## Input identification

**Automatic drop (2026-12-11):** Filename year/WK plus the reviewed 2026 matrix
and calendar select Saturday and the unique source week column. Route-specific
`weekly_source.source_schema_status: confirmed` records the existing user-designated
template contract from EP-0010. It does not certify downstream loading. Unknown raw
and normalized staging routes retain global provisional gates. Wrong year, labels,
duplicate/missing weeks and invalid hours remain blocking. No HC split is inferred.
See [readiness](../quality/DROP_READINESS.md).

“Labour in Plant Support” workbook; manual explicitly mentions HC column invoice hours and Direct Hours (Starline/Cables/Fibra/Connectors/Servertech).

**Weekly source:** exact tab `Markup Calc - Payroll In 2026`; `A6=Invoiced 2026`,
row 7 week numbers, direct rows 9/13/17/21/25 with their OT rows immediately below.
Require explicit Saturday `--week-ending`; select the unique matching week column.
Calendar anchor: week 8 starts Sunday 2026-02-22, as in both manual and template.
Week 46 is 2026-11-15 through 2026-11-21. Other source years require a reviewed
profile change; no ISO numbering or latest-week inference. HC is headcount here.

**Staging alternative:** `Category`, `Paid Hours`, `OT Hours`. Use `--sheet` when
multiple staging tabs match. Sources are read-only; auto detection recognizes the
configured 2026 weekly matrix as well as staging. Explicit `--profile jz` remains
available; it never relaxes the mapping/year/week checks.

## Source procedure (manual-derived)

Populate Paid Hours Template with five category rows. Direct Hours (Starline)→BUSWAY; Cables→COP; Fibra→FIB; Connectors→RAC; Servertech→DAT. Use Sunday date for that week; screenshot uses BUS plant 3618 and DAT plant 3614, Santa Teresa, company 3600.

## Current Python implementation (code-derived)

**Updated 2026-11-26:** Bundled `source_mode: staging` retains the normalized Category/Paid Hours/OT Hours route and provisional warning. A custom `source_mode: raw_cells` can extract an explicitly approved `raw_source` sheet, week-ending cell and five category label/paid/OT cell triples. All mapped addresses must be distinct, labels must match, and the source week must equal the requested Saturday. Raw extraction records source-cell provenance and mapping approval, then applies the existing five-category plant/profit-center mapping. No raw HC locations or Paid/OT split are shipped or guessed.

**Output:** `xlsx`; source files are read-only. `--reference` validates destination column names/order only. See [EP-0007](../exec-plans/active/EP-0007-manual-parsing-corrections.md) and [profile contract](../design-docs/PROFILE_CONTRACT.md).

## Quality risks, unknowns and safeguards

The optional `weekly_source` configuration validates exact sheet/year/week/category
labels and rejects missing/duplicate weeks, duplicate categories, wrong OT labels,
blank, error and negative hours. Paid and OT remain separate. Provenance records
source cells, selected week, anchor and source hash. The template determines numeric
plant/company codes, full segment-specific plant names and `Profitcenter` spelling.
Output dates are real Excel dates displayed `yyyy\-mm\-dd;@`.
TD-003 remains in progress for sanitized fixtures and operational acceptance.
Only raw/staging provisional warnings remain by default; the reviewed 2026 weekly route uses its confirmed contract and needs no warning exception. `--reference`
requires a single-sheet workbook; the supplied multi-tab template was compared
programmatically against its explicit JZ tab instead.

## Operator command

```bash
uv run factoryprep prepare --profile jz --input "data/Labor  In Plant Support 2026 WK 46.xlsx" --week-ending 2026-11-21 --output data/jz-review/jz_week46_prepared.xlsx --report data/jz-review/jz_week46_quality.json
```

Inspect `jz_quality.json` for `issues`, `status`, row counts and `diagnostics`; **do not** use stale output from a failed run. Warnings block by default. See the [quality gate](../design-docs/QUALITY_GATES.md) for explicit exceptions, overwrite protection and failure handling.

## Automated regression evidence

The [test matrix](../quality/TEST_STRATEGY.md) maps shared file/config guards, per-field failures and profile operations to executable synthetic tests. Malformed supported config structures fail before source parsing; CSV delimiter fallback and damaged Excel-container handling are shared input guards. 2026-11-26 corrections are covered by `tests/test_manual_corrections.py`; these are synthetic fixtures. Real-source certification remains open.

## Certification test (not yet evidenced)

Local raw week 8 reproduction passed against the user-designated template;
week 46 prepared five rows with Paid 18717.99 and OT 69.00 dated 2026-11-15.
This does not certify receiving-system behavior. A sanitized regression fixture
and operational acceptance remain open. Automated matrix guards are in
`tests/test_jz_weekly.py`; no private source is committed.

**Tracked debt:** TD-001, TD-003. See [debt tracker](../exec-plans/tech-debt-tracker.md), [test strategy](../quality/TEST_STRATEGY.md), [source evidence](../references/MANUAL_EVIDENCE.md).
