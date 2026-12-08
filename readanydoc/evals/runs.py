"""Run an eval dataset (yours, or a public one) through one or more systems and score it by code.

A system is ReadAnyDoc, another parser the bench knows (``plain:<model>``, ``reducto``, or one you ``register``),
or ``outputs``: a folder of results you already have from any parser, one ``<example id>.json`` per document
(the extracted object itself, or wrapped as ``{"data": ...}`` or Reducto's ``{"result": ...}``). Scoring saved
outputs calls no model and costs nothing.
"""

from __future__ import annotations

import json
import time
from pathlib import Path
from typing import Any, Optional, Union

from .. import bench
from ..bench import catalog, systems as bench_systems
from . import store


class SavedOutputs(bench_systems.System):
    """Results that already exist on disk, scored as a system."""
    est_per_page = 0.0

    def __init__(self, folder: Union[str, Path], name: Optional[str] = None):
        self.folder = Path(folder)
        self.name = name or f"outputs-{self.folder.name}"

    def ready(self) -> Optional[str]:
        return None if self.folder.is_dir() else f"{self.folder} is not a folder"

    def run(self, case: dict) -> dict:
        for stem in (case["id"], Path(case["file"]).stem, Path(case["file"]).name):
            p = self.folder / f"{stem}.json"
            if p.exists():
                break
        else:
            return {"data": None, "citations": {}, "cost_usd": None, "seconds": 0, "error": "no saved output"}
        raw: Any = json.loads(p.read_text())
        if isinstance(raw, dict) and isinstance(raw.get("result"), (dict, list)) and "data" not in raw:
            raw = raw["result"]
        elif isinstance(raw, dict) and set(raw) & {"data"} and isinstance(raw["data"], (dict, list)):
            raw = raw["data"]
        if isinstance(raw, list) and len(raw) == 1 and isinstance(raw[0], dict):
            raw = raw[0]
        cites: dict = {}
        data = bench_systems._unwrap(raw, "", cites)
        return {"data": data, "citations": cites, "cost_usd": None, "cost_note": "not measured (saved outputs)",
                "seconds": 0, "error": None}


def _cases(name: str, limit: Optional[int], path: Optional[Union[str, Path]]) -> tuple[list[dict], str, Optional[dict], Path]:
    """Cases, title, public-set info and the folder runs go to. A local eval set wins over a public one of that name."""
    try:
        ds = store.get_dataset(name, path)
    except KeyError:
        if name not in catalog.SETS:
            raise KeyError(f"no eval set {name!r}: not in {store.root(path)} and not a public set "
                           "(readanydoc evals list)") from None
        ts = catalog.get(name)
        return ts.load(limit if limit is not None else ts.default_limit), ts.title, ts.info(), store.root(path) / "_public" / name
    cases = ds.cases(limit)
    if not cases:
        raise ValueError(f"eval set {name!r} has no examples yet (readanydoc evals init / add)")
    return cases, f"Eval set: {ds.name}", None, ds.folder


def prepare(name: str, system: Union[str, list[str], None] = None, outputs: Union[str, Path, None] = None,
            limit: Optional[int] = None, out: Optional[str] = None, path: Optional[Union[str, Path]] = None) -> dict:
    """The plan of a run and its rough cost; nothing is sent to any model."""
    cases, title, info, folder = _cases(name, limit, path)
    specs = [system] if isinstance(system, str) else list(system or [])
    if not specs and outputs is None:
        specs = ["readanydoc"]
    syss: list = [bench_systems.make(s) for s in specs]
    if outputs is not None:
        syss.append(SavedOutputs(outputs))
    out_dir = out or str(folder / "runs" / time.strftime("%Y%m%d-%H%M%S"))
    return {"title": title, "info": info, "cases": cases, "systems": syss, "out": out_dir,
            "estimate": bench.runner.estimate(cases, syss), "not_ready": {s.name: why for s in syss if (why := s.ready())},
            "request": {"eval_set": name, "systems": specs, "outputs": str(outputs) if outputs else None, "limit": limit}}


def run(name: str, system: Union[str, list[str], None] = None, outputs: Union[str, Path, None] = None,
        limit: Optional[int] = None, budget_usd: Optional[float] = None, workers: int = 4, out: Optional[str] = None,
        path: Optional[Union[str, Path]] = None, on_done=None) -> dict:
    """Run the eval set and return the summary: ``{"score", "systems": {name: {...}}, "report", "out"}``.

    ``score`` is the share of true values found by the first system. ``system``: one or more of ``readanydoc``
    (the default), ``plain:<model>``, ``reducto``... ``outputs``: a folder of saved results to score instead of,
    or next to, running a system."""
    plan = prepare(name, system, outputs, limit, out, path)
    return run_prepared(plan, budget_usd, workers, on_done)


def run_prepared(plan: dict, budget_usd: Optional[float] = None, workers: int = 4, on_done=None) -> dict:
    summary = bench.run_prepared(plan, budget_usd=budget_usd, workers=workers, fresh=True, on_done=on_done)
    first = next(iter(summary["systems"].values()), {})
    summary["score"] = first.get("recall")
    summary["out"] = plan["out"]
    (Path(plan["out"]) / "summary.json").write_text(json.dumps(summary, indent=1, default=str))
    return summary


def failures(out: Union[str, Path], system: Optional[str] = None) -> list[dict]:
    """Every wrong value of a run: ``{"system", "example", "field", "expected", "got"}``."""
    rows = []
    for d in sorted(p for p in Path(out).iterdir() if p.is_dir()):
        if system and d.name != system.replace(":", "_"):
            continue
        for f in sorted(d.glob("*.json")):
            rec = json.loads(f.read_text())
            for r in (rec.get("score") or {}).get("fields") or []:
                if not r["ok"]:
                    rows.append({"system": rec.get("system"), "example": rec.get("case"), "field": r["path"],
                                 "expected": r["expected"], "got": r["got"]})
    return rows


def assert_eval(name: str, min_score: float, **kw: Any) -> dict:
    """For a test suite: run the eval set and fail when the score is under ``min_score`` (0 to 1), listing the
    first wrong values. Takes the arguments of ``run``."""
    summary = run(name, **kw)
    score = summary.get("score")
    if score is None or score < min_score:
        wrong = failures(summary["out"])[:10]
        lines = "\n".join(f"  {w['example']}: {w['field']} expected {w['expected']!r}, got {w['got']!r}" for w in wrong)
        raise AssertionError(f"eval set {name!r} scored {0 if score is None else score:.3f}, under {min_score}\n{lines}\n"
                             f"Report: {summary['report']}")
    return summary


def latest_report(name: str, path: Optional[Union[str, Path]] = None) -> Optional[Path]:
    try:
        folder = store.get_dataset(name, path).folder
    except KeyError:
        folder = store.root(path) / "_public" / name
    reports = sorted(folder.glob("runs/*/report.html"))
    return reports[-1] if reports else None
