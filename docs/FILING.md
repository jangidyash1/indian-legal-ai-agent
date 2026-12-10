# Filing check: OCR, bookmarks and registry defects (pilot)

Most e-filing defects are mechanical: a scanned page without searchable text, bookmarks that open the wrong page, "Colly" in the index, a prayer without its own bookmark, an index without the prescribed notes. They cost a day when the matter is urgent. This tool catches them before filing.

**Pilot courts:** Delhi High Court and Supreme Court of India.

## The easiest way: in your browser

Open the [web app](https://jangidyash1.github.io/indian-legal-ai-agent/app/), go to **Filing check (PDF)**, choose the final paperbook and the court, and press **Check paperbook**. The PDF is read inside your browser and is never uploaded. You get:

1. **A defect report**: DEFECT (very likely to be objected to), CHECK (needs a look) or OK for each rule, with the pages concerned.
2. **Pages that need OCR**, with a button to **make them searchable in your browser** (English OCR; nothing is uploaded). It uses three open-source libraries loaded from jsDelivr: pdf.js (Apache-2.0), Tesseract.js (Apache-2.0) and pdf-lib (MIT). For Hindi pages or poor scans, use the command-line route below.
3. **Draft bookmarks** that you can edit (one line per document: `Title | first page`), then **Download bookmarked PDF**. The downloaded copy is checked again automatically.

## On your computer (includes OCR)

```bash
pip install pypdf ocrmypdf        # also install Tesseract (and its Hindi pack for Hindi documents)
python -m src.cli prepare --pdf petition.pdf --court DHC
```

`prepare` does the whole sequence on a copy, never on your original:

1. **OCR** any page without searchable text (OCRmyPDF with `--redo-ocr`, which also fixes pages that carry a partial text layer).
2. **Bookmarks**, built on the final pages.
3. **Defect check** of the finished file.

Separate steps are also available: `ocr`, `bookmark` (with `--dry-run` to preview, or `--titles file.txt` to set your own), and `defects`.

### How to OCR without this tool

Any OCR tool that produces a *searchable PDF* works (for example OCRmyPDF, or the "Recognize text" feature of a PDF editor). Do it **before** bookmarking: some tools drop bookmarks when they rewrite a file.

## The bookmark style

Bookmarks follow what registries ask for:

| Rule | Example |
|:--|:--|
| One bookmark per document, in paperbook order | Index, Urgent Application, Notice of Motion, Memo of Parties, Court Fee, Synopsis, List of Dates, Petition, Prayer, Affidavit, Annexures, Applications, Vakalatnama |
| Page range in every title | `Synopsis and List of Dates (pp. 6–7)`, `Court Fee (p. 5)` |
| Prayer separate from the petition | `Prayer (p. 10)` |
| Provision of law in petition and application titles | `Writ Petition under Article 226 of the Constitution of India (pp. 8–9)`, `Application u/s 151 CPC for exemption (p. 14)` |
| Affidavits say what they support | `Affidavit in support of Application u/s 151 CPC for exemption (p. 15)` |
| Annexures by number and contents, never "Colly" | `Annexure P-2: Copy of representation dated 15.01.2024 (p. 13)` |
| Built last, on the final paginated PDF | Rebuild after any page is added, removed or replaced |

Titles come from the paperbook's own **index** where there is one (the tool also works out if the index numbering is offset from the PDF pages), and otherwise from the **headings** at the top of each page. Always review the draft list: the tool cannot know a title the PDF does not contain.

## What the defect checker looks at

| Rule | Courts | Basis |
|:--|:--|:--|
| Every page searchable (OCR) | DHC, SCI | Pending lawyer review |
| Bookmarks present, in order, opening the pages they state | DHC, SCI | Delhi HC registry defect memo, Dec 2026 |
| Page numbers in every bookmark; separate Prayer bookmark | DHC | Delhi HC registry defect memo, Dec 2026 |
| No "Colly" anywhere | DHC | Delhi HC registry defect memo, Dec 2026 |
| Opening index with notes (i)–(ix) | DHC | Practice Direction 201/Rules/DHC dated 15.09.2026 |
| Provision of law in headings | DHC | Delhi HC registry defect memo, Dec 2026 |
| No blanks or placeholders (`pp. __`, `[●]`) | DHC, SCI | Pending lawyer review |
| Annexures in sequence; an affidavit for the petition and each application | DHC, SCI | Pending lawyer review |
| Vakalatnama with counsel's enrolment number | DHC, SCI | Delhi HC registry defect memo, Dec 2026 |
| Officials impleaded by designation; urgent-application undertaking; notice of motion | DHC | Delhi HC registry defect memo, Dec 2026 |
| Listing proforma, synopsis, certificate, impugned order, Advocate-on-Record | SCI | Pending lawyer review |

The rules live in [`data/defect_rules.json`](../data/defect_rules.json) so they can be corrected or extended without touching code. Rules taken from the Delhi High Court defect memo are generalised; no case details are stored.

Every report also prints a **manual checklist** for the court: things the tool cannot see, such as signatures, welfare stamps, the case category on the e-filing dashboard, service on the nominated counsel, and re-swearing affidavits after the text changes.

## Limits

- It reads text and bookmarks only. It cannot see signatures, stamps, or the e-filing dashboard.
- Registries change their requirements. Check the court's current practice directions.
- A clean report is not a guarantee that the registry will raise no defect.

## Supreme Court filing workspace (pilot)

In the web app's **SC filing workspace** tab (or `python -m src.cli workspace draft.docx --save-details details.txt`, then `--details details.txt --out set.docx`):

1. Add the draft. The proceeding, parties, impugned order (date, court, case number), annexures with their descriptions, and applications are read from it.
2. Correct the details (one `key: value` line each).
3. Read the cross-checks: blanks, annexures out of sequence or described as "Colly", annexures in the List of Dates but not the petition (or the reverse), delay without a condonation application (or the reverse), and no certified copy without an exemption application.
4. Download one Word file with the Office Report on Limitation, the Proforma for First Listing, the cover page and the Index (Part I / Part II). Page numbers are left blank for you to fill in after paginating.

Limitation: 90 days for an SLP (60 days after refusal of a certificate), 30 days for a review, none for writ and transfer petitions, from the impugned order, with time spent obtaining the certified copy excluded (s. 12(2), Limitation Act). Holidays are not applied: if the Court is closed on the last day, check its calendar. The layouts are written from the Supreme Court Rules, 2013 and the Court's published forms; compare them with the current forms before filing.

Help wanted: share (anonymised) defect memos from other High Courts and tribunals so the rule set can grow. See [CONTRIBUTING.md](../CONTRIBUTING.md).
