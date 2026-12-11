# Execution and verification log

Logs are append-only summaries of work performed locally. **Not** actual plant file-load runs. Report concrete commands/results; include failures and any environment limits.

## 2026-11-23 — original v0.1.0 baseline inspection

- Inspected uploaded `FactoryPrep_CLI_v0.1.0.zip`, local Python modules, two mirrored sets of ten YAML profiles, and factory manual (39 pages).
- Ran `cd /mnt/data/factoryprep_project && PYTHONPATH=src pytest -q --disable-warnings --maxfail=1` → `19 passed in 0.63s` (exit 0).
- Verified app code has no SAP BW integration. Confirmed `jz` accepts staged `{Category, Paid Hours, OT Hours}`, not arbitrary raw HC workbook.
- Identified unresolved manual specification gaps and encoded them as TD-001 through TD-016. This record does not imply validation against real employee-hours files.

## 2026-11-23 — harness documentation addition

- Added small `AGENTS.md`, architecture and design routing, 10 per-profile runbooks + per-business-unit JZ guidance, plans, ADRs, debt ledger, quality score, current state, security/reliability and source evidence map.
- Added a local documentation integrity check at `scripts/check_docs.py` to detect broken Markdown links, missing runbook coverage and mismatched package/development profile copies.
- **Verification:** results are recorded below by packaging check script (do not claim CI integration).

## 2026-11-23 — verification of the packaged working tree

- Ran `cd /mnt/data/factoryprep_harness && PYTHONPATH=src pytest -q --disable-warnings --maxfail=1` → `19 passed in 1.00s` (exit 0).
- Ran `cd /mnt/data/factoryprep_harness && python scripts/check_docs.py` → `Documentation check: 51 Markdown files, 10 profiles` and `PASS local links, required docs, profile runbooks, YAML copies, entrypoint size` (exit 0).
- Tried `ruff check src tests` → **not executed**, shell reported `ruff: command not found`. Ruff quality gate remains unverified; use `uv sync --extra dev` in an environment with package-registry access, then rerun.
- No actual employee/source workbook or approved destination schema was available for certification. The user-provided manual is **not** distributed in this zip.

## 2026-11-24 — supported workflow scope reduced

- Removed two retired workflows: dedicated processor and date-header detector, mirrored YAML files, dedicated tests, runbooks, batch example, manual evidence and shared documentation details. Retained eight profiles and generic file-format/validation helpers. Source workbooks were untouched.
- User-requested detail removal also applies to prior ADR prose; `ADR-0006` (removed when the scope-reduction commit was reverted) records the explicit scope change. Dated historical command evidence above remains historical.
- Initial `uv run pytest -q` and Ruff attempts could not spawn missing executables. Initial `uv sync --extra dev` failed on DNS; authorized network retry installed pytest 9.2.0 and Ruff 0.17.6. Commands used `UV_CACHE_DIR=.uv-cache` because the default sandbox cache was inaccessible. The shell's `python` alias was unavailable; the existing `.venv/Scripts/python.exe` worked.
- `uv run pytest -q`: **17 passed in 2.81s**, exit 0.
- `uv run python scripts/check_docs.py`: **PASS**, 51 Markdown files, 8 profiles; local links, runbooks, YAML mirror equality, entrypoint size verified.
- `uv run factoryprep profiles`: exit 0; exactly eight retained profiles listed.
- `uv run ruff check src tests --output-format concise`: exit 1, **66 findings**. Compared Ruff JSON diagnostics from each retained file against `git show HEAD:<path>` using UTF-8 stdin: original = 66, current = 66, new = 0. Existing lint debt tracked as TD-017; no unrelated lint refactor included.
- Case-insensitive repository text audit for retired workflow names: zero matches. `git diff --check`: exit 0.
- Scope removal is complete; real source/destination certification remains unverified. See `EP-0003` (removed when the scope-reduction commit was reverted).

## 2026-11-24 — ignore Python bytecode caches

