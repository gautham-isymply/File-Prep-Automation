# Architecture decision records (ADRs)

A decision is not a work ticket. Keep historical accepted decisions immutable; add a superseding ADR if the decision changes. Each record contains status, date, context, decision, consequences and evidence.

| ADR | Decision |
|---|---|
| [ADR-0007](ADR-0007-fagl-consolidation.md) | Explicit three-source FAGL consolidation and gated workbook publication |
| [ADR-0001](ADR-0001-preparation-only.md) | Prepare files only; BW and surrounding operations excluded |
| [ADR-0002](ADR-0002-profile-pipeline-boundary.md) | YAML profile + limited processing strategies |
| [ADR-0003](ADR-0003-quality-gate.md) | Failed quality gate never replaces candidate; reviewed overrides only |
| [ADR-0004](ADR-0004-week-boundary.md) | Sunday–Saturday convention with discrepancy noted |
| [ADR-0005](ADR-0005-jz-provisional-source.md) | JZ staged input until raw HC contract verified |
| [ADR-0006](ADR-0006-explicit-source-audits.md) | Explicit parsing contracts and local combined source audits; raw HC remains uncertified |
