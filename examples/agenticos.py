"""Use ReadAnyDoc as a Markdown server in AgenticOS (a "Document parser" connection).

    pip install "readanydoc[engine]" fastapi uvicorn python-multipart
    export ANTHROPIC_API_KEY=sk-ant-...     # pages go to Claude on your own key by default
    export ADAPTER_KEY=choose-a-secret
    python examples/agenticos.py            # http://127.0.0.1:8005

Then give AgenticOS http://127.0.0.1:8005 as the address of a Document parser connection of the Markdown style, and
ADAPTER_KEY as its key. Any other app that speaks the same small contract works too: POST /parse with the file, and
{"pages": [{"number": 1, "markdown": "..."}]} back.
"""

import hashlib
import hmac
import json
import logging
import os
from collections import OrderedDict
from concurrent.futures import Future, ThreadPoolExecutor
from pathlib import Path

import pypdfium2
import uvicorn
from fastapi import Depends, FastAPI, Form, Header, HTTPException, UploadFile
from starlette.concurrency import run_in_threadpool

import readanydoc
from readanydoc.intake.errors import IntakeError

log = logging.getLogger("uvicorn.error")
KEY = os.environ.get("ADAPTER_KEY", "")
KEPT = 50  # readings to remember
readings: OrderedDict[str, Future] = OrderedDict()
workers = ThreadPoolExecutor(max_workers=2)
app = FastAPI()


def check_key(authorization: str = Header("")) -> None:
    if not hmac.compare_digest(authorization.encode(), f"Bearer {KEY}".encode()):
        raise HTTPException(401, "Wrong or missing API key")


def first_pages(data: bytes, limit: int) -> list[int] | None:
    """The pages to read when a PDF has more than the limit, so pages the app would drop are not paid for."""
    if not data.lstrip().startswith(b"%PDF"):
        return None
    try:
        with pypdfium2.PdfDocument(data) as pdf:
            return list(range(1, limit + 1)) if len(pdf) > limit else None
    except pypdfium2.PdfiumError:  # damaged or encrypted: the parser says which
        return None


def read(data: bytes, filename: str, limit: int) -> list[dict]:
    result = readanydoc.parse(data, filename=filename, pages=first_pages(data, limit))
    for warning in result.warnings:
        log.warning("%s: %s", filename, warning)
    pages: dict[int, list[str]] = {}
    for block in result.blocks:
        if block.content:
            pages.setdefault(block.bbox.page if block.bbox else 1, []).append(block.content)
    if not pages:  # for example a scan when no model key is set
        raise IntakeError("No text could be read. " + " ".join(result.warnings[-2:]))
    return [{"number": number, "markdown": "\n\n".join(parts)} for number, parts in sorted(pages.items())]


@app.post("/parse", dependencies=[Depends(check_key)])
async def parse(file: UploadFile, options: str = Form("{}")) -> dict:
    data, name = await file.read(), Path(file.filename or "").name
    try:
        limit = max(1, int(json.loads(options).get("max_pages") or 1000))
    except (ValueError, TypeError, AttributeError):
        raise HTTPException(422, "options is not valid")
    # The app sends a file again when it waited too long. It then gets the reading already under way, not a second bill.
    known = hashlib.sha256(f"{name} {limit} ".encode() + data).hexdigest()
    if known not in readings:
        readings[known] = workers.submit(read, data, name, limit)
        while len(readings) > KEPT:
            readings.popitem(last=False)
    try:
        return {"pages": await run_in_threadpool(readings[known].result)}
    except IntakeError as e:  # unreadable, encrypted, unknown file type or no text
        readings.pop(known, None)
        log.warning("%s: %s", name, e)
        raise HTTPException(422, str(e))
    except Exception:  # an outage: the app tries again later
        readings.pop(known, None)
        raise


@app.get("/health", dependencies=[Depends(check_key)])
async def health() -> dict:
    return {"name": "ReadAnyDoc", "version": readanydoc.__version__}


if __name__ == "__main__":
    if not KEY:
        raise SystemExit("Set ADAPTER_KEY, and use the same value as the key of the connection in AgenticOS.")
    uvicorn.run(app, host=os.environ.get("HOST", "127.0.0.1"), port=int(os.environ.get("PORT", "8005")))