- Added root `.gitignore` entries `__pycache__/` and `*.py[cod]`; no cache files were tracked. `git check-ignore` confirmed all three existing cache directories and a sample `.pyc` path are ignored.
- `uv run pytest -q`: 17 passed in 1.84s. `uv run python scripts/check_docs.py`: PASS, 51 Markdown files / 8 profiles. `uv run ruff check src tests --output-format concise --statistics`: exit 1, unchanged 66 existing findings (TD-017).

## 2026-11-25 — preparation and failure regression matrix

- Completed [EP-0004](../exec-plans/completed/EP-0004-validation-coverage.md). Added 418 synthetic cases (435 total) covering every profile with XLSX/XLSM/CSV/TSV and canonical/alias headers, each required header and numeric/date failure, profile operations and diagnostic totals, JZ mapping, correction safety, destination references, strict/validate gates, source/output integrity, write-failure cleanup, CLI exits and batch continuation.
- Malformed supported profile/correction structures and YAML now raise `ConfigError`; profile structure failures are tested before source parsing. Full semantic schema remains TD-002/EP-0002. Unknown extension keys are intentionally retained.
- Fixed quoted semicolon/pipe CSV fallback using header sniffing; invalid Excel ZIP containers now become audited preparation failures. All eight profile YAML files remain unchanged and byte-identical to embedded copies.
- `uv run pytest -q`: **435 passed in 19.67s**, exit 0. Earlier runs: 272 passed / 9 fixture failures, then 381 passed / 2 CSV regression failures; fixture construction and delimiter fallback were corrected before final verification.
- `uv run python scripts/check_docs.py`: **PASS**, 52 Markdown files / 8 profiles, exit 0.
- `uv run ruff check src tests`: exit 1, **63 findings in unchanged files**, down from 66. Scoped check of `config.py`, `io.py` and all four new test modules: **All checks passed**, exit 0. Existing TD-017 remains open; no unrelated lint refactor performed.
- `git diff --check`: exit 0. Commands used `UV_CACHE_DIR=.venv/uv-cache` after default sandbox cache access was denied; no escalation was needed.
- Source fixtures are synthetic temporary files; XLSM tests use macro-free workbook containers and do not certify VBA handling. No production/source/destination signoff claimed. The [test strategy](../quality/TEST_STRATEGY.md) maps processing steps to tests and records remaining assurance limits.
## 2026-11-25 — Windows executable and drag-and-drop

- Added a one-file console spec, optional build dependencies and Windows build script;
  updated tracked `uv.lock`. Shared launcher preserves CLI commands, routes bare file
  paths to `drop`, and holds an Explorer-owned console open, accounting for the
  one-file bootloader parent. Per-profile processing rules/YAMLs are unchanged.
- Drop adapter uses conservative detection, fresh sibling result folders, sequential
  processing and aggregate exit 2 on any failure. Sources and prior results are preserved.
- `scripts/build_exe.ps1`: exit 0 on Windows 11 x64 / Python 3.13.6 / PyInstaller 6.22.3;
  built `dist/factoryprep.exe` (17,820,006 bytes). Included standalone-copy smoke passed
  help, eight profile descriptions, explicit prepare/validate, repeated bare multi-file
  paths with spaces, mixed failures, JSON reports and source preservation.
- `uv run pytest -q`: **449 passed in 37.36s**, exit 0.
- `uv run python scripts/check_docs.py`: **PASS**, 53 Markdown files / 8 mirrored
  profiles, exit 0. Final `git diff --check`: exit 0 after trimming added EOF blanks.
- `uv run ruff check src tests --output-format concise`: **61 pre-existing findings**,
  exit 1 (TD-017; down from 63 after CLI import cleanup). Scoped Ruff of launcher,
  drop adapter, executable tests and smoke script: **PASS**, exit 0.
- Dependency install initially hit default-cache permissions and sandbox DNS failure;
  a permitted network retry with `UV_CACHE_DIR=.uv-cache` succeeded. Build used a
  workspace `PYINSTALLER_CONFIG_DIR` and passed without further escalation.
- Synthetic packaging acceptance is complete in [EP-0005](../exec-plans/completed/EP-0005-windows-executable.md).
  Manual Explorer gesture, console presentation on a receiving PC and production
  source/destination certification remain unverified.

