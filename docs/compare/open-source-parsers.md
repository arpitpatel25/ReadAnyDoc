---
title: ReadAnyDoc vs Docling, Marker, MinerU and Unstructured, the open-source document parsers compared
description: ReadAnyDoc vs Docling, Marker, MinerU and Unstructured. Licences, GPU needs, cost, and public benchmark scores (olmOCR-bench ReadAnyDoc 85.4, Marker 76.1, MinerU 75.2; OmniDocBench text error MinerU 0.045, ReadAnyDoc 0.050, Marker 0.157). Which open-source PDF parser to pick.
---

# ReadAnyDoc vs Docling, Marker, MinerU and Unstructured

**Open source. Minus the GPU bill.**
On olmOCR-bench ReadAnyDoc scores **85.4**; the benchmark's authors publish **76.1 for Marker** and **75.2 for
MinerU**. ReadAnyDoc gets there with no GPU: a vision model you already have an account with reads the page, for
about $0.003-0.005.

It does not win everywhere: MinerU's newest model edges it on OmniDocBench text, and the other three cost nothing
per page and need no model provider. Last checked: 2 December 2026 (Unstructured column added 5 December).

## The short answer

| | ReadAnyDoc | Docling | Marker | MinerU | Unstructured |
|---|---|---|---|---|---|
| By | Unmute | IBM / Docling project | Datalab | OpenDataLab | Unstructured |
| Licence | Apache-2.0 | MIT | Apache-2.0 code; model weights free for research, personal use and startups under $5M, paid above | Apache-2.0 with extra terms (commercial licence above 100M users or $20M monthly revenue) | Apache-2.0 library; hosted platform closed |
| Reads pages with | a hosted or self-hosted vision LLM, plus local layout and OCR | local layout, table and OCR models | local models, optional LLM pass | local pipeline or its own 1.2B vision model | local models and OCR in the library; vision models on the platform |
| GPU needed | no | no, faster with one | no for the `fast` mode since 2.2; a GPU for the `balanced` and vision-model modes | recommended for the vision model | no |
| Cost per page | about $0.003-0.005 to your model provider | your hardware | your hardware (Datalab also sells a hosted API) | your hardware | your hardware (hosted platform $0.002-0.030 a page) |
| Documents leave your network | to the model provider you choose, unless you host the model | no | no | no | no (library) |
| Typed extraction with a citation per value | yes | no (positions per element) | no | no | no (it partitions and chunks) |
| Reducto-compatible HTTP API | yes | no | no | no | no |
| GitHub stars | new | 71k | 41k | 85k | 16k |

## Docling vs Marker vs Unstructured: which one?

- **Docling** for layout and tables on your own hardware, MIT licence, no per-page cost.
- **Marker** for fast Markdown from born-digital PDFs (2.2 runs on a CPU); check the model-weight licence above $5M revenue.
- **Unstructured** for pipelines: many file types, chunking, and source and destination connectors. It has no row in the tables below: we have not run it, and the published tables we quote do not include it.
- **ReadAnyDoc** when the pages are hard (scans, dense tables, multi-column) or you need a cited value per field or a Reducto-compatible API, and 20-50 seconds a page is acceptable.

More on the last one: [ReadAnyDoc vs Unstructured](unstructured.md).

## Public benchmark scores

