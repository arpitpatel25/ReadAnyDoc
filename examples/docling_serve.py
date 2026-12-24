"""Use ReadAnyDoc in apps that can call a Docling server (Papra, DeepTutor, RAGFlow).

    pip install "readanydoc[engine]" fastapi uvicorn python-multipart
    export ANTHROPIC_API_KEY=sk-ant-...     # pages go to Claude on your own key by default
    export ADAPTER_KEY=choose-a-secret
    python examples/docling_serve.py        # http://127.0.0.1:5001

Then give the app http://127.0.0.1:5001 as its Docling address and ADAPTER_KEY as the Docling API key.

This answers two docling-serve requests: POST /v1/convert/file (Papra, DeepTutor) with Markdown, and POST
/v1/convert/source (RAGFlow) with Markdown and, for PDFs, Docling's JSON document with the page box of every block.
Apps that use Docling's async jobs will not work with it.
"""

import base64
import hmac
import logging
import os
import re
from pathlib import Path

import pypdfium2
import uvicorn
from fastapi import Depends, FastAPI, Form, Header, HTTPException, UploadFile
from pydantic import BaseModel
from starlette.concurrency import run_in_threadpool

import readanydoc
from readanydoc.intake.errors import IntakeError
from readanydoc.pipeline.shaping.tables import parse_table

log = logging.getLogger("uvicorn.error")
KEY = os.environ.get("ADAPTER_KEY", "")
LABELS = {"Title": "title", "Section Header": "section_header", "List Item": "list_item", "Header": "page_header",
          "Footer": "page_footer", "Page Number": "page_footer"}  # everything else is "text"
app = FastAPI()


class Source(BaseModel):
    filename: str
    base64_string: str


class SourceRequest(BaseModel):
    sources: list[Source]
    options: dict = {}


def check_key(x_api_key: str = Header(""), authorization: str = Header("")) -> None:
    sent = x_api_key or authorization.removeprefix("Bearer ")
    if not hmac.compare_digest(sent.encode(), KEY.encode()):
        raise HTTPException(401, "Wrong or missing API key")


def page_sizes(data: bytes) -> list[tuple[float, float]]:
    """Width and height of every page in points, the unit of Docling's boxes."""
    with pypdfium2.PdfDocument(data) as pdf:
        return [pdf.get_page_size(i) for i in range(len(pdf))]


def table_data(content: str) -> dict | None:
    if not (grid := parse_table(content)):
        return None
    cells = [{"text": c.text, "row_span": c.rowspan, "col_span": c.colspan, "column_header": c.header,
              "start_row_offset_idx": c.row, "end_row_offset_idx": c.row + c.rowspan,
              "start_col_offset_idx": c.col, "end_col_offset_idx": c.col + c.colspan} for c in grid.cells]
    return {"table_cells": cells, "num_rows": grid.n_rows, "num_cols": grid.n_cols}


def docling_document(blocks: list[readanydoc.Block], sizes: list[tuple[float, float]], filename: str) -> dict:
    """The blocks as a DoclingDocument. A figure is its description, as text; images are not returned."""
    doc = {"schema_name": "DoclingDocument", "version": "1.0.0", "name": Path(filename).stem, "texts": [], "tables": [],
           "pages": {str(n): {"page_no": n, "size": {"width": w, "height": h}} for n, (w, h) in enumerate(sizes, 1)}}
    order = []
    for block in blocks:
        if not block.content:
            continue
        data = table_data(block.content) if block.type == "Table" else None
        kind = "tables" if data else "texts"
        item = {"self_ref": f"#/{kind}/{len(doc[kind])}", "parent": {"$ref": "#/body"}, "prov": []}
        if box := block.bbox:
            w, h = sizes[box.page - 1]
            item["prov"] = [{"page_no": box.page, "charspan": [0, 0 if data else len(block.content)], "bbox": {
                "l": box.left * w, "t": box.top * h, "r": (box.left + box.width) * w, "b": (box.top + box.height) * h,
                "coord_origin": "TOPLEFT"}}]
        if data:
            item |= {"label": "table", "data": data}
        else:
            item |= text_fields(block)
        doc[kind].append(item)
        order.append({"$ref": item["self_ref"]})
    doc["body"] = {"self_ref": "#/body", "name": "_root_", "label": "unspecified", "children": order}
    return doc