## 2026-11-25 — reverted workflow removal and merged ongoing work

- User requested restoration by reverting `68db23f`. Saved all ongoing work with `git stash push --include-untracked`; created clean revert commit `8a9a0ad`. Reapplied the stash and resolved nine conflicts in ignore rules, config, indexes, state/log and quality docs. Preserved newer structural guards, CSV parsing fixes, executable/drop work and tests. Safety stash retained; original work remains uncommitted.
- All 27 originally modified tracked paths and 12 originally new files are present. Before final evidence updates, comparison against the stash showed 24 files unchanged and 15 intentionally merged/adapted. Existing build/dist artifacts remain unchanged; they predate restoration and must be rebuilt to include the restored profiles.
- Restored both mirrored profile pairs, Reno processor/detection/dispatch, dedicated tests, runbooks, examples, manual evidence and Taiwan debt. Kept newer Python/build ignore rules. Historical removal evidence remains dated in this log, with deleted-record links converted to plain identifiers.
- Adapted the ongoing validation matrix to nine named-column profiles, Taiwan CSV date/numeric output, and per-profile output extensions; Reno keeps its dedicated timecard test. Original profile YAML and business rules are unchanged. Standalone smoke inventory now expects ten profiles on a future rebuild.
- Initial required test command hit build-dependency DNS restrictions; an authorized network retry built the editable package. First integration runs had 470 passes and 17 Taiwan fixture failures caused by XLSX output paths; fixture extensions were corrected without changing production behavior.
- Final `uv run pytest -q`: **487 passed in 37.29s**, exit 0. `uv run python scripts/check_docs.py`: **PASS**, 54 Markdown files / 10 profiles, exit 0. CLI `profiles`: ten profiles including Reno and Taiwan.
- `uv run ruff check src tests --output-format concise`: **64 legacy findings**, exit 1; 61 from the saved working tree plus three in the restored Reno source. TD-017 updated. No production certification or rebuilt executable claim.
- Conflict-marker scan and `git diff --check` passed. Git conflict index entries cleared and all ongoing changes returned to unstaged/untracked state. See [EP-0006](../exec-plans/completed/EP-0006-restore-workflows.md).

## 2026-11-26 — reviewed supplied manual and planned parsing corrections

- User requested every process and a correction plan. Read actual `FactoryInsights_MANUAL_LOAD_Process.docx` from Downloads using ZIP/XML without modifying it; hash and paragraph evidence are in [EP-0007](../exec-plans/active/EP-0007-manual-parsing-corrections.md). Inspected available embedded Reno, JZ and SSI screenshots. Document instructions were process evidence, not authorization for external actions.
- Added a ten-workflow plan with manual facts, code-derived behavior, unresolved decisions, proposed edits and acceptance checks. No runtime, profile or test changes. Preserved pre-existing working-tree changes. Linked plan/state/evidence map and added TD-018–021 for Reno locale/date/status risks, CBG boundaries/numeric metrics, Dayforce weekly diagnostics and missing Core evidence.
- Initial uv extraction failed on default-cache permissions; used existing `.venv/Scripts/python.exe` for extraction. A contact-sheet attempt found Pillow unavailable; inspected original images directly. Three Core relationships targeted absent image files. Temporary extracted screenshots removed after review.
- With workspace-local `UV_CACHE_DIR=.uv-cache`, `uv run --offline pytest -q`: **487 passed in 18.68s**, exit 0. Existing synthetic tests do not validate proposed corrections or real source contracts.
- `uv run --offline python scripts/check_docs.py`: **PASS**, 55 Markdown files / 10 mirrored profiles, exit 0.
- `uv run --offline ruff check src tests --output-format concise`: **64 findings**, exit 1, consistent with existing TD-017. No lint fixes included in this documentation task.
- Proposed implementation remains open under EP-0007; real-source certification remains under EP-0001. No production or external-load certification claimed.


## 2026-11-26 — implemented manual parsing corrections (EP-0007)

