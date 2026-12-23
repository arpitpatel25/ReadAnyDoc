import json
from pathlib import Path

import pytest
from readanydoc.library import Block, BoundingBox, ParseResult, Usage

import lightrag.pipeline as pipeline
from lightrag.parser import registry
from lightrag.parser.base import ParseContext
from lightrag.parser.plugins import load_third_party_parsers
from lightrag_readanydoc.parser import ReadAnyDocParser

TABLE = ("<table><thead><tr><th>Item</th><th colspan='2'>Total</th></tr></thead>"
         "<tr><td>Pens</td><td>4</td><td>8.00</td></tr></table>")


def block(kind, content, page=1):
    return Block(type=kind, content=content, bbox=BoundingBox(left=0.1, top=0.2, width=0.5, height=0.05, page=page))


class Rag:
    def __init__(self):
        self.saved = []

    async def _persist_parsed_full_docs(self, doc_id, payload):
        self.saved.append(payload)

    def _resolve_source_file_for_parser(self, file_path, *, source_file=None, parser_engine=None):
        return file_path


@pytest.fixture
def run(tmp_path, monkeypatch):
    async def keep(source):
        return source

    monkeypatch.setattr(pipeline, "archive_docx_source_after_full_docs_sync", keep)
    source = tmp_path / "invoice.pdf"
    source.write_bytes(b"%PDF-1.4 one")
    calls = []

    def go(blocks, warnings=()):
        def parse(path, **kwargs):
            calls.append((Path(path).name, kwargs))
            return ParseResult(blocks=blocks, pages=2, usage=Usage(), warnings=list(warnings))

        import asyncio
        monkeypatch.setattr("readanydoc.parse", parse)
        rag = Rag()
        return asyncio.run(ReadAnyDocParser().parse(ParseContext(rag, "doc-1", str(source), {}))), rag

    go.calls, go.source = calls, source
    return go


def rows(result):
    return [json.loads(line) for line in Path(result.blocks_path).read_text(encoding="utf-8").splitlines()]


def test_lightrag_finds_the_plugin():
    assert "readanydoc" in load_third_party_parsers(force=True)
    assert isinstance(registry.get_parser("readanydoc"), ReadAnyDocParser)


def test_headings_tables_and_positions(run):
    result, rag = run([block("Header", "ACME"), block("Text", "Before any heading"), block("Title", "# Invoice 7"),
                       block("Section Header", "Lines"), block("Text", "Two items"), block("Table", TABLE, page=2),
                       block("Page Number", "2", page=2)])
    meta, preface, title, lines = rows(result)
    assert meta["doc_title"] == "Invoice 7" and meta["bbox_attributes"] == {"origin": "LEFTTOP", "max": 1000}
    assert preface["content"] == "Before any heading"
    assert title["content"] == "# Invoice 7" and title["level"] == 1
    assert lines["heading"] == "Lines" and lines["parent_headings"] == ["Invoice 7"]
    assert lines["content"].startswith("## Lines\nTwo items\n<table ") and "Pens" in lines["content"]
    assert lines["positions"][-1] == {"type": "bbox", "anchor": "2", "range": [100, 200, 600, 250]}
    assert "ACME" not in result.content
    tables = json.loads(next(Path(result.blocks_path).parent.glob("*.tables.json")).read_text())["tables"]
    (table,) = tables.values()
    assert table["dimension"] == [2, 3] and table["table_header"].startswith("<thead>")
    assert rag.saved[0]["parse_engine"] == "readanydoc" and result.parse_warnings is None


def test_text_that_looks_like_a_placeholder_is_kept(run):
    result, _ = run([block("Text", "{{TBL:rad1}} is template syntax"), block("Table", TABLE)])
    assert "{{TBL:rad1}} is template syntax" in result.content and "Pens" in result.content


def test_markdown_table_stays_text(run):
    result, _ = run([block("Table", "| a | b |\n|---|---|\n| 1 | 2 |")])
    assert "| 1 | 2 |" in result.content


def test_saved_result_is_reused_until_file_or_settings_change(run, monkeypatch):
    blocks = [block("Text", "hello")]
    run(blocks)
    assert run(blocks)[0].parse_stage_skipped and len(run.calls) == 1
    monkeypatch.setenv("READANYDOC_LIGHTRAG_MODE", "model-only")
    run(blocks)
    assert run.calls[-1] == ("invoice.pdf", {"mode": "model-only"})
    run.source.write_bytes(b"%PDF-1.4 two")
    run(blocks)
    assert len(run.calls) == 3


def test_a_page_without_text_is_reported_and_read_again_next_time(run):
    blocks, warnings = [block("Text", "page one")], ["read: page 1: empty read"]
    result, _ = run(blocks, warnings)
    assert result.parse_warnings["readanydoc_pages_without_text"] == [2]
    run(blocks)
    assert len(run.calls) == 2


def test_a_result_made_without_a_model_key_is_not_reused(run):
    blocks = [block("Text", "from the text layer")]
    run(blocks, ["read: page 0: anthropic_api:claude-haiku-5-5 unusable; PDF text layer used instead"])
    run(blocks)
    assert len(run.calls) == 2


def test_no_text_at_all_fails_the_document(run):
    with pytest.raises(ValueError, match="read no text.*empty read"):
        run([], ["read: page 0: empty read"])
