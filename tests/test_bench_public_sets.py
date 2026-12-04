"""The public test sets added in the catalogue: loaders on tiny synthetic fixtures, answer keys scored against
themselves. No network and no model calls."""
import gzip
import io
import json
import zipfile

import pytest

from readanydoc.bench import catalog, fetch, grade, sec, taxforms


@pytest.fixture(autouse=True)
def _cache(tmp_path, monkeypatch):
    monkeypatch.setenv("READANYDOC_BENCH_DATA", str(tmp_path / "cache"))


def _png(path):
    from PIL import Image
    path.parent.mkdir(parents=True, exist_ok=True)
    Image.new("RGB", (20, 20), "white").save(path)
    return path


def _self_score(case):
    s = grade.score_case(case, case["gold"])
    assert s["expected"] > 0 and s["recall"] == 1.0 and s["precision"] == 1.0
    assert grade.schema_errors(case["gold"], case["schema"], nulls_ok=True) == []


# ---------------------------------------------------------------- forms (FUNSD, XFUND)

FORM = [{"id": 0, "label": "question", "text": "Name:", "linking": [[0, 1]]},
        {"id": 1, "label": "answer", "text": "A.  Example", "linking": [[0, 1]]},
        {"id": 2, "label": "question", "text": "Fax:", "linking": [[2, 3]]},
        {"id": 3, "label": "answer", "text": "$", "linking": [[2, 3]]},              # nothing to find: left out
        {"id": 4, "label": "header", "text": "MEMO", "linking": [[4, 0]]},            # not a question
        {"id": 5, "label": "question", "text": "Options", "linking": [[5, 6], [5, 7], [8, 5]]},
        {"id": 6, "label": "answer", "text": "Yes", "linking": []},
        {"id": 7, "label": "answer", "text": "No", "linking": []},
        {"id": 8, "label": "other", "text": "x", "linking": []}]


def test_form_pairs_are_question_answer_links():
    assert catalog._form_pairs(FORM) == {"fields": [{"key": "Name:", "value": "A. Example"},
                                                    {"key": "Options", "value": "Yes"},
                                                    {"key": "Options", "value": "No"}]}


def test_funsd_loader(tmp_path, monkeypatch):
    monkeypatch.setattr(catalog, "_zip_names", lambda url, cache: [
        "dataset/testing_data/annotations/b.json", "dataset/testing_data/annotations/a.json",
        "dataset/training_data/annotations/c.json"])

    def member(url, name, dest):
        assert catalog.FUNSD_REV in url
        if name.endswith(".json"):
            dest.parent.mkdir(parents=True, exist_ok=True)
            dest.write_text(json.dumps({"form": FORM}))
            return dest
        return _png(dest)
    monkeypatch.setattr(fetch, "zip_member", member)
    cases = catalog.get("forms").load(None)
    assert [c["id"] for c in cases] == ["funsd_a", "funsd_b"]
    _self_score(cases[0])


def test_xfund_takes_one_form_per_language_in_turn(tmp_path, monkeypatch):
    def get(url, dest, headers=None):
        lang = url.rsplit("/", 1)[1].split(".")[0]
        dest.parent.mkdir(parents=True, exist_ok=True)
        dest.write_text(json.dumps({"documents": [{"id": f"{lang}_val_{i}", "img": {"fname": f"{lang}_val_{i}.jpg"},
                                                   "document": FORM} for i in range(2)]}))
        return dest
    monkeypatch.setattr(fetch, "_get", get)
    monkeypatch.setattr(fetch, "zip_member", lambda url, name, dest: _png(dest))
    cases = catalog.get("forms-multilingual").load(9)
    assert [c["meta"]["language"] for c in cases] == catalog.XFUND_LANGS + ["zh", "ja"]
    assert cases[7]["id"] == "xfund_zh_val_1"
    _self_score(cases[0])


# ---------------------------------------------------------------- VRDU

def _m(text):
    return [text, [0, 0.1, 0.1, 0.2, 0.2], [[0, len(text)]]]


REG = [["registration_num", [_m("3712\n"), _m("3712 ")]], ["registrant_name", [_m("Example Partners\nLLP\n")]],
       ["foreign_principle_name", [_m("Ministry of Examples\n")]],
       ["file_date", [_m("Subscribed and sworn\n3rd day of\nOctober\n1978\n")]]]
ADBUY = [["advertiser", [_m("Friends of Example\n")]], ["gross_amount", [_m("$5,625.00\n")]],
         ["flight_from", [_m("12/30/19 ")]], ["flight_to", [_m("no date here\n")]],
         [["channel", "program_desc", "program_start_date", "sub_amount"],
          [[_m("9\n"), _m("Morning News 6am\n"), _m("02/17/20 "), _m("$160.00\n")]]]]


