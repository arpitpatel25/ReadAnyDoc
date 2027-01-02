---
title: ReadAnyDoc vs just using Claude, Gemini or GPT to parse documents
description: ReadAnyDoc vs a plain vision LLM. Measured, plain Claude Haiku scores 82.2 on olmOCR-bench and ReadAnyDoc 85.4; layout block types 55.6% against 83.4%; no citations against word-level citations. What a model alone gets you and what it does not.
---

# ReadAnyDoc vs a plain LLM (Claude, Gemini, GPT)

**Your prompt gets you 80%.**
We measured it: plain Claude Haiku scores **82.2** on olmOCR-bench, ahead of Reducto's 80.9. ReadAnyDoc, the same
model with an engine around it, scores **85.4**, and gets block types right **83.4%** of the time against the
model's **55.6%**.

The honest version of this page: for clean pages and a few fields, sending the PDF to a model is fine and cheaper.
ReadAnyDoc exists for what the model alone does not return. Last checked: 1 December 2026.

## Measured: the same model, with and without the engine

| | Plain Claude Haiku | ReadAnyDoc (Haiku + engine) | Reducto |
|---|---|---|---|
| olmOCR-bench, 1,403 pages | 82.2 | **85.4** | 80.9 |
| OmniDocBench text edit distance (lower is better) | 0.081 | **0.050** | 0.095 |
| RD-TableBench, 1,000 tables | 88.20 | 88.84 | 88.85 |
| Layout: block type right (OmniDocBench) | 55.6% | 83.4% | **84.6%** |
| Forms: question paired with its answer (FUNSD) | 71.6% | 77.4% | **78.6%** |
| Invoices: values found (20) | 99.8% | 99.8% | 99.8% |
| Citations back to the page | none | word-level box for most values | yes |
| Price per page | $0.001-0.002 | $0.003-0.005 | $0.010 |
| Seconds per page (median) | 8-28 | 20-50 | 4-6 |

All three columns measured by us on the same pages. You can get the first column from ReadAnyDoc itself:
`mode="model-only"`.

## Other models, as published by OmniDocBench's authors

| Model | Text edit distance (lower) | Table TEDS | Reading-order edit distance (lower) |
|---|---|---|---|
| ReadAnyDoc with Claude Haiku 5.5 (measured by us) | **0.050** | 88.1 | **0.142** |
| Gemini 3 Pro | 0.064 | 89.2 | 0.165 |
| Gemini 3 Flash | 0.066 | **89.3** | 0.172 |
| GPT-5.2 | 0.114 | 83.0 | 0.193 |

On the benchmark's overall score (v1.6), its leaderboard gives Gemini 3 Pro 92.91 and Gemini 3 Flash 92.62; ReadAnyDoc
0.4.9 scored 92.85 when we ran the official evaluation image
([how it was measured](../resources/benchmarks.md#omnidocbench-overall-score)).

The other rows are the benchmark authors' runs, possibly on a different benchmark revision; close scores are not a
ranking. ReadAnyDoc with Gemini or GPT is not measured yet.

## What the model alone does not give you

- **Where it is on the page.** No boxes, so no citations and no way to show a reviewer the source.
- **Block types.** Title, table, footnote, header: wrong almost half the time without a layout model.
- **Long documents.** One call drops rows from long tables; ReadAnyDoc reads page by page, checks row counts and
  re-reads short segments (long reports: 56.4% of table rows found against Reducto's 9.1%).
- **Tables checked against the page**, form fields paired with answers, merged cells.
- **A schema that always validates**, and a warning when a value could not be found.
- **Office files, emails, password-protected PDFs, pages a provider refuses to read.**

## When the plain model is the right call

- A few clean pages, a few fields, a human looks at the result.
- Cost matters more than the last three points: it is a third of the price.
- You need the answer in under 10 seconds.

## Questions

**Why not just use Claude or Gemini directly?**
You can, and for simple documents you should. The engine adds positions, citations, block types, long-document
handling and checks: about 3 points on olmOCR-bench, 28 points on block types.

**Is Gemini better than Claude for document parsing?**
On OmniDocBench's own leaderboard Gemini 3 is close to ReadAnyDoc-with-Haiku on text and slightly ahead on tables.
ReadAnyDoc can use either; only Haiku has been measured through it.

## More comparisons

- [Claude Haiku vs Reducto](claude-vs-reducto.md)
- [ReadAnyDoc vs Reducto](reducto.md) (measured head to head)
- [ReadAnyDoc vs Unsiloed AI](unsiloed.md)
- [ReadAnyDoc vs LlamaParse](llamaparse.md)
- [ReadAnyDoc vs Docling, Marker and MinerU](open-source-parsers.md)
- [ReadAnyDoc vs Mistral OCR](mistral-ocr.md)
- [ReadAnyDoc vs Unstructured](unstructured.md)
- [ReadAnyDoc vs Textract, Azure and Google Document AI](cloud-document-ai.md)
- [ReadAnyDoc vs a plain LLM](plain-llm.md)
- [All comparisons](index.md)
