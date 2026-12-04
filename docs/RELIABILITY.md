# Reliability and recovery

**Reviewed:** 2026-12-04. Implemented behavior: read-only sources, error-gated
candidate output, strict warning gate, source hashes and diagnostic provenance,
and conservative single-file detection. A temporary sibling is published only
when preparation passes. Handled failures produce reports once a safe run context
exists; startup config/detection/manifest/path failures may have no JSON report.

FAGL has an all-company gate, source/reference/manifest hash rechecks and protected
path checks. Fresh publication refuses an existing target; `--overwrite` allows
replacement on success. Generic single-file commands do not provide the same
fresh-target/concurrency guarantees. See the [FAGL contract](processes/fagl.md).

## Failure matrix

| Failure | Effect | Action |
|---|---|---|
| Missing/invalid source | FAILED report when handled in orchestrator; no new workbook | Inspect source issue and declared file/sheet |
| Startup config/detection/manifest/unsafe path | Exit 2 before a safe report may exist | Inspect terminal error; fix explicit mapping/path |
| Generic reference header mismatch | No new output | Obtain correct receiving headers |
| FAGL same-period sheet/row/value/type mismatch or failed summary controls | No company workbook is published | Review raw exports, period assertion and prepared comparison file |
| Warning (regular) | Output may be prepared with warnings | Review report; consider strict mode |
| Warning (strict) | FAILED; no new output | Resolve warning or document reviewed exception |
| Failed run with existing output | Prior workbook remains and is flagged stale | Use run status, never file existence, to authorize handoff |
| Batch partial failure | Other jobs continue; exit 2 | Inspect each separate report |
| Dayforce refresh evidence absent/mismatched | ERROR blocks output | Refresh externally; supply reviewed attestation matching source hash |
| Dayforce matching attestation | Parser accepts evidence, cannot prove freshness | Source owner remains responsible for the assertion |
| FAGL output already exists | Block unless overwrite requested; concurrent fresh target survives | Choose a fresh path or explicitly permit successful replacement |

## Remaining limitations

Output and report are separate writes, not an atomic bundle. Concurrent generic
runs can collide. Hashes establish byte identity, not business truth, attestation
validity or a signed audit. Row provenance exists but is not a complete derived-row
ledger. Destination types are not generally schema-validated; FAGL compares a
specific prepared reference rather than a reusable receiving-schema descriptor.
No automatic retries, central run history, report redaction/retention, encrypted
storage or representative large-file performance characterization is implemented.
Excel external queries/macros are never executed. Current source is not a verified
new standalone EXE build or receiving-PC deployment.

See [report contract](quality/REPORT_CONTRACT.md),
[plans](exec-plans/index.md) and [debt](exec-plans/tech-debt-tracker.md), especially
TD-001/007/012/013/014. Do not classify already implemented source hashes or
required Dayforce attestations as future work.
