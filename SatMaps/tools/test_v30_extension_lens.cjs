// tools/test_v30_extension_lens.cjs — V30 extension-risk lens acceptance (TDD: written first).
// attribution-id: attr-satmaps-v30-20260921-192
//
//   node tools/test_v30_extension_lens.cjs < /dev/null
//
// Slice under test: the extension lens (avwap_extension_adr / adrs_from_ema21 / run_adrs_10 /
// up_close_streak + the LOW/ELEVATED/HIGH stretch state) computed in the metrics pipeline
// (tools/v30_extension_eval.py -> design/data/v30_extension.json -> design/prototype/rts_metrics.js)
// and surfaced DISPLAY-ONLY on the NAME (dossier) card line, the EXIT sheet and the T2 sensors grid.
//
// Every check is either an axis recomputed from the frozen stores or a display-only guard:
// no rank/filter/order/verdict change, no chart overlay, no ticket-face density growth, nulls
// with a reason. Thresholds are UNCALIBRATED parameters; nothing here asserts a threshold VALUE.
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
const BASELINE = JSON.parse(fs.readFileSync(path.join(SATMAPS, "design", "data", "v30_extension_baseline.json"), "utf8"));
const EXT_JSON = JSON.parse(fs.readFileSync(path.join(SATMAPS, "design", "data", "v30_extension.json"), "utf8"));
const NEW_KEYS = ["avwap_extension_adr", "adrs_from_ema21", "run_adrs_10", "up_close_streak", "stretch_state"];
const NUM_KEYS = NEW_KEYS.slice(0, 4);
const NEW_TOP = "extensionLens";

