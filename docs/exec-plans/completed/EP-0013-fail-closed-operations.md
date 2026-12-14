# EP-0013 — Fail closed at preparation boundaries

**State:** completed  
**Updated:** 2026-12-07  
**Linked debt:** TD-002, TD-012, TD-026  
**Owner:** unassigned

## Objective

Operators get blocking warnings by default, explicit configuration errors instead
of ignored instructions, and protected source/evidence paths across operations.
Negative tests enumerate the supported failure boundaries and preserve existing
files on failure.

## Baseline and scope

Package 0.1.0; eleven profiles and four strategies. Existing uncommitted CBG
Validation-sheet work is preserved. Scope is local preparation, configuration,
batch/drop and source-report reconciliation; no downstream integrations.

## Current repository facts

Baseline: `engine.run` and CLI commands defaulted to `strict=False`; batch read unchecked
YAML; profile/override YAML silently overwrote duplicate keys. Generic path
checks omitted references/overrides/profiles and used a predictable temporary name.
Several tabular check columns were silently skipped when absent. Reconciliation
accepted truthy confirmation strings and missing issue lists.

## Unknowns and human decisions

Real source/destination contracts in EP-0001 remain unresolved. This work cannot
invent their values or certify production. An explicit warning opt-out permits
reviewed candidate generation, with the opt-out recorded in the report.

## Milestones / Progress

- [x] M1 — inspect operational and parsing boundaries and preserve baseline work.
- [x] M2 — implement explicit gates and negative regression cases.
- [x] M3 — update canonical docs/process contracts, run repository checks.

## Step-by-step design

1. Reject duplicate/unknown YAML keys and invalid batch shapes before execution.
2. Make warnings blocking by default through CLI/API, retaining an explicit
   `--allow-warnings` / `strict=False` compatibility route.
3. Protect all declared inputs from output/report aliases, use unique staging,
   recheck input hashes before success, and preserve literal XLSX strings.
4. Block missing validation columns and unheaded/overflow data; reject incomplete
   or internally inconsistent component audit evidence.
5. Retain Reno employee names with Week/Date prefixes, reject truncated day cells
   and multiple Total columns, and document remaining business/host evidence gaps.

## Verification and acceptance

Synthetic tests cover defaults and opt-out, malformed YAML/config/batch, path
aliases and source changes, writer failure, silent cell loss, incomplete checks,
and malformed reconciliation evidence. Run `uv run pytest -q`,
`uv run python scripts/check_docs.py`, and `uv run ruff check src tests` using the
local cache/offline environment. Report each actual result; no production claim.

## Evidence / execution log

2026-12-07: inspection confirmed the baseline gaps above; no source workbook edits.

- Initial integration exposed one missing allowed key, then 93 failures against
  previously permissive test expectations (538 passed / 2 skipped). Transformation
  tests now explicitly select warning exceptions; policy defaults have their own
  tests. Subsequent failures exposed repeated-target test assumptions and sandbox
  denial of hard-link creation; those are corrected or explicitly conditional.
- Final `UV_CACHE_DIR=.uv-cache UV_OFFLINE=1 uv run pytest -q -rs`:
  **766 passed, 3 skipped in 45.72s**, exit 0. Two SGP blank cases are intentionally
  inapplicable; real hard-link creation is denied by the sandbox (TD-026).
- `uv run ruff check src tests`: **PASS**, exit 0, with the same offline/cache env.
- `uv run python scripts/check_docs.py`: **PASS**, 67 Markdown files / 11 mirrored
  profiles; final post-move check recorded in the execution log.
- Tests cover default/explicit policies, config/batch/parser failures, lexical path
  aliases, changed evidence, publication failures, literal strings, corrections,
  Reno row/header cases and incomplete combined-audit evidence. No EXE rebuild,
  real-source rerun or receiving-system certification was performed.

## Decisions

2026-12-07: fail closed by default is the user's requested behavior change.
Explicit warning overrides remain visible and never bypass ERRORs.

## Risks / rollback

Existing warning-bearing invocations will fail until contracts are resolved or
warnings are explicitly allowed. Output/report remain separate publications
(TD-012); no claim of a cross-file transaction or concurrency certification.
Real hard-link behavior remains unverified on this host (TD-026).
Rollback only this plan's changes, retaining pre-existing CBG work.

## Next step

Engineering acceptance is complete. Continue EP-0001 business certification and
TD-002/012/026 closure with their required external/platform evidence.
