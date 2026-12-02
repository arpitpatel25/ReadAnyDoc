---
title: Reducto pricing in 2026, endpoint by endpoint, and the cheaper alternatives
description: Reducto pricing from its own pricing page - r-1 Parse $10 per 1,000 pages, r-1 mini $1, Extract $20, Deep Extract $40, Split $20, Classify $7.50, Edit $60, with $150 free. What a real workload costs, where the bill grows, and cheaper alternatives including an open-source one with measured per-document costs beside Reducto's.
---

# Reducto pricing, and the cheaper alternatives

**Reducto's parse price is $10 per 1,000 pages. The bill is not.**
Parsing is one line. Extract is another $20 per 1,000 pages, Deep Extract $40, Split $20. A pipeline that splits a
packet and extracts fields is paying two or three lines on the same pages.

Everything below is from [reducto.ai/pricing](https://reducto.ai/pricing), read 3 December 2026. We make ReadAnyDoc,
an open-source alternative, so the comparison at the end is a vendor's: the Reducto numbers are Reducto's own, and
ours say how they were measured.

## Reducto's price list (Standard plan, pay as you go)

| Endpoint | Per 1,000 pages | Per page |
|---|---|---|
| r-1 Parse | $10 | $0.010 |
| r-1 mini Parse | $1 | $0.001 |
| Extract | $20 | $0.020 |
| Deep Extract | $40 | $0.040 |
| Split | $20 | $0.020 |
| Deep Split | $40 | $0.040 |
| Classify | $7.50 | $0.0075 |
| Edit (fill forms) | $60, or $15 for pre-filled pages | $0.060 / $0.015 |

- **Free to start:** $150 of usage, no page limit, up to 5 Studio seats.
- **Growth:** custom pricing with volume discounts, a zero-data-retention agreement, a BAA, EU/AU endpoints.
- **Enterprise:** custom pricing; VPC and on-premises deployment, SSO, custom SLA.
- **Migration credits:** up to $5,000 if you move from another document processor.
- Volume discounts are not published. How the lines combine on one document is in Reducto's usage documentation;
  check it for your pipeline before you forecast.

## What a workload costs at list price

| Workload | Pages a month | Lines used | Reducto, a month |
|---|---|---|---|
| Parse PDFs for RAG | 100,000 | r-1 Parse | $1,000 |
| The same on the small model | 100,000 | r-1 mini Parse | $100 |
| Extract fields from invoices | 100,000 | Extract | $2,000 |
| Long filings, hard extraction | 100,000 | Deep Extract | $4,000 |
| Split packets, then extract | 100,000 | Split + Extract | $4,000 |

The $150 of free usage is 15,000 pages of r-1 Parse or 7,500 pages of Extract.

## Where the money goes

- **Extraction, not parsing.** Extract is twice the parse price and Deep Extract four times.
- **Long documents.** A 200-page credit agreement is $4 to extract at list price. Ten thousand of them is $40,000.
- **Doing two things to the same pages.** Split and Extract are separate lines.

## Cheaper alternatives

| Tool | Kind | Parse, per 1,000 pages | Fields in your schema | Runs on your machines |
|---|---|---|---|---|
| Reducto r-1 | hosted API | $10 | $20 per 1,000 pages | Enterprise plan |
| Reducto r-1 mini | hosted API | $1 | same Extract line | Enterprise plan |
| **ReadAnyDoc** | open source, Apache-2.0 | about $3-5, paid to your model provider | no separate fee; measured costs below | yes |
| LlamaParse | hosted API | $1.50 to $37.50 by tier | LlamaExtract, separate | enterprise |
| Extend | hosted platform | $2 Light, $10 Performance | $7 Light, $30 Performance, plus parsing | Enterprise plan (BYOC) |
| Azure Document Intelligence | cloud API | $1.50 Read, $10 Layout | $30 custom extraction | Azure's containers |
| Docling | open source, MIT | free, your hardware | not included | yes |

Other vendors' prices are their public list prices, read 2 December 2026.

**The cheapest way to stay on Reducto** is r-1 mini at $1 per 1,000 pages for easy pages. We have not measured
r-1 mini's accuracy; every Reducto score on this site is r-1.

### What we measured, same documents to both

Cost per document, ReadAnyDoc on Claude Haiku 5.5 (the Anthropic charges on the run) against Reducto at its list
price for Extract:

| Test set | Documents | ReadAnyDoc | Reducto | Answers found, ReadAnyDoc / Reducto |
|---|---|---|---|---|
| Invoices | 20 | $0.0045 | $0.027 | 99.8% / 99.8% |
| Quarterly and annual filings, 43-82 pages | 5 | $0.34 | $1.24 | 79.1% / 48.9% |
| Credit agreements, 97-218 pages | 3 | $0.20 | $2.83 | 82.2% / 83.3% |
| Resumes | 7 | $0.011 | $0.060 | 66.5% / 70.9% |

Small test sets, measured by us; the full table, method and where Reducto is ahead are in
[the benchmarks](../resources/benchmarks.md). ReadAnyDoc is 3.6 to 14 times cheaper per document on these and takes
three to seventeen times longer: 18 seconds against 5 on an invoice, 267 against 16 on a credit agreement.

## When Reducto's price is worth paying

- **Speed.** About 4-5 seconds a page. ReadAnyDoc takes 20-50.
- **Tables.** 92.7 against 89.8 on olmOCR-bench's table tests.
- **A product, not a library:** Studio, support, an SLA, compliance agreements on the paid plans.
- **A one-off job.** The free $150 covers 15,000 pages of parsing, once.

## Questions

**How much does Reducto cost per page?**
$0.010 to parse with r-1, $0.001 with r-1 mini, $0.020 to extract, $0.040 for Deep Extract, on the Standard plan at
list price (3 December 2026).

**Is there a free tier?**
$150 of free usage on the Standard plan, then pay as you go.

**Is there a cheaper alternative to Reducto?**
For parsing: Reducto's own r-1 mini ($1 per 1,000 pages), LlamaParse's lower tiers, or open source (ReadAnyDoc at
about $3-5 in model usage, Docling for free on your hardware). For extraction: ReadAnyDoc has no separate
extraction fee and measured 3.6 to 14 times cheaper per document in our tests.

**Can I switch without rewriting my code?**
ReadAnyDoc's server accepts Reducto's request shapes, so Reducto's SDK works against it by changing the base URL.
[How to switch](../migrate/compatibility.md)

## More

- [ReadAnyDoc vs Reducto, benchmark by benchmark](reducto.md) · [Reducto alternatives](alternatives.md)
- [ReadAnyDoc pricing and licence](../resources/pricing.md) · [A million pages, cheapest](../use-cases/million-pages-cost.md)
- [All comparisons](index.md)
