"""What survives of a figure's facts in a parse, with ``read_figures`` off and on.

For every page of a set made by ``figure_set.py``: parse it both ways, ask the model to list the figure's facts from
the parsed text alone (so both ways are judged through the same reader), and compare with the known facts by code.
Calls are kept on disk in OUT_DIR/cache, so a second run costs nothing.

    python research/benchmarks/figure_read_eval.py OUT_DIR
"""
import hashlib
import json
import re
import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

from rapidfuzz import fuzz

import readanydoc
from readanydoc.tasks.llm import get_llm

EDGES = {"type": "object", "properties": {"edges": {"type": "array", "items": {"type": "object", "properties": {
    "from": {"type": "string"}, "to": {"type": "string"}}, "required": ["from", "to"]}}}, "required": ["edges"]}
CELLS = {"type": "object", "properties": {"cells": {"type": "array", "items": {"type": "object", "properties": {
    "row": {"type": "string"}, "column": {"type": "string"}, "value": {"type": "string"}},
    "required": ["row", "column", "value"]}}}, "required": ["cells"]}
ASK = {"edges": "List every connection (arrow or line) of the figure on this page: `from` is the exact text of the box "
                "it leaves, `to` the box it points to. Only connections the text states; if the text does not say what "
                "connects to what, return an empty list.",
       "cells": "List every data value of the figure on this page. `row`: the item the value belongs to (category, "
                "x-axis label, row label, slice, task). `column`: the series, column name or chart title; for a "
                "timeline use `start month` and `end month`. `value`: the value as stated. Only values the text "
                "states; if the text gives none, return an empty list."}


def norm(s) -> str:
    return re.sub(r"[^a-z0-9%]+", " ", str(s).lower()).strip()


def same(a, b, cut=85) -> bool:
    a, b = norm(a), norm(b)
    return fuzz.token_sort_ratio(a, b) >= cut or (len(a) > 6 and a in b) or (len(b) > 6 and b in a)


def num(v):
    m = re.search(r"-?\d[\d,]*\.?\d*", str(v))
    return float(m.group().replace(",", "")) if m else None


def score(item: dict, data) -> dict:
    """Of the true facts, how many are in ``data`` (found); of the facts in ``data``, how many are true (right)."""
    truth = item["facts"]
    if item["form"] == "edges":
        got = [e for e in (data or {}).get("edges") or [] if e.get("from") and e.get("to")]
        def hit(t, g):
            return same(t["from"], g["from"]) and same(t["to"], g["to"])
    else:
        got = (data or {}).get("cells") or []
        many = len({t["column"] for t in truth}) > 1
        def value(t, g):
            a, b = (None if isinstance(t["value"], str) else num(t["value"])), num(g.get("value"))
            if a is None:  # a month name
                return norm(t["value"])[:3] == norm(g.get("value"))[:3]
            # a value read off an axis: within 4 on a 0-100 axis with gridlines every 10
            return b is not None and abs(a - b) <= (4 if item["estimated"] else max(0.005 * abs(a), 0.051))
        def hit(t, g):
            return same(t["row"], g.get("row", "")) and (not many or same(t["column"], g.get("column", ""), 80)) \
                and value(t, g)
    return {"true": len(truth), "found": sum(any(hit(t, g) for g in got) for t in truth),
            "given": len(got), "right": sum(any(hit(t, g) for t in truth) for g in got)}


def main() -> int:
    out = Path(sys.argv[1])
    cache = out / "cache"
    cache.mkdir(exist_ok=True)
    llm = get_llm("anthropic_api:claude-haiku-5-5")

    def parsed(item, on):
        f = cache / f"parse-{item['id']}-{'on' if on else 'off'}.json"
        if not f.exists():
            r = readanydoc.parse(str(out / f"{item['id']}.pdf"), read_figures=on)
            f.write_text(json.dumps({"md": "\n\n".join(b.content or "" for b in r.blocks), "cost": r.usage.cost_usd}))
        return json.loads(f.read_text())

    def facts(item, text):
        user = ASK[item["form"]] + "\n\n<page>\n" + text + "\n</page>"
        f = cache / f"facts-{hashlib.sha256(user.encode()).hexdigest()[:24]}.json"
        if not f.exists():
            r = llm.complete("You turn text into JSON. Use only what the text says.", user,
                             json_schema=EDGES if item["form"] == "edges" else CELLS, max_tokens=6000)
            f.write_text(json.dumps(r.data))
        return json.loads(f.read_text())

    def one(item):
        off, on = parsed(item, False), parsed(item, True)
        return item, off, on, score(item, facts(item, off["md"])), score(item, facts(item, on["md"]))

    with ThreadPoolExecutor(6) as ex:
        rows = list(ex.map(one, json.loads((out / "truth.json").read_text())))
    kinds: dict[str, list[int]] = {}
    for item, _, _, a, b in rows:
        k = kinds.setdefault(item["kind"], [0, 0, 0, 0, 0])
        for i, v in enumerate((a["true"], a["found"], b["found"], b["given"], b["right"])):
            k[i] += v
    kinds["ALL"] = [sum(k[i] for k in kinds.values()) for i in range(5)]
    print(f"{'figures':34s} {'off':>12s} {'on':>12s}   right (on)")
    for kind, (t, fo, fn, g, r) in kinds.items():
        print(f"{kind:34s} {fo:4d}/{t:<3d} {100 * fo / t:3.0f}% {fn:4d}/{t:<3d} {100 * fn / t:3.0f}%   {r}/{g}")
    n = len(rows)
    print(f"cost per page: off ${sum(r[1]['cost'] for r in rows) / n:.5f}, on ${sum(r[2]['cost'] for r in rows) / n:.5f}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
