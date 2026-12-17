# Architecture decision records (ADRs)

A decision is not a work ticket. Keep historical accepted decisions immutable; add a superseding ADR if the decision changes. Each record contains status, date, context, decision, consequences and evidence.

| ADR | Decision |
|---|---|
| [ADR-0020](ADR-0020-cbg-invoice.md) | Publish the two automatic CBG components as one workbook |
| [ADR-0019](ADR-0019-reno-weekends.md) | Warn and write zero hours for absent Reno weekend dates |
| [ADR-0018](ADR-0018-reno-load-gate.md) | Validate the full Reno load week and match the supplied workbook formatting |
| [ADR-0017](ADR-0017-reno-missing-sunday.md) | Operator-approved zero Paid Hours for a missing Reno Sunday |
| [ADR-0016](ADR-0016-reno-week-template.md) | Seven Sunday–Saturday Reno output rows and the supplied template headings |
| [ADR-0015](ADR-0015-reno-picked-sheet.md) | Desktop picker and partial date coverage on the operator-selected Reno sheet |
| [ADR-0014](ADR-0014-reno-and-taiwan-calendars.md) | Reno uniquely dated cross-sheet weeks and dual decimal evidence; user-confirmed rolling Taiwan calendar |
| [ADR-0013](ADR-0013-evidenced-source-policies.md) | Conditional inactive-row/footer rules, approved Core scope, reviewed JZ route and exact-source FAGL month |
| [ADR-0012](ADR-0012-embedded-default-distribution.md) | Single EXE with embedded profiles/corrections; adjacent YAML ignored unless explicitly selected |
| [ADR-0011](ADR-0011-automatic-drop-policy.md) | Default prompt-free profile policy, automatic periods/assets/companions, fail-fast drops and configured FAGL grouping |
| [ADR-0010](ADR-0010-guided-prepare-and-corrections.md) | Share guided terminal prepare/drop, reviewed corrections choice and Rich presentation |
| [ADR-0009](ADR-0009-guided-drop-resolution.md) | Filename/layout evidence and guided terminal input for drops; other commands stay noninteractive |
| [ADR-0008](ADR-0008-fail-closed-defaults.md) | Warnings block by default; explicit candidate exceptions, configuration and publication gates |
| [ADR-0007](ADR-0007-fagl-consolidation.md) | Explicit three-source FAGL consolidation and gated workbook publication |
| [ADR-0001](ADR-0001-preparation-only.md) | Prepare files only; BW and surrounding operations excluded |
| [ADR-0002](ADR-0002-profile-pipeline-boundary.md) | YAML profile + limited processing strategies |
| [ADR-0003](ADR-0003-quality-gate.md) | Failed quality gate never replaces candidate; reviewed overrides only |
| [ADR-0004](ADR-0004-week-boundary.md) | Sunday–Saturday convention with discrepancy noted |
| [ADR-0005](ADR-0005-jz-provisional-source.md) | JZ staged input until raw HC contract verified |
| [ADR-0006](ADR-0006-explicit-source-audits.md) | Explicit parsing contracts and local combined source audits; raw HC remains uncertified |
