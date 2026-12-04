"""readanydoc.evals: no network and no model call (saved outputs are scored)."""
import json

import pypdfium2 as pdfium
import pytest

from readanydoc import evals
from readanydoc.cli import main


@pytest.fixture()
def world(tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    monkeypatch.delenv("READANYDOC_EVALS_DIR", raising=False)
    monkeypatch.delenv("READANYDOC_EVAL_SET", raising=False)
    docs = tmp_path / "invoices"
    docs.mkdir()
    for n in ("inv-1", "inv-2", "inv-3"):
        pdf = pdfium.PdfDocument.new()
        pdf.new_page(200, 200)
        pdf.save(str(docs / f"{n}.pdf"))
    (tmp_path / "export.csv").write_text(
        "File,Invoice No,inv_total,Issued,internal_note\n"
        "inv-1.pdf,INV-1,\"1,575.00\",01/03/2026,x\n"
        "inv-2,INV-2,80,2026-03-02,\n"
        "inv-9.pdf,INV-9,1,2026-01-01,\n")
    outs = tmp_path / "outs"
    outs.mkdir()
    (outs / "inv-1.json").write_text(json.dumps({"invoice_no": "inv-1", "total": 1575, "issued": "2026-03-01"}))
    (outs / "inv-2.json").write_text(json.dumps({"result": [{"invoice_no": {"value": "INV-2", "citations": []},
                                                             "total": {"value": 81, "citations": []}}]}))
    return tmp_path


SCHEMA = {"type": "object", "properties": {"invoice_no": {"type": "string"}, "total": {"type": "number"},
                                           "issued": {"type": "string"}}}


def test_init_drafts_the_mapping_and_matches_documents(world):
    r = evals.init("inv", world / "invoices", world / "export.csv", schema=SCHEMA)
    assert r["examples"] == 2
    assert r["fields"] == {"Invoice No": "invoice_no", "inv_total": "total", "Issued": "issued"}
    assert r["unmapped_columns"] == ["internal_note"]
    assert r["truth_without_document"] == ["inv-9.pdf"] and r["documents_without_truth"] == ["inv-3.pdf"]
    ex = {e["id"]: e["expected"] for e in r["dataset"].examples()}
    assert ex["inv-1"] == {"invoice_no": "INV-1", "total": "1,575.00", "issued": "01/03/2026"}


def test_init_again_keeps_a_corrected_mapping_and_other_examples(world):
    ds = evals.init("inv", world / "invoices", world / "export.csv", schema=SCHEMA)["dataset"]
    ds.add_example(world / "invoices" / "inv-3.pdf", {"total": 5})
    ds.config["fields"]["internal_note"] = "issued"
    ds.config["fields"]["Issued"] = None
    ds.save_config()
    r = evals.init("inv", world / "invoices", world / "export.csv")
    assert r["fields"]["internal_note"] == "issued" and "Issued" in r["unmapped_columns"]
    assert {e["id"] for e in r["dataset"].examples()} == {"inv-1", "inv-2", "inv-3"}


def test_init_without_a_schema_writes_one(world):
    ds = evals.init("inv", world / "invoices", world / "export.csv")["dataset"]
    props = ds.schema["properties"]
    assert props["inv_total"]["type"] == ["number", "null"] and props["invoice_no"]["type"] == ["string", "null"]


def test_run_scores_saved_outputs(world):
    evals.init("inv", world / "invoices", world / "export.csv", schema=SCHEMA)
    s = evals.run("inv", outputs=world / "outs")
    row = s["systems"]["outputs-outs"]
    assert row["ran"] == 2 and s["score"] == pytest.approx(4 / 6)  # inv-2: total wrong, issued missing
    wrong = {(w["example"], w["field"]) for w in evals.failures(s["out"])}
    assert wrong == {("inv-2", "total"), ("inv-2", "issued")}
    assert evals.latest_report("inv").name == "report.html"
    with pytest.raises(AssertionError, match="inv-2: total expected '80', got 81"):
        evals.assert_eval("inv", 0.9, outputs=world / "outs")
    assert evals.assert_eval("inv", 0.5, outputs=world / "outs")["score"] > 0.5


def test_capture_is_scored_only_after_feedback(world):
    ds = evals.create_dataset("live", SCHEMA)
    a, b, c = evals.new_run_id(), evals.new_run_id(), evals.new_run_id()
    for rid in (a, b, c):
        evals.capture_extraction("live", rid, world / "invoices" / "inv-1.pdf", SCHEMA,
                                 {"invoice_no": "INV-1", "total": 1500})
    assert len(ds.pending()) == 3 and ds.examples() == []
    ex = evals.add_feedback(a, expected={"total": 1575})                 # a correction: only that field is truth
    assert ex["expected"] == {"total": 1575} and ex["metadata"]["corrected"] == ["total"] and ex["source"] == "feedback"
    ex = evals.add_feedback(b, correct=True)                             # a person confirmed the whole output
    assert ex["expected"] == {"invoice_no": "INV-1", "total": 1500} and ex["metadata"]["corrected"] == []
    assert evals.add_feedback(c, correct=False) is None                  # dropped
    assert ds.pending() == [] and len(ds.examples()) == 2
    assert all((ds.folder / e["file"]).is_file() for e in ds.examples())
    with pytest.raises(KeyError):
        evals.add_feedback(a, expected={"total": 1})


def test_capture_follows_the_environment_and_limits(world, monkeypatch):
    monkeypatch.setenv("READANYDOC_EVAL_SET", "auto")
    evals.capture_extraction(None, evals.new_run_id(), world / "invoices" / "inv-1.pdf", SCHEMA, {"total": 1})
    ds = evals.get_dataset("auto")
    assert len(ds.pending()) == 1
    ds.config["capture"]["max_pending"] = 1
    ds.save_config()
    evals.capture_extraction(None, evals.new_run_id(), world / "invoices" / "inv-2.pdf", SCHEMA, {"total": 2})
    assert len(evals.get_dataset("auto").pending()) == 1
    monkeypatch.setenv("READANYDOC_EVAL_SAMPLE", "0")
    evals.capture_extraction("other", evals.new_run_id(), world / "invoices" / "inv-2.pdf", SCHEMA, {"total": 2})
    assert evals.get_dataset("other").pending() == []


def test_scorers():
    s = evals.FieldMatch()({"total": "1,575.00", "issued": "March 1, 2026", "who": "x"}, {"total": 1575.0, "issued": "2026-03-01", "who": "y"})
    assert s.score == pytest.approx(2 / 3) and s.metadata["wrong"] == [{"field": "who", "expected": "y", "got": "x"}]
    assert evals.ValueMatch()("£1,575", 1575).score == 1.0
    t = evals.TableMatch()([{"d": "b", "a": "2"}, {"d": "a", "a": "1.0"}], [{"d": "a", "a": 1}, {"d": "b", "a": 3}])
    assert t.score == 0.75 and t.metadata["wrong"][0]["field"] == "[1].a"
    assert t.as_dict()["key"] == "table_match"


def test_cli(world, capsys):
    assert main(["evals", "init", "inv", "--docs", "invoices", "--truth", "export.csv"]) == 0
    assert main(["evals", "add", "inv", "--doc", "invoices/inv-3.pdf", "--expected", '{"inv_total": 9}']) == 0
    assert main(["evals", "run", "inv", "--outputs", "outs", "--fail-under", "99"]) == 1
    out = capsys.readouterr().out
    assert "3 examples" in out and "no model call" in out and "FAILED" in out
    assert main(["evals", "run", "inv", "--outputs", "outs", "--fail-under", "10"]) == 0
    assert main(["evals", "view", "inv", "--no-open"]) == 0
    assert main(["evals", "list"]) == 0
    assert "inv " in capsys.readouterr().out


def test_dates_in_the_forms_documents_print_them():
    for printed in ("28-Mar-2026", "28 Mar 2026", "March 28, 2026", "28th March 26", "2026/03/28", "28.03.2026"):
        assert evals.ValueMatch()(printed, "2026-03-28").score == 1.0, printed
    assert evals.ValueMatch()("29-Mar-2026", "2026-03-28").score == 0.0


def test_partial_truth_scores_only_its_fields(world):
    ds = evals.create_dataset("part", SCHEMA)
    ds.add_example(world / "invoices" / "inv-1.pdf", {"total": 1575})
    row = evals.run("part", outputs=world / "outs")["systems"]["outputs-outs"]
    assert row["recall"] == 1.0 and row["precision"] == 1.0  # invoice_no and issued are not judged


def test_the_public_sets_page_matches_the_catalogue():
    import subprocess
    import sys
    from pathlib import Path
    root = Path(__file__).resolve().parents[2]
    assert subprocess.run([sys.executable, str(root / "scripts" / "eval_sets_doc.py"), "--check"]).returncode == 0, \
        "docs/guides/eval-sets.md is out of date: uv run python scripts/eval_sets_doc.py"
