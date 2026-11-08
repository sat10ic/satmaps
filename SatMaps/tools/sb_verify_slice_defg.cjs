/* Cold-load verify §6.2 slices D/E/F on market_map_preview_signal.html */
const { chromium } = require("playwright");
const path = require("path");
const fs = require("fs");

const REPO = path.resolve(__dirname, "..");
const ART = path.join(REPO, "market_map_preview_signal.html");
const OUT_DIR = path.join(REPO, "views", "audit", "_map_probe");
fs.mkdirSync(OUT_DIR, { recursive: true });

(async () => {
  const browser = await chromium.launch({ headless: true });
  const page = await browser.newPage({ viewport: { width: 1440, height: 1100 } });
  const errors = [];
  page.on("pageerror", (e) => errors.push(String(e)));
  page.on("console", (msg) => {
    if (msg.type() === "error") errors.push("console:" + msg.text());
  });

  const fileUrl = "file:///" + ART.replace(/\\/g, "/");
  await page.goto(fileUrl, { waitUntil: "domcontentloaded", timeout: 120000 });
  await page.waitForFunction(() => {
    const t = document.getElementById("today");
    return t && t.querySelector(".mbi-bullet, .today-t1-bullets");
  }, { timeout: 90000 }).catch(() => {});

  // allow stepped fills
  await page.waitForTimeout(1200);

  const rep = await page.evaluate(() => {
    const bullets = [...document.querySelectorAll(".mbi-bullet")];
    const fills = [...document.querySelectorAll(".mbi-bullet-fill")];
    const marks = document.querySelectorAll(".mbi-bullet-mark").length;
    const miss = document.querySelectorAll(".mbi-bullet-miss").length;
    const titles = bullets.map((b) => b.title || "");
    const vals = [...document.querySelectorAll(".mbi-bullet-val")].map((v) => v.textContent);
    const t3 = document.querySelector(".today-t3-heat, .today-t3");
    const t3cells = t3 ? t3.querySelectorAll(".today-t3-cell").length : 0;
    const waffles = [...document.querySelectorAll(".today-waffle")];
    const grids = [...document.querySelectorAll(".today-waffle-grid")];
    const won = document.querySelectorAll(".today-waffle-grid > i.w-on").length;
    const woff = document.querySelectorAll(".today-waffle-grid > i.w-off").length;
    const waffleLabs = waffles.map((w) => (w.querySelector(".today-waffle-lab") || {}).textContent || "");
    // font sizes floor
    const sample = document.querySelector(".mbi-bullet-lab, .today-waffle-lab, .dh-fresh-lab");
    let minFont = null;
    if (sample) {
      minFont = parseFloat(getComputedStyle(sample).fontSize);
    }
    return {
      bullets: bullets.length,
      fills: fills.length,
      marks,
      miss,
      titlesWithRule: titles.filter((t) => /green when|NH ≥|orange/i.test(t)).length,
      vals,
      t3cells,
      waffles: waffles.length,
      grids: grids.length,
      won,
      woff,
      waffleLabs,
      minFont,
      hasBulletsClass: !!document.querySelector(".today-t1-bullets"),
    };
  });

  // Navigate to Health / data health if possible
  let healthRep = { present: false };
  try {
    // Try explore menu -> Health
    const clicked = await page.evaluate(() => {
      const buttons = [...document.querySelectorAll("button, a, [role=button], .explore-item, [data-view]")];
      const hit = buttons.find((b) => /health|feeds|data health/i.test((b.textContent || "") + " " + (b.getAttribute("data-view") || "")));
      if (hit) { hit.click(); return (hit.textContent || "").trim().slice(0, 40); }
      // direct host
      const host = document.getElementById("datahealthwrap");
      if (host && window.SATMAPS_EXPLORE && window.SATMAPS_EXPLORE.go) {
        try { window.SATMAPS_EXPLORE.go("health"); return "go(health)"; } catch (e) {}
        try { window.SATMAPS_EXPLORE.go("datahealth"); return "go(datahealth)"; } catch (e) {}
      }
      return null;
    });
    await page.waitForTimeout(800);
    healthRep = await page.evaluate(() => {
      const box = document.querySelector(".dh-fresh, [data-el='feed-freshness-timeline']");
      if (!box) {
        return {
          present: false,
          hostLen: (document.getElementById("datahealthwrap") || {}).innerHTML?.length || 0,
          bodySnip: document.body.innerText.slice(0, 200)
        };
      }
      const rows = [...box.querySelectorAll(".dh-fresh-row")];
      return {
        present: true,
        rows: rows.length,
        labels: rows.map((r) => (r.querySelector(".dh-fresh-lab") || {}).textContent || ""),
        staleBars: box.querySelectorAll(".dh-fresh-stale").length,
        vals: rows.map((r) => (r.querySelector(".dh-fresh-val") || {}).textContent || ""),
      };
    });
    healthRep.nav = clicked;
  } catch (e) {
    healthRep = { present: false, err: String(e) };
  }

  // Screenshots
  const todayShot = path.join(OUT_DIR, "mbi_bullets_waffles.png");
  const t1 = await page.$(".today-t1, .today-t1-bullets, #today");
  if (t1) {
    // shot a region covering bullets + waffles + t3
    const box = await page.evaluate(() => {
      const a = document.querySelector(".today-t1");
      const b = document.querySelector(".today-waffles");
      const c = document.querySelector(".today-t3");
      const nodes = [a, b, c].filter(Boolean);
      if (!nodes.length) return null;
      const rects = nodes.map((n) => n.getBoundingClientRect());
      const top = Math.min(...rects.map((r) => r.top));
      const left = Math.min(...rects.map((r) => r.left));
      const right = Math.max(...rects.map((r) => r.right));
      const bottom = Math.max(...rects.map((r) => r.bottom));
      return { x: Math.max(0, left - 8), y: Math.max(0, top - 8), width: Math.min(1400, right - left + 16), height: Math.min(900, bottom - top + 16) };
    });
    if (box && box.width > 10 && box.height > 10) {
      await page.screenshot({ path: todayShot, clip: box });
    } else {
      await page.screenshot({ path: todayShot, fullPage: false });
    }
  }

  const healthShot = path.join(OUT_DIR, "feed_freshness_timeline.png");
  const dh = await page.$(".dh-fresh");
  if (dh) await dh.screenshot({ path: healthShot }).catch(() => {});

  const passD = rep.bullets === 6 && rep.fills >= 5 && rep.titlesWithRule >= 5 && rep.t3cells === 20;
  const passF = rep.waffles === 3 && rep.grids === 3 && (rep.won + rep.woff) === 300;
  const passE = !!healthRep.present && healthRep.rows >= 3 && healthRep.staleBars >= 1;

  const out = {
    passD, passE, passF,
    rep, healthRep,
    consoleErrors: errors.slice(0, 20),
    shots: { todayShot, healthShot: fs.existsSync(healthShot) ? healthShot : null }
  };
  console.log(JSON.stringify(out, null, 2));
  const ok = passD && passF && passE && errors.length === 0;
  await browser.close();
  process.exit(ok ? 0 : 2);
})().catch((e) => {
  console.error(e);
  process.exit(1);
});
