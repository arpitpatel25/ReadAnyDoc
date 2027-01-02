# Quickstart (Python)

[![Open in Colab](https://colab.research.google.com/assets/colab-badge.svg)](https://colab.research.google.com/github/arpitpatel25/ReadAnyDoc/blob/main/examples/quickstart.ipynb) Try it in the browser first, no install: [open the quickstart notebook in Colab](https://colab.research.google.com/github/arpitpatel25/ReadAnyDoc/blob/main/examples/quickstart.ipynb).

Parse your first document and extract structured data with ReadAnyDoc in about five minutes. No server is needed.

## Prerequisites

- Python 3.12 or 3.13. **Not 3.14 yet**: `pip` refuses to install on it.
- A virtual environment made with that Python. Check `python3 --version` first; if it says 3.14, use `python3.13`:

    ```bash
    python3.13 -m venv .venv      # or python3.12, or: uv venv --python 3.13
    source .venv/bin/activate     # Windows: .venv\Scripts\activate
    ```

- An Anthropic API key ([console.anthropic.com](https://console.anthropic.com)). For OpenAI models, an OpenAI key.
- Optional: [Tesseract](https://github.com/tesseract-ocr/tesseract) (`brew install tesseract` or
  `apt install tesseract-ocr`). The engine uses it for word positions on scanned pages when it is installed.

## 1. Install

=== "Engine (recommended)"

    ```bash
    pip install "readanydoc[engine]"
    ```

    Adds the small layout and OCR models that run on your CPU.
    About 370 MB on disk for 65 packages, virtual environment included (measured: 0.4.12, Python 3.13, macOS on Apple silicon); the largest
    are `onnxruntime` and `opencv`. The first parse then downloads the layout model, about 180 MB, once.

    `onnxruntime` (the layout model's runtime, not ReadAnyDoc) sends usage events to Microsoft and keeps a device ID
    unless you set `export ORT_DISABLE_TELEMETRY=1` before Python or `readanydoc` starts. See
    [Privacy](../resources/privacy.md).

=== "Model only"

    ```bash
    pip install readanydoc
    ```

    No local models. PDFs and images need `mode="model-only"` in every call (`--mode model-only` on the command line); without it
    they stop with "needs the optional OCR packages". For parsing only: `extract` needs the engine install (in 0.4.13 it stops
    with "No module named 'numpy'"). About 100 MB on disk, nothing more to download.

=== "uv"

    ```bash
    uv add "readanydoc[engine]"
    ```

    `uv add` is for a uv project. In a plain virtual environment use `uv pip install "readanydoc[engine]"`.

Check the install (no key needed):

```bash
python -c "import readanydoc; print(readanydoc.__version__)"   # prints the version, e.g. 0.4.13
readanydoc --help                                               # lists parse, extract, serve, cleanup, mcp, bench, evals
```

If both work, the package is installed. Reading pages with the model needs the key; without one a text PDF usually falls back to
its text layer (plain text, no tables; some pages come back empty) with a warning instead of an error, so check the
warnings on your first run.

No PDF to hand? Download a one-page sample invoice from the repo (a handwritten 1904 bill, so the examples below
show typical output for a modern invoice, not this file's values; its total is partly illegible):

```bash
curl -L -o invoice.pdf https://raw.githubusercontent.com/arpitpatel25/ReadAnyDoc/main/examples/showcase/invoice_1904.pdf
```

Prefer a clean, modern test file? The repo also has a typed loan estimate, with its parsed
[Markdown](https://github.com/arpitpatel25/ReadAnyDoc/blob/main/examples/showcase/loan_estimate.md) next to it so you
can compare your output:

```bash
curl -L -o loan_estimate.pdf https://raw.githubusercontent.com/arpitpatel25/ReadAnyDoc/main/examples/showcase/loan_estimate.pdf
```

Set your key:

```bash
export ANTHROPIC_API_KEY=sk-ant-...
```

The key is read from the environment of the process that runs Python; there is no `api_key=` argument. In a notebook
or a script that cannot use the shell, set it before the first call:

```python
import os
os.environ["ANTHROPIC_API_KEY"] = "sk-ant-..."   # never commit it
```

ReadAnyDoc does not read a `.env` file by itself. If you keep the key in one, load it into the shell first:

```bash
set -a; source .env; set +a
```

!!! note "The first run downloads a model"
    The first engine parse downloads the layout model (about 180 MB, Apache-2.0) into
    `~/.cache/readanydoc`, so it takes a few minutes longer. This
    happens even when no key is set. ReadAnyDoc prints a line when it starts. Later runs
    start straight away. The download is a plain public file from Hugging Face: it needs no account and no API key.
    On a machine with no internet access, copy `~/.cache/readanydoc` from one that has it and set
    `READANYDOC_LAYOUT_NO_DOWNLOAD=1`.

## 2. Parse a document

```python
import readanydoc

result = readanydoc.parse("invoice.pdf")

print(result.markdown)            # the whole document as Markdown
for block in result.blocks:       # typed blocks with positions
    print(block.type, block.bbox, block.content[:60])

print(result.usage.cost_usd)      # what the model calls cost
print(result.warnings)            # anything that went wrong on a page
```

`parse` accepts a path, or `bytes` together with `filename=`. Options from the HTTP API go in `options=`, for
example to leave running headers and footers out of the chunk content:

```python
result = readanydoc.parse("report.pdf", options={"retrieval": {"filter_blocks": ["Header", "Footer"]}})
```

`filter_blocks` changes the chunks (what you embed), not the block list: `result.blocks` still lists every block,
and `result.markdown` joins all of them. To leave headers, footers and page numbers out of the Markdown too, filter the blocks:

```python
text = "\n\n".join(b.content for b in result.blocks if b.type not in ("Header", "Footer", "Page Number") and b.content)
```

See [Parse](../guides/parse.md) for every option.

### A complete script

Parse one file, stop if the model did not read it, and save the Markdown next to it:

```python
# parse_to_md.py: python parse_to_md.py invoice.pdf  ->  invoice.md
import os
import sys
from pathlib import Path

os.environ.setdefault("ORT_DISABLE_TELEMETRY", "1")  # optional: no usage events from onnxruntime; set before the import

import readanydoc

src = Path(sys.argv[1])
result = readanydoc.parse(src)

# A missing or wrong key does not raise, so check the warnings:
# https://readanydoc.com/docs/get-started/quickstart/#check-that-the-model-actually-read-the-page
signs = ("is not set", "authentication_error", "gave no usable output", "text layer used instead", "empty read")
problems = [w for w in result.warnings if any(s in w for s in signs)]
if problems:
    why = "ANTHROPIC_API_KEY is missing or wrong" if any(s in p for p in problems for s in signs[:2]) else problems[-1]
    sys.exit(f"not saved: the model did not read {src.name}: {why}")

out = src.with_suffix(".md")
out.write_text(result.markdown, encoding="utf-8")
print(f"wrote {out} ({result.usage.cost_usd:.4f} USD)")
for w in result.warnings:
    print("warning:", w, file=sys.stderr)
```

## 3. Extract into your own types

```python
from typing import Optional
from pydantic import BaseModel
import readanydoc

class Line(BaseModel):
    description: str
    amount: float

class Invoice(BaseModel):
    number: str
    issued: Optional[str]
    total: float
    lines: list[Line]

out = readanydoc.extract("invoice.pdf", schema=Invoice)

out.data                     # an Invoice instance
out.data.total               # 1575.0
out.citations["total"]       # [Citation(content="£1,575.00", bbox=BoundingBox(page=1, left=0.81, ...))]
```

A JSON Schema `dict` works as well as a pydantic class. If the result does not validate against your class,
`out.data` is a plain `dict` and `out.warnings` says why.

## 4. Choose the mode and models (optional)

```python
readanydoc.parse("scan.pdf", mode="model-only")                    # cheapest, fastest
readanydoc.parse("scan.pdf", model="claude-sonnet-5-5")            # a stronger reader
readanydoc.extract("contract.pdf", schema=Terms,
                   extract_model="claude-sonnet-5-5", extract_effort="high")
```

See [Modes](../concepts/modes.md) and [Choosing models](../concepts/models.md).

## 5. Use the command line (optional)

```bash
readanydoc parse invoice.pdf --markdown
readanydoc extract invoice.pdf --schema invoice.schema.json
```

The first command prints the document as Markdown on stdout (`> invoice.md` saves it). The second takes a JSON Schema file and prints the values with their citations as JSON. Both use the same `ANTHROPIC_API_KEY` as Python, and both exit 0 even when the model could not read the file, so check stderr for warnings in scripts. All flags (pages, model, figures, citations): [Command line](../reference/cli.md).

## Troubleshooting

| Problem | Fix |
|---|---|
| `pip` says no matching distribution, or "requires a different Python" | You are on Python 3.14 or older than 3.12. Use 3.12 or 3.13 |
| `result.warnings` mention `authentication_error` or 401 | `ANTHROPIC_API_KEY` is wrong, or belongs to another provider. The parse does not raise: text-layer pages come back as plain text, scanned pages empty |
| A scanned page or photo comes back empty (or a few stray characters), no error | Usually no key or a wrong key: a scan has no text layer to fall back to. Check `result.warnings`, fix the key, run again |
| No error, but the Markdown is plain text with no tables, and `result.warnings` says `ANTHROPIC_API_KEY is not set` | The key is missing in the shell that runs Python. A PDF with a text layer does not fail: each page's model read is tried three times (with no key each try fails at once, so this takes no extra time), then the library returns that page's text layer and records why in `result.warnings`. Some pages (a ruled table, for example) come back almost empty with an `empty read` warning instead. Set the key and run again |
| A warning that the layout model is not installed | Install the engine extra: `pip install "readanydoc[engine]"` |
| The first parse is slow | Model weights are downloading once; later runs are normal speed |
| A page came back empty with a warning about content filtering | The model provider declined to return that page's text. Try another model for that document |

### Check that the model actually read the page

A missing key does not raise an exception. The parse comes back, quietly worse: a PDF with its own text falls back to that text layer, and a scan comes back empty or with a few stray characters the local OCR picked up (the command line still exits 0). Check the warnings before you trust a result:

```python
result = readanydoc.parse("invoice.pdf")
signs = ("is not set", "authentication_error", "gave no usable output", "text layer used instead", "empty read")
problems = [w for w in result.warnings if any(s in w for s in signs)]
if problems:
    why = "ANTHROPIC_API_KEY is missing or wrong" if any(s in p for p in problems for s in signs[:2]) else problems[-1]
    raise RuntimeError("the model did not read this file: " + why)
```

On a scanned form with no key set, the warnings look like this (ReadAnyDoc 0.4.13):

```text
read: page 0: anthropic_api:claude-haiku-5-5: retry (error: error ANTHROPIC_API_KEY is not set; use the claude_cli or cached reader instead)
read: page 0: anthropic_api:claude-haiku-5-5: retry (error: error ANTHROPIC_API_KEY is not set; use the claude_cli or cached reader instead)
read: page 0: anthropic_api:claude-haiku-5-5: fallback (error: error ANTHROPIC_API_KEY is not set; use the claude_cli or cached reader instead)
read: page 0: reader anthropic_api:claude-haiku-5-5 gave no usable output
read: page 0: empty read
```

On a PDF that has its own text, you get `read: page 0: anthropic_api:claude-haiku-5-5 unusable; PDF text layer used instead` instead of the empty read.

Warnings count pages from 0, boxes from 1: `page 0` in a warning is the page whose boxes say `page=1`. With `pages=[3, 4]` both count within the pages you asked for, so `page 0` is page 3 of the file.

The warning mentions a `claude_cli` and a `cached` reader. Both are development-only readers. With the default settings the library never switches to them on its own, and it does not use a Claude command-line tool installed on your machine; they run only if you set `READANYDOC_READER` to one of them yourself. Set the key instead, or point `READANYDOC_READER` at another model ([configuration](../deploy/configuration.md)).

The key is read from the `ANTHROPIC_API_KEY` environment variable; `parse()` has no `api_key=` argument.

## What's next

- [Parse](../guides/parse.md), [Extract](../guides/extract.md): every option.
- [Quickstart (server)](server-quickstart.md): the Reducto-compatible API.
- [Benchmarks](../resources/benchmarks.md): how it compares with Reducto.

> If ReadAnyDoc saved you time, a [star on GitHub](https://github.com/arpitpatel25/ReadAnyDoc) helps other developers find it.
