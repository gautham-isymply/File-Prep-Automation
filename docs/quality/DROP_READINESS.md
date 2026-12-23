# Drag-and-process readiness — all twelve workflows

**Updated 2026-12-14.** Automatic drops never ask for workflow, worksheet, week
or corrections location. They resolve explicit YAML policy and source evidence,
then stop on the first failed job/file. Questions are a legacy `--interactive`
opt-in. A closing Explorer console still waits for Enter so its result is visible.

## Configure once

**2026-12-17 CBG update.** A paired invoice drop publishes one workbook in
the `cbg` folder after both checks pass. [Four invoice comparisons](CBG_QUERY_REVIEW.md)
cover the manual pivot, charge codes and hours query dates.

The standard build creates only `dist/singlefile/factoryprep.exe`. All twelve
profiles and the approved corrections YAML are embedded. Copy only the EXE;
no external config folder is produced or required. Explorer's working directory
and leftover adjacent YAML do not affect the embedded defaults.

Update source YAML and rebuild to change shipped defaults. Explicit CLI
`--config-dir` and `--overrides` remain available for intentional developer or
operator overrides; adjacent folders are never loaded implicitly.

Development changes belong in both mirrored profile directories. In an editable
checkout the CCB asset is the user-designated
[`config/examples/approved_corrections.yaml`](../../config/examples/approved_corrections.yaml);
the embedded asset is identical and checked by the documentation checker.

Sheet selection: CLI `--sheet` > exact profile `source_sheet` > configured
`automation.sheet_pattern` / selection > unique compatible layout. Filename
matches must also pass layout checks. Unrelated overlapping workflows fail;
only the explicit `cbg_invoice` group creates both component jobs.

Week selection: explicit CLI date > `automation.period`. Source dates use declared
parsing and Sunday–Saturday windows. `source_unique_week` refuses multiple windows;
`latest_source_week` is an explicit selection policy, not an inferred business fact.
No wall-clock date, file modification time, final worksheet or last populated JZ
column is used. Period selection changes diagnostics/extraction, not ordinary
tabular row retention. Missing hours/dates are never filled.

Custom JZ raw-cell contracts can select jz_raw_cell to read their configured
week-ending cell; approved Paid/OT/category addresses remain mandatory. Normalized
staging sources need a configured period or a declared source date column.

## Per-flow inference and remaining requirements

This table separates **implemented automatic rules** from **actual sample
validation**. Successful resolution does not mean a workbook passes quality gates.
All ten supplied source hashes matched after both the validation-only audit and
the standalone rerun. The [folder verification plan](../exec-plans/completed/EP-0020-drop-results-folders.md)
records the latter run's saved-file checks.

| Profile | File evidence and implemented config | Supplied sample result / remaining setup or source issue |
|---|---|---|
| `ccb` | DSR name + required headers; `sheet_pattern: 'CCB [0-9]{4} Temp Data'`; `latest_source_week` on Row Labels; bundled approved corrections YAML. Temp follows the saved local operator run. Change config for another approved scope. | Resolves Temp / **2026-11-14**, retains 2622 rows and applies exactly one correction. A separate **row 2244 TOTAL_MISMATCH** remains: 73.0534 versus component sum 73.5934. Source-owner review/correction is needed; no candidate is published. |
| `cbg_core` | Invoice group, Core2 tab and filename WE verified against MDY Pay Period End Date. User-approved departments: BUSWAY FITTINGS, BUSWAY STRAIGHTS, BWP, SMALL PARTS ASSEMBLY. Numeric-only Bill Amount footer with blank detail guards. | Actual isolated EXE prepares **415 rows / 2026-11-28**, REG 1870.92 / OT 42.36; other departments retained. Monetary footer differs by 0.25, recorded as diagnostic only; billing is outside the hours gate. |
| `cbg_starline` | Invoice companion; numbered SSI sheet; received text establishes MDY. Charge Code aliases CHARGECODE while raw label is preserved. BRD=Totals ends detail only with blank date/charge/hour trailer guards. | Actual isolated EXE prepares **8 rows / 2026-11-28**, straight 78.36 / OT 0. Later detail or ambiguous markers fail. |
| `gbr` | WorkSegments filename/layout, unique DMY DATEIN week, declared duration units. DATEOUT blank allowed only if all three parsed hour fields are exactly zero after corrections. | Actual isolated EXE prepares **587 rows / 2026-12-05**. Rows122/332 retained with blank DATEOUT unchanged and INFO audit. Nonzero/invalid/missing hours still block. |
| `jz` | Year/WK filename plus reviewed 2026 matrix/calendar and unique source column. Weekly route confirmed from existing user-designated EP-0010 template; raw/staging remain provisional. | Actual isolated EXE prepares **5 rows / 2026-11-21**, paid 18717.99 / OT 69. Other years/layouts require reviewed mappings; no HC split is inferred. |
| `reno` | Prefer the latest fully sourced week. Apply [Reno weekend defaults](../processes/reno.md) only after resolving actual columns. Native dates stay unchanged. | Actual isolated EXE prepares **7 days / 2026-08-16 through 2026-08-22**, paid **178.5**, OT0. Aug22 comes from adjacent wk35; text4.5 is parsed correctly. Missing weekdays, overlapping dates or invalid selected hours still fail. |
| `sgp` | Attendance name/layout, read-only XLS, Dayforce UC1 alias. Config active_hours NORM/OT ignores zero-only padding solely for period inference; all-zero sources use all dates. | Actual isolated EXE prepares **348 rows / 2026-11-28**; retains all 49 Sunday zero/blank rows unchanged. Positive hours spanning windows or invalid hours fail. |
| `taiwan` | User confirmed rolling export with Sundays excluded. Period none, source-span continuity excludes weekday6 only; every observed row remains validated and retained. | Actual isolated EXE prepares **7 rows / 2026-12-01 through 2026-12-08**. Only absent Sunday Dec6 is exempt; no filler rows/hours. Missing working dates and duplicates still block. Filename date supplies no period. |
| `dayforce_ccb` | Exclusive CCB filename + layout; Pay_Date unique-week rule; source-relative `{stem}.evidence.yaml` configured in YAML. | Synthetic route passes; real source absent. Needs refreshed saved export plus owner-provided SHA-256/timestamp/approval evidence. Missing/stale evidence fails with its exact expected path. Monthly multi-week exports need an explicit configured period policy. |
| `dayforce_non_ccb` | Exclusive non-CCB filename + same layout, Pay_Date and sidecar rules. Unknown names cannot resolve the two business-identical schemas. | Synthetic route passes; real source/evidence absent. Same freshness/period requirements; never create attestations automatically. |
| `fagl` | Maps 3600/5600/7600 XLSX siblings and Sheet1. Embedded source_periods binds the three exact hashes from the earlier accepted report to 202611. | Actual isolated EXE prepares all three tabs: **16833 / 665 / 8224 rows, 202611 without sidecar**. Changed/unknown exports require an actual month in rebuilt config or explicit source period file. Conflicting month fails; no month is guessed from raw values. |
| `farmingdale` | `FAR-DailyOpenOrders` or compatible layout, no reporting period, CSV output. Windows-1252 exports are accepted. | Reference CSV and synthetic tests cover column order and audited date fixes. A typo warning blocks publication by default. Receiving schema acceptance remains open. See the [Farmingdale runbook](../processes/farmingdale.md). |

