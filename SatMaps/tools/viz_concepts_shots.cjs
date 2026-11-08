// tools/viz_concepts_shots.cjs - headless check of design/prototype/viz_concepts.html at 1600x1000.
// Usage: node tools/viz_concepts_shots.cjs [outDir]
"use strict";
const path = require("path");
const fs = require("fs");
const SATMAPS = path.resolve(__dirname, "..");
const { chromium } = require(path.join(SATMAPS, "..", "unidesk_terminal", "node_modules", "playwright"));
const out = process.argv[2] || path.join(SATMAPS, "design", "data", "rb_vision", "concepts");
const file = "file:///" + path.join(SATMAPS, "design", "prototype", "viz_concepts.html").replace(/\\/g, "/");
fs.mkdirSync(out, { recursive: true });

(async () => {
  const browser = await chromium.launch({ headless: true });
  const ctx = await browser.newContext({ viewport: { width: 1600, height: 1000 }, deviceScaleFactor: 1, colorScheme: "light" });
  const page = await ctx.newPage();
  const errs = [];
  page.on("pageerror", e => errs.push("pageerror " + e));
  page.on("console", m => { if (m.type() === "error") errs.push("console " + m.text()); });
  page.on("requestfailed", r => errs.push("reqfail " + r.url()));
  await page.goto(file, { waitUntil: "networkidle", timeout: 60000 });
  await page.waitForFunction(() => window.__ready === true, null, { timeout: 20000 });
  await page.waitForTimeout(600);
  const shot = async (sel, name) => { await page.locator(sel).scrollIntoViewIfNeeded(); await page.waitForTimeout(500); const bb = await page.locator(sel).boundingBox(); await page.screenshot({ path: path.join(out, name), fullPage: true, clip: { x: bb.x, y: bb.y + (await page.evaluate(() => scrollY)), width: bb.width, height: bb.height } }); };
  const rep = {};
  rep.overflowX = await page.evaluate(() => ({ sw: document.documentElement.scrollWidth, iw: innerWidth }));
  await page.screenshot({ path: path.join(out, "00_top.png") });

  // 1
  await shot("#c1", "c1_default.png");
  const names = await page.evaluate(() => window.__viz.c1.names());
  rep.c1names = names.sort((a, b) => b[1] - a[1]).slice(0, 6);
  const pick = process.env.C1 || "Pharmaceuticals & Biotechnology";
  await page.evaluate(n => window.__viz.c1.hover(n), pick);
  await page.waitForTimeout(900);
  await shot("#c1", "c1_hover.png");
  await page.evaluate(n => window.__viz.c1.zoom(n), pick);
  await page.waitForTimeout(1900);
  await shot("#c1", "c1_zoom.png");
  await page.keyboard.press("Escape");
  await page.waitForTimeout(700);
  await page.evaluate(() => window.__viz.c1.frame(8));
  await page.waitForTimeout(500);
  await shot("#c1", "c1_scrub.png");
  await page.evaluate(() => window.__viz.c1.frame(15));

  // 2
  await shot("#c2", "c2_default.png");
  const top = await page.evaluate(() => window.__viz.c2.top()); rep.c2top = top;
  await page.evaluate(n => window.__viz.c2.hover(n), top[1]);
  await page.waitForTimeout(600);
  await shot("#c2", "c2_hover.png");
  const zi = process.env.C2 || "Industrial Products";
  await page.evaluate(n => window.__viz.c2.zoom(n), zi);
  await page.waitForTimeout(2300);
  await shot("#c2", "c2_zoom.png");
  await page.evaluate(() => window.__viz.c2.hoverDot("GRWRHITECH"));
  await page.waitForTimeout(600);
  await shot("#c2", "c2_zoom_hover.png");
  await page.keyboard.press("Escape");
  await page.waitForTimeout(900);

  // 3
  await shot("#c3", "c3_default.png");
  await page.evaluate(() => window.__viz.c3.hover(52));
  await page.waitForTimeout(500);
  await shot("#c3", "c3_hover.png");

  // 4
  await shot("#c4", "c4_default.png");
  const ig = await page.evaluate(() => window.__viz.c4.top()); rep.c4ig = ig;
  await page.evaluate(s => window.__viz.c4.hover(s), process.env.C4 || ig[0]);
  await page.waitForTimeout(800);
  await shot("#c4", "c4_hover.png");

  rep.overflow = await page.evaluate(() => [...document.querySelectorAll(".canvas, .stage")].map(e => [e.parentElement.id || e.id, e.scrollWidth, e.clientWidth]));
  rep.errs = errs;
  await browser.close();
  fs.writeFileSync(path.join(out, "report.json"), JSON.stringify(rep, null, 1));
  console.log(JSON.stringify(rep, null, 1));
})();
