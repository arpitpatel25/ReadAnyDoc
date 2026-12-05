"""Read figures in full: ``enhance.read_figures``. Off unless the request asks for it.

A plain parse says what a figure is in a sentence. With this on, each figure is cut out of the page and read on
its own, and the Figure block holds what the figure says: the connections of a flowchart or diagram, the values of
a chart, the text of anything else. One prompt for every kind of figure; the model picks the form.

- Where the figures are comes from the layout model's picture boxes and from the figure blocks already located on
  the page (``locate``), never from the words of a description.
- One model call per figure, on a crop at READ_DPI. Small pictures (logos, icons) are left as they are.
- The answer replaces what the page reader wrote inside the figure's box (its one-line note, the box labels it
  transcribed one by one): those blocks are taken out of the page and kept in ``page.properties`` so that running
  the stage again without the setting brings them back.
- An answer shorter than the text it would replace is not used: reading a figure may add, never lose.
- The same finding serves the request's chart reader and figure prompt (``enhance.advanced_chart_agent``,
  ``enhance.agentic[figure]``): a figure the reader described in plain prose is still a figure (``run(ask=...)``).
- At most ``max_figures`` per document (``READANYDOC_READ_FIGURES_MAX``, 50), largest first.
"""

from __future__ import annotations

import os
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from typing import Any, Optional

from ...model import BBox, Confidence, Document, Page, Region, RegionType

READ_DPI = 200
MIN_AREA = 0.015  # of the page: under this it is a logo, an icon or a seal
MAX_AREA = 0.85  # over this the "picture" is the page itself
INSIDE = 0.7  # share of a block's box that must lie in the figure for the block to be part of it
KEEP_SHARE = 0.6  # the answer must be at least this long, against the text it replaces
STASH = "figure_read_absorbed"
KEPT_TYPES = (RegionType.TABLE, RegionType.HEADER, RegionType.FOOTER, RegionType.PAGE_NUMBER)

SYSTEM = "You read one figure from a document page and write out what it says. Reply in plain Markdown, no preamble."
PROMPT = (
    "Write out everything this figure says, so that a reader who cannot see it loses nothing. Start with one sentence "
    "saying what the figure is. Then use whichever of these fits what is shown (more than one may):\n"
    "- Things joined by lines or arrows: a Markdown list with one item per connection, `- A -> B`, in the direction of "
    "the arrow, with any text printed on the line in square brackets: `- A -> B [Yes]`. Use each box's text exactly as printed. "
    "Every arrow, including ones that curve, cross or go backwards.\n"
    "- Values (bars, lines, slices, cells, dates, positions on an axis): a Markdown table holding every value, one row "
    "per item and one column per series. Copy printed numbers exactly. A value that has to be read off an axis: "
    "estimate it, and write `(estimated)` above the table.\n"
    "- Any other text in the figure: transcribe it.\n"
    "Do not summarise, interpret or leave anything out. If the figure only decorates (a logo, a photograph, an icon, "
    "a seal), reply with the one sentence only.")


def wanted(request: Optional[dict[str, Any]]) -> bool:
    return ((request or {}).get("enhance") or {}).get("read_figures") is True


def max_figures() -> int:
    try:
        return max(int(os.environ.get("READANYDOC_READ_FIGURES_MAX") or 50), 0)
    except ValueError:
        return 50


def restore(doc: Document) -> None:
    """Put back the blocks an earlier run took out. Call before anything else looks at the page."""
    for page in doc.pages:
        stash = page.properties.pop(STASH, None)
        if not stash:
            continue
        for at, data in sorted(stash, key=lambda x: x[0]):
            page.regions.insert(min(at, len(page.regions)), Region.model_validate(data))
        for i, r in enumerate(page.regions):
            r.order = i


def _box(r: Region) -> Optional[tuple]:
    b = r.bbox
    if b is None or (b.width > 0.95 and b.height > 0.95):
        return None
    return (b.left, b.top, b.width, b.height)


