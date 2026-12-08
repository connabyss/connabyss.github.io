"""Offline tests for .github/scripts/repairs.py (a fake fetch stands in for GitHub)."""
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / ".github" / "scripts"))
import repairs as r  # noqa: E402


def item(repo, n, title, merged="2026-11-30T10:00:00Z"):
    return {"repository_url": f"https://api.github.com/repos/{repo}", "number": n, "title": title,
            "html_url": f"https://github.com/{repo}/pull/{n}", "closed_at": merged,
            "pull_request": {"merged_at": merged}}


def test_merged_prs_skips_list_entries_and_sorts_newest_first():
    items = [item("z88dk/z88dk", 3344, "zsdcc - stop A"), item("TheJambo/awesome-testing", 383, "Add Bite"),
             item("ferrumio/pydynox", 573, "fix(attributes): keep big integers exact", "2026-11-06T00:00:00Z"),
             item("MervinPraison/PraisonAI", 6928, "fix(agents): convert Enum", "2026-12-01T00:00:00Z")]
    rows = r.merged_prs(lambda url: {"items": items})
    assert [x["pr"] for x in rows] == [6928, 3344, 573]
    assert rows[0]["date"] == "2026-12-01" and rows[0]["repo"] == "MervinPraison/PraisonAI"


def test_merged_prs_pages_past_100():
    calls = []

    def fetch(url):
        calls.append(url)
        n = 100 if url.endswith("&page=1") else 3
        return {"items": [item("a/b", i, "fix: x") for i in range(n)]}
    assert len(r.merged_prs(fetch)) == 103 and len(calls) == 2


def test_titles_lose_commit_prefixes_and_trailing_issue_refs():
    assert r.tidy_title("fix(agents): convert Enum") == "Convert Enum"
    assert r.tidy_title("test: pin that a drive-relative id") == "Pin that a drive-relative id"
    assert r.tidy_title("Divide integers like C, truncating toward zero (#65)") == "Divide integers like C, truncating toward zero"
    assert r.tidy_title("zsdcc - stop 606e from reading A") == "Zsdcc - stop 606e from reading A"


def test_kind_tells_tests_and_tidy_ups_from_fixes():
    assert r.kind("test(cli): cover undecodable diffs") == "test"
    assert r.kind("Tests for #451: Forward self keyword arguments") == "test"
    assert r.kind("Add regression tests for requeue=False") == "test"
    assert r.kind("Test duplicate Host headers that the mismatch check misses") == "test"
    assert r.kind("openapi3filter: test deepObject array index limits") == "test"
    assert r.kind("manifest: fix crash on a reserved project name") == "fix"
    assert r.kind("refactor(agents): remove the redundant loop") == "tidy"
    assert r.kind("fix(llm): record usage") == "fix"
    assert r.kind("Accept aliased fields when validate_pydantic is on") == "fix"


def test_build_fills_the_page_and_marks_unmerged_evidence_waiting():
    template = (ROOT / "repairs" / "template.html").read_text(encoding="utf-8")
    evidence = json.loads((ROOT / "repairs" / "evidence.json").read_text(encoding="utf-8"))
    rows = [{"date": "2026-11-30", "repo": "z88dk/z88dk", "pr": 3344, "title": "zsdcc - stop A <reloads>",
             "url": "https://github.com/z88dk/z88dk/pull/3344"}]
    page = r.build(template, rows, evidence, "2026-12-02")
    assert "<!--" not in page.split("<body>")[1].split("<script>")[0].replace("<!-- ", "")  # no placeholder left
    assert "1 merged pull requests in 1 projects" in page
    assert "waiting · #20220" in page and "waiting on review" in page
    assert "merged · #3344" in page
    assert "&lt;reloads&gt;" in page and "<reloads>" not in page  # titles are escaped
    assert 'loading="eager"' in page and "img/retroarch-tga-before.webp" in page


def test_build_says_merged_once_the_evidence_pr_merges():
    template = (ROOT / "repairs" / "template.html").read_text(encoding="utf-8")
    evidence = json.loads((ROOT / "repairs" / "evidence.json").read_text(encoding="utf-8"))
    rows = [{"date": "2026-12-09", "repo": "libretro/RetroArch", "pr": 20220, "title": "rtga: decode 15/16-bit colour",
             "url": "https://github.com/libretro/RetroArch/pull/20220"}]
    page = r.build(template, rows, evidence, "2026-12-10")
    assert "waiting" not in page.split("<tbody>")[1] and "pull request #20220</a>, merged." in page


def test_evidence_images_exist():
    for ev in json.loads((ROOT / "repairs" / "evidence.json").read_text(encoding="utf-8")):
        assert (ROOT / "repairs" / ev["before"]).exists() and (ROOT / "repairs" / ev["after"]).exists()


def test_case_study_page_is_linked_and_has_its_pr_filled_in():
    page = (ROOT / "repairs" / "copy-all" / "index.html").read_text(encoding="utf-8")
    assert "<!-- pr -->" not in page, "fill in the pull request link"
    assert "github.com/CarefreeAnil/IfcGraphViewer/pull/" in page
    for name in ("template.html", "index.html"):
        assert 'href="copy-all/"' in (ROOT / "repairs" / name).read_text(encoding="utf-8")


def test_landed_fixes_count_as_merged_even_when_the_pr_was_closed():
    # RetroArch's maintainer pushed CH's commits to master and closed the PRs, so search never sees them as merged.
    template = (ROOT / "repairs" / "template.html").read_text(encoding="utf-8")
    evidence = json.loads((ROOT / "repairs" / "evidence.json").read_text(encoding="utf-8"))
    landed = [{"date": "2026-12-05", "repo": "libretro/RetroArch", "pr": 20220, "title": "rtga: decode 15/16-bit colour",
               "url": "https://github.com/libretro/RetroArch/commit/22c363e73"},
              {"date": "2026-12-05", "repo": "libretro/RetroArch", "pr": 20219, "title": "rbmp: start pixels at the offset",
               "url": "https://github.com/libretro/RetroArch/commit/b79bcf4ff"}]
    page = r.build(template, [], evidence, "2026-12-08", landed=landed)
    body = page.split("<tbody>")[1]
    assert "waiting" not in body and "waiting on review" not in page
    assert "pull request #20220</a>, merged." in page
    assert "merged · #20219" in body and "commit/b79bcf4ff" in body
    assert "2 merged pull requests in 1 projects" in page


def test_landed_json_is_valid():
    rows = json.loads((ROOT / "repairs" / "landed.json").read_text(encoding="utf-8"))
    for x in rows:
        assert {"date", "repo", "pr", "title", "url"} <= set(x) and "/commit/" in x["url"]
