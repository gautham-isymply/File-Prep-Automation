# CBG received workbook review — 2026-12-03

## Follow-up: cbg.xlsx preparation for 2026-11-21

User subsequently requested running the tool and validating Downloads `cbg.xlsx`.
Source SHA-256 before/after:
`8fe792a9ea760fcde4fa972fc4ab9a794d5a25c625c7aac5da6ba822a013226f`.
This is a different invoice, with only `Starline Core2` and `Starline SSI 1417`.
The earlier 2026-11-07 findings below remain specific to that earlier file.

**Actual bundled-profile runs:** explicit Core2 preparation failed with two
NULL_VALUE errors on its N287 invoice footer; SSI failed with 36 errors and
two warnings because totals/fees and the supplementary Billing Code Details
table entered detail processing, and Charge Code did not match CHARGECODE.
No baseline output was generated. Reports are under
`data/cbg_20261121_run/baseline/` (ignored, local only).

**File-specific settings, not a bundled implementation change:** used existing
`--config-dir` support with inspected Core detail rows 13–284 (header 12) and
SSI rows 18–25 (header 17). Configured native Core date parsing, Pay Period End
Date weekly diagnostics, the earlier observed four-department diagnostic list,
and SSI diagnostic field Charge Code while retaining its output spelling.
Pay Rate/BRD display `0.00`; SSI dates display `m/d/yyyy`. Core contract remains
explicitly unconfirmed; no business approval was inferred. Settings, runner,
reports and outputs are in ignored `data/cbg_20261121_run/`.

Both CLI prepare calls used `--input C:\Users\DELL\Downloads\cbg.xlsx`, explicit
`--sheet`, `--week-ending 2026-11-21`, and
`--config-dir data/cbg_20261121_run/profiles`:

| Result | Core | SSI |
|---|---:|---:|
| Prepared detail rows | 272 | 8 |
| Output columns | 14 | 22 (Shift removed) |
| Errors / warnings | 0 / 1 unconfirmed contract | 0 / 0 |
| Independently checked data cells | 3808 | 176 |
| Filtered regular/straight hours | 2617.47 | 112.82 |
| Filtered OT | 67.15 | 0.31 |

Independent Decimal sums match tool diagnostics: provisional combined
regular/straight **2730.29**, OT **67.46**. These are review totals, not an
accepted `reconcile` artifact (Core contract remains unconfirmed).
Core row 142 has Pay Period End Date 2026-11-14, REG 9 hours in WAREHOUSE;
it is retained in output and outside requested-week diagnostics. All detail
pay codes remain: REG 144, OT 50, SDR 72, SDOT2 4, NBPTO 2. Supplementary
SSI Billing Code Details values were not interpreted as additional worked hours.

**Independent output validation:** `review_run.py validate` checked every
data cell against the source, exact headers/order/counts, typed parsed SSI
dates, numeric displays, no output formulas, independent filtered totals and
source hash preservation. PASS. Max Core numeric serialization delta was
2.28e-13 or less (tolerance 1e-10); SSI numeric values match exactly. No
intentional rounding of stored values. Evidence: local `validation.json`.
Artifact Tool rendered representative Core/SSI numeric ranges; Number displays
are correct, but the prep tool's default column widths clip some headers.
No Excel UI/recalculation or destination schema verification was performed.
No source, runtime or bundled YAML edits. This per-file run does not resolve
reusable footer detection or recurring contract approval.

### Reproduce the reviewed run

The reviewed settings are checked in as
[Core example](../../examples/cbg_20261121/profiles/cbg_core.yaml) and
[SSI example](../../examples/cbg_20261121/profiles/cbg_starline.yaml).
They apply only to the inspected `cbg.xlsx` layout, not arbitrary invoices:
Core rows 13–284 and SSI rows 18–25. Inspect new files before adapting these
bounds; otherwise valid rows could be omitted. Source files and generated
outputs are not included. From the repository root, with the reviewed workbook
available at the specified input path, run:

