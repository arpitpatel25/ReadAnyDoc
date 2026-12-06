"""enhance.read_figures: every figure read in full, in place of the reader's note. Off unless asked for."""
import copy

from PIL import Image, ImageDraw

from readanydoc.api.schemas import Enhance
from readanydoc.model import BBox, Document, Page, Region, RegionType
from readanydoc.pipeline import figures
from readanydoc.pipeline.figures import read
from readanydoc.tasks.llm import FakeLLM

W, H = 800, 1000
FIGURE = (0.1, 0.2, 0.8, 0.4)  # the layout model's picture box
ANSWER = ("A flowchart of the approval steps.\n\n- Application received -> Credit check\n- Credit check -> Approve [Yes]\n"
          "- Credit check -> Reject [No]")
ON = {"enhance": {"read_figures": True}}


def make_doc(tmp_path, note_box=True):
    im = Image.new("RGB", (W, H), "white")
    d = ImageDraw.Draw(im)
    for x, y in ((120, 240), (120, 420), (520, 420)):
        d.rectangle([x, y, x + 200, y + 80], outline=(0, 0, 0), width=3)
    path = tmp_path / "page.png"
    im.save(path)
    doc = Document(source=str(path), file_type="png")
    doc.meta["path"] = str(path)
    page = Page(index=0, original_page=1, width=W, height=H, unit="px")
    page.renders["150"] = str(path)
    page.properties["layout_detections"] = [{"id": "d0", "label": "picture", "score": 0.95,
                                             "box": [FIGURE[0], FIGURE[1], FIGURE[0] + FIGURE[2], FIGURE[1] + FIGURE[3]]}]
    def add(t, content, box=None):
        r = Region(type=t, content=content, order=len(page.regions))
        if box:
            r.bbox = BBox(left=box[0], top=box[1], width=box[2], height=box[3], page=0)
        page.regions.append(r)
    add(RegionType.TITLE, "# Loan approvals", (0.1, 0.05, 0.5, 0.03))
    add(RegionType.TEXT, "The steps are shown in Figure 1.", (0.1, 0.1, 0.8, 0.03))
    add(RegionType.TEXT, "*[Flowchart of the loan approval steps.]*", FIGURE if note_box else None)  # the reader's note
    add(RegionType.TEXT, "Application received", (0.16, 0.25, 0.2, 0.03))  # labels the reader copied out of it
    add(RegionType.TEXT, "Credit check", (0.16, 0.43, 0.2, 0.03))
    add(RegionType.TEXT, "Figure 1. Approval steps.", (0.1, 0.62, 0.5, 0.02))
    add(RegionType.TABLE, "<table><tr><td>a</td><td>1</td></tr></table>", (0.1, 0.7, 0.5, 0.1))
    doc.pages.append(page)
    return doc


def contents(doc):
    return [(r.type.value, r.content) for r in doc.pages[0].regions]


def test_it_is_off_unless_asked_for(tmp_path):
    assert Enhance().read_figures is False and not read.wanted({}) and not read.wanted({"enhance": {"read_figures": "yes"}})
    doc = make_doc(tmp_path)
    before = contents(doc)
    stats = figures.process(doc, {}, llm=FakeLLM(RuntimeError("no call expected")), out_dir=tmp_path / "out")
    assert contents(doc) == before and stats["calls"] == 0 and "read" not in stats


def test_the_figure_block_holds_what_the_figure_says(tmp_path):
    for note_box in (True, False):  # the reader's note may or may not have been given the picture's box
        doc = make_doc(tmp_path, note_box)
        stats = figures.process(doc, ON, llm=FakeLLM(lambda s, u, i: ANSWER), out_dir=tmp_path / "out")
        got = contents(doc)
        assert stats["calls"] == 1 and stats["read"] == 1
        assert [t for t, _ in got] == ["Title", "Text", "Figure", "Text", "Table"]  # note and labels became one block
        fig = doc.pages[0].regions[2]
        assert fig.content == ANSWER and fig.meta["figure_content"] == ANSWER and fig.meta["replaced_blocks"] == 3
        assert (round(fig.bbox.left, 2), round(fig.bbox.width, 2)) == (0.1, 0.8) and fig.meta["estimated"] is False
        assert got[3][1] == "Figure 1. Approval steps." and [u["task"] for u in doc.usage] == ["figure_read"]
        assert [r.order for r in doc.pages[0].regions] == list(range(5))


