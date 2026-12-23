# EP-0029 ZPE Backlog preparation and month-end reconciliation

**Proposed** · 2026-12-21 · Owner unassigned · [TD-036](../tech-debt-tracker.md)

## Objective

Prepare the regular Backlog file, report month-specific amounts and dates,
and separately check a month-end template against a supplied export. Proposed
regular command after implementation, using July as an example.

```powershell
uv run factoryprep prepare -p zpe_backlog -i Backlog.xlsx --month 202607 -o "ZPE Backlog.xlsx" --report backlog.json
```

## Baseline and scope

FactoryPrep 0.1.0 has no ZPE profile. The [manual evidence](../../references/ZPE_MANUAL.md)
covers regular Backlog ¶199–375 and month end ¶547–588. Work stays local.
The operator supplies any existing extracts, comparison results and blank
templates. No SAP, BW, DTP, ADSO, process chain, email or PBI operations.
The regular output name and workbook format are proposals.

## Current repository facts

[prepare_tabular](../../../src/factoryprep/pipelines/tabular.py) supports
dates, numbers and row provenance. [io.read_book](../../../src/factoryprep/io.py)
handles CSV and TSV but has no dedicated month-end TXT/template contract.
[engine.run](../../../src/factoryprep/engine.py) protects source paths and
compares reference headers only. Generic prepare has no month parameter.

## Unknowns and human decisions

Confirm the regular sheet, full schema, hidden extras, date conventions and
blank-date policy, month and backlog-date fields, numeric scale, company/site
and item mappings. Confirm the correct duplicate measures before proposing
arithmetic. For month end obtain the actual export, blank and approved filled
templates, field mapping, null policy and evidence for the prior-month label.
Do not infer the backlog period from either delivery date.

## Milestones / Progress

- [x] Distinguish regular, snapshot and month-end checks and record conflicts.
- [ ] Resolve regular source, key, amount and date mappings with sanitized evidence.
- [ ] Implement regular preparation, diagnostics and regression fixtures.
- [ ] Verify the separate local month-end conversion against approved templates.
- [ ] Compare saved outputs, source totals and independent results with the owner.

## Step-by-step design

### Regular file

1. Mirror `zpe_backlog.yaml` in `config/profiles/` and `src/factoryprep/profiles/`.
   Validate fields in `config.py`. Pass explicit YYYYMM via `cli.py`,
   `models.Context` and `engine.run` using the shared ZPE month option.
   Require unique profile, header and sheet selection in `detect.py` and
   `automatic.py`. Record the supplied period and original source representation.
   Only compare six-digit and zero-padded versions under a confirmed rule.
   Flag contrary month evidence and stop on ambiguous scope.
2. Read all columns, including hidden ones, with `io.py`. Expose hidden
   ranges in `RawSheet` for audit. In `pipelines/tabular.py` verify full
   column order, omit only approved extras, and make retained columns visible
   in the new file. Preserve detail order and all periods. Block unexplained
   omissions, duplicate headers and shifts.
