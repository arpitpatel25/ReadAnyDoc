---
title: ReadAnyDoc vs Unstructured, open source against open core
description: ReadAnyDoc vs Unstructured. Unstructured's hosted API costs $0.010-0.030 a page; ReadAnyDoc is Apache-2.0 at about $0.003-0.005 a page on your own model account. What each returns, citations, and when Unstructured fits better.
---

# ReadAnyDoc vs Unstructured

**Unstructured's good mode is the paid one.**
The open-source Unstructured library is free, but its vision-model strategy on the hosted API is **$0.030 a page**
and the default "Balanced" strategy **$0.010**. ReadAnyDoc's vision-model reading is the open-source part, at about
**$0.003-0.005 a page** on your own model account.

Last checked: 1 December 2026. Unstructured figures are from [unstructured.io/pricing](https://unstructured.io/pricing). **We have not run
Unstructured on our benchmarks.**

## The short answer

| | ReadAnyDoc | Unstructured |
|---|---|---|
| What it is | library, server and MCP server | open-source library plus a hosted platform |
| Licence | Apache-2.0, everything | Apache-2.0 library; hosted platform closed |
| Hosted price per page | none: you pay your model provider about $0.003-0.005 | Fast $0.002, Balanced $0.010, Best $0.015, Hi-Res $0.020, VLM $0.030 |
| Reads pages with | a vision model you choose, plus local layout and OCR | local models and OCR in the library; vision models on the platform |
| Output | typed blocks, tables, Markdown, form fields | elements with metadata, built for chunking |
| Extraction into your schema with citations | yes, word-level box for every value | not the library's job (it partitions and chunks) |
| Connectors (S3, SharePoint, vector stores) | no | yes, many: this is its strength |
| Reducto-compatible API | yes | no |
| Accuracy on public benchmarks | olmOCR-bench 85.4, OmniDocBench text error 0.050 (measured by us) | not run by us |

## Where Unstructured is the better fit

- **Pipelines, not pages.** Dozens of source and destination connectors, scheduling, chunking strategies.
- **Many file types beyond documents**, including audio and video on the platform.
- **No model provider at all**: the open-source library runs local models on your hardware for free.
- **Speed on clean digital files** with the Fast strategy.

## Where ReadAnyDoc is the better fit

- **Hard pages**: scans, multi-column layouts, dense tables, handwriting, read by a vision model with checks.
- **Typed extraction with a citation for most values** (finance, insurance, legal review).
- **Cost**: vision-quality reading for about a sixth of Unstructured's VLM rate.
- **Evidence**: public, repeatable benchmark results against Reducto.

Many teams can use both: Unstructured to move files, ReadAnyDoc to read the hard ones.

## Questions

**Is Unstructured free?**
The library is free and open source. The hosted API is billed per page ($150 of credit to start).

**Is ReadAnyDoc a replacement for Unstructured?**
For reading documents into Markdown, tables and typed fields, yes. For connectors and ingestion pipelines, no.

**Can I switch from Unstructured's API without rewriting my code?**
Mostly, if your app lets you set the API address. A one-file adapter answers the same partition requests, checked with
Unstructured's own Python client and LangChain's `UnstructuredLoader`. Connectors are not part of it.
[Setup](../guides/integrations.md#apps-that-call-unstructured-flowise-langchain)

## More comparisons

- [ReadAnyDoc vs Reducto](reducto.md) (measured head to head)
- [ReadAnyDoc vs Unsiloed AI](unsiloed.md)
- [ReadAnyDoc vs LlamaParse](llamaparse.md)
- [ReadAnyDoc vs Docling, Marker and MinerU](open-source-parsers.md)
- [ReadAnyDoc vs Mistral OCR](mistral-ocr.md)
- [ReadAnyDoc vs Unstructured](unstructured.md)
- [ReadAnyDoc vs Textract, Azure and Google Document AI](cloud-document-ai.md)
- [ReadAnyDoc vs a plain LLM](plain-llm.md)
- [Unstructured alternatives, open source](unstructured-alternatives.md)
- [All comparisons](index.md)