def test_vrdu_answer_keys():
    assert catalog._vrdu_gold(REG) == {"registration_number": "3712", "registrant_name": "Example Partners LLP",
                                       "foreign_principal_name": "Ministry of Examples", "file_date": "October 3 1978"}
    g = catalog._vrdu_gold(ADBUY)
    assert g == {"advertiser": "Friends of Example", "gross_amount": 5625.0, "flight_from": "12/30/19",
                 "line_items": [{"channel": "9", "program_description": "Morning News 6am", "start_date": "02/17/20",
                                 "amount": 160.0}]}  # an unreadable date is left out
    assert grade.same(g["flight_from"], "2019-12-30") and grade.same("October 3 1978", "1978-10-03")


@pytest.mark.parametrize("text,ok", [("July 16, 2008\n", True), ("March 3,\n1992\n", True), ("7/1/08\n(Date of ", True),
                                     ("oro\n(Date of signature", False)])
def test_vrdu_dates(text, ok):
    assert (catalog._vrdu_date(text) is not None) == ok


@pytest.mark.parametrize("set_id,corpus,ann", [("registration-forms", "registration-form", REG),
                                               ("ad-buy-forms", "ad-buy-form", ADBUY)])
def test_vrdu_loader_follows_the_test_split(tmp_path, monkeypatch, set_id, corpus, ann):
    def github_file(repo, rev, path):
        assert (repo, rev) == (catalog.VRDU_REPO, catalog.VRDU_REV)
        p = tmp_path / "gh" / path
        p.parent.mkdir(parents=True, exist_ok=True)
        if path.endswith(".json"):
            p.write_text(json.dumps({"train": ["x.pdf"], "valid": [], "test": ["b.pdf", "a.pdf"]}))
        elif path.endswith(".jsonl.gz"):
            with gzip.open(p, "wt") as f:
                for name in ("a.pdf", "x.pdf", "b.pdf"):
                    f.write(json.dumps({"filename": name, "ocr": {}, "annotations": ann}) + "\n")
        else:
            p.write_bytes(b"%PDF-1.4\n")
        return p
    monkeypatch.setattr(fetch, "github_file", github_file)
    cases = catalog.get(set_id).load(None)
    assert [c["id"] for c in cases] == ["b", "a"]  # the split's order; training documents left out
    assert cases[0]["file"].endswith(f"{corpus}/main/pdfs/b.pdf")
    _self_score(cases[0])


# ---------------------------------------------------------------- 10-K filings vs SEC XBRL

def test_sec_10k_loader_and_gold(monkeypatch, tmp_path):
    assert len(catalog.SEC_10K) == 20 and all(n.endswith("_2022_10K") for n in catalog.SEC_10K)
    assert len({a for _, a in catalog.SEC_10K.values()}) == 20
    cf = {"facts": {"us-gaap": {"Revenues": {"units": {"USD": [
        {"accn": catalog.SEC_10K["APPLE_2022_10K"][1], "val": 394328000000, "end": "2022-09-24", "form": "10-K"},
        {"accn": "other", "val": 1, "end": "2021-09-25"}]}}}}}
    monkeypatch.setattr(fetch, "sec_companyfacts", lambda cik: cf)
    monkeypatch.setattr(fetch, "github_file", lambda repo, rev, path: tmp_path / path)
    monkeypatch.setattr(catalog, "_eb_schema", lambda folder: {"type": "object"})
    case = catalog.get("sec-10k").load(1)[0]
    assert case["id"] == "APPLE_2022_10K" and case["scorer"] == "sec"
    assert [f["val"] for f in case["gold"]["facts"]] == [394328000000]
    pred = {"income_statement": {"revenue": [{"value": "394,328", "scale": 1000000}]}}
    s = grade.score_case(case, pred)
    assert (s["right"], s["expected"], s["precision"]) == (1, 1, 1.0)
    assert sec.score(case["gold"], {})["recall"] == 0.0


# ---------------------------------------------------------------- tax forms

@pytest.mark.parametrize("form", list(taxforms.FORMS))
def test_tax_form_values_are_reproducible_and_fit_the_schema(form):
    import random
    a = taxforms._MAKERS[form](random.Random("seed-1"))
    b = taxforms._MAKERS[form](random.Random("seed-1"))
    assert a == b
    text, boxes, gold = a
    assert all(isinstance(v, str) for v in text.values()) and all(isinstance(v, bool) for v in boxes.values())
    _self_score({"gold": gold, "schema": taxforms.SCHEMAS[form]})
    assert set(gold) == set(taxforms.SCHEMAS[form]["properties"])
    for p, v in grade.leaves(gold):  # made-up identifiers only
        if p.endswith("ssn") or p == "recipient_tin":
            assert v is None or v.startswith("666-")


