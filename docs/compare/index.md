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
| [Reducto alternatives](alternatives.md) | ReadAnyDoc, Reducto, LlamaParse, Docling, Marker, Unstructured, Azure, Textract, Google Document AI in one table | features and licences; only Reducto measured |

## The one-line version

| | Kind | Licence | Parse price per page | Self-host |
|---|---|---|---|---|
| **ReadAnyDoc** | library, server, MCP | Apache-2.0 | about $0.003-0.005, paid to your model provider | yes |
| Reducto | hosted API | closed | $0.010 list price | enterprise |
| Unsiloed AI | hosted API | closed | $0.005-0.040 by mode | Enterprise plan |
| LlamaParse | hosted API | closed service | see its pricing page | enterprise |
| Docling | library | MIT | free, your hardware | yes |
| Marker | library | GPL-3.0 code, weights with commercial limits | free, your hardware | yes |
| Unstructured | library and hosted API | Apache-2.0 library | free library, paid API | yes |

Prices and licences change: check each project's own site before deciding. Last checked 1 December 2026.

## How we compare

1. Same input files and the same request to each system.
2. The benchmark's own grader, or code. No model judges the output.
3. Per-document results published, with the scripts, so anyone can run them again.
4. If we did not run a tool, we say so and quote its own published numbers as claims.

Method and caveats in full: [Benchmarks](../resources/benchmarks.md).
