# EP-0027 ZPE Revenue monthly CSV and reconciliation

**Implemented and locally verified for December 2026** · 2026-12-22 ·
Owner unassigned · [TD-034](../tech-debt-tracker.md)

## Objective

Prepare `ZPE Revenue Load.csv` for one billing month. Show the full file
and the subset expected to load so an operator can explain a count or net
revenue difference. See the [runbook](../../processes/zpe_revenue.md) for the
received source and a validation command.

```powershell
uv run factoryprep prepare -p zpe_revenue -i Revenue.xlsx --month 202612 -o "ZPE Revenue Load.csv" --report revenue.json
```

## Baseline and scope

FactoryPrep 0.1.0 supports [ZPE Orders](../../processes/zpe_orders.md). This
plan covers local Revenue preparation and a comparison report.
The [manual evidence](../../references/ZPE_MANUAL.md)
covers Revenue ¶380–535, including the exact source lists and result screenshot.
Scope is local source preparation and comparison evidence. All downstream
activity stays external.

## Current repository facts

[engine.run](../../../src/factoryprep/engine.py) protects the input, dispatches
the [Revenue processor](../../../src/factoryprep/pipelines/zpe_revenue.py) and
checks the temporary CSV before publication. `prepare` and `validate` accept
`--month` and optional `--fiscper` for Revenue. `--reference` compares the
ordered headers.

## Unknowns and human decisions

Confirm the receiving schema, historical Billing Type and Billing Type Desc
zero values, Plant, fiscal calendar and destination duplicate fields.
Establish whether the final query's `ZBRNTRUSD` means gross as labeled in
¶515–535. Compare an approved same-month CSV to the local dialect and values.

## Milestones / Progress

- [x] Trace source, CSV, staging and final comparisons to text and images.
- [x] Inspect the received Revenue workbook for exact sheet, header order,
  date representation, quantity field and source marker location.
- [x] Confirm five-decimal rounding with the operator.
- [x] Implement the profile, transformations, report and regression tests.
- [x] Validate December 2026 and independently verify the saved CSV.
- [x] Rebuild the standalone EXE and reproduce the verified December CSV.
- [ ] Compare the source to an approved same-month CSV and confirm destination rules.
- [ ] Verify independent same-period destination controls with the business owner.

## Step-by-step design

The design below records the intended comparisons. The runbook describes the
implemented source contract. The dedicated Revenue processor shares positional
matching and exact sums with Orders. It writes formatted date and amount text
through the existing CSV writer. Duplicate checks and final fiscal comparisons
remain pending because the source lacks confirmed mappings and results.

1. Mirror `zpe_revenue.yaml` in `config/profiles/` and
   `src/factoryprep/profiles/`. Validate the profile in `config.py`.
   Pass explicit YYYYMM and optional independently supplied fiscal period
   through `cli.py` and `engine.run`. Reject invalid periods and unsupported
   profile options. Reuse the month option across ZPE.
   Require unique sheet and ordered header evidence in `detect.py` and
   `automatic.py`. Do not pick a month from today's date or a filename.
2. In `pipelines/zpe_revenue.py` inspect every column including hidden ones.
   Compare the complete order with the approved layout. Only omit documented
   extras. Block shifted, unknown or ambiguous fields. Validate Billing Doc
   Date (E) for every detail row before selection. Declare the out-of-month
   exclusion explicitly in `exclude_rows` with an audited month predicate.
   Keep rows from the first day inclusive to the next first day exclusive,
   in source order. Record every exclusion and block an empty selection.
