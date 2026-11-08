"use strict";
const path = require("path");
const REPO = path.resolve("C:/Users/satta/Downloads/koreanguy/SatMaps");
function load() {
  for (const c of [
    path.join(REPO, "../unidesk_terminal/node_modules/playwright"),
    path.join(REPO, "node_modules/playwright"),
    "playwright",
  ]) { try { return require(c); } catch (_) {} }
  throw new Error("no pw");
}
(async () => {
  const { chromium } = load();
  const b = await chromium.launch();
  const p = await b.newPage({ viewport: { width: 1400, height: 800 } });
  const errs = [];
  p.on("pageerror", (e) => errs.push(String(e.message).slice(0, 120)));
  await p.goto("file:///" + path.join(REPO, "market_map_preview_signal.html").replace(/\\/g, "/"), {
    waitUntil: "load", timeout: 300000,
  });
  await p.waitForTimeout(5000);
  const r = await p.evaluate(() => {
    const svg = document.querySelector("#pulse-above50 .pulse-spark, .pulse-item .pulse-spark");
    const cols = [...document.querySelectorAll(".pulse-spark-col")];
    const widths = cols.slice(0, 5).map((c) => Number(c.getAttribute("width")));
    return {
      w: svg && svg.getAttribute("width"),
      n: cols.length,
      widths,
      poly: document.querySelectorAll(".pulse-spark polyline").length,
    };
  });
  console.log(JSON.stringify({ r, errs }, null, 2));
  const shot = path.join(REPO, "views/audit/_map_probe/pulse_thick_cols.png");
  const el = await p.$("#pulse-above50");
  if (el) await el.screenshot({ path: shot });
  await b.close();
})().catch((e) => { console.error(e); process.exit(2); });
