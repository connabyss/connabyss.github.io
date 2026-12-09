"""The company of robots, kept up to date by a plain script (no AI). Two jobs:

  lights  For every empty seat in room/seats.json with a "help wanted: build this robot" issue: if that issue was
          closed by a merged pull request from someone other than the maintainer, the seat lights up with their
          name and links to that pull request.
  cards   Earned cards: one SVG per outside contributor, drawn only from their merged pull requests in Bite, Trawl
          and Past Forever, each linking to the proof (cards/<login>.svg + cards/cards.json, shown on /cards/).

  python .github/scripts/company.py lights|cards [--dry-run]     (needs GITHUB_TOKEN for the API rate limit)
"""
import json
import os
import re
import sys
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
SEATS = ROOT / "room" / "seats.json"
CARDS = ROOT / "cards"
OWNER = "connabyss"
REPOS = {"connabyss/bite": "Bite", "connabyss/trawl": "Trawl", "connabyss/past-forever": "Past Forever"}
ISSUE = re.compile(r"^https://github\.com/(connabyss/[\w.-]+)/issues/(\d+)$")
# the Machine Room's Black Sun palette (room/DESIGN.md)
BG, MINT, WHITE, CYAN, DIM, LINE = "#0c2c1f", "#c4eed6", "#f4fffa", "#28d6e2", "#7fb79c", "#1f4a37"


def api(path):
    req = urllib.request.Request("https://api.github.com/" + path.lstrip("/"),
                                 headers={"Accept": "application/vnd.github+json", "User-Agent": "connabyss-company"})
    if os.environ.get("GITHUB_TOKEN"):
        req.add_header("Authorization", "Bearer " + os.environ["GITHUB_TOKEN"])
    with urllib.request.urlopen(req, timeout=60) as r:
        return json.loads(r.read().decode("utf-8"))


def is_bot(login):
    return login.endswith("[bot]") or login == OWNER


# ---------- lights ----------

def closer(events):
    """The merged outside pull request that closed an issue, from its timeline: (login, url) or None. Pure."""
    for e in reversed(events):
        src = ((e.get("source") or {}).get("issue") or {})
        pr = src.get("pull_request") or {}
        who = (src.get("user") or {}).get("login", "")
        if e.get("event") == "cross-referenced" and pr.get("merged_at") and who and not is_bot(who):
            return who, src.get("html_url", "")
    return None


def lights(dry):
    data = json.loads(SEATS.read_text(encoding="utf-8"))
    changed = False
    for s in data["seats"]:
        m = ISSUE.match(s.get("issue") or "")
        if s.get("status") != "empty" or not m:
            continue
        repo, n = m.groups()
        if api(f"repos/{repo}/issues/{n}").get("state") != "closed":
            continue
        got = closer(api(f"repos/{repo}/issues/{n}/timeline?per_page=100"))
        if got:
            s.update(status="filled", by=got[0], link=got[1], note=f"built by @{got[0]}")
            print(f"lit: {s['name']} by @{got[0]} ({got[1]})")
            changed = True
    if changed and not dry:
        SEATS.write_text(json.dumps(data, indent=1, ensure_ascii=False) + "\n", encoding="utf-8")
    return 0


# ---------- cards ----------

def esc(s):
    return str(s).replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;").replace('"', "&quot;")


def card_svg(login, merged):
    """One earned card. merged: {repo name: count}. Pure."""
    total = sum(merged.values())
    where = " · ".join(f"{name} {n}" for name, n in sorted(merged.items(), key=lambda kv: -kv[1]))
    W, H = 600, 150
    return (f'<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{H}" viewBox="0 0 {W} {H}" '
            f'font-family="JetBrains Mono, DejaVu Sans Mono, Menlo, Consolas, monospace" role="img" '
            f'aria-label="@{esc(login)} merged {total} pull request{"s" if total != 1 else ""} into {esc(where)}">'
            f'<rect width="{W}" height="{H}" fill="{BG}"/><rect x="0.5" y="0.5" width="{W - 1}" height="{H - 1}" '
            f'fill="none" stroke="{LINE}"/>'
            f'<text x="24" y="36" font-size="13" fill="{DIM}">connabyss@room:~$ card {esc(login)}</text>'
            f'<text x="24" y="74" font-size="22" fill="{WHITE}">@{esc(login[:30])}</text>'
            f'<text x="24" y="104" font-size="15" fill="{MINT}">merged {total} pull request{"s" if total != 1 else ""} · {esc(where)}</text>'
            f'<text x="24" y="132" font-size="12" fill="{CYAN}">every one linked: connabyss.github.io/cards</text></svg>\n')


def contributors():
    """{login: {repo name: merged count}} for everyone but the maintainer and bots, from merged pull requests."""
    out = {}
    for repo, name in REPOS.items():
        page = 1
        while True:
            got = api(f"repos/{repo}/pulls?state=closed&per_page=100&page={page}")
            for p in got:
                who = (p.get("user") or {}).get("login", "")
                if p.get("merged_at") and who and not is_bot(who):
                    out.setdefault(who, {}).setdefault(name, 0)
                    out[who][name] += 1
            if len(got) < 100:
                break
            page += 1
    return out


def cards(dry):
    people = contributors()
    rows = []
    for login, merged in sorted(people.items(), key=lambda kv: (-sum(kv[1].values()), kv[0].lower())):
        proof = ("https://github.com/search?type=pullrequests&q=" +
                 "+".join(f"repo%3A{r}" for r in REPOS) + f"+is%3Amerged+author%3A{login}")
        rows.append({"login": login, "merged": merged, "proof": proof,
                     "svg": f"https://connabyss.github.io/cards/{login}.svg"})
        if not dry:
            (CARDS / f"{login}.svg").write_text(card_svg(login, merged), encoding="utf-8")
    print(f"{len(rows)} earned cards")
    if not dry:
        (CARDS / "cards.json").write_text(json.dumps({"cards": rows}, indent=1) + "\n", encoding="utf-8")
    return 0


if __name__ == "__main__":
    job = sys.argv[1] if len(sys.argv) > 1 else ""
    if job not in ("lights", "cards"):
        print(__doc__)
        sys.exit(2)
    sys.exit({"lights": lights, "cards": cards}[job]("--dry-run" in sys.argv))
