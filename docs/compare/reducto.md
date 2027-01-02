---
title: ReadAnyDoc vs Reducto, measured on the same documents
description: ReadAnyDoc vs Reducto, benchmark by benchmark. olmOCR-bench 85.4 vs 80.9, about $0.003-0.005 a page vs $0.010, and where Reducto still wins (speed, formulas, layout). Open source, Apache-2.0.
---

# ReadAnyDoc vs Reducto

**Reducto costs more and scores lower.**
On olmOCR-bench (1,403 pages, the benchmark's own grader) ReadAnyDoc scores **85.4** against Reducto's **80.9**, at
about **$0.003-0.005 a page** against Reducto's **$0.010** list price.

It is not a clean sweep. Reducto is **4 to 10 times faster** per page and still ahead on formulas and page layout.
Unless a row says otherwise, the numbers below were measured in November 2026 on the same files with the same requests.
Reducto ran on its default settings and its parsing responses name the model as r-1; Reducto updated r-1 on 7 December
2026 and we have not re-run them since. Every per-document
score is public in [`results/`](https://github.com/arpitpatel25/ReadAnyDoc/tree/main/results).

## The short answer

| | ReadAnyDoc | Reducto |
|---|---|---|
| What it is | open-source library, server and MCP server | hosted API |
| Licence | Apache-2.0 | closed |
| Where documents go | your own model account (Claude Haiku 5.5 by default), or a model you host | Reducto's service |
| Parse price per page | $0.003-0.005 ($0.001-0.002 in `model-only` mode) | $0.010 for r-1, the model measured here; Reducto also lists r-1 mini at $0.001, which we have not measured |
| Extract price per page | the same model charges, no extra fee | $0.020 (list price) |
| Seconds per page (median, pages with tables) | 20-50 (8 in `model-only` mode) | 4 |
| Citations for extracted values | most values, word-level boxes | yes |
| Reducto-compatible API | yes: keep the Reducto SDK, change one URL | - |
| Hosted Studio UI | no | yes |
| Support and SLA | community (GitHub) | commercial |

## Parsing: who wins what

| Benchmark | Measure | ReadAnyDoc | Reducto | Ahead |
|---|---|---|---|---|
| [olmOCR-bench](https://github.com/allenai/olmocr), 1,403 pages | official score, % | **85.4** | 80.9 | ReadAnyDoc |
| | multi-column pages | **80.9** | 65.6 | ReadAnyDoc |
| | long tiny text | **94.1** | 84.2 | ReadAnyDoc |
| | old scans | **52.9** | 49.0 | ReadAnyDoc |
| | tables | 89.8 | **92.7** | Reducto |
| [OmniDocBench](https://github.com/opendatalab/OmniDocBench), 1,651 pages | text edit distance (lower is better) | **0.050** | 0.095 | ReadAnyDoc |
| | reading-order edit distance (lower) | **0.142** | 0.161 | ReadAnyDoc |
| | table TEDS, % | 88.1 | 87.9 | level |
| | formula edit distance (lower) | 0.152 | **0.133** | Reducto |
| | layout: block type right, % | 83.4 | **84.6** | Reducto |
| [RD-TableBench](https://huggingface.co/datasets/reducto/rd-tablebench), 1,000 tables (Reducto's own benchmark) | Reducto's table score | 88.84 | 88.85 | level |
| [FUNSD](https://guillaumejaume.github.io/FUNSD/), 199 forms | question/answer links found, % | 77.4 | 78.6 | level (inside the interval) |
| [ParseBench 2](https://github.com/run-llama/ParseBench) (LlamaIndex), 4,317 pages | overall | 85.05 | **85.43** | Reducto (0.4) |
| | text | **89.5** | 81.8 | ReadAnyDoc |
| | tables | **92.7** | 85.1 | ReadAnyDoc |
| | charts (chart reader on) | 78.9 | **89.5** | Reducto |
| | visual grounding | 74.3 | **86.7** | Reducto |
| [WholeDoc Bench](https://www.nutrient.io/benchmarks/parse/) (Nutrient), 480 whole documents, run and published by Nutrient | overall | 55.6 | **59.9** | Reducto (R-1), by 4.3 |
| | text | **83.8** | 81.0 | ReadAnyDoc |
| | tables | **80.5** | 76.4 | ReadAnyDoc |
| | charts | 17.5 | **38.5** | Reducto |
| | position on the page | 67.9 | **76.4** | Reducto |
| | cost per page | **0.49 cents** | about 1.7 cents | ReadAnyDoc |

On Reducto's own table benchmark the two are level: 88.84 against 88.85.

On ParseBench 2, Reducto's 85.43 is the row for its earlier default pipeline (now called legacy) on the [ParseBench leaderboard](https://github.com/run-llama/ParseBench). Since 7 December 2026 Reducto's default model is r-1, and its r-1 row scores 88.30 at 1 cent a page, 3.3 points ahead of ReadAnyDoc (leaderboard as re-scored on 10 December 2026). ReadAnyDoc was run with 0.4.13 and the chart reader on, at about 0.54 cents a page, and submitted to the leaderboard on 6 December 2026. Without the chart reader, charts score 39.5.

## Extraction: who wins what

Values found from each set's answer key, scored by code (no model judges the output).

| Documents | ReadAnyDoc found | Reducto found | Cost per document, ReadAnyDoc / Reducto |
|---|---|---|---|
| Invoices (20: photos, scans, handwriting, 6 currencies) | 99.8% | 99.8% | $0.0045 / $0.027 |
| Long reports, table rows (6) | **56.4%** | 9.1% | $0.44 / $1.02 |
| 10-Q and 10-K filings, 43-82 pages (5) | **79.1%** | 48.9% | $0.34 / $1.24 |
| Research papers (3) | **68.4%** | 49.9% | $0.074 / $0.33 |
| Credit agreements, 97-218 pages (3) | 82.2% | **83.3%** | $0.20 / $2.83 |
| Sports result tables (5) | 99.6% | 97.4% | $0.015 / $0.060 |
| Resumes (7) | 66.5% | **70.9%** | $0.011 / $0.060 |

Long, dense documents are where the gap is: on long reports ReadAnyDoc returns most table rows where Reducto returns
a few. The samples on the long sets are small (3 to 6 documents), and on 10-Q filings ReadAnyDoc's precision is lower
(60.8% against 86.2%) because it writes more values than the answer key holds. Full tables, intervals and method:
[Benchmarks](../resources/benchmarks.md).

## Where Reducto wins

- **Speed.** About 4 seconds a page against 20-50. For an interactive upload that must finish in under 10 seconds,
  use Reducto, or ReadAnyDoc's `model-only` mode (about 8 seconds).
- **Formulas.** Formula edit distance 0.133 against 0.152.
- **Page layout.** Block types right 84.6% against 83.4%; blocks found 67.2% against 64.4%.
- **Tables on olmOCR-bench.** 92.7 against 89.8 (level on the two other table benchmarks).
- **A hosted product.** Studio, support and an SLA. ReadAnyDoc is a library and a server you run.

## What it costs at volume

Parsing only, at the measured per-page cost. Reducto at its $0.010 list price for r-1 (volume discounts are not
public; its smaller r-1 mini model is listed at $0.001 a page and is not measured here).

| Pages a month | Reducto | ReadAnyDoc (default) | ReadAnyDoc `model-only` |
|---|---|---|---|
| 10,000 | $100 | $30-50 | $10-20 |
| 100,000 | $1,000 | $300-500 | $100-200 |
| 1,000,000 | $10,000 | $3,000-5,000 | $1,000-2,000 |

The ReadAnyDoc figures are what Anthropic charges your own account; there is no ReadAnyDoc fee. Scanned pages with
tables and handwritten pages cost more (up to about $0.03 a page on handwriting).

## Switching takes one URL

ReadAnyDoc's server answers the same routes as Reducto's API, so existing Reducto SDK code keeps working:

```bash
pip install "readanydoc[engine]"
export ANTHROPIC_API_KEY=sk-ant-...
readanydoc serve --port 8000
```

```python
from pathlib import Path
from reducto import Reducto

client = Reducto(api_key="anything", base_url="http://localhost:8000")
upload = client.upload(file=Path("report.pdf"))
result = client.parse.run(input=upload.file_id)
```

Step by step: [Switch in one URL](../migrate/from-reducto.md). What behaves differently:
[Differences and limits](../migrate/differences.md).

## Which one should you pick?

- **Pick ReadAnyDoc** if price per page matters, if documents must stay on your own model account or your own
  servers, if your documents are long and dense (filings, reports), or if you do not want a closed service at the
  centre of your pipeline.
- **Pick Reducto** if pages must come back in a few seconds, if your documents are formula-heavy, or if you want a
  hosted product with support and an SLA.

## Questions

**Is ReadAnyDoc a drop-in replacement for Reducto?**
For parse, extract, split, classify and edit, yes: same routes, same response shapes, checked route by route in
[Compatibility](../migrate/compatibility.md). `/pipeline` and the hosted Studio are not available.

**Is ReadAnyDoc free?**
The software is free and open source (Apache-2.0). You pay your model provider for the pages you read, about
$0.003-0.005 a page with the default settings.

**Can I self-host it?**
Yes. `pip install "readanydoc[engine]"` or the [Docker image](../deploy/docker.md). Pages go to the model account you
configure; point it at a self-hosted OpenAI-compatible vision model to keep everything on your own hardware
(accuracy with other models is not measured yet).

**How were the numbers produced?**
Same input files and the same request to both systems. Reducto's answers were collected through its public API on
12-19 November 2026 with default settings and scored with the same code as ReadAnyDoc's, using each benchmark's own
grader. Scripts and per-document results are in the repository; anyone can run them again.

## More comparisons

- [ReadAnyDoc vs Reducto](reducto.md) (measured head to head)
- [ReadAnyDoc vs Unsiloed AI](unsiloed.md)
- [ReadAnyDoc vs LlamaParse](llamaparse.md)
- [ReadAnyDoc vs Docling, Marker and MinerU](open-source-parsers.md)
- [ReadAnyDoc vs Mistral OCR](mistral-ocr.md)
- [ReadAnyDoc vs Unstructured](unstructured.md)
- [ReadAnyDoc vs Textract, Azure and Google Document AI](cloud-document-ai.md)
- [Claude Haiku vs Reducto](claude-vs-reducto.md)
- [ReadAnyDoc vs a plain LLM](plain-llm.md)
- [All comparisons](index.md)
