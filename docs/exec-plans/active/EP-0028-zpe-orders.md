# EP-0028 ZPE Orders YTD file and reconciliation

**Implemented for the observed layout. Source and receiving acceptance open.**
2026-12-21 · Owner unassigned · [TD-035](../tech-debt-tracker.md)

## Received workbook checkpoint

The [runbook](../../processes/zpe_orders.md) supersedes the original design
where the actual layout supplied new evidence. The detail sheet uniquely
matches A–AP. Use the 41 columns A–AO, including both Currency Code
positions, with Month omitted. Report missing item keys without inferring a
replacement. The workbook has 5,098 details and zero complete document/item
keys. The initial embedded profile blocked 4,919 details on the SO Type
spelling. The received file and its summary were read locally.

The dedicated processor uses positional rows and stored XLSX numeric
literals. It runs through the existing detection, engine, validation and
publication paths. Source dates are native Excel dates. The implemented
fallback for an omitted month uses the latest source date in a single-year
file. A mixed-year source requires an explicit month. The fallback affects
comparisons only. Numeric output uses two decimal places for display and
retains the stored values.

## Objective

Prepare a separate Orders workbook and show why the complete file, reporting
year and selected month can have different totals. This example selects July.

```powershell
uv run factoryprep prepare -p zpe_orders -i Orders.xlsx --month 202607 -o "ZPE Orders.xlsx" --report orders.json
```

## Baseline and scope

At planning baseline FactoryPrep 0.1.0 had no ZPE Orders profile. Use the [manual evidence](../../references/ZPE_MANUAL.md)
for Orders ¶9–190. Cover local workbook preparation and checks only. All
downstream operations and notifications remain external. The example output
name and XLSX extension are used in the runbook example.

## Current repository facts

[The Orders processor](../../../src/factoryprep/pipelines/zpe_orders.py)
validates the exact source layout, values and local controls.
[engine.run](../../../src/factoryprep/engine.py) protects the input and
checks the temporary YTD file before publication. The optional reference
accepts only the exact ordered output headers. It cannot certify types or
business mappings on its own.

## Unknowns and human decisions

The user confirmed `External Revenue` as the canonical spelling. Confirm the
downstream meaning of the blank item and segment fields and obtain an approved
receiving schema.
Confirm the recurring reporting cutoff and display scale. Compare the external
counts, values and duplicate results for the same load and period.

## Milestones / Progress

- [x] Inspect the YTD instruction, value lists, queries and scope filters.
- [x] Verify the received AP boundary and exact source values.
- [x] Implement the mirrored profile, exact checks and comparative report.
- [x] Verify the real layout in a test-only round trip and duplicate review in synthetic tests.
- [x] Confirm `External Revenue` as the exact accepted value.
- [x] Validate and prepare an authorized correction of the received file.
- [x] Accept the exact export spelling `External revenue` in the bundled profile,
  apply the canonical spelling in the prepared workbook and audit the source rows.
  Rebuild the EXE and verify a direct drop of the original workbook with zero
  errors or warnings, all 5,098 rows and the same source hash and totals.
- [ ] Obtain complete key evidence and receiving signoff.

## Step-by-step design

The following is the original design. See the received workbook checkpoint
for the implemented period and duplicate policy.

1. Add matching `zpe_orders.yaml` in `config/profiles/` and
   `src/factoryprep/profiles/`. Validate ordered fields and literal value
   rules in `config.py`. Wire explicit YYYYMM via `cli.py`, `models.Context`
   and `engine.run`, reusing the shared ZPE option. Require an unambiguous
   layout in `detect.py` and `automatic.py`. Reject ambiguous Orders versus
   Backlog sheets, including conflicts with Farmingdale open orders.
2. Read all columns with `io.read_book`. Expose hidden ranges read-only in
   `RawSheet` for the supported format and audit their headers. Check the
   full order before projecting. ¶12 recommends a new `YTD` sheet through
   AO inclusive, before the Month column AP. If verified, copy A–AO
   (41 columns) in source order, visible in the new file. Record AP and
   all approved omissions by name and position. A shifted Month, missing
   boundary or unexpected extra column requires review. Never blindly slice
   at column 42. Preserve every detail row, including other months.
