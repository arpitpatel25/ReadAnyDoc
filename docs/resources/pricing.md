---
title: ReadAnyDoc pricing and license
description: ReadAnyDoc pricing and license. ReadAnyDoc is free, open-source software under the Apache-2.0 license; there is no subscription and no per-page fee. You pay only your model provider, about $0.003-0.005 a page with the default settings.
---

# ReadAnyDoc pricing and license

**ReadAnyDoc is free. There is no plan to buy.**
It is open-source software under the **Apache-2.0** license. There is no subscription, no per-page fee, no seat
price and no paid tier. The only cost is what your own model provider charges for the pages it reads: about
**$0.003-0.005 a page** with the default settings.

ReadAnyDoc is the Python library and server at [github.com/arpitpatel25/ReadAnyDoc](https://github.com/arpitpatel25/ReadAnyDoc)
(`pip install readanydoc`), built by Unmute. It is not AnyDoc, OCR for AnyDoc, Read AI or ReadMe; those are other
products with their own pricing.

## What you pay

| | Price |
|---|---|
| ReadAnyDoc library, server and MCP server | $0 |
| Licence fee, subscription, seats | none |
| Parsing, default `engine` mode | about $0.003-0.005 a page, paid to your model provider |
| Parsing, `model-only` mode | about $0.001-0.002 a page |
| Extraction into your schema | the same model charges, no extra fee: a 20-invoice test cost $0.0045 a document |
| Handwritten pages and scanned pages with tables | more, up to about $0.03 a page on handwriting |
| Local layout model and OCR | free, they run on your CPU |
| Hosting | your own machine or server |

Costs are the Anthropic charges measured on public benchmarks with the default model, Claude Haiku 5.5. Every result
reports what its own calls cost, so you can check on your documents. Another model changes the price: you pay that
provider's rate.

## At volume

| Pages a month | Default mode | `model-only` mode | For comparison, Reducto at its $0.010 list price |
|---|---|---|---|
| 10,000 | $30-50 | $10-20 | $100 |
| 100,000 | $300-500 | $100-200 | $1,000 |
| 1,000,000 | $3,000-5,000 | $1,000-2,000 | $10,000 |

For how to bring the bill down further (route pages, skip clean text layers): [the cheapest way to process a
million pages](../use-cases/million-pages-cost.md).

## License

- **Apache License 2.0.** Use it commercially, modify it, redistribute it, run it as a service. Keep the licence and
  notices; there is a patent grant. Full text: [LICENSE](https://github.com/arpitpatel25/ReadAnyDoc/blob/main/LICENSE).
- No usage limits, no revenue or funding thresholds, no separate commercial licence.
- The small open models it downloads for layout and OCR have their own open licences.
- Your model provider's terms apply to the pages you send it.

## What is not included

- No hosted service: you run it. There is no ReadAnyDoc cloud, dashboard or SLA.
- Support is the community on [GitHub](https://github.com/arpitpatel25/ReadAnyDoc/discussions).

## Questions

**Is ReadAnyDoc free?**
Yes. The software is free and open source. You pay only your model provider for the pages it reads.

**What license is ReadAnyDoc under?**
Apache-2.0.

**Can I use ReadAnyDoc in a commercial product?**
Yes, without asking and without paying.

**How does the cost compare with Reducto?**
About a third to a half of Reducto's $0.010 list price for parsing, and 4 to 14 times cheaper per document for
extraction in our tests. [ReadAnyDoc vs Reducto](../compare/reducto.md)

**Is there a free trial or a free tier?**
There is nothing to trial: install it and use your own model API key.
