# llama-index-readers-readanydoc

A [LlamaIndex](https://www.llamaindex.ai/) reader for [ReadAnyDoc](https://readanydoc.com/), the open-source
(Apache-2.0) document parser. It turns PDFs, scans, photos and Office files into Markdown `Document`s, one per
page, each with its page number so an answer can point back to where it came from.

ReadAnyDoc runs on your own machine. Pages are read by a vision model on your own model account (Claude Haiku 5.5
by default), so there is no parsing service to sign up for and your files are not uploaded to one.

## Install

```bash
pip install "llama-index-readers-readanydoc @ git+https://github.com/arpitpatel25/ReadAnyDoc#subdirectory=integrations/llama-index-readers-readanydoc"   # from GitHub until the package is on PyPI
export ANTHROPIC_API_KEY=...        # the default model is Claude Haiku 5.5
```

It also needs Tesseract for scans: `brew install tesseract` or `apt install tesseract-ocr`. The layout and OCR
weights (about 200 MB) download on first use, so the first parse takes a few minutes longer. Python 3.12 or 3.13.

## Use

```python
from llama_index.readers.readanydoc import ReadAnyDocReader

docs = ReadAnyDocReader().load_data("report.pdf")     # one Document per page

docs[0].text        # Markdown, tables as HTML
docs[0].metadata    # {"source": "report.pdf", "page": 1}
```

For a folder, as a file extractor:

```python
from llama_index.core import SimpleDirectoryReader, VectorStoreIndex

reader = ReadAnyDocReader()
docs = SimpleDirectoryReader("contracts/", file_extractor={".pdf": reader, ".docx": reader, ".jpg": reader}).load_data()
index = VectorStoreIndex.from_documents(docs)
```

## Options

| Argument | What it does |
|---|---|
| `split="page"` | one Document per page (default) |
| `split="block"` | one Document per title, paragraph, table and so on; metadata adds `block_type`, `bbox` and `confidence` |
| `split="document"` | the whole file as one Document |
| `mode="model-only"` | faster and cheaper, without block positions |
| `pages=[1, 2]` | only these pages |

## Links

Docs: https://readanydoc.com/docs/guides/integrations/ · Source and issues: https://github.com/arpitpatel25/ReadAnyDoc
