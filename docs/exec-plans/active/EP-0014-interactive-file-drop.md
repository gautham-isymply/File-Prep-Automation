# EP-0014 — Detect dropped files and ask for missing run inputs

**State:** active; engineering/build/Explorer drop verified, real-layout acceptance open
**Updated:** 2026-12-09
**Linked debt:** TD-025 (release smoke), TD-027 (filename contracts)
**Owner:** unassigned

## Objective

An operator drops a source file onto `factoryprep.exe`. A terminal opens, the
application identifies the appropriate configuration from reviewed filename rules
and compatible workbook structure, and asks simple questions for unresolved run
inputs. It then prepares the file and prints the result locations. Demonstration
after implementation: `factoryprep.exe "C:\Exports\SGP_attendance.xlsx"`.

The user authorized implementation, paused for collection, then resumed with
samples organized under `data/file`. Filename/layout resolution, guided prompts,
provenance and a current Windows EXE are implemented. Business/source certification
and receiving-desktop operation acceptance remain separate evidence.

## Baseline and scope

Version 0.1.0: eleven bundled profiles, ten single-source hours workflows and a
separate three-company FAGL workflow. Phase 1 implements filename selection and
interactive input collection for single-source drops. FAGL retains its manifest
command; a single export cannot be a complete consolidation. Hours, business
mappings, row filters, warning policy and destination contracts are unchanged.

## Starting repository facts (before implementation)

- [launcher.py](../../../src/factoryprep/launcher.py) already dispatches bare paths
  to `drop` and pauses an Explorer-owned console. The
  [PyInstaller spec](../../../factoryprep.spec) already has `console=True`.
- [drop.py](../../../src/factoryprep/drop.py) detects and runs files sequentially
  in fresh sibling folders. Missing inputs/ambiguities print an error and CLI
  instructions; there is no question-and-answer flow.
- [detect.py](../../../src/factoryprep/detect.py) examines headers or Reno date
  shape, not filename rules. Identical Dayforce schemas remain ambiguous. JZ
  weekly preparation exists in the engine but detection currently looks for its
  staging headers rather than the dedicated weekly matrix contract.
- [config.py](../../../src/factoryprep/config.py) rejects unknown processing keys;
  an optional `detection` regex-schema draft exists, but no profiles declare rules
  and detection/drop do not use them. Prompt requirements are not implemented.
- Weekly metrics require a Saturday week-ending date. Some processors can derive
  a period from source data; derivation is not universally safe. Dayforce requires
  existing source-bound refresh evidence through overrides, which `drop` does not
  currently expose. See [operations](../../OPERATIONS.md).
- A CBG invoice can contain both Core and SSI sheets. Filename alone may identify
  a workbook family without identifying one preparation job.
- Last recorded EXE smoke is 2026-11-26. TD-025 remains open. Existing uncommitted
  work predates this proposal and must be preserved.

## Unknowns and human decisions

1. Dayforce raw exports remain absent from the current ten-file collection. Exact
   documented/profile names have synthetic coverage; real variants need review.
2. SGP is a genuine legacy XLS; supply a separately exported XLSX to verify its
   readable source layout. Its observed filename regex is covered synthetically.
3. CBG chooses one compatible workflow per drop; CCB/Reno ask for the actual sheet.
   Per-run user selection resolves scope. Automatic multi-job processing is deferred.
4. Periods are explicit or prompted, except one complete Reno source week. Filename
   date suggestions and cross-file answer reuse are deferred; never pick latest week.
5. Dayforce prompts for an existing evidence YAML. Creating attestations or business
   mappings through a wizard is outside phase 1; unknown layouts explain --config-dir.
6. An actual local Explorer drag succeeded on a synthetic Reno file. Receiving-PC
   interactive questions/window lifetime still need operational acceptance; real
   terminal and new-console ownership/pause checks are already exercised below.

## Initial collected input inventory (2026-12-09, before new folders)

