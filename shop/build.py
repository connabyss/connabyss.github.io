"""Builds shop/index.html from shop/machines.json. Run: python shop/build.py"""
import html
import json
from pathlib import Path
from urllib.parse import quote

HERE = Path(__file__).resolve().parent
JUDGE = """# The Retirement Judge: should this machine keep its job?
input runs = {runs}
input moved = {moved}
input idle = {idle}

retire = runs > 0 and moved = 0 and idle > 2
show retire
why retire
"""


def esc(s):
    return html.escape(str(s), quote=True)


def rerun(runs, moved, idle):
    src = JUDGE.format(runs=runs, moved=moved, idle=idle)
    return "https://connabyss.github.io/past-forever/#code=" + quote(src, safe="")


HEAD = r"""<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>Machine Shop: the machines that run my GitHub</title>
<meta name="description" content="Every robot that runs CH's GitHub, what it moved this week, and the Past Forever program that decides whether it keeps its job.">
<link rel="canonical" href="https://connabyss.github.io/shop/">
<meta name="color-scheme" content="light dark">
<link rel="preconnect" href="https://fonts.googleapis.com">
<link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>
<link rel="stylesheet" href="https://fonts.googleapis.com/css2?family=Big+Shoulders+Display:wght@500;700;900&family=Newsreader:ital,opsz,wght@0,6..72,400;0,6..72,600;1,6..72,400&family=IBM+Plex+Mono:wght@400;500&display=swap">
<style>
:root{
  --ink:#1b1712; --ink2:#4a4237; --ink3:#6b6152; --paper:#f4e8cd; --red:#a82c1a; --rule:rgba(27,23,18,.28); --shade:none;
  --display:"Big Shoulders Display",Impact,"Arial Narrow",sans-serif;
  --serif:Newsreader,Georgia,"Times New Roman",serif;
  --mono:"IBM Plex Mono",ui-monospace,Menlo,Consolas,monospace;
}
@media (prefers-color-scheme:dark){
  :root{--ink:#efe3c8; --ink2:#cbbd9f; --ink3:#a89c84; --paper:#1d1912; --red:#ec7a5c;
    --rule:rgba(239,227,200,.25); --shade:linear-gradient(rgba(24,20,14,.9),rgba(24,20,14,.9))}
}
*{box-sizing:border-box}
html{-webkit-text-size-adjust:100%}
body{margin:0;color:var(--ink);font:19px/1.5 var(--serif);background:var(--paper);background-image:var(--shade),url(../img/paper.webp);background-size:640px}
a{color:inherit}
.wrap{max-width:1200px;margin:0 auto;padding:30px 32px 64px}
.top{display:flex;justify-content:space-between;align-items:baseline;gap:16px;border-bottom:3px solid var(--ink);padding-bottom:10px}
.top h1{font:900 clamp(40px,5.2vw,64px)/.9 var(--display);margin:0}
.top a{font:500 16px var(--display);letter-spacing:.06em;color:var(--ink3);text-decoration:none}
.top a:hover{color:var(--ink)}
.intro{max-width:46em;margin:16px 0 30px;font-size:20px;color:var(--ink2)}
h2{font:900 34px/1 var(--display);margin:44px 0 0;padding-bottom:8px;border-bottom:2px solid var(--ink)}
.count{font:14px var(--mono);color:var(--ink3);margin:8px 0 0}
/* the judge: the program and what it printed, side by side like the repair log's before and after */
.judge{display:grid;grid-template-columns:1fr 1fr;gap:0;border:2px solid var(--ink);margin:0}
.judge pre{margin:0;padding:18px 20px;font:15px/1.6 var(--mono);white-space:pre-wrap;overflow-wrap:anywhere}
.judge .src{border-right:2px solid var(--ink)}
.judge .src i{font-style:normal;color:var(--ink3)}
.judge .out b{font-weight:500;color:var(--red)}
.judge .lab{display:block;font:700 13px var(--display);letter-spacing:.14em;text-transform:uppercase;color:var(--ink3);margin-bottom:8px}
.cap{font-style:italic;color:var(--ink2);margin:12px 0 0;max-width:62em}
.cap a{color:var(--ink)}
table{width:100%;border-collapse:collapse;margin-top:10px;font:15px/1.45 var(--mono)}
th{font:700 14px var(--display);letter-spacing:.12em;text-transform:uppercase;text-align:left;border-bottom:2px solid var(--ink);padding:6px 8px}
td{border-bottom:1px solid var(--rule);padding:11px 8px;vertical-align:top}
td.n{color:var(--ink3);white-space:nowrap}
td.m{font:700 22px/1.1 var(--display)}
td.m small{display:block;font:13px/1.4 var(--mono);color:var(--ink3);margin-top:4px;font-weight:400}
td.w b{font:500 26px/1 var(--mono);display:block}
td.w span{color:var(--ink3);font-size:13px}
td.v{max-width:22em}
td.v .keep{font-weight:500;white-space:nowrap}
td.v .why{color:var(--ink3);font-size:13px;display:block}
td.r a.rr{color:var(--red);border-bottom-color:currentColor}
td.r a{color:var(--ink3);text-decoration:none;border-bottom:1px solid var(--rule);white-space:nowrap}
tr.wait td.w b{color:var(--ink3)}
.plot{border:2px dashed var(--rule);padding:22px 24px;margin-top:14px;font-style:italic;color:var(--ink2);max-width:46em}
.plot b{font:700 16px var(--display);font-style:normal;letter-spacing:.1em;text-transform:uppercase;color:var(--ink3);display:block;margin-bottom:6px}
.foot{margin-top:40px;font:14px/1.6 var(--mono);color:var(--ink3);border-top:1px solid var(--rule);padding-top:14px}
@media (max-width:760px){
  .wrap{padding:22px 16px 48px}
  .top{flex-direction:column;gap:6px}
  .judge{grid-template-columns:1fr}.judge .src{border-right:0;border-bottom:2px solid var(--ink)}
  table,tbody,tr,td{display:block}thead{display:none}
  tr{border-bottom:1px solid var(--rule);padding:12px 0;display:grid;grid-template-columns:auto 1fr auto;gap:4px 10px}
  td{border:0;padding:0}
  td.n{grid-area:1/1}td.m{grid-area:1/2/2/4;white-space:normal}
  td.w{grid-area:2/1/3/4;display:flex;gap:12px;align-items:baseline;margin:6px 0 2px}td.w span{font-size:13px;line-height:1.4}
  td.v{grid-area:3/1/4/4;max-width:none}.judge pre{font-size:13px;padding:14px}td.r{grid-area:4/1/5/4;font-size:14px}
}
</style>"""

