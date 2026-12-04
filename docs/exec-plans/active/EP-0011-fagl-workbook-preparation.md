# EP-0011 — Prepare a monthly three-company FAGL workbook

**State:** active; implemented and locally verified, operational acceptance open

**Updated:** 2026-12-04

**Linked debt:** TD-024

**Owner:** unassigned

## Objective

An operator supplies three company exports and an explicit reporting month,
then creates a new `FAGL_MM_RECON.XLSX` with ordered tabs `3600`, `5600`, `7600`
and a JSON quality report. Rebuild all three tabs on every run. Changing inputs
means changing manifest paths and rerunning; never edit the source workbooks.

Implemented interface:

```powershell
uv run factoryprep prepare-fagl --manifest config/fagl-run.yaml --year-month 202611 --output data/fagl_output/FAGL_MM_RECON.XLSX
```

The manifest explicitly maps company codes to paths and source sheet names.
Its example will use `data/FAGL/input/{company}.XLSX`, sheet `Sheet1`, and will
explain path resolution. `FAGL_MM_RECON.XLSX` is a reference, never an input export.

## Baseline and scope

Initially planning-only; user authorized implementation with "lets start" on
2026-12-04. Prepare the local file for the documented handoff;
SAP extraction, BW/ADSO/DTP operations, Teams/SharePoint, email and PBI remain
outside scope. The manual's loading instructions explain why separate company
tabs matter, but do not authorize those operations.

The reference is the user-supplied `Help Document - Load Inventory - ECC
Extract.docx` in Downloads, section **Extract and Load FAGL_MM_RECON data**,
Steps 1–7, especially Step 7. Step 8 is downstream loading context only.
Paragraph indices 135–174 and embedded images 34–35 locate the inspected content;
these are XML indices, not page numbers. Other inventory flows are excluded.

## Current repository facts

### Manual facts

- Company codes are 3600, 5600 and 7600. Export fiscal year/posting period are
  selected externally for the required prior month.
- Remove the two yellow total/subtotal row classes using column A.
- Retain, in order: `G/L Account`, `Plant`, `Valuation Class`, `Material`,
  `Currency`, `Material Stock`, `Profit Center`.
- Place data in each company tab and add `Year Month` and `Company Code`.
- Display `Material Stock` as Number, no thousands separator, two decimal places.

### Observed sample facts

Files are under ignored local `data/FAGL/input/` (FAGL, not FEGL). Each company
file contains raw `Sheet1` (17 columns) and a cleaned `Sheet2` (7 columns).
The prepared reference has three ordered company tabs and nine columns:
`Year Month`, `Company Code`, followed by the seven retained source fields.
All reference rows use numeric `202611` and numeric company code; source
identifiers remain strings. `Material Stock` is numeric.

| Company | Raw detail + summary rows | Summary rows removed | Prepared detail rows | Detail Material Stock sum | Currency |
|---|---:|---:|---:|---:|---|
| 3600 | 16838 | 5 | 16833 | 200183488.06 | USD |
| 5600 | 669 | 4 | 665 | 6158982.24 | EUR |
| 7600 | 8228 | 4 | 8224 | 1375050969 | TWD |

Column-A solid fills use custom indexed palette entries 43 (`00FFFF99`, light
yellow) and 13 (`00FFFF00`, yellow). These indices must be resolved through
each workbook's palette, not assumed to be universal Excel colors.

Removed raw worksheet rows: 3600 = 7307, 11384, 13836, 16838, 16839;
5600 = 42, 65, 669, 670; 7600 = 4101, 7491, 8228, 8229.
Removing those rows and projecting the seven fields matches every cleaned
`Sheet2` value in source order. Every cleaned row matches reference columns C:I.
Each company detail sum also matches its raw grand-total Material Stock value.
Do not sum different currencies into a combined financial total.

All reference Material Stock data cells use `General`; only their headers have
`0.00`. This is a reference formatting discrepancy, not permission to change
amounts. Implement the manual's `0.00` data-cell format and document that expected
difference in comparison evidence. The downstream note about 7600 values being
divided by 100 in the database does not specify any file-preparation scaling.
The sample retains the full TWD amounts.

### Pre-implementation baseline (historical)

- `engine.run()` accepts one source and selects one prepared sheet.
- `models.Prepared` and `io.write_prepared()` represent/write one output sheet.
- `io.read_reference_columns()` rejects an unspecified multi-sheet reference.
- CLI batch/drop process files separately; they do not consolidate a workbook.
- `io.read_book()` retains static cell fills but not the workbook palette.
- Ten existing profiles are unrelated hours workflows. No FAGL flow exists.

