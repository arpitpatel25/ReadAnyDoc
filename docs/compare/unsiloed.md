---
title: ReadAnyDoc vs Unsiloed AI, open source against a hosted parser
description: ReadAnyDoc vs Unsiloed AI. Prices per page, licence, self-hosting, and what each one publishes on olmOCR-bench (Unsiloed reports 88.0, ReadAnyDoc measured 85.4). Includes why vendor numbers for Reducto disagree (66.0 against 80.9).
---

# ReadAnyDoc vs Unsiloed AI

**Everyone is #1 on their own page.**
Unsiloed publishes Reducto at **66.0** on olmOCR-bench. We ran Reducto on the same benchmark and measured **80.9**.
Same benchmark, same vendor, 15 points apart: that is why this page separates what we measured from what each company
says about itself.

Last checked: 1 December 2026. Unsiloed's figures are from its own [pricing](https://www.unsiloed.ai/pricing) and
[comparison](https://www.unsiloed.ai/unsiloed-vs-reducto) pages. **We have not run Unsiloed ourselves**, so its
accuracy numbers below are Unsiloed's claims, not our measurements.

## The short answer

| | ReadAnyDoc | Unsiloed AI |
|---|---|---|
| What it is | open-source library, server and MCP server | hosted API with a dashboard |
| Licence | Apache-2.0, source on GitHub | closed |
| Parse price per page | about $0.003-0.005 ($0.001-0.002 in `model-only` mode), paid to your model provider | $0.005 (Fast), $0.015 (Agentic Lite), $0.040 (Agentic Pro) |
| Extract price per page | the same model charges, no extra fee (a 20-invoice test cost $0.0045 a document) | $0.040 (Agentic Lite), $0.100 (Agentic Pro) |
| Free allowance | unlimited: it is your software | 2,000 credits (400 pages on Parse Fast, 133 on Agentic Lite) |
| Run it on your own servers | yes, on every install | Enterprise plan only (VPC, on-premises, air-gapped) |
| Zero data retention, HIPAA BAA | your infrastructure, your model account and its terms | Growth plan and up (custom pricing) |
| olmOCR-bench, as published by each | 85.4, measured by us, per-page results public | 88.0, reported by Unsiloed |
| Can you check the number | yes: [scripts and per-document results](https://github.com/arpitpatel25/ReadAnyDoc/tree/main/results) are in the repository | the benchmark is public; the system is closed |
| Charts and spreadsheets | chart data extraction as an option (`enhance.advanced_chart_agent`), spreadsheets read natively; neither measured on a public benchmark yet | its own chart and spreadsheet benchmarks, where it reports large leads |
| Citations | word-level boxes for every extracted value | word-level boxes on every parse |
| Reducto-compatible API | yes | no |
| Seconds per page | 20-50 (8 in `model-only` mode) | not published |

## Why the Reducto numbers disagree

| olmOCR-bench | Reducto, as measured by ReadAnyDoc | Reducto, as published by Unsiloed |
|---|---|---|
| Overall | 80.9 | 66.0 |
| Multi-column | 65.6 | 68.2 |
| Tables | 92.7 | 81.4 |
| Headers and footers | 90.1 | 17.4 |

The settings differ: we called Reducto's public API with its default settings on 12-19 November 2026 (r-1); Unsiloed
says it ran Reducto "with its agentic mode on". Neither number is necessarily wrong. But a 73-point gap on headers
and footers shows how much a vendor's choice of settings decides the result. Treat every vendor table as a claim,
this one included, until you can run it. Ours can be run: `readanydoc bench` and the scripts in
[`research/benchmarks/`](https://github.com/arpitpatel25/ReadAnyDoc/tree/main/research/benchmarks).

## Where Unsiloed is ahead

- **Its published olmOCR-bench score is higher**: 88.0 against our measured 85.4.
- **Charts and spreadsheets, on its own tests.** Unsiloed publishes a chart benchmark (58 charts it made) and a
  spreadsheet-structure test. ReadAnyDoc extracts chart data and reads spreadsheets natively, but has not been
  measured on either test.
- **A hosted product.** Dashboard, support, SLAs and compliance paperwork on the paid plans. ReadAnyDoc is software
  you run.
- **Speed is probably better.** Unsiloed does not publish seconds per page; ReadAnyDoc's default mode takes 20-50.

## Where ReadAnyDoc is ahead

- **Price.** About a third of Unsiloed's Agentic Lite parse price, and extraction with no per-page fee on top.
- **It is open.** Apache-2.0 source, no account, no sales call for self-hosting or data residency.
- **Evidence you can check.** Every benchmark page we scored is in the repository, with the scripts.
- **You choose the model.** Claude Haiku 5.5 by default; any Claude, OpenAI or self-hosted OpenAI-compatible vision
  model (accuracy with other models is not measured yet).

## What it costs at volume

Parsing only. Unsiloed at its Standard pay-as-you-go prices (volume discounts are custom).

| Pages a month | Unsiloed Fast | Unsiloed Agentic Lite | Unsiloed Agentic Pro | ReadAnyDoc (default) |
|---|---|---|---|---|
| 10,000 | $50 | $150 | $400 | $30-50 |
| 100,000 | $500 | $1,500 | $4,000 | $300-500 |
| 1,000,000 | $5,000 | $15,000 | $40,000 | $3,000-5,000 |

We do not know which Unsiloed mode produced its 88.0, so compare prices with the mode you would actually use.

## Which one should you pick?

- **Pick ReadAnyDoc** if you want open source, your own servers or model account without an enterprise contract,
  the lowest cost per page, or numbers you can reproduce.
- **Pick Unsiloed** if you want a hosted dashboard with support, compliance paperwork from a vendor, or chart
  digitising that has been benchmarked.

## Questions

**Is ReadAnyDoc more accurate than Unsiloed?**
Nobody has shown that either way. On olmOCR-bench Unsiloed reports 88.0 for itself and we measured 85.4 for
ReadAnyDoc. We have not run Unsiloed, and Unsiloed has not published a run of ReadAnyDoc.

**Is Unsiloed open source?**
No. It is a hosted API; on-premises deployment is on its Enterprise plan.

**Is there a free, self-hosted alternative to Unsiloed?**
ReadAnyDoc: `pip install "readanydoc[engine]"`, Apache-2.0. You pay only your model provider, about $0.003-0.005 a page.

**How does ReadAnyDoc compare with Reducto?**
That one we measured in full: [ReadAnyDoc vs Reducto](reducto.md).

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