def text_fields(block: readanydoc.Block) -> dict:
    label, text = LABELS.get(block.type, "text"), block.content
    fields = {"label": label, "orig": text,
              "content_layer": "furniture" if label in ("page_header", "page_footer") else "body"}
    if label in ("title", "section_header"):  # Docling keeps the level and the marker outside the text
        text = re.sub(r"^#+\s+", "", text)
    if label == "section_header":
        fields["level"] = 1
    if label == "list_item" and (m := re.match(r"([-*\u2022]|\d+[.)])\s+", text)):
        fields |= {"marker": m[1], "enumerated": m[1][0].isdigit()}
        text = text[m.end():]
    return fields | {"text": text}


def convert(data: bytes, filename: str, positions: bool = False) -> dict:
    try:
        result = readanydoc.parse(data, filename=filename)
    except IntakeError as e:  # unreadable, encrypted or unknown file type
        return failure(filename, str(e))
    for warning in result.warnings:
        log.warning("%s: %s", filename, warning)
    if not result.markdown.strip():  # for example a scan when no model key is set
        return failure(filename, "No text could be read. " + " ".join(result.warnings[-2:]))
    document = {"filename": filename, "md_content": result.markdown}
    if positions and data.lstrip().startswith(b"%PDF"):
        document["json_content"] = docling_document(result.blocks, page_sizes(data), filename)
    return {"document": document, "status": "success", "errors": [], "processing_time": result.usage.seconds}


def failure(filename: str, reason: str) -> dict:
    """docling-serve reports a file it could not convert with status 200 and the reason in ``errors``."""
    log.warning("%s: %s", filename, reason)
    return {"document": {"filename": filename, "md_content": None}, "status": "failure",
            "errors": [{"component_type": "document_backend", "module_name": "readanydoc", "error": reason}],
            "processing_time": 0}


@app.post("/v1/convert/file", dependencies=[Depends(check_key)])
async def convert_file(files: list[UploadFile], to_formats: list[str] = Form(["md"])) -> dict:
    if len(files) != 1 or to_formats != ["md"]:
        raise HTTPException(422, "Send one file with to_formats=md; this adapter returns only Markdown")
    return await run_in_threadpool(convert, await files[0].read(), Path(files[0].filename or "").name)


@app.post("/v1/convert/source", dependencies=[Depends(check_key)])
async def convert_source(request: SourceRequest) -> dict:
    # RAGFlow retries a file it got no text for with do_chunking. Refuse that before reading: it would pay twice.
    if len(request.sources) != 1 or request.options.get("do_chunking"):
        raise HTTPException(422, "Send one file without do_chunking; this adapter does not split text into chunks")
    source = request.sources[0]
    try:
        data = base64.b64decode(source.base64_string, validate=True)
    except ValueError:
        raise HTTPException(422, "base64_string is not valid base64")
    positions = "json" in request.options.get("to_formats", [])
    return await run_in_threadpool(convert, data, Path(source.filename).name, positions)


@app.get("/health")
async def health() -> dict:
    return {"status": "ok"}


@app.get("/version", dependencies=[Depends(check_key)])
async def version() -> dict:
    return {"version": f"ReadAnyDoc {readanydoc.__version__}"}


if __name__ == "__main__":
    if not KEY:
        raise SystemExit("Set ADAPTER_KEY, and use the same value as the Docling API key in your app.")
    uvicorn.run(app, host=os.environ.get("HOST", "127.0.0.1"), port=int(os.environ.get("PORT", "5001")))
