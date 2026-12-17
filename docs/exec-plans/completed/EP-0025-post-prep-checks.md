# EP-0025 — Read comparison values after preparation

**State** completed, 2026-12-16. Owner unassigned. TD-001/007/010/015/020.

## Objective

Run `uv run factoryprep drop FILE` and read file-side totals, dates and filters
for manual comparison, including same-week companion totals.

## Baseline and scope

FactoryPrep 0.1.0 has twelve profiles. Keep source bytes, prepared schemas,
quality gates, reviewed corrections and existing weekly filters unchanged.
No connection to a receiving system or execution of document instructions.

## Current repository facts

`pipelines/tabular.py` calculates weekly metrics after corrections.
`engine.format_report` prints issues and paths. `reconcile.combine_reports`
checks CBG and US pairs. Reno/JZ have template totals, FAGL has currency controls.

## Unknowns and human decisions

The approved Core filter covers four departments. The DOCX names seven.
Keep those scopes distinct. The CCB query starts 2026-01-01 and has no upper
bound. Only the provided file can be measured. Destination duplicates and
receiving acceptance require external evidence.

## Milestones / Progress

- [x] M1 Compare DOCX text with profile rules.
- [x] M2 Implement projections, companion checks and focused regression tests.
- [x] M3 Verify CLI, executable and documentation.

## Step-by-step design

Reuse normalized rows and existing filters for a departmental pivot, CCB
lower bound and Taiwan totals. Project checks through RunReport for both
report modes. Share pair validation with reconcile for drop/batch. Keep
FAGL stock and Farmingdale counts separate from weekly hours.

## Verification and acceptance

Run `uv run pytest -q`, `uv run python scripts/check_docs.py` and
`uv run ruff check src tests`. Require scoped paid/OT, earned hours, pivot,
combined values, absent-data and failed-run coverage. Build a separate EXE
with scripts/build_exe.ps1, smoke it and compare against local sample copies.

## Evidence / execution log

2026-12-16 M1 read the supplied DOCX XML. The ten weekly profiles map to
eight sections. The duplicate query groups by date, segment, plant, profit
center and record source. Neither FAGL nor open orders appear in the DOCX.

2026-12-16 M2 initial subset 182 passed, one JZ diagnostic-shape assertion
failed. Extended that assertion to check the new template rows. Focused
post-prep, operations, FAGL, Farmingdale and automatic tests passed (192).
Seven CLI outputs on staged samples, including CBG 1949.28 paid / 42.36 OT
under both department selections. Synthetic coverage separates the scopes.

2026-12-16 M3 full suite 1,048 passed and 15 skipped. Local manual-output
suite 12 passed, Ruff and docs passed. The standalone build and smoke passed.
The EXE produced eight outputs on local copies with ten unchanged original
and copy hashes. The separate CCB run exited 2 at row 2244 and printed no
comparison. Its three diagnostic sums agreed with an independent source
calculation over 2,387 eligible rows. See `data/reports/post-prep-exe/` and
the [execution log](../../progress/EXECUTION_LOG.md) for release evidence.

## Decisions

2026-12-16 Keep the approved calendar and display real bounds. Treat the
manual examples as comparison context only.

## Risks / rollback

Incomplete pairs or missing metrics must never masquerade as final totals.
Revert this change and restore the prior binary to remove display additions.

## Next step

Engineering complete. Real Dayforce and destination acceptance remain with
[EP-0001](../active/EP-0001-source-contract-certification.md).
