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

- Added `farmingdale` profile (mirrored in `config/profiles/farmingdale.yaml` and `src/factoryprep/profiles/farmingdale.yaml`), runbook (`docs/processes/farmingdale.md`), and ExecPlan (`docs/exec-plans/active/EP-0020-farmingdale-load.md`, originally `EP-0011` prior to merging `main`) based on user-uploaded step screenshots and 48-column SAP open-orders reference CSV.
- Extended `models.py` (`Prepared.positional_rows`), `config.py`, `transform.py` (`fix_three_digit_year`), `pipelines/tabular.py`, `io.py`, and `engine.py` with opt-in `columns.allow_duplicate_headers` (retaining non-rule positional passthrough duplicates like `Description` x2 and `Status`/`STATUS` while keeping rule columns strict) and opt-in `dates[].fix_3digit_year_2xx` (auto-correcting `M/D/2xx` typos with `WARNING: DATE_TYPO_CORRECTED`; impossible dates still fail `FORMAT_MISMATCH`).
- Added `tests/test_farmingdale.py` and updated `tests/test_profiles.py`, `tests/test_validation_matrix.py`, `tests/test_config_failures.py`, and `scripts/smoke_exe.py`.
- Verified sample 8-row reference CSV via `uv run --offline factoryprep prepare --profile auto`: `PREPARED`, 47 output columns (`Profit Center` dropped), 4 MDY date columns normalized to `MM/DD/YYYY`, positional duplicates preserved.
- Required checks: `uv run --offline pytest -q` (**607 passed, 3 skipped in 18.56s**; skips cover `allow_blank` null checks for SGP and Farmingdale), `uv run --offline ruff check src tests scripts/smoke_exe.py` (**PASS**), `uv run --offline python scripts/check_docs.py` (**PASS**, 62 Markdown files / 11 profiles). Windows EXE not rebuilt; formal destination template acceptance remains open under TD-001.

## 2026-12-03 - CBG invoice read-only flow review

- User supplied `Legrand Starline Invoice 1408 WE 11072026 (1).xlsx` to
  understand preparation. Bundled Python/openpyxl read formula and cached-value
  views plus pivot XML/cache; no workbook save, recalculation or source edits.
  SHA-256 before/after:
  `1b536bb2b7f3f4078ca80f9750458bd8e30191c7dda9c12e280aaff213510d09`.
- [Evidence and proposed flow](../quality/CBG_WE20261107_REVIEW.md): raw Core
  A13:N270 has 258 detail records; saved Core preserves all detail but copied
  invoice formulas resolve to REG instead of 074504. Pivot selects four
  departments and REG/OT; independent Decimal totals 1466.10 / 27.92 match.
  SSI native dates establish 2026-11-07; code-filtered 62.65 / 0 produces
  combined 1528.75 / 27.92, matching saved constants.
- Validation-only `factoryprep.engine.run` calls for week ending 2026-11-07:
  Core automatic selection FAILED (two matching tabs); explicit Starline Core2
  FAILED (N273 monetary footer); explicit Core VALIDATED with provisional
  warning; explicit SSI VALIDATED with two missing-CHARGECODE metric warnings.
  Reports remain ignored in `data/cbg_review_20261203/`; no prepared output.
- Updated process/state/EP-0001 evidence, TD-009/021 and new TD-022/023.
  Runtime and both YAML sets unchanged; source is not a sanitized fixture and
  no destination approval/production certification is claimed.
- Workspace-local `UV_CACHE_DIR=.uv-cache`: `uv run --offline pytest -q`
  **571 passed, 2 skipped in 18.46s**; `uv run --offline python scripts/check_docs.py`
  **PASS**, 61 Markdown files / 10 mirrored profiles;
  `uv run --offline ruff check src tests` **PASS**; `git diff --check` **PASS**.

## 2026-12-03 - Requested cbg.xlsx preparation and validation

- User requested running the prep tool on Downloads `cbg.xlsx` and validating
  results. Source hash before/after:
  `8fe792a9ea760fcde4fa972fc4ab9a794d5a25c625c7aac5da6ba822a013226f`.
- Bundled CLI prepare failed: Core N287 footer (2 errors/1 warning); SSI
  invoice/supplementary rows plus header mismatch (36 errors/2 warnings).
  Baseline reports retained in ignored `data/cbg_20261121_run/baseline/`.
- Used existing per-file `--config-dir` support, inspected Core rows 13–284
  and SSI rows 18–25, actual Charge Code diagnostic spelling, date formats,
  Pay Rate/BRD `0.00` display and provisional four-department Core weekly
  diagnostics. No runtime or bundled profile changes. Core contract remains
  unconfirmed; no accepted combined reconciliation artifact was generated.
- CLI commands `uv run --offline factoryprep prepare` with explicit profile,
  sheet, source, custom config directory, outputs/reports and week ending
  2026-11-21 produced Core **272 rows/14 columns, 0 errors/1 warning** and
  SSI **8 rows/22 columns, 0 errors/0 warnings**. Shift removed; prior-week
  Core detail row 142 retained. See [review](../quality/CBG_WE20261107_REVIEW.md).
- Independent `data/cbg_20261121_run/review_run.py validate`: **PASS**, all
  3984 data cells checked, exact counts/order, dates/types/displays, invoice
  values, no output formulas, source hash and independently calculated totals.
  Numeric serialization differences at most 2.28e-13 (tolerance 1e-10).
  Core REG/OT **2617.47/67.15**, SSI **112.82/0.31**; provisional combined
  **2730.29/67.46**. Evidence in local `validation.json`.
- Artifact Tool rendered representative numeric ranges on both outputs:
  correct Number displays, some clipped headers due to tool default widths.
  Junction creation was denied by filesystem permissions; rendering succeeded
  using Node createRequire against the bundled dependency path. Source/output
  workbooks were not changed by rendering. No Excel recalculation/UI verification.
- Required checks with workspace-local UV_CACHE_DIR: `uv run --offline pytest -q`
  **571 passed, 2 skipped in 35.02s**; docs **PASS**, 61 Markdown files/10
  mirrored profiles; Ruff **PASS**; `git diff --check` **PASS**. No production
  certification, approved destination comparison or executable rebuild claimed.

## 2026-12-04 - CBG commit and PR preparation

- User requested committing the CBG work and opening a PR with usage. Created
  `codex/cbg-prep-validation` from current origin/main after confirming JZ PR #4
  was merged. Added reviewed, file-specific example profiles under
  `examples/cbg_20261121/profiles/` and explicit prepare/validate usage in the
  CBG review, linked from both process runbooks. Bundled profiles/runtime unchanged.
- Example bounds apply only to the inspected workbook; Core contract remains
  unconfirmed. Source workbooks, outputs, reports and local analysis scripts
  remain ignored and are not part of the commit.
- Revalidated the source using both tracked example profiles: Core 272 rows,
  0 errors/1 expected warning; SSI 8 rows, 0 errors/0 warnings. Reran the local
  independent 3984-cell comparison: PASS, source hash unchanged.
- Required checks with workspace-local UV_CACHE_DIR: `uv run --offline pytest -q`
  **571 passed, 2 skipped in 26.09s**; documentation checker **PASS** (61 Markdown
  files/10 mirrored profiles); Ruff **PASS**; `git diff --check` **PASS**.


## 2026-12-04 — FAGL preparation planning and read-only evidence

- User requested a plan for a new FAGL flow. Inspected only the relevant inventory-manual section for scope, including embedded screenshots 34–35; downstream SAP/BW actions were reference context, not executed instructions.
- Read raw Sheet1, cleaned Sheet2 and prepared company tabs in four files under ignored `data/FAGL/input/`. Resolving custom indexed fills 43/13 removed 5/4/4 summary rows. Seven-column raw projections match cleaned sheets and reference data values in order: 16833 / 665 / 8224 rows. Decimal stock sums: USD 200183488.06, EUR 6158982.24, TWD 1375050969; each equals its raw grand total. Sources/reference hashes unchanged after inspection. No prepared output.
- Initial diagnostic assumed RGB yellow and excluded zero rows; custom-palette inspection resolved the issue. A first inspection attempted an unsupported ReadOnlyCell.style_id attribute; corrected to read-only metadata. No source edits resulted.
- Reference Material Stock data cells use General despite the manual requiring 0.00. EP-0011 records the intentional proposed formatting difference and prohibits 7600 amount scaling.
- User confirmed full three-company rebuild and mandatory explicit YYYYMM. Added proposed EP-0011, plan index/state entry and TD-024. No runtime, profile or test changes; no implementation or production certification. Save/input operational details remain open.
- Required checks with workspace-local UV_CACHE_DIR and offline mode: `uv run --offline pytest -q` -> **571 passed, 2 skipped in 32.34s** (exit 0); `uv run --offline python scripts/check_docs.py` -> **PASS**, 62 Markdown files / 10 mirrored profiles (exit 0); `uv run --offline ruff check src tests` -> **All checks passed!** (exit 0).


## 2026-12-04 — FAGL implementation and supplied November comparison

- User authorized implementation with "lets start". Added dedicated `prepare-fagl`, manifest-relative source loader, FAGL processor, mirrored profile and ordered multi-sheet writer. Existing single-file detection/prepare does not select FAGL. ADR-0007 records the multi-source boundary.
- Required explicit YYYYMM, all three companies and raw sheets; guarded yellow/summary structure exclusions, one-currency Decimal subtotal/grand controls, text identifier/value preservation, atomic workbook gate, overwrite option, validate-only and complete same-period reference comparison. Source/report/output alias checks and before-publication source/reference/manifest hashes protect supplied files.
- Added 44 synthetic tests including custom palettes, duplicate/zero/negative/fractional preservation, schema/period/manifest/source failures, report/output aliases, exact reference values/types/order/formats, changed-source/write/concurrent-target failure cleanup and replacement-input/month rebuilds. Existing profile list/matrix accommodate the dedicated eleventh workflow.
- Initial targeted collection failed on an incorrectly named openpyxl COLOR_INDEX constant and unused import; corrected. Initial fresh publication failed with Windows Access Denied on hard-link creation; changed Windows publication to atomic no-replace rename and verified concurrent-target preservation. Final dedicated suite: 44 passed in 5.36s.
- Ran `uv run --offline factoryprep prepare-fagl --manifest config/fagl-run.yaml --year-month 202611 --output data/fagl_output/FAGL_MM_RECON.XLSX --reference data/FAGL/input/FAGL_MM_RECON.XLSX` -> PREPARED, 25735 raw rows / 25722 detail rows, 0 errors / 0 warnings. All 231498 reference data cells match values and numeric/text types. INFO records the 25722 intentional General-to-0.00 stock display differences.
- Independent saved-file openpyxl read: 231525 values/types including headers match; all 25722 stock formats are 0.00. Counts/totals: 3600 16833 / USD 200183488.06; 5600 665 / EUR 6158982.24; 7600 8224 / TWD 1375050969. Source/reference/manifest hashes match the run report and remain unchanged. Evidence JSON in ignored `data/fagl_review/saved_output_verification.json`; output hash 7db8e19cce996b8bfe68221b2ecf9c2d0bfdc28f539e2faf75a79526f9e8ddd2.
- Updated plan, ADR/process/operations/profile/module/report contracts, manual evidence, state and TD-024. EP-0011 stays active for approved sanitized real-layout fixture and receiving-schema/operational acceptance. No production certification, SAP/BW action or EXE rebuild. Workbook checks used file inspection; Excel UI was not exercised.
- Required checks, workspace-local UV_CACHE_DIR and offline runs: `uv run --offline pytest -q` -> **616 passed, 2 skipped in 29.78s** (exit 0); `uv run --offline python scripts/check_docs.py` -> **PASS**, 64 Markdown files / 11 profiles (exit 0); `uv run --offline ruff check src tests` -> **All checks passed!** (exit 0).


