# EP-0031 ZPE Revenue PR integration

Owner unassigned. See [EP-0027](EP-0027-zpe-revenue.md) for the operating
contract, verification steps and open acceptance under
[TD-034](../tech-debt-tracker.md).

## Objective and scope

Integrate the monthly Revenue CSV from PR #16 with the received-workbook
preparation and keep the already merged ANA and Orders workflows working.
The [Revenue runbook](../../processes/zpe_revenue.md) describes the commands.

## Decisions and evidence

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

## Progress

- [x] Compare both implementations and settle the shared profile and pipeline.
- [x] Compare the staged CSV to verified December output.
- [ ] Confirm the receiving schema and obtain a sanitized golden workbook
  and its approved output under TD-034.

## Rollback

Revert the integration in Git if the source projection regresses. The
original PR and operator workbook remain available as historical evidence.
