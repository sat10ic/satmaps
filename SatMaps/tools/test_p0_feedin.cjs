// tools/test_p0_feedin.cjs — P0 visual feed-in acceptance suite.
// Spec: design/REPORT_VISUAL_AUDIT_20260920.md §P0 (1 Themes matrix, 2 ACT sheets,
// 3 Name chart-first, 4 Tonight HAND > FILE).
//
// Written BEFORE the implementation (TDD): every assertion here fails on the pre-P0
// prototype and passes only when the feed-in is real. Behaviour is asserted from the
// frozen payload, never from a screenshot.
//
//   node tools/test_p0_feedin.cjs
"use strict";

const path = require("path");
const SATMAPS = path.resolve(__dirname, "..");
const NM = path.resolve(SATMAPS, "..", "unidesk_terminal", "node_modules");
const { chromium } = require(path.join(NM, "playwright"));

let passed = 0;
let failed = 0;

function assert(cond, msg) {
  if (cond) { console.log("  [PASS] " + msg); passed++; }
  else { console.error("  [FAIL] " + msg); failed++; }
}

const PAGE = "file:///" + path.join(SATMAPS, "design", "prototype", "rts_game.html").replace(/\\/g, "/");

async function run() {
  console.log("=== RUNNING P0 VISUAL FEED-IN TESTS ===\n");

  const browser = await chromium.launch();
  const page = await browser.newPage({ viewport: { width: 1920, height: 1080 }, colorScheme: "light" });
  const errs = [];
  page.on("pageerror", (e) => errs.push(String(e.message || e)));

  await page.goto(PAGE, { waitUntil: "load" });
  await page.waitForSelector('body[data-ready="true"]', { timeout: 12000 });
  const ack = await page.$("#brief-ack");
  if (ack && (await ack.isVisible())) { await ack.click(); await page.waitForTimeout(150); }

  // ---------------------------------------------------------------- (1) THEMES
  console.log("--- P0.1 THEMES: SEARCHED, GROUPED RS MATRIX ---");
  await page.evaluate(() => window.__RTS_API.setScreen("map"));
  await page.waitForTimeout(250);

  const payload = await page.evaluate(() => ({
    industries: window.RTS.territories.length,
    leaves: window.RTS.territories.reduce((n, t) => n + ((t.sub_territories && t.sub_territories.length) || 1), 0),
    members: window.RTS.units.length,
    names: window.RTS.units.map((u) => u.symbol),
    roster: window.RTS.roster.slice()
  }));

  const themes0 = await page.evaluate(() => {
    const host = document.getElementById("theme-heat");
    const vis = (el) => !!(el && el.getClientRects().length);
    /* AMENDED 2026-09-21 (attr-satmaps-themes-fix-20260921-195): the class no longer ships - the
       atlas is visible again; the selector stays class-agnostic so this probe keeps working. */
    const atlasWrap = document.querySelector(".map-wrap");
    return {
      hasHost: !!host,
      search: !!document.querySelector("[data-theme-search]"),
      searchTag: (document.querySelector("[data-theme-search]") || {}).tagName || null,
      matrix: !!document.querySelector("[data-matrix]"),
      groups: document.querySelectorAll("[data-group]").length,
      rows: document.querySelectorAll("[data-matrix-row]").length,
      cells: document.querySelectorAll("[data-cell]").length,
      leaders: document.querySelectorAll("[data-leader]").length,
      swatches: document.querySelectorAll("[data-swatch]").length,
      chips: document.querySelectorAll("#theme-heat .th-chip").length,
      legendText: (document.querySelector("[data-legend-note]") || {}).textContent || "",
      atlasVisible: atlasWrap ? !!(atlasWrap.getClientRects().length && atlasWrap.getBoundingClientRect().width > 8) : false,
      matrixH: document.querySelector("[data-matrix]") ? document.querySelector("[data-matrix]").getBoundingClientRect().height : 0,
      emptyBand: host ? host.getBoundingClientRect().height : 0
    };
  });

  assert(themes0.hasHost && themes0.search && themes0.searchTag === "INPUT",
    "themes.1 search input present in the theme surface");
  assert(themes0.matrix === true, "themes.1 grouped RS matrix rendered in the empty lower half");
  assert(themes0.groups === payload.industries,
    "themes.1 one sticky group label per industry from the payload (" + themes0.groups + "/" + payload.industries + ")");
  assert(themes0.rows === payload.leaves,
    "themes.1 one matrix row per sub-industry from the payload (" + themes0.rows + "/" + payload.leaves + ")");
  assert(themes0.cells === payload.members,
    "themes.1 one unlabeled RS cell per constituent, no invented cells (" + themes0.cells + "/" + payload.members + ")");
  assert(themes0.leaders >= 6 && themes0.leaders <= 8, "themes.1 6-8 named leaders only (" + themes0.leaders + ")");
  assert(themes0.swatches === 5, "themes.1 five-swatch RS63 legend (" + themes0.swatches + ")");
  assert(themes0.chips === 0, "themes.1 the hundreds-of-chips treatment is gone (" + themes0.chips + " chips)");
  /* AMENDED 2026-09-21 (attr-satmaps-themes-fix-20260921-195): inverted. The V00F realign shipped
     the atlas sr-only and this very assertion blessed it ("no isometric map on the visible theme
     surface") - the campaign map was hidden from the product while every gate stayed green. The
     owner caught it. The atlas now ships VISIBLE at its authored scale. */
  assert(themes0.atlasVisible === true,
    "themes.1 the isometric atlas is VISIBLE on the theme surface (" + JSON.stringify(themes0.atlasVisible) + ")");
  assert(themes0.emptyBand > 0 && themes0.matrixH >= 200,
    "themes.1 the matrix occupies the previously blank lower half (" + Math.round(themes0.emptyBand) + "px band)");

  // search filters real rows only
  const search = await page.evaluate(async () => {
    const input = document.querySelector("[data-theme-search]");
    if (!input) return { rows: -1, count: "", restored: -1 };
    input.focus();
    input.value = "pharma";
    input.dispatchEvent(new Event("input", { bubbles: true }));
    await new Promise((r) => setTimeout(r, 120));
    const rows = document.querySelectorAll("[data-matrix-row]").length;
    const count = (document.querySelector("[data-matrix-count]") || {}).textContent || "";
    input.value = "";
    input.dispatchEvent(new Event("input", { bubbles: true }));
    await new Promise((r) => setTimeout(r, 120));
    return { rows, count, restored: document.querySelectorAll("[data-matrix-row]").length };
  });
  assert(search.rows >= 1 && search.rows < payload.leaves && search.restored === payload.leaves,
    "themes.2 search narrows the matrix to real matches and clears back (" + search.rows + " -> " + search.restored + ")");
  assert(/rows/i.test(search.count) && /\d/.test(search.count),
    "themes.2 result count is stated (" + JSON.stringify(search.count) + ")");

  // persistent selection + SHOW CONSTITUENTS
  const sel = await page.evaluate(async () => {
    const row = document.querySelector("[data-matrix-row]");
    if (!row) return { rowName: null, selText: "", selText2: "", constituents: [], railText: "", stillSelected: 0 };
    const rowName = row.getAttribute("data-name");
    row.dispatchEvent(new MouseEvent("click", { bubbles: true }));
    await new Promise((r) => setTimeout(r, 150));
    const selText = (document.querySelector("[data-selection]") || {}).textContent || "";
    const btn = document.querySelector("[data-show-constituents]");
    if (btn) { btn.click(); await new Promise((r) => setTimeout(r, 150)); }
    const constituents = Array.from(document.querySelectorAll("[data-constituent]")).map((el) => el.getAttribute("data-constituent"));
    window.__RTS_API.setScreen("stack");
    await new Promise((r) => setTimeout(r, 150));
    window.__RTS_API.setScreen("map");
    await new Promise((r) => setTimeout(r, 200));
    const selText2 = (document.querySelector("[data-selection]") || {}).textContent || "";
    const rail = document.querySelector("#inspector-body");
    return {
      rowName, selText, selText2,
      constituents,
      railText: rail ? rail.innerText.replace(/\s+/g, " ").slice(0, 400) : "",
      stillSelected: Array.from(document.querySelectorAll("[data-matrix-row]")).filter((r) => r.getAttribute("data-selected") === "true").length
    };
  });
  assert(sel.selText.indexOf(sel.rowName) !== -1 && /RS63/.test(sel.selText),
    "themes.3 selection states the name and RS63 (" + JSON.stringify(sel.selText.slice(0, 70)) + ")");
  assert(sel.selText2 === sel.selText && sel.stillSelected === 1,
    "themes.3 selection persists across re-render and screen change");
  assert(sel.constituents.length >= 1 && sel.constituents.every((s) => payload.names.indexOf(s) !== -1),
    "themes.4 SHOW CONSTITUENTS lists real constituent symbols (" + sel.constituents.join(",") + ")");
  assert(/constituent/i.test(sel.railText), "themes.4 right rail carries theme summary then constituents");

  const leaders = await page.evaluate(() => Array.from(document.querySelectorAll("[data-leader]")).map((b) => ({
    name: b.getAttribute("data-leader"), rs: b.getAttribute("data-rs"), rsTxt: b.textContent
  })));
  const rsReal = await page.evaluate((names) => {
    const by = {};
    window.RTS.units.forEach((u) => { by[u.symbol] = u; });
    const terr = window.RTS.territories;
    const out = {};
    terr.forEach((t) => { out[t.name] = t.median_rs63_pp; (t.sub_territories || []).forEach((s) => { out[s.name] = s.median_rs63_pp != null ? s.median_rs63_pp : t.median_rs63_pp; }); });
    return out;
  });
  assert(leaders.length >= 6 && leaders.length <= 8 && leaders.every((l) => l.rs !== null && l.rs !== "" && String(rsReal[l.name]) === String(l.rs)),
    "themes.5 every leader carries its real RS63 from the payload, nothing rounded into a fabrication");

  // ---------------------------------------------------------------- (2) STAMP SHEETS
  console.log("\n--- P0.2 STAMP: ACT GATED ON ENTRY + EXIT SHEETS ---");
  await page.evaluate(() => { window.__RTS_API.setScreen("stack"); window.__RTS_STATE.pinned = "SANSERA"; window.__RTS_API.setScreen("stack"); });
  await page.waitForTimeout(250);

  const sheets = await page.evaluate(() => {
    const ent = document.querySelector('[data-sheet="entry"]');
    const ex = document.querySelector('[data-sheet="exit"]');
    const fields = (root) => Array.from(root ? root.querySelectorAll("[data-field]") : []).map((el) => ({
      key: el.getAttribute("data-field"),
      state: el.getAttribute("data-state"),
      value: el.getAttribute("data-value"),
      text: el.innerText
    }));
    const btns = Array.from(document.querySelectorAll("#commandbar .cmdbtn"));
    const compEl = document.querySelector("[data-plan-complete]");
    return {
      entry: !!ent, exit: !!ex,
      entryFields: fields(ent), exitFields: fields(ex),
      widths: btns.map((b) => Math.round(b.getBoundingClientRect().width)),
      disabled: btns.map((b) => ({ cmd: b.getAttribute("data-cmd"), d: b.disabled })),
      review: (document.querySelector("[data-review-sentence]") || {}).textContent || "",
      complete: compEl ? compEl.getAttribute("data-plan-complete") : null
    };
  });

  assert(sheets.entry && sheets.exit, "act.1 ENTRY and EXIT sheets render in STAMP before the commands");
  const eKeys = sheets.entryFields.map((f) => f.key), xKeys = sheets.exitFields.map((f) => f.key);
  ["basis", "trigger", "buffer", "no-chase", "expiry", "gap", "liquidity"].forEach((k) => {
    assert(eKeys.indexOf(k) !== -1, "act.1 ENTRY sheet declares field " + k);
  });
  ["level", "invalidation", "gap-stop", "failed-breakout", "time-stop", "target-mode", "target"].forEach((k) => {
    assert(xKeys.indexOf(k) !== -1, "act.2 EXIT sheet declares field " + k);
  });
  const targetF = sheets.exitFields.filter((f) => f.key === "target")[0] || {};
  const gapF = sheets.entryFields.filter((f) => f.key === "gap")[0] || {};
  assert(/[\u2014]/.test(targetF.value || "") && /INCOMPLETE|UNAVAILABLE/.test(targetF.state),
    "act.2 TARGET em dash reads INCOMPLETE or UNAVAILABLE (" + targetF.state + ")");
  assert(/[\u2014]/.test(gapF.value || "") && /INCOMPLETE|UNAVAILABLE/.test(gapF.state),
    "act.2 GAP em dash reads INCOMPLETE or UNAVAILABLE (" + gapF.state + ")");
  const fixedFieldChoosers = await page.evaluate(() => document.querySelectorAll('[data-sheet] button[data-field="target"], [data-sheet] button[data-field="gap"]').length);
  assert(fixedFieldChoosers === 0, "act.2 TARGET / GAP are not a choice: no picker renders for them");

  const d = sheets.disabled.reduce((a, b) => (a[b.cmd] = b.d, a), {});
  assert(d.act === true, "act.3 ACT is disabled while the sheets are incomplete");
  assert(d.watch === false && d.skip === false, "act.3 WATCH and SKIP stay live");
  assert(sheets.widths.length === 3 && Math.max.apply(null, sheets.widths) - Math.min.apply(null, sheets.widths) <= 2,
    "act.3 WATCH / ACT / SKIP carry equal weight (" + sheets.widths.join("/") + "px)");
  assert(/missing/i.test(sheets.review) && /basis/i.test(sheets.review),
    "act.3 the review sentence lists the missing fields in text");
  assert(sheets.complete === "false", "act.3 the plan is declared incomplete before the sheets are filled");

  const completed = await page.evaluate(async () => {
    const click = async (sel) => { const b = document.querySelector(sel); if (b) { b.click(); await new Promise((r) => setTimeout(r, 90)); return true; } return false; };
    const picked = [];
    if (await click('[data-sheet="entry"] [data-opt="CONDITIONAL"]')) picked.push("basis");
    if (await click('[data-sheet="exit"] [data-opt="MECHANICAL"]')) picked.push("invalidation");
    if (await click('[data-sheet="exit"] [data-opt="EXIT"]')) picked.push("failed-breakout");
    if (await click('[data-sheet="exit"] [data-opt="NO-FIXED-TARGET"]')) picked.push("target-mode");
    const act = document.querySelector('#commandbar .cmdbtn[data-cmd="act"]');
    const compEl = document.querySelector("[data-plan-complete]");
    return {
      picked,
      complete: compEl ? compEl.getAttribute("data-plan-complete") : null,
      actDisabled: act ? act.disabled : null,
      review: (document.querySelector("[data-review-sentence]") || {}).textContent || ""
    };
  });
  assert(completed.picked.length === 4, "act.4 every gated field is a real, pickable choice (" + completed.picked.join(",") + ")");
  assert(completed.complete === "true" && completed.actDisabled === false,
    "act.4 ACT enables only once ENTRY and EXIT are complete");
  assert(!/missing/i.test(completed.review), "act.4 the completed review sentence has no missing fields");

  const stamped = await page.evaluate(async () => {
    document.querySelector('#commandbar .cmdbtn[data-cmd="act"]').click();
    await new Promise((r) => setTimeout(r, 200));
    const stamp = document.querySelector("[data-stamp-rule]");
    const plan = window.__RTS_STATE.plans.SANSERA || null;
    return {
      stampText: stamp ? stamp.textContent : "",
      plan: plan ? { planType: plan.planType, status: plan.status, sheets: plan.sheets || null } : null,
      positions: Object.prototype.hasOwnProperty.call(window.__RTS_STATE, "positions"),
      decisions: window.__RTS_STATE.decisions.map((x) => x.action + ":" + x.symbol)
    };
  });
  assert(/STAMPED/i.test(stamped.stampText) && /ENTRY/.test(stamped.stampText) && /EXIT/.test(stamped.stampText),
    "act.5 ACT stamps the plan rule on Tonight (" + JSON.stringify(stamped.stampText.slice(0, 80)) + ")");
  assert(stamped.plan && stamped.plan.sheets && stamped.plan.sheets.complete === true,
    "act.5 the locked plan carries the completed ENTRY/EXIT sheet");
  assert(stamped.positions === false, "act.5 ACT records a hypothetical plan only: no position state exists");

  // ---------------------------------------------------------------- (3) NAME
  console.log("\n--- P0.3 NAME: CHART-FIRST DOSSIER ---");
  await page.evaluate(() => { window.__RTS_STATE.pinned = "SANSERA"; window.__RTS_API.setScreen("dossier"); });
  await page.waitForTimeout(300);

  const name = await page.evaluate(() => {
    const sw = document.querySelector("[data-name-switcher]");
    const namesBtn = sw ? Array.from(sw.querySelectorAll("[data-name-switch]")) : [];
    const evidence = document.getElementById("dossier-evidence");
    const order = evidence ? Array.from(evidence.children).map((el) => el.className || el.tagName) : [];
    const pane = document.querySelector(".price-pane");
    const paneBox = pane ? pane.getBoundingClientRect() : null;
    const gutterLabels = Array.from(document.querySelectorAll("[data-gutter] text")).map((t) => Number(t.getAttribute("y")));
    const volBand = document.querySelector('[data-band="vol"]');
    const dateBand = document.querySelector('[data-band="dates"]');
    const dates = document.querySelectorAll("[data-date-label]");
    const bars = document.querySelectorAll("[data-bar='body']").length;
    const chart = document.querySelector("svg.price-line");
    return {
      switcher: namesBtn.length,
      names: namesBtn.map((b) => b.getAttribute("data-name-switch")),
      order,
      chartBox: paneBox ? { top: Math.round(paneBox.top), bottom: Math.round(paneBox.bottom) } : null,
      viewBox: chart ? chart.getAttribute("viewBox") : null,
      gutterLabels, gutterCount: gutterLabels.length,
      volText: volBand ? volBand.textContent : "",
      dateBand: !!dateBand, dates: dates.length,
      bars
    };
  });

  const firstProse = name.order.findIndex((c) => /ev-block|tier/.test(c));
  const chartIdx = name.order.findIndex((c) => /price-pane/.test(c));
  assert(name.switcher === 3 && name.names.indexOf("SANSERA") !== -1,
    "name.1 three-name switcher carries the hand into the Name screen (" + name.names.join("/") + ")");
  assert(name.switcher === 3, "name.1 exactly three names, not a picker of everything");
  const pageHeight = 1080;
  const bottomFromPage = await page.evaluate(() => {
    const pane = document.querySelector(".price-pane");
    const r = pane.getBoundingClientRect();
    return Math.round(r.bottom + window.scrollY);
  });
  assert(chartIdx !== -1 && firstProse !== -1 && chartIdx < firstProse,
    "name.2 the full chart renders ABOVE the prose in the evidence column (chart@" + chartIdx + " prose@" + firstProse + ")");
  assert(bottomFromPage <= pageHeight, "name.2 the chart closes inside the first 1080px fold (" + bottomFromPage + "px)");
  assert(/^0 0 900 /.test(name.viewBox || ""), "name.3 the chart uses the declared ~900px pane (" + name.viewBox + ")");
  assert(name.gutterCount >= 3 && name.gutterLabels.every((y) => Number.isFinite(y)),
    "name.3 right price gutter carries labelled levels (" + name.gutterCount + ")");
  const sorted = name.gutterLabels.slice().sort((a, b) => a - b);
  const minGap = sorted.length > 1 ? Math.min.apply(null, sorted.slice(1).map((v, i) => Math.round((v - sorted[i]) * 10) / 10)) : 99;
  assert(minGap >= 14, "name.3 gutter labels never collide (min gap " + minGap + "px)");
  assert(/VOL/.test(name.volText) && name.dateBand && name.dates >= 2 && name.dates <= 5,
    "name.4 labelled VOL band and sparse dates (" + name.dates + " date labels)");
  assert(name.bars > 0, "name.4 OHLC bars still drawn from the frozen store (" + name.bars + " bodies)");

  const swapped = await page.evaluate(async () => {
    const b = document.querySelector('[data-name-switch="BAFNAPH"]');
    if (b) { b.click(); await new Promise((r) => setTimeout(r, 250)); }
    return {
      pinned: window.__RTS_STATE.pinned,
      pane: (document.querySelector(".price-pane") || {}).getAttribute
        ? document.querySelector(".price-pane").getAttribute("data-price-pane") : null
    };
  });
  assert(swapped.pinned === "BAFNAPH" && swapped.pane === "BAFNAPH",
    "name.5 switching the name re-renders that name's facts and chart");

  const cardChecks = await page.evaluate(() => {
    const card = document.getElementById("dossier-card");
    const uc = Array.from(document.querySelectorAll(".uc-actions .cmdbtn")).map((b) => ({ cmd: b.getAttribute("data-cmd"), d: b.disabled, t: b.title || "" }));
    return {
      portraitGone: card ? !card.querySelector("[data-portrait]") : null,
      uc
    };
  });
  const ucd = cardChecks.uc.reduce((a, b) => (a[b.cmd] = b.d, a), {});
  assert(cardChecks.portraitGone === true,
    "name.6 the redundant price-line thumbnail is gone from the facts card (the bars already carry price)");
  assert(ucd.act === true && ucd.watch === false && ucd.skip === false,
    "name.6 dossier ACT obeys the same incomplete-sheet gate as the command bar");

  // ---------------------------------------------------------------- (4) TONIGHT
  console.log("\n--- P0.4 TONIGHT: HAND > FILE, COMPARE RAIL ---");
  await page.evaluate(() => window.__RTS_API.setScreen("stack"));
  await page.waitForTimeout(250);

  const tonight = await page.evaluate(() => {
    const roster = document.querySelector(".roster-col").getBoundingClientRect();
    const file = document.querySelector(".ladder-col").getBoundingClientRect();
    const rail = document.querySelector("[data-compare-rail]");
    const railRows = rail ? Array.from(rail.querySelectorAll("[data-rail-row]")) : [];
    const rows = document.querySelectorAll("#roster .roster-row");
    const ticketW = rows.length ? Math.round(rows[0].getBoundingClientRect().width) : 0;
    const fileRows = Array.from(document.querySelectorAll("#ladder .pillar-row")).map((r) => Math.round(r.getBoundingClientRect().height));
    return {
      rosterTop: Math.round(roster.top), rosterH: Math.round(roster.height),
      fileTop: Math.round(file.top), fileH: Math.round(file.height),
      rail: !!rail,
      railRows: railRows.map((r) => ({ sym: r.getAttribute("data-rail-row"), fields: Array.from(r.querySelectorAll("[data-rail-field]")).map((f) => f.getAttribute("data-rail-field")), text: r.innerText.replace(/\s+/g, " ").trim() })),
      ticketW,
      fileRows,
      rosterNames: Array.from(rows).map((r) => r.getAttribute("data-unit"))
    };
  });

  assert(tonight.rosterTop < tonight.fileTop, "tonight.1 HAND renders above FILE");
  assert(tonight.rosterH > tonight.fileH,
    "tonight.1 HAND is the larger surface (hand " + tonight.rosterH + "px > file " + tonight.fileH + "px)");
  assert(tonight.ticketW >= 240 && tonight.ticketW <= 280,
    "tonight.2 tickets stay at the declared 260px width (" + tonight.ticketW + "px)");
  assert(tonight.rail && tonight.railRows.length === Math.min(3, tonight.rosterNames.length),
    "tonight.2 the empty right of HAND carries a COMPARE rail (" + tonight.railRows.length + " rows)");
  const railOk = tonight.railRows.every((r) =>
    ["px", "pivot", "stop", "to-pivot", "rvol"].every((k) => r.fields.indexOf(k) !== -1) && !/—/.test(r.text));
  assert(railOk, "tonight.2 the rail states PX / PIVOT / STOP / TO-PIVOT / RVOL, never a dash-filled column");
  assert(tonight.fileRows.length === 6 && Math.max.apply(null, tonight.fileRows) <= 34,
    "tonight.3 FILE is compact: six one-line rows, tallest " + Math.max.apply(null, tonight.fileRows) + "px");

  // ---------------------------------------------------------------- parked boundaries
  console.log("\n--- PARKED BOUNDARIES UNCHANGED ---");
  const parked = await page.evaluate(() => ({
    flag: window.DeskContracts.PARKED_PERSONAL_POSITION_MANAGEMENT_ENABLED,
    scarcity: window.DeskContracts.computePortfolioScarcity("BEAR", [], {}).supply.availability,
    supplyCap: Object.prototype.hasOwnProperty.call(window.DeskContracts.computePortfolioScarcity("BEAR", [], {}).supply, "cap"),
    positions: Object.prototype.hasOwnProperty.call(window.__RTS_STATE, "positions"),
    t0: document.querySelectorAll("#roster .roster-row [data-tier='t0']").length
  }));
  assert(parked.flag === false, "parked.1 PARKED_PERSONAL_POSITION_MANAGEMENT_ENABLED stays false (V91/V96 parked)");
  assert(parked.scarcity === "UNAVAILABLE" && parked.supplyCap === false, "parked.1 scarcity keeps failing closed");
  assert(parked.positions === false, "parked.1 no position state on the default path");

  assert(errs.length === 0, "runtime: zero page errors across the whole feed-in (" + errs.slice(0, 2).join(" | ") + ")");

  await browser.close();
  console.log("\n=== P0 FEED-IN: " + passed + " PASSED, " + failed + " FAILED ===");
  if (failed > 0) process.exit(1);
}

run().catch((e) => { console.error("P0 test runner crashed:", e); process.exit(1); });
