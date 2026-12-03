#!/usr/bin/env python3
"""Give each docs page in the built sitemap the date its source file last changed in git.

mkdocs writes the build date on every URL, so all pages look changed every day and the dates tell crawlers nothing.
Usage: python3 scripts/sitemap_dates.py build/docs/sitemap.xml   (needs full git history: fetch-depth 0)
A page whose source cannot be found keeps the date mkdocs gave it.
"""
import pathlib, re, subprocess, sys

DOCS = pathlib.Path("docs")
BASE = "https://readanydoc.com/docs/"


def source(url):
    rel = url[len(BASE):].strip("/")
    for cand in ([DOCS / "index.md"] if not rel else [DOCS / f"{rel}.md", DOCS / rel / "index.md", DOCS / f"{rel}/README.md"]):
        if cand.exists():
            return cand
    return None


def changed(path):
    out = subprocess.run(["git", "log", "-1", "--format=%cs", "--", str(path)], capture_output=True, text=True).stdout.strip()
    return out or None


def main(sitemap):
    p = pathlib.Path(sitemap)
    xml = p.read_text()
    fixed = 0

    def repl(m):
        nonlocal fixed
        src = source(m.group(1))
        day = changed(src) if src else None
        if not day:
            return m.group(0)
        fixed += 1
        return re.sub(r"<lastmod>[^<]*</lastmod>", f"<lastmod>{day}</lastmod>", m.group(0))

    xml = re.sub(r"<url>\s*<loc>([^<]+)</loc>.*?</url>", repl, xml, flags=re.S)
    p.write_text(xml)
    print(f"sitemap dates: {fixed} pages dated from git")


if __name__ == "__main__":
    main(sys.argv[1] if len(sys.argv) > 1 else "build/docs/sitemap.xml")
