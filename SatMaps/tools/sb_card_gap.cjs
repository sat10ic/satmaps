/* Compare the LIVE build's theme card against the owner-approved reference.
 *
 * Measures the specific claims in the add-on (HANDOFF_..._ADDON_NEWSPRINT_BLUE §5.5) so the
 * gap is numbers, not adjectives. Read-only.
 *
 * Usage: node tools/sb_card_gap.cjs <artifact.html>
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

const FILE = process.argv.slice(2).find((a) => !a.startsWith("--"));
if (!FILE) { console.error("usage: node tools/sb_card_gap.cjs <artifact.html>"); process.exit(2); }
const ART = path.isAbsolute(FILE) ? FILE : path.join(REPO, FILE);

const PROBE = () => {
  const b = (e) => { if (!e) return null; const r = e.getBoundingClientRect(); return { x: Math.round(r.x), y: Math.round(r.y), w: Math.round(r.width), h: Math.round(r.height) }; };
  const cards = [...document.querySelectorAll("#cards-map-slot .card")];
  const c0 = cards[0];
  const head = c0 && c0.querySelector(".cardhead");
  const row1 = head && head.querySelector(".row1");
  const med = c0 && c0.querySelector('.hudpill[data-explain="hudpill-median"]');
  const mood = c0 && c0.querySelector(".cardhead-mood");
  const name = c0 && c0.querySelector(".cardhead .row1 b");
  const chips = c0 && c0.querySelector(".chips");
  const slot = document.getElementById("cards-map-slot");

  // how many cards share the first card's row (same top +/- 4px)
  const top = c0 ? Math.round(c0.getBoundingClientRect().top) : null;
  const sameRow = cards.filter((c) => Math.abs(c.getBoundingClientRect().top - top) < 4).length;

  const widths = [...new Set(cards.map((c) => Math.round(c.getBoundingClientRect().width)))];

  return {
    cardCount: cards.length,
    distinctCardWidths: widths,
    cardsInFirstRow: sameRow,
    card0: b(c0),
    head: b(head),
    headBg: head ? getComputedStyle(head).backgroundColor : null,
    nameBg: name ? getComputedStyle(name).backgroundColor : null,
    nameColor: name ? getComputedStyle(name).color : null,
    nameFlagW: b(name) ? b(name).w : null,
    headW: b(head) ? b(head).w : null,
    cardW: b(c0) ? b(c0).w : null,
    moodPresent: !!mood,
    moodText: mood ? mood.textContent.trim() : null,
    moodDisplay: mood ? getComputedStyle(mood).display : null,
    heroPresent: !!med,
    heroText: med ? med.textContent.trim() : null,
    heroFontSize: med ? getComputedStyle(med).fontSize : null,
    heroBox: b(med),
    chipGridCols: chips ? getComputedStyle(chips).gridTemplateColumns : null,
    chipCount: chips ? chips.children.length : 0,
    // the right-side dead space the screenshot shows
    slotBox: b(slot),
    cardsRightmost: cards.length ? Math.round(Math.max(...cards.map((c) => c.getBoundingClientRect().right))) : null,
    slotRight: slot ? Math.round(slot.getBoundingClientRect().right) : null,
    // section-flag rule: is the head's background full-bleed across the card?
    headRightGapVsCard: (b(head) && b(c0)) ? b(c0).w - b(head).w : null,
    cardBorder: c0 ? getComputedStyle(c0).borderTopWidth + " " + getComputedStyle(c0).borderTopColor : null,
    cardShadow: c0 ? getComputedStyle(c0).boxShadow : null,
  };
};

(async () => {
  const { chromium } = loadPlaywright();
  const browser = await chromium.launch();
  const page = await browser.newPage({ viewport: { width: 1600, height: 1000 }, deviceScaleFactor: 1 });
  const errs = [];
  page.on("pageerror", (e) => errs.push(String(e.message).slice(0, 200)));
  page.on("console", (m) => { if (m.type() === "error") errs.push(m.text().slice(0, 200)); });
  await page.goto("file:///" + ART.replace(/\\/g, "/"), { waitUntil: "load", timeout: 240000 });
  await page.waitForFunction(() => {
    const s = document.getElementById("cards-map-slot");
    return s && s.querySelectorAll(".card").length > 0;
  }, { timeout: 180000 }).catch(() => {});
  await page.waitForTimeout(4000);
  const out = await page.evaluate(PROBE);
  out.consoleErrors = errs.slice(0, 5);
  console.log(JSON.stringify(out, null, 2));
  await browser.close();
})().catch((e) => { console.error(e); process.exit(1); });