## 2026-12-04 — Project documentation and active-plan status refresh

- User requested docs/project docs/plans reflect latest status. Maintained under EP-0002 M1/M2: refreshed README, architecture/design/router, process index, operations/installation, quality score/strategy/gates, security/reliability, changelog, debt and all five active plans. Replaced the accumulated current-state timeline with a concise current snapshot; dated evidence remains in this append-only log. Completed plans and accepted ADR history were not rewritten.
- Corrected stale assertions about profile/processor counts (eleven/four), unavailable real samples, JZ staging-only support, missing source hashes, Dayforce warning-only refresh behavior, generic versus FAGL reference checks and executable freshness. Recorded local JZ/CBG/CCB/FAGL evidence separately from unverified receiving-schema and operational acceptance. CBG per-file overrides remain distinct from bundled behavior.
- Preserved open acceptance milestones: EP-0011 M1–M4 complete/M5 open; EP-0009 M1–M3 complete/M4 open; EP-0001 cross-profile certification and EP-0007 remaining real contracts open; EP-0002 M3–M5 remain open. No new production validation, integration or release claims.
- Added TD-025 (P2, owner unassigned): `scripts/smoke_exe.py` enumerates ten legacy hours profiles and lacks FAGL/newer JZ weekly coverage; latest logged EXE build predates those changes. Acceptance requires extended synthetic standalone coverage and a current-source build before release claims. No rebuild was requested or performed.
- No application, profile, test or source-workbook edits in this documentation refresh; pre-existing implementation changes remain in the working tree. Source version stays 0.1.0; tracked uv.lock confirmed.
- Required checks with workspace-local UV_CACHE_DIR and offline mode: `uv run --offline pytest -q` -> **616 passed, 2 skipped in 29.90s** (exit 0); `uv run --offline python scripts/check_docs.py` -> **PASS**, 64 Markdown files / 11 profiles (exit 0); `uv run --offline ruff check src tests` -> **All checks passed!** (exit 0). Initial whitespace check flagged modified Markdown hard-break trailing spaces; metadata formatting was cleaned before final diff validation.

## 2026-12-07 — CBG validation summaries in generated workbooks

- User selected a generated validation summary rather than interactive Excel PivotTable controls. Completed EP-0012: CBG Core/SSI profiles (both mirrored copies and inspected example profiles) enable output.validation_sheet. Optional reconciliation labels provide readable sheet names for metrics without changing JSON metric keys, numeric semantics or filters.
- Added validation.py to project existing report evidence into Validation: totals, contributing rows, readable filters, requested period and actual scope, source provenance, contract status and issues. Missing calculations are blank/UNAVAILABLE; unconfirmed/unscoped totals are PROVISIONAL; zero remains numeric zero. Summaries explicitly require regeneration after detail edits and do not compare destination data.
- Extended the generic XLSX writer to append supporting sheets after the unchanged detail sheet, with readable widths/wrapping and literal strings. Preserved publication and strict/error/validate-only gates. Config guards reject invalid booleans, CSV/multi-source use and Validation detail-name collisions. No new runtime dependencies, source mutation, business mappings, BW action or EXE rebuild.
- Added 14 synthetic summary tests and one shared label-validation test. Focused initial regression run: 73 passed in 3.67s. Initial full suite: 630 passed, 2 skipped in 25.65s. Final config review found malformed sheet names needed validation before string operations; added regression and reran: `uv run --offline pytest -q` -> **631 passed, 2 skipped in 26.58s** (exit 0). `uv run --offline ruff check src tests` -> **All checks passed!** (exit 0). `uv run --offline python scripts/check_docs.py` -> **PASS**, 65 Markdown files / 11 mirrored profiles (exit 0). Local UV_CACHE_DIR=.uv-cache used throughout.
- Regenerated Downloads cbg.xlsx for 2026-11-21 using inspected example configs. Core: 272 rows, 2617.47 REG / 67.15 OT, provisional warning retained. SSI: 8 rows, 112.82 straight / 0.31 OT. Saved-file comparison against prior prepared outputs passes for all 3822 Core + 198 SSI cells including headers, values, types and formats. Source SHA-256 before/after remains 8fe792a9ea760fcde4fa972fc4ab9a794d5a25c625c7aac5da6ba822a013226f. Artifacts/evidence are ignored under data/cbg_20261207_validation/; no personal source data committed.
- Artifact Tool inspection/render verified both new Validation views. Initial dependency junction creation was denied; direct resolution of the bundled public package succeeded. No Excel UI/recalculation claim; values are snapshots. Recurring CBG footer/header/department/date contracts and production/destination certification remain open under TD-019/021/022/023 and EP-0001.

## 2026-12-07 — fail-closed operational audit (EP-0013)

- Preserved the existing uncommitted CBG Validation-sheet work. Changed CLI/API
  preparation and validation to block warnings by default; explicit exceptions
  record `WARNINGS_ALLOWED` and quality policy. Existing candidates require
  explicit overwrite. Dayforce twins require explicit profile, never filenames.
- Reject duplicate/unknown/ignored YAML instructions, malformed batch types/dates
  and cross-job path collisions before any job runs. Runtime job failures continue
  after preflight; command+job opt-in is required for batch warnings.
- Protect source/reference/overrides/profile/manifest paths, use unique staging,
  refuse concurrent fresh targets, rehash inputs/evidence, atomically replace each
  report, preserve literal XLSX strings and report emitted reference column order.
- Block missing check columns, unheaded data, malformed CSV, nonfinite aggregates,
  absent-key/wrong-profile corrections and correction-created duplicates. Reno
  retains employee names starting Week/Date and blocks truncated day cells and
  ambiguous Total columns. Reconciliation now requires complete warning-free,
  internally consistent report evidence and checks component stability.
- Updated the canonical failure matrix, all process runbooks and mirrored profile
  annotations, profile/report contracts, operations/reliability/test docs, debt and
  ADR-0008. TD-002/012 stay open; new TD-026 records host filesystem verification.
- Initial integration exposed a missing schema key, then 93 expected failures
  against the old warning defaults; later runs caught repeated-target assumptions
  and sandbox-denied hard-link creation. These are recorded in EP-0013.
- Required tests with workspace `UV_CACHE_DIR=.uv-cache`, `UV_OFFLINE=1`:
  `uv run pytest -q -rs` -> **766 passed, 3 skipped in 45.72s**, exit 0.
  Skips: two explicitly permitted SGP blank cases; one real hard-link test denied
  by this sandbox. Exact/relative aliases and concurrent fresh publication passed.
- `uv run ruff check src tests` -> **All checks passed**, exit 0.
- `uv run python scripts/check_docs.py` -> **PASS**, 67 Markdown files / 11 mirrored
  profiles, exit 0. No new EXE build, real-source rerun, signed business contract or
  receiving-system validation. Output/report remain separate publications.

## 2026-12-09 — proposed filename detection and interactive drop plan

- User requested a plan first, with implementation guidance to follow. Added
  proposed EP-0014 covering reviewed filename rules, compatible source/sheet
  recognition, missing-run-input prompts, input validation, cancellation,
  noninteractive behavior, provenance and future packaging acceptance.
- Inspected current launcher/drop/detection/config/engine, executable tests,
  smoke coverage and relevant runbooks. Existing console/drop support is present;
  filename rules and missing-input questions are not implemented. Recorded
  unresolved filename contracts as TD-027 and linked the plan from current state
  and plan index. Multi-sheet CBG, Dayforce identity/evidence, date suggestions and
  possible FAGL wizard scope await user guidance.
- Planning/documentation edits only; preserved pre-existing uncommitted work.
  No runtime/YAML/test/source-workbook changes or EXE build by this task.
- Required checks with `UV_CACHE_DIR=.uv-cache`, `UV_OFFLINE=1`:
  `uv run pytest -q` -> **766 passed, 3 skipped in 60.48s**, exit 0;
  `uv run python scripts/check_docs.py` -> **PASS**, 68 Markdown files / 11
  profiles, exit 0; `uv run ruff check src tests` -> **All checks passed**, exit 0.

## 2026-12-09 — guided filename detection, questions and current EXE (EP-0014)

- User resumed implementation after adding organized samples under `data/file`.
  Inspected ten files read-only: CBG Core/SSI shared invoice, CCB FTE/Temp, GBR,
  JZ matrix, multi-week Reno, Taiwan and three FAGL exports. SGP is genuine legacy
  XLS, and real Dayforce twins remain absent. All ten supplied source hashes are
  unchanged. Recorded current-layout detection evidence in ignored
  `data/reports/input_inventory_20261209/detection_evidence.json`.
- Added typed detection candidates and resolved drop options, mirrored normalized
  basename regexes, compatible-layout checks, explicit overlap/conflict choices,
  workflow/sheet/date/evidence questions with retry/skip/cancel/EOF handling,
  noninteractive failure without stdin reads and fully specified no-prompt runs.
  Reno can use one complete source week; other periods are explicit. No filename
  dates, latest-week choice, arbitrary hours/units, new attestations or business
  mappings are inferred. Only drop prompts; other commands remain noninteractive.
- Reports record resolved inputs, origins/rules and hashes. Engine verifies
  source/profile/evidence identity after questions; unchanged quality/publication
  gates apply. Legacy XLS prints separate-XLSX export guidance. FAGL retains its
  three-source manifest command. Updated process/profile/report/module/runbook
  docs, state/plans/debt and ADR-0009; preserved all pre-existing working-tree work.
- Focused initial run: 167 passed / one obsolete Dayforce-filename expectation
  failed, then updated to the requested reviewed-rule behavior. One Ruff import
  finding fixed. Final focused detection/CLI/config/JZ suite: **229 passed**.
- Required checks with `UV_CACHE_DIR=.uv-cache`, `UV_OFFLINE=1`:
  `uv run pytest -q` -> **806 passed, 3 skipped in 105.99s**, exit 0;
  `uv run ruff check src tests` -> **All checks passed**, exit 0;
  `uv run python scripts/check_docs.py` -> **PASS**, 69 Markdown files / 11 mirrored
  profiles, exit 0. `git diff --check` exit 0 (Git emitted LF/CRLF normalization
  notices; mirror equality passes). Existing three skips retain their known limits.
