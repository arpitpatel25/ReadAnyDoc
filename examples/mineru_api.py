"""Use ReadAnyDoc in apps that can call a self-hosted MinerU server (OpenViking, Cherry Studio, WeKnora, Dify, more).

    pip install "readanydoc[engine]" fastapi uvicorn python-multipart
    export ANTHROPIC_API_KEY=sk-ant-...     # pages go to Claude on your own key by default
    export ADAPTER_KEY=choose-a-secret
    python examples/mineru_api.py           # http://127.0.0.1:8004

Then give the app http://127.0.0.1:8004 as its self-hosted MinerU address and ADAPTER_KEY as the API key.
If the app has no field for a key, put it in the address: http://key:choose-a-secret@127.0.0.1:8004

This answers POST /file_parse from MinerU 1.x-3.x, with Markdown and a list of blocks with page boxes, as JSON or, when
asked, as a zip file. It also answers MinerU 3's POST /tasks, which reads the file while the app checks back. Tasks are
kept in memory: the last 50 finished ones, until the adapter stops. There is no /v1/health here on purpose: its absence
tells the app to use these older requests. Images are not returned.
"""

import asyncio
import base64
import binascii
import hmac
import io
import json
import logging
import os
import uuid
import zipfile
from pathlib import Path

import uvicorn
from fastapi import Depends, FastAPI, Form, Header, HTTPException, Response, UploadFile
from fastapi.responses import JSONResponse
from starlette.concurrency import run_in_threadpool

import readanydoc
from readanydoc.intake.errors import IntakeError

log = logging.getLogger("uvicorn.error")
KEY = os.environ.get("ADAPTER_KEY", "")
LAST_PAGE = 99999  # what MinerU clients send for "to the end"
KEPT = 50  # finished tasks to remember
app = FastAPI()
tasks: dict[str, tuple[asyncio.Task, bool]] = {}  # id -> (the reading, whether the app wants a zip)


def check_key(authorization: str = Header("")) -> None:
    scheme, _, sent = authorization.partition(" ")
    if scheme == "Basic":  # what a client sends for http://key:SECRET@host
        try:
            sent = base64.b64decode(sent, validate=True).decode().partition(":")[2]
        except (binascii.Error, UnicodeDecodeError):
            sent = ""
    elif scheme != "Bearer":
        sent = ""
    if not KEY or not hmac.compare_digest(sent.encode(), KEY.encode()):
        raise HTTPException(401, "Wrong or missing API key")


def layout(block: readanydoc.Block, first: int) -> dict:
    """One entry of MinerU's content_list: pages count from 0 in the whole file, boxes from 0 to 1000."""
    kind = "table" if block.type == "Table" else "text"
    item = {"type": kind, "table_body" if kind == "table" else "text": block.content}
    if kind == "table":
        item["table_content"] = block.content  # the name Bisheng reads
    if box := block.bbox:
        corners = (box.left, box.top, box.left + box.width, box.top + box.height)
        item |= {"page_idx": first + box.page - 1, "bbox": [round(1000 * c) for c in corners]}
    return item


def read(data: bytes, filename: str, pages: list[int] | None) -> dict:
    try:
        result = readanydoc.parse(data, filename=filename, pages=pages)
    except IntakeError as e:  # unreadable, encrypted or unknown file type
        raise HTTPException(415, str(e))
    for warning in result.warnings:
        log.warning("%s: %s", filename, warning)
    if not result.markdown.strip():  # for example a scan when no model key is set
        raise HTTPException(422, "No text could be read. " + " ".join(result.warnings[-2:]))
    content = [layout(b, pages[0] - 1 if pages else 0) for b in result.blocks if b.content]
    entry = {"md_content": result.markdown, "content_list": content, "images": {}}
    return {"status": "completed", "backend": "readanydoc", "version": readanydoc.__version__,
            "results": {Path(filename).stem: entry}}


def zipped(name: str, entry: dict) -> bytes:
    """The layout of MinerU's own zip: a folder named after the file."""
    buffer = io.BytesIO()
    with zipfile.ZipFile(buffer, "w", zipfile.ZIP_DEFLATED) as z:
        z.writestr(f"{name}/{name}.md", entry["md_content"])
        z.writestr(f"{name}/{name}_content_list.json", json.dumps(entry["content_list"], ensure_ascii=False))
    return buffer.getvalue()


async def job(files: list[UploadFile], first: int, last: int) -> tuple[bytes, str, list[int] | None]:
    """The arguments for read(), taken from the form."""
    if len(files) != 1:
        raise HTTPException(400, "Send one file")
    pages = None
    if first > 0 or last < LAST_PAGE:
        if not 0 <= first <= last < LAST_PAGE:
            raise HTTPException(400, "Give both a first and a last page")
        pages = list(range(first + 1, last + 2))
    return await files[0].read(), Path(files[0].filename or "document").name, pages


def answer(result: dict, as_zip: bool) -> dict | Response:
    if as_zip:
        [(stem, entry)] = result["results"].items()
        return Response(zipped(stem, entry), media_type="application/zip")
    return result


@app.post("/file_parse", response_model=None, dependencies=[Depends(check_key)])
async def file_parse(files: list[UploadFile], start_page_id: int = Form(0), end_page_id: int = Form(LAST_PAGE),
                     response_format_zip: bool = Form(False)) -> dict | Response:
    result = await run_in_threadpool(read, *await job(files, start_page_id, end_page_id))
    return answer(result, response_format_zip)


def progress(task_id: str) -> dict:
    if task_id not in tasks:
        raise HTTPException(404, "Task not found")
    task = tasks[task_id][0]
    status, error = "processing", None
    if task.done():
        failure = task.exception()
        status = "failed" if failure else "completed"
        error = str(getattr(failure, "detail", failure)) if failure else None
    return {"task_id": task_id, "status": status, "backend": "readanydoc", "error": error}


@app.post("/tasks", status_code=202, dependencies=[Depends(check_key)])
async def submit(files: list[UploadFile], start_page_id: int = Form(0), end_page_id: int = Form(LAST_PAGE),
                 response_format_zip: bool = Form(False)) -> dict:
    arguments = await job(files, start_page_id, end_page_id)
    for old in [i for i, (task, _) in tasks.items() if task.done()][:-KEPT]:
        del tasks[old]
    task_id = str(uuid.uuid4())
    tasks[task_id] = asyncio.create_task(run_in_threadpool(read, *arguments)), response_format_zip
    return progress(task_id)


@app.get("/tasks/{task_id}", dependencies=[Depends(check_key)])
async def task_status(task_id: str) -> dict:
    return progress(task_id)


@app.get("/tasks/{task_id}/result", response_model=None, dependencies=[Depends(check_key)])
async def task_result(task_id: str) -> dict | Response:
    now = progress(task_id)
    if now["status"] != "completed":
        return JSONResponse(now, 409 if now["status"] == "failed" else 202)
    task, as_zip = tasks[task_id]
    return answer(task.result(), as_zip)


@app.get("/health")
async def health() -> dict:
    """Cherry Studio and OpenViking ask this first. The words, and protocol 1, are MinerU 3.0's."""
    return {"status": "healthy", "protocol_version": 1, "version": readanydoc.__version__}


if __name__ == "__main__":
    if not KEY:
        raise SystemExit("Set ADAPTER_KEY, and use the same value as the MinerU API key in your app.")
    uvicorn.run(app, host=os.environ.get("HOST", "127.0.0.1"), port=int(os.environ.get("PORT", "8004")))
