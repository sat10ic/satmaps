#!/usr/bin/env node
/* A.1fix pre-check — re-runs the (edited) ui/js/app.js against the CURRENT
 * artifact and reports whether the 23 previously-bare elements now carry copy.
 * Fast stand-in for the 10-minute rebuild: same registry, same rules, same page.
 * __PAYLOAD_JSON__ (a build-time placeholder in app.js) is mapped to window.DATA. */
const path = require("path");
const fs = require("fs");
const PLAYWRIGHT_PATH = "C:/Users/satta/Downloads/koreanguy/unidesk_terminal/node_modules/playwright";
const { chromium } = require(PLAYWRIGHT_PATH);
const HERE = path.resolve(__dirname, "..");
const HTML_PATH = path.join(HERE, "market_map_2026-09-21.html");
const FILE_URL = "file:///" + HTML_PATH.replace(/\\/g, "/");
const APP = fs.readFileSync(path.join(HERE, "ui", "js", "app.js"), "utf8").replace(/__PAYLOAD_JSON__/g, "window.DATA");
const SELS = ["canvas.rc-candles-cv", ".themepill", "span.thin-tag", "div.sec-pills", "div.cw-hud", "span.cw-ticker", "span.cw-px", "span.cw-chg", "span.cw-sub"];

(async () => {
  const browser = await chromium.launch();
  const page = await (await browser.newContext({ viewport: { width: 1440, height: 900 } })).newPage();
  const errs = [];
  page.on("pageerror", (e) => errs.push(String(e && e.message).slice(0, 160)));
  await page.goto(FILE_URL, { waitUntil: "load", timeout: 120000 });
  await page.waitForFunction("() => !!window.DATA", null, { timeout: 120000 });
  await page.waitForTimeout(1200);
  await page.addScriptTag({ content: "(function(){\n" + APP + "\n})();" });
  await page.waitForTimeout(1500);
  const res = await page.evaluate((sels) => sels.map((sel) => {
    const els = Array.from(document.querySelectorAll(sel));
    return {
      sel,
      n: els.length,
      covered: els.filter((el) => (el.getAttribute("title") || "").trim() || (el.getAttribute("aria-describedby") || "").trim()).length,
      keys: Array.from(new Set(els.map((el) => el.getAttribute("data-explain") || ""))).join(","),
      sampleTitle: (els[0] && els[0].getAttribute("title") || "").slice(0, 90),
    };
  }), SELS);
  console.log(JSON.stringify(res, null, 1));
  console.log("PAGE ERRORS: " + JSON.stringify(errs.slice(0, 4)));
  const bad = res.filter((r) => r.n > 0 && r.covered !== r.n);
  console.log(bad.length ? "PRECHECK RED: " + bad.map((b) => b.sel + " " + b.covered + "/" + b.n).join(" · ") : "PRECHECK GREEN: every listed selector fully covered");
  await browser.close();
  process.exit(bad.length ? 1 : 0);
})().catch((e) => { console.error("PRECHECK FATAL " + String(e && e.stack || e)); process.exit(2); });
