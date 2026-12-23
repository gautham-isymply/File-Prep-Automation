# Technical debt tracker — persistent ledger

**Updated:** 2026-12-10. Status values: `open`, `in-progress`, `blocked`, `closed`. Priority P0 (incorrect numbers/data risk), P1 (production blocker), P2 (maintainability), P3 (optional). `Owner: unassigned` is intentional; do not imply an assignment. All open items require evidence and a checkable closure condition.

| ID | Priority/status | Scope / evidence | Closure test |
|---|---|---|---|
| TD-001 | P1 blocked | Approved receiving schemas remain absent for most profiles. Generic `--reference` checks headers only; FAGL additionally compares a same-period prepared workbook without certifying a receiving schema. | Each workflow has approved template + type, order and totals golden tests. |
| TD-002 | P1 in-progress | Owner: unassigned. 2026-12-07 EP-0013 rejects duplicate/unknown YAML instructions, foreign/ignored processor options, malformed batch/correction shapes and supported semantic conflicts. Source-dependent alias/column/correction checks run during preparation; full business/destination semantics remain unverified. | Invalid configs fail before source parsing; negative tests cover all supported keys and semantic relationships. |
| TD-003 | P0 in-progress | Owner: unassigned. 2026-12-01 user-designated template resolves direct-as-Paid and separate OT; week 8 anchor supplies 2026 calendar. Weekly extraction implemented; actual week 8 values/types and data formats match, week 46 prepared. See [review](../quality/JZ_WK46_REVIEW.md). Sanitized fixture and operational acceptance remain open. | Sanitized raw JZ fixture → correct five output rows with approved paid/OT logic and operational signoff. |
| TD-004 | P1 blocked | Owner: unassigned. GBR unformatted `0<x<1` units remain ambiguous and block. EP-0009 pins synthetic header/date/Number display and bracketed reconciliation mappings; manual image13 contains errors and is not a numeric golden file. | Raw data examples + independently checked regular/OT totals for mixed encodings and approved prepared workbook comparison. |
| TD-005 | P1 in-progress | Owner: unassigned. 2026-12-10 user-designated YAML matches one selected Temp row and applies the expected 65.75→75.75 during read-only validation. Automation uses that asset; recurring-key approval and sanitized fixture remain open. Separate arithmetic discrepancy: TD-028. | Approved recurring exact-row mapping and case-specific sanitized fixture; no global replacement or invented totals. |
| TD-006 | P2 open | Module dependency boundaries documented but not statically enforced. | Import/layer linter + negative regression test. |
| TD-007 | P1 blocked | Dayforce refresh is external; program cannot prove workbook data freshness. | Approved freshness evidence/check in operational gate or certified export contract. |
| TD-008 | P1 blocked | Taiwan date output format and full schema are unstated in the manual. The local [Taiwan desktop drop](completed/EP-0023-taiwan-drop.md) verified exact decimal values and the current UTF-8 BOM / `MM/DD/YYYY` CSV. | Receiving schema with approved column order, types, date format, encoding and precision, plus a byte/field-level golden fixture comparison. |
| TD-009 | P1 in-progress | Owner: unassigned. SSI uses conservative auto parsing. Received 2026-12-03 workbook has native 2026-11-07 dates; text-date YMD/MDY discrepancy remains unresolved for other exports. See [CBG review](../quality/CBG_WE20261107_REVIEW.md). | Representative supported layouts and approved ambiguous text-date examples pass weekly-date comparisons. |
| TD-010 | P1 blocked | Sunday–Saturday stated overall, some SQL date examples differ. | Written business rule for all load windows and tests. |
| TD-011 | P2 open | Only local docs checker; CI, full link/code symbol lint, drift checks not integrated into remote pipeline. | CI enforces tests/docs/schema checks; reproducible failure evidence. |
| TD-012 | P2 open | Report/output non-transactional; prior output remains after fail. Generic and FAGL fresh publication refuse concurrent targets and require explicit overwrite; reports replace atomically as individual files. Output/report remain separate; explicit overwrite/report concurrency still needs external serialization. | Run-id/hash manifest + safe latest-success pointer or atomic output/report bundle with tests. |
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
| TD-018 | P0 in-progress | DMY/comma parsing, explicit blank/status policies and calendar checks implemented. On 2026-12-16 the operator approved holiday matches as zero and per-cell review of suggested hours in notes. Status meanings beyond the holiday rule remain unconfirmed. | Approved raw timecard/expected-output pair; explicit locale/status/blank/date-coverage contract; audited weekend defaults per [ADR-0019](../decisions/ADR-0019-reno-weekends.md) and correct hour scaling; independent seven-day totals. |
| TD-019 | P1 in-progress | First/declared-column summaries, repeated-header/table-boundary audit, stronger Core header and numeric hours/metrics implemented/tested 2026-11-26. Actual invoice boundaries and missing Core department evidence remain unapproved. | Real-layout fixtures retain all detail and omit only identified nondata rows; independent approved Core+SSI reconciliation. |
| TD-020 | P1 in-progress | Requested-week date predicates, exact code filters and combined component audits implemented with monthly-retention tests on 2026-11-26. Real-source/filter certification remains under TD-001/007/016. | Real monthly files retained except explicit CCB exclusion; weekly and combined totals match independent approved sums; real code/label grammar accepted. |
| TD-021 | P1 in-progress | Owner: unassigned. DOCX Core images remain missing. Received 2026-12-03 workbook supplies raw headers/boundaries and saved pivot selection of four departments; recurring approval and fixtures remain open. See [CBG review](../quality/CBG_WE20261107_REVIEW.md). | Repaired source evidence or owner-approved complete Core header, boundary and department contracts recorded and exercised in fixtures. |
| TD-022 | P1 open | Owner: unassigned. Received SSI has Charge Code, but reconciliation expects CHARGECODE; the historical run validated with two warnings and empty filtered metrics; the new default gate blocks those warnings. See [CBG review](../quality/CBG_WE20261107_REVIEW.md). | Approved header/output mapping yields 62.65 straight / 0 OT for this layout, with regression coverage for supported variants and missing fields. |
| TD-023 | P1 open | Owner: unassigned. Received prepared Core copied invoice =K$2 formulas resolve to REG, versus raw invoice text 074504; current validation does not detect the invalid invoice field. See [CBG review](../quality/CBG_WE20261107_REVIEW.md). | Raw-to-prepared comparison preserves invoice values/leading zeros and formula-derived values with sanitized regression evidence; faulty copied Core is never accepted as an exact golden fixture. |
| TD-024 | P1 in-progress | Owner: unassigned. 2026-12-04 FAGL implemented via dedicated three-source command, mirrored profile, palette-resolved guarded exclusions, explicit YYYYMM, summary controls, source hashes and atomic publication. Supplied November sample matches all 231498 data-cell values/types; output stock uses manual 0.00. 44 dedicated tests and full 616-pass suite. See [EP-0011](active/EP-0011-fagl-workbook-preparation.md). | Remaining: approved sanitized real-layout fixtures and receiving-schema/operational acceptance. Engineering/sample comparison complete; no downstream certification or EXE rebuild. |

