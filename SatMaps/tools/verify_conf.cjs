// Verify confidence scores in payload and radar cards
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
  const payloadConf = await p.evaluate(() => {
    const rows = window.DATA.rows;
    const cols = rows.cols;
    const confIdx = cols.indexOf("confidence");
    if (confIdx < 0) return { hasField: false };
    const vals = [];
    for (const row of rows.data) {
      const v = row[confIdx];
      if (v !== null && v !== undefined && v > 0) { vals.push(v); if (vals.length >= 10) break; }
    }
    return { hasField: true, sample: vals };
  });
  const pm = await p.$("#btn-mode-pro");
  if (pm) { try { await pm.click(); } catch (e) {} }
  await p.waitForTimeout(1000);
  const vb = await p.$('.viewmodes button[data-view="radar"]');
  if (vb) { try { await vb.click(); } catch (e) {} }
  await p.waitForTimeout(1500);
  const radarConf = await p.evaluate(() => {
    const cards = [...document.querySelectorAll(".radar-card")].slice(0, 5);
    return cards.map((c) => {
      const el = c.querySelector(".rc-conf-score, [class*=conf]");
      return el ? el.textContent.trim() : null;
    });
  });
  console.log(JSON.stringify({ payloadConf, radarConf, errs }, null, 1));
  await b.close();
  process.exit(0);
})();
