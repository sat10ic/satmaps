/* why didn't the masthead button mount? */
"use strict";
const fs = require("fs"), path = require("path");
const REPO = path.resolve(__dirname, "..");
const CAND = [
  path.join(REPO, "..", "unidesk_terminal", "node_modules", "playwright"),
  path.join(REPO, "node_modules", "playwright"),
  "playwright",
  "C:/Users/satta/.cache/codex-runtimes/codex-primary-runtime/dependencies/node/node_modules/playwright",
];
(process.env.NODE_PATH || "").split(path.delimiter).filter(Boolean).forEach((p) => CAND.push(path.join(p, "playwright")));
function lp() { for (const c of CAND) { try { return require(c); } catch (_) {} } throw new Error("pw missing"); }
const URLF = (f) => "file:///" + path.resolve(f).split(String.fromCharCode(92)).join("/");
(async () => {
  const { chromium } = lp();
  const b = await chromium.launch();
  const ctx = await b.newContext({ viewport: { width: 1600, height: 1000 } });
  const page = await ctx.newPage();
  const errs = [];
  page.on("pageerror", (e) => errs.push(String(e).slice(0, 300)));
  page.on("console", (m) => { if (m.type() === "error") errs.push("CONSOLE " + m.text().slice(0, 300)); });
  await page.goto(URLF(process.argv[2]), { waitUntil: "load", timeout: 300000 });
  await page.waitForFunction(() => document.querySelectorAll("#cards-map-slot .card").length > 10, { timeout: 200000 });
  await page.waitForTimeout(1500);
  const d = await page.evaluate(() => ({
    hasModule: !!window.SatMapsAnalyst,
    hasBoot: !!(window.SatMapsAnalyst && window.SatMapsAnalyst.boot),
    button: !!document.getElementById("btn-open-briefing"),
    settingsBtn: !!document.getElementById("btn-open-settings"),
    headerTag: (document.querySelector("header") || {}).tagName || null,
    headerChildren: document.querySelector("header") ? document.querySelector("header").children.length : null,
    analystInDom: document.querySelectorAll('[data-role="analyst-moves-link"]').length
                 + document.querySelectorAll('[data-role="analyst-drawer-row"]').length,
    state: window.SatMapsAnalyst ? window.SatMapsAnalyst.resolveState().state : null,
  }));
  console.log(JSON.stringify(d, null, 1));
  console.log("errors:", errs.slice(0, 6));
  await b.close();
})().catch((e) => { console.error("ERR", e.message); process.exit(2); });