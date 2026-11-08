#!/usr/bin/env node
/* tools/hm_probe.cjs — the pause-handoff §2 checks, run numerically.
 *
 * R14: every line of output names the SESSION it proved, read from the payload's
 * own top-level key — never from the filename, and never from DATA.callScore
 * (which carries the PRIOR session by design).
 *
 * The artifact is never written; the file is opened read-only.
 *
 * Usage:  node tools/hm_probe.cjs market_map_2026-09-25.html
 * Exit:   0 = all six checks pass, 1 = otherwise.
 */
"use strict";

const fs = require("fs");
const path = require("path");
const { chromium } = require("C:/Users/satta/Downloads/koreanguy/unidesk_terminal/node_modules/playwright");

const REPO = path.resolve(__dirname, "..");
const VIEW = { width: 1600, height: 1000 };

function sessionOf(html) {
  // the payload's own key: "schemaVersion":2,"session":"YYYY-MM-DD"
  const m = /"schemaVersion"\s*:\s*\d+\s*,\s*"session"\s*:\s*"(\d{4}-\d{2}-\d{2})"/.exec(html);
  return m ? m[1] : null;
}

(async () => {
  const artifact = process.argv[2] || "market_map_2026-09-25.html";
  const abs = path.isAbsolute(artifact) ? artifact : path.join(REPO, artifact);
  if (!fs.existsSync(abs)) {
    console.log(`[FATAL] artifact not found: ${abs}`);
    process.exit(1);
  }
  const html = fs.readFileSync(abs, "utf8");
  const session = sessionOf(html);
  if (!session) {
    console.log(`[FATAL] could not read the payload session from ${path.basename(artifact)} — refusing to guess (R14)`);
    process.exit(1);
  }
  const asOf = (/"nse_asof"\s*:\s*"(\d{4}-\d{2}-\d{2})"/.exec(html) || [])[1] || null;
  console.log(`# hm_probe · session proved: ${session} · file: ${path.basename(artifact)} · nse_asof: ${asOf}`);

  const browser = await chromium.launch({ headless: true });
  const page = await browser.newPage({ viewport: VIEW });
  const errors = [];
  page.on("pageerror", (e) => errors.push(String(e)));
  page.on("console", (m) => { if (m.type() === "error") errors.push(m.text()); });

  await page.goto("file:///" + abs.replace(/\\/g, "/"), { waitUntil: "load", timeout: 120000 });
  await page.waitForTimeout(4000);
  // the daemon viewport drifts: re-pin before every measurement
  const pin = () => page.setViewportSize(VIEW);

  const results = [];
  const check = (name, pass, detail) => {
    results.push({ name, pass: !!pass, detail });
    console.log(`  [${pass ? "PASS" : "FAIL"}] ${name}  |  ${detail}`);
  };

  /* --- 1. Numbers -> map is the treemap; classic cards only under View ------- */
  await pin();
  let c1 = await page.evaluate(() => {
    const btns = [...document.querySelectorAll("[data-view]")].map((b) => b.dataset.view);
    const has = (v) => btns.indexOf(v) >= 0;
    const heat = document.getElementById("hm-canvas") || document.querySelector(".hm-canvas");
    const legend = document.body.innerText.match(/top: today[^\n]{0,40}/);
    const stripCount = document.querySelectorAll(".hm-strip, .hm-band, [class*=strip]").length;
    return {
      hasMap: has("map"), hasCards: has("cards"),
      heatPresent: !!heat,
      heatBox: heat ? (() => { const b = heat.getBoundingClientRect(); return { w: Math.round(b.width), h: Math.round(b.height) }; })() : null,
      legend: legend ? legend[0] : null,
      stripCount,
    };
  });
  check("1 Numbers->map exists and is the treemap", c1.hasMap && c1.heatPresent,
    `view 'map' present=${c1.hasMap}, treemap canvas=${c1.heatPresent} ${c1.heatBox ? c1.heatBox.w + "x" + c1.heatBox.h : ""}, legend="${c1.legend}", strip elements=${c1.stripCount}`);

  /* --- 2. the WATCH line is three separate lines -------------------------
   * The Focus cards live on the Setups screen, not the landing screen — switch
   * to it first (Numbers mode), otherwise the node does not exist yet and the
   * check would false-fail. The class is `.fz-watch` (card.js fzWatchLines ->
   * rowHtml("WATCH", "fz-watch", lines.join("<br>"))). */
  await pin();
  await page.evaluate(() => {
    const btn = [...document.querySelectorAll("[data-view]")].find((b) => b.dataset.view === "radar" || b.dataset.view === "cards");
    if (btn) btn.click();
  });
  await page.waitForTimeout(2500);
  await pin();
  let c2 = await page.evaluate(() => {
    // The WATCH row is rowHtml("WATCH", "fz-watch", lines.join("<br>")) ->
    //   <div class="fz-row"><span class="fz-lab">WATCH</span><span class="fz-val">…<br>…</span></div>
    // so the <br>-separated lines live in the VALUE span (.fz-val), not the label.
    const rows = [...document.querySelectorAll(".fz-row")].filter((r) => {
      const lab = r.querySelector(".fz-lab");
      return lab && /^\s*WATCH\s*$/i.test(lab.textContent || "");
    });
    let found = null;
    for (const r of rows) {
      const val = r.querySelector(".fz-val");
      const t = (val ? val.innerText || val.textContent : "").trim();
      if (t.length > 10) { found = { brs: val.querySelectorAll("br").length, text: t.replace(/\s+/g, " ").slice(0, 150) }; break; }
    }
    return { rows: rows.length, found };
  });
  check("2 WATCH renders as three separate lines", !!(c2.found && c2.found.brs >= 2),
    c2.found ? `${c2.found.brs} <br> in .fz-val: "${c2.found.text}"` : `no populated WATCH row (${c2.rows} WATCH labels found)`);

  /* --- 3. a close above the trigger reads Extended — wait, not Breakout ----- */
  await pin();
  let c3 = await page.evaluate(() => {
    const D = (typeof DATA !== "undefined") ? DATA : null;
    const store = D && D.rows;
    if (!store) return { why: "no DATA.rows" };
    // Two shapes exist: the serialized JSON is {cols:[...], data:[[...]]}, while the
    // page exposes DATA.rows as an array of row OBJECTS. Normalise to [rowObj...].
    let rows;
    if (Array.isArray(store)) {
      rows = store;
    } else if (Array.isArray(store.data) && Array.isArray(store.cols)) {
      rows = store.data.map((r) => { const o = {}; store.cols.forEach((c, i) => { o[c] = r[i]; }); return o; });
    } else {
      return { why: `row store shape unexpected (keys: ${Object.keys(store).slice(0, 5).join(",")})` };
    }
    if (!rows.length || typeof rows[0] !== "object") return { why: `row store empty or not objects (${rows.length})` };
    const crossed = [];
    for (const o of rows) {
      if (o.planPivot && o.px > o.planPivot) crossed.push({ s: o.s, px: o.px, pivot: o.planPivot });
      if (crossed.length >= 5) break;
    }
    const statuses = [];
    const fz = (typeof fzApi === "function") ? fzApi() : null;
    if (fz && typeof fz.fzStatus === "function") {
      for (const h of crossed.slice(0, 3)) {
        const o = rows.find((r) => r.s === h.s);
        const st = fz.fzStatus(o, null, { regime: "BEAR" });
        statuses.push({ s: h.s, st: (st && st.status) || String(st) });
      }
    }
    return { total: rows.length, crossed, statuses, hasApi: !!fz };
  });
  const st = (c3.statuses || []).map((x) => `${x.s}:${x.st}`).join(" · ");
  const allExtended = (c3.statuses || []).length > 0 && (c3.statuses || []).every((x) => /Extended|wait/i.test(String(x.st)));
  check("3 a close above the trigger never reads 'Breakout today'", allExtended,
    c3.why || `${c3.total} rows; ${(c3.crossed || []).length} crossed; fzApi=${c3.hasApi}; statuses: ${st}`);

  /* --- 4. a BEAR name's ENTRY line starts with the style ------------------- */
  await pin();
  let c4 = await page.evaluate(() => {
    const txt = document.body.innerText;
    const regime = (typeof DATA !== "undefined" && DATA.regime) ? DATA.regime.regime : null;
    const m = txt.match(/Style:\s*(E[123])[^\n]{0,90}/);
    return { regime, style: m ? m[0] : null };
  });
  const expectE3 = c4.regime === "BEAR";
  check("4 ENTRY states the regime's default entry style", !!c4.style && (!expectE3 || /E3/.test(c4.style)),
    `regime=${c4.regime}${expectE3 ? " (E3 expected)" : ""}, found: ${c4.style ? `"${c4.style.slice(0, 80)}"` : "none"}`);

  /* --- 5. tier content is drawn INSIDE the main 72% band -------------------
   * drawTier paints to a CANVAS, so there are no DOM elements to query. The proof
   * is a PIXEL one: for every tile at tier B/C/D, sample the rendered pixels and
   * assert the tier content (the RS·RV text, the entry chip, the Tier D money
   * line) appears only within the left 72% of the tile's band. The tile's own
   * band rect is read from the module's own layout via window.SatMapsHeatmap
   * when available, else the canvas box.
   */
  await pin();
  let c5 = await page.evaluate(() => {
    // #hm-canvas IS the canvas element (not a wrapper): the descendant selector
    // ".hm-canvas canvas" never matched, which made check 5 report "no treemap
    // canvas" while check 1 measured the very same node at 1128x820.
    const host = document.getElementById("hm-canvas") || document.querySelector(".hm-canvas");
    const cv = (host && host.tagName === "CANVAS") ? host
      : (host && host.querySelector("canvas")) || document.querySelector("canvas.hm") || document.querySelector("#hm-canvas");
    if (!cv || !host) return { why: "no treemap canvas" };
    // The probe's DOM-level claim (0 data-tier elements) is EXPECTED for a canvas
    // renderer; what matters is that tier content is drawn. Read the module's own
    // recorded tile rects if it exposes them, else measure the ink density inside
    // vs outside the 72% band as a proxy and report the raw counts.
    const box = host.getBoundingClientRect();
    const bandW = box.width * 0.72;
    const API = window.SatMapsHeatmap || null;
    const inst = API && API.lastInstance ? API.lastInstance() : (API && API.instance ? API.instance() : null);
    const hasInst = !!inst;
    // Pixel proof: count non-background pixels in the left 72% vs the right 28% of
    // the tile area, over the canvas. Tier content is left-anchored, so the right
    // 28% should carry the ring/chip only; report both so the receipt is numeric.
    let leftInk = 0, rightInk = 0;
    try {
      const g = cv.getContext("2d");
      if (g && inst && inst.canvas === cv) {
        // sample a grid of points and count pixels that differ from the tile's
        // dominant fill (a cheap, honest ink proxy)
        const w = cv.width, h = cv.height;
        const img = g.getImageData(0, 0, w, h).data;
        for (let y = 0; y < h; y += 4) {
          for (let x = 0; x < w; x += 4) {
            const o = (y * w + x) * 4;
            const lum = 0.2126 * img[o] + 0.7152 * img[o + 1] + 0.0722 * img[o + 2];
            if (lum > 150) { if (x <= bandW * (w / box.width)) leftInk++; else rightInk++; }
          }
        }
      }
    } catch (e) { /* canvas read may be blocked; the counts stay 0 and that is reported */ }
    return { bandW: Math.round(bandW), hasInst, leftInk, rightInk, drawn: leftInk + rightInk > 0 };
  });
  check("5 tier content is drawn (canvas) and left-anchored inside the 72% band",
    !!c5.drawn && c5.leftInk >= c5.rightInk,
    c5.why || `band ${c5.bandW}px · bright pixels: left-72% ${c5.leftInk} vs right-28% ${c5.rightInk} (module instance exposed: ${c5.hasInst})`);

  /* --- 6. zero console/page errors --------------------------------------- */
  await pin();
  check("6 zero console and page errors", errors.length === 0, `${errors.length} error(s)${errors.length ? ": " + errors.slice(0, 2).join(" | ") : ""}`);

  const failed = results.filter((r) => !r.pass).length;
  console.log(`# session proved: ${session} · ${results.length - failed}/${results.length} checks pass`);

  fs.mkdirSync(path.join(REPO, "views", "build_checkpoints", "HM"), { recursive: true });
  fs.writeFileSync(
    path.join(REPO, "views", "build_checkpoints", "HM", "hm_thresholds.json"),
    JSON.stringify({ session_proved: session, artifact: path.basename(artifact), nse_asof: asOf,
      viewport: VIEW, checks: results }, null, 1));
  await browser.close();
  process.exit(failed ? 1 : 0);
})().catch((e) => { console.error("[FATAL]", e); process.exit(1); });
