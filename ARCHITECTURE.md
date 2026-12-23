# Architecture — FactoryPrep v0.1.0

**Reviewed:** 2026-12-22. Version 0.1.0 has fifteen profiles and six processing strategies. **Scope:** local source-file preparation, format validation, candidate output and JSON audit. Current verification and sample limits live in [current state](docs/progress/CURRENT_STATE.md). Detailed behavior lives in [design docs](docs/design-docs/index.md).

## Dataflow and trust boundaries

```text
Single-source input / batch jobs / optional header reference, override
        |
CLI: src/factoryprep/cli.py
        | profile selection: detect.py + config.py
        v
read_book(): io.py -> SourceBook / RawSheet / CellValue
        |  [UNTRUSTED: files, headers, cell values]
        v
engine.run() -> Context -> processor dispatch
        |-- tabular: pipelines/tabular.py (10 profiles)
        |-- reno:    pipelines/reno.py (1 profile)
        |-- jz:      pipelines/jz.py (staging, approved cells, 2026 weekly matrix)
        |-- zpe_orders: pipelines/zpe_orders.py (positional XLSX and source controls)
        `-- zpe_revenue: pipelines/zpe_revenue.py (monthly CSV and source controls)
        |  transform.py: parse dates, numeric/hours, label normalization
        v
Prepared rows + issues + diagnostic reconciliation totals
        |  optional destination HEADER comparison (not type validation)
        v
Quality gate: ERROR and WARNING block by default; explicit warning opt-out is audited
        |-- fail/validate-only -> JSON report
        `-- pass/prepare    -> unique temporary candidate -> publish (overwrite requires opt-in) + JSON report
```

FAGL has a separate multi-source route; it does not enter generic single-file
detection, batch consolidation or `engine.run`. Automatic drop uses `fagl_drop`
to resolve configured company siblings/month and create the manifest, then calls
the same consolidation route:

```text
prepare-fagl: explicit manifest + YYYYMM + output + optional prepared reference
    -> config.load_fagl_manifest: exactly 3600 / 5600 / 7600 and explicit sheets
    -> fagl.run_fagl -> read_book(data_only=False, sheet=declared_sheet)
    -> pipelines.fagl: exact raw header, palette + summary structure exclusions,
       preserved seven fields, Decimal subtotal/grand controls, metadata columns
    -> optional exact reference: ordered sheets/headers/rows, values and cell types
    -> every source passes + protected-path/source-hash checks
    -> ordered write_prepared_sheets to temporary candidate -> atomic publication
    -> RunReport with per-company provenance and diagnostics
```

## Module ownership and edges

Single-EXE distribution embeds all profile and correction assets. Default runtime
discovery uses those embedded settings; adjacent config folders are ignored.
Intentional custom configuration requires explicit CLI options. See
[ADR-0012](docs/decisions/ADR-0012-embedded-default-distribution.md).

| Module | What it owns | May depend on |
|---|---|---|
| `models.py` | `CellValue`, `SourceBook`, `Prepared`, `Context`, `Issue`, `RunReport` | stdlib |
| `transform.py` | Pure normalizers; time/date/number parsing | models, openpyxl |
| `config.py` | Load YAML, structural checks, corrections and explicit FAGL manifest | stdlib, yaml |
| `io.py` | Read xls/xlsx/xlsm/csv/tsv, palette metadata, single/multi-sheet XLSX or CSV writing, reference headers | models, openpyxl, xlrd |
| `detect.py` | Filename regexes plus supported layout candidates; conflicts stay explicit | config, io, models, transform, safety, Reno header helper |
| `automatic.py` | Resolve prompt-free companion jobs, sheets/periods, correction assets and evidence under explicit policy | config, detect, io, interactive validators/types, models, pipelines read helpers, safety, transform |
| `fagl_drop.py` | Resolve configured monthly sibling sources/period, create manifest and invoke existing consolidation | config, drop_paths, fagl, safety, terminal |
| `interactive.py` | Resolve prepare/drop workflow/sheet/period/corrections/evidence with validated terminal questions; no transformations | config, detect, safety, terminal |
| `terminal.py` | Literal-safe Rich run summaries, issues, comparisons, prompts and live preparation status | models, post_prep, Rich, stdlib |
| `pipelines/tabular.py` | Header selection, row cleanup, validation, source metrics | models, transform |
| `pipelines/reno.py` | Unique contiguous header/calendar selection and actual-cell daily aggregation across sheets of one workbook | models, transform |
| `pipelines/jz.py` | Five-category transformation, guarded 2026 weekly/approved-cell extraction | models, transform, tabular |
| `pipelines/fagl.py` | Guarded inventory summary exclusion, seven-field projection and source controls | models, stdlib |
| `pipelines/zpe_orders.py` | Exact Orders layout and values, positional projection, duplicate evidence and source totals | io, models, transform, stdlib |
| `pipelines/zpe_revenue.py` | Exact Revenue layout and values, billing-month selection, five-decimal CSV and source totals | models, transform, stdlib |
| `engine.py` | Orchestration, quality gate, report, output lifecycle | config, detect, io, models, pipelines |
| `validation.py` | Project existing report metrics, scope, filters and issues into optional supporting-sheet data; no new calculations | models, stdlib |
| `fagl.py` | Three-source orchestration, full optional reference comparison and workbook publication | config, io, models, pipelines.fagl |
| `reconcile.py` | Combine successful matching-week CBG/US source reports in memory or from JSON, validate component evidence | config, safety, stdlib |
| `post_prep.py` | Format plain run results, select display issues and group current-run source comparisons | models, reconcile, Reno issue codes, stdlib |
| `cli.py` | Typer commands, CLI exit codes and sequential batch | config, detect, engine, fagl, drop, reconcile |
| `launcher.py`, `drop.py` | Console/EXE dispatch, Explorer closing pause, automatic fail-fast drops; guided mode only by explicit opt-in | cli (launcher only), automatic, drop_paths, fagl_drop, interactive, engine |
| `reno_picker.py`, `reno_sheet.py` | Desktop Reno worksheet choice, sparse cached-cell reading, and projection through the existing Reno hours processor | config, io, detect, interactive, pipelines.reno, models, safety |
| `drop_paths.py` | Allocate source-adjacent profile and period directories with a fresh leaf for each attempt | stdlib |
| `cbg.py` | Stage two validated tabular details, recheck evidence and publish one invoice and two component reports | engine, interactive, io, models, reconcile, config, safety |

