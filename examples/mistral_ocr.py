"""Use ReadAnyDoc in apps that call Mistral OCR and let you change its address (LiteLLM, Bifrost, OmniRoute, RAGFlow...).

    pip install "readanydoc[engine]" fastapi uvicorn python-multipart
    export ANTHROPIC_API_KEY=sk-ant-...     # pages go to Claude on your own key by default, nothing goes to Mistral
    export ADAPTER_KEY=choose-a-secret
    python examples/mistral_ocr.py          # http://127.0.0.1:8006

Give the app http://127.0.0.1:8006/v1 (Mistral's own clients: http://127.0.0.1:8006) as the Mistral address and your
ADAPTER_KEY as the Mistral API key. It answers POST /v1/ocr with one Markdown text per page, and the file upload calls
apps make first (POST /v1/files, GET /v1/files/ID/url, DELETE /v1/files/ID). GET /v1/models lets an app test the key.

Uploads are kept in memory for an hour at most. Web addresses are refused: fetching an address a caller names would be
unsafe. Annotations (bbox_annotation_format, document_annotation_format) are refused; images and confidence scores
are not returned, and tables stay in the page's text. With include_blocks, PDFs and images also get a box per block.
"""

import asyncio
import base64
import binascii
import hashlib
import hmac
import io
import logging
import mimetypes
import os
import re
import time
import uuid
from pathlib import Path

import pypdfium2
import uvicorn
from fastapi import Depends, FastAPI, File, Form, Header, HTTPException, UploadFile
from PIL import Image, ImageOps

import readanydoc
from readanydoc.intake.errors import IntakeError

log = logging.getLogger("uvicorn.error")
KEY = os.environ.get("ADAPTER_KEY", "")
KEEP = 3600  # seconds an upload or a finished reading stays in memory
MAX_UPLOADS = 500_000_000  # bytes held at once
DPI = 200  # page sizes and boxes are given as if the page were an image at this resolution
# ReadAnyDoc's block types as Mistral's; the rest are text
TYPES = {"Title": "title", "Section Header": "title", "Header": "header", "Footer": "footer", "Page Number": "footer",
         "List Item": "list", "Table": "table", "Signature": "signature"}
files: dict[str, dict] = {}
readings: dict[tuple, tuple[float, asyncio.Task]] = {}
app = FastAPI()


def check_key(authorization: str = Header("")) -> None:
    if not KEY or not hmac.compare_digest(authorization.encode(), f"Bearer {KEY}".encode()):
        raise HTTPException(401, "Wrong or missing API key: use ADAPTER_KEY as the Mistral API key")


def drop_old() -> None:
    now = time.time()
    for file_id in [i for i, f in files.items() if now - f["created"] > KEEP]:
        del files[file_id]
    for key in [k for k, (started, task) in readings.items() if task.done() and now - started > KEEP]:
        del readings[key]


def stored(file_id: str) -> dict:
    drop_old()
    if file_id not in files:
        raise HTTPException(404, "No such file: uploads are kept for an hour and lost on a restart")
    return files[file_id]


def described(file_id: str, found: dict) -> dict:
    return {"id": file_id, "object": "file", "bytes": len(found["data"]), "created_at": int(found["created"]),
            "filename": found["name"], "purpose": "ocr", "sample_type": "ocr_input", "source": "upload"}


@app.get("/v1/models", dependencies=[Depends(check_key)])
async def models() -> dict:
    """Some apps list the models to test the address and the key. The name sent with a document changes nothing."""
    return {"object": "list", "data": [{"id": "mistral-ocr-latest", "object": "model", "owned_by": "readanydoc"}]}


@app.post("/v1/files", dependencies=[Depends(check_key)])
async def upload(file: UploadFile = File(...), purpose: str = Form("ocr")) -> dict:
    if purpose != "ocr":
        raise HTTPException(400, "Only files with purpose=ocr are accepted")
    drop_old()
    data = await file.read()
    if sum(len(f["data"]) for f in files.values()) + len(data) > MAX_UPLOADS:
        raise HTTPException(413, "Too many uploads are waiting: delete some or try again later")
    file_id = str(uuid.uuid4())
    files[file_id] = {"name": Path(file.filename or "upload").name, "data": data, "created": time.time()}
    return described(file_id, files[file_id])


@app.get("/v1/files/{file_id}", dependencies=[Depends(check_key)])
async def retrieve(file_id: str) -> dict:
    return {**described(file_id, stored(file_id)), "deleted": False}


@app.get("/v1/files/{file_id}/url", dependencies=[Depends(check_key)])
async def signed_url(file_id: str) -> dict:
    """An address only this adapter understands: it opens nothing in a browser and needs the key to be read."""
    stored(file_id)
    return {"url": f"https://readanydoc.invalid/files/{file_id}"}


@app.delete("/v1/files/{file_id}", dependencies=[Depends(check_key)])
async def delete(file_id: str) -> dict:
    stored(file_id)
    del files[file_id]
    return {"id": file_id, "object": "file", "deleted": True}


