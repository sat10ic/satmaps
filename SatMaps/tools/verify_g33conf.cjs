// G33-CONF verification: confidence badge on radar cards, sorted descending
const { chromium } = require("playwright");
const path = require("path");
(async () => {
  const file = "file:///" + path.resolve("market_map_2026-09-18.html").split(path.sep).join("/");
  const b = await chromium.launch();
  const p = await b.newPage({ viewport: { width: 1920, height: 1080 } });
  const errs = [];
  p.on("pageerror", (e) => errs.push(String(e).slice(0, 120)));
  await p.goto(file, { waitUntil: "domcontentloaded" });
  await p.waitForTimeout(2500);
  const pm = await p.$("#btn-mode-pro");
  if (pm) { try { await pm.click(); } catch (e) {} }
  await p.waitForTimeout(1000);
  const vb = await p.$('.viewmodes button[data-view="radar"]');
  if (vb) { try { await vb.click(); } catch (e) {} }
  await p.waitForTimeout(1500);
  const r = await p.evaluate(() => {
    const cards = [...document.querySelectorAll(".radar-card")];
    const confs = cards.map((c) => {
      const el = c.querySelector(".rc-conf");
      return el ? parseInt(el.textContent) : null;
    }).filter((v) => v !== null);
    const sorted = confs.every((v, i) => i === 0 || confs[i - 1] >= v);
    return { cards: cards.length, withConf: confs.length, values: confs.slice(0, 8), sortedDesc: sorted };
  });
  console.log(JSON.stringify({ ...r, errs }, null, 1));
  await b.close();
  process.exit(r.withConf >= 3 && r.sortedDesc && errs.length === 0 ? 0 : 1);
})();
