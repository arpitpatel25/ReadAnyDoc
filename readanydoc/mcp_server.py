"""ReadAnyDoc as an MCP server: ``readanydoc mcp`` (stdio).

Gives Claude Desktop, Claude Code, Cursor and other MCP clients two tools on files:

    parse_document   the document as Markdown (tables as HTML), with page count, warnings and cost
    extract_fields   values for a JSON Schema, each with citations back to the page

Install with ``pip install "readanydoc[engine,mcp]"``. The server reads ``ANTHROPIC_API_KEY`` (or
``OPENAI_API_KEY``) from its environment, as the library does. Files are read from the local disk, or an https URL
is downloaded to a temporary file first (private addresses refused, size limit as the server's upload limit).
"""

from __future__ import annotations

import contextlib
import json
import tempfile
from pathlib import Path
from typing import Any, Iterator, Optional
from urllib.parse import unquote, urljoin, urlparse

import httpx

INSTRUCTIONS = (
    "ReadAnyDoc reads PDFs, scans, photos and Office files. Use parse_document to get a document's text, tables "
    "and layout as Markdown. Use extract_fields with a JSON Schema to get typed values; every value comes with "
    "citations (the text and page box it was read from). Paths must be files on this computer, or https:// links "
    "(downloaded first). Confidence is "
    "'high' or 'low'; check warnings before trusting a result. To test ReadAnyDoc against other systems (Reducto, "
    "a plain model call) on public test sets or the user's own documents: list_test_sets, then run_test with "
    "confirm=false to see the plan and its rough cost, and confirm=true only after the user agrees to the cost."
)


def _path(path: str) -> str:
    p = Path(path).expanduser()
    if not p.is_file():
        raise ValueError(f"no such file: {p}")
    return str(p.resolve())


_REDIRECTS = (301, 302, 303, 307, 308)
_MAX_REDIRECTS = 5


def _check_host(url: str, settings: Any, is_private: Any) -> None:
    host = urlparse(url).hostname
    if not host:
        raise ValueError(f"invalid URL: {url}")
    if settings.block_private_urls and is_private(host):
        raise ValueError("URLs that resolve to private addresses are not allowed "
                         "(READANYDOC_BLOCK_PRIVATE_URLS)")


def _resolve_redirects(url: str, settings: Any, is_private: Any) -> str:
    """Follow redirects by hand so every hop's host gets the private-address check; returns the final URL."""
    _check_host(url, settings, is_private)
    for _ in range(_MAX_REDIRECTS + 1):
        with httpx.stream("GET", url, follow_redirects=False, timeout=settings.download_timeout) as r:
            location = r.headers.get("location")
            if r.status_code not in _REDIRECTS or not location:
                return url
        url = urljoin(url, location)
        if not url.lower().startswith("https://"):
            raise ValueError("download failed: redirected to a non-https URL")
        _check_host(url, settings, is_private)
    raise ValueError("download failed: too many redirects")


def _download(url: str, folder: Path) -> str:
    """Download an https URL into ``folder`` with the server's checks: private and loopback addresses refused
    for the link and every redirect target (READANYDOC_BLOCK_PRIVATE_URLS), the download timeout, and the upload
    size limit (READANYDOC_MAX_UPLOAD_MB)."""
    from .api.config import ServerSettings
    from .api.inputs import _is_private
    settings = ServerSettings()
    final = _resolve_redirects(url, settings, _is_private)
    target = folder / (Path(unquote(urlparse(url).path)).name or "download")
    size = 0
    try:
        with httpx.stream("GET", final, follow_redirects=False, timeout=settings.download_timeout) as r:
            if r.status_code >= 400:
                raise ValueError(f"download failed: HTTP {r.status_code}")
            with open(target, "wb") as fh:
                for chunk in r.iter_bytes(1 << 20):
                    size += len(chunk)
                    if size > settings.max_upload_bytes:
                        raise ValueError(f"download is larger than the {settings.max_upload_bytes} byte limit "
                                         "(READANYDOC_MAX_UPLOAD_MB)")
                    fh.write(chunk)
    except httpx.HTTPError as e:
        raise ValueError(f"download failed: {e.__class__.__name__}") from e
    return str(target)


@contextlib.contextmanager
def _source(path: str) -> Iterator[str]:
    """The local file for a path or an https URL. A URL is downloaded to a temporary folder that is deleted on exit."""
    if not path.lower().startswith("https://"):
        yield _path(path)
        return
    with tempfile.TemporaryDirectory(prefix="readanydoc-") as folder:
        yield _download(path, Path(folder))


def parse_document(path: str, mode: str = "engine", pages: Optional[list[int]] = None,
                   read_figures: bool = False) -> dict[str, Any]:
    """Parse a local document (PDF, image, DOCX, XLSX, PPTX ...) into Markdown.

    path: file on this computer, or an https:// URL (downloaded first, private addresses refused). mode: "engine" (default, most accurate) or "model-only" (one model read per
    page, faster). pages: 1-based page numbers to read; all pages when omitted. read_figures: true to read every
    figure in full (the arrows of a flowchart, the values of a chart) with one more model call per figure; by
    default a figure gets a one-line note.
    """
    import readanydoc
    with _source(path) as local:
        res = readanydoc.parse(local, mode=mode, pages=pages, read_figures=read_figures)
    return {"markdown": res.markdown, "pages": res.pages, "warnings": res.warnings,
            "cost_usd": res.usage.cost_usd, "seconds": res.usage.seconds}


