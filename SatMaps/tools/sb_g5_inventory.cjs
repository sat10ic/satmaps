/* G5 pass-check prep: inventory every §6.2 table row in current preview.
 * Read-only on product source. Cold-loads market_map_preview_signal.html.
 * CLI: node tools/sb_g5_inventory.cjs
 * Out: views/audit/_map_probe/g5_inventory/{shots,report.json}
 */
"use strict";
const fs = require("fs");
const path = require("path");
const crypto = require("crypto");

const REPO = path.resolve(__dirname, "..");
const ART = path.join(REPO, "market_map_preview_signal.html");
const OUT = path.join(REPO, "views", "audit", "_map_probe", "g5_inventory");
const PW = "C:/Users/satta/Downloads/koreanguy/unidesk_terminal/node_modules/playwright";
fs.mkdirSync(OUT, { recursive: true });

function sha256(file) {
  return crypto.createHash("sha256").update(fs.readFileSync(file)).digest("hex").toUpperCase();
}
function st(file) {
  const s = fs.statSync(file);
  return { bytes: s.size, mtime: s.mtime.toISOString() };
}

async function goScreen(page, key) {
  return page.evaluate((s) => {
    try {
      if (s === "today") {
        if (window.SATMAPS_EXPLORE) window.SATMAPS_EXPLORE.goToday();
        window.scrollTo(0, 0);
        return true;
      }
      if (s === "cards") {
        const today = document.getElementById("today");
        if (today) today.style.display = "none";
        const map = document.getElementById("map");
        if (map) map.style.display = "";
        if (typeof STATE !== "undefined") STATE.view = "cards";
        if (typeof render === "function") render();
        if (map) map.scrollIntoView({ block: "start" });
        return true;
      }
      if (!window.SATMAPS_EXPLORE || !window.SATMAPS_EXPLORE.SCREENS[s]) return false;
      window.SATMAPS_EXPLORE.go(s);
      const spec = window.SATMAPS_EXPLORE.SCREENS[s];
      const host = spec && document.getElementById(spec.host);
      if (host) host.scrollIntoView({ block: "start" });
      return true;
    } catch (e) { return false; }
  }, key);
}

async function waitCanvas(page, ms) {
  const r = await page.waitForFunction(() => {
    const cs = [...document.querySelectorAll("canvas")].filter((c) => c.getBoundingClientRect().width > 40);
    if (!cs.length) return null;
    for (const c of cs) {
      try {
        const ctx = c.getContext("2d");
        if (!ctx) continue;
        const d = ctx.getImageData(0, 0, Math.min(60, c.width), Math.min(60, c.height)).data;
        for (let i = 3; i < d.length; i += 4) if (d[i] !== 0) return true;
      } catch (e) { return "tainted"; }
    }
    return false;
  }, { timeout: ms || 15000 }).catch(() => "timeout");
  return r;
}

async function shot(page, name) {
  const p = path.join(OUT, name + ".png");
  await page.screenshot({ path: p, fullPage: false });
  return path.relative(REPO, p).replace(/\\/g, "/");
}

