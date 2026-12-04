"""US tax forms (W-2, 1099-NEC, W-9) filled with made-up values, so the answer key is the values themselves.

The blank forms are the IRS's own fillable PDFs for tax year 2024 (US government works, public domain), checked by
hash. Each case fills one form's fields with values drawn from a seeded random generator (names, companies and
numbers are invented; social security numbers use area 666, which is never issued), renders the page to an image
with the values drawn in, and keeps the values as the answer key. Half the cases are clean renders (PNG); the other
half are made to look scanned: grey, slightly rotated, blurred, noisy, saved as a low-quality JPEG. Checkboxes
(W-2 box 13, the W-9 tax classification, 1099-NEC box 2) are scored as true or false.

Rendering uses pikepdf and pypdfium2, both ReadAnyDoc dependencies. The same seed gives the same values on every
machine; the pixels can differ slightly (PDFium version, the scan noise), which does not change the answer key.
"""

from __future__ import annotations

import random
from pathlib import Path
from typing import Any, Optional

from . import fetch

VERSION = "v1"
IRS = "https://www.irs.gov/pub/irs-prior/"
FORMS = {  # form: (file, sha256 when the set was made, page with the recipient's copy)
    "w2": ("fw2--2024.pdf", "318af9431e372ef7b92c478ef76355312de70f09ac92072d48cdd025080ef526", 3),
    "1099nec": ("f1099nec--2024.pdf", "807913ea46c20c35741f1eb6c79d78c6da37dfd5389eff94a2beb308d239fef3", 3),
    "w9": ("fw9--2024.pdf", "2d420cbb4123dcf1fb82595b2359cfbb5d81f00b9df9d359fcc7af361d093f53", 0),
}
PER_FORM = 20

_FIRST = ["James", "Maria", "Wei", "Aisha", "Carlos", "Priya", "Liam", "Olga", "Kenji", "Fatima", "Noah", "Elena",
          "Tomasz", "Grace", "Ahmed", "Sofia", "Dmitri", "Hannah", "Mateo", "Chloe", "Ravi", "Ingrid"]
_LAST = ["Okafor", "Lindqvist", "Ramirez", "Chen", "Kowalski", "Patel", "Fitzgerald", "Nakamura", "Haddad",
         "Moreau", "Brennan", "Castellano", "Ivanova", "Osei", "Whitaker", "Delgado", "Sorensen", "Abernathy"]
_CO1 = ["Northwind", "Bluegate", "Cedar Ridge", "Ironleaf", "Silver Lake", "Harborview", "Redstone", "Maple & Finch",
        "Summit Peak", "Copperline", "Brightwater", "Old Mill"]
_CO2 = ["Tooling", "Logistics", "Dental Group", "Bakery", "Analytics", "Builders", "Freight", "Media", "Health Partners",
        "Software", "Hardware", "Catering"]
_CO3 = ["LLC", "Inc.", "Co.", "Corp.", "LLP", "Ltd."]
_STREETS = ["Oak St", "Maple Ave", "Industrial Pkwy", "Lakeview Dr", "Commerce Blvd", "2nd Ave", "Elm Ct",
            "Harbor Rd", "Pine Ridge Ln", "Main St", "Sunset Blvd", "Willow Way"]
_CITIES = [("Columbus", "OH", "43215"), ("Boise", "ID", "83702"), ("Tucson", "AZ", "85701"), ("Raleigh", "NC", "27601"),
           ("Madison", "WI", "53703"), ("Spokane", "WA", "99201"), ("Albany", "NY", "12207"), ("Austin", "TX", "78701"),
           ("Denver", "CO", "80202"), ("Portland", "ME", "04101"), ("Omaha", "NE", "68102"), ("Fresno", "CA", "93721")]
_BOX12 = ["D", "DD", "W", "E", "C", "AA"]


def _money(r: random.Random, lo: float, hi: float) -> float:
    return round(r.uniform(lo, hi), 2)


def _printed(r: random.Random, x: float) -> str:
    return f"{x:,.2f}" if r.random() < 0.5 else f"{x:.2f}"


def _person(r: random.Random) -> tuple[str, str]:
    first = r.choice(_FIRST)
    return (first + (f" {chr(65 + r.randrange(26))}" if r.random() < 0.4 else ""), r.choice(_LAST))


