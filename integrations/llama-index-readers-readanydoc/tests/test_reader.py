"""The reader's splits and metadata, with readanydoc.parse replaced so no model is called."""
import pytest
import readanydoc
from llama_index.core import SimpleDirectoryReader
from readanydoc.library import Block, BoundingBox, ParseResult, Usage

from llama_index.readers.readanydoc import ReadAnyDocReader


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
    docs = ReadAnyDocReader().load_data("r.pdf")
    assert [d.metadata["page"] for d in docs] == [1, 2]
    assert docs[0].text == "# Report\n\nRevenue grew."
    assert docs[0].metadata["warnings"] == ["page 2: check"]
    assert docs[1].metadata == {"source": "r.pdf", "page": 2}


def test_block_and_document_splits_and_extra_info():
    blocks = ReadAnyDocReader(split="block").load_data("r.pdf", extra_info={"team": "finance"})
    assert len(blocks) == 3 and blocks[2].metadata["block_type"] == "Table"
    assert blocks[2].metadata["bbox"] == [0.1, 0.2, 0.5, 0.05] and blocks[2].metadata["team"] == "finance"
    (whole,) = ReadAnyDocReader(split="document").load_data("r.pdf")
    assert whole.metadata["pages"] == 2 and "Revenue grew." in whole.text
    with pytest.raises(ValueError):
        ReadAnyDocReader(split="line")


def test_as_a_file_extractor(tmp_path):
    (tmp_path / "a.pdf").write_bytes(b"%PDF-1.4")
    docs = SimpleDirectoryReader(str(tmp_path), file_extractor={".pdf": ReadAnyDocReader()}).load_data()
    assert len(docs) == 2 and docs[0].metadata["page"] == 1 and docs[0].metadata["file_name"] == "a.pdf"
