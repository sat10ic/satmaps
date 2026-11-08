/* temp diagnostic: what do product rows actually carry for c / turnoverCr? */
"use strict";
const path = require("path");
const REPO = path.resolve(__dirname, "..");
const CAND = [path.join(REPO, "..", "unidesk_terminal", "node_modules", "playwright"), path.join(REPO, "node_modules", "playwright"), "playwright"];
(process.env.NODE_PATH || "").split(path.delimiter).filter(Boolean).forEach((p) => CAND.push(path.join(p, "playwright")));
function lp() { for (const c of CAND) { try { return require(c); } catch (_) {} } throw new Error("playwright not found"); }
const FILE = path.resolve(process.argv[2]);
const URLF = "file:///" + FILE.split(String.fromCharCode(92)).join("/");
(async () => {
  const { chromium } = lp();
  const browser = await chromium.launch();
  const ctx = await browser.newContext({ viewport: { width: 1600, height: 1000 } });
  const page = await ctx.newPage();
  await page.goto(URLF, { waitUntil: "load", timeout: 180000 });
  await page.waitForTimeout(2500);
  const out = await page.evaluate(() => {
    const rows = (typeof allActiveRows === "function") ? allActiveRows() : ((window.DATA && Array.isArray(DATA.rows)) ? DATA.rows : []);
    const n = rows.length;
    const cnt = (f) => rows.filter(f).length;
    const sample = rows.slice(0, 3).map((r) => ({ s: r.s, c: r.c, cType: typeof r.c, turnoverCr: r.turnoverCr, tType: typeof r.turnoverCr, adtvCr: r.adtvCr, adtvSum: r.adtvSum, keys: Object.keys(r) }));
    const sample2 = rows.filter((r) => r && r.s === "RELIANCE").slice(0, 1).map((r) => ({ s: r.s, c: r.c, turnoverCr: r.turnoverCr, adtvCr: r.adtvCr }));
    return {
      n,
      withS: cnt((r) => r && r.s),
      withNumC: cnt((r) => r && typeof r.c === "number"),
      withAnyC: cnt((r) => r && r.c != null && r.c !== ""),
      withNumT: cnt((r) => r && typeof r.turnoverCr === "number"),
      withAnyT: cnt((r) => r && r.turnoverCr != null),
      withTgt: cnt((r) => r && typeof r.turnoverCr === "number" && r.turnoverCr > 1),
      withNumCAndT: cnt((r) => r && typeof r.c === "number" && typeof r.turnoverCr === "number" && r.turnoverCr > 1),
      sample, sample2
    };
  });
  console.log(JSON.stringify(out, null, 1));
  await browser.close();
})().catch((e) => { console.error("FAIL: " + (e && e.message)); process.exit(1); });
