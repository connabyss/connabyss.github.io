// How the Machine Room feels to use, checked in a real browser (room/DESIGN.md):
// - no page is wider than the window, on a laptop or a phone
// - the ~2,000 run marks stay out of the Tab order, and the arrow keys walk them instead
// - every link, button and tab shows a visible focus ring
// - the mouse wheel never traps the page: scrolling down over the timeline at all 24 h scrolls the page
// - hovering a mark shows what it was beside the pointer
// - phone headline lines are tall enough to tap (44 px)
// Run: python3 -m http.server 8765 & node tests/room_use.js   (needs Playwright)
const { chromium } = require("playwright");

(async () => {
const URL = process.env.ROOM_URL || "http://localhost:8765/room/";
const browser = await chromium.launch(process.env.CHROME ? { executablePath: process.env.CHROME } : {});
const fail = [], ok = m => console.log("✓ " + m), bad = m => fail.push(m);
const errors = [];

for (const width of [1440, 1280, 1024]) {
  const page = await browser.newPage({ viewport: { width, height: 900 } });
  page.on("pageerror", e => errors.push(e.message));
  await page.goto(URL, { waitUntil: "networkidle" });
  await page.waitForTimeout(1500);
  // retired wording stays retired (same list as connabyss/connabyss tests/test_wording.py)
  const text = await page.evaluate(() => document.body.textContent + " "  /* textContent: hidden tabs count too */ + [...document.querySelectorAll("[title],[aria-label],[alt]")].map(e => e.title + " " + e.getAttribute("aria-label") + " " + e.alt).join(" "));
  const retired = [/top\s*=\s*midnight/i, /bottom\s*=\s*11\s*pm/i, /band of the hour/i].filter(r => r.test(text));
  if (width === 1440) retired.length ? bad("retired wording is back on the page: " + retired.join(", ")) : ok("no retired wording on the page");
  const wide = await page.evaluate(() => { let w = 0; const tabs = [...document.querySelectorAll("#tabs a")];  // every tab, not just the first
    for (const a of [...tabs, tabs[0]]) { a.click(); w = Math.max(w, document.documentElement.scrollWidth - innerWidth); } return w; });
  wide > 1 ? bad(`at ${width} px the page is ${wide} px wider than the window`) : ok(`no sideways scroll at ${width} px`);
  if (width !== 1440) { await page.close(); continue; }

  // Tab order: the timeline is one stop, not 2,000
  const marks = await page.evaluate(() => roomMarks().length);
  const stops = await page.$$eval("#hero a[href], #hero [tabindex]", es => es.filter(e => e.tabIndex >= 0).length);
  stops > 8 ? bad(`${stops} Tab stops inside the timeline (${marks} runs)`) : ok(`${marks} run marks, ${stops} Tab stops in the timeline`);
  // smooth: redrawing all the marks stays cheap (it was ~140 ms headless with one link per mark)
  const ms = await page.evaluate(() => { const t = performance.now(); for (let i = 0; i < 10; i++) drawNow(); return (performance.now() - t) / 10; });
  const nodes = await page.$$eval("#hero *", n => n.length);
  ms > 40 || nodes > 400 ? bad(`timeline redraw is heavy: ${ms.toFixed(1)} ms, ${nodes} nodes`) : ok(`timeline redraw ${ms.toFixed(1)} ms, ${nodes} nodes`);

  // arrow keys pick runs
  await page.focus("#hero");
  await page.keyboard.press("ArrowLeft");
  const first = await page.$eval("#pick", e => e.innerText);
  await page.keyboard.press("ArrowLeft");
  const second = await page.$eval("#pick", e => e.innerText);
  await page.keyboard.press("ArrowDown");
  const third = await page.$eval("#pick", e => e.innerText);
  !first || first === second || !third ? bad(`arrow keys don't walk the runs: "${first}" / "${second}" / "${third}"`) : ok("arrow keys walk the runs and change lanes");
  await page.keyboard.press("0");

  // focus rings: the outline must differ from the dark page
  await page.click("body", { position: { x: 5, y: 5 } });
  await page.keyboard.press("Tab");  // make the browser treat focus as keyboard focus
  const ring = await page.evaluate(() => { const s = getComputedStyle(document.activeElement); return s.outlineStyle + " " + s.outlineColor; });
  /none|rgb\(16, 16, 16\)|rgb\(0, 0, 0\)/.test(ring) ? bad(`keyboard focus ring is invisible on the dark page: ${ring}`) : ok(`keyboard focus ring shows: ${ring}`);

  // wheel: scrolling down over the timeline at all 24 h scrolls the page (timeline low on screen, so there is page left to scroll)
  await page.evaluate(() => document.querySelector("#hero").scrollIntoView({ block: "end" }));
  await page.waitForTimeout(700);  // let the scroll settle, so the wheel below is a fresh one
  const box = await page.$eval("#hero", e => { const r = e.getBoundingClientRect(); return { x: r.left + r.width / 2, y: r.top + r.height / 2 }; });
  await page.mouse.move(box.x, box.y);
  const y0 = await page.evaluate(() => scrollY);
  await page.mouse.wheel(0, 400);
  await page.waitForTimeout(400);
  const y1 = await page.evaluate(() => scrollY);
  y1 <= y0 ? bad("scrolling down over the timeline at all 24 h didn't scroll the page") : ok("the wheel never traps the page at all 24 h");

  // tabs (CH 12-09): one section at a time, each with its own link, arrow keys move between them
  {
    const shown = () => page.evaluate(() => [...document.querySelectorAll("[role=tabpanel]")].filter(d => d.checkVisibility()).map(d => d.id).join(","));
    const t = await browser.newPage({ viewport: { width: 1440, height: 900 } });
    await t.goto(URL + "#verdicts", { waitUntil: "networkidle" });
    const v = await t.evaluate(() => [...document.querySelectorAll("[role=tabpanel]")].filter(d => d.checkVisibility()).map(d => d.id).join(","));
    v === "f-shop" ? ok("a link to #verdicts opens the verdicts tab") : bad(`#verdicts opened: ${v}`);
    await t.close();
    await page.click("#tabs a[href='#siege']");
    const s1 = await shown(), h1 = await page.evaluate(() => location.hash);
    s1 === "f-siege" && h1 === "#siege" ? ok("clicking a tab shows only it and puts it in the link") : bad(`clicking siege showed ${s1}, link ${h1}`);
    await page.keyboard.press("ArrowRight");
    const s2 = await shown(), f2 = await page.evaluate(() => document.activeElement.getAttribute("href"));
    s2 === "f-bite" && f2 === "#bite" ? ok("right arrow moves to the next tab") : bad(`right arrow: showing ${s2}, focus ${f2}`);
    await page.keyboard.press("End");
    (await shown()) === "f-seats" ? ok("End jumps to the last tab (company)") : bad("End didn't reach company");
    const sel = await page.$$eval("#tabs [aria-selected=true]", es => es.length);
    sel === 1 ? ok("exactly one tab is marked picked for screen readers") : bad(`${sel} tabs marked picked`);
    await page.click("#tabs a[href='#runs']");
    await page.waitForTimeout(300);
  }

  // a resting wheel up still zooms
  await page.waitForTimeout(700);
  const b2 = await page.$eval("#hero", e => { const r = e.getBoundingClientRect(); return { x: r.left + r.width / 2, y: r.top + r.height / 2 }; });
  await page.mouse.move(b2.x, b2.y);
  await page.waitForTimeout(600);
  await page.mouse.wheel(0, -400);
  await page.waitForTimeout(400);
  const zoomed = await page.$eval("#zspan", e => e.textContent);
  /all 24 h/.test(zoomed) ? bad("a resting wheel over the timeline didn't zoom") : ok(`a resting wheel zooms: ${zoomed}`);

  // hover a mark: a note beside the pointer
  await page.evaluate(() => document.querySelector("#hero").scrollIntoView({ block: "center" }));  // the wheel test above moved the page
  await page.waitForTimeout(300);
  const m = await page.evaluate(() => { const ms = roomMarks(), k = ms[Math.floor(ms.length / 2)], r = document.getElementById("hero").getBoundingClientRect(); return { x: r.left + k.x, y: r.top + k.y }; });
  await page.mouse.move(m.x, m.y);
  await page.waitForTimeout(300);
  const tip = await page.evaluate(() => { const e = document.querySelector("#tip"); if (!e) return { on: false }; const r = e.getBoundingClientRect(); return { on: getComputedStyle(e).display !== "none", x: r.left, y: r.top, text: e.innerText }; });
  !tip.on || Math.abs(tip.x - m.x) > 380 || Math.abs(tip.y - m.y) > 140 ? bad(`hover note isn't beside the pointer: ${JSON.stringify(tip)}`) : ok("hovering a mark shows what it was beside the pointer");
  await page.close();
}

// phone: headline lines and the zoom buttons are big enough to tap
const phone = await browser.newPage({ viewport: { width: 390, height: 844 }, isMobile: true, hasTouch: true });
phone.on("pageerror", e => errors.push(e.message));
await phone.goto(URL, { waitUntil: "networkidle" });
await phone.waitForTimeout(1500);
const small = await phone.$$eval("#heads .head, #tabs a, .zoom button", es => es.filter(e => e.getClientRects().length).map(e => [e.textContent.trim().slice(0, 30), Math.round(e.getBoundingClientRect().height)]).filter(([, h]) => h < 40));
small.length ? bad("phone tap targets under 40 px tall: " + JSON.stringify(small)) : ok("phone headlines, tabs and zoom buttons are tall enough to tap");
const pw = await phone.evaluate(() => { let w = 0; const tabs = [...document.querySelectorAll("#tabs a")];
  for (const a of [...tabs, tabs[0]]) { a.click(); w = Math.max(w, document.documentElement.scrollWidth - innerWidth); } return w; });
pw > 1 ? bad(`the phone page is ${pw} px wider than the screen`) : ok("no sideways scroll on a phone");

// Zoom edges (CH 12-09: at full zoom the Siege label floated away from its pin): at all 24 h, at the closest zoom
// with the pin in the middle and at either edge, and at both ends of the day, the label stays on screen and touches
// its pin (starts at it, ends at it, or sits right above it), and a mark can still be picked.
for (const [vp, mob] of [[{ width: 1440, height: 900 }, false], [{ width: 390, height: 844 }, true]]) {
  const pg = await browser.newPage({ viewport: vp, isMobile: mob, hasTouch: mob });
  await pg.goto(URL, { waitUntil: "networkidle" });
  await pg.waitForTimeout(1500);
  const where = { "all 24 h": "span=DAY;back=0", "closest, pin centered": "S(.5)", "closest, pin at left edge": "S(.97)",
    "closest, pin at right edge": "S(.03)", "closest, oldest end": "span=MINSPAN;back=DAY", "closest, now end": "span=MINSPAN;back=0" };
  for (const [name, js] of Object.entries(where)) {
    const r = await pg.evaluate(js => {
      const S = f => { const a = live.siege.attacks, t = Date.parse(a[a.length - 1].at); span = MINSPAN; back = Date.now() - t - span * f; };
      void S; eval(js); drawNow();
      const W = document.getElementById("hero").clientWidth, c = document.querySelector("#hero a.callout");
      const out = { marks: roomMarks().length, span };
      if (c) { const b = c.querySelector("text").getBBox(), x = +c.querySelector("circle").getAttribute("cx");
        const e = c.querySelector(".elbow"), e1 = Math.min(+e.getAttribute("x1"), +e.getAttribute("x2")), e2 = Math.max(+e.getAttribute("x1"), +e.getAttribute("x2"));
        const words = c.querySelector("text").textContent, ring = c.querySelector("circle"), cy = +ring.getAttribute("cy");
        // the ring sits on the Siege run's own tick (CH 12-11: it circled empty space beside it)
        const tick = roomMarks().filter(m => m.name === "siege" && m.repo === "connabyss/past-forever").sort((a, b) => Math.abs(a.x - x) - Math.abs(b.x - x))[0];
        out.ring = tick ? { onTick: Math.abs(tick.x - x) < 0.5 && Math.abs(tick.y - cy) < 0.5, dx: +(tick.x - x).toFixed(2) } : null;
        out.call = { inside: b.x >= -1 && b.x + b.width <= W + 1, touches: x >= b.x - 2 && x <= b.x + b.width + 2,
          // CH 12-11 ("this still happens"): the label sat beside white marks with only a bare stalk, so it read as
          // theirs. Now a pink rule runs from the pin under the whole label, on a dark plate, and no clock time.
          flag: e1 <= Math.min(x, b.x) + 2 && e2 >= Math.max(x, b.x + b.width) - 2 && !!c.querySelector(".plate"),
          clock: /\d:\d\d|\b[ap]m\b/i.test(words) }; }
      return out;
    }, js);
    const label = `${mob ? "phone" : "desktop"}, ${name}`;
    if (r.span < 15 * 6e4 - 1) bad(`${label}: zoomed past 15 minutes`);
    if (r.call && !(r.call.inside && r.call.touches && r.call.flag && !r.call.clock)) bad(`${label}: Siege label off screen, away from its pin, not flagged from it, or showing a clock time ${JSON.stringify(r.call)}`);
    else if (r.ring && !r.ring.onTick) bad(`${label}: the Siege ring isn't on its run's tick ${JSON.stringify(r.ring)}`);
    else ok(`${label}: ${r.marks} marks${r.call ? ", Siege label on its pin" : ""}${r.ring ? ", ring on its tick" : ""}`);
  }
  await pg.close();
}

// "running now" means GitHub says so now: a run the snapshot caught mid-run gets its real result from the poll,
// and if GitHub can't be asked, it says "running as of <snapshot time>" instead (CH 12-09: stale "running now").
for (const api of ["finished", "blocked"]) {
  const pg = await browser.newPage({ viewport: { width: 1440, height: 900 } });
  const at = new Date(Date.now() - 50 * 60e3), from = new Date(at - 864e5);
  await pg.route(/live\.json/, r => r.fulfill({ contentType: "application/json", body: JSON.stringify({
    at: at.toISOString(), from: from.toISOString(), repos: ["connabyss/connabyss"], names: ["Stale tester"],
    runs: [[3, 86400 - 120, 60, "r", 0, 777, 0]], commits: [] }) }));
  await pg.route(/api\.github\.com/, r => api === "blocked" ? r.fulfill({ status: 403, body: "{}" }) : r.fulfill({
    contentType: "application/json", body: JSON.stringify({ workflow_runs: [{ id: 777, status: "completed", conclusion: "success", event: "schedule", name: "Stale tester" }] }) }));
  await pg.goto(URL, { waitUntil: "networkidle" });
  await pg.waitForTimeout(2500);
  const label = await pg.evaluate(() => (roomMarks().find(m => m.id === 777) || {}).label || "(no mark)");
  const want = api === "finished" ? /passed/ : /running as of/;
  !want.test(label) || /running now/.test(label) ? bad(`stale run (${api} poll) reads: ${label}`) : ok(`a stale snapshot run never says "running now" (${api} poll): ${label}`);
  await pg.close();
}

await browser.close();
if (errors.length) bad("page errors: " + errors.join("; "));
if (fail.length) { console.error("✕ " + fail.join("\n✕ ")); process.exit(1); }
console.log("✓ the Machine Room is easy to use (room/DESIGN.md)");
})();
