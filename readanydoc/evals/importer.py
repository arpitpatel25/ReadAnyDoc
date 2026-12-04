"""Build an eval dataset from what a team already has: a folder of documents and an export of their true values.

The truth can be a CSV (one row per document), a JSON file (``{"invoice-1.pdf": {...}}`` or a list of rows), a
JSONL file, or a folder of ``<file stem>.json``. A row names its document in a ``file`` column (``filename``,
``document``, ``doc``, ``path``, ``name`` and ``id`` work too; else the first column); the name is matched to the
documents with or without its extension.

Truth columns are mapped to schema fields in ``evals.yaml`` (``fields: {inv_total: total}``). The first mapping is
drafted by name, by code; correct it by hand and run ``init`` again. Without a schema, one is written from the
columns (every column a field).
"""

from __future__ import annotations

import csv
import json
import re
from pathlib import Path
from typing import Any, Optional, Union

from rapidfuzz import fuzz

from . import store

ID_COLUMNS = ("file", "filename", "file_name", "document", "doc", "path", "name", "id")
_NUM = re.compile(r"^-?\d[\d,]*(\.\d+)?$|^-?\.\d+$")


def _norm(s: str) -> str:
    return re.sub(r"[^a-z0-9]+", "", s.lower())


def _snake(s: str) -> str:
    return re.sub(r"[^a-z0-9]+", "_", s.strip().lower()).strip("_") or "field"


def _field(c: str) -> str:
    """A column name as a field name: kept when it already is one, else snake case."""
    return c if re.fullmatch(r"\w+", c) else _snake(c)


def read_truth(truth: Union[str, Path], id_column: Optional[str] = None) -> list[tuple[str, dict]]:
    """The truth as ``[(document name, {column: value})]``."""
    p = Path(truth)
    if p.is_dir():
        return [(f.stem, json.loads(f.read_text())) for f in sorted(p.glob("*.json"))]
    if p.suffix.lower() in (".json", ".jsonl"):
        text = p.read_text()
        data = [json.loads(x) for x in text.splitlines() if x.strip()] if p.suffix.lower() == ".jsonl" else json.loads(text)
        if isinstance(data, dict):
            return [(k, v) for k, v in data.items() if isinstance(v, dict)]
        rows = [r for r in data if isinstance(r, dict)]
    else:
        with open(p, newline="", encoding="utf-8-sig") as fh:
            rows = [{k: v for k, v in r.items() if k is not None} for r in csv.DictReader(fh)]
    if not rows:
        return []
    cols = list(rows[0])
    key = id_column or next((c for c in cols if c.strip().lower() in ID_COLUMNS), cols[0])
    if key not in cols:
        raise ValueError(f"the truth has no column {key!r}; columns: {', '.join(cols)}")
    out = []
    for r in rows:
        vals = {k: v for k, v in r.items() if k != key and v is not None and (not isinstance(v, str) or v.strip())}
        out.append((str(r.get(key) or "").strip(), {k: v.strip() if isinstance(v, str) else v for k, v in vals.items()}))
    return out


def schema_fields(schema: dict, prefix: str = "") -> list[str]:
    """The scalar fields of a schema as dotted paths (lists of rows are left to nested JSON truth)."""
    out = []
    for k, v in (schema.get("properties") or {}).items():
        path = f"{prefix}.{k}" if prefix else k
        if isinstance(v, dict) and v.get("type") == "object" and v.get("properties"):
            out += schema_fields(v, path)
        else:
            out.append(path)
    return out


def draft_mapping(columns: list[str], schema: dict) -> dict[str, Optional[str]]:
    """Each truth column to the schema field with the same name, the only one sharing its words (``inv_total`` to
    ``total``), or the closest one (rapidfuzz 80+); else None."""
    fields = schema_fields(schema)
    free, out = list(fields), {}
    for c in columns:
        hit = next((f for f in free if _norm(f) == _norm(c) or _norm(f.split(".")[-1]) == _norm(c)), None)
        if hit is None:  # one field whose words are all in the column's name, or the other way round
            ct = set(_snake(c).split("_"))
            sub = [f for f in free if (ft := set(_snake(f.split(".")[-1]).split("_"))) <= ct or ct <= ft]
            hit = sub[0] if len(sub) == 1 else None
        if hit is None:
            best = max(free, key=lambda f: fuzz.ratio(_norm(f.split(".")[-1]), _norm(c)), default=None)
            hit = best if best and fuzz.ratio(_norm(best.split(".")[-1]), _norm(c)) >= 80 else None
        out[c] = hit
        if hit:
            free.remove(hit)
    return out


