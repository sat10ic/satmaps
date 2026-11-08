/* Capture TODAY from the CSS-synced copy (current source CSS into the built artifact).
 *
 * CLI: node tools/sb_shot_today.cjs <artifact.html> [--w N] [--h N] [--out PATH]
 * Read-only on product source. Writes one screenshot + prints card geometry.
 */
"use strict";

const fs = require("fs");
const path = require("path");

const REPO = path.resolve(__dirname, "..");
const CANDIDATES = [
  path.join(REPO, "..", "unidesk_terminal", "node_modules", "playwright"),
  path.join(REPO, "node_modules", "playwright"),
  "playwright",
];
(process.env.NODE_PATH || "").split(path.delimiter).filter(Boolean).forEach((p) => CANDIDATES.push(path.join(p, "playwright")));
function loadPlaywright() { for (const c of CANDIDATES) { try { return require(c); } catch (_) {} } throw new Error("playwright not found"); }

const argv = process.argv.slice(2);
const FILE = argv.find((a) => !a.startsWith("--"));
if (!FILE) { console.error("usage: node tools/sb_shot_today.cjs <artifact.html> [--w N] [--h N] [--out PATH]"); process.exit(2); }
const arg = (n, d) => { const i = argv.indexOf("--" + n); return i >= 0 && argv[i + 1] ? argv[i + 1] : d; };
const W = parseInt(arg("w", "1392"), 10);
const H = parseInt(arg("h", "900"), 10);
const OUT = arg("out", "views/audit/_map_probe/today_repro.png");

let ART = path.isAbsolute(FILE) ? FILE : path.join(REPO, FILE);
const css = fs.readFileSync(path.join(REPO, "ui", "css", "app.css"), "utf8")
  + "\n/* ---- hero.css ---- */\n"
  + fs.readFileSync(path.join(REPO, "ui", "css", "hero.css"), "utf8");
const html = fs.readFileSync(ART, "utf8");
const a = html.indexOf("<style>");
const b = html.indexOf("</style>", a);
fs.mkdirSync(path.join(REPO, ".sb_synccss"), { recursive: true });
const synced = path.join(REPO, ".sb_synccss", "shot.html");
fs.writeFileSync(synced, html.slice(0, a + 7) + css + html.slice(b));
console.log("synced CSS from source -> " + path.relative(REPO, synced));

(async () => {
  const { chromium } = loadPlaywright();
  const browser = await chromium.launch();
  const page = await browser.newPage({ viewport: { width: W, height: H }, deviceScaleFactor: 2 });
  const errs = [];
  page.on("pageerror", (e) => errs.push(String(e.message).slice(0, 200)));
  page.on("console", (m) => { if (m.type() === "error") errs.push(m.text().slice(0, 200)); });
  await page.goto("file:///" + synced.replace(/\\/g, "/"), { waitUntil: "load", timeout: 240000 });
  await page.waitForFunction(() => {
    const s = document.getElementById("cards-map-slot");
    return s && s.querySelectorAll(".card").length > 0;
  }, { timeout: 180000 }).catch(() => {});
  await page.waitForTimeout(4000);

  const info = await page.evaluate(() => {
    const cards = [...document.querySelectorAll("#cards-map-slot .card")];
    const tops = [...new Set(cards.map((c) => Math.round(c.getBoundingClientRect().top)))].sort((x, y) => x - y).slice(0, 5);
    const first = cards[0];
    const q = (s) => first && first.querySelector(s);
    const hb = q('.hudpill[data-explain="hudpill-median"]');
    return {
      viewport: { w: innerWidth, h: innerHeight },
      tracks: getComputedStyle(document.querySelector("#cards-map-slot .cards")).gridTemplateColumns,
      cardWidths: [...new Set(cards.map((c) => Math.round(c.getBoundingClientRect().width)))],
      perRow: tops.map((t) => cards.filter((c) => Math.abs(c.getBoundingClientRect().top - t) < 4).length),
      headHeights: [...new Set([...document.querySelectorAll("#cards-map-slot .cardhead")].map((h) => Math.round(h.getBoundingClientRect().height)))],
      heroFontSize: hb ? getComputedStyle(hb).fontSize : null,
      heroText: hb ? hb.textContent.trim() : null,
      chipCols: q(".chips") ? getComputedStyle(q(".chips")).gridTemplateColumns : null,
      chipsInFirstCard: q(".chips") ? q(".chips").children.length : 0,
      rankVisible: q(".rankbadge") ? Math.round(q(".rankbadge").getBoundingClientRect().width) : null,
      moodVisible: q(".cardhead-mood") ? Math.round(q(".cardhead-mood").getBoundingClientRect().width) : null,
      burstStamps: document.querySelectorAll("#cards-map-slot .cardhead-burst").length,
    };
  });
  info.consoleErrors = errs.slice(0, 5);
  const outPath = path.join(REPO, OUT);
  fs.mkdirSync(path.dirname(outPath), { recursive: true });
  await page.screenshot({ path: outPath });
  console.log(JSON.stringify(info, null, 2));
  console.log("shot -> " + OUT);
  await browser.close();
})().catch((e) => { console.error(e); process.exit(1); });