- `scripts/build_exe.ps1` succeeded with PyInstaller 6.22.3 / Python 3.13.6 / Windows
  x64, including extended standalone copied-EXE smoke: all eleven profiles, existing
  commands, prompted retries/skip/cancel/EOF, noninteractive no-hang, Dayforce
  name/evidence handling, JZ weekly matrix and three-company FAGL consolidation.
  Optional hidden-import tzdata warning emitted; current workflows do not use ZoneInfo.
  EXE: **17894919 bytes**, SHA-256
  `dcad6b4b1f935b867be8291db779e7df1128e6f461ed03f92fa9f1feea071440`.
- Real PTY default drop automatically prompted, rejected Sunday, accepted Saturday,
  prepared a synthetic source and returned normally. A Windows new-console
  subprocess stayed open after preparation until Enter, then exited 0. Actual
  Explorer drag of synthetic Reno onto an identical copied EXE produced PREPARED
  output/report with source-derived week and unchanged source hash. UI actions
  targeted only the isolated Explorer; terminal UI was not automated. Ignored
  console and Explorer evidence/helpers are beside detection evidence.
- A non-shipped console probe confirmed Explorer launch has tty stdin/stdout and
  frozen child/bootloader console processes. Sandbox CIM process lookup was denied;
  it is not treated as evidence about process/console lifetime. Closed the isolated
  Explorer test window; no user workbooks were processed or changed by UI testing.
- TD-025 closed for stale-build/smoke coverage. EP-0014 stays active with TD-027
  for receiving-desktop and missing real source/name acceptance. No production,
  source-owner, destination-schema, external refresh or BW validation claimed.
  Existing skips remain; no new operational or production acceptance claimed.

## 2026-12-09 — collected input identification and missing-profile audit

- User provided `data/file` and requested identification/gaps before adding more
  samples. Implementation remains paused. Inventoried six files recursively,
  inspected workbook sheets/first 60 rows and CSV headers read-only, compared
  required headers/aliases plus JZ weekly labels and Reno date-header shapes.
- Identified `ccb` (DSR workbook, both FTE/Temp sheets compatible), `gbr`
  (WorkSegments CSV), `jz` (five-category 2026 matrix covering BUS/DAT), and
  `fagl` (all three company filenames, exact raw Sheet1 headers). FAGL Sheet2
  contains reduced seven-field copies. CCB SAP Earned Hours is a Date/cost-center
  matrix, not the Taiwan schema. CCB sheet/load scope remains unconfirmed.
- Missing from this collection: `sgp`, `cbg_core`, `cbg_starline`, `reno`,
  `dayforce_ccb`, `dayforce_non_ccb`, `taiwan`. Header/layout identification does
  not establish full data validity, reporting period or company certification.
- Bundled Python has openpyxl but lacks PyYAML (initial import failed). Inspection
  used bundled openpyxl plus the installed project's PyYAML for config reading.
  Ignored helper/evidence live in `data/reports/input_inventory_20261209/`.
  All six source SHA-256 hashes match before/after. No employee rows printed,
  source workbooks changed, preparation performed or EXE built.
- Updated EP-0014, plan index, state and TD-027 with evidence and gaps. Recorded
  the earlier optional regex-schema draft accurately; matching/prompt behavior is
  still absent. No application/profile/test code edits during this audit.
- Required checks, `UV_CACHE_DIR=.uv-cache`, `UV_OFFLINE=1`:
  `uv run pytest -q` -> **766 passed, 3 skipped in 76.82s**, exit 0;
  `uv run python scripts/check_docs.py` -> **PASS**, 68 Markdown files / 11
  profiles, exit 0; `uv run ruff check src tests` -> **All checks passed**, exit 0.

## 2026-12-10 — guided prepare, CCB corrections and source-sheet config (EP-0015)

- Implemented shared Rich panels, numbered choices, literal-safe messages and
  terminal preparation status. prepare now guides terminal users like drop;
  --interactive enables questions and --no-interactive preserves scripts.
- CCB asks for existing reviewed corrections YAML or explicit none when no
  --overrides was provided. Enter selects the displayed repository example only
  when present; supplied overrides are reused. Preview keys and old/new values;
  retain unique-row/old-value/number/arithmetic checks and source read-only rules.
- User clarified that configured sheets must not prompt. Added exact optional
  source_sheet: CLI --sheet > config > compatible layout. Detection and engine
  honor it; absent/incompatible tabs never fall back. output.sheet continues to
  name only the generated tab. No unapproved FTE/Temp default was invented.
- Added direct Rich dependency and updated uv.lock using installed 15.0.0. Initial
  <15 bound failed offline resolution; corrected to >=13,<16 without downloads.
  One initial capture-stream test failed and was corrected before final checks.
- Focused guided/drop/config suite: 169 passed in 18.70s. Earlier pre-source_sheet
  full suite: 828 passed, 3 skipped in 81.32s. Final required commands with
  UV_CACHE_DIR=.uv-cache and offline uv:
  - uv run pytest -q: 840 passed, 3 skipped in 124.09s; exit 0.
  - uv run python scripts/check_docs.py: PASS, 71 Markdown files / 11 identical
    profile pairs; exit 0.
  - uv run ruff check src tests: All checks passed; exit 0.
- scripts/build_exe.ps1 passed. Extended copied-EXE standalone smoke passed all
  eleven descriptions, existing routes, guided CCB prepare/drop corrections and
  configured Temp selection with no sheet question. Optional tzdata hidden-import
  warning persists; no workflow uses ZoneInfo. dist/factoryprep.exe: 17899515
  bytes; SHA-256 787e502294e9a9167d0d6b1e45925e1ada2e39ffae82f613e76147ecd951c8cf.
- Real terminal synthetic CCB: configured Temp selected without a sheet question;
  entered missing Saturday, saw correction preview/Rich summary, PREPARED exit 0.
  Saved source retained 65.75, candidate held 75.75 and source/report hashes matched.
  Ignored local fixture/report: data/reports/guided_prepare_20261210/.
- Updated CCB mirrored YAML comments/process, shared contracts/runbook/architecture,
  ADR-0010, state and plan/debt navigation. EP-0015 engineering acceptance complete.
  TD-005 real keys, TD-027 receiving-desktop and source/destination certification
  remain open. No real user source was prepared/mutated or new Explorer check run.

## 2026-12-10 — prompt-free unattended drops and all-profile audit (EP-0016)

- User requires drag-and-process with no sheet/week/correction-location questions.
  Added strict automation rules to all eleven mirrored profiles. Default prepare
  and drop never read stdin; explicit --interactive retains legacy guided mode.
  Automatic failures stop subsequent jobs/files; important causes appear before
  INFO detail, with full audit retained in JSON.
- CCB scope follows the saved Temp selection; latest source week is explicit
  config policy and the designated corrections YAML is packaged. CBG companion
  group resolves Core/SSI, filename WE dates checked against source periods.
  JZ uses configured calendar/filename week or an explicitly mapped raw week cell.
  Reno latest-header policy still rejects missing Saturday. Dayforce locates
  per-source evidence sidecars; attestations are never invented.
- Native read-only XLS support uses xlrd 2.0.2, preserving cached types/formats
  and rejecting damaged files/reader warnings. Offline cache lacked xlrd and
  sandbox DNS failed; escalated package installation succeeded. xlwt was used
  once for a synthetic fixture and is not shipped as an application dependency.
- FAGL drop maps configured sibling names/sheet into a generated manifest for
  run_fagl. Actual month comes from automation.year_month or a source-folder
  sidecar; conflicting/missing month fails. Config/period/source hashes protect
  publication. External config beside EXE overrides bundled defaults.
- Added 60 automatic regressions, including all eleven workflows, exact CCB
  correction, no-stdin/EOF, ambiguous windows, source/filename conflicts, changed
  assets/month, native XLS corruption/types, fail-fast order and monthly grouping.
- First full run exposed 23 regressions: Core inference initially introduced an
  unwanted required output-date field, and concise logs hid WARNINGS_ALLOWED.
  Removed that output contract change, retained explicit inference locale and
  restored important exception logs. Intermediate full run: 897 passed, 3 skipped.
- Final required commands, UV_CACHE_DIR=.uv-cache and offline uv:
  - uv run pytest -q: 900 passed, 3 skipped in 104.11s, exit 0.
  - uv run python scripts/check_docs.py: PASS, 74 Markdown files / 11 identical
    profile pairs, plus two identical packaged YAML assets, exit 0.
  - uv run ruff check src tests: All checks passed, exit 0.
  Focused automatic suite: 60 passed in 8.52s; broader focused suite: 175 passed.
- scripts/audit_automatic.py validated all ten supplied files read-only, emitting
  JSON reports only; all ten source hashes unchanged. Real CCB resolves Temp /
  2026-11-14 and applies one configured correction, then a separate row-2244
  total discrepancy blocks (73.0534 versus 73.5934 parts). GBR has blank DATEOUT
  rows 122/332. CBG footer/mapping/contracts, Reno missing Saturday, SGP/Taiwan
  multi-week periods, provisional JZ, missing real Dayforce evidence and FAGL
  actual-month setup remain documented limits. No raw candidate/source changed.
  Local evidence: data/reports/automatic_20261210/readiness.json.
- Original dist/factoryprep.exe replacement failed with Windows WinError 5;
  no process was terminated and lock/access owner was not established. Built an
  isolated release using scripts/build_exe.ps1 -OutputDirectory dist/updated.
  Build and extended copied-EXE smoke PASS: all eleven descriptions, existing
  routes, automatic CCB with EOF/no checkout, native XLS, external config precedence,
  grouped monthly drops and fail-fast behavior. Optional tzdata import warning
  persists; no workflow uses ZoneInfo.
- Verified artifact: dist/updated/factoryprep.exe, 18067108 bytes; SHA-256
  c449905b7838d127d779757e278f26f3b0c48c2e5492c245a22d584d9268ad0c.
  Adjacent editable config contains eleven profiles, corrections and month template.
- Real PTY invocation of that exact EXE on synthetic CCB completed in 3.62s,
  exited 0 with PREPARED and no input sent. Config selected Temp/date/correction
  asset; source remained 65.75 and candidate was 75.75. Local fixture/report:
  data/reports/automatic_terminal_20261210/.
- Updated all eleven process docs, shared contracts, runbook, readiness audit,
  ADR-0011, state/plan/debt navigation. EP-0016 engineering complete; TD-028 records
  new source-readiness blockers. No production/destination or new Explorer/
  receiving-desktop certification. The old root dist EXE is not this release.

## 2026-12-11 — single EXE with embedded profiles/corrections (EP-0017)

- User requested build output containing only the EXE, with all profiles and
  approved corrections embedded and no generated external config folder.
