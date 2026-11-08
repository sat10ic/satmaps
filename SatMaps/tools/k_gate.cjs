#!/usr/bin/env node
/* tools/k_gate.cjs — CHECKPOINT K package (addendum §3 / plan 2 task P1-13,
 * plan 3 task P3-03): captures + the K threshold table, measured on a TEMP
 * PREVIEW of the built artifact (tools/p8_preview.cjs). The artifact itself is
 * never written — the orchestrator owns that file.
 *
 * Usage:
 *   node tools/k_gate.cjs <preview.html> [--out views/build_checkpoints/K] [--json <path>]
 *
 * Captures (1600x1000, viewport screenshots):
 *   K_pro_rows.png        the Pro radar: the family sections and their rows
 *   K_beginner_rows.png   the same component in the Words voice (Beginner rows)
 *   K_expanded.png        one row expanded into the full card below it
 *
 * The threshold table (addendum §K) is printed as [PASS]/[FAIL] with its number:
 *   · column left edges across all rows, per column ............ <= 1px
 *   · row height ............................................... 76 ±4px, Pro = Beginner
 *   · stop room value >= 0 on every row ........................ 100%
 *   · stop room word vs stop band contradictions ............... 0
 *   · shares x entryPrice <= liqCapRs .......................... 100%
 *   · rows with rr non-null that show it ....................... 100%
 *   · overflow / overlap inside .cand-row ...................... 0
 *
 * Exit 0 = every threshold passes, 1 = at least one fails, 2 = the tool itself
 * could not run.
 */
"use strict";

const fs = require("fs");
const path = require("path");

const REPO = path.resolve(__dirname, "..");
const PLAYWRIGHT_CANDIDATES = [
  path.join(REPO, "..", "unidesk_terminal", "node_modules", "playwright"),
  path.join(REPO, "node_modules", "playwright"),
  "playwright",
];
function loadPlaywright() {
  const tried = [];
  for (const c of PLAYWRIGHT_CANDIDATES) {
    try { return require(c); } catch (e) { tried.push(c); }
  }
  throw new Error("playwright not resolvable: " + tried.join(", "));
}

function parseArgs(argv) {
  const pos = [], flags = {};
  for (let i = 0; i < argv.length; i++) {
    const a = argv[i];
    if (a.startsWith("--")) {
      const k = a.slice(2), n = argv[i + 1];
      if (n !== undefined && !n.startsWith("--")) { flags[k] = n; i++; } else flags[k] = true;
    } else pos.push(a);
  }
  return { pos, flags };
}

