# Operations runbook — source preparation only

## Read terminal results

Start with the status line for each workflow. **PREPARED** confirms the candidate
was written. **VALIDATED** confirms validation completed and provides the audit
path. **FAILED** identifies a blocked run. The result lists the source, worksheet,
row counts, quality counts and saved paths. On failure, the result row count
describes the rows processed before publication was blocked.

Read **Issues** in severity order, starting with errors. Issue codes and source
coordinates identify where to look. Open the printed **Quality report** path for
the full issue list and audit details. Startup failures appear on stderr and
may occur before the report can be written.

Rich adds color, sections and a live processing indicator in a terminal.
Redirected runs use plain text with full paths. Batch and drop runs end with a
count of completed jobs.

## Post-prep comparisons

Read **Post-prep** after a successful drop, prepare or batch job. Compare
the printed dates, plant or segment and record sources with your query before
matching the paid and OT sums. The console uses the actual run dates even
where the manual's example dates differ. A validation-only run labels its
results separately. Missing checks show **UNAVAILABLE**. A run with warnings
shows **PROVISIONAL** if it publishes. Failed runs withhold comparison values.

| Profile | What to compare |
|---|---|
| SGP | Selected DAYFORCEUC1 codes, NORM and OT. Counts show allowed blanks. |
| GBR | Selected departments excluding leave, REGHOURS and O1HOURS + O2HOURS. |
| CBG Core and SSI | Compare **Combined CBG** with the manual hours SUM for the printed week. The separate COUNT checks duplicate groups. See the [query review](quality/CBG_QUERY_REVIEW.md) for dates, both selections and sample totals. |
| CCB | Segment CCB, selected cost centers, Reg and OT1.5 + OT2. Use **Manual CCB query** for the open-ended filter from 2026-01-01. Only dates in this file contribute. |
| Reno and JZ | Reno daily rows for plant 3601. JZ profit centers for 3618 and 3614. Each prints the weekly template sum. |
| Dayforce CCB and non-CCB | Review export minimum dates and weekly Normal by Reg and OT 1.5. Compare **Combined US** after both attested files run. |
| Taiwan | Earned, paid and OT across the rolling file, plus the selected week if requested. |
| FAGL and Farmingdale | Outside the weekly manual. FAGL reports stock per company and currency. Farmingdale reports open-order detail counts. |

Drop the CBG invoice once for both tabs. For monthly Dayforce exports supply
the comparison Saturday and each file's refresh evidence sidecar. For example

```powershell
uv run factoryprep drop dayforce_ccb.xlsx dayforce_non_ccb.xlsx --week-ending 2026-03-14
```

Drop and batch combine one warning-free pair per group and week in this run.
For separate runs, pass both saved quality reports to `reconcile` as shown
below. The tool reads no destination data. For the manual's duplicate query,
expect zero groups with count above one across date, segment, plant, profit
center and record source. Repeated source detail rows alone cannot establish
whether a duplicate exists after loading.

## Monthly FAGL workbook

```powershell
uv run factoryprep prepare-fagl --manifest config/fagl-run.yaml --year-month 202611 --output data/fagl_output/FAGL_MM_RECON.XLSX
```

Edit manifest input paths/sheet names for the next exports; supply the reporting
month explicitly. All three companies rebuild together. Choose a fresh output or
add `--overwrite` to replace an existing output only after validation passes.
`--validate-only` writes the report without creating XLSX. See the
[FAGL runbook](processes/fagl.md) for exact supported headers, summary-color
checks, optional same-period reference comparison and failure handling.
Existing EXEs require a rebuild to expose the new command; this change does not
rebuild or certify an executable.

## Windows executable and drag-and-drop

On a Windows build PC with Python 3.11+ and uv, run from the repository:

```powershell
.\scripts\build_exe.ps1
```

The script also runs `scripts/smoke_exe.py` against a standalone copy outside the
checkout, using synthetic CSV/XLSX inputs, and fails if the smoke check fails.