- Removed YAML/config export steps from scripts/build_exe.ps1. Default release
  destination is dist/singlefile; added profile/asset mirror verification before
  packaging. factoryprep.spec continues embedding all eleven profiles/assets.
- Default profile discovery now uses embedded settings even if conflicting YAML
  exists beside the frozen EXE. Explicit --config-dir/--overrides remain intentional
  options. Source YAML, transformations, numerical gates and source-specific
  freshness/reporting-month requirements are unchanged. Old releases untouched.
- Updated meaningful frozen-config regression and copied-EXE smoke: default ignores
  conflicting adjacent profiles/corrections, embedded CCB correction works outside
  checkout with EOF stdin, and explicit config opt-in still works.
- Focused automatic/executable suite: 74 passed in 9.28s. Final required checks
  with UV_CACHE_DIR=.uv-cache and offline uv:
  - uv run pytest -q: 900 passed, 3 skipped in 103.21s, exit 0.
  - uv run python scripts/check_docs.py: PASS, 76 Markdown files / 11 identical
    profile pairs plus two packaged YAML assets, exit 0.
  - uv run ruff check src tests: All checks passed, exit 0.
- Standard scripts/build_exe.ps1: PASS, including extended standalone smoke of a
  copied EXE outside checkout. Optional tzdata hidden-import warning persists;
  no workflow uses ZoneInfo. Release inventory confirmed exactly factoryprep.exe,
  no external config folder or YAML files.
- Artifact: dist/singlefile/factoryprep.exe, 18067131 bytes; SHA-256
  fb96618732110ad0e33d05fa3475d4f680f20d11f48eeb366c4f193ac0a1abe0.
- Updated current distribution docs/state/log, ADR-0012 and completed EP-0017.
  No source workbooks changed and no new production/receiving-desktop claim.

## 2026-12-11 — actual CCB test of the new singlefile EXE

- Ran the exact new EXE (SHA-256
  fb96618732110ad0e33d05fa3475d4f680f20d11f48eeb366c4f193ac0a1abe0)
  copied alone to a temporary directory outside checkout. Working directory
  contained only the EXE before/after; no external profile or corrections files.
  Invoked with only the actual CCB workbook path, stdin DEVNULL, no answers,
  no --profile/--sheet/--week-ending/--overrides/--allow-warnings flags.
- Actual source: data/file/ccb/2026 DSR Time Data v2.xlsx. Source SHA-256 before
  and after: f6d6c6234369e0a9a7e956c5cefff58d8f46abe874e4f6be7f44b9351af7b0f9.
  EXE hash also unchanged. Elapsed 3.568s; no processing or closing prompt observed.
- Resolved profile ccb, CCB 2026 Temp Data, week ending 2026-11-14. Provenance:
  filename_and_layout / config_sheet_pattern / config_latest_source_week /
  config_asset. Embedded profile and correction hashes equal repository assets.
- Exactly one APPROVED_CORRECTION at source row 66: Sum of Reg Hr 65.75 to 75.75.
  Independent read-only source inspection confirms original cell still 65.75.
- Processing result FAILED, exit 2; rows 2622 -> 2622, zero ERRORs, one WARNING.
  TOTAL_MISMATCH at row 2244, Sum of Total Hr: stored total 73.0534 versus
  Reg + OT1.5 + OT2 = 73.5934 (difference 0.54). Default warning gate blocked
  publication; no prepared XLSX/CSV created. No correction or gate was changed.
- Full actual report: data/file/ccb/factoryprep-dcv70r6w/2026 DSR Time Data v2_ccb_prepared_quality.json.
  Captured stdout/stderr and verification JSON:
  data/reports/ccb_exe_20261211/actual-upi_k8g3/.
- Test harness assertions PASS for embedding, no-input behavior, provenance,
  exact correction audit, report/result, absence of candidate and unchanged inputs.
  This is local real-source evidence; no destination/production approval implied.
- Documentation/current-state updated only; application code and build unchanged.
  Latest full source regression remains the prior 900-pass / 3-skipped run;
  documentation verification rerun for this evidence update.


## 2026-12-11 - actual-file unattended completion and EXE rebuild (EP-0018)

- Baseline isolated no-stdin EXE: all other files asked no questions but blocked on
  documented source/contract gaps. User explicitly approved Core's four departments:
  BUSWAY FITTINGS, BUSWAY STRAIGHTS, BWP, SMALL PARTS ASSEMBLY.
- Implemented mirrored config and strict primitives: active-hour date inference
  retaining padding; inactive blank clock-out after correction checks; guarded
  content-driven invoice table ends; optional date transform; approved Core filters
  and source-week scope; SSI Charge Code alias preserving raw labels and MDY;
  route-specific existing reviewed JZ weekly contract; exact-three-source FAGL
  month binding from prior accepted202611 report. ADR-0013 records scope/limits.
- Core Bill Amount detail differs from footer by0.25; it is reported diagnostically
  without changing amounts or adding a monetary gate to an hours flow. No existing
  hours warning/error gate was waived. Reno mixed locale/noncontiguous later headers
  and unresolved status plus Taiwan incomplete weeks cannot be solved by guessing.
  Dayforce real exports and owner attestations remain absent.
- Targeted regressions300 pass; new policy negative cases and full regression:
  UV_CACHE_DIR=.uv-cache uv run --offline pytest -q =>924 passed,3 skipped in84.96s.
  Initial failures were outdated minimal-profile test assumptions; fixtures now
  test optional-date presence and preserve provisional/invalid/ambiguous negatives.
  uv run --offline ruff check src tests and additional evidence scripts =>PASS.
  uv run --offline python scripts/check_docs.py =>PASS,78 Markdown/11 profile pairs.
- UV_OFFLINE=1 ./scripts/build_exe.ps1 =>PASS. Extended copied-EXE smoke passes.
  dist/singlefile contains only factoryprep.exe,18075580 bytes, SHA-256
  460ce510f8440fafed4c051e069bc1a43524832685efe7070adb030365b58227.
  PyInstaller warns optional hidden tzdata missing; tested paths pass.
- scripts/test_actual_exe.py with --include-ccb copies EXE alone outside checkout,
  uses stdin DEVNULL and only actual input paths, no flags or external config.
  All ten sources unchanged; no processing/closing prompts; eight independent cases:
  Core415+SSI8 rows/WE2026-11-28 (3.644s), GBR587/WE2026-12-05 (2.990s),
  JZ5/WE2026-11-21 (3.538s), SGP348/WE2026-11-28 (3.305s), FAGL25722 rows/month202611
  (10.779s) all PREPARED with zero warnings/errors. FAGL uses config_source_fingerprints.
  CCB exit2 known row2244 mismatch (4.030s); Reno exit2 missing2026-07-18 evidence
  (4.825s); Taiwan exit2 ambiguous2026-12-05/12 windows (2.645s). Failed outputs absent.
- Embedded profile hashes and CCB asset hash independently match repository mirrors;
  CCB records exactly one approved correction. No source bytes changed.
- scripts/verify_actual_outputs.py independently checks saved Core5810/SSI176/GBR8805/
  SGP6612 cells, JZ10 source hours+5 Sunday dates, and FAGL231525 values/types/formats
  against previous accepted output:252943 cells PASS. Core REG1870.92/OT42.36,
  SSI78.36/0 and JZ18717.99/69 independently reconcile. This is local sample evidence,
  not sanitized-fixture, receiving-schema or production acceptance.
- Reproducible evidence: data/reports/other_exe_20261211/{baseline,final}/;
  final/verification.json, saved_output_verification.json and per-case stdout/stderr.
  Readiness/process/state/plan/debt updated. Remaining blockers stay visible.


## 2026-12-11 - Reno/Taiwan calendar and numeric completion (EP-0019)

- Reinspected actual source cells. Reno's Aug18 row5/column5 in 2026  wk34 is
  text4.5, not an unknown status: comma-only numeric parsing caused prior failure.
  Valid Aug15-21/Aug22-28 actual headers cover a complete Aug16-22 Sunday-Saturday
  week across adjacent sheets. Older malformed native dates remain unrepaired.
- User explicitly confirmed Taiwan: Rolling export; Sundays excluded. Actual
  Dec1-8 source omits only Sunday Dec6; filename November date is not authoritative.
- Mirrored/embedded Reno config now uses contiguous_week header strategy,
  combine_sheets/calendar_week/reno_calendar and unique dot/comma numeric parsing.
  Selected source columns must be unique; missing/overlapping dates, invalid or
  ambiguous hours, blanks/statuses, employee identity/truncation still block.
  No earlier-week fallback after selected-cell errors. Source-day provenance and
  omitted layouts/later incomplete dates are audited. Unlike employee Total
  periods are not compared to partial selected days.
- Taiwan config uses period none and source-span continuity excluding weekday6.
  All observed rows, including Sundays if supplied, remain validated/retained;
  missing working dates/duplicates/invalid hours still block, no filler rows.
  ADR-0014 records decisions and explicit approval. Source/pipeline rules remain
  outside CLI; default drops never ask questions.
- UV_CACHE_DIR=.uv-cache uv run --offline pytest -q =>954 passed,3 skipped in120.70s.
  Focused calendar/config tests include ambiguity/overlap/status/missing-day and
  negative cases. Earlier stale weekly-assumption assertions were updated; final
  full suite passes. uv run --offline ruff check src tests plus evidence scripts
  PASS. uv run --offline python scripts/check_docs.py PASS80 Markdown/11 mirrors.
- New EXE18082754 bytes, SHA-256
  7caf922e77be306a559b447e31d01c8fa240bbc61a1d8e189d9804ca6d26e37a.
  Compilation completed; extended standalone build smoke still finishing.
- Actual isolated copied-EXE harness (stdin DEVNULL, no flags/config) passes
  Reno7 rows/WE2026-08-22/178.5 paid/0 OT in10.742s, and Taiwan7 retained rows/
  Dec1-8/earned814.4678333333333/paid1048/OT97 in2.889s. Both zero errors/warnings.
  No prompts across all ten actual inputs; all input hashes unchanged. Seven of
  eight cases pass; CCB retains known0.54 arithmetic mismatch. Embedded profile
  hashes independently match repository mirrors. Other cases retain prior totals.
- scripts/verify_actual_outputs.py independently checks56 Reno saved values from
  actual employee/day cells and28 Taiwan values in original row order; all253027
  checked cells across eight profiles PASS, including231525 FAGL reference cells.
  Evidence: data/reports/reno_taiwan_20261211/final/{verification.json,
  saved_output_verification.json,*.stdout.txt,*.stderr.txt}.
- No source bytes changed, no date/hour invented and no warning gate waived.
  Local sample checks do not establish sanitized/receiving/production acceptance.


EP-0019 final build completion: scripts/build_exe.ps1 exits0. Extended copied-EXE
smoke PASS (all eleven embedded descriptions, preparation/validation/no-input and
explicit interactive routes, source protection, embedded corrections, ignored
adjacent config/explicit overrides, native XLS, JZ/FAGL and fail-fast ordering).
Release inventory contains only18082754-byte factoryprep.exe; SHA-256 unchanged
from actual harness. Optional PyInstaller hidden tzdata warning remains nonblocking;
tested runtime paths pass. Final docs/Ruff checks pass; plan moved to completed.

