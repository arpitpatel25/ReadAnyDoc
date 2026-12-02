---
title: "Proof: a mortgage Loan Estimate, every value boxed"
description: ReadAnyDoc read the CFPB sample Loan Estimate into 11 typed values, all right, each with a box on the page. 1.4 cents and 49 seconds.
---

# A mortgage Loan Estimate, every value boxed

**11 of 11 values right, each with a box on the page, for $0.014 and 49 seconds** (parse and extract together).

The document is the Consumer Financial Protection Bureau's sample Loan Estimate
([source](https://files.consumerfinance.gov/f/201311_cfpb_kbyo_loan-estimate.pdf), US government work, public domain).
Every value was checked by hand against page 1.

![Loan Estimate with the citation box of every extracted value](../assets/showcase/loan-estimate-citations.jpg)

Green boxes are citations returned with `high` confidence. `has_prepayment_penalty` is a yes/no answer that is not
printed as one word, so it cites the whole Loan Terms table with `low` confidence (dashed) instead of pretending to be
exact. Output from ReadAnyDoc, engine mode, Claude Haiku 5.5, unedited:

```json
{
  "lender": "FICUS BANK",
  "applicants": [
    "Michael Jones and Mary Stone"
  ],
  "property_address": "456 Somewhere Avenue, Anytown, ST 12345",
  "sale_price": 180000.0,
  "loan_amount": 162000.0,
  "interest_rate_percent": 3.875,
  "monthly_principal_and_interest": 761.78,
  "loan_term": "30 years",
  "has_prepayment_penalty": true,
  "estimated_closing_costs": 8054.0,
  "estimated_cash_to_close": 16054.0
}
```

## What we checked

| | Count |
|---|---|
| Values asked for | 11 |
| Right | 11 |
| Right values with a box on the page | 11 |
| Marked `low` confidence | 1: `has_prepayment_penalty` (a yes/no derived from a table) |

## Where it is weaker

- **Speed:** 49 seconds for this document. Reducto parses pages in about 4-5 seconds; ReadAnyDoc takes 20-50 seconds a
  page on its benchmarks ([BENCHMARKS.md](https://github.com/arpitpatel25/ReadAnyDoc/blob/main/BENCHMARKS.md)). Fine
  for underwriting queues, not for a borrower waiting on screen.
- **Tables:** on olmOCR-bench tables Reducto scores 92.7 to our 89.8.
- **No SOC 2, no support line.** It runs on your machine with your own model key.
- We did not run Reducto on this document.

Across 1,403 pages of olmOCR-bench ReadAnyDoc scores 85.4 to Reducto's 80.9 (self-run, results public). On long
filings the gap is wider: on 10-Q and 10-K filings it found 79.1% of the answer key's values to Reducto's 48.9%, with
lower precision (60.8% to 86.2%).

## Run it yourself

The schema and script are in [examples/showcase](https://github.com/arpitpatel25/ReadAnyDoc/tree/main/examples/showcase)
(`python examples/showcase/run.py`, about 2 cents). More on this document: [real documents, end to end](../examples/real-documents.md).
Other proof pages: [health](health.md), [insurance](insurance.md), [legal](legal.md).
