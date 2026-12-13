"""The converter's splits, meta and pipeline wiring, with readanydoc.parse replaced so no model is called."""
import pytest
import readanydoc
from haystack import Pipeline
from readanydoc.library import Block, BoundingBox, ParseResult, Usage

from haystack_integrations.components.converters.readanydoc import ReadAnyDocConverter


def fake_parse(path, **kw):
    if str(path) == "broken.pdf":
        raise OSError("cannot open")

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
    docs = ReadAnyDocConverter().run(sources=["r.pdf"])["documents"]
    assert [d.meta["page"] for d in docs] == [1, 2]
    assert docs[0].content == "# Report\n\nRevenue grew."
    assert docs[0].meta["warnings"] == ["page 2: check"]
    assert docs[1].meta == {"source": "r.pdf", "page": 2}


def test_block_and_document_splits():
    blocks = ReadAnyDocConverter(split="block").run(sources=["r.pdf"])["documents"]
    assert len(blocks) == 3 and blocks[2].meta["block_type"] == "Table"
    assert blocks[2].meta["bbox"] == [0.1, 0.2, 0.5, 0.05] and blocks[2].meta["confidence"] == "low"
    (whole,) = ReadAnyDocConverter(split="document").run(sources=["r.pdf"])["documents"]
    assert whole.meta["pages"] == 2 and "Revenue grew." in whole.content


def test_meta_and_bad_file():
    out = ReadAnyDocConverter().run(sources=["a.pdf", "broken.pdf", "b.pdf"], meta={"team": "finance"})["documents"]
    assert [d.meta["source"] for d in out] == ["a.pdf", "a.pdf", "b.pdf", "b.pdf"]
    assert all(d.meta["team"] == "finance" for d in out)
    per = ReadAnyDocConverter().run(sources=["a.pdf", "b.pdf"], meta=[{"n": 1}, {"n": 2}])["documents"]
    assert [d.meta["n"] for d in per] == [1, 1, 2, 2]
    with pytest.raises(ValueError):
        ReadAnyDocConverter().run(sources=["a.pdf"], meta=[{}, {}])
    with pytest.raises(ValueError):
        ReadAnyDocConverter(split="line")


def test_in_a_pipeline_and_round_trip():
    conv = ReadAnyDocConverter(split="block", parse_kwargs={"mode": "model-only"})
    again = ReadAnyDocConverter.from_dict(conv.to_dict())
    assert again.split == "block" and again.parse_kwargs == {"mode": "model-only"}
    pipe = Pipeline()
    pipe.add_component("converter", ReadAnyDocConverter())
    docs = Pipeline.loads(pipe.dumps()).run({"converter": {"sources": ["r.pdf"]}})["converter"]["documents"]
    assert len(docs) == 2
