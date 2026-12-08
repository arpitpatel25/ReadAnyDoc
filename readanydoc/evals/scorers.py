"""Scorers for extracted document data, by code (no model call).

Each is called as ``scorer(output, expected, input=None)`` and returns a ``Score`` with ``name``, ``score`` (0 to 1)
and ``metadata``: the calling convention of the common eval tools, so they can be used inside those too.

    from readanydoc.evals import FieldMatch
    FieldMatch()({"total": "1,575.00", "issued": "01 Mar 2026"}, {"total": 1575.0, "issued": "2026-03-01"}).score  # 1.0

Values are compared as documents print them: numbers within 0.5% whatever the format, dates as the same day
whatever the format, text without case, spacing and punctuation. List items are paired before comparing, so the
order of rows does not matter. The rules are in ``readanydoc.bench.grade``.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any, Optional

from pydantic import BaseModel

from ..bench import grade


@dataclass
class Score:
    name: str
    score: float
    metadata: dict = field(default_factory=dict)

    def as_dict(self) -> dict:
        return {"name": self.name, "key": self.name, "score": self.score, "metadata": self.metadata}


def _plain(v: Any) -> Any:
    return v.model_dump(mode="json") if isinstance(v, BaseModel) else v


class ValueMatch:
    """One value against its true value: 1 when they are the same value, else 0."""
    name = "value_match"

    def __call__(self, output: Any, expected: Any, input: Any = None, **_: Any) -> Score:
        return Score(self.name, 1.0 if grade.same(expected, output) else 0.0, {"expected": expected, "got": output})


class FieldMatch:
    """An extracted object against the true values: the share of true values found (``score``), with the share of
    output values that are right (``precision``) and every wrong field in ``metadata``. ``only`` limits the check
    to some field paths."""
    name = "field_match"

    def __init__(self, only: Optional[list[str]] = None):
        self.only = only

    def __call__(self, output: Any, expected: Any, input: Any = None, **_: Any) -> Score:
        s = grade.score(_plain(expected), _plain(output), only=self.only)
        return Score(self.name, s["recall"], {
            "right": s["right"], "expected": s["expected"], "precision": s["precision"], "exact": s["exact"],
            "wrong": [{"field": r["path"], "expected": r["expected"], "got": r["got"]} for r in s["fields"] if not r["ok"]]})


class TableMatch:
    """Rows of a table (a list of objects) against the true rows: the share of true cells found. Rows are paired
    by their best match first, so order, a missing row or an extra row costs only the cells concerned."""
    name = "table_match"

    def __call__(self, output: Any, expected: Any, input: Any = None, **_: Any) -> Score:
        s = grade.score({"rows": _plain(expected) or []}, {"rows": _plain(output) or []})
        rows = len(_plain(expected) or [])
        return Score(self.name, s["recall"], {
            "cells_right": s["right"], "cells_expected": s["expected"], "precision": s["precision"], "rows_expected": rows,
            "rows_got": len(_plain(output) or []),
            "wrong": [{"field": r["path"][4:], "expected": r["expected"], "got": r["got"]} for r in s["fields"] if not r["ok"]]})