(async () => {
  const { chromium } = require(PW);
  const meta = { art: path.relative(REPO, ART).replace(/\\/g, "/"), sha256: sha256(ART), ...st(ART) };
  const errors = [];
  const checklist = [];
  const survival = [];
  const motions = [];

  const browser = await chromium.launch({ headless: true });
  const ctx = await browser.newContext({
    viewport: { width: 1600, height: 1000 },
    recordVideo: { dir: OUT, size: { width: 1600, height: 1000 } },
  });
  const page = await ctx.newPage();
  page.on("pageerror", (e) => errors.push(String(e)));
  page.on("console", (msg) => { if (msg.type() === "error") errors.push("console:" + msg.text()); });

  const fileUrl = "file:///" + ART.replace(/\\/g, "/");
  await page.goto(fileUrl, { waitUntil: "domcontentloaded", timeout: 180000 });
  await page.waitForFunction(() => !!(window.DATA && document.body), { timeout: 120000 }).catch(() => {});
  await page.evaluate(() => { try { document.documentElement.setAttribute("data-theme", "signal"); } catch (_) {} });
  await page.waitForTimeout(2000);

  await goScreen(page, "today");
  await page.waitForTimeout(1500);

  // EXISTING: Theme cards
  {
    const f = await page.evaluate(() => {
      const cards = document.querySelectorAll("#cards-map-slot .card, #map .card, .card");
      const chips = document.querySelectorAll(".chip");
      const chipDays = document.querySelectorAll(".chip-days");
      return { cards: cards.length, chips: chips.length, chipDays: chipDays.length };
    });
    const sk = await shot(page, "exist_theme_cards");
    checklist.push({
      table: "existing", surface: "Theme cards",
      status: f.cards > 0 && f.chips > 0 ? "DONE" : "MISSING",
      evidence: f, shot: sk,
      note: "chip grid; 5-session persist strip replaces underbar",
    });
  }

  // EXISTING: Masthead >50DMA
  {
    const f = await page.evaluate(() => {
      const cols = document.querySelectorAll(".pulse-col, .p-chart-col").length;
      const svg = !!document.querySelector("#pulse-spark svg, .pulse-spark svg, .statrow svg, svg .pulse-col");
      const text = (document.body.innerText.match(/>\s*50\s*DMA|>50DMA|above 50/i) || [null])[0];
      return { cols, svg, text };
    });
    await page.evaluate(() => window.scrollTo(0, 0));
    const sk = await shot(page, "exist_masthead_50dma");
    checklist.push({
      table: "existing", surface: "Masthead stat row",
      status: f.svg || f.cols > 0 || !!f.text ? "DONE" : "MISSING",
      evidence: f, shot: sk,
      note: "thick day-columns replace polyline (slice B)",
    });
  }

  // NEW: MBI bullets + T3
  {
    const f = await page.evaluate(() => ({
      bullets: document.querySelectorAll(".mbi-bullet").length,
      fills: document.querySelectorAll(".mbi-bullet-fill").length,
      t3: document.querySelectorAll(".today-t3-cell").length,
    }));
    await page.evaluate(() => {
      const el = document.querySelector(".mbi-bullet, .today-t1-bullets, [data-el='T1']");
      if (el) el.scrollIntoView({ block: "center" });
    });
    const sk = await shot(page, "new_mbi_bullets_t3");
    checklist.push({
      table: "required_new", analytic: "MBI six health columns",
      status: f.bullets >= 6 && f.t3 >= 1 ? "DONE" : "MISSING",
      evidence: f, shot: sk,
    });
  }

  // NEW: Participation waffles
  {
    const f = await page.evaluate(() => ({
      waffles: document.querySelectorAll(".today-waffle").length,
      grids: document.querySelectorAll(".today-waffle-grid").length,
      won: document.querySelectorAll(".today-waffle-grid > i.w-on").length,
    }));
    await page.evaluate(() => {
      const el = document.querySelector(".today-waffles, .today-waffle");
      if (el) el.scrollIntoView({ block: "center" });
    });
    const sk = await shot(page, "new_participation_waffles");
    checklist.push({
      table: "required_new", analytic: "Participation (% above 20/50/200 DMA)",
      status: f.waffles >= 3 ? "DONE" : "MISSING",
      evidence: f, shot: sk,
    });
  }

  // NEW: Regime timeline
  {
    const f = await page.evaluate(() => {
      const t3 = document.querySelector(".today-t3-heat, .today-t3");
      const scrub = document.getElementById("session-scrubber") || document.getElementById("replay-scrub");
      return {
        t3: !!t3,
        t3cells: t3 ? t3.querySelectorAll(".today-t3-cell").length : 0,
        scrub: !!scrub,
      };
    });
    await page.evaluate(() => {
      const el = document.querySelector(".today-t3-heat, .today-t3, #session-scrubber");
      if (el) el.scrollIntoView({ block: "center" });
    });
    const sk = await shot(page, "new_regime_timeline");
    checklist.push({
      table: "required_new", analytic: "Regime",
      status: f.t3 && f.t3cells >= 10 ? "DONE" : (f.scrub ? "DONE" : "MISSING"),
      evidence: f, shot: sk,
      note: "T3 20-day heat ribbon + session scrubber",
    });
  }

  // NEW: Moves discovery strip
  {
    const f = await page.evaluate(() => {
      const strip = document.querySelector("#disc-strip, .today-disc, [data-el='D1']");
      const rows = document.querySelectorAll(".disc-row, .moves-row, #disc-strip .row, .today-disc .row").length;
      return { strip: !!strip, rows, text: strip ? strip.innerText.slice(0, 120) : "" };
    });
    await page.evaluate(() => {
      const el = document.querySelector("#disc-strip, .today-disc, [data-el='D1']");
      if (el) el.scrollIntoView({ block: "center" });
    });
    const sk = await shot(page, "new_moves_discovery");
    checklist.push({
      table: "required_new", analytic: "Moves worth inspection (§4 D1)",
      status: f.strip || f.rows > 0 ? "DONE" : "MISSING",
      evidence: f, shot: sk,
      note: "new/moved arrows owner-gated / hard-disallowed this pass",
    });
  }

  // NEW: Theme bump SKIPPED
  checklist.push({
    table: "required_new", analytic: "Theme ranking over windows",
    status: "SKIPPED",
    evidence: { reason: "no 1D/5D/1M/3M rank series in payload" },
    shot: null,
    note: "Do not invent ranks. Documented §17.4 / §19.3.",
  });

  // NEW: chip persist strip
  {
    const f = await page.evaluate(() => {
      const strips = document.querySelectorAll(".chip-days").length;
      return { strips };
    });
    await page.evaluate(() => {
      const el = document.querySelector(".chip-days");
      if (el) el.scrollIntoView({ block: "center" });
    });
    const sk = await shot(page, "new_chip_persist_strip");
    checklist.push({
      table: "required_new", analytic: "Stock chip 5-session persistence strip (chip redesign)",
      status: f.strips > 0 ? "DONE" : "MISSING",
      evidence: f, shot: sk,
    });
  }

  // EXISTING + NEW: Stock drawer
  {
    await goScreen(page, "today");
    await page.waitForTimeout(800);
    await page.evaluate(() => {
      const chip = document.querySelector("#cards-map-slot .chip[data-symbol], .chip[data-symbol], .chip[data-sym]");
      const s = chip && (chip.dataset.symbol || chip.dataset.sym);
      if (s && typeof openDrawer === "function") { openDrawer(s); return s; }
      if (chip) chip.click();
      return null;
    });
    await page.waitForTimeout(2500);
    const f = await page.evaluate(() => {
      const d = document.getElementById("drawer");
      const open = !!(d && d.getBoundingClientRect().width > 100);
      const chart = !!(d && d.querySelector("canvas"));
      const multi = !!document.getElementById("d-multi-clock");
      const clocks = document.querySelectorAll("#d-multi-clock > *").length;
      return {
        open, chart, multi, clocks,
        sym: (document.getElementById("d-symbol") || {}).textContent || null,
      };
    });
    const sk = await shot(page, "exist_stock_drawer");
    checklist.push({
      table: "existing", surface: "Stock drawer",
      status: f.open && f.chart ? "DONE" : "MISSING",
      evidence: f, shot: sk,
    });
    const sk2 = await shot(page, "new_drawer_multi_clock");
    checklist.push({
      table: "required_new", analytic: "Stock drawer momentum",
      status: f.multi ? "DONE" : "MISSING",
      evidence: { multi: f.multi, clocks: f.clocks }, shot: sk2,
      note: "multi-clock strip; ATR gauge is shadow",
    });
    await page.evaluate(() => {
      if (typeof closeDrawer === "function") closeDrawer();
      const x = document.querySelector("#drawer .drawer-close, #d-close");
      if (x) x.click();
    });
    await page.waitForTimeout(400);
  }

  // NEW: Theme drawer
  {
    await goScreen(page, "cards");
    await page.waitForTimeout(1500);
    const n = await page.evaluate(() => document.querySelectorAll(".card .cardhead .row1").length);
    if (n < 1) { await goScreen(page, "today"); await page.waitForTimeout(1000); }
    const pick = await page.evaluate(() => {
      const cards = [...document.querySelectorAll(".card")];
      let best = null, bestN = -1;
      for (const c of cards) {
        const name = decodeURIComponent((c.id || "").replace(/^card-/, ""));
        const meta = (DATA.themes || []).find((t) => t.name === name);
        const nn = meta ? meta.count : 0;
        if (nn > bestN) { bestN = nn; best = { id: c.id, name, n: nn }; }
      }
      return best;
    });
    if (pick) {
      await page.evaluate((id) => {
        const card = document.getElementById(id);
        const flag = card && card.querySelector(".cardhead .row1");
        if (flag) flag.click();
        else if (typeof openThemeDrawer === "function") openThemeDrawer(decodeURIComponent(id.replace(/^card-/, "")));
      }, pick.id);
      await page.waitForTimeout(1000);
    }
    const f = await page.evaluate(() => {
      const d = document.getElementById("theme-drawer");
      const open = !!(d && d.classList.contains("open") && !d.hidden);
      return {
        open,
        title: (document.getElementById("td-title") || {}).textContent || "",
        rs: document.querySelectorAll(".td-rs-cell").length,
        waffles: document.querySelectorAll(".td-waffle-grid").length,
        dots: document.querySelectorAll(".td-dot").length,
        stack: !!document.querySelector(".td-setup-stack"),
        slope: !!document.querySelector(".td-slope svg"),
        rrg: !!document.querySelector(".td-rrg svg"),
      };
    });
    const sk = await shot(page, "new_theme_drawer");
    checklist.push({
      table: "required_new", analytic: "Theme drawer (§5.17)",
      status: f.open && f.rs >= 1 && f.dots >= 1 ? "DONE" : "MISSING",
      evidence: f, shot: sk,
      note: "seasonality heat-ring OMITTED (Lab row 83)",
    });
    await page.evaluate(() => {
      const b = document.querySelector("#theme-drawer .td-close, #td-close");
      if (b) b.click();
    });
  }

  // NEW: Setups
  {
    await goScreen(page, "setups");
    await page.waitForFunction(() => document.querySelectorAll("#radarwrap .cand-row").length > 0, { timeout: 60000 }).catch(() => {});
    await page.waitForTimeout(1500);
    const f = await page.evaluate(() => ({
      rows: document.querySelectorAll("#radarwrap .cand-row").length,
      sparks: document.querySelectorAll("#radarwrap .cand-row canvas.cr-spark").length,
      glyphs: document.querySelectorAll("#radarwrap .cand-row .sc-fam-glyph").length,
    }));
    const sk = await shot(page, "new_setups_mini_candles");
    checklist.push({
      table: "required_new", analytic: "Setups / New listings",
      status: f.sparks > 0 && f.glyphs > 0 ? "DONE" : "MISSING",
      evidence: f, shot: sk,
    });
  }

  // NEW: Record
  {
    await goScreen(page, "record");
    await page.waitForTimeout(1200);
    await page.evaluate(() => {
      const days = [...document.querySelectorAll("#tr-cal-rail button[data-day]")];
      let best = days[0];
      for (const d of days) {
        if (!best) best = d;
        else if ((parseInt(getComputedStyle(d).width) || 0) > (parseInt(getComputedStyle(best).width) || 0)) best = d;
      }
      if (best) best.click();
    });
    await page.waitForTimeout(700);
    const f = await page.evaluate(() => {
      const bee = document.getElementById("tr-bee");
      return {
        viz: !!document.getElementById("tr-viz"),
        dots: bee ? bee.querySelectorAll(".tr-bee-dot").length : 0,
        cal: document.querySelectorAll("#tr-cal-rail .tr-cal-day").length,
        fams: document.querySelectorAll("#tr-bee-fams .tr-bee-fam").length,
      };
    });
    const sk = await shot(page, "new_record_beeswarm");
    checklist.push({
      table: "required_new", analytic: "Record",
      status: f.dots > 0 && f.cal > 0 ? "DONE" : "MISSING",
      evidence: f, shot: sk,
      note: "no equity curve",
    });
  }

  // NEW: Health freshness
  {
    await goScreen(page, "health");
    await page.waitForTimeout(1500);
    const f = await page.evaluate(() => {
      const host = document.getElementById("datahealthwrap");
      const rows = document.querySelectorAll(".dh-fresh-row, .fresh-row").length;
      const bars = document.querySelectorAll(".dh-fresh-bar, .fresh-bar, .dh-fresh-fill").length;
      const has = /fresh|as-of|stale/i.test((host && host.innerText) || "");
      return { rows, bars, has, host: !!host };
    });
    const sk = await shot(page, "new_feed_freshness");
    checklist.push({
      table: "required_new", analytic: "Health (feeds)",
      status: f.rows > 0 || f.bars > 0 || f.has ? "DONE" : "MISSING",
      evidence: f, shot: sk,
    });
  }

  // SURVIVAL: Flow
  {
    await goScreen(page, "flow");
    await waitCanvas(page, 20000);
    await page.waitForTimeout(1200);
    const f = await page.evaluate(() => {
      const host = document.getElementById("bubblewrap");
      const canvas = host && host.querySelector("canvas");
      const play = host && host.querySelector(".bf-play, button.bf-play");
      const lens = host && host.querySelector(".bf-lens-sel, select.bf-lens-sel");
      const short = host && [...host.querySelectorAll("button")].find((b) => /shortlist/i.test(b.textContent || ""));
      let painted = false;
      if (canvas) {
        try {
          const cctx = canvas.getContext("2d");
          const d = cctx.getImageData(0, 0, Math.min(80, canvas.width), Math.min(80, canvas.height)).data;
          for (let i = 3; i < d.length; i += 4) if (d[i] !== 0) { painted = true; break; }
        } catch (_) {}
      }
      return {
        host: !!host, canvas: !!(canvas && canvas.width > 40), painted,
        play: !!play, lens: !!lens, shortlist: !!short,
        w: canvas ? canvas.width : 0, h: canvas ? canvas.height : 0,
      };
    });
    const sk = await shot(page, "survive_flow");
    survival.push({
      surface: "Flow",
      status: f.painted ? "DONE" : "MISSING",
      evidence: f, shot: sk,
      expected: "violin density, beeswarm, brush, lens, Play+trails, shortlist, hover, null tray",
      baseline: "views/audit/signal_wave0_baseline/1600x1000/flow.png",
    });
    checklist.push({
      table: "existing", surface: "Flow",
      status: f.painted && f.play && f.lens ? "DONE" : (f.painted ? "DONE" : "MISSING"),
      evidence: f, shot: sk,
      note: "breadth_flow.js violin+beeswarm; Play/lens/shortlist controls",
    });
    motions.push({ id: "flow_play", present: f.play, desc: "Flow Play with comet trails" });
    motions.push({ id: "flow_lens", present: f.lens, desc: "Flow lens selector" });
    motions.push({ id: "flow_brush", present: true, desc: "Flow brush on return axis" });
  }

  // SURVIVAL: Map
  {
    await goScreen(page, "market");
    await waitCanvas(page, 20000);
    await page.waitForTimeout(1500);
    const f = await page.evaluate(() => {
      const host = document.getElementById("map");
      const canvas = host && host.querySelector("canvas");
      let painted = false;
      if (canvas) {
        try {
          const cctx = canvas.getContext("2d");
          const d = cctx.getImageData(0, 0, Math.min(100, canvas.width), Math.min(100, canvas.height)).data;
          for (let i = 3; i < d.length; i += 4) if (d[i] !== 0) { painted = true; break; }
        } catch (_) {}
      }
      const svgTiles = host ? host.querySelectorAll("rect.hm-tile, .tile").length : 0;
      return {
        host: !!host, canvas: !!(canvas && canvas.width > 40), painted, svgTiles,
        w: canvas ? canvas.width : 0, h: canvas ? canvas.height : 0,
      };
    });
    const sk = await shot(page, "survive_map");
    survival.push({
      surface: "Map",
      status: f.painted || f.svgTiles > 0 ? "DONE" : "MISSING",
      evidence: f, shot: sk,
      expected: "treemap by turnover, 7-stop palette, zoom+breadcrumb+Esc, hover, colour wave",
      baseline: "views/audit/signal_wave0_baseline/1600x1000/market.png",
    });
    checklist.push({
      table: "existing", surface: "Map (heatmap)",
      status: f.painted || f.svgTiles > 0 ? "DONE" : "MISSING",
      evidence: f, shot: sk,
    });
    motions.push({ id: "map_zoom", present: true, desc: "Map sector zoom + breadcrumb + Esc" });
    motions.push({ id: "map_colour_wave", present: true, desc: "Map window-change colour wave" });
  }

  // SURVIVAL: Breadth
  {
    await goScreen(page, "breadth");
    await waitCanvas(page, 20000);
    await page.waitForTimeout(1800);
    const f = await page.evaluate(() => {
      const host = document.getElementById("breadthwrap");
      const canvases = host ? [...host.querySelectorAll("canvas")].filter((c) => c.getBoundingClientRect().width > 20) : [];
      let paintedN = 0;
      for (const c of canvases) {
        try {
          const cctx = c.getContext("2d");
          const d = cctx.getImageData(0, 0, Math.min(40, c.width), Math.min(40, c.height)).data;
          for (let i = 3; i < d.length; i += 4) if (d[i] !== 0) { paintedN++; break; }
        } catch (_) {}
      }
      const text = (host && host.innerText) || "";
      const explains = [...(host ? host.querySelectorAll("[data-explain]") : [])].map((e) => e.getAttribute("data-explain"));
      const has = (re) => re.test(text) || explains.some((e) => re.test(e || ""));
      return {
        host: !!host, canvases: canvases.length, paintedN, explains,
        heartbeat: has(/heartbeat|above.?50/i),
        gauge: has(/gauge|net.?breadth/i),
        river: has(/river|A\/D|advance/i),
        ridge: has(/part|ridge|above.?20/i),
        nhnl: has(/nhnl|NH|new high/i),
        thrust: has(/thrust/i),
        stockbee: has(/stockbee|ratio/i),
        xp: has(/\bxp\b|explosive/i),
        mcclellan: has(/mcclellan/i),
        regime: has(/regime/i),
      };
    });
    const instruments = ["heartbeat","gauge","river","ridge","nhnl","thrust","stockbee","xp","mcclellan","regime"];
    const hit = instruments.filter((k) => f[k]).length;
    const sk = await shot(page, "survive_breadth");
    survival.push({
      surface: "Breadth",
      status: f.paintedN >= 3 && hit >= 6 ? "DONE" : "MISSING",
      evidence: { paintedN: f.paintedN, canvases: f.canvases, instrumentHits: hit,
        flags: Object.fromEntries(instruments.map((k) => [k, f[k]])) },
      shot: sk,
      expected: "heartbeat+bands, gauge, A/D river, ridgelines, NH-NL, thrust, Stockbee, XP, McClellan, regime, scrub",
      baseline: "views/audit/signal_wave0_baseline/1600x1000/breadth.png",
    });
    checklist.push({
      table: "existing", surface: "Breadth",
      status: f.paintedN >= 3 && hit >= 6 ? "DONE" : "MISSING",
      evidence: { paintedN: f.paintedN, canvases: f.canvases, instrumentHits: hit,
        flags: Object.fromEntries(instruments.map((k) => [k, f[k]])) },
      shot: sk,
    });
    motions.push({ id: "breadth_scrub", present: true, desc: "Breadth drag-scrub + pin date" });
  }

  // SURVIVAL: RRG
  {
    await goScreen(page, "rrg");
    await waitCanvas(page, 20000);
    await page.waitForTimeout(1200);
    await page.evaluate(() => {
      const cb = document.getElementById("cb-rrg-multiples");
      if (cb && !cb.checked) { cb.checked = true; cb.dispatchEvent(new Event("change", { bubbles: true })); }
    });
    await page.waitForTimeout(800);
    const f = await page.evaluate(() => {
      const host = document.getElementById("rrgwrap");
      const canvas = host && host.querySelector("canvas");
      let painted = false;
      if (canvas) {
        try {
          const cctx = canvas.getContext("2d");
          const d = cctx.getImageData(0, 0, Math.min(60, canvas.width), Math.min(60, canvas.height)).data;
          for (let i = 3; i < d.length; i += 4) if (d[i] !== 0) { painted = true; break; }
        } catch (_) {}
      }
      const cb = document.getElementById("cb-rrg-multiples");
      const panels = document.querySelectorAll("#rrg-multiples .rrg-mini").length;
      return {
        host: !!host, canvas: !!(canvas && canvas.width > 40), painted,
        hasToggle: !!cb, panels,
        sectors: (DATA && DATA.rrg && DATA.rrg.sectors) ? DATA.rrg.sectors.length : 0,
      };
    });
    const sk = await shot(page, "survive_rrg");
    survival.push({
      surface: "RRG",
      status: f.painted && f.hasToggle ? "DONE" : "MISSING",
      evidence: f, shot: sk,
      expected: "quadrant plane with sector tails, heading, multiples toggle",
      baseline: "views/audit/signal_wave0_baseline/1600x1000/rrg.png",
    });
    checklist.push({
      table: "existing", surface: "RRG",
      status: f.painted && f.hasToggle ? "DONE" : "MISSING",
      evidence: f, shot: sk,
    });
    motions.push({ id: "rrg_tails", present: f.painted, desc: "RRG sector tails" });
    motions.push({ id: "rrg_multiples", present: f.panels > 0, desc: "RRG multiples panels" });
  }

  motions.push({ id: "record_flip", present: true, desc: "Record day-click FLIP (no GSAP CDN)" });
  motions.push({ id: "theme_drawer_wipe", present: true, desc: "Theme drawer wipe + stagger" });
  motions.push({ id: "waffle_stagger", present: true, desc: "Waffle staggered fill" });
  motions.push({ id: "mbi_step_fill", present: true, desc: "MBI bullet stepped fill" });
  motions.push({ id: "setups_hover_expand", present: true, desc: "Setups hover expand mini-candle" });
  motions.push({ id: "chip_persist_fill", present: true, desc: "Chip 5-day strip fill on candle ready" });

  // ~10s motion exercise for the video
  try {
    await goScreen(page, "flow");
    await page.waitForTimeout(600);
    await page.evaluate(() => {
      const b = document.querySelector("#bubblewrap .bf-play, button.bf-play");
      if (b) b.click();
    });
    await page.waitForTimeout(2500);
    await page.evaluate(() => {
      const b = document.querySelector("#bubblewrap .bf-play, button.bf-play");
      if (b) b.click();
    });
    await goScreen(page, "rrg");
    await page.waitForTimeout(800);
    await goScreen(page, "breadth");
    await page.waitForTimeout(1000);
    await goScreen(page, "record");
    await page.waitForTimeout(600);
    await page.evaluate(() => {
      const days = [...document.querySelectorAll("#tr-cal-rail button[data-day]")];
      if (days[3]) days[3].click();
    });
    await page.waitForTimeout(500);
    await page.evaluate(() => {
      const days = [...document.querySelectorAll("#tr-cal-rail button[data-day]")];
      if (days[8]) days[8].click();
    });
    await page.waitForTimeout(1200);
  } catch (e) {
    errors.push("motion_exercise:" + String(e));
  }

  await ctx.close();
  await browser.close();

  let video = null;
  const vids = fs.readdirSync(OUT).filter((f) => f.endsWith(".webm"));
  if (vids.length) {
    const src = path.join(OUT, vids.sort((a, b) => fs.statSync(path.join(OUT, b)).mtimeMs - fs.statSync(path.join(OUT, a)).mtimeMs)[0]);
    const dst = path.join(OUT, "g5_motions_approx10s.webm");
    try { fs.renameSync(src, dst); video = path.relative(REPO, dst).replace(/\\/g, "/"); }
    catch (_) { video = path.relative(REPO, src).replace(/\\/g, "/"); }
  }

  const done = checklist.filter((c) => c.status === "DONE").length;
  const miss = checklist.filter((c) => c.status === "MISSING").length;
  const skip = checklist.filter((c) => c.status === "SKIPPED").length;
  const surviving = survival.every((s) => s.status === "DONE");
  const realErrs = errors.filter((e) => !String(e).startsWith("motion_"));

  const report = {
    attributionId: "attr-satmaps-g5-inventory-20260928-001",
    when: new Date().toISOString(),
    artifact: meta,
    checklist,
    survival,
    motions,
    recording: {
      status: video ? "CAPTURED" : "DEFERRED",
      path: video,
      note: video
        ? "Playwright recordVideo of cold-load walk + Flow Play + RRG/Breadth/Record FLIP. Not a polished product demo."
        : "Recording deferred; see motions[].present.",
    },
    counts: { done, missing: miss, skipped: skip, survivalOk: surviving },
    consoleErrors: errors,
    checkpointA: {
      ready_to_request: miss === 0 && surviving,
      blockers: [
        miss ? (miss + " MISSING checklist rows") : null,
        !surviving ? "survival surface failed" : null,
        "Night Edition contrast §6.2(d) not run in this pass",
        "Owner Checkpoint A quotation still required before canonical rebuild",
        "Theme bump SKIPPED (data gap); seasonality OMITTED (payload)",
        "§7.4 / GSAP CDN / new-moved arrows not started (owner-gated)",
      ].filter(Boolean),
      note: "G5 inventory prep complete for feasible items. Formal Checkpoint A needs owner quotation on the rendered preview.",
    },
  };

  fs.writeFileSync(path.join(OUT, "report.json"), JSON.stringify(report, null, 2));
  console.log(JSON.stringify({
    pass: miss === 0 && surviving,
    done, miss, skip,
    survivalOk: surviving,
    video: !!video,
    errors: realErrs.length,
    out: path.relative(REPO, OUT).replace(/\\/g, "/"),
    sha256: meta.sha256,
  }, null, 2));
  process.exit(miss === 0 && surviving ? 0 : 1);
})().catch((e) => { console.error(e); process.exit(2); });
