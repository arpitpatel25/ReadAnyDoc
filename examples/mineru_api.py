"""Use ReadAnyDoc in apps that can call a self-hosted MinerU server (OpenViking, Cherry Studio, WeKnora, Dify, more).

    pip install "readanydoc[engine]" fastapi uvicorn python-multipart
    export ANTHROPIC_API_KEY=sk-ant-...     # pages go to Claude on your own key by default
    export ADAPTER_KEY=choose-a-secret
    python examples/mineru_api.py           # http://127.0.0.1:8004

Then give the app http://127.0.0.1:8004 as its self-hosted MinerU address and ADAPTER_KEY as the API key.
If the app has no field for a key, put it in the address: http://key:choose-a-secret@127.0.0.1:8004, or
http://127.0.0.1:8004/key/choose-a-secret when the app does not accept that form.

This answers POST /file_parse from MinerU 1.x-3.x, with Markdown and a list of blocks with page boxes, as JSON or, when
asked, as a zip file. A file sent under the name "pdf" (PPTAgent) always gets a zip file. It also answers MinerU 3's
POST /tasks, which reads the file while the app checks back, and the upload requests of the hosted MinerU API
(/api/v4), for apps that let you change that address, and the upload and job requests of MinerU 4.0 (/v1), for apps
that know nothing older. Tasks are kept in memory: the last 50 finished ones, until the adapter stops. There is no
/v1/health here on purpose: its absence tells apps that know both to use the older requests. Images are not returned.
"""

import asyncio
import base64
import binascii
import hmac
import io
import json
import logging
import os
import re
import uuid
import zipfile
from pathlib import Path

import uvicorn
from fastapi import Body, Depends, FastAPI, File, Form, Header, HTTPException, Request, Response, UploadFile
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
batches: dict[str, dict[str, str]] = {}  # hosted-style batch id -> {task id: file name}
waiting: dict[str, str] = {}  # task id -> name of a file that is not uploaded yet
uploads: dict[str, tuple[str, bytes | None]] = {}  # /v1 file id -> name and contents, until a job reads it


@app.middleware("http")
async def key_in_path(request: Request, call_next):
    """/key/SECRET/file_parse is /file_parse with that key. The path is rewritten, so the key stays out of the log."""
    if m := re.fullmatch(r"/key/([^/]+)(/.*)", request.scope["path"]):
        request.scope["path"], request.scope["raw_path"] = m[2], m[2].encode()
        others = [(k, v) for k, v in request.scope["headers"] if k != b"authorization"]
        request.scope["headers"] = [*others, (b"authorization", f"Bearer {m[1]}".encode())]
    return await call_next(request)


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


def layout_json(content: list[dict]) -> dict:
    """MinerU's layout.json, for apps that take the text of each page from it. Boxes run from 0 to 1000 here too."""
    pages: dict[int, list[dict]] = {}
    for item in content:
        body, box = item.get("table_body", item.get("text", "")), item.get("bbox", [0, 0, 0, 0])
        if item["type"] == "table" and "<table" in body:
            block = {"type": "table", "bbox": box, "blocks": [
                {"type": "table_body", "bbox": box,
                 "lines": [{"bbox": box, "spans": [{"type": "table", "bbox": box, "html": body}]}]}]}
        else:
            block = {"type": "text", "bbox": box,
                     "lines": [{"bbox": box, "spans": [{"type": "text", "bbox": box, "content": body}]}]}
        pages.setdefault(item.get("page_idx", 0), []).append(block)
    return {"_backend": "readanydoc", "pdf_info": [
        {"page_idx": i, "page_size": [1000, 1000], "para_blocks": blocks} for i, blocks in sorted(pages.items())]}


def zipped(name: str, entry: dict, folder: str | None = None) -> bytes:
    """The layout of MinerU's own zip: a folder named after the file. The hosted API has full.md, layout.json and no
    folder."""
    path = f"{name}/" if folder is None else folder
    buffer = io.BytesIO()
    with zipfile.ZipFile(buffer, "w", zipfile.ZIP_DEFLATED) as z:
        z.writestr(f"{path}{name}.md", entry["md_content"])
        z.writestr(f"{path}{name}_content_list.json", json.dumps(entry["content_list"], ensure_ascii=False))
        if folder == "":
            z.writestr("layout.json", json.dumps(layout_json(entry["content_list"]), ensure_ascii=False))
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
    # MinerU puts the list in its JSON answer as text, and some apps (dsh Paper Reader) read only that
    texts = {stem: entry | {"content_list": json.dumps(entry["content_list"], ensure_ascii=False)}
             for stem, entry in result["results"].items()}
    return result | {"results": texts}


