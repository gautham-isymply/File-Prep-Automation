# ZPE manual evidence and comparison rules

Reviewed 2026-12-21. The weekly manual calls all three files **ZPE**.
[Revenue](../processes/zpe_revenue.md) and [Orders](../processes/zpe_orders.md)
have local preparation workflows.
[Backlog](../exec-plans/active/EP-0029-zpe-backlog.md) is proposed.
The Monday or Tuesday cadence does not define a reporting period.

## Source and locators

`ZPE_MANUAL_LOAD_Process.docx`, SHA-256
`79b2081038019081c8f92a5c9ba93bad40859961eb8ae46c4492525e144e825c`.
Paragraph numbers count all `w:p` elements in `word/document.xml` in document
order from 1, including blank and table paragraphs. Image paths are relative
to the DOCX archive root. Both `media/` and `word/media/` exist and reuse names.

| Section | Preparation | Counts, duplicates and comparisons |
|---|---|---|
| Orders | ¶9–20, ¶15 region and values | ¶33–56, 64–66, 119–140, 142–190 |
| Backlog | ¶199–208, ¶204 values | ¶216–246, 253–275, 279–327, 337–375 |
| Revenue | ¶380–409, ¶386 values, ¶405 example | ¶417–480, 485–493, 498–535 |
| Backlog month end | ¶547–585, `media/image13.png` through `media/image19.png` | ¶586–588 previous versus current amount |

## Exact source values

Transcription of **word/media/image1.png**. Each row lists alternatives for
one field. The two side-by-side lists do not specify valid combinations.

| Screenshot label | Exact strings in display order | Manual evidence |
|---|---|---|
| Profit Center | `Deferred Revenue`, `Freight`, `Products`, `Service` | Required, no NULL |
| Line of Business | `Deferred Revenue`, `Ent dist`, `Hyperscale`, `Intercompany` | LOB, required, no NULL |
| Sales Order Type | `External Revenue`, `Intercompany` | Validate values |
| Company | `ZPE BRAZIL`, `ZPE EUROPE`, `ZPE USA` | Prose calls it Company Code |
| ZBURegion/Territory | `EMEA`, `NAR` | Also shown as `ZRegion` in Orders, `media/image1c.png` |
| Sales Group | `Def. Rev.`, `GKA`, `Intercompany`, `Other`, `ROW Ent.`, `US Ent.` | Screenshot only at pre-check |

The prose alternates between Center and Centre. Confirm the actual headers,
especially Company versus Company Code and region versus territory. Do not
bind two possible columns to one field or assume codes are names.

## Revenue result screenshot

**word/media/image16.png**, ¶454, says “partial result”. These are its 23
visible rows, in order. They illustrate result values only. The column order
is `ZBPRFTCTR`, `ZBLOB`, `ZBUREGION`, `COMPANY`, `ZSOTYPE`, `ZBRMRKTYP`.
The accompanying text mentions Plant. There is no Plant column in this image.

| Profit center | LOB | Region | Company | Order type | Market type |
|---|---|---|---|---|---|
| DEFER REV | Defer Rev | EMEA | EUR | External Revenue | Def. Rev. |
| DEFER REV | Defer Rev | NAR | BRZ | External Revenue | Def. Rev. |
| DEFER REV | Defer Rev | NAR | USA | External Revenue | Def. Rev. |
| FREIGHT | Ent Dist | EMEA | EUR | External Revenue | ROW Ent. |
| FREIGHT | Ent Dist | NAR | USA | External Revenue | ROW Ent. |
| FREIGHT | Ent Dist | NAR | USA | External Revenue | US Ent. |
| FREIGHT | Hyperscale | EMEA | EUR | External Revenue | GKA |
| FREIGHT | Hyperscale | NAR | USA | External Revenue | GKA |
| FREIGHT | Intercompany | EMEA | EUR | Intercompany | Intercompany |
| PRODUCTS | Ent Dist | EMEA | EUR | External Revenue | ROW Ent. |
| PRODUCTS | Ent Dist | NAR | BRZ | External Revenue | ROW Ent. |
| PRODUCTS | Ent Dist | NAR | USA | External Revenue | ROW Ent. |
| PRODUCTS | Ent Dist | NAR | USA | External Revenue | US Ent. |
| PRODUCTS | Hyperscale | EMEA | EUR | External Revenue | GKA |
| PRODUCTS | Hyperscale | NAR | BRZ | External Revenue | ROW Ent. |
| PRODUCTS | Hyperscale | NAR | USA | External Revenue | GKA |
| PRODUCTS | Intercompany | EMEA | EUR | Intercompany | Intercompany |
| SRVC-ZPE | Ent Dist | EMEA | EUR | External Revenue | ROW Ent. |
| SRVC-ZPE | Ent Dist | NAR | BRZ | External Revenue | ROW Ent. |
| SRVC-ZPE | Ent Dist | NAR | USA | External Revenue | ROW Ent. |
| SRVC-ZPE | Ent Dist | NAR | USA | External Revenue | US Ent. |
| SRVC-ZPE | Hyperscale | NAR | BRZ | External Revenue | ROW Ent. |
| SRVC-ZPE | Hyperscale | NAR | USA | External Revenue | GKA |