Read-only identification of six files under `data/file`, based on first-60-row
header/layout inspection, not a full preparation or certification run:

| Profile present | Observed file(s) | Identifying evidence |
|---|---|---|
| `ccb` | `2026 DSR Time Data v2.xlsx` | Both `CCB 2026 FTE Data` and `CCB 2026 Temp Data` contain all six required summary headers in row 1. `SAP Earned Hours` is a Date/cost-center matrix, not Taiwan input. |
| `gbr` | `export-WorkSegments-Weekly Hours.csv` | Row 1 contains all five required fields, with angle-bracket labels such as `<DATEIN>` and `<REGHOURS>`. |
| `jz` | `Labor  In Plant Support 2026 WK 46.xlsx` | Exact weekly sheet, year/week labels, all five normalized category labels and next-row OT labels match the configured 2026 matrix. One source covers BUS and DAT. |
| `fagl` | `FAGL/3600.XLSX`, `FAGL/5600.XLSX`, `FAGL/7600.XLSX` | Each `Sheet1` matches the exact 17-column raw header. Each `Sheet2` is a seven-column reduced sheet, not the raw source. Company names come from filenames; company/month remain explicit operator assertions. |

Missing from this folder: `sgp`, `cbg_core`, `cbg_starline`, `reno`,
`dayforce_ccb`, `dayforce_non_ccb`, `taiwan`. CBG Core/SSI may be in one invoice
workbook. Dayforce variants need two distinct source exports despite identical
header schemas. Previously inspected samples elsewhere are not counted as present
in this collection. No unclassified file remains, but CCB sheet scope is unresolved.

Local ignored evidence and reproducible inspection helper:
`data/reports/input_inventory_20261209/layout_evidence.json` and
`inspect_inputs.py`. No employee records or hours were printed. All six source
SHA-256 hashes match before/after inspection. Samples are not certified sanitized
fixtures. A single observed name per family does not establish a recurring regex.

## Implemented resolution and current sample evidence

2026-12-10 follow-on: [EP-0015](../completed/EP-0015-guided-preparation.md) extends the
shared questions to terminal prepare, offers CCB corrections and honors exact
profile source_sheet selection. The drop-only statements below describe the
2026-12-09 phase-1 implementation; ADR-0010 supersedes that restriction.

`detect.inspect_source` returns typed compatible profile/sheet candidates and
hashes. Full-match regexes use normalized basename stems, never folder labels.
`interactive.resolve_input` returns typed resolved options with provenance and
bounded validators. `drop` alone asks questions; engine checks selected input
hashes before preparation. Explicit profile/sheet options take precedence; shared
auto resolution also applies to detect/prepare/validate/batch without prompts.

Current ten-file folder: shared CBG invoice identifies Core and SSI; DSR identifies
CCB with two sheets; WorkSegments identifies GBR; Labor In Plant Support identifies
the JZ matrix; Temps-timecards identifies Reno with 44 compatible sheets; Production
Hours Update identifies Taiwan. Three FAGL files retain dedicated manifest routing.
SGP filename matches but legacy XLS cannot be read. Dayforce twins are absent.
`detection_evidence.json` records all ten unchanged source hashes; no source was
converted, altered or used as a production-certified fixture.

Missing required inputs in noninteractive drops fail before folders/reports. The
existing noninteractive `--allow-warnings` omission of optional tabular weekly
diagnostics remains compatible. Missing source hours, unknown units and unapproved
business mappings remain validation/configuration failures, never invented answers.

## Milestones / Progress

- [x] M1 — inspect launcher, drop, detection, config, engine and existing tests;
  write the proposed experience and unresolved decisions.
- [x] M2 — user resumed implementation; sampled names/layouts, regex schema and
  conservative phase-1 prompt/routing decisions recorded in ADR-0009.
- [x] M3 — typed resolution, matching, prompts, provenance/hash checks, mirrored
  YAML and process/runbook/regression updates implemented.
