const { chromium } = require("playwright");
const path = require("path");
const fs = require("fs");
const REPO = path.resolve(__dirname, "..");
const ART = path.join(REPO, "market_map_preview_signal.html");
const OUT = path.join(REPO, "views", "audit", "_map_probe");
(async () => {
  const browser = await chromium.launch({ headless: true });
  const page = await browser.newPage({ viewport: { width: 1440, height: 1200 } });
  await page.goto("file:///" + ART.replace(/\\/g, "/"), { waitUntil: "domcontentloaded", timeout: 120000 });
  await page.waitForSelector(".today-t1-bullets .mbi-bullet", { timeout: 90000 });
  await page.waitForTimeout(1500);
  // Scroll today into view
  await page.evaluate(() => {
    const t = document.getElementById("today");
    if (t) t.scrollIntoView({ block: "start" });
  });
  await page.waitForTimeout(300);
  const clip = await page.evaluate(() => {
    const nodes = [
      document.querySelector(".today-t1"),
      document.querySelector(".today-t3"),
      document.querySelector(".today-waffles"),
    ].filter(Boolean);
    const rects = nodes.map((n) => n.getBoundingClientRect());
    const top = Math.min(...rects.map((r) => r.top + window.scrollY));
    const left = Math.min(...rects.map((r) => r.left + window.scrollX));
    const right = Math.max(...rects.map((r) => r.right + window.scrollX));
    const bottom = Math.max(...rects.map((r) => r.bottom + window.scrollY));
    return {
      x: Math.max(0, left - 8),
      y: Math.max(0, top - 8 - window.scrollY),
      width: Math.min(1420, right - left + 16),
      height: Math.min(1000, bottom - top + 16),
      scrollY: window.scrollY,
      tops: rects.map((r) => r.top),
      heights: rects.map((r) => r.height),
    };
  });
  console.log("clip", JSON.stringify(clip));
  // Use element screenshots separately for reliability
  const t1 = await page.$(".today-t1");
  if (t1) await t1.screenshot({ path: path.join(OUT, "mbi_bullets.png") });
  const t3 = await page.$(".today-t3");
  if (t3) await t3.screenshot({ path: path.join(OUT, "mbi_t3_heat.png") });
  const wf = await page.$(".today-waffles");
  if (wf) await wf.screenshot({ path: path.join(OUT, "participation_waffles.png") });
  // Combined: full page region via page screenshot with clip in viewport coords
  if (clip.width > 20 && clip.height > 20) {
    const y = Math.max(0, Math.min(...clip.tops) - 8);
    await page.screenshot({
      path: path.join(OUT, "mbi_bullets_waffles.png"),
      clip: { x: 8, y: y, width: Math.min(1420, clip.width + 40), height: Math.min(980, clip.height + 20) }
    });
  }
  // Health
  await page.evaluate(() => { if (window.SATMAPS_EXPLORE) window.SATMAPS_EXPLORE.go("health"); });
  await page.waitForSelector(".dh-fresh", { timeout: 15000 });
  await page.waitForTimeout(400);
  const dh = await page.$(".dh-fresh");
  if (dh) await dh.screenshot({ path: path.join(OUT, "feed_freshness_timeline.png") });
  for (const name of ["mbi_bullets.png","mbi_t3_heat.png","participation_waffles.png","mbi_bullets_waffles.png","feed_freshness_timeline.png"]) {
    const p = path.join(OUT, name);
    console.log(name, fs.existsSync(p) ? fs.statSync(p).size : "MISSING");
  }
  await browser.close();
})().catch((e) => { console.error(e); process.exit(1); });
