/* Owner nav dump — ground truth of reachable views/tabs in the artifact (read-only). */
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
const artifact = process.argv[2] || path.join(REPO, "market_map_2026-10-01.html");
(async () => {
  const { chromium } = lp();
  const browser = await chromium.launch();
  const ctx = await browser.newContext({ viewport: { width: 1600, height: 1000 } });
  const page = await ctx.newPage();
  await page.goto(URLF(artifact), { waitUntil: "load", timeout: 240000 });
  await page.waitForFunction(() => document.querySelectorAll("#cards-map-slot .card").length > 10, { timeout: 180000 });
  const dump = await page.evaluate(() => {
    const out = {};
    out.dataViews = [...document.querySelectorAll("[data-view]")].map((b) => ({ v: b.getAttribute("data-view"), text: (b.textContent || "").trim().slice(0, 30), vis: !!b.offsetParent }));
    const E = window.SATMAPS_EXPLORE;
    out.explore = E ? { hasGo: typeof E.go === "function", screens: E.screens ? (Array.isArray(E.screens) ? E.screens : Object.keys(E.screens)) : null, current: typeof E.currentScreen === "function" ? E.currentScreen() : null } : null;
    out.settingsButtons = [...document.querySelectorAll("button,a,[role=button]")].filter((b) => /settings|setup|gear|config|prefs/i.test((b.id || "") + (b.className || "") + (b.title || "") + (b.getAttribute("aria-label") || ""))).map((b) => ({ id: b.id, cls: String(b.className).slice(0, 50), title: (b.title || "").slice(0, 50), label: (b.getAttribute("aria-label") || "").slice(0, 40) })).slice(0, 25);
    out.hostIds = ["settingswrap", "sm-tab-gates", "sm-tab-info", "screenerwrap", "labwrap", "ipowrap", "epwrap", "trackwrap", "today", "drawer", "cards-map-slot"].map((id) => [id, !!document.getElementById(id)]);
    return out;
  });
  console.log(JSON.stringify(dump, null, 1));
  await browser.close();
})().catch((e) => { console.error("ERR", e.message); process.exit(1); });
