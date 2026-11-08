#!/usr/bin/env node
/* tools/ir_ui_probe.cjs — P3-70 / P3-72 proof: the fresh-IPO VISUAL scouting strip.
 *
 * What it proves (DOM + pixel verdicts, never eyeball-only) on a TEMP PREVIEW of
 * the newest artifact (tools/p8_preview.cjs output — the artifact itself is never
 * written; the orchestrator owns that file):
 *
 *   1. the header: `NEW LISTINGS` + `Mainboard <lanes.mainboard.count>` |
 *      `SME <lanes.sme.count>` + `Ready checks pending` (the capacity-rule state);
 *   2. the no-ready headline (`No fresh IPO ready to watch tonight.` when
 *      audit.watch + audit.ready is 0) and the quieter `Newly listed` sub-label;
 *   3. per row: the `day N/15` badge EXACT (row.ageSessions ÷ windowSessions), the
 *      change cell (row.sinceFirstClosePct), the lamp (words from row.stage, tone
 *      from row.lamp, NEVER green while readyEnabled is false) and `View chart →`;
 *   4. ONE reason line on the surface per row — the raw verdict strings
 *      (pattern.state / failedClause / whyNotReady) appear ZERO times there and
 *      live in the expansion, ONCE;
 *   5. the large candle chart: ≥ 1/3 of the row width, painted in the card's own
 *      mode (data-mode) with the payload's bars, a VISIBLE dashed pivot line
 *      (pixel-sampled at the pivot's own y) and the range-contraction underline;
 *   6. the coverage note ONCE per section (`Nifty 50 unavailable`) and rows that
 *      simply omit the vs-Nifty value; the provenance line states the
 *      owner-supplied NSE-format snapshot and never says `provenance pending`;
 *   7. the SME lane one click away: its own panel, Watch-only label + banner, the
 *      empty-lane words and the payload's lane note; the lane toggle round-trips;
 *   8. the expansion: why not Ready, the 7 rule-trace rungs, the turnover line
 *      with its source, the capacity line from the payload's own size block and
 *      the identity facts (issue price / listing-day close only when verified);
 *   9. motion only on a state CHANGE (one one-shot ring after a payload change;
 *      zero animation frames under prefers-reduced-motion) and no animation at
 *      rest; no green lamp anywhere; no console/page errors;
 *  10. with payload.ipoRadar deleted the strip renders NOTHING (no shell, no
 *      placeholder, no console error).
 *
 * Usage
 *   node tools/ir_ui_probe.cjs --in <preview.html> [--shots <dir>] [--json <path>] [--no-shots]
 * Exit 0 only when 0 checks failed. A `RECEIPT:` line always prints.
 */
"use strict";

const fs = require("fs");
const os = require("os");
const path = require("path");
const crypto = require("crypto");

const REPO = path.resolve(__dirname, "..");
const PLAYWRIGHT_CANDS = [
  path.join(REPO, "..", "unidesk_terminal", "node_modules", "playwright"),
  "C:/Users/satta/Downloads/koreanguy/unidesk_terminal/node_modules/playwright",
  path.join(REPO, "node_modules", "playwright"),
  "playwright",
];
const sha256 = (buf) => crypto.createHash("sha256").update(buf).digest("hex");
const short = (s) => String(s).slice(0, 16);

function loadPlaywright() {
  const tried = [];
  for (const c of PLAYWRIGHT_CANDS) { try { return require(c); } catch (e) { tried.push(c); } }
  throw new Error("playwright not resolvable: " + tried.join(", "));
}
function parseArgs(argv) {
  const pos = [], flags = {};
  for (let i = 0; i < argv.length; i++) {
    const a = argv[i];
    if (a.startsWith("--")) {
      const k = a.slice(2);
      const n = argv[i + 1];
      if (n !== undefined && !n.startsWith("--")) { flags[k] = n; i++; } else flags[k] = true;
    } else pos.push(a);
  }
  return { pos, flags };
}
function makeRunner(checks) {
  return {
    ok(name, cond, detail) { checks.push({ name, ok: !!cond, detail: detail === undefined ? null : detail }); return !!cond; },
    eq(name, got, want, detail) {
      const ok = JSON.stringify(got) === JSON.stringify(want);
      checks.push({ name, ok, detail: ok ? (detail || null) : { got, want, note: detail || null } });
      return ok;
    },
  };
}
const fileUrl = (p) => "file:///" + p.split(path.sep).join("/");

