# Current state / agent resume checkpoint

**As of:** 2026-12-04. **Package:** `factoryprep` 0.1.0 (version unchanged).
**Scope:** local source-file preparation and quality reports with Python + uv.
No SAP extraction/loading, BW/DTP/ADSO, email, PBI or external Excel refresh.
**Assurance:** synthetic regression coverage plus the local sample comparisons
below; no workflow has documented production/destination certification.
Historical checkpoints and exact commands remain in the append-only
[execution log](EXECUTION_LOG.md); this page describes the current state only.

## Implemented behavior

- Eleven byte-identical development/embedded YAML profile pairs: `sgp`, `gbr`,
  `cbg_core`, `cbg_starline`, `ccb`, `reno`, `jz`, `dayforce_ccb`,
  `dayforce_non_ccb`, `taiwan`, `fagl`.
- Four processing strategies: eight tabular hours profiles, Reno timecards, JZ
  category/weekly extraction, and monthly FAGL consolidation. See the
  [process index](../processes/index.md) for exact contracts and tests.
- CLI: `profiles`, `detect`, `describe`, `prepare`, `validate`, `batch`, `drop`,
  `reconcile`, `prepare-fagl`. FAGL requires its dedicated manifest command;
  detection, single-file prepare, batch and file drops do not consolidate it.
- Errors block new output; strict mode also blocks warnings. Source workbooks
  remain read-only. Reports record source hashes and diagnostic provenance.
  Ordinary reconciliation filters do not delete output rows; explicit exclusions do.
- Generic `--reference` checks column names/order only. FAGL's optional same-period
  reference compares all company tabs, headers, row order, values and numeric/text
  types, reporting stock-format differences separately.
- Reviewed row-keyed corrections, explicit duration units, audited table boundaries,
  weekly diagnostics, Dayforce exact-code matching/hash-bound refresh attestations,
  Taiwan continuity checks, and US/CBG combined source-audit reports are implemented.
- Windows build/drop tooling exists. The last logged EXE build/smoke is 2026-11-26
  for ten profiles; the current source changes, including JZ/FAGL, have not been
  rebuilt into or certified as a new EXE. `uv.lock` is tracked.

## Verified local sample evidence

| Flow | Implemented/local evidence | Remaining acceptance |
|---|---|---|
| FAGL | November 2026: 16833 / 665 / 8224 detail rows for 3600 / 5600 / 7600; 13 summary exclusions; all 231498 reference data-cell values/types match. Independent saved-file check covers 231525 cells including headers, all stock formats `0.00`, per-currency totals and unchanged source/reference/manifest hashes. | Approved sanitized real-layout fixture and receiving-schema/operational acceptance; TD-024 / EP-0011. |
| JZ | Received 2026 weekly matrix supported; direct hours are Paid and next-row OT is separate. Week 8 template: 48/48 values/types, 40/40 data formats match. Week 46: five rows, Paid 18717.99 / OT 69.00. | Sanitized golden and operational acceptance; other years need reviewed mapping. TD-003 / EP-0001. |
| CBG | Requested November 21 run used inspected file-specific configs: Core 272 rows / 14 columns, SSI 8 / 22; independent 3984-cell comparison and weekly sums pass. Combined 2730.29 regular/straight / 67.46 OT remains provisional. | Bundled footer/header/filter contracts remain unresolved; local overrides did not update shipped profiles. TD-019/021/022/023. |
| GBR | Synthetic exact-header/date/number-format contract and weekly totals verified. | Raw export and approved prepared workbook not supplied; TD-004 / EP-0009. |
| CCB | Local formatting run retained 2676 rows and 11 RGB fills; Number `0.00` and AutoFilter verified by file inspection. | Stable approved correction key and destination acceptance; TD-005. |

FAGL artifacts: ignored `data/fagl_output/FAGL_MM_RECON.XLSX`, adjacent quality
JSON and `data/fagl_review/saved_output_verification.json`.
[EP-0011](../exec-plans/active/EP-0011-fagl-workbook-preparation.md) and the
[FAGL runbook](../processes/fagl.md) define reruns and explicit YYYYMM.
JZ/CBG evidence: [JZ review](../quality/JZ_WK46_REVIEW.md),
[CBG review](../quality/CBG_WE20261107_REVIEW.md). Local samples are not committed
as approved sanitized production fixtures.

## Latest repository verification

The 2026-12-04 documentation-refresh verification recorded **616 passed,
2 skipped in 29.90s**, including 44 FAGL tests; documentation **PASS**
(64 Markdown files / 11 mirrored profiles); Ruff **PASS**. Exact commands/results
are appended to the execution log. This refresh changed documentation only.
Use workspace-local `UV_CACHE_DIR=.uv-cache` and offline uv when relying on the
installed environment. File-level checks do not establish Excel UI behavior.

## Open work and next actions

1. [EP-0001](../exec-plans/active/EP-0001-source-contract-certification.md): obtain
   approved sanitized fixtures and receiving contracts across all eleven profiles.
   Use existing JZ/FAGL comparisons rather than reopening resolved sample semantics.
2. [EP-0011](../exec-plans/active/EP-0011-fagl-workbook-preparation.md): M1–M4 done;
   M5 operational/sanitized-fixture acceptance remains open. No BW work is planned.
3. [EP-0007](../exec-plans/active/EP-0007-manual-parsing-corrections.md) and
   [EP-0009](../exec-plans/active/EP-0009-gbr-output-contract.md): engineering done;
   remaining real contracts and GBR sample acceptance stay open.
4. [EP-0002](../exec-plans/active/EP-0002-harness-guardrails.md): docs/link/mirror
   checks work; full semantic schema, import-boundary enforcement and CI remain.

Run reports/output are separate files, concurrent generic targets remain a risk,
report redaction/retention is external, and large-file performance is uncharacterized.
See the [debt tracker](../exec-plans/tech-debt-tracker.md) for closure conditions.
