---
title: Claude Haiku vs Reducto for document parsing, measured
description: Claude Haiku vs Reducto on the same pages. Plain Claude Haiku scores 82.2 on olmOCR-bench against Reducto's 80.9 at about a fifth of the price, and loses on layout (55.6% vs 84.6%), forms, citations and speed. ReadAnyDoc, open source, puts an engine around the same Haiku and scores 85.4 with layout 83.4% and a box for every value.
---

# Claude Haiku vs Reducto for document parsing

**Plain Claude Haiku out-reads Reducto.**
On olmOCR-bench (1,403 pages) a bare Claude Haiku 5.5 call scores **82.2** and Reducto **80.9**, at about a fifth of
the price. Reducto wins back everything around the text: layout, forms, citations and speed.

We ran both on the same pages, plus ReadAnyDoc (open source, the same Haiku model with an engine around it): ReadAnyDoc
scores **85.4** on olmOCR-bench and keeps most of Reducto's layout (83.4% against 84.6%) at $0.003-0.005 a page.
Last checked: 1 December 2026.

## The short answer

| You need | Use |
|---|---|
| Clean text and tables from a few pages, cheapest | Claude Haiku on its own |
| Citations, block types, forms, answers in 5 seconds, a hosted product with an SLA | Reducto |
| Reducto's features at Claude's kind of price, open source, your own key | [ReadAnyDoc](reducto.md) |

## Measured on the same pages

| | Claude Haiku alone | Reducto | ReadAnyDoc (Haiku + engine) |
|---|---|---|---|
| olmOCR-bench, 1,403 pages | 82.2 | 80.9 | **85.4** |
| OmniDocBench text edit distance (lower is better) | 0.081 | 0.095 | **0.050** |
| RD-TableBench, 1,000 tables | 88.20 | **88.85** | 88.84 |
| Layout: block type right (OmniDocBench) | 55.6% | **84.6%** | 83.4% |
| Forms: question paired with its answer (FUNSD) | 71.6% | **78.6%** | 77.4% |
| Invoices: values found (20) | 99.8% | 99.8% | 99.8% |
| Citations back to the page | none | yes | word-level box for every value |
| Price per page | **$0.001-0.002** | $0.010 | $0.003-0.005 |
| Seconds per page (median) | 8-28 | **4-6** | 20-50 |

All three columns were measured by us; method and scores are in
[the benchmark write-up](../resources/benchmarks.md). Reducto's cheaper `r-1 mini` tier ($0.001 a page) was not measured.
Only Haiku 5.5 was tested; Sonnet and Opus cost more per page and are not in this table.

## Where Claude alone wins

- **Reading text.** Ahead of Reducto on both text benchmarks.
- **Price.** $1-2 per thousand pages against $10.
- **Nothing to adopt.** One API call, no new vendor, no SDK.

## Where Reducto wins

- **Layout.** Claude alone names the block type (title, table, footnote, header) right 55.6% of the time. Reducto: 84.6%.
- **Citations.** Claude returns no positions, so you cannot show a reviewer where a value came from.
- **Forms.** 78.6% against 71.6% on pairing a question with its answer.
- **Speed.** 4-6 seconds a page against 8-28.
- **Long documents.** A single model call drops rows from long tables; a pipeline reads page by page.
- **A company behind it.** A hosted product with support and an SLA.

## The middle path: the same Claude model with an engine

ReadAnyDoc is what you would end up building around Claude: a layout model for positions and block types, page-by-page
reading, tables checked against the page, a schema that always validates, and a citation for every value. Same Haiku
model, your own key, Apache-2.0.

```bash
pip install "readanydoc[engine]"
export ANTHROPIC_API_KEY=...
```

```python
import readanydoc

doc = readanydoc.parse("report.pdf")                       # Haiku + engine
plain = readanydoc.parse("report.pdf", mode="model-only")  # Haiku alone, the first column above
print(doc.markdown)
```

Where it loses: it is the slowest of the three (20-50 seconds a page), it is a library you run, not a hosted service,
and Reducto is slightly ahead on layout and forms.

## Questions

**Is Claude better than Reducto at parsing PDFs?**
At reading the text, yes on our tests: 82.2 against 80.9 on olmOCR-bench, 0.081 against 0.095 edit distance on
OmniDocBench. At layout, forms, citations and speed, Reducto is better.

**Is Claude cheaper than Reducto?**
Yes. A page through Claude Haiku costs about $0.001-0.002; Reducto's standard parse is $0.010. Through ReadAnyDoc
the same model costs $0.003-0.005 a page because every page is read with more context and checked.

**Can I get citations from Claude alone?**
Not positions on the page. You need a layout model or an engine for that; see
[how to show where a value came from](../use-cases/show-source-on-page.md).

**What about Claude's built-in PDF support?**
It is the "Claude alone" column: good text, no boxes, no block types, no check that a long table kept all its rows.

## More comparisons

- [ReadAnyDoc vs Reducto](reducto.md) (measured head to head)
- [ReadAnyDoc vs a plain LLM](plain-llm.md) (Gemini and GPT too)
- [Reducto alternatives compared](alternatives.md)
- [All comparisons](index.md)