def test_running_again_without_it_brings_the_page_back(tmp_path):
    doc = make_doc(tmp_path)
    before = copy.deepcopy(contents(doc))
    figures.process(doc, ON, llm=FakeLLM(lambda s, u, i: ANSWER), out_dir=tmp_path / "out")
    assert contents(doc) != before
    figures.process(doc, {}, llm=FakeLLM(RuntimeError("no call expected")), out_dir=tmp_path / "out")
    assert contents(doc) == before and read.STASH not in doc.pages[0].properties
    figures.process(doc, ON, llm=FakeLLM(lambda s, u, i: ANSWER), out_dir=tmp_path / "out")  # and on again: once, not twice
    assert [t for t, _ in contents(doc)].count("Figure") == 1


def test_an_answer_that_says_less_than_the_page_did_is_not_used(tmp_path):
    doc = make_doc(tmp_path)
    before = contents(doc)
    stats = figures.process(doc, ON, llm=FakeLLM(lambda s, u, i: "A flowchart."), out_dir=tmp_path / "out")
    assert contents(doc) == before and stats["read_kept_as_was"] == 1 and stats["read"] == 0
    doc = make_doc(tmp_path)
    stats = figures.process(doc, ON, llm=FakeLLM(RuntimeError("model down")), out_dir=tmp_path / "out")
    assert contents(doc) == before and stats["errors"]  # a failed call changes nothing and fails nothing


def test_small_pictures_and_the_limit(tmp_path, monkeypatch):
    doc = make_doc(tmp_path)
    doc.pages[0].properties["layout_detections"] = [{"id": "d0", "label": "picture", "score": 0.95, "box": [0.1, 0.2, 0.2, 0.28]}]
    stats = figures.process(doc, ON, llm=FakeLLM(RuntimeError("no call expected")), out_dir=tmp_path / "out")
    assert stats["calls"] == 0  # a logo-sized picture is left as it is
    monkeypatch.setenv("READANYDOC_READ_FIGURES_MAX", "0")
    doc = make_doc(tmp_path)
    stats = figures.process(doc, ON, llm=FakeLLM(RuntimeError("no call expected")), out_dir=tmp_path / "out")
    assert stats["read_skipped_over_limit"] == 1 and stats["calls"] == 0


def test_the_python_argument_and_the_command_line_flag_set_the_request_option():
    from readanydoc import cli, library
    mine = {"enhance": {"agentic": []}, "settings": {"x": 1}}
    assert library._with_read_figures(mine, False) is mine and library._with_read_figures(None, False) is None
    assert library._with_read_figures(mine, True)["enhance"] == {"agentic": [], "read_figures": True}
    assert "read_figures" not in mine["enhance"]  # the caller's options are not changed
    import argparse
    p = argparse.ArgumentParser()
    cli._model_args(p)
    assert "read_figures" not in cli._common(p.parse_args([])) and cli._common(p.parse_args(["--read-figures"]))["read_figures"] is True


CHART = {"is_chart": True, "chart_type": "bar", "chart_title": "Output",
         "axes": {"x": {"label": "Quarter"}, "y_primary": {"label": "Units", "min": 0, "max": 300}},
         "series": [{"label": "Plant A", "type": "bar", "data": [{"x": "Q1", "value": 120}, {"x": "Q2", "value": 200}]}]}
CHARTS = {"enhance": {"agentic": [{"scope": "figure", "advanced_chart_agent": True}]}}


def test_the_chart_reader_reaches_a_chart_the_reader_wrote_up_as_plain_prose(tmp_path):
    for note_box in (True, False):
        doc = make_doc(tmp_path, note_box)
        doc.pages[0].regions[2].content = "Output rose in both quarters, with plant A ahead."  # no figure words
        assert not figures.is_figure(doc.pages[0].regions[2])
        llm = FakeLLM([CHART])
        stats = figures.process(doc, CHARTS, llm=llm, out_dir=tmp_path / "out")
        got = contents(doc)
        assert len(llm.calls) == 1 and stats["charts"] == 1 and stats["asked"] == 1
        assert [t for t, _ in got] == ["Title", "Text", "Figure", "Text", "Table"]  # prose and labels became the chart
        fig = doc.pages[0].regions[2]
        assert fig.meta["is_chart"] and fig.meta["chart_data"]["series"][0]["data"][1]["value"] == 200
        assert "| Q2 | 200 |" in fig.content and [u["task"] for u in doc.usage] == ["figure"]
        assert "read" not in stats and read.STASH in doc.pages[0].properties


def test_a_picture_that_is_not_a_chart_is_left_as_the_reader_wrote_it(tmp_path):
    doc = make_doc(tmp_path)
    before = contents(doc)
    llm = FakeLLM([{"is_chart": False}])
    stats = figures.process(doc, CHARTS, llm=llm, out_dir=tmp_path / "out")
    assert contents(doc) == before and stats.get("charts", 0) == 0
    assert len(llm.calls) == 1  # the note and the picture box are one figure: asked once
