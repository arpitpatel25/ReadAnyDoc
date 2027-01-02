# Parse

Parse turns a document into typed blocks with positions: titles, text, tables, form fields (key/value), figures,
headers, footers and page numbers, plus Markdown and chunks ready for an LLM or a search index.

## Python

```python
import readanydoc

result = readanydoc.parse(
    "statement.pdf",
    mode="engine",            # or "model-only"
    pages=[1, 2, 5],          # 1-based; default all pages
    citations=True,           # word and cell positions
    options={                 # any Reducto parse option, as in the HTTP API
        "formatting": {"table_output_format": "md"},
        "retrieval": {"chunking": {"chunk_mode": "page"}},
    },
    timeout=600,              # seconds; raises readanydoc.pipeline.PipelineTimeout
)
```

| Result | What it holds |
|---|---|
| `result.blocks` | `list[Block]`: `type`, `content`, `bbox` (page, left, top, width, height as fractions), `confidence` |
| `result.tables` | the `Table` blocks |
| `result.markdown` | the whole document as Markdown |
| `result.pages` | number of pages parsed |
| `result.usage` | `calls`, `input_tokens`, `output_tokens`, `cost_usd`, `seconds`, `by_model` |
| `result.warnings` | one line per problem: a page the provider would not return, a missing layout model, a failed check. Pages are counted from 0 here: `page 0` is the first page parsed |
| `result.raw` | the full Reducto-shaped response |

Bytes work too: `readanydoc.parse(data, filename="scan.png")`.

A file that cannot be opened (damaged, wrong password, unsupported type) raises `readanydoc.intake.IntakeError`
before any model is called; a problem on one page is reported in `result.warnings` instead. [All errors](../reference/python.md#errors)

Set `ANTHROPIC_API_KEY` first, or [choose another model](../concepts/models.md). A missing or wrong key does not raise an
error: a PDF with its own text comes back as plain text from that layer, and the reason is in `result.warnings`. Check
the warnings before you save a result
([how to check](../get-started/quickstart.md#check-that-the-model-actually-read-the-page)).

## HTTP

```bash
curl -s -X POST http://localhost:8000/parse -H "content-type: application/json" -d '{
  "input": "https://example.com/statement.pdf",
  "formatting": {"table_output_format": "md", "add_page_markers": true},
  "retrieval": {"chunking": {"chunk_mode": "section"}, "filter_blocks": ["Header", "Footer"]},
  "settings": {"page_range": {"start": 1, "end": 3}, "return_citations": true}
}'
```

## Options

| Option | Values | Notes |
|---|---|---|
| `retrieval.chunking.chunk_mode` | `disabled`, `page`, `block`, `section`, `page_sections`, `variable` | Same rules as Reducto; chunks repeat the headings they sit under |
| `retrieval.chunking.chunk_size`, `chunk_overlap` | numbers | For `variable` chunks; overlap in characters |
| `retrieval.filter_blocks` | block types | Filtered blocks stay listed but leave `content` / `embed` |
| `retrieval.embedding_optimized` | bool | Tables get a model-written summary in `embed` |
| `formatting.table_output_format` | `html`, `md`, `json`, `csv`, `dynamic`, `jsonbbox` | `dynamic` = Markdown for small simple tables, HTML otherwise |
| `formatting.add_page_markers` | bool | `[[START OF PAGE n]]` markers |
| `formatting.merge_tables` | bool | Consecutive tables with the same columns merge |
| `formatting.include` | `hyperlinks`, `comments`, `change_tracking` | DOCX, PPTX and PDF annotations |
| `settings.page_range` | object, list, ints, sheet names | Out-of-range is a 400 error |
| `settings.document_password` | string | Wrong or missing gives 442 |
| `settings.return_images` | `figure`, `table` | `image_url` crops on those blocks |
| `settings.return_citations` | bool | Word and cell positions |
| `settings.return_ocr_data` | bool | `result.ocr.words` / `lines` |
| `settings.extract_document_properties` | bool | Title, author and so on from PDF / DOCX |
| `settings.embed_pdf_metadata` | bool | `pdf_url`: a searchable copy of the PDF with our text layer |
| `settings.persist_results`, `force_url_result` | bool | Keep the result past the expiry, or always return a URL |
| `enhance.agentic` | `[{scope, prompt}]` for `figure`, `table`, `text` | A prompt applied to every block of that type, edited in place |
| `enhance.advanced_chart_agent` | bool | Chart data extracted from figures, with consistency checks |
| `enhance.read_figures` | bool, default `false` | Every figure read in full: see [Figures](#figures) |
| `spreadsheet.*` | `clustering`, `split_large_tables`, `include`, `exclude`, `max_cell_count` | Excel and CSV handling |

The full field-by-field comparison with Reducto is in [Compatibility](../migrate/compatibility.md).

## Figures

By default a figure becomes one `Figure` block with a one-line note saying what it is. That is enough when the
document's content is in its text and tables. When the content is in the figures (the arrows of a flowchart, the
numbers of a chart, the boxes of an organisation chart), switch on `read_figures`:

```python
result = readanydoc.parse("guideline.pdf", read_figures=True)
data = readanydoc.extract("guideline.pdf", schema, read_figures=True)
```

```bash
readanydoc parse guideline.pdf --read-figures
```

Over HTTP it is `"enhance": {"read_figures": true}` on `/parse`, and the same under `"parsing"` on `/extract`. The MCP
tools `parse_document` and `extract_fields` take `read_figures` too.

Each figure is then cut out of the page and read on its own, and its `Figure` block holds what the figure says:

- **Connections** (flowcharts, decision trees, organisation charts, system diagrams): a list with one line per
  arrow, `- Credit check -> Approve loan [Yes]`.
- **Values** (bar, line and pie charts, timelines, tables printed as images): a Markdown table. Printed numbers are
  copied; a value that had to be read off an axis is marked `(estimated)`, and the block has `estimated` set.
- **Other text** in the figure, transcribed.

There is one instruction for every kind of figure, not one per chart type. A logo or a photograph still gets one
sentence.

What to know before switching it on:

- **Cost:** one more model call per figure, about half the price of reading a page. Pages without figures cost and read
  exactly as before.
- **Which figures:** the ones the layout model marks as pictures and that cover at least 1.5% of the page, so
  logos and icons are skipped. At most 50 per document, largest first (`READANYDOC_READ_FIGURES_MAX`); the result
  carries a warning when some were left out.
- **What it replaces:** the reader's note about the figure, and the labels it had copied out of the figure one by
  one, become the one `Figure` block. If the reading says less than the page already did, the page is left as it
  was.
- **Scans and photos** work the same way: the figure is read from the page image.
- **Estimates:** values read from a position (a bar with no number on it, the months of a timeline) are the weak
  case. Treat anything marked `(estimated)` as approximate.
- It does not change `enhance.advanced_chart_agent` or a figure prompt of your own (`enhance.agentic`): a figure one
  of those answered is left to it.

## Block types

`Title`, `Section Header`, `Text`, `List Item`, `Table`, `Key Value`, `Figure`, `Header`, `Footer`, `Page Number`,
`Comment`, `Signature`. Each block has a `confidence` of `high` or `low` (see
[Citations and confidence](../concepts/citations.md)).
