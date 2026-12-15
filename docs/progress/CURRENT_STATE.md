# Current state / agent resume checkpoint

**As of:** 2026-12-15. **Package:** `factoryprep` 0.1.0 (version unchanged).
**Scope:** local source-file preparation and quality reports with Python + uv.
No SAP extraction/loading, BW/DTP/ADSO, email, PBI or external Excel refresh.
**Assurance:** synthetic regression coverage plus the local sample comparisons
below; no workflow has documented production/destination certification.
Historical checkpoints and exact commands remain in the append-only
[execution log](EXECUTION_LOG.md); this page describes the current state only.

## Implemented behavior

- Thirteen byte-identical development/embedded YAML profile pairs: `sgp`, `gbr`,
  `cbg_core`, `cbg_starline`, `ccb`, `reno`, `jz`, `dayforce_ccb`,
  `dayforce_non_ccb`, `taiwan`, `fagl`, `farmingdale`, `ana`.
- Four processing strategies: ten tabular profiles (including `farmingdale`
  and `ana` open orders with positional duplicate passthrough, opt-in `2xx`
  year-typo audit warnings, and exact `clear_values` placeholder cleanup on
  `ana`), Reno timecards, JZ category/weekly extraction, and monthly
  FAGL consolidation. See the [process index](../processes/index.md),
  [EP-0020](../exec-plans/active/EP-0020-farmingdale-load.md), and
  [EP-0021](../exec-plans/active/EP-0021-ana-load.md) for exact
  contracts and tests.
- CLI: `profiles`, `detect`, `describe`, `prepare`, `validate`, `batch`, `drop`,
  `reconcile`, `prepare-fagl`. FAGL uses its manifest command or the automatic
  drop adapter, which maps configured siblings/month into the same consolidator.
  Generic detection/single-file prepare/batch do not consolidate it.
- Errors and warnings block new output by default; explicit warning exceptions are audited. Existing candidates require explicit overwrite. Source workbooks
  remain read-only. Reports record source hashes and diagnostic provenance.
  Ordinary reconciliation filters do not delete output rows; explicit exclusions do.
- Generic `--reference` checks column names/order only. FAGL's optional same-period
  reference compares all company tabs, headers, row order, values and numeric/text
  types, reporting stock-format differences separately.
- Reviewed row-keyed corrections, explicit duration units, audited table boundaries,
  weekly diagnostics, Dayforce exact-code matching/hash-bound refresh attestations,
  Taiwan continuity checks, and US/CBG combined source-audit reports are implemented.
- CBG Core/SSI XLSX outputs append `Validation`: existing source metric values,
  row counts, readable filters, period/scope, source hash and issues. Missing
  checks are blank/UNAVAILABLE; unconfirmed or unscoped values are PROVISIONAL.
  These are generated snapshots; regenerate after detail edits. See
  [EP-0012](../exec-plans/completed/EP-0012-cbg-validation-sheet.md).
- Default prepare/drop never ask for processing inputs. Thirteen mirrored
  automation policies resolve sheets, periods and correction/evidence locations;
  ambiguity fails without fallback. CCB defaults to Temp/latest source week and
  the packaged user-designated corrections file; CBG runs configured companions;
  JZ uses its reviewed calendar or mapped raw week cell; Farmingdale and ANA use
  unique-sheet layout/filename detection with `period: {strategy: none}`. Dayforce evidence and
  FAGL month remain explicit contracts. The known November source set has an
  exact three-hash embedded month binding; unknown exports cannot reuse it.
  Rich logs prioritize causes; the first failed automatic job stops later work.
  Guided operation remains explicit --interactive only. See
  [readiness audit](../quality/DROP_READINESS.md) and
  [EP-0016](../exec-plans/completed/EP-0016-prompt-free-drops.md).
- Native cached XLS values/types/formats are read-only via xlrd; damaged inputs
  and reader warnings fail. SGP's zero-only padding is excluded solely from period inference; all348
  actual rows are retained. GBR's blank inactive clock-outs stay blank only when
  all three parsed hour fields are zero, checked after corrections. Packaged YAML assets are mirror-checked.
