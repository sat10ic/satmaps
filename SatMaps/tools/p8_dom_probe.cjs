#!/usr/bin/env node
/* tools/p8_dom_probe.cjs — Phase 8 structural proof in a real browser (Playwright).
 *
 * The instrument tools/visual_audit.cjs measures banned strings / contrast / fonts /
 * overflow / console; it does NOT measure the Phase 8 structure (header height, the
 * Tonight blocks, the always-chart, the watchlist flags) nor the heading ledger.
 * This probe adds exactly those, against a preview copy of the artifact, and writes
 * one JSON blob to stdout (redirect it to a file; do not pipe).
 *
 *   node tools/p8_dom_probe.cjs <html_path> [--viewport 1600x1000] [--settle 2500] > out.json
 *
 * Nothing here writes to the artifact or to the repo.
 */
"use strict";

const path = require("path");
const fs = require("fs");

const REPO = path.resolve(__dirname, "..");
const PLAYWRIGHT_CANDIDATES = [
  path.join(REPO, "..", "unidesk_terminal", "node_modules", "playwright"),
  path.join(REPO, "node_modules", "playwright"),
  "playwright",
];
function loadPlaywright() {
  const tried = [];
  for (const c of PLAYWRIGHT_CANDIDATES) {
    try { return require(c); } catch (e) { tried.push(c + " (" + e.code + ")"); }
  }
  throw new Error("playwright not resolvable: " + tried.join(", "));
}

function parseArgs(argv) {
  const pos = [], flags = {};
  for (let i = 0; i < argv.length; i++) {
    const a = argv[i];
    if (a.startsWith("--")) {
      const k = a.slice(2); const n = argv[i + 1];
      if (n !== undefined && !n.startsWith("--")) { flags[k] = n; i++; } else flags[k] = true;
    } else pos.push(a);
  }
  return { pos, flags };
}

const EMOJI_RE_SRC = "\\p{Extended_Pictographic}";

