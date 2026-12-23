# EP-0031 ZPE Revenue monthly CSV preparation

Owner unassigned. Local implementation and workbook verification complete.
See [TD-036](../tech-debt-tracker.md) for PBI CSV receiving acceptance.

## Operator outcome

Prepare a separate `.csv` load file (`ZPE Revenue Load.csv` or drop-scoped CSV)
and a JSON quality report while leaving source workbooks/CSVs read-only:

```powershell
uv run factoryprep prepare -p zpe_revenue -i ZPE_Revenue_AI_Ready.xlsx --month 202609 -o 'ZPE Revenue Load.csv'
```

## Contract and decisions

- Filter `Billing Doc Date` to `--month YYYYMM` (or latest month when omitted on a
  single-year file; block multi-year exports without `--month`).
- Enforce non-NULL `Profit Center` and `Line of Business`, block unknown values in
  `Profit Center`, `Line of Business`, `Sales Order Type` and `Company`, and emit
  `INFO` review diagnostics for `ZBURegion/Territory` and `Sales Group`.
- Audit hidden source columns within `A–AJ` as `INFO` and retain all 36 columns;
  block unexpected headers, data beyond `AJ`, formulas and errors.
- Rewrite Deferred Revenue `Sales Document` labels using each row's `YYYY.MM`
  date, populate blank `Segment` with `'ZPE'`, format `Billing Doc Date` as
  `YYYYMMDD`, and format `Gross Revenue` and `Net Revenue` to 5 decimal places
  (`ROUND_HALF_UP`, `-` for negative, no thousands separators).
- Re-read the staged temporary CSV before publication to verify exact cell text,
  `YYYYMMDD` dates, populated `Segment`, and 5-decimal revenue formatting.

## Milestones and evidence

- [x] Inspect `ZPE_Revenue_AI_Ready.xlsx` and resolve filtering, 5-decimal CSV,
  and table strictness semantics.
- [x] Add mirrored `zpe_revenue` YAML, strict config validation, pipeline module,
  detection/engine/CLI/post-prep wiring, and smoke coverage.
- [x] Verify regression coverage in [ZPE Revenue tests](../../../tests/test_zpe_revenue.py)
  and strict run against `ZPE_Revenue_AI_Ready.xlsx` (`--month 202609`, 1,262 -> 472 rows,
  9 Deferred Revenue rewrites, 472 `Segment` values populated, zero errors/warnings).
- [ ] Confirm downstream PBI receiving CSV schema/encoding and add a sanitized
  golden fixture.