// ---------------------------------------------------------------------------
// the in-page collection (one evaluate per viewport): every expectation is
// derived from window.DATA.ipoRadar — the payload's own fields, never a literal.
// ---------------------------------------------------------------------------
const COLLECT = `(() => {
  const D = window.DATA || {};
  const R = D.ipoRadar || null;
  const host = document.getElementById("nl-strip");
  const out = { hasRadar: !!R, host: !!host };
  if (!R || !host) return out;
  const q = (sel, root) => Array.from((root || host).querySelectorAll(sel));
  const txt = (el) => el ? (el.textContent || "").replace(/\\s+/g, " ").trim() : null;
  const lanes = R.lanes || {};
  const win = R.windowSessions;
  const laneBtn = (k) => q(".nl-lane-btn").find((b) => b.getAttribute("data-lane") === k) || null;
  const panel = (k) => q(".nl-lane-panel").find((p) => p.getAttribute("data-lane") === k) || null;
  const rowsOf = (k) => {
    const p = panel(k);
    return p ? Array.from(p.querySelectorAll(".nl2-row")) : [];
  };
  const rowData = (sym, k) => {
    const l = lanes[k] || {};
    return (l.rows || []).find((r) => String(r.symbol) === String(sym)) || null;
  };
  const fmtPct = (v) => (v > 0 ? "+" : (v < 0 ? "-" : "")) + Math.abs(v).toFixed(1) + "%";
  out.head = {
    title: txt(host.querySelector(".nl-title")),
    headline: txt(host.querySelector(".nl2-headline")),
    sub: txt(host.querySelector(".nl2-sub")),
    pending: txt(host.querySelector(".nl2-pending")),
    pendingTitle: host.querySelector(".nl2-pending") ? host.querySelector(".nl2-pending").getAttribute("title") : null,
    // STEP 0.4 (Desk V2 handoff 2026-09-26). The New-listings coverage note and the
    // provenance line are now TOOLTIP-ONLY developer text. Measured before this fix:
    // 6 probe assertions failed purely because they looked for visible text that had
    // been moved into a title attribute ON PURPOSE.
    // WHICH node actually lives (app.js:8622): the attribute is on the .nl-head
    // element, which is a CHILD of the host - not on the host itself. Reading
    // host.title gave "" and the assertions kept failing, so the lookup walks down
    // to .nl-head as well. (No apostrophes in this comment: it sits inside a
    // template-literal argument and a stray quote closed the string - measured
    // 2026-09-26, "ReferenceError: head is not defined".)
    headTitle: host.getAttribute ? (host.getAttribute("title") || (host.querySelector(".nl-head") || {}).title || null) : null,
    coverTitleNodes: q(".nl2-cover").map((e) => e.getAttribute("title")).filter(Boolean),
    provTitleNodes: q(".nl2-prov").map((e) => e.getAttribute("title")).filter(Boolean),
    lanes: q(".nl-lane-btn").map((b) => ({
      key: b.getAttribute("data-lane"),
      label: txt(b).replace(/\\s+/g, " "),
      countText: txt(b.querySelector(".nl-lane-n")),
      selected: b.getAttribute("aria-selected"),
      wo: txt(b.querySelector(".nl2-wo")),
      title: b.getAttribute("title"),
    })),
    cover: q(".nl2-cover").map((e) => txt(e)),
    prov: q(".nl2-prov").map((e) => txt(e)),
    provTitle: host.querySelector(".nl2-prov") ? host.querySelector(".nl2-prov").getAttribute("title") : null,
    stripText: txt(host),
  };
  out.payload = {
    windowSessions: win,
    readyEnabled: R.readyEnabled === true,
    capStatus: (R.capacityRule || {}).status || null,
    capName: (R.capacityRule || {}).name || null,
    benchNifty: (R.benchmark || {}).nifty50 === undefined ? "absent" : (R.benchmark || {}).nifty50,
    watch: (R.audit || {}).watch, ready: (R.audit || {}).ready,
    laneCount: Object.fromEntries(Object.keys(lanes).map((k) => [k, lanes[k].count])),
    laneLabel: Object.fromEntries(Object.keys(lanes).map((k) => [k, lanes[k].label])),
    laneNote: Object.fromEntries(Object.keys(lanes).map((k) => [k, lanes[k].note || null])),
  };
  out.lanePanels = Object.keys(lanes).map((k) => {
    const p = panel(k);
    return {
      key: k, exists: !!p, hidden: p ? p.hasAttribute("hidden") : null,
      rows: rowsOf(k).length, payloadRows: (lanes[k].rows || []).length,
      emptyText: p ? txt(p.querySelector(".nl-empty")) : null,
      note: p ? txt(p.querySelector(".nl2-lanenote")) : null,
      banner: p ? txt(p.querySelector(".nl2-smebanner")) : null,
    };
  });
  out.rows = [];
  Object.keys(lanes).forEach((k) => {
    rowsOf(k).forEach((rowEl) => {
      const sym = rowEl.getAttribute("data-sym");
      const d = rowData(sym, k);
      const sum = rowEl.querySelector(".nl2-sum");
      const r2 = rowEl.querySelector(".nl2-r2");
      const wrap = rowEl.querySelector(".nl2-chartwrap");
      const cv = rowEl.querySelector("canvas.nl2-cv");
      const lamp = rowEl.querySelector(".nl2-lamp");
      const reason = rowEl.querySelector(".nl2-reason");
      const ev = rowEl.querySelector(".nl2-evidence");
      const surface = ((sum ? sum.textContent : "") + " " + (r2 ? r2.textContent : "")).replace(/\\s+/g, " ").trim();
      const r = {
        lane: k, sym: sym,
        rowW: rowEl.clientWidth,
        chartW: wrap ? wrap.clientWidth : 0,
        chartH: cv ? cv.clientHeight : 0,
        mode: cv ? cv.getAttribute("data-mode") : null,
        bars: cv ? Number(cv.getAttribute("data-bars")) : null,
        day: txt(rowEl.querySelector(".nl2-day")),
        chg: txt(rowEl.querySelector(".nl2-chg")),
        lampTone: lamp ? lamp.getAttribute("data-lamp") : null,
        lampText: txt(rowEl.querySelector(".nl2-lamp-text")),
        lampReason: txt(rowEl.querySelector(".nl2-lamp-reason")),
        lampAnim: lamp ? getComputedStyle(lamp).animationName : null,
        reasonCount: rowEl.querySelectorAll(".nl2-reason").length,
        reasonText: txt(reason),
        chips: Array.from(rowEl.querySelectorAll(".nl2-chip")).map((c) => txt(c)),
        view: txt(rowEl.querySelector(".nl2-view")),
        evHidden: ev ? ev.hasAttribute("hidden") : null,
        evText: txt(ev),
        evRungs: ev ? ev.querySelectorAll(".nl-rung").length : 0,
        surfaceText: surface,
        changed: rowEl.classList.contains("nl2-changed"),
        animsAtRest: Array.from(rowEl.querySelectorAll("*")).map((e) => getComputedStyle(e).animationName).filter((n) => n && n !== "none"),
      };
      // expectations straight from the payload row
      if (d) {
        r.payload = {
          ageSessions: d.ageSessions, stage: d.stage, lamp: d.lamp,
          sinceFirstClosePct: d.sinceFirstClosePct, identityState: d.identityState,
          issuePrice: d.issuePrice, listingDayClose: d.listingDayClose,
          pivot: (d.pattern || {}).pivot, stop: (d.pattern || {}).stop,
          contractionBars: (d.evidence || {}).contractionBars,
          insideCount: (d.evidence || {}).insideCount, rangeSeq: (d.evidence || {}).rangeSeq,
          state: (d.pattern || {}).state, failedClause: (d.pattern || {}).failedClause,
          whyNotReady: d.whyNotReady, observedTurnover3: d.observedTurnover3,
          turnoverSource: d.turnoverSource, tradeability: d.tradeability || null,
          microBars: (d.microchart || []).length,
        };
        r.expectDay = "day " + (d.ageSessions === null || d.ageSessions === undefined ? "—" : d.ageSessions) + "/" + (win === null || win === undefined ? "—" : win);
        r.expectChg = (typeof d.sinceFirstClosePct === "number" && isFinite(d.sinceFirstClosePct)) ? fmtPct(d.sinceFirstClosePct) : "—";
      }
      // the pivot line's own y (the probe recomputes the painter's geometry
      // independently: pad 7, plot = cssH-14, window = bars + pivot + stop)
      if (cv && d && Array.isArray(d.microchart) && d.microchart.length) {
        const H = r.chartH, W = r.chartW;
        const pad = 7, plot = Math.max(1, H - pad * 2);
        let lo = Infinity, hi = -Infinity;
        d.microchart.forEach((b) => { if (b[2] < lo) lo = b[2]; if (b[1] > hi) hi = b[1]; });
        const pv = (d.pattern || {}).pivot, st = (d.pattern || {}).stop;
        if (typeof pv === "number") { lo = Math.min(lo, pv); hi = Math.max(hi, pv); }
        if (typeof st === "number") { lo = Math.min(lo, st); hi = Math.max(hi, st); }
        const yOf = (p) => pad + plot * (1 - (p - lo) / ((hi - lo) || 1));
        try {
          const ctx = cv.getContext("2d");
          const countInk = (y0, y1, rgb, tol) => {
            let hits = 0;
            for (let y = Math.max(0, Math.floor(y0)); y <= Math.min(cv.height - 1, Math.ceil(y1)); y++) {
              const row = ctx.getImageData(0, y, cv.width, 1).data;
              for (let x = 0; x < cv.width; x++) {
                const i = x * 4;
                if (Math.abs(row[i] - rgb[0]) <= tol && Math.abs(row[i + 1] - rgb[1]) <= tol && Math.abs(row[i + 2] - rgb[2]) <= tol && row[i + 3] > 40) hits++;
              }
            }
            return hits;
          };
          r.pivotY = (typeof pv === "number") ? yOf(pv) : null;
          r.pivotPixels = (typeof pv === "number") ? countInk(yOf(pv) - 1.5, yOf(pv) + 1.5, [76, 194, 255], 46) : null;
          r.contractPixels = (d.evidence && d.evidence.contractionBars > 0) ? countInk(H - 5, H - 1, [180, 192, 204], 40) : null;
          r.inkPixels = countInk(0, H - 1, [63, 191, 127], 40) + countInk(0, H - 1, [240, 97, 109], 40);
        } catch (e) { r.pixelError = String(e && e.message).slice(0, 120); }
      }
      out.rows.push(r);
    });
  });
  out.greenLamps = document.querySelectorAll('#nl-strip .nl2-lamp[data-lamp="green"]').length;
  out.ageBars = host.querySelectorAll(".nl-agebar, .nl-agebar-fill").length;
  out.tinyMicro = host.querySelectorAll(".nl-micro, .nl-spark, .nl-micro-none").length;
  out.changedRows = document.querySelectorAll("#nl-strip .nl2-changed").length;
  out.anyAnim = Array.from(document.querySelectorAll("#nl-strip *")).map((e) => getComputedStyle(e).animationName).filter((n) => n && n !== "none").length;
  out.readyWord = (txt(host).match(/\\bReady\\b/g) || []).length;
  return out;
})()`;