@app.post("/file_parse", response_model=None, dependencies=[Depends(check_key)])
async def file_parse(files: list[UploadFile] = File([]), pdf: UploadFile | None = None, start_page_id: int = Form(0),
                     end_page_id: int = Form(LAST_PAGE), response_format_zip: bool = Form(False)) -> dict | Response:
    result = await run_in_threadpool(read, *await job(files + [pdf] if pdf else files, start_page_id, end_page_id))
    return answer(result, response_format_zip or pdf is not None)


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


def start(task_id: str, arguments: tuple[bytes, str, list[int] | None], as_zip: bool = False) -> None:
    for old in [i for i, (task, _) in tasks.items() if task.done()][:-KEPT]:
        del tasks[old]
    tasks[task_id] = asyncio.create_task(run_in_threadpool(read, *arguments)), as_zip


@app.post("/tasks", status_code=202, dependencies=[Depends(check_key)])
async def submit(files: list[UploadFile], start_page_id: int = Form(0), end_page_id: int = Form(LAST_PAGE),
                 response_format_zip: bool = Form(False)) -> dict:
    arguments = await job(files, start_page_id, end_page_id)
    task_id = str(uuid.uuid4())
    start(task_id, arguments, response_format_zip)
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


# The hosted MinerU API: ask for an upload address, PUT the file there, check back, download a zip. The upload and
# download addresses carry no key, as in the real one: the random id in them is the secret.
@app.post("/api/v4/file-urls/batch", dependencies=[Depends(check_key)])
async def upload_addresses(request: Request, files: list[dict] = Body(embed=True)) -> dict:
    if any(f.get("page_ranges") for f in files):
        return {"code": -1, "msg": "page_ranges is not supported here, send the whole file", "data": None}
    for old in list(batches)[:-10 * KEPT]:
        for task_id in batches.pop(old):
            waiting.pop(task_id, None)
    batch_id = str(uuid.uuid4())
    batches[batch_id] = {str(uuid.uuid4()): Path(str(f.get("name") or "document")).name for f in files}
    waiting.update(batches[batch_id])
    urls = [str(request.url_for("upload", task_id=i)) for i in batches[batch_id]]
    return {"code": 0, "msg": "ok", "data": {"batch_id": batch_id, "file_urls": urls}}


@app.put("/upload/{task_id}")
async def upload(task_id: str, request: Request) -> dict:
    data = await request.body()
    if task_id not in waiting:
        raise HTTPException(404, "Unknown or used upload address")
    start(task_id, (data, waiting.pop(task_id), None))
    return {}


@app.get("/api/v4/extract-results/batch/{batch_id}", dependencies=[Depends(check_key)])
async def batch_status(batch_id: str, request: Request) -> dict:
    if batch_id not in batches:
        return {"code": -60012, "msg": "batch not found", "data": None}
    found = []
    for task_id, name in batches[batch_id].items():
        item = {"file_name": name, "state": "waiting-file", "err_msg": "", "full_zip_url": ""}
        if task_id in tasks:
            now = progress(task_id)
            item["state"] = {"processing": "running", "completed": "done"}.get(now["status"], "failed")
            item["err_msg"] = now["error"] or ""
            if item["state"] == "done":
                item["full_zip_url"] = str(request.url_for("download", task_id=task_id))
        elif task_id not in waiting:
            item |= {"state": "failed", "err_msg": "this result is no longer kept"}
        found.append(item)
    return {"code": 0, "msg": "ok", "data": {"batch_id": batch_id, "extract_result": found}}


@app.get("/download/{task_id}.zip", response_model=None)
async def download(task_id: str) -> Response:
    if progress(task_id)["status"] != "completed":
        raise HTTPException(404, "Not ready")
    [entry] = tasks[task_id][0].result()["results"].values()
    return Response(zipped("full", entry, folder=""), media_type="application/zip")


