"""The loader's splits and metadata, with readanydoc.parse replaced so no model is called."""
import pytest
import readanydoc
from readanydoc.library import Block, BoundingBox, ParseResult, Usage

from langchain_readanydoc import ReadAnyDocLoader


def fake_parse(path, **kw):
    def box(page, top):
        return BoundingBox(left=0.1, top=top, width=0.5, height=0.05, page=page)

    blocks = [Block(type="Title", content="# Report", bbox=box(1, 0.1), confidence="high"),
              Block(type="Text", content="Revenue grew.", bbox=box(1, 0.3), confidence="high"),
              Block(type="Table", content="<table><tr><td>1</td></tr></table>", bbox=box(2, 0.2), confidence="low")]
    return ParseResult(blocks=blocks, pages=2, usage=Usage(), warnings=["page 2: check"])


@pytest.fixture(autouse=True)
def _no_model(monkeypatch):
    monkeypatch.setattr(readanydoc, "parse", fake_parse)


def test_one_document_per_page():
    docs = ReadAnyDocLoader("r.pdf").load()
    assert [d.metadata["page"] for d in docs] == [1, 2]
    assert docs[0].page_content == "# Report\n\nRevenue grew."
    assert docs[0].metadata["warnings"] == ["page 2: check"]
    assert docs[1].metadata == {"source": "r.pdf", "page": 2}


def test_block_and_document_splits():
    blocks = ReadAnyDocLoader("r.pdf", split="block").load()
    assert len(blocks) == 3 and blocks[2].metadata["block_type"] == "Table"
    assert blocks[2].metadata["bbox"] == [0.1, 0.2, 0.5, 0.05] and blocks[2].metadata["confidence"] == "low"
    (whole,) = ReadAnyDocLoader("r.pdf", split="document").load()
    assert whole.metadata["pages"] == 2 and "Revenue grew." in whole.page_content


def test_several_files_and_lazy_load():
    docs = list(ReadAnyDocLoader(["a.pdf", "b.docx"]).lazy_load())
    assert [d.metadata["source"] for d in docs] == ["a.pdf", "a.pdf", "b.docx", "b.docx"]


def test_unknown_split():
    with pytest.raises(ValueError):
        ReadAnyDocLoader("r.pdf", split="line").load()
