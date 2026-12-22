# ANA open-orders preparation (`ana`)

**[Post-prep comparison](../OPERATIONS.md#post-prep-comparisons)**
The weekly hours manual does not cover open orders. The console reports prepared detail rows. It makes no assumption about unique order keys or hours.

**Scope note:** Prepares the ANA SAP open-orders CSV export into a clean normalized `.csv` file. BW loading/DTPs remain out of scope.

## Facts from operator procedure and real ANA CSV (`ANA-DailyOpenOrders_(7).csv`)

- **Input format:** SAP CSV export (`cp1252` or UTF-8) with 32 columns (`A`–`AF`).
- **Step 2a (`Drop column`):** Remove `Profit Center` (`Col AF`, 32nd column), retaining 31 columns in source order.
- **Step 2b (`Date format`):** Validate/normalize all five MDY date columns (`Created On` Col `M`, `Goods Issue Date` Col `N`, `Commit Date` Col `O`, `Updated Date` Col `S`, `Original Updated Date` Col `T`).
  - Operator screenshots explicitly call out 3-digit `2xx` year typos such as `5/13/226` and `5/7/226` being corrected to `5/13/2026` and `5/7/2026` (`(Blanks)` permitted in optional `Commit Date`, `Updated Date`, and `Original Updated Date`).
- **Step 2c (`Notes` cleanup):** Clear exact `'...'` and `'***'` values from `Notes` (`Col R`) to blank while keeping the order rows and keeping non-placeholder notes (for example `'****MOVE INTO FEB****'` or `'***CZ-00214 / RZ-00045 / RZ-00046'`).
- **Duplicate headers:** Source exports contain duplicate `Description` columns (`Col E` and `Col X`), both preserved positionally.

## Implemented in FactoryPrep

- **Config:** [ana.yaml](../../config/profiles/ana.yaml) (mirrored identically at `src/factoryprep/profiles/ana.yaml`).
- **Processor:** [tabular.py](../../src/factoryprep/pipelines/tabular.py) + [io.py](../../src/factoryprep/io.py) + [transform.py](../../src/factoryprep/transform.py).
- **Tests:** [test_ana.py](../../tests/test_ana.py).
- **Drop / EXE behavior (`automation.period.strategy: none`):** Filenames such as `ANA-DailyOpenOrders.csv`, `ANA-DailyOpenOrders_(7).csv`, and `ana_dailyopenorders_2026-12-17.csv` auto-detect `ana` with no weekly period prompt, decode `cp1252`, drop `Profit Center`, clear exact `'...'` / `'***'` in `Notes` with `INFO: CLEARED_PLACEHOLDER_VALUE`, normalize the five MDY date columns (`MM/DD/YYYY`), and preserve positional `Description` headers in UTF-8-SIG `.csv` output.
- **Quality gate:** Under default `--strict` mode, any `5/13/226`-style `2xx` year correction raises `WARNING: DATE_TYPO_CORRECTED` and blocks publish until re-run with `--allow-warnings`. Clean exports whose only normalization is `Profit Center` removal and exact `'...'`/`'***'` clearing emit `INFO` only and succeed unattended.

## Verification commands

```powershell
uv run factoryprep prepare --profile ana --input "ANA-DailyOpenOrders_(7).csv" --output ana_prepared.csv --report ana_quality.json
uv run factoryprep drop "ANA-DailyOpenOrders_(7).csv"
```