def _inter(a, b) -> float:
    w = min(a[0] + a[2], b[0] + b[2]) - max(a[0], b[0])
    h = min(a[1] + a[3], b[1] + b[3]) - max(a[1], b[1])
    return max(w, 0.0) * max(h, 0.0)


def _area(b) -> float:
    return max(b[2], 0.0) * max(b[3], 0.0)


def _join(a, b) -> tuple:
    l, t = min(a[0], b[0]), min(a[1], b[1])
    return (l, t, max(a[0] + a[2], b[0] + b[2]) - l, max(a[1] + a[3], b[1] + b[3]) - t)


def boxes(page: Page) -> list[tuple]:
    """The figures of one page worth a read, as (left, top, width, height), top to bottom."""
    from . import layout_pictures
    found = [c["box"] for c in layout_pictures.candidates(page, min_area=MIN_AREA, max_area=MAX_AREA)]
    for r in page.regions:  # figure blocks the locator put on a drawing the layout model did not call a picture
        fb = r.meta.get("figure_box")
        if r.type == RegionType.FIGURE and fb and not r.meta.get("from_layout"):
            found.append(tuple(fb))
    out: list[tuple] = []
    for b in sorted(found, key=lambda b: -_area(b)):
        if not (MIN_AREA <= _area(b) <= MAX_AREA):
            continue
        if any(_inter(b, o) / (_area(b) or 1e-9) >= 0.5 for o in out):
            continue  # the same drawing twice, or a part of a larger one
        out.append(b)
    return sorted(out, key=lambda b: (b[1], b[0]))


def _slot(page: Page, box: tuple) -> int:
    """Where a block for ``box`` goes when nothing of the figure is a block yet: before the first block that
    starts below its middle."""
    return next((i for i, o in enumerate(page.regions)
                 if (ob := _box(o)) is not None and ob[1] > box[1] + box[3] * 0.5), len(page.regions))


def members(page: Page, box: tuple) -> list[Region]:
    """The blocks that are this figure: the labels the reader copied out of it, and its note about it.

    A label is a block whose box lies in the figure. The note describes the drawing in the reader's own words,
    so its words are not on the page and it has no box: it is the block without a box right where the figure
    stands (only on a page whose text is otherwise located, so that "no box" means "not printed")."""
    def part(r: Region) -> bool:
        return r.type not in KEPT_TYPES and not r.meta.get("merged_into")
    out = []
    for r in page.regions:
        rb = tuple(r.meta["figure_box"]) if r.type == RegionType.FIGURE and r.meta.get("figure_box") else _box(r)
        if part(r) and rb is not None and _area(rb) > 0 and _inter(rb, box) / _area(rb) >= INSIDE:
            out.append(r)
    texts = [r for r in page.regions if part(r) and r.type != RegionType.FIGURE]
    if texts and sum(r.bbox is not None for r in texts) >= 0.7 * len(texts):
        idx = [i for i, r in enumerate(page.regions) if any(r is o for o in out)]
        first, last = (min(idx), max(idx)) if idx else (_slot(page, box), _slot(page, box) - 1)
        for i in (first - 1, last + 1):
            if 0 <= i < len(page.regions):
                r = page.regions[i]
                if part(r) and r.bbox is None and r.type in (RegionType.TEXT, RegionType.FIGURE) \
                        and not any(r is o for o in out):
                    out.append(r)
    return out


def _text_len(regions: list[Region]) -> int:
    return sum(len(" ".join((r.meta.get("figure_content") or r.content or "").split())) for r in regions)


