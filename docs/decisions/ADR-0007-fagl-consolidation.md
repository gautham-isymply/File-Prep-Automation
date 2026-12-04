# ADR-0007 — Explicit multi-source FAGL consolidation

**Status:** accepted

**Date:** 2026-12-04

## Context

FAGL preparation consumes three company exports and publishes one ordered
three-tab workbook. Existing `engine.run`, batch and file-drop contracts process
one source and one prepared sheet per run. Sequential publication could leave a
partial monthly workbook. The user authorized implementation of EP-0011 and
confirmed full rebuilds with an explicit YYYYMM.

## Decision

Add `prepare-fagl` with explicit manifest mappings, a dedicated orchestrator and
FAGL processor. Reuse `Prepared` per sheet and `RunReport` per workbook, adding
per-source diagnostics rather than changing existing report fields. Add an
ordered multi-sheet writer and palette-resolved cell-fill metadata. Single-file
commands and detection do not route to FAGL. Every company must pass before
atomic publication of the complete workbook. Keep all SAP extraction/loading
outside FactoryPrep.

## Consequences and evidence

Existing hours flows retain their interfaces. FAGL mappings are explicit and
report source hashes, period assertion and row-level summary exclusions. The
manifest is the report's input path; component issues carry actual export paths.
The reader supports a declared sheet and formula-visible mode for guarded FAGL
inspection. Windows publishes fresh targets by rename, refusing existing targets;
explicit overwrite uses replace. POSIX fresh targets use a same-volume hard link.
No cross-platform hard-link permission is assumed on Windows.

See [EP-0011](../exec-plans/active/EP-0011-fagl-workbook-preparation.md),
[process contract](../processes/fagl.md), and `tests/test_fagl.py` for acceptance.
Supplied files support local comparison, not downstream certification.