## 2026-12-14 — weekly manual saved-output audit

- Read the supplied weekly DOCX and ran `python main.py drop` with closed stdin on
  isolated copies of the seven applicable source files from `data/file`. Prepared
  seven files since Core and SSI share an input. Default CCB returned exit 2 after
  auditing the authorized correction and the separate 0.54-hour mismatch. Source
  and staged input hashes matched before and after. Outputs, report paths, source
  hashes and CLI outcomes are under `data/reports/manual_20261214/run02/`.
- Compared saved cells, row order, formats and independently derived weekly sums.
  Recorded two manual discrepancies as strict expected failures, SGP labeled-code
  reconciliation (TD-029) and Core Pay Rate Number display (TD-030). Added a
  synthetic saved-file and combined-report test for the unavailable Dayforce pair.
  See the [per-flow audit](../quality/MANUAL_OUTPUT_AUDIT.md).
- `FACTORYPREP_MANUAL_SAMPLES=1` with `uv run --offline pytest -q -rx
  tests/test_manual_output_samples.py` gave 10 passed and 2 expected failures in
  25.53s. `uv run --offline pytest -q` gave 955 passed and 14 skipped in 78.75s
  (11 opt-in sample checks and the three existing skips).
- `uv run --offline python scripts/check_docs.py` passed (81 Markdown documents,
  11 mirrored profiles). `uv run --offline ruff check src tests` passed. The
  audit did not change pipeline code, configured transformations, or source files.

### 2026-12-14 — SGP reconciliation and Core Pay Rate fixes

- Added `code_in` for SGP's weekly diagnostic filters. It matches the complete
  number in a bare or `code - label` value. Both hour metrics use the same filter,
  retain blanks in the selected-row counts and preserve detail rows. Core's
  mirrored output profiles now display Pay Rate as Number (`0.00`).
- Reran `python main.py drop` through the specialized suite on isolated copies
  of the same seven weekly inputs. The SGP report now counts 209 rows, 1,272 paid
  hours and 355 OT hours. All 415 Core Pay Rate cells use `0.00`. The 6,631 SGP and
  5,824 Core saved values/types match the first run. Original and staged source
  hashes match the first run. CCB failed on the existing 0.54-hour imbalance with
  no candidate. Evidence is in `data/reports/manual_20261214/after_fixes/`.
- `FACTORYPREP_MANUAL_SAMPLES=1` with `uv run --offline pytest -q -ra
  tests/test_manual_output_samples.py --basetemp data/reports/manual_20261214/after_fixes`
  gave 12 passed in 29.80s, including the two former expected failures. The default
  `uv run --offline pytest -q` gave 960 passed and 14 skipped in 115.37s. Ruff and
  documentation/profile mirror checks passed. Closed TD-029/030. Evidence is from
  the current CLI source, with the distribution build still dated 2026-12-11.

### 2026-12-14 — standalone release and saved-output verification

- Built with `scripts/build_exe.ps1 -OutputDirectory dist/manual-20261214-stage`
  using the offline uv cache. PyInstaller completed and the standard standalone
  smoke suite passed. The optional `tzdata` hidden-import warning remained
  nonblocking in the tested routes.
- Ran `scripts/test_actual_exe.py --include-ccb` on isolated copies of the seven
  weekly sources from the manual audit. The standalone copy had closed stdin
  and no external config. Seven outputs published without quality warnings.
  CCB returned exit 2 on the existing row-2244 mismatch with no workbook.
  No prompts. All seven original and staged source hashes matched the CLI run.
- Compared 21,617 detail/header cells and 130 Validation cells against the
  verified CLI, including numeric types and Excel formats. Taiwan CSV matched
  byte for byte. Verified SGP 209 rows / 1,272 paid / 355 OT independently from
  the source. Verified all 415 Core Pay Rate cells at `0.00` and CBG combined
  1,949.28 paid / 42.36 OT. See `data/reports/manual_20261214/exe/verification.json`
  and `saved_output_verification.json` in the same folder.
- Published the tested binary alone to `dist/singlefile/factoryprep.exe`.
  Size 18,083,239 bytes, SHA-256
  `bd0957e01b94294f02a3c86d51f8765c09081fdd52149e8dcd56e696199fd098`.
  `uv run --offline --no-sync pytest -q` gave 960 passed and 14 skipped in
  96.61s. Documentation/profile-mirror checks and Ruff passed.

### 2026-12-14 — profile and period folders for EXE drops

- Automatic, guided and FAGL drops now place each candidate and quality report
  under `factoryprep/<profile>/<local run date>_<period>_<run-id>` beside the
  source. Weekly folders use the resolved Saturday. Rolling Taiwan uses its
  available source span and FAGL uses the resolved reporting month.
- Long nested paths exposed a Windows sharing violation during candidate rename.
  The publication path now uses extended Windows names and a bounded retry for
  sharing violations. Tests cover separate CBG folders, month and span labels,
  same-day reruns, failure reports and long Windows paths with a transient lock.
- `FACTORYPREP_MANUAL_SAMPLES=1` with `uv run --offline --no-sync pytest -q` gave
  973 passed and 3 skipped in 188.53s. `uv run --offline --no-sync python
  scripts/check_docs.py` and `uv run --offline --no-sync ruff check src tests`
  passed. The Windows build and copied standalone smoke passed.
- Both builds processed the same ten staged inputs. The final run produced
  eight outputs and the CCB report for the existing 0.54-hour
  mismatch. Verified 253,027 saved cells, SGP reconciliation and all 415 Core
  Pay Rate formats. All source hashes and 18 files from the prior run matched.
  See `data/reports/drop_layout_20261214/final/folder_verification.json`.
- Published the tested `dist/singlefile/factoryprep.exe` (18,085,291 bytes),
  SHA-256 `274623b0cdc4cbad1c8bb124b6963fee32a5eea1a870ce9cc05465a249ba6ccd`.

### 2026-12-14 — drop documentation and verification follow-up

