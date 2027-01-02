---
title: LangChain PDF loader with page numbers, tables and source boxes (ReadAnyDocLoader), and a LlamaIndex reader
description: ReadAnyDocLoader is a LangChain document loader for PDFs, scans and Office files. One Document per page with its page number, tables kept as HTML, scanned pages read, and with split="block" a box on the page for every block. LlamaIndex reader included. Also how to use ReadAnyDoc in place of a Docling, MinerU, Unstructured or Apache Tika server.
---

# LangChain PDF loader with page numbers, tables and source boxes

`ReadAnyDocLoader` (`pip install langchain-readanydoc`) is a LangChain document loader for PDFs, scans, photos and
Office files. Every Document carries its page number. Tables stay tables (HTML inside the Markdown) instead of loose
lines of numbers, and scanned pages are read like text pages. With `split="block"` every block also carries its box
on the page, so an answer can cite the exact spot it came from. It is open source (Apache-2.0) and runs on your own
Anthropic key, about $0.003-0.005 a page. The same package works as a LlamaIndex reader.

It is listed on LangChain's [integrations page](https://docs.langchain.com/oss/python/integrations/providers/all_providers)
and in its [document loaders list](https://docs.langchain.com/oss/python/integrations/document_loaders).

Using an app that calls a Docling or MinerU server, such as Langflow, RAGFlow, PrivateGPT or Dify? ReadAnyDoc can take that server's place:
see [apps that call Docling](#papra-and-deeptutor-apps-that-call-docling) and
[apps that call MinerU](#weknora-and-dify-apps-that-call-mineru).
For Flowise and other apps with an Unstructured address, see
[apps that call Unstructured](#apps-that-call-unstructured-flowise-langchain).
For OpenArchiver, tika-python and other apps with a Tika address, see
[apps that call Apache Tika](#apps-that-call-apache-tika-open-webui-openarchiver-tika-python).
For LiteLLM and other apps with a Mistral OCR address, see
[apps that call Mistral OCR](#apps-that-call-mistral-ocr-litellm-open-webui).

All five stand-ins also run in Docker, from a copy of the repository:

```bash
git clone --depth 1 https://github.com/arpitpatel25/ReadAnyDoc && cd ReadAnyDoc
export ANTHROPIC_API_KEY=sk-ant-... ADAPTER_KEY=choose-a-secret
docker compose -f examples/docker-compose.adapters.yml up --build docling-serve   # http://127.0.0.1:5001
docker compose -f examples/docker-compose.adapters.yml up --build mineru-api      # http://127.0.0.1:8004
docker compose -f examples/docker-compose.adapters.yml up --build unstructured-api # http://127.0.0.1:8005
docker compose -f examples/docker-compose.adapters.yml up --build tika            # http://127.0.0.1:9998
docker compose -f examples/docker-compose.adapters.yml up --build mistral-ocr     # http://127.0.0.1:8006
```

The ports are open to your own machine only. An app in another container can use `http://docling-serve:5001`,
`http://mineru-api:8004`, `http://unstructured-api:8005`, `http://tika:9998` or `http://mistral-ocr:8006` once it joins the `readanydoc-adapters_default` network.

## LangChain

```bash
pip install langchain-readanydoc
export ANTHROPIC_API_KEY=...   # your own key; pages go only to Anthropic
```

Set the key first. Without it the loader does not raise: a PDF with its own text falls back to that text layer
and a scan comes back empty, with a warning in the first Document's metadata
([how to check](../get-started/quickstart.md#check-that-the-model-actually-read-the-page)).

```python
from langchain_readanydoc import ReadAnyDocLoader

docs = ReadAnyDocLoader("report.pdf").load()          # one Document per page
docs[0].metadata                                       # {"source": "report.pdf", "page": 1}
```

`langchain-readanydoc` is the LangChain package ([PyPI](https://pypi.org/project/langchain-readanydoc/)); it installs
ReadAnyDoc with the engine. A list of files works too: `ReadAnyDocLoader(["a.pdf", "b.docx"])`. The same loader is
also inside the main package as `readanydoc.integrations.langchain.ReadAnyDocLoader`
(`pip install "readanydoc[engine,langchain]"`).

Reading only some pages, in LangChain, LlamaIndex or Haystack: with `pages=[3, 4]` the `page` in the metadata counts
within the pages you asked for, so page 3 of the file says `page: 1`. Put the file's own number back before you cite it,
and stop when nothing was read:

```python
pages = [3, 4]
docs = ReadAnyDocLoader("report.pdf", pages=pages).load()
if not docs:
    raise RuntimeError("nothing was read: check the model key")   # a scan with a wrong key gives an empty list
for doc in docs:
    doc.metadata["page"] = pages[doc.metadata["page"] - 1]         # 3 and 4, as in the file
```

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

## Haystack

A converter component for [Haystack](https://haystack.deepset.ai/) pipelines: one `Document` per page, Markdown with
tables as HTML, the page number in `meta`.

```bash
pip install "readanydoc-haystack @ git+https://github.com/arpitpatel25/ReadAnyDoc#subdirectory=integrations/readanydoc-haystack"   # from GitHub until it is on PyPI
```

```python
from haystack_integrations.components.converters.readanydoc import ReadAnyDocConverter

docs = ReadAnyDocConverter().run(sources=["report.pdf"])["documents"]
docs[0].meta       # {"source": "report.pdf", "page": 1}
```

A full indexing pipeline with a retriever is in
[examples/haystack_pipeline.py](https://github.com/arpitpatel25/ReadAnyDoc/blob/main/examples/haystack_pipeline.py).

### Already using Haystack's DoclingServeConverter?

Point it at our [Docling adapter](#papra-and-deeptutor-apps-that-call-docling) and keep the rest of your pipeline:

```python
from haystack.utils import Secret
from haystack_integrations.components.converters.docling_serve import DoclingServeConverter

converter = DoclingServeConverter(
    base_url="http://127.0.0.1:5001",
    api_key=Secret.from_token("choose-a-secret"),  # same as ADAPTER_KEY
    mode="async",
    job_timeout=3600,                              # one hour; reading takes 20 to 50 seconds a page
)
documents = converter.run(sources=["report.pdf"])["documents"]
```

Markdown (the default) and `ExportType.JSON` work; plain text and web addresses as sources do not. We checked this on
25 December 2026 with `docling-serve-haystack` 2.0.0, using a ready-made reading of a PDF, a damaged file and a wrong key.

## LightRAG

`lightrag-readanydoc` adds ReadAnyDoc to [LightRAG](https://github.com/HKUDS/LightRAG) as a parser engine, next to its
own ones. LightRAG gets headings, tables with merged cells and a box on the page for every paragraph.

```bash
pip install "lightrag-readanydoc @ git+https://github.com/arpitpatel25/ReadAnyDoc#subdirectory=integrations/lightrag-readanydoc"
export ANTHROPIC_API_KEY=sk-ant-...
```

Then choose which files go to it in LightRAG's `.env`, or name one file `report.[readanydoc].pdf`:

```bash
LIGHTRAG_PARSER="pdf:readanydoc,png:readanydoc,jpg:readanydoc"
```

Pages go to Claude on your own key by default, and reading is slow: typically 20 to 50 seconds a page. The result is
saved next to LightRAG's parsed files, so indexing a file again does not pay again. Needs LightRAG 1.5.8 or later and
Python 3.12 or 3.13. Settings are in the
[package README](https://github.com/arpitpatel25/ReadAnyDoc/tree/main/integrations/lightrag-readanydoc).

## RAG-Anything

[RAG-Anything](https://github.com/HKUDS/RAG-Anything) accepts your own parser class. One file from our examples registers
ReadAnyDoc under the name `readanydoc`; tables go to RAG-Anything's table processing.

```bash
pip install raganything "readanydoc[engine]"       # Python 3.12 or 3.13
curl -O https://raw.githubusercontent.com/arpitpatel25/ReadAnyDoc/main/examples/rag_anything.py
export ANTHROPIC_API_KEY=sk-ant-...
```

```python
import rag_anything                                # registers the parser
from raganything import RAGAnything, RAGAnythingConfig

rag = RAGAnything(config=RAGAnythingConfig(parser="readanydoc"), llm_model_func=llm, embedding_func=embeddings)
await rag.process_document_complete(file_path="report.pdf")
```

Pages go to Claude on your own key by default, and reading is slow: typically 20 to 50 seconds a page. Figures come as a
short text note, not as image items. A file with no readable text raises an error with the reason.

We checked this on 24 December 2026 with RAG-Anything 1.4.4, stand-in language and embedding models, a text PDF, a table,
a scan without a model key and a damaged file. No page was read by a model.

## Open WebUI

[Open WebUI](https://github.com/open-webui/open-webui) can hand uploaded files to an outside parser through its
[External extraction engine](https://docs.openwebui.com/features/knowledge/external-extraction). A small adapter in our
examples answers those requests with ReadAnyDoc: each page comes back as its own document, with its page number.

```bash
pip install "readanydoc[engine]" fastapi uvicorn
curl -O https://raw.githubusercontent.com/arpitpatel25/ReadAnyDoc/main/examples/open_webui.py
export ANTHROPIC_API_KEY=sk-ant-...
export ADAPTER_KEY=choose-a-secret
python open_webui.py                               # http://127.0.0.1:8001
```

In Open WebUI, open **Settings > Documents** (admin section), set **Content Extraction Engine** to **External**, and
fill in:

- **Document Loader URL**: `http://127.0.0.1:8001`, without `/process`.
- **API Key**: your `ADAPTER_KEY`. With this field empty, Open WebUI silently uses its built-in parser.

If Open WebUI runs in Docker, `127.0.0.1` is its own container. Start the adapter with `HOST=0.0.0.0` on a network you
trust and use `http://host.docker.internal:8001`.

Good to know:

- Pages go to Claude on your own key by default, for every user who uploads a file.
- It is slow: typically 20 to 50 seconds a page, and the upload waits until it is done.
- Copies of the adapter from before 26 December 2026 sent page numbers one too high, so a citation opened the page after the
  right one. Download it again and upload the files again to correct them.
- If no page could be read, the upload fails with the reason. If only some pages failed, the rest is indexed and the
  adapter's log names the missing pages.

We checked this on 23 December 2026 by running Open WebUI's own loader code against the adapter, with a text PDF, a scan
without a model key, an unknown file type and a wrong key. We did not run the whole Open WebUI app.

[HaloWebUI](https://github.com/ztx888/HaloWebUI), which is built on Open WebUI, has the same external engine and works with
the same adapter. Use that rather than its MinerU option, whose local mode sends no API key. We checked its loader code on
25 December 2026 with a ready-made reading, a damaged file and a wrong key.

## LibreChat

[LibreChat](https://github.com/danny-avila/LibreChat) can send files to any OCR service that answers in Mistral's OCR
format ([its settings](https://www.librechat.ai/docs/configuration/librechat_yaml/object_structure/ocr)). A small
adapter in our examples answers those requests with ReadAnyDoc, one Markdown text per page.

```bash
pip install "readanydoc[engine]" fastapi uvicorn
curl -O https://raw.githubusercontent.com/arpitpatel25/ReadAnyDoc/main/examples/librechat.py
export ANTHROPIC_API_KEY=sk-ant-...
export ADAPTER_KEY=choose-a-secret
python librechat.py                                # http://127.0.0.1:8002
```

In `librechat.yaml`, with the same secret as `READANYDOC_ADAPTER_KEY` in LibreChat's `.env`:

```yaml
ocr:
  strategy: "azure_mistral_ocr"                    # sends the file in one request; nothing goes to Azure or Mistral
  baseURL: "http://127.0.0.1:8002/v1"
  apiKey: "${READANYDOC_ADAPTER_KEY}"
  allowedAddresses:
    - "127.0.0.1:8002"                             # LibreChat blocks private addresses unless listed
timeouts:
  ocrMs: 3600000                                   # one hour; the default is 5 minutes
```

If LibreChat runs in Docker, `127.0.0.1` is its own container. Start the adapter with `HOST=0.0.0.0` on a network you
trust and use `host.docker.internal:8002` in both places.

Good to know:

- LibreChat uses OCR for files added with **Upload as Text** and for an agent's **File Context**.
- Pages go to Claude on your own key by default, for every user who uploads a file.
- It is slow: typically 20 to 50 seconds a page, so a long PDF needs the longer timeout above.
- If the adapter fails, LibreChat can fall back to its built-in text extraction without telling the user. The reason is
  in LibreChat's log, and pages that could not be read are named in the adapter's log.

We checked this on 24 December 2026 by running the OCR code from LibreChat v0.8.9 against the adapter, with a text PDF, a
scan without a model key, a damaged file, a wrong key and an address that was not on the list. We did not run the whole
LibreChat app.

## Papra and DeepTutor (apps that call Docling)

Some apps send files to a [Docling server](https://github.com/docling-project/docling-serve) and read Markdown back. A
small adapter in our examples answers that request with ReadAnyDoc.

```bash
pip install "readanydoc[engine]" fastapi uvicorn python-multipart
curl -O https://raw.githubusercontent.com/arpitpatel25/ReadAnyDoc/main/examples/docling_serve.py
export ANTHROPIC_API_KEY=sk-ant-...
export ADAPTER_KEY=choose-a-secret
python docling_serve.py                            # http://127.0.0.1:5001
```

[Papra](https://github.com/papra-hq/papra) (document archive), as environment variables:

```bash
CONTENT_EXTRACTION_STRATEGY=docling,internal
DOCLING_BASE_URL=http://127.0.0.1:5001
DOCLING_API_KEY=choose-a-secret                    # same as ADAPTER_KEY
DOCLING_REQUEST_TIMEOUT_MS=3600000                 # one hour; the default is 5 minutes
```

[DeepTutor](https://github.com/HKUDS/DeepTutor) (AI tutor): in **Settings > Document Parsing**, choose Docling in remote
mode, with `http://127.0.0.1:5001` as the server address and your `ADAPTER_KEY` as the key.

If the app runs in Docker, `127.0.0.1` is its own container. Start the adapter with `HOST=0.0.0.0` on a network you
trust and use `http://host.docker.internal:5001`.

Good to know:

- Pages go to Claude on your own key by default, for every file the app sends.
- It is slow: typically 20 to 50 seconds a page. DeepTutor stops waiting after 5 minutes, so there it only suits short
  files. Papra's limit can be raised as above.
- When a file cannot be read, DeepTutor shows the reason. Papra moves on to its built-in extractor.
- These two apps get Markdown.

We checked this on 24 December 2026 by running both apps' own Docling client code against the adapter, with a text PDF, a
scan without a model key, a damaged file and a wrong key. We did not run the whole apps.

## haiku.rag and JamAIBase

Both can send files to a Docling server, so the adapter from
[Papra and DeepTutor](#papra-and-deeptutor-apps-that-call-docling) can take that server's place. Start it the same way.

[haiku.rag](https://github.com/ggozad/haiku.rag) (local-first RAG for Python), in `haiku.rag.yaml`:

```yaml
processing:
  converter: docling-serve
  chunker: docling-local                           # the default; the adapter does not split text into chunks
providers:
  docling_serve:
    base_url: http://127.0.0.1:5001
    api_key: choose-a-secret                       # same as ADAPTER_KEY
```

[JamAIBase](https://github.com/EmbeddedLLM/JamAIBase) (AI spreadsheets and knowledge tables), in its `.env`. It has no
setting for a key, so the key goes inside the address:

```bash
OWL_DOCLING_URL=http://key:choose-a-secret@host.docker.internal:5001
OWL_USE_VLM_OCR=false                              # otherwise it reads files with its own vision model instead
```

JamAIBase runs in Docker, so start the adapter with `HOST=0.0.0.0` on a network you trust.

Good to know:

- Pages go to Claude on your own key by default, and reading is slow: typically 20 to 50 seconds a page. JamAIBase waits up
  to 20 minutes for a file; raise `OWL_DOCLING_TIMEOUT_SEC` for long ones. haiku.rag waits until the file is done.
- haiku.rag gets headings, tables and, for PDFs, the page and box of every block. JamAIBase gets Markdown.
- PDF, Word, PowerPoint and Excel files work with both, and haiku.rag can also send images, CSV and text. HTML, EPUB and
  LaTeX files are refused: with haiku.rag, use the `docling-local` converter for those.
- When a file cannot be read, haiku.rag shows the reason. JamAIBase gets no text; the reason is in the adapter's log.

We checked this on 25 December 2026 by running haiku.rag 0.118.1's converter and JamAIBase's own Docling client (main
branch) against the adapter, with a ready-made reading of a PDF, a 30 MB file, a damaged file and a wrong key. We did not
run the whole apps.

## Nextcloud MCP server

[nextcloud-mcp-server](https://github.com/cbcoutinho/nextcloud-mcp-server) (lets Claude and other AI apps work with your
Nextcloud) can send photos and scans to a Docling server. The adapter from
[Papra and DeepTutor](#papra-and-deeptutor-apps-that-call-docling) can take that server's place. Start it the same way, with
`HOST=0.0.0.0` on a network you trust if the MCP server runs in Docker. There is no setting for a key, so the key goes inside
the address:

```bash
DOCLING_API_URL=http://host.docker.internal:5001/key/choose-a-secret   # the end is your ADAPTER_KEY
ENABLE_DOCLING=true                                                    # photos and other images
DOCUMENT_OCR_ENABLED=true                                              # scanned PDFs
DOCUMENT_OCR_PROVIDER=docling
DOCUMENT_OCR_TIMEOUT_SECONDS=1800                                      # 180 if you leave it out
```

Good to know:

- Pages go to Claude on your own key by default, and reading is slow: typically 20 to 50 seconds a page. An image has to be
  done within `DOCLING_TIMEOUT` (120 seconds).
- Tables in images come through. **Tables in scanned PDFs do not:** for those, the MCP server keeps only the text blocks of the
  answer, whichever Docling server it talks to.
- PDFs that already have text, and Office files, never go to the adapter: the MCP server reads them itself.

We checked this on 26 December 2026 by running version 0.279.0's own Docling client against the adapter, with ready-made
readings of an image and a PDF, a damaged file and a missing key. No page was read by a model, and we did not run the whole
server.

## docling-graph

[docling-graph](https://github.com/docling-project/docling-graph) (turns documents into knowledge graphs) can leave the
document reading to a Docling server. The adapter from
[Papra and DeepTutor](#papra-and-deeptutor-apps-that-call-docling) can take that server's place. Start it the same way, then:

```bash
export DOCLING_SERVE_URL=http://127.0.0.1:5001
export DOCLING_SERVE_API_KEY=choose-a-secret                 # same as ADAPTER_KEY
docling-graph convert report.pdf --template "templates.Report"
```

Good to know:

- Pages go to Claude on your own key by default, and reading is slow: typically 20 to 50 seconds a page. docling-graph waits 5
  minutes for a file. For longer ones, set `docling_serve_timeout` in `PipelineConfig`, or `docling: serve: timeout:` in
  `config.yaml`, in seconds.
- Only the reading moves to the adapter. docling-graph still calls its own language model to build the graph.
- It gets headings, text and tables with their rows and columns. For PDFs, each one also has its page and box.
- Give it files on disk. A web address as the source is refused. With `backend="vlm"` it reads files itself and never calls the
  adapter.

We checked this on 26 December 2026 by running docling-graph's own Docling client (main branch, docling-slim 2.159.2) against the
adapter, with a ready-made reading of a PDF with a table, real readings of PDFs with their own text and a Word file, a damaged
file and a wrong key. No page was read by a model, and we did not build a graph.

## docling-mcp

[docling-mcp](https://github.com/docling-project/docling-mcp) lets an AI assistant convert, search and edit documents. By default
it leaves the reading to a Docling server, and the adapter from
[Papra and DeepTutor](#papra-and-deeptutor-apps-that-call-docling) can take that server's place. If you only want an assistant to
read documents, [ReadAnyDoc's own MCP server](../get-started/mcp.md) is simpler. Start the adapter the same way, then add this to
your assistant's MCP settings:

```json
{
  "mcpServers": {
    "docling": {
      "command": "uvx",
      "args": ["--from=docling-mcp", "docling-mcp-server"],
      "env": {
        "DOCLING_MCP_SERVICE_URL": "http://127.0.0.1:5001",
        "DOCLING_MCP_SERVICE_API_KEY": "choose-a-secret",
        "DOCLING_MCP_SERVICE_TIMEOUT": "3600"
      }
    }
  }
}
```

The key is your `ADAPTER_KEY`. The timeout is in seconds; the default is 5 minutes.

Good to know:

- Pages go to Claude on your own key by default, and reading is slow: typically 20 to 50 seconds a page. Your assistant may have
  its own limit for a tool call, so raise that too for long files.
- Give it files on disk. Web addresses are refused, so download the file first.
- For PDFs, each block and table keeps its page and box. Page thumbnails and docling-mcp's own OCR settings do not work with the
  adapter.
- When a file cannot be read, the assistant only sees "Error executing tool". The reason is in the adapter's log.

We checked this on 27 December 2026 by running the docling-mcp 3.5.1 server against the adapter through an MCP client, with a
text PDF, a scan without a model key, a damaged file, a wrong key and a web address. No page was read by a model in that check.

## PrivateGPT

[PrivateGPT](https://github.com/zylon-ai/private-gpt) can read documents through a Docling server. The adapter from
[Papra and DeepTutor](#papra-and-deeptutor-apps-that-call-docling) can take that server's place. Start it the same way, then set these
before you start PrivateGPT:

```bash
PGPT_DOCLING_API_BASE=http://localhost:5001
PGPT_DOCLING_API_VERSION=v1            # needed: the default, v1alpha, does not work with the adapter
PGPT_DOCLING_API_KEY=choose-a-secret   # same as ADAPTER_KEY
```

Good to know:

- PrivateGPT is built for private, local use. With the adapter's default settings, the pages it reads go to Claude on your own key. Point the
  adapter at a local vision model if nothing may leave your machine. We have not measured how accurate that is.
- By default PrivateGPT tries its own readers first, and uses Docling for PDF pages that need OCR. So only some pages reach the adapter.
- Use the `docling_serve.py` from 1 January 2027 or later. Older copies refuse the request PrivateGPT sends.
- PrivateGPT submits the file and waits for it without a time limit, so slow reading (typically 20 to 50 seconds a page) is fine.
- With a wrong key or the wrong API version, PrivateGPT tries again a few times before it gives up. Nothing is read, so nothing is paid.

We checked this on 1 January 2027 by running PrivateGPT's own Docling client (commit a140cf5) with its default settings against the
adapter: a text PDF, one page of it, a Word file, a damaged file, a scan that gave no text, a wrong key and the old API version. No page was
read by a model in that check, and we did not run the whole app.

## Langflow

[Langflow](https://github.com/langflow-ai/langflow) has a [Docling Serve component](https://docs.langflow.org/bundles-docling) that sends files
to a Docling server. The adapter from [Papra and DeepTutor](#papra-and-deeptutor-apps-that-call-docling) can take that server's place. Start
it the same way, then in the component set:

- **Server address:** `http://localhost:5001`
- **HTTP headers** (an advanced setting): key `X-Api-Key`, value your `ADAPTER_KEY`

Connect its output to an Export DoclingDocument component to get Markdown.

If Langflow runs in Docker, start the adapter with `HOST=0.0.0.0` on a network you trust, use an address the container can reach, such as
`http://host.docker.internal:5001`, and add that host name to Langflow's `LANGFLOW_SSRF_ALLOWED_HOSTS`. Langflow blocks private addresses
otherwise.

Good to know:

- Use the `docling_serve.py` from 1 January 2027 or later. Older copies refuse the request Langflow sends.
- For PDFs, each block keeps its page and position.
- Leave `to_formats` out of the component's Docling options. Langflow needs the JSON it asks for by default.
- A damaged file, a scan that gives no text or a wrong key stops the flow with the reason.
- Pages go to Claude on your own key by default, and reading typically takes 20 to 50 seconds a page. Langflow waits up to an hour. A local
  model also works, but we have not measured how accurate that is.

We checked this on 1 January 2027 by running Langflow's own component (`lfx` 1.14.1 with `lfx-docling` 0.3.2) against the adapter: a text
PDF, a Word file, a damaged file, a scan that gave no text, a wrong key and a blocked private address. No page was read by a model in that
check, and we did not run the whole app or its Docker image.

## Apache Camel

[Apache Camel](https://camel.apache.org/components/latest/docling-component.html) (a Java framework for connecting systems) has a Docling
component that can send documents to a Docling server. The adapter from
[Papra and DeepTutor](#papra-and-deeptutor-apps-that-call-docling) can take that server's place. Start it the same way, then point the
component at it:

```java
from("file:inbox?include=.*\\.pdf")
    .to("docling:CONVERT_TO_MARKDOWN?useDoclingServe=true"
        + "&doclingServeUrl=http://localhost:5001"
        + "&authenticationScheme=API_KEY"
        + "&authenticationToken=RAW({{env:ADAPTER_KEY}})"
        + "&processTimeout=3600000"      // milliseconds; the default is 30 seconds
        + "&contentInBody=true")
    .to("file:outbox?fileName=${file:name.noext}.md");
```

Good to know:

- Raise `processTimeout`. Reading typically takes 20 to 50 seconds a page, so the default can run out on a single page. With
  `useAsyncMode=true`, raise `asyncTimeout` too (default 5 minutes).
- `CONVERT_TO_MARKDOWN` and `CONVERT_TO_JSON` work. HTML, plain text and Camel's chunking operations are refused.
- When a file is damaged or gives no text, Camel returns an empty body and no error. Check for an empty body in your route. The reason is
  in the adapter's log. A wrong key does raise an error.
- Pages go to Claude on your own key by default. A local model also works, but we have not measured how accurate that is.
- Use the `docling_serve.py` from 1 January 2027 or later if you want `useAsyncMode`. Older copies refuse it.

We checked this on 1 January 2027 by running Camel 4.24.0's Docling component against the adapter: Markdown, JSON, async mode, both ways
of sending the key, a damaged file, a scan that gave no text and a wrong key. The route above turned a PDF in `inbox` into a Markdown file.
No page was read by a model in that check.

## LangChain4j

[LangChain4j](https://github.com/langchain4j/langchain4j) (AI apps in Java) has a
[Docling document parser](https://docs.langchain4j.dev/integrations/document-parsers/docling) that sends files to a Docling server. The
adapter from [Papra and DeepTutor](#papra-and-deeptutor-apps-that-call-docling) can take that server's place. Start it the same way, add
the two Maven dependencies from LangChain4j's page, then:

```java
DoclingServeApi api = DoclingServeApi.builder()
        .baseUrl("http://localhost:5001")
        .apiKey(System.getenv("ADAPTER_KEY"))
        .asyncTimeout(Duration.ofHours(1))     // the default is 5 minutes for a whole file
        .build();

DoclingDocumentParser parser = DoclingDocumentParser.builder().doclingClient(api).build();
Document document = parser.parse(Files.newInputStream(Path.of("report.pdf")));
```

Good to know:

- Use the `docling_serve.py` from 1 January 2027 or later. Older copies refuse the request LangChain4j sends.
- You get Markdown by default. For the page and position of each block, ask for `OutputFormat.JSON` and use a `documentExtractor`, as
  LangChain4j's page shows. HTML, plain text and Docling's chunking requests do not work; use LangChain4j's own splitters.
- When a scan gives no text, LangChain4j throws `BlankDocumentException` and logs the reason. A wrong key throws an error too.
- LangChain4j does not pass on the file name. A file that only claims to be a PDF is then read as plain text, without an error.
- Pages go to Claude on your own key by default, and reading typically takes 20 to 50 seconds a page. A local model also works, but we
  have not measured how accurate that is.

We checked this on 1 January 2027 by running LangChain4j's Docling parser (1.26.0-beta36, with `docling-serve-client` 0.7.1) against the
adapter: a text PDF as Markdown and as JSON, a Word file, a scan that gave no text and a wrong key. No page was read by a model in that
check.

### LangChat

[LangChat](https://github.com/LangChat/langchat) (a Java platform for AI agents and knowledge bases) uses LangChain4j's Docling parser. Start
the adapter the same way, then set this in LangChat's `application-*.yml`:

```yaml
langchat:
  core:
    docling:
      enabled: true
      base-url: http://127.0.0.1:5001/key/choose-a-secret   # the last part is your ADAPTER_KEY
```

- The key goes in the address, because LangChat has no field for one.
- Set the document's parse mode to `DOCLING` or `AUTO`. The default is LangChat's built-in parser.
- Use it for short files. LangChat waits at most 5 minutes for a whole file, and `timeout-seconds` does not change that.
- When the adapter fails or takes too long, LangChat quietly uses its built-in parser instead. Its log says so. The adapter may still finish
  reading, and you pay for those pages.

We checked this on 1 January 2027 by running LangChat's own Docling service class (commit 2a6285a) against the adapter, with a text PDF, a
Word file, a scan that gave no text, a wrong key and no key. No page was read by a model, and we did not run the whole app.

## Label Studio

[Label Studio](https://labelstud.io) can pre-label documents with its
[Docling backend](https://github.com/HumanSignal/label-studio-ml-backend/tree/master/label_studio_ml/examples/docling), which sends each
file to a Docling server. The adapter from [Papra and DeepTutor](#papra-and-deeptutor-apps-that-call-docling) can take that server's
place. Start the adapter the same way, with `HOST=0.0.0.0` on a network you trust if the backend runs in Docker. Then change these
values in the backend's `docker-compose.yml`:

```yaml
- DOCLING_SERVICE_URL=http://host.docker.internal:5001   # where the backend can reach the adapter
- DOCLING_SERVE_API_KEY=choose-a-secret                  # same as ADAPTER_KEY
- DOCLING_SERVE_TIMEOUT=3600                             # seconds; the default is 10 minutes
```

Good to know:

- Each block arrives as a labelled box with its text. A table arrives as one box, without boxes for its cells.
- Leave `DOCLING_CONVERT_REMOTE_URL_ONLY` off. The adapter reads files, not web addresses.
- Pages go to Claude on your own key by default, and reading typically takes 20 to 50 seconds a page. A local model also works, but we
  have not measured how accurate that is.
- When a file cannot be read or the key is wrong, Label Studio shows no prediction. The reason is in the backend's log.

We checked this on 29 December 2026 by running the backend's own code (commit 6f30f1b, with Docling's client 2.159.2) against the
adapter, with a text PDF, a damaged file, a scan that gave no text and a wrong key. We gave it the files directly instead of through a
Label Studio server. No page was read by a model in that check.

## docling-agent

[docling-agent](https://github.com/docling-project/docling-agent) is a Python library from the Docling project whose agents write,
edit and extract from documents. Its base install sends source files to a Docling server for reading, and the adapter from
[Papra and DeepTutor](#papra-and-deeptutor-apps-that-call-docling) can take that server's place. Start the adapter the same way,
then set these variables, or put them in the `.env` file where you run docling-agent:

```bash
export DOCLING_AGENT_SERVICE_URL="http://127.0.0.1:5001"
export DOCLING_AGENT_SERVICE_API_KEY="choose-a-secret"   # same as ADAPTER_KEY
export DOCLING_AGENT_SERVICE_TIMEOUT="3600"              # seconds for one file
```

Good to know:

- Pages go to Claude on your own key by default, and reading is slow: typically 20 to 50 seconds a page. docling-agent waits
  5 minutes for a file unless you raise the timeout.
- This changes only how files are read. The model that writes and answers is still the one you set in docling-agent.
- A file that cannot be read is skipped, and the run goes on without it. Look for "Error converting" in docling-agent's log.
- The `fast`, `standard` and `expensive` presets all read the same way through the adapter.
- docling-agent keeps files it has already read. A file you added before the switch may come from that store, not from ReadAnyDoc.

We checked this on 27 December 2026 by running docling-agent's own conversion code (main branch, commit dc19d79) against the
adapter, with a text PDF, a scan without a model key, a damaged file and a wrong key. No page was read by a model in that check, and
we did not run its agents.

## docling-pipelines

[docling-pipelines](https://github.com/docling-project/docling-pipelines) is the Docling project's tool for reading, cleaning and
indexing many documents at once. Its extract step can send files to a Docling server, and the adapter from
[Papra and DeepTutor](#papra-and-deeptutor-apps-that-call-docling) can take that server's place. Start the adapter the same way,
then use this in the extract step of your flow:

```json
"text_extraction": {
  "provider": "docling_serve",
  "provider_config": {
    "base_url": "http://127.0.0.1:5001",
    "api_key": "choose-a-secret",
    "additional_formats": ["json"]
  }
}
```

The key is your `ADAPTER_KEY`. Leave out `additional_formats` if you only need Markdown.

Good to know:

- Pages go to Claude on your own key by default, and reading is slow: typically 20 to 50 seconds a page. docling-pipelines waits up
  to 2 hours for one file, so split very long documents.
- When a file cannot be read, docling-pipelines gets an empty text and counts the file as done. The reason is in the adapter's log,
  so look there when a document has no text.
- The adapter returns Markdown and JSON. `html`, `text`, `doctags` and `doclang` do not work, and neither does the setting
  `doc_format: doclang`.
- The OCR, table, image and `vlm_pipeline` settings have no effect.

We checked this on 27 December 2026 by running docling-pipelines' own Docling Serve code (main branch, commit 9615e4f) against the
adapter, with a text PDF, a scan without a model key, a damaged file and a wrong key. No page was read by a model in that check, and
we did not run a whole flow.

## Docling Studio

[Docling Studio](https://github.com/scub-france/docling-Studio) shows a document page by page with every block outlined, and splits
it into chunks. It can leave the reading to a Docling server, and the adapter from
[Papra and DeepTutor](#papra-and-deeptutor-apps-that-call-docling) can take that server's place. If you downloaded the adapter
before 27 December 2026, download it again: it ignored Docling's page range. Start it with `HOST=0.0.0.0` on a network you trust,
then start Docling Studio in its remote mode:

```bash
export CONVERSION_MODE=remote
export DOCLING_SERVE_URL=http://host.docker.internal:5001    # on Linux, the address of your machine
export DOCLING_SERVE_API_KEY=choose-a-secret                 # same as ADAPTER_KEY
docker compose up
```

Its command line works too, and can read a long PDF a few pages at a time:

```bash
docling-studio convert report.pdf --provider docling-serve --batch-pages 10 \
  --docling-serve-url http://127.0.0.1:5001 --docling-serve-api-key choose-a-secret
```

Good to know:

- Pages go to Claude on your own key by default, and reading is slow: typically 20 to 50 seconds a page. The app stops waiting after
  15 minutes (`CONVERSION_TIMEOUT`), the command line after 30 minutes for each batch.
- You get text, headings and tables with their page and box. Figures arrive as a text description, not as images, and there are no
  confidence scores.
- When a file cannot be read, the app shows an empty document. The reason is in the adapter's log.
- On the command line, a batch with no text on any page stops the run, so do not use very small batches.

We checked this on 27 December 2026 by running Docling Studio's own code (main branch, commit 613e5cf) against the adapter: its
server client with a text PDF, page ranges, a scan without a model key, a damaged file and a wrong key, and its command line with
page batches. No page was read by a model in that check, and we did not run the whole app.

## Lemma

[Lemma](https://github.com/lemma-work/lemma-platform) is a self-hosted workspace for AI agents and people. It can send uploaded
documents to a Docling server, and the adapter from
[Papra and DeepTutor](#papra-and-deeptutor-apps-that-call-docling) can take that server's place. If you downloaded the adapter
before 27 December 2026, download it again: without the new version, all of a document's text is filed under page 1. Start it with
`HOST=0.0.0.0` on a network you trust, then set these lines in `deploy/compose/.env` (`DOCUMENT_PROCESSOR` is already there) and
run `docker compose up -d`:

```bash
DOCUMENT_PROCESSOR=docling
DOCLING_SERVE_URL=http://key:choose-a-secret@host.docker.internal:5001    # on Linux, the address of your machine
DOCLING_REQUEST_TIMEOUT_SECONDS=1800
```

Lemma has no setting for a key, so your `ADAPTER_KEY` goes in the address, as above.

Good to know:

- Pages go to Claude on your own key by default, and reading is slow: typically 20 to 50 seconds a page. Lemma stops waiting after
  5 minutes unless you raise the limit as above.
- Lemma keeps the text and the page it came from. It does not use the boxes that show where on the page a value is.
- When a file cannot be read, Lemma gets an empty text and no error. The reason is in the adapter's log.

We checked this on 27 December 2026 by running Lemma's own Docling code (main branch, commit 89f5b5a) against the adapter, with a
text PDF that has a blank page in the middle, a scan without a model key, a damaged file and a wrong key. No page was read by a
model in that check, and we did not run the whole app.

## LaunchStack

[LaunchStack](https://github.com/Deodat-Lawson/LaunchStack) is a self-hosted AI workspace for startups that answers questions from your
documents. It can read them with a Docling server, and the adapter from
[Papra and DeepTutor](#papra-and-deeptutor-apps-that-call-docling) can take that server's place. If you downloaded the adapter
before 27 December 2026, download it again: without the new version, all of a document's text is filed under page 1. Start it with
`HOST=0.0.0.0` on a network you trust, put its address in LaunchStack's `.env`, leave the `ocr` profile off, and run
`launchstack start`:

```bash
DOCLING_SERVE_URL=http://host.docker.internal:5001/key/choose-a-secret    # on Linux, the address of your machine
```

LaunchStack has no setting for a key, so your `ADAPTER_KEY` goes at the end of the address, after `/key/`. The form
`http://key:secret@host` does not work here.

Good to know:

- Pages go to Claude on your own key by default, and reading is slow: typically 20 to 50 seconds a page. LaunchStack stops waiting
  after 10 minutes and its Docker setup has no variable to raise that, so split long documents.
- With `OCR_DEFAULT_PROVIDER` unset, LaunchStack tries its readers in its own order. Set it to `DOCLING` to use the adapter first.
- LaunchStack keeps the text, the tables and the page they came from. It does not use the boxes that show where on the page a
  value is.
- When a file cannot be read, LaunchStack gets an empty page and no error. The reason is in the adapter's log. LaunchStack's health
  check does not test the key, so a wrong key only shows up when you upload a file.

We checked this on 27 December 2026 by running LaunchStack's document converter (main branch, commit 0e9b71b) against the adapter,
with a text PDF that has a blank page in the middle, a scan without a model key, a damaged file and a wrong key. No page was read by
a model in that check, and we did not run the whole app.

## rag.computer

[rag.computer](https://github.com/bigint/rag.computer) (its server is called bigRAG) is a self-hosted platform that stores your
documents and answers searches over them. It reads PDFs, Office files and images with a Docling server, and the adapter from
[Papra and DeepTutor](#papra-and-deeptutor-apps-that-call-docling) can take that server's place. Start the adapter with
`HOST=0.0.0.0` on a network you trust. The address is fixed in rag.computer's `docker-compose.yml`, so change it with a
`docker-compose.override.yml` next to that file:

```yaml
services:
  bigrag:
    environment:
      BIGRAG_DOCLING_URL: http://host.docker.internal:5001    # on Linux, the address of your machine
      BIGRAG_DOCLING_API_KEY: choose-a-secret                 # same as ADAPTER_KEY
```

If you run the separate worker, give `bigrag-worker` the same two lines. The `docling` container still starts, but it is not used.

Good to know:

- Pages go to Claude on your own key by default, and reading is slow: typically 20 to 50 seconds a page. rag.computer gives up on a
  document after 5 minutes. Raise "Conversion timeout" in its settings before you upload long files.
- You get the text, and with multimodal on also each block with its page and box.
- When a file cannot be read, rag.computer marks it as failed. The reason is in the adapter's log. A wrong key gives "Docling
  rejected the API key".

We checked this on 27 December 2026 by running rag.computer's own converter (main branch, commit 518b8cf) against the adapter, with
a text PDF that has a blank page in the middle, a scan without a model key, a damaged file and a wrong key. No page was read by a
model in that check, and we did not run the whole platform.

## CatWiki

[CatWiki](https://github.com/bulolo/CatWiki) is a self-hosted knowledge base with AI answers, mostly documented in Chinese. It reads
documents with parser services you add yourself, Docling among them, and the adapter from
[Papra and DeepTutor](#papra-and-deeptutor-apps-that-call-docling) can take that service's place. Start the adapter with
`HOST=0.0.0.0` on a network you trust. Then open CatWiki's admin site, go to Settings, then document parsing (设置 → 文档解析), add a
parser and fill in:

- Type: `Docling`
- API address: `http://host.docker.internal:5001` (on Linux, the address of your machine)
- API key: the same value as `ADAPTER_KEY`

Good to know:

- Pages go to Claude on your own key by default, and reading is slow: typically 20 to 50 seconds a page. CatWiki stops waiting after
  10 minutes and has no setting for that, so split long documents.
- CatWiki's connection test passes even when the key is wrong. The error then shows up when you import a document.
- When a file cannot be read, CatWiki gets an empty text and no error. The reason is in the adapter's log.
- The OCR, table and image options in CatWiki's Docling form have no effect. Figures arrive as a text description, not as images.

We checked this on 27 December 2026 by running CatWiki's own Docling code (main branch, commit 964830e) against the adapter, with a
text PDF, a scan without a model key, a damaged file and a wrong key. No page was read by a model in that check, and we did not run
the whole app.

## docbank

[docbank](https://github.com/kenn-io/docbank) is a document vault that runs on your own machine and makes files searchable for people
and agents. It can send documents to a Docling server, and the adapter from
[Papra and DeepTutor](#papra-and-deeptutor-apps-that-call-docling) can take that server's place. Start the adapter the same way,
then follow [docbank's Docling section](https://docbank.ai/docs/configuration/#document-conversion-with-docling) with these values:

- `endpoint` in the profile's `runtime` table: `http://127.0.0.1:5001`
- `trust_boundary`: `operator_network`, with `allowed_cidrs = ["127.0.0.1/32"]`
- `descriptor_fingerprint`: the "Standard" one for `operator_network` in docbank's table
- The environment variable named in your credential binding: the same value as `ADAPTER_KEY`

Good to know:

- Pages go to Claude on your own key by default. The plan docbank shows before you agree names Docling and the adapter's address, not
  Anthropic, so keep that in mind for private files.
- Reading is slow: typically 20 to 50 seconds a page. docbank keeps checking until the file is done, which can take hours, so there
  is no timeout to raise.
- Page numbers are kept, blank pages included. Tables stay on their page.
- A file that cannot be read fails with an error in docbank. The reason is in the adapter's log.

We checked this on 27 December 2026 by running docbank's own Docling client and its two tests for a live Docling server (main
branch, commit 5c33070) against the adapter, and both passed. We also sent a PDF with a blank page, a damaged file and a wrong key.
No page was read by a model in that check, and we did not run the whole app.

## Ragvia and Eclaire

[Ragvia](https://github.com/skygazer42/ragvia) (a knowledge base you host yourself, Chinese first) and
[Eclaire](https://github.com/eclaire-labs/eclaire) (a personal AI assistant for your files, notes and bookmarks) can both read
documents with a Docling server. The adapter from [Papra and DeepTutor](#papra-and-deeptutor-apps-that-call-docling) can take that
server's place. Start it the same way.

In Ragvia's `.env`:

```bash
DOCLING_ENABLED=true
DOCLING_API_URL=http://host.docker.internal:5001
DOCLING_API_KEY=choose-a-secret            # same as ADAPTER_KEY
DOCLING_REQUEST_TIMEOUT_SEC=3600           # the default of 10 minutes only suits shorter files
DEFAULT_PARSER_BACKEND=docling
```

In Eclaire's `.env`:

```bash
DOCLING_SERVER_URL=http://host.docker.internal:5001/key/choose-a-secret   # the last part is your ADAPTER_KEY
```

Good to know:

- If the app runs in Docker, start the adapter with `HOST=0.0.0.0` so the container can reach it. If the app runs directly on your
  machine, use `127.0.0.1` in the address instead. On Linux, Ragvia's services also need
  `extra_hosts: ["host.docker.internal:host-gateway"]`; Eclaire's already have it.
- Pages go to Claude on your own key by default, and reading is slow: typically 20 to 50 seconds a page.
- Eclaire waits 5 minutes for a file, and this cannot be changed in its settings. After that, or when a file cannot be read, it
  falls back to its own text extraction, so use it for short documents.
- Ragvia's health check passes even with a wrong key. The first file then fails with a 401 error.
- Ragvia takes the text of the whole file, without page numbers.

We checked this on 27 December 2026 by running Ragvia's own Docling client (commit 7b35230) and Eclaire's own Docling function
(commit b6da8f8) against the adapter, with a PDF that has its own text, a damaged file, a scan that gave no text and a wrong key.
No page was read by a model in that check, and we did not run either app as a whole.

## Wingman

[Wingman](https://github.com/adrianliechti/wingman) puts many model providers behind one API, and can read documents with a Docling
server. The adapter from [Papra and DeepTutor](#papra-and-deeptutor-apps-that-call-docling) can take that server's place. Start it
the same way, then in Wingman's config file:

```yaml
extractors:
  docling:
    type: docling
    url: http://127.0.0.1:5001
    token: ${ADAPTER_KEY}          # the same value the adapter was started with
```

Good to know:

- If Wingman runs in Docker, start the adapter with `HOST=0.0.0.0` and use `http://host.docker.internal:5001`.
- Wingman gets the text with page numbers, and a box on the page for each block of text.
- Pages go to Claude on your own key by default, and reading is slow: typically 20 to 50 seconds a page. Wingman keeps checking
  until the file is done, so give the program that calls Wingman a long timeout.
- PDFs, images, Office files, text and email work. Wingman also offers formats that ReadAnyDoc does not read, such as calendar, audio
  and video files; those fail with an error that says so.

We checked this on 27 December 2026 by running Wingman's own Docling client (commit 00d403c) against the adapter, with a PDF that
has a blank page, a damaged file, a scan that gave no text and a wrong key. In Wingman's own test for a live Docling server, the
text and email files pass and the calendar file fails, as above. No page was read by a model in that check, and we did not run the
whole program.

## AI4J

[AI4J](https://github.com/LnYo-Cly/ai4j) (a Java toolkit for AI apps and agents) can load documents into its knowledge base with a
Docling server. The adapter from [Papra and DeepTutor](#papra-and-deeptutor-apps-that-call-docling) can take that server's place.
Start it the same way, then in Java:

```java
DocumentLoader loader = new DoclingDocumentLoader(DoclingConfig.builder()
        .baseUrl("http://127.0.0.1:5001")
        .apiKey("choose-a-secret")       // same as ADAPTER_KEY
        .readTimeoutSeconds(3600)        // the default of 5 minutes only suits short files
        .build());
LoadedDocument doc = loader.load(IngestionSource.builder().file(new File("invoice.pdf")).build());
```

With its Spring Boot starter, use settings instead:

```yaml
ai:
  rag:
    docling:
      enabled: true
      base-url: http://127.0.0.1:5001
      api-key: choose-a-secret
  okhttp:
    read-timeout: 3600                   # seconds; applies to all of AI4J's requests
```

Good to know:

- AI4J gets the text with page numbers, and a box on the page for each block. Pictures are not passed on as image files.
- Pages go to Claude on your own key by default, and reading is slow: typically 20 to 50 seconds a page.
- Load files, not web addresses: the adapter refuses addresses.
- A file that cannot be read fails with `Docling response contains no document.md_content`. The reason is in the adapter's log.

We checked this on 27 December 2026 by running AI4J's own Docling loader (version 2.13.84 from Maven Central) against the adapter,
with a PDF that has a blank page, a damaged file, a scan that gave no text, a web address and a wrong key. No page was read by a
model in that check. We read the Spring Boot settings in AI4J's code but did not run them.

## Trenova

[Trenova](https://github.com/emoss08/Trenova) (a transport management system for trucking companies that you host yourself) reads rate
confirmations, load tenders and other paperwork with a Docling server. The adapter from
[Papra and DeepTutor](#papra-and-deeptutor-apps-that-call-docling) can take that server's place. Start it the same way, then in
Trenova's `config.yaml`:

```yaml
documentConversion:
  doclingUrl: http://host.docker.internal:5001   # where Trenova's worker can reach the adapter
  conversionTimeout: 60m                         # the default of 10 minutes only suits shorter files
```

and in its `.env`:

```bash
TRENOVA_DOCUMENTCONVERSION_APIKEY=choose-a-secret    # same as ADAPTER_KEY
```

Good to know:

- If Trenova runs in Docker, start the adapter with `HOST=0.0.0.0`. On Linux, also add
  `extra_hosts: ["host.docker.internal:host-gateway"]` to the `tms-worker` service.
- Pages go to Claude on your own key by default. The Docling server that comes with Trenova keeps files on your network, so check
  that this is fine for your customers' papers first.
- Reading is slow: typically 20 to 50 seconds a page.
- PDFs, images, Word, Excel and email files work, and pages keep their numbers. Trenova's OCR and vision model settings have no
  effect: ReadAnyDoc reads scans its own way.
- Trenova shows a damaged file, an empty scan and a wrong key as three different errors. Its record of the converter's version stays
  empty.

We checked this on 27 December 2026 by running Trenova's own Docling client (commit dbacda9b) against the adapter with the sample
rate confirmations, load list and tender email in its repository, plus a PDF with a blank page, a damaged file, a scan that gave no
text and a wrong key. No page was read by a model in that check, and we did not run the whole app.

## Taiwan Health MCP

[Taiwan Health MCP](https://github.com/healthymind-tech/Taiwan-Health-MCP) (an MCP server for Taiwan's public health data that you
host yourself) reads the PDF leaflets of licensed drugs with MinerU. The MinerU adapter from
[WeKnora and Dify](#weknora-and-dify-apps-that-call-mineru) can take that server's place. Start it the same way. Then, in the admin
console under **外部服務** (external services), choose MinerU for OCR and set:

- **MinerU base URL:** `http://host.docker.internal:8004/key/choose-a-secret`. The last part is your `ADAPTER_KEY`. The app has no
  field for a key, so it goes in the address.
- **MinerU timeout (seconds):** `3600`. The default of 600 only suits shorter leaflets.

Good to know:

- If the app runs in Docker, start the adapter with `HOST=0.0.0.0`. Its `compose.yaml` already lets the app reach your machine.
- Use the `mineru_api.py` from 27 December 2026 or later. Older copies do not accept a key in the path.
- The key is part of the address, so it shows in the app's error messages.
- The connection test only checks that the adapter is running. Read one sample PDF on the same page to check the key.
- Pages go to Claude on your own key by default, and every leaflet costs money. Try a few before you start a job for all licences.
- Reading is slow: typically 20 to 50 seconds a page.
- Backend, effort, parse method and language have no effect, and images are not returned.
- Any parser can misread a number. Check doses against the leaflet itself before anyone relies on them.

We checked this on 27 December 2026 by running the app's own MinerU request code (commit 8625e9f) against the adapter, with a text
PDF, a damaged file, a scan that gave no text, a wrong key and no key. No page was read by a model in that check, and we did not run
the whole app.

## dsh Paper Reader

[dsh Paper Reader](https://github.com/GGboya/dsh-paper-reader) (a DeepSeek Harness plugin for reading research papers) reads scanned
papers with MinerU. The MinerU adapter from [WeKnora and Dify](#weknora-and-dify-apps-that-call-mineru) can take that server's place.
Start it the same way. Then open **Settings → Paper Reader → Text & search → MinerU parser** (**MinerU 解析后端**) and set:

- **Mode:** Local
- **Local service URL:** `http://127.0.0.1:8004`
- **Local API key:** your `ADAPTER_KEY`

Good to know:

- Use the `mineru_api.py` from 27 December 2026 or later. With older copies the plugin gets the text but no page numbers.
- Pages go to Claude on your own key by default. The plugin's settings say that local mode keeps papers on your machine; with this
  adapter that is only true if you also use a local model.
- Papers that already have a text layer do not need this. The plugin reads those itself, for free.
- Reading is slow: typically 20 to 50 seconds a page. The plugin gives up after 30 minutes. For a long paper, raise `jobTimeoutMs`
  under `local` in `~/.dsh/.dsh-paper-reader/mineru.json`.
- The plugin gets the text with its page numbers. Clicking a formula to cite it does not work, because the adapter sends formulas as
  plain text.
- Test connection only checks that the adapter is running. A wrong key shows up when you transcribe the first paper.
- Backend, effort and parse method have no effect.

We checked this on 27 December 2026 by running the plugin's own MinerU client (commit 54c03f0) against the adapter, with a text PDF
that has a blank page, a damaged file, a scan that gave no text, a wrong key and no key. No page was read by a model in that check, and
we did not run the whole plugin.

## MemSlides

[MemSlides](https://github.com/huohua325/MemSlides) (an agent that writes slide decks from your documents and remembers your
preferences) can read PDFs with MinerU's hosted API, or with a server that answers the same requests. The MinerU adapter from
[WeKnora and Dify](#weknora-and-dify-apps-that-call-mineru) can be that server. Start it the same way. Then copy
`src/memslides/mcp.json` to `src/memslides/mcp.private.json` and add four lines to the `env` of `memslides_document_tools`:

```json
"MEMSLIDES_MINERU_API_URL": "http://127.0.0.1:8004/api/v4",
"MEMSLIDES_PDF_PARSER_API_KEY": "choose-a-secret",
"MEMSLIDES_MINERU_POLL_TIMEOUT_SEC": "3600",
"MEMSLIDES_PDF_CONVERSION_BACKEND": "pdf_parser"
```

The key is your `ADAPTER_KEY`. In the shell or `.env` that starts MemSlides, set:

```bash
MEMSLIDES_MCP_CONFIG_FILE=src/memslides/mcp.private.json
MEMSLIDES_MCP_CALL_TIMEOUT=3600                      # the default is 30 minutes
```

Good to know:

- **Figures are not returned.** You get text and tables only, so a deck made this way will not contain the pictures from your paper.
  If you need them, stay with MinerU.
- Keep the poll timeout. The default of 3 minutes is too short: reading typically takes 20 to 50 seconds a page.
- Keep `pdf_parser` as the backend. With the default (`auto`), a failed read quietly falls back to a simpler converter.
- Pages go to Claude on your own key by default.
- If MemSlides runs in Docker, start the adapter with `HOST=0.0.0.0` and use `http://host.docker.internal:8004/api/v4`.

We checked this on 27 December 2026 by running MemSlides' own PDF conversion step (commit 1dc8894) against the adapter, with a text PDF
that has a blank page and a damaged file, and its MinerU client also with a wrong key. No page was read by a model in that check, and
we did not make a whole deck.

## MinerU Web

[MinerU Web](https://github.com/lpdswing/mineru-web) (a self-hosted web page for uploading documents and getting Markdown back) sends
its files to a MinerU server. The MinerU adapter from [WeKnora and Dify](#weknora-and-dify-apps-that-call-mineru) can take that
server's place. Start it the same way, with `HOST=0.0.0.0` so that the containers can reach it. Then change these lines in the
`environment` of both `backend` and `worker` in `docker-compose.yml` (or `docker-compose.mac.yml`):

```yaml
- MINERU_API_URL=http://host.docker.internal:8004/key/choose-a-secret   # the last part is your ADAPTER_KEY
- MINERU_API_USE_ASYNC_TASKS=1
- MINERU_API_TASK_TIMEOUT_SECONDS=3600                                  # the default is 30 minutes
```

`docker-compose.mac.yml` is the easier start, because it does not run a MinerU server of its own. On Linux, also add
`extra_hosts: ["host.docker.internal:host-gateway"]` to both services.

Good to know:

- You get the Markdown, and you can read and export it. The view that shows a table beside its place on the PDF needs MinerU's own
  page files, which the adapter does not make. The same goes for the page-by-page Markdown.
- Images are not returned.
- Keep the tasks setting at `1`. With `0`, the app stops waiting after 5 minutes.
- The backend, language and formula settings have no effect.
- Pages go to Claude on your own key by default. Reading typically takes 20 to 50 seconds a page.
- Use the `mineru_api.py` from 27 December 2026 or later. Older copies do not accept a key in the path.

We checked this on 27 December 2026 by running the app's own MinerU client and its step that stores the result (commit 8ac45f8)
against the adapter, with a text PDF, a damaged file, a scan that gave no text and a wrong key. No page was read by a model in that
check, and we did not run the whole app.

## ComplyDoc

[ComplyDoc](https://github.com/complydoc/complydoc) runs several document loaders on the same file and shows where their text differs.
Its author added ReadAnyDoc in version 0.8.11, so you can compare it with your current loader on your own documents:

```bash
pip install complydoc langchain-readanydoc pymupdf4llm      # Python 3.12 or 3.13
export ANTHROPIC_API_KEY=sk-ant-...
```

```python
import complydoc as cd

report = cd.compare_loaders(
    {"ReadAnyDoc": cd.parsers.readanydoc(), "PyMuPDF4LLM": cd.parsers.pymupdf4llm()},
    paths="report.pdf",
    allow_network=True,      # ReadAnyDoc sends pages to a model, Claude by default
)
for loader in report.loader_comparison.loaders:
    print(loader)
```

The first loader is the one the others are measured against, so a low similarity means "different", not "wrong". Open the page to see
which one is right. ComplyDoc can mask personal data, but the model provider may still get the original pages.

We checked this on 27 December 2026 with ComplyDoc 0.8.11 and a small text PDF. No page was read by a model in that check.

## KnowFlow

[KnowFlow](https://github.com/knowflow-ai/KnowFlow) (a self-hosted knowledge base built on RAGFlow) sends its PDFs to a MinerU server.
The MinerU adapter from [WeKnora and Dify](#weknora-and-dify-apps-that-call-mineru) can take that server's place. Start it the same
way, with `HOST=0.0.0.0` so that the containers can reach it. Then set the address in `docker/knowflow-server/settings.yaml`:

```yaml
mineru:
  fastapi:
    url: "http://host.docker.internal:8004/key/choose-a-secret"   # the last part is your ADAPTER_KEY
```

Restart `knowflow-backend` and choose MinerU as the PDF parser of your knowledge base. If you run the backend without Docker, you can
set `MINERU_FASTAPI_URL` instead.

Good to know:

- KnowFlow gets the Markdown and splits it into chunks as usual. The chunks carry no place on the page, so KnowFlow cannot point to
  where a chunk sits in the PDF. For that it needs MinerU's own page file (`middle_json`), which the adapter does not make.
- Images are not returned.
- The backend, language, formula and table settings have no effect.
- Pages go to Claude on your own key by default. Reading typically takes 20 to 50 seconds a page.
- Use the `mineru_api.py` from 27 December 2026 or later. Older copies do not accept a key in the path.

We checked this on 27 December 2026 by running KnowFlow's own MinerU client, its step that saves the result and its chunk splitter
(commit 7cc9cb6) against the adapter, with a text PDF, a damaged file, a scan that gave no text and a wrong key. No page was read by a
model in that check, and we did not run the whole app.

## Loupe

[Loupe](https://github.com/AIScientists-Dev/loupe) (a self-hosted AI reviewer for scientific papers) reads the paper through a MinerU
server. The MinerU adapter from [WeKnora and Dify](#weknora-and-dify-apps-that-call-mineru) can take that server's place. Start it
the same way, then add two lines to Loupe's `.env`:

```bash
MINERU_API_URL=http://localhost:8004/key/choose-a-secret/file_parse   # the middle part is your ADAPTER_KEY
MINERU_TIMEOUT_SECONDS=3600                                           # the default is 10 minutes per part of the paper
```

Good to know:

- Loupe gets the text, the headings and the place of each block on the page.
- Loupe skips tables. It looks for a table's text under a name that neither MinerU nor the adapter uses.
- An unpublished paper leaves your machine, because pages go to Claude on your own key by default. If that is a problem, use a local
  model for reading. We have not measured how accurate that is.
- Reading typically takes 20 to 50 seconds a page.
- Use the `mineru_api.py` from 28 December 2026 or later. With older copies, the page numbers are wrong for every part of the paper
  after the first.

We checked this on 27 December 2026 by running Loupe's own MinerU client (commit edc33d2) against the adapter, with a whole text PDF,
parts of it, a damaged file, a scan that gave no text and a wrong key. Headings were checked with a made-up reading. No page was read by
a model in that check, and we did not run the whole app.

## Easy Dataset

[Easy Dataset](https://github.com/ConardLi/easy-dataset) (a tool that turns documents into training data for language models) can
convert PDFs through your own MinerU server. The MinerU adapter from
[WeKnora and Dify](#weknora-and-dify-apps-that-call-mineru) can take that server's place. Start it the same way, then:

1. In your project, open Project Settings, then Task Configuration.
2. Set "PDF Conversion (MinerU Local) URL Configuration" to `http://localhost:8004/key/choose-a-secret`. The last part is your
   `ADAPTER_KEY`. Easy Dataset adds `/file_parse` itself, so leave that off.
3. When you upload a PDF, choose "MinerU Local".

If Easy Dataset runs in Docker, `localhost` means its own container. Start the adapter with `HOST=0.0.0.0` on a network you trust, and
use an address the container can reach, such as `http://host.docker.internal:8004/key/choose-a-secret` on Docker Desktop.

Good to know:

- Put the key in the address, as above. Easy Dataset sends no key of its own, and it ignores a `user:password@` address.
- Easy Dataset keeps the Markdown only: headings, text and tables, without page numbers or pictures.
- Only PDFs go through this setting. Easy Dataset reads Word and EPUB files itself.
- Pages go to Claude on your own key by default. A local model also works, but we have not measured how accurate that is.
- Reading typically takes 20 to 50 seconds a page.

We checked this on 28 December 2026 by running Easy Dataset's own MinerU Local code (commit 4002b09) against the adapter, with a text
PDF, a damaged file, a scan that gave no text and a wrong key. No page was read by a model in that check, and we did not run the whole
app.

## ScholarAIO

[ScholarAIO](https://github.com/ZimoLiao/scholaraio) (a paper library that AI agents can search and write from) reads PDFs through a local
MinerU server when it finds one. The MinerU adapter from [WeKnora and Dify](#weknora-and-dify-apps-that-call-mineru) can take that
server's place. Start it the same way, then set two values under `ingest` in `config.local.yaml`:

```yaml
ingest:
  mineru_endpoint: http://localhost:8004/key/choose-a-secret   # the last part is your ADAPTER_KEY; no slash at the end
  chunk_page_limit: 10
```

Good to know:

- Leave off the last slash. With one, ScholarAIO finds the server but every paper fails with "Not Found".
- Keep `chunk_page_limit` low. ScholarAIO waits at most 10 minutes for each part of a paper, and reading typically takes 20 to 50 seconds
  a page. The default is 100 pages a part. Splitting needs `pip install "scholaraio[pdf]"`.
- ScholarAIO's status check passes even when the key is wrong. The mistake shows up at the first paper, as "Wrong or missing API key".
- If the adapter is not running, ScholarAIO uses MinerU's cloud service when you have set a MinerU token, and other local parsers when you
  have not.
- ScholarAIO gets the text, headings and tables, but no pictures.
- Pages go to Claude on your own key by default. A local model also works, but we have not measured how accurate that is.

We checked this on 28 December 2026 by running ScholarAIO's own MinerU code (commit 0068154) against the adapter, with a text PDF, the
same PDF split into parts, a scan that gave no text and a wrong key. ScholarAIO turns away a damaged PDF itself. No page was read by a
model in that check, and we did not run the whole app.

## PaperRead

[PaperRead](https://github.com/YuriyLin/PaperRead) (a desktop app for reading, translating and annotating papers) can work out a PDF's
structure with a MinerU server you run. The MinerU adapter from [WeKnora and Dify](#weknora-and-dify-apps-that-call-mineru) can take
that server's place. Start it the same way, then open PaperRead's settings, find "PDF Structure Extraction (MinerU, Optional)" and set:

- **Mode:** Local / Self-hosted API
- **Local Service URL (base URL):** `http://localhost:8004`
- **Access Token (optional):** your `ADAPTER_KEY`

Before the first paper, raise the time limit. Save the settings, close PaperRead, and add `"timeout": 3600` to the `mineru` part of
`config.json` (in the `PaperRead` folder in your home folder):

```json
"mineru": { "enabled": true, "mode": "local", "timeout": 3600 }
```

Keep the other values that are already there. This matters because reading typically takes 20 to 50 seconds a page and the default limit
is 5 minutes. When it runs out, PaperRead sends the same pages again, up to three times in all, and each one can cost you.

Good to know:

- "Test MinerU Connection" sends a tiny one-page PDF through the adapter, so it also checks your key.
- Pages go to Claude on your own key by default. An unpublished paper leaves your machine that way. A local model also works, but we
  have not measured how accurate that is.

We checked this on 29 December 2026 by running PaperRead's own MinerU code (commit fbd91de, version 1.5.6) against the adapter, with its
connection test, a text PDF, one page of it, a damaged file, a scan that gave no text and a wrong key. No page was read by a model in
that check, and we did not run the whole app.

## CubePlex

[CubePlex](https://github.com/cubeplexai/cubeplex) (an agent workspace for teams) can read documents with a Docling server. The
adapter from [Papra and DeepTutor](#papra-and-deeptutor-apps-that-call-docling) can take that server's place. Start it the same
way, then in CubePlex's `config/config.production.local.yaml`:

```yaml
parsers:
  docling_serve:
    base_url: "http://127.0.0.1:5001"      # where CubePlex can reach the adapter
    api_key: "choose-a-secret"             # same as ADAPTER_KEY
    timeout_sync_seconds: 1800
    async_threshold_mb: 100
```

Good to know:

- Set the last two lines. Without them CubePlex waits only 30 seconds for a file, and sends files over 3 MB as a background job
  that the adapter does not have.
- Pages go to Claude on your own key by default, and reading is slow: typically 20 to 50 seconds a page.
- CubePlex takes the first 20,000 characters of a file. For the rest it asks for a page range such as `3-5`, and only those pages of
  a PDF are read.
- When a file cannot be read, CubePlex shows the text `None` instead of an error. The reason is in the adapter's log.

We checked this on 26 December 2026 by running CubePlex's own Docling parser (main branch) against the adapter, with a ready-made
reading, real readings of a PDF with its own text and a Word file, page ranges, a damaged file and a wrong key. No page was read
by a model, and we did not run the whole app.

## RAGFlow

[RAGFlow](https://github.com/infiniflow/ragflow) can parse PDFs with a
[Docling server you run](https://github.com/infiniflow/ragflow/blob/main/docs/faq.mdx). The same adapter as above answers
that request with ReadAnyDoc.

```bash
pip install "readanydoc[engine]" fastapi uvicorn python-multipart
curl -O https://raw.githubusercontent.com/arpitpatel25/ReadAnyDoc/main/examples/docling_serve.py
export ANTHROPIC_API_KEY=sk-ant-...
export ADAPTER_KEY=choose-a-secret
python docling_serve.py                            # http://127.0.0.1:5001
```

In RAGFlow's `docker/.env`, then restart it:

```bash
DOCLING_SERVER_URL=https://parser.example.com      # where RAGFlow can reach the adapter
DOCLING_API_KEY=choose-a-secret                    # same as ADAPTER_KEY
```

Then choose **Docling** as the PDF parser in your dataset.

RAGFlow refuses private addresses such as `localhost` and `host.docker.internal` for this. Give the adapter a public HTTPS
address (a reverse proxy in front of it), and keep the key secret. For a test on your own machine, RAGFlow has
`ALLOW_ANY_HOST=1`, which turns that protection off for all its requests; its authors say not to use it in production.

Good to know:

- Pages go to Claude on your own key by default, and reading is slow: typically 20 to 50 seconds a page. RAGFlow waits 20
  minutes for a file by default (`LLM_HTTP_RESPONSE_HEADER_TIMEOUT`).
- RAGFlow gets each block with its page and box, so it can show where an answer came from. Tables keep their merged cells.
  Figures arrive as a text description, not as images.
- RAGFlow's `DOCLING_DO_OCR` and `DOCLING_PDF_BACKEND` settings have no effect on ReadAnyDoc.
- When a file cannot be read or the key is wrong, RAGFlow only shows "HTTP 404". The reason is in the adapter's log.

We checked this on 24 December 2026 by running RAGFlow v1.1.0's own Docling code against the adapter, with a text PDF, a
damaged file and a wrong key. On 27 December 2026 the same checks gave the same results with RAGFlow's development version
(commit 03efdff). We did not run the whole RAGFlow app.

**To read only some pages:** RAGFlow's Mistral OCR parser takes page ranges. Run the
[Mistral OCR adapter](#apps-that-call-mistral-ocr-litellm-open-webui) instead, give it a public HTTPS address in the same way,
then in RAGFlow under **Model providers** add Mistral with that address as the base URL and your `ADAPTER_KEY` as the key,
and choose `mistral-ocr-latest` as the PDF parser. RAGFlow takes only text and tables from this route, without boxes, and
leaves out page headers and footers, so use Docling when you want to see where an answer came from. We checked it on 2 January 2027 by
running the Mistral OCR code of RAGFlow v1.1.0 against the adapter: the key test, a whole PDF, one chosen page, the upload
route for large files, a scan without a model key and a wrong key. If you downloaded the adapter before that day, download it
again: RAGFlow's key test needs the new version.

## OGX

[OGX](https://github.com/ogx-ai/ogx) (open-source AI server with OpenAI-compatible files and vector stores) can send files to
a Docling server and get them back split into chunks. The adapter from
[Papra and DeepTutor](#papra-and-deeptutor-apps-that-call-docling) can take that server's place. Start it the same way. If
you downloaded the adapter before 26 December 2026, download it again: it could not return chunks before.

In OGX's config file, under `providers`, replace the file processor with this one:

```yaml
file_processors:
  - provider_id: docling-serve
    provider_type: remote::docling-serve
    config:
      base_url: http://127.0.0.1:5001
      api_key: choose-a-secret                     # same as ADAPTER_KEY
```

Good to know:

- Pages go to Claude on your own key by default, and reading is slow: typically 20 to 50 seconds a page. OGX stops waiting
  after 5 minutes, so use it for short files.
- Every chunk carries its headings and page numbers. Page headers, footers and page numbers are left out.
- The chunk size from OGX is followed approximately, counting 3 characters as a token. A table is never split, so a long
  one can go over the limit.
- PDF, Word, PowerPoint and images work. HTML files are refused.

We checked this on 25 December 2026 by running the Docling processor from OGX 2.0.0 against the adapter, in both its modes,
with a PDF, a Word file with a long table, a scan without a model key, a damaged file and a wrong key. No page was read by
a model in that check, and we did not run the whole server.

## OpenRAG

[OpenRAG](https://github.com/langflow-ai/openrag) reads every uploaded file with a Docling server. The same adapter as above
can take that server's place.

```bash
pip install "readanydoc[engine]" fastapi uvicorn python-multipart
curl -O https://raw.githubusercontent.com/arpitpatel25/ReadAnyDoc/main/examples/docling_serve.py
export ANTHROPIC_API_KEY=sk-ant-...
export ADAPTER_KEY=choose-a-secret                 # letters and digits only: it goes into an address below
HOST=0.0.0.0 PORT=5002 python docling_serve.py     # OpenRAG's own Docling server already uses 5001
```

In OpenRAG's `.env`, then restart it:

```bash
DOCLING_SERVE_URL=http://key:choose-a-secret@host.docker.internal:5002   # the part after "key:" is ADAPTER_KEY
```

OpenRAG has no setting for a Docling key, so the key goes into the address. OpenRAG can then write it to its own logs: use a
key you use nowhere else, and only on a network you trust.

Good to know:

- Pages go to Claude on your own key by default, for every file you add to OpenRAG.
- It is slow: typically 20 to 50 seconds a page, two files at a time. OpenRAG gives up after 30 minutes. For long PDFs,
  add `DOCLING_POLL_MAX_SECONDS=7200` under the backend's `environment` in its `docker-compose.yml`; in `.env` alone it is
  not passed on.
- For PDFs, OpenRAG gets each block with its page and box, and tables as cells. Other files arrive without page numbers.
  Figures arrive as a text description, not as images.
- OpenRAG's own OCR and table settings have no effect on ReadAnyDoc.
- Jobs are kept in memory. If you restart the adapter while a file is being read, add that file again.

We checked this on 25 December 2026 by running the Docling client code from OpenRAG v0.8.2 against the adapter, with a
ready-made reading of a PDF and a Word file, a damaged file, a crash during reading, and a missing and a wrong key. We did
not run the whole OpenRAG app.

## opendataloader-pdf

[opendataloader-pdf](https://github.com/opendataloader-project/opendataloader-pdf) converts PDFs on your computer, and can send
the hard pages (tables, scans) to a Docling server. The adapter from
[Papra and DeepTutor](#papra-and-deeptutor-apps-that-call-docling) can take that server's place. Start it the same way. If
you downloaded the adapter before 26 December 2026, download it again: it could not read single pages before.

```bash
opendataloader-pdf report.pdf -o out -f markdown,json \
  --hybrid docling-fast \
  --hybrid-chunk-size 1 \
  --hybrid-url http://127.0.0.1:5001/key/choose-a-secret     # the last part is your ADAPTER_KEY
```

Good to know:

- By default the tool picks the pages to send, and reads the rest itself for free. Add `--hybrid-mode full` to send every
  page. `--hybrid-chunk-size 1` makes sure you don't pay for the pages in between.
- Where the PDF has its own text, the tool keeps that text and takes the layout and tables from ReadAnyDoc. On scanned pages
  the text is ReadAnyDoc's too.
- The pages it sends go to Claude on your own key by default, and reading is slow: typically 20 to 50 seconds a page. The tool
  waits as long as it takes.
- If a page fails, the run stops with an error. With `--hybrid-fallback` the tool reads that page itself instead.
- The key is part of the address here, so it can show up in your shell history. The adapter keeps it out of its own log.

We checked this on 25 December 2026 with opendataloader-pdf 2.7.0: a PDF with tables, a two-page scan and a wrong key, with
ready-made readings in place of a model. We have not measured whether the result is more accurate than with Docling.

## paperless-gpt, gowall and Synaplan

[paperless-gpt](https://github.com/icereed/paperless-gpt) (AI helper for paperless-ngx),
[gowall](https://github.com/Achno/gowall) (command-line image and OCR tool) and
[Synaplan](https://github.com/metadist/synaplan) (self-hosted AI platform) can read files with a Docling server. The adapter
from [Papra and DeepTutor](#papra-and-deeptutor-apps-that-call-docling) can take that server's place. Start it the same way.
If you downloaded the adapter before 26 December 2026, download it again: none of the three has a field for a key, and older
copies don't accept one in the address used below.

In paperless-gpt's environment:

```yaml
OCR_PROVIDER: "docling"
DOCLING_URL: "http://host.docker.internal:5001/key/choose-a-secret"   # the last part is your ADAPTER_KEY
OCR_PROCESS_MODE: "whole_pdf"                                         # "image" and "pdf" send one page at a time
```

With gowall:

```bash
export DOCLING_BASE_URL=http://127.0.0.1:5001/key/choose-a-secret
gowall ocr invoice.pdf -p docling -m docling -f md      # -m is required but not used; -f md is needed to get any text
```

In Synaplan's `backend/.env`, then put Docling on the document chain under **Admin → AI infrastructure → Document reading**:

```bash
DOCLING_BASE_URL=http://host.docker.internal:5001/key/choose-a-secret
DOCLING_TIMEOUT_MS=600000                               # the default of 2 minutes only suits a few pages
```

Good to know:

- If the app runs in Docker, start the adapter with `HOST=0.0.0.0` so the container can reach it. On Linux, also add
  `extra_hosts: ["host.docker.internal:host-gateway"]` to the app's service.
- Pages go to Claude on your own key by default, and reading is slow: typically 20 to 50 seconds a page.
- paperless-gpt reads only the first 5 pages by default (`OCR_LIMIT_PAGES`), except in `whole_pdf` mode.
- gowall uses the `docling` command instead of the adapter if that command is installed.

We checked this on 25 December 2026: paperless-gpt's own Docling client and the whole gowall program, each with a PDF, a scan and
a wrong key, and Synaplan's request sent by hand. The scans used a ready-made reading, not a model. We did not run
paperless-gpt or Synaplan as a whole.

## RuoYi-Vue-Pro

[RuoYi-Vue-Pro](https://github.com/YunaiV/ruoyi-vue-pro) (芋道) can read knowledge-base files with a Docling server. The same
adapter as above can take that server's place. Start it as for [OpenRAG](#openrag), then set this in `application.yaml` of
`yudao-server`:

```yaml
yudao:
  ai:
    knowledge:
      docling:
        enabled: true
        url: http://127.0.0.1:5002
        api-key: ${DOCLING_API_KEY:}   # set DOCLING_API_KEY to your ADAPTER_KEY
        timeout: 60m                   # the default of 5 minutes only suits short files
```

Then choose Docling as the parsing engine (解析引擎) of the knowledge base.

Good to know:

- Pages go to Claude on your own key by default, and reading is slow: typically 20 to 50 seconds a page.
- You get Markdown with tables and the page count. Images in the file are not returned.
- We have not measured accuracy on Chinese documents.
- The Docling option is on RuoYi's main branch, after the v2026.11 release.
- [yudao-cloud](https://github.com/YunaiV/yudao-cloud), the microservice edition, has the same Docling client and the same
  settings. They are in `application.yaml` of its AI server module.

We checked this on 25 December 2026 by running RuoYi's own Docling client and result parser against the adapter, with a
ready-made reading of a PDF, a damaged file and a wrong key. We did not run the whole app.

## trpc-agent-go

[trpc-agent-go](https://github.com/trpc-group/trpc-agent-go), Tencent's agent framework for Go, can read knowledge files
with a Docling server. The same adapter as above can take that server's place. Start it as for [OpenRAG](#openrag), then
pass its address to the extractor:

```go
ext := docling.New( // trpc.group/trpc-go/trpc-agent-go/knowledge/extractor/docling
	docling.WithEndpoint("http://key:"+os.Getenv("ADAPTER_KEY")+"@127.0.0.1:5002"),
	docling.WithTimeout(60*time.Minute), // the default of 5 minutes only suits short files
)
src := file.New([]string{"report.pdf"}, file.WithExtractor(ext)) // .../knowledge/source/file
```

The extractor has no setting for a key, so the key goes inside the address.

Good to know:

- Pages go to Claude on your own key by default, and reading is slow: typically 20 to 50 seconds a page.
- You get Markdown with tables. Plain-text output is refused, and images are not returned.
- The framework sends files without their names. PDF, Word, Excel and images are recognised anyway; CSV and HTML files
  arrive as plain text.

We checked this on 25 December 2026 with trpc-agent-go v1.13.0 and a ready-made reading of a PDF, an image and a wrong
key. No page was read by a model in that check.

## AgenticOS

[AgenticOS](https://github.com/vstorm-co/agenticos) (self-hosted platform for AI agents and their knowledge bases) can read
documents with a "Markdown server" that you run. Download
[examples/agenticos.py](https://github.com/arpitpatel25/ReadAnyDoc/blob/main/examples/agenticos.py) and start it where
AgenticOS can reach it, on a network you trust:

```bash
pip install "readanydoc[engine]" fastapi uvicorn python-multipart
export ANTHROPIC_API_KEY=sk-ant-...
export ADAPTER_KEY=choose-a-secret
HOST=0.0.0.0 python agenticos.py            # port 8005
```

In AgenticOS, add a service connection of the kind **Document parser** and the Markdown style. Give it the address of the
adapter (for example `http://host.docker.internal:8005`) and a Vault key that holds your `ADAPTER_KEY`. **Test** shows the
ReadAnyDoc version when both are right. Then choose that connection as the parser of a collection.

Good to know:

- Pages go to Claude on your own key by default, and reading is slow: typically 20 to 50 seconds a page. AgenticOS waits 10
  minutes for a file; for long ones, raise the collection's `parse_timeout_seconds` (3600 at most).
- When AgenticOS stops waiting and sends the file again, it gets the reading already under way. You do not pay twice, unless
  the adapter was restarted in between.
- Text is kept page by page, so answers can name the page. `max_pages` is respected: later pages of a PDF are not read.
- Scans are read whether or not `ocr` is on. HTML and EPUB files are refused: use another parser for those. Old and
  OpenDocument formats (.xls, .odt) need LibreOffice on the machine that runs the adapter.
- When a file cannot be read, AgenticOS shows only the status; the reason is in the adapter's log.

We checked this on 26 December 2026 by running AgenticOS's own Markdown server client against the adapter, with ready-made
readings, real readings of PDFs with their own text and a Word file, a damaged file, a wrong key and a wait that ran out. No
page was read by a model, and we did not run the whole app.

## FastGPT

[FastGPT](https://github.com/labring/FastGPT) can send PDFs to a
[parsing service of your own](https://github.com/labring/FastGPT/blob/main/document/content/self-host/config/env.mdx) for
its enhanced PDF parsing. A small adapter in our examples answers that request with ReadAnyDoc.

```bash
pip install "readanydoc[engine]" fastapi uvicorn python-multipart
curl -O https://raw.githubusercontent.com/arpitpatel25/ReadAnyDoc/main/examples/fastgpt.py
export ANTHROPIC_API_KEY=sk-ant-...
export ADAPTER_KEY=choose-a-secret
python fastgpt.py                                  # http://127.0.0.1:8003
```

Set these for FastGPT, restart it, and turn on enhanced PDF parsing when you upload:

```bash
CUSTOM_PDF_PARSE_URL=http://127.0.0.1:8003/parse
CUSTOM_PDF_PARSE_KEY=choose-a-secret               # same as ADAPTER_KEY
```

If FastGPT runs in Docker, `127.0.0.1` is its own container. Start the adapter with `HOST=0.0.0.0` on a network you
trust and use `http://host.docker.internal:8003/parse`.

Pages go to Claude on your own key by default, and reading is slow: typically 20 to 50 seconds a page. FastGPT waits 10
minutes for a PDF by default; its settings allow up to 2 hours. A file that cannot be read fails with the reason.

We checked this on 24 December 2026 by running the request code from FastGPT v4.18.4 against the adapter, with a text PDF,
a scan without a model key, a damaged file and a wrong key. We did not run the whole FastGPT app.

## WeKnora and Dify (apps that call MinerU)

[WeKnora](https://github.com/Tencent/WeKnora) and Dify's
[MinerU plugin](https://github.com/langgenius/dify-official-plugins/tree/main/tools/mineru) can send files to a MinerU
server you run yourself. A small adapter in our examples answers that request with ReadAnyDoc.

```bash
pip install "readanydoc[engine]" fastapi uvicorn python-multipart
curl -O https://raw.githubusercontent.com/arpitpatel25/ReadAnyDoc/main/examples/mineru_api.py
export ANTHROPIC_API_KEY=sk-ant-...
export ADAPTER_KEY=choose-a-secret
python mineru_api.py                               # http://127.0.0.1:8004
```

**WeKnora:** in the parser engine settings, open MinerU (self-hosted) and enter `http://127.0.0.1:8004` as the endpoint
and your `ADAPTER_KEY` as the API key. Then choose MinerU as the parser for PDFs in your knowledge base. WeKnora blocks
private addresses by default, so allow this one and give long files more time:

```bash
SSRF_WHITELIST=127.0.0.1                           # add to your list if you already have one
WEKNORA_MINERU_TIMEOUT=60m                         # the default is about 17 minutes
```

**Dify:** install the MinerU plugin, choose **Local Deployment**, and enter `http://127.0.0.1:8004` as the Base URL and
your `ADAPTER_KEY` as the API token. The tool waits 9 minutes by default. For longer files, raise its timeout and Dify's own
`PLUGIN_MAX_EXECUTION_TIMEOUT` (600 seconds by default).

If the app runs in Docker, `127.0.0.1` is its own container. Start the adapter with `HOST=0.0.0.0` on a network you
trust and use `http://host.docker.internal:8004` (for WeKnora, allow `host.docker.internal` instead).

Good to know:

- Pages go to Claude on your own key by default, for every file the app sends.
- It is slow: typically 20 to 50 seconds a page.
- You get Markdown plus the page and position of each block, so WeKnora can point back to the source page. Images are not
  returned, and MinerU's own settings (backend, language, formulas) have no effect.
- A file that cannot be read fails with the reason.
- The adapter answers the `/file_parse` request of MinerU 1.x to 3.x, as JSON or as a zip file, the `/tasks` requests of
  MinerU 3, the upload requests of MinerU's hosted API (`/api/v4`), and the upload and job requests of MinerU 4.0 (`/v1`).
  It does not answer the task requests MinerU 4.1 added.

We checked this by running the MinerU client code of WeKnora v0.9.3 (27 December 2026) and of Dify's plugin 0.7.1
(24 December 2026) against the adapter, with a text PDF, a scan without a model key, a damaged file and a wrong key. In
WeKnora each block kept its page and position. We did not run the whole apps.

## OpenViking

[OpenViking](https://github.com/volcengine/OpenViking) (memory and knowledge store for AI agents) can send PDFs to your own
MinerU server, so it works with the adapter from the [section above](#weknora-and-dify-apps-that-call-mineru). Start it the
same way. If you downloaded the adapter before 26 December 2026, download it again: OpenViking needs the newer one.

In `ov.conf`, point the PDF parser at the adapter and use your `ADAPTER_KEY` as the token:

```json
"parsers": {
  "pdf": {
    "strategy": "mineru",
    "mineru_endpoint": "http://127.0.0.1:8004/api/v4",
    "mineru_token": "your-ADAPTER_KEY",
    "mineru_timeout": 3600
  }
}
```

Good to know:

- Use `"mineru"`, not `"auto"`. With `"auto"`, a failed file quietly falls back to OpenViking's built-in PDF reader.
- A wrong key stops OpenViking at its startup check, before any file is sent.
- Pages go to Claude on your own key by default, and reading is slow: typically 20 to 50 seconds a page. The default timeout
  is 5 minutes, so raise it as above.
- You get the text, with tables as HTML. Figures are not returned as images.

We checked this on 25 December 2026 by running the PDF parser and startup check from the installed OpenViking 0.6.0 package
against the adapter, with a ready-made reading of a PDF, a 30 MB file, a damaged file and a wrong key. We did not run the
whole server.

## LLM Wiki

[LLM Wiki](https://github.com/nashsu/llm_wiki) (a desktop app that turns your documents into a wiki) can read PDFs through a
MinerU server you run yourself. So it works with the adapter from the
[section above](#weknora-and-dify-apps-that-call-mineru). Start it the same way. If you downloaded the adapter before
26 December 2026, download it again: LLM Wiki needs its newer task requests.

In LLM Wiki's settings, open **MinerU PDF Parser**, turn on **Enable MinerU** and set:

| Setting | Value |
|---|---|
| Backend | Official self-hosted mineru-api |
| Local service endpoint | `http://127.0.0.1:8004` |
| Local API key (optional) | your `ADAPTER_KEY` |
| Parsing backend | leave it on Hybrid engine |

Good to know:

- LLM Wiki calls this backend "private, offline". With ReadAnyDoc, pages go to Claude on your own key by default. To keep
  them on your machine, point ReadAnyDoc at [a model you run yourself](../concepts/models.md).
- It waits up to an hour for a file, so longer PDFs work too. If reading fails, it uses its built-in parser instead.
- Its connection test does not check the key. A wrong key shows up only when you add a PDF.
- You get the text, with tables as Markdown. Figures are not returned as images.

We checked this on 25 December 2026 by running LLM Wiki's own MinerU client (version 0.6.13) against the adapter, with a
ready-made reading of a PDF, a 30 MB file, a damaged file and a wrong key. We did not run the whole app.

## SAG

[SAG](https://github.com/Zleap-AI/SAG) (an open-source knowledge base for people and agents) can send PDFs to a self-hosted
MinerU 4 server. So it works with the adapter from the [section above](#weknora-and-dify-apps-that-call-mineru). Start it the
same way, with `HOST=0.0.0.0` so SAG's container can reach it. If you downloaded the adapter before 26 December 2026, download
it again: older copies do not know the requests SAG sends.

In SAG's `.env`:

```bash
SAG_DOCUMENT_PARSER=auto
SAG_MINERU_PROVIDER=self_hosted
SAG_MINERU_BASE_URL=http://host.docker.internal:8004
SAG_MINERU_API_KEY=your-ADAPTER_KEY
SAG_MINERU_ALLOW_PRIVATE_BASE_URL=true                    # the adapter runs on your own machine or network
```

On Linux, also add `extra_hosts: ["host.docker.internal:host-gateway"]` to the `api` service in its `compose.yaml`. Then run
`docker compose up -d` again. MinerU settings you saved in SAG earlier win over these lines.

Good to know:

- Pages go to Claude on your own key by default, and reading is slow: typically 20 to 50 seconds a page. SAG waits 5 minutes
  for a PDF. For longer ones, add `SAG_MINERU_POLL_TIMEOUT: 3600` to the `api` service's `environment` in `compose.yaml`: its
  `compose.yaml` does not pass that setting on from `.env`.
- After any error, such as a wrong key or the time limit, SAG reads the PDF with its own MarkItDown instead and carries on. If
  a scan fails or tables look flat, check the adapter's log.
- SAG sends only PDFs here, not images or Office files. Headings come back with their page. Figures are not returned as images.

We checked this on 26 December 2026 by running SAG's own document preparation code against the adapter, with a ready-made
reading of a PDF with a table, a real reading of a PDF's own text, a damaged file and a wrong key. No page was read by a model,
and we did not run the whole app.

## Knowhere

[Knowhere](https://github.com/Ontos-AI/knowhere) (turns documents into chunks for AI agents) can take the text of PDF pages
from MinerU's hosted API, and lets you change that API's address. So it works with the adapter from the
[section above](#weknora-and-dify-apps-that-call-mineru). Start it the same way, with `HOST=0.0.0.0` so Knowhere's container can
reach it. If you downloaded the adapter before 26 December 2026, download it again: Knowhere needs a file that older copies did
not return.

In the `.env` of your [self-hosted Knowhere](https://github.com/Ontos-AI/knowhere-self-hosted), then restart it:

```bash
PAGE_MEMORY_FINE_TEXT_EXTRACTOR=mineru                    # off by default
MINERU_URL=http://host.docker.internal:8004/api/v4
MINERU_API_KEYS=your-ADAPTER_KEY
```

On Linux, also add `extra_hosts: ["host.docker.internal:host-gateway"]` to the `app` service in its `compose.yaml`.

Good to know:

- Without the first line, Knowhere reads PDFs itself and never calls the adapter.
- Pages go to Claude on your own key by default, and reading is slow: typically 20 to 50 seconds a page. Knowhere waits about
  20 minutes for each part of a document, then uses its own OCR instead. It does the same after any error, such as a wrong
  key, so check its log.
- Knowhere takes the text and the tables. Figures are not returned as images.

We checked this on 26 December 2026 by running Knowhere's own MinerU client and page-text code against the adapter, with a
ready-made reading of a PDF with a table, a real reading of a PDF's own text, and a wrong key. No page was read by a model, and
we did not run the whole app.

## Banana Slides

[Banana Slides](https://github.com/Anionex/banana-slides) (makes slide decks with AI) reads reference PDFs through MinerU's
hosted service, and lets you change that address. So it works with the adapter from the
[section above](#weknora-and-dify-apps-that-call-mineru). Start it the same way. If you downloaded the adapter before
26 December 2026, download it again: Banana Slides needs its new upload requests.

Set these in its `.env`, or enter the same values as the MinerU address and token in its settings:

```bash
MINERU_API_BASE=http://127.0.0.1:8004              # from Docker: http://host.docker.internal:8004
MINERU_TOKEN=your-ADAPTER_KEY
```

Good to know:

- Banana Slides stops waiting after 10 minutes. Pages go to Claude on your own key by default and typically take 20 to 50
  seconds each, so use it for short PDFs.
- You get the text, with tables as HTML. Figures are not returned as images, so it cannot reuse them in the slides.

We checked this on 25 December 2026 by running Banana Slides' own file parser (main branch) against the adapter, with a
ready-made reading of a PDF, a 30 MB file, a damaged file and a wrong key. We did not run the whole app.

## LandPPT

[LandPPT](https://github.com/sligter/LandPPT) (makes slide decks from your documents) can read PDFs through MinerU's hosted
service, and lets you change that address. So it works with the adapter from the
[section above](#weknora-and-dify-apps-that-call-mineru). Start it the same way. If you downloaded the adapter before
26 December 2026, download it again: LandPPT needs its new upload requests.

In LandPPT's AI settings, open the MinerU section and fill in **MinerU API Key** and **MinerU API Base URL**. Or set the
same values in its `.env`:

```bash
MINERU_API_KEY=your-ADAPTER_KEY
MINERU_BASE_URL=http://127.0.0.1:8004/api/v4       # from Docker: http://host.docker.internal:8004/api/v4
```

Good to know:

- When you create a deck, set PDF 处理方式 (PDF processing) to 高质量 · Mineru (`magic_pdf`).
- It stops waiting after 5 minutes and then reads the PDF with its own basic reader (PyPDF2 or MarkItDown), noting that
  only in its log. Pages go to Claude on your own key by default and typically take 20 to 50 seconds each, so use it for
  short PDFs.
- You get the text, with tables as HTML. Figures are not returned as images.

We checked this on 25 December 2026 by running LandPPT's own MinerU client (version 0.6.0) against the adapter, with a
ready-made reading of a PDF, a 30 MB file, a damaged file and a wrong key. We did not run the whole app.

## PPTAgent

[PPTAgent](https://github.com/icip-cas/PPTAgent) (makes slide decks with AI) can read source PDFs through your own MinerU
address. So it works with the adapter from the [section above](#weknora-and-dify-apps-that-call-mineru). Start it the same
way. If you downloaded the adapter before 27 December 2026, download it again: PPTAgent needs its new `pdf` upload.

In the environment of PPTAgent's document conversion MCP server (`any2markdown`), set the address, with your
`ADAPTER_KEY` inside it, and leave `MINERU_API_KEY` unset, because it wins over the address:

```bash
MINERU_API_URL=http://key:your-ADAPTER_KEY@127.0.0.1:8004/file_parse
```

Good to know:

- It stops waiting after 5 minutes. Pages go to Claude on your own key by default and typically take 20 to 50 seconds
  each, so use it for short PDFs.
- You get the text, with tables as HTML. Figures are not returned as images.

We checked this on 27 December 2026 by running PPTAgent's own MinerU client (version 1.1.39) against the adapter, with a
text PDF, a damaged file, a wrong key and no key. No page was read by a model in that check, and we did not run the whole
app.

### DeepSlide

[DeepSlide](https://github.com/PUITAR/DeepSlide) (plans, writes and rehearses talks) ships PPTAgent's document converter in its
`deeppresenter` folder, so the same address works there. Set `MINERU_API_URL` in its `mcp.json` and leave `MINERU_API_KEY` unset.
We ran its copy of the client (commit d08de08) against the adapter on 28 December 2026: a text PDF was read, and a damaged file, a
scan that gave no text and a wrong key each gave a clear error. We did not run the whole app.

## MemoryBear and Bisheng

Both can send PDFs to your own MinerU server, so they work with the adapter from the
[section above](#weknora-and-dify-apps-that-call-mineru). Start it the same way. If you downloaded the adapter before
26 December 2026, download it again: MemoryBear needs its new task requests, and Bisheng loses tables without the newer one.

**[MemoryBear](https://github.com/SuanmoSuanyangTechnology/MemoryBear)** (memory platform for AI agents): it has no field
for a key, so put your `ADAPTER_KEY` inside the address. Set this wherever MemoryBear reads its settings, because its own
default is a public server. Then choose MinerU as the PDF parser for your knowledge base.

```bash
MINERU_V3_APISERVER=http://key:your-ADAPTER_KEY@127.0.0.1:8004   # from Docker: @host.docker.internal:8004
```

**[Bisheng](https://github.com/dataelement/bisheng)** (platform for building AI apps at work): in the system configuration,
choose the older MinerU option, not MinerU V4, and raise its timeout from 60 seconds.

```yaml
knowledges:
  loader_provider: mineru
  mineru:
    url: http://127.0.0.1:8004/file_parse
    timeout: 3600
    headers:
      Authorization: Bearer your-ADAPTER_KEY
```

Good to know:

- Pages go to Claude on your own key by default, and reading is slow: typically 20 to 50 seconds a page. MemoryBear stops
  waiting after 30 minutes; raise `MINERU_V3_POLL_TIMEOUT_SECONDS` for long files.
- In MemoryBear the address, key included, can show up in error messages. Pick a key you use nowhere else, made of letters
  and digits.
- In Bisheng the page numbers are right, but the highlighted spot on a page can be off, because this output gives positions
  on a 0 to 1000 scale.
- You get the text, with tables as HTML. Figures are not returned as images.

We checked this on 25 December 2026 by running the MinerU client code of MemoryBear v0.5.10 and Bisheng v3.1.3 against the
adapter, with a ready-made reading of a PDF, a 30 MB file, a damaged file and a wrong key. We did not run the whole apps.

## KnowWork

[KnowWork](https://github.com/knowflow-ai/KnowWork) (self-hosted agent platform for teams) reads scans and pictures attached to
a chat with a MinerU server you run. The adapter from the [section above](#weknora-and-dify-apps-that-call-mineru) can take
that server's place. KnowWork runs in Docker, so start the adapter so that containers can reach it, on a network you trust:

```bash
HOST=0.0.0.0 python mineru_api.py
```

In KnowWork's admin console, open **Models → Document parsing** (模型 → 文档解析). Enter the address of the machine the adapter
runs on, for example `http://192.168.1.20:8004`, and your `ADAPTER_KEY` as the token. Leave the parsing mode on automatic.

Good to know:

- Pages go to Claude on your own key by default. KnowWork takes the text of ordinary PDF, Word and PowerPoint attachments itself,
  so only scans and pictures are sent.
- The connection test in KnowWork also passes with a wrong key. Send one scan in a chat to be sure.
- Reading is slow: typically 20 to 50 seconds a page. KnowWork stops waiting after 10 minutes, so use it for short scans.
- KnowWork gets the text, with tables as HTML. Figures are not returned as images.
- The enterprise edition's built-in knowledge base also asks for MinerU's own layout data, which the adapter does not return.
  We have not tested it.

We checked this on 27 December 2026 by running the MinerU client code from KnowWork's main branch (commit 9f5154c) against the
adapter, with a text PDF, a scan without a model key, a damaged file and a wrong key. No page was read by a model in that check,
and we did not run the whole app.

## Cherry Studio and OpenMAIC

Both can send PDFs to your own MinerU server, so they work with the adapter from the
[section above](#weknora-and-dify-apps-that-call-mineru). Start it the same way.

**[Cherry Studio](https://github.com/CherryHQ/cherry-studio)** (desktop AI client): in its file processing settings, under
**Doc Parsing**, choose **Open MinerU**. Enter `http://127.0.0.1:8004` as the **API Base URL** and your `ADAPTER_KEY` as
the **API Key**. If you downloaded the adapter before 25 December 2026, download it again: Cherry Studio needs its new health check.

**[OpenMAIC](https://github.com/THU-MAIC/OpenMAIC)** (turns documents into AI classes): set these for the server, then
choose MinerU to read PDFs.

```bash
PDF_MINERU_BASE_URL=http://127.0.0.1:8004          # from Docker: http://host.docker.internal:8004
PDF_MINERU_API_KEY=your-ADAPTER_KEY
```

Good to know:

- Pages go to Claude on your own key by default, and reading is slow: typically 20 to 50 seconds a page. Try a short PDF
  first.
- You get the text, with tables as HTML. Figures are not returned as images, so OpenMAIC has none to put in a class.

We checked this on 25 December 2026 by running the MinerU client code of Cherry Studio v2.2.11 and OpenMAIC v1.7.1 against
the adapter, with a ready-made reading of a PDF and a wrong key, plus a damaged and a 30 MB file for Cherry Studio. We did
not run the whole apps.

## llm-for-zotero and DEEIX-Chat

Both can use your own MinerU server, so they work with the adapter from the
[section above](#weknora-and-dify-apps-that-call-mineru). Start it the same way.

**[llm-for-zotero](https://github.com/yilewang/llm-for-zotero)** (chat with your papers inside Zotero): in the plugin's
**MinerU** settings, check **Enable MinerU** and **Use local MinerU server**. Set **Local API Base URL** to
`http://127.0.0.1:8004` and **Local service API key** to your `ADAPTER_KEY`. The backend you pick there changes nothing:
ReadAnyDoc reads the pages.

**[DEEIX-Chat](https://github.com/DEEIX-AI/DEEIX-Chat)** (self-hosted AI chat): in the admin file settings, set
**MinerU service type** to **Self-hosted** and **MinerU service URL** to the adapter's address (from Docker:
`http://host.docker.internal:8004`). Use your `ADAPTER_KEY` as the token, and raise the timeout from 180 to 600 seconds,
the most it allows. Its connection check
passes even with a wrong key, so test with a real file.

Good to know:

- Pages go to Claude on your own key by default, and reading is slow: typically 20 to 50 seconds a page. llm-for-zotero
  sets no time limit, but DEEIX-Chat gives up after its timeout, so use it for short files.
- You get the text, with tables as HTML. Figures are not returned as images, so llm-for-zotero cannot show or interpret
  them from this output.

We checked this on 25 December 2026 by running the MinerU client code of llm-for-zotero v3.9.24 and DEEIX-Chat v0.4.6
against the adapter, with a ready-made reading of a PDF, a 30 MB file and a wrong key. We did not run it inside Zotero, or
run the whole chat app.

## LaTeXSnipper

[LaTeXSnipper](https://github.com/SakuraMathcraft/LaTeXSnipper) (desktop formula and page OCR) can use a local MinerU
server as its external model, so it works with the adapter from the
[section above](#weknora-and-dify-apps-that-call-mineru). Start it the same way. In the external model settings, choose
MinerU, then enter `http://127.0.0.1:8004` as the address and your `ADAPTER_KEY` as the API key. Leave the endpoints at
`/file_parse` and `/health`.

Good to know:

- Raise the timeout from 60 to 300 seconds, the most it allows. Pages go to Claude on your own key by default and typically
  take 20 to 50 seconds each, so send a few pages at a time.
- Its connection test passes even with a wrong key, so test with a real page.
- You get Markdown for the whole page. For a single cropped formula, its built-in recogniser is made for that.

We checked this on 25 December 2026 by running LaTeXSnipper's own MinerU client code against the adapter, with a ready-made
reading of a PDF, an image and a 30 MB file, plus a damaged file and a wrong key. We did not run the desktop app.

## Zotero AI Butler and DocuTranslate

Two more apps that can use your own MinerU server also work with the adapter from the
[section above](#weknora-and-dify-apps-that-call-mineru). Start it the same way.

**[Zotero AI Butler](https://github.com/steven-jianhao-li/zotero-AI-Butler)** (reads and summarises papers in Zotero): in
the API settings, set the PDF mode to MinerU and choose **Custom server**. Enter `http://127.0.0.1:8004` as the server
address and your `ADAPTER_KEY` as the key, and pick **MinerU 2.x / 3.x (native API)** as the format.

**[DocuTranslate](https://github.com/xunbu/docutranslate)** (translates documents):

```python
result = client.translate(
    "report.pdf",
    convert_engine="mineru_deploy",
    mineru_deploy_base_url="http://127.0.0.1:8004",
    mineru_deploy_api_key="your ADAPTER_KEY",
)
```

Good to know:

- Pages go to Claude on your own key by default, and reading is slow: typically 20 to 50 seconds a page.
- You get the text, with tables as HTML. Figures are not returned as images.
- DocuTranslate waits about 33 minutes for a file. Zotero may stop waiting sooner, so try a short paper first.

We checked this on 25 December 2026 by running the MinerU client code of Zotero AI Butler v5.2.0 and DocuTranslate 1.7.11
against the adapter, with a ready-made reading of a PDF, a 30 MB file and a wrong key. We did not run it inside Zotero, or
run a full translation.

## Apps that call Unstructured (Flowise, LangChain)

Some apps send files to an Unstructured API address. The one-file adapter
[examples/unstructured_api.py](https://github.com/arpitpatel25/ReadAnyDoc/blob/main/examples/unstructured_api.py)
answers the same request (`POST /general/v0/general`), with ReadAnyDoc reading the pages:

```bash
pip install "readanydoc[engine]" fastapi uvicorn python-multipart
curl -O https://raw.githubusercontent.com/arpitpatel25/ReadAnyDoc/main/examples/unstructured_api.py
export ANTHROPIC_API_KEY=sk-ant-...          # pages go to Claude on your own key by default
export ADAPTER_KEY=choose-a-secret
python unstructured_api.py                   # http://127.0.0.1:8005
```

**Flowise:** in the **Unstructured File Loader** node, set **Unstructured API URL** to
`http://127.0.0.1:8005/general/v0/general` and connect an Unstructured credential whose API key is your `ADAPTER_KEY`.
If Flowise runs in Docker, start the adapter with `HOST=0.0.0.0` and use `http://host.docker.internal:8005/general/v0/general`.
`HOST=0.0.0.0` lets other machines on your network reach it, so use a long key.

**LangChain's `UnstructuredLoader`:** give it the address without the path.

```python
from langchain_unstructured import UnstructuredLoader

docs = UnstructuredLoader("report.pdf", partition_via_api=True,
                          url="http://127.0.0.1:8005", api_key="choose-a-secret").load()
```

If you are starting fresh in LangChain, use [ReadAnyDocLoader](#langchain) instead: it needs no server.

**Haystack's `UnstructuredFileConverter`:** both the short address and the full one work.

```python
from haystack.utils import Secret
from haystack_integrations.components.converters.unstructured import UnstructuredFileConverter

converter = UnstructuredFileConverter(api_url="http://127.0.0.1:8005/general/v0/general",
                                      api_key=Secret.from_token("choose-a-secret"))
documents = converter.run(paths=["report.pdf"])["documents"]
```

**DeepSearcher** (its Unstructured loader): set `UNSTRUCTURED_API_URL=http://127.0.0.1:8005` and
`UNSTRUCTURED_API_KEY` to your `ADAPTER_KEY`. Leave the path off: with it, every request fails.

**Unstructured's Python client:** `UnstructuredClient(server_url="http://127.0.0.1:8005", api_key_auth="choose-a-secret")`.
It can split a long PDF into parts and send them side by side; page numbers stay right.

What you get is Unstructured's list of elements (`Title`, `NarrativeText`, `ListItem`, `Table` and so on) with page
numbers, `text_as_html` for tables, and coordinates when asked for. What differs:

- `strategy`, OCR language and model settings are ignored. Every page is read the same way.
- Chunking works for `basic`, `by_title` and `by_page`, done in a simpler way, so chunk edges differ. `by_similarity` is refused.
- Images are not returned, and only JSON output is.
- A file nothing could be read from gives an error, not an empty list. If only some pages fail, the rest come back and the
  adapter's log names the failed ones.

Checked on 1 January 2027 with Flowise's loader code, `langchain-unstructured` 1.1.0, Haystack's converter,
`unstructured-client` 0.47.0 and the `unstructured-ingest` pipeline DeepSearcher uses, with prepared page results. Flowise and
DeepSearcher were not run as whole apps.

## Apps that call Apache Tika (Open WebUI, OpenArchiver, tika-python)

Many apps send files to an Apache Tika server to get their text. Tika reads the text stored in a file; for a scan it needs
OCR set up. The one-file adapter
[examples/tika_server.py](https://github.com/arpitpatel25/ReadAnyDoc/blob/main/examples/tika_server.py) answers the same
requests, with ReadAnyDoc reading the pages, so scans are read and tables keep their rows:

```bash
pip install "readanydoc[engine]" fastapi uvicorn
curl -O https://raw.githubusercontent.com/arpitpatel25/ReadAnyDoc/main/examples/tika_server.py
export ANTHROPIC_API_KEY=sk-ant-...          # pages go to Claude on your own key by default
export ADAPTER_KEY=choose-a-secret
python tika_server.py                        # http://127.0.0.1:9998
```

Tika has no API key, so the key goes in the address. Use `http://127.0.0.1:9998/key/choose-a-secret` wherever the app asks
for its Tika server. From an app in Docker, start the adapter with `HOST=0.0.0.0` and use `host.docker.internal` instead
of `127.0.0.1`; that lets other machines on your network reach it, so use a long key.

**Every file the app sends is a paid read**, about $0.003-0.005 a page, and takes 20 to 50 seconds a page. Keep Tika for
apps that index everything they see, such as a whole file store.

- **Open WebUI:** choose Tika as the document extraction engine, give it the address above and set the Tika version to 4, which
  gives Markdown. On a version of Open WebUI with no such setting, start the adapter with `TIKA_API=3`.
  The [Open WebUI guide](#open-webui) has a second way, with a loader made for it.
- **OpenArchiver:** set `TIKA_URL` to the address. It sends every readable attachment and gives up on a file after three
  minutes, so long scans will be missed.
- **DeepTutor:** choose Tika under Settings, Document Parsing, and give the address. It waits five minutes for a file.
- **tika-python:** it waits only 60 seconds unless told otherwise.

```python
import os
os.environ["TIKA_CLIENT_ONLY"] = "1"          # before the import: do not download or start Tika
os.environ["TIKA_SERVER_ENDPOINT"] = "http://127.0.0.1:9998/key/choose-a-secret"
from tika import parser

print(parser.from_file("scan.pdf", requestOptions={"timeout": 3600})["content"])
```

What differs from Tika:

- It reads PDFs, images and Office files, not Tika's thousand file types. Other files are refused (415).
- Metadata is only the file name and type; `/meta` reads nothing. Files attached inside a file are not opened.
- A file nothing could be read from gives an error (502), not empty text. If only some pages fail, the rest come back and the
  adapter's log names the failed ones.
- The form-upload routes (`/rmeta/form` and `/meta/form`) and language detection are not there.

Checked on 1 January 2027 with tika-python, the text and HTML calls of `tika-client`, Open WebUI's and DeepTutor's own loader
code and OpenArchiver's two request shapes, using prepared page results. The whole apps were not run.

## Apps that call Mistral OCR (LiteLLM, Open WebUI)

Some apps that send files to Mistral OCR let you change Mistral's address. The one-file adapter
[examples/mistral_ocr.py](https://github.com/arpitpatel25/ReadAnyDoc/blob/main/examples/mistral_ocr.py) answers the same
requests with ReadAnyDoc, one Markdown text per page. Nothing goes to Mistral:

```bash
pip install "readanydoc[engine]" fastapi uvicorn python-multipart
curl -O https://raw.githubusercontent.com/arpitpatel25/ReadAnyDoc/main/examples/mistral_ocr.py
export ANTHROPIC_API_KEY=sk-ant-...          # pages go to Claude on your own key by default
export ADAPTER_KEY=choose-a-secret
python mistral_ocr.py                        # http://127.0.0.1:8006
```

Use `http://127.0.0.1:8006/v1` as the Mistral address and your `ADAPTER_KEY` as the Mistral API key. From an app in Docker,
start the adapter with `HOST=0.0.0.0` and use `host.docker.internal` instead of `127.0.0.1`; that lets other machines on
your network reach it, so use a long key.

**LiteLLM:**

```python
import base64
import litellm

pdf = base64.b64encode(open("scan.pdf", "rb").read()).decode()
result = litellm.ocr(
    model="mistral/mistral-ocr-latest",      # LiteLLM's name for the format; ReadAnyDoc reads the pages
    api_base="http://127.0.0.1:8006/v1",
    api_key="choose-a-secret",
    document={"type": "document_url", "document_url": f"data:application/pdf;base64,{pdf}"},
    timeout=3600,
)
print(result.pages[0].markdown)
```

**LiteLLM's proxy server:** put the same address in its `config.yaml`, with your `ADAPTER_KEY` in `READANYDOC_ADAPTER_KEY`:

```yaml
model_list:
  - model_name: readanydoc
    litellm_params:
      model: mistral/mistral-ocr-latest
      api_base: http://127.0.0.1:8006/v1
      api_key: os.environ/READANYDOC_ADAPTER_KEY
      timeout: 3600
    model_info:
      mode: ocr
```

Then anyone with a key for your proxy can send it a file:

```bash
curl http://localhost:4000/v1/ocr -H "Authorization: Bearer $LITELLM_KEY" -F model=readanydoc -F "file=@scan.pdf"
```

LiteLLM does not know the price, so it counts these reads as free, and a LiteLLM budget will not stop them. They are not free:
about $0.003-0.005 a page.

**Mistral's Python client:** `Mistral(api_key="choose-a-secret", server_url="http://127.0.0.1:8006")`, without `/v1`. Then
`files.upload`, `files.get_signed_url` and `ocr.process` work as usual, with `pages` too.

**Open WebUI:** choose Mistral OCR as the content extraction engine and give it the address and key above. When a file
cannot be read, this route of Open WebUI saves the error message as the file's text, so we suggest the
[External engine](#open-webui) there instead: it fails the upload and says why.

**Sparrow:** choose its Mistral backend with an OCR model on its own, such as `mistral-ocr-latest`, and start it with
`MISTRAL_SERVER_URL=http://127.0.0.1:8006` and your `ADAPTER_KEY` as `MISTRAL_API_KEY`. Each page comes back as titles, text and
tables. Sparrow's second mode, where a Mistral chat model fills in fields after the OCR, does not work: this adapter has
no chat model.

**AutoRAG** ([Marker-Inc-Korea/AutoRAG](https://github.com/Marker-Inc-Korea/AutoRAG), document search for AI agents): in its
`config.json` (by default `~/.autorag/config.json`), add this to the file's settings and set `READANYDOC_ADAPTER_KEY` to your
`ADAPTER_KEY` in AutoRAG's environment:

```json
{
  "visualParse": {
    "ocr": {
      "engine": "api",
      "model": {
        "provider": "mistral",
        "id": "mistral-ocr-latest",
        "baseUrl": "http://127.0.0.1:8006",
        "apiKeyEnv": "READANYDOC_ADAPTER_KEY"
      },
      "timeoutMs": 600000
    }
  }
}
```

Then run `autorag refresh --method visual`. AutoRAG first asks its own decision model whether a page needs OCR, so that model
sees the page images too, and only the pages it picks reach ReadAnyDoc. Keep `timeoutMs`: AutoRAG otherwise gives up after 60
seconds.

**Bifrost** ([maximhq/bifrost](https://github.com/maximhq/bifrost), AI gateway): give its Mistral provider the adapter's address,
without `/v1`, in `config.json`:

```json
{
  "providers": {
    "mistral": {
      "keys": [
        {"name": "readanydoc", "value": "env.READANYDOC_ADAPTER_KEY", "models": ["mistral-ocr-latest"], "weight": 1.0}
      ],
      "network_config": {
        "base_url": "http://127.0.0.1:8006",
        "default_request_timeout_in_seconds": 3600
      }
    }
  }
}
```

Set `READANYDOC_ADAPTER_KEY` to your `ADAPTER_KEY`, then send Bifrost's `/v1/ocr` the model `mistral/mistral-ocr-latest` and the
file as a base64 data URL. Two things to know first:

- The address is for the whole Mistral provider, so Mistral chat and embeddings stop working in that Bifrost. Bifrost
  does not allow a second, custom provider of the Mistral kind, so use this only where you do not need Mistral's own models.
- If the adapter is on another machine or in another container, also set `"allow_private_network": true` in `network_config`.
  Bifrost refuses private addresses otherwise.

**OmniRoute** ([diegosouzapw/OmniRoute](https://github.com/diegosouzapw/OmniRoute), AI gateway): add a Mistral connection with your
`ADAPTER_KEY` as its API key, then edit the connection, choose **Advanced: override base URL** and enter the full path:
`http://127.0.0.1:8006/v1/ocr`. Send OmniRoute's `/v1/ocr` the model `mistral/mistral-ocr-latest` and the file as a base64 data
URL. Make this the only Mistral connection: chat cannot use this address, and with a second connection some of your files could go
to Mistral. OmniRoute waits 10 minutes for a provider by default; set `FETCH_TIMEOUT_MS` higher for long files.

**PraisonAI** ([MervinPraison/PraisonAI](https://github.com/MervinPraison/PraisonAI), AI agents): give its `OCRAgent` the
address and key. In Python, `OCRAgent(llm="mistral/mistral-ocr-latest", base_url="http://127.0.0.1:8006/v1",
api_key="choose-a-secret")`, then call `read` or `extract` with the file as a base64 data URL; a file path does not work there. In
TypeScript, pass `baseUrl` and `apiKey` instead, and a file path works.

**RAGFlow** can use it too, for page ranges: see [its section](#ragflow).

**LibreChat** has [its own section](#librechat).

What differs from Mistral OCR:

- It takes 20 to 50 seconds a page. An app that gives up and asks again within the hour gets the first reading, and you do
  not pay twice.
- With `include_blocks`, every block of a PDF or image comes with its box, in pixels at 200 dots per inch. Office files have no
  boxes. Images and confidence scores do not come back.
- Tables stay in the page's text. Requests with an annotation format are refused.
- Web addresses are refused: upload the file or send it inside the request. Uploads stay in memory for an hour at most.
- A file nothing could be read from gives an error, not empty pages. If only some pages fail, they come back empty and the
  adapter's log names them.

Checked on 1 January 2027 with Mistral's Python client 3.14.0, LiteLLM 1.116.0 and Open WebUI's own loader code: text PDFs, a
Word file, chosen pages, a damaged file, a scan without a model key and a wrong key. AutoRAG 2.21.1's own OCR code was checked
on 2 January 2027 with a prepared page result, an image without a model key and a wrong key. Sparrow's own Mistral code was checked
with prepared page results. Bifrost's core 1.22.0 was run against the adapter on 2 January 2027: a text PDF, one chosen page, a
Word file, a damaged file, a scan without a model key, a web address and a wrong key. OmniRoute 3.8.57's own OCR code passed the
same checks that day. LiteLLM 1.116.0's proxy server was run too, and PraisonAI's `OCRAgent` (Python 1.14.0, and the TypeScript code of
4.14.0), with a text PDF, one chosen page, a scan without a model key and a wrong key. The whole Open WebUI, AutoRAG, Sparrow, Bifrost and OmniRoute apps were not run.

## PuffinParse

[PuffinParse](https://github.com/puffinparse/puffinparse) puts many document parsers behind one API. Its Reducto
provider reads its address from `REDUCTO_BASE_URL`, and a ReadAnyDoc server speaks Reducto's API, so you can point
it at your own server without any new code:

```bash
readanydoc serve                                   # http://localhost:8000
export REDUCTO_BASE_URL=http://localhost:8000
export REDUCTO_API_KEY=anything                    # or your READANYDOC_API_KEY if the server has one set
```

Then call PuffinParse's `reducto` provider as usual. We checked this on 19 December 2026 with the requests that
provider sends (upload, `/parse` with its `settings.model` values, `/parse_async` and `/job` polling) against
readanydoc 0.4.13. The `settings.model` value is accepted and ignored: pages are read by the model your server is
configured with.

## DocETL

[DocETL](https://github.com/ucbepic/docetl) (pipelines that run a language model over many documents) reads PDFs with PyMuPDF when
you point it at a folder, which finds no text in a scan. A custom parsing tool can use ReadAnyDoc instead. DocETL runs the
function inside its own Python, so install both in one environment (Python 3.12 or 3.13):

```bash
pip install docetl "readanydoc[engine]"
export ANTHROPIC_API_KEY=sk-ant-...
```

List your files in `files.json`, for example `[{"id": 1, "path": "reports/q3.pdf"}]`. Then, in your pipeline file:

```yaml
parsing_tools:
  - name: readanydoc_to_markdown
    function_code: |
      import threading
      import readanydoc

      one_at_a_time = threading.Lock()    # DocETL starts many files at once

      def readanydoc_to_markdown(document: Dict) -> List[Dict]:
          try:
              with one_at_a_time:
                  result = readanydoc.parse(document["path"])
          except Exception as error:       # damaged or protected file
              return [{"text": "", "parse_warnings": [str(error)]}]
          return [{"text": result.markdown, "parse_warnings": result.warnings}]

datasets:
  documents:
    type: file
    path: files.json
    parsing:
      - function: readanydoc_to_markdown
```

Your operations can then use `{{ input.text }}`.

Good to know:

- Pages go to Claude on your own key by default, and reading is slow: typically 20 to 50 seconds a page. That comes on top of what
  DocETL's own model calls cost.
- Look at `parse_warnings` before you trust a result. A missing or wrong key does not raise an error; it shows up there.
- Without the `try`, one damaged file stops the whole pipeline.
- The parsing runs again each time DocETL loads the dataset, so you pay for the pages again. For a set you will reuse, parse once,
  save the rows as JSON, and point DocETL at that file.

We checked this on 26 December 2026 by loading this configuration with DocETL's own dataset loader (main branch, 0.3.0): a PDF with
its own text, a Word file and a damaged file. No page was read by a model, and we did not run a whole pipeline.

## RocketRide

[RocketRide](https://github.com/rocketride-org/rocketride-server)'s Reducto node talks to Reducto through the official
Python SDK, and its Reducto connection (Settings → Agent Connections) has a **Custom endpoint** field for "a Reducto
of your own". Put your ReadAnyDoc server's address there (for example `http://localhost:8000` from `readanydoc
serve`) and any value as the API key, or your `READANYDOC_API_KEY` if the server has one set. The node's other settings
stay as they are.

We checked this on 19 December 2026 with the SDK version the node pins (`reductoai` 0.27.0) against readanydoc
0.4.13: upload, and `parse.run` plain, with the simple-mode `enhance` options and with `ocr_mode` / `ocr_system`. All
returned Reducto's full-result shape. We did not run RocketRide itself. Of the node's options, `summarize_figures: false` (its
simple-mode default) can turn off figure descriptions; `ocr_mode` and `ocr_system` are accepted, and every page is
read by the model your server is configured with.

## ZGI

[ZGI](https://github.com/zgiai/zgi)'s content-parsing service has a Reducto provider that reads its address from
`REDUCTO_BASE_URL`. Point it at your ReadAnyDoc server:

```bash
export REDUCTO_BASE_URL=http://localhost:8000      # your `readanydoc serve`
export REDUCTO_API_KEY=anything                    # or your READANYDOC_API_KEY if the server has one set
```

We checked this on 19 December 2026 by sending the requests that provider sends (multipart `/upload`, then `/parse`
with HTML tables, variable chunking, `return_images: ["figure"]` and `summarize_figures`) to readanydoc 0.4.13: both
answered in Reducto's shape. We did not run ZGI itself.

## Corsair

[Corsair](https://github.com/corsairdev/corsair)'s Reducto plugin (`@corsair-dev/reducto`) takes a `baseUrl` option for
the API origin. Set it to your ReadAnyDoc server and give it any API key, or your `READANYDOC_API_KEY` if the server
has one set:

```ts
import { reducto } from "@corsair-dev/reducto";

reducto({ baseUrl: "http://localhost:8000" })      // your `readanydoc serve`
```

We checked this on 19 December 2026 by calling the routes the plugin uses on readanydoc 0.4.13: `/version`,
`/configure_webhook`, `/upload`, `/parse`, `/parse_async`, `/job/{id}`, `/jobs`, `/extract_async`, job and upload
delete all answered in Reducto's shape. `/extract` needs the server's model key, like every read. Studio
pipelines (`pipeline.run`) return 501, as on our server for every client. We did not run Corsair itself.

## Centaur

[Centaur](https://github.com/paradigmxyz/centaur)'s Reducto connector reads its address from `REDUCTO_API_URL`. Set it
to your ReadAnyDoc server. Centaur's secret proxy only adds `REDUCTO_API_KEY` for `platform.reducto.ai`, so the
simplest setup is a ReadAnyDoc server with no `READANYDOC_API_KEY`, reachable only from your own network:

```bash
export REDUCTO_API_URL=http://localhost:8000       # your `readanydoc serve`
```

We checked this on 19 December 2026 by calling the routes the connector uses on readanydoc 0.4.13: `/upload`,
`/parse_async`, `/extract_async`, `/split_async` and `/job/{id}` polling. Parse jobs completed; extract and split
jobs need the server's model key, like every model read. We did not run Centaur itself.

## Options

| Argument | Values |
|---|---|
| `split` | `"page"` (default), `"block"` (one document per title, paragraph, table...; metadata adds `block_type`, `bbox`, `confidence`), `"document"` (the whole file) |
| any `readanydoc.parse` argument | `mode="model-only"`, `model=...`, `pages=[1, 2]`, ... |

The first document of a file carries `warnings` in its metadata when there are any (a page the provider declined,
an illegible value). Typed extraction with citations is not part of the loaders; call
[`readanydoc.extract`](extract.md) for that.
