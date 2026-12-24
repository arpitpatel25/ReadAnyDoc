"""Use ReadAnyDoc in apps that can call a Docling server (Papra, DeepTutor, RAGFlow, OpenRAG, RuoYi, Haystack, trpc-agent-go).

    pip install "readanydoc[engine]" fastapi uvicorn python-multipart
    export ANTHROPIC_API_KEY=sk-ant-...     # pages go to Claude on your own key by default
    export ADAPTER_KEY=choose-a-secret
    python examples/docling_serve.py        # http://127.0.0.1:5001

Then give the app http://127.0.0.1:5001 as its Docling address and ADAPTER_KEY as the Docling API key.

This answers three docling-serve requests with Markdown and, when asked, Docling's JSON document: POST
/v1/convert/file (Papra, DeepTutor, Haystack, trpc-agent-go), POST /v1/convert/source with the file inside (RAGFlow),
and POST /v1/convert/file/async as a background job (OpenRAG, RuoYi). For PDFs the JSON document has the page box of
every block.
Jobs are kept in memory. Files given as a web address are refused.
"""

import base64
import hmac
import io
import logging
import os
import re
import uuid
import zipfile
from collections import OrderedDict
from concurrent.futures import Future, ThreadPoolExecutor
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
KEPT_JOBS = 200  # older results are dropped
jobs: OrderedDict[str, Future] = OrderedDict()
workers = ThreadPoolExecutor(max_workers=2)
app = FastAPI()


class Source(BaseModel):
    filename: str
    base64_string: str


class SourceRequest(BaseModel):
    sources: list[Source]
    options: dict = {}


def check_key(x_api_key: str = Header(""), authorization: str = Header("")) -> None:
    sent = x_api_key or authorization.removeprefix("Bearer ")
    if authorization.startswith("Basic "):  # from an address like http://key:ADAPTER_KEY@host:5001
        try:
            sent = base64.b64decode(authorization[6:]).decode().partition(":")[2]
        except ValueError:
            sent = ""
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
        if sizes and (box := block.bbox):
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


def is_xlsx(data: bytes) -> bool:
    try:
        with zipfile.ZipFile(io.BytesIO(data)) as z:
            return "xl/workbook.xml" in z.namelist()
    except zipfile.BadZipFile:
        return False


def convert(data: bytes, filename: str, positions: bool = False) -> dict:
    if not Path(filename).suffix and is_xlsx(data):  # trpc-agent-go calls every file "document"
        filename += ".xlsx"
    try:
        result = readanydoc.parse(data, filename=filename)
    except IntakeError as e:  # unreadable, encrypted or unknown file type
        return failure(filename, str(e))
    for warning in result.warnings:
        log.warning("%s: %s", filename, warning)
    if not result.markdown.strip():  # for example a scan when no model key is set
        return failure(filename, "No text could be read. " + " ".join(result.warnings[-2:]))
    document = {"filename": filename, "md_content": result.markdown}
    if positions:
        sizes = page_sizes(data) if data.lstrip().startswith(b"%PDF") else []  # boxes need a page size in points
        document["json_content"] = docling_document(result.blocks, sizes, filename)
    return {"document": document, "status": "success", "errors": [], "processing_time": result.usage.seconds}


def failure(filename: str, reason: str) -> dict:
    """docling-serve reports a file it could not convert with status 200 and the reason in ``errors``."""
    log.warning("%s: %s", filename, reason)
    return {"document": {"filename": filename, "md_content": None}, "status": "failure",
            "errors": [{"component_type": "document_backend", "module_name": "readanydoc", "error": reason,
                        "error_message": reason}],
            "processing_time": 0}


@app.post("/v1/convert/file", dependencies=[Depends(check_key)])
async def convert_file(files: list[UploadFile], to_formats: list[str] = Form(["md"])) -> dict:
    if len(files) != 1 or not {"md", "json"} & set(to_formats):
        raise HTTPException(422, "Send one file and ask for md or json; this adapter returns no other format")
    name = Path(files[0].filename or "").name
    return await run_in_threadpool(convert, await files[0].read(), name, "json" in to_formats)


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


@app.post("/v1/convert/file/async", dependencies=[Depends(check_key)])
async def convert_file_async(files: list[UploadFile]) -> dict:
    if len(files) != 1:
        raise HTTPException(422, "Send one file")
    task_id = str(uuid.uuid4())
    jobs[task_id] = workers.submit(convert, await files[0].read(), Path(files[0].filename or "").name, True)
    while len(jobs) > KEPT_JOBS:
        jobs.popitem(last=False)[1].cancel()
    return task_status(task_id)


@app.get("/v1/status/poll/{task_id}", dependencies=[Depends(check_key)])
async def poll(task_id: str) -> dict:
    return task_status(task_id)


@app.get("/v1/result/{task_id}", dependencies=[Depends(check_key)])
async def job_result(task_id: str) -> dict:
    if task_status(task_id)["task_status"] != "success":
        raise HTTPException(404, "No result for this task")
    return jobs[task_id].result()


def task_status(task_id: str) -> dict:
    """A file that could not be read is still a finished task; its result says what went wrong."""
    if not (job := jobs.get(task_id)):
        raise HTTPException(404, "Unknown task")
    status = {"task_id": task_id, "task_type": "convert"}
    if not job.done():
        return status | {"task_status": "started" if job.running() else "pending"}
    if error := job.exception():
        return status | {"task_status": "failure", "error_message": f"{type(error).__name__}: {error}"}
    return status | {"task_status": "success"}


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
