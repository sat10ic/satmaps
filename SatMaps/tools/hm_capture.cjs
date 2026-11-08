#!/usr/bin/env node
/* tools/hm_capture.cjs — Checkpoint HM evidence for the 2026-09-26 master spec.
 *
 * Produces exactly the artefacts named in design/HANDOFF_PAUSE_2026-09-26.md §3.2 and
 * HERO_MAP_AND_ENTRY_STYLES_2026-09-24.md §5, at 1600x1000, in views/build_checkpoints/HM/:
 *   HM_strata_L0.png      Numbers(Pro) L0 treemap   HM_strata_L0_words.png  Words L0
 *   HM_L1_healthcare.png  L1 (sector) zoomed        HM_L2_pharma.png        L2 (industry)
 * plus HM_table.md with the numeric acceptance table.
 *
 * Every printed line names the SESSION it proved, read from the payload's own
 * top-level key (R14) - never the filename, never DATA.callScore.
 *
 * Node rules (absolute): run plain foreground, never backgrounded, never piped.
 * "stdin is not a tty" kills any backgrounded or piped Node process.
 */
const fs = require("fs");
const path = require("path");
// Playwright lives in the unidesk_terminal workspace, not this repo. The other
// capture harnesses (c7_capture.cjs) hardcode the same absolute path; without it
// require("playwright") throws MODULE_NOT_FOUND and no shot is ever taken.
const PLAYWRIGHT = "C:/Users/satta/Downloads/koreanguy/unidesk_terminal/node_modules/playwright";
const { chromium } = require(PLAYWRIGHT);

const ROOT = path.resolve(__dirname, "..");
const OUT = path.join(ROOT, "views", "build_checkpoints", "HM");
const target = process.argv[2] || "market_map_2026-09-25.html";
const file = path.join(ROOT, target);
const rows = [];
const log = (...a) => { const s = a.join(" "); rows.push(s); console.log(s); };

