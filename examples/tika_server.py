"""Use ReadAnyDoc in apps that call an Apache Tika server (Open WebUI, OpenArchiver, DeepTutor, tika-python, others).

    pip install "readanydoc[engine]" fastapi uvicorn
    export ANTHROPIC_API_KEY=sk-ant-...     # pages go to Claude on your own key by default
    export ADAPTER_KEY=choose-a-secret
    python examples/tika_server.py          # http://127.0.0.1:9998

Tika has no API key, so the key goes in the address: give the app http://127.0.0.1:9998/key/choose-a-secret as its Tika
server. An app that can send Basic or Bearer credentials can use those with the plain address instead.

This answers like Tika 4: PUT /tika (Markdown, or plain text or HTML when Accept asks for it), /tika/{text,html,md},
/tika/json/{text,html,md}, /rmeta/{text,html,md}, /meta and GET /version. For apps written for Tika 2 or 3, set
TIKA_API=3: /tika is then plain text unless asked otherwise, and /tika/text is JSON.

It reads PDFs, images and Office files, not Tika's thousand file types, and every file sent is a paid read, so point only
document apps here. /meta reads nothing and returns only the file type. Files attached inside a file are not opened.
"""

import base64
import hmac
import html
import logging
import mimetypes
import os
import re
from email.message import Message
from pathlib import Path
from urllib.parse import unquote

import uvicorn
from fastapi import Depends, FastAPI, HTTPException, Request
from fastapi.responses import JSONResponse, PlainTextResponse, Response
from starlette.concurrency import run_in_threadpool

import readanydoc
from readanydoc.intake.errors import IntakeError

log = logging.getLogger("uvicorn.error")
KEY = os.environ.get("ADAPTER_KEY", "")
API = os.environ.get("TIKA_API", "4")
MEDIA = {"text": "text/plain", "html": "text/html", "md": "text/markdown"}
app = FastAPI()


@app.middleware("http")
async def key_in_path(request: Request, call_next):
    """/key/SECRET/tika is /tika with that key. The path is rewritten, so the key stays out of the log."""
    if m := re.fullmatch(r"/key/([^/]+)(/.*)", request.scope["path"]):
        request.scope["path"], request.scope["raw_path"] = m[2], m[2].encode()
        others = [(k, v) for k, v in request.scope["headers"] if k != b"authorization"]
        request.scope["headers"] = [*others, (b"authorization", b"Bearer " + m[1].encode())]
    return await call_next(request)


def check_key(request: Request) -> None:
    scheme, _, sent = request.headers.get("authorization", "").partition(" ")
    if scheme.lower() == "basic":
        try:
            sent = base64.b64decode(sent).decode().partition(":")[2]
        except ValueError:
            sent = ""
    if not KEY or not hmac.compare_digest(sent.encode(), KEY.encode()):
        raise HTTPException(401, "Key missing or wrong: put /key/ADAPTER_KEY in the Tika address")


def name_and_type(request: Request) -> tuple[str, str]:
    """The file's name from Content-Disposition; without one, a name that fits its Content-Type."""
    message = Message()
    message["Content-Disposition"] = request.headers.get("content-disposition", "")
    name = Path(unquote(message.get_filename() or "")).name
    name = re.sub(r"^b'(.*)'$", r"\1", name)  # tika-python sends b'report.pdf'
    sent = request.headers.get("content-type", "").partition(";")[0].strip().lower()
    generic = sent in ("", "application/octet-stream", "application/x-www-form-urlencoded")
    if not name:
        name = "document" + ("" if generic else mimetypes.guess_extension(sent) or "")
    return name, (mimetypes.guess_type(name)[0] or "application/octet-stream") if generic else sent


def plain(block: readanydoc.Block) -> str:
    """A block without markup: one line per table row with tabs between cells."""
    text = block.content.strip()
    if block.type == "Table" and "<table" in text:
        rows = re.findall(r"(?is)<tr\b.*?</tr>", text)
        cells = [re.findall(r"(?is)<t[dh]\b[^>]*>(.*?)</t[dh]>", row) for row in rows]
        return "\n".join("\t".join(" ".join(html.unescape(re.sub(r"<[^>]+>", " ", c)).split()) for c in row)
                         for row in cells)
    return re.sub(r"^#+\s+", "", text) if block.type in ("Title", "Section Header") else text


