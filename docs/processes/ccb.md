# Process: CCB weekly hours (`ccb`)

**[Post-prep comparison](../OPERATIONS.md#post-prep-comparisons)**
Compare the selected cost centers after approved corrections. The console shows Reg and OT1.5 + OT2 for both the requested week and the manual’s open-ended filter from 2026-01-01. The latter includes later dates present in the supplied file even when the selected week ends earlier.

**Manual evidence:** `FactoryInsights_MANUAL_LOAD_Process.docx`, pages 20–22 (preparation), 25–26 (reconciliation)  
**Configuration:** [`config/profiles/ccb.yaml`](../../config/profiles/ccb.yaml) (mirrored in `src/factoryprep/profiles/`)  
**Code:** [`src/factoryprep/pipelines/tabular.py`](../../src/factoryprep/pipelines/tabular.py)  
**Status:** implemented with synthetic tests; not certified on real sources. **No BW integration.**

## Input identification

**Automatic drop (2026-12-10):** DSR filename plus summary headers selects CCB. Config selects the Temp tab, latest source reporting week and the packaged approved_corrections.yaml without questions. Exact correction and arithmetic gates remain. See the [all-flow readiness audit](../quality/DROP_READINESS.md) for the actual row-2244 blocker.

CCB summary workbook with `Row Labels`, `Dept` / possible `CC`, four summarized hour fields and Notes.

A reviewed profile can set top-level `source_sheet: CCB 2026 FTE Data` (or the
actual approved Temp tab) to avoid repeated worksheet questions. `--sheet` takes
precedence. `output.sheet: CCB` names only the generated tab. Default automation
selects the configured Temp scope; another business scope requires explicit config
or CLI selection.
Missing/incompatible configured source tabs fail without selecting another tab.

**Current required shape:** `Row Labels`, `Dept`, `Sum of Reg Hr`, `Sum of OT1.5 Hr`, `Sum of OT2 Hr`, `Sum of Total Hr`. Select the appropriate workbook tab explicitly with `--sheet` if multiple tabs match. Source is read-only.

## Source procedure (manual-derived)

Filter highlighted row by colour and change one `Sum of Reg Hr` cell from 65.8 to 75.8, then clear filter; change Reg, OT1.5, OT2 and Total Hr columns to numeric; remove Notes. Later validate only selected CC IDs; paid = Reg, OT = OT1.5 + OT2.

## Current Python implementation (code-derived)

Four hours fields are numeric and Notes is removed. A reviewed override must
match one row and the expected old value. Replacement values are parsed and
checked for invalid or negative values before use. The program never globally
replaces 65.8 or silently recalculates Total. Summary markers are tested only
in the first mapped column, with optional explicit table configuration and
audit. The JSON retains Reg, OT1.5 and OT2 separately for the documented CCs.

**Excel presentation (2026-11-26):** Four summarized hours columns use Number format `0.00` (two displayed decimals; stored values are not rounded). Static source fills in `Row Labels` follow retained rows. AutoFilter dropdowns cover all output rows, enabling colour filtering in Excel, with no active criteria as the manual instructs. Conditional formatting rules, font colours and other source styling are not copied. See [regressions](../../tests/test_ccb_formatting.py) and [EP-0008](../exec-plans/completed/EP-0008-ccb-excel-formatting.md).

**Output:** `xlsx`; source files are read-only. `--reference` validates destination column names/order only. See [EP-0007](../exec-plans/active/EP-0007-manual-parsing-corrections.md) and [profile contract](../design-docs/PROFILE_CONTRACT.md).

## Quality risks, unknowns and safeguards

The user-designated YAML matches exactly one row in the selected Temp source;
recurring-key/sanitized-fixture acceptance remains TD-005. A separate arithmetic
mismatch at source row 2244 remains TD-028. Remaining 65.8 and arithmetic
mismatches warn; warnings block by default. No destination certification is implied.

## Operator command

**Legacy guided preparation (`--interactive` only):** `prepare` and `drop` offer
worksheet scope, the Saturday for weekly diagnostics, and a reviewed corrections
YAML when `--overrides` is absent. Rich shows numbered choices, the correction
keys/old/new values, a run summary and preparation status. Enter accepts the
displayed `config/examples/approved_corrections.yaml` only when present in the
current working directory; otherwise enter a path. `none` explicitly keeps source
values. Example keys are illustrative and require review against the real source.
Unique-row, expected-old, numeric and arithmetic checks remain mandatory; Total
Hr is never silently recalculated. Use `--no-interactive` for scripted preparation.

```powershell
uv run factoryprep prepare --profile ccb --input SOURCE.xlsx --interactive --overrides config/examples/approved_corrections.yaml
```

That command reuses the explicitly selected YAML and asks for missing sheet/week.
Without `--interactive`, automatic mode uses the configured asset and asks no questions.

```bash
uv run factoryprep prepare --profile ccb --input SOURCE.xlsx --week-ending 2026-03-14 --output ccb_prepared.xlsx --report ccb_quality.json --no-interactive
```

Inspect `ccb_quality.json` for `issues`, `status`, row counts and `diagnostics`; **do not** use stale output from a failed run. Warnings block by default. See the [quality gate](../design-docs/QUALITY_GATES.md) for explicit exceptions, overwrite protection and failure handling.

## Automated regression evidence

**Actual EXE check, 2026-12-11:** Copied the new singlefile EXE alone to a temporary
directory outside the checkout and ran the actual DSR workbook as a bare argument,
with stdin closed and no override flags. Completed in 3.568s with no prompts;
embedded profile and corrections SHA-256 matched source-controlled assets.
Selected CCB 2026 Temp Data / 2026-11-14, 2622 rows, exactly one approved
Sum of Reg Hr correction at source row 66 (65.75 to 75.75). File quality FAILED,
exit 2: zero errors, one TOTAL_MISMATCH warning at row 2244 (73.0534 versus
73.5934 component sum). No candidate was published; original source bytes/hash
and the original correction cell remained unchanged. Local ignored logs and
verification: `data/reports/ccb_exe_20261211/actual-upi_k8g3/`; actual quality report:
`data/file/ccb/factoryprep-dcv70r6w/`. See the [execution log](../progress/EXECUTION_LOG.md).

[`tests/test_guided_prepare.py`](../../tests/test_guided_prepare.py) covers the
repository example on a synthetic source, exact one-cell replacement, unchanged
source bytes, correction choice/retry/cancel, hash changes and blocking failures.

The [test matrix](../quality/TEST_STRATEGY.md) maps shared file/config guards, per-field failures and profile operations to executable synthetic tests. Malformed supported config structures fail before source parsing; CSV delimiter fallback and damaged Excel-container handling are shared input guards. 2026-11-26 corrections are covered by `tests/test_manual_corrections.py`; these are synthetic fixtures. Real-source certification remains open.

## Certification test (not yet evidenced)

A uniquely keyed approved correction is audited and exactly one cell changes; unapproved 65.8 warns; all four fields parse, Notes removed, totals preserved and reference schema verified.

**Tracked debt:** TD-001, TD-005, TD-015. See [debt tracker](../exec-plans/tech-debt-tracker.md), [test strategy](../quality/TEST_STRATEGY.md), [source evidence](../references/MANUAL_EVIDENCE.md).
