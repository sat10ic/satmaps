/* S-14c hover/tooltip state probe (reference 02 parity evidence). Read-only.
 * CLI: node tools/_s14c_hover.cjs <artifact.html> [outdir] */
"use strict";
const fs = require("fs");
const path = require("path");
const REPO = path.resolve(__dirname, "..");
const CAND = [
  path.join(REPO, "..", "unidesk_terminal", "node_modules", "playwright"),
  path.join(REPO, "node_modules", "playwright"),
  "playwright",
];
(process.env.NODE_PATH || "").split(path.delimiter).filter(Boolean).forEach((p) => CAND.push(path.join(p, "playwright")));
function lp() { for (const c of CAND) { try { return require(c); } catch (_) {} } throw new Error("playwright not found"); }
const FILE = path.resolve(process.argv[2] || "market_map_preview_signal.html");
const OUT = path.resolve(REPO, process.argv[3] || "views/audit/spec_s14c_after/states");
fs.mkdirSync(OUT, { recursive: true });

(async () => {
  const { chromium } = lp();
  const browser = await chromium.launch();
  const ctx = await browser.newContext({ viewport: { width: 1796, height: 900 }, deviceScaleFactor: 1 });
  const page = await ctx.newPage();
  await page.goto("file:///" + FILE.replace(/\\/g, "/"), { waitUntil: "load", timeout: 180000 });
  await page.waitForFunction(() => !!document.querySelector("#cards-map-slot .card"), { timeout: 45000 }).catch(() => {});
  await page.waitForTimeout(3000);
  const out = {};

  // hover a chip (stock tile) inside a card
  const chip = await page.$("#cards-map-slot .card .chip");
  if (chip) {
    await chip.hover();
    await page.waitForTimeout(700);
    out.chipHover = await page.evaluate(() => {
      const tips = [...document.querySelectorAll(".tooltip, [class*=tooltip], [class*=popover], [class*=tip]")].filter((e) => {
        const r = e.getBoundingClientRect(); const s = getComputedStyle(e);
        return r.width > 8 && r.height > 8 && s.display !== "none" && s.visibility !== "hidden";
      });
      return { visibleTipEls: tips.map((e) => String(e.className).slice(0, 80)), title: document.querySelector("#cards-map-slot .card .chip").getAttribute("title") };
    });
    await page.screenshot({ path: path.join(OUT, "hover_chip.png") });
  }

  // hover the first moves row in the rail
  const disc = await page.$("#today .disc-row");
  if (disc) {
    await disc.scrollIntoViewIfNeeded();
    await disc.hover();
    await page.waitForTimeout(700);
    out.discHover = await page.evaluate(() => {
      const row = document.querySelector("#today .disc-row");
      return { title: row ? row.getAttribute("title") : null };
    });
    await page.screenshot({ path: path.join(OUT, "hover_disc.png") });
  }

  // moves list crop (element screenshot) for the anatomy check
  const list = await page.$("#today .today-disc-list");
  if (list) {
    await list.scrollIntoViewIfNeeded();
    await page.waitForTimeout(300);
    await list.screenshot({ path: path.join(OUT, "moves_list_after.png") });
    out.movesListShot = "views/audit/spec_s14c_after/states/moves_list_after.png";
  }
  const head = await page.$("#today .today-disc-head");
  if (head) out.headText = await page.evaluate((e) => e.innerText.replace(/\s+/g, " ").trim(), head);

  fs.writeFileSync(path.join(OUT, "hover.json"), JSON.stringify(out, null, 1));
  console.log(JSON.stringify(out, null, 1));
  await browser.close();
})().catch((e) => { console.error(e); process.exit(1); });
