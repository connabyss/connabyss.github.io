# Machine Room design

This is the one design. New things fit into it. They don't add to the first phone screen.

## What goes where

**Phone (760 px wide or less): the first screen.** Nothing else goes here.
1. The title, plus `● live · N runs in the last 24 h`.
2. The art. Its own caption is its key.
3. One short line under the art: what the picture is, plus a link to its DNA.
4. At most **3 headline lines**, each one link:
   - Past Forever · unbroken N days → (attack it)
   - Trawl · no a(13) below X trillion → (the hunt)
   - N robots · K broken → (the company tab, robot lights)

**Everything else sits under one tab bar** (CH 12-09: "a lot of scrolling through a mess of beautiful data"). It goes right under the art's key line (under the 3 headlines on a phone) and looks like a terminal: `room:~$ 0:every run 1:siege 2:bite 3:trawl 4:verdicts 5:visitors 6:company`. One section shows at a time. The picked tab is filled mint.
- Each tab has a link: `/room/#runs`, `#siege`, `#bite`, `#trawl`, `#verdicts`, `#visitors`, `#company` (`#robots`, `#pc` and `#f-seats` open company too, old `#co-…` links open company too). With no hash, "every run" shows.
- Keyboard: Tab reaches the picked tab; left and right arrows (Home, End) move between tabs and show them.
- Phone: the bar scrolls sideways, every tab is at least 44 px tall, and picking a tab never scrolls the page.
- A new section is a new tab at the end, never a new block on the page.
- company LEADS with "What the robots did in the last 24 hours" (CH picked 12-10: most people don't know why a department matters): 5-6 outcome lines built from live.json, room.json and one GitHub search on every load, each a big number + plain words + one dim line saying why it matters, each linked to proof. No job titles there. The org chart below sits in one closed fold.
- the org chart (room/seats.json + room.json, CH 12-10 merged the robots tab in): one dot per seat, mint filled, ring partly, cyan being built, dashed dim open. Each seat shows the robot in it as a small white square (magenta if broken) with its note in words ("ran 25 min ago", "late", "asleep"); an empty seat says **help wanted →** and links its job post. Robots with no seat yet are listed last.
- **Every status mark has its own color AND shape**, at least 13 px (tests/test_marks.py: 3:1 contrast, Delta E 25 between same-shape states; skipped runs are dotted). **A key sits right next to what it explains** (CH 12-10: "info should be tastefully altogether"): tally, robot summary and ONE legend (4 seat marks, each a different shape or color, plus the robot square) sit in one box above the grid, never at the bottom after a long list. No notes block: a seat with no public file says who does it in plain words right under its name (CH 12-10: "a ton of info... ambiguous"). Never reuse one mark for two meanings. Every seat links somewhere (CH 12-09, LINK EVERYTHING; tests/test_company.py fails otherwise): its script, its job post, or plain words under the seat for ones with no public file (by hand, a Claude session, CH's PC, being built, private). Long names wrap with a hanging indent, never cut off with "…".

**The run timeline zooms.** Desktop: wheel zooms at the pointer (a wheel already scrolling the page keeps scrolling it, and so does scrolling past the end of the zoom), drag slides, shift + drag a box zooms into it,
double-click shows all 24 h, hover reads a mark beside the pointer and click opens its run. Keyboard: Tab to the timeline, arrow keys walk the runs (up and down change lanes), Enter opens one, + and − zoom, 0 shows all 24 h. The marks stay out of the Tab order, so Tab never has to walk 2,000 runs. Phone: pinch, drag, + and − buttons, and a
tap picks the nearest mark in that lane (28 px either side), then its link opens the run.

**Desktop (wider than 760 px):** the same tab bar, no headlines, and a single section stretches the full width (its rows stop at 940 px so they stay readable). The art is capped at the window height minus 400 px (cropped from the top, so its caption always shows), so the top of the run timeline peeks above the fold on a 1440 × 900 laptop. Runs marked "running now" are ones GitHub reports as going right now; a run the snapshot caught mid-run says "running as of HH:MM" until the poll confirms how it ended. Desktop keeps
the detail.

## Limits (CI checks them: `tests/room_phone.js`)

- At most 3 headline lines and **70 words** on the first phone screen (the art's caption doesn't count).
- There is one tab bar with at least 5 tabs, each tab is at least 44 px tall on a phone, and only one section shows at a time.
- The page is never wider than the phone.

To show something new, give it a tab. If it truly belongs on the first screen, it replaces one of
the 3 headline lines. It never makes a fourth.

## Look

- The Black Sun palette only: background `#0c2c1f`, mint `#c4eed6`, white `#f4fffa`, magenta `#de2878`
  (failed or broken, nothing else), cyan `#28d6e2` (links, running now), amber `#f2b84b` (only as a status mark: "partly" seats, a check that stopped a pull request, the Python line on /speed/; CH 12-10 after two rejects of look-alike marks), dim `#86bfa3` (7:1 on the background; CH 12-10 couldn't read the old one). The vignette stays light (35%) so edge text keeps its contrast.
- JetBrains Mono, terminal feel, no emoji, no glows or pulses added on top.
- Every number links to its proof: a run, an issue, an OEIS entry, the raw JSON.

## Words

- Plain names that say what a thing does ("Star counter", not "Fan radar"). A name a stranger can't guess
  gets a few plain words beside it.
- One word means one thing: "house" was used for two different things, so it's gone.
- When two numbers count different windows (last 24 h vs since midnight), name the window.
