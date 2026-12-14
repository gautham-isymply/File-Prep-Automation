# ADR-0014 - Reno source-column weeks and Taiwan production calendar

**Status:** accepted  
**Date:** 2026-12-11  
**Supersedes:** Reno/Taiwan limitations in ADR-0013; other decisions unchanged.

## Context

Further actual-cell inspection shows Reno's reported invalid Aug18 value is text
4.5, rejected by comma-only parsing. Native numbers and decimal dot/comma strings
coexist. Actual adjacent sheets cover Aug15-21 and Aug22-28, allowing the manual's
Sunday-Saturday week Aug16-22 without shifting a date. Some older native date
headers are genuinely noncontiguous and cannot be repaired by guessing locales.

Taiwan's actual dates Dec1-8 omit only Sunday Dec6. The user explicitly confirmed
"Rolling export; Sundays excluded" in this chat. Source dates override the stale
November filename; this calendar approval is a manual fact, not inferred evidence.

## Decision

Reno explicitly configures contiguous_week headers, combine_sheets, calendar_week
selection and reno_calendar period. Accept only one contiguous seven-day header
interpretation across DMY/MDY/YMD. Native dates remain unchanged. Select the latest
complete Sunday-Saturday date coverage and require one source column per selected
day; overlapping copies fail. Validate actual selected employee cells, preserve
existing null/negative/status/long-shift guards and record each source sheet/column
and observation count. Later incomplete days and unmatched layouts are audited.
No fallback to an earlier week after invalid selected hours. Decimal mode unique
accepts one numeric interpretation only; ambiguous grouping or mixed separators
fails. Unlike source Total periods are never compared to partial selected days.

Taiwan uses period none and source-span continuity with excluded_weekdays=[6]
(Monday=0). Every observed row, including Sunday if present, remains validated
and retained. Missing required working days and duplicate dates still block.
An explicitly supplied CLI week requests that window instead of the observed span.
No missing-day rows or zero hours are inserted.

## Consequences and evidence

Settings are mirrored and embedded; default drops never ask questions. Neither
source is modified and no numeric correction is applied. Inference is limited to
unique source evidence; the Taiwan calendar rests on explicit user approval.
Actual validation passes Reno7 rows/178.5 paid hours and Taiwan7 retained rows.
Local samples do not certify production or receiving schemas.

[Calendar tests](../../tests/test_reno_taiwan_calendar.py),
[EP-0019](../exec-plans/completed/EP-0019-reno-taiwan-calendar.md),
[Reno](../processes/reno.md), [Taiwan](../processes/taiwan.md).
