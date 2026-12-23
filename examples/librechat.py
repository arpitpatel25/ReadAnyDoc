"""Use ReadAnyDoc as LibreChat's OCR service (strategy: azure_mistral_ocr with your own baseURL).

    pip install "readanydoc[engine]" fastapi uvicorn
    export ANTHROPIC_API_KEY=sk-ant-...     # pages go to Claude on your own key by default
    export ADAPTER_KEY=choose-a-secret
    python examples/librechat.py            # http://127.0.0.1:8002

LibreChat sends each file in one request, POST /v1/ocr, in Mistral's OCR format. This answers it with one Markdown
text per page. The librechat.yaml settings are in docs/guides/integrations.md.
"""

import base64
import binascii
import hmac
import logging
import mimetypes
import os

import uvicorn
from fastapi import FastAPI, Header, HTTPException
from starlette.concurrency import run_in_threadpool

import readanydoc
from readanydoc.intake.errors import IntakeError

log = logging.getLogger("uvicorn.error")
KEY = os.environ.get("ADAPTER_KEY", "")
app = FastAPI()


def read_data_url(document: dict) -> tuple[bytes, str]:
    """The file and its type. Only data: URLs: fetching an address a caller names would be unsafe."""
    url = document.get("document_url") or document.get("image_url") or ""
    head, _, body = url.partition(",")
    if not (head.startswith("data:") and head.endswith(";base64")):
        raise HTTPException(400, "Send the file as a base64 data URL (LibreChat strategy: azure_mistral_ocr)")
    try:
        return base64.b64decode(body, validate=True), head[len("data:"):].split(";")[0]
    except binascii.Error as e:
        raise HTTPException(400, "The file is not valid base64") from e


def ocr(data: bytes, mime: str) -> dict:
    name = "upload" + (mimetypes.guess_extension(mime) or "")
    try:
        result = readanydoc.parse(data, filename=name)
    except IntakeError as e:  # unreadable, encrypted or unknown file type
        raise HTTPException(415, str(e)) from e
    for warning in result.warnings:
        log.warning("%s: %s", name, warning)
    texts: dict[int, list[str]] = {}
    for block in result.blocks:
        if block.content.strip():
            texts.setdefault(block.bbox.page if block.bbox else 1, []).append(block.content)
    if not texts:  # for example a scan when no model key is set
        raise HTTPException(422, "No text could be read. " + " ".join(result.warnings[-2:]))
    # LibreChat numbers pages by position, so a page with no text keeps its place.
    pages = [{"index": n - 1, "markdown": "\n\n".join(texts.get(n, [])), "images": []}
             for n in range(1, max(texts) + 1)]
    return {"pages": pages, "model": "readanydoc",
            "usage_info": {"pages_processed": len(pages), "doc_size_bytes": len(data)}}


@app.post("/v1/ocr")
async def endpoint(body: dict, authorization: str = Header("")) -> dict:
    if not hmac.compare_digest(authorization.encode(), f"Bearer {KEY}".encode()):
        raise HTTPException(401, "Wrong or missing API key")
    document = body.get("document")
    data, mime = read_data_url(document if isinstance(document, dict) else {})
    return await run_in_threadpool(ocr, data, mime)


if __name__ == "__main__":
    if not KEY:
        raise SystemExit("Set ADAPTER_KEY, and use the same value as ocr.apiKey in LibreChat.")
    uvicorn.run(app, host=os.environ.get("HOST", "127.0.0.1"), port=int(os.environ.get("PORT", "8002")))
