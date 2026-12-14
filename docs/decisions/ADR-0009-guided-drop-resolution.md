# ADR-0009 — Filename evidence and guided drop inputs

**Status:** accepted
**Date:** 2026-12-09

## Context

The user requested filename-based configuration selection and terminal questions
for missing inputs, approved EP-0014 and supplied files organized by workflow.
Headers alone cannot distinguish the Dayforce twins; several workbooks contain
multiple compatible sheets or workflows. Arbitrary first-match selection is unsafe.

## Decision

Use optional validated regexes in mirrored profiles, full-matched against normalized
basename stems, with compatible source layouts required. A unique supported name
and layout may distinguish a Dayforce variant. Unknown or overlapping names and
layout conflicts require explicit selection; no required-header-count ranking
establishes business precedence. Parent directories never choose a profile.

Only the drop adapter prompts, automatically when stdin/stdout are terminals or
explicitly requested. Processing APIs, prepare/validate/detect and batch remain
noninteractive. Collect workflow, sheet, period and existing refresh evidence;
never request fabricated hours or silently approve mappings/warnings. Keep
input provenance and recheck hashes after questions. FAGL retains its separate
manifest route; legacy XLS retains its separate-XLSX export requirement.

## Consequences and evidence

Exact reviewed Dayforce names can resolve formerly ambiguous header matches.
Generic names remain ambiguous. New conflicts may require explicit flags in scripts.
Missing required drop inputs fail promptly without a terminal; per-file skip/cancel
is explicit. Default warning/error and publication gates from ADR-0008 remain.
`tests/test_interactive_drop.py`, executable/CLI and JZ tests exercise selection,
questions, cancellation and source preservation. Real Dayforce exports, recurring
filename variants and operational Explorer acceptance remain separately evidenced
under EP-0014 and TD-027; this decision does not certify source business semantics.