## Example policy edits

Current CCB defaults already contain the scope, period and asset selection:

```yaml
automation:
  sheet_pattern: 'CCB [0-9]{4} Temp Data'
  sheet_selection: unique
  period: {strategy: latest_source_week, column: Row Labels}
  overrides: approved_corrections.yaml
```

FAGL's collected source set already has an embedded 202611 fingerprint binding
from the prior accepted report. New exports cannot reuse that binding after any
byte changes. Add a reviewed source_periods entry and rebuild, or set the actual
month in automation.year_month for a new build. An intentional source-folder
[period file](../../config/examples/fagl-period.yaml) is also supported; the EXE
itself requires no external config folder. Explicit periods must agree with a
matching known source binding. Month remains owner-supplied evidence.

To resolve a source's ambiguous reporting window, set an owner-reviewed fixed
Saturday with `period: {strategy: fixed, value: '2026-11-28'}`, or configure a
recurring supported strategy. This is a setup example, not approval for every flow.
Changing a period does not waive missing-date, negative-hour or arithmetic gates.

## Logs and reproducible audit

Drop results sit under `factoryprep/<profile>` beside each input, with local run
date and period in the folder name. The [operations guide](../OPERATIONS.md#find-drop-results)
shows weekly, rolling and monthly paths.

Automatic logs show the file, selected workflow/sheet/week and origin, corrections
count, result folder, important errors/warnings and candidate/report paths. INFO
detail stays in JSON, except applied corrections, explicit warning exceptions and
refresh attestations. The first failure stops later jobs/files; earlier successes
remain separate successful results. Every failed job publishes no new candidate.
Preflight failures have a clear console cause before a results folder exists.

Run a read-only source audit (no candidate files):

```powershell
uv run python scripts/audit_automatic.py data/file data/reports/automatic_20261210
```

Ignored local evidence: `data/reports/automatic_20261210/readiness.json` plus
per-job quality JSON. The audit deliberately checks every file/component to expose
all readiness gaps; processing drops stop on the first failure. Source hashes
remain unchanged. This is local evidence, not production/destination acceptance.

[Automation schema](../design-docs/PROFILE_CONTRACT.md) ·
[EP-0016](../exec-plans/completed/EP-0016-prompt-free-drops.md) ·
[debt tracker](../exec-plans/tech-debt-tracker.md)


## 2026-12-11 Reno/Taiwan follow-up

Further actual-cell inspection corrects the earlier Reno status assumption: Aug18
has numeric text4.5, rejected by comma-only parsing. A reviewed contiguous header
strategy now identifies Aug15-21 and Aug22-28 actual dates, and the latest complete
Sunday-Saturday period is assembled from unique columns without shifting dates.
Old noncontiguous native headers remain unchanged and are audited as omitted.
The user confirmed Taiwan is a rolling export with Sundays excluded; that rule
is now embedded. No date/hour is invented. Dayforce real refreshed exports and
source-bound owner attestations remain absent. See
[ADR-0014](../decisions/ADR-0014-reno-and-taiwan-calendars.md).

Reproducible standalone actual-file harness:
`uv run python scripts/test_actual_exe.py dist/singlefile/factoryprep.exe data/file data/reports/other_exe_20261211/final --include-ccb`.
It copies only the EXE outside checkout, closes stdin, captures per-case logs and
reports, and asserts source hashes unchanged. The audit above is validation-only;
final binary/output verification is recorded below.


## Earlier EP-0018 EXE and output evidence (2026-12-11)

The final harness exercised all ten files as eight independent drops with only the
EXE in its working directory, stdin DEVNULL and no flags/answers/external config.
Five cases passed: Core+SSI, GBR, JZ, SGP, FAGL. Every successful case has zero
warnings/errors. CCB, Reno and Taiwan fail for the causes above; no failed candidate
was published. No prompts occurred; all ten source hashes stayed unchanged.
All used profile hashes match the embedded YAML and CCB's applied correction matches
the packaged asset. FAGL records config_source_fingerprints, month202611.

Independent saved-output verification compares all detail cells for Core5810,
SSI176, GBR8805 and SGP6612; JZ's ten source hours and five Sunday dates match.
Core1870.92/42.36 and SSI78.36/0 reconcile independently under the approved filters.
JZ totals18717.99/69 match. FAGL matches all231525 header/data cells, types and
formats against the earlier accepted prepared workbook. Total252943 cells checked.
This proves local sample behavior, not production/destination certification.

Binary: dist/singlefile/factoryprep.exe,18075580 bytes; SHA-256
460ce510f8440fafed4c051e069bc1a43524832685efe7070adb030365b58227.
Distribution inventory contains only that EXE. Regressions:924 passed/3 skipped;
Ruff/docs and extended standalone build smoke PASS. Captured logs and machine
verification: data/reports/other_exe_20261211/final/{verification.json,
saved_output_verification.json,*.stdout.txt,*.stderr.txt}. Reproduce cell checks
with scripts/verify_actual_outputs.py and the prior data/fagl_output workbook.


## SGP Explorer and standalone evidence (2026-12-16)

The rebuilt EXE automatically prepared the local SGP XLS for the week ending
November 28. Explorer showed 348 retained rows, zero errors or warnings, both
output paths, and the Enter-to-close prompt. Its saved workbook matched the
closed-stdin run cell for cell. All 49 November 29 padding rows remained, and the
209 selected rows reconciled to 1,272 paid and 355 OT hours. The source hash was
unchanged. See [EP-0024](../exec-plans/completed/EP-0024-sgp-drop.md) and the local
evidence in `data/reports/sgp-final/`.

## Taiwan Explorer and standalone evidence (2026-12-16)

An Explorer drop of the local Taiwan CSV on the rebuilt EXE showed December 1–8
as the source span, published seven rows with zero errors or warnings, and held the
console at the Enter-to-close prompt. The standalone EXE produced an identical CSV
with closed stdin. Independent comparison checked all 28 fields and source hashes.
Evidence is in `data/reports/taiwan-final/`. See [EP-0023](../exec-plans/completed/EP-0023-taiwan-drop.md).

## Reno/Taiwan EXE evidence (2026-12-11)

Rebuilt embedded-only EXE:18082754 bytes, SHA-256
7caf922e77be306a559b447e31d01c8fa240bbc61a1d8e189d9804ca6d26e37a.
Copied alone outside checkout, stdin DEVNULL, only actual input paths. No prompts
or external config files. Reno PREPARED7 rows/2026-08-16..22,178.5 paid/0 OT,
10.742s; Taiwan PREPARED7 retained rows/2026-12-01..08, earned814.4678333333333,
paid1048/OT97,2.889s. Both have zero warnings/errors. All ten source hashes unchanged.
Other known actual cases pass; only CCB's existing0.54 mismatch still blocks.

Saved output verification independently checks all56 Reno values against actual
wk34/wk35 employee cells/header dates, and all28 Taiwan fields against original
CSV rows in original order. Combined checker passes253027 cells across all eight
successful profiles, including FAGL231525 reference values/types/formats. Logs and
machine evidence: data/reports/reno_taiwan_20261211/final/{verification.json,
saved_output_verification.json,*.stdout.txt,*.stderr.txt}. Reproduce:

```powershell
uv run python scripts/test_actual_exe.py dist/singlefile/factoryprep.exe data/file data/reports/reno_taiwan_20261211/final --include-ccb
uv run python scripts/verify_actual_outputs.py data/reports/reno_taiwan_20261211/final/verification.json data/fagl_output/FAGL_MM_RECON.XLSX
```

Regression954 passed/3 skipped; Ruff/docs PASS. Single-EXE build and extended standalone smoke PASS; distribution inventory only EXE.
Local sample success is not production or receiving-schema certification.