3. In `pipelines/tabular.py` enforce the [source literals](../../references/ZPE_MANUAL.md#exact-source-values)
   on raw cells. Reject blank Profit Center or LOB and invalid Profit Center,
   LOB, Sales Order Type or Company. Compare mapped region and Sales Group
   separately, including the Orders `ZRegion` image. Report literal differences
   and coordinates. Preserve `Service` in the file. ¶159 describes the
   result-side label `SRVC-ZPE`.
4. Parse Order Quantity, Gross Value and Unit Price as finite decimals.
   Save Excel numbers with the approved Number display, without changing
   precision. Save Order Input Date as a real date displayed `m/d/yyyy`.
   Block ambiguous input dates, unusable formulas and invalid numbers.
   Preserve document and item text, including leading zeros.
5. Compute independent controls in `Prepared.diagnostics` and present them
   using `post_prep.comparison_lines` and JSON. The following names match
   manual query fields. Record unavailable mappings explicitly.

   | Evidence and scope | Exact expectation |
   |---|---|
   | ¶33–40, entire stage file | Row count, sums of Order Quantity (`CML_OR_QTY`), Unit Price (`ZGUPRCUSD`) and Gross Value (`ZGVALUSD`). Sum the actual prices, without weighting or recalculating gross. |
   | ¶119–140, year of Order Input Date | Count and sums of Unit Price (`ZBRUNPRUS`), quantity (`ZBQTYORD`) and gross (`ZBORAMUSD`) for ZPE in the selected year. Report other years separately. The manual checks absence before reload and presence with matching controls afterward. DAT and BUS are separate external context. |
   | ¶158–168, ZPE across years | Distinct non-null tuples of `ZBPRFTCTR, ZBLOB, ZBLNCAREG, ZBCSITERE, ZBRMRKTYP`. Compare only confirmed mappings. Preserve original and result labels side by side. |
   | ¶170–190, ZPE and selected YYYYMM | Sum Gross Value separately by LOB and by Profit Center. Each grouping must sum back to that month's gross. Include missing and unexpected groups in the report. |
   | ¶42–56 and 144–156 | Group by `ZBDOCNUM, ZBSAPITEM` with count greater than one for the whole stage file and separately for full ZPE history. A single file can only establish its own duplicates. |

6. For duplicate keys compare all other attributes, including Unit Price,
   before comparing (Order Quantity, Gross Value). Equal attributes and
   equal pairs suggest keeping one. Equal attributes and differing pairs
   suggest summing both quantities and gross values. Show proposed count
   and sum changes. Never sum Unit Price into a merged price. Hold groups
   for review, especially mixed copies or differing attributes. Request a
   corrected file for conflicts and rerun. Never delete or rewrite input rows.
7. Apply the [comparison policy](../../references/ZPE_MANUAL.md#proposed-comparison-policy-for-all-three-plans)
   before publication. Reopen the temporary workbook with `io.py`, verify
   YTD, headers, visibility, cell order, values, types, formats and totals.
   Document the contract in `docs/processes/zpe_orders.md`, process index,
   report contract and operations guide when implementing.

## Verification and acceptance

- Add `tests/test_zpe_orders.py` and shared `tests/test_zpe_values.py`.
  Use unique keys and dates in December 2025, June 2026 and July 2026 (two).
  In that order set (quantity, unit price, gross) to `(1,5,5)`, `(2,6,12)`,
  `(3,7,21)`, `(4,8,32)`. Expect four retained rows with sums `10 / 26 / 70`,
  three 2026 rows with `9 / 21 / 65`, and July gross `53`. Assign July
  rows to Products and Service in the same Hyperscale LOB. Expect separate
  profit center totals 21 and 32 and one LOB total 53.
- Test hidden required/extra columns, shifted AP, missing headers, nulls,
  lookalikes, ambiguous dates, invalid numeric cells, duplicate branches,
  leading zeros, price precision, unequal groups with equal grand totals
  and a second period. Compare independently with the approved YTD example.
- Run `uv run pytest -q tests/test_zpe_orders.py tests/test_zpe_values.py`,
  `uv run pytest -q`, `uv run python scripts/check_docs.py` and
  `uv run ruff check src tests`. Require exit 0. Repeat the example with
  `validate` (VALIDATED, JSON only) and `prepare` (PREPARED, workbook plus
  JSON). Invalid fixtures must exit 2 without new output. Verify original
  hashes in both cases. Obtain receiving schema and business approval before closure.

## Evidence / execution log

2026-12-21. Reviewed ¶12–20, 33–56, 64–66 and 119–190 plus
`word/media/image1.png`, `media/image1c.png` and `word/media/image8.png`.
No approved Orders workbook or query results supplied.

2026-12-21. The initial source hash was
`322ef98b9277e6d23ef6faaefbb57bf5ca93a170df525972577fa83e59755128`.
Strict validation reported 4,919 exact-value violations and the incomplete key.
A test-only profile accepted both literal spellings and published into a
scratch directory. Independent verification matched 209,059 header and
detail cell values and all 15,294 stored measure decimals. The annual and
December gross totals also matched the check tab's cached totals to cents.
The source hash matched afterward.

2026-12-21. The user authorized a one-time correction of the prepared
output. The audited staging copy received 4,919 exact AF replacements.
Strict validation returned VALIDATED and strict preparation returned
PREPARED, both with zero errors and warnings. An independent check
matched all 209,059 projected cells against the original with the authorized
substitution and verified the 15,294 stored measure decimals. All source
controls and the original SHA-256 matched. The preparation bundle is stored
beside the local source in its `factoryprep/zpe_orders` results directory.

2026-12-22. A bare-path drop on the rebuilt EXE prepared the original December
16 workbook with zero errors and warnings and mapped all 4,919 source aliases.
An independent check matched 209,059 projected cells and 15,294 stored measure
decimals. The source hash and control totals matched the previous run.
Evidence is in `data/reports/zpe-orders-exe/`.

2026-12-23. The rebuilt EXE from merge 83df951 and the resolved local edits
detected the original December workbook and passed validation and
preparation for comparison month 202612 with zero errors or warnings.
The new YTD workbook matched all 209,059 cell values, types and formats and
all 15,294 stored measure values in the verified workbook. Only the creation
and modification timestamps differed within the XLSX package. The source hash,
4,919 SO Type normalizations, YTD controls and December controls matched.
Evidence is in `data/reports/zpe-orders-exe/exe-merged-83df951/`.

## Surprises

The manual's YTD recommendation specifies a column boundary. It gives no
row cutoff there. The later year and month filters serve different checks.
The 2026 and 202607 examples do not establish recurring dates.

## Decisions

2026-12-21. Use the requested month to scope comparisons only. Keep every
detail row and audit any discrepancy between supplied data and intended YTD
coverage. Require review before treating a mixed-year file as load-ready.

2026-12-22. Accept the exact export spelling `External revenue` in SO Type and
write `External Revenue` to YTD. Audit the raw counts and per-row changes.
Keep the source read-only and reject unconfigured spellings.

## Risks / rollback

A shifted hidden column could remove a required field. Block unapproved
layouts. Disable this profile and its detection rule if the contract changes.
Retain previous outputs and failed reports. Retry to a fresh path.

## Next step

Obtain the blank item mapping. Compare the prepared file against the
receiving schema and independent results.
