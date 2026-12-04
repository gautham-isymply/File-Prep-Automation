# Documentation and engineering change history

## 2026-12-04 — Monthly FAGL and current-status reconciliation

- Added the eleventh profile and dedicated three-company `prepare-fagl` route:
  explicit manifest/YYYYMM, guarded palette-resolved summary removal, source
  controls, full optional same-period comparison and gated workbook publication.
- Supplied November workbook: 25722 detail rows and 231498 data-cell values/types
  match the reference; stock display intentionally follows the manual's `0.00`.
  ADR-0007 and EP-0011 record scope, evidence and open operational acceptance.
- Refreshed README, current state, architecture/design, quality/reliability,
  installation/operations and active plans. Current facts replace superseded
  top-level claims; dated execution history, completed plans and ADRs are retained.
- Recorded TD-025: the historical EXE/smoke does not certify current FAGL/JZ
  routes. No runtime edits, workbook changes or rebuild in the docs refresh.
- Current checks and exact results live in [current state](CURRENT_STATE.md)
  and [execution log](EXECUTION_LOG.md); no production certification claimed.

## 2026-12-03 — CBG local review and requested preparation

- Inspected raw/prepared Core, SSI and saved pivot evidence. Documented footer,
  Charge Code/filter and copied-invoice defects; added TD-022/023.
- Prepared the requested later sample using inspected file-specific overrides,
  preserving shipped profiles. Local comparisons pass; combined totals remain
  provisional. See [CBG review](../quality/CBG_WE20261107_REVIEW.md).

## 2026-12-01 — JZ supplied template and weekly extraction

- Implemented guarded 2026 weekly extraction alongside staging/approved cells;
  supplied template establishes direct Paid and separate OT with a calendar anchor.
- Verified week 8 template values/types/formats and week 46 totals. EP-0010 is
  completed for engineering; sanitized fixture and operational acceptance remain.

## 2026-11-25 to 2026-11-30 — Safeguards and output contracts

- Added Windows build/drop operations; restored Reno/Taiwan; implemented explicit
  units, table/date/status guards, Dayforce required source attestations and
  combined source audits. Legacy Ruff findings were resolved (TD-017).
- Added CCB and GBR output formatting/header safeguards and SGP blank-hours
  preservation. Completed engineering plans and dated checks remain in the log;
  historical tests/builds do not certify current source or receiving systems.

## 2026-11-23 — Harness documentation baseline

- Added lightweight agent route map, detailed modular design and input-specific runbooks based on the manual and existing v0.1.0 code/config.
- Added active ExecPlans, evidence-oriented debt tracker, architectural decisions, quality scoring and per-run execution history.
- Added `scripts/check_docs.py` for local documentation integrity checking; no changes to existing file-preparation algorithms.
- No assertion of production certification or any SAP BW capability.

## Prior v0.1.0

Provided project ZIP contained 10 profiles, three processing strategies, JSON QA, tests and starter docs. Exact development history before this documentation baseline is not present and has **not** been retroactively reconstructed.
