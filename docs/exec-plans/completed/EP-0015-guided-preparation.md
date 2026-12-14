# EP-0015 — CCB corrections and pleasant guided preparation

**State:** completed  
**Updated:** 2026-12-10  
**Linked debt:** TD-005, TD-027  
**Owner:** unassigned

## Objective

An operator can use `prepare --profile ccb --input SOURCE.xlsx --interactive`,
choose the worksheet and Saturday, and select a reviewed corrections YAML,
including `config/examples/approved_corrections.yaml`. Rich presents readable
choices, a resolved-input summary and preparation status for prepare and drops.

## Baseline and scope

Version 0.1.0 already guides drops but prepare never prompts. Preserve existing
uncommitted work, read-only inputs, numeric semantics and blocking quality gates.
No SAP/BW, refresh, business-rule creation or destination integration.

## Current repository facts

`interactive.resolve_input` resolves sheet/week/Dayforce evidence. It accepts
explicit overrides but omits a CCB corrections question. The example YAML has
illustrative keys and a 65.75 to 75.75 correction, not an approved real-source key.
`engine.run` already checks unique row matches, expected values and input hashes.
Rich is installed transitively through Typer; make it an explicit dependency.

## Unknowns and human decisions

Real correction keys and destination acceptance remain external (TD-005).
Offer the example only when present; require an explicit answer to use it.
Operators may answer `none` to retain the source values and existing checks.

## Milestones / Progress

- [x] M1 — inspect existing routes, contracts, example, tests and dependency.
- [x] M2 — shared Rich interaction, corrections choice, guided prepare and tests.
- [x] M3 — documentation, required checks, EXE rebuild and standalone smoke.

## Step-by-step design

1. Add a terminal presentation module with literal-safe Rich text, numbered
   tables, panels and a terminal-only spinner; preserve redirected plain output.
2. Extend shared resolution to ask profiles declaring manual review for an
   existing corrections YAML or explicit `none`. Validate schema/profile and
   show the correction values before running; retain exact-row engine checks.
3. Let prepare use shared resolution in a terminal or with `--interactive`;
   `--no-interactive` preserves scripted behavior. Keep validate/batch APIs quiet.
4. Update CCB mirrored YAML comments/process, operations, architecture and ADR;
   add regression cases for applied/rejected corrections, cancellation, supplied
   values, provenance, literal paths and no-hang redirected behavior.
5. Honor optional exact profile `source_sheet` throughout detection/engine and
   record config provenance, with CLI `--sheet` precedence and no fallback.
   Keep bundled FTE/Temp scope unset; output.sheet is an output name only.

## Verification and acceptance

Run focused interactive/CLI tests, `uv run pytest -q`,
`uv run python scripts/check_docs.py`, `uv run ruff check src tests` and
`scripts/build_exe.ps1`. Use local uv cache/offline installed packages.
Synthetic saved output must show one approved replacement and unchanged source;
ambiguous or wrong-old corrections must block. EXE smoke must exercise CCB YAML.
No real-source or receiving-desktop certification is required or claimed here.

## Evidence / execution log

2026-12-10 — baseline inspected; no source workbook changed.

2026-12-10 — initial focused suites 91 passed; guided corrections suite 61 passed
with existing drop regressions. Initial full suite before source_sheet follow-up:
828 passed, 3 skipped in 81.32s; Ruff passed. Added source_sheet on user feedback
about avoiding questions for configured values; final verification pending below.

Final checks with workspace-local UV_CACHE_DIR and offline uv: focused guided/
drop/config suite 169 passed; full pytest **840 passed, 3 skipped in 124.09s**;
Ruff **PASS**; docs **PASS**, 71 Markdown files / 11 mirrored profiles.
Rebuilt current EXE with scripts/build_exe.ps1 and passed extended standalone
smoke including guided CCB prepare/drop, exact correction, and configured Temp
selection without a sheet question. EXE: 17899515 bytes; SHA-256
787e502294e9a9167d0d6b1e45925e1ada2e39ffae82f613e76147ecd951c8cf.
Optional tzdata hidden-import warning persists; no workflow uses ZoneInfo.

Real PTY synthetic CCB run selected configured Temp, asked only for the missing
Saturday, displayed the correction and Rich summary, exited 0 with PREPARED.
Saved source kept 65.75, output held 75.75, and source/report hashes matched.
Ignored fixture/evidence: data/reports/guided_prepare_20261210/.
No new real-source, Explorer-drag or receiving-desktop acceptance is claimed.

An initial Rich upper bound below 15 could not resolve offline because the
installed/locked version is 15.0.0; corrected to >=13,<16 without downloading.
One initial test's closed capture stream was corrected; focused rerun passed.

## Decisions

Use Rich (already in the lockfile) for panels, tables and status. Continue bounded
line-based answers, skip/cancel/EOF behavior and per-file resolution. Make prepare
terminal-aware while keeping explicit noninteractive operation available.

## Risks / rollback

An example may not match the real workbook; label it as illustrative and keep
unique-row/old-value checks. Styling must never interpret workbook names as
markup. Revert presentation/shared prompting and direct dependency together to
return to the previous drop-only experience. Existing engine API stays unchanged.

## Next step

Engineering acceptance is complete. Use the rebuilt EXE for receiving-desktop
acceptance under EP-0014/TD-027. TD-005 still needs approved real correction keys;
the illustrative YAML and synthetic fixture do not close that business contract.
