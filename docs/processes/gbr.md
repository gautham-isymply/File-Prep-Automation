# Process: GBR WorkSegments (`gbr`)

**[Post-prep comparison](../OPERATIONS.md#post-prep-comparisons)**
Compare weekly REGHOURS and combined O1HOURS + O2HOURS after the department and leave filters. The console also shows each OT component.

**Manual evidence:** `FactoryInsights_MANUAL_LOAD_Process.docx`, pages 5–11 (preparation on pp. 5–9; reconciliation pp. 10–11)  
**Configuration:** [`config/profiles/gbr.yaml`](../../config/profiles/gbr.yaml) (mirrored in `src/factoryprep/profiles/`)  
**Code:** [`src/factoryprep/pipelines/tabular.py`](../../src/factoryprep/pipelines/tabular.py)  
**Status:** implemented with synthetic tests; not certified on real sources. **No BW integration.**

## Input identification

**Automatic drop (2026-12-11):** WorkSegments filename and headers select GBR;
DMY DATEIN infers a unique Sunday–Saturday window. Config permits blank DATEOUT
only if parsed REGHOURS/O1HOURS/O2HOURS are all exactly zero, rechecked after
corrections. Both actual inactive rows are retained with blank clock-out unchanged
and INFO audit records. Nonzero, invalid or missing hours block; no replacement
date is invented. See [readiness](../quality/DROP_READINESS.md) and
`tests/test_source_policies.py`.

WorkSegments workbook from GBR reporting contact. Source includes `DATEIN`, `DATEOUT`, `REGHOURS`, `O1HOURS`, `O2HOURS`.

**Current required shape:** `DATEIN`, `DATEOUT`, `REGHOURS`, `O1HOURS`, `O2HOURS`. Select the appropriate workbook tab explicitly with `--sheet` if multiple tabs match. Source is read-only.

## Source procedure (manual-derived)

Convert `DATEIN` and `DATEOUT` using DMY source convention, display `YYYYMMDD`; convert `REGHOURS`, `O1HOURS`, `O2HOURS` from Excel time to decimal hours with ×24, then paste values. For reconciliation, filter `DEPARTMENT` codes 1000/1025/1050/1075/1300/1320/1330/1340/1350 and exclude job descriptions PTO, PARENTAL LEAVE, UNPAID TIME; paid = REG, OT = O1 + O2.

## Current Python implementation (code-derived)

**Updated 2026-11-26:** DATEIN/DATEOUT use DMY and `yyyymmdd` display. Each time field has `hours_encoding`: `cell_format` (default), `excel_days`, or `decimal_hours`. Cell-format mode converts explicit Excel/clock durations; unformatted fractions block with `AMBIGUOUS_TIME_FRACTION` rather than assuming ×24. Declare reviewed units in a custom profile for such values. Weekly department/leave-code diagnostic totals require `--week-ending`; no leave-code rows are removed.

**Output:** `xlsx`; source files are read-only. `--reference` validates destination column names/order only. See [EP-0007](../exec-plans/active/EP-0007-manual-parsing-corrections.md) and [profile contract](../design-docs/PROFILE_CONTRACT.md).

**2026-11-27 output contract:** preserve trimmed source header labels (including
`<DATEIN>` / `<REGHOURS>`) and incoming column order. Canonical aliases still drive
transforms and diagnostic filters; bracketed department/job-description fields
are recognized. Dates remain Excel date cells with `yyyymmdd` display; REG/O1/O2
remain numeric with `0.00` display, without rounding stored values. Other fields
and all usable data rows remain; leave/department/week filters only affect totals.
The sheet is named `GBR` by current configuration; its title and other cosmetic
details are not confirmed by a destination template. A reference must match the
emitted source labels, including brackets.

Manual image12 supports two-decimal display (7:19 → 7.32, 0:01 → 0.02).
Image13 includes `#VALUE!` and cannot define correct expected values. P111 also
reverses a formula direction; the stated duration ×24 rule governs, not that typo.
Full real-output acceptance remains open in
[EP-0009](../exec-plans/active/EP-0009-gbr-output-contract.md).

`tests/test_gbr_output.py` checks saved CSV/XLSX conversions, every fixture cell,
types/formats/header order, independently derived weekly totals, retained excluded
rows, source hashes, explicit-decimal reprocessing and blocking failures. Reproduce
a clearly synthetic example with `uv run python scripts/example_gbr.py`; results
are under `data/gbr-review/synthetic/` and are not real source certification.

## Quality risks, unknowns and safeguards

Raw duration versus already-decimal units remain unverified (TD-004). Never apply excel_days to a prepared decimal-hours export. Explicit unit choices are trusted profile contracts; native duration cells and clock text still carry their duration meaning. Destination schema remains uncertified.

## Operator command

```bash
uv run factoryprep prepare --profile gbr --input SOURCE.xlsx --week-ending 2026-03-14 --output gbr_prepared.xlsx --report gbr_quality.json
```

Inspect `gbr_quality.json` for `issues`, `status`, row counts and `diagnostics`; **do not** use stale output from a failed run. Warnings block by default. See the [quality gate](../design-docs/QUALITY_GATES.md) for explicit exceptions, overwrite protection and failure handling.

## Automated regression evidence

The [test matrix](../quality/TEST_STRATEGY.md) maps shared file/config guards, per-field failures and profile operations to executable synthetic tests. Malformed supported config structures fail before source parsing; CSV delimiter fallback and damaged Excel-container handling are shared input guards. 2026-11-26 corrections are covered by `tests/test_manual_corrections.py`; these are synthetic fixtures. Real-source certification remains open.

## Certification test (not yet evidenced)

Use a source with real Excel time formats, text clock values and already-decimal values, independently reconcile REG and O1+O2, and verify DMY dates, target columns and no lost rows.

**Tracked debt:** TD-001, TD-004. See [debt tracker](../exec-plans/tech-debt-tracker.md), [test strategy](../quality/TEST_STRATEGY.md), [source evidence](../references/MANUAL_EVIDENCE.md).
