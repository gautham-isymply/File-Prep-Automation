# Current state / agent resume checkpoint

**As of:** 2026-12-23. **Package:** `factoryprep` 0.1.0 (version unchanged).
**Scope:** local source-file preparation and quality reports with Python + uv.
No SAP extraction/loading, BW/DTP/ADSO, email, PBI or external Excel refresh.
**Assurance:** synthetic regression coverage plus the local sample comparisons
below; no workflow has documented production/destination certification.
Historical checkpoints and exact commands remain in the append-only
[execution log](EXECUTION_LOG.md); this page describes the current state only.

## ZPE workflows

[Orders](../processes/zpe_orders.md) prepares the original received XLSX with
the rebuilt EXE from merge 83df951 and the resolved local edits. The new
workbook matched the verified workbook's values, types, formats and controls.
The profile maps the exact `External revenue` spelling to
`External Revenue` in YTD and audits 4,919 changes. All 5,098 rows are retained
and their item keys are blank. Independent verification matched the workbook
projection, stored measure values and source hash. The receiving schema and
same-period results remain open under TD-035.
[Revenue](../processes/zpe_revenue.md) prepares a monthly CSV from the received
YTD XLSX. The December candidate has 363 rows including 83 zero-gross rows,
nine deferred Sales Document edits and 254 audited amount roundings.
An independent comparison matched all 13,068 detail fields and the source
hash. The approved receiving layout and fiscal comparisons remain open under TD-034.
[Backlog](../exec-plans/active/EP-0029-zpe-backlog.md) remains proposed.

## Implemented behavior

