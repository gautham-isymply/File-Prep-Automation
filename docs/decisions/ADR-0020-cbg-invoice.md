# ADR-0020 One workbook per automatic CBG invoice

**Accepted 2026-12-17.** The operator requested one Excel file with two tabs.
Previously a successful Core run could leave a separate workbook available
even when SSI failed. Neither individual Validation tab gave the combined hours.

## Decision

Automatic paired drops stage both tabular results through the existing engine.
The invoice publisher checks a shared source, week, detail coverage and input
hashes before publishing a single XLSX with Core then Starline SSI. Keep the
two JSON reports for independent review and saved reconciliation. Explicit
component preparation retains its existing Validation tab. This extends
[ADR-0011](ADR-0011-automatic-drop-policy.md) and preserves the approved
[Core selection](ADR-0013-evidenced-source-policies.md).

## Consequences and evidence

Only combined values carry the query measure names on paired drops. The
manual comparison uses all seven named departments. A distinct configured
result is labeled separately. The XLSX is published atomically. JSON files
are still separate writes (TD-012). See [EP-0026](../exec-plans/active/EP-0026-cbg-invoice.md)
and the [comparison](../quality/CBG_QUERY_REVIEW.md).