Rule for new work: extend a YAML profile when behavior fits the tabular primitives; create a pipeline module only for distinct input shape/aggregation. Do not add business-specific parsing to `cli.py` or `io.py`. **This is a documented target boundary, not yet enforced by an import linter** ([TD-006](docs/exec-plans/tech-debt-tracker.md)).

## Operational invariants

Automatic [CBG drops](docs/decisions/ADR-0020-cbg-invoice.md) use one
`Prepared` per tab and one `RunReport` per component. In staging mode the
engine returns the detail in memory and the invoice publisher owns both
reports and the combined workbook.

**2026-12-04 extension:** FAGL uses `cli.prepare-fagl` → `fagl.run_fagl` →
`pipelines.fagl.prepare_fagl` for three explicit sources, then
`io.write_prepared_sheets` for a single gated workbook. `Prepared` remains one
sheet; `RunReport` remains one run with additive per-company diagnostics.
`CellValue.fill_rgb` resolves custom indexed/RGB fills. `read_book` optionally
selects a sheet and exposes formulas; existing default reads remain cached-value
reads. Single-file detection/engine deliberately exclude consolidation.
See [ADR-0007](docs/decisions/ADR-0007-fagl-consolidation.md) and
[FAGL contract](docs/processes/fagl.md). The tabular processor also handles
[Farmingdale open orders](docs/processes/farmingdale.md) with positional duplicate
headers and audited date corrections.

1. Source is never overwritten; existing target is **not** deleted on failure.
2. `RunReport` is the only public result contract; it records `status`, issues, counts, output columns and diagnostics.
3. The report is written even for errors caught after `run()` begins; failures before `run()` and some batch errors may not produce a report.
4. Generic `--reference` checks destination **column names and order only**. FAGL's same-period reference checks all sheet/header/row values and numeric/text types; stock-format differences are reported separately. Neither proves receiving-system acceptance.
5. Reconciliation filters affect totals in the report, not source rows; declared `exclude_rows` is the exception.
6. WARNINGs block by default (`strict=True`). Explicit `--allow-warnings` / `strict=False` records the exception; ERRORs always block.
7. Excel dates in `.xlsx` remain date-typed with a number format; a display pattern such as `yyyymmdd` is not the same as eight-character text.
8. FAGL requires all three sources per rebuild and an explicit YYYYMM; company/month are operator assertions. Existing output needs `--overwrite` for successful replacement. Output/report publication remains separate.

## Navigate by concern

- [YAML profile schema](docs/design-docs/PROFILE_CONTRACT.md)
- [Data model and module interfaces](docs/design-docs/MODULE_CONTRACTS.md)
- [Validation and reporting](docs/design-docs/QUALITY_GATES.md)
- [Operational reliability](docs/RELIABILITY.md)
- [Process-specific contracts](docs/processes/index.md)
- [Known risks and architecture debt](docs/exec-plans/tech-debt-tracker.md)
