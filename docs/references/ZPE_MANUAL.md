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

## ZPE Revenue procedure (`Steps for ZPE Revenue file load` & `Preparation of the file`)

The user-provided ZPE Revenue procedure slides define:

- **Pre-load data checks**:
  1. Filter `Billing Doc Date` (Col E) to the current month.
  2. Verify no NULL values in `Profit Center` (Col L) and `Line of Business` (Col AD).
  3. Validate allowed values across `Profit Center`, `Line of Business`, `Sales Order Type` (canonical `External Revenue`, `Intercompany`), `Company` (`ZPE BRAZIL`, `ZPE EUROPE`, `ZPE USA`), `ZBURegion/Territory`, and `Sales Group`.
  4. Review and unhide hidden columns; remove any unwanted extra columns before load.
  5. Escalate any pre-load check failure to Damien Joly and wait for an updated file.
- **File preparation**:
  1. Rewrite Deferred Revenue `Sales Document` (Col C) values (`MTD PY Regular add back USD`, `MTD CM back out`, `MTD PM Regular add back USD`) to `MTD Def. Rev. PY YYYY.MM`, `MTD Def. Rev. CM YYYY.MM`, and `MTD Def. Rev. PM YYYY.MM` using `Billing Doc Date`, keeping `Billing Document` (Col A) unchanged.
  2. Populate `Segment` (Col N) with `'ZPE'`.
  3. Format `Billing Doc Date` (Col E) as `YYYYMMDD`.
  4. Format `Gross Revenue` (Col AH) and `Net Revenue` (Col AI) as Number with 5 decimal places, `-` for negatives, and no thousands separators.
  5. Export as `.csv` (`ZPE Revenue Load`).
