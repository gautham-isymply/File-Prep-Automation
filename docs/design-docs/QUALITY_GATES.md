# Validation and output gates

**Reviewed:** 2026-12-07. Canonical operational policy for all eleven profiles.
Business mappings live in each [process contract](../processes/index.md).
Default change: [ADR-0008](../decisions/ADR-0008-fail-closed-defaults.md).

## Acceptance policy

| Severity | Default / --strict / API strict=True | Explicit --allow-warnings / API strict=False |
|---|---|---|
| ERROR | FAILED, no candidate, exit 2 | FAILED, no candidate, exit 2 |
| WARNING | FAILED, no candidate, exit 2 | Candidate or validation result permitted; review required |
| INFO | Recorded only | Recorded only |

`--allow-warnings` records INFO `WARNINGS_ALLOWED`. Successfully parsed generic
and FAGL reports include `diagnostics.quality_policy.warnings_block`. The exception
does not correct a mapping, certify a source, attest refresh or waive any ERROR.
Missing weekly scope, missing reconciliation fields, provisional JZ schema,
unconfirmed Core filters, unresolved CCB review values, continuity gaps and sum
mismatches therefore block by default. Filters affect diagnostic totals; only
declared row-removal rules remove rows. Missing metrics remain absent, never zero.

`VALIDATED` creates a report only. `PREPARED` means a candidate was published;
neither status certifies a receiving system or business approval. Require the
current report/status and source provenance when handing off; file existence alone
is insufficient. Prior outputs survive failures and are flagged
`PREVIOUS_OUTPUT_REMAINS` where a safe report context exists.

## Ordered boundaries and failure cases

| Boundary | Implemented gate | Failure/report behavior |
|---|---|---|
| YAML/profile | Unique string keys, known instruction keys, typed consumed structures, required source/output contracts and supported semantic checks | Invalid config fails before source parsing; startup may have no report |
| Detection/sheet/header | Configured filename regexes require compatible headers/processor layout; overlapping/conflicting names and workflows need explicit selection | Interactive drops ask workflow/sheet; other commands require flags. Unknown Dayforce names stay ambiguous. Startup resolution may have no report |
| Tabular cells | Required transforms/check columns; nonblank data without a header blocks; dates/numbers/errors/nulls/negatives checked | ERROR blocks even with warnings allowed |
| Corrections | Same-profile fixes, existing match keys, exactly one row, expected old value, valid replacement; duplicate checks run after edits | Unused/wrong-profile corrections block; Reno corrections are unsupported and block |
| Diagnostic sums | All selected values valid and finite; declared sum checks require numeric fields | Missing metric fields warn; invalid/nonfinite sums error |
| Reference | Generic: single-sheet nonblank, distinct headers, column set/order; FAGL: exact ordered tabs/rows/values/types | Generic may reorder equal column sets; neither establishes receiving acceptance |
| Paths | Candidate/report cannot alias declared sources, references, overrides or profile; batch protects all jobs' declared inputs and manifest | Unsafe report raises before writes; unsafe generic output gets FAILED report when safe |
| Candidate | Fresh target by default; explicit overwrite required for replacement; unique sibling staging; inputs rehashed before success | Failed write/change/concurrent fresh target preserves prior target; staging removed |
| Report | Separate atomic single-file replacement | Write failure propagates; report and candidate are not an atomic pair |
| Batch | Whole manifest/config/path preflight before jobs; nonempty typed jobs; unique outputs/reports | Preflight error runs no jobs. Runtime failures continue; any failure exits 2 |
| Drop | Fresh folder per source, same preparation gate, sequential files | Files fail independently; any failure exits 2; detection may fail before folder/report |
| Reconcile | Expected successful warning-free profiles; consistent explicit issue counts; literal confirmed/scoped booleans; matching week; valid hashes/attestations; finite nonnegative totals/counts | Incomplete, duplicate-key or changing evidence blocks and preserves prior combined audit |

Generic order: profile → safe paths → source/evidence read → selected processor →
corrections → duplicates/manual reviews/sums/continuity/metrics → reference →
severity gate → staging → input hash recheck → publication → report. Early ERRORs
can still allow parsing for diagnostics, but never publication. FAGL uses its
three-company manifest and all-company gate; see [FAGL](../processes/fagl.md).

## Explicit operating choices

Batch warning exceptions require **both** command `--allow-warnings` and job
`strict: false`; either omitted means warnings block. Job `overwrite: true` is a
separate choice. Relative batch paths resolve from the working directory;
FAGL source paths resolve beside its manifest. Dates require exact quoted
`YYYY-MM-DD` text in batch and CLI, with Saturday enforced during validation.

Source workbooks stay read-only. XLSX strings beginning `=` remain literal output
text. External refresh/macros are never executed. JZ Paid/OT mappings and missing
hours are never inferred. Generic formula reads use stored cached values; this
does not establish formula correctness or freshness.

## Verification and limits

[Boundary tests](../../tests/test_fail_closed.py) exercise these gates;
[test strategy](../quality/TEST_STRATEGY.md) links processor coverage. Synthetic
coverage is bounded evidence, not proof of every possible file. Real sanitized
fixtures and receiving contracts remain open in EP-0001. Concurrent explicit
overwrites/report writes need external serialization; there is no cross-file
transaction, signed attestation, report retention policy or input lock. A failed
report write can leave a published candidate without a current report: do not
consume it. See [reliability](../RELIABILITY.md) and
[report contract](../quality/REPORT_CONTRACT.md).
