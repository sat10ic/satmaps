// Combined verify: XP/MBI panel, gate-vs-facts headers, base box pixels, USIC tags.
const { chromium } = require("playwright");
const path = require("path");
(async () => {
  const file = "file:///" + path.resolve("market_map_2026-09-18.html").split(path.sep).join("/");
  const b = await chromium.launch();
  const p = await b.newPage({ viewport: { width: 1920, height: 1080 } });
  const errs = [];
  p.on("pageerror", (e) => errs.push(String(e).slice(0, 200)));
  await p.goto(file, { waitUntil: "domcontentloaded" });
  await p.waitForTimeout(2500);
  await (await p.$("#btn-mode-pro")).click();
  await p.waitForTimeout(1500);

  // 1. XP/MBI payload + render
  const xpm = await p.evaluate(() => {
    const bp = DATA.breadth || {};
    renderBreadth();
    const xpTile = document.querySelector('#btiles .btile[data-metric="xp"]');
    const mbiLine = document.getElementById("mbi-line");
    return {
      xpLatest: bp.xp && bp.xp.latest, xpBand: bp.xp && bp.xp.band, xpSeriesLen: bp.series && bp.series.xp ? bp.series.xp.filter((v) => v !== null).length : 0,
      mbi: bp.mbi ? { day: bp.mbi.mbi_day_color, r20: bp.mbi.r20 != null ? Math.round(bp.mbi.r20) : null, warning: bp.mbi.warning_day } : null,
      tile: !!xpTile, tileVal: xpTile ? xpTile.querySelector(".bt-val").textContent : null,
      mbiLineShown: mbiLine && mbiLine.style.display === "block", mbiText: mbiLine ? mbiLine.textContent.slice(0, 100) : null,
    };
  });

  // 2. EMCURE gate-vs-facts headers
  const gate = await p.evaluate(() => {
    openDrawer("EMCURE");
    const pBox = document.getElementById("tp-pivot");
    const sBox = document.getElementById("tp-stop");
    const tBox = document.getElementById("tp-target");
    const note = document.getElementById("plan-withheld-note");
    const mgmt = document.getElementById("tp-mgmt-note");
    return {
      pivot: pBox.textContent.slice(0, 26), stop: sBox.textContent.slice(0, 20),
      target: tBox.textContent, noteShown: note && note.style.display === "block",
      mgmtHidden: mgmt.style.display === "none",
    };
  });

  // 3. base box overlay painted
  const box = await p.evaluate(() => {
    const cv = document.querySelector("#lux-chart-container .tv-base-box-overlay");
    if (!cv) return { canvas: false };
    const ctx = cv.getContext("2d");
    const img = ctx.getImageData(0, 0, cv.width, cv.height).data;
    let painted = 0;
    for (let i = 3; i < img.length; i += 40) { if (img[i] > 0) painted++; }
    return { canvas: true, paintedSamples: painted };
  });

  // 4. USIC payload + badge
  const usic = await p.evaluate(() => {
    const IDS = ["HVC_RECLAIM", "MA_RECLAIM", "FLAT_BASE_CHEAT", "UNDERCUT_RALLY", "THREE_BAR_RESET", "BASE_ON_BASE", "D2_CONTINUATION", "AVWAP_PP"];
    const counts = {};
    let total = 0;
    (DATA.rows || []).forEach((r) => (r.setups || []).forEach((s) => { if (IDS.includes(s)) { counts[s] = (counts[s] || 0) + 1; total++; } }));
    return { total, counts, anyRow: total > 0 };
  });

  console.log(JSON.stringify({ xpm, gate, box, usic, errs }, null, 1));
  const pass = xpm.xpLatest != null && xpm.tile && xpm.mbiLineShown && xpm.mbi
    && gate.pivot.startsWith("₹") && gate.stop.startsWith("₹") && /plan gated/.test(gate.target)
    && gate.noteShown && gate.mgmtHidden
    && box.canvas && box.paintedSamples > 5
    && usic.anyRow && errs.length === 0;
  await b.close();
  process.exit(pass ? 0 : 1);
})();