def infer_schema(rows: list[dict]) -> dict:
    """A JSON Schema from truth columns: a number when every value is one, else text; a nested value keeps its shape."""
    props: dict[str, dict] = {}
    for c in dict.fromkeys(k for r in rows for k in r):
        vals = [r[c] for r in rows if c in r]
        if all(isinstance(v, bool) for v in vals):
            t: dict = {"type": ["boolean", "null"]}
        elif all(isinstance(v, (int, float)) or (isinstance(v, str) and _NUM.match(v)) for v in vals):
            t = {"type": ["number", "null"]}
        elif all(isinstance(v, list) for v in vals):
            first = next((x for v in vals for x in v), None)
            t = {"type": "array", "items": infer_schema([x for v in vals for x in v if isinstance(x, dict)])
                 if isinstance(first, dict) else {"type": ["string", "null"]}}
        elif all(isinstance(v, dict) for v in vals):
            t = infer_schema(vals)
        else:
            t = {"type": ["string", "null"]}
        props[_field(c)] = t
    return {"type": "object", "properties": props}


def _set_path(obj: dict, path: str, value: Any) -> None:
    *head, last = path.split(".")
    for k in head:
        obj = obj.setdefault(k, {})
    obj[last] = value


def init(name: str, docs: Union[str, Path], truth: Union[str, Path], schema: Any = None,
         fields: Optional[dict[str, Optional[str]]] = None, instructions: Optional[str] = None,
         id_column: Optional[str] = None, copy: bool = False, path: Optional[Union[str, Path]] = None) -> dict:
    """Create (or rebuild) the eval set ``name`` from a folder of documents and their true values.

    Returns what happened: ``{"dataset", "examples", "fields", "unmapped_columns", "documents_without_truth",
    "truth_without_document"}``. Running it again keeps the mapping in ``evals.yaml`` (edit it there) and the
    examples added by feedback or by hand."""
    rows = read_truth(truth, id_column)
    if not rows:
        raise ValueError(f"no rows of true values in {truth}")
    files = [f for f in sorted(Path(docs).iterdir()) if f.is_file() and not f.name.startswith(".")]
    by_name = {f.name.lower(): f for f in files} | {f.stem.lower(): f for f in files}
    existing = (store.root(path) / store._slug(name) / "evals.yaml").exists()
    ds = store.get_dataset(name, path) if existing else None
    columns = list(dict.fromkeys(k for _, r in rows for k in r))
    if schema is None and ds is None:
        schema = infer_schema([r for _, r in rows])
        mapping: dict[str, Optional[str]] = {c: _field(c) for c in columns}
    else:
        sch = store.json_schema(schema) if schema is not None else ds.schema
        saved = (ds.config.get("fields") or {}) if ds else {}
        mapping = {**draft_mapping([c for c in columns if c not in saved and c not in (fields or {})], sch),
                   **{c: saved[c] for c in columns if c in saved}, **(fields or {})}
        schema = sch
    if ds is None:
        ds = store.create_dataset(name, schema, instructions, path=path)
    elif schema is not None:
        (ds.folder / "schema.json").write_text(json.dumps(schema, indent=1))
    ds.config["fields"] = mapping
    if instructions:
        ds.config["instructions"] = instructions
    ds.save_config()
    kept = [e for e in ds.examples() if e.get("source") != "import"]
    ds._write(kept)
    added, no_doc, used = 0, [], set()
    for key, row in rows:
        f = by_name.get(key.lower()) or by_name.get(Path(key).stem.lower())
        if f is None:
            no_doc.append(key)
            continue
        expected: dict = {}
        for col, val in row.items():
            if mapping.get(col):
                _set_path(expected, mapping[col], val)
        if expected:
            ds.add_example(f, expected, copy=copy, source="import")
            used.add(f)
            added += 1
    return {"dataset": ds, "examples": added, "fields": {c: f for c, f in mapping.items() if f},
            "unmapped_columns": [c for c, f in mapping.items() if not f],
            "documents_without_truth": [f.name for f in files if f not in used], "truth_without_document": no_doc}
