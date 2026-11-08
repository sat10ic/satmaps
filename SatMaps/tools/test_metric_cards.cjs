// tools/test_metric_cards.cjs — metrics-on-cards acceptance (TDD).
// Plan: .hermes/plans/2026-09-20_164748-metrics-integration.md §T1.1
// attribution-id: attr-satmaps-metrics-phase01-20260920-158
//
// Written BEFORE the implementation: checks 1, 2 and the T2 raw-grid check are
// asserted from the frozen payload, never from a screenshot. Numbers only — the
// desk style contract forbids badges/icons/colours for these readouts.
//
//   node tools/test_metric_cards.cjs < /dev/null
"use strict";

const path = require("path");
const fs = require("fs");
const SATMAPS = path.resolve(__dirname, "..");
const NM = path.resolve(SATMAPS, "..", "unidesk_terminal", "node_modules");
const { chromium } = require(path.join(NM, "playwright"));

let pass = 0, fail = 0;
function ok(cond, msg) {
  if (cond) { console.log("  [PASS] " + msg); pass++; }
  else { console.error("  [FAIL] " + msg); fail++; }
}

const PAGE = "file:///" + path.join(SATMAPS, "design", "prototype", "rts_game.html").replace(/\\/g, "/");

async function run() {
  console.log("=== RUNNING METRIC CARDS TESTS ===\n");
  const browser = await chromium.launch({ headless: true });
  const page = await browser.newPage({ viewport: { width: 1440, height: 900 }, colorScheme: "light" });
  const pageErrs = [];
  page.on("pageerror", (e) => pageErrs.push(e.message));
  await page.goto(PAGE, { waitUntil: "load" });
  await page.waitForSelector('body[data-ready="true"]');

  // 1: ticket meta row carries ADR / ADTV / RS63 / DEPTH as RAW numbers equal to payload
  const meta = await page.evaluate(() => {
    const row = document.querySelector("#roster .roster-row");
    const sym = row.getAttribute("data-unit");
    const u = window.RTS.units.filter((x) => x.symbol === sym)[0];
    const get = (k) => {
      const el = row.querySelector('[data-meta="' + k + '"]');
      return el ? el.textContent.trim() : null;
    };
    return {
      sym, adr: get("ADR"), adtv: get("ADTV"), rs: get("RS63"), depth: get("DEPTH"),
      raw: { adr20: u.adr20, adtv_cr: u.adtv_cr, rs63_pctile: u.rs63_pctile, base_depth_pct: u.base_depth_pct }
    };
  });
  ok(meta.adr && meta.adr.indexOf(String(meta.raw.adr20)) !== -1,
    "ticket meta ADR renders raw adr20 (" + meta.adr + " vs " + meta.raw.adr20 + ")");
  ok(meta.adtv && meta.adtv.indexOf(String(meta.raw.adtv_cr)) !== -1,
    "ticket meta ADTV renders raw adtv_cr (" + meta.adtv + " vs " + meta.raw.adtv_cr + ")");
  ok(meta.rs && meta.rs.indexOf(String(meta.raw.rs63_pctile)) !== -1,
    "ticket meta RS63 renders raw rs63_pctile (" + meta.rs + " vs " + meta.raw.rs63_pctile + ")");
  ok(meta.depth && meta.depth.indexOf(String(meta.raw.base_depth_pct)) !== -1,
    "ticket meta DEPTH renders raw base_depth_pct (" + meta.depth + " vs " + meta.raw.base_depth_pct + ")");

  // 2: T1 composite bars cite their source inputs inline.
  //    Reality: the T1 slot renders once per roster ticket, so the page carries
  //    3 tickets x 3 composites = 9 citation nodes. The check asserts the three
  //    declared keys, every bar citing, and one citation per bar - not a raw count.
  const srcs = await page.evaluate(() => {
    const els = Array.from(document.querySelectorAll("[data-composite-src]"));
    const keys = Array.from(new Set(els.map((el) => el.getAttribute("data-composite-src")))).sort();
    const empty = els.filter((el) => !el.textContent.trim()).length;
    const bars = document.querySelectorAll("[data-component=\"composite-bars\"]").length;
    return { n: els.length, keys, empty, bars, sample: els.slice(0, 3).map((el) => el.textContent.trim()) };
  });
  ok(srcs.keys.join(",") === "accum,coil,thrust" && srcs.empty === 0 && srcs.n === srcs.bars * 3,
    "T1 bars cite source inputs inline (keys " + srcs.keys.join("/") + ", " + srcs.n + " citations over " +
    srcs.bars + " bar groups, 0 empty; e.g. " + srcs.sample.join(", ") + ")");

  // 3: T2 grid keeps the raw fields (spot check one).
  //    NOTE: the real T2 raw grid (desk_tiers.t2Slot) emits [data-tier="t2"] cells
  //    carrying [data-fact="<field>"] — the plan draft's [data-field]/[data-raw]
  //    selectors do not exist in this markup, so this asserts the real attribute.
  const t2 = await page.evaluate(() => {
    const el = document.querySelector('[data-tier="t2"] [data-fact="adr20"]')
      || document.querySelector('[data-fact="adr20"]');
    return el ? el.textContent : null;
  });
  ok(t2 !== null, "T2 raw grid present (adr20 row found" + (t2 === null ? "" : ": " + t2) + ")");

  // ---------------------------------------------------------------- PHASE 2 sensors
  // 4: the generated payload loads and carries the cohort's computed metrics
  const payload = await page.evaluate(() => {
    const M = window.RTS_METRICS;
    if (!M) return null;
    const keys = ["adrmax", "adrmaxPct", "rangeVsAdrMax", "thrustRange", "atrMult50", "chop",
      "vscr", "tiRatio", "tiScalar", "tiRegime", "priorUpPct", "greenCount", "pullbackPct", "lodDist"];
    const syms = Object.keys(M.symbols || {});
    const missingKeys = syms.filter((s) => keys.some((k) => !(k in M.symbols[s])));
    const nonNumeric = syms.filter((s) => {
      const v = M.symbols[s];
      return ["chop", "atrMult50"].some((k) => v[k] !== null && typeof v[k] !== "number");
    });
    const thrust = syms.filter((s) => M.symbols[s].thrustRange === true).length;
    const adrmaxBad = syms.filter((s) => {
      const v = M.symbols[s].adrmax;
      return !(v === null || (typeof v === "number" && v > 0 && v <= 100));
    });
    const thrustNonBool = syms.filter((s) => typeof M.symbols[s].thrustRange !== "boolean");
    return { n: syms.length, missingKeys, nonNumeric, thrust, adrmaxBad, thrustNonBool,
             missingList: M.missing || [], attribution: M.attribution_id || "", note: M.note || "" };
  });
  ok(payload && payload.n >= 32 && payload.missingKeys.length === 0 && payload.nonNumeric.length === 0,
    "RTS_METRICS loads with " + (payload ? payload.n : 0) + " symbols, all 14 keys, numbers or null" +
    (payload && payload.missingList.length ? " (missing listed: " + payload.missingList.length + ")" : ""));
  /* 2026-09-20 TV-parity update: adrmax is now the top decile of bullish-day ranges over ~365
     sessions, in percent - a single session beating that 1-year capacity is rare by construction,
     so the old ">= 1 range-expansion name" assertion is replaced by the real invariant: every
     scored name carries an ADRMAX percent in (0, 100] and a boolean thrustRange. */
  ok(payload && payload.adrmaxBad.length === 0 && payload.thrustNonBool.length === 0,
    "every scored name carries an ADRMAX percent (TV parity, 0..100] and a boolean thrustRange (" +
    (payload ? payload.thrust : 0) + " range-expansion names on the frozen tape - rare by construction)");
  ok(payload && /EXP-THRUST-ADRMAX-V1/.test(payload.note),
    "payload note cites EXP-THRUST-ADRMAX-V1 (EXPERIMENTAL)");

  // 5: ticket metrics second line - CHOP / ATR x50 / ADRMAX / RVX as raw numbers
  const line = await page.evaluate(() => {
    const row = document.querySelector("#roster .roster-row");
    const sym = row.getAttribute("data-unit");
    const mm = window.RTS_METRICS.symbols[sym];
    const box = row.querySelector("[data-ticket-metrics]");
    const get = (k) => {
      const el = box ? box.querySelector('[data-metric="' + k + '"]') : null;
      return el ? { t: el.textContent.trim(), title: el.title || "" } : null;
    };
    return { sym, has: !!box, n: box ? box.querySelectorAll("[data-metric]").length : 0,
             chop: get("CHOP"), atr: get("ATR\u00d750"), adrmax: get("ADRMAX"), rvx: get("RVX"),
             raw: mm || null };
  });
  ok(line.has && line.n === 2 && !!line.chop && !!line.adrmax,
    "ticket carries a metrics second line (CHOP + ADRMAX on " + line.sym + ")");
  ok(!line.atr && !line.rvx,
    "ATR x50 and RVX are NOT on the ticket (density ruling: they live at T2)");
  ok(line.chop && line.raw && line.chop.t.indexOf(String(line.raw.chop)) !== -1,
    "ticket CHOP equals payload chop (" + (line.chop && line.chop.t) + " vs " + (line.raw && line.raw.chop) + ")");
  ok(line.adrmax && line.raw && (line.raw.adrmax === null
      ? (line.adrmax.t.indexOf("\u2014") !== -1 && line.adrmax.title.length > 0)
      : line.adrmax.t.indexOf(String(line.raw.adrmax)) !== -1),
    "ticket ADRMAX equals payload adrmax, or em-dash with a reason (" + (line.adrmax && line.adrmax.t) + ")");

  // 6: the T2 sensors grid in the dossier - same facts, full set, honest nulls
  const gridSym = await page.evaluate(() => window.__RTS_STATE.pinned
    || (window.RTS.units[0] && window.RTS.units[0].symbol));
  const grid = await page.evaluate((sym) => {
    window.__RTS_STATE.pinned = sym;
    window.__RTS_API.setScreen("dossier");
    const box = document.querySelector('#screen-dossier [data-metrics-grid="' + sym + '"]');
    if (!box) return { found: false };
    const cells = {};
    box.querySelectorAll(".fx-cell").forEach((c) => {
      const f = c.querySelector("[data-fact]");
      if (f) cells[f.getAttribute("data-fact")] = { t: f.textContent.trim(), title: f.title || "",
        reason: f.getAttribute("data-reason"), null: f.className.indexOf("null") !== -1 };
    });
    const raw = window.RTS_METRICS.symbols[sym];
    const mismatched = Object.keys(cells).filter((k) => {
      const v = raw[k];
      if (v === null || v === undefined) return false;
      if (typeof v === "number") { const t = parseFloat(cells[k].t); return !(Math.abs(t - v) < 1e-9); }
      return String(v) !== cells[k].t.trim();
    });
    return { found: true, n: Object.keys(cells).length, cells, raw, mismatched, sym,
             t2: box.getAttribute("data-tier") };
  }, gridSym);
  ok(grid.found && grid.n >= 13 && grid.mismatched.length === 0,
    "dossier T2 sensors grid renders " + (grid.n || 0) + " fact cells matching the payload (" +
    (grid.mismatched || []).join(",") + ")");
  ok(grid.found && grid.t2 === "t2", "the sensors grid is a T2 (audit) slot, never T0/T1");
  ok(grid.found && grid.cells.adrmax && /EXP-THRUST-ADRMAX-V1/.test(grid.cells.adrmax.title),
    "adrmax cell cites EXP-THRUST-ADRMAX-V1 (EXPERIMENTAL)");
  ok(grid.found && grid.cells.chop && /UNCALIBRATED/.test(grid.cells.chop.title),
    "reconstructed sensors cite UNCALIBRATED");
  ok(grid.found && grid.cells.atrMult50 && grid.cells.rangeVsAdrMax && grid.cells.tiRegime,
    "the density-ruled metrics (ATR x50, RVX, TI regime) are reachable at T2");
  const nullSym = await page.evaluate(() => {
    const s = window.RTS_METRICS.symbols;
    return Object.keys(s).filter((k) => s[k].adrmax === null)[0] || null;
  });
  const nullCell = await page.evaluate((sym) => {
    if (!sym) return { skipped: true };
    window.__RTS_STATE.pinned = sym;
    window.__RTS_API.setScreen("dossier");
    const f = document.querySelector('#screen-dossier [data-metrics-grid="' + sym + '"] [data-fact="adrmax"]');
    return f ? { t: f.textContent.trim(), reason: f.getAttribute("data-reason") } : null;
  }, nullSym);
  ok(nullCell && (nullCell.skipped || (nullCell.t.indexOf("\u2014") !== -1 && nullCell.reason)),
    "a null sensor renders an em-dash WITH a reason, never a placeholder (" + JSON.stringify(nullCell) + ")");

  // 7: no leak - no metrics grid or metric fact inside a T0/T1 slot
  const leak = await page.evaluate(() => ({
    t0: document.querySelectorAll('[data-tier="t0"] [data-metrics-grid], [data-tier="t0"] [data-fact="chop"]').length,
    t1: document.querySelectorAll('[data-tier="t1"] [data-metrics-grid], [data-tier="t1"] [data-fact="chop"]').length
  }));
  ok(leak.t0 === 0 && leak.t1 === 0,
    "sensors stay at T2 (t0 leaks " + leak.t0 + ", t1 leaks " + leak.t1 + ")");

  // 8: density guard - each ticket keeps at most 3 RENDERED meta lines
  const lines = await page.evaluate(() => {
    window.__RTS_API.setScreen("stack");
    function count(el) {
      const tops = new Set();
      const walk = document.createTreeWalker(el, NodeFilter.SHOW_TEXT);
      let n;
      while ((n = walk.nextNode())) {
        if (!n.textContent.trim()) continue;
        const r = document.createRange();
        r.selectNodeContents(n);
        Array.from(r.getClientRects()).forEach((b) => { if (b.height) tops.add(Math.round(b.top)); });
      }
      return tops.size;
    }
    return Array.from(document.querySelectorAll("#roster .roster-row"))
      .map((r) => Array.from(r.querySelectorAll(".ticket-meta")).reduce((s, m) => s + count(m), 0));
  });
  ok(lines.length > 0 && lines.every((n) => n <= 3),
    "tickets hold at most 3 rendered meta lines (" + lines.join("/") + ")");

  // ------------------------------------------------- PHASE 3: v1 band rename (file-level)
  // 9: the v1 archive tool's mis-named +/-1.5x ADR envelope is renamed at the definition and
  //    at its single caller, and the history docstring is kept (never deleted to pass a grep).
  const indicatorsJs = fs.readFileSync(path.join(SATMAPS, "ui", "js", "indicators.js"), "utf8");
  const chartTvJs = fs.readFileSync(path.join(SATMAPS, "ui", "js", "chart_tv.js"), "utf8");
  ok(/calculateAdrBand\s*\(/.test(indicatorsJs) && !/calculateADRMax/.test(indicatorsJs),
    "ui/js/indicators.js defines calculateAdrBand (calculateADRMax gone)");
  ok(/calculateAdrBand\s*\(/.test(chartTvJs) && !/calculateADRMax/.test(chartTvJs),
    "ui/js/chart_tv.js calls calculateAdrBand (calculateADRMax gone)");
  ok(/ADR band \(plain/.test(indicatorsJs),
    "the ADR band docstring is kept (the mis-naming history stays explained)");

  // ------------------------------------------------- PHASE 3b: RMV event tags on the pane
  // 10: GUARD (owner ruling 2026-09-20): ADRMax/Chop are numbers-only — no ADRMax band, no
  //     ADRMax mark, ever on a chart. RMV tags are the only additive chart annotation.
  const guard = await page.evaluate(() => ({
    adrmaxBand: document.querySelectorAll('[data-band="adrmax"]').length,
    adrmaxAny: document.querySelectorAll("[data-adrmax-mark], .adrmax-band, [data-chart-event^='ADRMAX']").length
  }));
  ok(guard.adrmaxBand === 0 && guard.adrmaxAny === 0,
    "GUARD: ADRMax never appears on the chart (" + guard.adrmaxBand + " bands, " + guard.adrmaxAny + " marks)");

  // 11: the pinned dossier pane carries one text tag per renderable crossing + the tightest
  //     ring, in the annotation lane: below the bar's low, touching no bar, out of the VOL band.
  const rmvPane = await page.evaluate(() => {
    const sym = "BAFNAPH";  // the fixture's tight name (RMV 13.9 on 2026-09-18)
    window.__RTS_STATE.pinned = sym;
    window.__RTS_API.setScreen("dossier");
    const pane = document.querySelector('.price-pane[data-price-pane="' + sym + '"]');
    const mm = window.RTS_METRICS.symbols[sym];
    const tags = Array.from(pane.querySelectorAll("[data-chart-event^='RMV_']"));
    const stems = Array.from(pane.querySelectorAll("[data-bar='body']"));
    const vol = pane.querySelector('[data-band="vol"]');
    const volTop = vol ? vol.getBBox().y : null;
    const hit = (a, b) => a.x < b.x + b.width && b.x < a.x + a.width && a.y < b.y + b.height && b.y < a.y + a.height;
    const details = tags.map((el) => {
      const bb = el.getBBox();
      const lowY = Number(el.getAttribute("data-rmv-y"));
      const glyph = el.querySelector("text");
      return {
        ev: el.getAttribute("data-chart-event"), date: el.getAttribute("data-date"),
        v: el.getAttribute("data-rmv"), text: glyph ? glyph.textContent.trim() : "",
        title: (el.querySelector("title") || {}).textContent || "",
        below: bb.y >= lowY - 0.6, overBar: stems.some((s) => hit(bb, s.getBBox())),
        insidePlot: bb.y + bb.height <= 279, overVol: volTop !== null && bb.y + bb.height > volTop
      };
    });
    const rows = Array.from(pane.querySelectorAll('[data-component="chart-events"] li[data-date]'))
      .map((li) => ({ date: li.getAttribute("data-date"), t: li.textContent.trim() }));
    const cap = pane.querySelector("[data-rmv-caption]");
    const paneDates = new Set((window.RTS_OHLC.bars[sym] || [])
      .filter((r) => (r.t || r.session) <= window.RTS.session).map((r) => r.t || r.session));
    const expMarkers = (mm.rmvMarkers || []).filter((m) => paneDates.has(m.date));
    const expTight = mm.rmvTightest && paneDates.has(mm.rmvTightest.date) ? 1 : 0;
    return { sym, markerDates: (mm.rmvMarkers || []).map((m) => m.date), details, rows,
      cap: cap ? { t: cap.textContent.trim(), v: cap.getAttribute("data-rmv-v"), s: cap.getAttribute("data-rmv-state") } : null,
      exp: expMarkers.length + expTight, nTags: tags.length };
  });
  ok(rmvPane.nTags === rmvPane.exp && rmvPane.exp >= 2,
    "pane carries one RMV tag per renderable crossing + the tightest ring (" + rmvPane.nTags + "/" + rmvPane.exp + ")");
  ok(rmvPane.details.every((d) => d.text === "T" || d.text === "U"),
    "RMV tags are text-backed glyphs (T/U), never color-only (" + rmvPane.details.map((d) => d.text).join("") + ")");
  // AMENDED 2026-09-21 (attr-satmaps-proxy-outcome-20260921-203): RMV (EXP-BASE-RMV-V1) carries a
  // ledger approval now - the tooltips must cite the id and the approved state, not "uncalibrated".
  ok(rmvPane.details.every((d) => /EXP-BASE-RMV-V1/.test(d.title) && /approved/.test(d.title)),
    "every RMV tag tooltip cites EXP-BASE-RMV-V1 (approved)");
  ok(rmvPane.details.every((d) => d.below && !d.overBar && d.insidePlot && !d.overVol),
    "RMV tags sit below their bar's low, touch no bar and stay out of the VOL band (" +
      JSON.stringify(rmvPane.details.map((d) => ({ d: d.date, below: d.below, bar: d.overBar, vol: d.overVol }))) + ")");
  ok(rmvPane.details.filter((d) => d.ev === "RMV_TIGHT" || d.ev === "RMV_ULTRA")
      .every((d) => rmvPane.markerDates.indexOf(d.date) !== -1),
    "every crossing tag matches a payload rmvMarkers date");
  ok(rmvPane.details.every((d) => rmvPane.rows.some((r) => r.date === d.date && /RMV/.test(r.t) && /EXP-BASE-RMV-V1/.test(r.t))),
    "every RMV marker date has an accessible chart-events list row naming the sensor");
  ok(!!rmvPane.cap && rmvPane.cap.t.indexOf("RMV ") === 0 && /approved/.test(rmvPane.cap.t),
    "pane footer carries the RMV caption chip (" + (rmvPane.cap && rmvPane.cap.t) + ")");

  // 12: a null series renders no chip and no tags — never a placeholder
  const noChip = await page.evaluate(() => {
    const sym = "BAFNAPH";
    const saved = window.RTS_METRICS.symbols[sym].rmvByDate;
    delete window.RTS_METRICS.symbols[sym].rmvByDate;
    const pane = window.DeskGameplay.renderPricePane(window.__RTS_API.unitBy(sym), window.__RTS_STATE, window.RTS);
    const out = { hasChip: !!pane.querySelector("[data-rmv-caption]"),
      hasTag: pane.querySelectorAll("[data-chart-event^='RMV_']").length };
    window.RTS_METRICS.symbols[sym].rmvByDate = saved;
    return out;
  });
  ok(!noChip.hasChip && noChip.hasTag === 0,
    "a null RMV series renders no chip and no tags (never a placeholder)");

  // 13: the whole cohort: rendered RMV set == the renderable payload set, no silent drops
  const rmvAll = await page.evaluate(() => {
    const out = [];
    const M = window.RTS_METRICS.symbols;
    Object.keys(M).sort().forEach((sym) => {
      const u = window.__RTS_API.unitBy(sym);
      if (!u) { out.push({ sym, skipped: true }); return; }
      const pane = window.DeskGameplay.renderPricePane(u, window.__RTS_STATE, window.RTS);
      const paneDates = new Set((window.RTS_OHLC.bars[sym] || [])
        .filter((r) => (r.t || r.session) <= window.RTS.session).map((r) => r.t || r.session));
      const mm = M[sym];
      const expMarkers = (mm.rmvMarkers || []).filter((m) => paneDates.has(m.date));
      const tightIn = !!(mm.rmvTightest && paneDates.has(mm.rmvTightest.date));
      out.push({ sym, rendered: pane.querySelectorAll("[data-chart-event^='RMV_']").length,
        exp: expMarkers.length + (tightIn ? 1 : 0),
        markers: (mm.rmvMarkers || []).length, expMarkers: expMarkers.length,
        tightestOut: !!mm.rmvTightest && !tightIn,
        tightestFirst: mm.rmvTightest ? mm.rmvTightest.date === Object.keys(mm.rmvByDate || {})[0] : false });
    });
    return out;
  });
  const rmvMismatch = rmvAll.filter((o) => !o.skipped && o.rendered !== o.exp);
  ok(rmvAll.length >= 32 && rmvMismatch.length === 0,
    "all cohort panes render exactly their renderable RMV set (" + rmvAll.length + " panes, " +
      rmvMismatch.length + " mismatches)");
  ok(rmvAll.every((o) => o.skipped || o.markers === o.expMarkers),
    "no marker inside the pane window is silently dropped");
  ok(rmvAll.every((o) => o.skipped || !o.tightestOut || o.tightestFirst),
    "a tightest tag is only ever missing when its date is the window's first session (outside the pane)");

  // ------------------------------------------------- PHASE 4: theme strip + TAPE tooltip
  // 14: the theme rail strip - medians over the selected theme's member units
  const strip = await page.evaluate(async () => {
    window.__RTS_API.setScreen("map");
    const row = document.querySelector("[data-matrix-row]");
    if (!row) return { found: false };
    row.dispatchEvent(new MouseEvent("click", { bubbles: true }));
    await new Promise((r) => setTimeout(r, 150));
    const el = document.querySelector("[data-theme-strip]");
    if (!el) return { found: false };
    const sel = window.__RTS_STATE.selTheme || {};
    const units = window.RTS.units.filter((u) => (sel.members || []).indexOf(u.symbol) !== -1);
    const med = (k) => {
      const v = units.map((u) => u[k]).filter((x) => typeof x === "number").sort((a, b) => a - b);
      return v.length ? v[Math.floor(v.length / 2)] : null;
    };
    const read = (k) => { const s = el.querySelector('[data-ts="' + k + '"]'); return s ? s.textContent.trim() : null; };
    const mm = window.RTS_METRICS.symbols;
    return { found: true, id: el.getAttribute("data-theme-strip"), selId: sel.id,
      names: read("names"), adr: read("medADR"), rvol: read("medRVol"), exceed: read("exceed"),
      expAdr: med("adr20"), expRvol: med("rvol20"),
      expExceed: units.filter((u) => mm[u.symbol] && mm[u.symbol].thrustRange === true).length,
      n: units.length, text: el.textContent.replace(/\s+/g, " ").trim() };
  });
  const firstNum = (t) => { const m = String(t || "").match(/-?\d+(\.\d+)?/); return m ? parseFloat(m[0]) : null; };
  ok(strip.found && strip.id === strip.selId && firstNum(strip.names) === strip.n,
    "theme strip renders for the selected theme (" + (strip.found ? strip.text : "absent") + ")");
  ok(strip.found && strip.expAdr !== null && firstNum(strip.adr) === strip.expAdr,
    "theme strip med ADR equals the median of member units (" + strip.adr + " vs " + strip.expAdr + ")");
  ok(strip.found && strip.expRvol !== null && firstNum(strip.rvol) === strip.expRvol,
    "theme strip med rVol equals the median of member units (" + strip.rvol + " vs " + strip.expRvol + ")");
  const exc = String(strip.exceed || "").match(/(\d+) of (\d+)/);
  ok(strip.found && /ADRMAX exceed/.test(strip.exceed || "") && !!exc &&
      Number(exc[1]) === strip.expExceed && Number(exc[2]) === strip.n,
    "theme strip states the ADRMAX exceed count over the theme's units (" + strip.exceed + ")");

  // 15: TAPE rows carry the medians in the tooltip only - no visible new numbers
  const tape = await page.evaluate(() => {
    window.__RTS_API.setScreen("stack");
    const li = document.querySelector("#rank-board li.rank-row");
    if (!li) return { found: false };
    const terrs = (window.RTS.territories || []).slice()
      .sort((a, b) => (b.median_rs63_pp || -999) - (a.median_rs63_pp || -999));
    const t = terrs[0] || {};
    const units = window.RTS.units.filter((u) => (t.members || []).indexOf(u.symbol) !== -1);
    const med = (k) => {
      const v = units.map((u) => u[k]).filter((x) => typeof x === "number").sort((a, b) => a - b);
      return v.length ? v[Math.floor(v.length / 2)] : null;
    };
    return { found: true, title: li.title || "", visible: li.textContent.replace(/\s+/g, " ").trim(),
      expAdr: med("adr20"), expRvol: med("rvol20"), n: units.length, terr: t.name };
  });
  ok(tape.found && /med ADR/.test(tape.title) && /med rVol/.test(tape.title),
    "first TAPE row carries med ADR / med rVol in its tooltip (" + tape.title + ")");
  const tAdr = tape.found ? firstNum((tape.title.split("\u00b7")[0] || "")) : null;
  const tRvol = tape.found ? firstNum((tape.title.split("\u00b7")[1] || "")) : null;
  ok(tape.found && tAdr === tape.expAdr && tRvol === tape.expRvol,
    "TAPE tooltip medians equal the medians of that territory's member units (" + tAdr + "/" + tape.expAdr + ", " + tRvol + "/" + tape.expRvol + ")");
  ok(tape.found && !/ADR/.test(tape.visible) && !/\u00d7/.test(tape.visible),
    "TAPE rows add no visible numbers (medians live in the tooltip): " + tape.visible);

  // 4: no page errors while rendering the new readouts
  ok(pageErrs.length === 0, "no page errors (" + pageErrs.length + ")");

  await browser.close();
  console.log("\n=== METRIC CARDS: " + pass + " PASSED, " + fail + " FAILED ===");
  process.exit(fail ? 1 : 0);
}

run().catch((e) => {
  console.error(e);
  process.exit(1);
});
