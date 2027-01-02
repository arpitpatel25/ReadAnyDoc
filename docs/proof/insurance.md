---
title: "Proof: an insurance claim form, values boxed on the page"
description: ReadAnyDoc read a filled SF-95 claim for damage and injury into 10 typed values, all right, 9 with a box on the page. 1 cent and 57 seconds.
---

# A claim for damage and injury, values boxed on the page

**10 of 10 values right, 9 of them with a box on the page, for $0.010 and 57 seconds.**

The document is Standard Form 95, the US government's *Claim for Damage, Injury, or Death*, filled by us with made-up
test data (a car hit by a delivery truck): [sf95_claim.pdf](../assets/proof/sf95_claim.pdf). It is saved as a page
image, like a scan. Commercial carriers use their own (often ACORD) forms; the reading problem is the same: typed values
in boxes, amounts, dates and a free-text account of what happened. Every value was checked by hand against the form.

![SF-95 claim form with the citation boxes ReadAnyDoc returned](../assets/proof/sf95-citations.jpg)

Green boxes are citations returned with `high` confidence; amber dashed boxes are `low`. Output from ReadAnyDoc 0.4.9
(the current release has the same code), engine mode, Claude Haiku 5.5, unedited:

```json
{
  "claimant_name": "John Q. Sample",
  "claimant_address": "88 Harbor Road, Portland, ME 04102",
  "agency": "U.S. Postal Service",
  "date_of_incident": "08/18/2026",
  "basis_of_claim": "A USPS delivery truck backing out of the driveway at 14 Elm Street, Portland, ME, struck my parked car (2022 Honda Civic, Maine plate 4521-TK) and pushed it into the mailbox post. I was in the driver's seat. Truck number 7210483.",
  "property_damage_amount": 4860.0,
  "personal_injury_amount": 2350.0,
  "wrongful_death_amount": 0.0,
  "total_amount": 7210.0,
  "date_signed": "09/02/2026"
}
```

## What we checked

| | Count |
|---|---|
| Values asked for | 10 |
| Right | 10 |
| Right values with a box on the page | 9 (no box for the wrongful death amount, 0.00, and `agency` is cited as "U.S. Postal Service", the first part of its line) |
| Marked `low` confidence | 2: the claimant name (its box sits with the address lines) and the incident date (printed with the weekday) |

## Where it is weaker

- **Speed:** 57 seconds for this page. Reducto parses pages in about 4-5 seconds; ReadAnyDoc takes 20-50 seconds a page
  on its benchmarks ([BENCHMARKS.md](https://github.com/arpitpatel25/ReadAnyDoc/blob/main/BENCHMARKS.md)). Good for a
  claims queue, not for a live call.
- **Tables:** on olmOCR-bench tables Reducto scores 92.7 to our 89.8.
- **No SOC 2, no support line.** It runs on your machine with your own model key.
- We did not run Reducto on this document.

Across 1,403 pages of olmOCR-bench ReadAnyDoc scores 85.4 to Reducto's 80.9 (self-run, results public).

## Run it yourself

```python
from typing import Optional
from pydantic import BaseModel, Field
import readanydoc

class Claim(BaseModel):
    claimant_name: Optional[str]
    claimant_address: Optional[str]
    agency: Optional[str]
    date_of_incident: Optional[str]
    basis_of_claim: Optional[str] = Field(description="the stated facts of the incident, short")
    property_damage_amount: Optional[float]
    personal_injury_amount: Optional[float]
    wrongful_death_amount: Optional[float]
    total_amount: Optional[float]
    date_signed: Optional[str]

out = readanydoc.extract("sf95_claim.pdf", schema=Claim)
print(out.data, out.citations, out.warnings)
```

`pip install "readanydoc[engine]"` and an `ANTHROPIC_API_KEY`. Other proof pages: [lending](lending.md),
[health](health.md), [legal](legal.md).