(async () => {
  fs.mkdirSync(OUT, { recursive: true });
  const html = fs.readFileSync(file, "utf8");
  // R14, done the robust way. indexOf('"session":"') is WRONG here: the 2026-09-25
  // artifact contains a nested field "session":"2026-09-24" at a lower offset
  // (measured 2026-09-26), so the first match is not the top-level key. The
  // top-level key is the one adjacent to "schemaVersion".
  const sessRe = html.match(/"schemaVersion"\s*:\s*\d+\s*,\s*"session"\s*:\s*"([0-9-]+)"/);
  const session = sessRe ? sessRe.group(1) : "UNKNOWN";
  // Every other occurrence, for the integrity report. A nested session that differs
  // from the top-level key is exactly the class of bug the master spec calls out.
  const allSessions = [...html.matchAll(/"session"\s*:\s*"([0-9-]+)"/g)].map((x) => x[1]);
  const odd = [...new Set(allSessions)].filter((s) => s !== session);
  const asofM = html.match(/"nse_asof"\s*:\s*"([0-9-]+)"/);
  const asof = asofM ? asofM[1] : "?";

  const browser = await chromium.launch();
  const page = await browser.newPage({ viewport: { width: 1600, height: 1000 }, deviceScaleFactor: 1 });
  const errors = [];
  page.on("pageerror", (e) => errors.push("pageerror: " + e.message));
  page.on("console", (m) => { if (m.type() === "error") errors.push("console: " + m.text()); });
  await page.goto("file:///" + file.replace(/\\/g, "/"), { waitUntil: "load", timeout: 120000 });
  await page.waitForTimeout(3500);

  // Land on the map view (Numbers). The map is behind the Pro/Numbers toggle in this build.
  await page.evaluate(() => { try { if (typeof setMode === "function") setMode("pro"); } catch (e) {} });
  await page.waitForTimeout(1500);

  const shot = async (name) => {
    const p = path.join(OUT, name);
    await page.screenshot({ path: p, fullPage: false });
    const kb = Math.round(fs.statSync(p).size / 1024);
    log(`  [shot] ${name}  ${kb} KB`);
    return p;
  };

  log(`# hm_capture · session proved: ${session} · file: ${target} · nse_asof: ${asof}`);
  log(`  [integrity] distinct "session" values in the file: ${[...new Set(allSessions)].join(", ")}` +
      (odd.length ? `  <-- NESTED MISMATCH vs top-level key (${session})` : "  (all agree)"));

  // The map must be the ACTIVE view or every measurement below is 0x0 and meaningless
  // (measured 2026-09-26: first run reported "band 0px" because the canvas had no
  // layout box while the Setups view was showing). Click the real tab, then verify.
  const goMap = await page.evaluate(() => {
    const t = [...document.querySelectorAll("[data-view], .tab, button")]
      .find((b) => (b.getAttribute && b.getAttribute("data-view") === "map") || /^\s*map\s*$/i.test(b.textContent || ""));
    if (t) { t.dispatchEvent(new MouseEvent("click", { bubbles: true })); return "clicked:" + (t.textContent || "").trim(); }
    return "no tab found";
  });
  await page.waitForTimeout(2000);
  log(`  [view] map tab: ${goMap}`);

  const info = await page.evaluate(() => {
    const heat = document.getElementById("hm-canvas") || document.querySelector(".hm-canvas");
    if (!heat) return { heat: false };
    const r = heat.getBoundingClientRect();
    const cv = heat.tagName === "CANVAS" ? heat : (heat.querySelector("canvas") || null);
    return {
      hasMap: !!document.querySelector("[data-view='map'], #view-map"),
      heat: true, w: Math.round(r.width), h: Math.round(r.height),
      canvas: cv ? { w: cv.width, h: cv.height } : null,
      legend: (document.querySelector(".hm-legend") || {}).textContent || "",
      strips: document.querySelectorAll(".hm-strip").length,
    };
  });
  if (!info.heat) log("  L0 NO HEATMAP NODE - the table below would be meaningless; shots are still taken");
  else log(`  L0 heatmap ${info.w}x${info.h} css, canvas ${info.canvas ? info.canvas.w + "x" + info.canvas.h : "n/a"} · strips=${info.strips} · legend="${info.legend.trim().slice(0, 90)}"`);
  await shot("HM_strata_L0.png");

  // --- L0, Words -------------------------------------------------------------
  await page.evaluate(() => { try { if (typeof setMode === "function") setMode("beginner"); } catch (e) {} });
  await page.waitForTimeout(1500);
  await shot("HM_strata_L0_words.png");
  await page.evaluate(() => { try { if (typeof setMode === "function") setMode("pro"); } catch (e) {} });
  await page.waitForTimeout(1200);

  // --- L1 / L2 zoom: click the largest sector bar, then the largest industry ---
  const zoom = await page.evaluate(() => {
    const sel = ".hm-sector, .hm-sbar, .hm-l1, [data-l1]";
    const bars = [...document.querySelectorAll(sel)].filter((b) => b.getBoundingClientRect().width > 4);
    if (!bars.length) return { ok: false, why: "no L1 sector bars found (" + sel + ")" };
    bars.sort((a, b) => b.getBoundingClientRect().width - a.getBoundingClientRect().width);
    const t = bars[0];
    t.dispatchEvent(new MouseEvent("click", { bubbles: true }));
    return { ok: true, label: (t.textContent || "").trim().slice(0, 30) };
  });
  if (zoom.ok) { await page.waitForTimeout(1600); log(`  L1 zoom -> ${zoom.label}`); await shot("HM_L1_healthcare.png"); }
  else log(`  L1 zoom SKIPPED: ${zoom.why}`);

  const zoom2 = await page.evaluate(() => {
    const sel = ".hm-industry, .hm-ibar, .hm-l2, [data-l2]";
    const bars = [...document.querySelectorAll(sel)].filter((b) => b.getBoundingClientRect().width > 4);
    if (!bars.length) return { ok: false, why: "no L2 industry bars found (" + sel + ")" };
    bars.sort((a, b) => b.getBoundingClientRect().width - a.getBoundingClientRect().width);
    const t = bars[0];
    t.dispatchEvent(new MouseEvent("click", { bubbles: true }));
    return { ok: true, label: (t.textContent || "").trim().slice(0, 30) };
  });
  if (zoom2.ok) { await page.waitForTimeout(1600); log(`  L2 zoom -> ${zoom2.label}`); await shot("HM_L2_pharma.png"); }
  else log(`  L2 zoom SKIPPED: ${zoom2.why}`);

  // --- numeric acceptance table ---------------------------------------------
  const table = await page.evaluate(() => {
    const heat = document.getElementById("hm-canvas") || document.querySelector(".hm-canvas");
    if (!heat) return { fatal: "no heatmap node" };
    const r = heat.getBoundingClientRect();
    if (r.width < 100 || r.height < 100) return { fatal: `canvas has no layout box (${Math.round(r.width)}x${Math.round(r.height)}) - measurement would be meaningless` };
    const bandW = r.width * 0.72;
    const cv = heat.tagName === "CANVAS" ? heat : heat.querySelector("canvas");
    const g = cv.getContext("2d");
    const img = g.getImageData(0, 0, cv.width, cv.height).data;
    let over = 0, sampled = 0, bright = 0;
    const W = cv.width, H = cv.height;
    const scale = W / r.width;
    for (let y = 0; y < H; y += 6) {
      for (let x = 0; x < W; x += 6) {
        const o = (y * W + x) * 4;
        const lum = 0.2126 * img[o] + 0.7152 * img[o + 1] + 0.0722 * img[o + 2];
        sampled++;
        if (lum > 150) {
          bright++;
          const cssX = x / scale;
          if (cssX > bandW) over++;
        }
      }
    }
    return { bandW: Math.round(bandW), sampled, bright, overBand: over,
             tierContentDrawn: bright > 0,
             strips: document.querySelectorAll(".hm-strip").length };
  });
  if (table.fatal) {
    log(`  [table] REFUSED - ${table.fatal}`);
  } else {
  log(`  [table] 72% band = ${table.bandW}px · bright px ${table.bright} of ${table.sampled} sampled · past band ${table.overBand} · strip elements ${table.strips}`);
  }

  log(`  [errors] ${errors.length}`);
  errors.slice(0, 6).forEach((e) => log("   ! " + e));
  log(`# session proved: ${session} · ${errors.length === 0 ? "0 page errors" : errors.length + " ERRORS"} · done`);

  fs.writeFileSync(path.join(OUT, "HM_table.md"),
    `# Checkpoint HM evidence\n\n- session proved: **${session}** (payload top-level key)\n` +
    `- artifact: \`${target}\`\n- viewport: 1600x1000 @ dpr 1\n- nse_asof (surveillance feed): ${asof}\n\n` +
    `## Shots\n` + rows.filter((r) => r.includes("[shot]")).map((r) => "- " + r.trim()).join("\n") + "\n\n" +
    `## Numeric acceptance\n\n` +
    (table.fatal
      ? `**REFUSED** — ${table.fatal}. No number is published, because a 0-sized measurement\nwould read as a pass.\n\n`
      : `| measure | value |\n|---|---|\n` +
        `| 72% main band width | ${table.bandW}px |\n` +
        `| bright px sampled | ${table.bright} / ${table.sampled} |\n` +
        `| bright px past the band edge | ${table.overBand} |\n` +
        `| tier content drawn | ${table.tierContentDrawn} |\n` +
        `| strip elements | ${table.strips} |\n` +
        `| page/console errors | ${errors.length} |\n`) +
  log("wrote " + path.join(OUT, "HM_table.md"));
  await browser.close();
  process.exit(errors.length ? 1 : 0);
})().catch((e) => { console.error("HMCAP FAIL: " + e.message); process.exit(2); });