- Implemented the engineering safeguards for ten workflows, with byte-identical development/embedded profiles and updated per-process docs, profile/report contracts and operations. Existing user changes were preserved; no original source workbook or supplied DOCX was modified.
- GBR has explicit per-column duration units and blocking ambiguous unformatted fractions. Numeric parsing rejects nonfinite/ambiguous comma values; Reno declares DMY/comma encoding and requires explicit blank/status semantics, selected date coverage and daily evidence. Multiple candidate headers/weeks block ambiguous selection. No missing Saturday or hours are invented.
- Tabular cleanup now checks designated/first-column summaries, exact repeated headers and explicit worksheet bounds with a removal ledger. Core requires Pay Code/Hours/Units and parses hours; SSI blocks ambiguous slash dates. Selected metric values cannot be silently omitted. CCB replacement values are revalidated and all three Reg/OT components have weekly metrics. Taiwan checks requested-week boundary gaps and warns on duplicate dates without deletion.
- Weekly diagnostic predicates retain monthly data. Dayforce exact code/label matching replaces substring filters/exclusions; malformed exclusion labels block. Missing source-owner refresh attestation now blocks normal/strict mode; hashes bind attestations to export bytes. Python performs no refresh. Reports include source hashes/date ranges and row audit.
- Optional JZ raw_cells extraction requires a complete reviewed sheet/week/category/cell contract, distinct Paid/OT cells, matching labels/week and numeric validity; provenance recorded. Default remains provisional staging. No actual HC map or Paid/OT derivation is supplied. Core missing department filters remain explicitly unconfirmed. Combined US/CBG source-audit command validates successful matching-week, scoped and confirmed components; US also needs matching refresh evidence. ADR-0006 documents the boundary.
- New synthetic adversarial cases cover layout/date/units failures, exact labels, source evidence, correction revalidation, source/report protection, combined US/CBG totals and raw JZ invalid mappings/values. Intermediate runs exposed changed-contract expectations, two test source/output path collisions and missing value diagnostics under the new refresh gate; corrected these and reran the full suite. Synthetic expected values are not manufactured business approvals.
- Migrated touched CLI options to Annotated Typer options and cleaned legacy imports/style; boolean numeric rejection retains a blocking field issue. TD-017 now closes with full Ruff evidence. Other source-contract debt remains open/in-progress, not certified.
- With workspace-local `UV_CACHE_DIR=.uv-cache`: `uv run --offline pytest -q` — **535 passed in 24.28s**, exit 0; `uv run --offline ruff check src tests` — **PASS**, exit 0. Additional Ruff check including `scripts/smoke_exe.py` also passed.
- `uv run --offline python -m PyInstaller --noconfirm factoryprep.spec` with workspace-local `PYINSTALLER_CONFIG_DIR=build/pyinstaller-config` — **PASS**, exit 0 (Windows 11 x64, Python 3.13.6, PyInstaller 6.22.3). Rebuilt `dist/factoryprep.exe`; no dependency/network escalation required.
- `uv run --offline python scripts/smoke_exe.py dist/factoryprep.exe` — standalone-copy synthetic smoke **PASS**: ten profiles/descriptions, prepare/validate, repeated multi-file paths, failure reports and source preservation, GBR fraction gate, Reno DMY/comma hours, Dayforce required/hash-bound evidence and combined US audit.
- `uv run --offline python scripts/check_docs.py` — **PASS**, 56 Markdown files / 10 mirrored profiles. `git diff --check` — **PASS** (line-ending normalization notices only).
- EP-0007 remains active: M2 and synthetic packaging complete; M1/M3/M4 still require sanitized real files, missing Core filter evidence, actual JZ mappings, locale/unit/status/calendar decisions, approved destination schemas and source-owner acceptance under EP-0001. No production, receiving-PC UI gesture or downstream-load certification claimed.


## 2026-11-26 — CCB Excel presentation (EP-0008)

