---
title: ReadAnyDoc compared with Reducto, Unsiloed, LlamaParse, Docling and other document parsers
description: How ReadAnyDoc, the open-source Reducto alternative, compares with Reducto, Unsiloed AI, LlamaParse, Docling, Marker, Unstructured and cloud document AI. Measured numbers where we have them, labelled claims where we do not.
---

# ReadAnyDoc compared, tool by tool

**Everyone is #1 on their own page.**
So each comparison here says which numbers we measured ourselves, which are the other company's own claims, and
where the other tool is the better choice.

| Comparison | What is in it | Status |
|---|---|---|
| [ReadAnyDoc vs Reducto](reducto.md) | every benchmark for both on the same documents, price, speed, how to switch | measured by us, results public |
| [ReadAnyDoc vs Unsiloed AI](unsiloed.md) | prices, licence, self-hosting, what each publishes, why vendor numbers disagree | prices and features checked; accuracy is each vendor's own claim |
| [ReadAnyDoc vs LlamaParse](llamaparse.md) | price by tier, what is included, when LlamaParse fits | prices checked; accuracy not run by us |
| [ReadAnyDoc vs Docling, Marker and MinerU](open-source-parsers.md) | licences, GPU needs, public benchmark scores | ours measured; others published by the benchmarks' authors |
| [ReadAnyDoc vs Mistral OCR](mistral-ocr.md) | public benchmark scores, speed against accuracy | ours measured; Mistral's published by the benchmarks' authors |
| [ReadAnyDoc vs LiteParse](liteparse.md) | speed against accuracy on hard pages; using both | ours measured; LiteParse's reported by its authors |
| [ReadAnyDoc vs Unstructured](unstructured.md) | open source against open core, prices by strategy | prices checked; accuracy not run by us |
| [ReadAnyDoc vs Extend](extend.md) | open source against a hosted platform: parse and extraction prices, what each includes | prices checked 2 Dec; accuracy not run by us |
| [ReadAnyDoc vs Textract, Azure and Google Document AI](cloud-document-ai.md) | per-feature prices, what each returns | prices checked; accuracy not run by us |
| [Claude Haiku vs Reducto](claude-vs-reducto.md) | the bare model against Reducto on the same pages, with ReadAnyDoc as the third column | all three measured by us |
| [ReadAnyDoc vs a plain LLM](plain-llm.md) | the same model with and without the engine; Gemini and GPT from the public leaderboard | plain Claude Haiku measured by us |
| [LlamaParse alternatives](llamaparse-alternatives.md) | seven alternatives with price per page, licence, self-hosting and public scores | each score labelled by source |
| [MCP servers for parsing PDFs](pdf-mcp-servers.md) | Docling MCP, MarkItDown MCP, pdf-mcp, LlamaCloud MCP and ours: scans, citations, cost, install lines | from each project's README; ours measured |
| [Mistral OCR alternatives](mistral-ocr-alternatives.md) | eight alternatives with public benchmark scores, licence, self-hosting | each score labelled by source |
| [AWS Textract alternatives for tables](textract-alternatives.md) | eight alternatives: what tables come back as, table score where one exists, price with tables on | each score labelled by source; cloud services not measured |
| [Azure Document Intelligence alternatives for startups](azure-document-intelligence-alternatives.md) | seven alternatives with Azure's list prices ($1.50 / $10 / $30 per 1,000 pages) beside each one's price, licence and self-hosting | list prices; Azure not measured by us |
| [Extend alternatives](extend-alternatives.md) | seven alternatives priced on parse plus extraction per page, licence, self-hosting, citations | list prices; Extend not measured by us |
| [Chunkr alternatives](chunkr-alternatives.md) | what is left after the hosted API shut down on 15 November 2026: Extend, the AGPL repo, other parsers | licences and list prices; no Chunkr score exists |
| [Unstructured alternatives, open source](unstructured-alternatives.md) | six open-source parsers: licence, GPU needs, cost | each score labelled by source |
| [Extraction APIs with citations and bounding boxes](extraction-apis-citations-bounding-boxes.md) | Reducto, LlamaExtract, Extend, LandingAI ADE, Azure, Textract, Claude citations and ours: what each returns per field, and how often the box is right | two measured by us; the rest from each vendor's docs |
| [Best PDF parsers for RAG](best-pdf-parsers-for-rag.md) | ten parsers picked by what your PDFs look like, with public scores, licence, price per page | each score labelled by who measured it |
| [Reducto pricing and cheaper alternatives](reducto-pricing.md) | Reducto's price list endpoint by endpoint, what workloads cost, cheaper options | Reducto's own pricing page; our costs measured |
| [Reducto alternatives](alternatives.md) | ReadAnyDoc, Reducto, LlamaParse, Docling, Marker, Unstructured, Azure, Textract, Google Document AI in one table | features and licences; only Reducto measured |

## The one-line version

| | Kind | Licence | Parse price per page | Self-host |
|---|---|---|---|---|
| **ReadAnyDoc** | library, server, MCP | Apache-2.0 | about $0.003-0.005, paid to your model provider | yes |
| Reducto | hosted API | closed | $0.010 list price | enterprise |
| Unsiloed AI | hosted API | closed | $0.005-0.040 by mode | Enterprise plan |
| LlamaParse | hosted API | closed service | $0.0015-0.0375 by tier | enterprise |
| Docling | library | MIT | free, your hardware | yes |
| Marker | library | Apache-2.0 code, weights with commercial limits | free, your hardware | yes |
| MinerU | library | Apache-2.0 with extra terms | free, your hardware | yes |
| Mistral OCR | hosted API | closed | per 1,000 pages | enterprise |
| Unstructured | library and hosted API | Apache-2.0 library | free library; API $0.002-0.030 by strategy | yes |
| AWS Textract / Google Document AI | cloud APIs | closed | $0.0015 plain text; $0.010-0.030 with structure (Google) | no |

Prices and licences change: check each project's own site before deciding. Last checked 1 December 2026.

## How we compare

1. Same input files and the same request to each system.
2. The benchmark's own grader, or code. No model judges the output.
3. Per-document results published, with the scripts, so anyone can run them again.
4. If we did not run a tool, we say so and quote its own published numbers as claims.

Method and caveats in full: [Benchmarks](../resources/benchmarks.md).
