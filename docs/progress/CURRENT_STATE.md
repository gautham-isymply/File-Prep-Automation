# Current state / agent resume checkpoint

**2026-12-03 CBG requested prep run:** `cbg.xlsx` prepared with inspected
file-specific `--config-dir` settings after bundled profiles failed on footers/
supplementary SSI rows. Core 272 rows / 14 columns, SSI 8 rows / 22 columns;
0 errors, one provisional Core-filter warning. Independent 3984-cell comparison
and weekly totals PASS: Core 2617.47 / 67.15, SSI 112.82 / 0.31; combined
provisional 2730.29 / 67.46. Prior-week Core row retained. Source hash unchanged;
runtime/bundled YAML unchanged. Outputs/evidence in ignored
`data/cbg_20261121_run/`; [review](../quality/CBG_WE20261107_REVIEW.md) details
limitations and sample-specific boundaries. No production certification.
Checks: 571 passed / 2 skipped in 35.02s; docs PASS (61 Markdown files /
10 mirrored profiles); Ruff PASS. Workspace-local uv cache, offline runs.

**2026-12-03 CBG source review:** Received invoice has raw Core2, a prepared Core
copy, SSI and a saved pivot. Raw Core detail is A13:N270 (258 rows); pivot reveals
four selected departments and REG/OT, independently matching 1466.10 / 27.92.
Filtered SSI adds 62.65 / 0.00, matching saved combined 1528.75 / 27.92 for
2026-11-07. Current raw Core validation fails ambiguous sheet selection without
override and a monetary footer with override; SSI validates with missing
CHARGECODE metric warnings because its header is Charge Code. Copied Core
invoice formulas resolve to REG instead of 074504. No source/runtime/YAML edits
or prepared output; no certification. See [review](../quality/CBG_WE20261107_REVIEW.md).
Checks: 571 passed / 2 skipped in 18.46s; docs PASS (61 Markdown files /
10 mirrored profiles); Ruff PASS. Workspace-local uv cache, offline runs.

**2026-12-01 JZ template implementation:** user-designated template resolves direct
hours as Paid and next-row OT separately; its week 8 anchor determines week 46
as 2026-11-15 through 2026-11-21. Optional 2026 weekly extraction implemented
with guarded labels/year/week and provenance; staging/raw cells retained.
JZ output now matches `Profitcenter`, numeric codes, full plant names and date
formats. Real week 8 comparison: 48/48 values/types and 40/40 data-cell formats
match; week 46 prepared five rows, Paid 18717.99 / OT 69.00. Sources unchanged.
Full suite **571 passed, 2 skipped in 18.31s**; Ruff and docs checker PASS
(60 Markdown files / 10 mirrored profiles). See
[EP-0010](../exec-plans/completed/EP-0010-jz-template.md). Provisional certification
warning remains; no downstream operational certification or EXE rebuild.

**2026-11-30 JZ source review:** Received WK46 workbook inspected read-only;
five direct groups total 18717.99 plus 69.00 OT, matching source direct-total
formula at 18786.99. Bundled JZ prep fails raw weekly-matrix header selection.
Paid Hours definition and exact week-calendar dates await confirmation; no profile
or runtime changes and no prepared output. [Evidence](../quality/JZ_WK46_REVIEW.md).
TD-003 remains blocked; no production certification.

**2026-11-30 merge readiness:** Integrated latest `main` into `gbr`, retaining both GBR output-contract and SGP blank-hours changes. Fixed SGP diagnostic sums to honor `allow_blank`, preserve blank output cells and count `blank_rows`. Required checks: `uv run pytest -q` **550 passed, 2 skipped in 22.21s**; docs checker **PASS** (58 Markdown files / 10 mirrored profiles); Ruff **PASS**. Synthetic verification only.

**2026-11-27 GBR output contract:** [EP-0009](../exec-plans/active/EP-0009-gbr-output-contract.md)
implements source header/order preservation (including angle brackets), numeric
REG/O1/O2 display `0.00` without stored-value rounding, and bracketed department/job
diagnostic mappings. DATEIN/DATEOUT remain date cells displayed `yyyymmdd`.
Nine new synthetic GBR tests cover CSV/XLSX exact cells, weekly totals, retained
diagnostic exclusions, source hashes, explicit-decimal repeat preparation and failures.
Full suite **549 passed in 31.77s**; Ruff PASS; docs checker PASS (58 Markdown files /
10 mirrored profiles). Reproduce the three-row synthetic example with
`uv run python scripts/example_gbr.py`. No raw GBR export or approved prepared
workbook was supplied; exact real-output acceptance remains open (TD-001/TD-004).
Manual image13 contains errors and is not a numeric golden fixture. EXE was not rebuilt.

**2026-11-26 SGP blank hours support:** Added `columns.allow_blank` configuration support in `config.py` and `tabular.py`. Mirrored `sgp.yaml` profiles configured with `allow_blank: [NORM, OT]` to allow unworked/off days on attendance records to have blank cells without triggering `NULL_VALUE` errors. Test suite updated with `test_sgp_allows_blank_norm_and_ot` and matrix skip guard. Doc check PASS.

**2026-11-26 CCB presentation fix:** [EP-0008](../exec-plans/completed/EP-0008-ccb-excel-formatting.md) completed. Four hours columns now use Number `0.00`, static Row Labels fills survive cleanup, and full-table AutoFilter is enabled with no active criteria. Full suite: **540 passed in 21.27s**; Ruff PASS. Local user output regenerated: 2676 data rows unchanged, 11 RGB fills preserved, source hash unchanged. This local check is not destination certification; Excel UI was not exercised.

