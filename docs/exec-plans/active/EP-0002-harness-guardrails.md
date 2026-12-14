# EP-0002 — enforce documentation and configuration guardrails

**State:** active

**Updated:** 2026-12-04

**Linked debt:** TD-002, TD-006, TD-011

**Owner:** unassigned

## Objective

Agents can navigate the repo from a short entry file and automatically detect broken local Markdown links, missing per-profile runbooks and drift between development and packaged YAML copies. Later milestones extend guards to full schema validation, static dependency checks and CI.

## Baseline and scope

Original baseline (2026-11-23): v0.1.0, ten profiles / 19 tests. Current source: eleven profiles including dedicated FAGL; current checks live in [state](../../progress/CURRENT_STATE.md). No formal docs linter or dependency boundary enforcement in original CLI. This plan adds a lightweight stdlib documentation check; it does not change business file-preparation behavior.

## Current repository facts

`AGENTS.md` maps to `docs/index.md`; per-profile docs are in `docs/processes/`; `config/profiles` and `src/factoryprep/profiles` are duplicated configuration directories; `scripts/check_docs.py` checks local links, required docs, all eleven runbooks, mirror equality and entrypoint size. Consumed-structure/config-negative tests and FAGL-specific guards exist; full semantic coverage remains M3. Documentation status refresh is maintenance under M1/M2, not a new runtime feature.

## Unknowns and human decisions

CI provider and repository branch protections are not supplied. Do not assume GitHub Actions or require access to a remote repository; local checks are sufficient for now.

## Milestones / Progress

- [x] M1 — short entrypoint, docs index, architecture map, process docs and debt tracking.
- [x] M2 — local checker for links, process coverage, and profile mirror consistency.
- [ ] M3 — typed YAML/schema rules with negative profile tests and migration documentation.
- [ ] M4 — static dependency/import boundaries and size/quality conventions with actionable failures.
- [ ] M5 — CI integration once platform and organization constraints are known.

## Step-by-step design

Keep checker in `scripts/check_docs.py` with zero extra runtime dependencies; expand it incrementally. Introduce a formal profile schema only after acceptance against real fixtures to avoid prematurely constraining legitimate formats. Dependency rule: CLI→engine or dedicated FAGL orchestrator→pipelines/shared helpers; avoid process-to-CLI reverse edges. Add automated tests for checker itself before changing its behavior.

## Verification and acceptance

`uv run python scripts/check_docs.py` returns exit 0 and reports eleven profile/runbook matches, no broken Markdown links and no YAML-copy drift. `uv run pytest -q` remains green. Later milestones require new tests proving bad YAML/import edges fail with clear diagnostics.

## Evidence / execution log

2026-12-04: reconciled README, architecture/design, current state, scorecard,
reliability/gates and active plans with JZ/CBG/FAGL evidence. Removed obsolete
current claims while retaining dated execution history and completed plans/ADRs.
No runtime/YAML/source workbook changes in this refresh. Required-check results
are recorded in the execution log: 616 passed / 2 skipped in 29.90s; docs PASS
(64 Markdown files / 11 profiles); Ruff PASS. M3–M5 remain open.

2026-11-23: baseline `PYTHONPATH=src pytest -q --disable-warnings --maxfail=1` → `19 passed in 0.63s`. Checker result recorded in `docs/progress/EXECUTION_LOG.md` after packaging.

## Decisions

2026-11-23: opt for small executable local integrity checks over heavy new tooling. Defer CI configuration until host service is known.

## Risks / rollback

Checks must not mutate code or raw inputs. If checker produces a false positive, document repro in this plan, fix test/checker, and retain integrity guarantees.

## Next step

Implement and validate full profile schema lint and boundary tests; keep this plan active until independently enforceable.

2026-11-25 update: [EP-0004](../completed/EP-0004-validation-coverage.md) adds structural
validation and config-negative tests. M3 remains open: unknown keys and semantic
cross-field/processor relationships are not fully validated before source parsing.

2026-12-07: [EP-0013](../completed/EP-0013-fail-closed-operations.md) adds known-key
and duplicate-key rejection across profiles/overrides/manifests, consumed-type
checks, exact Reno/JZ output schemas, ignored-option rejection, and explicit batch
preflight. M3 remains open for full business/semantic schema acceptance; runtime
source-dependent checks are documented in the quality gate. M4/M5 are unchanged.
