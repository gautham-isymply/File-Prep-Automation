# EP-0023 — Finalize the Taiwan desktop drop

- **State:** completed (local engineering and desktop verification)
- **Updated:** 2026-12-16
- **Linked debt:** TD-001, TD-008
- **Owner:** unassigned

## Objective

Drop the Taiwan production-hours export onto the Windows EXE, see its rolling
date span, and get an exact-value CSV and quality report in a fresh results folder.

## Baseline and scope

Build on the automatic drop and the approved source calendar in [ADR-0014](../../decisions/ADR-0014-reno-and-taiwan-calendars.md).
The current report and output layout stay the local operational contract. This
plan covers local preparation, the Windows launcher path and the standalone EXE.

## Current repository facts

The collected CSV has seven rows over December 1–8, 2026. The filename references
November. The reusable numeric parser maps dash placeholders to zero and casts
decimal text to float, which can round source hours before CSV publication.

## Unknowns and human decisions

The receiving date representation, encoding, and approved schema and precision
are pending external evidence under TD-008. Keep the existing local CSV dates,
header mapping and UTF-8 BOM until there is evidence for a change.

## Milestones / Progress

- [x] Review the source sample, approved calendar and existing drop contract.
- [x] Validate decimal fields without substituting hours and show the resolved span.
- [x] Compare the saved sample, verify successful and failing drops, and build the EXE.
- [x] Exercise the Explorer gesture and record what was observed.

## Step-by-step design

Enable exact decimal input in the mirrored Taiwan YAML, using the tabular pipeline
for field validation and CSV publication. Keep strict missing-day and duplicate
checks. Show the inferred rolling span in the automatic drop summary and use the
same span for the output folder identifier.

## Verification and acceptance

Check exact saved decimals, date and row order, missing-workday diagnostics,
invalid hours, fail-fast behavior and source hashes. Run pytest, docs, Ruff and
the standalone EXE smoke. Run the local Taiwan CSV through the desktop launch
path and compare the saved report and CSV with the source independently.

## Evidence / execution log

2026-12-16. Pytest reported 1,033 passed and 15 skipped. The opt-in Taiwan
sample comparison passed separately. The documentation and Ruff checks, build,
and all-profile standalone smoke passed. Automatic drop regressions verify
exact long decimals, independent repeat folders, and fail-fast on invalid hours.

The copied EXE accepted the local Taiwan CSV with closed stdin and no prompts.
Dragging the same export onto a byte-identical EXE in Explorer prepared seven
rows. The console showed the December 1–8 source span, zero errors or warnings,
both output paths, and the final Enter-to-close prompt. The two runs produced
identical CSVs. Independent comparison matched all 28 fields, confirmed 1,048
Paid and 97 OT hours, and verified the original source hash. Evidence is in
`data/reports/taiwan-final/`. The tested EXE was installed in `dist/singlefile`.

## Decisions

2026-12-16. Use the source date span and the established, operator-approved
Sunday exemption. Treat a nonnumeric placeholder in an hours field as a source
error. Preserve the precision provided in each source hours field.

## Risks / rollback

Sources are read-only. Runs publish in new folders. The prior EXE can be retained
until the new standalone build and Taiwan sample pass.

## Next step

Use the rebuilt EXE for local preparation. Receiving-schema and approved fixture
acceptance remain under TD-001 and TD-008.
