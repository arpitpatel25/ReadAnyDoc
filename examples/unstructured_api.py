"""Use ReadAnyDoc in apps that can call an Unstructured server (Flowise, LangChain, others).

    pip install "readanydoc[engine]" fastapi uvicorn python-multipart
    export ANTHROPIC_API_KEY=sk-ant-...     # pages go to Claude on your own key by default
    export ADAPTER_KEY=choose-a-secret
    python examples/unstructured_api.py     # http://127.0.0.1:8005

Then give the app http://127.0.0.1:8005/general/v0/general as its Unstructured API address and ADAPTER_KEY as the API
key. If the app has no field for a key, put it in the address: http://127.0.0.1:8005/key/choose-a-secret/general/v0/general

This answers POST /general/v0/general with Unstructured's list of elements: type, text, page number, the HTML of a
table and, when asked for, the place on the page. Chunking (basic, by_title, by_page) is done here in a simpler way than
Unstructured's: chunk edges differ. The strategy and OCR settings are ignored: every page is read the same way. Images
are not returned, and CSV output is refused.
"""

import hashlib
import hmac
import html
import logging
import mimetypes
import os
import re
from pathlib import Path

import uvicorn
from fastapi import Depends, FastAPI, Form, Header, HTTPException, Request, UploadFile
from starlette.concurrency import run_in_threadpool

import readanydoc
from readanydoc.intake.errors import IntakeError

log = logging.getLogger("uvicorn.error")
KEY = os.environ.get("ADAPTER_KEY", "")
TYPES = {"Title": "Title", "Section Header": "Title", "List Item": "ListItem", "Table": "Table", "Figure": "Image",
         "Header": "Header", "Footer": "Footer", "Page Number": "PageNumber", "Key Value": "FormKeysValues",
         "Text": "NarrativeText"}
app = FastAPI(docs_url="/general/docs")  # Unstructured's client asks for this page when it splits a PDF


@app.middleware("http")
async def key_in_path(request: Request, call_next):
    """/key/SECRET/general/... is /general/... with that key. The path is rewritten, so the key stays out of the log."""
    if m := re.fullmatch(r"/key/([^/]+)(/.*)", request.scope["path"]):
        request.scope["path"], request.scope["raw_path"] = m[2], m[2].encode()
        others = [(k, v) for k, v in request.scope["headers"] if k != b"unstructured-api-key"]
        request.scope["headers"] = [*others, (b"unstructured-api-key", m[1].encode())]
    return await call_next(request)


def check_key(unstructured_api_key: str = Header("")) -> None:
    if not KEY or not hmac.compare_digest(unstructured_api_key.encode(), KEY.encode()):
        raise HTTPException(401, "API key is missing or wrong: send ADAPTER_KEY in unstructured-api-key")


def element(kind: str, text: str, metadata: dict, place: int) -> dict:
    """``place`` keeps the ids of equal lines apart."""
    name = f"{metadata['filename']}|{metadata.get('page_number')}|{place}|{text}"
    return {"type": kind, "element_id": hashlib.sha256(name.encode()).hexdigest()[:32], "text": text,
            "metadata": metadata}


def elements(blocks: list[readanydoc.Block], shared: dict, first_page: int, coordinates: bool) -> list[dict]:
    found = []
    for block in blocks:
        if not (text := block.content.strip()):
            continue
        kind, metadata = TYPES.get(block.type, "UncategorizedText"), dict(shared)
        if box := block.bbox:
            metadata["page_number"] = first_page + box.page - 1
            if coordinates:  # the page counts as 1000 by 1000
                left, top, right, bottom = (round(1000 * v, 1) for v in (
                    box.left, box.top, box.left + box.width, box.top + box.height))
                metadata["coordinates"] = {"points": [[left, top], [left, bottom], [right, bottom], [right, top]],
                                           "system": "PixelSpace", "layout_width": 1000, "layout_height": 1000}
        if kind == "Table" and "<table" in text:
            metadata["text_as_html"] = text
            text = " ".join(html.unescape(re.sub(r"<[^>]+>", " ", text)).split())
        elif kind == "Title":
            text = re.sub(r"^#+\s+", "", text)
        elif kind == "ListItem":
            text = re.sub(r"^([-*\u2022]|\d+[.)])\s+", "", text)
        found.append(element(kind, text, metadata, len(found)))
    return found