- Fixed distinction between numeric cell values and Excel Number display. Mirrored CCB profiles request 0.00 on four hours columns, retain static Row Labels fills and enable AutoFilter across all retained output rows without active criteria. Source filters/hidden-row state and conditional-formatting rules are not propagated.
- Regression cases cover alias/dropped-column mapping, blank/summary removal, exact numeric precision/date format/fills, complete filter range, source hash and malformed output options. Initial targeted run exposed empty read-only cell fill=None; guarded it and all five targeted tests passed.
- With workspace-local UV_CACHE_DIR: `uv run --offline pytest -q` — **540 passed in 21.27s**; `uv run --offline ruff check src tests` — **PASS**.
- Re-ran user CCB command (same explicit sheet/week/source/output/report, offline): exit 0. Compared original versus regenerated output values: all 2676 data rows identical; source SHA256 unchanged. All four hours columns use 0.00; 11 RGB fills retained; filter A1:H2677. Verification script initially compared openpyxl StyleProxy objects directly; copied fill equality passed on follow-up. Metadata inspection, no Excel UI verification or destination certification. Raw files remain local/untracked.
- `uv run --offline python scripts/check_docs.py` — **PASS**, 57 Markdown files / 10 mirrored profiles. `git diff --check` — **PASS** (line-ending notices only).

## 2026-11-27 — GBR planning and output contract (EP-0009)

- Inspected supplied manual XML P75–125 and embedded screenshots. Confirmed DMY
  dates displayed `yyyymmdd`, bracketed source headers and Number hours display
  with two decimals. Image13 includes `#VALUE!`; P111 reverses a formula direction.
  Neither overrides the stated duration ×24 rule or independently checked arithmetic.
- Added validated opt-in `output.preserve_source_headers`; remap labels, row keys
  and date/number/fill formats only after canonical validation/reconciliation.
  Enabled for GBR and mirrored `0.00` hours formats. Added explicit bracketed
  department/job-description aliases after new tests exposed missing diagnostics.
- New nine-case GBR suite checks saved cell values/types/formats/order, CSV and
  native XLSX durations, weekly boundaries and independent REG/OT totals, retained
  leave/out-of-department rows, source hashes, errors and multiple matching sheets.
  Repeat preparation blocks ambiguous decimal fractions until explicit decimal
  units are supplied, then preserves values without ×24 again.
- Initial focused failures exposed the bracketed diagnostic mappings and an
  incorrect test expectation for ambiguous repeat inputs; corrected both.
  Focused rerun: **9 passed in 1.20s**. First full run: **4 failed, 545 passed in
  46.08s**, all old GBR alias-label expectations; updated container-matrix labels
  and numeric/date lookups to the retained-header contract.
- With workspace-local `UV_CACHE_DIR=.uv-cache`: `uv run --offline pytest -q` —
  **549 passed in 31.77s**, exit 0; `uv run --offline ruff check src tests scripts/example_gbr.py`
  — **PASS**, exit 0; `uv run --offline python scripts/check_docs.py` — **PASS**,
  58 Markdown files / 10 mirrored profiles. `git diff --check` PASS.
- `uv run --offline python scripts/example_gbr.py`: **PREPARED**, three synthetic
  rows under ignored `data/gbr-review/synthetic/`. Independently reopened output:
  headers/order, retained rows, date/numeric types/formats and source hash PASS.
  Selected REG = 15.316667, O1 = 0.566667, O2 = 0.25 from two selected rows;
  the PTO row remains in the output. No synthetic values are business approvals.
- EP-0009 remains active for actual source/approved-output comparison. No raw GBR
  export was supplied/found, no destination signoff, no Excel UI verification,
  no EXE rebuild and no integration work. TD-001/TD-004 remain open.

## 2026-11-26 — SGP attendance blank hours support

- User experienced 314 `NULL_VALUE` errors on real SGP attendance source (`Attendance 9 - 15 Nov 2026.xlsx`) where off-days/unworked normal and overtime hours were blank.
- Added `columns.allow_blank` support in `config.py` schema validation and `tabular.py` null check.
- Added `allow_blank: [NORM, OT]` to both `config/profiles/sgp.yaml` and embedded `src/factoryprep/profiles/sgp.yaml`.
- Added `test_sgp_allows_blank_norm_and_ot` in `tests/test_profiles.py` and updated `tests/test_validation_matrix.py` and `tests/test_config_failures.py`.
- Updated `docs/processes/sgp.md`, `docs/design-docs/PROFILE_CONTRACT.md`.
- Ran `scripts/check_docs.py`: **PASS** (57 docs, 10 profiles, mirror check verified).

