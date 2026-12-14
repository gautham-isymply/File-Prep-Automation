# EP-0016 — Configure once, drag and process without questions

**State:** completed (engineering; source/business acceptance remains in debt)  
**Updated:** 2026-12-10  
**Linked debt:** TD-005, TD-018, TD-021, TD-024, TD-027  
**Owner:** unassigned

## Objective

Dropping supported source files on the EXE resolves jobs, sheets, periods and
corrections from file evidence plus explicit profile rules, then processes with
concise important logs. No default questions. Missing/ambiguous configuration or
failed checks stop immediately with a clear cause and no candidate for that job.
Audit all eleven profiles and supplied files to separate mechanical inference,
configured policy and unresolved business/data requirements.

## Baseline and scope

0.1.0, eleven mirrored profiles. EP-0015 added questions but left bundled CCB
scope/period/override defaults unset. Preserve all unrelated uncommitted work.
No BW/DTP/ADSO, email/PBI, invented hours, external refresh or certification.

## Current repository facts

- Saved local CCB drop selected CCB 2026 Temp Data, 2026-11-14. Both DSR tabs
  match; both contain one example correction key. Latest source date is Nov 14.
- CBG supplied invoice has Starline Core2 and Starline SSI 1422. Filename WE
  11282026 and source pay-period/end dates agree. Footer contracts remain open.
- GBR source dates occupy one reporting week ending Dec 5, 2026.
- JZ filename WK 46 can use the configured 2026 week-8 calendar anchor; never
  choose the last column of the annual matrix or infer Paid/OT semantics.
- Reno has 44 date-layout candidates; none is a complete Sunday–Saturday header.
  Taiwan filename date differs from source dates, which span multiple weeks.
- SGP supplied input is XLS. Dayforce real exports/evidence are absent.
- FAGL company filenames are explicit but raw exports do not establish month.

## Unknowns and human decisions

Retain saved CCB Temp scope as the bundled rule. Configure latest source week as
an explicit period policy for that year workbook; never use today's date.
Treat provided corrections YAML as the user-selected asset, preserving exact
row/old-value checks. No recurring business correction approval is inferred.
Reno missing days/statuses, CBG footer/filter acceptance, Dayforce evidence and
FAGL reporting month require source/config evidence; never invent these values.

## Milestones / Progress

- [x] M1 — inspect sources read-only and record scope/inference gaps.
- [x] M2 — strict automation config, automatic resolver, portable assets and logs.
- [x] M3 — all-profile synthetic regressions and actual-source diagnostic audit.
- [x] M4 — docs/state/log, required checks, current EXE/standalone smoke.

## Step-by-step design

1. Add validated automation policy to both copies of every profile: sheet regex/
   selection, explicit companion group, period rule, packaged corrections or
   source-relative evidence template. Source config wins; never silently fall back.
2. Add automatic job resolution independent of prompts. Use canonical headers,
   declared date parsing, explicit single/latest-week policies, JZ configured
   calendar and Reno date headers. Cross-check configured filename dates against
   source period where applicable; fail ambiguous or contradictory evidence.
3. Make default drop/prepare automatic; retain guided --interactive as explicit
   legacy opt-in. Stop automatic multi-file execution on first failure. CBG's
   configured companion group produces both jobs without treating unrelated
   overlapping layouts as authorization. Keep fresh outputs, hashes and gates.
4. Package user-designated corrections and load external config beside EXE with
   stable config-relative asset paths; never depend on Explorer's working directory.
   Add read-only XLS support if dependency installation succeeds.
5. FAGL drops use an explicit source-folder manifest/reporting-period sidecar;
   validate the three-company source set before dispatch to existing run_fagl.
   Missing month fails with the required config path/key, never current month.
6. Show resolution, period origin, correction count, output/report and prioritized
   errors/warnings; keep detail in JSON. Document a per-flow readiness table.

## Verification and acceptance

No builtins.input calls on default drag/prepare paths, including terminal mode.
Synthetic cases cover deterministic resolution for all profiles, multiple sheets/
companion groups, source/filename conflicts, period ambiguity, packaged corrections
outside repo/cwd, exact-cell safeguards, external evidence, fail-fast order,
input/config/asset hashes and FAGL missing/matching sidecars. Run real samples only
read-only/validate-only; no source data corrected or silently certified.
Required: uv run pytest -q; uv run python scripts/check_docs.py;
uv run ruff check src tests; scripts/build_exe.ps1 and extended copied-EXE smoke.

## Evidence / execution log

2026-12-10 — read-only aggregate inspection of ten supplied files and saved CCB
report. Source hashes unchanged. No source employee rows printed. Offline xlrd
installation unavailable in cache; normal network installation being checked.

## Decisions

2026-12-10 evidence — xlrd 2.0.2 installed after offline-cache and sandbox-DNS
failures; approved escalated installation succeeded. xlwt generated a synthetic
BIFF fixture once and is not a shipped dependency. Focused automatic suite:
60 passed; focused Core/gate/profile suites: 588 passed, 3 skipped.
Initial full run exposed 23 regressions from an unnecessary Core output-date
requirement and hidden warning-exception log; inference locale was separated
from output transforms and the important exception log restored. Subsequent full
passes: 897 passed/3 skipped, then **900 passed/3 skipped in 104.11s** after JZ
raw-week coverage. Ruff/docs pass (74 Markdown files / 11 mirrored profiles).

2026-12-10 actual audit — all ten original source hashes unchanged; reports only.
CCB Temp/Nov14 and one configured correction resolve; unrelated total row2244
still blocks. GBR has two blank DATEOUT cells; CBG footer/header/filter limits,
Reno missing Saturday, SGP/Taiwan multi-week periods, provisional JZ and absent
Dayforce/FAGL evidence remain clear failures. TD-028 and DROP_READINESS record
the one-time settings and source-owner actions without certifying raw data.

2026-12-10 build — Windows refused replacement of existing dist/factoryprep.exe
(WinError 5). No process was terminated. Building an isolated dist/updated release
with editable adjacent config via the new OutputDirectory build-script option.

2026-12-10 — user explicitly requires zero default questions and instant clear
failure across flows. Supersede terminal auto-question behavior; preserve numeric
and certification gates. Configured policy replaces runtime business choices.

## Risks / rollback

Final evidence, 2026-12-10: isolated build/extended copied-EXE smoke PASS,
including default CCB with EOF stdin and no external assets, external config
precedence, read-only XLS, grouped FAGL and fail-fast ordering. New release:
dist/updated/factoryprep.exe, 18067108 bytes, SHA-256
c449905b7838d127d779757e278f26f3b0c48c2e5492c245a22d584d9268ad0c.
Real PTY invocation of this EXE on synthetic CCB resolved Temp/date/adjacent asset,
prepared successfully in 3.62s and exited 0 with no input sent. Local fixture:
data/reports/automatic_terminal_20261210/. No new Explorer/receiving-PC or
production acceptance is claimed. All ten real sources remained unchanged.

Automatic latest-week selection must be visible, declarative and covered by
tests; filename dates alone cannot certify source freshness. Do not bundle raw
sources or hash attestations. Revert automation defaults/router/assets together
to return to explicit CLI/guided operation. Keep historical plans/ADRs immutable.

## Next step

Engineering acceptance is complete. Receiving-desktop acceptance remains TD-027;
source-owner corrections/calendars/approval and actual FAGL month are documented
in DROP_READINESS and TD-028. Do not waive those gates to make raw samples pass.