async function main() {
  const { pos, flags } = parseArgs(process.argv.slice(2));
  const htmlPath = pos[0] ? path.resolve(pos[0]) : path.join(REPO, "market_map_2026-09-22.html");
  if (!fs.existsSync(htmlPath)) throw new Error("html not found: " + htmlPath);
  const [vw, vh] = String(flags.viewport || "1600x1000").split("x").map(Number);
  const settle = Number(flags.settle || 2500);

  const { chromium } = loadPlaywright();
  const browser = await chromium.launch();
  const ctx = await browser.newContext({ viewport: { width: vw, height: vh }, deviceScaleFactor: 2, colorScheme: "dark" });
  const page = await ctx.newPage();
  const consoleErrors = [];
  page.on("console", (m) => { if (m.type() === "error") consoleErrors.push(String(m.text()).slice(0, 300)); });
  page.on("pageerror", (e) => consoleErrors.push("pageerror: " + String((e && e.message) || e).slice(0, 300)));
  await page.goto("file:///" + htmlPath.split(path.sep).join("/"), { waitUntil: "load", timeout: 180000 });
  await page.waitForFunction(() => typeof window.DATA !== "undefined" && !!document.getElementById("btn-mode-beginner"), null, { timeout: 180000 });
  await page.waitForTimeout(settle);

  const out = { html: htmlPath, viewport: [vw, vh], checks: {}, console_errors: consoleErrors };

  // ---- 0. mode labels + first paint geometry -------------------------------
  out.checks.header = await page.evaluate(() => {
    const header = document.querySelector("header");
    const hr = header ? header.getBoundingClientRect() : null;
    // "first content" = the first visible element of the active screen region
    const cands = Array.from(document.querySelectorAll("#beginner-stepper, .beginner-screen, #screen-s1, .sectorribbon, main, #s1-hero-word"))
      .filter((el) => el && el.getBoundingClientRect().height > 0);
    let first = null;
    for (const el of cands) {
      const r = el.getBoundingClientRect();
      if (r.top >= 0 && r.height > 0 && (!first || r.top < first.top)) first = { top: r.top, sel: el.id ? "#" + el.id : "." + String(el.className).split(" ")[0] };
    }
    return {
      header_bottom_px: hr ? Number(hr.bottom.toFixed(1)) : null,
      first_content_top_px: first ? Number(first.top.toFixed(1)) : null,
      first_content_sel: first ? first.sel : null,
      header_height_px: hr ? Number((hr.bottom - hr.top).toFixed(1)) : null,
    };
  });

  out.checks.mode_labels = await page.evaluate(() => ({
    words: (document.getElementById("btn-mode-beginner") || {}).textContent.trim(),
    numbers: (document.getElementById("btn-mode-pro") || {}).textContent.trim(),
    body_mode: document.body.className,
  }));

  // ---- 1. Tonight ----------------------------------------------------------
  out.checks.tonight = await page.evaluate(() => {
    const s1 = document.getElementById("screen-s1");
    const heroWord = s1.querySelector(".s1-hero-word");
    const cs = heroWord ? getComputedStyle(heroWord) : null;
    const lines = Array.from(s1.querySelectorAll(".s1-brief-line")).map((el) => el.textContent.trim());
    const rows = Array.from(s1.querySelectorAll(".s1-setup-rows .s1-setup-card"));
    const svgs = s1.querySelectorAll("svg.ic").length;
    const words0 = rows[0] ? rows[0].textContent : "";
    return {
      hero_word: heroWord ? heroWord.textContent.trim() : null,
      hero_font_px: cs ? parseFloat(cs.fontSize) : null,
      heartbeat_svg: !!s1.querySelector(".s1-hero svg"),
      heartbeat_paths: s1.querySelectorAll(".s1-hero svg path").length,
      heartbeat_caption: (s1.querySelector(".s1-heartbeat-cap") || {}).textContent || null,
      brief_lines: lines.length,
      brief_has_digit: lines.map((t) => /\d/.test(t)),
      brief_has_n: lines.map((t) => /\bn\s*=|n=|n unavailable/.test(t)),
      brief_sample: lines,
      shortlist_rows: rows.length,
      shortlist_word_mode_marker: /top \d+%|RS63/.test(words0) ? (/top \d+%/.test(words0) ? "words (top N%)" : "numbers (RS63)") : "no stat cell",
      deleted: {
        callout_box: s1.querySelectorAll(".s1-callout-box").length,
        mover_item: s1.querySelectorAll(".s1-mover-item").length,
        setups_grid: s1.querySelectorAll(".s1-setups-grid").length,
        weather: s1.querySelectorAll(".s1-weather-consequence").length,
      },
      ic_svgs: svgs,
      text_has_emoji: new RegExp("\\p{Extended_Pictographic}", "u").test(s1.innerText || ""),
    };
  });

  // ---- 2. Map (heatmap still mounts after the Tonight change) --------------
  out.checks.map = await page.evaluate(async () => {
    if (typeof setBeginnerStep === "function") setBeginnerStep("s2");
    await new Promise((r) => setTimeout(r, 1600));
    const hm = document.querySelector(".hm-root");
    const canv = document.querySelectorAll(".hm-root canvas, #heatmap canvas, canvas");
    const visible = Array.from(canv).filter((c) => c.getBoundingClientRect().height > 0);
    const legend = document.querySelector(".hm-legend, .heatmap-legend");
    return {
      hm_root_present: !!hm,
      hm_root_visible: hm ? hm.getBoundingClientRect().height > 0 : false,
      canvases: canv.length,
      visible_canvases: visible.length,
      first_canvas: visible[0] ? { w: visible[0].width, h: visible[0].height, css_w: Math.round(visible[0].getBoundingClientRect().width), css_h: Math.round(visible[0].getBoundingClientRect().height) } : null,
      legend_text: legend ? legend.textContent.trim().slice(0, 120) : null,
    };
  });

  // ---- 3. Stock Story: consequence → card → chart ALWAYS → history ---------
  const storyFor = (sym) => page.evaluate(async (s) => {
    if (typeof setBeginnerStep === "function") setBeginnerStep("s3");
    if (typeof renderS3 === "function") renderS3(s);
    await new Promise((r) => setTimeout(r, 1200));
    const root = document.getElementById("screen-s3");
    const conseq = root.querySelector(".s3-consequence");
    const card = root.querySelector(".s3-card-full");
    const chart = root.querySelector("#s3-luxcanvas");
    const hist = root.querySelector(".s3-history-box");
    const px = (el) => (el ? Number(el.getBoundingClientRect().top.toFixed(1)) : null);
    // is the chart canvas actually painted (not a blank/cleared canvas)?
    let painted = null;
    if (chart && chart.width && chart.height) {
      try {
        const g = chart.getContext("2d");
        const d = g.getImageData(0, 0, chart.width, chart.height).data;
        let nonTransparent = 0;
        for (let i = 3; i < d.length; i += 4 * 97) if (d[i] > 8) nonTransparent++;
        painted = nonTransparent > 0;
      } catch (e) { painted = "readback failed: " + e.message; }
    }
    return {
      symbol: s,
      consequence: conseq ? conseq.textContent.trim().slice(0, 160) : null,
      consequence_empty: conseq ? conseq.textContent.trim().length === 0 : null,
      card_present: !!card,
      card_width_px: card ? Math.round(card.getBoundingClientRect().width) : null,
      chart_present: !!chart,
      chart_css: chart ? { w: Math.round(chart.getBoundingClientRect().width), h: Math.round(chart.getBoundingClientRect().height) } : null,
      chart_painted: painted,
      history_present: !!hist,
      order_top: { consequence: px(conseq), card: px(card), chart: px(chart), history: px(hist) },
      order_ok: px(conseq) !== null && px(card) !== null && px(chart) !== null && px(hist) !== null
        ? (px(conseq) <= px(card) && px(card) <= px(chart) && px(chart) <= px(hist)) : null,
      dead_end_text: /Chart appears once|carries a published setup/i.test(root.innerText || ""),
    };
  }, sym);

  const setupSymbol = await page.evaluate(() => (window.DATA.s1 && DATA.s1.newSetups && DATA.s1.newSetups[0] ? DATA.s1.newSetups[0].s : null));
  out.checks.story_with_setup = setupSymbol ? await storyFor(setupSymbol) : { skipped: "no newSetups in payload" };
  const noSetupSymbol = await page.evaluate(() => {
    const rows = (typeof allActiveRows === "function") ? allActiveRows() : [];
    const setups = (window.DATA.s1 && DATA.s1.newSetups) || [];
    const names = new Set(setups.map((x) => x.s));
    const cand = rows.filter((r) => !names.has(r.s) && !(r.setups && r.setups.length));
    return cand.length ? cand[0].s : (rows.length ? rows[rows.length - 1].s : null);
  });
  out.checks.story_without_setup = noSetupSymbol ? await storyFor(noSetupSymbol) : { skipped: "no row without a setup" };

  // ---- 4. Watchlist: same row grammar + days + flags -----------------------
  out.checks.watchlist = await page.evaluate(async () => {
    if (typeof setBeginnerStep === "function") setBeginnerStep("s4");
    await new Promise((r) => setTimeout(r, 1500));
    const root = document.getElementById("screen-s4");
    const rows = Array.from(root.querySelectorAll(".s4-row"));
    const days = Array.from(root.querySelectorAll(".s4-days")).map((e) => e.textContent.trim());
    const flags = Array.from(root.querySelectorAll(".s4-flag")).map((e) => ({ text: e.textContent.trim(), title: (e.getAttribute("title") || "").slice(0, 148) }));
    const firstCard = rows[0] ? (rows[0].querySelector(".s4-row-card") || rows[0].querySelector(".sc-card")) : null;
    return {
      rows: rows.length,
      card_grammar: !!firstCard,
      word_mode_marker: firstCard ? (/top \d+%/.test(firstCard.textContent) ? "words (top N%)" : "numbers") : null,
      days_on_list: days,
      flags,
      old_table_gone: root.querySelectorAll(".s4-table").length === 0,
    };
  });

  // ---- 5. icons in the live DOM -------------------------------------------
  out.checks.icons_live = await page.evaluate(() => {
    const all = Array.from(document.querySelectorAll("svg.ic"));
    const hidden = all.filter((s) => s.getAttribute("aria-hidden") === "true").length;
    const labelled = all.filter((s) => s.getAttribute("role") === "img" && s.getAttribute("aria-label")).length;
    const other = all.length - hidden - labelled;
    const visible = all.filter((s) => s.getBoundingClientRect().width > 0).length;
    const table = Object.keys(window.SATMAPS_ICONS || {}).length;
    return { svgs: all.length, aria_hidden: hidden, role_img_labelled: labelled, unlabelled: other, visible, manifest_entries_in_artifact: table };
  });

  // ---- 6. emoji anywhere in visible text (second route to the audit) -------
  out.checks.emoji_visible = await page.evaluate(() => {
    const walker = document.createTreeWalker(document.body, NodeFilter.SHOW_TEXT, null);
    const re = new RegExp("\\p{Extended_Pictographic}", "u");
    const hits = [];
    let n;
    while ((n = walker.nextNode())) {
      const t = n.nodeValue || "";
      if (!re.test(t)) continue;
      const el = n.parentElement;
      if (!el || !el.getBoundingClientRect || el.getBoundingClientRect().height === 0) continue;
      hits.push({ text: t.trim().slice(0, 80), where: el.tagName + "." + String(el.className).split(" ")[0] });
    }
    return { hits: hits.length, sample: hits.slice(0, 5) };
  });

  await browser.close();
  out.console_errors = consoleErrors;
  console.log(JSON.stringify(out, null, 1));
  const bad = consoleErrors.length > 0;
  process.exit(bad ? 1 : 0);
}

try { main(); } catch (e) { console.error("[p8_dom_probe] ERROR: " + (e && e.stack ? e.stack : e)); process.exit(2); }
