"""Where an eval dataset lives: one folder of plain files, on your machine.

    readanydoc-evals/<name>/
        evals.yaml        name, schema file, instructions, field mapping, capture settings
        schema.json       the JSON Schema every document is extracted into
        examples.jsonl    one example per line: {"id", "file", "expected", "metadata", "source", "added"}
        files/            documents copied into the dataset (captured ones always are)
        pending/          captured extractions waiting for feedback; never scored
        runs/<time>/      results and the report of each run

The folder is ``./readanydoc-evals`` unless ``READANYDOC_EVALS_DIR`` names another. Nothing is uploaded anywhere.
"""

from __future__ import annotations

import hashlib
import json
import os
import random
import re
import shutil
import time
import uuid
from pathlib import Path
from typing import Any, Optional, Union

import yaml
from pydantic import BaseModel

CAPTURE_DEFAULTS = {"sample": 1.0, "max_pending": 500}


def root(path: Optional[Union[str, Path]] = None) -> Path:
    return Path(path or os.environ.get("READANYDOC_EVALS_DIR") or "readanydoc-evals")


def _plain(v: Any) -> Any:
    return v.model_dump(mode="json") if isinstance(v, BaseModel) else v


def _slug(s: str) -> str:
    return re.sub(r"[^\w.-]+", "_", s).strip("_") or "doc"


def json_schema(schema: Any) -> dict:
    """A JSON Schema dict from a dict, a pydantic model class or a path to a JSON file."""
    if isinstance(schema, type) and issubclass(schema, BaseModel):
        return schema.model_json_schema()
    if isinstance(schema, (str, Path)):
        return json.loads(Path(schema).read_text())
    return schema


class Dataset:
    """One eval dataset. Create with ``create_dataset``; open an existing one with ``get_dataset``."""

    def __init__(self, folder: Path):
        self.folder = Path(folder)
        self.config: dict = yaml.safe_load((self.folder / "evals.yaml").read_text()) or {}
        self.name: str = self.config.get("name") or self.folder.name

    # ------------------------------------------------------------ files
    @property
    def schema(self) -> dict:
        return json.loads((self.folder / (self.config.get("schema") or "schema.json")).read_text())

    @property
    def instructions(self) -> Optional[str]:
        return self.config.get("instructions")

    def save_config(self) -> None:
        (self.folder / "evals.yaml").write_text(yaml.safe_dump(self.config, sort_keys=False, allow_unicode=True))

    def _path(self, file: str) -> Path:
        p = Path(file)
        return p if p.is_absolute() else self.folder / p

    # ------------------------------------------------------------ examples
    def examples(self) -> list[dict]:
        f = self.folder / "examples.jsonl"
        return [json.loads(line) for line in f.read_text().splitlines() if line.strip()] if f.exists() else []

    def _write(self, rows: list[dict]) -> None:
        (self.folder / "examples.jsonl").write_text("".join(json.dumps(r, ensure_ascii=False, default=str) + "\n"
                                                            for r in rows))

    def add_example(self, file: Union[str, Path], expected: Any, metadata: Optional[dict] = None,
                    id: Optional[str] = None, copy: bool = False, source: str = "manual") -> dict:
        """Add one document and its true values. ``expected`` may hold only the fields you know: only those are
        scored. An example with the same id is replaced. ``copy=True`` copies the document into the dataset."""
        src = Path(file)
        if not src.is_file():
            raise FileNotFoundError(f"no such document: {src}")
        expected = _plain(expected)
        if not isinstance(expected, dict) or not expected:
            raise ValueError("expected must be a non-empty object of true values, by schema field")
        ex_id = _slug(id or src.stem)
        stored = str(src.resolve())
        if copy:
            (self.folder / "files").mkdir(exist_ok=True)
            dest = self.folder / "files" / f"{ex_id}{src.suffix.lower()}"
            if src.resolve() != dest.resolve():
                shutil.copy2(src, dest)
            stored = f"files/{dest.name}"
        ex = {"id": ex_id, "file": stored, "expected": expected, "metadata": metadata or {}, "source": source,
              "added": time.strftime("%Y-%m-%dT%H:%M:%S")}
        self._write([r for r in self.examples() if r["id"] != ex_id] + [ex])
        return ex

    def cases(self, limit: Optional[int] = None) -> list[dict]:
        """The examples in the shape the runner takes."""
        schema, out = self.schema, []
        for ex in self.examples():
            out.append({"id": ex["id"], "file": str(self._path(ex["file"])), "schema": schema, "gold": ex["expected"],
                        "only": list(ex["expected"]),  # true values may cover some fields only: score those
                        "meta": ex.get("metadata") or {},
                        **({"instructions": self.instructions} if self.instructions else {})})
        return out[:limit] if limit else out

    # ------------------------------------------------------------ capture and feedback
    def pending(self) -> list[dict]:
        d = self.folder / "pending"
        return sorted((json.loads(p.read_text()) for p in d.glob("*.json")), key=lambda r: r["time"]) if d.exists() else []

    def capture(self, run_id: str, file: Union[str, Path], output: Any, filename: Optional[str] = None) -> Optional[dict]:
        """Keep one extraction as a candidate. It is scored only after ``add_feedback`` gives its true values."""
        cfg = {**CAPTURE_DEFAULTS, **(self.config.get("capture") or {})}
        sample = float(os.environ.get("READANYDOC_EVAL_SAMPLE") or cfg["sample"])
        d = self.folder / "pending"
        d.mkdir(exist_ok=True)
        if random.random() >= sample or len(list(d.glob("*.json"))) >= int(cfg["max_pending"]):
            return None
        src = Path(file)
        name = Path(filename or src.name)
        dest = d / f"{run_id}{name.suffix.lower()}"
        shutil.copy2(src, dest)
        rec = {"id": run_id, "file": f"pending/{dest.name}", "name": name.name, "output": _plain(output),
               "sha256": hashlib.sha256(dest.read_bytes()).hexdigest(), "time": time.strftime("%Y-%m-%dT%H:%M:%S")}
        (d / f"{run_id}.json").write_text(json.dumps(rec, ensure_ascii=False, default=str))
        return rec

    def add_feedback(self, run_id: str, expected: Any = None, correct: Optional[bool] = None,
                     metadata: Optional[dict] = None) -> Optional[dict]:
        """Turn a captured extraction into an example.

        ``expected``: the true values, for the fields you checked (only those are scored). ``correct=True``: a person
        confirmed the whole output, so the output becomes the true values (``expected`` overrides single fields).
        ``correct=False`` with no ``expected`` drops the candidate. An output is never used as truth by itself."""
        p = self.folder / "pending" / f"{run_id}.json"
        if not p.exists():
            raise KeyError(f"no captured extraction {run_id!r} in eval set {self.name!r}")
        rec = json.loads(p.read_text())
        doc = self.folder / rec["file"]
        expected = _plain(expected)
        if expected is None and not correct:
            p.unlink()
            doc.unlink(missing_ok=True)
            return None
        output = rec.get("output") if isinstance(rec.get("output"), dict) else {}
        truth = {**output, **(expected or {})} if correct else dict(expected or {})
        from ..bench import grade
        wrong = [r["path"] for r in grade.score(expected, output)["fields"] if not r["ok"]] if expected else []
        (self.folder / "files").mkdir(exist_ok=True)
        ex_id = _slug(f"{Path(rec.get('name') or run_id).stem}-{run_id[:8]}")
        dest = self.folder / "files" / f"{ex_id}{doc.suffix}"
        shutil.move(str(doc), dest)
        p.unlink()
        return self.add_example(dest, truth, {**(metadata or {}), "run_id": run_id, "corrected": wrong},
                                id=ex_id, copy=True, source="feedback")