def as_html(block: readanydoc.Block) -> str:
    if block.type == "Table" and "<table" in block.content:
        return block.content
    tag = {"Title": "h1", "Section Header": "h2"}.get(block.type, "p")
    return f"<{tag}>{html.escape(plain(block))}</{tag}>"


def read(data: bytes, filename: str, kind: str) -> str:
    """The file as ``kind`` (text, html or md). No failure is a 422: some apps store the body of Tika's 422 as text."""
    try:
        result = readanydoc.parse(data, filename=filename)
    except IntakeError as e:  # unreadable, encrypted or unknown file type
        raise HTTPException(415, str(e))
    for warning in result.warnings:
        log.warning("%s: %s", filename, warning)
    if not result.markdown.strip():  # for example a scan when no model key is set
        raise HTTPException(502, "No text could be read. " + " ".join(result.warnings[-2:]))
    if kind == "md":
        return result.markdown
    blocks = [b for b in result.blocks if b.content.strip()]
    if kind == "text":
        return "\n\n".join(plain(b) for b in blocks) + "\n"
    return "<html><body>\n" + "\n".join(as_html(b) for b in blocks) + "\n</body></html>"


async def answer(request: Request, kind: str, as_json: bool, in_list: bool = False) -> Response:
    data = await request.body()
    if not data:
        raise HTTPException(400, "Send the file as the request body")
    name, media = name_and_type(request)
    content = await run_in_threadpool(read, data, name, kind)
    if not as_json:
        return Response(content, media_type=f"{MEDIA[kind]}; charset=utf-8")
    # Tika 3 and Tika 4 name the content differently; both names are given
    found = {"Content-Type": media, "resourceName": name, "X-TIKA:content": content, "tk:content": content}
    return JSONResponse([found] if in_list else found)


@app.put("/tika", dependencies=[Depends(check_key)])
async def tika(request: Request) -> Response:
    accept = request.headers.get("accept", "")
    default = "md" if API == "4" else "text"
    kind = "html" if "text/html" in accept else "text" if "text/plain" in accept else default
    return await answer(request, kind, "json" in accept)


@app.put("/tika/json/{kind}", dependencies=[Depends(check_key)])
async def tika_json(request: Request, kind: str) -> Response:
    return await answer(request, known(kind), True)


@app.put("/tika/{kind}", dependencies=[Depends(check_key)])
async def tika_kind(request: Request, kind: str) -> Response:
    return await answer(request, known(kind), API != "4" or "json" in request.headers.get("accept", ""))


@app.put("/rmeta", dependencies=[Depends(check_key)])
@app.put("/rmeta/{kind}", dependencies=[Depends(check_key)])
async def rmeta(request: Request, kind: str = "html") -> Response:
    return await answer(request, known(kind), True, in_list=True)


@app.put("/meta", dependencies=[Depends(check_key)])
async def meta(request: Request) -> dict:
    name, media = name_and_type(request)
    return {"Content-Type": media, "resourceName": name}


def known(kind: str) -> str:
    kind = {"xml": "html", "body": "text", "main": "text"}.get(kind, kind)
    if kind not in MEDIA:
        raise HTTPException(404, f"No output called {kind}: use text, html or md")
    return kind


@app.get("/version", dependencies=[Depends(check_key)])
async def version() -> PlainTextResponse:
    """Apps read the number to choose which Tika requests to send."""
    return PlainTextResponse(f"Apache Tika {API}.0.0 (ReadAnyDoc adapter)")


@app.get("/tika")
async def hello() -> PlainTextResponse:
    return PlainTextResponse("This is a ReadAnyDoc server that answers Tika requests. Please PUT\n")


if __name__ == "__main__":
    if not KEY:
        raise SystemExit("Set ADAPTER_KEY, and add /key/ADAPTER_KEY to the Tika address in your app.")
    if API not in ("3", "4"):
        raise SystemExit("TIKA_API is 3 or 4")
    uvicorn.run(app, host=os.environ.get("HOST", "127.0.0.1"), port=int(os.environ.get("PORT", "9998")))
