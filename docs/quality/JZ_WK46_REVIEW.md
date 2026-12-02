# JZ received workbook review — 2026-11-30

## 2026-12-01 follow-up — supplied template resolves mapping

User designated Downloads `Invoiced 2024 Wrk Hrs.xlsx` as the template.
SHA-256: `13a2c1833523e87ec3e7348a7789e3b3fbd4fca10941c6d9d577914aafef2894`.
Manual JZ paragraphs 400–409 explicitly name tab `2026 WE(02-28)-2026 wk8`,
five category transfers, and Sunday 2026-02-22 for week ending 2026-02-28.
All ten hours in template G2:H6 exactly match source week 8 I9/I10 through I25/I26.
This establishes direct hours as Paid, with OT separate, for the designated layout.
The explicit calendar anchor makes week 46 Sunday 2026-11-15 through Saturday
2026-11-21; it is not an ISO week conversion.

Implemented optional validated 2026 weekly extraction and corrected the JZ output
to the template's `Profitcenter` spelling, numeric plant/company codes, full
`Santa Teresa, NM (BUS/DAT)` names and data-row date formats. Retained staging
and approved raw cells. No source or template was edited; hashes remain identical.
Generated week 8 A1:H6 matches all **48 values/types** and **40 data-cell formats**.
Only the text `Date` header has General display format rather than the template's
date format on that text label. Worksheet name/layout styling are not cloned.
Week 46 output independently matches all five expected rows, Paid **18717.99**,
OT **69.00**, dated **2026-11-15**. Local artifacts:
`data/jz-review/template_week8.xlsx`, `jz_week46_prepared.xlsx`,
`jz_week46_quality.json`, `template_comparison.json`.

The original findings below are historical and superseded where noted above.
No production certification, source sanitization or downstream schema acceptance
is claimed; the profile retains its provisional warning.

## Finding

The received `data/Labor  In Plant Support 2026 WK 46.xlsx` contains the five
expected direct-hours groups and separate OT rows. The bundled `jz` profile
**cannot prepare this raw layout**: validation fails before extraction because it
expects normalized `Category`, `Paid Hours`, `OT Hours` columns. No candidate was
written. Source SHA-256 before and after inspection:
`150a1c1a276c2063687d08a124b670cbb612d8cc3d678719bb11bca1d243a537`.

This is local received-source evidence, not an approved or sanitized golden fixture
or destination certification. No source file, runtime code or profile was changed.

## Workbook facts

- `Markup Calc - Payroll In 2026`: 86 rows, 55 columns; weekly hours are in
  rows 8–32, with week numbers in row 7. `AU7 = 46` uniquely identifies week 46.
  Later week columns are present but have no category hours populated.
- `2026 Hours`: 26 rows, 14 columns; incomplete monthly summary, with `A1`
  still labelled `2025 Hours`. It is unsuitable as the weekly extraction source.
- No date-typed cells, cached Excel errors or external workbook links were found.
  Formula caches were inspected, not recalculated in Excel.
- `A5 = HC`, `AU5 = 571`: HC labels the headcount row. There is no populated
  Excel column HC in this workbook. This differs from the manual's ambiguous HC
  invoice-hours wording; do not interpret headcount as hours.

## Week 46 source values and existing destination mapping

The destination identifiers below are the implemented profile mapping, not a
newly approved destination contract. Hours retain the source meaning here.

| Group | Direct cell | Direct hours | OT cell | OT hours | Segment / plant / profit center |
|---|---|---:|---|---:|---|
| Starline | AU9 | 11755.52 | AU10 | 0.00 | BUS / 3618 / BUSWAY |
| Cables | AU13 | 1246.87 | AU14 | 63.00 | DAT / 3614 / COP |
| Fibra | AU17 | 3742.28 | AU18 | 6.00 | DAT / 3614 / FIB |
| Connectors | AU21 | 1519.07 | AU22 | 0.00 | DAT / 3614 / RAC |
| Servertech | AU25 | 454.25 | AU26 | 0.00 | DAT / 3614 / DAT |
| **Total** | | **18717.99** | | **69.00** | |

Independent decimal arithmetic gives direct plus OT **18786.99**, matching
the cached `AU63` formula, which explicitly adds all ten direct/OT cells.
All hour rows 8–32 sum to **24994.11**, matching cached `AU33` and `AU35`
within floating-point precision. The **6207.12** difference comprises indirect
hours/OT and Juarez HQ rows, outside the five direct groups in the current profile.
These are diagnostic totals; no rows were deleted.

## Unresolved rules and proposed implementation

1. Confirm whether target Paid Hours is direct hours alone (**18717.99**) or
   direct plus OT (**18786.99**). The source formula establishes that OT is additive
   in its total; it does not establish the target Paid Hours definition.
2. Confirm the exact Sunday–Saturday dates for workbook week 46. The filename
   and year/week headings do not establish a calendar convention. No date was inferred.
3. Obtain approved target schema/example and confirm whether this received file
   may supply a sanitized regression fixture.

After confirmation, a weekly-matrix extractor would select the exact sheet,
year and unique week column; verify all five labels and their own OT rows;
reject blank, negative, error or ambiguous mappings; derive Paid Hours by the
approved rule; and record source cells and hashes. Never take adjacent indirect OT
or aggregate Servertech into BUSWAY (the lower `Starline ONLY` summary combines
Starline and Servertech, whereas the existing profile maps them separately).
The current approved `raw_cells` route also cannot represent this workbook
unchanged: it requires an explicit source week-ending date cell, and cannot add
two source cells to derive Paid Hours. No speculative override was installed.

## Validation evidence

With workspace-local `UV_CACHE_DIR=.uv-cache`, invoked `factoryprep.engine.run`
with profile `jz`, `validate_only=True`, the received source, isolated candidate
path `data/jz-review/current_profile_candidate.xlsx`, and report
`data/jz-review/current_profile_validation.json`. No week was supplied because
the calendar is unconfirmed. Result: **FAILED**, zero output rows,
`PROVISIONAL_SOURCE_SCHEMA` warning and `PREPARATION_FAILURE`:
`Cannot detect expected header in workbook; check profile and file layout`.
Header selection fails before the week check. The source hash remained identical.

The JSON report is local under ignored `data/`; this document retains the durable
finding. Follow-up: [JZ process](../processes/jz.md), TD-003/TD-010 in the
[debt tracker](../exec-plans/tech-debt-tracker.md), and
[EP-0001](../exec-plans/active/EP-0001-source-contract-certification.md).
