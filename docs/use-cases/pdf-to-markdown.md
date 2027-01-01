---
title: Convert PDF to Markdown for RAG and LLMs
description: Turn PDFs, scans and Office files into clean Markdown with headings, lists and tables, ready for chunking, RAG and LLM context.
---

# Convert PDF to Markdown for RAG and LLMs

Language models work best with clean Markdown: real headings, lists, tables that keep their rows, no page headers in the middle of a sentence. ReadAnyDoc returns the document as typed blocks (title, section header, text, table, figure) and as Markdown.

```bash
python3.13 -m venv .venv && source .venv/bin/activate   # Python 3.12 or 3.13; pip refuses 3.14
pip install "readanydoc[engine]"
export ANTHROPIC_API_KEY=...
```

```python
import readanydoc

result = readanydoc.parse("handbook.pdf")

# a missing or wrong key does not raise: stop if the model did not read a page
signs = ("is not set", "authentication_error", "gave no usable output", "text layer used instead", "empty read")
problems = [w for w in result.warnings if any(s in w for s in signs)]
if problems:
    why = "ANTHROPIC_API_KEY is missing or wrong" if any(s in p for p in problems for s in signs[:2]) else problems[-1]
    raise RuntimeError("the model did not read this file: " + why)

markdown = result.markdown              # the whole document
for block in result.blocks:             # or block by block, with type and position
    print(block.type, block.bbox.page if block.bbox else None, block.content[:80])
```

## Tips

- Blocks keep their page and box, so a RAG answer can link back to the page it came from.
- `result.markdown` keeps running headers, footers and page numbers. To leave them out, join the blocks yourself: `text = "\n\n".join(b.content for b in result.blocks if b.type not in ("Header", "Footer", "Page Number") and b.content)`.
- From the command line: `readanydoc parse handbook.pdf --markdown > handbook.md 2> warnings.txt`. The command exits 0 even when the model read nothing, so check the warnings before using the file: `grep -E "is not set|authentication_error|gave no usable output|text layer used instead|empty read" warnings.txt` prints a line if a page was not read.
- Without a key the parse does not fail: a PDF with its own text usually comes back as plain text (no tables) and still exits 0 (some pages, such as one with a ruled table in our tests, come back empty instead), a scan comes back empty. Check `result.warnings` before saving; the [quickstart](../get-started/quickstart.md#check-that-the-model-actually-read-the-page) has a five-line check.

## Next

- RAG answers wrong on scans? [Find the cause and fix it](rag-scanned-pdf-wrong-answers.md)
- [See two real documents end to end](../examples/real-documents.md), with every citation drawn on the page
- [Extract guide](../guides/extract.md) and [Parse guide](../guides/parse.md)
- Already on Reducto? [Switch in one URL](../migrate/from-reducto.md)
- Questions: [GitHub Discussions](https://github.com/arpitpatel25/ReadAnyDoc/discussions)
