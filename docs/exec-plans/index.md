# Execution plans and technical debt

**Reviewed:** 2026-12-21. Engineering completion and business acceptance are
separate. Keep a plan active while its required acceptance evidence is missing.

## Active

| Plan | Current status | Next evidence/action |
|---|---|---|
| [EP-0027 — ZPE Revenue](active/EP-0027-zpe-revenue.md) | Monthly CSV prepared and independently verified for December 2026 | Compare to an approved CSV and confirm fiscal period and duplicate keys (TD-034) |
| [EP-0031 — Revenue PR integration](active/EP-0031-zpe-revenue.md) | December CSV reproduced after resolving the parallel implementations | Receiving acceptance tracked in EP-0027 (TD-034) |
| [EP-0030 — ANA open-orders load](active/EP-0030-ana-load.md) | Engineering/drop/EXE implementation complete; real destination signoff open | Formal downstream schema/template acceptance (TD-001) |
| [EP-0028 — ZPE Orders](active/EP-0028-zpe-orders.md) | YTD preparation includes audited SO Type spelling correction. | Confirm blank item mapping and receiving schema (TD-035) |
| [EP-0029 — ZPE Backlog](active/EP-0029-zpe-backlog.md) | Proposed regular file, snapshot checks and month-end template | Confirm measures, periods, export and template (TD-036) |
| [EP-0026 — CBG invoice](active/EP-0026-cbg-invoice.md) | Paired workbook and manual reconciliation | Matching external query results |
| [EP-0022 — Farmingdale open-orders load](active/EP-0022-farmingdale-load.md) | Synthetic/drop/EXE implementation complete; real destination signoff open | Formal downstream schema/template acceptance (TD-001) |
| [EP-0021 — Reno worksheet picker](active/EP-0021-reno-sheet-picker.md) | Explorer week 50 and cancel checks passed | Resolve the week 48 hours-review behavior (TD-032) |
| [EP-0014 — filename detection and terminal questions](active/EP-0014-interactive-file-drop.md) | Engineering/current EXE/standalone, console and local Explorer drop pass | Receiving-desktop acceptance and real Dayforce exports |
| [EP-0011 — monthly FAGL preparation](active/EP-0011-fagl-workbook-preparation.md) | M1–M4 implemented and locally compared; M5 open | Approved sanitized fixture and receiving-schema/operational acceptance (TD-024) |
| [EP-0001 — source/destination certification](active/EP-0001-source-contract-certification.md) | Cross-profile certification open; JZ/FAGL local comparisons available | Approved sanitized sources/expected outputs and signoff for all twelve profiles |
| [EP-0007 — original ten-workflow corrections](active/EP-0007-manual-parsing-corrections.md) | Engineering safeguards implemented; later JZ/CBG evidence recorded | Remaining source contracts, locale/filter decisions and operational acceptance |
| [EP-0009 — GBR output contract](active/EP-0009-gbr-output-contract.md) | Synthetic implementation done; real acceptance open | Raw GBR export and approved prepared workbook |
| [EP-0002 — harness guardrails](active/EP-0002-harness-guardrails.md) | Navigation/link/runbook/mirror checks implemented | Full semantic config checks, import boundaries and CI integration |

## Completed engineering plans

- [EP-0032 — readable terminal results](completed/EP-0032-terminal-results.md)
  covers Rich output, plain redirection, legacy Windows encoding and standalone smoke.

- [EP-0025 — post-prep checks](completed/EP-0025-post-prep-checks.md) covers
  console values, matching companion reports and standalone checks.

- [EP-0024 — SGP desktop drop](completed/EP-0024-sgp-drop.md): native XLS intake,
  placeholder rejection, and matching Explorer and standalone results with weekly reconciliation.

- [EP-0023 — Taiwan desktop drop](completed/EP-0023-taiwan-drop.md): exact decimal
  values, on-screen source span, and matching Explorer and standalone sample results.

- [EP-0020 — drop results folders](completed/EP-0020-drop-results-folders.md):
  profile/run-date/period folders, long Windows path coverage and copied-EXE rerun.

- [EP-0019 - Reno/Taiwan calendars](completed/EP-0019-reno-taiwan-calendar.md):
  actual dated Reno columns across sheets and unique decimals; user-confirmed
  rolling Taiwan span/Sunday exclusion.954 passed/3 skipped, embedded EXE/smoke,
  actual no-input drops and independent saved-cell checks PASS.

- [EP-0018 - actual-file completion](completed/EP-0018-actual-file-drop-completion.md):
  approved Core scope, conditional source rules, SSI mapping, reviewed JZ route and
  exact-source FAGL month; 924 passed/3 skipped, rebuilt EXE/no-input actual drops
  and independent saved-cell checks pass. Genuine blocked sources remain in debt.

- [EP-0017 — single EXE build](completed/EP-0017-single-exe-build.md):
  only factoryprep.exe is shipped; profiles/corrections embedded, adjacent YAML
  ignored by default. 900 passed / 3 skipped; build, inventory and standalone pass.

- [EP-0016 — prompt-free drops](completed/EP-0016-prompt-free-drops.md):
  all-profile automation, portable corrections/config, native XLS and fail-fast
  logs; 900 passed / 3 skipped, updated/ EXE and extended standalone smoke pass.
  Source/calendar/owner-evidence blockers remain in the readiness audit and debt.

- [EP-0015 — guided preparation and corrections](completed/EP-0015-guided-preparation.md):
  Rich guided prepare/drop, reviewed CCB YAML choice and configured source-sheet
  precedence; 840 passed / 3 skipped, current EXE and extended standalone smoke pass.

- [EP-0013 — fail-closed operations](completed/EP-0013-fail-closed-operations.md): default warning blocks, strict YAML/batch preflight, input protection, publication/correction/Reno and audit evidence guards; 766 passed / 3 skipped. External business/platform acceptance remains open.

- [EP-0012 — CBG validation sheet](completed/EP-0012-cbg-validation-sheet.md): generated source summaries, saved-file/detail preservation, visual review and repository checks pass; recurring CBG contracts stay open.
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
