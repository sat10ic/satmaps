const path = require("path");
const { chromium } = require("playwright");
const HTML = "file:///C:/Users/satta/Downloads/koreanguy/SatMaps/market_map_2026-09-17.html";
const OUT = "C:/Users/satta/Downloads/koreanguy/SatMaps/views/launch_audit";
(async () => {
  const browser = await chromium.launch();
  for (const vp of [{ w: 1920, h: 1080, tag: "1920" }, { w: 1366, h: 768, tag: "1366" }]) {
    const ctx = await browser.newContext({ viewport: { width: vp.w, height: vp.h } });
    const page = await ctx.newPage();
    await page.goto(HTML, { waitUntil: "load", timeout: 60000 });
    await page.waitForTimeout(2500);
    const sym = await page.evaluate(() => {
      const rows = (window.DATA && DATA.rows) || [];
      const r = rows.find((x) => x.baseHi > 0 && x.baseLo > 0 && x.adtvCr > 20) ||
                rows.find((x) => x.baseHi > 0 && x.adtvCr > 5);
      if (!r) return null;
      openDrawer(r.s);
      return r.s + " adtv=" + r.adtvCr;
    });
    console.log(`[${vp.tag}] drawer:`, sym);
    await page.waitForTimeout(1800);
    await page.screenshot({ path: path.join(OUT, `drawer_liquid_${vp.tag}.png`) });
    await ctx.close();
  }
  await browser.close();
  console.log("DONE");
})().catch((e) => { console.error("FATAL", e); process.exit(1); });