- [x] M4 — repository checks, eleven-profile standalone smoke and current EXE
  build pass; real interactive terminal and new-console pause exercised.
- [x] M5 — actual local Explorer drag of synthetic Reno workbook produced PREPARED
  output/report; source hash and tested EXE identity verified.
- [ ] M6 — receiving-desktop naming/operation acceptance; real Dayforce variants
  and readable SGP source remain unverified under TD-027.

## Step-by-step design

1. **Open the existing console and inspect the source.** Keep launcher dispatch
   and console ownership behavior. Validate supported file/path first. Explain
   legacy XLS conversion and damaged/unreadable files without asking unrelated
   questions. Do not start another terminal inside an existing terminal session.

2. **Resolve a workflow with evidence.** Add an optional, validated top-level
   `detection` section to profiles for reviewed filename patterns, subject to M2.
   Mirror both profile directories. Use case-insensitive basename matching with
   defined separator/token behavior; exclude directory names from matching.
   Retain candidate profile/sheet pairs and the matched rule rather than taking
   the first match. Explicit `--profile` takes precedence, while source
   compatibility still must pass. A unique filename match plus a compatible
   layout selects automatically. With no filename match, use unique structural
   recognition. Overlap, multiple compatible workflows/sheets, or filename/layout
   conflict produces an explanation and numbered choices; never silently switch
   to another profile. Restrict choices to compatible supported routes or cancel.
   If nothing is compatible, stop with a useful reason. Reuse processor-specific
   recognition for Reno and the approved JZ weekly matrix, not just generic headers.
   Dayforce CCB/non-CCB patterns must be mutually exclusive and reviewed because
   headers cannot distinguish them. No broad `*CCB*` shortcut or first-match rule.

3. **Collect unresolved run inputs before preparation.** Introduce a small
   resolution/preflight layer returning structured missing-input requests; do not
   parse exception text or retry arbitrary failures as questions. Keep terminal
   interaction in a new `interactive.py` adapter used by `drop.py`; processing
   modules stay noninteractive. Determine requirements from supported profile
   semantics and the selected route, with a bounded registry for prompt labels,
   validators and help. A parameter table is the first implementation artifact:

   | Input | When to ask | Validation / source |
   |---|---|---|
   | Workflow | Unresolved filename/layout candidates | Numbered compatible choices |
   | Worksheet | More than one compatible sheet | Numbered actual sheet names |
   | Week ending | Needed by extraction, continuity or weekly diagnostics and unresolved | Explicit YYYY-MM-DD, real date, Saturday; confirm suggestions |
   | Refresh evidence | Selected profile requires it and none supplied | Existing valid overrides file, matching source hash |
   | Reviewed config directory | Required mapping is unavailable | Fail with --config-dir guidance; no interactive business-rule creation |

   Reuse valid explicit options. Optional reference/custom output paths do not
   become compulsory questions. Incomplete source mappings, missing data cells,
   ambiguous hours units and unapproved Paid/OT definitions are actionable
   validation/configuration problems; operator text must not invent replacements.
   Existing warnings continue to block under the current quality policy.

4. **Make each question easy to answer.** Show the file and detected workflow,
   then ask one question with its reason, format/example and allowed choices.
   Invalid answers explain the issue and repeat that question without losing prior
   answers. Empty required answers repeat; Enter accepts only an explicitly shown
   valid suggestion. Provide skip-current-file and cancel-run controls. Ctrl+C
   cancels the run cleanly; EOF never loops indefinitely. A fully resolved file
   runs without an extra confirmation. For multiple files, resolve independently;
   reuse a week only after explicit operator choice and per-file validation.

5. **Keep scripts predictable.** Propose automatic questions for bare-file/drop
   invocations only when terminal input/output are interactive, plus explicit
   `--interactive` and `--no-interactive` controls. Without a usable terminal,
   unresolved requests fail promptly with required CLI options, exit 2 and no
   partial candidate. Existing `prepare`, `validate`, `detect`, batch and engine
   APIs remain noninteractive. Shared `auto` filename resolution applies to these
   commands too; prompts are a separate drop-only concern.