| Benchmark | ReadAnyDoc | Marker | MinerU | Source |
|---|---|---|---|---|
| [olmOCR-bench](https://github.com/allenai/olmocr), overall | **85.4** | 76.1 (1.10.1) | 75.2 (2.5.4) | ours measured by us; Marker and MinerU published by the benchmark's authors |
| olmOCR-bench, tables | **89.8** | 72.9 | 84.9 | same |
| olmOCR-bench, multi-column | **80.9** | 80.0 | 78.2 | same |
| olmOCR-bench, old scans | **52.9** | 33.5 | 33.7 | same |
| olmOCR-bench, headers and footers | 90.3 | 86.6 | **96.6** | same |
| [OmniDocBench](https://github.com/opendatalab/OmniDocBench), text edit distance (lower is better) | 0.050 | 0.157 | **0.045** (MinerU 2.5), 0.036 (2.5-Pro) | ours measured by us; others published by the benchmark's authors |
| OmniDocBench, table TEDS | 88.1 | 65.8 | 87.9 (2.5), **93.4** (2.5-Pro) | same |
| OmniDocBench, reading-order edit distance (lower) | 0.142 | 0.243 | **0.130** | same |

On OmniDocBench's overall score (v1.6), its leaderboard gives the MinerU pipeline 86.47 and Marker 78.44, and models
made for documents reach 97.74. ReadAnyDoc 0.4.9 scored 92.85 when we ran the official evaluation image; it is not on
their leaderboard yet ([how it was measured](../resources/benchmarks.md#omnidocbench-overall-score)).

One board not run by us has both ReadAnyDoc and Docling: [Nutrient's WholeDoc Bench leaderboard](https://www.nutrient.io/benchmarks/parse/) (480 whole documents, run by Nutrient, read 18 December 2026). ReadAnyDoc scores 55.6 overall and Docling 40.0: text 83.8 against 75.5, tables 80.5 against 63.9, reading order 93.4 against 76.7. Docling is ahead on charts (20.2 against 17.5) and runs locally at no cost per page, where ReadAnyDoc costs 0.49 cents. Marker, MinerU and Unstructured are not on that board.

## New in November 2026: Marker 2.2

Marker 2.2 (12 November 2026) is a different tool from the 1.10.1 scored above, and no independent benchmark has
re-run it yet. What Datalab reports, on its own new benchmark
([OmniParseBench](https://huggingface.co/datasets/datalab-to/omni_parse_bench), 838 pages):

| Reported by Datalab | Score | Pages per second |
|---|---|---|
| Marker 2.2 `balanced` (text layer + a vision model for hard pages, GPU) | 88.9 | 2.9 |
| Marker 2.2 `vllm` (vision model on every page, GPU) | 86.7 | 2.5 |
| PaddleOCR-VL 1.5 | 84.4 | 1.1 |
| Marker 2.2 `fast` (runs on a CPU, no model server) | 83.2 | 7.0 |
| Docling | 74.9 | 1.4 |

ReadAnyDoc has not been run on OmniParseBench, so it has no row there, and a vendor's score on its own benchmark is
not comparable with the olmOCR-bench and OmniDocBench rows above. What the release does change in this comparison:
Marker no longer needs a GPU for its fast mode, it is far faster than ReadAnyDoc (pages per second against 20-50
seconds a page), and it ships an agent skill file. If speed on born-digital PDFs is what you need, try Marker 2.2
first.

OmniDocBench is built by OpenDataLab, the team behind MinerU. Docling is not on either leaderboard table we could
quote, and we have not run it ourselves, so it has no row.

## New in December 2026: MinerU 4.3

**MinerU 4.3.0 is two major versions past the one scored above.**
The benchmark authors' numbers in the table are for MinerU 2.5; 4.3.0 came out on 1 December 2026, and no
benchmark we know of has published a score for it yet.

What its release notes say changed
([MinerU 4.3.0](https://github.com/opendatalab/MinerU/releases/tag/mineru-4.3.0-released)):

- **A fast path for born-digital PDFs that falls back per page.** A layout model is used only on pages the fast
  path is unsure about, about 7% of pages in their sample.
- **Tables**: better structure and cell text, text joined across line breaks, bold and italic kept.
- **Small pages** are rendered at a higher resolution before reading.

We have not run 4.3.0. If you compare today, run it yourself on your own pages and treat the MinerU column above
as a floor for the old version, not a verdict on the new one.

## How to read the numbers

- **Measured by us** means we ran it: same files, the benchmark's own grader, per-page results in
  [`results/`](https://github.com/arpitpatel25/ReadAnyDoc/tree/main/results) (the OmniDocBench per-page file there
  is from the 0.4.5 run, 0.073; the 0.050 of the 0.4.8 run is in BENCHMARKS.md and its per-page file is still to be
  added). Only ReadAnyDoc, Reducto and plain Claude Haiku are in that group.
- **Published by the benchmark's authors** means the score comes from the benchmark's own leaderboard, run by its
  authors, possibly on a different tool version or benchmark revision than ours. Close scores are not a ranking.
- Prices are list prices from each vendor's pricing page on the date above. Check them before you decide.

## Where the others are the better fit

- **Nothing may leave your hardware and you have no self-hosted vision model**: Docling, Marker or MinerU.
- **Zero cost per page at very high volume** and you own GPUs: MinerU or Marker.
- **Speed**: local pipelines read a page in about a second on a GPU, and Marker 2.2 reports 7 pages a second on a CPU;
  ReadAnyDoc takes 20-50 seconds a page.
- **Scientific papers with heavy formulas**: MinerU's leaderboard formula scores are high; formulas are ReadAnyDoc's
  weakest area.
- **A plain MIT licence with no thresholds**: Docling.

## Where ReadAnyDoc is the better fit

- **No GPU to buy or run.**
- **Old scans, handwriting, multi-column pages**: the gap on olmOCR-bench old scans is about 19 points.
- **Fields, not just Markdown**: extraction into your schema with a word-level citation for most values.
- **You use Reducto today**: same API, one changed URL.
- **Your app already calls a Docling or MinerU server**: one-file adapters answer the requests those apps make, so they
  need only a new address. Setup for [Docling](../guides/integrations.md#papra-and-deeptutor-apps-that-call-docling)
  and [MinerU](../guides/integrations.md#weknora-and-dify-apps-that-call-mineru).

ReadAnyDoc uses Docling's small open layout model ("heron") on the CPU to find blocks, so this is not either/or.

## Questions

**What is the best open-source PDF parser?**
It depends on the constraint. No GPU and hard pages: ReadAnyDoc. Fully offline: Docling or MinerU. Formula-heavy
papers with a GPU: MinerU.

**Is ReadAnyDoc fully local?**
The engine is; the page reading goes to the vision model you configure. Point it at a self-hosted
OpenAI-compatible vision model to keep everything local (accuracy with other models is not measured yet).

## More comparisons

- [ReadAnyDoc vs Reducto](reducto.md) (measured head to head)
- [ReadAnyDoc vs Unsiloed AI](unsiloed.md)
- [ReadAnyDoc vs LlamaParse](llamaparse.md)
- [ReadAnyDoc vs Docling, Marker and MinerU](open-source-parsers.md)
- [ReadAnyDoc vs Mistral OCR](mistral-ocr.md)
- [ReadAnyDoc vs Unstructured](unstructured.md)
- [ReadAnyDoc vs Textract, Azure and Google Document AI](cloud-document-ai.md)
- [ReadAnyDoc vs a plain LLM](plain-llm.md)
- [All comparisons](index.md)
