---
name: read-documents
description: Use when the user wants to read, parse, convert or extract data from a PDF, scan, photo, Word, Excel or PowerPoint file on their computer (invoices, statements, receipts, forms, contracts, tables, reports), especially when they need exact values with the place on the page they came from.
---

# Reading documents with ReadAnyDoc

ReadAnyDoc is an open-source (Apache-2.0) Python package with a command line. It reads each page with a vision
model on the user's own Anthropic key, and returns Markdown, or values for a JSON Schema with a citation (page, box,
text, confidence) for most of them.

## Set up once

1. Check whether it is installed: `readanydoc --help`.
2. If not, ask the user before installing, then install it into a virtual environment (Python 3.12 or 3.13):
   `pip install "readanydoc[engine]"` (about 370 MB; adds the small layout and OCR models that run on the CPU).
   For a lighter install without them: `pip install readanydoc` and add `--mode model-only` to every command
   (PDFs and images fail without it). That install only parses; `extract` needs the first one.
3. `ANTHROPIC_API_KEY` must be set in the environment. Never ask the user to paste the key into the chat; ask them
   to export it in their shell.

## Read a document

```bash
readanydoc parse /absolute/path/report.pdf --markdown          # the document as Markdown, tables as HTML
readanydoc parse /absolute/path/report.pdf --pages 1,2 --markdown
```

## Extract fields with citations

Write a JSON Schema of type `object` to a file, with clear property names and a `description` on any field that
could be confused with another (for example "box 1 wages" on a W-2). Use arrays for line items or transactions.

```bash
readanydoc extract /absolute/path/invoice.pdf --schema schema.json --review
```

The output is JSON: each value with its citations. `--review` also lists values worth checking.

## Use the results well

1. Pass absolute paths; expand `~` yourself.
2. Report values with their citation when it matters ("$162,000, page 1"). Confidence is `high` or `low`; say when a
   value is `low` and suggest checking it.
3. Read the warnings (printed on stderr as `warning: ...`) and pass anything relevant on to the user. `null` means
   the value was not found or not legible; never fill it in yourself.
4. `--mode model-only` is faster and cheaper for simple digital pages; the default `engine` mode is more accurate
   on scans, forms and tables. A page can take 20-50 seconds in engine mode, about $0.003-0.005 a page.

## If it fails

- "no such file": check the path with the user.
- An authentication error: `ANTHROPIC_API_KEY` is missing or wrong in the environment the coding agent was started from.
- More: https://readanydoc.com/docs/get-started/quickstart/
