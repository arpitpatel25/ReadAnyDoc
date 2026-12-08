---
title: Use cases
description: What people parse and extract with ReadAnyDoc, with a working schema for each.
---

# Use cases

Each page has a complete, working example.

| | |
|---|---|
| [Extract data from invoices](invoices.md) | Turn PDF and scanned invoices into typed data (vendor, invoice number, dates, line items, totals) with a citation for every value, in Python, using Claude Haiku or any model. |
| [Extract transactions from bank statements](bank-statements.md) | Parse bank statement PDFs into a list of transactions (date, description, amount, balance) with citations, using an open-source Reducto alternative. |
| [Extract data from purchase orders, packing lists and bills of lading](purchase-orders.md) | Read scanned or digital purchase orders, packing lists and bills of lading into parties, numbers, dates, line items, weights and ports, with citations. |
| [Extract data from receipts](receipts.md) | Read photos and scans of receipts into merchant, date, items, tax and total with citations, using Claude Haiku and an open-source parser. |
| [Extract data from tax forms (W-2, W-9, 1099)](tax-forms.md) | Pull fields and checkboxes from US tax forms such as the W-2, W-9 and 1099, scanned or fillable, with word-level citations. |
| [Extract tables from PDFs](tables-from-pdf.md) | Convert tables in PDFs and scans to HTML, Markdown or structured rows, including merged cells and tables that span pages, with Python. |
| [Convert PDF to Markdown for RAG and LLMs](pdf-to-markdown.md) | Turn PDFs, scans and Office files into clean Markdown with headings, lists and tables, ready for chunking, RAG and LLM context. |
| [OCR for scanned documents and handwriting](scanned-documents.md) | Read scanned PDFs, faxes, old typewritten pages and handwriting into text and data with a vision model plus local OCR checks. |
| [Extract clauses and terms from contracts](contracts.md) | Pull parties, dates, terms and clauses out of long contracts and agreements (PDF or Word) into structured data with citations. |

## Fix a specific problem

Step-by-step guides. Each one works without ReadAnyDoc first, then shows the short way with it.

| | |
|---|---|
| [RAG gives wrong answers on scanned PDFs](rag-scanned-pdf-wrong-answers.md) | A ten-line check for pages with no text, then three fixes: OCR, a vision parser, and refusing low-confidence text. |
| [Tables come out garbled in LangChain](langchain-garbled-tables.md) | Why text loaders flatten tables, and three fixes with working Python, cheapest first. |
| [Scanned invoices to JSON in Python](scanned-invoices-to-json.md) | Fields and line items from scanned invoices as JSON, with a check that the totals add up. |
| [Bank statements to JSON with Claude](bank-statements-to-json.md) | Every transaction row, with a reconcile function that catches a missing or misread row. |
| [Claude skips table rows in long PDFs](claude-misses-table-rows.md) | Why rows go missing without an error, a tested check that names the page that lost them, and reading long tables in parts. |
| [Check extracted numbers before you save them](check-extracted-numbers.md) | Four checks that catch a wrong number an LLM pulled from a PDF. |
| [A confidence score for every extracted field](confidence-score-per-field.md) | Where a per-field score can come from, what it measures, and Python that sends only the doubtful fields to a person. |
| [Borderless tables into rows and columns](borderless-tables.md) | Why extractors return nothing on tables without lines, a tested pdfplumber function, and where it breaks. |
| [Claude citations give the page, not the box](claude-citations-bounding-boxes.md) | What Claude's citations return for PDFs, a tested function that turns one into a bounding box, and a box with every field. |
| [Show where a value came from on the page](show-source-on-page.md) | Draw the source box for an extracted value on the page image. |
| [Clean text from multi-column research papers](multi-column-papers.md) | Why two-column PDFs come out scrambled, a PyMuPDF function that reads columns in order, and when to use a layout-aware parser. |
| [Split a PDF packet into separate documents](split-pdf-packet.md) | Why page-count and bookmark splitting fail on scans, a rule-based splitter in Python, and a model that returns page ranges with a confidence. |
| [The cheapest way to process a million pages](million-pages-cost.md) | What a million pages costs with each kind of tool, and where the money goes. |
| [Self-hosted document AI for HIPAA data](self-hosted-hipaa.md) | What "self-hosted" really means when a model API reads the page, and how to set it up. |

See them on real pages: [Real documents, end to end](../examples/real-documents.md).

> If ReadAnyDoc saved you time, a [star on GitHub](https://github.com/arpitpatel25/ReadAnyDoc) helps other developers find it.