# MinerU 4.0: ask for an upload address, PUT the file there, start a job, check back, download a zip.
@app.post("/v1/uploads", dependencies=[Depends(check_key)])
async def v1_upload(request: Request, filename: str = Body(embed=True)) -> dict:
    for old in list(uploads)[:-KEPT]:
        del uploads[old]
    file_id = str(uuid.uuid4())
    uploads[file_id] = Path(filename).name or "document", None
    return {"id": file_id, "object": "upload", "status": "pending", "upload_method": "PUT", "upload_headers": {},
            "upload_url": str(request.url_for("v1_content", file_id=file_id)), "file": None}


def uploaded(file_id: str) -> tuple[str, bytes | None]:
    if file_id not in uploads:
        raise HTTPException(404, "Unknown file, or already read: upload it again")
    return uploads[file_id]


@app.put("/v1/uploads/{file_id}/content", dependencies=[Depends(check_key)])
async def v1_content(file_id: str, request: Request) -> dict:
    name, _ = uploaded(file_id)
    uploads[file_id] = name, await request.body()
    return {}


@app.post("/v1/uploads/{file_id}/complete", dependencies=[Depends(check_key)])
async def v1_complete(file_id: str) -> dict:
    name, data = uploaded(file_id)
    if data is None:
        raise HTTPException(409, "The file has not been uploaded yet")
    return {"id": file_id, "object": "upload", "status": "completed",
            "file": {"id": file_id, "filename": name, "bytes": len(data)}}


def v1_progress(job_id: str) -> dict:
    now = progress(job_id)
    status = "running" if now["status"] == "processing" else now["status"]
    done = {"zip": {"file_id": job_id}} if status == "completed" else None
    error = {"code": "parse_failed", "message": now["error"]} if status == "failed" else None
    return {"job_id": job_id, "status": status, "output_formats": ["zip"],
            "files": [{"status": status, "output_files": done, "error": error}]}


@app.post("/v1/parse/jobs", status_code=202, dependencies=[Depends(check_key)])
async def v1_job(files: list[dict] = Body(), output_formats: list[str] = Body(["zip"])) -> dict:
    if len(files) != 1 or files[0].get("page_range") or output_formats != ["zip"]:
        raise HTTPException(400, "Send one whole file and ask for zip")
    file_id = str((files[0].get("source") or {}).get("file_id"))
    name, data = uploaded(file_id)
    if data is None:
        raise HTTPException(409, "The file has not been uploaded yet")
    del uploads[file_id]
    job_id = str(uuid.uuid4())
    start(job_id, (data, name, None))
    return v1_progress(job_id)


@app.get("/v1/parse/jobs/{job_id}", dependencies=[Depends(check_key)])
async def v1_job_status(job_id: str) -> dict:
    return v1_progress(job_id)


@app.get("/v1/files/{job_id}/content", response_model=None, dependencies=[Depends(check_key)])
async def v1_file(job_id: str) -> Response:
    if progress(job_id)["status"] != "completed":
        raise HTTPException(404, "Not ready")
    [entry] = tasks[job_id][0].result()["results"].values()
    levels = {text.strip(): len(marks) for marks, text in re.findall(r"^(#{1,6}) +(.+)$", entry["md_content"], re.M)}
    content = []
    for item in entry["content_list"]:  # apps take headings and their pages from this
        text = item.get("text", "").lstrip("# ").strip()
        content.append(item | {"text": text, "text_level": levels[text]} if text in levels else item)
    return Response(zipped("markdown", entry | {"content_list": content}, folder=""), media_type="application/zip")


@app.get("/health")
async def health() -> dict:
    """Cherry Studio and OpenViking ask this first. The words, and protocol 1, are MinerU 3.0's."""
    return {"status": "healthy", "protocol_version": 1, "version": readanydoc.__version__}


if __name__ == "__main__":
    if not KEY:
        raise SystemExit("Set ADAPTER_KEY, and use the same value as the MinerU API key in your app.")
    uvicorn.run(app, host=os.environ.get("HOST", "127.0.0.1"), port=int(os.environ.get("PORT", "8004")))
