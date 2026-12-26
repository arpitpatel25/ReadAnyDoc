"""Use ReadAnyDoc as Open WebUI's document parser (Content Extraction Engine: External).

    pip install "readanydoc[engine]" fastapi uvicorn
    export ANTHROPIC_API_KEY=sk-ant-...     # pages go to Claude on your own key by default
    export ADAPTER_KEY=choose-a-secret
    python examples/open_webui.py           # http://127.0.0.1:8001

Then in Open WebUI, Settings > Documents: engine "External", Document Loader URL http://127.0.0.1:8001 and
ADAPTER_KEY as the API key. Every page comes back as one document with its page number, counted from 0 as Open WebUI
expects, so a citation opens the PDF on the right page.
"""

import hmac
import logging
import os
from pathlib import Path
from urllib.parse import unquote

import uvicorn
from fastapi import FastAPI, HTTPException, Request
from starlette.concurrency import run_in_threadpool

import readanydoc
from readanydoc.intake.errors import IntakeError

log = logging.getLogger("uvicorn.error")
KEY = os.environ.get("ADAPTER_KEY", "")
app = FastAPI()


def parse(data: bytes, filename: str) -> list[dict]:
    try:
        result = readanydoc.parse(data, filename=filename)
    except IntakeError as e:  # unreadable, encrypted or unknown file type
        raise HTTPException(415, str(e)) from e
    for warning in result.warnings:
        log.warning("%s: %s", filename, warning)
    pages: dict[int, list[str]] = {}
    for block in result.blocks:
        if block.content.strip():
            pages.setdefault(block.bbox.page if block.bbox else 1, []).append(block.content)
    if not pages:  # for example a scan when no model key is set
        raise HTTPException(422, "No text could be read. " + " ".join(result.warnings[-2:]))
    return [{"page_content": "\n\n".join(texts), "metadata": {"source": filename, "page": page - 1}}
            for page, texts in sorted(pages.items())]


@app.put("/process")
async def process(request: Request) -> list[dict]:
    sent = request.headers.get("authorization", "")
    if not hmac.compare_digest(sent.encode(), f"Bearer {KEY}".encode()):
        raise HTTPException(401, "Wrong or missing API key")
    filename = Path(unquote(request.headers.get("x-filename", ""))).name
    return await run_in_threadpool(parse, await request.body(), filename)


if __name__ == "__main__":
    if not KEY:
        raise SystemExit("Set ADAPTER_KEY; Open WebUI needs an API key to use the External engine.")
    uvicorn.run(app, host=os.environ.get("HOST", "127.0.0.1"), port=int(os.environ.get("PORT", "8001")))