## 2026-12-04 release-readiness follow-up

| ID | Priority/status | Scope / evidence | Closure test |
|---|---|---|---|
| TD-025 | P2 closed | Owner: unassigned. 2026-12-09 EP-0014 rebuilt current-source EXE and extended standalone smoke to all eleven profile descriptions, JZ weekly extraction, FAGL consolidation and guided/noninteractive drops; all pass. Physical Explorer/receiving-desktop acceptance is tracked separately under TD-027. | Extended smoke/build results and distribution limits recorded in EP-0014 and execution log; closed for the stale-build/coverage issue only. |

## 2026-12-07 filesystem verification limit

| ID | Priority/status | Scope / evidence | Closure test |
|---|---|---|---|
| TD-026 | P2 open | Owner: unassigned. EP-0013 adds file-identity guards; this host denies real hard-link creation, so that regression is explicitly skipped. Exact/relative path aliases, changed inputs, writer failure and concurrent fresh-target publication are exercised. | Run real hard-link/symlink/case identity and publication checks on the intended filesystem without sandbox restrictions; record results before claiming platform-wide identity/concurrency certification. |

## 2026-12-09 proposed file-drop experience

| ID | Priority/status | Scope / evidence | Closure test |
|---|---|---|---|
| TD-027 | P2 in-progress | Owner: unassigned. EP-0014 records historical local Explorer/console evidence. [EP-0016](completed/EP-0016-prompt-free-drops.md) replaces default questions with explicit policy and fail-fast errors; XLS is now readable. Real Dayforce inputs, recurring names and receiving-desktop acceptance remain unverified; source/calendar gaps are TD-028. | Record missing real-layout/name and receiving-desktop acceptance. Ambiguity must fail without fallback; warning gates remain. No business/source certification inferred. |

## 2026-12-10 unattended source-readiness audit

