"""Use ReadAnyDoc in apps that can call a Docling server (RAGFlow, OGX, OpenRAG, Papra, Haystack and others).

    pip install "readanydoc[engine]" fastapi uvicorn python-multipart
    export ANTHROPIC_API_KEY=sk-ant-...     # pages go to Claude on your own key by default
    export ADAPTER_KEY=choose-a-secret
    python examples/docling_serve.py        # http://127.0.0.1:5001

Then give the app http://127.0.0.1:5001 as its Docling address and ADAPTER_KEY as the Docling API key.
If the app has no field for a key, put it in the address: http://key:choose-a-secret@127.0.0.1:5001, or
http://127.0.0.1:5001/key/choose-a-secret when the app ignores that form.

This answers three docling-serve requests with Markdown and, when asked, Docling's JSON document: POST
/v1/convert/file (Papra, DeepTutor, Haystack, trpc-agent-go, opendataloader-pdf), POST /v1/convert/source with the
file inside (RAGFlow, CubePlex, Apache Camel), and POST /v1/convert/file/async as a background job (OpenRAG, RuoYi,
docling-mcp, Lemma). /v1/convert/source/async does the same for a file inside the request (LangChain4j, Langflow). For PDFs the
JSON document has the page box of every block. The two /file requests can also return the text already split into
chunks, as a zip file (OGX). page_range (or page_ranges="3-5") reads only those pages of a PDF.
md_page_break_placeholder puts that text between pages. Jobs are kept in memory. Files given as a web address are
refused.
"""

import base64
import hmac
import io
import json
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
from fastapi import Depends, FastAPI, Form, Header, HTTPException, Request, Response, UploadFile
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
    filename: str = ""
    base64_string: str | None = None  # missing when the source is a web address


class SourceRequest(BaseModel):
    sources: list[Source]
    options: dict = {}


@app.middleware("http")
async def key_in_path(request: Request, call_next):
    """/key/SECRET/v1/... is /v1/... with that key. The path is rewritten, so the key stays out of the access log."""
    if m := re.fullmatch(r"/key/([^/]+)(/.*)", request.scope["path"]):
        request.scope["path"], request.scope["raw_path"] = m[2], m[2].encode()
        request.scope["headers"] = [*request.scope["headers"], (b"x-api-key", m[1].encode())]
    return await call_next(request)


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
    rows = [[{"text": "", "row_span": 1, "col_span": 1} for _ in range(grid.n_cols)] for _ in range(grid.n_rows)]
    for cell in cells:  # as in Docling, a merged cell is repeated in every place it covers
        for row in rows[cell["start_row_offset_idx"]:cell["end_row_offset_idx"]]:
            for i in range(cell["start_col_offset_idx"], min(cell["end_col_offset_idx"], grid.n_cols)):
                row[i] = cell
    return {"table_cells": cells, "num_rows": grid.n_rows, "num_cols": grid.n_cols, "grid": rows}


