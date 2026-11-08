// G26 verification: longest ticker never clips (chip width >= text width) at md and lg
const { chromium } = require("playwright");
const path = require("path");
(async () => {
  const file = "file:///" + path.resolve("market_map_2026-09-17.html").split(path.sep).join("/");
  const b = await chromium.launch();
  const p = await b.newPage({ viewport: { width: 1920, height: 1080 } });
  const errs = [];
  p.on("pageerror", (e) => errs.push(String(e).slice(0, 120)));
  await p.goto(file, { waitUntil: "domcontentloaded" });
  await p.waitForTimeout(2500);
  const pm = await p.$("#btn-mode-pro");
  if (pm) { try { await pm.click(); } catch (e) {} }
  await p.waitForTimeout(2000);
  const audit = async () => p.evaluate(() => {
    let clipped = 0, checked = 0, longest = "";
    for (const c of document.querySelectorAll(".chip")) {
      const bEl = c.querySelector("b");
      if (!bEl) continue;
      checked++;
      if (bEl.scrollWidth > c.clientWidth + 1) {
        clipped++;
        if (!longest || bEl.textContent.length > longest.length) longest = bEl.textContent;
      }
    }
    return { checked, clipped, longest };
  });
  const md = await audit();
  // switch to lg density
  await p.evaluate(() => { const b2 = document.getElementById("btn-density-large"); if (b2) b2.click(); });
  await p.waitForTimeout(800);
  const lg = await audit();
  console.log(JSON.stringify({ md, lg, errs }, null, 1));
  await b.close();
  process.exit(md.clipped === 0 && lg.clipped === 0 && errs.length === 0 ? 0 : 1);
})();
