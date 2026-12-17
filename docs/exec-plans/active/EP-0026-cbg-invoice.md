# EP-0026 CBG invoice and query comparison

## Objective
Publish one two-tab workbook per automatic invoice drop. Explain the discrepancy
reported against the CBG manual and verify the source calculations independently.

## Baseline and scope
2026-12-17. The two tabular profiles wrote separate detail and Validation
workbooks. Keep source rows, formatting, hashes and separate quality reports.
Only the operator's external results can establish a destination mismatch.

## Current repository facts
[Core](../../processes/cbg_core.md) has four approved departments and a
seven-department comparison. [SSI](../../processes/cbg_starline.md) has six
charge codes. The DOCX hours query and duplicate query answer different questions.

## Unknowns and human decisions
No failing week or query result supplied. Keep the approved selection and
identify the manual comparison explicitly. Use existing Core and Starline SSI names.

## Milestones / Progress
- [x] Inspect manual paragraphs and screenshots and independently sum four invoices.
- [x] Gate and publish a pair, test exact matching and compare saved cells.
- [x] Rebuild and check the executable against four invoices.
- [ ] Identify the failing query week and variance (TD-033).

## Step-by-step design
Resolve both jobs for one invoice, validate into memory, check periods and
hashes and publish once. Keep explicit component operations available.
Show combined source sums and dates separately from duplicate checks.

## Verification and acceptance
Test successful pair, failed second tab, changed input, distinct scopes and
date and number formats. Run pytest, docs, Ruff and standalone smoke. Verify
the named sample files with independent decimal sums and unchanged hashes.

## Evidence / execution log
November 7, 21, 28 and December 5 invoices contain no rows for the three
extra departments. Earlier dates on two invoices belong to Warehouse.

2026-12-17 [sample results](../../quality/CBG_QUERY_REVIEW.md) verified
17,848 saved header and detail cells, date and number formats, both weekly
comparisons and unchanged source hashes. The November 21 copy used explicit
`--week-ending 2026-11-21` because `cbg.xlsx` contains more than one period.
The other three used automatic dates. Reproduce with a fresh copy of each
invoice and the standalone drop command. See `tests/test_automatic.py`,
`tests/test_manual_output_samples.py` and the
[execution log](../../progress/EXECUTION_LOG.md) for the repository checks.

## Decisions
[ADR-0020](../../decisions/ADR-0020-cbg-invoice.md) records the publication
boundary. No source exclusions or inferred hour changes. External acceptance
remains open.

## Risks / rollback
Never load both a prior pair and the new workbook for the same invoice.
Revert the paired drop route to restore component publication.

## Next step
Compare the same week's external results and duplicate groups with the audit.