| ID | Priority/status | Scope / evidence | Closure test |
|---|---|---|---|
| TD-028 | P1 blocked | Owner: unassigned. [Ten-file read-only audit](../quality/DROP_READINESS.md): CCB row-2244 total 73.0534 vs parts 73.5934 remains after its approved correction; GBR DATEOUT is blank at rows 122/332; SGP spans two reporting windows; Taiwan has conflicting filename/source periods and incomplete windows; Reno lacks Saturday evidence. Existing CBG, JZ and Dayforce business limits retain their prior debt. No raw sources changed or gates waived. | Owner supplies corrected/complete inputs or approved case-specific correction/period rules; sanitized fixtures prove exact retention, approved totals and required date evidence without fabricated hours. Applicable default strict gates pass with unchanged source hashes. |

The [Taiwan sample](completed/EP-0023-taiwan-drop.md) now passes using the approved
rolling calendar and source dates. The [SGP sample](completed/EP-0024-sgp-drop.md)
passes with zero/blank-only padding excluded from period inference. Receiving
acceptance remains under TD-008 for Taiwan and TD-001/015/027 for SGP.

## 2026-12-14 weekly manual output audit

| ID | Priority/status | Scope / evidence | Closure test |
|---|---|---|---|
| TD-029 | P1 closed | Owner: unassigned. The original SGP audit showed zero rows/hours for `code - label` entries. Exact `code_in` matching now reports 209 rows, 1,272 paid and 355 OT on the same source. | The former expected failure now passes. Synthetic coverage proves bare codes, label case/spacing, near-match rejection and row retention. All 6,631 saved sample cells match the first run. |
| TD-030 | P2 closed | Owner: unassigned. The original Core audit showed General on 415 numeric Pay Rate cells. The mirrored profiles now use Number (`0.00`). | The former expected failure now passes for all 415 cells. All 5,824 saved values and types match the first run, and a synthetic Pay Rate with four decimals retains precision. |

See the [weekly manual audit](../quality/MANUAL_OUTPUT_AUDIT.md) for the comparison and the existing CCB and Dayforce blockers.

## 2026-12-14 Reno Explorer drop stalls during input detection

| ID | Priority/status | Scope / evidence | Closure test |
|---|---|---|---|
| TD-031 | P1 closed | Owner: unassigned. The shared XLSX reader previously stalled on `2026 wk 50`, with formulas at `XFD5:XFD13` and `G1048576`. The sparse reader now diagnoses exact edge cells in the regression test. The December 17 Explorer drop of a copy of the named workbook opened the picker and published week 50 with both approved weekend defaults, two warnings and 378.15 paid hours. The original and staged hashes matched. | Synthetic edge-cell test and local Explorer reproduction both pass. See [EP-0021](active/EP-0021-reno-sheet-picker.md). |

## 2026-12-17 Reno hours review on the Explorer path

| ID | Priority/status | Scope / evidence | Closure test |
|---|---|---|---|
| TD-032 | P0 open | Owner: unassigned. Two week 48 Explorer drops in computer use recorded `RENO_HOURS_CONFIRMED` for `C4` and published after the picker Prepare action without a separate approval action. The review dialog was not observed and the cause is unconfirmed. This risks recording an approval that the operator did not give. See [EP-0021](active/EP-0021-reno-sheet-picker.md). | Reproduce on the receiving desktop. The EXE waits for a separate decision. Yes publishes and audits the explicit choice. No and dismissal both block publication. The source hash remains unchanged. |

## 2026-12-17 CBG destination comparison

| ID | Priority/status | Scope / evidence | Closure test |
|---|---|---|---|
| TD-033 | P1 open | Owner unassigned. The operator reports a CBG mismatch. Four local invoice checks agree with the [manual sums](../quality/CBG_QUERY_REVIEW.md). The failing period and external results are unknown. | Compare both component contributions with the same week's CBG Temp Paid/OT sums. Verify loaded tabs, date mapping and relevant duplicate groups, document the variance and add a regression for any source defect. |

## 2026-12-21 ZPE manual and source discrepancies

The [manual evidence](../references/ZPE_MANUAL.md) distinguishes the source
lists from the partial result screenshot. Each workflow needs sanitized input,
an approved receiving layout and independent same-period controls.

| ID | Priority/status | Scope / evidence | Closure test |
|---|---|---|---|
| TD-034 | P1 open | Owner unassigned. [Revenue](active/EP-0027-zpe-revenue.md) verifies matched A/C markers, five-decimal rounding and the December source projection. Plant and duplicate keys need receiving mappings. Some prior rows have date-formatted numeric zeros in F/G with unconfirmed CSV representation. The fiscal period and final gross field are unresolved. | Compare with an approved same-month CSV and receiving schema. Confirm F/G handling, fiscal period and duplicate mappings, then compare independent same-period counts and totals. |
| TD-036 | P1 blocked | Owner unassigned. [Backlog](active/EP-0029-zpe-backlog.md) ¶243 names Orders measures. Period examples, generated keys and the month-end mapping are unresolved. A merge or period shift could misstate backlog. | Approve duplicate measures, date and key mappings. Verify regular controls and a sanitized export/template pair, including prior versus current month amount equality. |

