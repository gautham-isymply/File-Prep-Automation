# JZ-BUS profit center subset (shares `jz` CLI profile)

**Manual:** pp. 29–30. **Parent runbook:** [JZ combined](jz.md). **Profile:** [`jz.yaml`](../../config/profiles/jz.yaml). This is **not** an independent CLI profile.

- Manual source group: `Direct Hours (Starline)`; `HC` invoice-hours workbook context is mentioned but raw extraction logic is not specified.
- Documented template row: `Segment=BUS`, `Plant=3618`, `Plant name=Santa Teresa`, `Profitcent=BUSWAY`, `Companycode=3600`, `Date=Sunday of selected week`, `Paid Hours` and `OT Hours` supplied from approved source split.
- Implemented: normalized staging input row `Category: Direct Hours (Starline)` with independent numeric `Paid Hours`, `OT Hours`; mapped to BUSWAY by `pipelines/jz.py`.
- 2026-12-01: supplied template verifies direct hours alone as Paid and the next
  OT row as OT. Weekly source rows 9/10 map to BUSWAY; plant name is
  `Santa Teresa, NM (BUS)`. HC is headcount. See [JZ runbook](jz.md) for calendar,
  template comparison, supported layout and remaining certification limits.
- Acceptance: real approved source split reconstructs template BUS row and totals; no duplicate/unknown categories.

Command: `uv run factoryprep prepare --profile jz --input NORMALIZED_JZ.xlsx --week-ending 2026-02-28 --output jz_prepared.xlsx`. This produces **all five** JZ rows, not just BUS.

All runs use the shared [quality gate](../design-docs/QUALITY_GATES.md): warnings block by default and overwrite requires explicit opt-in.
