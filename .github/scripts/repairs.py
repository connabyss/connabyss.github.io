"""Build repairs/index.html, the Repair log: bugs fixed in other people's code.

Two inputs:
- every pull request of CH's merged into someone else's repo (GitHub search),
  minus list entries like awesome-* repos, which aren't fixes
- repairs/landed.json: fixes a maintainer landed as CH's own commits and then closed the PR (search can't
  see those as merged), each with the commit link
- repairs/evidence.json: hand-picked fixes with real before/after pictures. They
  show big at the top with a drag seam, and can be listed before they merge
  (marked "waiting on review").

It fills repairs/template.html and writes repairs/index.html. No AI, no API key,
standard library only. Run it by hand with --dry-run to print the rows.
"""
import html
import json
import os
import re
import sys
import urllib.parse
import urllib.request
from pathlib import Path

OWNER = "connabyss"
ROOT = Path(__file__).resolve().parents[2] / "repairs"
SKIP_REPO = re.compile(r"awesome", re.I)
PREFIX = re.compile(r"^(?:fix|feat|test|tests|refactor|chore|docs|perf)(?:\([^)]*\))?!?:\s*", re.I)
KINDS = (("test", re.compile(r"^(?:[\w./-]+: )?(?:tests?(?:\(|:|\s)|add regression tests|cover |pin )", re.I)),
         ("tidy", re.compile(r"^(?:refactor|chore)(?:\(|:)", re.I)))


def fetch(url):
    req = urllib.request.Request(url, headers={"User-Agent": "repair-log", "Accept": "application/vnd.github+json"})
    if os.environ.get("GITHUB_TOKEN"):
        req.add_header("Authorization", "Bearer " + os.environ["GITHUB_TOKEN"])
    with urllib.request.urlopen(req, timeout=30) as r:
        return json.loads(r.read().decode("utf-8"))


def merged_prs(fetch=fetch):
    """All of CH's merged PRs on other people's repos, newest first."""
    q = f"is:pr is:merged author:{OWNER} -user:{OWNER}"
    out, page = [], 1
    while True:
        url = "https://api.github.com/search/issues?" + urllib.parse.urlencode(
            {"q": q, "sort": "created", "order": "desc", "per_page": 100, "page": page})
        items = fetch(url)["items"]
        out += items
        if len(items) < 100:
            break
        page += 1
    rows = []
    for it in out:
        repo = "/".join(it["repository_url"].split("/")[-2:])
        if SKIP_REPO.search(repo):
            continue
        rows.append({"date": (it.get("pull_request", {}).get("merged_at") or it["closed_at"])[:10],
                     "repo": repo, "pr": it["number"], "title": it["title"], "url": it["html_url"]})
    rows.sort(key=lambda r: (r["date"], r["pr"]), reverse=True)
    return rows


def kind(title):
    for name, rx in KINDS:
        if rx.search(title):
            return name
    return "fix"


def tidy_title(title):
    t = PREFIX.sub("", title.strip())
    t = re.sub(r"\s*\(#\d+\)$", "", t)  # "(#65)" issue refs at the end
    return t[:1].upper() + t[1:]


def seam(ev, first):
    e = {k: html.escape(str(v), quote=True) for k, v in ev.items()}
    url = f"https://github.com/{e['repo']}/pull/{e['pr']}"
    status = "merged" if ev.get("merged") else "waiting on review"
    load = "eager" if first else "lazy"
    return f"""<figure class="ev">
<div class="seam" style="--cut:50%">
<img src="{e['after']}" alt="After: {e['alt_after']}" width="1440" height="780" loading="{load}">
<div class="cut"><img src="{e['before']}" alt="Before: {e['alt_before']}" width="1440" height="780" loading="{load}"></div>
<div class="line" aria-hidden="true"></div>
<input type="range" min="0" max="100" value="50" aria-label="Slide between before and after">
</div>
<figcaption><p><b>Before</b> {e['before_note']}</p><p><b>After</b> {e['after_note']}</p></figcaption>
<p class="what">{e['what']} {e['how']} <a href="{url}">{e['project']} pull request #{e['pr']}</a>, {status}.</p>
</figure>"""


def row(r, waiting=False):
    project = html.escape(r["repo"].split("/")[1])
    title = html.escape(tidy_title(r["title"]))
    k = kind(r["title"])
    status = "waiting" if waiting else "merged"
    return (f'<tr class="{status}"><td class="d">{r["date"][5:]}</td><td class="p">{project}</td>'
            f'<td class="t">{title}</td><td class="k">{k}</td>'
            f'<td class="s"><a href="{html.escape(r["url"])}">{status} · #{r["pr"]}</a></td></tr>')


def build(template, rows, evidence, today, landed=()):
    rows = sorted(list(rows) + [x for x in landed if (x["repo"], x["pr"]) not in {(r["repo"], r["pr"]) for r in rows}],
                  key=lambda r: (r["date"], r["pr"]), reverse=True)
    merged_ids = {(r["repo"], r["pr"]) for r in rows}
    for ev in evidence:
        ev["merged"] = (ev["repo"], ev["pr"]) in merged_ids
    waiting = [{"date": ev.get("date", today), "repo": ev["repo"], "pr": ev["pr"],
                "title": ev.get("title", ev["what"]), "url": f"https://github.com/{ev['repo']}/pull/{ev['pr']}"}
               for ev in evidence if not ev["merged"] and ev.get("title")]
    table = "\n".join([row(w, waiting=True) for w in waiting] + [row(r) for r in rows])
    projects = len({r["repo"] for r in rows})
    out = template.replace("<!-- evidence -->", "\n".join(seam(e, i == 0) for i, e in enumerate(evidence)))
    out = out.replace("<!-- rows -->", table)
    out = out.replace("<!-- count -->", f"{len(rows)} merged pull requests in {projects} projects")
    out = out.replace("<!-- updated -->", today)
    return out


def main(argv):
    from datetime import datetime, timezone
    today = datetime.now(timezone.utc).strftime("%Y-%m-%d")
    rows = merged_prs()
    evidence = json.loads((ROOT / "evidence.json").read_text(encoding="utf-8"))
    landed = json.loads((ROOT / "landed.json").read_text(encoding="utf-8"))
    page = build((ROOT / "template.html").read_text(encoding="utf-8"), rows, evidence, today, landed)
    if "--dry-run" in argv:
        for r in rows:
            print(r["date"], r["repo"], r["pr"], kind(r["title"]), tidy_title(r["title"]))
        return 0
    old = (ROOT / "index.html").read_text(encoding="utf-8") if (ROOT / "index.html").exists() else ""
    if re.sub(r"Updated \d{4}-\d\d-\d\d", "", old) == re.sub(r"Updated \d{4}-\d\d-\d\d", "", page):
        print("No new repairs.")  # don't commit a date-only change
        return 0
    (ROOT / "index.html").write_text(page, encoding="utf-8")
    print(f"Wrote {len(rows)} rows.")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