def create_dataset(name: str, schema: Any, instructions: Optional[str] = None, description: Optional[str] = None,
                   path: Optional[Union[str, Path]] = None, exist_ok: bool = False) -> Dataset:
    """A new, empty eval dataset. ``schema``: a JSON Schema dict, a pydantic model class or a JSON file."""
    folder = root(path) / _slug(name)
    if (folder / "evals.yaml").exists():
        if exist_ok:
            return Dataset(folder)
        raise FileExistsError(f"eval set {name!r} already exists at {folder}")
    folder.mkdir(parents=True, exist_ok=True)
    (folder / "schema.json").write_text(json.dumps(json_schema(schema), indent=1))
    cfg = {"name": _slug(name), **({"description": description} if description else {}), "schema": "schema.json",
           "instructions": instructions, "fields": {}, "capture": dict(CAPTURE_DEFAULTS)}
    (folder / "evals.yaml").write_text(yaml.safe_dump(cfg, sort_keys=False, allow_unicode=True))
    return Dataset(folder)


def get_dataset(name: str, path: Optional[Union[str, Path]] = None) -> Dataset:
    folder = root(path) / _slug(name)
    if not (folder / "evals.yaml").exists():
        raise KeyError(f"no eval set {name!r} in {root(path)} (readanydoc evals list)")
    return Dataset(folder)


def list_datasets(path: Optional[Union[str, Path]] = None) -> list[Dataset]:
    r = root(path)
    return [Dataset(p.parent) for p in sorted(r.glob("*/evals.yaml"))] if r.exists() else []


def new_run_id() -> str:
    return uuid.uuid4().hex


def capture_extraction(eval_set: Optional[str], run_id: str, file: Union[str, Path], schema: dict, output: Any,
                       instructions: Optional[str] = None, filename: Optional[str] = None) -> None:
    """Called by ``readanydoc.extract``. Never raises: capturing must not break an extraction."""
    name = eval_set or os.environ.get("READANYDOC_EVAL_SET")
    if not name:
        return
    try:
        ds = create_dataset(name, schema, instructions, exist_ok=True)
        ds.capture(run_id, file, output, filename)
    except Exception as e:  # noqa: BLE001
        import warnings
        warnings.warn(f"readanydoc evals: could not capture this extraction for {name!r}: {e}", stacklevel=2)


def add_feedback(run_id: str, expected: Any = None, correct: Optional[bool] = None, eval_set: Optional[str] = None,
                 metadata: Optional[dict] = None, path: Optional[Union[str, Path]] = None) -> Optional[dict]:
    """Give the true values for a captured extraction (``result.id``). Looks in every eval set unless one is named."""
    sets = [get_dataset(eval_set, path)] if eval_set else list_datasets(path)
    for ds in sets:
        if (ds.folder / "pending" / f"{run_id}.json").exists():
            return ds.add_feedback(run_id, expected, correct, metadata)
    raise KeyError(f"no captured extraction {run_id!r} (was it captured with eval_set=..., and not sampled out?)")
