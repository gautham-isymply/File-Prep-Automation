# Quality scorecard — evidence and acceptance

**Evaluated:** 2026-12-09. Levels: 0 unknown/unimplemented; 1 manual-based
provisional; 2 synthetic regression tests; 3 representative sanitized raw fixture
and approved target; 4 operationally certified. Additional local sample comparisons
are stated separately. No workflow has documented level 3 or 4 acceptance.
This refresh records existing evidence; it does not certify a workflow.

| Profile | Level | Evidence / main remaining blocker |
|---|---:|---|
| sgp | 2 | Blank NORM/OT preservation tested; exact destination/date semantics unapproved |
| gbr | 2 | Header/date/number-format contract tested synthetically; collected CSV headers identify GBR, unit/totals acceptance and approved target remain open (TD-004) |
| cbg_core | 2 | Local requested run compared with per-file config; recurring footer/header/filter and invoice contracts unresolved (TD-019/021/023) |
| cbg_starline | 2 | Local SSI values/weekly totals compared; shipped Charge Code mapping and other text-date variants unresolved (TD-009/022) |
| ccb | 2 | Local row/format/fill preservation verified; correction key and Dept/CC equivalence unapproved (TD-005) |
| reno | 2 | Locale/status/date safeguards tested; approved raw timecard/expected template required (TD-018) |
| jz | 2 | Staging/approved cells/2026 weekly tests; supplied week 8 template and week 46 totals locally match. Sanitized fixture and operational acceptance open (TD-003) |
| dayforce_ccb | 2 | Exact exclusion and hash-bound freshness attestation tested; real label/freshness acceptance open (TD-007/016) |
| dayforce_non_ccb | 2 | Exact codes and required attestation tested; real label/freshness acceptance open (TD-007/016) |
| taiwan | 2 | Date/continuity/CSV tests; receiving date/column contract open (TD-008) |
| fagl | 2 | 44 synthetic tests plus all November sample values/types matched; sanitized real-layout and receiving/operational acceptance open (TD-024) |

## Layers

| Layer | Level | Evidence / caveat |
|---|---:|---|
| Python CLI + four processing strategies | 2 | [Current tests and local comparisons](../progress/CURRENT_STATE.md); receiving certification incomplete |
| Config/profile validation | 2 | Duplicate/unknown/ignored instruction rejection, typed structures and batch preflight tested; full business semantic acceptance remains TD-002 |
| Docs/retrieval harness | 2 | Local link/runbook/mirror checker; no semantic drift detection or CI |
| Source reconciliation and local comparisons | 2 | Synthetic controls plus JZ/CBG/FAGL local checks; CBG totals remain provisional. Approved sanitized goldens/signoff incomplete; BW validation excluded |
| Reporting/audit | 2 | Default warning gates, protected staging, source hashes and stricter combined evidence tested; no output/report bundle, complete derived-row ledger or retention; real hard-link case unverified (TD-026) |
| Windows distribution | 2 | Historical synthetic build/smoke; current JZ/FAGL source not rebuilt and receiving-PC validation absent |

Acceptance evidence and closure conditions live in
[EP-0001](../exec-plans/active/EP-0001-source-contract-certification.md),
[EP-0011](../exec-plans/active/EP-0011-fagl-workbook-preparation.md) and the
[debt tracker](../exec-plans/tech-debt-tracker.md). Exact commands/results are in
[the execution log](../progress/EXECUTION_LOG.md).