- Added [drop folder examples and a PowerShell lookup](../OPERATIONS.md#find-drop-results)
  and linked them from the docs index, readiness audit and JSON report contract.
  The lookup returned both saved SGP attempts for the example week, newest first.
  Clarified which executable the earlier manual audit verified and documented
  the commands for the opt-in sample suite and standalone smoke check.
- `FACTORYPREP_MANUAL_SAMPLES=1` with `uv run --offline --no-sync pytest -q
  --basetemp data/reports/drop_layout_20261214/docs-recheck` gave 973 passed and
  3 skipped in 128.89s. Smoke against `dist/singlefile/factoryprep.exe`,
  `uv run --offline --no-sync python scripts/check_docs.py` (82 Markdown files,
  11 profiles) and `uv run --offline --no-sync ruff check src tests` passed.

### 2026-12-14 — Reno worksheet picker handoff

- Published `dist/singlefile/factoryprep.exe` with the three-sheet desktop picker.
  SHA-256 `ba6c0cdb3bf8edd4c5133d07c8e8a6d1268a79c6af22a8a1e5855c2194544e8b`.
  The compiled drop help advertises the picker. Removed the previous executable
  after confirming its finished CCB run had saved its outputs.
- `uv run --offline --no-sync pytest -q` returned 968 passed and 14 skipped in
  151.82 seconds. Ruff, the docs check and `uv run --offline --no-sync python
  scripts/smoke_exe.py dist/singlefile/factoryprep.exe` passed.
- Source-level validation found five week-50 dates and 378.15 paid hours, with
  missing December 6 and 12 reported as a warning. The named source workbook
  retained its original SHA-256. The operator will perform the desktop drop
  against the new build. [EP-0021](../exec-plans/active/EP-0021-reno-sheet-picker.md)

### 2026-12-14 — Farmingdale merge with main and standalone EXE compatibility

- Merged `main` into `farmingdale` and adapted the Farmingdale integration to `main`'s automation, strict-warning, and single-EXE architecture.
- Updated `config/profiles/farmingdale.yaml` and mirrored `src/factoryprep/profiles/farmingdale.yaml` with `automation: {sheet_selection: unique, period: {strategy: none}}` and `detection.filename_patterns: ['farmingdale(?: .+)?']`.
- Updated `src/factoryprep/config.py` (`_keys` for `columns.allow_duplicate_headers` and `dates[].fix_3digit_year_2xx`), `src/factoryprep/engine.py`, `src/factoryprep/io.py` (preserving multi-sheet/validation-sheet support alongside `positional_rows`), and `src/factoryprep/pipelines/tabular.py` (`_protected_columns` including `aliases` and `allow_blank_when_inactive`).
- Renumbered the Farmingdale ExecPlan from `EP-0011` to `EP-0020` (`docs/exec-plans/active/EP-0020-farmingdale-load.md`) to avoid colliding with `EP-0011-fagl-workbook-preparation.md`.
- Updated `tests/test_farmingdale.py` (covering `strict=True` clean drops, `DATE_TYPO_CORRECTED` strict blocks vs `strict=False`/`--allow-warnings`, and `drop` unattended resolution), `tests/test_profiles.py`, and `scripts/smoke_exe.py` (12 embedded profiles plus Farmingdale bare EXE drop and typo gate).
- Built `dist/farmingdale-stage/factoryprep.exe` (18,656,919 bytes, SHA-256 `4b432bc446bf6de0b23a2385dc1741e37d99ac5108b25c180c23b5f520c37570`) via PyInstaller `--offline --no-sync` and ran `scripts/smoke_exe.py`: **PASS** (12 embedded profiles and Farmingdale positional CSV / typo gate). Replacing `dist/singlefile/factoryprep.exe` hit a host process file lock (`IOException`), so the verified binary remains in `dist/farmingdale-stage/factoryprep.exe`.
- Follow-up after testing `FAR-DailyOpenOrders (65).csv` drag-and-drop (`UnicodeDecodeError` at byte `0x96`): added `_read_delimited_text` in `src/factoryprep/io.py` (UTF-16 BOM, `utf-8-sig`, then `cp1252` fallback; invalid bytes still fail with `SourceError`), added `'far dailyopenorders(?: .+)?'` to `detection.filename_patterns` in both `farmingdale.yaml` copies, and added regression tests in `tests/test_farmingdale.py` and `scripts/smoke_exe.py`.
- Rebuilt `dist/singlefile/factoryprep.exe` (`18,656,836` bytes, SHA-256 `1C15DD8FF2104975AC8D96551000FDC3E77F05EA630FD73C92A5F166B4BB2A71`) directly via PyInstaller and passed `scripts/smoke_exe.py dist/singlefile/factoryprep.exe` (including `cp1252` `FAR-DailyOpenOrders (65).csv` with `0x96` en-dash). `uv run --offline --no-sync pytest -q` passed (`998 passed, 15 skipped in 51.34s`); `scripts/check_docs.py` and `ruff` passed.

### 2026-12-16 — Farmingdale integrated with the local drop updates

- Fast-forwarded `codex/manual-output-validation` from `1f6be8a` to `bdb0741`
  and reapplied the existing drop-folder and Reno picker edits. Resolved the
  documentation conflicts and assigned [EP-0022](../exec-plans/active/EP-0022-farmingdale-load.md)
  to Farmingdale because the completed drop-folder plan already used EP-0020.
- Verified Farmingdale's `Unscoped` results folders and the date-warning gate.
  `uv run pytest -q` returned **1006 passed, 15 skipped** in 143.40 seconds.
  Documentation passed for 86 Markdown files and 12 mirrored profiles, and Ruff
  passed for source, tests, and the standalone smoke script.
- Built `dist/farmingdale-integrated/factoryprep.exe` (21,106,222 bytes,
  SHA-256 `e785376f0d8483ea1a8f9c581aa543691cbeeb5b418e2cca165fbb3651007430`).
  The full copied-EXE smoke suite passed across all 12 profiles.
  A synthetic Windows-1252 `FAR-DailyOpenOrders` drop against the copied binary
  returned exit 2 for a date typo and exit 0 with `--allow-warnings`. The saved
  CSV preserved duplicate headers, normalized dates and source characters, and
  the input bytes matched before and after the runs.

### 2026-12-16 — Reno holiday hours and operator review

- The week 48 quality report traced 23 invalid cells to 22 holiday labels and
  `C4` containing `0 walked out`. The two holiday-only dates then had no accepted
  observations. The Nov 22 missing-date warning was independent of those errors.
- Reno now warns for each whole-cell holiday match counted as zero. The desktop
  picker asks before applying the single unambiguous numeric value from a note.
  Unattended runs report the suggestion and block publication for that cell.
- With simulated approval on a copy of the original workbook, the drop saved
  six dates and 188 paid hours, with 24 warnings and zero errors. Simulated refusal
  blocked publication. Both copies matched the original failed-run source hash.
- `uv run --offline --no-sync pytest -q --basetemp build/reno-full-tests`
  returned **1015 passed, 15 skipped**. Ruff and the docs check passed, including
  all 12 YAML mirrors. A copied EXE processed synthetic holiday rows under the
  default gate and reported a numeric note suggestion under closed stdin.
- The full copied-EXE smoke suite passed for all 12 profiles. Replaced
  `dist/singlefile/factoryprep.exe` with the tested 21,113,214-byte build and
  verified SHA-256 `0f4ffeee25998ce41d851e283c0cbb71bd9ac80f13040e81d5b0e545cbe47f57`.
  All three source hashes beside the EXE still match. The graphical confirmation
  remains an Explorer acceptance check in [EP-0021](../exec-plans/active/EP-0021-reno-sheet-picker.md).

### 2026-12-16 — Reno Sunday–Saturday template

- The supplied template established the `Profitcenter` heading and seven dated
  rows. Desktop output leaves Paid Hours blank when the selected tab has no date
  column. The warning and actual source observation counts are retained.
- Verification on copies of the named workbook preserved week 48's 188 paid
  hours and week 50's 378.15 paid hours. Each saved workbook had seven dates and
  the exact eight headers. Week 48 used simulated approval of `C4`.
- Pytest passed with **1015 passed, 15 skipped**. The opt-in local Reno sample
  test passed separately. Ruff and the docs check passed across all YAML mirrors.
  A copied-executable Reno smoke reproduced the supplied February template using
  synthetic employee hours and confirmed the picker command is packaged.
- Replaced `dist/singlefile/factoryprep.exe` with the verified 21,112,758-byte
  build, SHA-256 `3952c157f03705289f62059a6b34d1f55556ddd37bc0b8b89230e79f6e6eea9b`.
  The 14 neighboring files retained their hashes.

### 2026-12-16 — Reno missing-Sunday default

- The operator confirmed a missing Sunday date should show zero Paid Hours.
  The warning names the defaulted date and the JSON records it without adding a
  source observation. A Sunday that has actual hours uses the source total.
- Tests on isolated copies saved Sunday zero in weeks 48 and 50 while preserving
  188 and 378.15 weekly paid hours respectively. Week 50's missing Saturday
  kept blank Paid Hours. The staged and original source hashes matched.
- Pytest reported **1016 passed, 15 skipped**. Ruff, docs, and a targeted
  copied-EXE Reno smoke passed. The installed 21,113,889-byte EXE has SHA-256
  `46de8b006d31c60403c09ffda346866719be103a561b0646ecd1500abb38e19c`.
  The 15 readable neighboring files retained their hashes. An existing prepared
  workbook was open in another process during the installation hash check.

### 2026-12-16 — Reno load gate and reference worksheet

- The supplied workbook's `Reno 2026 wk 9!A1:H8` is the February example. The
  default output uses numeric Plant and Companycode, the reference Excel date
  format, General-format hours and the reference header and column presentation.
- The prepublication gate checks the exact column order, seven resolved dates,
  configured identifiers, finite nonnegative Paid Hours and numeric zero OT.
  The approved absent-Sunday zero remains valid. A week 48 copy produced seven
  rows and 188 paid hours with simulated approval of `C4`. A week 50 copy failed
  on December 12 even when warnings were allowed. No source hours were invented.
- Saved-cell comparison matched all 64 values, types and number formats with
  the reference. The comparison also checked fill, alignment, fonts and layout.
  Pytest returned **1026 passed, 15 skipped**. The opt-in local Reno sample,
  documentation and Ruff passed. The copied EXE matched the reference cells
  and rejected a requested week with no Saturday date.
- Installed `dist/singlefile/factoryprep.exe` (21,115,919 bytes), SHA-256
  `feeaf8568cb9acdac7a19877f58dc408522f38c017954c3de6cdec36ef16794b`.
  All 16 neighboring file hashes matched. The attached workbook and named
  timecard retained their source hashes.

### 2026-12-16 — Post-prep comparisons (EP-0025)

- Read the supplied DOCX and mapped each comparison to the source profiles.
  Added console values and JSON evidence for the manual pivot, cumulative
  CCB query, template detail and Taiwan totals. Reused the saved-report
  checks for same-run CBG and Dayforce pairs. No downstream query was run.
- `uv run pytest -q` passed 1,048 with 15 skipped. With
  `FACTORYPREP_MANUAL_SAMPLES=1`, `uv run pytest -q tests/test_manual_output_samples.py`
  passed 12. `uv run ruff check src tests` and `uv run python scripts/check_docs.py`
  passed. The synthetic Dayforce checks need real-export follow-up under TD-007/016.
- `scripts/build_exe.ps1 -OutputDirectory dist/post-prep` passed, including
  standalone smoke. Eight outputs on sample copies and the expected CCB
  block preserved all ten original and staged hashes. Independently checked
  the three CCB diagnostic components on 2,387 rows. The gate withheld that
  comparison from the console. See `data/reports/post-prep-exe/`.
- Installed `dist/singlefile/factoryprep.exe` (21,128,723 bytes, SHA-256
  `435be78f12eb14d1305808a667e378d070a71f2a660fb94b90749d46689e3318`).
  The previous on-disk EXE differed from the prior checkpoint. Backed it up
  under `build/post-prep-release` and verified all 21 neighboring file hashes.

### 2026-12-17 — Isolated post-prep PR verification

Exported the staged files against `origin/main` at `6c51ae9`, excluding
earlier local SGP and Taiwan parser edits. Verified imports from that export.
`uv run pytest -q` passed 1,038 with 15 skipped. The separate manual-output
suite passed 12 using local copies. Documentation checks passed for all 12
mirrored profiles and Ruff passed. The December 16 EXE used the full local tree.

### 2026-12-17 — Reno weekend defaults

- Extended [EP-0021](../exec-plans/active/EP-0021-reno-sheet-picker.md) and
  recorded [ADR-0019](../decisions/ADR-0019-reno-weekends.md). Each absent
  Sunday or Saturday gets a warning and zero Paid and OT Hours after source
  selection. Existing weekend hours and required weekday checks remain intact.
- Verified an isolated Week 50 copy through the selected-sheet route. The
  saved December 6 and 12 rows contained numeric zeros. Independent weekday
  sums matched 378.15 hours and original and staged hashes stayed unchanged.
  An older unattended sample initially failed on historical OFF headers.
  Excluding those layouts restored the fully sourced 178.5-hour week.
- `uv run pytest -q` passed 1,054 tests with 15 skipped. All 12 opt-in
  manual-output tests passed. `uv run python scripts/check_docs.py` and
  `uv run ruff check src tests` passed.
- Built the full local tree, including the existing SGP and Taiwan edits.
  Standalone smoke and a synthetic weekday-only XLSX drop passed. Verified
  dates, warnings, totals and the seven saved rows. Installed the verified
  EXE in `dist/singlefile` and checked all 21 neighboring hashes. The backup
  is in `build/reno-weekends-release`. Physical Explorer acceptance stays open.

### 2026-12-17 — Explorer validation of the operator EXE

- Dropped staged local samples through Windows Explorer onto an exact copy of
  `dist/singlefile/factoryprep.exe`. Compared 253,046 detail and header cells
  across CBG Core, CBG SSI, FAGL, GBR, JZ and SGP with the prior verified
  outputs. Values, types and number formats matched. Taiwan's 381-byte CSV
  matched byte-for-byte. The CCB workbook was withheld for the known
  row 2244 mismatch of 0.54 hours.
- Opened the Reno picker on a copy of the named workbook. Week 50 published
  December 6–12 with numeric zero hours for both missing weekend columns and
  378.15 paid hours from independently verified weekday sums. Cancel published
  no result. Two Week 48 runs recorded approval of `C4` without a separate
  confirmation action in computer use. Recorded [TD-032](../exec-plans/tech-debt-tracker.md)
  and kept [EP-0021](../exec-plans/active/EP-0021-reno-sheet-picker.md) active.
- Both Dayforce profiles prepared synthetic inputs with hash-bound synthetic
  evidence. Reconciled the saved pair to 16 paid and 4 OT hours and the local CBG
  pair to 1,949.28 paid and 42.36 OT hours. A local Farmingdale CSV was rejected
  because it lacked `Profit Center`. A synthetic Windows-1252 Farmingdale input
  passed with positional duplicate headers and normalized dates. A separate
  synthetic year-typo input was blocked and reported both corrections.
- Rechecked the original and staged hashes for 11 local sources and the EXE,
  plus six synthetic inputs and evidence files. All matched. Checks recorded
  1,054 pytest passes and 15 skips, 12 opt-in manual-output passes, and passes
  for documentation, Ruff and the standalone EXE smoke suite. Reports are in
  `data/reports/desktop-20261217-144521/`.

### 2026-12-15 — ANA open-orders load (`ana`) on `farmingdale` branch

- Added tabular `clear_values` rule support (`src/factoryprep/config.py`, `src/factoryprep/pipelines/tabular.py`) to clear exact trimmed placeholder strings to blank while keeping rows and non-placeholder substrings, logging `INFO: CLEARED_PLACEHOLDER_VALUE`, and rejecting duplicate headers on rule columns.
- Created mirrored `config/profiles/ana.yaml` and `src/factoryprep/profiles/ana.yaml` (`id: ana`, `automation: {sheet_selection: unique, period: {strategy: none}}`, `detection.filename_patterns: ['ana(?: .+)?', 'ana dailyopenorders(?: .+)?']`, dropping `Profit Center`, allowing duplicate positional `Description` headers, validating 5 MDY date columns with blanks permitted in `Commit Date`/`Updated Date`/`Original Updated Date` and `fix_3digit_year_2xx: true`, and clearing exact `'...'`/`'***'` placeholders in `Notes`).
- Added `tests/test_ana.py`, updated `tests/test_profiles.py` and `tests/test_validation_matrix.py`, added `docs/processes/ana.md`, `docs/exec-plans/active/EP-0023-ana-load.md`, updated indexes/contracts/state, and expanded `scripts/smoke_exe.py` for 13 embedded profiles and ANA bare EXE drop/typo checks.
- Rebuilt `dist/singlefile/factoryprep.exe` (`18,657,342` bytes, SHA-256 `682C27326EE5BF8E48C25223833A88264D8696E3B50791AD9728979C09A00C23`) on `farmingdale` and passed `scripts/smoke_exe.py dist/singlefile/factoryprep.exe`, `uv run --offline --no-sync pytest -q` (`1043 passed, 18 skipped in 71.70s`), `scripts/check_docs.py` (`85 Markdown files, 13 profiles`), `ruff check src tests scripts/smoke_exe.py`, and a read-only copy dry run of uploaded `ANA-DailyOpenOrders_(7).csv` (`1327 -> 1327` rows, 31 columns, `0` errors/warnings).

### 2026-12-17 — Ported ANA load onto branch `ANA` from `main`

- Branched `ANA` from `main` (`7cf0312`), cherry-picked `c6afd0c`, renamed the ANA plan to EP-0023 (now [EP-0030](../exec-plans/active/EP-0030-ana-load.md)) to avoid `main`'s `EP-0021`/`EP-0022`, aligned `drop` folder assertions (`factoryprep/ana/*_Unscoped_*/*_ana_prepared.csv`), and resolved index/state/log conflicts.
- Verified after integration: `uv run --offline --no-sync pytest -q` (`1089 passed, 18 skipped in 65.84s`), `scripts/check_docs.py` (`93 Markdown files, 13 profiles`), and `ruff check src tests scripts/smoke_exe.py` (`All checks passed!`).

### 2026-12-17 — ANA PR integration and filename checks

- Reconciled PR #12 with main, preserved Explorer/Reno evidence, and renamed
  the ANA plan EP-0026 to avoid the existing local EP-0023/0024/0025.
- Added ANA-DailyOpenOrders filename variants and unrelated-prefix regression
  tests. The existing filename and layout agreement remains mandatory.
- Integrated source: pytest 1,094 passed, 17 skipped; docs and Ruff passed.
  With the existing local code changes temporarily overlaid in an isolated
  checkout: pytest 1,104 passed, 17 skipped; docs and Ruff passed. These
  local changes were removed from the PR integration after the check.
- Used the existing development environment with `uv run --no-sync`; no
  integrated executable was built or production destination certified.

## 2026-12-17 CBG invoice and hours comparison

- Rechecked the original DOCX's preparation, SUM and COUNT instructions.
  [EP-0026](../exec-plans/active/EP-0026-cbg-invoice.md) and
  [ADR-0020](../decisions/ADR-0020-cbg-invoice.md) record the two-tab
  workbook, retained detail and whole-value filters. TD-033 tracks the
  missing same-week destination comparison.
- Ran the new standalone EXE on copies of invoices 1408, 1417, 1422 and
  1425. Used the reviewed November 21 week for the renamed 1417 source.
  Compared 17,848 saved cells and independently totaled both tabs using
  Decimal. Source hashes matched. See the [weekly results](../quality/CBG_QUERY_REVIEW.md)
  and local `data/reports/cbg-recheck/exe/verification.json`.
- `uv run pytest -q` passed 1,059 with 15 skipped. With
  `FACTORYPREP_MANUAL_SAMPLES=1`, `uv run pytest -q tests/test_manual_output_samples.py`
  passed all 12. `uv run python scripts/check_docs.py` and
  `uv run ruff check src tests` passed.
- PyInstaller and `uv run --no-sync python scripts/smoke_exe.py dist/cbg-invoice/factoryprep.exe`
  passed. The installed EXE and sole ZIP member match the tested binary
  (SHA-256 `e2b42bd8f287b5a1f8e93329cbffb72ac8df02e4d483daffcab575d28fff73da`).
  Backed up the actual previous local EXE and ZIP in `dist/pre-cbg-dc48a7eb/`.
  All three neighboring data files retained their hashes.

## 2026-12-22 ZPE Orders Windows verification

- Added a standalone smoke fixture for the bundled Orders profile. It exercises
  the bare-path drop with the observed SO Type spelling, checks the saved YTD
  value and compares the source bytes before and after. The standalone suite
  passed in the operator checkout.
- Built a separate Windows EXE from the Orders branch and dropped a byte-matched
  copy of the original export onto it. Preparation retained every detail row
  with zero errors or warnings. The saved YTD values and JSON normalization
  audit matched the expected spelling, and both source hashes matched.
- Isolated branch verification passed with 1,064 pytest tests and 15 skipped.
  The documentation checker and Ruff passed. Item key and receiving acceptance
  remain open under [TD-035](../exec-plans/tech-debt-tracker.md).

## 2026-12-22 ANA and CBG integration

- Reconciled ANA PR #12 with the CBG invoice changes on `main`. Both profile
  rules and evidence records were preserved. The ANA plan now uses
  [EP-0030](../exec-plans/active/EP-0030-ana-load.md) because the CBG invoice
  plan uses EP-0026.
- `uv run --no-sync pytest -q` passed 1,098 tests with 18 skipped.
  The documentation checker and Ruff passed. Receiving acceptance remains
  open under TD-001.

## 2026-12-22 ANA and ZPE Orders integration

- Reconciled Orders PR #15 with `main` after ANA PR #12 merged. Preserved
  ANA placeholder cleanup, the Orders SO Type alias and both smoke fixtures.
  The integrated package has fourteen profiles.
- `uv run --no-sync pytest -q` passed 1,113 tests with 18 skipped.
  Documentation and Ruff checks passed. A fresh standalone Windows build
  prepared both synthetic inputs in one drop with zero errors and warnings.
  The saved values, quality reports and source bytes matched expectations.

## 2026-12-22 ZPE Revenue profile and pipeline addition

- Added the `zpe_revenue` profile (`config/profiles/zpe_revenue.yaml` and identical
  `src/factoryprep/profiles/zpe_revenue.yaml`), strict YAML validation in
  `src/factoryprep/config.py`, `src/factoryprep/pipelines/zpe_revenue.py`, and
  detection/engine/post-prep/CLI/smoke wiring. Extracted shared `parse_unambiguous_date`
  and `exact_decimal_sum` helpers into `src/factoryprep/transform.py`.
- Added 17 regression tests in [tests/test_zpe_revenue.py](../../tests/test_zpe_revenue.py)
  and updated `test_inventory()` in [tests/test_profiles.py](../../tests/test_profiles.py)
  plus `scripts/smoke_exe.py` for 15 profiles.
- Verified locally against uploaded `ZPE_Revenue_AI_Ready.xlsx` (`--month 202609`):
  detected `zpe_revenue`, filtered `DPC DSR Revenue YTD` from 1,262 to 472 rows,
  applied 9 Deferred Revenue `Sales Document` rewrites (`2026.09`), populated
  472 `Segment` values with `'ZPE'`, wrote `YYYYMMDD` dates and 5-decimal revenue
  CSV strings matching `TCD Revenue check` September Net Revenue totals, with
  `saved_file == "matched"`, zero errors, and zero warnings.
- `uv run --offline pytest -q`: **1130 passed, 18 skipped in 107.33s**, exit 0.
- `uv run --offline python scripts/check_docs.py`: **PASS**, 101 Markdown files, 15 profiles, exit 0.
- `uv run --offline ruff check src tests scripts/smoke_exe.py`: **All checks passed!**, exit 0.
- Documented [ZPE Revenue runbook](../processes/zpe_revenue.md),
  [EP-0031](../exec-plans/active/EP-0031-zpe-revenue.md), and
  [TD-036](../exec-plans/tech-debt-tracker.md) for downstream PBI CSV acceptance
  and sanitized golden fixture coverage.

## 2026-12-23 Revenue PR #16 integration

Require an explicit billing month and keep the source-row exclusions in
the report. Use the received XLSX's saved formula values, validate the
Billing Document and Sales Document markers together, and retain the
zero-gross scope and staged CSV controls. Keep the PR's hidden-column audit
and reject hidden ranges beyond AJ.

PR #16 reported 472 September 2026 rows against a formula-free
AI-ready export. That sample was unavailable for the merge recheck. On the
received YTD workbook, the original PR rejected formula cells before selecting
December and reported 158 errors. Both the scoped PR revision and integrated local checkout prepared 363
rows with zero errors or warnings and matched the independently verified
December CSV byte for byte. The source workbook hash matched before and after.

Pytest passed 1,132 tests with 18 skipped. The focused Revenue, Orders and
ANA suite passed 46 tests after extending the formula-cache precision case.
The documentation and Ruff checks passed.

### 2026-12-16 — Taiwan decimal validation and Explorer drop

- Taiwan now requires explicit decimal hour values and preserves their precision
  in the CSV. A dash, clock text, or nonfinite value fails with the source row
  and column. The automatic drop displays the same source span used in the folder.
- `uv run pytest -q --basetemp build/tw-full` returned **1,033 passed, 15 skipped**.
  The opt-in Taiwan local sample comparison returned **1 passed**. `uv run python
  scripts/check_docs.py` and `uv run ruff check src tests` passed. The PyInstaller
  build and `scripts/smoke_exe.py` passed for the standalone EXE.
- The local sample was run using `scripts/test_actual_exe.py`, then dragged onto
  a copy of the same EXE in File Explorer. Explorer showed the successful drop,
  paths, and Enter-to-close prompt. Both runs saved seven rows over December 1–8
  with zero errors or warnings. All 28 fields and the source SHA-256 matched.
  Totals were 814.4678333333333 earned, 1,048 paid and 97 overtime hours. See
  `data/reports/taiwan-final/saved-output-check.json`.
- Installed the 21,117,181-byte EXE at `dist/singlefile/factoryprep.exe`, SHA-256
  `06bd717a9646d77dc5e91fe9667f7d75aeec8e20fb760d6c6a00c0791bf8790e`.
  The previous EXE is backed up under `build/tw-release`. Receiving CSV acceptance
  remains under TD-008.

### 2026-12-16 — SGP hour validation and Explorer drop

- SGP rejects dash placeholders in NORM/OT during automatic period inference,
  preparation and numeric corrections. True blanks remain blank. The two optional
  scheduled-time columns are recognized by normalized header names.
- `uv run pytest -q --basetemp build/sg-full` returned **1,036 passed, 15 skipped**.
  Both opt-in SGP sample checks passed, and the Taiwan sample recheck passed.
  Documentation, Ruff, PyInstaller and all-profile standalone smoke passed. The
  rebuilt EXE rejected a dash in OT at the exact source row and stopped before
  the next file.
- The standalone and Explorer drops of the local XLS inferred week ending
  November 28 and wrote 348 rows with zero errors or warnings. Explorer kept the
  result visible at Enter-to-close. All 6,631 saved values, types and formats
  matched between runs. The source comparison found one `LATE` serialization
  difference under 6e-17, matching the previous workbook. Both NORM and OT
  values matched exactly, and the 209 selected rows yielded 1,272 paid and 355
  OT hours. All source copies kept the original SHA-256. Evidence is in
  `data/reports/sgp-final/saved-output-check.json`.
- Installed the 21,116,304-byte standalone EXE at `dist/singlefile/factoryprep.exe`,
  SHA-256 `7cfc051b6da381026f9818e1f7361292c8a169868de3f7a03464b862789dcc1f`.
  The previous EXE is retained under `build/sg-release`. Receiving acceptance
  remains open under TD-001/015/027.

## 2026-12-21 ZPE preparation plans

- Reviewed the supplied DOCX and its 28 images. Recorded [source values and
  result examples](../references/ZPE_MANUAL.md), three proposed plans
  [EP-0027](../exec-plans/active/EP-0027-zpe-revenue.md),
  [EP-0028](../exec-plans/active/EP-0028-zpe-orders.md) and
  [EP-0029](../exec-plans/active/EP-0029-zpe-backlog.md), and TD-034–036.
  The manual hash was unchanged. No runtime or profile changes for ZPE.
- Checked the plan sections, example arithmetic, screenshot tuple count and
  month-end field count. Real input and receiving evidence remain open.
- The sandbox denied the first uv interpreter cache write. With normal
  cache access, `uv run pytest -q` passed 1,060 with 14 skipped.
  `uv run python scripts/check_docs.py` passed for 100 Markdown files and
  12 profiles. `uv run ruff check src tests` passed.

## 2026-12-21 ZPE Orders source and implementation

- Added the mirrored `zpe_orders` profile and tested the Orders processor,
  detection and prepare and validate commands. See the
  [runbook](../processes/zpe_orders.md) and [EP-0028](../exec-plans/active/EP-0028-zpe-orders.md).
- Strict preparation of the supplied December 16 YTD workbook exited 2 on
  4,919 case mismatches, with the JSON report written and candidate absent.
  All 5,098 item identifiers were blank. December contained 266 rows with
  gross USD 4620127.22825298822890684. The YTD gross USD was
  171642135.02727951150151969. Both totals matched the check tab to cents.
- An isolated test-only config accepted the observed spelling and produced a
  YTD workbook for verification. Independent comparison matched 209,059
  header and detail values and 15,294 exact numeric cells. Original SHA-256
  `322ef98b9277e6d23ef6faaefbb57bf5ca93a170df525972577fa83e59755128`
  matched afterward. TD-035 remains open. No executable was rebuilt.
- `uv run pytest -q` passed with 1,071 passed and 15 skipped.
  `uv run python scripts/check_docs.py` passed for 101 Markdown files and 13
  profiles. `uv run ruff check src tests` passed.

## 2026-12-21 ZPE Orders exact value confirmation

- The user confirmed `External Revenue` as the correct exact Orders value.
  Both profile copies already enforce it. The received file still needs
  correction before publication. Updated the runbook, EP-0028 and TD-035.

## 2026-12-21 ZPE Orders authorized correction and rerun

- Corrected 4,919 `External revenue` values to `External Revenue` in AF
  on a staging copy at the user's request. Strict `validate` and `prepare`
  both exited 0 with no errors or warnings. The local results folder
  contains the prepared workbook, both quality reports and a cell-level
  correction audit.
- Compared all 209,059 projected values with the original and verified all
  15,294 stored measure decimals. The original hash and source controls
  matched. The prepared file SHA-256 is
  `2aa6682a471827ace64bcfb1ba09b73fb83f29bba1ad6e6e3ffdb5679677fe6e`.
  Duplicate validation remains incomplete because all item IDs are blank.

## 2026-12-22 ZPE Orders EXE spelling fix

- Added an exact SO Type alias to the mirrored Orders profiles. Preparation
  writes `External Revenue` for source `External revenue` and audits each
  affected row in JSON. Other unknown spellings still fail.
- Rebuilt the bundle with PyInstaller and tested a bare-path drop of the
  original December 16 export. It prepared all 5,098 details with zero errors
  or warnings and 4,919 audited replacements. Independent verification matched
  209,059 projected cells, all 15,294 stored measure decimals, the source hash
  and control totals. Evidence is in `data/reports/zpe-orders-exe/`.
- Replaced `dist/singlefile/factoryprep.exe` with the verified 21,150,649-byte
  build, SHA-256 `987656ee1cb618f747253a1ca8d38a3c88980196f6ac05bf48c1409679a8d771`.
  TD-035 still tracks blank item keys and destination acceptance.
- `uv run pytest -q` passed with 1,074 passed and 15 skipped.
  `uv run python scripts/check_docs.py` and `uv run ruff check src tests`
  passed. The standalone EXE smoke passed across all thirteen profiles.

## 2026-12-22 ZPE Revenue December CSV

- Inspected the received YTD export and confirmed one A–AJ detail layout,
  native billing dates and all 108 deferred marker pairs in A and C.
  The operator approved Excel ROUND to five fractional digits for Gross and Net.
- Added mirrored `zpe_revenue` profiles, monthly preparation and saved-file
  verification. The quality report records excluded rows, marker edits,
  source and CSV scopes, and amount rounding differences.
- Validated and prepared `202612` with zero errors or warnings. The CSV has
  363 rows, including 83 zero-gross rows. Nine Sales Document values changed,
  and 127 Gross and 127 Net amounts required rounding. The saved gross
  and net totals are each `9003842.44693`. Quantity is 5,019.
- Independently compared 36 headers, 13,068 saved detail fields and grouped
  totals with the source. The original hash matched. Local evidence is in
  `data/reports/zpe-revenue/`. The approved receiving layout, historical F/G
  representation and fiscal/duplicate comparisons remain open under TD-034.
- Using the repository cache and existing environment, `uv run --offline
  --no-sync pytest -q` passed 1,092 with 15 skipped. The documentation and
  Ruff commands passed with the same uv options.

## 2026-12-23 ZPE Revenue standalone EXE

- Ran `scripts/build_exe.ps1 -OutputDirectory .tmp/zpe-revenue-release-20261223`
  with the repository uv cache. PyInstaller 6.22.3 built the binary, and the
  copied-EXE smoke passed across fourteen embedded profiles. The smoke now
  checks Revenue detection, validation and five-decimal monthly CSV output.
- Ran the rebuilt EXE on the received December workbook. Detection selected
  `zpe_revenue`. Missing month exited 2. Validation and preparation with
  `--month 202612` reported zero errors and warnings. The 363-row CSV and
  grouped controls matched the prior verified run, and the source hash matched.
  The CSV SHA-256 is
  `d2a15c5e0a3513e44853e8744f6c490880dae05181e2cfb67bdf93b5f8f6f242`.
  Evidence is in `data/reports/zpe-revenue/exe-20261223/`.
- Installed the tested 21,166,191-byte EXE as `dist/singlefile/factoryprep.exe`.
  Its SHA-256 is `610adb749d65543e1a273e23a91fb066b7f90b87f25cf35be2baf3476ea03018`.
  Archived the previous on-disk binary as
  `dist/pre-zpe-revenue-c25b9b61/factoryprep.exe` and verified the hashes of
  five files beside the installed binary.
- Pytest passed with 1,092 passed and 15 skipped. The documentation and Ruff
  checks passed.

## 2026-12-23 — readable terminal results (EP-0032)

- Extended Rich summaries across prepare, validate, batch, drop and FAGL.
  Results show the saved quality report path, severity-ordered issues and
  separate source comparisons. Redirected logs use plain text.
- `uv run pytest -q` reported 1,095 passed and 15 skipped.
  `uv run python scripts/check_docs.py` and `uv run ruff check src tests` passed.
- Built `dist/terminal-results/factoryprep.exe` with PyInstaller 6.22.3 and
  passed the copied-EXE smoke across fourteen embedded profiles. Forced Rich
  output on a legacy Windows stream used the ASCII spinner, showed the
  synthetic issue at row 2 in NORM and saved the quality report with exit 2.

## 2026-12-23 Standalone EXE rebuild after Revenue merge

GitHub merged Revenue PR #16 into main at 83df951. The build used that
revision together with the resolved local changes.

- Ran `scripts/build_exe.ps1 -OutputDirectory dist/revenue-merged-83df951` from
  merge 83df951 with the resolved local edits. The copied-EXE smoke passed
  with fifteen embedded profiles.
- The staged EXE detected the December YTD workbook and passed `validate` and
  `prepare` with `--month 202612`. Validation wrote only the quality report.
  Preparation produced 363 rows with 36 columns, including 83 zero-gross rows.
  Both runs had zero errors and warnings. The CSV matched the verified
  baseline byte for byte and the workbook hash matched before and after.
  Logs, quality reports and verification are in
  `data/reports/zpe-revenue/exe-merged-83df951/`.
- Installed the verified binary at `dist/singlefile/factoryprep.exe`.
  SHA-256 `04285dab9dcb4a5d64973a6715e95dde22da652d5ca62ac5ddaf4012cce122d8`.
  The earlier binary is backed up as
  `build/factoryprep-before-revenue-merged-83df951.exe`.
- `uv run pytest -q` passed 1,145 tests with 18 skipped.
  `uv run python scripts/check_docs.py` and `uv run ruff check src tests` passed.

## 2026-12-23 December Orders check on rebuilt EXE

- Ran `detect`, `validate -p zpe_orders` and `prepare -p auto` using
  `dist/singlefile/factoryprep.exe` and comparison month 202612.
  Validation and preparation each reported zero errors and warnings.
- Compared the output with the verified Orders workbook. All 5,098 YTD
  rows, 41 headers, 209,059 cell values, types and formats, and 15,294
  stored measure values matched. Only the creation and modification
  timestamps differed within the XLSX package.
- The December comparison contained 266 rows, quantity 4,616 and gross
  value 4620127.22825298822890684. The controls and source hash matched.
  Evidence is in `data/reports/zpe-orders-exe/exe-merged-83df951/`.