def _company(r: random.Random, suffix: Optional[str] = None) -> str:
    return f"{r.choice(_CO1)} {r.choice(_CO2)} {suffix or r.choice(_CO3)}"


def _street(r: random.Random) -> str:
    return f"{r.randint(10, 9899)} {r.choice(_STREETS)}" + (f" Suite {r.randint(100, 950)}" if r.random() < 0.3 else "")


def _city(r: random.Random) -> str:
    c, s, z = r.choice(_CITIES)
    return f"{c}, {s} {z}"


def _ssn(r: random.Random) -> str:
    return f"666-{r.randint(10, 99)}-{r.randint(1000, 9999)}"


def _ein(r: random.Random) -> str:
    return f"{r.randint(10, 98)}-{r.randint(1000000, 9999999)}"


def w2(r: random.Random) -> tuple[dict, dict, dict]:
    """(text fields, checkboxes, answer key) for a W-2, Copy B."""
    first, last = _person(r)
    employer = _company(r)
    emp_street, emp_city = _street(r), _city(r)
    ee_street, ee_city = _street(r), _city(r)
    wages = _money(r, 18000, 240000)
    ss_wages = min(wages, 168600.0)
    med_wages = wages
    retirement = r.random() < 0.5
    box12 = []
    for code in r.sample(_BOX12, r.randint(0, 3)):
        box12.append({"code": code, "amount": _money(r, 200, 9000)})
    st = r.choice(_CITIES)[1]
    state = {"state": st, "employer_state_id": f"{r.randint(100000, 999999)}-{r.randint(10, 99)}",
             "state_wages": wages, "state_income_tax": round(wages * r.uniform(0.02, 0.06), 2),
             "local_wages": None, "local_income_tax": None, "locality_name": None}
    if r.random() < 0.35:
        state.update(local_wages=wages, local_income_tax=round(wages * 0.015, 2),
                     locality_name=r.choice(["DENVER", "OMAHA", "AUSTIN", "BOISE", "TUCSON", "ALBANY", "FRESNO"]))
    gold = {
        "employee_ssn": _ssn(r), "employer_ein": _ein(r), "employer_name": employer,
        "employer_address": f"{emp_street}, {emp_city}", "control_number": f"{r.randint(0, 99999):05d}",
        "employee_first_name_and_initial": first, "employee_last_name": last,
        "employee_address": f"{ee_street}, {ee_city}",
        "wages_tips_other_compensation": wages, "federal_income_tax_withheld": round(wages * r.uniform(0.08, 0.22), 2),
        "social_security_wages": ss_wages, "social_security_tax_withheld": round(ss_wages * 0.062, 2),
        "medicare_wages_and_tips": med_wages, "medicare_tax_withheld": round(med_wages * 0.0145, 2),
        "social_security_tips": _money(r, 300, 6000) if r.random() < 0.2 else None,
        "allocated_tips": _money(r, 100, 2000) if r.random() < 0.15 else None,
        "dependent_care_benefits": _money(r, 500, 5000) if r.random() < 0.2 else None,
        "nonqualified_plans": _money(r, 1000, 20000) if r.random() < 0.1 else None,
        "box_12": box12, "statutory_employee": r.random() < 0.1, "retirement_plan": retirement,
        "third_party_sick_pay": r.random() < 0.1, "state_and_local": [state],
    }
    g, p = gold, lambda x: "" if x is None else _printed(r, x)
    text = {"f2_01": g["employee_ssn"], "f2_02": g["employer_ein"],
            "f2_03": f"{employer}\n{emp_street}\n{emp_city}", "f2_04": g["control_number"],
            "f2_05": first, "f2_06": last, "f2_08": f"{ee_street}\n{ee_city}",
            "f2_09": p(wages), "f2_10": p(g["federal_income_tax_withheld"]), "f2_11": p(ss_wages),
            "f2_12": p(g["social_security_tax_withheld"]), "f2_13": p(med_wages), "f2_14": p(g["medicare_tax_withheld"]),
            "f2_15": p(g["social_security_tips"]), "f2_16": p(g["allocated_tips"]),
            "f2_18": p(g["dependent_care_benefits"]), "f2_19": p(g["nonqualified_plans"]),
            "f2_29": st, "f2_30": state["employer_state_id"], "f2_33": p(state["state_wages"]),
            "f2_35": p(state["state_income_tax"]), "f2_37": p(state["local_wages"]),
            "f2_39": p(state["local_income_tax"]), "f2_41": state["locality_name"] or ""}
    for i, b in enumerate(box12):
        text[f"f2_{20 + 2 * i}"], text[f"f2_{21 + 2 * i}"] = b["code"], p(b["amount"])
    boxes = {"c2_2": g["statutory_employee"], "c2_3": g["retirement_plan"], "c2_4": g["third_party_sick_pay"]}
    return text, boxes, gold


