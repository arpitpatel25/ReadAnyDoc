"""Use ReadAnyDoc as FastGPT's custom PDF parser (enhanced PDF parsing).

    pip install "readanydoc[engine]" fastapi uvicorn python-multipart
    export ANTHROPIC_API_KEY=sk-ant-...     # pages go to Claude on your own key by default
    export ADAPTER_KEY=choose-a-secret
    python examples/fastgpt.py              # http://127.0.0.1:8003

Then set these for FastGPT and restart it:

    CUSTOM_PDF_PARSE_URL=http://127.0.0.1:8003/parse
    CUSTOM_PDF_PARSE_KEY=choose-a-secret    # same as ADAPTER_KEY
"""

import hmac
import logging
import os
from pathlib import Path

import uvicorn
from fastapi import FastAPI, Header, HTTPException, UploadFile
from starlette.concurrency import run_in_threadpool

import readanydoc
from readanydoc.intake.errors import IntakeError

log = logging.getLogger("uvicorn.error")
KEY = os.environ.get("ADAPTER_KEY", "")
app = FastAPI()


def convert(data: bytes, filename: str) -> dict:
    try:
        result = readanydoc.parse(data, filename=filename)
    except IntakeError as e:  # unreadable, encrypted or unknown file type
        return failure(filename, str(e))
    for warning in result.warnings:
        log.warning("%s: %s", filename, warning)
    if not result.markdown.strip():  # for example a scan when no model key is set
        return failure(filename, "No text could be read. " + " ".join(result.warnings[-2:]))
    return {"pages": result.pages, "markdown": result.markdown}


def failure(filename: str, reason: str) -> dict:
    """FastGPT raises whatever is in ``error``, so the reason reaches its log and its user."""
    log.warning("%s: %s", filename, reason)
    return {"error": reason}


@app.post("/parse")
async def parse(file: UploadFile, authorization: str = Header("")) -> dict:
    if not hmac.compare_digest(authorization.encode(), f"Bearer {KEY}".encode()):
        raise HTTPException(401, "Wrong or missing API key")
    return await run_in_threadpool(convert, await file.read(), Path(file.filename or "").name)


if __name__ == "__main__":
    if not KEY:
        raise SystemExit("Set ADAPTER_KEY, and use the same value as CUSTOM_PDF_PARSE_KEY in FastGPT.")
    uvicorn.run(app, host=os.environ.get("HOST", "127.0.0.1"), port=int(os.environ.get("PORT", "8003")))