**2026-11-26 implementation checkpoint:** [EP-0007](../exec-plans/active/EP-0007-manual-parsing-corrections.md) engineering safeguards are implemented across all ten workflows, with mirrored YAMLs and updated process pages. Added explicit duration units, Reno DMY/comma/status/date guards, audited table boundaries, numeric metric validation, weekly diagnostics, exact Dayforce code matching and required hash-bound refresh attestations, correction revalidation, expected-week Taiwan continuity, approved-cell JZ extraction and combined US/CBG audit command. Real contracts remain open; no actual HC mapping or missing Core department filter is invented.

**Latest checks:** `uv run --offline pytest -q` — **535 passed in 24.28s**; `uv run --offline ruff check src tests` — **PASS** (TD-017 closed; touched CLI options migrated to Annotated and legacy imports cleaned). Workspace-local UV cache used. Documentation checker PASS (56 Markdown files / 10 mirrored profiles); executable build and standalone synthetic smoke PASS. Exact commands are in the execution log; historical results below remain dated.

**Snapshot:** 2026-11-26; `factoryprep` version `0.1.0` as found in project archive. **Assurance:** functional synthetic-test coverage, **not** real-world destination certification.

## Implemented and verified locally

- Python package with uv-compatible `pyproject.toml`; Typer CLI: `profiles`, `detect`, `describe`, `prepare`, `validate`, `batch`, `drop`, `reconcile`.
- Windows one-file console build: `scripts/build_exe.ps1`, `factoryprep.spec`; embedded YAMLs and shared launcher. Bare file paths route to sequential file drops with fresh result folders. See [Windows operations](../OPERATIONS.md#windows-executable-and-drag-and-drop).
- 10 YAML profiles: `sgp`, `gbr`, `cbg_core`, `cbg_starline`, `ccb`, `reno`, `jz`, `dayforce_ccb`, `dayforce_non_ccb`, `taiwan`.
- Three processors (`tabular` for 8, `reno`, `jz`); report severity and output gate; optional header reference and reviewed corrections.
- Repository `.gitignore` excludes Python bytecode caches (`__pycache__/`, `*.py[cod]`); verified with `git check-ignore` on 2026-11-24.
- `uv run pytest -q` after restoring Reno/Taiwan on 2026-11-25: **487 passed in 37.29 seconds**, including restored profile tests, Taiwan CSV round trips and per-field failures, and the newer executable/drop tests. The named-column matrix covers nine profiles; Reno has a dedicated timecard test. See [test matrix](../quality/TEST_STRATEGY.md).
- Config/correction structures now fail with `ConfigError`; malformed profile structures are tested before source parsing. Full semantic preflight remains TD-002. CSV header delimiter fallback and invalid Excel ZIP reporting have regression tests.
- `uv run python scripts/check_docs.py`: **PASS**, 54 Markdown files / 10 mirrored profiles after restoration (2026-11-25).
- `uv run ruff check src tests`: **failed**, 64 legacy findings including three in the restored Reno code (TD-017). Scoped Ruff check of the new launcher, drop adapter, executable tests and smoke script: **PASS**; older CLI lint remains.
- Before restoration, `scripts/build_exe.ps1`: **PASS** on Windows 11 x64 with PyInstaller 6.22.3; standalone-copy smoke **PASS**, including all eight embedded profiles, prepare/validate, repeated multi-file bare paths, reports, failure exit codes and source preservation. See [EP-0005](../exec-plans/completed/EP-0005-windows-executable.md).
- Restored Reno and Taiwan by reverting `68db23f` in `8a9a0ad`; preserved existing uncommitted executable/validation work and Python/build ignore rules. The 2026-11-26 executable rebuild now includes all ten profiles; standalone synthetic smoke passed. Current verification is recorded in the execution log.
- Harness documentation assembled from the uploaded manual and source inspected on 2026-11-23; see [execution log](EXECUTION_LOG.md) for checker result.

## Not implemented / unverified

- No BW loading, DTP/ADSO operations, email/PBI or external Excel refresh. Intentionally excluded.
- JZ received 2026 weekly layout/template now verified locally; sanitized golden
  fixture and downstream operational acceptance remain open. Other years require
  reviewed mapping; no generic HC conversion is shipped.
- Real destination header/types/templates for most processes; some manual labels and dates ambiguous.
- `git ls-files uv.lock` confirms a tracked lockfile; updated 2026-11-25 for the optional PyInstaller build dependencies. Windows executable verification is synthetic; no clean receiving-PC or manual Explorer gesture certification is claimed.
- No input-source/business signoff or operational pipeline history; data quality reports are per-run only.

## Next 2 actions

1. [EP-0001](../exec-plans/active/EP-0001-source-contract-certification.md): get sanitized raw files + approved target template; resolve JZ, GBR, CBG and Taiwan rules.
2. [EP-0002](../exec-plans/active/EP-0002-harness-guardrails.md): grow mechanical config/type/dependency checks; execute docs checker each change.

## Where to read next

[Process index](../processes/index.md) → one file, [architecture](../../ARCHITECTURE.md), [tech debt](../exec-plans/tech-debt-tracker.md). Updated state must include exact command evidence and limitations, not guessed progress.