## Plan ownership

2026-12-10 — EP-0016 encodes unattended defaults and audits all eleven flows.
Inference is distinct from business/source approval; TD-028 tracks new blockers.

2026-12-10 — [EP-0015](completed/EP-0015-guided-preparation.md) adds shared Rich
prepare/drop questions, reviewed CCB corrections selection, and exact optional
`source_sheet` config precedence. TD-005 still needs approved real-row keys;
TD-027 still needs receiving-desktop acceptance. Example keys are not approval.

2026-12-07: [EP-0012](completed/EP-0012-cbg-validation-sheet.md) adds CBG workbook
summaries of existing diagnostics, with explicit missing/provisional states. This
does not close TD-019/021/022/023 or approve the inspected per-file filters/bounds.

- [EP-0001 source certification](active/EP-0001-source-contract-certification.md): TD-001/003/004/005/007/008/009/010/016.
- [EP-0002 guardrails](active/EP-0002-harness-guardrails.md): TD-002/006/011.
- [EP-0011 FAGL acceptance](active/EP-0011-fagl-workbook-preparation.md): TD-024; receiving acceptance also under EP-0001.
- [EP-0014 guided drops](active/EP-0014-interactive-file-drop.md): TD-027; TD-025 closed for current build/smoke coverage.
- Deferred/owner unassigned: TD-012/013/014/015. Create a focused ExecPlan before substantial work.

## 2026-12-22 ZPE Orders receiving evidence

| ID | Priority/status | Scope and evidence | Closure test |
|---|---|---|---|
| TD-035 | P1 blocked | Owner unassigned. [Orders](active/EP-0028-zpe-orders.md) confirms Month at AP and preserves both Currency Code columns. The profile maps `External revenue` to `External Revenue` in YTD and audits affected source rows. All 5,098 item keys in the received export are blank. | Confirm the receiving schema and item mapping, then compare accepted YTD details, source controls and independent duplicate results. |

## Updating a debt item

Never erase history to declare progress. For significant changes append a dated note to [execution log](../progress/EXECUTION_LOG.md), link tests and plan, then update table status/closure. Do not mark closed because a speculative design exists.

2026-12-07: [EP-0013](completed/EP-0013-fail-closed-operations.md) tightens default
quality gates, YAML/batch preflight, protected publication, corrections, Reno
row/header handling and combined-audit evidence. TD-002/012 retain their broader
closure conditions; TD-026 records the actual host verification limit. No source
or receiving contract is newly certified.


## 2026-12-11 actual-source contract follow-up

EP-0018 and ADR-0013 supersede the following blocker descriptions without claiming
production acceptance. TD-019/021: user approved the four documented Core
departments; mirrored date/filter/content-boundary config now validates415 rows.
TD-022: received Charge Code alias preserves raw output and computes actual SSI
metrics; recurring sanitized fixture/receiving acceptance remain open. TD-009:
received 11/28/2026 establishes MDY for this supported SSI layout, not every export.
TD-003: reviewed 2026 weekly route is confirmed; raw/staging remain provisional.
TD-024: exact prior source hashes bind202611; new exports need new period evidence.
TD-028: guarded zero-hour policies resolve GBR's two blank clock-outs and SGP's
zero-only Sunday padding without changes to values/row retention. CCB0.54 hours
mismatch, Reno calendar/status contract, incomplete Taiwan and missing Dayforce
sources/evidence remain blocked. All owners remain unassigned. Core Bill Amount
has a separate0.25 monetary difference recorded in JSON, outside hours validation;
no amount is corrected and no billing certification is claimed.


## 2026-12-11 Reno/Taiwan completion follow-up (EP-0019)

TD-018/028: further cell inspection establishes Reno4.5 is numeric text, not an
unknown status. Unique contiguous native/text headers and guarded unique decimal
parsing support a real Aug16-22 week across adjacent source sheets. Config audit
passes7 daily rows/178.5 paid hours without warnings, source unchanged. Older
noncontiguous native headers are not repaired; omitted layouts/later partial days
are audited. Source status/blank and receiving/sanitized acceptance remain open.
TD-008/010/028: user explicitly confirmed Taiwan rolling export with Sundays
excluded. Embedded source-span continuity now validates seven Dec1-8 rows without
inventing Dec6 hours. Missing working dates/duplicates/invalid hours still block.
Prior Reno/Taiwan blocker descriptions are superseded for this supported sample;
CCB0.54 arithmetic mismatch and absent Dayforce evidence remain. Owners unassigned.
