"""ReadAnyDoc as a LightRAG parser engine: ReadAnyDoc blocks in, LightRAG sidecar blocks out."""

from __future__ import annotations

import asyncio
import json
import os
import re
from pathlib import Path
from typing import Any, Mapping, Optional

from lightrag.parser._markdown import render_heading_line, strip_heading_markdown_prefix
from lightrag.parser.base import ParseContext, ParseResult
from lightrag.parser.external._base import ExternalParserBase
from lightrag.parser.external._common import compute_size_and_hash
from lightrag.sidecar.ir import IRBlock, IRDoc, IRPosition, IRTable
from lightrag.sidecar.placeholders import PLACEHOLDER_TOKEN_RE

RESULT = "result.json"
LEVELS = {"Title": 1, "Section Header": 2}
SKIP = {"Header", "Footer", "Page Number"}  # repeated on every page; noise in a knowledge graph
SCALE = 1000  # positions are written as 0-1000 of the page, from the top left

_TABLE = re.compile(r"\s*<table\b[^>]*>(?P<body>.*)</table>\s*", re.I | re.S)
_THEAD = re.compile(r"<thead\b.*?</thead>", re.I | re.S)
_ROW = re.compile(r"<tr\b[^>]*>(.*?)</tr>", re.I | re.S)
_CELL = re.compile(r"<t[dh]\b([^>]*)>", re.I)
_COLSPAN = re.compile(r"colspan\s*=\s*[\"']?(\d+)", re.I)
_EMPTY_READ = re.compile(r"read: page (\d+): empty read")
_NOT_BY_MODEL = re.compile(r"read: page \d+: (empty read|.*PDF text layer used instead)")


def settings() -> dict[str, str]:
    """What changes the result, so a saved result is reused only for the same settings."""
    found = {"mode": os.getenv("READANYDOC_LIGHTRAG_MODE", ""), "model": os.getenv("READANYDOC_LIGHTRAG_MODEL", "")}
    return {k: v for k, v in found.items() if v}


def unread_pages(warnings: list[str]) -> list[int]:
    """Pages (from 1) that ended up with no text. A blank page can be among them."""
    return sorted({int(m.group(1)) + 1 for w in warnings if (m := _EMPTY_READ.match(w))})


def _table(content: str, key: str) -> Optional[IRTable]:
    m = _TABLE.fullmatch(content)
    if not m or re.search(r"<table\b", m["body"], re.I):  # Markdown, or several tables: keep it as text
        return None
    rows = _ROW.findall(m["body"])
    widths = [sum(int(c.group(1)) if (c := _COLSPAN.search(attrs)) else 1 for attrs in _CELL.findall(row))
              for row in rows]
    head = _THEAD.search(m["body"])
    return IRTable(placeholder_key=key, html=content.strip(), body_override=m["body"], num_rows=len(rows),
                   num_cols=max(widths, default=0), table_header=head.group(0) if head else None)


def to_ir(result: Mapping[str, Any], document_name: str) -> IRDoc:
    """One LightRAG block per heading with everything under it, as LightRAG's own parsers do."""
    found = [b for b in result["blocks"] if b["type"] not in SKIP and b["content"].strip()]
    taken = {m.group(2) for b in found for m in PLACEHOLDER_TOKEN_RE.finditer(b["content"])}
    blocks: list[IRBlock] = []
    above: list[tuple[int, str]] = []
    title = ""
    current: Optional[IRBlock] = None
    for n, b in enumerate(found):
        text, level = b["content"].strip(), LEVELS.get(b["type"], 0)
        if level:
            heading = strip_heading_markdown_prefix(text)
            above = [h for h in above if h[0] < level]
            current = IRBlock(render_heading_line(level, text), heading=heading, level=level,
                              parent_headings=[h for _, h in above])
            blocks.append(current)
            above.append((level, heading))
            title = title or (heading if level == 1 else "")
        else:
            key = f"rad{n}"
            while key in taken:
                key += "x"
            table = _table(text, key) if b["type"] == "Table" else None
            if table:
                text = "{{TBL:%s}}" % key
            if current is None:  # text before the first heading
                current = IRBlock(text, heading="Preface/Uncategorized")
                blocks.append(current)
            else:
                current.content_template += "\n" + text
            if table:
                current.tables.append(table)
        if box := b.get("bbox"):
            edges = (box["left"], box["top"], box["left"] + box["width"], box["top"] + box["height"])
            current.positions.append(IRPosition("bbox", anchor=str(box["page"]),
                                                range=[round(e * SCALE) for e in edges]))
    return IRDoc(document_name=document_name, document_format=Path(document_name).suffix.lstrip(".").lower(),
                 doc_title=title or Path(document_name).stem,
                 split_option={"engine_version": result.get("engine_version", "")}, blocks=blocks,
                 bbox_attributes={"origin": "LEFTTOP", "max": SCALE})


class ReadAnyDocParser(ExternalParserBase):
    """Reads the file with ReadAnyDoc in this process and keeps the result, so re-indexing does not pay again."""

    engine_name = "readanydoc"
    raw_dir_suffix = ".readanydoc_raw"
    force_reparse_env = "LIGHTRAG_FORCE_REPARSE_READANYDOC"

    def is_bundle_valid(self, raw_dir: Path, source_path: Path, *,
                        engine_params: Optional[Mapping[str, Any]] = None) -> bool:
        try:
            saved = json.loads((raw_dir / RESULT).read_text(encoding="utf-8"))
        except (OSError, ValueError):
            return False
        return (saved.get("settings") == settings()  # a page the model could not read gets another chance
                and not any(_NOT_BY_MODEL.match(w) for w in saved.get("warnings", []))
                and saved.get("source") == list(compute_size_and_hash(source_path)))

    async def download_into(self, raw_dir: Path, source_path: Path, *, upload_name: str,
                            engine_params: Optional[Mapping[str, Any]] = None) -> None:
        import readanydoc

        source = list(compute_size_and_hash(source_path))
        result = await asyncio.to_thread(readanydoc.parse, source_path, **settings())
        (raw_dir / RESULT).write_text(json.dumps({
            "source": source, "settings": settings(), "engine_version": readanydoc.__version__,
            "warnings": result.warnings, "blocks": [b.model_dump() for b in result.blocks],
        }, ensure_ascii=False), encoding="utf-8")

    def build_ir(self, raw_dir: Path, document_name: str) -> IRDoc:
        return to_ir(json.loads((raw_dir / RESULT).read_text(encoding="utf-8")), document_name)

    def validate_ir(self, ir: IRDoc, *, file_path: str, raw_dir: Path) -> None:
        if not ir.blocks:
            warnings = json.loads((raw_dir / RESULT).read_text(encoding="utf-8"))["warnings"]
            raise ValueError(f"ReadAnyDoc read no text in {file_path}. " + " ".join(warnings[:3]))

    async def parse(self, ctx: ParseContext) -> ParseResult:
        from lightrag.parser.external._common import raw_dir_for_parsed_dir

        raw_dir = raw_dir_for_parsed_dir(ctx.resolve(self.engine_name).parsed_dir, suffix=self.raw_dir_suffix)
        parsed = await super().parse(ctx)
        warnings = json.loads((raw_dir / RESULT).read_text(encoding="utf-8"))["warnings"]
        if warnings:
            parsed.parse_warnings = {"readanydoc_warnings": warnings[:20],
                                     "readanydoc_pages_without_text": unread_pages(warnings)}
        return parsed
