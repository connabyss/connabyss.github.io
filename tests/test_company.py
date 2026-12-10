"""Offline checks for .github/scripts/company.py (seat lights and earned cards)."""
import importlib.util
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
spec = importlib.util.spec_from_file_location("company", ROOT / ".github" / "scripts" / "company.py")
co = importlib.util.module_from_spec(spec)
spec.loader.exec_module(co)


def xref(who, merged=True, url="https://github.com/connabyss/bite/pull/9"):
    return {"event": "cross-referenced", "source": {"issue": {"user": {"login": who}, "html_url": url,
                                                              "pull_request": {"merged_at": "2026-12-20T00:00:00Z" if merged else None}}}}


def test_a_merged_outside_pr_lights_the_seat():
    assert co.closer([xref("alice")]) == ("alice", "https://github.com/connabyss/bite/pull/9")


def test_the_maintainer_bots_and_unmerged_prs_never_light_a_seat():
    assert co.closer([xref("connabyss"), xref("dependabot[bot]"), xref("bob", merged=False)]) is None


def test_card_says_only_what_merged():
    svg = co.card_svg("alice", {"Trawl": 2, "Bite": 1})
    assert "merged 3 pull requests" in svg and "Trawl 2 · Bite 1" in svg and "@alice" in svg


def test_card_escapes_odd_names():
    assert "<script" not in co.card_svg("<script>", {"Bite": 1})


def test_every_open_seat_has_a_job_post_or_says_why():
    seats = json.loads((ROOT / "room" / "seats.json").read_text(encoding="utf-8"))["seats"]
    for s in seats:
        if s["status"] == "empty":
            assert co.ISSUE.match(s.get("issue", "")), f"{s['name']} is open but has no help-wanted issue"


def test_every_seat_links_somewhere_real():
    # CH 12-09: some seats had no link. Every seat links to its robot, its job post, or says who runs it (WHO map).
    seats = json.loads((ROOT / "room" / "seats.json").read_text(encoding="utf-8"))["seats"]
    page = (ROOT / "room" / "index.html").read_text(encoding="utf-8")
    for s in seats:
        href = s.get("issue") if s["status"] == "empty" else s.get("link")
        assert href, f"{s['name']} has no link"
        assert href.startswith(("https://", "#co-")), f"{s['name']}: {href}"
        if href.startswith("#"):
            # CH 12-10: no notes block; the page's WHO map says who does it in plain words under the seat.
            assert f'"{href[1:]}": [' in page, f"{s['name']} points at {href}, which the page's WHO map doesn't explain"