Copy `dist\singlefile\factoryprep.exe` to the receiving Windows PC; Python and uv are not
required there. Build on the Windows architecture you intend to distribute.
The spec bundles the entire embedded profile directory using
[PyInstaller's data-file support](https://pyinstaller.org/en/stable/spec-files.html#adding-data-files).
The smoke script checks all fifteen profile descriptions, prompted/noninteractive
drops, JZ weekly extraction, three-company FAGL consolidation, ANA open orders, ZPE Orders
SO Type normalization and ZPE Revenue monthly CSV preparation. The execution
log records actual build results and platform acceptance limits (TD-025).

```powershell
.\factoryprep.exe --help
.\factoryprep.exe profiles
.\factoryprep.exe prepare --profile sgp --input "C:\Exports\source.xlsx"
.\factoryprep.exe prepare --profile zpe_revenue --input "C:\Exports\Revenue.xlsx" --month 202612 --output "ZPE Revenue Load.csv"
.\factoryprep.exe drop "C:\Exports\first.xlsx" "C:\Exports\second.csv"
.\factoryprep.exe drop "C:\Exports\source.xlsx" --profile sgp --strict
.\factoryprep.exe "C:\Exports\Attendance 23 - 29 Nov 2026.xlsx"
.\factoryprep.exe drop "C:\Exports\source.xlsx" --interactive
.\factoryprep.exe drop "C:\Exports\source.xlsx" --no-interactive --profile sgp --week-ending 2026-12-05
```

In Explorer, drag XLS/XLSX/XLSM/CSV/TSV sources onto the EXE. Default drops
ask no processing questions, including in a real terminal. Profile automation
rules resolve sheets, reporting periods and correction/evidence locations. Rich
logs show the resolution, important issues and output/report locations. The first
failure stops later files/jobs with exit 2; earlier successful outputs remain
separate. Preflight failures occur before a results folder/report is created.

### Find drop results

Open `factoryprep\<profile>` beside the source file, or use the `Results folder`
path printed in the terminal. Each folder name starts with the workstation's
local run date. The reporting period comes next, followed by a unique suffix.
The prepared file and its `*_quality.json` sit together. Check the report status
before using the prepared file. A quality-gate failure records `FAILED` and
leaves the report in that attempt's folder.

| Drop | Example folder relative to the source directory |
|---|---|
| Weekly SGP | `factoryprep\sgp\2026-12-14_WE-2026-11-28_<run-id>` |
| Paired CBG | `factoryprep\cbg\2026-12-17_WE-2026-12-05_<run-id>` |
| Rolling Taiwan | `factoryprep\taiwan\2026-12-14_Span-2026-12-01_to_2026-12-08_<run-id>` |
| Monthly FAGL | `factoryprep\fagl\2026-12-14_Month-2026-11_<run-id>` |
| Farmingdale open orders | `factoryprep\farmingdale\2026-12-16_Unscoped_<run-id>` |

This command lists SGP attempts for week ending November 28, newest first.

```powershell
Get-ChildItem -LiteralPath 'C:\Exports\factoryprep\sgp' -Directory -Filter '*_WE-2026-11-28_*' |
    Sort-Object CreationTime -Descending
```

A paired CBG invoice drop writes one XLSX with `Core` and `Starline SSI`
and two component quality reports under `factoryprep/cbg/<run-date>_WE-<date>_<run-id>`.
No Validation sheet is added. Select each detail tab once for its corresponding
external step. Explicit individual profile jobs still use their own folders. Only
configured companion groups resolve multiple profiles from one input. Explicitly
scoped Taiwan drops use `WE-<date>`. Jobs without an available period use
`Unscoped`. When inputs come from different directories, look beside each input.
Automatic rolling Taiwan drops also show the resolved source dates in the
console. See the [Taiwan runbook](processes/taiwan.md) for its CSV validation rules.

### Configure a drop

FAGL groups three configured siblings and resolves its reporting month from a
source-set binding, profile or `fagl-period.yaml` sidecar.

The build produces only dist/singlefile/factoryprep.exe. All profiles and approved
corrections are embedded; no external config folder is exported or required.
Default execution ignores leftover adjacent YAML. Use explicit --config-dir or
--overrides only when intentionally replacing embedded settings. For CCB the default selects Temp, the latest source reporting week,
and the user-designated correction file. Exact row/old-value and arithmetic gates
remain. Read-only XLS support removes the old manual conversion requirement.

Sheet precedence is --sheet > exact source_sheet > automation sheet rule > unique
layout. Week precedence is --week-ending > configured period strategy. Unknown
or conflicting evidence fails with its cause and the required config setting;
it never becomes a question. Configured defaults do not waive source quality.
See the [drop readiness audit](quality/DROP_READINESS.md) for rules, per-file
blockers, exact setup paths and a reproducible read-only audit command.

```powershell
.\factoryprep.exe "C:\Exports\2026 DSR Time Data v2.xlsx"
uv run factoryprep drop SOURCE.xlsx
uv run factoryprep prepare --profile ccb --input SOURCE.xlsx
```

Use CLI --profile/--sheet/--week-ending/--overrides/--config-dir to explicitly
replace those inputs. prepare also accepts reference and output/report paths.
Source/profile/asset hashes are rechecked before publication and resolved origins
are recorded in JSON. ERRORs and WARNINGs still block by default.

Legacy guided operation is available only with explicit --interactive. It retains
validated questions, skip/cancel/EOF behavior and correction previews. For
prepare, explicit --no-interactive retains the prior CLI-only execution route;
for drop it selects the automatic no-question route. validate/batch/detect remain
noninteractive. An Explorer-owned console waits for Enter only after completion
or failure so logs remain visible; terminal commands return without that pause.

## Python setup and inspect

```bash
uv sync --extra dev
uv run factoryprep profiles
uv run factoryprep describe sgp
uv run factoryprep detect --input SOURCE.xlsx
```

`--profile auto` selects only a unique compatible workflow after filename checks. Explicit profile/sheet options resolve ambiguity without prompts in other commands. `.xls` must first be exported to `.xlsx`; macro/formula/query execution is not supported.

## Validate then prepare

```bash
uv run factoryprep validate --profile sgp --input SOURCE.xlsx --week-ending 2026-03-14 --strict
uv run factoryprep prepare --profile sgp --input SOURCE.xlsx --output SGP_prepared.xlsx   --reference APPROVED_SINGLE_SHEET_HEADER.xlsx --report SGP_quality.json
uv run factoryprep prepare --profile reno --input TIMECARDS.xlsx --week-ending 2026-03-07
uv run factoryprep prepare --profile jz --input NORMALIZED_JZ.xlsx --week-ending 2026-02-28
uv run factoryprep batch --manifest config/examples/batch.yaml
```

`validate` writes a JSON report but no prepared output. ERRORs and WARNINGs block by default. Use `--allow-warnings` only for a reviewed candidate; the report records `WARNINGS_ALLOWED` and `diagnostics.quality_policy.warnings_block: false`. ERRORs cannot be waived. Replacing an existing candidate requires `prepare --overwrite`. Exit `2` is an expected failed quality gate. JSON report is stored next to the target by default with `_quality.json` suffix. Do **not** consume a prepared file simply because it exists; old outputs remain after a failed run.

## Triage protocol

The [quality gate and failure matrix](design-docs/QUALITY_GATES.md) defines startup
versus reported failures, candidate publication and evidence requirements.
Batch validates the entire manifest/config/path set before any job runs. Relative
batch paths use the current working directory. Runtime failures after preflight
continue later jobs. Batch warning exceptions require command `--allow-warnings`
and job `strict: false`; overwrite requires job `overwrite: true` separately.
Unknown/duplicate YAML keys fail; custom descriptive fields belong under `metadata`.

1. Check `status`, `summary.errors`, `summary.warnings`, then ordered `issues[].code`, `row`, `column` in report.
2. Match error to one [process contract](processes/index.md) and exact YAML; compare to actual file headers/type and manual page.
3. For output-header mismatch, obtain a verified destination template; no blind header reordering/renaming.
4. For CCB manual 65.8 example, require an approved row-keyed override; never change all rows matching that number.
5. For Dayforce, refresh and save/export externally, then provide a source-bound attestation as below. Python verifies its hash, not the truth of the attestation.
6. For a failed run, quarantine old prepared output outside the consumer's input directory until a new status PREPARED is confirmed.

Source confidentiality: avoid committing raw employee names/timecards or internal financial details. Use synthetic and properly sanitized fixtures. See [security](SECURITY.md) and [reliability](RELIABILITY.md).

## Manual correction contracts (2026-11-26)

Weekly metrics need a resolved Saturday, from profile automation or `--week-ending YYYY-MM-DD`. Date predicates affect diagnostics only. Missing period omits the weekly totals with a warning. Taiwan defaults to its user-confirmed rolling production span with Sundays excluded; an explicit week requests that window under the same calendar. Missing working dates still block. Core's four-department/week scope is now approved and embedded.

Copy a complete profile into a reviewed custom directory and pass `--config-dir` to declare supported business contracts. Keep its id unchanged. GBR `hours_encoding` maps each hour column to `excel_days`, `decimal_hours` or default `cell_format`. The default handles explicit duration cells/clock text and treats unformatted values of at least one as decimal hours; unformatted fractions block. Review unformatted units against a real source before acceptance. Setting `excel_days` on already-converted numbers would double-convert them; prepared workbooks should retain numeric format/units.

An Explorer drop of a Reno XLSX/XLSM opens the three most recent named week
sheets. Choose a tab to prepare just that week. Use `drop --reno-picker` to
open the same desktop picker explicitly. Unattended Reno commands prefer the
latest fully sourced week, then the latest week with all five weekdays.
Each absent Sunday or Saturday gets a dated row with zero Paid and OT Hours
and a warning. Missing weekdays block publication. Both routes use
unique dot/comma decimal parsing and block blank hours or unapproved status text.
Any owner-approved zero handling in a custom profile is audited. Table bounds use
absolute one-based worksheet row numbers. See the [Reno runbook](processes/reno.md).

Dayforce requires an overrides file with this structure (replace every illustrative value with the actual saved export's evidence):

```yaml
source_evidence:
  sha256: "<64-character SHA-256 of the refreshed saved source>"
  refreshed_at: "2026-11-26T09:00:00-05:00"
  approved_by: "<source owner or evidence reference>"
corrections: []
```

Compute the digest with `Get-FileHash -Algorithm SHA256 SOURCE.xlsx`. Supply this file using `prepare`/`validate --overrides REFRESH.yaml`, with an explicit profile and --week-ending. Each source needs its own matching evidence; batch manifests accept per-job overrides. Missing/mismatched evidence always blocks preparation. A fresh-looking date alone is insufficient; no Excel/OData refresh is executed.

JZ raw extraction requires a complete custom JZ profile with `source_mode: raw_cells` and an owner-approved `raw_source` contract. Retain category_mapping/output/column rules from the bundled profile. Supply sheet, approval reference, week_ending_cell, explicit date_input and categories mapping **every** known category to label_cell/paid_cell/ot_cell A1 addresses. All addresses must be distinct. Example shape for one category only:

```yaml
source_mode: raw_cells
raw_source:
  sheet: "<actual source sheet>"
  approval: "<approved Paid/OT mapping reference>"
  week_ending_cell: A1
  date_input: DMY
  categories:
    Direct Hours (Starline): {label_cell: A3, paid_cell: B3, ot_cell: C3}
    # Add all four other categories with reviewed, distinct cells.
```

The illustrative addresses are not the actual HC layout. Do not use this incomplete example on production files. No default raw HC mapping or paid/OT derivation is supplied. Normalized staging remains supported and provisional.

After preparing or validating both US files with matching weeks and attestations:

```bash
uv run factoryprep reconcile --group us --component CCB_quality.json --component NON_CCB_quality.json --output US_weekly_audit.json
```

Use `--group cbg` with Core and SSI reports. The embedded Core profile supplies
the approved departments and week column. Both components must be warning-free
with consistent issue counts, confirmed filters, matching scoped weeks and
complete finite metrics. Warning exceptions during preparation do not relax
these requirements. Missing evidence blocks combination.
