# ReadAnyDoc

English | [中文](README_zh-CN.md)

<!-- mcp-name: io.github.arpitpatel25/readanydoc -->

[![GitHub stars](https://img.shields.io/github/stars/arpitpatel25/ReadAnyDoc?style=social)](https://github.com/arpitpatel25/ReadAnyDoc) [![PyPI](https://img.shields.io/pypi/v/readanydoc)](https://pypi.org/project/readanydoc/) [![Downloads](https://img.shields.io/pypi/dm/readanydoc)](https://pepy.tech/project/readanydoc) [![Tests](https://github.com/arpitpatel25/ReadAnyDoc/actions/workflows/ci.yml/badge.svg)](https://github.com/arpitpatel25/ReadAnyDoc/actions/workflows/ci.yml) [![License](https://img.shields.io/badge/license-Apache--2.0-blue)](https://github.com/arpitpatel25/ReadAnyDoc/blob/main/LICENSE) [![arpitpatel25/ReadAnyDoc MCP server](https://glama.ai/mcp/servers/arpitpatel25/ReadAnyDoc/badges/score.svg)](https://glama.ai/mcp/servers/arpitpatel25/ReadAnyDoc) [![Open in Colab](https://colab.research.google.com/assets/colab-badge.svg)](https://colab.research.google.com/github/arpitpatel25/ReadAnyDoc/blob/main/examples/quickstart.ipynb) [![As seen on Open Source Alternatives](https://www.opensourcealternatives.to/badge-osa.svg)](https://www.opensourcealternatives.to/)

**Reducto, but open source.** ReadAnyDoc is open-source document parsing for LLMs, a Reducto alternative:
parse and extract documents with vision models, on your own machine and your own model account.
Reducto-compatible, built by Unmute. Website: https://readanydoc.com/

The name is one word, ReadAnyDoc (PyPI: `readanydoc`). It is not AnyDoc, Firecrawl's anydoc or Read AI;
those are unrelated projects.

Head to head: [ReadAnyDoc vs Reducto](https://readanydoc.com/docs/compare/reducto/) (85.4 against 80.9 on olmOCR-bench,
about a third of the price, and where Reducto still wins).

Tested by someone else: Nutrient ran ReadAnyDoc itself and lists it on its public
[WholeDoc Bench leaderboard](https://www.nutrient.io/benchmarks/parse/) (480 whole documents): 55.6 overall at 0.49 cents
a page, next to Reducto R-1 59.9, LlamaParse Agentic 56.5 and Docling 40.0. It scores 0 on barcodes and low on charts,
which it does not read yet.

Listed by other projects: LangChain's [document loader docs](https://docs.langchain.com/oss/python/integrations/document_loaders),
Tesseract's [user projects](https://tesseract-ocr.github.io/tessdoc/User-Projects-%E2%80%93-3rdParty.html),
pikepdf's [Used By](https://github.com/pikepdf/pikepdf#used-by),
[awesome-opensource-ai](https://github.com/tonyzedginidze/awesome-opensource-ai),
[agentic-awesome-skills](https://github.com/sickn33/agentic-awesome-skills/tree/main/skills/readanydoc-document-parsing),
[awesome-claude-skills](https://github.com/karanb192/awesome-claude-skills),
[Awesome-LLMOps](https://github.com/InftyAI/Awesome-LLMOps#rag) and
[Awesome-AI](https://github.com/cssmagic/Awesome-AI).

Works with Claude: ReadAnyDoc is an open-source document parser that runs on your own Claude API key (Claude Haiku 5.5
by default) and plugs into Claude Code and Claude Desktop as an
[MCP server](#inside-claude-cursor-and-other-assistants-mcp).

Stands in for other parsers' servers: it answers Reducto's API, and small adapters answer the requests of a self-hosted Docling
(docling-serve), MinerU, Unstructured or Tika server and of Mistral OCR, so Langflow, RAGFlow, Dify's MinerU plugin, LangChain4j and others can use it by changing one address
([how](#in-place-of-a-docling-mineru-unstructured-or-tika-server)).

ReadAnyDoc reads every page of a PDF, scan, photo or Office file with a vision model (Claude Haiku 5.5 by default;
OpenAI models, or a local vision model through Ollama, vLLM or any OpenAI-compatible server, also work: see
[models](https://readanydoc.com/docs/concepts/models/); the benchmark numbers are for the default) and returns typed blocks, tables, Markdown, or the fields of your schema, each with the place on the page it came
from. Around the model sits an engine that adds what a model alone does not give you: block types and positions,
form fields, headers and footers, table checks, word-level citations. It runs as a Python library or as a server
that speaks [Reducto](https://reducto.ai)'s HTTP API, so existing Reducto integrations work by changing one URL.

```python
import readanydoc

result = readanydoc.parse("invoice.pdf")
print(result.markdown)
```

<p align="center"><img src="https://raw.githubusercontent.com/arpitpatel25/ReadAnyDoc/main/examples/showcase/loan-estimate-citations.jpg" width="560" alt="A Loan Estimate with a citation box around every value ReadAnyDoc extracted"></p>

**A real document, unedited**: the US government's sample Loan Estimate, extracted in one call for about 1 cent.
All 11 fields are right, and every box is a citation ReadAnyDoc returned. A yes/no answer that is not printed as one
word is marked low confidence instead of pretending. A faded 1904 invoice is in the same folder:
[examples/showcase](https://github.com/arpitpatel25/ReadAnyDoc/tree/main/examples/showcase/). If it looks useful, ⭐ star the repo.

Already using Claude's own citations? They give the page and the quoted text, not a box on the page, and not on scans:
[Claude citations give you the page, not the box](https://readanydoc.com/docs/use-cases/claude-citations-bounding-boxes/)
shows what they return and how to get page plus bounding-box citations for extracted fields.

Small projects to copy from:
[invoice-to-json-with-citations](https://github.com/arpitpatel25/invoice-to-json-with-citations) (an invoice to JSON,
with the box each value was read from),
[bank-statement-to-csv](https://github.com/arpitpatel25/bank-statement-to-csv) (a statement to CSV, with the running
balance checked row by row) and
[insurance-claim-form-to-json](https://github.com/arpitpatel25/insurance-claim-form-to-json) (a photographed claim
form, handwriting and ticked boxes included, to JSON). Three short recipes:
[PDF to RAG chunks with page numbers](https://gist.github.com/arpitpatel25/0cde152425ee7d7fd5e956163ca33c44),
[a folder of PDFs with a budget cap](https://gist.github.com/arpitpatel25/9b2e71a588abab28a93e3b0cb0388f03),
and [key terms from a long contract, with the page and quote each was read from](https://gist.github.com/arpitpatel25/ea5f0051aaced483a62077cf681797c6).
For LangChain there is [`langchain-readanydoc`](https://pypi.org/project/langchain-readanydoc/).

## Is it better than Reducto?

On accuracy and price, yes on most of what we measured; on speed, no.

- **Ahead:** reading text (olmOCR-bench 85.4 against 80.9; OmniDocBench text error 0.050 against 0.095), multi-column
  pages, small print, and long documents (long reports: 56% of table rows found against 9%; 10-Q filings: 79% of
  values against 49%).
- **Level:** tables (88.84 against 88.85 on Reducto's own table benchmark), forms, invoices, headers and footers.
- **Behind:** speed (20-50 s a page against about 4 s), formulas, page layout (about 1 point on OmniDocBench block
  types; on ParseBench 2, where blocks sit on the page, 74.3 against 86.7, and 92.8 for r-1), and ParseBench 2 overall
  (85.05 against 85.43 for Reducto's legacy pipeline and 88.30 for r-1, its default model).
- **Price:** about $0.003-0.005 a page on your own model account against $0.010.

Same documents and same requests to both, scored by each benchmark's own grader. Reducto's parsing was run in
November 2026 on its default settings, and its responses name the model as r-1. Reducto updated r-1 on 7 December
2026; we have not re-run these since. Reducto's ParseBench 2
scores and both WholeDoc Bench scores come from those leaderboards. Full head-to-head:
[ReadAnyDoc vs Reducto](https://readanydoc.com/docs/compare/reducto/).

## Results

ReadAnyDoc against Reducto on public benchmarks (olmOCR-bench with 0.4.7, OmniDocBench with 0.4.8, the others with 0.4.5), same documents and same requests, every score from the
benchmark's own grader or from code (no AI judge). Details, per-document scores and caveats:
[BENCHMARKS.md](https://github.com/arpitpatel25/ReadAnyDoc/blob/main/BENCHMARKS.md).

Scores change between versions. This table is as of 6 December 2026 (version 0.4.13). If you are reading an older
copy of this page, such as an earlier version's page on PyPI, the current numbers are at
[readanydoc.com/docs/resources/benchmarks](https://readanydoc.com/docs/resources/benchmarks/).

**Parsing**

| Benchmark | Reducto | ReadAnyDoc |
|---|---|---|
| olmOCR-bench, overall (1,403 pages) | 80.9 (r-1, November 2026) | **85.4** |
| OmniDocBench, text error, lower is better (1,651 pages) | 0.095 | **0.050** |
| OmniDocBench, layout: block types right | **84.6%** | 83.4% |
| RD-TableBench (1,000 tables) | 88.85 | 88.84 |
| FUNSD, form question/answer pairs (199 forms) | **78.6** | 77.4 |
| [ParseBench 2](https://github.com/run-llama/ParseBench), overall (4,317 pages, chart reader on, 0.4.13) | **85.43** (legacy), **88.30** (r-1) | 85.05 |
| [WholeDoc Bench](https://github.com/PSPDFKit-labs/wholedoc-bench), overall ([leaderboard](https://www.nutrient.io/benchmarks/parse/), 480 documents, run by its maintainers) | **59.9** (r-1) | 55.6 |
| Cost per page | $0.010 | $0.003-0.005 |

OmniDocBench's own leaderboard ranks by one overall score, and Reducto is not on it. ReadAnyDoc 0.4.9 scored **92.85**
on v1.6, all 1,651 pages (Claude Haiku 5.5, with Claude Sonnet 5.5 on 42 of them). The board has DT-OCR at 97.74,
Gemini 3 Pro 92.91, Gemini 3 Flash 92.62, MinerU's pipeline 86.47, Mistral OCR 85.66 and Marker 78.44 (read 1 January
2027). We ran the benchmark's official evaluation image ourselves and are not on the board yet:
[method, predictions and run](https://github.com/arpitpatel25/ReadAnyDoc/blob/main/BENCHMARKS.md#omnidocbench-overall-score).

**Extraction** (share of the answer key found, cost per document)

| Test set | Reducto | ReadAnyDoc |
|---|---|---|
| Long reports, table rows (LongExtract, 6 documents) | 9.1%, $1.02 | **56.4%**, $0.44 |
| 10-Q and 10-K filings (ExtractBench, 5) | 48.9%, $1.24 | **79.1%**, $0.34 |
| Research papers (ExtractBench, 3) | 49.9%, $0.33 | **68.4%**, $0.074 |
| Credit agreements, 97-218 pages (ExtractBench, 3) | 83.3%, $2.83 | 82.2%, $0.20 |
| Invoices: photos, scans, handwriting (20) | 99.8%, $0.027 | 99.8%, $0.0045 |
| Commercial contracts (CUAD, 10) | not run | 86.5%, $0.026 |

Where Reducto is ahead: page layout (about 1 point on OmniDocBench; more on ParseBench 2 grounding), WholeDoc Bench overall (barcodes, charts and font styles, which ReadAnyDoc does not read), formulas, precision on 10-Q
filings (ReadAnyDoc writes more values than the answer key holds), and speed (seconds a page against 20-50 s here).

To compare them on your own documents, add ReadAnyDoc to [Parse Judge](https://github.com/reductoai/parsejudge), Reducto's
open-source benchmark with a blind AI judge: [examples/parse_judge.ts](https://github.com/arpitpatel25/ReadAnyDoc/blob/main/examples/parse_judge.ts). We have not published scores from it.

## Install

```bash
pip install "readanydoc[engine]"        # the engine: layout model and OCR run on your CPU
pip install readanydoc                  # parse only, no local models; PDFs and images need mode="model-only"
```

The engine also uses [Tesseract](https://github.com/tesseract-ocr/tesseract) when it is installed
(`brew install tesseract` / `apt install tesseract-ocr`). The layout model (about 180 MB, Apache-2.0)
is downloaded on first use, so the very first parse takes a few minutes longer; later runs start straight away. Python 3.12 or 3.13.

Set your model provider's key: `export ANTHROPIC_API_KEY=...` (or `OPENAI_API_KEY` for OpenAI models).

### Or let your coding agent set it up

Paste this into Claude Code, Codex or Cursor. It installs ReadAnyDoc, tests it on one of your files and wires it
into your project the way you choose ([what it follows](https://github.com/arpitpatel25/ReadAnyDoc/blob/main/AGENT_SETUP.md)):

```text
Set up ReadAnyDoc in this project. Follow the instructions at
https://raw.githubusercontent.com/arpitpatel25/ReadAnyDoc/main/AGENT_SETUP.md
```

## Use

### Parse

```python
result = readanydoc.parse("statement.pdf")
result.blocks          # [Block(type="Table", content="<table>...", bbox=BoundingBox(...)), ...]
result.tables          # the Table blocks
result.markdown        # the whole document as Markdown
result.usage           # model calls, tokens, cost in USD, seconds
result.warnings        # anything that went wrong on a page
```

### Extract into your own types

```python
from pydantic import BaseModel

class Invoice(BaseModel):
    number: str
    issued: str
    total: float

out = readanydoc.extract("invoice.pdf", schema=Invoice)
out.data                      # Invoice(number="INV-2041", issued="2026-03-01", total=1575.0)
out.citations["total"]        # [Citation(content="1,575.00", bbox=BoundingBox(page=1, left=0.81, ...))]
```

The result holds your fields and nothing else; the model writes only those, so a large schema costs what the
answer costs. Opt-in: `review=True` lists values to check (not printed as returned, ambiguous dates, crossed out,
lists shorter than their table; found by code, no model call), `alternatives=True` returns other values the document
gives for a field (a special term that changes a price). See [Extract](https://readanydoc.com/docs/guides/extract/#extras).

A JSON Schema dict works as well as a pydantic class. `instructions=` is the system prompt for the extraction
model; `array_extract=True` processes long documents in parts and merges their lists.

### Choose the mode and the models

| Mode | What it does |
|---|---|
| `engine` (default) | The model reads each page; the engine adds layout, forms, headers/footers, table checks and citations |
| `model-only` | One model read per page and nothing else: cheapest, fastest, no structure beyond what the model writes |

Every model the pipeline uses can be chosen, with its effort level and any further request options:

```python
readanydoc.parse(
    "form.pdf",
    mode="engine",
    model="claude-haiku-5-5", effort="high",                 # page reading (the default)
    model_options={"max_tokens": 32000},                     # sent as given to the provider
    handwriting_model="claude-sonnet-5-5",                   # handwritten pages (the default); None = like any page
)

readanydoc.extract("contract.pdf", schema=Terms,
                 model="claude-haiku-5-5",                   # reads the pages
                 extract_model="claude-sonnet-5-5", extract_effort="high")   # fills the schema
```

Models: any Claude model, OpenAI models (`gpt-...`), or any OpenAI-compatible endpoint written as
`openai_compatible:<model>@<base_url>`. The benchmark numbers above are for Claude Haiku 5.5; other models work
but have not been measured here.

### Command line

```bash
readanydoc parse invoice.pdf --markdown
readanydoc parse scan.pdf --mode model-only --model claude-sonnet-5-5
readanydoc extract invoice.pdf --schema invoice.schema.json
```

### Server (Reducto-compatible API)

```bash
readanydoc serve --port 8000
# or: docker compose up
```

```python
from reducto import Reducto   # Reducto's own SDK, unchanged

client = Reducto(api_key="anything", base_url="http://127.0.0.1:8000")
upload = client.upload(file=Path("invoice.pdf"))
result = client.parse.run(input=upload.file_id)
```

Parse, extract, split, classify, edit, async jobs, webhooks and citations are implemented. Configuration,
security settings and a route-by-route compatibility table: [the documentation](https://readanydoc.com/docs/deploy/configuration/).

Tools that already have a Reducto connector can point it at this server by changing its address: PuffinParse,
RocketRide, ZGI, Corsair and Centaur (settings for each in the [integrations guide](https://readanydoc.com/docs/guides/integrations/)).

### In place of a Docling, MinerU, Unstructured or Tika server

ReadAnyDoc can stand in for a self-hosted Docling server (docling-serve), a MinerU API server, an Unstructured API server, an Apache Tika server or Mistral OCR, with Claude or your own vision model
reading the pages. Each adapter is one file. Apps made for those servers only need the new address:

```bash
pip install "readanydoc[engine]" fastapi uvicorn python-multipart
export ANTHROPIC_API_KEY=sk-ant-... ADAPTER_KEY=choose-a-secret
# from a copy of this repository, or download just the file you need
python examples/docling_serve.py    # answers docling-serve's requests on port 5001
python examples/mineru_api.py       # answers MinerU's requests on port 8004
python examples/unstructured_api.py # answers Unstructured's requests on port 8005
python examples/tika_server.py      # answers Apache Tika's requests on port 9998
python examples/mistral_ocr.py      # answers Mistral OCR's requests on port 8006
```

Or in Docker: `docker compose -f examples/docker-compose.adapters.yml up --build docling-serve` (or `mineru-api`, `unstructured-api`, `tika`, `mistral-ocr`).

**Apps that call a Docling server** use [examples/docling_serve.py](https://github.com/arpitpatel25/ReadAnyDoc/blob/main/examples/docling_serve.py). Setup for each:
[Langflow](https://readanydoc.com/docs/guides/integrations/#langflow),
[RAGFlow](https://readanydoc.com/docs/guides/integrations/#ragflow),
[PrivateGPT](https://readanydoc.com/docs/guides/integrations/#privategpt),
[LangChain4j](https://readanydoc.com/docs/guides/integrations/#langchain4j),
[Apache Camel](https://readanydoc.com/docs/guides/integrations/#apache-camel),
[Label Studio](https://readanydoc.com/docs/guides/integrations/#label-studio),
[OpenRAG](https://readanydoc.com/docs/guides/integrations/#openrag),
[Haystack](https://readanydoc.com/docs/guides/integrations/#haystack),
[Papra and DeepTutor](https://readanydoc.com/docs/guides/integrations/#papra-and-deeptutor-apps-that-call-docling),
[RuoYi-Vue-Pro and yudao-cloud](https://readanydoc.com/docs/guides/integrations/#ruoyi-vue-pro),
[trpc-agent-go](https://readanydoc.com/docs/guides/integrations/#trpc-agent-go),
[OGX](https://readanydoc.com/docs/guides/integrations/#ogx),
[opendataloader-pdf](https://readanydoc.com/docs/guides/integrations/#opendataloader-pdf),
[paperless-gpt, gowall and Synaplan](https://readanydoc.com/docs/guides/integrations/#paperless-gpt-gowall-and-synaplan),
[haiku.rag and JamAIBase](https://readanydoc.com/docs/guides/integrations/#haikurag-and-jamaibase),
[Nextcloud MCP server](https://readanydoc.com/docs/guides/integrations/#nextcloud-mcp-server),
[docling-graph](https://readanydoc.com/docs/guides/integrations/#docling-graph),
[docling-mcp](https://readanydoc.com/docs/guides/integrations/#docling-mcp),
[LangChat](https://readanydoc.com/docs/guides/integrations/#langchat),
[docling-agent](https://readanydoc.com/docs/guides/integrations/#docling-agent),
[docling-pipelines](https://readanydoc.com/docs/guides/integrations/#docling-pipelines),
[Docling Studio](https://readanydoc.com/docs/guides/integrations/#docling-studio),
[Lemma](https://readanydoc.com/docs/guides/integrations/#lemma),
[LaunchStack](https://readanydoc.com/docs/guides/integrations/#launchstack),
[rag.computer](https://readanydoc.com/docs/guides/integrations/#ragcomputer),
[CatWiki](https://readanydoc.com/docs/guides/integrations/#catwiki),
[docbank](https://readanydoc.com/docs/guides/integrations/#docbank),
[Ragvia and Eclaire](https://readanydoc.com/docs/guides/integrations/#ragvia-and-eclaire),
[Wingman](https://readanydoc.com/docs/guides/integrations/#wingman),
[AI4J](https://readanydoc.com/docs/guides/integrations/#ai4j),
[Trenova](https://readanydoc.com/docs/guides/integrations/#trenova),
[CubePlex](https://readanydoc.com/docs/guides/integrations/#cubeplex).

**Apps that call a MinerU server** use [examples/mineru_api.py](https://github.com/arpitpatel25/ReadAnyDoc/blob/main/examples/mineru_api.py). Setup for each:
[WeKnora and Dify](https://readanydoc.com/docs/guides/integrations/#weknora-and-dify-apps-that-call-mineru),
[Cherry Studio and OpenMAIC](https://readanydoc.com/docs/guides/integrations/#cherry-studio-and-openmaic),
[OpenViking](https://readanydoc.com/docs/guides/integrations/#openviking),
[Easy Dataset](https://readanydoc.com/docs/guides/integrations/#easy-dataset),
[LLM Wiki](https://readanydoc.com/docs/guides/integrations/#llm-wiki),
[Taiwan Health MCP](https://readanydoc.com/docs/guides/integrations/#taiwan-health-mcp),
[dsh Paper Reader](https://readanydoc.com/docs/guides/integrations/#dsh-paper-reader),
[MemSlides](https://readanydoc.com/docs/guides/integrations/#memslides),
[MinerU Web](https://readanydoc.com/docs/guides/integrations/#mineru-web),
[KnowFlow](https://readanydoc.com/docs/guides/integrations/#knowflow),
[Loupe](https://readanydoc.com/docs/guides/integrations/#loupe),
[ScholarAIO](https://readanydoc.com/docs/guides/integrations/#scholaraio),
[PaperRead](https://readanydoc.com/docs/guides/integrations/#paperread),
[SAG](https://readanydoc.com/docs/guides/integrations/#sag),
[Knowhere](https://readanydoc.com/docs/guides/integrations/#knowhere),
[Banana Slides](https://readanydoc.com/docs/guides/integrations/#banana-slides),
[LandPPT](https://readanydoc.com/docs/guides/integrations/#landppt),
[PPTAgent](https://readanydoc.com/docs/guides/integrations/#pptagent),
[DeepSlide](https://readanydoc.com/docs/guides/integrations/#deepslide),
[MemoryBear and Bisheng](https://readanydoc.com/docs/guides/integrations/#memorybear-and-bisheng),
[KnowWork](https://readanydoc.com/docs/guides/integrations/#knowwork),
[llm-for-zotero and DEEIX-Chat](https://readanydoc.com/docs/guides/integrations/#llm-for-zotero-and-deeix-chat),
[LaTeXSnipper](https://readanydoc.com/docs/guides/integrations/#latexsnipper),
[Zotero AI Butler and DocuTranslate](https://readanydoc.com/docs/guides/integrations/#zotero-ai-butler-and-docutranslate).

**Apps that call an Unstructured server** use [examples/unstructured_api.py](https://github.com/arpitpatel25/ReadAnyDoc/blob/main/examples/unstructured_api.py): [Flowise, LangChain, Haystack, DeepSearcher and Unstructured's own Python client](https://readanydoc.com/docs/guides/integrations/#apps-that-call-unstructured-flowise-langchain).

**Apps that call an Apache Tika server** use [examples/tika_server.py](https://github.com/arpitpatel25/ReadAnyDoc/blob/main/examples/tika_server.py): [Open WebUI, OpenArchiver, DeepTutor and tika-python](https://readanydoc.com/docs/guides/integrations/#apps-that-call-apache-tika-open-webui-openarchiver-tika-python).

**Apps that call Mistral OCR** use [examples/mistral_ocr.py](https://github.com/arpitpatel25/ReadAnyDoc/blob/main/examples/mistral_ocr.py): [LiteLLM, Bifrost, OmniRoute, PraisonAI, AutoRAG, Sparrow, Open WebUI, RAGFlow and Mistral's own Python client](https://readanydoc.com/docs/guides/integrations/#apps-that-call-mistral-ocr-litellm-open-webui).

The adapters answer the requests these apps make, not every route of docling-serve, MinerU, Unstructured, Tika or Mistral OCR, and they return no images. Each was checked
with the app's own client code; most of the whole apps were not run.

**Other apps, each with its own file or plugin:** [Open WebUI](https://readanydoc.com/docs/guides/integrations/#open-webui), [LibreChat](https://readanydoc.com/docs/guides/integrations/#librechat), [FastGPT](https://readanydoc.com/docs/guides/integrations/#fastgpt),
[AgenticOS](https://readanydoc.com/docs/guides/integrations/#agenticos), [RAG-Anything](https://readanydoc.com/docs/guides/integrations/#rag-anything), [DocETL](https://readanydoc.com/docs/guides/integrations/#docetl) and
[LightRAG](https://github.com/arpitpatel25/ReadAnyDoc/tree/main/integrations/lightrag-readanydoc).

### Inside Claude, Cursor and other assistants (MCP)

```bash
pip install "readanydoc[engine,mcp]"
claude mcp add readanydoc -e ANTHROPIC_API_KEY=your-key -- readanydoc mcp
```

In Claude Code you can install the plugin instead (server plus a skill): `/plugin marketplace add arpitpatel25/ReadAnyDoc`,
then `/plugin install readanydoc@readanydoc`.

Gives the assistant two tools, `parse_document` and `extract_fields` (with citations), on files on your computer.
In Codex CLI: `codex mcp add readanydoc --env ANTHROPIC_API_KEY=your-key -- readanydoc mcp`, plus a
[longer tool time limit](https://readanydoc.com/docs/get-started/mcp/#codex-cli).

In Gemini CLI: `gemini extensions install https://github.com/arpitpatel25/ReadAnyDoc`.

In GitHub Copilot CLI: `copilot plugin marketplace add arpitpatel25/ReadAnyDoc`, then
`copilot plugin install readanydoc-skills@readanydoc` (a skill, no server).

One click, with [uv](https://docs.astral.sh/uv/) installed (put your Anthropic key where it says `your-key`; VS Code asks for it):

[![Add to Cursor](https://cursor.com/deeplink/mcp-install-dark.svg)](https://cursor.com/install-mcp?name=readanydoc&config=eyJjb21tYW5kIjoidXZ4IiwiYXJncyI6WyItLWZyb20iLCJyZWFkYW55ZG9jW2VuZ2luZV0iLCJyZWFkYW55ZG9jIiwibWNwIl0sImVudiI6eyJBTlRIUk9QSUNfQVBJX0tFWSI6InlvdXIta2V5In19)
[![Install in VS Code](https://img.shields.io/badge/VS_Code-Install_Server-0098FF?style=flat-square)](https://insiders.vscode.dev/redirect/mcp/install?name=readanydoc&inputs=%5B%7B%22id%22%3A%22anthropic_key%22%2C%22type%22%3A%22promptString%22%2C%22description%22%3A%22Anthropic%20API%20key%22%2C%22password%22%3Atrue%7D%5D&config=%7B%22command%22%3A%22uvx%22%2C%22args%22%3A%5B%22--from%22%2C%22readanydoc%5Bengine%5D%22%2C%22readanydoc%22%2C%22mcp%22%5D%2C%22env%22%3A%7B%22ANTHROPIC_API_KEY%22%3A%22%24%7Binput%3Aanthropic_key%7D%22%7D%7D)
[![Add to LM Studio](https://files.lmstudio.ai/deeplink/mcp-install-light.svg)](https://lmstudio.ai/install-mcp?name=readanydoc&config=eyJjb21tYW5kIjoidXZ4IiwiYXJncyI6WyItLWZyb20iLCJyZWFkYW55ZG9jW2VuZ2luZV0iLCJyZWFkYW55ZG9jIiwibWNwIl0sImVudiI6eyJBTlRIUk9QSUNfQVBJX0tFWSI6InlvdXIta2V5In19)

Setup for Claude Desktop, Cursor and others: [MCP guide](https://readanydoc.com/docs/get-started/mcp/).

### LangChain and LlamaIndex

```python
from readanydoc.integrations.langchain import ReadAnyDocLoader     # pip install "readanydoc[engine,langchain]"
from readanydoc.integrations.llamaindex import ReadAnyDocReader    # pip install "readanydoc[engine,llamaindex]"
```

One Markdown document per page with its page number. [Guide](https://readanydoc.com/docs/guides/integrations/).

### Test it against what you use now

```bash
readanydoc bench list                                                      # invoices, receipts, filings, contracts, resumes...
readanydoc bench run invoices --systems readanydoc,plain:claude-haiku-5-5,reducto --limit 10
readanydoc bench mine ./my_docs --schema schema.json --answers ./answer_keys   # your own documents
```

Your own keys, a cost estimate before anything runs, scoring by code against answer keys, and an HTML report with
every system's citations on the page. [Guide](https://readanydoc.com/docs/guides/testing/).

## Eval sets from your own documents

You probably already hold an answer key: the values your team typed or approved for past documents. Turn them into
an eval set and score any parser on it, by code, on your machine:

```bash
readanydoc evals init my-invoices --docs ./invoices --truth export.csv    # documents + your records
readanydoc evals run my-invoices                                          # ReadAnyDoc on it
readanydoc evals run my-invoices --outputs ./other_parser_results         # or results you already have
```

```python
r = readanydoc.extract("invoice.pdf", Invoice, eval_set="my-invoices")    # capture from live use
readanydoc.evals.add_feedback(r.id, expected={"total": 1575.0})           # a checked value becomes a test case
```

Public sets run the same way (`readanydoc evals list`). Guide:
[Eval sets from your own documents](https://readanydoc.com/docs/guides/evals/).

## How it works

Each page goes through a fixed sequence of stages (`readanydoc/pipeline/`): intake (file type, pages), triage
(digital or scanned, rotation), layout (an open layout model on CPU), read (the vision model; zoomed re-reads of
scanned pages where two reads must agree before a character changes; handwritten pages to a stronger model),
verify (table grids and printed totals checked without a model), ground (word and cell positions, block types,
form fields), assemble and shape (the requested output format). Nothing the model wrote is changed without
independent evidence. Design decisions and their reasons: [docs/decisions.md](https://github.com/arpitpatel25/ReadAnyDoc/blob/main/docs/decisions.md).

## Limits

- Slower than Reducto: 20-50 s per page here against about 4 s.
- About 1% of pages in large public benchmarks are declined by the model provider (content filtering). Those
  pages fall back to plain OCR text at `low` confidence, or to a second model if you set
  `READANYDOC_REFUSAL_READER`; the response says so in `warnings`.
- Confidence is a tier from how a value was found on the page; for extracted values the score is measured on
  benchmarks (10-Qs: values marked high 94% right, low 79%), not a guarantee for other document kinds.

## Comparisons and guides

Compared with other tools (measured where we ran it, labelled where we did not):
[Reducto](https://readanydoc.com/docs/compare/reducto/) ·
[LlamaParse](https://readanydoc.com/docs/compare/llamaparse/) ·
[Docling, Marker and MinerU](https://readanydoc.com/docs/compare/open-source-parsers/) ·
[Mistral OCR](https://readanydoc.com/docs/compare/mistral-ocr/) ·
[Unstructured](https://readanydoc.com/docs/compare/unstructured/) ·
[Textract, Azure and Google Document AI](https://readanydoc.com/docs/compare/cloud-document-ai/) ·
[Unsiloed AI](https://readanydoc.com/docs/compare/unsiloed/) ·
[Claude on its own](https://readanydoc.com/docs/compare/claude-vs-reducto/) ·
[MCP servers for PDFs](https://readanydoc.com/docs/compare/pdf-mcp-servers/) ·
[Chunkr alternatives](https://readanydoc.com/docs/compare/chunkr-alternatives/) ·
[all comparisons](https://readanydoc.com/docs/compare/)

How-to guides with working Python:
[scanned invoices to JSON](https://readanydoc.com/docs/use-cases/scanned-invoices-to-json/) ·
[bank statements to JSON](https://readanydoc.com/docs/use-cases/bank-statements-to-json/) ·
[check extracted numbers before saving](https://readanydoc.com/docs/use-cases/check-extracted-numbers/) ·
[show where a value came from on the page](https://readanydoc.com/docs/use-cases/show-source-on-page/) ·
[scanned documents and handwriting](https://readanydoc.com/docs/use-cases/scanned-documents/) ·
[pricing and licence](https://readanydoc.com/docs/resources/pricing/)

## Documentation

| | |
|---|---|
| [BENCHMARKS.md](https://github.com/arpitpatel25/ReadAnyDoc/blob/main/BENCHMARKS.md) | full results against Reducto, cost, method, caveats; per-document scores in [results/](https://github.com/arpitpatel25/ReadAnyDoc/tree/main/results/) |
| [docs/story.md](https://github.com/arpitpatel25/ReadAnyDoc/blob/main/docs/story.md) | the whole story: the idea, how we measured, the parser, the extractor, two stages or one, what we learned |
| [docs/research/journey.md](https://github.com/arpitpatel25/ReadAnyDoc/blob/main/docs/research/journey.md) | the parser research record: every stage, every experiment, what was kept and dropped and why |
| [docs/research/extraction.md](https://github.com/arpitpatel25/ReadAnyDoc/blob/main/docs/research/extraction.md) | the extraction research record: structured output, caching, page parts, citations, one stage |
| [docs/decisions.md](https://github.com/arpitpatel25/ReadAnyDoc/blob/main/docs/decisions.md) | every design decision with its reason |
| [Documentation](https://readanydoc.com/docs/) | guides, API reference, configuration, migrating from Reducto |
| [examples/](https://github.com/arpitpatel25/ReadAnyDoc/tree/main/examples/) | runnable scripts |
| [AGENTS.md](https://github.com/arpitpatel25/ReadAnyDoc/blob/main/AGENTS.md), [llms.txt](https://github.com/arpitpatel25/ReadAnyDoc/blob/main/llms.txt) | a map of the repo for AI agents; point your agent at it to ask questions |

## Community
> If ReadAnyDoc saved you time, a [star on GitHub](https://github.com/arpitpatel25/ReadAnyDoc) helps other developers find it.


Questions, ideas and what you built: [GitHub Discussions](https://github.com/arpitpatel25/ReadAnyDoc/discussions).
Bugs: [open an issue](https://github.com/arpitpatel25/ReadAnyDoc/issues/new/choose). Release news: watch the
repository (*Watch, Custom, Releases*).

## Contributing

See [CONTRIBUTING.md](https://github.com/arpitpatel25/ReadAnyDoc/blob/main/CONTRIBUTING.md). Security reports: [SECURITY.md](https://github.com/arpitpatel25/ReadAnyDoc/blob/main/SECURITY.md).

## Pricing and license

ReadAnyDoc is free. The license is Apache-2.0: no subscription, no per-page fee, no paid tier. You pay only your
own model provider for the pages it reads, about $0.003-0.005 a page with the default settings
([pricing in full](https://readanydoc.com/docs/resources/pricing/)). The layout model (Docling "heron") and the
PP-OCR weights are Apache-2.0 too.

Consulting is available if you want help setting ReadAnyDoc up for your documents or pipeline: arpit@readanydoc.com.