def test_tax_forms_interleave_forms_and_conditions():
    ids = taxforms.case_ids()
    assert len(ids) == len(taxforms.FORMS) * taxforms.PER_FORM == catalog.get("tax-forms").documents
    assert [f for f, _ in ids[:3]] == ["w2", "1099nec", "w9"]
    scans = [(i + list(taxforms.FORMS).index(f)) % 2 for f, i in ids[:6]]
    assert 0 < sum(scans) < 6


def _fillable_pdf(path):
    """A one-page PDF with a text field and a checkbox, like the IRS forms."""
    import pikepdf
    pdf = pikepdf.new()
    pdf.add_blank_page(page_size=(300, 200))
    on = pdf.make_stream(b"0 0 0 rg 1 1 8 8 re f")
    off = pdf.make_stream(b"")
    for s in (on, off):
        s.Type, s.Subtype, s.BBox = pikepdf.Name.XObject, pikepdf.Name.Form, [0, 0, 10, 10]
    text = pdf.make_indirect(pikepdf.Dictionary(Type=pikepdf.Name.Annot, Subtype=pikepdf.Name.Widget,
                                                FT=pikepdf.Name.Tx, T=pikepdf.String("f1_01[0]"),
                                                Rect=[20, 120, 280, 150], DA=pikepdf.String("/Helv 12 Tf 0 g")))
    box = pdf.make_indirect(pikepdf.Dictionary(Type=pikepdf.Name.Annot, Subtype=pikepdf.Name.Widget,
                                               FT=pikepdf.Name.Btn, T=pikepdf.String("c1_1[0]"),
                                               Rect=[20, 40, 30, 50], AS=pikepdf.Name.Off,
                                               AP=pikepdf.Dictionary(N=pikepdf.Dictionary({"/1": on, "/Off": off}))))
    pdf.pages[0].Annots = pdf.make_indirect([text, box])
    helv = pikepdf.Dictionary(Type=pikepdf.Name.Font, Subtype=pikepdf.Name.Type1, BaseFont=pikepdf.Name.Helvetica)
    pdf.Root.AcroForm = pikepdf.Dictionary(Fields=[text, box], DA=pikepdf.String("/Helv 12 Tf 0 g"),
                                           DR=pikepdf.Dictionary(Font=pikepdf.Dictionary(Helv=helv)))
    pdf.save(path)
    return path


def test_tax_form_fill_and_render(tmp_path):
    import random
    src = _fillable_pdf(tmp_path / "form.pdf")
    filled = taxforms._fill(src, 0, {"f1_01": "WRITTEN VALUE"}, {"c1_1[0]": True})
    annots = list(filled.pages[0].Annots)
    assert str(annots[0].V) == "WRITTEN VALUE" and str(annots[1].AS) == "/1"
    blank = taxforms._render(taxforms._fill(src, 0, {}, {"c1_1[0]": False}), 0, False, random.Random(0))
    clean = taxforms._render(filled, 0, False, random.Random(0))
    scan = taxforms._render(taxforms._fill(src, 0, {"f1_01": "WRITTEN VALUE"}, {"c1_1[0]": True}), 0, True,
                            random.Random(0))
    assert clean.mode == "RGB" and scan.mode == "L"
    assert blank.getbbox() != clean.getbbox() or list(blank.getdata()) != list(clean.getdata())


def test_tax_forms_refuse_a_changed_blank_form(tmp_path, monkeypatch):
    def get(url, dest, headers=None):
        dest.parent.mkdir(parents=True, exist_ok=True)
        dest.write_bytes(b"not the form")
        return dest
    monkeypatch.setattr(fetch, "_get", get)
    with pytest.raises(RuntimeError, match="has changed"):
        fetch.pinned_file("https://example.org/f.pdf", tmp_path / "f.pdf", "0" * 64)
    assert not (tmp_path / "f.pdf").exists()


# ---------------------------------------------------------------- one member out of a remote zip

def test_zip_member_reads_one_file(tmp_path, monkeypatch):
    buf = io.BytesIO()
    with zipfile.ZipFile(buf, "w", zipfile.ZIP_DEFLATED) as z:
        z.writestr("a/one.txt", "first")
        z.writestr("a/two.txt", "second" * 100)
    monkeypatch.setattr(fetch, "_Ranges", lambda url: io.BytesIO(buf.getvalue()))
    p = fetch.zip_member("https://example.org/x.zip", "a/two.txt", tmp_path / "two.txt")
    assert p.read_text() == "second" * 100
    monkeypatch.setattr(fetch, "_Ranges", lambda url: (_ for _ in ()).throw(AssertionError("fetched again")))
    assert fetch.zip_member("https://example.org/x.zip", "a/two.txt", tmp_path / "two.txt") == p