- [Terminal run results](../OPERATIONS.md#read-terminal-results) use Rich for
  status, row counts, saved paths, severity-ordered issues and source comparisons.
  Prepare, validate, batch, drop and FAGL show the exact saved quality report
  location. Redirected output uses plain text with full paths.

- [Post-prep comparisons](../OPERATIONS.md#post-prep-comparisons) print
  scoped values after successful preparation or validation. Drop and batch
  combine eligible CBG and US pairs. Core shows the manual pivot alongside
  the approved selection. CCB adds the open-ended comparison, Taiwan adds
  earned hours and both template workflows show the contributing rows.
  Destination queries and duplicate checks remain external.

- Fifteen byte-identical development/embedded YAML profile pairs: `sgp`, `gbr`,
  `cbg_core`, `cbg_starline`, `ccb`, `reno`, `jz`, `dayforce_ccb`,
  `dayforce_non_ccb`, `taiwan`, `fagl`, `farmingdale`, `ana`, `zpe_orders`, `zpe_revenue`.
- Six processing strategies: ten tabular profiles (including `farmingdale` and `ana`
  open orders with positional duplicate passthrough and opt-in `2xx` year-typo
  audit warnings and ANA-specific Notes placeholder cleanup), Reno timecards, JZ category/weekly extraction, monthly
  FAGL consolidation, positional ZPE Orders and monthly ZPE Revenue preparation.
  See the [process index](../processes/index.md) and
  [EP-0022](../exec-plans/active/EP-0022-farmingdale-load.md) for exact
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
- Paired CBG drops publish one workbook with Core and Starline SSI, plus
  two quality reports. Each clean report includes the combined source sums.
  Explicit single-component jobs retain Validation snapshots.
  See the [manual and query review](../quality/CBG_QUERY_REVIEW.md).
- Scripted prepare/drop use mirrored automation policies to resolve
  sheets, periods and correction/evidence locations;
  ambiguity fails without fallback. CCB defaults to Temp/latest source week and
  the packaged user-designated corrections file; CBG runs configured companions;
  JZ uses its reviewed calendar or mapped raw week cell; Farmingdale and ANA use
  unique-sheet layout/filename detection with `period: {strategy: none}`. Dayforce evidence and
  FAGL month remain explicit contracts. The known November source set has an
  exact three-hash embedded month binding; unknown exports cannot reuse it.
  The first failed automatic job stops later work.
  Explorer drops of recognized Reno Excel files open the three-sheet picker.
  Other guided operation uses explicit `--interactive`. See
  [readiness audit](../quality/DROP_READINESS.md) and
  [EP-0016](../exec-plans/completed/EP-0016-prompt-free-drops.md).
- Native cached XLS values/types/formats are read-only via xlrd; damaged inputs
  and reader warnings fail. SGP's zero-only padding is excluded solely from period inference; all348
  actual rows are retained. GBR's blank inactive clock-outs stay blank only when
  all three parsed hour fields are zero, checked after corrections. Packaged YAML assets are mirror-checked.
- Operator build: `dist/singlefile/factoryprep.exe`, 21,169,579 bytes, built
  2026-12-23 from merge 83df951 and the resolved local edits.
  SHA-256 `04285dab9dcb4a5d64973a6715e95dde22da652d5ca62ac5ddaf4012cce122d8`.
  The previous Explorer test of the named Reno workbook passed for week 50 and for
  cancellation. Week 48's separate hours approval remains unverified (TD-032).
  See [EP-0021](../exec-plans/active/EP-0021-reno-sheet-picker.md). This release
  embeds fifteen profiles and the approved corrections. Default runtime
  ignores adjacent YAML; intentional overrides require explicit CLI options.
  Source and destination certification stays open. See
  [EP-0017](../exec-plans/completed/EP-0017-single-exe-build.md).
- Drops allocate a fresh folder under `factoryprep/<profile>` beside the source.
  Folder names include the local run date and the resolved week ending, month
  or rolling source span. Farmingdale and ANA use `Unscoped`. See
  [EP-0020](../exec-plans/completed/EP-0020-drop-results-folders.md).
- [Reno](../processes/reno.md) prefers the latest fully sourced week across
  sheets, then the latest week with all weekdays. The desktop picker restricts
  preparation to one tab. Both routes warn and insert dated zero Paid and OT
  Hours for each absent Sunday or Saturday. Actual dates take precedence.
  Missing weekdays and unresolved employee hours block publication. The
  output gate checks the full date sequence and the load template's numeric
  values. The default XLSX follows the attached Reno reference tab's formatting.
  The picked route reads sparse XLSX cells and preserves original coordinates.
  Reno holiday matches count as zero with one warning per cell. On the desktop,
  the operator can approve an unambiguous number from an otherwise invalid note
  for the current run. The source workbook is read-only and approvals are recorded.
  Taiwan uses the user-confirmed rolling source span
  with Sundays excluded from required dates. No source dates/hours are invented.
  See [ADR-0014](../decisions/ADR-0014-reno-and-taiwan-calendars.md) and
  [ADR-0018](../decisions/ADR-0018-reno-load-gate.md).

## Verified local sample evidence

| Flow | Implemented/local evidence | Remaining acceptance |
|---|---|---|
| FAGL | November 2026: 16833 / 665 / 8224 detail rows for 3600 / 5600 / 7600; 13 summary exclusions; all 231498 reference data-cell values/types match. Independent saved-file check covers 231525 cells including headers, all stock formats `0.00`, per-currency totals and unchanged source/reference/manifest hashes. | Approved sanitized real-layout fixture and receiving-schema/operational acceptance; TD-024 / EP-0011. |
| JZ | Received 2026 weekly matrix supported; direct hours are Paid and next-row OT is separate. Week 8 template: 48/48 values/types, 40/40 data formats match. Week 46: five rows, Paid 18717.99 / OT 69.00. | Sanitized golden and operational acceptance; other years need reviewed mapping. TD-003 / EP-0001. |
| CBG | [Four weekly EXE comparisons](../quality/CBG_QUERY_REVIEW.md) checked 17,848 cells across both output tabs. Configured and manual scopes agree for each invoice. | Actual query period, results, loaded-tab and date mapping evidence needed under TD-033. TD-019/021/023 remain open. |
| GBR | Synthetic exact-header/date/number-format contract and weekly totals verified; collected WorkSegments CSV headers identify GBR. | Raw units/totals not yet accepted and approved prepared workbook absent; TD-004 / EP-0009. |
| CCB | Local formatting run retained 2676 rows and 11 RGB fills; Number `0.00` and AutoFilter verified by file inspection. | Stable approved correction key and destination acceptance; TD-005. |
| SGP | Explorer and standalone drops retained all 348 rows, including 49 Sunday padding rows. The week ending 2026-11-28 reconciles 209 selected rows to 1,272 paid and 355 OT hours. | Approved sanitized golden, receiving XLSX schema and desktop signoff; TD-001/015/027. |
| Taiwan | Explorer and standalone runs on source copies produced identical CSVs. Seven rows over Dec 1–8, 2026, with 1,048 paid and 97 OT hours. All 28 fields matched the source. | Approved sanitized golden and receiving CSV schema; TD-001/008. |

FAGL artifacts: ignored `data/fagl_output/FAGL_MM_RECON.XLSX`, adjacent quality
JSON and `data/fagl_review/saved_output_verification.json`.
[EP-0011](../exec-plans/active/EP-0011-fagl-workbook-preparation.md) and the
[FAGL runbook](../processes/fagl.md) define reruns and explicit YYYYMM.
JZ/CBG evidence: [JZ review](../quality/JZ_WK46_REVIEW.md),
[CBG review](../quality/CBG_WE20261107_REVIEW.md). Local samples are not committed
as approved sanitized production fixtures.

## Latest repository verification

2026-12-23 [merged Revenue EXE rebuild](../exec-plans/active/EP-0027-zpe-revenue.md).
The copied standalone EXE smoke passed for all fifteen profiles.
December validation and preparation reported zero errors and warnings.
The 363-row CSV matched the verified baseline byte for byte. The source
workbook hash matched. Pytest passed 1,145 tests with 18 skipped. Documentation
and Ruff checks passed.

2026-12-23 [Revenue PR integration](../exec-plans/active/EP-0031-zpe-revenue.md).
GitHub merged PR #16 into main at 83df951. The local checkout includes the
resolved edits on top of that revision.
The received December workbook produced 363 rows with zero errors and
warnings. The CSV matched the verified December candidate byte for byte
and the workbook hash was unchanged. Pytest passed 1,145 tests with 18 skipped. The focused Revenue, Orders and
ANA suite passed 46 tests after extending the formula-cache precision case.
The documentation and Ruff checks passed.

2026-12-23 [terminal results](../exec-plans/completed/EP-0032-terminal-results.md).
Pytest reported 1,095 passed and 15 skipped. Documentation, Ruff and the
copied-EXE smoke passed. `dist/terminal-results/factoryprep.exe` also rendered
the synthetic blocking issue and saved its audit in a legacy Windows encoding.

2026-12-23 [ZPE Revenue standalone EXE](../exec-plans/active/EP-0027-zpe-revenue.md).
The standalone smoke passed with fourteen embedded profiles. The EXE
validated and prepared the received December workbook using `--month 202612`.
The source hash matched and the saved CSV matched the verified source-run
CSV byte for byte. Pytest passed with 1,092 passed and 15 skipped. Documentation
and Ruff checks passed.

2026-12-22 [ZPE Revenue](../processes/zpe_revenue.md). Pytest reported
1,092 passed and 15 skipped. Documentation and Ruff checks passed. The
December validation and preparation both finished with zero errors and
warnings. The independent check matched all saved fields and grouped
controls against the received workbook. Evidence is in
`data/reports/zpe-revenue/`.

2026-12-22 [ZPE Orders](../processes/zpe_orders.md). Pytest passed 1,074 with
15 skipped. Docs, Ruff and the standalone EXE smoke passed. The rebuilt EXE prepared the original
workbook with zero errors or warnings. The independent comparison matched
209,059 projected cells with the specified spelling applied and all 15,294
stored measure decimals.

2026-12-21 [ZPE Orders](../processes/zpe_orders.md). Pytest passed 1,071
with 15 skipped. Docs and Ruff passed. Strict preparation of the received
workbook exited 2 on the exact SO Type discrepancy. A test-only profile
round trip verified 209,059 cell values and all 15,294 measure decimals.
The source hash matched. Receiving acceptance and the EXE build remain open.

2026-12-21. Planning review only. The existing suite passed 1,060 tests
with 14 skipped. Documentation and Ruff checks passed. These results
cover the existing project. No ZPE input or implementation was tested.

2026-12-17 [CBG invoice](../exec-plans/active/EP-0026-cbg-invoice.md)
passed 1,059 tests with 15 skipped, all 12 manual sample checks, Ruff and
documentation checks. The four original invoices and their staged copies
kept their hashes. Evidence is in `data/reports/cbg-recheck/exe/verification.json`.

2026-12-17 Explorer validation exercised all twelve profiles with an exact copy
of the installed EXE. Six local-sample XLSX flows matched 253,046 prior detail
and header cells in values, types and number formats. Taiwan's CSV matched
byte-for-byte. Reno week 50 matched independently summed weekday hours and saved
seven dated rows. The CCB gate blocked on the known 0.54-hour difference.
Both Dayforce profiles and Farmingdale's successful preparation used synthetic
inputs. The local Farmingdale CSV lacked required `Profit Center`, and a separate
synthetic year-typo fixture blocked as expected. Week 48 recorded an approval
without a separate confirmation action in computer use on two attempts (TD-032).
Local evidence is in `data/reports/desktop-20261217-144521/verification.json`.

2026-12-17 [Reno weekend defaults](../decisions/ADR-0019-reno-weekends.md)
passed 1,054 tests with 15 skips in the full working tree. All 12 manual-output
checks, documentation checks, Ruff and standalone smoke passed. Week 50 now
passes with two warnings, 378.15 paid hours and zero OT.

2026-12-17 isolated post-prep PR checks passed 1,038 tests with 15 skipped,
all 12 manual-output checks, Ruff and documentation checks. The December 16
local build and test counts below also include separate SGP and Taiwan
parser changes that remain outside this PR.

2026-12-16 [post-prep checks](../exec-plans/completed/EP-0025-post-prep-checks.md)
passed 1,048 tests with 15 skips. The separate local manual audit passed 12.
Ruff, documentation and standalone smoke passed. Staged EXE runs produced
eight outputs and blocked CCB on the existing 0.54-hour discrepancy. Ten
original and staged hashes matched. Dayforce remains synthetic. Evidence
is in `data/reports/post-prep-exe/`.

2026-12-16 SGP desktop drop ([EP-0024](../exec-plans/completed/EP-0024-sgp-drop.md)):
**1,036 passed, 15 skipped**. Both local SGP sample tests, the Taiwan sample
recheck, docs, Ruff, PyInstaller and standalone smoke passed. The local Explorer
drop showed the resolved week, both output paths and the Enter-to-close prompt.
The two saved workbooks agreed on all 6,631 cell values, types and formats.
All 348 SGP date displays, NORM/OT values and source hashes passed independent
comparison. Evidence is in `data/reports/sgp-final/`.

2026-12-16 Taiwan desktop drop ([EP-0023](../exec-plans/completed/EP-0023-taiwan-drop.md)):
**1,033 passed, 15 skipped**. The local Taiwan sample audit, docs, Ruff, PyInstaller
build and standalone smoke passed. The Explorer drop showed the rolling span,
published the same CSV as the closed-stdin run, and kept the result visible
until Enter. Original and staged source hashes matched. Evidence is in
`data/reports/taiwan-final/`.

2026-12-16 Reno load gate: the copied EXE reproduced the 64 cells of the
February example on `Reno 2026 wk 9!A1:H8` and rejected an incomplete week.
A Week 48 copy passed at 188 paid hours with simulated approval of `C4`. The
Week 50 copy blocked on December 12 even with warnings allowed. Pytest returned
**1026 passed, 15 skipped**. The local Reno sample audit, docs and Ruff passed.
The template, timecard and 16 files next to the installed EXE kept their hashes.

2026-12-16 Reno missing-Sunday default: isolated copies of weeks 48 and 50 saved
numeric zero on November 22 and December 6. The report identified both defaults
and the weekly totals remained 188 and 378.15 paid hours. A picked-sheet test
preserved positive hours on a sourced Sunday. Pytest reported **1016 passed,
15 skipped**. Ruff, docs and a copied-EXE Reno smoke passed. The source workbook
hash matched before and after installation.

2026-12-16 Reno template: copied-executable smoke reproduced all eight columns
and the seven February 22–28 dates and hours in the operator's example. Picker
tests on copies of the named workbook saved seven rows for weeks 48 and 50, with
blank Paid Hours on dates missing from the tab and total paid hours of 188 and
378.15 respectively. Pytest reported **1015 passed, 15 skipped**. The separate
local Reno sample comparison, Ruff and the documentation check passed.
Installation preserved the hashes of all 14 neighboring files.

2026-12-16 Reno hours review: an isolated drop of the named week 48 workbook
with simulated approval at `C4` saved November 23–28 at 188 paid hours with
22 holiday warnings, one approval warning and one missing-date warning.
Simulated decline blocked publication. The source hash matched the failed run.
Pytest reported **1015 passed, 15 skipped**. Ruff and the documentation check
passed. A copied standalone build also verified strict holiday-zero publication
and unattended numeric-note rejection against synthetic workbooks. The full
standalone smoke suite passed for all 12 profiles before the operator EXE was
replaced. The three inputs beside the EXE retained their hashes.

2026-12-16 Farmingdale integration: the active branch was fast-forwarded to
`origin/farmingdale` at `bdb0741`. The working tree combines the new open-orders
profile with the Reno worksheet picker and profile-specific drop folders.
The full pytest run recorded **1006 passed, 15 skipped**. Ruff and the
documentation check passed, including all 12 profile mirrors. The integrated
build passed the standalone smoke suite for all 12 profiles. The executable is
`dist/farmingdale-integrated/factoryprep.exe`, 21,106,222 bytes, SHA-256
`e785376f0d8483ea1a8f9c581aa543691cbeeb5b418e2cca165fbb3651007430`.
A copied-binary Farmingdale drop verified Windows-1252, positional headers,
normalized dates, `Unscoped` results and both warning outcomes with the source
unchanged. Receiving schema acceptance remains open under
[EP-0022](../exec-plans/active/EP-0022-farmingdale-load.md).

2026-12-14 Reno picker build: **968 passed, 14 skipped**. Ruff, the documentation
check and the copied standalone EXE smoke suite passed. The installed single-file
EXE advertises `drop --reno-picker`. Source-level validation of the named Reno
workbook's week 50 found December 7–11, 378.15 paid hours, and a single warning
for December 6 and 12. Explorer verification of the rebuilt EXE is pending the
operator's test.

2026-12-14 drop layout release: **973 passed, 3 skipped** with the real-sample
audit enabled. Ruff, docs/profile mirrors and standalone smoke passed. A copied
EXE reran ten inputs and generated eight prepared files. The CCB mismatch again
blocked publication and its report went into the CCB week folder. The rerun
preserved all ten source hashes and 18 prior result files. Verified nine folder
names and 253,027 saved cells. Release SHA-256
`274623b0cdc4cbad1c8bb124b6963fee32a5eea1a870ce9cc05465a249ba6ccd`.
Evidence is in `data/reports/drop_layout_20261214/final/`.
The documentation follow-up verified the [PowerShell lookup](../OPERATIONS.md#find-drop-results)
against two saved runs. Its fresh pytest run recorded **973 passed, 3 skipped**,
and the standalone smoke, documentation and Ruff checks passed again.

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
absent. CBG and CCB use configured selection. Reno has a desktop sheet picker.
TD-028 tracks actual source/calendar blockers; TD-025's stale-build issue is
closed for the singlefile/ release. TD-027 retains naming/desktop acceptance limits.

1. [EP-0001](../exec-plans/active/EP-0001-source-contract-certification.md): obtain
   approved sanitized fixtures and receiving contracts across all twelve profiles.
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