## Unknowns and human decisions

**Confirmed by user on 2026-12-04:** rebuild all three company tabs for each run;
require explicit YYYYMM rather than calculating it from today's date.

Remaining acceptance evidence and supported-scope limits:

- Current operational choice: caller-selected output path and explicit manifest
  paths. Verified sample uses a separate `data/fagl_output/` directory and the
  manual filename. User can refine save/input conventions without source edits.
- Whether exports beyond this observed 17-column layout are required initially.
  Initial contract should support the inspected layout and reject ambiguity.
- Whether custom fiscal calendars require an explicit extraction attestation.
  YYYYMM is operator-supplied metadata; raw samples cannot independently prove it.
- Real receiving schema/operational acceptance and sanitized fixture approval.
  Local comparison alone must not be described as production certification.

No inference from plant to company, no automatic selection of a cleaned sheet,
no blind duplicate removal, and no unsupported period inference.

## Milestones / Progress

- [x] M1 — Read relevant manual section; inspect raw/cleaned/reference sheets;
  compare values and totals without changing sources; record user decisions.
- [x] M2 — Use explicit save/input paths and write FAGL process contract,
  mirrored profile, manifest contract and an ADR for multi-source orchestration.
- [x] M3 — Implement guarded extraction, consolidation and reporting with tests.
- [x] M4 — Compare supplied files end to end, run required checks, update docs.
- [ ] M5 — Obtain sanitized fixture and receiving-schema/operational acceptance
  evidence; close only acceptance actually demonstrated.

## Step-by-step design

1. Add `docs/processes/fagl.md`, index entry, `config/profiles/fagl.yaml` and
   identical `src/factoryprep/profiles/fagl.yaml`. Declare required source fields,
   explicit `exclude_rows` rules for summary rows, output columns/order, company
   set, palette-resolved colors and `0.00` format. Record supported layout and
   period limitations. No deletion hidden in a reconciliation filter.
2. Add a narrowly scoped manifest loader in `config.py`: exactly one source per
   required company, explicit sheet, deterministic manifest-relative paths,
   unsupported/duplicate companies and same-file aliases rejected. Require valid
   six-digit YYYYMM with month 01–12. Never infer company from filename alone.
3. Extend source metadata in `models.py`/`io.py` to retain resolved fill colors,
   including custom indexed palettes. Preserve existing hours processing. Unknown
   theme/indexed color cases that affect classification must fail for review.
4. Add `pipelines/fagl.py` to validate the declared raw sheet/header, identify
   totals using approved fill plus summary-row structure, project detail fields
   and preserve order, values, identifier strings, negatives, zeroes and duplicates.
   Flag yellow detail rows, uncolored apparent totals, unexpected headers, Excel
   errors, formulas without trustworthy values, or invalid stock values instead
   of silently losing or inventing data. Define required/optional identifier
   blanks from evidence before enforcing them. Audit every exclusion by source,
   sheet, row, resolved color and reason. Reconcile detail against summary controls
   by currency/GL where supported, without adding subtotal and grand total twice.
5. Add dedicated orchestration in `fagl.py` and thin `prepare-fagl` CLI wiring.
   Reuse shared validation/report primitives; do not force consolidation through
   sequential batch or put business parsing in the CLI. Use an explicit manifest
   as `RunReport.input_path`, and additive per-input/per-sheet diagnostics for
   hashes, row counts, metadata and totals. Preserve existing report fields and
   one-file behavior. Define validate-only and strict semantics consistently.
6. Add an explicit multi-sheet writer in `io.py`, accepting ordered `Prepared`
   sheets. Write all three to a temporary candidate and publish only when every
   source passes. A failure leaves any previous successful workbook intact, with
   a clear failure report. Guard output/report/temporary paths against every
   source, reference and manifest, including case-insensitive Windows aliases.
   Require a fresh target or explicit overwrite option for an existing target.
7. Compare the reference by company sheet, exact header/order, row order, values
   and cell types. Do not reuse the current single-sheet header-only reference
   check as evidence of complete equivalence. Check `0.00` formatting separately
   and explicitly record the known reference difference.
8. Add focused `tests/test_fagl.py` plus CLI/I/O regressions. Update operations,
   architecture, module/profile/report contracts, manual evidence map, state,
   execution log and TD-024 as each milestone is actually evidenced. Rebuild the
   EXE only if requested; no build is part of this planning task.