Orders ¶159 explicitly says `Service` becomes `SRVC-ZPE`. Keep that as a
result-side comparison. No evidence authorizes replacing source labels,
inferring every mapping from these rows, or requiring every combination to
occur. For example, `Ent dist` and `Ent Dist` differ.

## Backlog month-end export order

¶553–567 lists 38 fields. Each has the prefix `/BIC/`. Read left to right
within each row. This sequence identifies export fields only. The template
column mapping still needs verification.

| Positions | Field names |
|---|---|
| 1–5 | `ZBSAPITEM`, `ZBKLGYYMM`, `ZBKLGDATE`, `ZBSCHDLIN`, `ZBDOCNUM` |
| 6–10 | `ZBCSITERE`, `ZBSOITEM`, `ZBKLGSIND`, `ZSEGMENT`, `ZBORDKEY` |
| 11–15 | `ZBKLGIND`, `ZBCPRJTDT`, `ZBCRECDT`, `ZBPLANT`, `ZBPRFTCTR` |
| 16–20 | `ZBSAPITMK`, `ZBSAPSHCK`, `ZBRSHPNAM`, `ZBSAPSLCK`, `ZBRSLDNAM` |
| 21–25 | `ZBCCUSTPO`, `ZBLINSTUS`, `ZBLNCAREG`, `ZBEXT_IND`, `ZBLOB` |
| 26–30 | `ZSEGTYPE`, `ZBRENUNAM`, `ZBRENUNUM`, `ZBRMRKTYP`, `ZLKIDBKLG` |
| 31–35 | `ZBUM_SAP`, `ZBRUNPRUS`, `ZBKLGQTY`, `ZBBLAMTUS`, `ZBTOBILUS` |
| 36–38 | `ZBCUR_SAP`, `ZBORDUNID`, `ZBBKLHLRE` |

## Proposed comparison policy for all three plans

- Compare raw field values before any normalizer or text cleanup. Match whole
  strings including case, spaces and punctuation. Test every literal above,
  blanks, nulls, extra spaces, changes of case, missing periods, substrings
  and result codes in a source column. Report expected set, observed value,
  count and source coordinates. A valid subset passes. An unused allowed
  value is no defect.
- A confirmed pre-check failure blocks publication and prompts a corrected
  source from the business contact per the manual. Treat blank or unknown
  values in the four required fields as errors under the proposed policy.
  Report exact discrepancies for mapped region and Sales Group separately
  as informational until their required status is confirmed. Never silently
  expand the list, correct a value or drop a row. Keep incomplete external
  checks visible without making them preparation failures.
- For each count, amount or grouped control, record source hash, sheet,
  period, scope, included and excluded counts, metric, group key, expected,
  actual and signed difference (actual minus expected). Compare integer
  counts and finite decimal sums exactly, without float tolerances. Preserve
  source precision. Serialize exact decimal values as strings in JSON.
  Do not treat a missing group as zero. Compare sets in both directions.
- Independently compute expectations from source cells, then reopen the
  temporary candidate before publication. Verify ordered headers, every
  row, types or serialized fields, documented transformations and totals.
  Equal totals cannot excuse swapped rows or offsetting changes. Block any
  unexplained difference. Validation alone reports the projected values
  and leaves saved-file verification pending.
- External checks require independently supplied results for the same scope
  and approved field mappings. Report `not checked` with the missing input
  until available. With comparable evidence show `match` or `mismatch`,
  missing/extra keys and exact differences. Keep external mismatches visible
  for investigation and withhold acceptance. No queries or system actions.
- Duplicate review starts with the exact key and original row numbers. Compare
  all remaining non-measure fields first. Conflicts require a corrected file.
  For equal attributes the manual proposes keeping one identical measure
  vector or summing differing vectors into one row. Show the proposed impact
  only where measures are confirmed. Hold unresolved groups for review.
  Never change the original or automatically apply a merge. Recheck counts,
  totals and duplicate groups on the reviewed replacement.
- On first receipt, log each difference as manual locator, actual header or
  cell, impact, owner decision and regression fixture. Keep real inputs and
  raw results private. Approve any revised contract separately for each file.
  The screenshots supply no fixed monetary or quantity targets.
