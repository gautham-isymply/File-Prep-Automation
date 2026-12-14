# ADR-0011 — Explicit unattended policy replaces default questions

**Status:** accepted  
**Date:** 2026-12-10  
**Supersedes:** ADR-0009/0010 default question behavior and drop-only FAGL routing

## Context

The operator requires drag-and-process without sheet/week/correction questions
across all flows. EP-0015 exposed questions but did not encode the needed defaults.
Some data can be inferred mechanically; business/calendar/freshness ambiguity
must still stop instead of being hidden by guesses or warning exceptions.

## Decision

Add strict `automation` sections to all mirrored profiles. A separate automatic
resolver selects compatible jobs/sheets, derives periods under explicit policy,
loads the designated corrections asset or source-sidecar evidence, and records
origin/hash provenance. Configured companion groups permit both CBG components;
unrelated ambiguity fails. CLI sheet/week/overrides take precedence. Default
prepare/drop never read stdin. Guided questions remain an explicit --interactive
legacy opt-in; explicit prepare --no-interactive retains CLI-only execution.

CCB uses the saved run's Temp scope and an explicit latest-source-week policy,
plus the user-designated corrections YAML. Recurring corrections still require
exact row/old-value matches. Period policy does not delete tabular rows.
JZ uses only the configured calendar and named source week; Reno never invents
missing dates. Source-only dates spanning multiple unconfigured windows fail.

Bundle the corrections asset; optionally load editable config beside the EXE.
Use xlrd for read-only cached XLS values/types/formats; reject unreadable inputs
and reader warnings. Never execute Excel or require a source conversion/mutation.

A FAGL drop creates an explicit manifest from configured sibling filenames/sheet
and requires actual month configuration in the profile or a source-folder sidecar.
Keep run_fagl as the sole consolidation/quality/publication route, adding hashes
for automatic config/period evidence. Company/month are operator assertions.

Automatic execution stops at the first failure. Concise logs prioritize ERROR and
WARNING causes, show important audited exceptions/corrections, and point to full
JSON. The existing Explorer closing pause is a window-lifetime acknowledgement,
not a processing input. Processing never waits for missing run details.

## Consequences

Zero-question resolution does not approve bad/missing data. Existing strict
warning gates, numeric/correction rules and source/destination acceptance remain.
The per-flow readiness audit identifies actual sample blockers and one-time setup.
Changes to profile rules/assets must stay mirrored and be included in packaging.

## Evidence

[Readiness audit](../quality/DROP_READINESS.md),
[automatic tests](../../tests/test_automatic.py),
[EP-0016](../exec-plans/completed/EP-0016-prompt-free-drops.md).
