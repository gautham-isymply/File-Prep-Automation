# EP-0001 — certify real input and destination contracts

**State:** active; partial local sample evidence, cross-profile acceptance open

**Updated:** 2026-12-04

**Linked debt:** TD-001, TD-003, TD-004, TD-005, TD-007, TD-008, TD-009, TD-010, TD-022, TD-023, TD-024

**Owner:** unassigned

## Objective

An operator can run every workflow on a sanitized representative source and obtain a destination-shaped candidate matching a business-approved manual preparation, with no ambiguous paid/OT transformations. **Do not integrate BW.**

## Baseline and scope

Original 2026-11-23 baseline: ten profiles, three pipelines, 19 synthetic tests. Current v0.1.0 source has eleven profiles and four strategies including FAGL; current checks are recorded in [state](../../progress/CURRENT_STATE.md). Source-derived process details: `docs/processes/` and `docs/references/MANUAL_EVIDENCE.md`.

## Current repository facts

- Generic tabular output generally preserves incoming columns minus configured drops; no definitive SAP column schema in manual.
- Generic `--reference` validates names/order only. FAGL performs a complete same-period sheet/row/value/type comparison; this is still not receiving-schema certification.
- JZ now supports staging, approved custom raw cells and the evidenced 2026 weekly
  source matrix; see [EP-0010](../completed/EP-0010-jz-template.md). Sanitized fixture
  and operational acceptance remain open.
- GBR uses DMY parsing, declared cell-format duration units and preserved source headers/number formats; ambiguous unformatted fractions block.
- Dayforce requires a matching hash-bound refresh attestation and blocks absent/mismatched evidence; Python never executes refresh or proves freshness.
- FAGL M1–M4 are implemented and locally compared against the November 2026 prepared file. Approved sanitized fixture and operational acceptance remain under [EP-0011](EP-0011-fagl-workbook-preparation.md).
- CBG local preparation required file-specific overrides; shipped footer/header/filter gaps and copied invoice defects remain open (TD-019/021/022/023).

## Unknowns and human decisions

Need approved sanitized raw/expected fixtures for all eleven profiles, receiving schema and operational signoff per profile, independent hours or stock totals, GBR units, JZ other-year/layout mappings, FAGL extraction-period/company assertions, CCB row-key approval for the 65.8→75.8 example, Taiwan destination date/CSV conventions, week-date policy confirmation. Cannot manufacture these artifacts or business decisions.

## Milestones / Progress

- [x] M0 — enumerate ten profiles and document unresolved manual ambiguities (2026-11-23).
- [ ] M1 — collect and approve source/destination samples, including confidential-data sanitization.
- [ ] M2 — snapshot expected manual outputs and derived totals for each profile.
- [ ] M3 — harden profile schemas/parser contracts and add golden + negative fixture tests.
- [ ] M4 — update one process page per workflow with exact verified output schema and comparison results; get operational signoff.

## Step-by-step design

For each profile: inspect raw workbook header/sheet/locale/units; create redacted fixture and approved expected output; pin profile mappings; add regression test reading actual structure; compare row count, date cells, column names/order/types and totals. Make changes within corresponding pipeline or helpers. For JZ retain the evidenced 2026 weekly mapping and staging/approved-cell routes; extend other layouts/years only after reviewed source/category/calendar evidence. Do not reopen the resolved direct-as-Paid sample rule or infer a generic HC split. For FAGL use explicit three-company manifests and YYYYMM rather than a single-source prepare call.

## Verification and acceptance

`uv run pytest -q`; `uv run python scripts/check_docs.py`; `uv run factoryprep validate --profile <id> --input <fixture> --strict --reference <approved-template>`; `prepare` and independently compare with approved output. Record for every profile tested file hash, schema version, input/output sums, row counts, differences, approval. Completion requires every profile to pass; synthetic-only results do **not** count.

## Evidence / execution log

2026-12-04: FAGL all 231498 data-cell values/types match the supplied November
reference; 25722 stock cells intentionally use manual-required 0.00. Sources and
reference unchanged. Engineering is complete; M1–M4 here remain cross-profile
acceptance milestones. See EP-0011 for its separate completed engineering milestones.

2026-12-03 follow-up: requested CLI preparation of new `cbg.xlsx` used inspected
per-file configuration after bundled footer/SSI-header failures. Core 272 rows,
SSI 8; independent 3984-cell checks and Decimal weekly totals PASS. Combined
review totals 2730.29 regular/straight / 67.46 OT remain provisional. Raw
source unchanged; no runtime/bundled profile edits. See updated
[CBG review](../../quality/CBG_WE20261107_REVIEW.md). M1–M4 remain open.

2026-12-03: user supplied CBG invoice reviewed read-only. Raw/prepared Core
comparison, native weekly dates, saved pivot filters and independent Core+SSI
totals are recorded in [CBG review](../../quality/CBG_WE20261107_REVIEW.md).
Raw validation exposes footer/sheet-selection gaps; SSI lacks metrics due to
Charge Code versus CHARGECODE. Copied Core invoice formulas are wrong. No
runtime changes or complete approved golden fixture; acceptance remains open.

2026-12-01: user supplied the designated JZ template and manual. Ten week 8 hours
match the raw matrix directly; Paid excludes separate OT. Week 8 anchor fixes 2026
weekly dates. Implemented weekly extraction; generated 48/48 template values/types
and 40/40 data formats match. Week 46 independently checked; source/template hashes
unchanged. Full tests 570 passed / 2 skipped; Ruff PASS. See
[EP-0010](../completed/EP-0010-jz-template.md). M1–M4 remain open across workflows.

2026-11-30: inspected received JZ WK46 workbook read-only; [review evidence](../../quality/JZ_WK46_REVIEW.md)
records source hash, five direct/OT row pairs, independent totals and current-profile
header failure. Raw weekly-matrix support remains unimplemented. Source formula
adds direct and OT but target Paid Hours semantics and exact week dates remain
unapproved. M1–M4 remain open; no sanitized golden fixture or destination signoff.

2026-11-23: baseline `PYTHONPATH=src pytest -q --disable-warnings --maxfail=1` → `19 passed in 0.63s` on synthetic/current tests. Not a real-data certification.

## Decisions

2026-11-23: keep BW out of scope (ADR-0001); preserve existing generic profile-based pipeline while certifying sources (ADR-0002); block speculative raw JZ parsing (ADR-0005).

## Risks / rollback

Original source never overwritten; compare prepared artifacts in an isolated directory; restore previous YAML and fixtures if candidate mapping diverges. Do not deploy changes without signoff on real samples.

## Next step

Obtain approved sanitized JZ/FAGL fixtures from the already compared local examples; obtain raw GBR plus approved output; resolve recurring CBG footer/header/filter and invoice contracts. Continue collecting receiving schemas and source-owner acceptance across all eleven profiles. Do not repeat already resolved sample mappings.