3. On selected rows apply the [exact source checks](../../references/ZPE_MANUAL.md#exact-source-values)
   before cleanup. Require nonblank Profit Center and LOB and exact values
   for both, Sales Order Type and Company. Compare region and Sales Group
   where mapped. Use literal comparisons so case and punctuation are retained.
4. For confirmed deferred records only, write Sales Document (C) using the
   following exact substitutions. Derive YYYY.MM from each row's E, including
   for PY and PM. Preserve Billing Document (A) and ordinary C values.
   Record source row, trigger and before/after values. Hold conflicting or
   unrecognized deferred markers for review.

   | Exact marker in ¶398–403 | Output in C |
   |---|---|
   | `MTD PY Regular add back USD` | `MTD Def. Rev. PY YYYY.MM` |
   | `MTD CM back out` | `MTD Def. Rev. CM YYYY.MM` |
   | `MTD PM Regular add back USD` | `MTD Def. Rev. PM YYYY.MM` |

5. Populate Segment (N) with `ZPE`. Flag conflicting existing segments.
   Serialize E as eight digits `YYYYMMDD`. Parse Gross (AH), Net (AI)
   and quantity as exact decimals. Round AH and AI to five fractional digits
   with ties away from zero and audit changes. Use a minus sign for negative
   amounts and omit thousands separators. Retain zero-gross rows in the
   CSV. Preserve identifiers and leading zeros stored in text fields.
6. Build the following controls in `Prepared.diagnostics`. Render them via
   `post_prep.comparison_lines` and the JSON report. Apply the
   [comparison policy](../../references/ZPE_MANUAL.md#proposed-comparison-policy-for-all-three-plans)
   including an independent read of the temporary CSV before publication.

   | Scope | Required comparison |
   |---|---|
   | Selected month, saved CSV | Reconcile input minus excluded rows to CSV. Count and sum gross, net and quantity for all selected, zero-gross and nonzero-gross rows separately. Prove the partitions add back, including nonzero net on zero gross. |
   | Stage expectation, gross ≠ 0 | Compare count and sums of gross `ZPRD_SALE`, net `ZNET_SALE`, quantity `ZBRQTY` overall, by LOB and separately by Profit Center. Include negative gross. Compare distinct non-null six-field values with the [partial result](../../references/ZPE_MANUAL.md#revenue-result-screenshot) only after mapping. Record Plant separately as unresolved. |
   | Full revenue, segment ZPE | Match activated count against nonzero-gross source rows for the load. For confirmed FISCPER compare net by Profit Center and LOB together, then gross and quantity separately by each dimension. Keep the business-file and eligible net scopes visible. Never infer FISCPER from a screenshot. |
   | Duplicates | Stage key is `ZBCINVNUM, ZBDOCNUM, ZBSAPITEM, ZBINVDT, ZBINVSEQ, ZREVFLKID, COMPANY`. Compare non-measure fields, then Sales Quantity, Gross Value and Net Value. Full check groups by `ZBREVENID` across ZPE, with no period filter in ¶505–513. |

7. For incomplete keys, report missing mappings and leave the external check
   pending. Never synthesize IDs. For confirmed duplicate groups show row
   evidence and keep-one or sum impact, block unresolved conflicts and
   revalidate the corrected input. Add `docs/processes/zpe_revenue.md`,
   its index entry, CLI examples and report fields with the implementation.

## Verification and acceptance

- Cover the source contract in `tests/test_zpe_revenue.py`.
  For September, select three rows with (gross, net, quantity) of
  `(1000.1,900,2)`, `(0,7,1)`, `(-10,-8,1)`. Put a fourth on October 1.
  Expect three CSV rows, totals `990.10000 / 899.00000 / 4`, and two
  eligible rows totaling `990.10000 / 892.00000 / 3`. Verify each grouped
  total independently. Assert `1000.10000`, `-10.00000` and `0.00000`.
- Cover all three markers in May and September, ordinary rows, A/C conflicts,
  month and year boundaries, invalid dates, hidden columns, near-match values,
  missing fiscal evidence, CSV quoting, five-decimal ties, gross membership
  changes and offsetting cell errors. Add complete-key duplicate cases when the
  field mappings are approved. Compare every field to an approved same-month
  CSV and independently computed control totals.
- Run `uv run pytest -q tests/test_zpe_revenue.py tests/test_zpe_orders.py tests/test_profiles.py`,
  `uv run pytest -q`, `uv run python scripts/check_docs.py` and
  `uv run ruff check src tests`. Require exit 0. Run the example with
  `validate` first (report only, VALIDATED), then `prepare` (PREPARED,
  exit 0). Invalid input must return 2 with no new CSV. Require unchanged
  source hashes, approved receiving schema and owner review before closure.

## Evidence / execution log

2026-12-21. Read ¶383–409, 417–480 and 498–535 and inspected both image
directories. No real Revenue data, fiscal mapping or reference CSV tested.

2026-12-22. Received the December 16 Revenue YTD workbook after the initial
inventory. Its detail sheet has 7,386 rows and 36 ordered headers. E is a
native date, AG is `Sale Quantity`, and all 108 deferred records share the
same exact marker in A and C. Profit Center and LOB both identify them as
deferred. The operator approved Excel ROUND to five places.

Validation and preparation passed for `202612` with zero errors or warnings.
Independent verification matched 36 headers and 13,068 saved detail fields.
The source SHA-256 matched before and after. December includes 363 rows
with 83 zero-gross, 280 nonzero-gross and four negative gross. All rows total
5,019 units and `9003842.44693` each in gross and net, with 254 rounded
amounts, nine deferred edits and 7,023 out-of-month rows. Local evidence is
in `data/reports/zpe-revenue/`.

2026-12-23. The rebuilt EXE detected the December export and passed
`validate` and `prepare` with explicit `--month 202612`. Both runs
reported zero errors and warnings. The saved CSV matched the verified
December CSV byte for byte. The source hash and all grouped controls matched.
The executable rejected a missing month with exit 2. Logs and the CSV
are in `data/reports/zpe-revenue/exe-20261223/`.
The standalone smoke passed for fourteen embedded profiles. The tested
binary is installed at `dist/singlefile/factoryprep.exe`.

## Surprises

`media/image1b.png` shows the long marker in **Billing Document A** beside
the shortened **Sales Document C**. The text names C as the field to update.
The picture uses 2026.05 and the table uses 2026.09. Neither establishes
which field to match in a fresh export. Fiscal examples 2026001 and 2026007
also vary.

2026-12-22. The received workbook contains formula caches in earlier months
and 28 historical details with date-formatted numeric zero in both F and G.
December has neither condition. All source item values at B and D are blank.

## Decisions

2026-12-21. Use the billing month for CSV inclusion. The zero-gross rule
appears at load and count comparison (¶417, 499). Keep it diagnostic.
Keep the source and result vocabularies separate.

2026-12-22. Rewrite C when A and C agree or C already has the exact
canonical value, with corroborating deferred categories. Preserve A.
Apply the confirmed rounding per amount before CSV reporting. Retain the
unrounded controls and record any change to nonzero-gross membership.

## Risks / rollback

A wrong trigger can overwrite genuine document IDs. Disable the profile
and its opt-in rules if evidence changes. Preserve earlier outputs, source
and failed-run JSON. Retry in a fresh directory after contract review.

## Next step

Compare the December result to the approved same-month CSV and confirm the
receiving layout, historical F/G representation, key mappings and fiscal
period. Obtain independent destination results for the matching scope.

## 2026-12-23 PR #16 integration

Require an explicit billing month and keep the source-row exclusions in
the report. Use the received XLSX's saved formula values, validate the
Billing Document and Sales Document markers together, and retain the
zero-gross scope and staged CSV controls. Keep the PR's hidden-column audit
and reject hidden ranges beyond AJ.

PR #16 reported 472 September 2026 rows against a formula-free
AI-ready export. That sample was unavailable for the merge recheck. On the
received YTD workbook, the original PR rejected formula cells before selecting
December and reported 158 errors. Both the scoped PR revision and integrated local checkout prepared 363
rows with zero errors or warnings and matched the independently verified
December CSV byte for byte. The source workbook hash matched before and after.

2026-12-23. Rebuilt the standalone executable from the checkout at
83df951 with the resolved local edits. The staged executable detected,
validated and prepared the received December workbook with explicit
month 202612 and zero errors or warnings. Its 363-row CSV matched the
verified CSV byte for byte. The workbook hash matched before and after.
The reports and verification record are in
`data/reports/zpe-revenue/exe-merged-83df951/`.
