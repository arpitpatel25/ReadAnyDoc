# readanydoc-haystack

A [Haystack](https://haystack.deepset.ai/) converter for [ReadAnyDoc](https://readanydoc.com/), the open-source
(Apache-2.0) document parser. It turns PDFs, scans, photos and Office files into Markdown `Document`s, one per
page, each with its page number so an answer can point back to where it came from.

ReadAnyDoc runs on your own machine. Pages are read by a vision model on your own model account (Claude Haiku 5.5
by default), so there is no parsing service to sign up for and your files are not uploaded to one.

## Install

```bash
pip install "readanydoc-haystack @ git+https://github.com/arpitpatel25/ReadAnyDoc#subdirectory=integrations/readanydoc-haystack"   # from GitHub until the package is on PyPI
export ANTHROPIC_API_KEY=...        # the default model is Claude Haiku 5.5
```

It also needs Tesseract for scans: `brew install tesseract` or `apt install tesseract-ocr`. The layout and OCR
weights (about 200 MB) download on first use, so the first parse takes a few minutes longer. Python 3.12 or 3.13.

## Use

```python
from haystack_integrations.components.converters.readanydoc import ReadAnyDocConverter

docs = ReadAnyDocConverter().run(sources=["report.pdf"])["documents"]   # one Document per page

docs[0].content    # Markdown, tables as HTML
docs[0].meta       # {"source": "report.pdf", "page": 1}
```

In an indexing pipeline:

```python
from haystack import Pipeline
from haystack.components.writers import DocumentWriter
from haystack.document_stores.in_memory import InMemoryDocumentStore
from haystack_integrations.components.converters.readanydoc import ReadAnyDocConverter

store = InMemoryDocumentStore()
pipe = Pipeline()
pipe.add_component("converter", ReadAnyDocConverter())
pipe.add_component("writer", DocumentWriter(document_store=store))
pipe.connect("converter.documents", "writer.documents")

pipe.run({"converter": {"sources": ["q3-report.pdf", "contract.docx", "scan.jpg"]}})
```

## Options

| Argument | What it does |
|---|---|
| `split="page"` | one Document per page (default) |
| `split="block"` | one Document per title, paragraph, table and so on; meta adds `block_type`, `bbox` and `confidence` |
| `split="document"` | the whole file as one Document |
| `parse_kwargs={"mode": "model-only"}` | faster and cheaper, without block positions |
| `parse_kwargs={"pages": [1, 2]}` | only these pages |

`run(sources, meta=None)`: `meta` is one dict added to every Document, or a list with one dict per source.
A file that cannot be read is logged and skipped.

With `pages=[3, 4]`, `page` in `meta` counts within the pages you asked for, so page 3 of the file is `page: 1`.
A scan the model could not read, for example because of a missing or wrong key, gives no Documents and raises no error.

## Links

Docs: https://readanydoc.com/docs/guides/integrations/ · Source and issues: https://github.com/arpitpatel25/ReadAnyDoc
