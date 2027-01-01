# Python library

```python
import readanydoc
```

The library runs the same pipeline as the server, in your process. It covers parse and extract; split, classify and
edit are server features.

## `readanydoc.parse`

```python
readanydoc.parse(
    source,                      # path (str or Path) or bytes
    *,
    mode="engine",               # "engine" | "model-only"
    model="claude-haiku-5-5",    # page reader
    effort="high",
    model_options=None,          # dict added to the provider request
    handwriting_model="claude-sonnet-5-5",   # None = read handwriting like any page
    handwriting_effort=None,
    handwriting_options=None,
    pages=None,                  # list of 1-based page numbers
    citations=False,             # word and cell positions
    filename=None,               # needed with bytes
    options=None,                # any Reducto parse option (retrieval, formatting, settings, ...)
    timeout=None,                # seconds
    read_figures=False,          # read every figure in full (chart values, diagram links): see the Parse guide
) -> ParseResult
```

## `readanydoc.extract`

```python
readanydoc.extract(
    source,
    schema,                      # pydantic class or JSON Schema dict
    *,
    instructions=None,           # system prompt for the extraction model
    citations=True,
    array_extract=False,
    mode="engine",
    model="claude-haiku-5-5",
    effort="high",
    model_options=None,
    extract_model=None,          # default: model
    extract_effort=None,         # default: effort
    extract_options=None,
    handwriting_model="claude-sonnet-5-5",
    handwriting_effort=None,
    handwriting_options=None,
    pages=None,
    filename=None,
    settings=None,               # any further Reducto extract setting
    timeout=None,
    review=False,
    alternatives=False,          # bool or list of field names
    derived_values=True,
    part_tokens=None,
    parse=True,
    fill_required="choices",     # bool, "choices" or list of field names
    left_out_warnings=True,
    eval_set=None,
    read_figures=False,          # as in parse()
) -> ExtractResult
```

## Result types

All are pydantic models.

| Type | Fields |
|---|---|
| `ParseResult` | `blocks: list[Block]`, `pages: int`, `usage: Usage`, `warnings: list[str]`, `raw: dict`; properties `markdown`, `tables` |
| `ExtractResult` | `data` (your class instance, or a dict if it did not validate), `citations: dict[str, list[Citation]]`, `usage`, `warnings`, `raw` |
| `Block` | `type`, `content`, `bbox: BoundingBox \| None`, `confidence: "high" \| "low" \| None` |
| `Citation` | `content`, `bbox`, `confidence` |
| `BoundingBox` | `left`, `top`, `width`, `height` (fractions of the page), `page` (from 1; with `pages=`, counted within the pages you asked for) |
| `Usage` | `calls`, `input_tokens`, `output_tokens`, `cost_usd` (None when a model has no known price), `seconds`, `by_model` |

## Errors

| Exception | When |
|---|---|
| `readanydoc.pipeline.PipelineTimeout` | the document took longer than `timeout` |
| `readanydoc.modelspec.ModelSpecError` | an unknown model name or a reserved request option |
| `FileNotFoundError` | the path does not exist |
| `readanydoc.intake.IntakeError` | the file cannot be read: a damaged PDF (`cannot open PDF (...); the file is damaged`), a password that is missing or wrong, an unsupported file type (`File type 'xyz' is not supported...`), an image over the size limit |
| `ValueError` | a bad argument, for example `mode must be one of ['engine', 'model-only']` |

`IntakeError`, `FileNotFoundError` and `ValueError` are raised before any model is called, so they cost nothing.
A problem on a single page does not raise: the parse finishes and the problem is a line in `result.warnings`. That
includes a missing or wrong key: each page's model read fails (the warning contains `ANTHROPIC_API_KEY is not set` or
`authentication_error`), a page with a text layer usually comes back as plain text (not always: in one test a page
with a ruled table came back empty, with `empty read` in the warnings), and a scanned page comes back empty.
Check `result.warnings` after your first run. Warnings name pages from 0 (`page 0: empty read` is the first page),
while the `pages=` option and boxes count from 1. With `pages=[3, 7]`, a box on page 7 has `page=2`.

```python
import readanydoc
from readanydoc.intake import IntakeError
from readanydoc.pipeline import PipelineTimeout

try:
    result = readanydoc.parse("upload.pdf")
except FileNotFoundError:
    ...            # wrong path
except IntakeError as e:
    ...            # damaged, password-protected or unsupported file: str(e) says which
except PipelineTimeout:
    ...            # raise timeout= or parse fewer pages
else:
    for line in result.warnings:
        print("warning:", line)
```