6. **Prepare once and show the outcome.** Pass the resolved request to the existing
   engine. Keep fresh result folders, unchanged sources and blocking quality gates.
   Print success/failure, prepared-file path when created, report path and a short
   actionable failure explanation. Preserve sequential mixed-success handling.
   Extend report diagnostics to record detection rule, selected profile/sheet,
   resolved parameter values and their origin (CLI, rule, source, operator), without
   logging a raw transcript. Preflight failures/cancellations need a concise
   terminal outcome; define any separate audit artifact before implementation.

7. **Document and package.** Update `cli.py`, `launcher.py` as needed, `config.py`,
   `detect.py`, `drop.py`, the new interaction/resolution modules, report contract,
   profile contract, operations/README and every affected process document.
   Keep old profiles without filename rules valid. If an accepted architectural
   decision must change, append an ADR rather than rewriting history. Extend
   `tests/test_executable.py`, `tests/test_io_cli.py`, config/route tests and
   `scripts/smoke_exe.py` before rebuilding; use current eleven-profile coverage
   and the FAGL/JZ routes required by TD-025.

## Verification and acceptance

Synthetic fixtures must demonstrate unique/no/conflicting/overlapping filename
matches, renamed incompatible workbooks, CCB/non-CCB separation, case/separators,
spaces in paths, CBG multiple sheets, Reno recognition and JZ weekly recognition.
Test missing week/evidence, invalid dates and choices, supplied-value precedence,
reprompt retention, skip/cancel/EOF/Ctrl+C, redirected stdin and noninteractive
execution without hangs. Test repeated and mixed-success drops, source hashes,
fresh outputs, report provenance and unchanged quality gates.

Required checks: `uv run pytest -q`, `uv run python scripts/check_docs.py`,
`uv run ruff check src tests`. Use workspace-local `UV_CACHE_DIR=.uv-cache` and
offline mode with the installed environment. After implementation, run
`scripts/build_exe.ps1`, standalone copied-EXE smoke with bounded scripted input,
and a real Explorer drop/console-lifetime check on Windows. Record observed
results, including limitations; no production/destination acceptance is implied.

Example implemented terminal flow (illustrative paths):

```text
File: SGP_attendance.xlsx
Detected workflow: SGP attendance
Worksheet: Attendance

The week-ending date is needed to calculate this week's totals.
Enter Saturday's date (YYYY-MM-DD), or type skip/cancel: 2026-12-05

Preparing...
Prepared: C:\Exports\factoryprep\sgp\2026-12-14_WE-2026-12-05_<run-id>\SGP_attendance_sgp_prepared.xlsx
Quality report: C:\Exports\factoryprep\sgp\2026-12-14_WE-2026-12-05_<run-id>\SGP_attendance_sgp_prepared_quality.json
Press Enter to close...
```

## Evidence / execution log

2026-12-09 — read repository state/architecture/router/plans/debt, relevant
launcher/detection/drop/config/engine code, executable tests, smoke script and
runbooks. Findings above describe current source, not a newly built executable.
This proposed plan and navigation/status notes are the only intended edits.
Required checks with workspace-local uv cache and offline mode: pytest **766
passed, 3 skipped in 60.48s**; documentation **PASS**, 68 Markdown files / 11
profiles; Ruff **PASS**, all exit 0. See the
[execution log](../../progress/EXECUTION_LOG.md). No new EXE build or operational
acceptance was performed.

## Decisions

2026-12-09 — user explicitly requested planning before implementation. Filename
matching plus guided missing-input prompts is the requested outcome. Detailed
patterns, fallback behavior and release scope remain proposals pending guidance.

2026-12-09 — implementation authorized, then explicitly paused by the user for
sample gathering. On return, inspect `data/file` and report collection gaps first;
do not resume runtime changes as part of this inventory request.