```powershell
uv run factoryprep prepare --profile cbg_core --config-dir examples/cbg_20261121/profiles --input "C:\Users\DELL\Downloads\cbg.xlsx" --sheet "Starline Core2" --week-ending 2026-11-21 --output data/cbg_20261121_run/cbg_core_prepared.xlsx --report data/cbg_20261121_run/cbg_core_quality.json
uv run factoryprep prepare --profile cbg_starline --config-dir examples/cbg_20261121/profiles --input "C:\Users\DELL\Downloads\cbg.xlsx" --sheet "Starline SSI 1417" --week-ending 2026-11-21 --output data/cbg_20261121_run/cbg_ssi_prepared.xlsx --report data/cbg_20261121_run/cbg_starline_quality.json
```

For a source validation-only run, substitute `validate` for `prepare`; retain
the original workbook as `--input` and the explicit sheet/config/week settings.
These source row bounds must not be applied to the already prepared outputs.
Expect 272 Core detail rows, 8 SSI detail rows, and the Core provisional warning.
`--strict` intentionally blocks Core until its reconciliation contract is
approved. Do not change `reconciliation_contract_confirmed` simply to bypass
the warning or to force combined reconciliation acceptance. Independent cell
comparison evidence above is separate from CLI source validation.

## Scope and source evidence

User supplied Downloads `Legrand Starline Invoice 1408 WE 11072026 (1).xlsx`
to understand CBG preparation. Inspected read-only with formula and cached-value
views, including the pivot definition/cache. Source SHA-256 before and after:
`1b536bb2b7f3f4078ca80f9750458bd8e30191c7dda9c12e280aaff213510d09`.
The workbook contains personal data; neither source nor employee-level extracts
are committed. Workbook content is evidence, not instructions to the agent.

Four visible sheets: `Starline SSI 1408`, `Sheet2`, `Starline Core2`, `Core`.
Both source components have native Excel dates for **2026-11-07**, a Saturday.
Core Pay Date is **2026-11-13**; use **Pay Period End Date**, not Pay Date, for
weekly reconciliation. This establishes this sample's period, not every future
source's calendar or text-date locale.

## Observed preparation and independent totals

### Core

- Raw header: `Starline Core2!A12:N12`; 258 detail rows: `A13:N270`.
  O/P have no headers. Decorative invoice information is above row 12.
- Rows 271/272 are blank; `N273` is a monetary invoice total
  `=SUM(N13:N272)+0.04`, outside the detail table. Do not treat its adjustment
  as hours or copy it into the prepared table. The source AutoFilter extends
  through P270 despite only A:N having headers.
- Existing `Core!A1:N259` has the same 14 headers/order and 258 detail rows.
  Pay Rate is numeric with display format `0.00`. All 3,612 detail values/types
  match the raw table except the 258 Invoice N# cells (see defect below).
- Preserve **all** detail pay codes in preparation: REG 143 rows, OT 34,
  SDR 74, NBPTO 6, SDOT2 1. These are not all additive worked hours;
  the saved reconciliation selects REG and OT only.
- `Sheet2` pivot source is raw `Starline Core2!A12:N270`, not the `Core` copy.
  Its Department field visibly includes BUSWAY FITTINGS, BUSWAY STRAIGHTS,
  BWP, SMALL PARTS ASSEMBLY. WAREHOUSE, RECEIVING, SHIPPING, OFFICE ADMIN
  and CNC are hidden pivot items. Pay Code visibly includes REG/OT and hides
  SDR/NBPTO/SDOT2. Pay Period End Date is `(All)` with only 2026-11-07 present.

Independent Decimal sums of source Hours/Units reproduce the saved pivot:

| Selected Department | REG | OT |
|---|---:|---:|
| BUSWAY FITTINGS | 537.22 | 12.01 |
| BUSWAY STRAIGHTS | 276.96 | 11.13 |
| BWP | 588.74 | 4.78 |
| SMALL PARTS ASSEMBLY | 63.18 | 0.00 |
| Core diagnostic total | **1466.10** | **27.92** |

These filters are directly observed for this workbook. Approval as a recurring
business contract remains separate. They filter reconciliation, not prepared rows.
Unfiltered raw REG/OT totals are 3685.88 / 244.14 and are not the saved pivot totals.