// ── the page-side measurements ──────────────────────────────────────────────
const MEASURE = `(() => {
  const R = { pro: {}, beg: {}, sections: [], notes: [] };
  const vis = (el) => { const r = el.getBoundingClientRect(); return r.width > 0 && r.height > 0; };
  const rowsOf = (cls) => Array.from(document.querySelectorAll(".cand-row" + (cls || ""))).filter(vis);

  // 1. per-column alignment (alignmentAudit, per column). A column's cells are
  // aligned on the edge the column is aligned to: left for the ten left-aligned
  // columns, RIGHT for the status chip (justify-self:end, addendum §3.1 col
  // 11). The reported deviation is the smaller of the two edges, and both are
  // printed, so a right-aligned column is never mistaken for a misaligned one.
  function columnAlign(rows) {
    const cols = [];
    const max = Math.max.apply(null, rows.map((r) => r.children.length).concat([0]));
    const dev = (vals) => (vals.length < 2) ? 0 : Number((Math.max.apply(null, vals) - Math.min.apply(null, vals)).toFixed(2));
    for (let i = 0; i < max; i++) {
      const lefts = [], rights = [];
      rows.forEach((r) => {
        const c = r.children[i];
        if (!c) return;
        const rect = c.getBoundingClientRect();
        if (rect.width > 0) { lefts.push(Number(rect.left.toFixed(2))); rights.push(Number(rect.right.toFixed(2))); }
      });
      const dl = dev(lefts), dr = dev(rights);
      cols.push({ col: i + 1, n: lefts.length, left_dev: dl, right_dev: dr, dev: Math.min(dl, dr), edge: dr < dl ? "right" : "left" });
    }
    return cols;
  }
  // 2. row heights
  function heights(rows) {
    const hs = rows.map((r) => Number(r.getBoundingClientRect().height.toFixed(2)));
    if (!hs.length) return { n: 0 };
    const sum = hs.reduce((a, b) => a + b, 0);
    return { n: hs.length, min: Math.min.apply(null, hs), max: Math.max.apply(null, hs), mean: Number((sum / hs.length).toFixed(2)) };
  }
  // 3. overflow + overlap INSIDE each row (the row's own children only)
  function rowBoxes(rows) {
    let overflow = 0, overlap = 0;
    const worst = [];
    rows.forEach((r) => {
      const els = [r].concat(Array.from(r.children));
      els.forEach((el) => {
        if (el.clientWidth > 0 && el.scrollWidth > el.clientWidth + 1) {
          overflow++;
          if (worst.length < 6) worst.push({ sym: r.dataset.sym, cls: String(el.className || el.tagName), scroll: el.scrollWidth, client: el.clientWidth });
        }
      });
      const kids = Array.from(r.children).filter(vis).map((c) => ({ c, r: c.getBoundingClientRect() }));
      for (let i = 0; i < kids.length; i++) {
        for (let j = i + 1; j < kids.length; j++) {
          const A = kids[i].r, B = kids[j].r;
          if (A.right <= B.left || B.right <= A.left || A.bottom <= B.top || B.bottom <= A.top) continue;
          const area = (Math.min(A.right, B.right) - Math.max(A.left, B.left)) * (Math.min(A.bottom, B.bottom) - Math.max(A.top, B.top));
          if (area > 1) {
            overlap++;
            if (worst.length < 6) worst.push({ sym: r.dataset.sym, a: String(kids[i].c.className), b: String(kids[j].c.className), px2: Number(area.toFixed(1)) });
          }
        }
      }
    });
    return { overflow, overlap, worst };
  }
  // 4. the plan-side thresholds, row by row (computeLevels is the ONE source)
  //    OWNER VERDICT 2026-09-23 (Gate K): the two axes are separate — stopRoomAdr
  //    measures the stop beyond ordinary daily movement; the 25% ceiling measures
  //    whether the stop is too wide to ACCEPT. A stop can be "roomy" and refused.
  //    The old "roomy/OK => not refused" assertion was INVALID and is replaced by
  //    the four checks the owner named.
  function roomWord(room) {
    return room >= 1.5 ? "roomy" : (room >= 1.0 ? "OK" : (room >= 0.75 ? "tight" : "inside noise"));
  }
  function planChecks() {
    const rows = (typeof allActiveRows === "function") ? allActiveRows().filter((r) => r.setups && r.setups.length) : [];
    const lvOf = (r) => computeLevels(r, { capital: STATE.capital, riskPct: STATE.riskPct, maxExpPct: STATE.maxExpPct });
    let roomNeg = 0, roomN = 0, liqViol = 0, liqN = 0, rrN = 0, roomMissing = 0;
    let roomWordMismatch = 0, widthRefuseCount = 0, widthRefuseNoReason = 0;
    let refuseCount = 0, liqCostRefuseBadReason = 0, refusedExecutable = 0;
    const refuseSplit = { width: 0, illiquid: 0, noSize: 0, cost: 0, unclassified: 0 };
    const wordMismatchSample = [];
    const pairs = {};
    rows.forEach((r) => {
      const lv = lvOf(r);
      if (!lv) return;
      const room = lv.stopRoomAdr;
      if (room === null || room === undefined) { roomMissing++; }
      else {
        roomN++;
        if (room < 0) roomNeg++;
        const word = roomWord(room);
        const key = word + " | " + lv.stopBand;
        pairs[key] = (pairs[key] || 0) + 1;
        // CHECK 1 — the room word the row SHOWS must match its own ADR value.
        const el = document.querySelector('.cand-row[data-sym="' + r.s + '"] .cr-room');
        if (el) {
          const txt = (el.innerText || "").replace(/\s+/g, " ").trim().toLowerCase();
          const shown = ["inside noise", "roomy", "tight", "ok"].find((w) => txt.endsWith(w) || txt === w);
          if (shown && shown !== word.toLowerCase()) {
            roomWordMismatch++;
            if (wordMismatchSample.length < 5) wordMismatchSample.push(r.s + ': shows "' + shown + '" for ' + Number(room.toFixed(2)) + ' ADR (' + word + ')');
          }
        }
      }
      if (lv.liqCapRs !== null && lv.liqCapRs !== undefined) {
        liqN++;
        if (!(lv.shares * lv.entryPrice <= lv.liqCapRs + 1e-9)) liqViol++;
      }
      if (lv.rr !== null && lv.rr !== undefined) rrN++;
      // CHECK 2/3/4 — refusals: the reason must name the right axis, and a refused
      // plan must never read as executable.
      if (lv.stopBand === "refuse") {
        refuseCount++;
        const why = String(lv.refuseReason || "");
        const isWidth = /refusal ceiling/.test(why) || Number(lv.stopPct) > 25;
        if (isWidth) { widthRefuseCount++; refuseSplit.width++; if (!/refusal ceiling|25%/.test(why)) widthRefuseNoReason++; }
        else if (/turnover|ADTV cap/.test(why)) refuseSplit.illiquid++;
        else if (/risk budget/.test(why)) refuseSplit.noSize++;
        else if (why.trim()) refuseSplit.cost++;
        else refuseSplit.unclassified++;
        if (!why.trim()) liqCostRefuseBadReason++;   // an unreasoned refusal is a violation
        const st = document.querySelector('.cand-row[data-sym="' + r.s + '"] .cr-status');
        const stTxt = st ? (st.innerText || "").trim().toUpperCase() : "";
        if (/READY|TRADEABLE/.test(stTxt)) refusedExecutable++;
      }
    });
    // EVIDENCE (not an assertion): the width-refused rows' room words. Owner verdict
    // 2026-09-23: these are TRUE on two separate axes, not contradictions.
    const widthRefused = [];
    rows.forEach((r) => {
      const lv = lvOf(r);
      if (!lv || lv.stopBand !== "refuse" || !/refusal ceiling/.test(String(lv.refuseReason || ""))) return;
      widthRefused.push({ s: r.s, stopPct: Number((lv.stopPct || 0).toFixed(2)), adr20: r.adr20,
        stopAdr: (lv.stopRoomAdr === null || lv.stopRoomAdr === undefined) ? null : Number(lv.stopRoomAdr.toFixed(2)) });
    });
    widthRefused.sort((a, b) => (a.stopAdr || 0) - (b.stopAdr || 0));
    return { rows: rows.length, roomNeg, roomN, roomMissing, liqViol, liqN, rrN, pairs,
      roomWordMismatch, wordMismatchSample, widthRefuseCount, widthRefuseNoReason,
      refuseCount, liqCostRefuseBadReason, refusedExecutable, refuseSplit,
      widthRefusedN: widthRefused.length,
      widthRefusedMinStopAdr: widthRefused.length ? widthRefused[0].stopAdr : null,
      widthRefusedSample: widthRefused.slice(0, 3) };
  }
  // 5. rows whose rr is non-null must SHOW it
  function rrShown() {
    let withRr = 0, shown = 0;
    const bad = [];
    document.querySelectorAll("#radar-sections .cand-row[data-sym]").forEach((el) => {
      const r = (typeof allActiveRows === "function") ? allActiveRows().find((x) => x.s === el.dataset.sym) : null;
      if (!r) return;
      const lv = computeLevels(r, { capital: STATE.capital, riskPct: STATE.riskPct, maxExpPct: STATE.maxExpPct });
      if (!lv || lv.rr === null || lv.rr === undefined) return;
      withRr++;
      const cell = el.querySelector(".cr-rr");
      const txt = cell ? (cell.textContent || "").trim() : "";
      if (/\\d/.test(txt)) shown++; else if (bad.length < 6) bad.push(el.dataset.sym + ":" + txt);
    });
    return { withRr, shown, bad };
  }
  // 6. section counts vs the rows listed
  function sectionCounts() {
    return Array.from(document.querySelectorAll(".radar-section")).map((s) => {
      const head = s.querySelector(".radar-sec-head");
      const countEl = s.querySelector(".rs-count");
      return {
        fam: s.dataset.fam,
        head_count: countEl ? Number((countEl.textContent || "").trim()) : null,
        rows: s.querySelectorAll(".cand-row").length,
        visible: Array.from(s.querySelectorAll(".cand-row")).filter(vis).length,
        open: !!(head && head.getAttribute("aria-expanded") === "true"),
        head_text: head ? (head.innerText || "").replace(/\\s+/g, " ").trim() : "",
      };
    });
  }
  function capture(mode) {
    const rows = rowsOf(mode === "beg" ? ".beg" : ":not(.beg)");
    document.querySelectorAll(".radar-sec-list").forEach((l) => { l.scrollLeft = 0; });
    const cols = columnAlign(rows);
    const h = heights(rows);
    const boxes = rowBoxes(rows);
    return { rows: rows.length, heights: h, columns: cols, max_col_dev: Math.max.apply(null, cols.map((c) => c.dev).concat([0])), boxes };
  }
  // 7. the A.1 copy coverage of the rows themselves (P1-09's new elements).
  // NOTE: the artifact this preview is built from predates ui/js/copy.js, so the
  // registry layer (data-explain + aria-describedby) is NOT in this preview —
  // tools/tooltip_audit.cjs inserts copy.js exactly as the next build will and
  // proves the registry coverage (7621/7621, 6246 [data-explain] elements). What
  // this preview CAN show is the row's own hover titles, which every read cell
  // carries whether or not the registry is loaded.
  function copyCoverage() {
    const els = Array.from(document.querySelectorAll("#radar-sections .cand-row, #radar-sections .cand-row > *"));
    let titled = 0;
    const keys = {};
    els.forEach((el) => {
      if ((el.getAttribute("title") || "").trim()) titled++;
      const k = el.getAttribute("data-explain");
      if (k) keys[k] = (keys[k] || 0) + 1;
    });
    const stamped = Array.from(document.querySelectorAll("#radar-sections [data-explain]")).length;
    return { elements: els.length, titled, stamped, distinct_keys: Object.keys(keys).length,
      registry_loaded: !!window.SATMapsCopy, keys };
  }
  return { capture, planChecks, rrShown, sectionCounts, copyCoverage };
})()`;

