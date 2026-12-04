# Technical debt tracker — persistent ledger

**Updated:** 2026-12-04. Status values: `open`, `in-progress`, `blocked`, `closed`. Priority P0 (incorrect numbers/data risk), P1 (production blocker), P2 (maintainability), P3 (optional). `Owner: unassigned` is intentional; do not imply an assignment. All open items require evidence and a checkable closure condition.

| ID | Priority/status | Scope / evidence | Closure test |
|---|---|---|---|
| TD-001 | P1 blocked | Approved receiving schemas remain absent for most profiles. Generic `--reference` checks headers only; FAGL additionally compares a same-period prepared workbook without certifying a receiving schema. | Each workflow has approved template + type, order and totals golden tests. |
| TD-002 | P1 in-progress | Owner: unassigned. 2026-11-25 structural checks and negative tests added for consumed profile/correction shapes (EP-0004); unknown keys and cross-field semantic constraints remain outside preflight. | Invalid configs fail before source parsing; negative tests cover all supported keys and semantic relationships. |
| TD-003 | P0 in-progress | Owner: unassigned. 2026-12-01 user-designated template resolves direct-as-Paid and separate OT; week 8 anchor supplies 2026 calendar. Weekly extraction implemented; actual week 8 values/types and data formats match, week 46 prepared. See [review](../quality/JZ_WK46_REVIEW.md). Sanitized fixture and operational acceptance remain open. | Sanitized raw JZ fixture → correct five output rows with approved paid/OT logic and operational signoff. |
| TD-004 | P1 blocked | Owner: unassigned. GBR unformatted `0<x<1` units remain ambiguous and block. EP-0009 pins synthetic header/date/Number display and bracketed reconciliation mappings; manual image13 contains errors and is not a numeric golden file. | Raw data examples + independently checked regular/OT totals for mixed encodings and approved prepared workbook comparison. |
| TD-005 | P1 blocked | CCB manual one-row 65.8→75.8 correction lacks stable unique source key. | Approved exact-row mapping and case-specific fixture; no global replacement. |
| TD-006 | P2 open | Module dependency boundaries documented but not statically enforced. | Import/layer linter + negative regression test. |
| TD-007 | P1 blocked | Dayforce refresh is external; program cannot prove workbook data freshness. | Approved freshness evidence/check in operational gate or certified export contract. |
| TD-008 | P1 blocked | Taiwan date output format/complete schema not explicit in manual; current CSV assumptions. | Real target spec and byte/cell-level golden fixture comparison. |
| TD-009 | P1 in-progress | Owner: unassigned. SSI uses conservative auto parsing. Received 2026-12-03 workbook has native 2026-11-07 dates; text-date YMD/MDY discrepancy remains unresolved for other exports. See [CBG review](../quality/CBG_WE20261107_REVIEW.md). | Representative supported layouts and approved ambiguous text-date examples pass weekly-date comparisons. |
| TD-010 | P1 blocked | Sunday–Saturday stated overall, some SQL date examples differ. | Written business rule for all load windows and tests. |
| TD-011 | P2 open | Only local docs checker; CI, full link/code symbol lint, drift checks not integrated into remote pipeline. | CI enforces tests/docs/schema checks; reproducible failure evidence. |
| TD-012 | P2 open | Report/output non-transactional; prior output remains after fail. Generic concurrent targets can collide. FAGL fresh publication refuses a concurrent target and requires explicit overwrite, but its report remains a separate write. | Run-id/hash manifest + safe latest-success pointer or atomic output/report bundle with tests. |
| TD-013 | P2 open | Raw cell/report errors may expose confidential values/paths; no built-in redaction or retention. | Configured safe report policy and documented secure operational storage. |
| TD-014 | P2 open | `read_book` eagerly materializes workbook cells; memory/large-file performance not characterized. | Benchmarks on representative sizes and streaming plan or bound. |
| TD-015 | P2 open | Generic duplicate detection is optional `columns.duplicate_keys` and approved business keys remain unspecified. FAGL intentionally retains duplicate detail rows; summary controls must be unique. | Approved per-source candidate keys + tests proving duplicates flagged before output. |
| TD-016 | P1 in-progress | 2026-11-26: exact code > label parsing replaces substring matching for both Dayforce profiles, with lookalike regression cases. Real-source label variants/owner-approved grammar remain unverified. | Business-approved code parser and fixture suite for exact/variant codes. |
| TD-017 | P2 closed | Owner: unassigned. Historical 64 findings recorded 2026-11-25. On 2026-11-26 migrated touched CLI options to Annotated, cleaned legacy imports/style and retained boolean type validation; full Ruff exits 0 and 535 tests pass. | `uv run --offline ruff check src tests` PASS; `uv run --offline pytest -q` 535 passed. |

