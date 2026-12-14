# ADR-0008 — Fail-closed defaults and explicit candidate exceptions

**Status:** accepted  
**Date:** 2026-12-07  
**Supersedes:** ADR-0003's permissive warning default only.

## Context

The user requested fail-by-default operations and unambiguous documentation/tests.
Warnings previously allowed output unless strict mode was selected, even for
missing diagnostic evidence or provisional source contracts. YAML typos, unchecked
batch options and incomplete report evidence could also be silently accepted.

## Decision

CLI/API preparation and validation block WARNINGs by default. Reviewed candidate
generation may explicitly allow warnings, with policy and INFO evidence recorded;
ERRORs always block. Batch exceptions require command and job opt-in. Reconciliation
requires warning-free component reports and explicit consistent evidence.

Reject duplicate/unknown YAML instructions and malformed manifests. Protect all
declared input/evidence paths. Fresh candidate publication refuses an existing
target; replacement requires explicit overwrite after validation. Preserve prior
outputs on failure. Keep the detailed policy in the
[quality gate](../design-docs/QUALITY_GATES.md).

## Consequences and evidence

Previously permissive invocations can now fail. Operators must resolve warnings
or explicitly acknowledge them; that acknowledgement is not certification.
Transformation tests use explicit `strict=False` where warning-bearing synthetic
layouts are intentional; default acceptance has separate negative coverage in
[boundary tests](../../tests/test_fail_closed.py).
Output/report publication remains separate (TD-012), and external business
contracts remain unresolved under EP-0001. Historical ADR-0003 is unchanged.
