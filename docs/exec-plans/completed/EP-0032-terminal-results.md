# EP-0032 — Readable terminal run results

- **State:** completed
- **Updated:** 2026-12-23
- **Owner:** unassigned

## Objective

Operators can scan the outcome, blocking issues, saved files and source comparisons after `factoryprep drop`, `prepare`, `validate`, `batch` or `prepare-fagl`.

## Baseline and scope

FactoryPrep 0.1.0 uses Rich for some drop and guided input messages. Command results are plain strings. This work covers terminal presentation across profiles and the standalone CLI. Source data, processing, quality gates, exit codes, JSON schema and external integration boundaries are outside the change.

## Current repository facts

`terminal.py` owns prompts and live status. `engine.format_report` formats `RunReport` and uses the comparison lines from `post_prep.py`. Drop logs the audit path separately. Single-file CLI results omit it. Both the engine and FAGL know the exact path when saving a report.

## Unknowns and human decisions

No workbook or receiving schema decisions are needed for this display change.

## Milestones / Progress

- [x] Trace command, drop and report paths and review existing output assertions.
- [x] Implement shared rendering and verify redirected and terminal output.
- [x] Run repository checks and verify a standalone build.

## Step-by-step design

Keep Rich as the terminal dependency. Render run metadata, ordered issues and source comparisons with a shared presentation layer. Expose the saved audit path to that layer as runtime metadata. Use a plain layout for redirected logs and preserve query-style `detect` and `describe` stdout.

## Verification and acceptance

Use synthetic success and failure runs to verify ordering, literal workbook strings, report paths, output status, and plain redirection. Run `uv run pytest -q`, `uv run python scripts/check_docs.py`, `uv run ruff check src tests` and the standalone smoke against a fresh Windows build.

## Evidence / execution log

2026-12-23 source inspection confirmed the existing Rich dependency and the separate audit paths in drop, batch and direct commands.

2026-12-23 the focused CLI and terminal suite passed 191 tests. Ruff and the
documentation check also passed. A redirected synthetic SGP run exited 2,
displayed `NEGATIVE_VALUE` with row and column, and printed the saved JSON path.
The sandbox denied writes to the default uv cache. The checks ran with a cache
inside the checkout.

A forced Rich render from the frozen Windows CLI exposed an encoding failure
in the Unicode spinner on a legacy output stream. The terminal now uses an
ASCII spinner for such streams, with a cp1252 regression test.

The rebuilt Windows CLI used the ASCII spinner, exited 2 for the synthetic
negative-hours input, and printed and saved the audit. `uv run pytest -q`
reported 1,095 passed and 15 skipped after the encoding fix.

PyInstaller 6.22.3 built `dist/terminal-results/factoryprep.exe`.
`uv run --no-sync python scripts/smoke_exe.py dist/terminal-results/factoryprep.exe`
passed with all fourteen embedded profiles. The final binary SHA-256 is
`73aadd95605e65d4d4f850f7093cb355ed39f73e59a103da773656e06dcaa79c`.

## Decisions

Use the existing Rich library and retain scrolling terminal history for long runs.

## Risks / rollback

Keep long paths readable in redirected logs and preserve diagnostic ordering and issue limits for automatic runs. Revert the presentation change to restore the previous layout.

## Next step

Engineering verification is complete.