def document_bytes(document: dict) -> tuple[bytes, str]:
    """The file and a name whose ending says its type."""
    url = document.get("document_url") or document.get("image_url") or ""
    if isinstance(url, dict):
        url = url.get("url") or ""
    url = url if isinstance(url, str) else ""
    sent = re.fullmatch(r"https://readanydoc\.invalid/files/([0-9a-f-]+)", url)
    if file_id := document.get("file_id") or (sent and sent[1]):
        found = stored(file_id)
        return found["data"], found["name"]
    head, _, body = url.partition(",")
    if not (head.startswith("data:") and head.endswith(";base64")):
        raise HTTPException(400, "Upload the file or send it as a base64 data URL; web addresses are not fetched")
    try:
        data = base64.b64decode(body, validate=True)
    except binascii.Error as e:
        raise HTTPException(400, "The file is not valid base64") from e
    name = Path(document.get("document_name") or "").name
    return data, name or "upload" + (mimetypes.guess_extension(head[len("data:"):].split(";")[0]) or "")


def page_numbers(pages: str | list | None) -> list[int] | None:
    """Mistral counts from 0 and takes [0, 2] or "0,2-4". ReadAnyDoc counts from 1."""
    if pages is None:
        return None
    parts = pages.split(",") if isinstance(pages, str) else [str(p) for p in pages]
    wanted: set[int] = set()
    for part in parts:
        found = re.fullmatch(r"\s*(\d{1,5})(?:\s*-\s*(\d{1,5}))?\s*", part)
        if not found or int(found[2] or found[1]) < int(found[1]):
            raise HTTPException(400, f"Cannot read pages={pages!r}: use numbers from 0, such as 0,2-4")
        wanted.update(range(int(found[1]) + 1, int(found[2] or found[1]) + 2))
    if not wanted:
        raise HTTPException(400, "pages is empty")
    return sorted(wanted)


def page_sizes(data: bytes) -> list[tuple[int, int]]:
    """Width and height of every page in pixels; nothing for a file that is not a PDF or an image."""
    try:
        if data.lstrip().startswith(b"%PDF"):
            with pypdfium2.PdfDocument(data) as pdf:
                return [(round(w * DPI / 72), round(h * DPI / 72)) for w, h in map(pdf.get_page_size, range(len(pdf)))]
        with Image.open(io.BytesIO(data)) as image:
            return [ImageOps.exif_transpose(image).size]
    except (OSError, pypdfium2.PdfiumError):
        return []


def boxed(block: readanydoc.Block, size: tuple[int, int]) -> dict:
    (w, h), box = size, block.bbox
    return {"type": TYPES.get(block.type, "text"), "content": block.content,
            "top_left_x": round(box.left * w), "top_left_y": round(box.top * h),
            "bottom_right_x": round((box.left + box.width) * w), "bottom_right_y": round((box.top + box.height) * h)}


def read(data: bytes, name: str, wanted: list[int] | None) -> dict:
    """Failures are 400 or 415: apps repeat a request after a 5xx, and each repeat would be paid for."""
    try:
        result = readanydoc.parse(data, filename=name, pages=wanted)
    except IntakeError as e:  # unreadable, encrypted or unknown file type
        raise HTTPException(415, str(e)) from e
    for warning in result.warnings:
        log.warning("%s: %s", name, warning)
    texts: dict[int, list[str]] = {}
    for block in result.blocks:
        if block.content.strip():
            texts.setdefault(block.bbox.page if block.bbox else 1, []).append(block.content)
    if not texts:  # for example a scan when no model key is set
        raise HTTPException(400, "No text could be read. " + " ".join(result.warnings[-2:]))
    sizes = page_sizes(data)
    pages = []
    # A page with no text keeps its place, since some apps number pages by position.
    for n in range(1, max(texts) + 1):
        # With pages= set, ReadAnyDoc numbers the pages it read 1, 2, 3...; "index" is the page's place in the document.
        index = (wanted[n - 1] if wanted else n) - 1
        size = sizes[index] if index < len(sizes) else None
        blocks = [boxed(b, size) for b in result.blocks if size and b.bbox and b.bbox.page == n and b.content.strip()]
        pages.append({"index": index, "markdown": "\n\n".join(texts.get(n, [])), "images": [],
                      "dimensions": {"dpi": DPI, "width": size[0], "height": size[1]} if size else None,
                      "blocks": blocks if size else None})
    return {"pages": pages, "model": "readanydoc",
            "usage_info": {"pages_processed": len(pages), "doc_size_bytes": len(data)}}


@app.post("/v1/ocr", dependencies=[Depends(check_key)])
async def ocr(body: dict) -> dict:
    if body.get("bbox_annotation_format") or body.get("document_annotation_format"):
        raise HTTPException(400, "Annotations are not supported here: ReadAnyDoc's own extract() fills a schema")
    document = body.get("document")
    data, name = document_bytes(document if isinstance(document, dict) else {})
    wanted = page_numbers(body.get("pages"))
    drop_old()
    # Apps give up after some minutes and ask again. The second request waits for the first reading instead of paying
    # for another.
    key = (hashlib.sha256(data).digest(), Path(name).suffix.lower(), tuple(wanted or ()))
    if key not in readings:
        readings[key] = (time.time(), asyncio.create_task(asyncio.to_thread(read, data, name, wanted)))
    task = readings[key][1]
    try:
        answer = await asyncio.shield(task)
    except Exception:
        if task.done():
            readings.pop(key, None)  # a failed reading can be tried again
        raise
    if body.get("include_blocks"):
        return answer
    return {**answer, "pages": [{k: v for k, v in page.items() if k != "blocks"} for page in answer["pages"]]}


if __name__ == "__main__":
    if not KEY:
        raise SystemExit("Set ADAPTER_KEY, and use the same value as the Mistral API key in your app.")
    uvicorn.run(app, host=os.environ.get("HOST", "127.0.0.1"), port=int(os.environ.get("PORT", "8006")))