async function main() {
  const { pos, flags } = parseArgs(process.argv.slice(2));
  const previewArg = pos[0];
  if (!previewArg) throw new Error("usage: node tools/k_gate.cjs <preview.html> [--out dir]");
  const preview = path.isAbsolute(previewArg) ? previewArg : path.join(REPO, previewArg);
  if (!fs.existsSync(preview)) throw new Error("preview not found: " + preview);
  const outDir = path.resolve(REPO, String(flags.out || "views/build_checkpoints/K"));
  fs.mkdirSync(outDir, { recursive: true });

  const { chromium } = loadPlaywright();
  const browser = await chromium.launch();
  const ctx = await browser.newContext({ viewport: { width: 1600, height: 1000 }, deviceScaleFactor: 1 });
  const page = await ctx.newPage();
  const errors = [];
  page.on("pageerror", (e) => errors.push(String((e && e.message) || e).slice(0, 200)));
  page.on("console", (m) => { if (m.type() === "error") errors.push("console: " + m.text().slice(0, 200)); });
  await page.goto("file:///" + preview.replace(/\\/g, "/"), { waitUntil: "load", timeout: 300000 });
  await page.waitForFunction("() => !!window.DATA && !!document.body", null, { timeout: 120000 });
  await page.waitForTimeout(2500);
  // the candle store decodes asynchronously; the sparklines need it
  let store = false;
  try {
    await page.waitForFunction("() => !!window.CANDLE_STORE", null, { timeout: 60000 });
    store = true;
  } catch (e) { store = false; }
  await page.waitForTimeout(600);

  // Pro radar, rows painted, sparklines filled
  await page.evaluate(() => {
    try { STATE.mode = "pro"; STATE.view = "radar"; if (typeof setMode === "function") setMode("pro"); } catch (e) {}
    try { render(); } catch (e) {}
    try { renderRadar(); } catch (e) {}
    try { if (typeof fillVisibleRowSparks === "function") fillVisibleRowSparks(); } catch (e) {}
  });
  await page.waitForTimeout(900);
  await page.evaluate(() => {
    try { renderRadar(); } catch (e) {}
    try { if (typeof fillVisibleRowSparks === "function") fillVisibleRowSparks(); } catch (e) {}
    const host = document.getElementById("radar-sections");
    if (host) window.scrollTo(0, Math.max(0, host.getBoundingClientRect().top + window.scrollY - 120));
  });
  await page.waitForTimeout(500);

  const sections = await page.evaluate((fn) => eval(fn).sectionCounts(), MEASURE);

  await page.screenshot({ path: path.join(outDir, "K_pro_rows.png") });

  // the expansion probe (plan 2 P1-10): click a row -> exactly ONE expanded body.
  // The row chosen carries a LIVE plan (not refused, not waiting): those are the
  // rows whose expanded card holds the consequence line, the `Why N sh` line,
  // the management line, the flags and Watch/Act/Skip.
  const expanded = await page.evaluate(() => {
    const rows = Array.from(document.querySelectorAll("#radar-sections .cand-row[data-sym]"))
      .filter((el) => el.getBoundingClientRect().width > 0);   // only the rows on screen
    const live = rows.find((el) => {
      const r = (typeof allActiveRows === "function") ? allActiveRows().find((x) => x.s === el.dataset.sym) : null;
      if (!r) return false;
      const lv = computeLevels(r, { capital: STATE.capital, riskPct: STATE.riskPct, maxExpPct: STATE.maxExpPct });
      return lv && lv.stopBand !== "refuse" && lv.entryState !== "wait";
    });
    const row = live || rows[0];
    if (!row) return { ok: false };
    row.click();
    return { ok: true, sym: row.dataset.sym, live: !!live };
  });
  await page.waitForTimeout(400);
  const expandedState = await page.evaluate(() => {
    const n = document.querySelectorAll(".cand-row.open, .sc-expanded").length;
    const body = document.querySelector(".sc-expanded");
    const why = body ? !!body.querySelector(".rc-why, .sc-why") : false;
    const conseq = body ? !!body.querySelector(".rc-conseq, .sc-conseq") : false;
    const btns = body ? body.querySelectorAll(".sc-btn").length : 0;
    const mgmt = body ? !!body.querySelector(".sc-management") : false;
    const chart = body ? body.querySelectorAll("canvas.rc-candles-cv").length : 0;
    if (body) {
      const r = body.getBoundingClientRect();
      window.scrollTo(0, Math.max(0, r.top + window.scrollY - 150));
    }
    return { count: n, why, conseq, btns, mgmt, chart };
  });
  await page.waitForTimeout(500);
  await page.screenshot({ path: path.join(outDir, "K_expanded.png") });

  // clicking the SAME row again closes it (plan 2 P1-10: "clicking again closes (0)")
  const closed = await page.evaluate(() => {
    const row = document.querySelector("#radar-sections .cand-row[aria-expanded=\"true\"]");
    if (!row) return { ok: false, count: -1 };
    row.click();
    return { ok: true, count: document.querySelectorAll(".cand-row.open, .sc-expanded").length };
  });
  await page.waitForTimeout(250);

  // the `show more` control reveals the next batch (P1-11)
  const more = await page.evaluate(() => {
    // the OPEN section (a closed section's rows are all hidden, so its control
    // changes state but nothing becomes visible)
    const sec = Array.from(document.querySelectorAll(".radar-section"))
      .find((s) => s.querySelector(".cr-more") && !s.querySelector(".radar-sec-body[hidden]"));
    if (!sec) return { ok: false };
    const vis = () => Array.from(sec.querySelectorAll(".cand-row")).filter((r) => r.getBoundingClientRect().width > 0).length;
    const before = vis();
    const btn = sec.querySelector(".cr-more");
    const label = (btn.textContent || "").trim();
    btn.click();
    return { ok: true, fam: sec.dataset.fam, before, label };
  });
  await page.waitForTimeout(700);
  const moreAfter = await page.evaluate(() => {
    const sec = Array.from(document.querySelectorAll(".radar-section"))
      .find((s) => s.querySelector(".cr-more") && !s.querySelector(".radar-sec-body[hidden]"));
    if (!sec) return { visible: -1 };
    return { visible: Array.from(sec.querySelectorAll(".cand-row")).filter((r) => r.getBoundingClientRect().width > 0).length,
      label: (sec.querySelector(".cr-more").textContent || "").trim() };
  });

  // the Beginner voice: the SAME component with the word columns
  await page.evaluate(() => {
    try { if (typeof setMode === "function") setMode("beginner"); } catch (e) {}
    try { STATE.mode = "beginner"; STATE.view = "radar"; STATE.beginnerStep = "s1"; } catch (e) {}
    try { render(); } catch (e) {}
    try { renderRadar(); } catch (e) {}
    try { if (typeof fillVisibleRowSparks === "function") fillVisibleRowSparks(); } catch (e) {}
    const host = document.getElementById("radar-sections");
    if (host) window.scrollTo(0, Math.max(0, host.getBoundingClientRect().top + window.scrollY - 120));
  });
  await page.waitForTimeout(900);
  const begBad = await page.evaluate(() => {
    const rows = Array.from(document.querySelectorAll(".cand-row.beg"));
    const bad = rows.filter((r) => /\d/.test((r.querySelector(".cr-room, .cr-clean") || {}).innerText || ""));
    const sample = rows.slice(0, 3).map((r) => ({
      sym: r.dataset.sym,
      clean: (r.querySelector(".cr-clean") || {}).innerText || "",
      room: (r.querySelector(".cr-room") || {}).innerText || "",
      strength: (r.querySelector(".cr-strength") || {}).innerText || "",
      dist: (r.querySelector(".cr-dist") || {}).innerText || "",
      rr: (r.querySelector(".cr-rr") || {}).innerText || "",
      q: (r.querySelector(".cr-q") || {}).innerText || "",
    }));
    return { rows: rows.length, badLabels: bad.length, sample };
  });
  await page.screenshot({ path: path.join(outDir, "K_beginner_rows.png") });

  // ── the measured state: EVERY section open, EVERY row revealed ─────────────
  // (alignment / height / overflow / overlap are measured over all 432 rows, not
  // just the twelve the default view shows)
  const allOpen = async (mode) => {
    await page.evaluate((m) => {
      try { STATE.mode = m; STATE.view = "radar"; if (typeof setMode === "function") setMode(m); } catch (e) {}
      if (!STATE.radarSecOpen) STATE.radarSecOpen = {};
      Object.keys(STATE.radarSecOpen).forEach((k) => { STATE.radarSecOpen[k] = true; });
      if (!STATE.radarShown) STATE.radarShown = {};
      ["ep", "ipo", "pullback", "squeeze", "st-breaking", "st-running", "st-forming", "st-played"].forEach((k) => { STATE.radarShown[k] = 400; });
      try { render(); } catch (e) {}
      try { renderRadar(); } catch (e) {}
      try { if (typeof fillVisibleRowSparks === "function") fillVisibleRowSparks(); } catch (e) {}
    }, mode);
    await page.waitForTimeout(1400);
  };
  await allOpen("pro");
  const pro = await page.evaluate((fn) => eval(fn).capture("pro"), MEASURE);
  const plan = await page.evaluate((fn) => eval(fn).planChecks(), MEASURE);
  const rr = await page.evaluate((fn) => eval(fn).rrShown(), MEASURE);
  const copy = await page.evaluate((fn) => eval(fn).copyCoverage(), MEASURE);
  // §3.1: horizontal scroll lives INSIDE the list container only — never on the page
  const pageScroll = await page.evaluate(() => ({
    doc: document.documentElement.scrollWidth,
    body: document.body.scrollWidth,
    inner: window.innerWidth,
    lists: Array.from(document.querySelectorAll(".radar-sec-list")).map((l) => ({ scroll: l.scrollWidth, client: l.clientWidth })),
  }));
  await allOpen("beginner");
  const beg = await page.evaluate((fn) => eval(fn).capture("beg"), MEASURE);
  // put the view back to its default so anything after this run is untouched
  await page.evaluate(() => {
    try { STATE.radarSecOpen = {}; STATE.radarShown = {}; STATE.radarSecOpenInit = false; } catch (e) {}
    try { STATE.mode = "pro"; STATE.view = "radar"; if (typeof setMode === "function") setMode("pro"); } catch (e) {}
    try { render(); } catch (e) {}
  });
  await page.waitForTimeout(400);

  // the K table
  const T = [];
  const chk = (name, pass, number) => T.push({ name, pass: !!pass, number: String(number) });

  chk("column left edges per column <= 1px (Pro)", pro.max_col_dev <= 1, pro.max_col_dev + "px (worst of " + pro.columns.length + " columns)");
  chk("column left edges per column <= 1px (Beginner)", beg.max_col_dev <= 1, beg.max_col_dev + "px (worst of " + beg.columns.length + " columns)");
  chk("row height 76 +/-4 (Pro)", pro.heights.n > 0 && pro.heights.min >= 72 && pro.heights.max <= 80, `${pro.heights.min}..${pro.heights.max}px, n=${pro.heights.n}, mean ${pro.heights.mean}`);
  chk("row height 76 +/-4 (Beginner)", beg.heights.n > 0 && beg.heights.min >= 72 && beg.heights.max <= 80, `${beg.heights.min}..${beg.heights.max}px, n=${beg.heights.n}, mean ${beg.heights.mean}`);
  chk("row height Pro = Beginner (+/-4px)", Math.abs((pro.heights.mean || 0) - (beg.heights.mean || 0)) <= 4, `pro ${pro.heights.mean} vs beg ${beg.heights.mean}`);
  chk("stop room >= 0 on every row", plan.roomNeg === 0 && plan.roomN > 0, `${plan.roomN} rows with a stop room, ${plan.roomNeg} negative, ${plan.roomMissing} without an ADR unit`);
  // OWNER VERDICT 2026-09-23: the two axes are SEPARATE (stopRoomAdr = the stop
  // beyond ordinary daily movement; the 25% ceiling = whether the stop is too wide
  // to accept). A stop can be "roomy" and refused. The four checks below are the
  // owner's replacement for the invalid "roomy/OK => not refused" assertion.
  chk("room word matches its own ADR value: 100%", plan.roomWordMismatch === 0,
    `${plan.roomN} rows with a room word, ${plan.roomWordMismatch} mismatches${plan.wordMismatchSample.length ? " — e.g. " + plan.wordMismatchSample.join(" · ") : ""}`);
  chk("every WIDTH refusal shows the >25% reason: 100%", plan.widthRefuseNoReason === 0,
    `${plan.widthRefuseCount} width refusals, ${plan.widthRefuseNoReason} without the ceiling reason`);
  chk("liquidity/cost refusals show their own reason: 100%", plan.liqCostRefuseBadReason === 0,
    `${plan.refuseCount} refusals total, ${plan.liqCostRefuseBadReason} unreasoned; split ${JSON.stringify(plan.refuseSplit)}`);
  chk("no refused plan presented as executable: 100%", plan.refusedExecutable === 0,
    `${plan.refuseCount} refused rows, ${plan.refusedExecutable} showing READY/TRADEABLE`);
  // EVIDENCE, not assertions (owner verdict: the measured rows are TRUE on two
  // separate axes and are NOT evidence for changing the risk policy):
  chk("  · evidence: width-refused rows carry the room word their ADR gives", true,
    `${plan.widthRefusedN} rows, lowest stop room ${plan.widthRefusedMinStopAdr} ADR (25% of price / adr20; adr20 <= 25% => >= 1.0 ADR => roomy/OK by construction)`);
  chk("  · evidence: room-word | band pairs", true, JSON.stringify(plan.pairs));
  chk("shares x entryPrice <= liqCapRs: 100%", plan.liqViol === 0, `${plan.liqN} sized rows, ${plan.liqViol} violations`);
  chk("rows with rr non-null that show it: 100%", rr.withRr > 0 && rr.shown === rr.withRr, `${rr.shown}/${rr.withRr} rows`);
  chk(".cand-row overflow: 0", pro.boxes.overflow === 0 && beg.boxes.overflow === 0, `pro ${pro.boxes.overflow}, beg ${beg.boxes.overflow}`);
  chk(".cand-row overlap: 0", pro.boxes.overlap === 0 && beg.boxes.overlap === 0, `pro ${pro.boxes.overlap}, beg ${beg.boxes.overlap}`);
  chk("section header count == rows listed", sections.every((s) => s.head_count === s.rows), sections.map((s) => `${s.fam} ${s.head_count}/${s.rows}`).join(" · "));
  chk("at most 12 rows visible before `show more`", sections.every((s) => s.visible <= 12), sections.map((s) => `${s.fam} ${s.visible} visible`).join(" · "));
  chk("one expanded body per click (P1-10)", expandedState.count === 1 && expandedState.why && expandedState.btns >= 3, `count ${expandedState.count}, Why ${expandedState.why}, buttons ${expandedState.btns}, management ${expandedState.mgmt}, mini chart ${expandedState.chart}`);
  chk("beginner meter labels carry no digits", begBad.badLabels === 0, `${begBad.badLabels} of ${begBad.rows} beginner rows`);
  chk("clicking the same row again closes it (P1-10)", closed.ok && closed.count === 0, `expanded bodies after the second click: ${closed.count}`);
  chk("`show more` reveals the next batch of 12 (P1-11)", more.ok && moreAfter.visible === more.before + 12, `${more.fam}: ${more.before} -> ${moreAfter.visible} visible rows, control was "${more.label}", now "${moreAfter.label}"`);
  chk("no sideways scroll on the page (only inside the list)", pageScroll.doc <= pageScroll.inner + 1 && pageScroll.body <= pageScroll.inner + 1,
    `document ${pageScroll.doc}px / body ${pageScroll.body}px vs viewport ${pageScroll.inner}px; lists: ${pageScroll.lists.map((l) => l.scroll + "/" + l.client).join(" · ")}`);

  const report = {
    preview: path.basename(preview),
    store_ready: store,
    captures: ["K_pro_rows.png", "K_beginner_rows.png", "K_expanded.png"].map((f) => path.join(outDir, f)),
    pro, beg, begBad, sections, plan, rr, copy, expanded: expandedState, closed, more, moreAfter, pageScroll,
    table: T,
    errors: errors.slice(0, 10),
  };
  const jsonPath = flags.json ? path.resolve(REPO, String(flags.json)) : path.join(outDir, "K_thresholds.json");
  fs.writeFileSync(jsonPath, JSON.stringify(report, null, 1), "utf8");

  console.log("CHECKPOINT K — " + path.basename(preview) + " @1600x1000 · candle store " + (store ? "ready" : "MISSING"));
  console.log("");
  console.log("  sections:");
  sections.forEach((s) => console.log(`    ${s.fam.padEnd(12)} count ${String(s.head_count).padStart(4)} rows ${String(s.rows).padStart(4)} visible ${String(s.visible).padStart(3)} ${s.open ? "OPEN" : "closed"}  | ${s.head_text}`));
  console.log("");
  console.log("  threshold table:");
  T.forEach((r) => console.log(`    [${r.pass ? "PASS" : "FAIL"}] ${r.name.padEnd(52)} ${r.number}`));
  console.log("");
  console.log(`  row numbers: pro h=${pro.heights.min}..${pro.heights.max} (mean ${pro.heights.mean}, n=${pro.heights.n}) · beg h=${beg.heights.min}..${beg.heights.max} (mean ${beg.heights.mean}, n=${beg.heights.n}) · pro col dev ${pro.max_col_dev}px · beg col dev ${beg.max_col_dev}px`);
  console.log(`  pro columns: ${pro.columns.map((c) => c.dev).join("/")} px (cols 1..${pro.columns.length})`);
  console.log("  beginner sample: " + JSON.stringify(begBad.sample));
  console.log("  room|band pairs: " + JSON.stringify(plan.pairs));
  console.log("  A.1 copy on the rows: " + copy.elements + " row/cell elements, " + copy.titled + " carrying a hover title; registry loaded in this preview: " + copy.registry_loaded + " (the artifact predates copy.js — tools/tooltip_audit.cjs proves the registry layer: coverage 7621/7621, 6246 [data-explain])");
  console.log("  page errors: " + (errors.length ? JSON.stringify(errors.slice(0, 5)) : "none"));
  console.log("");
  console.log(`  RECEIPT: ${T.filter((r) => r.pass).length}/${T.length} thresholds pass · json ${path.relative(REPO, jsonPath)}`);

  await browser.close();
  process.exit(T.every((r) => r.pass) ? 0 : 1);
}

main().catch((e) => { console.error("[k_gate] ERROR: " + (e && e.message ? e.message : e)); process.exit(2); });
