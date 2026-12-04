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
