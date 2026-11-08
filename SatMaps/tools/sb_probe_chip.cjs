#!/usr/bin/env node
/* tools/sb_probe_chip.cjs - diagnose the chip-label overlap reported on TODAY.
 *
 * The 17:04 orchestrator audit measured 40 overlaps on TODAY and its report named a
 * "chip-tag regression"; hero.css was patched at 17:08 but never rebuilt. This probe
 * reports, for the first few cards, the computed geometry of every chip's inner
 * text nodes and flags any sibling pair whose client rects intersect.
 *
 * CLI: node tools/sb_probe_chip.cjs <artifact.html> [--sync-css] [--limit N] [--viewport WxH]
 * Read-only on product source.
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
if (!FILE) { console.error("usage: node tools/sb_probe_chip.cjs <artifact.html> [--sync-css] [--limit N]"); process.exit(2); }
const arg = (n, d) => { const i = argv.indexOf("--" + n); return i >= 0 && argv[i + 1] ? argv[i + 1] : d; };
const LIMIT = parseInt(arg("limit", "6"), 10);
const VIEWPORT = arg("viewport", "1600x1000");
const SYNC = argv.includes("--sync-css");

let ARTIFACT = path.isAbsolute(FILE) ? FILE : path.join(REPO, FILE);
if (SYNC) {
  const css = fs.readFileSync(path.join(REPO, "ui", "css", "app.css"), "utf8")
    + "\n/* ---- hero.css ---- */\n" + fs.readFileSync(path.join(REPO, "ui", "css", "hero.css"), "utf8");
  const html = fs.readFileSync(ARTIFACT, "utf8");
  const a = html.indexOf("<style>"), b = html.indexOf("</style>", a);
  const out = path.join(REPO, ".sb_synccss", "chip_" + path.basename(ARTIFACT));
  fs.mkdirSync(path.dirname(out), { recursive: true });
  fs.writeFileSync(out, html.slice(0, a + 7) + css + html.slice(b));
  ARTIFACT = out;
}

(async () => {
  const { chromium } = loadPlaywright();
  const [w, h] = VIEWPORT.split("x").map(Number);
  const browser = await chromium.launch();
  const page = await browser.newPage({ viewport: { width: w, height: h } });
  await page.goto("file:///" + ARTIFACT.replace(/\\/g, "/"), { waitUntil: "load", timeout: 180000 });
  await page.waitForFunction(() => {
    const s = document.getElementById("cards-map-slot");
    return s && s.querySelectorAll(".card").length > 0;
  }, { timeout: 120000 }).catch(() => {});
  await page.waitForTimeout(4000);

  const out = await page.evaluate((limit) => {
    const inter = (a, b) => !(a.right <= b.left + 0.5 || b.right <= a.left + 0.5 || a.bottom <= b.top + 0.5 || b.bottom <= a.top + 0.5);
    const r = (e) => { const x = e.getBoundingClientRect(); return { x: +x.x.toFixed(1), y: +x.y.toFixed(1), w: +x.width.toFixed(1), h: +x.height.toFixed(1), right: x.right, bottom: x.bottom, left: x.left, top: x.top }; };
    const cards = [...document.querySelectorAll("#cards-map-slot .card")].slice(0, limit);
    return cards.map((card) => {
      const name = (card.querySelector(".cardhead b, .row1 b, b") || {}).textContent || "?";
      const chips = [...card.querySelectorAll(".chip")];
      const chipInfo = chips.slice(0, 4).map((ch) => {
        const kids = [...ch.children].filter((k) => k.getClientRects().length);
        let clash = null;
        for (let i = 0; i < kids.length; i++) {
          for (let j = i + 1; j < kids.length; j++) {
            if (inter(kids[i].getBoundingClientRect(), kids[j].getBoundingClientRect())) {
              clash = { a: kids[i].className || kids[i].tagName, b: kids[j].className || kids[j].tagName,
                        aText: (kids[i].textContent || "").slice(0, 18), bText: (kids[j].textContent || "").slice(0, 18) };
            }
          }
        }
        const cs = getComputedStyle(ch);
        return {
          box: r(ch), display: cs.display, position: cs.position, overflow: cs.overflow,
          gap: cs.gap, gridTemplateColumns: cs.gridTemplateColumns,
          childCount: ch.children.length,
          kids: kids.map((k) => ({ cls: k.className || k.tagName, text: (k.textContent || "").slice(0, 20), box: r(k), pos: getComputedStyle(k).position })),
          clash,
        };
      });
      return { name: name.trim().slice(0, 30), chipCount: chips.length, chips: chipInfo };
    });
  }, LIMIT);

  const shot = path.join(REPO, "views", "audit", "_map_probe", "chip_probe.png");
  fs.mkdirSync(path.dirname(shot), { recursive: true });
  await page.screenshot({ path: shot });
  console.log(JSON.stringify({ artifact: path.relative(REPO, ARTIFACT), cards: out, shot: path.relative(REPO, shot) }, null, 2));
  await browser.close();
})().catch((e) => { console.error(e); process.exit(1); });
