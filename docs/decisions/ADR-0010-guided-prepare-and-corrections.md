# ADR-0010 — Shared guided prepare and reviewed corrections

**Status:** accepted  
**Date:** 2026-12-10  
**Supersedes:** ADR-0009's drop-only prompting restriction

## Context

CCB's guided drop omitted the reviewed corrections file, while `prepare` could
only report missing parameters. The operator requested this YAML choice and a
pleasant terminal library. The example file is illustrative, not business approval.

## Decision

Reuse `interactive.resolve_input` for terminal `prepare` and drops, with explicit
`--interactive` / `--no-interactive`. Redirected prepare retains its existing
noninteractive route. Validate/batch/detect and processing functions never prompt.
Profiles with `manual_review` offer an existing corrections YAML or explicit
`none` when overrides were not supplied. Enter selects the displayed repository
example only when it exists; no file is silently loaded. Preview row keys and
old/new values, retain the hash at selection, and keep all engine checks.

Declare Rich as a direct dependency for literal-safe tables, panels and status.
Keep line-based input, bounded retries, skip/cancel/EOF, and plain redirected
output. Neither a new approval step nor a business-rule editor is introduced.

Honor a single-source profile's optional exact `source_sheet` in both detection
and the engine. Precedence is CLI `--sheet`, then config, then compatible layout.
Configured selections never cause a sheet question or fall back when absent.
`output.sheet` continues to name only the generated tab. Bundled CCB leaves
FTE/Temp scope unset until reviewed; the user explicitly rejected redundant
questions for values already defined in config.

## Consequences

Existing terminal prepare runs may now ask for missing details. Scripts can use
`--no-interactive`; complete explicit options are reused. A correction that does
not uniquely match, has the wrong old value or violates validation still blocks.
No totals are silently recalculated. No source/destination contract is approved.

## Evidence

[EP-0015](../exec-plans/completed/EP-0015-guided-preparation.md),
[guided preparation tests](../../tests/test_guided_prepare.py) and the
[CCB process contract](../processes/ccb.md).
