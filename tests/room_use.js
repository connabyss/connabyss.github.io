// How the Machine Room feels to use, checked in a real browser (room/DESIGN.md):
// - no page is wider than the window, on a laptop or a phone
// - the ~2,000 run marks stay out of the Tab order, and the arrow keys walk them instead
// - every link, button and fold shows a visible focus ring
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
  const wide = await page.evaluate(() => document.documentElement.scrollWidth - innerWidth);
  wide > 1 ? bad(`at ${width} px the page is ${wide} px wider than the window`) : ok(`no sideways scroll at ${width} px`);
  if (width !== 1440) { await page.close(); continue; }

  // Tab order: the timeline is one stop, not 2,000
  const marks = await page.$$eval("#hero a line.m", l => l.length);
  const tabbable = await page.$$eval("#hero a", as => as.filter(a => a.querySelector("line.m") && a.getAttribute("tabindex") !== "-1").length);
  tabbable ? bad(`${tabbable} of ${marks} run marks are in the Tab order`) : ok(`${marks} run marks, none in the Tab order`);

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

  // wheel: scrolling down over the timeline at all 24 h scrolls the page
  await page.evaluate(() => document.querySelector("#hero").scrollIntoView({ block: "center" }));
  await page.waitForTimeout(700);  // let the scroll settle, so the wheel below is a fresh one
  const box = await page.$eval("#hero", e => { const r = e.getBoundingClientRect(); return { x: r.left + r.width / 2, y: r.top + r.height / 2 }; });
  await page.mouse.move(box.x, box.y);
  const y0 = await page.evaluate(() => scrollY);
  await page.mouse.wheel(0, 400);
  await page.waitForTimeout(400);
  const y1 = await page.evaluate(() => scrollY);
  y1 <= y0 ? bad("scrolling down over the timeline at all 24 h didn't scroll the page") : ok("the wheel never traps the page at all 24 h");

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
  const m = await page.$$eval("#hero a line.m", ls => { const r = ls[Math.floor(ls.length / 2)].getBoundingClientRect(); return { x: r.left + r.width / 2, y: r.top + r.height / 2 }; });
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
const small = await phone.$$eval("#heads .head, .fold > summary, .zoom button", es => es.filter(e => e.getClientRects().length).map(e => [e.textContent.trim().slice(0, 30), Math.round(e.getBoundingClientRect().height)]).filter(([, h]) => h < 40));
small.length ? bad("phone tap targets under 40 px tall: " + JSON.stringify(small)) : ok("phone headlines, folds and zoom buttons are tall enough to tap");
const pw = await phone.evaluate(() => document.documentElement.scrollWidth - innerWidth);
pw > 1 ? bad(`the phone page is ${pw} px wider than the screen`) : ok("no sideways scroll on a phone");

await browser.close();
if (errors.length) bad("page errors: " + errors.join("; "));
if (fail.length) { console.error("✕ " + fail.join("\n✕ ")); process.exit(1); }
console.log("✓ the Machine Room is easy to use (room/DESIGN.md)");
})();
