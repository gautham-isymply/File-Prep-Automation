# FAGL — Monthly inventory reconciliation file preparation

## Manual facts

The inventory ECC extract manual's **Extract and Load FAGL_MM_RECON data**,
Steps 1–7, describes exports for 3600/5600/7600, removal of two yellow
total/subtotal classes, retention of seven fields, addition of Year Month and
Company Code, and a template tab per company. Material Stock displays as Number
with no thousands separator and two decimals. Step 8 describes downstream BW
loading, which FactoryPrep does not perform. See [evidence and sample details](../exec-plans/active/EP-0011-fagl-workbook-preparation.md).

## Implemented contract

- Profile: [editable YAML](../../config/profiles/fagl.yaml), identical to the
  [embedded YAML](../../src/factoryprep/profiles/fagl.yaml). Processor:
  [pipelines/fagl.py](../../src/factoryprep/pipelines/fagl.py); orchestration:
  [fagl.py](../../src/factoryprep/fagl.py); tests:
  [test_fagl.py](../../tests/test_fagl.py).
- Use `prepare-fagl`, not `prepare --profile fagl`, batch or file drop. Exactly
  three distinct XLSX sources and explicit sheet names are required. Extra cleaned
  sheets are ignored. Manifest-relative input paths are independent of shell cwd.
  Duplicate YAML keys/companies, unsupported companies and source aliases fail.
- Input row 1 must match the reviewed 17-column raw layout, exactly and in order.
  Formulas/errors anywhere in that sheet block; supply a values-only export.
  All seven retained fields must be populated. Identifiers must remain unpadded
  nonblank text; Material Stock must be a finite native Excel number. Zeroes,
  negatives, fractional amounts, identifier leading zeroes and duplicate detail
  rows are preserved. No hours transformation is involved.
- Explicit `exclude_rows` matches solid column-A fills resolved to FFFF99 or
  FFFF00 through the workbook's custom palette or RGB value. Summary rows must
  also have blank detail identifiers; G/L Account is present on subtotals and
  blank on grand totals. Color/structure disagreement or unsupported fills block
  output. Theme/tinted/pattern fills require review rather than guessed colors.
- Require one currency per export, exactly one subtotal per currency/account and
  one grand total. Detail sums must match each subtotal and the grand total within
  0.005 using Decimal arithmetic. No cross-currency combined sum is produced.
- Output tabs are `3600`, `5600`, `7600` in that order, with columns `Year Month`,
  `Company Code`, `G/L Account`, `Plant`, `Valuation Class`, `Material`, `Currency`,
  `Material Stock`, `Profit Center`. The first two fields are numbers; source
  identifiers remain text. Stock format is `0.00`, with no rounding of stored
  values and no division by 100 for 7600. Freeze headers and enable AutoFilter.
- Reporting month is mandatory `YYYYMM`, year 0001–9999, month 01–12. It is an
  operator assertion: raw files do not contain independently verifiable periods
  or company identifiers. The manifest's company assignment is also explicit.
- Rebuild all tabs together. Candidate/output/report paths cannot alias inputs,
  manifest or reference. Fresh output is default; `--overwrite` explicitly permits
  replacement after every company passes. A failed run retains previous output
  and reports that it is stale. Input/reference/manifest hashes are checked before
  publication. The report is separate and does not form a transaction with XLSX.

## Running and changing inputs

Edit only path/sheet mappings in [the manifest example](../../config/fagl-run.yaml)
or copy it beside another set of files. Replace paths with each new monthly
export; never alter the raw source to make it pass. Output paths resolve from the
shell cwd and can point to the operator's chosen local folder.

```powershell
uv run factoryprep prepare-fagl --manifest config/fagl-run.yaml --year-month 202611 --output data/fagl_output/FAGL_MM_RECON.XLSX
```

`--validate-only` writes a report without preparing a workbook. `--strict` also
blocks warnings. `--report PATH` changes the default adjacent
`FAGL_MM_RECON_quality.json`. Startup mapping/path failures exit 2 without writing
an unsafe report; source/validation failures write a FAILED report and exit 2.

Optional `--reference data/FAGL/input/FAGL_MM_RECON.XLSX` compares exact sheets,
headers, row order, values and Excel numeric/text types against the supplied
prepared file. This is a same-period comparison, not a reusable future-period
template check. Reference format differences are counted and reported as INFO;
the manual's `0.00` stock display is authoritative for output.

## Evidence and limits

The supplied November 2026 files have 16833 / 665 / 8224 detail rows and 5 / 4 / 4
yellow summary rows. Their cleaned Sheet2 values match the prepared reference.
Reference stock data formats are General, a known discrepancy from the manual.
Local end-to-end results are recorded in the [execution log](../progress/EXECUTION_LOG.md).
Only the reviewed raw layout is supported. No receiving-system schema approval,
SAP loading, fiscal-calendar attestation or production certification is implied.
Sanitized synthetic fixtures are in tests; real input files remain ignored.
Open acceptance is tracked by TD-024 and EP-0011.
