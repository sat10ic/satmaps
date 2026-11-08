// B4 closeout: drawer chart price lines render (visual capture + no errors)
const { chromium } = require("playwright");
const path = require("path");
(async () => {
  const file = "file:///" + path.resolve("market_map_2026-09-17.html").split(path.sep).join("/");
  const b = await chromium.launch();
  const p = await b.newPage({ viewport: { width: 1920, height: 1080 } });
  const errs = [];
  p.on("pageerror", (e) => errs.push(String(e).slice(0, 160)));
  await p.goto(file, { waitUntil: "domcontentloaded" });
  await p.waitForTimeout(2500);
  // open drawer for a with-base, gate-passing liquid name
  const sym = await p.evaluate(() => {
    for (const r of allActiveRows()) {
      if (r.baseHi && r.baseLo && r.px && (r.adtvCr || 0) > 50) {
        const g = evaluateStockGates(r);
        if (!(g.enabled && !g.passed)) { openDrawer(r.s); return r.s; }
      }
    }
    return null;
  });
  await p.waitForTimeout(1800);
  const chart = await p.evaluate(() => {
    const c = document.querySelector("#lux-chart-container canvas");
    return { canvasPresent: !!c, canvasW: c ? c.width : 0, canvasH: c ? c.height : 0 };
  });
  await p.screenshot({ path: "views/trader_review/11-drawer-pricelines.png" });
  console.log(JSON.stringify({ subject: sym, chart, pageErrors: errs }, null, 1));
  await b.close();
  process.exit(chart.canvasPresent && errs.length === 0 ? 0 : 1);
})();