def pieces(text: str, limit: int) -> list[str]:
    """``text`` in parts of at most ``limit`` characters, cut at spaces where there are any."""
    parts = []
    while len(text) > limit:
        cut = text.rfind(" ", 1, limit + 1)
        cut = cut if cut > 0 else limit
        parts.append(text[:cut].rstrip())
        text = text[cut:].lstrip()
    return [*parts, text] if text else parts


def chunked(found: list[dict], how: str, limit: int, combine: int) -> list[dict]:
    """Neighbouring elements joined up to ``limit`` characters. A table is a chunk of its own. by_title starts a new
    chunk at a heading, unless the one before it is shorter than ``combine``; by_page starts one on every page."""
    chunks, held = [], []

    def close() -> None:
        if held:
            chunks.append(element("CompositeElement", "\n\n".join(e["text"] for e in held),
                                  held[0]["metadata"], len(chunks)))
            held.clear()

    for e in found:
        if e["type"] in ("Header", "Footer", "PageNumber"):
            continue
        if e["type"] == "Table":
            close()
            parts = pieces(e["text"], limit)
            kind = "Table" if len(parts) == 1 else "TableChunk"
            metadata = e["metadata"] if len(parts) == 1 else {
                k: v for k, v in e["metadata"].items() if k != "text_as_html"}
            chunks += [element(kind, part, metadata, len(chunks) + i) for i, part in enumerate(parts)]
            continue
        size = sum(len(h["text"]) + 2 for h in held)
        new_page = how == "by_page" and held and held[0]["metadata"].get("page_number") != e["metadata"].get("page_number")
        new_section = how == "by_title" and e["type"] == "Title" and size >= combine
        if new_page or new_section or size + len(e["text"]) > limit:
            close()
        for part in pieces(e["text"], limit):
            if len(part) < len(e["text"]):
                close()
            held.append({**e, "text": part})
    close()
    return chunks


def read(data: bytes, filename: str, first_page: int, coordinates: bool) -> list[dict]:
    try:
        result = readanydoc.parse(data, filename=filename)
    except IntakeError as e:  # unreadable, encrypted or unknown file type
        raise HTTPException(422, str(e))
    for warning in result.warnings:
        log.warning("%s: %s", filename, warning)
    if not result.markdown.strip():  # for example a scan when no model key is set
        raise HTTPException(422, "No text could be read. " + " ".join(result.warnings[-2:]))
    shared = {"filename": filename, "filetype": mimetypes.guess_type(filename)[0] or "application/octet-stream"}
    return elements(result.blocks, shared, first_page, coordinates)


@app.post("/general/{version}/general", dependencies=[Depends(check_key)])
async def general(files: list[UploadFile], version: str, chunking_strategy: str = Form(""),
                  max_characters: int = Form(500), combine_under_n_chars: int | None = Form(None),
                  coordinates: bool = Form(False), starting_page_number: int = Form(1),
                  output_format: str = Form("application/json")) -> list[dict]:
    if len(files) != 1:
        raise HTTPException(400, "Send one file")
    if output_format != "application/json":
        raise HTTPException(400, "Only application/json is answered here")
    if chunking_strategy not in ("", "none", "basic", "by_title", "by_page"):
        raise HTTPException(400, f"chunking_strategy {chunking_strategy} is not supported here")
    if max_characters < 1:
        raise HTTPException(400, "max_characters must be at least 1")
    name = Path(files[0].filename or "document").name
    found = await run_in_threadpool(read, await files[0].read(), name, starting_page_number, coordinates)
    if chunking_strategy in ("", "none"):
        return found
    combine = max_characters if combine_under_n_chars is None else combine_under_n_chars
    return chunked(found, chunking_strategy, max_characters, combine)


@app.get("/healthcheck")
async def healthcheck() -> dict:
    return {"healthcheck": "HEALTHCHECK STATUS: EVERYTHING OK!"}


if __name__ == "__main__":
    if not KEY:
        raise SystemExit("Set ADAPTER_KEY, and use the same value as the Unstructured API key in your app.")
    uvicorn.run(app, host=os.environ.get("HOST", "127.0.0.1"), port=int(os.environ.get("PORT", "8005")))
