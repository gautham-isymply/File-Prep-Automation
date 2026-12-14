# EP-0009 — reproduce and verify GBR preparation

**State:** active; raw CSV headers identified, unit/approved-output acceptance open

**Updated:** 2026-12-09

**Linked debt:** TD-001, TD-004

**Owner:** unassigned

## Objective

Prepare GBR WorkSegments as an XLSX with source column order and header labels,
DMY dates displayed as `yyyymmdd`, and numeric REG/O1/O2 hours displayed as `0.00`.
Demonstrate with `uv run pytest -q tests/test_gbr_output.py` and a reproducible
synthetic example. Exact real-file reproduction requires an approved output.

## Baseline and scope

FactoryPrep 0.1.0; only GBR behavior changes. Source remains read-only. No BW,
email, refresh or downstream integration. Manual text is evidence, not authorization
to execute its load steps. Existing shared date/unit guards remain authoritative.

## Current repository facts

`config/profiles/gbr.yaml` and its embedded mirror use `cell_format` hours encoding.
`prepare_tabular` normalizes known headers, preserves other columns and computes
diagnostic totals before output. `write_prepared` supports numeric display formats.
Nine dedicated GBR tests now pin source headers/order, dates, numeric display and stored-value preservation, diagnostic retention and failure paths. M1–M3 are complete; M4 remains open for accepted units/totals and approved prepared workbook comparison. The collected WorkSegments CSV was identified read-only on 2026-12-09; it is not a certified golden fixture.

Manual XML direct body paragraphs P75–125 identify the GBR section. P90/P97–99
specify DMY and `yyyymmdd`; P106–115 specify duration ×24, Number display and
paste values. Embedded image10 shows bracketed headers; image12 shows two decimals,
including 7:19 displayed as 7.32 and 0:01 as 0.02. Image13 contains `#VALUE!`
and implausible OT values: it is not a trusted numeric golden output. P111's
formula direction also conflicts with the multiplication instruction; use the
stated ×24 rule and independently computed examples.

## Unknowns and human decisions

The collected `data/file/gbr/export-WorkSegments-Weekly Hours.csv` has the expected
bracketed headers. Its unit semantics and independent numeric totals remain
unapproved, and no approved prepared workbook is supplied. Do not invent columns from cropped
screenshots or infer unformatted fractional units. Current sheet title `GBR` remains
an implementation choice, not a manual fact. TD-001/TD-004 stay open.

## Milestones / Progress

- [x] M1 — inspect manual text/screenshots and existing behavior.
- [x] M2 — preserve source labels through a validated opt-in output setting; mirror GBR formats.
- [x] M3 — synthetic exact-cell and adversarial tests; example artifact; required checks (results below).
- [ ] M4 — compare sanitized actual source and approved prepared output; owner acceptance.

## Step-by-step design

1. Add boolean `output.preserve_source_headers` to config validation and tabular
   output. Transform/validate/reconcile using canonical names, then remap column
   labels, row keys and display formats together. Other profiles default false.
2. Enable it only for GBR; set the three hours formats to `0.00` in both YAMLs.
3. Add `tests/test_gbr_output.py` for CSV and XLSX, bracketed headers, passthrough
   fields, typed dates, numeric precision, row/order preservation, diagnostic-only
   exclusions, weekly boundaries, source hash, repeat preparation and failures.
4. Generate a clearly synthetic source/prepared/report example with a reusable
   script; update process/profile contract, current state, log and plan index.

## Verification and acceptance

Targeted tests must inspect saved XLSX values, types, number formats and headers,
not merely report status. Independently calculate paid and combined OT totals.
Negative cases must block output for ambiguous fractions, errors and ambiguous
sheets. Run `uv run pytest -q`, `uv run python scripts/check_docs.py` and
`uv run ruff check src tests`; record actual results. Real acceptance must compare
every retained cell and format with an approved workbook, confirm totals/units and
source hash, then record owner approval. XLSX ZIP byte equality is not required.

## Evidence / execution log

2026-12-04 status review: no new GBR raw/approved output evidence introduced.
Synthetic implementation remains verified by the current regression suite;
real M4 acceptance stays open. Earlier results below remain historical.

2026-11-27: inspected supplied DOCX XML and images 6/10/12/13; found format gaps
and contradictory screenshot values. No production or destination acceptance claimed.

2026-11-27: initial focused tests exposed bracketed DEPARTMENT/JOBCODEDESC not
canonicalized for diagnostics; added explicit aliases to both profiles. Subsequent
repeat-preparation checks confirmed fractional decimals intentionally block without
explicit decimal units; tested both the block and a reviewed decimal profile.
Focused suite: **9 passed in 1.20s**. First full run: **4 failed, 545 passed in
46.08s**; all four failures were historical GBR alias-label expectations in the
container matrix. Updated matrix expectations and field lookups for opt-in retained
labels; other profiles retain canonical behavior.

`uv run --offline python scripts/example_gbr.py`: PREPARED, three synthetic rows.
Independent persisted-artifact inspection passed headers/order, row count,
numeric/date cell types/formats and source hash. Selected REG = 15.316667;
O1 = 0.566667; O2 = 0.25, each from two selected rows; PTO retained in output.
Artifacts live under ignored `data/gbr-review/synthetic/`; regenerate via the script.

Final checks with workspace-local `UV_CACHE_DIR=.uv-cache`:
`uv run --offline pytest -q` — **549 passed in 31.77s**;
`uv run --offline ruff check src tests scripts/example_gbr.py` — **PASS**;
`uv run --offline python scripts/check_docs.py` — **PASS**, 58 Markdown files /
10 mirrored profiles; `git diff --check` — **PASS**. No EXE rebuild or UI certification.

## Decisions

2026-11-27: preserve observed source labels rather than invent a full destination
schema; format numeric hours without rounding stored values; keep uncertain units
blocking. No new architectural boundary or ADR required.

## Risks / rollback

GBR reports/reference comparisons will expose original bracketed labels. References
must match actual output labels. Other profiles retain canonical labels. Restore
both GBR YAMLs to disable the opt-in; source files are never edited.

## Next step

Obtain sanitized raw GBR export and approved final workbook for M4. Confirm exact
headers, sheet name, units, passthrough fields/formats and independently signed totals
before replacing synthetic evidence with real-output acceptance.
