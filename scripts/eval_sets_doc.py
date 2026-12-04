"""Write docs/guides/eval-sets.md from the catalogue (readanydoc/bench/catalog.py), so the page cannot drift.

    uv run python scripts/eval_sets_doc.py          # rewrite the page
    uv run python scripts/eval_sets_doc.py --check  # exit 1 when the page is out of date (used by a test)
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "research" / "benchmarks"))
from hf_export import CREDIT, SKIP  # noqa: E402

from readanydoc.bench import catalog  # noqa: E402

SHORT = {"sec-filings": "CC-BY-NC-4.0 (PDFs); public domain (answers)", "sec-10k": "CC-BY-NC-4.0 (PDFs); public domain (answers)",
         "forms": "Non-commercial research use (FUNSD)", "tax-forms": "Public domain (IRS); invented values"}
HF = "https://huggingface.co/datasets/arpitpatel25/readanydoc-evals"
PAGE = Path(__file__).resolve().parents[1] / "docs" / "guides" / "eval-sets.md"


def page() -> str:
    sets = list(catalog.SETS.values())
    table = "\n".join(f"| [`{s.id}`](#{s.id}) | {s.doc_type} | {s.documents} | {SHORT.get(s.id) or s.licence.split(' (')[0]} |"
                      for s in sets)
    parts = []
    for s in sets:
        on_hf = (f"On Hugging Face: [`{s.id}`]({HF}/viewer/{s.id})." if s.id not in SKIP
                 else f"Not on Hugging Face ({SKIP[s.id]}); it runs from its source.")
        parts.append(f"""### {s.id}

{s.title}. {s.what}

- **Documents:** {s.documents} ({s.doc_type})
- **Made by:** {CREDIT[s.id][0]} ([{CREDIT[s.id][1]}]({s.source}))
- **Licence:** {s.licence}
- **Run it:** `readanydoc evals run {s.id}`{f" (a sample of {s.default_limit} by default; `--limit` for more)" if s.default_limit < s.documents else ""}
- {on_hf}
{f"- **Note:** {s.note}" if s.note else ""}""".rstrip())
    return f"""# Public eval sets

<!-- written by scripts/eval_sets_doc.py from readanydoc/bench/catalog.py: edit there, not here -->

{len(sets)} public sets of documents with true values, by document type. Each is scored by code against its answer
key, never by a model, and is pinned to a fixed revision of its source so a score can be reproduced.

```bash
readanydoc evals list                         # these sets, and your own
readanydoc evals run tax-forms --limit 10     # downloads on first use, shows the cost, asks, then scores
readanydoc evals run tax-forms --outputs ./my_parser_results    # score any parser's saved results, no model call
```

The same documents (the first 50 of the larger sets), in one format, are on Hugging Face as
[**ReadAnyDoc Evals**]({HF}) for use without ReadAnyDoc:

```python
from datasets import load_dataset
ds = load_dataset("arpitpatel25/readanydoc-evals", "tax-forms", split="test")
```

These sets were made by the people credited below; ReadAnyDoc adds a schema per document type, one format and the
scorer. Each keeps its own licence, and **several allow research or non-commercial use only**: check before you use
one. To build a set from your own documents instead, see [Eval sets from your own documents](evals.md); for how
runs, costs and reports work, see [Test it yourself](testing.md).

| Set | Document type | Documents | Licence |
|---|---|---|---|
{table}

## The sets

{chr(10).join(p + chr(10) for p in parts)}"""


if __name__ == "__main__":
    text = page()
    if "--check" in sys.argv:
        sys.exit(0 if PAGE.exists() and PAGE.read_text() == text else 1)
    PAGE.write_text(text)
    print(f"wrote {PAGE}")