## 2026-11-30 — resolve gbr/main merge and verify

- Fetched `origin/main` at `34c1ac4` and merged into `gbr` at `337922c`. Resolved CURRENT_STATE/EXECUTION_LOG conflicts by retaining both histories. Runtime changes merged automatically.
- Initial full check: **1 failed, 549 passed, 2 skipped**; existing SGP blank-hours test failed because reconciliation rejected permitted blank hours. Fixed metrics to omit explicitly allowed blanks from sums, retain blank cells/selected rows and report `blank_rows`; strengthened existing regression assertions and documented mirrored SGP profiles/process/contract. No source workbook modified.
- With workspace-local `UV_CACHE_DIR=.uv-cache`: `uv run pytest -q` **550 passed, 2 skipped in 22.21s**; `uv run python scripts/check_docs.py` **PASS** (58 Markdown files / 10 mirrored profiles); `uv run ruff check src tests` **PASS**. Skips are the matrix cases for explicitly permitted blank SGP fields. `git diff --check` PASS. No real-source/destination certification claimed.

## 2026-11-30 - received JZ WK46 source audit

- Inspected `Labor  In Plant Support 2026 WK 46.xlsx` read-only with formula
  and cached-value views. [Review](../quality/JZ_WK46_REVIEW.md) records the
  SHA-256, five direct/OT pairs, decimal reconciliation and unresolved rules.
  Source hash unchanged; no prepared output or runtime/profile changes.
- Bundled `jz` validation: **FAILED** at header selection, with
  `PROVISIONAL_SOURCE_SCHEMA` and `PREPARATION_FAILURE`. Local JSON:
  `data/jz-review/current_profile_validation.json`. Synthetic tests do not
  certify this received source. Updated runbook, EP-0001, TD-003 and state.
- Await target Paid Hours definition and exact week dates before implementing
  weekly-matrix extraction. No production or destination certification.
- Initial uv invocation failed to write its default cache; reran with
  workspace-local `UV_CACHE_DIR=.uv-cache`. Verbose inspection was corrected
  for empty/merged cells; completed targeted inspection supplied the evidence.
- `uv run pytest -q`: **550 passed, 2 skipped in 21.50s**, exit 0.
  `uv run ruff check src tests`: **PASS**, exit 0.
  `uv run python scripts/check_docs.py`: **PASS**, 59 Markdown files / 10
  mirrored profiles. `git diff --check`: **PASS**.

## 2026-12-01 - JZ supplied template and weekly preparation

- User designated Downloads `Invoiced 2024 Wrk Hrs.xlsx` as the manual's template.
  Inspected its named `2026 WE(02-28)-2026 wk8` tab and manual JZ paragraphs
  400-409. All ten Paid/OT cells equal source week 8 direct/OT separately.
  Sunday 2026-02-22 anchors week 8; week 46 starts 2026-11-15, ends 2026-11-21.
- Added validated optional 2026 weekly matrix mapping, guarded sheet/year/week,
  unique categories and exact OT labels, numeric failure gates and provenance.
  Explicit staging-sheet selection and approved custom raw cells remain supported.
  Updated both JZ YAMLs identically and matched template header `Profitcenter`,
  numeric plant/company codes, segment-specific names and date-cell display.
- Source/template hashes unchanged. Programmatic week 8 comparison: **48/48
  values/types and 40/40 data-cell formats match**. The text Date header retains
  General display format; styling/sheet name are not cloned. Prepared week 46:
  five rows, Paid **18717.99**, OT **69.00**, date **2026-11-15**. Independent
  exact-row comparison passed. Local artifacts and comparison JSON are under
  `data/jz-review/`; original workbooks remain read-only.
