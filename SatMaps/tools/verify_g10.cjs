// G10 verification: surveillance + large-print intel on Stock Story (absent = absent)
const { chromium } = require("playwright");
const path = require("path");
(async () => {
  const file = "file:///" + path.resolve("market_map_2026-09-17.html").split(path.sep).join("/");
  const b = await chromium.launch();
  const p = await b.newPage({ viewport: { width: 1920, height: 1080 } });
  const errs = [];
  p.on("pageerror", (e) => errs.push(String(e).slice(0, 140)));
  await p.goto(file, { waitUntil: "domcontentloaded" });
  await p.waitForTimeout(2500);
  const out = {};
  out.payload = await p.evaluate(() => {
    const v = window.DATA.intel;
    if (!v) return null;
    return { surveillance: Object.keys(v.surveillance || {}).length,
             dealSymbols: Object.keys(v.deals || {}).length,
             sampleDeal: (v.deals[Object.keys(v.deals)[0]] || [null])[0] };
  });
  // covered subject: a symbol with intel that is also in today's rows
  const subject = await p.evaluate(() => {
    const v = window.DATA.intel || {};
    const rows = allActiveRows();
    const have = new Set(rows.map((r) => r.s));
    const dealSym = Object.keys(v.deals || {}).find((s) => have.has(s));
    const surSym = Object.keys(v.surveillance || {}).find((s) => have.has(s));
    return { dealSym, surSym, pick: dealSym || surSym };
  });
  out.subject = subject;
  if (subject.pick) {
    await p.evaluate((s) => { try { setBeginnerStep("s3"); renderS3(s); } catch (e) {} }, subject.pick);
    await p.waitForTimeout(700);
    out.block = await p.evaluate(() => {
      const d = document.querySelector(".intel-block");
      if (!d) return { present: false };
      return { present: true,
               text: d.textContent.replace(/\s+/g, " ").slice(0, 200) };
    });
  }
  // absent case
  const uncovered = await p.evaluate(() => {
    const v = window.DATA.intel || {};
    const rows = allActiveRows();
    const hit = rows.find((r) => !(v.deals && v.deals[r.s]) && !(v.surveillance && v.surveillance[r.s]));
    return hit ? hit.s : null;
  });
  if (uncovered) {
    await p.evaluate((s) => { try { renderS3(s); } catch (e) {} }, uncovered);
    await p.waitForTimeout(500);
    out.absentCase = await p.evaluate(() => ({ blockPresent: !!document.querySelector(".intel-block") }));
  }
  console.log(JSON.stringify(out, null, 1));
  await b.close();
  process.exit(errs.length === 0 ? 0 : 1);
})();
