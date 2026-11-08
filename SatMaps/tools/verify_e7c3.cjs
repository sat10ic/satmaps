// Final E7 + C3 verification
const { chromium } = require("playwright");
const path = require("path");
(async () => {
  const file = "file:///" + path.resolve("market_map_2026-09-17.html").split(path.sep).join("/");
  const b = await chromium.launch();
  const p = await b.newPage({ viewport: { width: 1920, height: 1080 } });
  await p.goto(file, { waitUntil: "domcontentloaded" });
  await p.waitForTimeout(2500);
  const attrs = await p.evaluate(() => {
    const d = document.getElementById("drawer");
    let subject = null;
    for (const row of window.DATA.rows) {
      if (row.baseHi && row.px && !row.etf) {
        const g = evaluateStockGates(row);
        if (!(g.enabled && !g.passed)) { subject = row.s; openDrawer(row.s); break; }
      }
    }
    return { attrs: { role: d.getAttribute("role"), modal: d.getAttribute("aria-modal"), labelledby: d.getAttribute("aria-labelledby") }, subject };
  });
  await p.waitForTimeout(900);
  const c3 = await p.evaluate(() => ({
    dist: /% away/.test(document.getElementById("tp-pivot").innerHTML),
    adr: /ADR/.test(document.getElementById("tp-stop").innerHTML),
    withheldHidden: document.getElementById("plan-withheld-note").style.display === "none",
    focusId: document.activeElement ? document.activeElement.id : null,
    sizeLine: document.getElementById("tp-size-hud").textContent.slice(0, 46),
  }));
  console.log(JSON.stringify({ attrs: attrs.attrs, subject: attrs.subject, c3 }, null, 1));
  await b.close();
})();
