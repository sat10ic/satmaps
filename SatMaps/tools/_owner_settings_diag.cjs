/* settings modal diagnostic — why is dialog content not captured? */
"use strict";
const fs = require("fs"), path = require("path");
const REPO = path.resolve(__dirname, "..");
const CAND = [path.join(REPO, "..", "unidesk_terminal", "node_modules", "playwright"), path.join(REPO, "node_modules", "playwright"), "playwright", "C:/Users/satta/.cache/codex-runtimes/codex-primary-runtime/dependencies/node/node_modules/playwright"];
(process.env.NODE_PATH || "").split(path.delimiter).filter(Boolean).forEach((p) => CAND.push(path.join(p, "playwright")));
function lp() { for (const c of CAND) { try { return require(c); } catch (_) {} } throw new Error("pw missing"); }
const URLF = (f) => "file:///" + path.resolve(f).split(String.fromCharCode(92)).join("/");
(async () => {
  const { chromium } = lp();
  const browser = await chromium.launch();
  const ctx = await browser.newContext({ viewport: { width: 1600, height: 1000 } });
  const page = await ctx.newPage();
  await page.goto(URLF(process.argv[2] || path.join(REPO, "market_map_2026-10-01.html")), { waitUntil: "load", timeout: 300000 });
  await page.waitForFunction(() => document.querySelectorAll("#cards-map-slot .card").length > 10, { timeout: 200000 });
  const r1 = await page.evaluate(() => {
    const dlg = document.getElementById("settings-dialog");
    return { exists: !!dlg, openBefore: dlg ? dlg.open : null };
  });
  await page.evaluate(() => { const b = document.getElementById("btn-open-settings"); if (b) b.click(); });
  await page.waitForTimeout(800);
  const r2 = await page.evaluate(() => {
    const dlg = document.getElementById("settings-dialog");
    const cs = dlg ? getComputedStyle(dlg) : null;
    const pane = document.getElementById("sm-tab-gates");
    const hint = document.getElementById("gate-clrange-hint");
    const pcs = pane ? getComputedStyle(pane) : null;
    return {
      open: dlg ? dlg.open : null,
      display: cs ? cs.display : null, position: cs ? cs.position : null,
      dlgOffsetParentNull: dlg ? dlg.offsetParent === null : null,
      paneDisplay: pcs ? pcs.display : null,
      paneText: pane ? (pane.textContent || "").replace(/\s+/g, " ").slice(0, 180) : null,
      has55: pane ? pane.textContent.includes("55%") : null,
      hintExists: !!hint, hintText: hint ? hint.textContent.slice(0, 120) : null,
      dialogTextLen: dlg ? dlg.textContent.length : null,
      inBody: dlg ? (dlg.parentElement && dlg.parentElement.tagName) : null,
      topLayerGuess: dlg ? (dlg.matches(":modal") ? "modal" : "not-modal") : null,
    };
  });
  console.log(JSON.stringify({ before: r1, after: r2 }, null, 1));
  // walker test: click gates tab, then replicate EXTRACT's visibility logic vs checkVisibility
  await page.evaluate(() => { const b = document.querySelector('.sm-tab[data-tab="gates"]'); if (b) b.click(); });
  await page.waitForTimeout(600);
  const wt = await page.evaluate(() => {
    const pane = document.getElementById("sm-tab-gates");
    const res = { paneDisplay: getComputedStyle(pane).display, total: 0, passOffset: 0, passCheckVis: 0, samples: [] };
    const walk = (el) => {
      for (const c of el.childNodes) {
        if (c.nodeType === 1) {
          const cs = getComputedStyle(c);
          if (cs.display === "none" || cs.visibility === "hidden") continue;
          walk(c);
        } else if (c.nodeType === 3) {
          const raw = (c.textContent || "").replace(/\s+/g, " ").trim();
          if (!raw || raw.length < 2) continue;
          res.total++;
          const p = c.parentElement;
          if (!(p.offsetParent === null && getComputedStyle(p).position !== "fixed")) res.passOffset++;
          if (typeof p.checkVisibility === "function" ? p.checkVisibility({ checkOpacity: true, checkVisibilityCSS: true }) : true) res.passCheckVis++;
          if (res.samples.length < 3) res.samples.push({ t: raw.slice(0, 60), offPar: p.offsetParent === null, pos: getComputedStyle(p).position, vis: typeof p.checkVisibility === "function" ? p.checkVisibility() : "n/a" });
        }
      }
    };
    walk(pane);
    // rect test on a few pane elements
    res.rects = [];
    for (const el of pane.querySelectorAll(".sm-hint, .sm-card-title, .sm-field, input, button")) {
      const r = el.getBoundingClientRect();
      if (res.rects.length < 6) res.rects.push({ cls: String(el.className).slice(0, 30), w: Math.round(r.width), h: Math.round(r.height), ow: el.offsetWidth, oh: el.offsetHeight });
    }
    return res;
  });
  console.log("WALKER TEST:", JSON.stringify(wt, null, 1));
  await browser.close();
})().catch((e) => { console.error("ERR", e.message); process.exit(1); });
/* appended: walker test inside the dialog */
