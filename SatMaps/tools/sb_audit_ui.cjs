#!/usr/bin/env node
/* tools/sb_audit_ui.cjs - find the layout breakages the screenshots show.
 *
 * Reports, for a given artifact and viewport: per-container flush/width mismatches
 * (flag bars that stop short of their card), cards-per-row, and clipped or
 * text-on-itself offenders inside table cells.
 *
 * CLI: node tools/sb_audit_ui.cjs <artifact.html> [--screen today] [--sync-css]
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
if (!FILE) { console.error("usage: node tools/sb_audit_ui.cjs <artifact.html> [--screen today] [--sync-css]"); process.exit(2); }
const arg = (n, d) => { const i = argv.indexOf("--" + n); return i >= 0 && argv[i + 1] ? argv[i + 1] : d; };
const SCREEN = arg("screen", "today");
const VIEWPORT = arg("viewport", "1600x1000");
const SYNC = argv.includes("--sync-css");

let ARTIFACT = path.isAbsolute(FILE) ? FILE : path.join(REPO, FILE);
if (SYNC) {
  const css = fs.readFileSync(path.join(REPO, "ui", "css", "app.css"), "utf8")
    + "\n/* ---- hero.css ---- */\n" + fs.readFileSync(path.join(REPO, "ui", "css", "hero.css"), "utf8");
  const html = fs.readFileSync(ARTIFACT, "utf8");
  const a = html.indexOf("<style>"), b = html.indexOf("</style>", a);
  const out = path.join(REPO, ".sb_synccss", "auditui_" + path.basename(ARTIFACT));
  fs.mkdirSync(path.dirname(out), { recursive: true });
  fs.writeFileSync(out, html.slice(0, a + 7) + css + html.slice(b));
  ARTIFACT = out;
}

const ANALYZE = () => {
  const box = (e) => { const r = e.getBoundingClientRect(); return { l: Math.round(r.left), r: Math.round(r.right), w: Math.round(r.width), h: Math.round(r.height) }; };
  const out = {};

  // 1. cards per row + card widths
  const cards = [...document.querySelectorAll("#cards-map-slot .card")];
  const rows = {};
  cards.slice(0, 40).forEach((c) => { const b = box(c); (rows[b.l + ":" + Math.round(b.w / 10) * 10] ||= []).push(b.w); });
  out.cardCount = cards.length;
  out.cardsPerRow = Object.keys(rows).length ? Math.max(...Object.values(rows).map((v) => v.length)) : 0;
  out.distinctCardWidths = [...new Set(cards.map((c) => box(c).w))].slice(0, 8);

  // 2. flag bars that do not span their container
  out.flagFlush = [];
  document.querySelectorAll("#cards-map-slot .cardhead, #cards-map-slot .sectorhead, .bc-flag, [class*=flag]").forEach((f) => {
    const p = f.parentElement; if (!p) return;
    const fb = box(f), pb = box(p);
    const gap = pb.r - fb.r;
    if (gap > 4 && fb.w > 40) out.flagFlush.push({ cls: String(f.className).slice(0, 50), flagW: fb.w, parentW: pb.w, rightGap: gap });
  });
  out.flagFlush = out.flagFlush.slice(0, 12);

  // 3. text drawn on top of its own sibling text inside a cell/row (Record/Setups tables)
  const collide = [];
  document.querySelectorAll("td, .tr-cell, .tr-row, .rec-cell, li, .bc-mbi-row").forEach((cell) => {
    const kids = [...cell.children].filter((k) => k.getClientRects().length && k.textContent.trim());
    for (let i = 0; i < kids.length; i++) {
      for (let j = i + 1; j < kids.length; j++) {
        const A = kids[i].getBoundingClientRect(), B = kids[j].getBoundingClientRect();
        const ov = !(A.right <= B.left + 0.5 || B.right <= A.left + 0.5 || A.bottom <= B.top + 0.5 || B.bottom <= A.top + 0.5);
        if (ov) {
          collide.push({
            cell: cell.tagName + "." + String(cell.className).slice(0, 34),
            a: kids[i].textContent.trim().slice(0, 14), aW: Math.round(A.width), aH: Math.round(A.height),
            b: kids[j].textContent.trim().slice(0, 14), bW: Math.round(B.width), bH: Math.round(B.height),
            kind: (A.width < 12 && A.height > 20) || (B.width < 12 && B.height > 20) ? "STACKED-ONE-CHAR" : "OVERLAP",
          });
        }
      }
    }
  });
  out.cellCollisions = collide.length;
  out.cellCollisionSamples = collide.slice(0, 14);

  // 4. table columns / horizontal text direction anomalies
  out.verticalText = [...document.querySelectorAll("th, td, .rec-th, .rec-td")]
    .filter((e) => { const cs = getComputedStyle(e); return cs.writingMode !== "horizontal-tb"; })
    .map((e) => String(e.className).slice(0, 40)).slice(0, 8);

  // 5. computed colours on the record table header + first body cell
  const pick = (sel) => { const e = document.querySelector(sel); if (!e) return sel + ": MISSING"; const cs = getComputedStyle(e); return sel + " :: color=" + cs.color + " bg=" + cs.backgroundColor + " fontSize=" + cs.fontSize; };
  out.samples = [
    pick("#cards-map-slot .cardhead"), pick("#cards-map-slot .cardhead .row1"),
    pick("#cards-map-slot .sectorhead"), pick("#trackwrap th"), pick("#trackwrap td"),
    pick("#breadthwrap th"), pick("#breadthwrap td"),
  ];
  return out;
};

(async () => {
  const { chromium } = loadPlaywright();
  const [w, h] = VIEWPORT.split("x").map(Number);
  const browser = await chromium.launch();
  const page = await browser.newPage({ viewport: { width: w, height: h } });
  await page.goto("file:///" + ARTIFACT.replace(/\\/g, "/"), { waitUntil: "load", timeout: 180000 });
  await page.waitForFunction(() => { const s = document.getElementById("cards-map-slot"); return s && s.querySelectorAll(".card").length > 0; }, { timeout: 120000 }).catch(() => {});
  await page.waitForTimeout(3000);
  if (SCREEN !== "today") { await page.evaluate((s) => { try { window.SATMAPS_EXPLORE.go(s); } catch (e) {} }, SCREEN); await page.waitForTimeout(2500); }
  console.log(JSON.stringify(await page.evaluate(ANALYZE), null, 2));
  await browser.close();
})().catch((e) => { console.error(e); process.exit(1); });