## Active cross-references

### 2026-11-26 manual-review additions

All owners below are **unassigned**. Evidence and per-process acceptance are detailed in [EP-0007](active/EP-0007-manual-parsing-corrections.md); implementation status is recorded per item; real-source closure evidence remains outstanding.

| ID | Priority/status | Scope / evidence | Closure test |
|---|---|---|---|
| TD-018 | P0 in-progress | DMY/comma parsing, explicit blank/status policies, ambiguous-week and missing-day blocks implemented/tested 2026-11-26. Real screenshot Saturday–Friday versus Sunday–Saturday coverage and approved status meanings remain unresolved. | Approved raw timecard/expected-output pair; explicit locale/status/blank/date-coverage contract; no fabricated missing Saturday or mis-scaled hours; independent seven-day totals. |
| TD-019 | P1 in-progress | First/declared-column summaries, repeated-header/table-boundary audit, stronger Core header and numeric hours/metrics implemented/tested 2026-11-26. Actual invoice boundaries and missing Core department evidence remain unapproved. | Real-layout fixtures retain all detail and omit only identified nondata rows; independent approved Core+SSI reconciliation. |
| TD-020 | P1 in-progress | Requested-week date predicates, exact code filters and combined component audits implemented with monthly-retention tests on 2026-11-26. Real-source/filter certification remains under TD-001/007/016. | Real monthly files retained except explicit CCB exclusion; weekly and combined totals match independent approved sums; real code/label grammar accepted. |
| TD-021 | P1 in-progress | Owner: unassigned. DOCX Core images remain missing. Received 2026-12-03 workbook supplies raw headers/boundaries and saved pivot selection of four departments; recurring approval and fixtures remain open. See [CBG review](../quality/CBG_WE20261107_REVIEW.md). | Repaired source evidence or owner-approved complete Core header, boundary and department contracts recorded and exercised in fixtures. |
| TD-022 | P1 open | Owner: unassigned. Received SSI has Charge Code, but reconciliation expects CHARGECODE; validation succeeds with two warnings and empty filtered metrics. See [CBG review](../quality/CBG_WE20261107_REVIEW.md). | Approved header/output mapping yields 62.65 straight / 0 OT for this layout, with regression coverage for supported variants and missing fields. |
| TD-023 | P1 open | Owner: unassigned. Received prepared Core copied invoice =K$2 formulas resolve to REG, versus raw invoice text 074504; current validation does not detect the invalid invoice field. See [CBG review](../quality/CBG_WE20261107_REVIEW.md). | Raw-to-prepared comparison preserves invoice values/leading zeros and formula-derived values with sanitized regression evidence; faulty copied Core is never accepted as an exact golden fixture. |
| TD-024 | P1 in-progress | Owner: unassigned. 2026-12-04 FAGL implemented via dedicated three-source command, mirrored profile, palette-resolved guarded exclusions, explicit YYYYMM, summary controls, source hashes and atomic publication. Supplied November sample matches all 231498 data-cell values/types; output stock uses manual 0.00. 44 dedicated tests and full 616-pass suite. See [EP-0011](active/EP-0011-fagl-workbook-preparation.md). | Remaining: approved sanitized real-layout fixtures and receiving-schema/operational acceptance. Engineering/sample comparison complete; no downstream certification or EXE rebuild. |

## 2026-12-04 release-readiness follow-up

| ID | Priority/status | Scope / evidence | Closure test |
|---|---|---|---|
| TD-025 | P2 open | Owner: unassigned. Latest logged EXE build is 2026-11-26; `scripts/smoke_exe.py` still enumerates ten hours profiles and does not exercise FAGL or newer JZ weekly extraction. Current source has eleven profiles. No new build was requested or run. | Before a current release claim, extend synthetic standalone smoke to all eleven profile descriptions and FAGL/JZ weekly routes, rebuild from current source, record standalone results and distribution limitations. |

## Plan ownership

- [EP-0001 source certification](active/EP-0001-source-contract-certification.md): TD-001/003/004/005/007/008/009/010/016.
- [EP-0002 guardrails](active/EP-0002-harness-guardrails.md): TD-002/006/011.
- [EP-0011 FAGL acceptance](active/EP-0011-fagl-workbook-preparation.md): TD-024; receiving acceptance also under EP-0001.
- Deferred/owner unassigned: TD-012/013/014/015/025. Create a focused ExecPlan before substantial work.

## Updating a debt item

Never erase history to declare progress. For significant changes append a dated note to [execution log](../progress/EXECUTION_LOG.md), link tests and plan, then update table status/closure. Do not mark closed because a speculative design exists.