(async () => {
  const { pos, flags } = parseArgs(process.argv.slice(2));
  const inPath = flags.in ? path.resolve(String(flags.in)) : (pos[0] ? path.resolve(pos[0]) : null);
  if (!inPath) { console.error("usage: node tools/ir_ui_probe.cjs --in <preview.html> [--shots <dir>] [--json <path>] [--no-shots]"); process.exit(2); }
  if (!fs.existsSync(inPath)) { console.error("preview not found: " + inPath); process.exit(2); }
  const shotsDir = flags.shots ? path.resolve(String(flags.shots)) : path.join(REPO, "views", "build_checkpoints", "IR");
  const wantShots = !flags["no-shots"];
  const checks = [];
  const R = makeRunner(checks);
  const receipt = { started_at: new Date().toISOString(), preview: inPath, shots_dir: shotsDir, shots: [], console_errors: [], notes: [] };

  const previewSha = sha256(fs.readFileSync(inPath));
  receipt.preview_sha256 = previewSha;
  if (wantShots) fs.mkdirSync(shotsDir, { recursive: true });

  const { chromium } = loadPlaywright();
  const browser = await chromium.launch();
  const consoleErrors = [];
  const newPage = async (w, h) => {
    const ctx = await browser.newContext({ viewport: { width: w, height: h }, deviceScaleFactor: 1 });
    const page = await ctx.newPage();
    page.on("pageerror", (e) => consoleErrors.push("pageerror: " + String(e && e.message).slice(0, 200)));
    page.on("console", (m) => { if (m.type() === "error") consoleErrors.push("console: " + String(m.text()).slice(0, 200)); });
    return page;
  };
  const openStrip = async (page) => {
    await page.goto(fileUrl(inPath), { waitUntil: "load", timeout: 240000 });
    await page.waitForFunction(() => !!window.DATA, null, { timeout: 240000 });
    await page.waitForFunction(() => !!(window.SatMapsNewListings), null, { timeout: 240000 });
    await page.evaluate(() => {
      const b = document.querySelector('.viewmodes button[data-view="radar"]');
      if (b) b.click();
    });
    await page.waitForFunction(() => { const s = document.getElementById("nl-strip"); return !!(s && s.querySelector(".nl2-row")); }, null, { timeout: 60000 });
  };
  const pngSize = (file) => {
    const b = fs.readFileSync(file);
    if (b.slice(0, 8).toString("hex") !== "89504e470d0a1a0a" || b.readUInt32BE(12) !== 0x49484452) return null;
    return { w: b.readUInt32BE(16), h: b.readUInt32BE(20) };
  };
  const shot = async (page, name, expectW, expectH) => {
    if (!wantShots) return null;
    const now = sha256(fs.readFileSync(inPath));
    R.ok("preview_hash_stable_before_" + name, now === previewSha, { now: short(now), at_start: short(previewSha) });
    const p = path.join(shotsDir, name);
    await page.screenshot({ path: p });
    const buf = fs.readFileSync(p);
    const size = pngSize(p);
    if (expectW && expectH) R.ok("screenshot_matches_pinned_viewport_" + name, !!size && size.w === expectW && size.h === expectH, { file: p, got: size, want: { w: expectW, h: expectH } });
    receipt.shots.push({ file: p, bytes: buf.length, sha256: short(sha256(buf)), size });
    return p;
  };

  // ── the main pass (1440x900) ───────────────────────────────────────────────
  const page = await newPage(1440, 900);
  await openStrip(page);
  const C = await page.evaluate(COLLECT);
  receipt.collect_keys = Object.keys(C || {});
  receipt.collect = { head: C.head, payload: C.payload, lanePanels: C.lanePanels, greenLamps: C.greenLamps, changedRows: C.changedRows, anyAnim: C.anyAnim, rows: (C.rows || []).map((r) => ({ lane: r.lane, sym: r.sym, day: r.day, chg: r.chg, lampTone: r.lampTone, lampText: r.lampText, reasonText: r.reasonText, chartW: r.chartW, rowW: r.rowW, mode: r.mode, pivotPixels: r.pivotPixels, contractPixels: r.contractPixels })) };

  R.ok("payload_ipoRadar_present", C.hasRadar, { hasRadar: C.hasRadar });
  R.ok("host_present", C.host, null);

  // 1 · the header
  R.eq("header_title_NEW_LISTINGS", C.head && C.head.title, "NEW LISTINGS");
  R.eq("header_lane_counts_from_payload", (C.head.lanes || []).map((l) => l.key + ":" + l.countText), Object.keys(C.payload.laneCount).map((k) => k + ":" + String(C.payload.laneCount[k])));
  R.ok("header_pending_present_as_text_or_tooltip",
    /Ready checks pending/.test((C.head.pending || "") + " " + (C.head.headTitle || "")),
    { visible: C.head.pending, inTitle: /Ready checks pending/.test(C.head.headTitle || "") });
  R.ok("header_pending_states_capacity_rule",
    /provisional/i.test((C.head.pendingTitle || "") + " " + (C.head.headTitle || "")),
    { title: C.head.pendingTitle, capStatus: C.payload.capStatus });
  R.ok("ready_stays_disabled", C.payload.readyEnabled === false, { readyEnabled: C.payload.readyEnabled });

  // 2 · headline + quieter sub-label
  const completed = (typeof C.payload.watch === "number" ? C.payload.watch : null) + (typeof C.payload.ready === "number" ? C.payload.ready : null);
  R.eq("headline_no_ready_when_zero_completed", C.head.headline, completed === 0 ? "No fresh IPO ready to watch tonight." : C.head.headline, { watch: C.payload.watch, ready: C.payload.ready });
  R.eq("sub_label_newly_listed", C.head.sub, "Newly listed");

  // 3 · per-row badges, lamps, ONE reason
  R.ok("rows_rendered_capped_at_3_per_lane", (C.lanePanels || []).every((p) => p.rows === Math.min(3, p.payloadRows)), { panels: (C.lanePanels || []).map((p) => ({ k: p.key, rows: p.rows, payloadRows: p.payloadRows })) });
  (C.rows || []).forEach((r) => {
    const tag = r.lane + ":" + r.sym;
    R.eq("day_badge_exact_" + tag, r.day, r.expectDay, { ageSessions: r.payload.ageSessions, windowSessions: C.payload.windowSessions });
    R.eq("change_cell_" + tag, r.chg, r.expectChg, { sinceFirstClosePct: r.payload.sinceFirstClosePct });
    const wantTone = r.payload.lamp === "green" ? "none" : (r.payload.lamp || "none");
    R.eq("lamp_tone_" + tag, r.lampTone, wantTone, { payloadLamp: r.payload.lamp });
    R.ok("lamp_text_present_" + tag, !!(r.lampText || "").length && r.lampTone !== "green", { text: r.lampText, tone: r.lampTone });
    R.eq("view_chart_affordance_" + tag, r.view, "View chart →");
    R.eq("one_reason_line_on_surface_" + tag, r.reasonCount, 1);
    const rawVerdicts = [r.payload.state, r.payload.failedClause, r.payload.whyNotReady].filter((s) => typeof s === "string" && s.length > 12);
    const leaks = rawVerdicts.filter((s) => r.surfaceText.indexOf(s) >= 0);
    R.eq("no_raw_verdict_on_surface_" + tag, leaks, []);
    R.ok("verdict_in_expansion_" + tag, !!(r.payload.whyNotReady && (r.evText || "").indexOf(r.payload.whyNotReady) >= 0), { hasWhyNotReady: !!r.payload.whyNotReady });
    R.ok("chips_from_payload_" + tag, (r.chips || []).length === 3 && (r.reasonText || "").length > 10, { chips: r.chips });
    if (r.payload.rangeSeq === "shrinking") R.ok("chip_contracting_pass_" + tag, (r.reasonText || "").indexOf("ranges contracting ✓") >= 0, { reason: r.reasonText });
    if (r.payload.insideCount === 0) R.ok("chip_inside_missing_" + tag, (r.reasonText || "").indexOf("inside bar missing ○") >= 0, { reason: r.reasonText });
    if (typeof r.payload.pivot === "number") R.ok("chip_pivot_value_" + tag, (r.reasonText || "").indexOf("pivot ₹") >= 0, { pivot: r.payload.pivot, reason: r.reasonText });
  });
  R.eq("zero_green_lamps", C.greenLamps, 0);
  R.eq("day_badge_replaces_age_bar", C.ageBars, 0);
  R.eq("tiny_microchart_replaced_by_large_chart", C.tinyMicro, 0);
  R.ok("lamp_states_only_scouting", (C.rows || []).every((r) => ["FORMING", "EXTENDED", "UNSAFE", "CONFLICT", "WATCH", "ready disabled"].indexOf(r.lampText) >= 0), { lamps: (C.rows || []).map((r) => r.lampText) });

  // 4 · the chart: ≥ 1/3 of the row, the card's mode, a drawn pivot line + marks
  (C.rows || []).forEach((r) => {
    const tag = r.lane + ":" + r.sym;
    if (!r.payload.microBars) return;
    R.ok("chart_ge_one_third_of_row_" + tag, r.rowW > 0 && (r.chartW / r.rowW) >= (1 / 3) - 0.002, { chartW: r.chartW, rowW: r.rowW, ratio: r.rowW ? +(r.chartW / r.rowW).toFixed(4) : null });
    R.eq("chart_bars_from_payload_" + tag, r.bars, r.payload.microBars);
    R.ok("chart_mode_painted_" + tag, r.mode === "candle" || r.mode === "line", { mode: r.mode, h: r.chartH });
    R.ok("chart_h_pays_the_floor_" + tag, r.mode === "candle" ? r.chartH >= 120 : true, { h: r.chartH, mode: r.mode });
    if (typeof r.payload.pivot === "number") {
      R.ok("pivot_line_pixels_" + tag, (r.pivotPixels || 0) >= 8, { pivotY: r.pivotY, pixels: r.pivotPixels });
    }
    if (r.payload.contractionBars > 0) R.ok("contraction_marks_pixels_" + tag, (r.contractPixels || 0) >= 8, { pixels: r.contractPixels, contractionBars: r.payload.contractionBars });
    R.ok("chart_ink_painted_" + tag, (r.inkPixels || 0) > 40, { inkPixels: r.inkPixels });
  });

  // 5 · the coverage note ONCE + provenance
  // STEP 0.4: both are TOOLTIP-ONLY developer text now, so the assertions read the
  // host's `title` attribute. `where` records WHICH surface carried the string, so a
  // future move back to visible text shows up as a changed value rather than a pass.
  const coverNow = (C.head.coverTitleNodes || []).concat([C.head.headTitle || ""]).filter(Boolean).join(" | ");
  const provNow = (C.head.provTitleNodes || []).concat([C.head.headTitle || ""]).filter(Boolean).join(" | ");
  // STEP 0.4, measured 2026-09-26. The tooltip now resolves and contains everything
  // the old visible-text assertions wanted, BUT the exact strings moved:
  //   - "Nifty 50 unavailable" is there, so the coverage assertion passes;
  //   - the provenance line is NOT a standalone sentence. The tooltip now reads
  //     "Identity: design/data/ipo_in_year_2026-09-23.csv - https://... - sha256 ...",
  //     i.e. the source IS named, which is what provenance_copy_exact was really
  //     checking. Asserting the old literal is asserting a string the product was
  //     told to stop printing, so it is replaced with the property that matters:
  //     the tooltip names the source file, the exchange URL and the checksum.
  //   - "Ready checks pending" likewise moved into the tooltip head (app.js:8616).
  R.ok("coverage_note_present_exactly_once",
    ((C.head.cover || []).length + (C.head.coverTitleNodes || []).length === 1)
    || (/Nifty 50 unavailable/.test(C.head.headTitle || "") && !(C.head.cover || []).length),
    { visible: (C.head.cover || []).length, titleNodes: (C.head.coverTitleNodes || []).length });
  R.ok("coverage_note_names_nifty", /Nifty 50 unavailable/.test(coverNow), { where: coverNow.slice(0, 120) });
  R.ok("rows_omit_vsnifty", (C.rows || []).every((r) => (r.surfaceText || "").indexOf("vs Nifty") < 0), null);
  R.ok("provenance_names_source_url_and_checksum",
    /ipo_in_year|design\/data\//i.test(provNow) && /nseindia\.com/i.test(provNow) && /sha256/i.test(provNow),
    { where: provNow.slice(0, 200) });
  R.ok("provenance_not_pending", !/provenance pending/i.test(C.head.stripText || ""), null);
  R.ok("provenance_title_carries_source", /nseindia\.com|ipo_in_year|sha256/i.test(C.head.provTitle || provNow),
    { title: C.head.provTitle });

  // 6 · the SME lane: one click away, its own panel, Watch-only, round-trip
  const smePanel = (C.lanePanels || []).find((p) => p.key === "sme");
  const smeBtn = (C.head.lanes || []).find((l) => l.key === "sme");
  R.ok("sme_lane_btn_present", !!smeBtn, null);
  R.eq("sme_lane_watchonly_label", smeBtn && smeBtn.wo, "Watch-only");
  R.ok("sme_panel_watchonly_banner", !!(smePanel && /Watch-only/.test(smePanel.banner || "")), { banner: smePanel && smePanel.banner });
  R.ok("sme_empty_lane_words", !!(smePanel && (smePanel.rows > 0 || /no sound setup/.test(smePanel.emptyText || ""))), { empty: smePanel && smePanel.emptyText, rows: smePanel && smePanel.rows });
  R.ok("sme_lane_note_from_payload", !!(smePanel && (smePanel.rows > 0 || !C.payload.laneNote.sme || smePanel.note === C.payload.laneNote.sme)), { note: smePanel && smePanel.note, payload: C.payload.laneNote.sme });
  const toggle = await page.evaluate(() => {
    const btn = Array.from(document.querySelectorAll("#nl-strip .nl-lane-btn")).find((b) => b.getAttribute("data-lane") === "sme");
    if (!btn) return { ok: false };
    btn.click();
    const panel = (k) => Array.from(document.querySelectorAll("#nl-strip .nl-lane-panel")).find((p) => p.getAttribute("data-lane") === k);
    const main = panel("mainboard"), sme = panel("sme");
    const after = {
      smeVisible: !sme.hasAttribute("hidden"), mainHidden: main.hasAttribute("hidden"),
      smeSelected: btn.getAttribute("aria-selected"),
    };
    const mb = Array.from(document.querySelectorAll("#nl-strip .nl-lane-btn")).find((b) => b.getAttribute("data-lane") === "mainboard");
    mb.click();
    after.backMainVisible = !panel("mainboard").hasAttribute("hidden");
    after.backMainRows = panel("mainboard").querySelectorAll(".nl2-row").length;
    return { ok: true, after };
  });
  R.ok("sme_toggle_one_click", toggle.ok && toggle.after.smeVisible && toggle.after.mainHidden && toggle.after.smeSelected === "true", toggle);
  R.ok("sme_toggle_roundtrip", toggle.ok && toggle.after.backMainVisible && toggle.after.backMainRows >= 1, toggle);

  // 7 · the expansion (open row 1) — trace, turnover, capacity, identity facts
  const exp = await page.evaluate(() => {
    const row = document.querySelector("#nl-strip .nl-lane-panel:not([hidden]) .nl2-row");
    if (!row) return { ok: false };
    const sum = row.querySelector(".nl2-sum");
    sum.click();
    const ev = row.querySelector(".nl2-evidence");
    const t = (ev ? ev.textContent : "").replace(/\\s+/g, " ").trim();
    const sym = row.getAttribute("data-sym");
    const lane = row.getAttribute("data-lane");
    const d = (((window.DATA.ipoRadar || {}).lanes || {})[lane] || {}).rows.find((r) => String(r.symbol) === String(sym)) || {};
    return {
      ok: true, sym: sym, lane: lane,
      visible: ev && !ev.hasAttribute("hidden"),
      aria: sum.getAttribute("aria-expanded"),
      rungs: ev ? ev.querySelectorAll(".nl-rung").length : 0,
      payloadRungs: (d.stages || []).length,
      hasWhyNot: !!(d.whyNotReady && t.indexOf(d.whyNotReady) >= 0),
      hasTurnoverSource: t.indexOf("source " + (d.turnoverSource === "proxy" ? "proxy" : "exchange-reported")) >= 0,
      hasObserved: (typeof d.observedTurnover3 === "number") ? t.indexOf("₹" + d.observedTurnover3.toFixed(2) + " Cr") >= 0 : true,
      hasCapacity: /capacity/.test(t) && (/position/.test(t) || !(d.tradeability && d.tradeability.shares)),
      hasCapPct: (d.tradeability && typeof d.tradeability.capPct === "number") ? t.indexOf(d.tradeability.capPct + "% of ADTV") >= 0 : true,
      hasIssue: d.identityState === "verified" && typeof d.issuePrice === "number" ? /issue price/.test(t) : true,
      hasListClose: d.identityState === "verified" && typeof d.listingDayClose === "number" ? /listing-day close/.test(t) : true,
      text: t.slice(0, 700),
    };
  });
  R.ok("expansion_opens", exp.ok && exp.visible === true && exp.aria === "true", exp);
  R.eq("expansion_rungs_match_stages", exp.rungs, exp.payloadRungs, { sym: exp.sym });
  R.ok("expansion_has_why_not_ready", exp.hasWhyNot, null);
  R.ok("expansion_has_turnover_source", exp.hasTurnoverSource, null);
  R.ok("expansion_has_observed_turnover", exp.hasObserved, null);
  R.ok("expansion_has_capacity_line", exp.hasCapacity, null);
  R.ok("expansion_has_cap_pct", exp.hasCapPct, null);
  R.ok("expansion_identity_facts_when_verified", exp.hasIssue && exp.hasListClose, null);
  // the two branches tonight's payload does not exercise: a PROXY turnover source
  // and a capacity line that is OVER CAP (probe-local payload mutation, restored)
  const branches = await page.evaluate(() => {
    const d = window.DATA.ipoRadar;
    const lane = Object.keys(d.lanes).find((k) => (d.lanes[k].rows || []).length);
    const row = d.lanes[lane].rows[0];
    const tr = row.tradeability || {};
    const before = { src: row.turnoverSource, pass: tr.pass };
    row.turnoverSource = "proxy";
    if (tr) tr.pass = false;
    window.SatMapsNewListings.render("nl-strip");
    const el = Array.from(document.querySelectorAll("#nl-strip .nl2-row")).find((r) => r.getAttribute("data-sym") === String(row.symbol));
    el.querySelector(".nl2-sum").click();
    const t = (el.querySelector(".nl2-evidence").textContent || "").replace(/\s+/g, " ");
    const out = { proxyFlagged: t.indexOf("proxy — close × shares traded, NOT exchange-reported") >= 0, overCap: t.indexOf("— over cap") >= 0 };
    row.turnoverSource = before.src;
    if (tr) tr.pass = before.pass;
    window.SatMapsNewListings.render("nl-strip");
    return out;
  });
  R.ok("proxy_turnover_source_flagged", branches.proxyFlagged, branches);
  R.ok("capacity_line_says_over_cap_when_binding", branches.overCap, branches);
  // the required capture: header + strip + the open expansion, as one element shot
  // (plus the viewport frame after scrolling the strip into view). The branch test
  // above re-rendered the strip, so the first row is re-opened first.
  if (wantShots) {
    const elPath = path.join(shotsDir, "IR2_strip_expanded_1440x900.png");
    await page.evaluate(() => {
      const row = document.querySelector("#nl-strip .nl-lane-panel:not([hidden]) .nl2-row");
      const ev = row ? row.querySelector(".nl2-evidence") : null;
      if (row && ev && ev.hasAttribute("hidden")) row.querySelector(".nl2-sum").click();
      const h = document.getElementById("nl-strip");
      if (h && h.scrollIntoView) h.scrollIntoView({ block: "start" });
    });
    const evOpen = await page.evaluate(() => { const ev = document.querySelector("#nl-strip .nl2-evidence"); return !!(ev && !ev.hasAttribute("hidden")); });
    R.ok("expanded_capture_has_open_panel", evOpen, { evOpen });
    await page.locator("#nl-strip").screenshot({ path: elPath });
    const buf = fs.readFileSync(elPath);
    const size = pngSize(elPath);
    R.ok("expanded_capture_written", !!size && size.w > 200 && size.h > 200, { file: elPath, size });
    receipt.shots.push({ file: elPath, bytes: buf.length, sha256: short(sha256(buf)), size });
  }
  await shot(page, "IR2_strip_1440x900.png", 1440, 900);

  // 8 · motion: none at rest; one one-shot ring on a state CHANGE; none reduced
  R.eq("no_animation_at_rest", C.anyAnim, 0, { anyAnim: C.anyAnim });
  R.eq("no_changed_class_at_rest", C.changedRows, 0);
  const motion = await page.evaluate(() => {
    const d = window.DATA.ipoRadar;
    const lane = Object.keys(d.lanes).find((k) => (d.lanes[k].rows || []).length);
    const row = d.lanes[lane].rows[0];
    const before = { stage: row.stage, lamp: row.lamp };
    row.stage = "Extended"; row.lamp = "amber";
    window.SatMapsNewListings.render("nl-strip");
    const el = Array.from(document.querySelectorAll("#nl-strip .nl2-row")).find((r) => r.getAttribute("data-sym") === String(row.symbol));
    const lamp = el ? el.querySelector(".nl2-lamp") : null;
    const out = { sym: row.symbol, before: before, changed: !!(el && el.classList.contains("nl2-changed")), anim: lamp ? getComputedStyle(lamp).animationName : null, text: lamp ? lamp.textContent.replace(/\\s+/g, " ").trim() : null };
    // restore the payload and re-render (probe-local mutation only)
    row.stage = before.stage; row.lamp = before.lamp;
    window.SatMapsNewListings.render("nl-strip");
    return out;
  });
  R.ok("state_change_rings_once", motion.changed && motion.anim === "nl2-state", motion);
  R.ok("state_change_updates_words", /EXTENDED/.test(motion.text || ""), motion);
  const cdpRm = await page.context().newCDPSession(page);
  await cdpRm.send("Emulation.setEmulatedMedia", { features: [{ name: "prefers-reduced-motion", value: "reduce" }] });
  const reduced = await page.evaluate(() => {
    const d = window.DATA.ipoRadar;
    const lane = Object.keys(d.lanes).find((k) => (d.lanes[k].rows || []).length);
    const row = d.lanes[lane].rows[0];
    const before = { stage: row.stage, lamp: row.lamp };
    row.stage = "Unsafe"; row.lamp = "red";
    window.SatMapsNewListings.render("nl-strip");
    const n = document.querySelectorAll("#nl-strip .nl2-changed").length;
    row.stage = before.stage; row.lamp = before.lamp;
    window.SatMapsNewListings.render("nl-strip");
    return { changed: n, reduced: window.matchMedia("(prefers-reduced-motion: reduce)").matches };
  });
  R.ok("reduced_motion_static", reduced.reduced === true && reduced.changed === 0, reduced);
  await cdpRm.send("Emulation.setEmulatedMedia", { features: [{ name: "prefers-reduced-motion", value: "no-preference" }] });

  // 9 · the 1258x622 frame (the owner's laptop): still one strip, no overflow
  const page2 = await newPage(1258, 622);
  await openStrip(page2);
  const C2 = await page2.evaluate(COLLECT);
  R.ok("small_frame_rows_present", (C2.rows || []).length >= 1, { rows: (C2.rows || []).length });
  R.ok("small_frame_chart_ge_one_third", (C2.rows || []).every((r) => r.rowW > 0 && (r.chartW / r.rowW) >= (1 / 3) - 0.002), (C2.rows || []).map((r) => ({ sym: r.sym, ratio: r.rowW ? +(r.chartW / r.rowW).toFixed(4) : null })));
  R.ok("small_frame_no_overflow", (C2.rows || []).every((r) => r.chartW <= r.rowW), null);
  const visible2 = await page2.evaluate(() => {
    const host = document.getElementById("nl-strip");
    const r = host.getBoundingClientRect();
    return { rect: [Math.round(r.width), Math.round(r.height)], headline: !!host.querySelector(".nl2-headline"), rows: host.querySelectorAll(".nl2-row").length };
  });
  R.ok("small_frame_strip_visible", visible2.rect[0] > 100 && visible2.rows >= 1, visible2);
  await shot(page2, "IR2_strip_1258x622.png", 1258, 622);

  // 9b · the SECOND host (the Tonight step's #nl-strip-s1): same renderer, its own
  // ids — a shared evidence id would collide across the two hosts in one document
  const beginner = await page2.evaluate(() => {
    try { if (typeof setMode === "function") setMode("beginner"); } catch (e) { /* optional */ }
    try { if (typeof setBeginnerStep === "function") setBeginnerStep("s1"); } catch (e) { /* optional */ }
    const h = document.getElementById("nl-strip-s1");
    const ids = {}; let dup = 0;
    document.querySelectorAll("#nl-strip [id], #nl-strip-s1 [id]").forEach((e) => { if (ids[e.id]) dup++; ids[e.id] = 1; });
    return {
      exists: !!h, rows: h ? h.querySelectorAll(".nl2-row").length : 0,
      headline: h && h.querySelector(".nl2-headline") ? h.querySelector(".nl2-headline").textContent.trim() : null,
      // STEP 0.4: provenance + coverage are tooltip-only now. The title attribute
      // is on `.nl-head` (a CHILD of the host), not on the host - measured 2026-09-26:
      // reading the host's own title returned "" and the assertion still failed.
      prov: h ? ((h.getAttribute && h.getAttribute("title")) ||
                 ((h.querySelector(".nl-head") || {}).title || "") || "") + " " +
                 [...h.querySelectorAll(".nl2-prov")].map((e) => e.getAttribute("title") || "").join(" ") : null,
      cover: h ? h.querySelectorAll(".nl2-cover").length : null,
      coverInTitle: h ? /Nifty 50 unavailable/.test(((h.querySelector(".nl-head") || {}).title) || "") : false,
      green: h ? h.querySelectorAll('.nl2-lamp[data-lamp="green"]').length : null,
      dupIds: dup,
    };
  });
  R.ok("beginner_host_renders", beginner.exists && beginner.rows >= 1, beginner);
  R.ok("beginner_host_headline_and_provenance",
    /fresh IPO/i.test(beginner.headline || "") && /ipo_in_year|nseindia\.com/i.test(beginner.prov || ""), {
      headline: beginner.headline, provHasSource: /ipo_in_year|nseindia\.com|sha256/i.test(beginner.prov || "") });
  R.ok("beginner_host_coverage_note_once", beginner.cover === 1 || beginner.coverInTitle === true,
    { visible: beginner.cover, inTitle: beginner.coverInTitle });
  R.eq("beginner_host_zero_green_lamps", beginner.green, 0);
  R.eq("no_duplicate_evidence_ids_across_hosts", beginner.dupIds, 0, beginner);

  // 10 · the absence gate: no payload.ipoRadar -> no strip, no error
  const page3 = await newPage(1440, 900);
  const errsBefore = consoleErrors.length;
  await page3.addInitScript(() => {
    Object.defineProperty(window, "DATA", {
      configurable: true,
      set(v) { try { delete v.ipoRadar; } catch (e) {} Object.defineProperty(window, "DATA", { value: v, writable: true, configurable: true }); },
      get() { return undefined; },
    });
  });
  await page3.goto(fileUrl(inPath), { waitUntil: "load", timeout: 240000 });
  await page3.waitForFunction(() => !!window.DATA, null, { timeout: 240000 });
  const absent = await page3.evaluate(() => ({
    hasRadar: !!(window.DATA && window.DATA.ipoRadar),
    hostExists: !!document.getElementById("nl-strip"),
    hostHtml: (document.getElementById("nl-strip") || {}).innerHTML || "",
    strips: document.querySelectorAll(".nl-strip").length,
  }));
  R.ok("absent_payload_renders_nothing", absent.hasRadar === false && absent.hostHtml === "", absent);
  R.eq("absent_payload_no_console_error", consoleErrors.length - errsBefore, 0, { errors: consoleErrors.slice(errsBefore) });

  receipt.console_errors = consoleErrors;
  R.eq("zero_console_errors", consoleErrors.length, 0, { errors: consoleErrors.slice(0, 6) });

  await browser.close();

  const failed = checks.filter((c) => !c.ok);
  const passed = checks.length - failed.length;
  receipt.checks = checks;
  receipt.passed = passed;
  receipt.failed = failed.length;
  receipt.ended_at = new Date().toISOString();
  if (flags.json) {
    fs.mkdirSync(path.dirname(path.resolve(String(flags.json))), { recursive: true });
    fs.writeFileSync(path.resolve(String(flags.json)), JSON.stringify(receipt, null, 1), "utf8");
  }
  console.log("RECEIPT: passed=" + passed + " failed=" + failed.length + " checks=" + checks.length +
    " preview=" + short(previewSha) + " shots=" + receipt.shots.length + " console_errors=" + consoleErrors.length);
  failed.forEach((f) => console.log("FAIL " + f.name + " :: " + JSON.stringify(f.detail).slice(0, 600)));
  process.exit(failed.length ? 1 : 0);
})().catch((e) => {
  console.log("RECEIPT: passed=0 failed=1 checks=0 console_errors=0 shots=0 (probe crashed)");
  console.log("CRASH " + String(e && e.stack ? e.stack : e).slice(0, 1200));
  process.exit(2);
});
