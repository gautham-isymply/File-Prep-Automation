# Execution plans and technical debt

**Reviewed:** 2026-12-04. Engineering completion and business acceptance are
separate. Keep a plan active while its required acceptance evidence is missing.

## Active

| Plan | Current status | Next evidence/action |
|---|---|---|
| [EP-0011 — monthly FAGL preparation](active/EP-0011-fagl-workbook-preparation.md) | M1–M4 implemented and locally compared; M5 open | Approved sanitized fixture and receiving-schema/operational acceptance (TD-024) |
| [EP-0001 — source/destination certification](active/EP-0001-source-contract-certification.md) | Cross-profile certification open; JZ/FAGL local comparisons available | Approved sanitized sources/expected outputs and signoff for all eleven profiles |
| [EP-0007 — original ten-workflow corrections](active/EP-0007-manual-parsing-corrections.md) | Engineering safeguards implemented; later JZ/CBG evidence recorded | Remaining source contracts, locale/filter decisions and operational acceptance |
| [EP-0009 — GBR output contract](active/EP-0009-gbr-output-contract.md) | Synthetic implementation done; real acceptance open | Raw GBR export and approved prepared workbook |
| [EP-0002 — harness guardrails](active/EP-0002-harness-guardrails.md) | Navigation/link/runbook/mirror checks implemented | Full semantic config checks, import boundaries and CI integration |

## Completed engineering plans

- [EP-0010 — JZ template and 2026 weekly preparation](completed/EP-0010-jz-template.md): local source/template comparison complete; operational acceptance stays under EP-0001.
- [EP-0008 — CCB Excel formatting](completed/EP-0008-ccb-excel-formatting.md).
- [EP-0006 — restore Reno and Taiwan](completed/EP-0006-restore-workflows.md).
- [EP-0005 — Windows executable and file drops](completed/EP-0005-windows-executable.md): historical build evidence; current JZ/FAGL source changes have not been rebuilt.
- [EP-0004 — preparation operations and failure gates](completed/EP-0004-validation-coverage.md).
- [Completed index](completed/README.md) retains the historical records unchanged.

[Plan protocol](../PLANS.md) · [Template](TEMPLATE.md) ·
[Debt and closure conditions](tech-debt-tracker.md) ·
[Current evidence](../progress/CURRENT_STATE.md).

Only active plans may be updated during work. Completed plans and accepted ADRs
remain historical; record follow-on work separately. No historical implementation
plan has been retroactively invented.
