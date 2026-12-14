# ADR-0012 — Single-EXE distribution uses embedded defaults

**Status:** accepted  
**Date:** 2026-12-11  
**Supersedes:** ADR-0011 implicit adjacent config precedence and exported YAML

## Context

The operator requests a build containing only the EXE with profiles and approved
corrections embedded. Embedding already exists, but exporting copies and silently
preferring adjacent YAML makes behavior depend on extra files.

## Decision

The standard build writes only dist/singlefile/factoryprep.exe. Keep source YAML
and package all eleven mirrored profiles plus approved correction assets inside
the EXE. Check mirrors before packaging. Default discovery always uses embedded
profiles/assets, even if an old config folder exists nearby. Explicit --config-dir
and --overrides remain supported for intentional operator/developer use.

## Consequences

Distribute one executable; changing embedded defaults requires a rebuild. No old
config folders are deleted automatically. Source-specific refresh evidence and
reporting-month assertions are still required where the existing contracts need
them; packaging does not invent these facts or change gates/transformations.

## Evidence

[EP-0017](../exec-plans/completed/EP-0017-single-exe-build.md),
[standalone smoke](../../scripts/smoke_exe.py) and
[automatic tests](../../tests/test_automatic.py).
