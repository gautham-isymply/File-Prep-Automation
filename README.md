# FactoryPrep — Factory Insights File Preparation CLI

> **Agent navigation:** start at [AGENTS.md](AGENTS.md) → [docs/index.md](docs/index.md); see [current state](docs/progress/CURRENT_STATE.md).


A **Python 3.11+ / uv** tool that prepares manual Factory Insights source files and produces structured quality reports. It intentionally does **not** connect to SAP BW, execute DTPs, delete BW data, send emails, or update PBI.

This project was derived from the user-provided *FactoryInsights_MANUAL_LOAD_Process.docx* (39 pages). The implementation preserves its **pre-load / file preparation** scope; downstream ADSO SQL and SAP steps are excluded. The inventory ECC extract manual supplies the additional FAGL flow. JZ, CBG, CCB and FAGL samples have since been inspected or prepared locally; approved sanitized fixtures and receiving-schema/operational acceptance remain incomplete. See [current status](docs/progress/CURRENT_STATE.md) for evidence and limits.

## Quick start

Monthly inventory FAGL consolidation uses `prepare-fagl`: map three company
exports in [config/fagl-run.yaml](config/fagl-run.yaml), supply an explicit
`--year-month YYYYMM` and `--output PATH`. It rebuilds tabs 3600/5600/7600 together.
See [the FAGL runbook](docs/processes/fagl.md) for commands, supported raw layout
and changing input paths. November 2026 sample comparison is locally verified;
downstream certification remains open.

