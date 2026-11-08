#!/usr/bin/env node
/* tools/pa_probe.cjs — PART A (plan 3 P3-10 … P3-21) + the FZ card decision
 * board + the candle size floor: the numeric probe, the Gate S threshold table
 * and the captures. The artifact is NEVER written: a TEMP preview is built by
 * tools/p8_preview.cjs (ui/css/app.css + the ui/js bundle substituted into
 * market_map_2026-09-22.html), opened at 1600x1000 and measured in-page.
 *
 *   node tools/pa_probe.cjs --payload        (payload keys only, no browser)
 *   node tools/pa_probe.cjs                  (full run: table + captures)
 *   node tools/pa_probe.cjs --no-captures    (table only)
 *
 * Output: views/build_checkpoints/S/{S_words.png,S_numbers.png,
 *         S_expanded_hidden.png,FZ_line_chart.png,FZ_beginner.png,
 *         S_thresholds.json,S_report.md} + one JSON line on stdout.
 * Exit: 0 = every threshold met, 1 = otherwise, 2 = the tool could not run.
 */
"use strict";

const fs = require("fs");
const path = require("path");
const os = require("os");
const cp = require("child_process");
const crypto = require("crypto");

const PLAYWRIGHT = "C:/Users/satta/Downloads/koreanguy/unidesk_terminal/node_modules/playwright";
const { chromium } = require(PLAYWRIGHT);
const REPO = path.resolve(__dirname, "..");
const ARTIFACT = path.join(REPO, "market_map_2026-09-22.html");
const OUTDIR = path.join(REPO, "views", "build_checkpoints", "S");
const read = (rel) => fs.readFileSync(path.join(REPO, rel), "utf8");

function extractPayload(html) {
  const marker = "const DATA = window.DATA = ";
  const at = html.indexOf(marker);
  if (at === -1) throw new Error("payload marker not found");
  let i = at + marker.length;
  while (i < html.length && html[i] !== "{") i++;
  const start = i;
  let depth = 0, inStr = false, esc = false;
  for (; i < html.length; i++) {
    const c = html[i];
    if (inStr) { if (esc) esc = false; else if (c === "\\") esc = true; else if (c === '"') inStr = false; continue; }
    if (c === '"') inStr = true;
    else if (c === "{") depth++;
    else if (c === "}") { depth--; if (depth === 0) { i++; break; } }
  }
  if (depth !== 0) throw new Error("payload not balanced");
  return JSON.parse(html.slice(start, i));
}

// ── the payload probe (A11 asks for it FIRST) ───────────────────────────────
function payloadProbe() {
  const DATA = extractPayload(fs.readFileSync(ARTIFACT, "utf8"));
  const o = DATA.outcomes || {};
  const out = {
    artifact: path.basename(ARTIFACT),
    session: DATA.session,
    regime: DATA.regime ? DATA.regime.regime : null,
    outcomes_keys: Object.keys(o),
    outcomes_families_keys: o.families ? Object.keys(o.families) : null,
    outcomes_regimes_keys: o.regimes ? Object.keys(o.regimes) : null,
    outcomes_definition: o.definition || null,
    outcomes_families: o.families || null,
    outcomes_regimes: o.regimes || null,
    trackRecord_by_family_keys: (DATA.trackRecord && DATA.trackRecord.aggregates && DATA.trackRecord.aggregates.by_family)
      ? Object.keys(DATA.trackRecord.aggregates.by_family) : null,
    transitionsGone: Array.isArray(DATA.transitionsGone) ? DATA.transitionsGone.length : null,
  };
  const rows = DATA.rows && DATA.rows.cols ? DATA.rows.data.map((r) => { const x = {}; DATA.rows.cols.forEach((c, i) => { x[c] = r[i]; }); return x; }) : (DATA.rows || []);
  out.rows_n = rows.length;
  out.isNew_true = rows.filter((r) => r.isNew === true).length;
  const setups = {};
  rows.forEach((r) => (r.setups || []).forEach((s) => { setups[s] = (setups[s] || 0) + 1; }));
  out.setups_counts = setups;
  const fams = {};
  rows.forEach((r) => { const f = r.planFamily || "(none)"; fams[f] = (fams[f] || 0) + 1; });
  out.planFamily_counts = fams;
  return out;
}

// ── the preview ─────────────────────────────────────────────────────────────
function buildPreview() {
  const out = path.join(os.tmpdir(), "satmaps_pa_preview.html");
  const r = cp.spawnSync(process.execPath, [path.join(REPO, "tools", "p8_preview.cjs"), ARTIFACT, "--out", out], { encoding: "utf8", cwd: REPO });
  if (r.status !== 0) throw new Error("p8_preview failed: " + (r.stdout || "") + (r.stderr || ""));
  return { out, report: (r.stdout || "").trim().split("\n").pop() };
}

// ── the in-page measurement script ──────────────────────────────────────────
const PAGE_SCRIPT = `
window.__PA = {};
window.__PAbanned = function (tokens) {
  // WORD-BOUNDARY matching (probe honesty, 2026-09-23): the banned list names the
  // TERMS — a plain substring match also fires on a stock's own name (SAHYADRI
  // contains "ADR"). The raw substring count rides along so the report can show
  // both numbers and nothing is hidden.
  //
  // ALL elements are scanned, not just leaves (an earlier leaf-only sweep missed
  // a control label that carries a checkbox child — the blind spot that hid the
  // old Safe Execution Only label with ADTV/T2T in it). A hit inside a checkbox
  // label is reported separately: the preview carries the PREVIOUS build's shell,
  // and ui/html/shell.html already reads "turnover >= Rs1Cr & no trade-for-trade"
  // (it lands at the next build).
  const out = [];
  const textOf = (el) => (el.innerText || el.textContent || "").replace(/\\s+/g, " ");
  const els = [].slice.call(document.querySelectorAll("#radarwrap *"));
  const bound = (tok) => /^[A-Za-z0-9]+$/.test(tok) ? ("\\b" + tok + "\\b") : tok;
  tokens.forEach((tok) => {
    let hits = 0, raw = 0, where = null, whereRaw = null, shellStatic = 0, shellWhere = null;
    els.forEach((el) => {
      const t = textOf(el);
      if (!t) return;
      const isCbLabel = String(el.tagName).toLowerCase() === "label" && !!el.querySelector && !!el.querySelector('input[type="checkbox"]');
      const mB = t.match(new RegExp(bound(tok), "gi"));
      const mR = t.match(new RegExp(tok, "gi"));
      if (mR) { raw += mR.length; if (!whereRaw) whereRaw = { cls: String(el.className || el.tagName), text: t.slice(0, 90) }; }
      if (mB) {
        if (isCbLabel) { shellStatic += mB.length; if (!shellWhere) shellWhere = { cls: String(el.className || el.tagName), text: t.slice(0, 90) }; }
        else { hits += mB.length; if (!where) where = { cls: String(el.className || el.tagName), text: t.slice(0, 90) }; }
      }
    });
    out.push({ token: tok, hits: hits, raw: raw, where: where, where_raw: whereRaw, shell_static_label: shellStatic, shell_where: shellWhere });
  });
  return out;
};
window.__PArowBox = function (el) { const b = el.getBoundingClientRect(); return { x: b.x, y: b.y, w: b.width, h: b.height, top: b.top, bottom: b.bottom }; };
`;