def extract_fields(path: str, schema: dict[str, Any], instructions: Optional[str] = None,
                   array_extract: bool = False, mode: str = "engine", review: bool = True,
                   alternatives: bool = False, part_tokens: Optional[int] = None,
                   parse_first: bool = True, fill_required: Any = "choices",
                   read_figures: bool = False) -> dict[str, Any]:
    """Extract structured values from a document (local file or https URL) into a JSON Schema, with citations.

    schema: a JSON Schema object (type "object" with properties). instructions: optional guidance for the
    extraction. array_extract: true for long lists or tables that span many pages. review: also list values to
    check (found by code, no extra cost). alternatives: also return other values the document gives for a field
    (a special term or an amendment that changes a price). part_tokens: largest document part per call, in tokens
    (default 30,000). parse_first: false to skip parsing (the model reads the file itself: about half the cost and
    faster, less accurate, fewer citations). fill_required: which required fields always get a value: "choices"
    (default, yes/no and enum fields), true (numbers and text too: the model may guess, each guess is flagged in
    to_check as filled_because_required), a list of field paths, or false (nothing forced). read_figures: true
    when the values are in figures (flowchart arrows, chart values): each figure is read in full first, one more
    model call per figure.
    """
    import readanydoc
    if isinstance(schema, str):
        schema = json.loads(schema)
    with _source(path) as local:
        res = readanydoc.extract(local, schema, instructions=instructions, array_extract=array_extract, mode=mode,
                                 review=review, alternatives=alternatives, part_tokens=part_tokens, parse=parse_first,
                                 fill_required=fill_required, read_figures=read_figures)
    data = res.data.model_dump() if hasattr(res.data, "model_dump") else res.data
    cites = {k: [c.model_dump(exclude_none=True) for c in v] for k, v in res.citations.items()}
    return {"data": data, "citations": cites, "warnings": res.warnings,
            **({"to_check": res.review} if review else {}),  # values not printed as returned, ambiguous dates, ...
            **({"alternatives": res.alternatives} if alternatives else {}),
            "cost_usd": res.usage.cost_usd, "seconds": res.usage.seconds}


def list_test_sets() -> dict[str, Any]:
    """The public test sets (invoices, receipts, financial reports, contracts, research papers, resumes, result
    tables, long reports), with what each tests, its size and its licence, and the systems that can be compared."""
    from . import bench
    return {"sets": bench.sets(), "systems": bench.systems.NAMES,
            "keys": "each system uses the user's own key: ANTHROPIC_API_KEY, REDUCTO_API_KEY"}


def run_test(set_id: Optional[str] = None, systems: Optional[list[str]] = None, limit: Optional[int] = None,
             folder: Optional[str] = None, schema_path: Optional[str] = None, answers_folder: Optional[str] = None,
             budget_usd: Optional[float] = None, confirm: bool = False, out: Optional[str] = None) -> dict[str, Any]:
    """Compare systems on a public test set (set_id) or on the user's own documents (folder + schema_path, and
    answers_folder with <file stem>.json answer keys if they have them). Scored by code against the answer key.

    With confirm=false (the default) nothing is spent: it returns the plan (documents, pages, rough cost per
    system, systems that cannot run and why). Ask the user, then call again with confirm=true to run it. Returns
    the scores per system and the path of an HTML report with a citation viewer for every document."""
    from . import bench
    plan = bench.prepare(set_id, systems, limit, out, folder=folder, schema=schema_path, answers=answers_folder)
    head = {"title": plan["title"], "estimate": plan["estimate"], "cannot_run": plan["not_ready"],
            "licence": (plan["info"] or {}).get("licence"), "results_folder": plan["out"]}
    if not confirm:
        return {**head, "status": "not run: show the user the rough cost and call again with confirm=true"}
    summary = bench.run_prepared(plan, budget_usd=budget_usd)
    return {**head, "status": "done", "summary": summary["systems"], "report": summary["report"],
            "stopped_by_budget": summary.get("stopped_by_budget")}


def build_server():
    try:
        from mcp.server.mcpserver import MCPServer
    except ImportError as e:
        raise SystemExit('The MCP server needs the mcp extra: pip install "readanydoc[engine,mcp]"') from e
    import readanydoc
    server = MCPServer(name="readanydoc", title="ReadAnyDoc", instructions=INSTRUCTIONS,
                       website_url="https://readanydoc.com/", version=readanydoc.__version__)
    server.tool()(parse_document)
    server.tool()(extract_fields)
    server.tool()(list_test_sets)
    server.tool()(run_test)
    return server


def main() -> None:
    build_server().run("stdio")
