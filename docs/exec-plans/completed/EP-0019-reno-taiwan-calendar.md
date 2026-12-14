# EP-0019 - Reno and Taiwan unattended calendar completion

**State:** complete (engineering and local sample evidence)  
**Updated:** 2026-12-11  
**Owner:** unassigned  
**Linked debt:** TD-008/010/018/028

## Objective

Prepare Reno and Taiwan by dropping real sources onto the single EXE, using
evidenced embedded contracts, no input questions and unchanged source bytes.

## Baseline and scope

EP-0018's actual EXE fails Reno's missing Saturday and Taiwan's two-week period.
Inspect actual cells before changing settings. No fabricated hours/dates, warning
waivers, source edits or BW integrations. Existing unrelated changes remain.

## Current repository facts

Reno valid latest headers cover Aug15-21 and Aug22-28, 2026. A Sunday-Saturday
week ending Aug22 can use actual columns from both sheets. The earlier reported
nonnumeric Aug18 hours is literal text 4.5, rejected solely by comma-only config.
Headers include native dates and locale-dependent text; some older native date
headers are genuinely noncontiguous and must never be silently swapped/repaired.
Taiwan has seven numeric rows Dec1-5,7-8,2026; only interior gap is Sunday Dec6.
Its November filename is inconsistent and cannot override actual dates.

## Unknowns and human decisions

User confirmed on2026-12-11: Rolling export; Sundays excluded.
Taiwan now uses source-span continuity and no inferred reporting week.
No absent-day hours are inferred. Reno uses manual Sunday-Saturday dates; selecting
latest complete week is explicit automation policy, not filename/current-time logic.

## Milestones / Progress

- [x] Inspect actual header/cell evidence and identify parser versus source gaps.
- [x] Shared Reno unique header and calendar-column selection; numeric parsing.
- [x] Taiwan explicit continuity contract, only after calendar answer if needed.
- [x] Positive/negative regressions, mirrored configs, docs/debt/state/log.
- [x] Full checks, rebuild/smoke and isolated actual no-stdin EXE/cell verification.

## Step-by-step design

1. Reno contiguous_week date strategy accepts only a unique seven-day interpretation
   across explicit DMY/MDY/YMD candidates. Native dates never change. Duplicates,
   conflicting interpretations or selected source-day overlap fail.
2. Reno latest_complete_week selects the latest complete Sunday-Saturday coverage
   across uniquely dated columns. Record omitted layouts and later incomplete days;
   do not synthesize observations or use source Total for unlike periods.
3. Reuse employee/hour guards for selected columns on each source sheet. Explicit
   dual decimal parsing accepts only one numeric interpretation, rejects ambiguous
   thousands, and preserves native numeric values. Unknown statuses/blanks fail.
4. Taiwan source-span continuity and excluded weekdays are explicit validated
   config only if confirmed. Validate every retained row, duplicates and required
   dates; no inserted zero rows or deleted observed Sunday rows.
5. Embed mirrors in rebuilt EXE; test actual drops closed stdin and compare saved
   daily aggregates/CSV fields independently against source cells.

## Verification and acceptance

Tests cover cross-sheet days, duplicate/date ambiguity, incomplete weeks, malformed
and truncated employee cells, invalid/negative/ambiguous hours, config errors,
Taiwan weekend policies/observed Sundays and missing working days. Required pytest,
docs, Ruff plus build smoke and actual isolated EXE runs. Source hashes unchanged;
no input questions; exact causes if source/business evidence remains unresolved.

## Evidence / execution log

Actual Reno Aug18 cell is row5/column5 of 2026  wk34, text 4.5; adjacent Aug22 has
eight native numeric observations summing18. Prior comma-only assumption was a
parser mismatch, not a status token. Source hash remains the EP-0018 fingerprint.

## Decisions

Implement selection/continuity in profile/pipeline, not CLI. No relaxed global
period/null gates. Taiwan business calendar is not inferable from one absent day.

## Risks / rollback

Multiple source columns for a selected day are ambiguous; fail rather than sum
duplicate copies. A complete header is insufficient if selected cells are blank,
invalid or missing. Revert code and both profile copies together.

## Next step

Completed. Broader receiving/sanitized acceptance remains in TD-001/008/018;
CCB and missing Dayforce evidence are separate outstanding work.


Config audit: actual Reno VALIDATED7 rows, week ending2026-08-22, paid178.5;
Taiwan VALIDATED7 retained rows, source span2026-12-01..08, no requested week.
Both have zero warnings/errors and unchanged hashes. Focused negative tests
exercise duplicate/missing source days, ambiguous decimal text, blanks/statuses,
calendar config and missing Taiwan working days. Full checks/build remain pending.


## Final acceptance evidence

954 passed/3 skipped in120.70s; Ruff and docs PASS (80 Markdown,11 mirrored profiles).
UV_OFFLINE=1 scripts/build_exe.ps1 completes; extended copied-EXE smoke PASS.
Distribution contains only factoryprep.exe,18082754 bytes; SHA-256
7caf922e77be306a559b447e31d01c8fa240bbc61a1d8e189d9804ca6d26e37a.
Actual no-input harness outside checkout, EXE alone/stdin DEVNULL:
Reno PREPARED7 rows/Aug16-22/paid178.5/OT0 in10.742s; Taiwan PREPARED7 retained
rows/Dec1-8/paid1048/OT97 in2.889s. Both zero errors/warnings/questions. All ten
source hashes unchanged. Other actual cases pass except CCB's prior0.54 mismatch.
Independent saved-output verifier checks all56 Reno cells and28 Taiwan fields;
all253027 cells across eight successful profiles PASS. Embedded profile hashes
match mirrors. No filler rows, source edits, numeric corrections or waiver flags.
Evidence: data/reports/reno_taiwan_20261211/final/verification.json and
saved_output_verification.json; per-case stdout/stderr. Reproduce with
scripts/test_actual_exe.py and scripts/verify_actual_outputs.py (readiness ledger).
No production or destination-schema certification is asserted.
