---
title: "Proof: an 89-page credit agreement filed with the SEC, every term found"
description: ReadAnyDoc read an 89-page senior secured credit agreement into 15 typed values, all right, 13 with a box on the page. 12 cents and 10 minutes. One box points at the wrong clause, shown here.
---

# An 89-page credit agreement, every term found

**15 of 15 values right across 89 pages, 13 of them with a box on the page, for $0.12 and 603 seconds.** One box is
on the wrong clause; it is shown below.

The document is a senior secured credit facility agreement filed with the SEC as Exhibit 10.1 to a Form 8-K by Pacific
Ventures Group ([source on EDGAR](https://www.sec.gov/Archives/edgar/data/882800/000121390018005554/f8k043018ex10-1_pacific.pdf),
89 pages). Every value was checked by hand against the filed text.

Output from ReadAnyDoc 0.4.9 (the current release has the same code), engine mode, Claude Haiku 5.5, unedited:

```json
{
  "title": "SENIOR SECURED CREDIT FACILITY AGREEMENT",
  "parties": [
    "PACIFIC VENTURES GROUP, INC.",
    "ROYALTY FOODS PARTNERS, LLC",
    "SNOBAR HOLDINGS, INC.",
    "SNOBAR TRUST",
    "INTERNATIONAL PRODUCTION IMPEX CORP.",
    "MAS GLOBAL DISTRIBUTORS, INC.",
    "TCA GLOBAL CREDIT MASTER FUND, LP"
  ],
  "effective_date": "April __, 2018",
  "principal_amount": 6000000.0,
  "interest_rate_percent": 16.5,
  "maturity_date": "January ___, 2020",
  "governing_law": "State of Nevada",
  "default_interest_rate_percent": 22.0,
  "prepayment_allowed": true
}
```

The blanks in the dates (`April __, 2018`, `January ___, 2020`) are in the filed document; they were copied, not
filled in.

## The boxes

Cover page: title, amount, the seven parties and the effective date.

![Cover page of the credit agreement with citation boxes](../assets/proof/credit-agreement-p1.jpg)

Interest rate, page 9, and maturity date, page 11:

![Interest rate definition with its citation box](../assets/proof/credit-agreement-p9.jpg)

![Maturity date definition with its citation box](../assets/proof/credit-agreement-p11.jpg)

**The miss:** the governing law, *State of Nevada*, is right, but its box (amber, `low` confidence) points at the
"Business Day" definition on page 3, which also names Nevada. The governing-law clause itself is Section 14.12, on page 58.

![Governing law cited from the wrong clause](../assets/proof/credit-agreement-p3.jpg)

## What we checked

| | Count |
|---|---|
| Values asked for (title, 7 parties, 7 terms) | 15 |
| Right | 15 |
| With a box on the page | 13 (none for the default rate, 22% in the definition on page 5, or for "prepayment allowed", Section 2.4(b) on page 17) |
| Box on the right spot | 12 of 13 |
| Marked `low` confidence | 11, mostly the cover page, where the names sit in centred, wrapped lines |

## Where it is weaker

- **Speed:** about 10 minutes for 89 pages. Reducto is much faster on long documents (on credit agreements of 97-218
  pages, a median of 16 seconds against our 267 in [BENCHMARKS.md](https://github.com/arpitpatel25/ReadAnyDoc/blob/main/BENCHMARKS.md)).
- **Credit agreements are level, not a win:** on three of them ReadAnyDoc found 82.2% of the answer key to Reducto's
  83.3%, with lower precision (85.1% to 90.4%), at $0.20 a document against $2.83.
- **No SOC 2, no support line.** It runs on your machine with your own model key.
- We did not run Reducto on this document.

Across 1,403 pages of olmOCR-bench ReadAnyDoc scores 85.4 to Reducto's 80.9 (self-run, results public).

## Run it yourself

```python
from typing import Optional
from pydantic import BaseModel
import readanydoc

class Agreement(BaseModel):
    title: str
    parties: list[str]
    effective_date: Optional[str]
    principal_amount: Optional[float]
    interest_rate_percent: Optional[float]
    maturity_date: Optional[str]
    governing_law: Optional[str]
    default_interest_rate_percent: Optional[float]
    prepayment_allowed: Optional[bool]

out = readanydoc.extract("f8k043018ex10-1_pacific.pdf", schema=Agreement)
print(out.data, out.citations, out.warnings)
```

`pip install "readanydoc[engine]"` and an `ANTHROPIC_API_KEY`. More: [extract clauses from contracts](../use-cases/contracts.md).
Other proof pages: [lending](lending.md), [health](health.md), [insurance](insurance.md).