def nec(r: random.Random) -> tuple[dict, dict, dict]:
    """(text fields, checkboxes, answer key) for a 1099-NEC, Copy B."""
    payer, street, city = _company(r), _street(r), _city(r)
    phone = f"({r.randint(201, 989)}) 555-{r.randint(100, 199):04d}"
    first, last = _person(r)
    comp = _money(r, 600, 150000)
    st = r.choice(_CITIES)[1] if r.random() < 0.6 else None
    gold = {
        "corrected": r.random() < 0.1, "calendar_year": "2024", "payer_name": payer,
        "payer_address": f"{street}, {city}", "payer_phone": phone, "payer_tin": _ein(r), "recipient_tin": _ssn(r),
        "recipient_name": f"{first} {last}", "recipient_street_address": _street(r), "recipient_city_state_zip": _city(r),
        "account_number": f"{r.choice('ABCDEFGHJK')}{r.randint(100000, 999999)}" if r.random() < 0.5 else None,
        "nonemployee_compensation": comp, "direct_sales_over_5000": r.random() < 0.15,
        "federal_income_tax_withheld": round(comp * 0.24, 2) if r.random() < 0.25 else None,
        "state": [{"state_tax_withheld": round(comp * 0.04, 2), "state_payer_state_number": f"{st} {r.randint(1000000, 9999999)}",
                   "state_income": comp}] if st else [],
    }
    g, p = gold, lambda x: "" if x is None else _printed(r, x)
    text = {"f2_1": "2024","f2_2": f"{payer}\n{street}\n{city}\n{phone}", "f2_3": g["payer_tin"],
            "f2_4": g["recipient_tin"], "f2_5": g["recipient_name"], "f2_6": g["recipient_street_address"],
            "f2_7": g["recipient_city_state_zip"], "f2_8": g["account_number"] or "", "f2_9": p(comp),
            "f2_10": p(g["federal_income_tax_withheld"])}
    if st:
        s = g["state"][0]
        text.update({"f2_11": p(s["state_tax_withheld"]), "f2_13": s["state_payer_state_number"],
                     "f2_15": p(s["state_income"])})
    return text, {"c2_1": g["corrected"], "c2_3": g["direct_sales_over_5000"]}, gold


_W9_CLASSES = ["individual_sole_proprietor", "c_corporation", "s_corporation", "partnership", "trust_estate", "llc",
               "other"]


def w9(r: random.Random) -> tuple[dict, dict, dict]:
    """(text fields, checkboxes, answer key) for a W-9, page 1."""
    cls = r.choice(_W9_CLASSES)
    person = cls == "individual_sole_proprietor"
    first, last = _person(r)
    suffix = {"c_corporation": "Inc.", "s_corporation": "Corp.", "partnership": "LLP", "trust_estate": "Trust",
              "llc": "LLC", "other": "Association"}.get(cls)
    name = f"{first} {last}" if person else _company(r, suffix)
    gold = {
        "name": name, "business_name": (_company(r) if person and r.random() < 0.4 else None),
        "tax_classification": cls, "llc_tax_classification": r.choice("CSP") if cls == "llc" else None,
        "other_classification": "Nonprofit association" if cls == "other" else None,
        "has_foreign_partners": cls in ("partnership", "trust_estate", "llc") and r.random() < 0.3,
        "exempt_payee_code": str(r.randint(1, 13)) if not person and r.random() < 0.4 else None,
        "fatca_exemption_code": r.choice("ABCDEFGHIJKLM") if not person and r.random() < 0.2 else None,
        "address": _street(r), "city_state_zip": _city(r),
        "requester_name_and_address": None, "account_numbers": None,
        "ssn": _ssn(r) if person else None, "ein": None if person else _ein(r),
    }
    if r.random() < 0.4:
        gold["requester_name_and_address"] = f"{_company(r)}, {_street(r)}, {_city(r)}"
    if r.random() < 0.3:
        gold["account_numbers"] = f"{r.randint(10000, 99999)}-{r.randint(100, 999)}"
    g = gold
    text = {"f1_01": name, "f1_02": g["business_name"] or "", "f1_03": g["llc_tax_classification"] or "",
            "f1_04": g["other_classification"] or "", "f1_05": g["exempt_payee_code"] or "",
            "f1_06": g["fatca_exemption_code"] or "", "f1_07": g["address"], "f1_08": g["city_state_zip"],
            "f1_09": (g["requester_name_and_address"] or "").replace(", ", "\n", 1), "f1_10": g["account_numbers"] or ""}
    if g["ssn"]:
        text.update(dict(zip(["f1_11", "f1_12", "f1_13"], g["ssn"].split("-"))))
    else:
        text.update(dict(zip(["f1_14", "f1_15"], g["ein"].split("-"))))
    boxes = {f"c1_1[{i}]": cls == c for i, c in enumerate(_W9_CLASSES)}
    boxes["c1_2"] = g["has_foreign_partners"]
    return text, boxes, gold


