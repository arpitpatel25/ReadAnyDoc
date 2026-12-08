"""Build the public eval sets as one Hugging Face dataset (one config per set), from the catalogue.

    uv run --with pyarrow python research/benchmarks/hf_export.py --out DIR [--limit 50] [--only a,b]

Every row is self-contained: the document's bytes, the JSON Schema, the true values, and where the document came
from and under which licence. Sets whose licence does not clearly allow re-hosting (``SKIP``) are left out and
listed on the dataset card with their source. No model is called. Upload: ``hf_publish.py``.
"""
import argparse
import json
import sys
from pathlib import Path

from readanydoc.bench import catalog, systems

SKIP = {"forms": "FUNSD's licence (non-commercial, research and educational use) does not clearly allow re-hosting"}
# who made each source set, for the card
CREDIT = {
    "invoices": ("InvoiceParser Pro", "invoice-extraction-benchmark"),
    "receipts": ("NAVER CLOVA", "CORD v2"),
    "financial-reports": ("Contextual AI", "ExtractBench"), "credit-agreements": ("Contextual AI", "ExtractBench"),
    "research-papers": ("Contextual AI", "ExtractBench"), "resumes": ("Contextual AI", "ExtractBench"),
    "sports-results": ("Contextual AI", "ExtractBench"),
    "long-documents": ("micro1", "LongExtract-Bench"),
    "contracts": ("The Atticus Project", "CUAD"),
    "sec-filings": ("Patronus AI (PDFs) and the US SEC (answer key)", "FinanceBench + SEC XBRL company facts"),
    "sec-10k": ("Patronus AI (PDFs) and the US SEC (answer key)", "FinanceBench + SEC XBRL company facts"),
    "forms": ("Jaume, Ekenel and Thiran (EPFL)", "FUNSD"),
    "forms-multilingual": ("Microsoft Research Asia", "XFUND"),
    "registration-forms": ("Google Research", "VRDU"), "ad-buy-forms": ("Google Research", "VRDU"),
    "tax-forms": ("US Internal Revenue Service (blank forms); values invented by ReadAnyDoc", "IRS forms W-2, 1099-NEC, W-9"),
}
def export(ts, limit: int, out: Path) -> dict:
    import pyarrow as pa
    import pyarrow.parquet as pq
    table = pa.schema([("id", pa.string()), ("filename", pa.string()), ("document", pa.binary()), ("pages", pa.int32()),
                       ("schema", pa.string()), ("expected", pa.string()), ("instructions", pa.string()),
                       ("alternatives", pa.string()), ("scorer", pa.string()), ("document_type", pa.string()),
                       ("source", pa.string()), ("licence", pa.string())])
    cases = ts.load(min(ts.documents, limit))
    rows, size = [], 0
    for c in cases:
        data = Path(c["file"]).read_bytes()
        size += len(data)
        rows.append({"id": c["id"], "filename": Path(c["file"]).name, "document": data,
                     "pages": systems.pages_of(c["file"]), "schema": json.dumps(c["schema"], ensure_ascii=False),
                     "expected": json.dumps(c["gold"], ensure_ascii=False), "instructions": c.get("instructions"),
                     "alternatives": json.dumps(c["alternatives"], ensure_ascii=False) if c.get("alternatives") else None,
                     "scorer": c.get("scorer") or "fields", "document_type": ts.doc_type, "source": ts.source,
                     "licence": ts.licence})
    d = out / ts.id
    d.mkdir(parents=True, exist_ok=True)
    pq.write_table(pa.Table.from_pylist(rows, schema=table), d / "test-00000-of-00001.parquet", compression="zstd",
                   row_group_size=8)
    return {"id": ts.id, "documents": len(rows), "available": ts.documents, "pages": sum(r["pages"] for r in rows),
            "mb": round(size / 1e6, 1), "title": ts.title, "what": ts.what, "doc_type": ts.doc_type,
            "licence": ts.licence, "source": ts.source, "note": ts.note}


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", required=True)
    ap.add_argument("--limit", type=int, default=50)
    ap.add_argument("--only")
    a = ap.parse_args()
    out = Path(a.out)
    only = set(a.only.split(",")) if a.only else None
    done = json.loads((out / "sets.json").read_text()) if (out / "sets.json").exists() else {}
    for ts in catalog.SETS.values():
        if ts.id in SKIP or (only and ts.id not in only) or (not only and ts.id in done):
            continue
        try:
            info = export(ts, a.limit, out / "data")
        except Exception as e:  # noqa: BLE001 - one set failing must not lose the others
            print(f"{ts.id}: FAILED {type(e).__name__}: {e}", flush=True)
            continue
        done[ts.id] = info
        (out / "sets.json").write_text(json.dumps(done, indent=1))
        print(f"{ts.id}: {info['documents']} documents, {info['pages']} pages, {info['mb']} MB", flush=True)
    return 0


if __name__ == "__main__":
    sys.exit(main())
