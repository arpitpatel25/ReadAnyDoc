---
title: "Proof pages: real document types, values boxed on the page"
description: One document per industry (lending, health, insurance, legal) read by ReadAnyDoc, with every extracted value checked by hand, the boxes on the page, the JSON, the cost and the seconds.
---

# Proof pages

One document per industry, read by ReadAnyDoc and checked by hand, value by value. Each page shows the boxes on the
page image, the JSON exactly as returned, what was missed, the cost, the seconds, and where ReadAnyDoc is weaker.

| Industry | Document | Values right | With a box | Cost | Seconds |
|---|---|---|---|---|---|
| [Lending](lending.md) | CFPB sample Loan Estimate | 11 of 11 | 11 | $0.014 | 49 |
| [Health](health.md) | CMS-1500 claim form (test data) | 25 of 26 | 21 | $0.023 | 127 |
| [Insurance](insurance.md) | SF-95 claim for damage and injury (test data) | 10 of 10 | 9 | $0.010 | 57 |
| [Legal](legal.md) | 89-page credit agreement filed with the SEC | 15 of 15 | 13 (one on the wrong clause) | $0.12 | 603 |

Benchmarks across many documents, against Reducto: [BENCHMARKS.md](https://github.com/arpitpatel25/ReadAnyDoc/blob/main/BENCHMARKS.md).
Want your document type here? [Open an issue](https://github.com/arpitpatel25/ReadAnyDoc/issues/new/choose) with a
public sample.
