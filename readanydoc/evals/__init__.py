"""Eval sets for document extraction: turn your own documents and records into a test set, keep it growing, and
score any parser on it by code. Everything stays on your machine.

    readanydoc evals init my-invoices --docs ./invoices --truth export.csv   # documents + the values you hold
    readanydoc evals run my-invoices                                         # ReadAnyDoc on it, scored
    readanydoc evals run my-invoices --outputs ./other_parser_results        # score results you already have
    readanydoc evals view my-invoices                                        # the report
    readanydoc evals list                                                    # your sets and the public ones

Python:

    from readanydoc import evals
    evals.init("my-invoices", docs="./invoices", truth="export.csv")
    evals.run("my-invoices")["score"]

    # capture from live use, confirm later
    r = readanydoc.extract("invoice.pdf", Invoice, eval_set="my-invoices")   # or READANYDOC_EVAL_SET=my-invoices
    evals.add_feedback(r.id, expected={"total": 1575.0})                     # the checked value becomes an example

    # scorers on their own, in any eval tool
    from readanydoc.evals import FieldMatch
    FieldMatch()(output, expected).score

    # in a test suite
    evals.assert_eval("my-invoices", min_score=0.95)

A captured extraction is never scored until feedback gives its true values: a parser's own output is not an
answer key. Public sets are downloaded on first use, pinned to a fixed revision (``readanydoc.bench.catalog``).
"""

from __future__ import annotations

from ..bench import catalog as _catalog
from .importer import draft_mapping, infer_schema, init, read_truth
from .runs import SavedOutputs, assert_eval, failures, latest_report, prepare, run, run_prepared
from .scorers import FieldMatch, Score, TableMatch, ValueMatch
from .store import (Dataset, add_feedback, capture_extraction, create_dataset, get_dataset, list_datasets,
                    new_run_id, root)


def public_sets() -> list[dict]:
    """The public eval sets (id, document type, documents, licence, source)."""
    return [s.info() for s in _catalog.SETS.values()]


def pull(name: str, limit: int | None = None) -> int:
    """Download a public set into the cache (pinned revision); returns the number of documents ready."""
    ts = _catalog.get(name)
    return len(ts.load(limit if limit is not None else ts.default_limit))


__all__ = ["Dataset", "FieldMatch", "SavedOutputs", "Score", "TableMatch", "ValueMatch", "add_feedback",
           "assert_eval", "capture_extraction", "create_dataset", "draft_mapping", "failures", "get_dataset",
           "infer_schema", "init", "latest_report", "list_datasets", "new_run_id", "prepare", "public_sets", "pull",
           "read_truth", "root", "run", "run_prepared"]
