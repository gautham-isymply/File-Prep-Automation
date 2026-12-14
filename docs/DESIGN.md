# Design overview

**Reviewed:** 2026-12-04. **Target:** one repeatable command per preparation run, profile-driven transformation and validation, candidate output, and machine-readable audit report. Ten hours profiles use single-source runs; FAGL combines three explicit sources into one workbook. Current implementation and unverified requirements are distinguished in [state](progress/CURRENT_STATE.md).

The CLI is a *preparation and quality gate*, not an integration service. It does not call SAP BW, refresh Excel external queries, send reminders, or validate PBI. Inputs are untrusted. Profile YAML is reviewed code, not a workbook-provided instruction. A run is deterministic conditional on file bytes, profile, selected sheet, specified week, reference, overrides, Python/dependency versions.

## Minimal modules

- Readers/writers `io.py` support xlsx/xlsm/csv/tsv input and single/multi-sheet XLSX or CSV output; cached formula values are the default. FAGL exposes formulas for rejection and resolves custom indexed/RGB fills.
- `detect.py` and `config.py` select/load the profile (no inferred JZ paid/OT mapping).
- `engine.py` dispatches to `tabular`, `reno`, or `jz` and gates output based on `RunReport`.
- `fagl.py` orchestrates three manifest-mapped exports with explicit YYYYMM, summary controls and one gated workbook; `pipelines/fagl.py` owns inventory-specific parsing.
- Profile rules control header aliases, drops, date display, numeric conversions, reconciliations, and narrow exclusions.
- Generic `--reference` compares output headers only. FAGL's same-period reference compares ordered tabs, rows, values and numeric/text types; it does not certify a receiving schema.

See [architecture](../ARCHITECTURE.md), [module contracts](design-docs/MODULE_CONTRACTS.md), [profile contract](design-docs/PROFILE_CONTRACT.md), and [issue contract](quality/REPORT_CONTRACT.md). Source-derived process differences live in [processes](processes/index.md).

## Constraints and decisions

| Decision | Record |
|---|---|
| Separate source QA from BW | [ADR-0001](decisions/ADR-0001-preparation-only.md) |
| Use YAML and limited processing strategies | [ADR-0002](decisions/ADR-0002-profile-pipeline-boundary.md) |
| Stop on errors / audited corrections only | [ADR-0003](decisions/ADR-0003-quality-gate.md) |
| Sunday-to-Saturday and source discrepancy | [ADR-0004](decisions/ADR-0004-week-boundary.md) |
| Do not guess JZ HC mapping | [ADR-0005](decisions/ADR-0005-jz-provisional-source.md) |
| Explicit units, source attestations and combined weekly audits | [ADR-0006](decisions/ADR-0006-explicit-source-audits.md) |
| Three-source FAGL consolidation with gated workbook publication | [ADR-0007](decisions/ADR-0007-fagl-consolidation.md) |

Implemented provenance includes source hashes, retained source rows and exclusion
audits; coverage differs by processor. Proposed additions remain receiving-schema
descriptors, approved sanitized golden fixtures, full semantic profile lint,
complete derived-row lineage, and transactional/redacted audit artifacts. Track
these in [debt](exec-plans/tech-debt-tracker.md) and
[active plans](exec-plans/index.md).