Install [uv](https://docs.astral.sh/uv/) if it is not installed. `uv sync` installs dependencies from the tracked `uv.lock` (internet or a configured company mirror is needed on first installation).

```bash
# From the unzipped project root:
uv sync --extra dev
uv run factoryprep profiles
uv run factoryprep describe gbr
uv run factoryprep detect --input /path/to/an_export.xlsx

# Prepare one file (output is new; original is untouched):
uv run factoryprep prepare --profile auto --input /path/to/sgp.xlsx \
  --output /path/to/sgp_prepared.xlsx

# Validate without creating an output file:
uv run factoryprep validate --profile taiwan --input /path/to/taiwan.csv

# Validate exact target columns using a real single-sheet load template:
uv run factoryprep prepare --profile ccb --input /path/to/ccb.xlsx \
  --reference /path/to/ccb_destination_template.xlsx \
  --output /path/to/ccb_prepared.xlsx

# Weekly Reno timecard conversion:
uv run factoryprep prepare --profile reno --input /path/to/reno.xlsx \
  --week-ending 2026-03-07 --output /path/to/reno_prepared.xlsx

# Process a declared set of files:
uv run factoryprep batch --manifest config/examples/batch.yaml

# Run tests:
uv run pytest -q
```

Once a run establishes a safe report context, a `*_quality.json` report is generated next to the expected output, including handled preparation failures. Configuration, detection, manifest or unsafe-path failures can occur before a report is written. ERRORs and WARNINGs block output by default. An explicit `--allow-warnings` permits a reviewed candidate and records `WARNINGS_ALLOWED`; ERRORs always block. Existing outputs require `--overwrite`. Exit status `2` represents a validation/preparation failure.

Weekly diagnostics use a configured/inferred Saturday or explicit `--week-ending`; monthly source rows remain in the candidate. Dayforce requires hash-bound refresh evidence using `--overrides`. Reno's unattended mode assembles the latest complete Sunday–Saturday week. An Explorer drop opens the three-sheet picker and uses the chosen sheet's actual dates. Taiwan validates its confirmed rolling production span with Sundays excluded, retaining all observed rows. See [correction contracts](docs/OPERATIONS.md#manual-correction-contracts-2026-11-26) and the [Reno runbook](docs/processes/reno.md).

## Workflow inventory

| `--profile` | Input file described in manual | Output preparation | Manual pages |
|---|---|---|---|
| `sgp` | SGP attendance workbook | Date `yyyymmdd`; drop scheduled start/end columns | 1–2 |
| `gbr` | GBR WorkSegments workbook | DMY date normalization; `REGHOURS`, `O1HOURS`, `O2HOURS` Excel fractions ×24 | 5–9 |
| `cbg_core` | CBG Starline Core2 | Skip preamble/total rows; `Pay Rate` numeric; sheet `Core` | 12–13 |
| `cbg_starline` | CBG Starline SSI | `W/E Date` normalization; delete `Shift`; numeric `BRD` | 13–16 |
| `ccb` | CCB hours workbook | Numeric Reg/OT/Total; delete `Notes`; flag manual 65.8 example | 20–22 |
| `reno` | Reno (3601) weekly employee timecards | Sum hours per date using the selected worksheet or the unattended complete week | 26–27 |
| `jz` | Received 2026 weekly matrix, normalized staging or approved cell mapping | Five BUSWAY/COP/FIB/RAC/DAT rows; direct Paid and separate OT; template-based Sunday | 29–30; supplied 2026 template |
| `dayforce_ccb` | Dayforce CCB export | Remove `3600172100 > Receiving Farmingdale`; audit category totals | 32–35 |
| `dayforce_non_ccb` | Dayforce non-CCB export | Validate fields and compute Reg / OT totals by location + cost center | 32–35 |
| `taiwan` | Taiwan production-hours file | Date/series/null/negative checks and normalized CSV output | 36 |
| `fagl` (use `prepare-fagl`) | Three monthly company exports | One workbook, ordered 3600/5600/7600 tabs, audited summary exclusions and explicit YYYYMM | Inventory ECC extract, FAGL Steps 1–7 |

**Important distinction:** filters used in the manual to *validate totals after a load* (SGP departments, GBR departments and leave codes, CBG pay codes/charge codes, CCB CCs, Dayforce category/location filters) are **used for reconciliation metrics only**. They do **not** remove rows from the prepared source. Only documented pre-load exclusions remove rows (such as Dayforce Receiving Farmingdale).

## Commands

```text
factoryprep profiles [--config-dir PATH]
factoryprep detect --input FILE [--sheet NAME]
factoryprep describe PROFILE [--config-dir PATH]
factoryprep prepare --profile ID|auto --input FILE [--output FILE]
                    [--sheet NAME] [--week-ending YYYY-MM-DD]
                    [--reference TEMPLATE.xlsx] [--overrides corrections.yaml]
                    [--strict|--allow-warnings] [--overwrite] [--report JSON_FILE] [--config-dir PATH]
factoryprep validate (same check flags as prepare, without --overwrite; never writes prepared output)
factoryprep batch --manifest jobs.yaml [--strict|--allow-warnings]
factoryprep drop FILE... [--profile ID|auto] [--sheet NAME] [--week-ending YYYY-MM-DD]
                         [--overrides FILE] [--interactive|--no-interactive]
factoryprep prepare-fagl --manifest sources.yaml --year-month YYYYMM --output FILE.xlsx
                         [--reference PREPARED.xlsx] [--report JSON_FILE]
                         [--overwrite] [--strict|--allow-warnings] [--validate-only]
factoryprep reconcile --group us|cbg --component A.json --component B.json --output combined.json
```

FAGL uses its dedicated manifest command or an automatic drop adapter that groups configured company siblings and requires an explicit configured reporting month. Generic single-file prepare and batch do not consolidate it.

Scripted prepare/drop use strict profile automation. A recognized Reno Excel workbook dropped from Explorer opens the [worksheet picker](docs/processes/reno.md#operator-selected-desktop-contract-2026-12-14). Filename patterns must agree with supported layouts. CCB selects Temp, latest source week and its packaged corrections YAML. The CBG invoice group resolves both components, and Dayforce requires its configured source-owner evidence sidecar. A failure stops subsequent files/jobs immediately with important causes first and detailed JSON logs. Explicit `--interactive` opens the legacy guided flow. See the [all-profile readiness/config audit](docs/quality/DROP_READINESS.md) for what is inferred and which supplied files still fail source-quality checks.

The output filename extension must match the profile (`.csv` for Taiwan, `.xlsx` for the other profiles). CSV uses UTF-8 with BOM for Excel compatibility. Source `xls` files must first be exported to a separate `xlsx` copy because `openpyxl` does not read legacy `.xls`. Excel formulas, macros, OData/PowerQuery connections, and linked source refreshes are **never executed** by this CLI.

## Reports, issues, and governance

The JSON report includes source path, selected sheet, input/output row counts, output columns, errors, warnings, details (`row` uses the actual Excel row number), excluded-row count, and filtered source totals. Examples of codes:

- `MISSING_COLUMN`, `DUPLICATE_HEADER`, `EXPECTED_COLUMN_MISSING`, `DESTINATION_COLUMNS_MISSING`, `DESTINATION_COLUMNS_EXTRA`, `HEADER_NORMALIZED`
- `FORMAT_MISMATCH`, `EXCEL_CELL_ERROR`, `AMBIGUOUS_TIME_FRACTION`, `NULL_VALUE`, `NEGATIVE_VALUE`, `MISSING_DATES`, `TOTAL_MISMATCH`
- `MANUAL_REVIEW_REQUIRED`, `OVERRIDE_MATCH_FAILURE`, `UNKNOWN_BUSINESS_LABEL`, `RECONCILIATION_COLUMNS_MISSING`, `EXTERNAL_REFRESH_NOT_PERFORMED`

Generic `--reference` checks **column names and ordering only**. FAGL instead compares a complete same-period prepared workbook: tabs, headers, row order, values and numeric/text types; stock-format differences are recorded separately. Neither check proves receiving-system acceptance.

### Approved, row-keyed corrections

CCB has an example of replacing **one specific row's** `65.8` regular hours with `75.8`. Changing *every* `65.8` would corrupt data, so the default policy is to **flag** it, not edit it.

To apply a reviewed change, create `corrections.yaml` based on `config/examples/approved_corrections.yaml` with enough `match:` keys to identify **exactly one row**, and specify `expected_old` and `new_value`. Then:

```bash
uv run factoryprep prepare --profile ccb --input /path/to/ccb.xlsx \
  --overrides /path/to/approved_corrections.yaml \
  --output /path/to/ccb_prepared.xlsx
```

The override is rejected if zero/multiple rows match or the old value has changed; corrections are recorded in the JSON report.

## How to add or change a workflow

1. Start from a YAML file in `config/profiles/`; `id` must match the YAML filename.
2. Set `columns.required`, `columns.aliases`, `columns.numeric`, `columns.drop`, and `dates` with explicit source date conventions.
3. Define `reconciliation` filters to calculate quality-control totals, **not** to delete rows.
4. Configure `output.format` and `output.sheet`; for a rigid target layout, supply a true template with `--reference` or configure `output.columns` for a specialized pipeline.
5. Run `uv run pytest -q`, and add representative actual source-based fixtures (without confidential data) for the updated profile.
6. For new single-source shapes, add a pipeline and a small `engine.py` dispatch. Multi-source orchestration belongs in a dedicated module as in [ADR-0007](docs/decisions/ADR-0007-fagl-consolidation.md); keep business rules out of CLI and I/O.

Default profiles and automation assets are embedded so installed/wheel/standalone use works; default execution always uses embedded settings; adjacent config folders are ignored. `config/profiles/` is the editable master copy in this project. **Always maintain both profile directories byte-identically.** Generic single-file commands can use `--config-dir config/profiles`; FAGL uses the bundled profile. Keep source YAML mirrored and rebuild for deployment; custom directories require explicit --config-dir.

## Source assumptions requiring real-file confirmation

1. **Exact SAP load schema.** Most workflows' complete output columns are not listed in the manual; the program preserves source column order except for known removals. The CCB profile treats `Dept` and the manual's `CC` as aliases for reconciliation; confirm this equivalence against a real file. Actual target headers, column order, workbook sheet names, and representations of dates must be verified with a template and `--reference`.
2. **GBR hours encoding.** The manual says to multiply Excel time fractions by 24. The CLI converts Excel serial fractions and clock times, but passes already-decimal numeric hours through; unformatted ambiguous fractions block output until reviewed units are declared via hours_encoding. Confirm representative samples before production.
3. **CCB manual adjustment.** Manual's `65.8 → 75.8` example does not provide a robust unique business key; reviewed per-row overrides are mandatory for changing it.
4. **JZ scope and acceptance.** The supplied 2026 source/template established direct hours as Paid, separate next-row OT and a week 8 calendar anchor. Guarded weekly extraction is implemented alongside staging and approved custom raw-cell mapping. HC denotes headcount in the inspected workbook; no generic HC paid/OT inference is shipped. Other years/layouts need reviewed mapping. Sanitized fixture and operational acceptance remain open; see [JZ evidence](docs/quality/JZ_WK46_REVIEW.md).
5. **Dayforce automatic refresh.** Opening the original files in Excel refreshes external data according to the manual. This program cannot trigger that refresh; feed it already-refreshed exports. Every Dayforce preparation requires a source-owner attestation tied to the saved export hash; Python does not prove that attestation is true. See the operations runbook for source_evidence YAML.
6. **Week calendar discrepancy.** The manual's introduction specifies **Sunday–Saturday**, while some later SQL examples use a Monday/Sunday range. The tool adopts the stated Sunday–Saturday convention; verify SAP validation windows separately (out of scope).
7. **CBG ambiguous date instructions.** The Core2/SSI screenshots and text do not fully enumerate the original headers, and the SSI wizard's YMD selection conflicts with the shown US-style display. The profile uses conservative auto parsing and `m/d/yyyy` output: ambiguous slash dates block until a reviewed custom profile declares the locale.
8. **Taiwan destination.** Original example is CSV and prechecks describe *correct dates* without an explicit target date string format. Output uses CSV `MM/DD/YYYY`, configurable via the profile, pending actual destination specification.

## Safety boundaries

- Never changes the source file; prepared output is written via a temporary file, then atomically renamed.
- Reports exact header/format problems and fails before writing any new output when critical checks fail.
- Does not manufacture missing source rows, dates, daily hours or overtime values unless the manual expressly instructs a template with zero OT (Reno).
- Includes weekly hours and monthly FAGL source preparation; no BW stage deletion, DTPs, ADSOs, emails or PBI.
- A failed run will not remove a previously generated output; the JSON report warns if an old output remains, so operators must use the report/status, not just file existence.

## Windows executable

Build on Windows with `.\scripts\build_exe.ps1` (Python 3.11+ and uv required).
Distribute `dist\singlefile\factoryprep.exe`; the receiving PC needs no Python installation.
Run `factoryprep.exe --help` for CLI commands, or drag one or more source files
onto the EXE in Explorer. Each drop saves results beside its source under
`factoryprep\<profile>\<run date>_WE-<week ending>_<run-id>` for weekly jobs.
Monthly and rolling jobs show their actual reporting period. See the
[Windows runbook](docs/OPERATIONS.md#windows-executable-and-drag-and-drop) for options,
output locations and ambiguous-input handling. The build exports no YAML or config folder; updating embedded defaults requires rebuilding. Current build/check evidence
is maintained in [current state](docs/progress/CURRENT_STATE.md). FAGL drops use
configured sibling sources and an explicit actual reporting month.