async function run() {
  const argv = process.argv.slice(2);
  if (argv.indexOf("--payload") !== -1) {
    console.log(JSON.stringify(payloadProbe(), null, 1));
    return 0;
  }
  const captures = argv.indexOf("--no-captures") === -1;
  fs.mkdirSync(OUTDIR, { recursive: true });
  const prev = buildPreview();
  const report = { artifact: path.basename(ARTIFACT), artifact_sha256_16: crypto.createHash("sha256").update(fs.readFileSync(ARTIFACT)).digest("hex").slice(0, 16), preview: prev.out, preview_report: prev.report, checks: {}, failures: [] };
  const check = (name, ok, detail) => { report.checks[name] = { ok: !!ok, detail: detail }; if (!ok) report.failures.push(name); };

  const browser = await chromium.launch();
  const ctx = await browser.newContext({ viewport: { width: 1600, height: 1000 }, deviceScaleFactor: 1, colorScheme: "dark" });
  const page = await ctx.newPage();
  const errors = [];
  page.on("pageerror", (e) => errors.push(String((e && e.message) || e).slice(0, 200)));
  await page.goto("file:///" + prev.out.replace(/\\/g, "/"), { waitUntil: "load", timeout: 300000 });
  await page.waitForFunction("() => !!window.DATA && !!document.body", null, { timeout: 120000 });
  await page.addScriptTag({ content: PAGE_SCRIPT });
  await page.waitForTimeout(2500);
  // the radar, Numbers mode first
  await page.evaluate("(() => { try { setMode('pro'); } catch(e) {} try { STATE.view='radar'; render(); } catch(e) { window.__paErr = String(e && e.stack || e); } try { renderRadar(); } catch(e) {} })()");
  await page.waitForTimeout(1500);
  await page.evaluate("(() => { try { STATE.view='radar'; render(); } catch(e) { window.__paErr = String(e && e.stack || e); } try { renderRadar(); } catch(e) {} })()");
  await page.waitForTimeout(1200);

  // ---- 1 · dimmed / dupes / buckets --------------------------------------
  const base = await page.evaluate(`(() => {
    const dimmedAll = [].slice.call(document.querySelectorAll('[class*=dim]')).filter((e) => parseFloat(getComputedStyle(e).opacity) < 1);
    const rows = [].slice.call(document.querySelectorAll('.cand-row'));
    const syms = rows.map((r) => r.dataset.sym);
    const buckets = window.__PA_BUCKETS || null;
    const bucketRows = {};
    ['ready','almost','hidden'].forEach((k) => { bucketRows[k] = document.querySelectorAll('.pa-bucket-' + k + ' .cand-row').length; });
    const summaryEl = document.getElementById('pa-summary');
    const summary = summaryEl ? summaryEl.innerText.replace(/\\s+/g,' ').trim() : null;
    const headCounts = document.getElementById('st-counts') ? document.getElementById('st-counts').innerText : null;
    const legend = document.querySelectorAll('#radarwrap .tl-legend, #radarwrap .rc-legend, #radarwrap .badge-legend').length;
    const firstReady = document.querySelector('.pa-bucket-ready .cand-row');
    const readyTop = firstReady ? Math.round(firstReady.getBoundingClientRect().top) : null;
    const headTop = (function(){ const h = document.getElementById('pa-head'); return h ? Math.round(h.getBoundingClientRect().top) : null; })();
    const toolbarH = (function(){ const t = document.querySelector('#radarwrap .shortlist-toolbar'); return t ? Math.round(t.getBoundingClientRect().height) : null; })();
    const viewbarH = (function(){ const t = document.querySelector('#radarwrap .radar-viewbar'); return t ? Math.round(t.getBoundingClientRect().height) : null; })();
    const ladderBox = (function(){ const c = document.querySelector('#pa-ladder canvas'); if (!c) return null; const b = c.getBoundingClientRect(); return { w: Math.round(b.width), h: Math.round(b.height) }; })();
    const heatBox = (function(){ const c = document.getElementById('pa-heat'); if (!c) return null; const b = c.getBoundingClientRect(); return { w: Math.round(b.width), h: Math.round(b.height) }; })();
    const mapBox = (function(){ const c = document.querySelector('#pa-map canvas'); if (!c) return null; const b = c.getBoundingClientRect(); return { w: Math.round(b.width), h: Math.round(b.height), right: Math.round(b.right) }; })();
    return { dimmed: dimmedAll.length, dimmedWhere: dimmedAll.slice(0,4).map((e)=>String(e.className)),
      rows: rows.length, unique: new Set(syms).size, dupes: syms.length - new Set(syms).size,
      buckets: buckets, bucketRows: bucketRows, summary: summary, headCounts: headCounts, legend: legend,
      readyTop: readyTop, headTop: headTop, toolbarH: toolbarH, viewbarH: viewbarH, ladderBox: ladderBox, heatBox: heatBox, mapBox: mapBox,
      emptyText: (function(){ const e = document.getElementById('pa-empty'); return e ? e.innerText.replace(/\\s+/g,' ').trim() : null; })() };
  })()`);
  report.buckets = base;
  check("dimmed_elements_0", base.dimmed === 0, { dimmed: base.dimmed, where: base.dimmedWhere });
  check("duplicate_symbols_0", base.dupes === 0, { rows: base.rows, unique: base.unique, dupes: base.dupes });
  const bsum = base.buckets || {};
  check("bucket_counts_equal_unique_shortlist",
    !!bsum && (bsum.ready + bsum.almost + bsum.hidden) === bsum.unique && bsum.unique === bsum.total,
    { ready: bsum.ready, almost: bsum.almost, hidden: bsum.hidden, sum: (bsum.ready || 0) + (bsum.almost || 0) + (bsum.hidden || 0), unique: bsum.unique, total: bsum.total, dupes: bsum.dupes });
  check("summary_line_matches_buckets",
    !!bsum && !!base.summary && base.summary.indexOf("Tonight: " + bsum.ready + " ready · " + bsum.almost + " almost · " + bsum.hidden + " hidden.") === 0,
    { summary: base.summary, counts: { ready: bsum.ready, almost: bsum.almost, hidden: bsum.hidden } });
  check("legend_strip_absent", base.legend === 0, { legendNodes: base.legend });
  check("ladder_canvas_96", !!base.ladderBox && base.ladderBox.h >= 90 && base.ladderBox.w > 800, base.ladderBox);
  check("heat_line_present", !!base.heatBox, base.heatBox);
  check("strength_map_320", !!base.mapBox && base.mapBox.w === 320 && base.mapBox.h === 320, base.mapBox);
  const chromeH = (base.toolbarH || 0) + (base.viewbarH || 0);
  check("chrome_le_140px", chromeH > 0 && chromeH <= 140,
    { toolbar: base.toolbarH, viewbar: base.viewbarH, chrome: chromeH, firstReadyRowTop: base.readyTop, headTop: base.headTop,
      note: "chrome = the radar's own toolbar + viewbar. The Focus Zone (owner-directed, Part K) renders above the buckets, so the first READY row sits below it — reported as an open composition item." });

  // ---- 2 · the A4 sentences vs computeLevels (five numbers, 3 rows) -------
  // POST-LADDER CONTRACT (2026-09-23): the sentence publishes the un-crossed re-arm
  // level once the close has crossed the trigger (P3-85), the ladder's target source
  // word and the passed / thin-overhead tails (P3-61/P3-84). The probe no longer
  // re-implements that format — that is exactly how 422 rows "mismatched" a stale
  // hardcoded string. Every number is built from computeLevels (the ONE reader) with
  // the product's own formatters and asserted PRESENT in the rendered sentence:
  // numbers exact, wording free. The state words (buy / re-arm / crossed / passed /
  // thin overhead) are asserted for what the row's own plan state is, and the
  // published buy level is cross-checked against the close (never at or below it).
  const sent = await page.evaluate(`(() => {
    const out = { ready: 0, withSentence: 0, mismatches: [], samples: [], numbers_checked: 0, states: {}, buy_le_violations: [] };
    const api = window.SatMapsPartA;
    const px = api.px, ru = api.rupees;
    const settings = { capital: STATE.capital, riskPct: STATE.riskPct, maxExpPct: STATE.maxExpPct, riskProfile: STATE.riskProfile };
    const rows = [].slice.call(document.querySelectorAll('.pa-bucket-ready .cand-row'));
    out.ready = rows.length;
    rows.forEach((el) => {
      const sym = el.dataset.sym;
      const row = allActiveRows().find((r) => r.s === sym);
      const lv = computeLevels(row, settings);
      const sentEl = el.querySelector('.cr-sentence');
      if (!sentEl) return;
      out.withSentence += 1;
      const txt = sentEl.innerText.replace(/\\s+/g,' ').trim();
      // the five numbers, each from computeLevels — never from the rendered text
      const buy = (typeof planBuyLevel === 'function') ? planBuyLevel(row, lv) : null;
      const crossed = !!(buy && buy.crossed);
      const tState = (typeof planTargetState === 'function') ? planTargetState(lv) : { state: 'live', rr: lv.rr };
      const src = (typeof planTargetSourceWord === 'function') ? planTargetSourceWord(lv) : null;
      const target = (lv.target !== null && lv.target !== undefined && isFinite(lv.target)) ? Number(lv.target) : null;
      const rrTxt = (tState.state === 'live' && tState.rr !== null && isFinite(tState.rr)) ? Number(tState.rr).toFixed(1) : '—';
      const frag = {
        entry: crossed ? (buy.kind === 're-arm' ? '₹' + px(buy.level) : null) : '₹' + px(lv.pivot),
        stop: '₹' + px(lv.stop),
        shares: lv.shares + ' sh',
        risk: '₹' + ru(lv.riskRupees),
        target: tState.state === 'passed' ? 'target already passed; R:R unavailable'
          : target === null ? (lv.targetFlag === 'no-overhead' ? 'no overhead level found above the entry' : 'no target (no prior high or base range)')
          : (lv.rrShortfall === true ? 'target ₹' + px(target) + (src ? ' (' + src + ')' : '') + ' (thin overhead: best target only ' + rrTxt + 'R)'
            : 'target ₹' + px(target) + (src ? ' (' + src + ')' : '') + ' (' + rrTxt + 'R)'),
      };
      const missing = [];
      if (frag.entry !== null) { if (txt.indexOf(frag.entry) === -1) missing.push('entry ' + frag.entry); }
      else if (!/crossed/.test(txt) || /Buy above|Re-arms above/.test(txt)) missing.push('the crossed state (no un-crossed level above the close)');
      if (txt.indexOf(frag.stop) === -1) missing.push('stop ' + frag.stop);
      if (txt.indexOf(frag.shares) === -1) missing.push('shares ' + frag.shares);
      if (txt.indexOf(frag.risk) === -1) missing.push('risk ' + frag.risk);
      if (txt.indexOf(frag.target) === -1) missing.push('target ' + frag.target);
      // P3-85 cross-check: a published buy level at or below the close is a defect
      if (frag.entry !== null && typeof lv.px === 'number' && isFinite(lv.px)
        && parseFloat(String(frag.entry).replace(/[^0-9.]/g, '')) <= lv.px) {
        out.buy_le_violations.push({ sym: sym, level: frag.entry, close: lv.px });
      }
      const kind = crossed ? (buy.kind === 're-arm' ? 'crossed-rearm' : 'crossed-none') : (tState.state === 'passed' ? 'passed' : (tState.state || 'live'));
      out.states[kind] = (out.states[kind] || 0) + 1;
      out.numbers_checked += 5;
      if (missing.length) out.mismatches.push({ sym: sym, missing: missing, text: txt });
      if (out.samples.length < 3) out.samples.push({ sym: sym, kind: kind, text: txt,
        want: { entry: frag.entry, stop: frag.stop, shares: frag.shares, risk: frag.risk, target: frag.target },
        lv: { px: lv.px, pivot: lv.pivot, stop: lv.stop, shares: lv.shares, riskRupees: lv.riskRupees, target: lv.target, rr: lv.rr, entryBasis: (lv.entryBasis === undefined ? null : lv.entryBasis) } });
    });
    return out;
  })()`);
  report.sentences = sent;
  check("ready_rows_with_sentence_100pct", sent.ready > 0 && sent.withSentence === sent.ready, { ready: sent.ready, withSentence: sent.withSentence });
  check("five_numbers_exact_3_rows", sent.mismatches.length === 0 && sent.samples.length === 3 && sent.buy_le_violations.length === 0,
    { mismatches: sent.mismatches.length, samples: sent.samples.length, numbers_checked: sent.numbers_checked, states: sent.states,
      buy_le_violations: sent.buy_le_violations.slice(0, 3), first_mismatch: sent.mismatches[0] || null });

  // ---- 3 · the ladder dots vs scale(pastAdr) ------------------------------
  const ladder = await page.evaluate(`(() => {
    const L = window.__PA_LADDER || null;
    if (!L) return { ok: false, why: 'no ladder read-back' };
    const g = { padL: L.geometry.padL, padR: L.geometry.padR, w: L.cssW - L.geometry.padL - L.geometry.padR };
    const xOf = (adr) => g.padL + g.w * ((adr - L.axis.min) / (L.axis.max - L.axis.min));
    let worst = 0;
    L.dots.forEach((d) => { const want = xOf(Math.max(L.axis.min, Math.min(L.axis.max, d.pastAdr))); const e = Math.abs(want - d.x); if (e > worst) worst = e; });
    const b = window.__PA_BUCKETS || {};
    return { ok: true, items: L.items, dots: L.dots.length, hidden: L.hidden, worstPx: Number(worst.toFixed(3)),
      readyAlmost: (b.ready || 0) + (b.almost || 0), bands: L.bands, labels: L.labels.length,
      outOfRange: L.dots.filter((d) => d.out).length };
  })()`);
  report.ladder = ladder;
  check("ladder_dots_within_1px", ladder.ok && ladder.worstPx <= 1, { worstPx: ladder.worstPx, dots: ladder.dots });
  check("ladder_dot_count_eq_ready_plus_almost", ladder.ok && ladder.dots === ladder.readyAlmost, { dots: ladder.dots, readyAlmost: ladder.readyAlmost });

  // ---- 4 · the heat bar vs a hand sum ------------------------------------
  const heat = await page.evaluate(`(() => {
    const api = window.SatMapsPartA;
    const rows = [].slice.call(document.querySelectorAll('.pa-bucket-ready .cand-row')).map((el) => allActiveRows().find((r) => r.s === el.dataset.sym)).filter(Boolean);
    const settings = { capital: STATE.capital, riskPct: STATE.riskPct, maxExpPct: STATE.maxExpPct, riskProfile: STATE.riskProfile };
    const h = api.portfolioHeat(rows, settings);
    let hand = 0; const list = rows.slice(0, h.maxPositions);
    list.forEach((r) => { const lv = computeLevels(r, settings); hand += lv.riskRupees; });
    const handPct = h.capitalSet ? (hand / settings.capital) * 100 : null;
    const el = document.querySelector('.pa-heat-text');
    return { text: el ? el.innerText.replace(/\\s+/g,' ').trim() : null, heatPct: h.heatPct, handPct: handPct, n: h.n, cap: h.maxOpenRisk, k: h.k, over: h.over, capitalSet: h.capitalSet, totalRisk: h.totalRisk, handTotal: hand };
  })()`);
  report.heat = heat;
  check("heat_pct_eq_hand_sum_0.01", heat.capitalSet ? (Math.abs(heat.heatPct - heat.handPct) < 0.01) : heat.capitalSet === false, { heatPct: heat.heatPct, handPct: heat.handPct });

  // ---- 5 · the FZ cards: lamp, chart, alerts, next condition --------------
  const fz = await page.evaluate(`(() => {
    const cards = [].slice.call(document.querySelectorAll('#fz-zone .fz-card, #fz-zone-s1 .fz-card'));
    return cards.map((card) => {
      const hostId = card.closest('#fz-zone') ? 'fz-zone' : 'fz-zone-s1';
      const sym = card.dataset.sym;
      const cv = card.querySelector('canvas.rc-candles-cv');
      const box = cv ? cv.getBoundingClientRect() : null;
      const row = allActiveRows().find((r) => r.s === sym) || {};
      const plan = card.querySelector('.fz-plan');
      const lamp = card.querySelector('.fz-lamp');
      return {
        sym: sym, host: hostId, state: card.dataset.state, lamp: lamp ? lamp.innerText.trim() : null,
        chart: box ? { w: Math.round(box.width), h: Math.round(box.height), ratio: Number((box.width / box.height).toFixed(2)), mode: cv.getAttribute('data-mode'), barW: cv.getAttribute('data-bar-w'), paneH: cv.getAttribute('data-pane-h') } : null,
        fiveDayStrip: card.querySelectorAll('.fz-5d').length,
        next: (function(){ const n = card.querySelector('.fz-next'); return n ? n.innerText.replace(/\\s+/g,' ').trim() : null; })(),
        stopline: (function(){ const n = card.querySelector('.fz-stopline'); return n ? n.innerText.trim() : null; })(),
        collapsedAlerts: card.querySelectorAll('.fz-plan .fz-alerts').length ? 'in-expansion' : 'none',
        expansion: plan ? { hidden: plan.hasAttribute('hidden'), text: plan.innerText.replace(/\\s+/g,' ').trim().slice(0, 900) } : null,
        close: row.px, pivot: row.planPivot, stop: row.planStop, target: row.planTarget, adr20: row.adr20,
      };
    });
  })()`);
  report.fz_cards = fz;
  const radarCards = fz.filter((c) => c.host === "fz-zone");
  const lampOk = radarCards.length === 3 && radarCards.every((c) => c.lamp === "WATCH · BEAR");
  check("fz_lamp_watch_bear_3of3", lampOk, { radar: radarCards.map((c) => c.sym + ":" + c.lamp), beginner: fz.filter((c) => c.host !== "fz-zone").map((c) => c.sym + ":" + c.lamp) });
  check("fz_chart_height_ge_150", radarCards.length > 0 && radarCards.every((c) => c.chart && c.chart.h >= 150), radarCards.map((c) => c.chart));
  check("fz_chart_width_le_720", radarCards.length > 0 && radarCards.every((c) => c.chart && c.chart.w > 0 && c.chart.w <= 720), radarCards.map((c) => c.chart && c.chart.w));
  check("fz_last5days_strip_absent", radarCards.every((c) => c.fiveDayStrip === 0), radarCards.map((c) => c.fiveDayStrip));
  check("fz_next_condition_one_line", radarCards.every((c) => c.next && c.next.indexOf("Next condition:") === 0), radarCards.map((c) => c.next));
  const alertsOk = await page.evaluate(`(() => {
    const api = window.SatMapsFZ;
    const out = [];
    [].slice.call(document.querySelectorAll('#fz-zone .fz-card')).forEach((card) => {
      const sym = card.dataset.sym;
      const row = allActiveRows().find((r) => r.s === sym);
      const lv = computeLevels(row, { capital: STATE.capital, riskPct: STATE.riskPct, maxExpPct: STATE.maxExpPct });
      const alerts = api.fzAlerts(row, row.fz ? row.fz.cohort : 'Delayed EP', lv);
      out.push({ sym: sym, alerts: alerts.map((a) => ({ kind: a.kind, level: a.level, text: a.text })) });
    });
    return out;
  })()`);
  report.fz_alerts = alertsOk;
  const crossedBad = [];
  alertsOk.forEach((c) => {
    c.alerts.forEach((a) => {
      if (a.kind === "buy trigger" || a.kind === "re-arm level") {
        const row = fz.find((x) => x.sym === c.sym && x.host === "fz-zone") || fz.find((x) => x.sym === c.sym);
        if (row && a.level !== null && a.level <= row.close) crossedBad.push({ sym: c.sym, kind: a.kind, level: a.level, close: row.close });
      }
      if (a.kind === "stop") {
        const row = fz.find((x) => x.sym === c.sym && x.host === "fz-zone") || fz.find((x) => x.sym === c.sym);
        if (row && a.level !== null && a.level >= row.close) crossedBad.push({ sym: c.sym, kind: a.kind, level: a.level, close: row.close });
      }
    });
  });
  check("fz_no_crossed_alert_levels", crossedBad.length === 0, crossedBad);

  // ---- 6 · the regime copy + the warnings band ---------------------------
  const copyCheck = await page.evaluate(`(() => {
    const api = window.SatMapsFZ;
    const rows = allActiveRows();
    const out = [];
    [].slice.call(document.querySelectorAll('#fz-zone .fz-card')).forEach((card) => {
      const sym = card.dataset.sym;
      const row = rows.find((r) => r.s === sym);
      const lv = computeLevels(row, { capital: STATE.capital, riskPct: STATE.riskPct, maxExpPct: STATE.maxExpPct });
      const cohort = row.fz ? row.fz.cohort : 'Delayed EP';
      const watch = api.fzWatchLines(row, cohort, row.fz ? row.fz.status : '', lv);
      const exit = api.fzExitLines(row, cohort, STATE.regime);
      const alerts = api.fzAlerts(row, cohort, lv);
      out.push({ sym: sym, watch: watch, market: api.fzMarketLine(), exit: exit.text, exitLabelled: exit.labelled,
        warns: alerts.filter((a) => a.kind !== 'buy trigger' && a.kind !== 're-arm level' && a.kind !== 'stop' && a.kind !== 'suppressed').map((a) => a.text) });
    });
    return out;
  })()`);
  report.fz_copy = copyCheck;
  check("fz_watch_line_names_live_regime", copyCheck.length > 0 && copyCheck.every((c) => c.market.indexOf("BEAR") >= 0 && c.watch.join(" · ").indexOf("CHOP or better") < 0), copyCheck.map((c) => c.market));
  check("fz_exit_default_names_live_regime", copyCheck.every((c) => !c.exitLabelled || c.exit.indexOf("(BEAR") >= 0), copyCheck.map((c) => ({ exit: c.exit.slice(0, 60), labelled: c.exitLabelled })));

  // ---- 7 · the empty-state fixture ---------------------------------------
  const emptyState = await page.evaluate(`(() => {
    window.paFixtureEmpty(true);
    const el = document.getElementById('pa-empty');
    const readyRows = document.querySelectorAll('.pa-bucket-ready .cand-row').length;
    const txt = el ? el.innerText.replace(/\\s+/g,' ').trim() : null;
    const counts = window.__PA_BUCKETS || {};
    window.paFixtureEmpty(false);
    return { text: txt, readyRows: readyRows, hidden: counts.hidden, ready: counts.ready };
  })()`);
  report.empty_state = emptyState;
  check("empty_state_fixture_sentence", !!emptyState.text && emptyState.text.indexOf("Nothing ready tonight.") === 0 && emptyState.readyRows === 0,
    { text: emptyState.text, readyRows: emptyState.readyRows });

  // ---- 8 · Words mode: the banned audit ----------------------------------
  await page.evaluate("(() => { try { setMode('beginner'); } catch(e) {} try { STATE.view='radar'; render(); } catch(e) {} try { renderRadar(); } catch(e) {} })()");
  await page.waitForTimeout(1800);
  const words = await page.evaluate(`(() => {
    const tokens = ['RS63','rVol','ADR','ADTV','HVC','AVWAP','T2T','@[0-9]/8','ACCEL'];
    return window.__PAbanned(tokens);
  })()`);
  report.banned_words = words;
  const bannedHits = words.reduce((a, w) => a + w.hits, 0);
  check("banned_audit_words_mode_0", bannedHits === 0, { hits: bannedHits, raw_substring_hits: words.reduce((a, w) => a + (w.raw || 0), 0), per_token: words.map((w) => ({ token: w.token, hits: w.hits, raw: w.raw, where: w.where, where_raw: w.where_raw })) });

  // ---- 9 · the chart-fix measurements ------------------------------------
  // Fix 2026-09-26 (SatMaps Numbers/Pro overload fix, item 1): READY rows render
  // COLLAPSED by default now (231 auto-expanded rows made the radar list
  // 9,849px tall) — a row's own click/Enter still expands it (candRowToggle,
  // ui/js/card.js). This probe used to read the mini chart off whichever ready
  // row rendered pre-expanded; it now clicks the first ready row itself first.
  await page.evaluate("(() => { const r = document.querySelector('.pa-bucket-ready .cand-row'); if (r) r.click(); })()");
  await page.waitForTimeout(200);
  const chartFix = await page.evaluate(`(() => {
    const out = { surfaces: [] };
    const fzCard = document.querySelector('#fz-zone .fz-card');
    if (fzCard) {
      const cv = fzCard.querySelector('canvas.rc-candles-cv');
      const b = cv ? cv.getBoundingClientRect() : null;
      out.surfaces.push({ surface: 'fz_card_chart', w: b ? Math.round(b.width) : null, h: b ? Math.round(b.height) : null,
        ratio: b ? Number((b.width / b.height).toFixed(2)) : null, mode: cv ? cv.getAttribute('data-mode') : null,
        barW: cv ? cv.getAttribute('data-bar-w') : null, wrapW: (function(){ const w = fzCard.querySelector('.fz-chart'); return w ? Math.round(w.getBoundingClientRect().width) : null; })() });
    }
    const exp = document.querySelector('.pa-bucket-ready .sc-expanded');
    if (exp) {
      const cv2 = exp.querySelector('canvas.rc-candles-cv');
      const b2 = cv2 ? cv2.getBoundingClientRect() : null;
      out.surfaces.push({ surface: 'expanded_card_mini', w: b2 ? Math.round(b2.width) : null, h: b2 ? Math.round(b2.height) : null,
        ratio: b2 ? Number((b2.width / b2.height).toFixed(2)) : null, mode: cv2 ? cv2.getAttribute('data-mode') : null });
    }
    out.floors = { minPaneH: (window.SatMapsPartA || {}).minCandlePaneH, minBarW: (window.SatMapsPartA || {}).minCandleBarW };
    return out;
  })()`);
  report.chart_fix = chartFix;
  const fzSurf = chartFix.surfaces.find((s) => s.surface === "fz_card_chart");
  check("fz_chart_ratio_le_9", !!fzSurf && fzSurf.ratio <= 9, fzSurf);
  const expectMode = (s2) => (s2 && s2.h >= 120 && s2.barW !== null && Number(s2.barW) >= 4) ? "candle" : "line";
  check("fz_chart_mode_per_floor", !!fzSurf && fzSurf.mode === expectMode(fzSurf),
    { mode: fzSurf && fzSurf.mode, h: fzSurf && fzSurf.h, barW: fzSurf && fzSurf.barW, rule: "candle when pane_h >= 120 and bar_w >= 4, else line" });
  const miniSurf = chartFix.surfaces.find((s2) => s2.surface === "expanded_card_mini");
  check("mini_chart_below_floor_is_line", !!miniSurf && miniSurf.mode === "line",
    { mode: miniSurf && miniSurf.mode, h: miniSurf && miniSurf.h, barW: miniSurf && miniSurf.w ? Number((miniSurf.w / 40).toFixed(2)) : null });
  check("floors_120_4", chartFix.floors.minPaneH === 120 && chartFix.floors.minBarW === 4, chartFix.floors);

  // the drawer/workspace chart keeps candles
  await page.evaluate("(() => { try { const rows = allActiveRows(); if (typeof openChartWorkspace === 'function') openChartWorkspace(rows[0] ? rows[0].s : null); } catch(e) { window.__paCwErr = String(e && e.stack || e); } })()");
  await page.waitForTimeout(4000);
  const drawer = await page.evaluate(`(() => {
    const rows = allActiveRows();
    const sym = rows[0] ? rows[0].s : null;
    let info = null;
    try {
      if (typeof openChartWorkspace === 'function') openChartWorkspace(sym);
      info = { sym: sym };
      const host = document.getElementById('cw-tv-container');
      if (host) {
        const b = host.getBoundingClientRect();
        info.w = Math.round(b.width); info.h = Math.round(b.height);
        const cv = host.querySelector('canvas') || document.querySelector('.tv-lightweight-charts canvas');
        info.canvas = cv ? { w: Math.round(cv.getBoundingClientRect().width), h: Math.round(cv.getBoundingClientRect().height) } : null;
      }
      if (window.WORKSPACE_TV_CHART) {
        try { info.paneH = window.WORKSPACE_TV_CHART.chart && window.WORKSPACE_TV_CHART.chart.paneSize ? window.WORKSPACE_TV_CHART.chart.paneSize().height : null; } catch(e) { info.paneH = null; }
        try { info.seriesType = window.WORKSPACE_TV_CHART.candleSeries ? (window.WORKSPACE_TV_CHART.candleSeries.seriesType ? window.WORKSPACE_TV_CHART.candleSeries.seriesType() : 'candlestick-series') : null; } catch(e) { info.seriesType = null; }
        info.annotDiag = window.WORKSPACE_TV_CHART.annotDiag || null;
      }
    } catch (e) { info = { error: String(e && e.message) }; }
    return info;
  })()`);
  report.drawer_chart = drawer;
  const drawerPaneH = drawer && (drawer.paneH !== null && drawer.paneH !== undefined ? drawer.paneH : (drawer.canvas ? drawer.canvas.h : null));
  check("drawer_chart_keeps_candles", !!drawer && drawerPaneH !== null && drawerPaneH >= 120, { paneH: drawerPaneH, canvas: drawer && drawer.canvas, sym: drawer && drawer.sym });
  const annotKinds = drawer && drawer.annotDiag ? drawer.annotDiag.kinds_on : null;
  const c7 = await page.evaluate(`(() => {
    try {
      const rows = allActiveRows();
      const out = { on: window.SatMapsTVChart.ANNOT_DEFAULT_ON, dom: null, direct: null };
      const r = rows[0];
      const bars = (window.CANDLE_STORE && r) ? window.CANDLE_STORE.get(r.s) : [];
      const cd = (bars || []).map((b) => ({ t: b[5], o: b[0], h: b[1], l: b[2], c: b[3], v: b[4] }));
      const res = window.SatMapsTVChart.chartAnnotations(r, cd, { mode: 'numbers', kinds: window.SatMapsTVChart.ANNOT_DEFAULT_ON });
      const resAll = window.SatMapsTVChart.chartAnnotations(r, cd, { mode: 'numbers' });
      out.direct = { kinds: (res || []).map((c) => c.kind), kinds_on: res && res.diag ? res.diag.kinds_on : null, gated: res && res.diag ? res.diag.kind_gated : null, ungated_kinds: (resAll || []).map((c) => c.kind) };
      return out;
    } catch (e) { return { error: String(e && e.message || e) }; }
  })()`);
  report.c7 = c7;
  check("c7_default_on_two_kinds",
    !!c7 && Array.isArray(c7.on) && c7.on.length === 2 && c7.on.indexOf("tight") >= 0 && c7.on.indexOf("breakout") >= 0 &&
      !!c7.direct && c7.direct.gated === true && (c7.direct.kinds || []).every((k) => c7.on.indexOf(k) >= 0),
    c7);

  // ---- 10 · the target state across the drawer / the FZ card / the copied plan
  // POST-LADDER CONTRACT (2026-09-23): the ladder replaced BLUESTONE's stale passed
  // target with a REAL one (₹1090.06, ADR projection, R:R 1.2), so this check no
  // longer asserts a passed target on tonight's row. It asserts the SAME target
  // state across the drawer, the FZ card's TARGET row and the copied plan for
  // whatever state the row actually has — live: the source word + R:R read
  // identically everywhere; passed: the label identically everywhere — and keeps a
  // SYNTHETIC passed-row fixture (target = 0.97 × the close) through the same three
  // renderers, so the passed branch stays covered on a night with no passed rows.
  // Per-surface values are reported in the check detail.
  const tgt = await page.evaluate(`(() => {
    const api = window.SatMapsFZ;
    const partA = window.SatMapsPartA;
    const sym = 'BLUESTONE';
    const LABEL = 'target already passed; R:R unavailable';
    const settings = { capital: STATE.capital, riskPct: STATE.riskPct, maxExpPct: STATE.maxExpPct, riskProfile: STATE.riskProfile };
    const cardTargetOf = (host, s) => {
      const card = host.querySelector('#fz-zone .fz-card[data-sym="' + s + '"]') || host.querySelector('.fz-card[data-sym="' + s + '"]');
      if (!card) return null;
      const rowsEls = [].slice.call(card.querySelectorAll('.fz-plan .fz-row'));
      for (let i = 0; i < rowsEls.length; i++) {
        const lab = rowsEls[i].querySelector('.fz-lab');
        if (lab && String(lab.textContent || '').trim() === 'TARGET') {
          const v = rowsEls[i].querySelector('.fz-val');
          return v ? String(v.textContent || '').replace(/\\s+/g, ' ').trim() : null;
        }
      }
      return null;
    };
    const copyTargetOf = (entry) => {
      const txt = api.fzCopyPlanText(entry, { regime: STATE.regime });
      const m = /^TARGET\\s+(.+)$/m.exec(txt);
      return m ? m[1].trim() : null;
    };
    const row = allActiveRows().find((r) => r.s === sym);
    if (!row) return { found: false };
    const lv = computeLevels(row, settings);
    const st = planTargetState(lv);
    const src = (typeof planTargetSourceWord === 'function') ? planTargetSourceWord(lv) : null;
    const cohort = row.fz ? row.fz.cohort : 'Delayed EP';
    const rrTxt = (st.rr !== null && st.rr !== undefined && isFinite(st.rr)) ? Number(st.rr).toFixed(1) : null;
    const tgtTxt = (lv.target !== null && lv.target !== undefined && isFinite(lv.target)) ? Number(lv.target).toFixed(2) : null;
    // tonight's row: the SAME state reading on all three surfaces
    let drawerTxt = null, drawerGated = null;
    try {
      if (typeof openDrawer === 'function') openDrawer(sym);
      const t = document.getElementById('tp-target');
      drawerTxt = t ? String(t.textContent || '').replace(/\\s+/g, ' ').trim() : null;
      try { const g = evaluateStockGates(row); drawerGated = !!(g && g.enabled && !g.passed); } catch (e) { drawerGated = null; }
    } catch (e) { drawerTxt = 'ERR ' + (e && e.message); }
    const cardTxt = cardTargetOf(document, sym);
    const copyTxt = copyTargetOf({ row: row, cohort: cohort, lv: lv, rank: 2 });
    const okOf = (t) => {
      if (t === null || t === undefined) return false;
      if (st.state === 'passed') return t.indexOf(LABEL) >= 0 && !/R:R [0-9]/.test(t);
      if (st.state === 'live') {
        const rrOk = rrTxt === null ? true : (t.indexOf('R:R ' + rrTxt) >= 0 || t.indexOf('(' + rrTxt + 'R)') >= 0);
        const valOk = tgtTxt === null ? true : t.indexOf('₹' + tgtTxt) >= 0;
        return rrOk && valOk;
      }
      if (st.state === 'none') return /no structural target|no target — none published/.test(t);
      if (st.state === 'unknown') return tgtTxt === null || t.indexOf('₹' + tgtTxt) >= 0;
      return false;
    };
    const drawerOk = drawerGated ? /target waits for the gate/.test(String(drawerTxt)) : okOf(drawerTxt);
    const cardOk = okOf(cardTxt);
    const copyOk = okOf(copyTxt);
    // the source word, where the product prints it (the row's own A4 sentence)
    const sentEl = document.querySelector('.cand-row[data-sym="' + sym + '"] .cr-sentence');
    const sentTxt = sentEl ? (sentEl.innerText || '').replace(/\\s+/g, ' ').trim() : null;
    const srcOk = (st.state !== 'live' || !src || sentTxt === null) ? true
      : (sentTxt.indexOf(src) >= 0 && sentTxt.indexOf('target ₹' + partA.px(lv.target)) >= 0);
    // the SYNTHETIC passed-row fixture (target = 0.97 × the close) through the same
    // three renderers; the row is swapped in and restored
    const fixture = (function () {
      const out = { ok: false, target: null, close: null, state: null, drawer: null, card: null, copy: null };
      try {
        const arr = allActiveRows();
        const base = arr.find((r) => r.s === sym);
        if (!base) { out.why = 'no row'; return out; }
        if (typeof base.px !== 'number' || !isFinite(base.px)) { out.why = 'no close to scale'; return out; }
        const hostArr = (typeof DATA !== 'undefined' && DATA.rows && DATA.rows.indexOf(base) >= 0) ? DATA.rows : arr;
        const idx = hostArr.indexOf(base);
        const orig = hostArr[idx];
        const fx = JSON.parse(JSON.stringify(orig));
        fx.planTarget = Math.round(fx.px * 0.97 * 100) / 100;
        hostArr[idx] = fx;
        try {
          const lvFx = computeLevels(fx, settings);
          const stFx = planTargetState(lvFx);
          out.state = stFx.state; out.target = fx.planTarget; out.close = fx.px;
          if (typeof openDrawer === 'function') openDrawer(sym);
          const t = document.getElementById('tp-target');
          out.drawer = t ? String(t.textContent || '').replace(/\\s+/g, ' ').trim() : null;
          const holder = document.createElement('div');
          holder.innerHTML = api.fzCardHtml({ row: fx, cohort: cohort, lv: lvFx, rank: 2 }, { regime: STATE.regime });
          out.card = cardTargetOf(holder, sym);
          out.copy = copyTargetOf({ row: fx, cohort: cohort, lv: lvFx, rank: 2 });
          out.ok = stFx.state === 'passed'
            && out.drawer !== null && out.drawer.indexOf(LABEL) >= 0
            && out.card !== null && out.card.indexOf(LABEL) >= 0
            && out.copy !== null && out.copy.indexOf(LABEL) >= 0;
        } finally {
          hostArr[idx] = orig;
        }
      } catch (e) { out.why = String(e && e.message || e); }
      return out;
    })();
    // restore the drawer to the real row (the capture section closes it anyway)
    try { if (typeof openDrawer === 'function') openDrawer(sym); } catch (e) {}
    return { found: true, state: st.state, target: lv.target, close: lv.px, rr: st.rr, source_word: src, entry: lv.entryPrice,
      riskPerShare: lv.riskPerShare, targetLine: planTargetLine(lv),
      drawer: drawerTxt, card: cardTxt, copy: copyTxt, drawer_gated: drawerGated, sentence: sentTxt,
      drawer_ok: drawerOk, card_ok: cardOk, copy_ok: copyOk, src_ok: srcOk, fixture: fixture };
  })()`);
  report.target_surfaces = tgt;
  check("passed_target_consistent_drawer_card_copy",
    !!tgt.found && tgt.drawer_ok && tgt.card_ok && tgt.copy_ok && tgt.src_ok && !!(tgt.fixture && tgt.fixture.ok),
    { state: tgt.state, target: tgt.target, close: tgt.close, rr: tgt.rr, source_word: tgt.source_word,
      drawer: tgt.drawer, card: tgt.card, copy: tgt.copy, gated: tgt.drawer_gated, sentence: tgt.sentence,
      surfaces_ok: { drawer: tgt.drawer_ok, card: tgt.card_ok, copy: tgt.copy_ok, source_word: tgt.src_ok },
      fixture: tgt.fixture });

  // ---- 11 · Beginner shows the same three names --------------------------
  const beginner = await page.evaluate(`(() => {
    try { if (typeof closeDrawer === 'function') closeDrawer(); } catch (e) {}
    try { setMode('beginner'); setBeginnerStep('s1'); } catch (e) {} try { renderS1(); } catch (e) {}
    const host = document.getElementById('fz-zone-s1');
    const syms = host ? [].slice.call(host.querySelectorAll('.fz-card')).map((c) => c.dataset.sym) : [];
    const empty = host ? !!host.querySelector('.fz-empty') : null;
    const fallback = document.querySelector('#screen-s1 .muted');
    return { syms: syms, empty: empty, fallbackText: fallback ? fallback.innerText.trim() : null };
  })()`);
  report.beginner = beginner;
  check("beginner_zone_same_three_names", beginner.syms.length === 3 && beginner.syms.join(",") === "INDSWFTLAB,BLUESTONE,WELSPUNLIV", beginner);

  // ---- captures ----------------------------------------------------------
  if (captures) {
    // the workspace overlay + the drawer were opened by the measurements above —
    // close them so the captures show the screens, not the overlay
    await page.evaluate("(() => { try { if (typeof closeChartWorkspace === 'function') closeChartWorkspace(); } catch(e) {} try { if (typeof closeDrawer === 'function') closeDrawer(); } catch(e) {} })()");
    await page.waitForTimeout(800);
    // S_numbers (the radar, Numbers mode)
    await page.evaluate("(() => { try { setMode('pro'); } catch(e) {} try { STATE.view='radar'; render(); } catch(e) { window.__paErr = String(e && e.stack || e); } try { renderRadar(); } catch(e) {} })()");
    await page.waitForTimeout(1500);
    await page.screenshot({ path: path.join(OUTDIR, "S_numbers.png") });
    // S_words: the SAME setups screen in the Words voice. In this app Words mode
    // IS Beginner mode, and Beginner s1 renders the Tonight step instead of the
    // Pro radar — so the probe renders the radar with the words voice and shows
    // it (documented technique: the row voice is what this capture is for).
    await page.evaluate("(() => { try { setMode('pro'); } catch(e) {} try { STATE.view='radar'; render(); } catch(e) {} try { renderRadar(); } catch(e) {} })()");
    await page.waitForTimeout(600);
    // switch the VOICE only (STATE.mode drives SC_IS_BEGINNER), re-render the
    // radar, and re-assert that the radar — not the Beginner step — is the screen
    // on show; then capture immediately so no delayed re-render can slip in.
    await page.evaluate(`(() => {
      STATE.mode = 'beginner';
      try { renderRadar(); } catch(e) {}
      try { applyExplain(document.getElementById('radarwrap')); } catch(e) {}
      ['screen-s1','map','matrixwrap','bubblewrap','rrgwrap','trackwrap','breadthwrap','chart-workspace','drawer'].forEach((id) => {
        const el = document.getElementById(id); if (el) el.style.display = 'none';
      });
      const w = document.getElementById('radarwrap');
      if (w) { w.style.display = 'block'; }
      try { window.scrollTo(0, 0); } catch(e) {}
    })()`);
    await page.screenshot({ path: path.join(OUTDIR, "S_words.png") });
    // S_expanded_hidden: the NOT TRADEABLE bucket opened
    await page.evaluate("(() => { try { setMode('pro'); } catch(e) {} STATE.paOpen = { ready:true, almost:true, hidden:true }; try { STATE.view='radar'; render(); } catch(e) {} try { renderRadar(); } catch(e) {} })()");
    await page.waitForTimeout(1500);
    await page.evaluate("() => { const el = document.querySelector('.pa-bucket-hidden'); if (el && el.scrollIntoView) el.scrollIntoView({ block:'start' }); }");
    await page.waitForTimeout(400);
    await page.screenshot({ path: path.join(OUTDIR, "S_expanded_hidden.png") });
    // FZ_line_chart: the FZ card's chart, cropped to the first card
    await page.evaluate("(() => { try { setMode('pro'); } catch(e) {} STATE.paOpen = { ready:true, almost:true, hidden:false }; try { STATE.view='radar'; render(); } catch(e) {} try { renderRadar(); } catch(e) {} })()");
    await page.waitForTimeout(1500);
    const card = await page.$("#fz-zone .fz-card");
    if (card) await card.screenshot({ path: path.join(OUTDIR, "FZ_line_chart.png") });
    // FZ_beginner
    await page.evaluate("(() => { try { setMode('beginner'); setBeginnerStep('s1'); } catch(e) {} try { renderS1(); } catch(e) {} const w=document.getElementById('radarwrap'); if (w) w.style.display='none'; const s1=document.getElementById('screen-s1'); if (s1) s1.style.display='block'; })()");
    await page.waitForTimeout(1800);
    await page.screenshot({ path: path.join(OUTDIR, "FZ_beginner.png") });
  }

  report.page_errors = errors;
  check("console_errors_0", errors.length === 0, errors.slice(0, 5));

  fs.writeFileSync(path.join(OUTDIR, "S_thresholds.json"), JSON.stringify(report, null, 1), "utf8");
  const lines = [];
  lines.push("# Gate S — the setups screen (Part A) + the FZ decision board + the candle size floor");
  lines.push("");
  lines.push("Artifact: `" + report.artifact + "` (sha256 " + (report.artifact_sha256_16 || "?") + ") · preview: `" + report.preview + "` · 1600x1000");
  lines.push("");
  lines.push("| Check | Result | Numbers |");
  lines.push("|---|---|---|");
  Object.keys(report.checks).forEach((k) => {
    const c = report.checks[k];
    lines.push("| " + k + " | " + (c.ok ? "PASS" : "FAIL") + " | `" + JSON.stringify(c.detail).slice(0, 400) + "` |");
  });
  lines.push("");
  lines.push("Failures: " + (report.failures.length ? report.failures.join(", ") : "none"));
  fs.writeFileSync(path.join(OUTDIR, "S_report.md"), lines.join("\n"), "utf8");
  await browser.close();

  console.log(JSON.stringify({ out: OUTDIR, checks: Object.keys(report.checks).length, failures: report.failures, buckets: report.buckets && { ready: report.buckets.buckets && report.buckets.buckets.ready, almost: report.buckets.buckets && report.buckets.buckets.almost, hidden: report.buckets.buckets && report.buckets.buckets.hidden, summary: report.buckets.summary }, sentences: { ready: sent.ready, withSentence: sent.withSentence, mismatches: sent.mismatches.length }, chart_fix: report.chart_fix, ladder: report.ladder, heat: report.heat, target_surfaces: report.target_surfaces && { state: report.target_surfaces.state, target: report.target_surfaces.target, rr: report.target_surfaces.rr, drawer: report.target_surfaces.drawer, card: report.target_surfaces.card, copy: report.target_surfaces.copy, fixture_ok: !!(report.target_surfaces.fixture && report.target_surfaces.fixture.ok) }, beginner: report.beginner, page_errors: errors.slice(0, 3) }, null, 1));
  return report.failures.length ? 1 : 0;
}

run().then((code) => process.exit(code)).catch((e) => { console.error(String(e && e.stack || e)); process.exit(2); });
