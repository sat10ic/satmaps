#!/usr/bin/env node
/* tools/sb_verify_css.cjs - verify CSS-only changes without a 12-minute rebuild.
 *
 * Patches the CURRENT ui/css/app.css + hero.css into a temporary copy of the artifact
 * (the same concatenation build_theme_matrix.py performs), then measures the two
 * claims the wave made in CSS: the theme card hero numeral renders at the addon's 40px
 * at desktop and laptop widths. JS is untouched, so this is a valid
 * check for CSS changes only.
 *
 * CLI: node tools/sb_verify_css.cjs <artifact.html>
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
if (!FILE) { console.error("usage: node tools/sb_verify_css.cjs <artifact.html>"); process.exit(2); }
const ART = path.isAbsolute(FILE) ? FILE : path.join(REPO, FILE);

const css = fs.readFileSync(path.join(REPO, "ui", "css", "app.css"), "utf8")
  + "\n/* ---- hero.css ---- */\n"
  + fs.readFileSync(path.join(REPO, "ui", "css", "hero.css"), "utf8");
const html = fs.readFileSync(ART, "utf8");
const a = html.indexOf("<style>");
const b = html.indexOf("</style>", a);
const out = path.join(REPO, ".sb_synccss", "cssonly.html");
fs.mkdirSync(path.dirname(out), { recursive: true });
fs.writeFileSync(out, html.slice(0, a + 7) + css + html.slice(b));

const MEASURE = () => {
  const hero = document.querySelector('.hudpill[data-explain="hudpill-median"]');
  return {
    heroFontSize: hero ? getComputedStyle(hero).fontSize : "no hero pill",
    heroFontFamily: hero ? getComputedStyle(hero).fontFamily.split(",")[0] : null,
    heroText: hero ? hero.textContent.trim() : null,
  };
};

(async () => {
  const { chromium } = loadPlaywright();
  const browser = await chromium.launch();
  const results = {};
  for (const vp of [{ width: 1600, height: 1000 }, { width: 1280, height: 800 }]) {
    const page = await browser.newPage({ viewport: vp });
    await page.goto("file:///" + out.replace(/\\/g, "/"), { waitUntil: "load", timeout: 180000 });
    await page.waitForFunction(() => {
      const s = document.getElementById("cards-map-slot");
      return s && s.querySelectorAll(".card").length > 0;
    }, { timeout: 120000 }).catch(() => {});
    await page.waitForTimeout(2500);
    results[vp.width + "x" + vp.height] = await page.evaluate(MEASURE);
    await page.close();
  }
  console.log(JSON.stringify(results, null, 2));
  const d = results["1600x1000"];
  const l = results["1280x800"];
  console.log("\n-- checks --");
  console.log((d.heroFontSize === "40px" ? "PASS" : "FAIL") + "  desktop: hero numeral is 40px (got " + d.heroFontSize + ", text " + d.heroText + ")");
  console.log((l.heroFontSize === "40px" ? "PASS" : "FAIL") + "  laptop: hero numeral is 40px (got " + l.heroFontSize + ", text " + l.heroText + ")");
  console.log((/Space Grotesk/.test(d.heroFontFamily || "") || d.heroFontFamily === '"IBM Plex Mono"' ? "INFO" : "INFO") + "  hero numeral font: " + d.heroFontFamily);
  await browser.close();
})().catch((e) => { console.error(e); process.exit(1); });
