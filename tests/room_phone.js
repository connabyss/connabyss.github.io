// The Machine Room's phone rule (room/DESIGN.md): the first screen on a phone holds the title, the art,
// its one-line key and at most 3 headline lines. Everything else waits under the tab bar, one section at a time.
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
    tabs: document.querySelectorAll("#tabs [role=tab]").length,
    short: [...document.querySelectorAll("#tabs [role=tab]")].filter(a => a.getBoundingClientRect().height < 44).map(a => a.textContent),
    shown: [...document.querySelectorAll("[role=tabpanel]")].filter(d => d.checkVisibility()).map(d => d.id),
    wide: document.documentElement.scrollWidth - innerWidth,
    text: seen.join(" | "),
  };
});
await browser.close();

const fail = [];
if (errors.length) fail.push("page errors: " + errors.join("; "));
if (r.heads > MAX_HEADS) fail.push(`${r.heads} headline lines on the first phone screen (max ${MAX_HEADS})`);
if (r.words > MAX_WORDS) fail.push(`${r.words} words on the first phone screen (max ${MAX_WORDS}): ${r.text}`);
if (r.tabs < 5) fail.push(`only ${r.tabs} tabs; every section below the headlines gets one`);
if (r.short.length) fail.push("tabs shorter than 44 px on a phone: " + r.short.join(", "));
if (r.shown.length !== 1) fail.push(`${r.shown.length} sections showing at load (one tab at a time): ${r.shown.join(", ")}`);
if (r.wide > 2) fail.push(`the page is ${r.wide}px wider than the phone`);
console.log(`first phone screen: ${r.words} words, ${r.heads} headline lines, ${r.tabs} tabs, showing: ${r.shown.join(", ")}`);
if (fail.length) { console.error("✕ " + fail.join("\n✕ ")); process.exit(1); }
console.log("✓ the first phone screen is calm (room/DESIGN.md)");
})();
