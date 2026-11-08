// G21 functional verification: min-price filter reduces radar rows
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
  const vb = await p.$('.viewmodes button[data-view="radar"]');
  if (vb) { try { await vb.click(); } catch (e) {} }
  await p.waitForTimeout(1500);
  const before = await p.evaluate(() => document.querySelectorAll(".radar-card").length);
  await p.evaluate(() => {
    const i = document.getElementById("inp-min-price");
    if (i) { i.value = "500"; i.dispatchEvent(new Event("change", { bubbles: true })); }
  });
  await p.waitForTimeout(900);
  const after = await p.evaluate(() => ({
    cards: document.querySelectorAll(".radar-card").length,
    minPrice: (typeof STATE !== "undefined" && STATE.minPrice) || null,
  }));
  console.log(JSON.stringify({ before, after, errs }, null, 1));
  await b.close();
  process.exit(errs.length === 0 && after.cards < before ? 0 : 1);
})();
