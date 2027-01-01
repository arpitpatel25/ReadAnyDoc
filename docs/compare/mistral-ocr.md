---
title: ReadAnyDoc vs Mistral OCR, benchmark scores, price and self-hosting
description: ReadAnyDoc vs Mistral OCR. On olmOCR-bench ReadAnyDoc scores 85.4 and the benchmark's authors publish 72.0 for Mistral OCR; OmniDocBench text error 0.050 against 0.097. Open source against a hosted OCR API, and when Mistral OCR is the better pick.
---

# ReadAnyDoc vs Mistral OCR

**Mistral OCR is fast. It also misses more.**
On olmOCR-bench ReadAnyDoc scores **85.4**; the benchmark's authors publish **72.0** for the Mistral OCR API. On
OmniDocBench the text error is **0.050** against **0.097** as published by that benchmark's authors.

Mistral OCR is the faster and usually cheaper of the two, so the choice is speed and price against accuracy on hard
pages. Last checked: 1 December 2026. **We have not run Mistral OCR ourselves**; its scores are the benchmark authors' and may be from an
older Mistral OCR version than the current one.

## The short answer

| | ReadAnyDoc | Mistral OCR |
|---|---|---|
| What it is | open-source library, server and MCP server | hosted OCR API |
| Licence | Apache-2.0 | closed model |
| Price | about $0.003-0.005 a page to your model provider | per 1,000 pages, see [mistral.ai/pricing](https://mistral.ai/pricing) |
| Self-hosting | yes | for enterprise customers |
| Output | typed blocks, tables, Markdown, form fields, positions | Markdown with images; structured annotations as an option |
| Extraction into your schema with a citation per value | yes | annotations, without word-level citations |
| Reducto-compatible API | yes | no |
| Speed | 20-50 seconds a page (8 in `model-only` mode) | a few seconds or less |

## Public benchmark scores

| Benchmark | ReadAnyDoc (measured by us) | Mistral OCR (published by the benchmark's authors) |
|---|---|---|
| [olmOCR-bench](https://github.com/allenai/olmocr), overall | **85.4** | 72.0 |
| olmOCR-bench, tables | **89.8** | 60.6 |
| olmOCR-bench, old scans | **52.9** | 29.3 |
| olmOCR-bench, multi-column | **80.9** | 71.3 |
| olmOCR-bench, long tiny text | **94.1** | 77.1 |
| olmOCR-bench, headers and footers | 90.3 | **93.6** |
| [OmniDocBench](https://github.com/opendatalab/OmniDocBench), text edit distance (lower is better) | **0.050** | 0.097 |
| OmniDocBench, table TEDS | **88.1** | 76.8 |
| OmniDocBench, reading-order edit distance (lower) | **0.142** | 0.171 |

On OmniDocBench's overall score (v1.6), its leaderboard gives Mistral OCR 85.66. ReadAnyDoc 0.4.9 scored 92.85 when we
ran the benchmark's official evaluation image; it is not on their leaderboard yet
([how it was measured](../resources/benchmarks.md#omnidocbench-overall-score)).

## How to read the numbers

- **Measured by us** means we ran it: same files, the benchmark's own grader, per-page results in
  [`results/`](https://github.com/arpitpatel25/ReadAnyDoc/tree/main/results) (the OmniDocBench per-page file there
  is from the 0.4.5 run, 0.073; the 0.050 of the 0.4.8 run is in BENCHMARKS.md and its per-page file is still to be
  added). Only ReadAnyDoc, Reducto and plain Claude Haiku are in that group.
- **Published by the benchmark's authors** means the score comes from the benchmark's own leaderboard, run by its
  authors, possibly on a different tool version or benchmark revision than ours. Close scores are not a ranking.
- Prices are list prices from each vendor's pricing page on the date above. Check them before you decide.

## Where Mistral OCR is the better fit

- **Speed and throughput**: it is built for high-volume OCR and answers in seconds.
- **Clean documents at very high volume**, where a few points of accuracy matter less than cost and latency.
- **You already run on Mistral** and want one provider.

## Where ReadAnyDoc is the better fit

- **Tables, scans and small print**, where the published gaps are 15 to 29 points.
- **Fields with citations** rather than Markdown.
- **Open source and model choice**: Claude, OpenAI or a model you host.

## Questions

**Is Mistral OCR open source?**
No. It is a hosted, closed model.

**Can I switch from Mistral OCR without rewriting my code?**
Mostly, if your app lets you set Mistral's address. A one-file adapter answers the same upload and OCR requests, checked
with Mistral's Python client and LiteLLM. Images, position blocks and annotations are not returned.
[Setup](../guides/integrations.md#apps-that-call-mistral-ocr-litellm-open-webui)

**Can ReadAnyDoc use a Mistral model?**
Any OpenAI-compatible vision endpoint can be configured. Only Claude Haiku 5.5 has been measured.

## More comparisons

- [ReadAnyDoc vs Reducto](reducto.md) (measured head to head)
- [ReadAnyDoc vs Unsiloed AI](unsiloed.md)
- [ReadAnyDoc vs LlamaParse](llamaparse.md)
- [ReadAnyDoc vs Docling, Marker and MinerU](open-source-parsers.md)
- [ReadAnyDoc vs Mistral OCR](mistral-ocr.md)
- [ReadAnyDoc vs Unstructured](unstructured.md)
- [ReadAnyDoc vs Textract, Azure and Google Document AI](cloud-document-ai.md)
- [ReadAnyDoc vs a plain LLM](plain-llm.md)
- [Mistral OCR alternatives](mistral-ocr-alternatives.md)
- [All comparisons](index.md)
