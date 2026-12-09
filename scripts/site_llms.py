"""Publish the files AI agents and crawlers look for at the site root.

    python3 scripts/site_llms.py _site

Writes llms.txt (the repo's llms.txt with repo-relative links made absolute), llms-full.txt (llms.txt followed by the
text of the documentation pages an assistant is most likely to need) and SKILL.md (the agent skill shipped in the
plugin). Run by the site workflow after the site is assembled.
"""
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
REPO = "https://github.com/arpitpatel25/ReadAnyDoc/blob/main/"
TREE = "https://github.com/arpitpatel25/ReadAnyDoc/tree/main/"
DOCS = "https://readanydoc.com/docs/"
# Folders of docs/ that go into llms-full.txt, in reading order.
FULL = ["index.md", "get-started", "guides", "use-cases", "compare", "concepts", "migrate", "resources", "examples"]


def absolute(text: str) -> str:
    def fix(m):
        label, target = m.group(1), m.group(2)
        if re.match(r"(https?:|mailto:|#)", target):
            return m.group(0)
        return f"[{label}]({(TREE if target.endswith('/') else REPO) + target})"
    return re.sub(r"\[([^\]]+)\]\(([^)\s]+)\)", fix, text)


def page_url(md: Path) -> str:
    rel = md.relative_to(ROOT / "docs").with_suffix("")
    parts = list(rel.parts)
    if parts[-1] == "index":
        parts = parts[:-1]
    return DOCS + "/".join(parts) + ("/" if parts else "")


def strip_front_matter(text: str) -> str:
    return re.sub(r"\A---\n.*?\n---\n", "", text, flags=re.S).strip()


def main(out: str) -> None:
    site = Path(out)
    llms = absolute((ROOT / "llms.txt").read_text())
    (site / "llms.txt").write_text(llms)

    pages = []
    for entry in FULL:
        p = ROOT / "docs" / entry
        pages += [p] if p.is_file() else sorted(p.rglob("*.md")) if p.is_dir() else []
    parts = [llms.rstrip(), "\n\n# Full documentation\n"]
    for md in pages:
        parts.append(f"\n\n---\nSource: {page_url(md)}\n\n{strip_front_matter(md.read_text())}\n")
    (site / "llms-full.txt").write_text("".join(parts))
    # Agents also try the docs folder (a coding agent asked for /docs/llms.txt on 6 Dec and got a 404).
    if (site / "docs").is_dir():
        (site / "docs" / "llms.txt").write_text(llms)
        (site / "docs" / "llms-full.txt").write_text("".join(parts))

    skill = ROOT / "plugins/readanydoc/skills/read-documents/SKILL.md"
    if skill.exists():
        (site / "SKILL.md").write_text(skill.read_text())
        # Agent-skills discovery index (same shape Reducto serves): lets agents find SKILL.md from the domain alone.
        import hashlib, json
        text = (site / "SKILL.md").read_bytes()
        index = {"$schema": "https://schemas.agentskills.io/discovery/0.2.0/schema.json",
                 "skills": [{"name": "read-documents",
                             "description": "Read, parse or extract data from PDFs, scans, photos and Office files with ReadAnyDoc "
                                            "(open source, Apache-2.0): Markdown, tables and typed fields with the page and box each value came from.",
                             "type": "skill-md", "url": "https://readanydoc.com/SKILL.md",
                             "digest": "sha256:" + hashlib.sha256(text).hexdigest()}]}
        wk = site / ".well-known" / "agent-skills"
        wk.mkdir(parents=True, exist_ok=True)
        (wk / "index.json").write_text(json.dumps(index, indent=2) + "\n")
    print(f"llms.txt {len(llms)} bytes, llms-full.txt {sum(len(p) for p in parts)} bytes, {len(pages)} pages")


if __name__ == "__main__":
    main(sys.argv[1])