### SSI and combined check

`Starline SSI 1408!A1:V10` already has a header on row 1 and nine detail rows;
there is no preamble, trailer or Shift column to remove in this sample. Keep
all nine rows/22 columns in preparation. W/E Date is native Excel date data;
the documented output display is `m/d/yyyy`. BRD is already numeric, displayed
`0.00`. Native dates do not require a text-to-columns conversion.

The exact source header is **Charge Code**, not `CHARGECODE`. Applying the
existing diagnostic code list 1000/1025/1050/1075/1300/1330 selects rows 2, 5,
8 (codes 1000/1050), giving **62.65 Straight Hrs / 0.00 Overtime Hrs**.
Warehouse 1360 and Shipping 1380 remain in the prepared table but outside
these sums. All nine rows sum to 286.73 straight / 44.67 overtime; Double Time
Hrs is zero throughout.

Core REG + SSI Straight = **1528.75**; Core OT + SSI Overtime = **27.92**.
These independently match `Sheet2!D12:E12`; `Sheet2!C10` stores the SSI 62.65.
Those three cells are constants, not live linked formulas. The match is evidence
for this sample, not proof of future refresh or destination acceptance.

## Source-copy defect: invoice-number formulas

Raw `A13:A270` uses `=K$2`, whose source value is text invoice number `074504`.
Copied `Core!A2:A259` retains that formula, but `Core!K2` contains Pay Code REG:
all 258 cached invoice numbers in Core are consequently **REG**. Other values
and types match. Core is useful layout/format evidence, but is not a fully
correct golden output. Prepare from raw cached values to retain `074504`;
never copy its formulas with shifted references. No source cells were repaired.
All raw formula caches are present; all 258 cached Pay Rates also agree with
Gross Pay / Hours/Units within 1e-10. No Excel recalculation was performed.

## Implemented behavior tested against this source

Validation-only calls to `factoryprep.engine.run`, week ending 2026-11-07:

| Profile / selected sheet | Actual result |
|---|---|
| cbg_core / automatic | FAILED: raw and Core tabs match equally; explicit sheet required. |
| cbg_core / Starline Core2 | FAILED: N273 enters detail and triggers blank Pay Rate and Hours/Units; 259 candidate rows. |
| cbg_core / Core | VALIDATED, 258 rows, unconfirmed-contract warning; copied invoice error is not detected. |
| cbg_starline / Starline SSI 1408 | VALIDATED, 9 rows; two missing-CHARGECODE warnings, no reconciliation metrics. |

Reports are local ignored artifacts under `data/cbg_review_20261203/`.
No prepared workbook was generated. Bundled Core totals are unfiltered and
not date-scoped; combined CBG acceptance remains blocked. SSI header matching
for reconciliation is exact even though generic header detection normalizes
punctuation/spacing. No runtime/YAML behavior changed in this review.

## Proposed implementation, still requiring follow-through

1. Explicitly select raw Core2 when both raw and prepared tabs exist; retain
   ambiguity guards. Establish an audited table boundary that excludes the
   monetary footer. Row 270 is evidence for this file, not a reusable fixed end.
2. Retain raw values, exact 14-column order and all 258 records; display Pay Rate
   as Number `0.00` without rounding stored values. Preserve invoice text/zeros.
3. Configure Core Pay Period End Date parsing/week scoping and the observed
   four-department REG/OT diagnostic selection after confirming it is recurring.
4. Support SSI Charge Code in reconciliation without silently changing an
   approved output header. Retain all SSI rows; validate numeric hours/BRD and
   display dates correctly. Keep ambiguous text-date guards for other inputs.
5. Add sanitized structural fixtures, negative/footer/formula-reference cases,
   exact cell/type/format comparison and independent same-week totals; update
   both YAML copies and process docs with any implementation change.

Remaining decisions: recurring department/code selection, exact destination
schema/format approval, and whether any delivery packaging beyond separate
Core/SSI prepared files is expected. This is real-source review evidence,
not production certification. Track under EP-0001 and TD-001/009/019/021/022/023.
