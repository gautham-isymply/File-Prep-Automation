# JZ-DAT profit center subsets (shares `jz` CLI profile)

**Manual:** pp. 29–30. **Parent runbook:** [JZ combined](jz.md). **Profile:** [`jz.yaml`](../../config/profiles/jz.yaml). This is **not** an independent CLI profile.

| Incoming direct-hours group | Output Segment | Plant | Profit center | Company code |
|---|---|---|---|---|
| Cables | DAT | 3614 | COP | 3600 |
| Fibra | DAT | 3614 | FIB | 3600 |
| Connectors | DAT | 3614 | RAC | 3600 |
| Servertech | DAT | 3614 | DAT | 3600 |

- Manual requires Sunday start date of the selected week and separate Paid/OT values for each profit center.
- Implemented `jz` processor maps normalized `Category`, `Paid Hours`, `OT Hours` and requires exactly one of each of five shared BUS/DAT categories.
- 2026-12-01: supplied template verifies direct hours alone as Paid and each
  following OT row as OT. Source pairs 13/14, 17/18, 21/22, 25/26 map to the
  four DAT rows. Plant name is `Santa Teresa, NM (DAT)`. See [JZ runbook](jz.md)
  for calendar, evidence and remaining certification limits.
- Acceptance: independent approved raw-source extraction yields 4 DAT rows with exact profit centers, plant and totals, plus 1 BUS row in a single combined output.

Command: `uv run factoryprep prepare --profile jz --input NORMALIZED_JZ.xlsx --week-ending 2026-02-28 --output jz_prepared.xlsx`.

All runs use the shared [quality gate](../design-docs/QUALITY_GATES.md): warnings block by default and overwrite requires explicit opt-in.