def main():
    data = json.loads((HERE / "machines.json").read_text(encoding="utf-8"))
    week = data["week"]
    nice = f"{int(week[5:7])}-{week[8:10]}"
    rows = []
    for m in data["machines"]:
        w = m["week"]
        retire = w["runs"] > 0 and w["moved"] == 0 and m["idle_weeks"] > 2
        verdict = "let go" if retire else "keeps its job"
        where = esc(m["where"])
        if m.get("where_url"):
            where = f'<a href="{esc(m["where_url"])}">{where}</a>'
        links = [f'<a href="{esc(u)}">{esc(t)}</a>' for t, u in m["receipts"]]
        links.append(f'<a class="rr" href="{rerun(w["runs"], w["moved"], m["idle_weeks"])}">rerun the judge</a>')
        rows.append(
            f'<tr><td class="n">{m["no"]:03d}</td>'
            f'<td class="m">{esc(m["name"])}<small>{esc(m["moves"])} · {esc(m["when"])} · {where}</small></td>'
            f'<td class="w"><b>{w["moved"]}</b><span>{esc(w["what"])}</span></td>'
            f'<td class="v"><span class="keep">{verdict}</span><span class="why">runs {w["runs"]}, moved {w["moved"]}, idle {m["idle_weeks"]}: {esc(m["judge"])}</span></td>'
            f'<td class="r">{" ".join(links)}</td></tr>')
    first = data["machines"][0]
    fw = first["week"]
    if data["blueprints"]:
        board = "".join(f'<div class="plot"><b>{esc(b["name"])}</b>{esc(b["pitch"])} <a href="{esc(b["pr"])}">The ready pull request</a>.</div>' for b in data["blueprints"])
    else:
        board = ('<div class="plot"><b>No blueprint this week</b>The Monday digest looks for the chore that came up most '
                 'and draws it up as a new machine with a ready pull request. None was drafted for this week, '
                 'and the shop pitches nothing rather than something weak.</div>')
    if data["retired"]:
        gone = "".join(f'<div class="plot"><b>{esc(r["name"])} · let go {esc(r["date"])}</b>{esc(r["obituary"])}</div>' for r in data["retired"])
    else:
        gone = ('<div class="plot"><b>Plot 1 · empty</b>A machine is let go after three weeks in a row of running and moving nothing, '
                'so the earliest obituary is Monday 12-21. It will say what the machine did, what it never did, and what it cost.</div>')
    page = HEAD + f"""
</head>
<body>
<div class="wrap">
<header class="top"><h1>Machine Shop</h1><a href="../">CH · the machines that run my GitHub</a></header>
<p class="intro">Each machine here does one chore by itself, on a clock. Every Monday a short program in
<a href="https://github.com/connabyss/past-forever">Past Forever</a>, my own language, reads its week and decides
whether it keeps its job. The program and its reasons are printed below. Rerun it yourself and you get the same answer.
Want to see them running right now? That's the <a href="../room/">Machine Room</a>.</p>

<figure class="judge" style="margin:0">
<pre class="src"><span class="lab">The judge · <a href="https://github.com/connabyss/past-forever/blob/main/examples/machine_judge.txt">examples/machine_judge.txt</a></span>input runs = 12    <i># times it ran this week</i>
input moved = 0    <i># the one number it exists to move</i>
input idle = 3     <i># weeks in a row it moved nothing</i>

retire = runs > 0 and moved = 0 and idle > 2
show retire
why retire</pre>
<pre class="out"><span class="lab">Week of {nice}, {esc(first["name"].lower())} · --set runs={fw["runs"]} moved={fw["moved"]} idle={first["idle_weeks"]}</span><b>no</b>
retire: {esc(first["judge"])}

<span class="lab">A machine nobody needs · the numbers above</span><b>yes</b>
retire: runs (12) > 0, and moved (0) = 0, and idle (3) > 2</pre>
</figure>
<p class="cap">A script reads GitHub and turns the week into numbers. The judge decides. The Action does what it said.
Nothing here merges itself: a new machine, or a firing, waits for my yes. Each row's red link opens the judge in the
<a href="https://connabyss.github.io/past-forever/">playground</a> with that machine's numbers, ready to run.</p>

<h2>The register</h2>
<p class="count">{len(data["machines"])} machines working. Week of {nice}. The big number is what each one moved this week, an outcome, never a running total. <a href="machines.json">The raw numbers</a>.</p>
<table>
<thead><tr><th>No.</th><th>Machine</th><th>Moved</th><th>The judge said</th><th>Receipts</th></tr></thead>
<tbody>
{chr(10).join(rows)}
</tbody>
</table>

<h2>On the drawing board</h2>
{board}

<h2>Retired</h2>
{gone}

<p class="foot">Eyes: a script that reads GitHub. Brain: the Past Forever program above. Hands: a GitHub Action.<br>
Three machines run as scheduled Claude tasks, so they have no public run page; their receipts are the work they did.</p>
</div>
</body>
</html>
"""
    (HERE / "index.html").write_text(page, encoding="utf-8")


if __name__ == "__main__":
    main()
