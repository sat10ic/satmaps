/* Measure the masthead + stat row against the owner's reference (brutal_B_light.png).
 *
 * Reference geometry read off that image (1392x636):
 *   masthead  60px tall; blue brand block on the LEFT with the wordmark;
 *             nav tabs 13-14px uppercase, 2px ink dividers, selected tab = blue fill;
 *             right cluster in mono 12px: "25 SEP 2026 · EOD", a 2px-bordered Ctrl K keycap,
 *             a WORDS/NUMBERS two-cell segmented control, settings, "OFFLINE · EOD";
 *             3px ink rule under the whole bar.
 *   stat row  5 equal cells split by 2px ink rules, a 3px rule underneath;
 *             each cell = 11px mono uppercase label in ink-muted OVER a 22px mono value.
 *
 * CLI: node tools/sb_header_gap.cjs <artifact.html>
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
if (!FILE) { console.error("usage: node tools/sb_header_gap.cjs <artifact.html>"); process.exit(2); }
let ART = path.isAbsolute(FILE) ? FILE : path.join(REPO, FILE);

const css = fs.readFileSync(path.join(REPO, "ui", "css", "app.css"), "utf8")
  + "\n/* ---- hero.css ---- */\n" + fs.readFileSync(path.join(REPO, "ui", "css", "hero.css"), "utf8");
const html = fs.readFileSync(ART, "utf8");
const ia = html.indexOf("<style>"), ib = html.indexOf("</style>", ia);
fs.mkdirSync(path.join(REPO, ".sb_synccss"), { recursive: true });
const synced = path.join(REPO, ".sb_synccss", "hdr.html");
fs.writeFileSync(synced, html.slice(0, ia + 7) + css + html.slice(ib));

const PROBE = () => {
  const box = (e) => { if (!e) return null; const r = e.getBoundingClientRect(); return { x: Math.round(r.x), y: Math.round(r.y), w: Math.round(r.width), h: Math.round(r.height) }; };
  const cs = (e, p) => (e ? getComputedStyle(e)[p] : null);

  const topbar = document.querySelector(".satmaps-topbar");
  const brand = document.querySelector(".satmaps-brand");
  const wordmark = document.querySelector(".satmaps-wordmark");
  const nav = document.querySelector(".satmaps-primary-nav");
  const tabs = [...document.querySelectorAll(".satmaps-nav-tab")];
  const activeTab = document.querySelector(".satmaps-nav-tab.is-active");
  const actions = document.querySelector(".satmaps-actions");
  const statStrip = document.querySelector("#pulse-strip");
  const statItems = [...document.querySelectorAll("#pulse-strip .pulse-item")];

  return {
    topbar: box(topbar),
    topbarBg: cs(topbar, "backgroundColor"),
    topbarBorderBottom: cs(topbar, "borderBottom"),
    brand: box(brand),
    brandBg: cs(brand, "backgroundColor"),
    wordmark: box(wordmark),
    wordmarkSize: cs(wordmark, "fontSize"),
    wordmarkColor: cs(wordmark, "color"),
    navBox: box(nav),
    tabCount: tabs.length,
    tabLabels: tabs.map((t) => t.textContent.trim()),
    tabFontSize: tabs[0] ? cs(tabs[0], "fontSize") : null,
    tabHeight: tabs[0] ? box(tabs[0]).h : null,
    activeTabBg: cs(activeTab, "backgroundColor"),
    activeTabColor: cs(activeTab, "color"),
    actionsBox: box(actions),
    actionsText: actions ? actions.innerText.replace(/\s+/g, " ").trim().slice(0, 90) : null,
    statStrip: box(statStrip),
    statStripBg: cs(statStrip, "backgroundColor"),
    statStripBorderBottom: cs(statStrip, "borderBottom"),
    statItemCount: statItems.length,
    statItems: statItems.map((it) => {
      const k = it.querySelector(".pulse-k");
      const v = it.querySelector(".pulse-v");
      return {
        text: it.innerText.replace(/\s+/g, " ").trim().slice(0, 30),
        box: box(it),
        labelSize: k ? cs(k, "fontSize") : null,
        labelTransform: k ? cs(k, "textTransform") : null,
        valueSize: v ? cs(v, "fontSize") : null,
        valueColor: v ? cs(v, "color") : null,
        display: cs(it, "display"),
      };
    }),
    // is the stat row a 5-cell grid or an inline strip?
    statStripDisplay: cs(statStrip, "display"),
    statStripFlexWrap: cs(statStrip, "flexWrap"),
    statStripHeight: statStrip ? Math.round(statStrip.getBoundingClientRect().height) : null,
  };
};

(async () => {
  const { chromium } = loadPlaywright();
  const browser = await chromium.launch();
  const page = await browser.newPage({ viewport: { width: 1392, height: 900 }, deviceScaleFactor: 2 });
  await page.goto("file:///" + synced.replace(/\\/g, "/"), { waitUntil: "load", timeout: 240000 });
  await page.waitForFunction(() => {
    const s = document.getElementById("cards-map-slot");
    return s && s.querySelectorAll(".card").length > 0;
  }, { timeout: 180000 }).catch(() => {});
  await page.waitForTimeout(3500);
  console.log(JSON.stringify(await page.evaluate(PROBE), null, 2));
  const out = path.join(REPO, "views/audit/_map_probe/header_repro.png");
  fs.mkdirSync(path.dirname(out), { recursive: true });
  await page.screenshot({ path: out, clip: { x: 0, y: 0, width: 1392, height: 200 } });
  console.log("header shot -> " + path.relative(REPO, out));
  await browser.close();
})().catch((e) => { console.error(e); process.exit(1); });