3. Apply the [exact source values](../../references/ZPE_MANUAL.md#exact-source-values)
   before normalization. Require nonblank Profit Centre and LOB and exact
   membership for both, Sales Order Type and Company. Compare mapped region
   and Sales Group separately. Record raw differences and coordinates.
4. Parse Unit Price USD, Backlog Quantity and Backlog USD as finite decimals.
   Write numeric cells with the approved Number format. Save Requested
   Delivery Date and Schedule Line Delivery Date as separate dates displayed
   `m/d/yyyy`. Block unresolved blanks, ambiguous dates and invalid numbers.
   Never substitute one date for another or derive amount from price and quantity.
5. Write these controls to `Prepared.diagnostics`, JSON and
   `post_prep.comparison_lines`. Apply the [comparison policy](../../references/ZPE_MANUAL.md#proposed-comparison-policy-for-all-three-plans)
   and reopen the temporary workbook to check every header, cell, type, format,
   date set and total before publication.

   | Manual scope | Exact comparison |
   |---|---|
   | ¶216–223, entire stage | Count and sum Backlog USD (`ZBBLAMTUS`), Unit Price USD (`ZBRUNPRUS`) and Backlog Quantity (`ZBKLGQTY`). |
   | ¶253–275, segment and backlog year-month | Repeat count and three sums per period. Compare ZPE for the requested month. The external check expects absence before reload and matching data afterward. Keep DAT separate. |
   | ¶295–303, ZPE and DAT | Distinct tuples and nulls in `ZBPRFTCTR, ZBLOB, ZBLNCAREG, ZBCSITERE, ZBRMRKTYP`. Compare only mapped fields. A ZPE-only file cannot certify the combined result. |
   | ¶305–316, ZPE for selected month | Compare all three sums by LOB and reconcile each measure to the month total. Identify missing and extra groups. |
   | ¶318–327, same month and segment | Compare the distinct **Requested Delivery Date** set with projected dates (`ZBCPRJTDT`) in both directions. Report missing dates, unexpected dates and null counts. Schedule Line Delivery Date is a separate format check. |

### Duplicate review

Group the exact keys below and report every count greater than one. Preserve
leading zeros and row references. Missing generated keys mean the check is
pending. Never replace an unavailable key with a similar field.

| Scope | Grouping fields |
|---|---|
| Stage file ¶225–239 | `ZBKLGYYMM, ZBDOCNUM, ZBSAPITEM, ZBKLGDATE, COMP_CODE` |
| Full backlog ¶281–292 | `ZBDOCNUM, ZBSAPITMK, ZBKLGYYMM, ZBCSITERE` across ZPE and DAT. The query has no period restriction and does not group by segment. |
| Snapshot ¶337–375 | Current ZPE month only. Check `ZBSNLKID1, ZBSNLKID2, ZBSNLKID3`, then `ZBSNLKID1, ZBSNLKID2`, then `ZBSNLKID1` alone. Report all three independently. |

¶241–246 requests a non-key comparison, retaining one identical record or
summing differing measures if attributes agree. It names **Order Quantity**
and **Gross Value**. Report exact copies and field differences. Hold all
unresolved duplicates. Do not infer Backlog Quantity and Backlog USD as
merge fields or add unit prices. Conflicting attributes require a corrected
source and another validation.

### Month-end file

1. Require a verified regular current-month control first. Separately accept
   the operator-supplied `Backlog monthend file.txt` for that ZPE month
   and `ZPE Data Template - Backlog.xlsx`. Protect and hash both. The
   proposed local adapter in `src/factoryprep/zpe_backlog.py` must have
   explicit export, template, current month, prior month, output and report
   paths. Keep the regular drop route independent. Record an ADR before
   introducing a separate orchestration boundary.
2. Use an explicit semicolon reader. Check all [38 export fields](../../references/ZPE_MANUAL.md#backlog-month-end-export-order)
   in order against an approved mapping. `media/image15.png` shows headers,
   qualifier disabled and `<Null>`. Preserve empty fields, leading zeros
   and raw null markers until mapped. Reject wrong widths, embedded
   delimiters that shift fields, other segments or wrong periods.
3. Map by approved source and template headers. ¶579–585 and
   `media/image18.png`–`image19.png` show Requested Delivery Date as YMD
   in column L. Parse `20260401` as April 1, 2026. Confirm the mapping
   from projected date before using it. Do not copy dates into blank
   schedule cells or shift delivery dates back one month.
4. Populate a fresh template copy. Confirm previous period rolls across
   January correctly and use only the approved period binding. Compare
   export and saved detail counts, mapped values, formats and Backlog USD
   to the current-month control. ¶588 expects previous-month Backlog USD
   equal to current-month Backlog USD. Compare independent previous-month
   evidence separately. Do not claim acceptance when it is missing.
5. Document both paths in `docs/processes/zpe_backlog.md`, the process
   index, report contract and operations guide with implementation.

## Verification and acceptance

- Add `tests/test_zpe_backlog.py`, `tests/test_zpe_backlog_monthend.py`
  and shared `tests/test_zpe_values.py`. For July use (USD, price, quantity)
  `(20,10,2)`, `(15,5,3)` for Hyperscale and `(7,7,1)` for Ent dist.
  Expect three rows and sums `42 / 22 / 6`, split `35 / 15 / 5` and
  `7 / 7 / 1`. An earlier month must affect only full-file totals.
  Two repeated requested dates and one different date must yield two
  distinct values even if all schedule dates differ.
- Test each key component, snapshot prefix collisions, unresolved merges,
  padded months, nulls, hidden shifts, exact label variants, invalid dates,
  missing projected dates and identical totals with wrong LOB allocations.
  Test 37/39-field failures, wrong month, YMD, January rollover, template
  drift and one-cent prior-month discrepancy. Preserve all input hashes.
- Run `uv run pytest -q tests/test_zpe_backlog.py tests/test_zpe_backlog_monthend.py tests/test_zpe_values.py`,
  `uv run pytest -q`, `uv run python scripts/check_docs.py` and
  `uv run ruff check src tests`. Require exit 0. Verify the example with
  `validate` (VALIDATED, JSON only) then `prepare` (PREPARED, XLSX and JSON).
  Failed preparation must exit 2 with no new candidate. Require approved
  regular and month-end examples, receiving schemas and owner acceptance.

## Evidence / execution log

2026-12-21. Reviewed regular and snapshot text, the shared image, and the
seven month-end screenshots. No real export or template tested.

## Surprises

The manual uses `0000202603`, `0000202607`, `202602` and `202605` in
different examples. The May export preview shows `0000202605`. The Excel
title mentions March. These examples cannot identify a new file's period.

## Decisions

2026-12-21. Reconcile the requested month without deleting other detail.
Keep snapshot checks external and month end separate from the weekly input.
The duplicate measure discrepancy remains open under TD-036.

## Risks / rollback

Conflating period and delivery dates can shift valid orders. Disable the
affected route independently, retain failed reports and previous candidates,
and rerun to a fresh output after review. Never overwrite either input.

## Next step

Obtain a sanitized regular workbook with confirmed reporting month and a
reviewed duplicate example. Compare it with the five-field stage key first.