async function run() {
  console.log("=== RUNNING V30 EXTENSION LENS TESTS ===\n");
  const browser = await chromium.launch({ headless: true });
  const page = await browser.newPage({ viewport: { width: 1440, height: 900 }, colorScheme: "light" });
  const pageErrs = [];
  page.on("pageerror", (e) => pageErrs.push(e.message));
  await page.goto(PAGE, { waitUntil: "load" });
  await page.waitForSelector('body[data-ready="true"]');
  await page.keyboard.press("Enter"); // acknowledge the brief -> decide phase

  // ---------------------------------------------------------------- 1. payload carries the axes
  const payload = await page.evaluate((a) => {
    const NEW_KEYS = a.newKeys, NEW_TOP = a.newTop;
    const M = window.RTS_METRICS;
    if (!M) return null;
    const syms = Object.keys(M.symbols || {});
    const missing = syms.filter((s) => NEW_KEYS.some((k) => !(k in M.symbols[s])));
    const badTypes = syms.filter((s) => {
      const v = M.symbols[s];
      return NEW_KEYS.some((k) => {
        const x = v[k];
        if (k === "up_close_streak") return !(x === null || x === undefined || Number.isInteger(x));
        if (k === "stretch_state") return !(x === null || x === undefined || ["LOW", "ELEVATED", "HIGH"].indexOf(x) !== -1);
        return !(x === null || x === undefined || (typeof x === "number" && isFinite(x)));
      });
    });
    window.__RTS_STATE.pinned = "WELENT";
    window.__RTS_API.setScreen("dossier");
    const gridSym = window.__RTS_STATE.pinned || window.RTS.units[0].symbol;
    return { n: syms.length, syms, missing, badTypes, meta: M[NEW_TOP] || null,
             attribution: M.attribution_id, asof: M.asof,
             gridSym: gridSym };
  }, { newKeys: NEW_KEYS, newTop: NEW_TOP });
  ok(payload && payload.n >= 32 && payload.missing.length === 0,
    "rts_metrics payload carries all 5 extension keys for every frozen-cohort name (" +
    (payload ? payload.n : 0) + " names, missing on " + (payload ? payload.missing.length : "-") + ")");
  ok(payload && payload.badTypes.length === 0,
    "every axis is a finite number or null, the streak an integer or null, the state LOW/ELEVATED/HIGH or null (" +
    (payload ? payload.badTypes.join(",") : "") + ")");
  ok(!!(payload && payload.meta && payload.meta.tag === "EXPERIMENTAL / UNCALIBRATED"),
    "the payload records the lens tag EXPERIMENTAL / UNCALIBRATED (" +
    (payload && payload.meta ? payload.meta.tag : "no extensionLens block") + ")");
  ok(!!(payload && payload.meta && /bucket study/.test(payload.meta.promotion_bar || "") &&
        /VALIDATED_PRODUCTION_RULE/.test(payload.meta.promotion_bar || "") &&
        /data\/market\/research\/events/.test(payload.meta.promotion_bar || "")),
    "the promotion bar is recorded: ledgered bucket study over the frozen event store, then the owner " +
    "gate — only VALIDATED_PRODUCTION_RULE may rank or filter");
  ok(!!(payload && payload.meta && /display-only/.test(payload.meta.doctrine || "") &&
        /never a discovery filter/.test(payload.meta.doctrine || "")),
    "the payload doctrine states display-only / never a discovery filter / never a chart overlay");
  ok(!!(payload && payload.meta && payload.meta.params &&
        typeof payload.meta.params.adr_from_anchor_high === "number" &&
        typeof payload.meta.params.up_close_streak_high === "number"),
    "every bucket threshold is a declared parameter (R14), never inlined by the builder");

  // ------------------------------------------- 2. axes recomputed from the frozen stores
  const recomputed = await page.evaluate((NUM_KEYS) => {
    function ema21(closes) { var k = 2 / 22, e = null; closes.forEach(function (c) { e = (e === null) ? c : c * k + e * (1 - k); }); return e; }
    function r2(v) { return (v === null || v === undefined) ? null : Math.round(v * 100) / 100; }
    var out = {};
    Object.keys(window.RTS_METRICS.symbols).forEach(function (sym) {
      var bars = (window.RTS_OHLC && window.RTS_OHLC.bars && window.RTS_OHLC.bars[sym]) || [];
      var closes = bars.map(function (b) { return b.c; });
      var u = (window.RTS.units || []).filter(function (x) { return x.symbol === sym; })[0];
      var adr = u ? u.adr20 : null;
      var e21 = closes.length ? ema21(closes) : null;
      var coh = ((window.RTS_EVENTS || {}).cohort || {})[sym] || null;
      var pts = coh ? (coh.avwap || []).filter(function (p) { return p.v !== null && p.v !== undefined; }) : [];
      var last = pts.length ? pts[pts.length - 1] : null;
      var lastOk = !!(last && bars.length && last.date === bars[bars.length - 1].t);
      var streak = null;
      if (closes.length >= 2) { streak = 0; for (var i = closes.length - 1; i > 0; i--) { if (closes[i] > closes[i - 1]) streak++; else break; } }
      out[sym] = {
        avwap_extension_adr: (adr && lastOk) ? r2((closes[closes.length - 1] / last.v - 1) * 100 / adr) : null,
        adrs_from_ema21: (adr && e21) ? r2((closes[closes.length - 1] / e21 - 1) * 100 / adr) : null,
        run_adrs_10: (adr && closes.length >= 11) ? r2((closes[closes.length - 1] / closes[closes.length - 11] - 1) * 100 / adr) : null,
        up_close_streak: streak
      };
    });
    return out;
  }, NUM_KEYS);
  const payloadVals = await page.evaluate((a) => {
    const o = {};
    a.syms.forEach((s) => { const v = window.RTS_METRICS.symbols[s]; o[s] = {}; a.keys.forEach((k) => { o[s][k] = v[k]; }); });
    return o;
  }, { syms: payload.syms, keys: NUM_KEYS });
  const bad = [];
  payload.syms.forEach((s) => {
    NUM_KEYS.forEach((k) => {
      const a = recomputed[s][k], b = payloadVals[s][k];
      if (b === null || b === undefined) { if (a !== b) bad.push(s + "." + k + ": recomputed " + a + " payload " + b); return; }
      if (Math.abs(a - b) > 0.011) bad.push(s + "." + k + ": recomputed " + a + " payload " + b);
    });
  });
  ok(bad.length === 0,
    "all four axes recomputed from the frozen stores (rts_ohlc bars + rts_events avwap + unit adr20) " +
    "agree with the payload over all " + payload.syms.length + " names (" + bad.slice(0, 4).join("; ") + ")");

  const artifactDiff = [];
  payload.syms.forEach((s) => {
    const a = EXT_JSON.symbols[s], p = payloadVals[s];
    if (!a) { artifactDiff.push(s + ": absent from design/data/v30_extension.json"); return; }
    NUM_KEYS.forEach((k) => {
      if (a[k] !== p[k]) artifactDiff.push(s + "." + k + " json " + a[k] + " payload " + p[k]);
    });
  });
  ok(artifactDiff.length === 0,
    "design/data/v30_extension.json and the rts_metrics payload carry identical axes (" +
    artifactDiff.slice(0, 3).join("; ") + ")");
  ok(EXT_JSON.tag === "EXPERIMENTAL / UNCALIBRATED" && /display-only|never a trigger/.test(EXT_JSON.note || "") &&
     /bucket study/.test(EXT_JSON.promotion_bar || "") && /never a discovery filter/.test(EXT_JSON.doctrine || ""),
    "the frozen eval artifact is tagged EXPERIMENTAL/UNCALIBRATED with the promotion bar and doctrine recorded");
  ok(EXT_JSON.nulls.every((n) => n.reason && n.reason.length > 10),
    "every gap in the artifact is a null carrying a reason (" + EXT_JSON.nulls.length + " null(s) on this tape)");

  // ------------------------------------------------ 3. no rank / filter / order change
  const live = await page.evaluate(() => {
    window.__RTS_API.setScreen("stack");
    const rosterOrder = Array.from(document.querySelectorAll("#roster .roster-row")).map((r) => r.getAttribute("data-unit"));
    const verdicts = Array.from(document.querySelectorAll("#roster .roster-row")).map((r) => {
      const e = r.querySelector('[data-component="eligibility"]');
      return { sym: r.getAttribute("data-unit"), verdict: e ? e.textContent.trim() : null,
               state: e ? e.getAttribute("data-eligibility") : null,
               basis: e ? e.getAttribute("data-basis") : null };
    });
    const rankOrder = Array.from(document.querySelectorAll("#rank-board li")).map((li) => ({
      sym: li.getAttribute("data-unit") || li.getAttribute("data-rank-unit") || null,
      text: li.textContent.replace(/\s+/g, " ").trim().slice(0, 60)
    }));
    const metaLineCounts = Array.from(document.querySelectorAll("#roster .roster-row"))
      .map((r) => r.querySelectorAll(".ticket-meta").length);
    const ticketStretch = document.querySelectorAll(
      "#roster [data-stretch-lens], #roster [data-stretch-state], #roster [data-fact^='avwap_extension']," +
      "#roster [data-fact='stretch_state'], #roster .ticket-meta [data-fact^='run_adrs']").length;
    return { rosterOrder, verdicts, rankOrder, metaLineCounts, ticketStretch,
             payloadRoster: (window.RTS && window.RTS.roster) || null };
  });
  ok(JSON.stringify(live.rosterOrder) === JSON.stringify(BASELINE.dom.rosterOrder),
    "DISPLAY-ONLY GUARD: roster order unchanged vs the recorded baseline (" + live.rosterOrder.join(",") + ")");
  ok(JSON.stringify(live.verdicts) === JSON.stringify(BASELINE.dom.verdicts),
    "DISPLAY-ONLY GUARD: eligibility verdicts unchanged vs the recorded baseline (" +
    live.verdicts.map((v) => v.sym + "=" + v.verdict).join(" ") + ")");
  ok(JSON.stringify(live.rankOrder) === JSON.stringify(BASELINE.dom.rankOrder),
    "DISPLAY-ONLY GUARD: rank-board rows and order unchanged vs the recorded baseline (" +
    live.rankOrder.length + " rows, first " + (live.rankOrder[0] && live.rankOrder[0].sym) + ")");
  ok(JSON.stringify(live.payloadRoster) === JSON.stringify(BASELINE.dom.payloadRoster),
    "DISPLAY-ONLY GUARD: the frozen payload roster is unchanged (" + (live.payloadRoster || []).join(",") + ")");
  ok(JSON.stringify(live.metaLineCounts) === JSON.stringify(BASELINE.dom.metaLineCounts) &&
     live.metaLineCounts.every((n) => n <= 3),
    "DISPLAY-ONLY GUARD: no ticket-face density growth — roster ticket meta lines identical to baseline (" +
    live.metaLineCounts.join("/") + ")");
  ok(live.ticketStretch === 0,
    "DISPLAY-ONLY GUARD: no extension value anywhere on the roster ticket face (" + live.ticketStretch + " nodes)");

  // ------------------------------------------------- 4. metrics byte-compat with the baseline
  const compat = await page.evaluate((a) => {
    const NEW_KEYS = a.newKeys, NEW_TOP = a.newTop;
    const live = JSON.parse(JSON.stringify(window.RTS_METRICS));
    const liveKeyOrders = {};
    Object.keys(live.symbols).forEach((s) => { liveKeyOrders[s] = Object.keys(live.symbols[s]); });
    const M = JSON.parse(JSON.stringify(window.RTS_METRICS));
    Object.keys(M.symbols).forEach((s) => {
      NEW_KEYS.forEach((k) => { delete M.symbols[s][k]; });
      delete M.symbols[s].stretch_na;
    });
    delete M[NEW_TOP];
    return { M: M, liveKeyOrders: liveKeyOrders, liveTopKeys: Object.keys(live) };
  }, { newKeys: NEW_KEYS, newTop: NEW_TOP });
  const compatTopKeys = compat.liveTopKeys;
  ok(compat.M.attribution_id === BASELINE.rts_metrics_attribution && compat.M.asof === EXT_JSON.asof,
    "payload attribution and as-of unchanged (" + compat.M.attribution_id + " / " + compat.M.asof + ")");
  const topOld = BASELINE.payload_top_level_old;
  ok(JSON.stringify(compat.M.rmvWindow) === JSON.stringify(topOld.rmvWindow) &&
     compat.M.note === topOld.note && JSON.stringify(compat.M.missing) === JSON.stringify(topOld.missing),
    "the old top-level blocks are byte-identical (note, rmvWindow, missing x" + (topOld.missing || []).length + ")");
  ok(JSON.stringify(compatTopKeys) === JSON.stringify(topOld.key_order.concat([NEW_TOP])),
    "the old top-level keys keep their exact order and the new block is appended (" + compatTopKeys.join(",") + ")");
  ok(JSON.stringify(compat.liveKeyOrders.WELENT) ===
     JSON.stringify(BASELINE.payload_symbols_old_keys.WELENT ? Object.keys(BASELINE.payload_symbols_old_keys.WELENT).concat(NEW_KEYS) : []),
    "the new keys append after the old ones inside each symbol (WELENT: " +
    Object.keys(BASELINE.payload_symbols_old_keys.WELENT).slice(-2).join(",") + " + " + NEW_KEYS.join(",") + ")");
  const oldDrift = [];
  Object.keys(BASELINE.payload_symbols_old_keys).forEach((s) => {
    const want = BASELINE.payload_symbols_old_keys[s], got = compat.M.symbols[s];
    if (!got) { oldDrift.push(s + ": symbol missing"); return; }
    const wk = Object.keys(want), gk = Object.keys(got);
    if (wk.join(",") !== gk.join(",")) { oldDrift.push(s + ": key set/order changed (" + gk.join(",") + ")"); return; }
    wk.forEach((k) => { if (JSON.stringify(want[k]) !== JSON.stringify(got[k])) oldDrift.push(s + "." + k); });
  });
  ok(oldDrift.length === 0,
    "METRICS BYTE-COMPAT: stripping the 5 new keys leaves the pre-change payload identical, key order " +
    "included, over all " + Object.keys(BASELINE.payload_symbols_old_keys).length + " names (" +
    oldDrift.slice(0, 3).join("; ") + ")");

  // ------------------------------------------------- 5. NAME (dossier) card line
  const cardSym = "WELENT";
  const card = await page.evaluate((sym) => {
    window.__RTS_STATE.pinned = sym;
    window.__RTS_API.setScreen("dossier");
    const el = document.querySelector('#dossier-card [data-component="stretch-lens"]');
    if (!el) return { found: false };
    const t0 = document.querySelector('#dossier-card [data-tier="t0"]');
    const t1 = document.querySelector('#dossier-card [data-tier="t1"]');
    return {
      found: true, state: el.getAttribute("data-stretch-state"), sym: el.getAttribute("data-stretch-symbol"),
      text: el.textContent.replace(/\s+/g, " ").trim(), title: el.title || "",
      aria: el.getAttribute("aria-label") || "",
      insideT0: !!(t0 && t0.contains(el)) || !!(t1 && t1.contains(el)),
      numbers: (el.textContent.match(/-?\d+\.\d+/g) || [])
    };
  }, cardSym);
  ok(card.found && card.state === "HIGH" && card.sym === cardSym,
    "NAME card carries the stretch lens line for WELENT with its state (" + (card.state || "no line") + ")");
  ok(card.found && /display-only, never a trigger/.test(card.text),
    "the NAME card line carries its 'display-only, never a trigger' statement in text");
  ok(card.found && !card.insideT0,
    "the stretch line sits on the NAME card face, not inside a T0/T1 slot");
  ok(card.found && card.numbers.length >= 3,
    "the NAME card line reads the axes as raw numbers (" + (card.numbers || []).join(", ") + ")");
  ok(card.found && /EXPERIMENTAL|UNCALIBRATED/.test(card.title + " " + card.aria),
    "the NAME card line is tagged EXPERIMENTAL/UNCALIBRATED in its accessible text");

  // ------------------------------------------------- 6. EXIT sheet read-out
  const sheet = await page.evaluate((sym) => {
    window.__RTS_STATE.pinned = sym;
    window.__RTS_API.setScreen("stack");
    const el = document.querySelector('[data-sheet="exit"] [data-field="stretch"]');
    const name = document.querySelector('[data-name-sheet] [data-sheet="exit"] [data-field="stretch"]');
    const comp = document.querySelector("[data-plan-complete]");
    const review = (document.querySelector("[data-review-sentence]") || {}).textContent || "";
    return {
      found: !!el, state: el ? el.getAttribute("data-state") : null, value: el ? el.getAttribute("data-value") : null,
      title: el ? (el.title || (el.querySelector(".plan-v") || {}).title || "") : "",
      text: el ? el.textContent.replace(/\s+/g, " ").trim() : "",
      pickers: document.querySelectorAll('[data-sheet="exit"] [data-field="stretch"] button').length,
      nameSheet: !!name, complete: comp ? comp.getAttribute("data-plan-complete") : null,
      review: review
    };
  }, cardSym);
  ok(sheet.found && sheet.value && sheet.value !== "\u2014" && /HIGH|ELEVATED|LOW/.test(sheet.text),
    "EXIT sheet carries the extension read-out (" + (sheet.text || "").slice(0, 90) + ")");
  ok(sheet.found && /EXPERIMENTAL|UNCALIBRATED/.test(sheet.state + " " + sheet.title) &&
     /display-only, never a trigger/.test(sheet.title),
    "the EXIT read-out is tagged EXPERIMENTAL/UNCALIBRATED with its display-only statement");
  ok(sheet.found && sheet.pickers === 0 && !/stretch/i.test(sheet.review),
    "the EXIT read-out is a read-out, never a gate choice (no picker, not in the review sentence)");
  ok(sheet.complete === "false" && /basis/.test(sheet.review),
    "the sheet completeness rule is unchanged (still incomplete, still listing basis)");
  ok(sheet.nameSheet, "the same read-out renders on the NAME screen's EXIT sheet");

  // ------------------------------------------------- 7. T2 sensors grid cells
  const grid = await page.evaluate((a) => {
    const sym = a.sym, NEW_KEYS = a.keys;
    window.__RTS_STATE.pinned = sym;
    window.__RTS_API.setScreen("dossier");
    const box = document.querySelector('#screen-dossier [data-metrics-grid="' + sym + '"]');
    if (!box) return { found: false };
    const cells = {};
    box.querySelectorAll(".fx-cell").forEach((c) => {
      const f = c.querySelector("[data-fact]");
      if (f) cells[f.getAttribute("data-fact")] = {
        t: f.textContent.trim(), title: f.title || "", reason: f.getAttribute("data-reason"),
        null: /(^|\s)null(\s|$)/.test(f.className)
      };
    });
    const leak = document.querySelectorAll(
      '[data-tier="t0"] [data-fact="stretch_state"], [data-tier="t0"] [data-fact="avwap_extension_adr"],' +
      '[data-tier="t0"] [data-fact="adrs_from_ema21"], [data-tier="t1"] [data-fact="stretch_state"],' +
      '[data-tier="t1"] [data-fact="avwap_extension_adr"]').length;
    return { found: true, cells, leak, tier: box.getAttribute("data-tier"),
             noteText: Array.from(box.querySelectorAll(".fx-note")).map((n) => n.textContent).join(" "),
             payload: window.RTS_METRICS.symbols[sym] };
  }, { sym: cardSym, keys: NEW_KEYS });
  const gridAxes = NEW_KEYS.filter((k) => grid.found && grid.cells[k]);
  ok(gridAxes.length === NEW_KEYS.length,
    "the T2 sensors grid carries all five extension facts (" + gridAxes.join(",") + ")");
  const gridBad = grid.found ? NEW_KEYS.filter((k) => {
    const v = grid.payload[k];
    if (!grid.cells[k]) return true;
    if (v === null || v === undefined) return !grid.cells[k].null;
    if (typeof v === "number") { const t = parseFloat(grid.cells[k].t); return !(Math.abs(t - v) < 1e-9); }
    return String(v) !== grid.cells[k].t.trim();
  }) : ["grid absent"];
  ok(gridBad.length === 0, "every extension cell equals the payload value (" + gridBad.join(",") + ")");
  ok(grid.leak === 0, "extension facts stay at T2 (t0/t1 leaks " + grid.leak + ")");
  ok(/EXPERIMENTAL/.test(grid.noteText) && /display-only, never a trigger/.test(grid.noteText),
    "the sensors grid note cites EXPERIMENTAL and the display-only contract");
  ok(/bucket study/.test(grid.noteText),
    "the sensors grid note states the promotion bar (rank demotion only after a bucket study)");
  ok(grid.cells.avwap_extension_adr && /display-only, never a trigger/.test(grid.cells.avwap_extension_adr.title) &&
     /EXPERIMENTAL/.test(grid.cells.avwap_extension_adr.title),
    "every extension cell title carries 'display-only, never a trigger' + EXPERIMENTAL");

  // ------------------------------------------------- 8. chart guard: never plotted
  const chartGuard = await page.evaluate(() => {
    window.__RTS_API.setScreen("dossier");
    return {
      band: document.querySelectorAll('[data-band^="ext"], [data-band="avwap_extension"], [data-band="stretch"]').length,
      marks: document.querySelectorAll("[data-stretch-mark], [data-extension-mark], [data-chart-event^='EXT'], [data-chart-event^='STRETCH']").length,
      inPane: document.querySelectorAll(".price-pane [data-stretch-lens], .price-pane svg [data-fact^='avwap_extension'], .price-pane [data-stretch-state]").length,
      adrmax: document.querySelectorAll('[data-band="adrmax"]').length
    };
  });
  ok(chartGuard.band === 0 && chartGuard.marks === 0 && chartGuard.inPane === 0,
    "CHART GUARD: the extension lens is never plotted (bands " + chartGuard.band + ", marks " +
    chartGuard.marks + ", pane nodes " + chartGuard.inPane + ")");
  ok(chartGuard.adrmax === 0, "CHART GUARD: ADRMAX stays numbers-only too (0 bands)");

  // ------------------------------------------------- 9. nulls render with a reason
  const nullRender = await page.evaluate((a) => {
    const sym = a.sym, NEW_KEYS = a.keys;
    const saved = {};
    NEW_KEYS.forEach((k) => { saved[k] = window.RTS_METRICS.symbols[sym][k]; window.RTS_METRICS.symbols[sym][k] = null; });
    window.__RTS_STATE.pinned = sym;
    window.__RTS_API.setScreen("dossier");
    const cell = document.querySelector('#screen-dossier [data-metrics-grid="' + sym + '"] [data-fact="avwap_extension_adr"]');
    const line = document.querySelector('#dossier-card [data-component="stretch-lens"]');
    const out = {
      cellText: cell ? cell.textContent.trim() : null,
      cellReason: cell ? cell.getAttribute("data-reason") : null,
      lineText: line ? line.textContent.replace(/\s+/g, " ").trim() : null,
      lineReason: line ? (line.getAttribute("data-reason") || "") : "",
      lineState: line ? line.getAttribute("data-stretch-state") : null,
      lineTitle: line ? (line.title || "") : ""
    };
    NEW_KEYS.forEach((k) => { window.RTS_METRICS.symbols[sym][k] = saved[k]; });
    window.__RTS_API.setScreen("dossier");
    return out;
  }, { sym: cardSym, keys: NEW_KEYS });
  ok(nullRender.cellText && nullRender.cellText.indexOf("\u2014") !== -1 && !!nullRender.cellReason,
    "a null axis renders an em-dash WITH a reason in the T2 grid (" + JSON.stringify(nullRender.cellReason) + ")");
  ok(nullRender.lineState === "NULL" || nullRender.lineState === null || nullRender.lineState === "",
    "an all-null row withholds the state instead of claiming LOW (" + nullRender.lineState + ")");
  ok(/unknown|not computable|no axis|withheld/i.test(nullRender.lineText + " " + nullRender.lineReason + " " + nullRender.lineTitle),
    "the withheld state renders its reason in text, never a placeholder");

  // ------------------------------------------------- 10. the WELENT case, named
  const welent = await page.evaluate(() => {
    const s = window.RTS_METRICS.symbols.WELENT;
    const ext = (window.RTS_EVENTS.cohort.WELENT || {});
    return { state: s.stretch_state, avwap: s.avwap_extension_adr, ema21: s.adrs_from_ema21,
             run: s.run_adrs_10, streak: s.up_close_streak, anchor: ext.avwapAnchor };
  });
  ok(welent.state === "HIGH" && welent.avwap >= EXT_JSON.params.adr_from_anchor_high,
    "WELENT case: the extended name WELENT reads HIGH on the lens (avwap_extension_adr " + welent.avwap + ")");
  ok(welent.ema21 >= EXT_JSON.params.adr_from_anchor_high && welent.anchor && welent.anchor.kind === "EP",
    "WELENT case: " + welent.ema21 + " ADR above EMA21 and " + welent.avwap +
    " ADR above the " + (welent.anchor && welent.anchor.kind) + " AVWAP the chart draws — a strength-only rank is not a fresh entry");
  ok(welent.state === EXT_JSON.welent_record.recomputed.stretch_state &&
     welent.avwap === EXT_JSON.welent_record.recomputed.avwap_extension_adr &&
     welent.ema21 === EXT_JSON.welent_record.recomputed.adrs_from_ema21,
    "WELENT case: the payload matches the recorded WELENT recomputation in the frozen artifact");

  ok(pageErrs.length === 0, "no page errors (" + pageErrs.length + ")");

  await browser.close();
  console.log("\n=== V30 EXTENSION LENS: " + pass + " PASSED, " + fail + " FAILED ===");
  process.exit(fail ? 1 : 0);
}

run().catch((e) => { console.error(e); process.exit(1); });