def run(doc: Document, stats: dict[str, Any], reader_spec: Optional[str], llm, out_dir: Path,
        crop, cached_call, llm_spec, ask=None, key: str = "read", task: str = "figure_read") -> None:
    """Read every figure of ``doc`` and put the answer in its place. ``crop``, ``cached_call`` and ``llm_spec``
    are the figure stage's own helpers (passed in: this module is imported by it).

    ``ask(llm, image_path)`` replaces the full reading with another question about each figure (the request's chart
    reader or figure prompt): it returns ``{"content", "chart", "verification", "usage": [..], "error"}``. Chart data
    always takes the figure's place; any other answer only when it says at least as much as the blocks it replaces.
    Counts go to ``stats[key]``, ``stats[key + "_candidates"]`` ..."""
    jobs: list[tuple[Page, tuple, str]] = []
    for page in doc.pages:
        for i, box in enumerate(boxes(page)):
            if any(r.meta.get("figure_content") or r.meta.get("chart_data") or (ask and r.meta.get("figure_asked"))
                   for r in members(page, box)):
                continue  # already answered (or, for the same question, already asked) for this figure
            jobs.append((page, box, str(out_dir / f"read-p{page.index}-{i}.png")))
    stats[f"{key}_candidates"] = len(jobs)
    limit = max_figures()
    if len(jobs) > limit:
        keep = sorted(jobs, key=lambda j: -_area(j[1]))[:limit]
        stats[f"{key}_skipped_over_limit"] = len(jobs) - limit
        jobs = [j for j in jobs if j in keep]
    ready = []
    for page, box, path in jobs:
        p = crop(doc, page, box, Path(path), dpi=READ_DPI)
        if p:
            ready.append((page, box, p))
    if not ready:
        return
    if llm is None:
        from ...tasks.llm import get_llm
        llm = get_llm(llm_spec(reader_spec))

    def full(llm_, path):
        text, usage = cached_call(llm_, SYSTEM, PROMPT, path, 6000)
        return {"content": text, "usage": [usage]}
    question = ask or full

    def one(job):
        try:
            return question(llm, job[2])
        except Exception as e:  # a failed figure call never fails the parse
            return {"usage": [], "error": f"{type(e).__name__}: {e}"}
    with ThreadPoolExecutor(max_workers=4) as ex:
        answers = list(ex.map(one, ready))
    done = 0
    before = {p.index: [r for r in p.regions if not r.meta.get("from_layout")] for p in doc.pages}  # for restore()
    for (page, box, _path), ans in zip(ready, answers):
        for u in ans.get("usage") or []:
            stats["calls"] += 1
            doc.usage.append({**u, "task": task})
        if ans.get("error"):
            stats.setdefault("errors", []).append(str(ans["error"])[:200])
            continue
        text = (ans.get("content") or "").strip()
        inside = members(page, box)
        if not text or (not ans.get("chart") and len(" ".join(text.split())) < KEEP_SHARE * _text_len(inside)):
            stats[f"{key}_kept_as_was"] = stats.get(f"{key}_kept_as_was", 0) + 1
            continue
        plain = before[page.index]
        at = min((i for i, r in enumerate(page.regions) if any(r is o for o in inside)), default=None)
        stash = page.properties.setdefault(STASH, [])
        for r in inside:
            if not r.meta.get("from_layout"):  # blocks the stage added itself are rebuilt on every run
                stash.append([next(i for i, o in enumerate(plain) if o is r), r.model_dump(mode="json")])
        gone = {id(r) for r in inside}
        if at is None:
            at = _slot(page, box)
        holder = Region(type=RegionType.FIGURE, content=text, content_format="markdown", source="figure_read",
                        bbox=BBox(left=box[0], top=box[1], width=box[2], height=box[3], page=page.index),
                        confidence=Confidence.of(0.8),
                        meta={"from_layout": True, "bbox_source": "layout", "figure_read": key == "read",
                              "figure_box": [round(v, 4) for v in box], "figure_content": text,
                              "estimated": "(estimated)" in text or bool((ans.get("chart") or {}).get("estimated")),
                              "replaced_blocks": len(inside)})
        if ans.get("chart"):
            holder.meta.update(chart_data=ans["chart"], is_chart=True)
            if ans.get("verification"):
                holder.meta["chart_verification"] = ans["verification"]
            stats["charts"] = stats.get("charts", 0) + 1
        page.regions.insert(at, holder)
        page.regions = [r for r in page.regions if id(r) not in gone]
        for i, r in enumerate(page.regions):
            r.order = i
        done += 1
    stats[key] = done
    stats["figures"] += done
    stats["located"] += done
