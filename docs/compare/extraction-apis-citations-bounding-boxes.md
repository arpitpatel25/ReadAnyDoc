---
title: Document extraction APIs with citations and bounding boxes, compared
description: Which document extraction APIs return a source box for every extracted field. Reducto, LlamaExtract, Extend, LandingAI ADE, Box Extract, Azure Document Intelligence, Textract, LiteParse, Claude's citations and the open-source ReadAnyDoc, with what each returns per its own documentation, and measured box accuracy for the two we ran.
---

# Document extraction APIs with citations and bounding boxes, compared

**A box is only a citation if the value is inside it.**
We checked: on 20 invoices, 94.9% of ReadAnyDoc's boxes contained the cited value and 87.9% of Reducto's did. On
10-Q filings it was 36.6% and 14.9%. Almost every API on this page returns boxes; in the documentation we read, none
says how often they are right.

Last checked: 4 December 2026 (Box Extract and LiteParse added 5 December). "Per its docs" means we read the vendor's documentation that day and did not run it.

## What each one returns

| Tool | Kind | Box for an extracted field | Confidence per field | Source |
|---|---|---|---|---|
| **ReadAnyDoc** | open source (Apache-2.0), your own model key | yes: page and box for most values (70% to 100% by document type), plus the words read | tier (`high` / `low`) and a measured score | measured by us |
| **Reducto** Extract | hosted API | yes: a box for 100% of values in our run | not checked | measured by us |
| **Extend** | hosted platform | yes: citations with page number and polygon points, in page points | yes, per-field confidence scores | per its docs |
| **LlamaExtract** | hosted API | yes when `cite_sources` is on; `advanced_citations` gives "more precise citation bounding boxes" | yes when `confidence_scores` is on | per its docs |
| **LandingAI ADE** | hosted API | "visual grounding": page numbers and coordinates for each chunk | not checked | per its docs |
| **Box Extract** (Extract Agent API) | hosted, inside Box | yes: citations to the text used for each metadata field, with bounding boxes; a field can have several (an end date built from a start date and a duration) | not checked | per Box's release note, March 2026 |
| **Azure Document Intelligence** | cloud service | bounding regions: page number and polygon for each element | not checked today | per its docs |
| **Amazon Textract** | cloud service | `Geometry` with a `BoundingBox` and polygon for each block | not checked today | per its docs |
| **LiteParse** (LlamaIndex) | open source (Apache-2.0), local parser | no fields: x, y, width and height for every text item, plus page screenshots; mapping a value to its box is up to you | none | per its docs |
| **OpenDataLoader PDF** | open source (Apache-2.0), local parser; needs Java 11+ | no fields: a box and type for every element (heading, paragraph, table, image) in its JSON output; mapping a value to its box is up to you | none | per its README |
| **Claude citations** | model API feature | no box: page range and quoted text; not on scans; not together with structured outputs | none | per Anthropic's docs |

Two things the table hides. A box for a *chunk* or *block* is not a box for *your field*: with Textract, Azure
layout output and ADE chunks you still have to map the value you extracted to the block it came from. And a box
existing says nothing about whether it is the right one.

## How often the box is right (the two we ran)

Share of boxes whose PDF words contain the value (digital pages only, so it can be checked by code):

| Test set | ReadAnyDoc | Reducto |
|---|---|---|
| Invoices | **94.9%** | 87.9% |
| Credit agreements | **85.5%** | 78.3% |
| Research papers | **66.0%** | 40.2% |
| 10-Q and 10-K filings | **36.6%** | 14.9% |
| Resumes | **63.1%** | 55.0% |
| Sports results | 89.8% | **96.4%** |

Share of values that get a box at all: Reducto 100% on every set; ReadAnyDoc 89.5% on invoices, 95.4% on credit
agreements, 70.2% on filings. Method and per-document results: [benchmarks](../resources/benchmarks.md).

We have not run this test on Extend, LlamaExtract, ADE, Azure or Textract, so there is no number for them here.
If you are choosing between them, run it yourself: extract 20 documents, and for each field check that the text
under the returned box contains the value. It is a short script (PyMuPDF `page.get_text("text", clip=rect)`).

## Which to pick

- **You need a hosted service with support and an SLA:** Reducto, Extend or LlamaExtract. All three return a box
  per field. Ask each for its box accuracy on your documents.
- **You are already on AWS or Azure and extract fixed forms:** Textract or Azure Document Intelligence; the boxes
  come with the OCR.
- **You already call Claude and page-level is enough:** Claude's own citations.
  [What they return and how to turn one into a box](../use-cases/claude-citations-bounding-boxes.md).
- **You want it on your own machine and your own model key, with the box checked against the page:** ReadAnyDoc.

## Where ReadAnyDoc loses

- **Speed.** 20 to 50 seconds a page. Reducto takes about 4 (our run).
- **Coverage.** It leaves a value without a box rather than guess: 70.2% of values on long filings have one,
  against Reducto's 100%.
- **Dense filings.** 36.6% of boxes right on 10-Q and 10-K filings is better than 14.9% and still poor.
- **No hosted service.** You run it. There is no SLA.

## ReadAnyDoc in one call

```bash
pip install "readanydoc[engine]"
export ANTHROPIC_API_KEY=...
```

```python
import readanydoc
from pydantic import BaseModel

class Invoice(BaseModel):
    invoice_number: str
    total: float

out = readanydoc.extract("invoice.pdf", schema=Invoice)
for c in out.citations["total"]:
    print(c.content, c.confidence, c.bbox)
# £1,575.00 high BoundingBox(page=1, left=0.71, top=0.83, width=0.12, height=0.02)
```

## Related

- [Show where a value came from on the page](../use-cases/show-source-on-page.md)
- [A confidence score for every extracted field](../use-cases/confidence-score-per-field.md)
- [ReadAnyDoc vs Reducto](reducto.md) · [vs Extend](extend.md) · [vs Textract, Azure and Google](cloud-document-ai.md)
