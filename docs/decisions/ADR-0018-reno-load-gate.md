# ADR-0018 — Reno load-ready output gate

**Status** Accepted 2026-12-16. Updates publication of incomplete rows in
[ADR-0016](ADR-0016-reno-week-template.md) and retains the approved
[Sunday default](ADR-0017-reno-missing-sunday.md).

The supplied load workbook's `Reno 2026 wk 9` range `A1:H8` matches the
February 22–28 example. It uses numeric Plant and Companycode, Excel dates,
numeric General-format hours, and a yellow header. It is formatting evidence.

Before publishing, all Reno routes validate the exact header order, seven
consecutive dates for the resolved Sunday–Saturday week and valid row values.
Paid Hours must be finite and nonnegative, and OT Hours must be numeric zero.
A missing date other than an approved missing Sunday has no evidenced hours
and fails the gate. The failure remains blocking when warnings are allowed.

The embedded Reno profile matches the observed load layout without requiring
the reference workbook at runtime. The source and template stay read-only.
Verification of an actual downstream load remains outside this repository.
