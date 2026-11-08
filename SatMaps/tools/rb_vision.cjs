// tools/rb_vision.cjs - orchestrator vision check for the RB rebuild (UX spec v2 §5).
// Usage: node tools/rb_vision.cjs <baseUrl> <outDir> <route>[,<route>...] [light|dark] [w] [h] [hover]
// Per route: full-viewport PNG + JSON metrics (load = visible [data-el] ids, page scroll, data-blue outside [data-act="1"], console errors).
// Optional "hover" flag: after the route's PNG, the mouse moves onto the first visible [data-viz-mark] and <route>_hover.png is saved
// (the floating hover card and highlights are then in the frame). Metrics record which mark was hovered.
"use strict";
const path = require("path");
const fs = require("fs");
const SATMAPS = path.resolve(__dirname, "..");
const { chromium } = require(path.join(SATMAPS, "..", "unidesk_terminal", "node_modules", "playwright"));

(async () => {
  const rawArgs = process.argv.slice(2);
  const hover = rawArgs.includes("hover");
  const [base, outDir, routes, scheme = "light", w = "1600", h = "1000"] = rawArgs.filter((a) => a !== "hover");
  fs.mkdirSync(outDir, { recursive: true });
  const browser = await chromium.launch({ headless: true });
  const ctx = await browser.newContext({ viewport: { width: +w, height: +h }, deviceScaleFactor: 1, colorScheme: scheme });
  const report = {};
  for (const r of routes.split(",")) {
    const page = await ctx.newPage();
    const errs = [];
    page.on("pageerror", e => errs.push(String(e)));
    page.on("console", m => { if (m.type() === "error") errs.push(m.text()); });
    await page.goto(`${base}/#${r}`, { waitUntil: "networkidle", timeout: 60000 }).catch(e => errs.push("goto " + e));
    await page.waitForTimeout(3500);
    const m = await page.evaluate((H) => {
      const vis = e => { const b = e.getBoundingClientRect(); return b.width > 0 && b.height > 0 && b.top < H && b.bottom > 0; };
      const mast = document.querySelector('[data-el="G-NAV"]');
      const els = [...document.querySelectorAll("[data-el]")].filter(vis).filter(e => !(mast && mast.contains(e)) && !/\.row$/.test(e.dataset.el));
      const rows = [...document.querySelectorAll("[data-el$='.row']")].filter(vis);
      // data blue: any element outside [data-act="1"] and outside chrome whose color/background/border is the signal blue family
      const blueRe = /rgb\(\s*(2[0-9]|3[0-9]|4[0-9]|5[0-9]|6[0-9]|7[0-9]|8[0-9]|9[0-9]),\s*(4[0-9]|5[0-9]|6[0-9]|7[0-9]|8[0-9]|9[0-9]|1[0-2][0-9]),\s*(2[0-5][0-9])\)/;
      const main = document.querySelector("main") || document.body;
      const blue = [];
      for (const e of main.querySelectorAll("*")) {
        if (!vis(e) || e.closest('[data-act="1"]') || e.closest('[data-el="G-NAV"]') || e.closest(".chrome-blue")) continue;
        const cs = getComputedStyle(e);
        for (const k of ["color", "backgroundColor", "borderLeftColor", "outlineColor", "fill", "stroke"]) {
          if (blueRe.test(cs[k] || "") && !(k.startsWith("border") && cs.borderLeftWidth === "0px") && !(k === "outlineColor" && cs.outlineStyle === "none")) { blue.push((e.dataset.el || e.className || e.tagName) + ":" + k); break; }
        }
        if (blue.length > 15) break;
      }
      return { load: els.length, ids: [...new Set(els.map(e => e.dataset.el))], rows: rows.length,
        scrollH: document.documentElement.scrollHeight, innerH: innerHeight, blue,
        hon: (document.querySelector('[data-el$="HON"]') || {}).innerText || null,
        text: document.body.innerText.slice(0, 2500) };
    }, +h);
    await page.screenshot({ path: path.join(outDir, `${r}_${scheme}.png`), fullPage: process.env.RB_FULL === "1" });
    report[r] = { ...m, errs: errs.slice(0, 8) };
    /* RB_DRAWER=1: click the first visible [data-el$=".row"] (COMMAND rows), screenshot the stock drawer as <route>_drawer.png.
       Then open the LAYER 2 forensics block and capture the SC5 peers tile as <route>_drawer_sc5.png, plus a hover on its first mark. */
    if (process.env.RB_DRAWER === "1") {
      const row = page.locator("[data-el$='.row']:visible").first();
      if (await row.count()) {
        await row.click().catch(e => errs.push("drawer click " + e));
        await page.waitForTimeout(2500);
        report[r].drawer = await page.evaluate(() => ({ open: !!document.querySelector(".ed-root"), sym: (document.querySelector(".ed-head h2") || {}).textContent || null }));
        await page.screenshot({ path: path.join(outDir, `${r}_drawer.png`) });
        const forensics = page.locator(".ed-layer2 > summary", { hasText: "forensics" }).first();
        if (await forensics.count()) {
          await forensics.click().catch(e => errs.push("forensics click " + e));
          await page.waitForTimeout(800);
        }
        const tile = page.locator(".ed-tile", { hasText: "Is it the best in its industry?" }).first();
        if (await tile.count()) {
          await tile.scrollIntoViewIfNeeded().catch(() => undefined);
          await page.waitForTimeout(400);
          await tile.screenshot({ path: path.join(outDir, `${r}_drawer_sc5.png`) });
          const pm = tile.locator("[data-viz-mark]").first();
          if (await pm.count()) {
            const b = await pm.boundingBox();
            if (b) {
              await page.mouse.move(b.x + b.width / 2, b.y + b.height / 2);
              await page.waitForTimeout(500);
              await page.screenshot({ path: path.join(outDir, `${r}_drawer_sc5_hover.png`) });
              report[r].drawer.sc5Hover = { mark: await pm.getAttribute("data-viz-mark"), png: `${r}_drawer_sc5_hover.png` };
            }
          }
          report[r].drawer.sc5 = `${r}_drawer_sc5.png`;
        } else report[r].drawer.sc5 = { error: "SC5 tile not found (drawer closed or no peer data)" };
      } else report[r].drawer = { error: "no visible [data-el$=\".row\"] on this route" };
    }
    if (hover) {
      const mark = page.locator("[data-viz-mark]:visible").first();
      if (await mark.count()) {
        await mark.scrollIntoViewIfNeeded().catch(() => undefined);
        const b = await mark.boundingBox();
        if (b) {
          await page.mouse.move(b.x + b.width / 2, b.y + b.height / 2);
          await page.waitForTimeout(500);
          await page.screenshot({ path: path.join(outDir, `${r}_hover.png`) });
          report[r].hover = { mark: await mark.getAttribute("data-viz-mark"), png: `${r}_hover.png` };
        } else report[r].hover = { error: "first [data-viz-mark] has no box" };
      } else report[r].hover = { error: "no visible [data-viz-mark] on this route" };
    }
    await page.close();
  }
  fs.writeFileSync(path.join(outDir, `metrics_${scheme}.json`), JSON.stringify(report, null, 1));
  for (const [r, m] of Object.entries(report)) console.log(r, "load", m.load, "rows", m.rows, "scroll", m.scrollH, "/", m.innerH, "blue", m.blue.length, "errs", m.errs.length);
  await browser.close();
})();
