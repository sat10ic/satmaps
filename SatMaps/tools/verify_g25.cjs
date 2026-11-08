// G25 verification: RRG legend items render on the rrg view
const { chromium } = require("playwright");
const path = require("path");
(async () => {
  const file = "file:///" + path.resolve("market_map_2026-09-17.html").split(path.sep).join("/");
  const b = await chromium.launch();
  const p = await b.newPage({ viewport: { width: 1920, height: 1080 } });
  const errs = [];
  p.on("pageerror", (e) => errs.push(String(e).slice(0, 120)));
  await p.goto(file, { waitUntil: "domcontentloaded" });
  await p.waitForTimeout(2200);
  const pm = await p.$("#btn-mode-pro");
  if (pm) { try { await pm.click(); } catch (e) {} }
  await p.waitForTimeout(800);
  const vb = await p.$('.viewmodes button[data-view="rrg"]');
  if (vb) { try { await vb.click(); } catch (e) {} }
  await p.waitForTimeout(1200);
  const r = await p.evaluate(() => ({
    legendItems: document.querySelectorAll(".rrg-legend-item").length,
    legendVisible: (() => { const l = document.getElementById("rrg-legend"); return !!(l && (l.offsetWidth || l.offsetHeight)); })(),
  }));
  console.log(JSON.stringify({ ...r, errs }, null, 1));
  await b.close();
  process.exit(r.legendItems >= 12 && r.legendVisible && errs.length === 0 ? 0 : 1);
})();