- Verified release: `dist/singlefile/factoryprep.exe`, 18,657,342 bytes (SHA-256
  `682C27326EE5BF8E48C25223833A88264D8696E3B50791AD9728979C09A00C23`), rebuilt
  2026-12-15 on `farmingdale`. Standard build produces
  only this EXE with all 13 profiles and approved corrections embedded,
  exporting no config folder. Default runtime ignores adjacent YAML; intentional
  overrides require explicit CLI options. Copied-EXE smoke passes all 13
  profiles including Farmingdale and ANA positional CSV drops (`cp1252` and UTF-8),
  `DATE_TYPO_CORRECTED` strict/`--allow-warnings` gating, ANA `clear_values` placeholder cleanup, embedded corrections,
  ignored adjacent config, explicit overrides, native XLS, FAGL grouping and
  existing routes. Earlier PTY/Explorer/new-console evidence remains historical;
  desktop acceptance and source/destination certification stay open. See
  [EP-0017](../exec-plans/completed/EP-0017-single-exe-build.md),
  [EP-0020](../exec-plans/active/EP-0020-farmingdale-load.md), and
  [EP-0021](../exec-plans/active/EP-0021-ana-load.md).
- Reno now assembles the latest complete Sunday-Saturday week from unique actual
  date columns across sheets, using contiguous header interpretation and unique
  decimal dot/comma parsing. Taiwan uses the user-confirmed rolling source span
  with Sundays excluded from required dates. No source dates/hours are invented.
  See [ADR-0014](../decisions/ADR-0014-reno-and-taiwan-calendars.md).

## Verified local sample evidence

| Flow | Implemented/local evidence | Remaining acceptance |
|---|---|---|
| FAGL | November 2026: 16833 / 665 / 8224 detail rows for 3600 / 5600 / 7600; 13 summary exclusions; all 231498 reference data-cell values/types match. Independent saved-file check covers 231525 cells including headers, all stock formats `0.00`, per-currency totals and unchanged source/reference/manifest hashes. | Approved sanitized real-layout fixture and receiving-schema/operational acceptance; TD-024 / EP-0011. |
| JZ | Received 2026 weekly matrix supported; direct hours are Paid and next-row OT is separate. Week 8 template: 48/48 values/types, 40/40 data formats match. Week 46: five rows, Paid 18717.99 / OT 69.00. | Sanitized golden and operational acceptance; other years need reviewed mapping. TD-003 / EP-0001. |
| CBG | November 21 inspected configs: Core 272 rows / 14 columns, SSI 8 / 22. December 7 regenerated outputs add Validation; all 4020 detail/header cells match prior values/types/formats. Core 2617.47 REG / 67.15 OT, SSI 112.82 straight / 0.31 OT; combined totals remain provisional. | 2026-12-11 user approval and content-driven boundaries now support the current invoice: Core415/SSI8 rows; raw cell preservation and weekly totals verified. Sanitized/destination/invoice-identifier acceptance remain open. TD-019/021/023. |
| GBR | Synthetic exact-header/date/number-format contract and weekly totals verified; collected WorkSegments CSV headers identify GBR. | Raw units/totals not yet accepted and approved prepared workbook absent; TD-004 / EP-0009. |
| CCB | Local formatting run retained 2676 rows and 11 RGB fills; Number `0.00` and AutoFilter verified by file inspection. | Stable approved correction key and destination acceptance; TD-005. |

FAGL artifacts: ignored `data/fagl_output/FAGL_MM_RECON.XLSX`, adjacent quality
JSON and `data/fagl_review/saved_output_verification.json`.
[EP-0011](../exec-plans/active/EP-0011-fagl-workbook-preparation.md) and the
[FAGL runbook](../processes/fagl.md) define reruns and explicit YYYYMM.
JZ/CBG evidence: [JZ review](../quality/JZ_WK46_REVIEW.md),
[CBG review](../quality/CBG_WE20261107_REVIEW.md). Local samples are not committed
as approved sanitized production fixtures.

## Latest repository verification

2026-12-14 [weekly manual audit](../quality/MANUAL_OUTPUT_AUDIT.md): after the fixes,
reran the current CLI on the same seven inputs from `data/file`. Original and
staged source hashes match the first run. SGP's exact code matching reports 209
rows with 1,272 paid / 355 OT hours. All 415 Core Pay Rate cells now use Excel
Number display (`0.00`). Saved SGP and Core detail values and types match the
prior run. Both former expected failures now pass and TD-029/030 are closed.
Seven outputs published. CCB still blocks on the 0.54-hour mismatch. Dayforce
coverage uses synthetic files because the actual pair was unavailable.
Specialized suite **12 passed**. Default suite **960 passed, 14 skipped**.
Documentation and Ruff passed, including all 11 mirrored profile pairs.

