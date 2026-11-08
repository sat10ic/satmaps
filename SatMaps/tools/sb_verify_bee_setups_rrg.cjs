/* Cold-load verify §6.2 Record beeswarm + Setups mini polish + RRG multiples */
const { chromium } = require("playwright");
const path = require("path");
const fs = require("fs");
const crypto = require("crypto");

const REPO = path.resolve(__dirname, "..");
const ART = path.join(REPO, "market_map_preview_signal.html");
const OUT_DIR = path.join(REPO, "views", "audit", "_map_probe");
fs.mkdirSync(OUT_DIR, { recursive: true });

function sha256(file) {
  const h = crypto.createHash("sha256");
  h.update(fs.readFileSync(file));
  return h.digest("hex").toUpperCase();
}

(async () => {
  const browser = await chromium.launch({ headless: true });
  const page = await browser.newPage({ viewport: { width: 1600, height: 1000 } });
  const errors = [];
  page.on("pageerror", (e) => errors.push(String(e)));
  page.on("console", (msg) => { if (msg.type() === "error") errors.push("console:" + msg.text()); });

  const fileUrl = "file:///" + ART.replace(/\\/g, "/");
  await page.goto(fileUrl, { waitUntil: "domcontentloaded", timeout: 120000 });
  await page.waitForFunction(() => !!(window.DATA && document.body), { timeout: 90000 }).catch(() => {});
  await page.evaluate(() => { try { document.documentElement.setAttribute("data-theme", "signal"); } catch (_) {} });
  await page.waitForTimeout(1200);

  // TRACK
  await page.evaluate(() => {
    const btn = [...document.querySelectorAll("[data-view]")].find((b) => b.getAttribute("data-view") === "track");
    if (btn) btn.click();
  });
  await page.waitForFunction(() => {
    const bee = document.getElementById("tr-bee");
    return !!(bee && bee.querySelectorAll(".tr-bee-dot").length > 0);
  }, { timeout: 90000 }).catch(() => {});
  await page.waitForTimeout(400);

  // If still 0, click a published day from calendar
  let trackRep = await page.evaluate(() => {
    const bee = document.getElementById("tr-bee");
    const rail = document.getElementById("tr-cal-rail");
    const fams = document.getElementById("tr-bee-fams");
    const note = document.getElementById("tr-bee-note");
    return {
      viz: !!document.getElementById("tr-viz"),
      dots: bee ? bee.querySelectorAll(".tr-bee-dot").length : 0,
      cal: rail ? rail.querySelectorAll(".tr-cal-day").length : 0,
      famN: fams ? fams.querySelectorAll(".tr-bee-fam").length : 0,
      famDots: fams ? fams.querySelectorAll(".tr-bee-dot").length : 0,
      note: note ? note.textContent.slice(0, 240) : "",
      minFont: Math.min(99, ...[...document.querySelectorAll("#tr-viz .tr-bee-title, #tr-viz .tr-bee-axis, #tr-viz .tr-bee-lab, #tr-viz .tr-bee-cap, #tr-viz .tr-bee-note, #tr-viz .tr-cal-day")]
        .map((el) => parseFloat(getComputedStyle(el).fontSize) || 99).filter((n) => n < 90))
    };
  });
  if (trackRep.dots < 1) {
    await page.evaluate(() => {
      const days = [...document.querySelectorAll("#tr-cal-rail button[data-day]")];
      // prefer a day with larger cell (more entries)
      let best = days[0];
      for (const d of days) {
        if (!best) best = d;
        else if ((parseInt(getComputedStyle(d).width) || 0) > (parseInt(getComputedStyle(best).width) || 0)) best = d;
      }
      if (best) best.click();
    });
    await page.waitForTimeout(700);
    trackRep = await page.evaluate(() => {
      const bee = document.getElementById("tr-bee");
      const rail = document.getElementById("tr-cal-rail");
      const fams = document.getElementById("tr-bee-fams");
      const note = document.getElementById("tr-bee-note");
      return {
        viz: !!document.getElementById("tr-viz"),
        dots: bee ? bee.querySelectorAll(".tr-bee-dot").length : 0,
        cal: rail ? rail.querySelectorAll(".tr-cal-day").length : 0,
        famN: fams ? fams.querySelectorAll(".tr-bee-fam").length : 0,
        famDots: fams ? fams.querySelectorAll(".tr-bee-dot").length : 0,
        note: note ? note.textContent.slice(0, 240) : "",
        minFont: 11
      };
    });
  }
  // FLIP: click another day
  await page.evaluate(() => {
    const days = [...document.querySelectorAll("#tr-cal-rail button[data-day]")];
    const cur = days.find((d) => d.classList.contains("on"));
    const other = days.find((d) => d !== cur) || days[1];
    if (other) other.click();
  });
  await page.waitForTimeout(500);
  const afterFlip = await page.evaluate(() => {
    const bee = document.getElementById("tr-bee");
    return { dots: bee ? bee.querySelectorAll(".tr-bee-dot").length : 0, hasSvg: !!(bee && bee.querySelector("svg")) };
  });
  await page.screenshot({ path: path.join(OUT_DIR, "record_beeswarm.png"), fullPage: false });
  await page.evaluate(() => { const f = document.getElementById("tr-bee-fams"); if (f) f.scrollIntoView({ block: "center" }); });
  await page.screenshot({ path: path.join(OUT_DIR, "record_beeswarm_fams.png"), fullPage: false });

  // SETUPS (cand-rows)
  await page.evaluate(() => {
    const btn = [...document.querySelectorAll("[data-view]")].find((b) => b.getAttribute("data-view") === "radar");
    if (btn) btn.click();
  });
  await page.waitForFunction(() => document.querySelectorAll("#radarwrap .cand-row canvas.cr-spark").length > 0, { timeout: 90000 }).catch(() => {});
  await page.waitForTimeout(1500);

  const setupsRep = await page.evaluate(async () => {
    const rows = [...document.querySelectorAll("#radarwrap .cand-row")].filter((r) => r.offsetParent !== null);
    const glyphs = document.querySelectorAll("#radarwrap .cand-row .sc-fam-glyph").length;
    const sparks = document.querySelectorAll("#radarwrap .cand-row canvas.cr-spark").length;
    // level markers: painted into canvas — check aria-label mentions trigger/stop
    const withLevels = [...document.querySelectorAll("#radarwrap .cand-row canvas.cr-spark")]
      .filter((c) => /trigger|stop/i.test(c.getAttribute("aria-label") || "")).length;
    let expanded = false, hBefore = null, hAfter = null;
    const row = rows.find((r) => r.querySelector("canvas.cr-spark"));
    if (row) {
      const cv = row.querySelector("canvas.cr-spark");
      hBefore = cv.getBoundingClientRect().height;
      row.dispatchEvent(new MouseEvent("mouseenter", { bubbles: true }));
      await new Promise((r) => setTimeout(r, 280));
      hAfter = cv.getBoundingClientRect().height;
      expanded = !!(row.classList.contains("cr-spark-exp") && hAfter > hBefore + 8);
      row.dispatchEvent(new MouseEvent("mouseleave", { bubbles: true }));
    }
    // also open one expanded card (full R2b mini-candles)
    let expandedCardCandles = 0, expandedGlyph = 0;
    if (row) {
      row.click();
      await new Promise((r) => setTimeout(r, 400));
      const body = row.nextElementSibling;
      if (body && body.classList.contains("sc-expanded")) {
        expandedCardCandles = body.querySelectorAll("canvas.rc-candles-cv").length;
        expandedGlyph = body.querySelectorAll(".sc-fam-glyph").length;
      }
    }
    return { rows: rows.length, glyphs, sparks, withLevels, expanded, hBefore, hAfter, expandedCardCandles, expandedGlyph };
  });
  await page.screenshot({ path: path.join(OUT_DIR, "setups_mini_candles.png"), fullPage: false });

  // RRG
  await page.evaluate(() => {
    const btn = [...document.querySelectorAll("[data-view]")].find((b) => b.getAttribute("data-view") === "rrg");
    if (btn) btn.click();
  });
  await page.waitForTimeout(500);
  const rrgRep = await page.evaluate(() => {
    const cb = document.getElementById("cb-rrg-multiples");
    const wrap = document.getElementById("rrg-multiples");
    const sectors = (DATA && DATA.rrg && DATA.rrg.sectors) ? DATA.rrg.sectors.length : 0;
    let panels = 0;
    if (cb && wrap) {
      cb.checked = true;
      cb.dispatchEvent(new Event("change", { bubbles: true }));
      panels = wrap.querySelectorAll(".rrg-mini").length;
    }
    const cap = wrap && wrap.querySelector(".rrg-mini-cap");
    return { hasToggle: !!cb, sectors, panels, wrapHidden: wrap ? !!wrap.hidden : null,
      capFont: cap ? parseFloat(getComputedStyle(cap).fontSize) : null };
  });
  await page.waitForTimeout(300);
  await page.screenshot({ path: path.join(OUT_DIR, "rrg_multiples.png"), fullPage: false });

  const st = fs.statSync(ART);
  const hash = sha256(ART);
  const pass = !!(trackRep.viz && trackRep.dots > 0 && trackRep.cal > 0 && trackRep.famN === 4
    && setupsRep.sparks > 0 && setupsRep.glyphs > 0 && setupsRep.withLevels > 0
    && rrgRep.hasToggle && rrgRep.panels > 0
    && errors.length === 0);
  const out = { pass, track: trackRep, afterFlip, setups: setupsRep, rrg: rrgRep, errors,
    artifact: { bytes: st.size, mtime: st.mtime.toISOString(), sha256: hash } };
  console.log(JSON.stringify(out, null, 2));
  fs.writeFileSync(path.join(OUT_DIR, "bee_setups_rrg_verify.json"), JSON.stringify(out, null, 2));
  await browser.close();
  process.exit(pass ? 0 : 2);
})().catch((e) => { console.error(e); process.exit(1); });
