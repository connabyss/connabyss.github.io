"""Fill in an accurate <lastmod> for every URL in sitemap.xml.

Google uses <lastmod> only when it is accurate (and ignores priority/changefreq):
https://developers.google.com/search/docs/crawling-indexing/sitemaps/build-sitemap

- Pages served from this repo (the home page): the date of the last commit that changed
  their file, so a sitemap-only commit never moves the home page's date.
- Other GitHub Pages sites (each game's own repo): the Last-Modified header the site sends.

Writes sitemap.xml only when a date changed. Prints what it did. Standard library only.
"""
import email.utils
import re
import subprocess
import sys
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
SITEMAP = ROOT / "sitemap.xml"
HOME = "https://connabyss.github.io/"
LOCAL = {HOME: "index.html", HOME + "repairs/": "repairs/index.html"}  # URLs served from this repo -> their file


def local_date(path):
    out = subprocess.run(["git", "log", "-1", "--format=%cs", "--", path], cwd=ROOT,
                         capture_output=True, text=True, check=True).stdout.strip()
    return out or None


def remote_date(url):
    req = urllib.request.Request(url, method="HEAD", headers={"User-Agent": "sitemap-lastmod"})
    try:
        with urllib.request.urlopen(req, timeout=20) as r:
            header = r.headers.get("Last-Modified")
    except Exception as e:  # keep the old date if the site can't be reached
        print(f"  can't reach {url}: {e}")
        return None
    if not header:
        return None
    return email.utils.parsedate_to_datetime(header).date().isoformat()


def update(text, date_for):
    def fix(m):
        url = m.group(1)
        old = re.search(r"<lastmod>([^<]*)</lastmod>", m.group(0))
        new = date_for(url) or (old.group(1) if old else None)
        if not new:
            return f"<url><loc>{url}</loc></url>"
        return f"<url><loc>{url}</loc><lastmod>{new}</lastmod></url>"
    return re.sub(r"<url><loc>([^<]+)</loc>(?:<lastmod>[^<]*</lastmod>)?</url>", fix, text)


def date_for(url):
    return local_date(LOCAL[url]) if url in LOCAL else remote_date(url)


def main():
    old = SITEMAP.read_text(encoding="utf-8")
    new = update(old, date_for)
    if new == old:
        print("sitemap.xml: dates already current")
        return 0
    SITEMAP.write_text(new, encoding="utf-8")
    print("sitemap.xml: dates updated")
    return 0


if __name__ == "__main__":
    sys.exit(main())
