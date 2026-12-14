# Operations runbook — source preparation only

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
The spec bundles the entire embedded profile directory (currently eleven YAMLs) using
[PyInstaller's data-file support](https://pyinstaller.org/en/stable/spec-files.html#adding-data-files).
The smoke script checks all eleven profile descriptions, prompted/noninteractive
drops, JZ weekly extraction and three-company FAGL consolidation. Actual build
results and platform acceptance limits are recorded in the execution log (TD-025).

```powershell
.\factoryprep.exe --help
.\factoryprep.exe profiles
.\factoryprep.exe prepare --profile sgp --input "C:\Exports\source.xlsx"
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

Each resolved source gets a fresh factoryprep-... folder beside it. A configured
CBG invoice resolves both Core and SSI jobs; only explicit companion groups
permit multiple workflows. FAGL groups three configured sibling exports once
and requires automation.year_month or a source-folder fagl-period.yaml. Company
filenames and source tabs come from config; raw exports do not prove month.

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
See the [all-eleven-flow audit](quality/DROP_READINESS.md) for rules, per-file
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

Reno defaults to uniquely interpreted contiguous date headers, actual cross-sheet calendar columns, unique dot/comma decimal parsing, blank_hours error and no zero_tokens. Latest complete Sunday-Saturday is selected without shifting source dates; invalid selected hours never trigger an older-week fallback. Explicit owner-approved zero handling can be declared in a custom profile, for example `blank_hours: zero` and `zero_tokens: [term]`; every use is audited. This example is **not** approval of those meanings. Missing source dates always block and are never filled. Table bounds use absolute one-based worksheet row numbers; summary_columns use canonical column names. Unknown trailers block numeric/date validation until the actual boundaries are reviewed.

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

Use `--group cbg` with Core and SSI reports only after a custom Core profile supplies approved department filters, a parsed reconciliation_date_column and `reconciliation_contract_confirmed: true`. Both components must be warning-free, with consistent issues/summary, literal confirmed/scoped booleans, identical periods and complete finite metrics. Warning exceptions on preparation do not relax combination. Missing evidence blocks combination. The combined artifact is local source totals, not downstream validation.
