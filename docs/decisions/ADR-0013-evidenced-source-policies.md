# ADR-0013 - Conditional policies for evidenced source layouts

**Status:** accepted  
**Date:** 2026-12-11  
**Scope:** preparation only; extends ADR-0011 and ADR-0012.

## Context

Actual standalone drops already ask no questions, but zero-hour padding, blank
inactive clock-outs and invoice trailers block otherwise usable source detail.
The user approved Core's four documented departments. Earlier accepted JZ and
FAGL sample evidence supplies contracts that should not be requested again.

## Decision

Add strictly configured, audited conditional policies rather than warning waivers:
active-hour period inference retains all rows; blank clock-out requires every
declared hour to be zero after corrections; content-driven invoice boundaries
require blank detail guards throughout the trailer. Numeric footer sums may be
explicitly enforced. Core's Bill Amount is a diagnostic only: its observed 0.25
difference is recorded without changing amounts or adding billing certification
to an hours-preparation flow.

Core diagnostics use the user-approved four departments and Pay Period End Date.
SSI's received text date establishes MDY and Charge Code aliases CHARGECODE while
preserving raw output labels. JZ's previously reviewed 2026 weekly contract has
route-specific confirmed status; raw/staging remain provisional. FAGL binds the
previously accepted 202611 month only to the identical three-source SHA-256 set;
changed exports need a new explicit period contract.

Reno cross-sheet calendar recombination is not adopted: mixed date encodings,
malformed headers and unresolved nonnumeric hours need a reviewed contract.
Taiwan's incomplete/conflicting dates and missing Dayforce owner attestations
cannot be supplied by inference. These fail clearly without questions.

## Consequences and evidence

Both YAML copies remain identical and embedded in the single EXE. No source is
modified, no date/hour fabricated, no diagnostic filter deletes detail, and
ambiguous variants still fail. Local sample success does not establish receiving
schema or production acceptance. See [source-policy tests](../../tests/test_source_policies.py),
[readiness ledger](../quality/DROP_READINESS.md) and
[EP-0018](../exec-plans/completed/EP-0018-actual-file-drop-completion.md).
