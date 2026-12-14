# EP-0018 — Complete unattended processing for supplied source files

**State:** complete (engineering/sample evidence; remaining source blockers tracked)  
**Updated:** 2026-12-11  
**Linked debt:** TD-003/004/009/018/019/021/022/024/027/028  
**Owner:** unassigned

## Objective

Test actual sources with the single EXE alone and closed stdin, add evidenced
profile rules needed for successful unattended preparation, rebuild and repeat
the exact drops. Preserve all source bytes and block genuine unresolved data.

## Baseline and scope

New EXE embeds settings and asks no default questions. Current real files still
fail period/null/footer/provisional gates. No BW/DTP/ADSO/email/PBI or invented
hours/dates. Existing uncommitted changes and historical plans remain intact.

## Current repository facts

- SGP Sunday 2026-11-29 has 49 zero/blank-hour rows; all nonzero hours are Nov23–28.
- GBR blank DATEOUT rows122/332 have REG/O1/O2 all exactly zero.
- SSI detail ends at BRD=Totals; trailer W/E Date/charge/hour columns are blank.
  Charge Code and CHARGECODE are equivalent names; preserve the raw output label.
- Core footer contains only numeric Bill Amount. Record its monetary control as diagnostics and
  reject source detail after that boundary; do not use fixed invoice row numbers.
- User explicitly approved Core scope: BUSWAY FITTINGS, BUSWAY STRAIGHTS, BWP,
  SMALL PARTS ASSEMBLY. Add those diagnostic filters; output retains other rows.
- The earlier accepted FAGL 202611 report has exactly the same three source hashes
  as current exports. Bind month to that exact source set; never apply it to others.
- Reviewed JZ 2026 weekly matrix has an explicit user-designated template/calendar;
  provisional unknown raw/staging routes must retain their separate gate.
- Reno source has Saturday–Friday headers, mixed text-date encodings and missing
  later sheets. Check actual date coverage before any calendar-week combination.
- Taiwan source still has inconsistent/incomplete windows; no config may invent days.

## Unknowns and human decisions

Core four-department scope approved in this chat on 2026-12-11. Numeric changes
and warning opt-outs are not authorized to force success. Dayforce real files and
owner evidence are still absent. Source/destination certification stays separate.

## Milestones / Progress

- [x] M1 — inspect dates/zero-hour rows/footer structure; baseline actual EXE tests.
- [x] M2 — guarded config primitives and mirrored settings; focused regressions.
- [x] M3 — actual source preparation and independent saved-output verification.
- [x] M4 — full checks, single EXE rebuild, no-stdin actual re-tests, docs/log/debt.

## Step-by-step design

1. Add guarded inactive-row policies: exclude zero-only padding from period
   inference while retaining all output rows; retain blank clock-out only when
   every configured hour field parses to zero, including after corrections.
2. Add content-driven table-end rules with strict trailer guards and numeric
   footer diagnostics (optional explicit sum checks). Apply the same bounds to period inference and transformation.
3. Configure approved Core filters/period, SSI alias preserving raw headers and
   trailers, and a confirmed supported JZ weekly contract without relaxing raw routes.
4. Add exact-source-set FAGL period bindings using existing 202611 provenance;
   changed/unknown sources still need explicit month and cannot reuse stale policy.
5. Investigate Reno unique contiguous date-header interpretation and cross-sheet
   calendar coverage. Only sum actual dated cells; ambiguity/missing data still fails.
6. Run actual EXE cases independently with only source arguments, closed stdin
   and only EXE in cwd. Capture logs/reports and input hashes before/after.

## Verification and acceptance

Negative tests cover nonzero/invalid hours with missing clock-out, all-inactive
periods, later detail after trailer, incorrect totals, alias/output preservation,
changed FAGL source fingerprints, and unsupported JZ route status. Synthetic
Reno tests must prove no missing dates or duplicate observations are invented.
Run uv pytest, docs checker, Ruff; build and standalone smoke; repeat actual files.
Report prepared cases separately from genuine blocked inputs and missing Dayforce.

## Evidence / execution log

Initial EXE baseline: CBG and GBR fail their documented footer/null gates without
prompts. Complete baseline logs: data/reports/other_exe_20261211/baseline/.
scripts/test_actual_exe.py is the reproducible no-stdin standalone harness.

## Decisions

Policies are conditional and audited, never global null/period-warning waivers.
Prior confirmed workbook provenance can select a month only for identical sources.
Core approval affects diagnostic scope; reconciliation filters do not remove rows.

## Risks / rollback

Overbroad footer/zero rules could omit evidence: require source-field guards,
trailer guards and tests; keep output rows/blanks unchanged. Mirror both profile
copies, preserve old EXE evidence and revert a rule and its implementation together.

## Next step

Completed supported config changes, regressions, build and actual output verification.
Remaining Reno/Taiwan/CCB/Dayforce evidence stays in TD-028/018/007 and readiness.


2026-12-11 decisions/evidence: Core Bill Amount control differs from detail by
0.25. This is not an existing hours gate: check_sum=false records the discrepancy
without correcting amounts or certifying billing. Sum enforcement remains an
explicit tested option. Config audit now validates Core415/SSI8, GBR587, SGP348,
JZ5 with no warnings. Reno later sheets do not establish a safe replacement:
MDY wk34/wk35 would need calendar recombination, wk32/33 are noncontiguous and
Aug18 contains a nonnumeric hours observation. No status-zero or cross-sheet
calendar contract is approved, so existing missing-Saturday failures remain.
Taiwan needs complete-week source evidence; real Dayforce exports are absent.


## Final acceptance evidence

924 passed/3 skipped; Ruff and docs PASS (78 Markdown,11 mirrored profiles).
Standard single-EXE build and extended standalone smoke PASS. Release18075580
bytes, SHA-256460ce510f8440fafed4c051e069bc1a43524832685efe7070adb030365b58227.
Actual standalone no-stdin harness: eight drops/all ten sources, zero prompts,
all hashes unchanged. Core415+SSI8, GBR587, SGP348, JZ5, FAGL25722 rows prepare
with no warnings/errors. CCB0.54 arithmetic mismatch, Reno missing Saturday and
Taiwan incomplete/multiweek source fail with exact causes; no failed candidate.
Dayforce absent, not claimed tested on real data. Independent252943 saved cells
PASS, including231525 FAGL header/data values/types/formats. Local evidence:
data/reports/other_exe_20261211/final/verification.json and
saved_output_verification.json. scripts/test_actual_exe.py and
scripts/verify_actual_outputs.py reproduce the checks. No production/destination
acceptance or invented corrections. See execution log/readiness for counts/limits.
