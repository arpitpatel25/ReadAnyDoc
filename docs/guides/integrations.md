---
title: LangChain PDF loader with page numbers, tables and source boxes (ReadAnyDocLoader), and a LlamaIndex reader
description: ReadAnyDocLoader is a LangChain document loader for PDFs, scans and Office files. One Document per page with its page number, tables kept as HTML, scanned pages read, and with split="block" a box on the page for every block. LlamaIndex reader included.
---

# LangChain PDF loader with page numbers, tables and source boxes

`ReadAnyDocLoader` (`pip install langchain-readanydoc`) is a LangChain document loader for PDFs, scans, photos and
Office files. Every Document carries its page number. Tables stay tables (HTML inside the Markdown) instead of loose
lines of numbers, and scanned pages are read like text pages. With `split="block"` every block also carries its box
on the page, so an answer can cite the exact spot it came from. It is open source (Apache-2.0) and runs on your own
Anthropic key, about $0.003-0.005 a page. The same package works as a LlamaIndex reader.

It is listed on LangChain's [integrations page](https://docs.langchain.com/oss/python/integrations/providers/all_providers).

## LangChain

```bash
pip install langchain-readanydoc
```

```python
from langchain_readanydoc import ReadAnyDocLoader

docs = ReadAnyDocLoader("report.pdf").load()          # one Document per page
docs[0].metadata                                       # {"source": "report.pdf", "page": 1}
```

`langchain-readanydoc` is the LangChain package ([PyPI](https://pypi.org/project/langchain-readanydoc/)); it installs
ReadAnyDoc with the engine. A list of files works too: `ReadAnyDocLoader(["a.pdf", "b.docx"])`. The same loader is
also inside the main package as `readanydoc.integrations.langchain.ReadAnyDocLoader`
(`pip install "readanydoc[engine,langchain]"`).

### Page numbers and a box for every block

```python
docs = ReadAnyDocLoader("report.pdf", split="block").load()   # one Document per title, paragraph, table...
docs[3].metadata
# {"source": "report.pdf", "page": 2, "block_type": "Table",
#  "bbox": [0.08, 0.41, 0.84, 0.22], "confidence": "high"}
```

`bbox` is `[left, top, width, height]` as fractions of the page width and height, so a viewer can highlight the source of an answer on any page size.

Tables arriving as loose lines from another loader? [Why, and three fixes](../use-cases/langchain-garbled-tables.md).

## LlamaIndex

```bash
pip install "readanydoc[engine,llamaindex]"
```

```python
from llama_index.core import SimpleDirectoryReader, VectorStoreIndex
from readanydoc.integrations.llamaindex import ReadAnyDocReader

reader = ReadAnyDocReader()
docs = SimpleDirectoryReader("contracts/", file_extractor={".pdf": reader, ".docx": reader}).load_data()
index = VectorStoreIndex.from_documents(docs)
```

## Options

| Argument | Values |
|---|---|
| `split` | `"page"` (default), `"block"` (one document per title, paragraph, table...; metadata adds `block_type`, `bbox`, `confidence`), `"document"` (the whole file) |
| any `readanydoc.parse` argument | `mode="model-only"`, `model=...`, `pages=[1, 2]`, ... |

The first document of a file carries `warnings` in its metadata when there are any (a page the provider declined,
an illegible value). Typed extraction with citations is not part of the loaders; call
[`readanydoc.extract`](extract.md) for that.