- Commands: `uv run factoryprep prepare --profile jz --input "data/Labor  In Plant Support 2026 WK 46.xlsx" --week-ending 2026-11-21 --output data/jz-review/jz_week46_prepared.xlsx --report data/jz-review/jz_week46_quality.json`:
  **PREPARED**, five rows, zero errors / one retained provisional warning.
  Same command with 2026-02-28 and template_week8 paths reproduced template values.
- Initial prep failed from comparing a normalized header to unnormalized constant;
  fixed the comparison. Twenty new guards passed on first focused test run; two
  legacy assertions expected old text codes/names, updated for template contract.
  Fixed two lint findings. First full suite: 570 passed / 2 skipped in 17.30s.
  Added explicit mixed-workbook staging-selection regression and repeated checks.
- Final checks with `UV_CACHE_DIR=.uv-cache`: `uv run pytest -q` **571 passed,
  2 skipped in 18.31s**; `uv run ruff check src tests` **PASS**;
  `uv run python scripts/check_docs.py` **PASS**, 60 Markdown files / 10 mirrored
  profiles; `git diff --check` **PASS**. Existing skips cover allowed SGP blanks.
- EP-0010 local implementation/acceptance completed. TD-003 remains in progress
  for sanitized fixture and operational acceptance under EP-0001. No receiving
  system certification or executable rebuild. Manual BW actions were not executed.

## 2026-12-02 - JZ commit and PR verification

- User confirmed the prepared 2026-11-15 date and existing separator are correct;
  no date-value or format change was made. Prepared the JZ work for a dedicated
  `codex/jz-template-prep` branch and a concise PR with the usage command.
- Required checks rerun with workspace-local `UV_CACHE_DIR=.uv-cache`:
  `uv run pytest -q`: **571 passed, 2 skipped in 31.42s**;
  `uv run python scripts/check_docs.py`: **PASS**, 60 Markdown files / 10
  mirrored profiles; `uv run ruff check src tests`: **PASS**;
  `git diff --check`: **PASS**. Source workbooks and generated outputs remain
  excluded from Git. No executable rebuild or production certification claimed.

## 2026-12-03 - Farmingdale open-orders load (`farmingdale`)

- Added `farmingdale` profile (mirrored in `config/profiles/farmingdale.yaml` and `src/factoryprep/profiles/farmingdale.yaml`), runbook (`docs/processes/farmingdale.md`), and ExecPlan (`docs/exec-plans/active/EP-0011-farmingdale-load.md`) based on user-uploaded step screenshots and 48-column SAP open-orders reference CSV.
- Extended `models.py` (`Prepared.positional_rows`), `config.py`, `transform.py` (`fix_three_digit_year`), `pipelines/tabular.py`, `io.py`, and `engine.py` with opt-in `columns.allow_duplicate_headers` (retaining non-rule positional passthrough duplicates like `Description` x2 and `Status`/`STATUS` while keeping rule columns strict) and opt-in `dates[].fix_3digit_year_2xx` (auto-correcting `M/D/2xx` typos with `WARNING: DATE_TYPO_CORRECTED`; impossible dates still fail `FORMAT_MISMATCH`).
- Added `tests/test_farmingdale.py` and updated `tests/test_profiles.py`, `tests/test_validation_matrix.py`, `tests/test_config_failures.py`, and `scripts/smoke_exe.py`.
- Verified sample 8-row reference CSV via `uv run --offline factoryprep prepare --profile auto`: `PREPARED`, 47 output columns (`Profit Center` dropped), 4 MDY date columns normalized to `MM/DD/YYYY`, positional duplicates preserved.
- Required checks: `uv run --offline pytest -q` (**607 passed, 3 skipped in 18.56s**; skips cover `allow_blank` null checks for SGP and Farmingdale), `uv run --offline ruff check src tests scripts/smoke_exe.py` (**PASS**), `uv run --offline python scripts/check_docs.py` (**PASS**, 62 Markdown files / 11 profiles). Windows EXE not rebuilt; formal destination template acceptance remains open under TD-001.
