// The Machine Room's phone rule (room/DESIGN.md): the first screen on a phone holds the title, the art,
// its one-line key and at most 3 headline lines. Everything else waits in a fold you tap open.
// Run: python3 -m http.server 8765 & node tests/room_phone.js   (needs Playwright)
const { chromium } = require("playwright");

(async () => {

const URL = process.env.ROOM_URL || "http://localhost:8765/room/";
const MAX_HEADS = 3, MAX_WORDS = 70;  // the words a visitor reads on the first phone screen, art caption aside

const browser = await chromium.launch(process.env.CHROME ? { executablePath: process.env.CHROME } : {});
const page = await browser.newPage({ viewport: { width: 390, height: 844 }, isMobile: true, hasTouch: true, deviceScaleFactor: 1 });
const errors = [];
page.on("pageerror", e => errors.push(e.message));
await page.goto(URL, { waitUntil: "networkidle" });
await page.waitForTimeout(2500);
await page.screenshot({ path: "room-phone.png" });

const r = await page.evaluate(() => {
  const H = innerHeight, seen = [];
  const walk = document.createTreeWalker(document.body, NodeFilter.SHOW_TEXT);
  for (let n; (n = walk.nextNode());) {
    const t = n.nodeValue.trim();
    if (!t) continue;
    const el = n.parentElement;
    if (!el.checkVisibility || !el.checkVisibility({ checkOpacity: true, checkVisibilityCSS: true })) continue;
    const box = (() => { const g = document.createRange(); g.selectNodeContents(n); return g.getBoundingClientRect(); })();
    if (box.height && box.top < H && box.bottom > 0) seen.push(t);
  }
  return {
    words: seen.join(" ").split(/\s+/).filter(w => /[a-z0-9]/i.test(w)).length,
    heads: document.querySelectorAll("#heads .head").length,
    open: [...document.querySelectorAll("details.fold")].filter(d => d.open).map(d => d.querySelector("summary").textContent),
    folds: document.querySelectorAll("details.fold").length,
    wide: document.documentElement.scrollWidth - innerWidth,
    text: seen.join(" | "),
  };
});
await browser.close();

const fail = [];
if (errors.length) fail.push("page errors: " + errors.join("; "));
if (r.heads > MAX_HEADS) fail.push(`${r.heads} headline lines on the first phone screen (max ${MAX_HEADS})`);
if (r.words > MAX_WORDS) fail.push(`${r.words} words on the first phone screen (max ${MAX_WORDS}): ${r.text}`);
if (r.folds < 5) fail.push(`only ${r.folds} folds; every section below the headlines goes in one`);
if (r.open.length) fail.push("folds open on a phone at load: " + r.open.join(", "));
if (r.wide > 2) fail.push(`the page is ${r.wide}px wider than the phone`);
console.log(`first phone screen: ${r.words} words, ${r.heads} headline lines, ${r.folds} folds, all closed: ${!r.open.length}`);
if (fail.length) { console.error("✕ " + fail.join("\n✕ ")); process.exit(1); }
console.log("✓ the first phone screen is calm (room/DESIGN.md)");
})();
