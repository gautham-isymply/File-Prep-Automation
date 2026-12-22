# EP-0028 ZPE Orders YTD preparation

Owner unassigned. Local implementation and workbook checks are complete.
See [TD-035](../tech-debt-tracker.md) for receiving acceptance.

## Operator outcome

Prepare a separate single-sheet `YTD` workbook and a JSON quality report. The
source stays read-only. Use a bare-path EXE drop or run

```powershell
uv run factoryprep prepare -p zpe_orders -i Orders.xlsx --month 202612 -o 'ZPE Orders.xlsx'
```

## Contract and decisions

- Match the exact A–AP header layout from the observed export. Keep A–AO by
  position, including both Currency Code columns. Omit only the AP Month
  field, summary sheets and blank rows.
- Apply the configured SO Type spelling in YTD and audit affected source rows.
  Block unknown required values, invalid dates and unresolved complete
  duplicate groups. Record incomplete keys without imputing item identifiers.
- Retain stored measure precision. Report file, annual and monthly controls.
  An omitted month uses the latest source month when the file spans one year.
  The comparison scope leaves all eligible details in YTD.
- Reopen the temporary candidate and verify ordered cells, formats and column
  visibility before publication. See the [runbook](../../processes/zpe_orders.md)
  and [manual evidence](../../references/ZPE_MANUAL.md).

## Milestones and evidence

- [x] Verify the source layout and canonical values in the local export and manual.
- [x] Add the mirrored profile, validation, XLSX projection and source controls.
- [x] Cover exact numeric precision, spelling, duplicate review and invalid
  dates in [Orders tests](../../../tests/test_zpe_orders.py).
- [x] Verify strict preparation of the original export in the local EXE.
  All 5,098 rows were retained, including 4,919 audited spelling replacements.
  Independent checks matched 209,059 projected cells and 15,294 stored measure
  decimals. The source hash matched before and after the drop.
- [ ] Confirm the receiving schema and the missing item mapping. Obtain a
  sanitized real-layout fixture and compare independent same-period results.

The local export has blank item identifiers throughout, so its source
duplicate check is incomplete. Results in local artifacts establish workbook
behavior. Production acceptance requires the remaining evidence above.
