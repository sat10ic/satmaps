#!/usr/bin/env node
/* O1/O3 design-lens captures, bound to the radar container itself.
 *   node tools/_o1o3_shots.cjs [--html market_map_2026-09-22.html]
 */
const path = require("path");
const fs = require("fs");
const PLAYWRIGHT_PATH = "C:/Users/satta/Downloads/koreanguy/unidesk_terminal/node_modules/playwright";
const { chromium } = require(PLAYWRIGHT_PATH);
const HERE = path.resolve(__dirname, "..");
const HTML_ARG = process.argv.includes("--html") ? process.argv[process.argv.indexOf("--html") + 1] : "market_map_2026-09-22.html";
const FILE_URL = "file:///" + path.join(HERE, HTML_ARG).replace(/\\/g, "/");
const OUT = path.join(HERE, "views", "build_checkpoints", "H_o1o3");

(async () => {
  fs.mkdirSync(OUT, { recursive: true });
  const browser = await chromium.launch();
  const page = await (await browser.newContext({ viewport: { width: 1440, height: 900 }, deviceScaleFactor: 2 })).newPage();
  const errs = [];
  page.on("pageerror", (e) => errs.push(String(e && e.message).slice(0, 160)));
  await page.goto(FILE_URL, { waitUntil: "load", timeout: 120000 });
  await page.waitForFunction("() => !!window.DATA", null, { timeout: 120000 });
  await page.waitForTimeout(3000);
  await page.evaluate(() => { const b = document.querySelector('.viewmodes button[data-view="radar"]'); if (b) b.click(); });
  await page.waitForTimeout(2500);

  const state = await page.evaluate(() => {
    const wrap = document.getElementById("radarwrap");
    const visibleScreens = Array.from(document.querySelectorAll("[id^='screen-'], #s1-wrap, .viewwrap"))
      .filter((el) => el.offsetParent !== null && el.getBoundingClientRect().height > 50)
      .map((el) => el.id + ":" + Math.round(el.getBoundingClientRect().height));
    return {
      modestatus: (document.getElementById("modestatus") || {}).textContent || null,
      radarwrap_display: wrap ? getComputedStyle(wrap).display : "no-node",
      radarwrap_rect: wrap ? wrap.getBoundingClientRect().toJSON() : null,
      visible_containers: visibleScreens.slice(0, 8),
      mode_btn_active: Array.from(document.querySelectorAll("#btn-mode-beginner, #btn-mode-pro"))
        .filter((b) => b.className.indexOf("on") >= 0).map((b) => b.id),
    };
  });

  const wrapHandle = await page.$("#radarwrap");
  if (wrapHandle) {
    const box = await wrapHandle.boundingBox();
    if (box) {
      await page.evaluate(() => window.scrollTo(0, document.getElementById("radarwrap").getBoundingClientRect().top + window.scrollY - 60));
      await page.waitForTimeout(500);
      await page.screenshot({ path: path.join(OUT, "radar_view_1440x900.png") });
    }
    try { await wrapHandle.screenshot({ path: path.join(OUT, "radarwrap_element.png") }); }
    catch (e) { state.radarwrap_shot_error = String(e.message).slice(0, 120); }
  }

  // the two candidate defects the vision pass flagged on the card face
  const defects = await page.evaluate(() => {
    const cards = Array.from(document.querySelectorAll(".radar-card[data-sym]"));
    const txt = cards.map((c) => c.innerText).join("\n");
    const replanned = (txt.match(/re-planned from [^\n]*/g) || []).slice(0, 6);
    const whyLines = (txt.match(/[^\n]*Why [^\n]*/g) || []).slice(0, 4).map((s) => JSON.stringify(s.slice(0, 60)));
    return { replanned, whyLines, cards: cards.length };
  });
  console.log(JSON.stringify({ ...state, defects, page_errors: errs.slice(0, 3) }, null, 1));
  await browser.close();
})().catch((e) => { console.error("SHOTS FATAL " + String(e && e.stack || e)); process.exit(2); });
