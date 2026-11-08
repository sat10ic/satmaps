// U4 verification v2
const { chromium } = require("playwright");
const path = require("path");
(async () => {
  const file = "file:///" + path.resolve("market_map_2026-09-17.html").split(path.sep).join("/");
  const b = await chromium.launch();
  const p = await b.newPage({ viewport: { width: 1920, height: 1080 } });
  await p.goto(file, { waitUntil: "domcontentloaded" });
  await p.waitForTimeout(2500);
  const out = {};
  out.payload = await p.evaluate(() => {
    const v = window.DATA.vision;
    if (!v) return null;
    return { generation: v.generation, mode: v.mode, sessionDate: v.sessionDate, symbols: Object.keys(v.bySymbol || {}).length, sample: Object.keys(v.bySymbol || {}).slice(0, 5) };
  });
  out.subject = await p.evaluate(() => {
    const v = window.DATA.vision;
    return v ? Object.keys(v.bySymbol)[0] : null;
  });
  await p.evaluate((s) => { try { setBeginnerStep("s3"); renderS3(s); } catch (e) {} }, out.subject);
  await p.waitForTimeout(700);
  out.block = await p.evaluate(() => {
    const d = document.querySelector(".vision-shadow");
    if (!d) return { present: false };
    return { present: true,
             stale: !!d.querySelector(".vision-stale"),
             meta: (d.querySelector(".vision-meta") || {}).textContent ? d.querySelector(".vision-meta").textContent.slice(0, 100) : null,
             summary: (d.querySelector(".vision-summary") || {}).textContent ? d.querySelector(".vision-summary").textContent.slice(0, 110) : null };
  });
  // absent case: an uncovered symbol
  const uncovered = await p.evaluate(() => {
    const v = window.DATA.vision || {};
    const rows = allActiveRows();
    const hit = rows.find((r) => !v.bySymbol || !v.bySymbol[r.s]);
    return hit ? hit.s : null;
  });
  out.uncovered = uncovered;
  if (uncovered) {
    await p.evaluate((s) => { try { renderS3(s); } catch (e) {} }, uncovered);
    await p.waitForTimeout(500);
    out.absentCase = await p.evaluate(() => ({ blockPresent: !!document.querySelector(".vision-shadow") }));
  }
  console.log(JSON.stringify(out, null, 1));
  await b.close();
})();
