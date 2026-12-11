---
title: OCR for scanned documents and handwriting
description: OCR for scanned PDFs, faxes, old typewritten pages and handwriting with a vision model plus local OCR checks. Measured on olmOCR-bench old scans, ReadAnyDoc 52.9, Reducto 49.0, plain Claude Haiku 47.5, Marker 33.5, MinerU 33.7. What works, what nobody reads well, and what it costs.
---

# OCR for scanned documents and handwriting

**Old scans: every parser fails half the tests.**
On olmOCR-bench's old scans (98 pages) the best score we have is **52.9**, ours. Reducto gets 49.0, and the
benchmark's authors report 33.5 for Marker and 33.7 for MinerU. Anyone promising clean text from faded archives is
selling.

Scans are where classic OCR struggles: skew, stains, faded type, handwriting in the margins. ReadAnyDoc reads scanned pages with a vision model, checks the result against local OCR, re-reads doubtful strips zoomed in, and sends handwritten pages to a stronger model. Characters it cannot read are marked `[illegible]` instead of guessed.

```bash
pip install "readanydoc[engine]"
export ANTHROPIC_API_KEY=...
```

```python
import readanydoc

result = readanydoc.parse("scan.pdf")
print(result.markdown)
for w in result.warnings:
    print("check:", w)
```

## Measured

| Test | ReadAnyDoc | Reducto | Claude Haiku alone | Source |
|---|---|---|---|---|
| olmOCR-bench, old scans (98 pages) | **52.9** | 49.0 | 47.5 | measured by us |
| olmOCR-bench, old scans with math (36 pages) | 87.1 | 80.8 | **87.6** | measured by us |
| Scanned forms, question paired with its answer (FUNSD, 199 forms) | 77.4% | **78.6%** | 71.6% | measured by us |
| Two handwritten invoices, values found | 28 of 28 | 28 of 28 | 28 of 28 | measured by us; too few to rank anyone |

Marker (33.5) and MinerU (33.7) on old scans are the scores published by the benchmark's authors, on older versions
of both tools. [Method and results](../resources/benchmarks.md).

What this says: scans with printed text and tables are in good shape; faded, stained and handwritten archive pages
are not, for anyone. Plan for a person to check them, and use the warnings and `[illegible]` marks to decide which.

Where ReadAnyDoc loses: Reducto is slightly ahead on scanned forms and several times faster (about 4 seconds a page against 20-50), and handwritten
pages cost more with ReadAnyDoc (up to about $0.03 a page, because they go to a stronger model).

## Tips

- See a faded 1904 invoice read end to end in [Real documents](../examples/real-documents.md).
- Handwritten pages go to Claude Sonnet 5.5 by default; `handwriting_model=None` keeps them on the main model.
- Install Tesseract (`brew install tesseract` or `apt install tesseract-ocr`) for the best results on scans.

## Questions

**What is the best OCR for handwriting?**
We have no handwriting-only benchmark, and neither do most vendors. What we measured: two handwritten invoices came
back complete from all three systems, and old archive scans come back about half right from the best of them. Test
on twenty of your own pages before you believe any ranking, including this one.

**Is a vision LLM better than classic OCR on scans?**
We did not benchmark a classic OCR engine on its own, so no number here. The design reason ReadAnyDoc uses both:
a vision model keeps reading order and tables together, and classic OCR gives exact word positions for citations.

**Do I need a GPU?**
No. The page is read by the model you call over an API; the local layout and OCR checks run on a CPU.

## Next

- Runnable example: [insurance claim form photo to JSON](https://github.com/arpitpatel25/insurance-claim-form-to-json): handwriting and ticked boxes, with the place on the page for every value
- [RAG gives wrong answers on scanned PDFs: the fix](rag-scanned-pdf-wrong-answers.md)
- [See two real documents end to end](../examples/real-documents.md), with every citation drawn on the page
- [Extract guide](../guides/extract.md) and [Parse guide](../guides/parse.md)
- Already on Reducto? [Switch in one URL](../migrate/from-reducto.md)
- Questions: [GitHub Discussions](https://github.com/arpitpatel25/ReadAnyDoc/discussions)