## Verification and acceptance

- Synthetic multi-company fixtures: both yellow shades with custom palette and
  RGB equivalents, retained ordinary detail, zero/negative/fractional values,
  identifier leading zeros, duplicate retention and deterministic ordering.
- Failure cases: missing/duplicate company, missing/ambiguous source sheet or
  header, invalid month, malformed data/formula, suspect summary classification,
  currency mismatch, output alias, failed company and existing-output survival.
- Supplied sample: explicit month 202611 produces exactly 16833 / 665 / 8224
  rows and nine ordered columns in tabs 3600 / 5600 / 7600. All values/types must
  match the reference; Material Stock format intentionally becomes `0.00`.
- Independent totals match the table above and raw grand totals. No 7600 scaling,
  no cross-currency grand total. Hash every input/reference before and after.
- Changing manifest paths/month rebuilds all tabs and all metadata together;
  missing one company never publishes a partial workbook.
- Before handoff: `uv run pytest -q`, `uv run python scripts/check_docs.py`,
  `uv run ruff check src tests`; report actual exit/results. Sanitized regression
  fixtures only in git; keep real workbooks and confidential row data ignored.

## Evidence / execution log

2026-12-04 — Read-only DOCX XML/image inspection and local Python/openpyxl
inspection of four supplied XLSX files. Full seven-column value comparisons and
Decimal totals passed after resolving indexed yellow fills. An initial RGB-only
diagnostic excluded zero rows; palette inspection resolved this without a source
change. Source/reference SHA-256 comparisons were unchanged after the inspection.
Manual screenshots extracted to ignored `data/fagl_review/` for visual review.
This initial planning inspection produced no prepared output or runtime changes.
Planning checks are recorded in the execution log; implementation evidence follows.

2026-12-04 implementation — `prepare-fagl` with the manifest above and explicit
202611 prepared `data/fagl_output/FAGL_MM_RECON.XLSX`: 25735 raw rows → 25722
detail rows, 0 errors / 0 warnings. Optional exact reference check matched 231498
data-cell values/types and recorded 25722 expected stock-format differences.
Independent saved-file read matched 231525 cells including headers, verified all
25722 stock formats and source/reference/manifest hashes, and reproduced all
three totals above. Evidence: ignored
`data/fagl_review/saved_output_verification.json` and output quality JSON.

Checks: 44 dedicated FAGL tests pass; full suite 616 passed / 2 skipped in 29.78s;
Ruff PASS; docs PASS (64 Markdown files / 11 profiles). Commands use
`UV_CACHE_DIR=.uv-cache` and `uv run --offline`. Initial test import incorrectly
named openpyxl's COLOR_INDEX constant; corrected. Windows denied hard-link
publication; fresh Windows outputs now use rename with no-replace semantics,
covered by a concurrent-target test. No input workbook edits or EXE rebuild.

## Decisions

- 2026-12-04 — User chose a complete rebuild and mandatory explicit YYYYMM.
- 2026-12-04 — Proposed dedicated consolidation orchestration: current single-sheet
  pipeline and batch cannot express the requested atomic three-source workbook.
  Accepted and implemented in ADR-0007; the original single-source route remains.
- 2026-12-04 — Implemented manual `0.00` display takes precedence over the sample's
  General formatting; preserve amounts, including full-value 7600 stock.
- 2026-12-04 — Implemented boundaries recorded in ADR-0007. All retained sample
  identifiers are populated; the initial contract requires nonblank unpadded text.
  Require subtotal/grand controls and one currency per export. YYYYMM and company
  assignment remain explicit operator assertions. No receiving schema inferred.

## Risks / rollback

Color-only deletion could discard detail or miss totals; require structural
agreement, resolve palettes and fail on ambiguity. The supplied Sheet2 copies
are useful intermediate evidence but are not the raw input path. The raw files
lack period metadata, so reporting month remains an explicit operator assertion.
Repeated exports may have another layout; reject rather than guess. Full sample
data must not be committed. Keep shared changes additive and protect all existing
profiles with regression checks. Roll back the new profile/command if needed;
sources are immutable and previous successful output survives a failed rebuild.

## Next step

Obtain approved sanitized real-layout fixtures and receiving-schema/operational
acceptance for M5; keep the plan active until that evidence exists. Engineering
implementation and supplied-file comparison are complete.
