"""Add the Cloudflare Web Analytics beacon to every page of the assembled site.

The site is served by GitHub Pages, not through Cloudflare's proxy, so Cloudflare cannot inject the beacon itself.
The token is public by design (it is in every page's HTML). Usage: python3 scripts/web_analytics.py _site
"""
import pathlib
import sys

TOKEN = "077bdfda06504d1490cf8b134177476b"
SNIPPET = ("<!-- Cloudflare Web Analytics --><script defer src='https://static.cloudflareinsights.com/beacon.min.js' "
           "data-cf-beacon='{\"token\": \"%s\"}'></script><!-- End Cloudflare Web Analytics -->" % TOKEN)


def main(root: str) -> None:
    added = 0
    for page in pathlib.Path(root).rglob("*.html"):
        text = page.read_text(encoding="utf-8", errors="ignore")
        if "cloudflareinsights.com/beacon" in text or "</body>" not in text:
            continue
        i = text.rfind("</body>")
        page.write_text(text[:i] + SNIPPET + text[i:], encoding="utf-8")
        added += 1
    print(f"web analytics beacon added to {added} pages")


if __name__ == "__main__":
    main(sys.argv[1])
