---
title: Mistral OCR alternatives in 2026, with public benchmark scores and prices
description: Mistral OCR alternatives compared on public benchmark scores, price, licence and self-hosting: ReadAnyDoc, PaddleOCR-VL, MinerU, Docling, Marker, Reducto, LlamaParse and the cloud OCR services. Which to pick for tables, scans and self-hosting.
---

# Mistral OCR alternatives

**Mistral OCR scores 72.0 on the test built to break OCR.**
That is its olmOCR-bench score as published by the benchmark's authors, with tables at 60.6 and old scans at 29.3.
If those are your documents, these are the alternatives, each with a public score where one exists.

We make ReadAnyDoc, one of the tools on this list, so read it the way you would read any vendor's list: the table
gives the same facts for every row, ours included, and says where each number comes from. Last checked: 8 December 2026.

## At a glance

| Tool | Kind | Licence | Self-host | olmOCR-bench | OmniDocBench text error (lower is better) | Source of the scores |
|---|---|---|---|---|---|---|
| Mistral OCR | hosted API | closed | enterprise | 72.0 | 0.097 | the benchmarks' authors |
| **ReadAnyDoc** | library, server, MCP | Apache-2.0 | yes | 85.4 | 0.050 | measured by us; olmOCR-bench per-page results public |
| PaddleOCR-VL | local vision model (0.9B) | Apache-2.0 | yes | 80.0 | 0.040 (0.033 for 1.6) | the benchmarks' authors |
| MinerU | library + its own 1.2B model | Apache-2.0 with extra terms | yes | 75.2 | 0.045 (0.036 for 2.5-Pro) | the benchmarks' authors |
| Marker | library | Apache-2.0 code; weights free under $5M funding or revenue | yes | 76.1 | 0.157 | the benchmarks' authors |
| Docling | library | MIT | yes | not published | not published | - |
| Reducto | hosted API | closed | enterprise | 80.9 | 0.095 | measured by us |
| LlamaParse | hosted API | closed service | enterprise | not published | not published | - |
| AWS Textract, Azure Document Intelligence, Google Document AI | cloud APIs | closed | no (Azure has containers) | not published | not published | - |

Scores from different sources are not a ranking: tool versions and benchmark revisions differ. Both benchmarks are
public: [olmOCR-bench](https://github.com/allenai/olmocr), [OmniDocBench](https://github.com/opendatalab/OmniDocBench).

## 1. ReadAnyDoc: best for hard pages without a GPU

Open source. A vision model you already have an account with (Claude Haiku 5.5 by default) reads each page, and an
engine adds positions, table checks and a citation for most extracted values. About $0.003-0.005 a page.
On olmOCR-bench: tables 89.8, old scans 52.9, long tiny text 94.1.
On [ParseBench 2](https://github.com/run-llama/ParseBench), LlamaIndex's public benchmark (4,317 pages, their
scorer): 85.05 overall, next to Reducto's 85.43 (r-1: 88.30); our row is waiting for their re-score.
**Weak spots:** 20-50 seconds a page, so far slower than Mistral OCR; behind on formulas.
[ReadAnyDoc vs Mistral OCR](mistral-ocr.md)

## 2. PaddleOCR-VL: best small local model

A 0.9B vision model you run yourself, at or near the top of OmniDocBench and 80.0 on olmOCR-bench.
**Weak spots:** you need a GPU and the serving stack; no typed extraction or citations.

## 3. MinerU: best local option for scientific papers

Strong formulas and tables on OmniDocBench, a benchmark built by the same team.
**Weak spots:** wants a GPU; 75.2 on olmOCR-bench with old scans at 33.7.

## 4. Docling and Marker: best free local converters

Docling (MIT) runs without a GPU and is the usual open default. Marker is fast PDF-to-Markdown.
**Weak spots:** hard scans and handwriting; Marker's model weights need a paid licence above $5M in funding or revenue.
[Open-source parsers compared](open-source-parsers.md)

## 5. Reducto and LlamaParse: best hosted products

Both are hosted APIs with support. Reducto is fast (about 4 seconds a page) at $0.010 a page; LlamaParse runs from
$0.0015 to $0.0375 a page by tier.
**Weak spots:** closed, per-page billing. [vs Reducto](reducto.md) · [vs LlamaParse](llamaparse.md)

## 6. Cloud OCR: best for plain text at huge volume

Textract and Google's Enterprise Document OCR are $0.0015 a page for text. Structure costs more ($0.010-0.030 a page
on Google). [ReadAnyDoc vs cloud document AI](cloud-document-ai.md)

## How to test a switch

1. Take 50 of your own worst documents, not a public sample.
2. Run them through two candidates with default settings.
3. Check the three things that break downstream work: tables, reading order on multi-column pages, text from scans.
4. Compare cost for your real monthly volume, then decide.

## Questions

**What is the best alternative to Mistral OCR?**
For accuracy on tables and scans without running a GPU: ReadAnyDoc. For a model you host yourself: PaddleOCR-VL or
MinerU. For speed with a hosted product: Reducto.

**Is there an open-source alternative to Mistral OCR?**
Yes: ReadAnyDoc (Apache-2.0), PaddleOCR-VL (Apache-2.0), Docling (MIT), MinerU and Marker.

**Can I switch from Mistral OCR without rewriting my code?**
Mostly, if your app lets you set Mistral's address. A one-file adapter answers the same upload and OCR requests, checked
with Mistral's Python client and LiteLLM. Images, position blocks and annotations are not returned.
[Setup](../guides/integrations.md#apps-that-call-mistral-ocr-litellm-open-webui)

**Is Mistral OCR accurate on tables?**
The olmOCR-bench authors publish 60.6 for it on tables and OmniDocBench's authors a table TEDS of 76.8. ReadAnyDoc
measures 89.8 and 88.1 on the same two.

## More comparisons

- [ReadAnyDoc vs Mistral OCR](mistral-ocr.md)
- [LlamaParse alternatives](llamaparse-alternatives.md)
- [All comparisons](index.md)