The rebuilt standalone EXE passed the standard smoke suite and processed the
same seven source copies with closed stdin. Seven outputs matched the verified
CLI across 21,617 detail/header cells and the 130 supporting cells checked;
SGP totals and all 415 Core Pay Rate formats passed. The CCB report again
blocked publication on row 2244. All original and staged source hashes matched.
Release SHA-256 `bd0957e01b94294f02a3c86d51f8765c09081fdd52149e8dcd56e696199fd098`.
Evidence is in `data/reports/manual_20261214/exe/`.

2026-12-11 Reno/Taiwan follow-up ([EP-0019](../exec-plans/completed/EP-0019-reno-taiwan-calendar.md)): **954 passed,3 skipped in120.70s**, Ruff/docs
**PASS** (80 Markdown/11 mirrored profiles/assets). New single EXE18082754 bytes,
SHA-2567caf922e77be306a559b447e31d01c8fa240bbc61a1d8e189d9804ca6d26e37a.
Actual isolated closed-stdin EXE passes Reno7 days/Aug16-22/178.5 paid hours and
Taiwan7 retained Dec1-8 rows/paid1048/OT97 with zero warnings/errors/questions.
All ten input hashes unchanged. Eight actual drops: seven pass, CCB alone retains
its existing0.54 mismatch. Independent253027 saved cells match source/reference,
including all56 Reno cells and28 Taiwan values. Evidence:
data/reports/reno_taiwan_20261211/final/. Extended build and standalone smoke PASS; release inventory contains only the EXE.
User explicitly confirmed Taiwan rolling export/Sundays excluded. No runtime
questions, external config folder, numeric corrections or fabricated dates.

Earlier EP-0018 checkpoint:


2026-12-11 actual-file completion ([readiness](../quality/DROP_READINESS.md),
[EP-0018](../exec-plans/completed/EP-0018-actual-file-drop-completion.md)):
**924 passed, 3 skipped in84.96s**; Ruff **PASS**; docs **PASS** (78 Markdown files,
11 mirrored profiles, embedded assets). Rebuilt singlefile EXE and extended copied
standalone smoke **PASS**, inventory only EXE. SHA-256:
460ce510f8440fafed4c051e069bc1a43524832685efe7070adb030365b58227.
Eight actual no-stdin drops/all ten files: Core+SSI, GBR, SGP, JZ, FAGL pass without
warnings/errors/questions; CCB0.54 mismatch, Reno missing Saturday and Taiwan
multiweek/incomplete source fail clearly. Source hashes unchanged. Independent
saved-output checks pass252943 cells, including all231525 FAGL reference cells.
Evidence: data/reports/other_exe_20261211/final/. Core approved four-department
scope is embedded; SSI alias/trailers/MDY, JZ confirmed weekly route, conditional
GBR/SGP rules and exact-source FAGL month binding are shipped. Monetary Core footer
0.25 difference is diagnostic only; no amount changed and billing not certified.

Earlier actual CCB checkpoint:


2026-12-11 actual CCB/new EXE check: isolated copied EXE with stdin closed and
no external config/override flags resolves Temp / 2026-11-14 and 2622 rows.
Embedded profile/correction hashes match; exactly one 65.75 to 75.75 correction
is audited at source row 66. Processing completes in 3.568s, exit 2 / FAILED:
zero errors, one row-2244 TOTAL_MISMATCH warning. No workbook published; source
hash unchanged. This verifies unattended embedding, not source quality approval.
Local evidence: `data/reports/ccb_exe_20261211/actual-upi_k8g3/`.

2026-12-11 single-EXE distribution: **900 passed, 3 skipped in 103.21s**;
Ruff **PASS**; docs **PASS** (76 Markdown files / 11 mirrored profiles and two
packaged YAML assets). Standard build and copied-EXE smoke **PASS**. Release
directory contains exactly factoryprep.exe; default embedded configuration works
outside the checkout and ignores conflicting adjacent YAML. Numerical and source
quality contracts are unchanged.

Earlier unattended-policy checkpoint:

