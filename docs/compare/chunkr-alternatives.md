---
title: Chunkr alternatives after the hosted API shut down (November 2026)
description: Chunkr's hosted API shut down on 15 November 2026 after the acquisition by Extend. What is left (the AGPL open-source repo), the official path (Extend), and the alternatives compared on licence, price per page and self-hosting: ReadAnyDoc, Reducto, LlamaParse, Docling, Marker, Unstructured.
---

# Chunkr alternatives

**Chunkr's hosted API is gone.**
It shut down on **15 November 2026**: Chunkr is being acquired by Extend, and
[Chunkr's own migration guide](https://docs.chunkr.ai/pages/migrate-to-extend/overview.md) sends hosted users there.
The open-source repository stays up under AGPL-3.0.

If you were on Chunkr, you have three ways to go. We make ReadAnyDoc, one of the options below, so read this as a
vendor's list: the table gives the same facts for every row, ours included. Last checked: 1 December 2026.

## Your three options

| | What it is | Fits when |
|---|---|---|
| **Move to Extend** | the official path; a hosted, closed service with a migration guide from Chunkr's task API | you want a hosted service and the least work |
| **Self-host Chunkr's open-source version** | the same pipeline with open-source models; AGPL-3.0 or a commercial licence | you already run it, and AGPL is acceptable to your legal team |
| **Switch to another parser** | open source or hosted, compared below | licence, price or accuracy matter more than staying close to Chunkr |

Two things to know about the open-source route, both from
[Chunkr's README](https://github.com/lumina-ai-inc/chunkr): it "uses community/open-source models, while the Cloud
API runs proprietary in-house models for higher accuracy", so it is not what you were getting from the hosted API;
and AGPL-3.0 means that if you offer it to others over a network, your changes must be published. The repository's
last push was on 9 September 2026.

## The alternatives

| Tool | Kind | Licence | Parse price per page | Self-host | Extraction with citations |
|---|---|---|---|---|---|
| Chunkr (open source) | server you run | AGPL-3.0 or commercial | your hardware and the LLM you configure | yes | see its docs |
| Extend | hosted API | closed | $0.002-0.010 parse, $0.007-0.030 extract plus parsing (from [extend.ai/pricing](https://www.extend.ai/pricing), 2 Dec 2026; [vs Extend](extend.md)) | enterprise | yes |
| **ReadAnyDoc** | library, server, MCP | Apache-2.0 | about $0.003-0.005, to your model provider | yes | yes, a word-level box for every value |
| Reducto | hosted API | closed | $0.010 (r-1); $0.001 (r-1 mini) | enterprise | yes |
| LlamaParse | hosted API | closed service | $0.0015-0.0375 by tier | enterprise | LlamaExtract |
| Docling | library | MIT | your hardware | yes | no (positions per element) |
| Marker | library | Apache-2.0 code; model weights free under $5M funding or revenue | your hardware | yes | no |
| Unstructured | library and hosted API | Apache-2.0 library | free library; API $0.002-0.030 | yes | no |

Prices are list prices from each vendor's pricing page on the date above. Check them before you decide.

## What we can and cannot say about accuracy

Nobody has published Chunkr on olmOCR-bench or OmniDocBench that we could find, and we have not run it, so there is
no Chunkr score here and no claim that anything beats it. What is measured:

| Benchmark | ReadAnyDoc | Reducto | Source |
|---|---|---|---|
| olmOCR-bench, 1,403 pages | **85.4** | 80.9 | both measured by us, per-page results public |
| OmniDocBench, text edit distance (lower is better) | **0.050** | 0.095 | same |
| RD-TableBench, 1,000 tables | 88.84 | 88.85 | same |

[Method and results](../resources/benchmarks.md).

## If you pick ReadAnyDoc

What maps over from Chunkr:

| Chunkr | ReadAnyDoc |
|---|---|
| Parse task: segments with type, box and content | `readanydoc.parse()`: typed blocks with boxes, Markdown, tables |
| Chunking for RAG | `retrieval.chunking.chunk_mode`: `page`, `block`, `section`, `variable` |
| Extract task: schema in, JSON with citations out | `readanydoc.extract()` with a pydantic class or JSON Schema; a citation for every value |
| Create a task, poll or get a webhook | the HTTP server has jobs and webhooks; the library call simply returns |
| Your own LLM in `models.yaml` | Claude Haiku by default, or any vision model |

```bash
pip install "readanydoc[engine]"
export ANTHROPIC_API_KEY=...
```

```python
import readanydoc

doc = readanydoc.parse("report.pdf", options={"retrieval": {"chunking": {"chunk_mode": "section"}}})
print(doc.markdown)
```

Where it loses: it takes 20-50 seconds a page, there is no hosted service (you run it, with your own model key), and
its HTTP API follows Reducto's shape, not Chunkr's, so your client code changes either way.

## Questions

**Is Chunkr shut down?**
The hosted API is: it stayed live through 14 November 2026 and shut down on 15 November 2026, according to Chunkr's
documentation. The open-source repository remains available.

**Who acquired Chunkr?**
Extend. Chunkr's documentation has a migration guide to Extend's API.

**Can I keep using open-source Chunkr?**
Yes, under AGPL-3.0 or a commercial licence. It uses open-source models, not the hosted API's own models.

**What is the closest open-source alternative to Chunkr with a permissive licence?**
For parse and extract with citations under Apache-2.0: ReadAnyDoc. For parsing only, fully local, under MIT: Docling.

## More comparisons

- [ReadAnyDoc vs Reducto](reducto.md) (measured head to head)
- [Reducto alternatives compared](alternatives.md)
- [LlamaParse alternatives compared](llamaparse-alternatives.md)
- [ReadAnyDoc vs Docling, Marker and MinerU](open-source-parsers.md)
- [All comparisons](index.md)
