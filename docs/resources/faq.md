# FAQ and troubleshooting

## General

**Is ReadAnyDoc the same as AnyDoc or Read AI?**
No. ReadAnyDoc (one word, PyPI: `readanydoc`) is an open-source document parser and intelligent document processing
(IDP) library from Unmute: it turns PDFs, scans and forms into Markdown and typed data with a citation for most
values (70% to 100% of them, by document type: [benchmarks](https://github.com/arpitpatel25/ReadAnyDoc/blob/main/BENCHMARKS.md)). AnyDoc, Firecrawl's anydoc and Read AI are unrelated products.

**Is it really free?**
Yes. ReadAnyDoc is Apache-2.0. You pay only your model provider for the calls it makes; every result reports what
they cost. Details: [Pricing and license](pricing.md).

**Is it as good as Reducto?**
On accuracy and price, ahead on most of what we measured; on speed, behind. Ahead on reading text (olmOCR-bench
85.4 against 80.9), multi-column pages and long documents; level on tables, forms and headers and footers; behind
on speed (20-50 s a page against about 4 s), formulas and page layout (about 1 point). About a third of the price.
On LlamaIndex's ParseBench 2 (4,317 pages, official scorer) the overall is 85.05: 0.4 behind Reducto's earlier
default (85.43) and 3.3 behind r-1 (88.30), its default model since 7 December 2026. Ahead of both on tables and
text, behind on where blocks sit on the page, at 0.54 cents a page against 1.0 for r-1 (3.0 for the earlier
default). The other parsing comparisons above were run in November 2026 on Reducto's default
settings, and its responses name the model as r-1; Reducto updated r-1 on 7 December and we have not re-run them since.
See [ReadAnyDoc vs Reducto](../compare/reducto.md) and [Benchmarks](benchmarks.md).

**Has anyone other than you tested it?**
Yes. Nutrient ran ReadAnyDoc itself on its WholeDoc Bench (480 whole documents) and lists it on its
[public leaderboard](https://www.nutrient.io/benchmarks/parse/): 55.6 overall at 0.49 cents a page, number 14 of 21
parser settings, next to Reducto R-1 at 59.9, LlamaParse Agentic at 56.5, AWS Textract at 49.9 and Docling at 40.0.
It is ahead of Reducto there on text and tables and scores 0 on barcodes and 17.5 on charts, which it does not read
yet. The other numbers on this site are our own runs, with scripts and per-page results public so anyone can
repeat them.

**Which models can I use?**
Any Claude model, OpenAI models, or a model you host behind an OpenAI-compatible server. See
[Choosing models](../concepts/models.md). Only Claude Haiku 5.5 is benchmarked.

**Do I need a server?**
No. The library runs in your process. Run the server for Reducto's API, other languages, or a shared service.

**Where do my documents go?**
To your machine and the model provider you configure, under your account. Nothing goes to the ReadAnyDoc project.

**Why do my tables come out garbled when I load PDFs into LangChain?**
`PyPDFLoader` and the other text loaders read words in stream order, so a table row arrives as one value per line
and the splitter then cuts through it. Use a loader that reads the page layout: `pip install langchain-readanydoc`
gives a LangChain loader that keeps tables as tables (HTML inside the Markdown) and puts the page number on every Document. The
[garbled-tables guide](../use-cases/langchain-garbled-tables.md) shows three fixes with working code, cheapest first.

**Why does Claude (or any model) miss rows when I extract a table from a PDF?**
In one call over a long table a model can stop early or skip rows, and nothing in the answer says rows are missing.
Read the document a page or a section at a time, compare each table with what the page shows, and re-read any part
that comes back short. ReadAnyDoc reads page by page, checks tables against the page and re-reads the ones that do
not match, and most values keep a page box so a reviewer can check them. Long tables stay hard: on our long-report
test ReadAnyDoc found 56.4% of table rows, Reducto 9.1% (November 2026). For statements, a running-balance check names the exact missing row; see
[Bank statements to JSON](../use-cases/bank-statements-to-json.md) and [Plain LLM vs ReadAnyDoc](../compare/plain-llm.md).

**How do I get the key terms out of a long contract with a source for every value?**
Write the terms you want as a schema (parties, effective date, term, governing law, notice period, liability cap) and
extract into it. Most values (92.6% on our contracts set) come back with a citation: the text it was read from, the page and the box on that page,
so a reviewer can jump to the clause. A value that is not in the document gets no citation, and long contracts are
read in parts automatically. The [contracts guide](../use-cases/contracts.md) has the code, and
[show the source on the page](../use-cases/show-source-on-page.md) draws each box for review.

**How do I stop Claude from making up numbers when it reads a scanned invoice?**
Check every number before you save it: is it printed on the page, does the arithmetic hold (line items add up to
the subtotal), do two reads agree, does it have a source box, and send anything flagged to a person. The
[number-checking guide](../use-cases/check-extracted-numbers.md) has all five checks in Python. ReadAnyDoc returns
a source box for most values, and a value it cannot read comes back as `null` with a warning instead of a guess; on
our 20-invoice set it found 99.8% of values ([scanned invoices to JSON](../use-cases/scanned-invoices-to-json.md)).

**Is the confidence a probability?**
No. It is a tier (`high`, `low`) from how a value was found. Use it to decide what to check first.

## Troubleshooting

| Symptom | Cause and fix |
|---|---|
| The first parse takes minutes | The layout and OCR weights (100 to 200 MB) download once. Later runs are normal speed |
| `warnings` says the layout model is not installed | `pip install "readanydoc[engine]"` |
| 401 or `authentication_error` from the provider | `ANTHROPIC_API_KEY` / `OPENAI_API_KEY` wrong, or missing where the code runs. In Python neither raises: the warnings say `authentication_error` (wrong key) or `ANTHROPIC_API_KEY is not set` (missing), pages with a text layer come back as plain text and scanned pages come back empty ([check for it](../get-started/quickstart.md#check-that-the-model-actually-read-the-page)) |
| `warnings` says a page used OCR text (content filtering) | The provider declined that page, so its plain OCR text was used at `low` confidence. Set `READANYDOC_REFUSAL_READER` to a second model (for example `anthropic_api:sonnet` or `openai:gpt-5`) to read such pages again |
| 415 for a `.doc`, `.xls`, `.ppt` or `.heic` file | Install LibreOffice or a HEIC decoder; the error names the command |
| 442 | The PDF is password protected: send `settings.document_password` |
| 504 `timeout` | Raise `READANYDOC_DOCUMENT_TIMEOUT_SECONDS`, or split the document |
| Rate-limit errors | Lower `READANYDOC_API_CONCURRENCY` or raise your provider tier |
| Reducto's SDK says an API key is required | Pass any string; it is only checked when `READANYDOC_API_KEY` is set |

Still stuck? [Open an issue](https://github.com/arpitpatel25/ReadAnyDoc/issues) with the version, mode, model and
the command you ran.

## Where to ask

Questions that are not answered here: [GitHub Discussions](https://github.com/arpitpatel25/ReadAnyDoc/discussions).
Bugs: [open an issue](https://github.com/arpitpatel25/ReadAnyDoc/issues/new/choose).