_MAKERS = {"w2": w2, "1099nec": nec, "w9": w9}

_S = {"type": ["string", "null"]}
_N = {"type": ["number", "null"]}
_B = {"type": "boolean"}
SCHEMAS = {
    "w2": {"type": "object", "description": "Form W-2, Wage and Tax Statement", "properties": {
        "employee_ssn": {**_S, "description": "box a"}, "employer_ein": {**_S, "description": "box b"},
        "employer_name": {**_S, "description": "box c, the name only"},
        "employer_address": {**_S, "description": "box c, street, city, state and ZIP"},
        "control_number": {**_S, "description": "box d"},
        "employee_first_name_and_initial": {**_S, "description": "box e"}, "employee_last_name": _S,
        "employee_address": {**_S, "description": "box f"},
        "wages_tips_other_compensation": {**_N, "description": "box 1"},
        "federal_income_tax_withheld": {**_N, "description": "box 2"},
        "social_security_wages": {**_N, "description": "box 3"},
        "social_security_tax_withheld": {**_N, "description": "box 4"},
        "medicare_wages_and_tips": {**_N, "description": "box 5"}, "medicare_tax_withheld": {**_N, "description": "box 6"},
        "social_security_tips": {**_N, "description": "box 7"}, "allocated_tips": {**_N, "description": "box 8"},
        "dependent_care_benefits": {**_N, "description": "box 10"}, "nonqualified_plans": {**_N, "description": "box 11"},
        "box_12": {"type": "array", "description": "box 12a-12d, the filled ones", "items": {
            "type": "object", "properties": {"code": {"type": "string"}, "amount": {"type": "number"}}}},
        "statutory_employee": {**_B, "description": "box 13, checked"},
        "retirement_plan": {**_B, "description": "box 13, checked"},
        "third_party_sick_pay": {**_B, "description": "box 13, checked"},
        "state_and_local": {"type": "array", "description": "boxes 15-20, one item per filled line", "items": {
            "type": "object", "properties": {"state": _S, "employer_state_id": _S, "state_wages": _N,
                                             "state_income_tax": _N, "local_wages": _N, "local_income_tax": _N,
                                             "locality_name": _S}}},
    }},
    "1099nec": {"type": "object", "description": "Form 1099-NEC, Nonemployee Compensation", "properties": {
        "corrected": {**_B, "description": "the CORRECTED box is checked"}, "calendar_year": _S,
        "payer_name": _S, "payer_address": {**_S, "description": "street, city, state and ZIP"}, "payer_phone": _S,
        "payer_tin": _S, "recipient_tin": _S, "recipient_name": _S, "recipient_street_address": _S,
        "recipient_city_state_zip": _S, "account_number": _S,
        "nonemployee_compensation": {**_N, "description": "box 1"},
        "direct_sales_over_5000": {**_B, "description": "box 2 is checked"},
        "federal_income_tax_withheld": {**_N, "description": "box 4"},
        "state": {"type": "array", "description": "boxes 5-7, one item per filled line", "items": {
            "type": "object", "properties": {"state_tax_withheld": _N, "state_payer_state_number": _S,
                                             "state_income": _N}}},
    }},
    "w9": {"type": "object", "description": "Form W-9, Request for Taxpayer Identification Number", "properties": {
        "name": {**_S, "description": "line 1"}, "business_name": {**_S, "description": "line 2"},
        "tax_classification": {"type": ["string", "null"], "enum": _W9_CLASSES + [None],
                               "description": "the box checked on line 3a"},
        "llc_tax_classification": {**_S, "description": "C, S or P, entered for an LLC"},
        "other_classification": {**_S, "description": "the text entered next to Other"},
        "has_foreign_partners": {**_B, "description": "the line 3b box is checked"},
        "exempt_payee_code": _S, "fatca_exemption_code": _S,
        "address": {**_S, "description": "line 5"}, "city_state_zip": {**_S, "description": "line 6"},
        "requester_name_and_address": _S, "account_numbers": {**_S, "description": "line 7"},
        "ssn": {**_S, "description": "Part I, as 123-45-6789"}, "ein": {**_S, "description": "Part I, as 12-3456789"},
    }},
}


