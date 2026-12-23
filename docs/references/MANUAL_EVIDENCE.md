# Original manual evidence map / ambiguity register

**2026-12-16 validation review.** The supplied weekly DOCX names seven Core
departments including Powder Coating, Pre-Wire and Busway Plugs. The approved
four-department profile excludes those three. The CCB query uses segment CCB
and dates from 2026-01-01 with no end date. The [post-prep comparisons](../OPERATIONS.md#post-prep-comparisons)
preserve these additional views alongside the configured weekly ones. In the
SGP, GBR, CBG, CCB, Reno and JZ sections, the duplicate query groups by date,
segment, plant, profit center and record source in the loaded data. Only an
external query can establish its result.

## ZPE manual (2026-12-21)

The [ZPE evidence map](ZPE_MANUAL.md) records the exact source labels,
partial Revenue result, paragraph and screenshot locations, and the three
proposed file preparation plans. The source contracts remain unverified.

## Additional inventory manual (2026-12-04)

User-supplied `Help Document - Load Inventory - ECC Extract.docx`, heading
**Extract and Load FAGL_MM_RECON data**, Steps 1–7: three company exports,
two yellow total/subtotal classes, seven retained fields, company tabs with
Year Month/Company Code, stock format `0.00`. DOCX paragraph indices 135–174
and screenshots image34/image35 locate this evidence; no page numbers inferred.
Step 8 and subsequent loading/database instructions are context only, outside
FactoryPrep's scope. The prepared sample's stock data uses General, unlike the
manual; the output follows the manual display without changing amounts.
See [FAGL runbook](../processes/fagl.md) and
[EP-0011 evidence](../exec-plans/active/EP-0011-fagl-workbook-preparation.md).
The existing weekly manual evidence below remains a separate source.

**2026-11-26 direct-source review:** [EP-0007](../exec-plans/active/EP-0007-manual-parsing-corrections.md) records the supplied DOCX hash, reproducible XML paragraph pointers, all ten workflow corrections and newly inspected screenshot discrepancies. Reno source shows DMY/decimal-comma/status cells and a different date window from its output template; three Core image relationships target missing files. These findings supplement the older page-based summary below; they do not certify raw-source parsing.

**Source:** uploaded `FactoryInsights_MANUAL_LOAD_Process.docx`, 39 pages, heading “Factory Insights Manual Load/Process.” This source is **not included in this public-ready code ZIP** because it may contain internal screenshots/data. Page numbers refer to the user-provided document; process summaries below are compact paraphrases. Do not invent source filenames, business keys or destination columns not visible there.

| Manual pages | Process/rules directly visible | Runbook |
|---|---|---|
| 1–2 | Weekly process description; SGP convert DATE to `yyyymmdd`, drop scheduled time columns | [SGP](../processes/sgp.md) |
| 5–9 | GBR DATEIN/DATEOUT DMY→YYYYMMDD; time fractions ×24 for REG/O1/O2 | [GBR](../processes/gbr.md) |
| 12–13 | CBG Core2 data-only `Core` tab and numeric Pay Rate | [Core](../processes/cbg_core.md) |
| 13–16 | CBG SSI header/trailer removal, W/E date processing, delete Shift, numeric BRD | [Starline](../processes/cbg_starline.md) |
| 20–22 | CCB one highlighted 65.8→75.8 correction, four numeric hours columns, Notes removal | [CCB](../processes/ccb.md) |
| 26–27 | Reno: sum employee daily timecards; seven dates Sunday–Saturday; template OT 0 | [Reno](../processes/reno.md) |
| 29–30 | JZ: HC invoice-hours context, five Direct Hours category transfers, Sunday template date | [JZ](../processes/jz.md) |
| 32–35 | Two Dayforce files; auto-refresh on Excel open; exclude CCB Receiving Farmingdale; source reconciliation filters | [Dayforce CCB](../processes/dayforce_ccb.md), [non-CCB](../processes/dayforce_non_ccb.md) |
| 36–39 | Taiwan: dates, nulls, negatives, missing days; earned/paid/OT file; later SAP steps | [Taiwan](../processes/taiwan.md) |

## Ambiguities and misleading artifacts

1. Manual introduction says **Sunday–Saturday**; some later SQL examples instead show dates from Monday through Sunday or other different weeks. CLI follows the introduction. **TD-010**.
2. GBR original hour cells may mix Excel fraction and decimal numeric data; converting `0.5` to `12` without verified cell format can be ambiguous. **TD-004**.
3. CBG Starline screenshots show US-style date strings, while text says choose YMD in wizard, then display `m/d/yyyy`. Current config now uses conservative auto parsing; ambiguous slash dates block until locale is approved. **TD-009**.
4. CCB correction is one highlighted cell; the manual does not give a unique stable row key for automated matching. **TD-005**.
5. JZ raw HC column is mentioned but detailed machine-readable source layout and paid/OT decomposition are not shown. Current staged source is a CLI design assumption, **not** manual instruction. **TD-003**.
6. Dayforce refresh in Excel happens outside the Python CLI; cannot assume fresh data. **TD-007**.
7. Taiwan example CSV is pictured but exact output date encoding and target columns/types are not given. **TD-008**.
8. All SAP DTP names, ADSO deletions/activations and post-load SQL checks belong to **BW processes outside scope**. They provide reconciliation context but are not calls implemented in Python.

The business owner must resolve ambiguities with real sanitized files and approved templates before operational certification. See [EP-0001](../exec-plans/active/EP-0001-source-contract-certification.md).
