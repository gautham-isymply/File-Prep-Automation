# ZPE Orders manual evidence

The Orders section of `ZPE_MANUAL_LOAD_Process.docx` spans ¶9–190. Paragraph
numbers count `w:p` elements in `word/document.xml` in document order, including
blank and table paragraphs.

| Manual location | Requirement |
|---|---|
| ¶9–20 | Copy detail through the column before Month into YTD. Check allowed labels, use Number for quantity, gross and unit price, and display Order Input Date as m/d/yyyy. |
| ¶33–56 | Compare the stage file's row count and measure sums. Review document/item duplicate groups and their differing attributes and measures. |
| ¶119–156 | Compare detail counts and measure sums for the selected year and review duplicate groups. |
| ¶158–190 | Compare observed category combinations and monthly gross totals by LOB and Profit Center. |

## Exact source values

The lists in `word/media/image1.png` give alternatives for each field.
`media/image1c.png` shows the Orders `ZRegion` heading.

| Field | Values |
|---|---|
| Profit Center | `Deferred Revenue`, `Freight`, `Products`, `Service` |
| Line Of Business | `Deferred Revenue`, `Ent dist`, `Hyperscale`, `Intercompany` |
| SO Type | `External Revenue`, `Intercompany` |
| Company Code | `ZPE BRAZIL`, `ZPE EUROPE`, `ZPE USA` |
| ZRegion | `EMEA`, `NAR` |
| Sales Group | `Def. Rev.`, `GKA`, `Intercompany`, `Other`, `ROW Ent.`, `US Ent.` |

¶159 gives `SRVC-ZPE` as a result-side label for `Service`. The prepared detail
uses `Service`. The exact `External revenue` source alias comes from the local
export and the confirmed canonical spelling, outside the screenshot's list.
