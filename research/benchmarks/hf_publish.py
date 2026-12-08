"""Write the dataset card for a folder made by ``hf_export.py`` and upload it to Hugging Face.

    uv run --with huggingface_hub python research/benchmarks/hf_publish.py --dir DIR --repo USER/readanydoc-evals [--upload]

Without ``--upload`` only the card (``README.md``) is written, to read before publishing. Needs a login with write
access (``hf auth login``).
"""
import argparse
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
from hf_export import CREDIT, SKIP  # noqa: E402

from readanydoc.bench import catalog  # noqa: E402


def card(sets: dict, repo: str) -> str:
    order = [s for s in catalog.SETS if s in sets]
    configs = "\n".join(f"- config_name: {s}\n  data_files:\n  - split: test\n    path: data/{s}/test-*.parquet" for s in order)
    docs, pages = sum(sets[s]["documents"] for s in order), sum(sets[s]["pages"] for s in order)
    rows = "\n".join(
        f"| `{s}` | {sets[s]['doc_type']} | {sets[s]['documents']} | {sets[s]['pages']:,} | {CREDIT[s][0]} "
        f"([{CREDIT[s][1]}]({sets[s]['source']})) | {sets[s]['licence']} |" for s in order)
    what = "\n".join(f"- **`{s}`**: {sets[s]['what']}" for s in order)
    left = "\n".join(f"- **`{s}`** ({CREDIT[s][1]}, by {CREDIT[s][0]}): {why}. Source: {catalog.get(s).source}. "
                     f"It runs from its source with `readanydoc evals run {s}`." for s, why in SKIP.items())
    langs = "\n".join(f"- {x}" for x in ["en"] + (["zh", "ja", "es", "fr", "it", "de", "pt"] if "forms-multilingual" in sets else []))
    return f"""---
pretty_name: ReadAnyDoc Evals
language:
{langs}
license: other
license_name: mixed-see-each-config
license_link: https://huggingface.co/datasets/{repo}#licences-and-credit
task_categories:
- document-question-answering
- image-to-text
tags:
- document-extraction
- document-parsing
- ocr
- pdf
- benchmark
- structured-extraction
size_categories:
- n<1K
configs:
{configs}
---

# ReadAnyDoc Evals

{docs:,} documents ({pages:,} pages) of {len(order)} kinds, each with a JSON Schema to extract into and the true values, for
measuring document extraction. Every answer is checked **by code** against the true values. No AI judge.

It brings existing public sets into one shape. The documents and labels were made by the people credited
[below](#licences-and-credit); what is added here is one schema per document type, one row format, and a scorer.
Collected by [ReadAnyDoc](https://github.com/arpitpatel25/ReadAnyDoc), an open-source document parser.

```python
import json
from datasets import load_dataset

ds = load_dataset("{repo}", "tax-forms", split="test")
row = ds[0]
open(row["filename"], "wb").write(row["document"])     # the PDF or image
schema, expected = json.loads(row["schema"]), json.loads(row["expected"])
```

## What is in it

{what}

## One row

| Column | |
|---|---|
| `id` | the example's id |
| `filename`, `document` | the document as published by its source: its name and its bytes (PDF, PNG or JPEG) |
| `pages` | number of pages |
| `schema` | the JSON Schema to extract into (a JSON string) |
| `expected` | the true values (a JSON string). Values may cover only part of the schema: score those |
| `instructions` | instructions given with the schema, when the set has them |
| `alternatives` | other accepted values, by field path, when the set has them |
| `scorer` | `fields`: compare `expected` with the output field by field. `sec`: `expected` holds the numbers the company itself filed with the SEC (XBRL), by concept |
| `document_type`, `source`, `licence` | what the document is, where it came from, and its licence |

## Scoring

Compare an output with `expected` as documents print values, not as strings: numbers within 0.5% whatever the format
(`$1,575.00`, `1.575,00`, `(200)`), dates as the same day whatever the format, text without case, spacing and
punctuation, list rows paired before comparing. Two numbers per run: **values found** (of the true values, how many
are in the output) and **right** (of the output's values, how many are true).

The scorer is open source and works on any parser's output:

```python
from readanydoc.evals import FieldMatch                  # pip install readanydoc
FieldMatch()(output, json.loads(row["expected"])).score
```

Or run a whole set, with a report of every wrong value:

```bash
readanydoc evals run tax-forms                          # ReadAnyDoc
readanydoc evals run tax-forms --outputs ./my_parser    # results you already have, from any parser
```

`readanydoc evals run` reads each set from its original source at a pinned revision; this dataset holds the same
documents (the first {max(sets[s]['documents'] for s in order)} of the larger sets) for use without ReadAnyDoc.

## Licences and credit

Each config keeps the licence of its source, and every row carries it. **Several configs allow research or
non-commercial use only.** If you use a config, cite its authors.

| Config | Documents | Rows | Pages | Made by | Licence |
|---|---|---|---|---|---|
{rows}

Not included:

{left}

`tax-forms` is generated: the IRS's own blank fillable forms, filled with invented values (no real person or
company; social security numbers start with 666, which is never issued), half rendered to look scanned. The values
written into each form are its true values.

`sec-filings` and `sec-10k` need no hand labels: the true values are the numbers each company tagged in its own
filing (SEC XBRL, public domain), matched to the PDF by accession number.

`registration-forms` and `ad-buy-forms` are public US government filings (Department of Justice FARA, Federal
Communications Commission) annotated by Google Research; their true values come from OCR text and carry a few OCR
errors.

If you are an author of a source set and want something changed or removed, open a discussion on this dataset or an
issue at https://github.com/arpitpatel25/ReadAnyDoc/issues.

## Versions

Tagged revisions do not change, so a score can be reproduced: load with `revision="v1"`.
"""


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--dir", required=True)
    ap.add_argument("--repo", required=True)
    ap.add_argument("--upload", action="store_true")
    ap.add_argument("--tag", default="v1")
    a = ap.parse_args()
    d = Path(a.dir)
    sets = json.loads((d / "sets.json").read_text())
    (d / "README.md").write_text(card(sets, a.repo))
    print(f"card written: {d / 'README.md'} ({len(sets)} configs)")
    if not a.upload:
        return 0
    from huggingface_hub import HfApi
    api = HfApi()
    api.create_repo(a.repo, repo_type="dataset", exist_ok=True)
    api.upload_folder(repo_id=a.repo, repo_type="dataset", folder_path=str(d), allow_patterns=["README.md", "data/**"],
                      commit_message=f"ReadAnyDoc Evals {a.tag}".strip())
    if a.tag:  # --tag "" uploads without tagging (a partial upload)
        api.create_tag(a.repo, tag=a.tag, repo_type="dataset", exist_ok=True)
    print(f"https://huggingface.co/datasets/{a.repo}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