def _fill(src: Path, page: int, text: dict, boxes: dict) -> Any:
    import pikepdf
    pdf = pikepdf.open(src)
    if "/XFA" in pdf.Root.AcroForm:
        del pdf.Root.AcroForm["/XFA"]  # the AcroForm fields are drawn, not the XFA copy
    pdf.Root.AcroForm.NeedAppearances = True
    for a in pdf.pages[page].get("/Annots", []):
        name = str(a.get("/T", ""))
        short = name[:-3] if name.endswith("[0]") else name
        if short in text and text[short]:
            a.V = pikepdf.String(text[short])
            if "/AP" in a:
                del a["/AP"]
        key = name if name in boxes else short
        if key in boxes and "/AP" in a:
            on = next(k for k in a.AP.N.keys() if k != "/Off")
            a.AS = a.V = pikepdf.Name(on if boxes[key] else "/Off")
    return pdf


def _render(pdf: Any, page: int, scan: bool, r: random.Random) -> Any:
    import io

    import pypdfium2 as pdfium
    from PIL import Image, ImageFilter, ImageOps
    buf = io.BytesIO()
    pdf.save(buf)
    doc = pdfium.PdfDocument(buf.getvalue())
    doc.init_forms()
    img = doc[page].render(scale=(150 if scan else 200) / 72, may_draw_forms=True).to_pil().convert("RGB")
    doc.close()
    box = ImageOps.invert(img.convert("L")).getbbox()
    if box:
        pad = 40
        img = img.crop((max(0, box[0] - pad), max(0, box[1] - pad), min(img.width, box[2] + pad),
                        min(img.height, box[3] + pad)))
    if not scan:
        return img
    g = img.convert("L").rotate(r.uniform(-1.5, 1.5), resample=Image.BICUBIC, expand=True, fillcolor=235)
    g = g.filter(ImageFilter.GaussianBlur(r.uniform(0.4, 0.9)))
    return Image.blend(g, Image.effect_noise(g.size, 48), r.uniform(0.06, 0.12))


def case_ids() -> list[tuple[str, int]]:
    """Forms interleaved (W-2, 1099-NEC, W-9, W-2...), so a small sample has every form."""
    return [(f, i) for i in range(PER_FORM) for f in FORMS]


def make(form: str, i: int) -> tuple[Path, dict]:
    """The image of case ``i`` of ``form`` (made once, then cached) and its answer key."""
    r = random.Random(f"readanydoc-taxforms-{VERSION}-{form}-{i}")
    text, boxes, gold = _MAKERS[form](r)
    scan = (i + list(FORMS).index(form)) % 2 == 1
    dest = fetch.root() / "synthetic" / "tax-forms" / VERSION / f"{form}_{i:03d}.{'jpg' if scan else 'png'}"
    if not (dest.exists() and dest.stat().st_size > 0):
        name, sha, page = FORMS[form]
        src = fetch.pinned_file(IRS + name, fetch.root() / "irs" / name, sha)
        img = _render(_fill(src, page, text, boxes), page, scan, r)
        dest.parent.mkdir(parents=True, exist_ok=True)
        img.save(dest, **({"quality": 55} if scan else {}))
    return dest, gold


def load(limit: Optional[int]) -> list[dict]:
    out = []
    for form, i in case_ids()[:limit] if limit else case_ids():
        path, gold = make(form, i)
        out.append({"id": f"{form}_{i:03d}", "file": str(path), "schema": SCHEMAS[form], "gold": gold,
                    "meta": {"form": form, "scan": path.suffix == ".jpg"}})
    return out
