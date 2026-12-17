# ADR-0019 — Reno weekend dates

Accepted 2026-12-17. Extends [ADR-0017](ADR-0017-reno-missing-sunday.md)
and the missing-date policy in [ADR-0018](ADR-0018-reno-load-gate.md).

The operator requested a warning and a zero-hour entry for either absent
weekend date. Apply this to the resolved week after collecting actual days.
Retain the template identifiers, date and numeric zeros for Paid and OT Hours.
Record which dates were defaulted without adding employee observations.

Use actual dates first, including across eligible sheets. Preserve the
unattended preference for a fully sourced week. If none exists, choose the
latest week with all weekdays and only permitted weekend gaps. Explicit
weeks and picked tabs retain their scope. Missing weekdays, malformed dates
and invalid hours remain blocking. See the [Reno tests](../../tests/test_reno_picker.py)
and [calendar tests](../../tests/test_reno_taiwan_calendar.py).
