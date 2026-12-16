# Weekly manual file output audit

On 2026-12-14 the current FactoryPrep CLI read copies of the seven weekly sources
in `data/file`. It published seven candidates and blocked CCB. The first run
found a Core Pay Rate display mismatch and an SGP reconciliation mismatch. The
rerun passes both checks on the same inputs, with original and staged source
hashes matching the first run.

The preparation requirements come from the supplied weekly manual, SHA-256
`ddb3fb34efee12ff15b21d4aa62385b15f099803d440a70341e1587c1315674d`.
Page references are in the [manual evidence map](../references/MANUAL_EVIDENCE.md).
The tests use source cells and sample-specific expectations as their oracle.
Reno and JZ template details and the rolling Taiwan calendar also use the
previously reviewed contracts in the [runbooks](../processes/index.md).

| Flow | Saved output and source comparison | Result |
|---|---|---|
| SGP | The JSON now matches the independent source check of 209 selected rows and 1,272 paid / 355 OT. All 348 XLS detail rows are retained in XLSX, including zero-hour Sunday padding. Dates use `yyyymmdd`. The source has neither optional scheduled-time column. | Pass on the rerun. All 6,631 saved cells match the first output. TD-029 closed. |
| GBR | All 587 rows retained in source order. Nonblank DMY dates save as Excel dates with `yyyymmdd` display and all three duration fields save as numeric decimal hours with `0.00` display. The two inactive blank clock-outs remain blank. The 382 selected rows sum to 2,753.566667 paid / 225.65 OT. | Pass on the supplied CSV. |
| CBG Core | `Core` contains 415 detail rows without preamble or totals and formats each Pay Rate as Number (`0.00`). The four previously approved departments contribute 1,870.92 REG / 42.36 OT, matching the JSON and `Validation` tab. | Pass on the rerun. All 5,824 saved values and cell types match the first output. Only the 415 Pay Rate formats changed. TD-030 closed. |
| CBG SSI | `Starline SSI` contains eight detail rows. Preamble, trailer and `Shift` are absent. W/E dates use `m/d/yyyy` and BRD uses `0.00`. Three filtered rows contribute 78.36 straight / 0 OT. The combined Core + SSI audit yields 1,949.28 paid / 42.36 OT. | Pass on the supplied invoice. |
| CCB | The report records the one approved 65.75 → 75.75 Reg Hr change at source row 66 and removes `Notes` from the candidate columns. At source row 2244 the recorded total is 73.0534 and the three components sum to 73.5934. | Strict exit 2 and no XLSX published. Existing synthetic coverage checks Number display, color and filtering on a passing CCB input. TD-028. |
| Reno | Seven date rows cover Sunday 2026-08-16 through Saturday 2026-08-22. The two source sheets sum to 178.5 paid across those dates, with 0 OT in the template. | Pass on the selected complete week. |
| JZ BUS/DAT | Five category rows have the expected profit centers and Sunday date 2026-11-15. All ten hours match the separately labeled direct and OT cells for week 46, totaling 18,717.99 paid / 69 OT. | Pass using the reviewed 2026 matrix mapping. |
| Taiwan | Seven CSV records retain source order and all 21 hours values. The date span is 2026-12-01 through 2026-12-08, with the Sunday gap allowed by the approved rolling calendar. | Pass for the supplied CSV and approved calendar. |
| Dayforce CCB and non-CCB | Synthetic files test saved row retention, the CCB-only Receiving Farmingdale exclusion, weekly location and category totals, and the combined audit. | Synthetic pass. The two refreshed real exports are absent from `data/file`. TD-007 and TD-016. |

FAGL belongs to the separate inventory manual. External refresh, receiving-system
schemas, and downstream load or reconciliation were outside this local evidence.

## Reproduce

Run the [specialized tests](../../tests/test_manual_output_samples.py) with the
exact samples staged in `data/file`. Use a fresh `--basetemp` directory if you
want to retain the preparation artifacts. It contains copies of the source data.

```powershell
$env:FACTORYPREP_MANUAL_SAMPLES = '1'
uv run pytest -q tests/test_manual_output_samples.py
Remove-Item Env:FACTORYPREP_MANUAL_SAMPLES
```

The default test suite runs the synthetic Dayforce case. The opt-in tests reopen
the real saved outputs and require the inputs by name. All 12 tests passed after
the fixes, including the two former expected failures. The ignored local directory
`data/reports/manual_20261214/after_fixes/` holds the CLI outputs, quality
reports and `verification.json` with the before-and-after comparison. The first
run is retained under `data/reports/manual_20261214/run02/`.

## Standalone EXE verification

The 2026-12-14 build for this audit was run from an isolated directory with only
the EXE, using closed stdin and copies of the same seven inputs. All original
and staged source hashes matched the CLI run. The seven saved files matched the
verified CLI in 21,617 detail/header cells and 130 supporting cells. The checks
covered values, types and Excel formats, and verified the CBG Validation source
path against each run's staged input. The Taiwan CSV matched byte for byte.
The EXE independently reproduced SGP's 209 rows and 1,272 paid / 355 OT hours,
all 415 Core Pay Rate `0.00` formats, and CBG combined 1,949.28 paid / 42.36 OT.
CCB exited 2 with its existing 0.54-hour mismatch and produced its report.

The standard standalone smoke suite passed. The build verified for this audit
had SHA-256
`bd0957e01b94294f02a3c86d51f8765c09081fdd52149e8dcd56e696199fd098`.
Console logs, outputs and both verification JSON files are under
`data/reports/manual_20261214/exe/`. The [current release and checks](../progress/CURRENT_STATE.md)
include the later [profile and date folder rerun](../exec-plans/completed/EP-0020-drop-results-folders.md).