2026-12-10 unattended-policy follow-up: **900 passed, 3 skipped in 104.11s**;
Ruff **PASS**; docs **PASS** (74 Markdown files / 11 mirrored profiles plus
two packaged YAML assets). `scripts/build_exe.ps1 -OutputDirectory dist/updated`
and extended standalone smoke **PASS**. Actual ten-file validation-only audit
leaves every source hash unchanged; it identifies quality/setup failures rather
than approving incomplete sources. See [DROP_READINESS](../quality/DROP_READINESS.md).

Earlier guided-preparation checkpoint:

2026-12-10 guided prepare/corrections/configured-sheet follow-up: **840 passed,
3 skipped in 124.09s**; Ruff **PASS**; documentation **PASS** (71 Markdown files /
11 mirrored profiles). Real PTY synthetic CCB selected configured Temp without a
sheet question, applied the explicit example correction and preserved source
values/hash. Rebuilt EXE/extended standalone smoke **PASS**, including configured
CCB source-sheet choice without questions. Source/destination certification is unchanged.

Earlier guided-drop checkpoint:

2026-12-09 guided drops: **806 passed, 3 skipped in 105.99s**; Ruff **PASS**;
documentation **PASS** (69 Markdown files / 11 mirrored profiles). Current-source
EXE build and extended standalone smoke **PASS**. Real PTY questions/retry and
new-console wait-for-Enter behavior verified on synthetic input. Supplied sample
detection leaves all ten source hashes unchanged. No production certification.

Earlier verified checkpoint:

The 2026-12-07 fail-closed audit ([EP-0013](../exec-plans/completed/EP-0013-fail-closed-operations.md))
recorded **766 passed, 3 skipped in 45.72s**; Ruff **PASS**; documentation **PASS**
(67 Markdown files / 11 mirrored profiles). Two SGP blank rejection cases are
inapplicable by profile; the host denies real hard-link creation, so that case is
explicitly unverified (TD-026). No new EXE build or production certification.

Implemented: strict YAML/batch preflight, explicit overwrite, protected input paths,
unique candidate staging, input hash rechecks, atomic individual reports,
post-correction duplicate checks, unheaded/truncated-data guards and stricter
combined-audit evidence. The [failure matrix](../design-docs/QUALITY_GATES.md)
defines defaults and explicit exceptions. Output/report are still separate files.

Earlier same-day checkpoint:

The 2026-12-07 CBG summary verification recorded **631 passed,
2 skipped in 26.58s**, including 14 new summary tests; documentation **PASS**
(65 Markdown files / 11 mirrored profiles); Ruff **PASS**. Exact commands/results
are appended to the execution log. CBG summaries also passed saved-file and visual checks.
Use workspace-local `UV_CACHE_DIR=.uv-cache` and offline uv when relying on the
installed environment. File-level checks do not establish Excel UI behavior.

## Open work and next actions

Guided-drop engineering is ready under
[EP-0014](../exec-plans/active/EP-0014-interactive-file-drop.md). The ten-file
collection now includes CBG Core/SSI, CCB, GBR, JZ, Reno, Taiwan and all three FAGL
exports. SGP XLS now passes with active-hour period inference; real Dayforce twins are still
absent. CBG/CCB/Reno selection is now configured, with no default questions.
TD-028 tracks actual source/calendar blockers; TD-025's stale-build issue is
closed for the singlefile/ release. TD-027 retains naming/desktop acceptance limits.

1. [EP-0001](../exec-plans/active/EP-0001-source-contract-certification.md): obtain
   approved sanitized fixtures and receiving contracts across all eleven profiles.
   Use existing JZ/FAGL comparisons rather than reopening resolved sample semantics.
2. [EP-0011](../exec-plans/active/EP-0011-fagl-workbook-preparation.md): M1–M4 done;
   M5 operational/sanitized-fixture acceptance remains open. No BW work is planned.
3. [EP-0007](../exec-plans/active/EP-0007-manual-parsing-corrections.md) and
   [EP-0009](../exec-plans/active/EP-0009-gbr-output-contract.md): engineering done;
   remaining real contracts and GBR sample acceptance stay open.
4. [EP-0002](../exec-plans/active/EP-0002-harness-guardrails.md): docs/link/mirror
   checks work; full semantic schema, import-boundary enforcement and CI remain.

Run reports/output are separate files; explicit overwrite/report concurrency remains a risk,
report redaction/retention is external, and large-file performance is uncharacterized.
See the [debt tracker](../exec-plans/tech-debt-tracker.md) for closure conditions.
