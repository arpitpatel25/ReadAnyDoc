# Benchmarks

!!! tip "Every score, document by document"
    Per-document scores for both systems are in [`results/`](https://github.com/arpitpatel25/ReadAnyDoc/tree/main/results), and the scripts that ran them in [`research/benchmarks/`](https://github.com/arpitpatel25/ReadAnyDoc/tree/main/research/benchmarks) and [`readanydoc/bench/`](https://github.com/arpitpatel25/ReadAnyDoc/tree/main/readanydoc/bench).

ReadAnyDoc against Reducto on the same documents with the same requests (November 2026): olmOCR-bench with 0.4.7,
OmniDocBench with 0.4.8, the other benchmarks with 0.4.5 (0.4.7 and 0.4.8 do not change what they measure):

- **Reducto**: Reducto's hosted API, default settings (r-1 for parsing, Extract for extraction).
- **ReadAnyDoc**: the default `engine` mode with Claude Haiku 5.5 (Sonnet 5.5 on handwritten pages). A test in
  `tests/test_pipeline.py` checks that the shipped profile is exactly the configuration measured here.

Every score comes from the benchmark's own grader or from code; no model judges the output. Parsing intervals are
bootstrap 95% intervals over pages. Per-document results are in [`results/`](https://github.com/arpitpatel25/ReadAnyDoc/tree/main/results), and every extraction run can
be repeated with `readanydoc bench run <set>`.

**Seen a different number somewhere?** The current olmOCR-bench score is **85.4**, from release 0.4.7 (22 November
2026) on. Releases before that scored 84.2 to 84.3, and older articles, package pages and pull requests still quote
those. Reducto's 80.9 is from the same run and has not changed. When two sources disagree, this page and the
[changelog](changelog.md) are the ones kept current.

## Parsing

| Benchmark | Measure | Reducto | ReadAnyDoc |
|---|---|---|---|
| [olmOCR-bench](https://github.com/allenai/olmocr), 1,403 pages | official score, % | 80.9 | **85.4** |
| | multi-column | 65.6 | **80.9** |
| | long tiny text | 84.2 | **94.1** |
| | headers and footers | 90.1 | **90.3** |
| | old scans | 49.0 | **52.9** |
| | tables | **92.7** | 89.8 |
| [OmniDocBench](https://github.com/opendatalab/OmniDocBench), 1,651 pages | text edit distance (lower is better) | 0.095 | **0.050** |
| | table TEDS, % | 87.9 | **88.1** |
| | reading-order edit distance (lower) | 0.161 | **0.142** |
| | formula edit distance (lower) | **0.133** | 0.152 |
| | layout: block type right, % | **84.6** | 83.4 |
| | layout: block found at IoU >= 0.5, % | **67.2** | 64.4 |
| [RD-TableBench](https://huggingface.co/datasets/reducto/rd-tablebench), 1,000 tables | Reducto's own table score | 88.85 | 88.84 |
| [FUNSD](https://guillaumejaume.github.io/FUNSD/), 199 forms | question/answer links found, % | **78.6** | 77.4 |

ReadAnyDoc is ahead on general page reading (olmOCR-bench +4.5, mostly multi-column pages and small print) and on
OmniDocBench text and reading order (0.050 against 0.095; 0.142 against 0.161); level on tables (RD-TableBench,
OmniDocBench TEDS 88.1 against 87.9) and forms (differences inside the intervals); behind on layout (block types
-1.2), formulas and olmOCR-bench tables (89.8 against 92.7). Headers and
footers are level since 0.4.7 (90.3 against 90.1; 81.1 in 0.4.5), where the page read labels them itself.

### OmniDocBench overall score

The table above compares parts of OmniDocBench that we also measured for Reducto. The benchmark's leaderboard ranks
by one overall score, so we ran its official evaluation image, unchanged, on the pages ReadAnyDoc 0.4.9 read with
default settings (v1.6_full, all 1,651 pages; Claude Haiku 5.5, plus Claude Sonnet 5.5 on 42 pages).

| | Overall | Source |
|---|---|---|
| Best on the board: DT-OCR, a model made for documents | **97.74** | their leaderboard |
| Gemini 3 Pro | 92.91 | their leaderboard |
| **ReadAnyDoc 0.4.9** | **92.85** | measured by us |
| Gemini 3 Flash | 92.62 | their leaderboard |
| MinerU pipeline | 86.47 | their leaderboard |
| Mistral OCR | 85.66 | their leaderboard |
| Marker | 78.44 | their leaderboard |

Parts of our score: text edit distance 0.050, formula CDM 92.7, table TEDS 90.8, reading-order edit distance 0.140.
Table TEDS is 90.8 here and 88.1 above because the leaderboard averages it per page, and the two come from different
releases. Two newspaper pages came back empty and count as empty. Descriptions of figures were left out, since the
benchmark has no text for figures.

The leaderboard was read on 1 January 2027. ReadAnyDoc is **not on it yet**: we
[asked for a listing](https://github.com/opendatalab/OmniDocBench/issues/314). Reducto has no overall score there.
The [predictions and settings](https://github.com/arpitpatel25/ReadAnyDoc/tree/omnidocbench-eval) and the
[evaluation run](https://github.com/arpitpatel25/ReadAnyDoc/actions/runs/53139189171) are public, so the score can be
checked without calling a model.

### ParseBench 2 (LlamaIndex)

[ParseBench 2](https://github.com/run-llama/ParseBench) scores six things on 4,317 pages. ReadAnyDoc 0.4.13 with the
chart reader on (`advanced_chart_agent`, the same option Reducto's agentic chart row uses), scored with ParseBench's
own scorer. Reducto's numbers are its rows on the ParseBench leaderboard (as re-scored by LlamaIndex on 10 December 2026, which changed only visual grounding; our row was scored with the same scorer version). The first column is its earlier default
pipeline (now called legacy); r-1 has been Reducto's default model since 7 December 2026.

| | Reducto (legacy) | Reducto (r-1, default) | ReadAnyDoc |
|---|---|---|---|
| **Overall** | **85.43** | **88.30** | **85.05** |
| Text | 81.83 | 88.88 | **89.52** |
| Formatting | 82.55 | 92.69 | 88.97 |
| Tables | 85.13 | 91.08 | **92.69** |
| Charts | **89.47** | 78.65 | 78.90 |
| Visual grounding | 86.66 | **92.82** | 74.33 |
| Forms | 86.96 | 85.69 | 85.87 |
| Cost per page | 3.0 cents | 1.0 cent | **0.54 cents** |

Ahead on text and tables; 0.4 behind Reducto's earlier default on overall (85.43) and 3.3 behind r-1 (88.30), its default
since 7 December; behind on visual grounding (where blocks sit on
the page). Without the chart reader, charts score 39.5 (78.24 overall): a plain parse writes a one-line note about a
chart instead of its values. Submitted to the leaderboard on 6 December 2026
([outputs](https://huggingface.co/datasets/llamaindex/ParseBench-2-results/discussions/31),
[pull request](https://github.com/run-llama/ParseBench/pull/372)); LlamaIndex re-scores it from the published outputs
before listing it. Charts and layout were run on 0.4.13; the other subsets on 0.4.11 (4-5 December), which the chart
fix does not change.

### WholeDoc Bench (Nutrient)

[WholeDoc Bench](https://github.com/PSPDFKit-labs/wholedoc-bench) scores whole documents (480 documents, seven tracks).
Its maintainers ran our adapter themselves (merged in their repository on 17 December 2026,
[pull request](https://github.com/PSPDFKit-labs/wholedoc-bench/pull/3)) and list ReadAnyDoc on
[Nutrient's leaderboard](https://www.nutrient.io/benchmarks/parse/). All rows below are from that leaderboard as read
on 18 December 2026: 21 parser settings, ReadAnyDoc at number 14. Nutrient, which built the benchmark, is first with
86.2.

| | Reducto (R-1) | LlamaParse Agentic | ReadAnyDoc | AWS Textract | Docling |
|---|---|---|---|---|---|
| **Overall** | **59.9** | 56.5 | 55.6 | 49.9 | 40.0 |
| Text | 81.0 | **91.8** | 83.8 | 77.4 | 75.5 |
| Tables | 76.4 | **82.2** | 80.5 | 71.4 | 63.9 |
| Cost per page | about 1.7 cents | about 1.3 cents | **0.49 cents** | 1.5 cents | local |

ReadAnyDoc's tracks: text 83.8, reading order 93.4, structure and formatting 45.9, tables 80.5, barcodes 0, charts
17.5, position on the page 67.9. With figure reading off it scores 54.5 at 0.46 cents a page. That is 4.3 points
behind Reducto and 0.9 behind LlamaParse Agentic overall, at about a third of their cost, and the highest of the
open-source parsers on the board (Docling 40.0, PyMuPDF 37.5). The low tracks are things ReadAnyDoc does not do yet: it
does not decode barcodes or MRZ lines, its default parse does not extract chart data, and it does not report fonts or
bold and italic text. (The maintainers' first run, posted on the pull request on 15 December, scored 56.9; the
leaderboard number is the one to use.)

## Extraction

`readanydoc bench`, scored by code against each set's answer key (numbers within 0.5%, dates the same day, text
after case and punctuation are ignored, list items paired before comparing). "Found" is the share of the answer key
that is right in the output; "right" is the share of the output that is in the answer key.

| Test set | Documents | ReadAnyDoc found / right | Reducto found / right | Cost per document, ReadAnyDoc / Reducto | Median seconds, ReadAnyDoc / Reducto |
|---|---|---|---|---|---|
| Invoices (photos, scans, handwriting, credit notes, 6 currencies) | 20 | 99.8% / 99.6% | 99.8% / 99.6% | $0.0045 / $0.027 | 18 / 5 |
| Long reports (LongExtract), table rows | 6 | **56.4%** / 99.3% | 9.1% / 66.7% | $0.44 / $1.02 | 1,036 / 34 |
| 10-Q and 10-K filings (ExtractBench), 43-82 pages | 5 | **79.1%** / 60.8% | 48.9% / **86.2%** | $0.34 / $1.24 | 354 / 78 |
| Research papers (ExtractBench) | 3 | **68.4%** / **66.6%** | 49.9% / 49.8% | $0.074 / $0.33 | 346 / 99 |
| Credit agreements (ExtractBench), 97-218 pages | 3 | 82.2% / 85.1% | 83.3% / 90.4% | $0.20 / $2.83 | 267 / 16 |
| Sports result tables (ExtractBench) | 5 | 99.6% / 98.6% | 97.4% / 98.8% | $0.015 / $0.060 | 37 / 13 |
| Resumes (ExtractBench) | 7 | 66.5% / 68.9% | 70.9% / 66.8% | $0.011 / $0.060 | 44 / 10 |
| Commercial contracts (CUAD): title, parties, dates, governing law, 12 clause types | 10 | 86.5% / 81.9% | not run | $0.026 / - | 70 / - |
| Receipts (CORD, photographed) | 20 | 93.6% / 81.2% | not run | $0.0027 / - | 13 / - |

Long reports are scored with LongExtract's own grader (row recall / row precision; Reducto returned no rows on 2
of the 6). Reducto costs are at its list
price ($0.02 a page for Extract); ReadAnyDoc costs are the Anthropic charges measured on these runs.

- **Long and dense documents are where the gap is.** On long reports ReadAnyDoc returns most table rows where
  Reducto returns a few (on two of the six it returns every row, Reducto 0% and 18%); on quarterly filings it finds
  far more of the answer key.
- **10-Q precision is lower:** ReadAnyDoc writes more values than the answer key holds (2,224 against 1,407 on one
  filing). Some are real values the key leaves out, some are repeats; the score counts all of them as wrong.
- **Level** on invoices, credit agreements and sports tables; slightly behind on resumes.
- **Cost:** 4 to 14 times cheaper per document. **Speed:** 3 to 30 times slower.

### Where the answers are on the page

| Test set | Values with a citation box, ReadAnyDoc / Reducto | Boxes that show the value, ReadAnyDoc / Reducto |
|---|---|---|
| Invoices | 89.5% / 100% | **94.9%** / 87.9% |
| Credit agreements | 95.4% / 100% | **85.5%** / 78.3% |
| Research papers | 89.6% / 100% | **66.0%** / 40.2% |
| 10-Q and 10-K | 70.2% / 100% | **36.6%** / 14.9% |
| Resumes | 99.9% / 100% | **63.1%** / 55.0% |
| Sports results | 100% / 100% | 89.8% / **96.4%** |
| Contracts (CUAD) | 92.6% / - | 90.5% / - |

A box "shows the value" when the PDF's own words inside it contain the value (checked on digital pages only).

### Modes

The same sets in ReadAnyDoc's three modes (values found, cost per document):

| Test set | Engine, two stages (default) | One stage (`parse=False`) | Model only |
|---|---|---|---|
| Invoices | 99.8%, $0.0045 | 99.8%, $0.0013 | 99.8%, $0.0026 |
| Receipts | 93.6%, $0.0027 | 94.3%, $0.0006 | 91.7%, $0.0012 |
| Contracts (CUAD) | 86.5%, $0.026 | 84.8%, $0.0085 | 86.5%, $0.024 |
| Sports results | 99.6%, $0.015 | 99.4%, $0.0030 | 99.8%, $0.0094 |
| Resumes | 66.5%, $0.011 | 63.5%, $0.0059 | 66.5%, $0.0105 |
| Research papers | 68.4%, $0.074 | 48.0%, $0.032 | 68.8%, $0.073 |

One stage costs a third as much and is as accurate on short documents; on long, dense documents (research papers)
reading the pages first matters.

### Schema validity

Checked with the standard `jsonschema` validator, independent of ReadAnyDoc's own code: every ReadAnyDoc output on
every set passes its JSON Schema (types, required fields, enums, patterns), counting `null` for a value the
document does not give as valid. Strictly, several of these schemas declare optional fields as plain `string`; there
`null` is a schema error for every system tested, Reducto included (resumes 14% strictly valid for both).

## Split, classify and edit

16 cases (tax, mortgage, insurance, healthcare and legal packets; W-2, I-9, court opinions, scanned handwritten
notes; fillable and flat forms, scans and DOCX), scored by code against the expected result:

| Task | Cases | ReadAnyDoc | Reducto |
|---|---|---|---|
| Split (pages per section) | 5 | 5 correct | 5 correct |
| Classify | 6 | 6 correct | 6 correct |
| Edit (expected values present in the filled file) | 5 | 41 of 41 | 41 of 41 |

## Cost and speed (parsing)

| | Reducto | ReadAnyDoc | ReadAnyDoc `model-only` |
|---|---|---|---|
| Cost per page | $0.010 (list price) | $0.003-0.005 | $0.001-0.002 |
| Seconds per page (median, pages with tables) | 4 | 20-50 | 8 |

Scanned pages with tables and handwritten pages cost more (up to about $0.03 a page on handwriting).

## Test it on your own documents

[Parse Judge](https://github.com/reductoai/parsejudge) is Reducto's open-source benchmark: it sends every parser the same
picture of each page and a blind AI judge scores the results. In a copy you run yourself, ReadAnyDoc can take part as a
plugin. The setup is four steps, at the top of
[examples/parse_judge.ts](https://github.com/arpitpatel25/ReadAnyDoc/blob/main/examples/parse_judge.ts). Every page is
sent as an image, so ReadAnyDoc cannot use the text inside a PDF there. We have not published scores from it.

## Method and caveats

- Same input files and same request to every system. Reducto's responses were collected through its public API on
  12-19 November 2026 and are scored here with the same code as ReadAnyDoc's.
- Parsing: olmOCR-bench with its official tests; RD-TableBench with Reducto's published grading code; OmniDocBench
  with its official evaluation code; FUNSD with a script that applies the benchmark's definitions. Parsing answers
  were produced on 14-20 November; every page whose code path changed since was parsed again with 0.4.5.
  olmOCR-bench was parsed again with 0.4.7 on 22 November (all 1,403 pages, through the library, 16 pages at a time).
- Extraction samples are small on the long sets (3 to 6 documents) and are fixed by each set's sampler, so anyone
  running `readanydoc bench run <set> --limit <n>` gets the same documents.
- The ExtractBench sets are scored here with our code grader, not ExtractBench's own scorer (which asks a model to
  judge text fields). Code is stricter: a right answer worded differently from the answer key counts as wrong.
- CUAD answers are the lawyers' normalised values (`master_clauses.csv`); fields whose answer is not a plain value are
  not scored. The grader is strict ("China" is not "People's Republic of China").
- A page Claude declines to read (content filtering) gets the page's OCR text, marked low confidence. Images too large for
  the API (over 10 MB, 8,000 pixels a side or 50 megapixels) are shrunk before reading since 0.4.8; before that, 39
  OmniDocBench pages failed for this reason.
- Only Claude Haiku 5.5 (with Sonnet 5.5 for handwriting) was measured. Other models work with ReadAnyDoc; their
  accuracy is unknown until measured. Other parsers (Mistral OCR, LlamaParse and so on) were not run.
- Benchmark data is not redistributed; each benchmark's own licence applies. The scripts are in `research/` (see
  [research/README.md](https://github.com/arpitpatel25/ReadAnyDoc/tree/main/research)) and `readanydoc/bench/`.
