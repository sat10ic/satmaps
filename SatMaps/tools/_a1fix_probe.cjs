#!/usr/bin/env node
/* A.1fix probe — WHY do the 23 tagged elements lack copy? Reads the built
 * artifact only; writes a small JSON report to the repo (never stdout-piped). */
const path = require("path");
const fs = require("fs");
const PLAYWRIGHT_PATH = "C:/Users/satta/Downloads/koreanguy/unidesk_terminal/node_modules/playwright";
const { chromium } = require(PLAYWRIGHT_PATH);
const HERE = path.resolve(__dirname, "..");
const HTML_PATH = path.join(HERE, "market_map_2026-09-21.html");
const FILE_URL = "file:///" + HTML_PATH.replace(/\\/g, "/");
const SELS = ["canvas.rc-candles-cv", ".themepill", "span.thin-tag", "div.sec-pills", "div.cw-hud", "span.cw-ticker", "span.cw-px", "span.cw-chg", "span.cw-sub"];

(async () => {
  const browser = await chromium.launch();
  const page = await (await browser.newContext({ viewport: { width: 1440, height: 900 } })).newPage();
  await page.goto(FILE_URL, { waitUntil: "load", timeout: 120000 });
  await page.waitForFunction("() => !!window.DATA", null, { timeout: 120000 });
  await page.waitForTimeout(1500);
  const out = await page.evaluate((sels) => {
    const chainOf = (el) => {
      const out = [];
      let n = el.parentNode;
      for (let i = 0; i < 4 && n && n.tagName; i++) {
        out.push(n.tagName.toLowerCase() + (n.id ? "#" + n.id : "") + (n.className && typeof n.className === "string" ? "." + n.className.trim().split(/\s+/).slice(0, 2).join(".") : ""));
        n = n.parentNode;
      }
      return out.join(" < ");
    };
    return sels.map((sel) => {
      let els = [];
      try { els = Array.from(document.querySelectorAll(sel)); } catch (_) { els = []; }
      return {
        sel,
        n: els.length,
        sample: els.slice(0, 10).map((el) => ({
          id: el.id || "",
          cls: (el.getAttribute("class") || "").slice(0, 60),
          text: (el.textContent || "").replace(/\s+/g, " ").trim().slice(0, 50),
          title: (el.getAttribute("title") || "").slice(0, 40),
          desc: (el.getAttribute("aria-describedby") || "").slice(0, 40),
          expl: el.getAttribute("data-explain") || "",
          kids: el.children ? el.children.length : 0,
          hiddenAnc: !!(el.closest("[hidden]") || el.closest("[style*='display:none']") || el.closest("dialog:not([open])")),
          chain: chainOf(el),
        })),
      };
    });
  }, SELS);
  // registry + view state
  const app = await page.evaluate(() => ({
    keys: (window.SatMapsExplain && window.SatMapsExplain.keys) ? window.SatMapsExplain.keys().length : -1,
    hasApply: !!(window.SatMapsExplain && window.SatMapsExplain.applyExplain),
    view: (window.STATE && window.STATE.view) || "?",
    mode: (window.STATE && window.STATE.mode) || "?",
    secPillsHtmlLen: (document.getElementById("sec-pills") || {}).innerHTML ? document.getElementById("sec-pills").innerHTML.length : -1,
    ribbonHidden: (() => { const r = document.getElementById("sectorribbon"); return r ? (r.hidden || getComputedStyle(r).display === "none") : null; })(),
    legendHidden: (() => { const r = document.getElementById("map-legend"); return r ? (r.hidden || getComputedStyle(r).display === "none") : null; })(),
    canvases: document.querySelectorAll("canvas.rc-candles-cv").length,
    canvasesInS1: document.querySelectorAll("#screen-s1 canvas.rc-candles-cv").length,
    s1Cards: document.querySelectorAll("#screen-s1 .s1-setup-card").length,
    storeReady: !!window.CANDLE_STORE,
    dataExplainCount: document.querySelectorAll("[data-explain]").length,
  }));
  fs.writeFileSync(path.join(HERE, "views", "build_checkpoints", "_probe_a1fix.json"), JSON.stringify({ app, out }, null, 1));
  console.log("PROBE OK: " + JSON.stringify(app));
  console.error("report -> views/build_checkpoints/_probe_a1fix.json");
  await browser.close();
  process.exit(0);
})().catch((e) => { console.error("PROBE FATAL " + String(e && e.stack || e)); process.exit(2); });
