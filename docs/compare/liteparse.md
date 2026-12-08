---
title: ReadAnyDoc vs LiteParse, speed against accuracy on hard pages
description: ReadAnyDoc vs LiteParse (LlamaIndex's open-source local parser). LiteParse reads about 28 pages a second on CPU with no model bill; on olmOCR-bench its authors report 60.9 with its optional models, and ReadAnyDoc scores 85.4 in our run. Both Apache-2.0. When each is the right pick.
---

# ReadAnyDoc vs LiteParse

**LiteParse reads 28 pages a second. ReadAnyDoc takes 20 seconds for one.**
That is the trade. On olmOCR-bench LiteParse's authors report **60.9** with its optional OCR models and **45.7**
with the default Tesseract setup; ReadAnyDoc scores **85.4** in our own run of the same benchmark.

Both are open source under Apache-2.0. LiteParse is built to be fast and light and to run with no model bill.
ReadAnyDoc reads every page with a vision model, so it costs money and time and gets more of the hard pages right.
Last checked: 3 December 2026. **We have not run LiteParse ourselves**; its numbers are from its README, which cites
the OCRia-nano-1 technical report.

## The short answer

| | ReadAnyDoc | LiteParse |
|---|---|---|
| Made by | Unmute | LlamaIndex |
| Licence | Apache-2.0 | Apache-2.0 |
| How it reads a page | a vision model (Claude Haiku 5.5 by default) plus a local layout model and OCR | PDFium text extraction, then OCR only where needed (Tesseract, or its own 8.1M-parameter OCRia-nano-1 models) |
| Needs a model API key | yes | no |
| Cost per page | about $0.003-0.005 to your model provider | none beyond your own CPU |
| Speed | 20-50 seconds a page (8 in `model-only` mode) | 27.8 pages a second on a 16-vCPU machine with OCRia-nano-1 (their report) |
| Runs fully offline | no, unless you point it at a model you host | yes |
| Languages | Python, HTTP server, MCP server | Rust, Node.js, Python, browser (WASM), CLI |
| Output | typed blocks, tables, Markdown, form fields, positions | Markdown, JSON and text with bounding boxes, page screenshots |
| Extraction into your schema with a citation per value | yes | no, parsing only |
| Reducto-compatible API | yes | no |

## Benchmark scores

| Benchmark | ReadAnyDoc (measured by us) | LiteParse + OCRia-nano-1 (reported by its authors) | LiteParse default, Tesseract (reported by its authors) |
|---|---|---|---|
| [olmOCR-bench](https://github.com/allenai/olmocr), overall | **85.4** | 60.9 | 45.7 |

That is the one benchmark both sides have a number for. LiteParse also reports ParseBench-2 (59.2), OmniParseBench
(74.8) and ParseBench-1 (52.7) with OCRia-nano-1; we have not run those, so there is nothing to put next to them.

## How to read the numbers

- **Measured by us** means we ran it: the benchmark's 1,403 pages, its own grader, per-page results in
  [`results/`](https://github.com/arpitpatel25/ReadAnyDoc/tree/main/results).
- **Reported by its authors** means the score is from [LiteParse's README](https://github.com/run-llama/liteparse)
  on the date above, run on their machine, possibly on a different benchmark revision than ours. A 25-point gap is
  not noise, but it is not a head-to-head either.
- LiteParse's own README says the same thing in its words: for dense tables, multi-column layouts, charts,
  handwriting and scans it points users to a heavier parser.

## Where LiteParse is the better fit

- **Volume and speed.** Millions of clean, born-digital pages, where 2 to 5 milliseconds of text extraction a page
  beats any model call.
- **No model bill and no data leaving the machine**, with nothing to configure.
- **A first pass.** Its complexity check tells you cheaply which documents need OCR or a heavier parser, so you can
  route only those onward.
- **Node.js, Rust or the browser.** ReadAnyDoc is Python and HTTP only.

## Where ReadAnyDoc is the better fit

- **Hard pages**: scans, dense tables, multi-column layouts, small print, handwriting.
- **Fields, not just text**: values in your own schema, each with the page and box it was read from.
- **Replacing Reducto** without changing your client code.

## Use both

They are not rivals so much as two stages. Run LiteParse on everything, keep its output for the documents it
handles, and send the ones its complexity check flags to a vision-model parser. You pay the model only for the
pages that need it.

## Questions

**Is LiteParse the same as LlamaParse?**
No. LiteParse is LlamaIndex's open-source local parser. LlamaParse is its hosted, paid service. See
[ReadAnyDoc vs LlamaParse](llamaparse.md).

**Does LiteParse use an LLM?**
No. Its default path uses no machine-learning model at all, and its optional OCRia-nano-1 models are small CPU
models, not a language model.

**Which is cheaper at a million pages?**
LiteParse: your own CPU time. ReadAnyDoc would be about $4,500 in model usage. See
[the cost of a million pages](../use-cases/million-pages-cost.md).

## More comparisons

- [ReadAnyDoc vs Reducto](reducto.md) (measured head to head)
- [ReadAnyDoc vs LlamaParse](llamaparse.md)
- [ReadAnyDoc vs Docling, Marker and MinerU](open-source-parsers.md)
- [ReadAnyDoc vs Unstructured](unstructured.md)
- [ReadAnyDoc vs a plain LLM](plain-llm.md)
- [All comparisons](index.md)
