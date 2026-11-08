const path = require("path");
const { chromium } = require("playwright");

const HTML = "file:///C:/Users/satta/Downloads/koreanguy/SatMaps/market_map_2026-09-17.html";
const OUT = "C:/Users/satta/Downloads/koreanguy/SatMaps/views/launch_audit";
const VIEWPORTS = [
  { w: 1920, h: 1080, tag: "1920" },
  { w: 1366, h: 768, tag: "1366" },
];

(async () => {
  const browser = await chromium.launch();
  for (const vp of VIEWPORTS) {
    const ctx = await browser.newContext({ viewport: { width: vp.w, height: vp.h } });
    const page = await ctx.newPage();
    page.on("pageerror", (e) => console.log(`[${vp.tag}] PAGEERROR:`, e.message));
    page.on("console", (m) => { if (m.type() === "error") console.log(`[${vp.tag}] CONSOLE-ERR:`, m.text().slice(0, 200)); });
    await page.goto(HTML, { waitUntil: "load", timeout: 60000 });
    await page.waitForTimeout(2500);

    const shot = async (name) => {
      await page.screenshot({ path: path.join(OUT, `${name}_${vp.tag}.png`) });
      console.log(`shot ${name}_${vp.tag}.png`);
    };

    // Beginner steps S1-S4
    await page.evaluate(() => { if (typeof setBeginnerStep === "function") setBeginnerStep("s1"); });
    await page.waitForTimeout(1200);
    await shot("beg_s1");
    await page.evaluate(() => setBeginnerStep("s2"));
    await page.waitForTimeout(1800);
    await shot("beg_s2_map");
    await page.evaluate(() => setBeginnerStep("s3"));
    await page.waitForTimeout(1800);
    await shot("beg_s3");
    await page.evaluate(() => setBeginnerStep("s4"));
    await page.waitForTimeout(1500);
    await shot("beg_s4");

    // Pro mode views
    await page.evaluate(() => setMode("pro"));
    await page.waitForTimeout(1500);
    for (const v of ["cards", "matrix", "bubbles", "rrg", "radar"]) {
      await page.evaluate((v) => {
        document.querySelector(`.viewmodes button[data-view="${v}"]`).click();
      }, v);
      await page.waitForTimeout(v === "radar" || v === "rrg" ? 2200 : 1500);
      await shot(`pro_${v}`);
    }

    // Drawer on a liquid name with a base
    const sym = await page.evaluate(() => {
      const rows = (window.DATA && DATA.rows) || [];
      const r = rows.find((x) => x.baseHi > 0 && x.baseLo > 0 && x.adtvCr > 20) ||
                rows.find((x) => x.baseHi > 0 && x.adtvCr > 5);
      if (!r) return null;
      const s = r.sym || r.symbol || r.t;
      if (typeof openDrawer === "function") openDrawer(s);
      return s;
    });
    console.log(`[${vp.tag}] drawer symbol:`, sym);
    await page.waitForTimeout(1800);
    await shot("drawer_liquid");

    // close drawer, open settings
    await page.evaluate(() => { if (typeof closeDrawer === "function") closeDrawer(); });
    await page.waitForTimeout(400);
    await page.evaluate(() => {
      const b = document.getElementById("btn-open-settings") || document.getElementById("btn-b-settings");
      if (b) b.click();
    });
    await page.waitForTimeout(1200);
    await shot("settings");

    await ctx.close();
  }
  await browser.close();
  console.log("DONE");
})().catch((e) => { console.error("FATAL", e); process.exit(1); });
