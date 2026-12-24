"""Use ReadAnyDoc in apps that can call a Docling server (Papra, DeepTutor, RAGFlow).

    pip install "readanydoc[engine]" fastapi uvicorn python-multipart
    export ANTHROPIC_API_KEY=sk-ant-...     # pages go to Claude on your own key by default
    export ADAPTER_KEY=choose-a-secret
    python examples/docling_serve.py        # http://127.0.0.1:5001

Then give the app http://127.0.0.1:5001 as its Docling address and ADAPTER_KEY as the Docling API key.

This answers two docling-serve requests with Markdown: POST /v1/convert/file (Papra, DeepTutor) and POST
/v1/convert/source (RAGFlow). Apps that need Docling's JSON document or its async jobs will not work with it.
"""

import base64
import hmac
import logging
import os
from pathlib import Path

import uvicorn
from fastapi import Depends, FastAPI, Form, Header, HTTPException, UploadFile
from pydantic import BaseModel
from starlette.concurrency import run_in_threadpool

import readanydoc
from readanydoc.intake.errors import IntakeError

log = logging.getLogger("uvicorn.error")
KEY = os.environ.get("ADAPTER_KEY", "")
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


def convert(data: bytes, filename: str) -> dict:
    try:
        result = readanydoc.parse(data, filename=filename)
    except IntakeError as e:  # unreadable, encrypted or unknown file type
        return failure(filename, str(e))
    for warning in result.warnings:
        log.warning("%s: %s", filename, warning)
    if not result.markdown.strip():  # for example a scan when no model key is set
        return failure(filename, "No text could be read. " + " ".join(result.warnings[-2:]))
    return {"document": {"filename": filename, "md_content": result.markdown}, "status": "success", "errors": [],
            "processing_time": result.usage.seconds}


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
        raise HTTPException(422, "Send one file without do_chunking; this adapter returns only Markdown")
    source = request.sources[0]
    try:
        data = base64.b64decode(source.base64_string, validate=True)
    except ValueError:
        raise HTTPException(422, "base64_string is not valid base64")
    return await run_in_threadpool(convert, data, Path(source.filename).name)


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