2026-12-09 — user provided organized samples and explicitly resumed implementation.
Implemented phase 1 and ADR-0009. CBG/CCB/Reno selection is per-run; no filename
period inference, business-rule wizard, automatic multi-job CBG or FAGL drop wizard.

## Implementation verification (2026-12-09)

- Focused detection/CLI/config/JZ suite: 229 passed. Initial pre-update run had one
  expected obsolete Dayforce-filename assertion (167 passed); assertion was updated
  for the requested explicit-rule behavior. One initial Ruff import-style finding
  was fixed. A rejected documentation patch was corrected; no runtime impact.
- `UV_CACHE_DIR=.uv-cache`, `UV_OFFLINE=1`: `uv run pytest -q` -> **806 passed,
  3 skipped in 105.99s**; `uv run ruff check src tests` -> **PASS**;
  `uv run python scripts/check_docs.py` -> **PASS**, 69 Markdown files / 11 profiles.
- `scripts/build_exe.ps1` -> **PASS**, PyInstaller 6.22.3 / Python 3.13.6 / Windows
  x64. `dist/factoryprep.exe`: 17894919 bytes, SHA-256
  `dcad6b4b1f935b867be8291db779e7df1128e6f461ed03f92fa9f1feea071440`.
  Optional hidden-import `tzdata` warning was emitted; no workflow uses ZoneInfo.
- Standalone copied-EXE smoke -> **PASS**: all eleven profiles, existing commands,
  interactive invalid-answer retry/EOF/cancel/skip, noninteractive no-hang,
  Dayforce name separation/evidence, JZ weekly extraction and FAGL consolidation.
- Real PTY default drop (without --interactive): prompted, rejected Sunday,
  accepted Saturday, prepared a synthetic source and returned normally without a
  final shell pause. Windows CREATE_NEW_CONSOLE check: prompted/prepared, remained
  running at Press Enter, then exited 0 after Enter. Ignored evidence/helper:
  `data/reports/input_inventory_20261209/console_smoke/evidence.json` and
  `check_console.py`. These checks used subprocess I/O rather than terminal UI automation.
- Actual Explorer file-to-EXE drag on a synthetic single-week Reno workbook ->
  **PREPARED**, source-derived Saturday, matching saved source/report hash and
  identical copied EXE hash. Windows UI actions targeted only an isolated Explorer
  window, then it was closed; no terminal UI was controlled. Ignored evidence:
  `explorer_drop_smoke/evidence.json`. A temporary non-shipped console probe launched
  the same way confirmed tty stdin/stdout and two attached processes (bootloader
  parent and frozen child). CIM process inspection was unavailable in the sandbox;
  no conclusion relies on its failed query or process enumeration.
- Real-sample detection only: all ten source hashes unchanged; shared CBG choice,
  two CCB sheets, 44 Reno candidates, GBR/JZ/Taiwan identification and legacy-XLS
  instruction. No full real-source preparation or destination acceptance claim.

## Risks / rollback

Misleading names can select business-identical schemas incorrectly; mitigate with
reviewed exclusive rules, layout checks, visible selection and provenance. Broad
fallbacks must not hide conflicts. Terminal capability detection must prevent
automation hangs. Repeated prompts must not apply another file's period/evidence.
Prompts cannot waive quality gates or certify unknown mappings. Keep output and
source protection in the existing engine. Roll back new drop resolution/interaction
and optional YAML fields together; existing explicit CLI workflows remain usable.

## Next step

Use the built EXE for receiving-desktop operational acceptance. Add Dayforce raw
exports and a separate SGP XLSX for further real-layout naming evidence. Engineering
and local Explorer routing are ready to try; keep this plan active until M6 is evidenced.

2026-12-10 follow-on: [EP-0016](../completed/EP-0016-prompt-free-drops.md) supersedes default questions with explicit automatic policy and fail-fast errors. Its updated/ release and readiness audit are current; the 2026-12-09 console/Explorer evidence above remains historical.