def docling_document(blocks: list[readanydoc.Block], sizes: list[tuple[float, float]], filename: str,
                     pages: list[int] | None = None) -> dict:
    """The blocks as a DoclingDocument. A figure is its description, as text; images are not returned.
    ``pages`` are the pages that were read, None for all; the blocks count pages from the first of them."""
    first = pages[0] if pages else 1
    doc = {"schema_name": "DoclingDocument", "version": "1.0.0", "name": Path(filename).stem, "texts": [], "tables": [],
           "pages": {str(n): {"page_no": n, "size": {"width": w, "height": h}} for n, (w, h) in enumerate(sizes, 1)
                     if not pages or n in pages}}
    order = []
    for block in blocks:
        if not block.content:
            continue
        data = table_data(block.content) if block.type == "Table" else None
        kind = "tables" if data else "texts"
        item = {"self_ref": f"#/{kind}/{len(doc[kind])}", "parent": {"$ref": "#/body"}, "prov": []}
        if sizes and (box := block.bbox):
            page = first + box.page - 1
            w, h = sizes[page - 1]
            item["prov"] = [{"page_no": page, "charspan": [0, 0 if data else len(block.content)], "bbox": {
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


def chunk_lines(result: readanydoc.ParseResult, filename: str) -> str:
    """One JSON object per chunk, in the shape of docling-serve's .chunks.jsonl."""
    lines, headings = [], {}
    for chunk in result.raw["result"]["chunks"]:
        for block in chunk["blocks"]:
            if block["type"] in ("Title", "Section Header"):
                if block["type"] == "Title":
                    headings.clear()
                headings[block["type"]] = re.sub(r"^#+\s+", "", block["content"])
        if chunk["content"].strip():
            pages = sorted({b["bbox"]["page"] for b in chunk["blocks"] if b.get("bbox")})
            lines.append(json.dumps({"filename": filename, "chunk_index": len(lines), "text": chunk["content"],
                                     "headings": list(headings.values()) or None, "page_numbers": pages or None,
                                     "doc_items": []}, ensure_ascii=False))
    return "\n".join(lines)


def convert_to_chunks(data: bytes, filename: str, max_tokens: int) -> bytes:
    """A zip with the chunks. About 3 characters count as a token, so chunks stay under the limit; tables stay whole."""
    chunking = {"chunk_mode": "variable", "chunk_size": max_tokens * 3}
    options = {"retrieval": {"chunking": chunking, "filter_blocks": ["Header", "Footer", "Page Number"]}}
    result = readanydoc.parse(data, filename=filename, options=options)
    for warning in result.warnings:
        log.warning("%s: %s", filename, warning)
    if not (lines := chunk_lines(result, filename)):
        raise IntakeError("No text could be read. " + " ".join(result.warnings[-2:]))
    buffer = io.BytesIO()
    with zipfile.ZipFile(buffer, "w", zipfile.ZIP_DEFLATED) as z:
        z.writestr(f"{Path(filename).stem}.chunks.jsonl", lines)
    return buffer.getvalue()


def chunk_limit(to_formats: list[str], target_type: str, chunking_options: str) -> int | None:
    """The size limit in tokens when the app wants chunks, None when it wants the document."""
    if target_type not in ("inbody", "zip"):  # Docling's own client asks for presigned_url first, then for inbody
        raise HTTPException(422, f"target_type {target_type} is not allowed")
    if "chunks" not in to_formats:
        return None
    if to_formats != ["chunks"] or target_type != "zip":
        raise HTTPException(422, "Chunks come alone and as a zip: set to_formats to chunks and target_type to zip")
    try:
        limit = int(json.loads(chunking_options or "{}").get("max_tokens") or 512)
    except (ValueError, TypeError, AttributeError):
        limit = 0
    if limit < 1:
        raise HTTPException(422, "chunking_options is not valid")
    return limit


def page_list(page_ranges: str) -> list[int] | None:
    """opendataloader-pdf asks for the pages it needs as "3-5"."""
    if not page_ranges:
        return None
    if not (m := re.fullmatch(r"(\d{1,6})-(\d{1,6})", page_ranges)) or not 1 <= int(m[1]) <= int(m[2]):
        raise HTTPException(422, "page_ranges is not valid: use first-last, for example 3-5")
    return list(range(int(m[1]), int(m[2]) + 1))


def page_span(data: bytes, span: object) -> list[int] | None:
    """The pages of a PDF in page_range: Docling's [first, last], or "3-5" or "3" (CubePlex). None is the whole file."""
    if not span or not data.lstrip().startswith(b"%PDF"):
        return None
    numbers = re.fullmatch(r"\[?(\d+)(?:\s*[-,]\s*(\d+))?\]?", str(span))
    if not numbers or not 1 <= (first := int(numbers[1])) <= (last := int(numbers[2] or first)):
        raise HTTPException(422, "page_range is not valid: use first and last page, for example 3-5")
    try:
        with pypdfium2.PdfDocument(data) as pdf:
            count = len(pdf)
    except pypdfium2.PdfiumError:  # damaged or encrypted: the parser says which
        return None
    if first > count:
        raise HTTPException(422, f"The file has only {count} pages")
    return None if first == 1 and last >= count else list(range(first, min(last, count) + 1))


def paged_markdown(result: readanydoc.ParseResult, marker: str) -> str:
    """The Markdown with ``marker`` between pages. A blank page still gets one, so counting markers gives the page."""
    texts: list[list[str]] = [[] for _ in range(max([result.pages, *(b.bbox.page for b in result.blocks if b.bbox)]))]
    page = 1
    for block in result.blocks:
        page = block.bbox.page if block.bbox else page
        if block.content:
            texts[page - 1].append(block.content)
    return f"\n\n{marker}\n\n".join("\n\n".join(text) for text in texts)


def convert(data: bytes, filename: str, positions: bool = False, pages: list[int] | None = None,
            page_break: str = "") -> dict:
    if not Path(filename).suffix and is_xlsx(data):  # trpc-agent-go calls every file "document"
        filename += ".xlsx"
    try:
        result = readanydoc.parse(data, filename=filename, pages=pages)
    except IntakeError as e:  # unreadable, encrypted or unknown file type
        return failure(filename, str(e))
    for warning in result.warnings:
        log.warning("%s: %s", filename, warning)
    if not result.markdown.strip():  # for example a scan when no model key is set
        return failure(filename, "No text could be read. " + " ".join(result.warnings[-2:]))
    markdown = paged_markdown(result, page_break) if page_break else result.markdown
    document = {"filename": filename, "md_content": markdown}
    if positions:
        sizes = page_sizes(data) if data.lstrip().startswith(b"%PDF") else []  # boxes need a page size in points
        document["json_content"] = docling_document(result.blocks, sizes, filename, pages)
    return {"document": document, "status": "success", "errors": [], "processing_time": result.usage.seconds}


def failure(filename: str, reason: str) -> dict:
    """docling-serve reports a file it could not convert with status 200 and the reason in ``errors``."""
    log.warning("%s: %s", filename, reason)
    return {"document": {"filename": filename, "md_content": None}, "status": "failure",
            "errors": [{"component_type": "document_backend", "module_name": "readanydoc", "error": reason,
                        "error_message": reason}],
            "processing_time": 0}


@app.post("/v1/convert/file", response_model=None, dependencies=[Depends(check_key)])
async def convert_file(files: list[UploadFile], to_formats: list[str] = Form(["md", "json"]),
                       target_type: str = Form("inbody"), chunking_options: str = Form(""),
                       page_ranges: str = Form(""), page_range: list[str] = Form([]),
                       md_page_break_placeholder: str = Form("")) -> dict | Response:
    if len(files) != 1 or not {"md", "json", "chunks"} & set(to_formats):
        raise HTTPException(422, "Send one file and ask for md, json or chunks; this adapter returns no other format")
    name = Path(files[0].filename or "").name
    if limit := chunk_limit(to_formats, target_type, chunking_options):
        try:
            content = await run_in_threadpool(convert_to_chunks, await files[0].read(), name, limit)
        except IntakeError as e:
            raise HTTPException(422, str(e))
        return Response(content, media_type="application/zip")
    data = await files[0].read()
    pages = page_list(page_ranges) or page_span(data, "-".join(page_range))
    return await run_in_threadpool(convert, data, name, "json" in to_formats, pages, md_page_break_placeholder)


def source_arguments(request: SourceRequest) -> tuple:
    """What ``convert`` needs from a JSON request. Refuses before reading what it could only answer with nothing."""
    # RAGFlow retries a file it got no text for with do_chunking. Refuse that before reading: it would pay twice.
    if len(request.sources) != 1 or request.options.get("do_chunking"):
        raise HTTPException(422, "Send one file without do_chunking; this adapter does not split text into chunks")
    formats = request.options.get("to_formats") or ["md"]
    if not {"md", "json"} & set(formats):
        raise HTTPException(422, "Ask for md or json; this adapter returns no other format")
    source = request.sources[0]
    if source.base64_string is None:
        raise HTTPException(422, "This adapter does not open web addresses. Download the file and send that")
    try:
        data = base64.b64decode(source.base64_string, validate=True)
    except ValueError:
        raise HTTPException(422, "base64_string is not valid base64")
    marker = str(request.options.get("md_page_break_placeholder") or "")
    pages = page_span(data, request.options.get("page_range"))
    return data, Path(source.filename).name, "json" in formats, pages, marker


@app.post("/v1/convert/source", dependencies=[Depends(check_key)])
async def convert_source(request: SourceRequest) -> dict:
    return await run_in_threadpool(convert, *source_arguments(request))


def start_job(work, *arguments) -> dict:
    task_id = str(uuid.uuid4())
    jobs[task_id] = workers.submit(work, *arguments)
    while len(jobs) > KEPT_JOBS:
        jobs.popitem(last=False)[1].cancel()
    return task_status(task_id)


@app.post("/v1/convert/file/async", dependencies=[Depends(check_key)])
async def convert_file_async(files: list[UploadFile], to_formats: list[str] = Form(["md"]),
                             target_type: str = Form("inbody"), chunking_options: str = Form(""),
                             page_range: list[str] = Form([]), md_page_break_placeholder: str = Form("")) -> dict:
    if len(files) != 1:
        raise HTTPException(422, "Send one file")
    limit = chunk_limit(to_formats, target_type, chunking_options)
    data, name = await files[0].read(), Path(files[0].filename or "").name
    return start_job(convert_to_chunks, data, name, limit) if limit else start_job(
        convert, data, name, True, page_span(data, "-".join(page_range)), md_page_break_placeholder)


@app.post("/v1/convert/source/async", dependencies=[Depends(check_key)])
async def convert_source_async(request: SourceRequest) -> dict:
    # docling-java (Apache Camel, LangChain4j) sends files here. Docling's Python client sends only web addresses,
    # which are refused.
    return start_job(convert, *source_arguments(request))


@app.get("/v1/status/poll/{task_id}", dependencies=[Depends(check_key)])
async def poll(task_id: str) -> dict:
    return task_status(task_id)


@app.get("/v1/result/{task_id}", response_model=None, dependencies=[Depends(check_key)])
async def job_result(task_id: str) -> dict | Response:
    status = task_status(task_id)
    if status["task_status"] == "failure":
        raise HTTPException(422, status["error_message"])
    if status["task_status"] != "success":
        raise HTTPException(404, "No result for this task")
    result = jobs[task_id].result()
    return Response(result, media_type="application/zip") if isinstance(result, bytes) else result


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
@app.get("/ready")
async def health() -> dict:
    return {"status": "ok"}


@app.get("/version", dependencies=[Depends(check_key)])
async def version() -> dict:
    return {"version": f"ReadAnyDoc {readanydoc.__version__}"}


if __name__ == "__main__":
    if not KEY:
        raise SystemExit("Set ADAPTER_KEY, and use the same value as the Docling API key in your app.")
    uvicorn.run(app, host=os.environ.get("HOST", "127.0.0.1"), port=int(os.environ.get("PORT", "5001")))
