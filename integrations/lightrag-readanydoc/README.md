# lightrag-readanydoc

A [LightRAG](https://github.com/HKUDS/LightRAG) parser engine that reads documents with
[ReadAnyDoc](https://readanydoc.com/), the open-source (Apache-2.0) document parser. Use it for scans, photos and
PDFs with hard tables, next to LightRAG's own engines.

ReadAnyDoc runs in the LightRAG process. Pages are read by a vision model on your own model account (Claude Haiku 5.5
by default), so there is no parsing service to run or sign up for.

## Install

Into the same environment as LightRAG 1.5.8 or later, on Python 3.12 or 3.13:

```bash
pip install "lightrag-readanydoc @ git+https://github.com/arpitpatel25/ReadAnyDoc#subdirectory=integrations/lightrag-readanydoc"   # from GitHub until the package is on PyPI
export ANTHROPIC_API_KEY=...
```

It also needs Tesseract for scans: `brew install tesseract` or `apt install tesseract-ocr`. The layout and OCR weights
(about 200 MB) download on first use.

## Use

LightRAG finds the engine by itself. Say which files go to it in LightRAG's `.env`:

```bash
LIGHTRAG_PARSER="pdf:readanydoc,png:readanydoc,jpg:readanydoc"
```

Or for one file, by name: `report.[readanydoc].pdf`. To look at the result without indexing anything (needs `lightrag-hku[api]`):

```bash
python -m lightrag.parser.cli report.pdf --engine readanydoc
```

It handles `pdf`, `png`, `jpg`, `jpeg`, `tif`, `tiff`, `webp`, `docx`, `pptx` and `xlsx`.

## What LightRAG gets

- One block per heading with the text under it, and the headings above it.
- Tables as HTML with merged cells kept, listed in LightRAG's tables file.
- A box on the page for every paragraph and table (0-1000 of the page, from the top left).
- Page headers, footers and page numbers are left out.
- Figures come as a short text note, not as image files.

## Good to know

- It is slow: typically 20 to 50 seconds a page, and about $0.003-0.005 a page on Claude Haiku 5.5.
- The result is saved next to LightRAG's parsed files, so indexing the same file again does not pay again,
  unless the model could not read some page the first time.
  `LIGHTRAG_FORCE_REPARSE_READANYDOC=true` reads it again.
- If some pages gave no text, the rest is indexed and the page numbers are in the document's metadata as
  `readanydoc_pages_without_text`. If no page gave text, the document is marked FAILED.
- Without a model key, a PDF falls back to its own text layer, with a warning in the metadata.

| Setting | What it does |
|---|---|
| `READANYDOC_LIGHTRAG_MODE=model-only` | faster and cheaper, without positions |
| `READANYDOC_LIGHTRAG_MODEL` | another model, named as in [Choose models](https://readanydoc.com/docs/concepts/models/) |
| `MAX_PARALLEL_PARSE_READANYDOC` | documents read at the same time (default 1) |

Docs: https://readanydoc.com/docs/guides/integrations/#lightrag · Source and issues: https://github.com/arpitpatel25/ReadAnyDoc
