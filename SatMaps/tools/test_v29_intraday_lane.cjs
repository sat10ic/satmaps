// tools/test_v29_intraday_lane.cjs — V29 INTRADAY LANE acceptance (engine + store + module + WIRING).
// attribution-id: attr-satmaps-v29-20260920-191
// Canonical pair: design/SPEC_INTRADAY_LIVE_20260920.md (host spec, acceptance 1-7) +
// design/Manas_Strong_Start_Busted_Deterministic_LLM_Spec_v2.md (rule framework). Node acceptance:
// design/BUILD_GRAPH_V2.md sec V29.
//
// What it proves, end to end and from real artifacts (the page is loaded from file://, nothing is
// injected — every script is a page script after the wiring slice):
//   0. artifacts: design/data/intraday_fixtures.json sha256 == the sha the frozen store records;
//      design/prototype/rts_intraday.js within its declared byte budget and performing no
//      fetch/read/storage call; the module and the engine free of vault access.
//   1. store == JSON: every declared key of the JSON is field-for-field identical in the shipped
//      store (order-insensitive canonical form), and the store carries exactly three extra keys.
//   2. WIRED: rts_game.html carries the intraday script tags in file order, the INTRADAY LANE nav
//      tab (id="nav-intraday", verbatim label) and #screen-intraday + #intraday-body; the page
//      defines window.RTS_INTRADAY / window.DeskIntradayEngine / window.DeskIntraday and 'intraday'
//      is a route (number key 6, letter key I).
//   3. engine states vs fixtures: every fixture's declared expect.state (and reason_rule/flags)
//      is what the engine returns, recomputed here from the frozen store.
//   4. the 6 fixed mismatches (documented in the engine header): opening_rvol on the store's 3-dp
//      grid, the two stop_pct values computed from the UNROUNDED entry/stop and reconciled to the
//      store's 6-dp grid (STORE-GRID-01, with features.stop_pct_raw kept), and the spot base gates
//      (never-held-above-VWAP rejects before the tightness gate; a held-but-wide base is
//      SPOT_LOW_QUALITY / max_base_range_pct).
//   5. no lookahead: every fixture re-decided on every truncated series reproduces the decision at
//      that bar exactly (state/reason/flags/levels/as_of), and inputs_used never names a bar the
//      decision could not have read.
//   6. config audit: every numeric threshold is a config read, every entry is tagged UNCALIBRATED,
//      and the engine's numeric literals are exactly its declared allowlist — no literal is a rule
//      threshold and none equals a numeric value in the config store (the single overlap, 3, is
//      documented as the tuple's low-column index / display precision).
//   7. provenance separation: every declared context-gate case reports upgraded=false, the
//      permission ladder is downgrade-only (permission never above the neutral permission), and
//      V29-CONFLICT-01 holds: max_gap_pct 0.10 is a HARD gate (ss-rejected-max-gap) while
//      gap_preferred_max_pct 0.05 is a FLAG + one-step downgrade only (ss-gap-extended still
//      decides SS_TRIGGERED).
//   8. the screen: accessible names on every row, zero inline styles, no colour-only cue, no
//      score/rank/confidence word, and ZERO order controls (no button/input/select/anchor).
//   9. the parked-live banner: LIVE MODE UNAVAILABLE (V95 PARKED) + fixtures-only, in words, on
//      the banner and in its accessible name.
//  10. off-basket honesty: the off-basket name renders NOT_TRACKED_LIVE with the store's own words
//      ("not tracked live") — never a blank, never an invented row.
//  11. WIRED route: the nav tab opens the screen (only it visible, aria-selected), the number key
//      and the letter key open it, the wired screen renders the same rows as the synthetic mount.
//
//   node tools/test_v29_intraday_lane.cjs < /dev/null
"use strict";

const path = require("path");
const fs = require("fs");
const crypto = require("crypto");
const SATMAPS = path.resolve(__dirname, "..");
const NM = path.resolve(SATMAPS, "..", "unidesk_terminal", "node_modules");
const { chromium } = require(path.join(NM, "playwright"));

const PAGE_FILE = path.join(SATMAPS, "design", "prototype", "rts_game.html");
const STORE_JS = path.join(SATMAPS, "design", "prototype", "rts_intraday.js");
const ENGINE_JS = path.join(SATMAPS, "design", "prototype", "modules", "desk_intraday_engine.js");
const MODULE_JS = path.join(SATMAPS, "design", "prototype", "modules", "desk_intraday.js");
const FIXTURES_JSON = path.join(SATMAPS, "design", "data", "intraday_fixtures.json");

let pass = 0, fail = 0;
function ok(cond, msg) {
  if (cond) { console.log("  [PASS] " + msg); pass++; }
  else { console.error("  [FAIL] " + msg); fail++; }
}
/* order-insensitive canonical form (python/json key order is not a contract) */
function canon(o) {
  if (Array.isArray(o)) return "[" + o.map(canon).join(",") + "]";
  if (o && typeof o === "object") {
    return "{" + Object.keys(o).sort().map((k) => JSON.stringify(k) + ":" + canon(o[k])).join(",") + "}";
  }
  return JSON.stringify(o);
}
function sha256(buf) { return crypto.createHash("sha256").update(buf).digest("hex"); }
const FORBIDDEN = /\b(score|scored|scores|ranking|rank|ranked|confidence|conviction)\b/i;

function readStoreFromJs() {
  const src = fs.readFileSync(STORE_JS, "utf8");
  const m = src.match(/window\.RTS_INTRADAY = (\{[\s\S]*\});\s*$/);
  if (!m) throw new Error("rts_intraday.js: window.RTS_INTRADAY assignment not found");
  return { store: JSON.parse(m[1]), bytes: Buffer.byteLength(src, "utf8") };
}
/* the engine under node, for the pure-logic assertions (the page re-checks the same functions) */
function engineInNode() {
  const w = {};
  const src = fs.readFileSync(ENGINE_JS, "utf8");
  new Function("window", src)(w);
  if (!w.DeskIntradayEngine) throw new Error("engine did not attach window.DeskIntradayEngine");
  return w.DeskIntradayEngine;
}

async function run() {
  console.log("=== RUNNING V29 INTRADAY LANE TESTS (engine + store + module + wiring) ===\n");
  const json = JSON.parse(fs.readFileSync(FIXTURES_JSON, "utf8"));
  const { store, bytes } = readStoreFromJs();
  const E = engineInNode();
  const pageText = fs.readFileSync(PAGE_FILE, "utf8");

  // ---------------------------------------------------------------- 0. artifacts
  const jsonSha = sha256(fs.readFileSync(FIXTURES_JSON));
  ok(store.source_sha256 === jsonSha && store.source_file === "design/data/intraday_fixtures.json",
    "sha: the store records the live sha256 of design/data/intraday_fixtures.json (" + jsonSha.slice(0, 16) + "…)");
  ok(store.attribution_id === "attr-satmaps-v29-20260920-191" && json.attribution_id === store.attribution_id,
    "artifact: attribution-id " + store.attribution_id + " on both the js store and the json source");
  ok(bytes <= store.payload_budget_bytes,
    "payload: rts_intraday.js " + bytes + " B within the declared " + store.payload_budget_bytes + " B budget");
  ok(!/fetch\(|XMLHttpRequest|readFileSync|require\(|importScripts|localStorage|sessionStorage/.test(fs.readFileSync(STORE_JS, "utf8")),
    "no runtime access: rts_intraday.js performs no fetch/read/storage call");
  ok(!/fetch\(|XMLHttpRequest|readFileSync|require\(|importScripts|trading-brain/.test(fs.readFileSync(MODULE_JS, "utf8").replace(/^[\s\S]*?\*\//, "")),
    "no runtime vault access: desk_intraday.js (code, header aside) references no vault path and performs no fetch/read");
  ok(!/document\.|window\.document|localStorage/.test(fs.readFileSync(ENGINE_JS, "utf8").replace(/^[\s\S]*?\*\//, "").replace(/window\.DeskIntradayEngine/g, "")),
    "purity: the engine touches no DOM API outside the window attachment");

  // ---------------------------------------------------------------- 1. store == JSON
  const jsonKeys = Object.keys(json);
  const mismatch = jsonKeys.filter((k) => canon(store[k]) !== canon(json[k]));
  ok(mismatch.length === 0, "store == JSON: every declared key is field-for-field identical (" + jsonKeys.length + " keys, " + mismatch.length + " mismatches)");
  const extra = Object.keys(store).filter((k) => jsonKeys.indexOf(k) === -1).sort();
  ok(canon(extra) === canon(["payload_budget_bytes", "source_file", "source_sha256"]),
    "store == JSON: the shipped store carries exactly the three provenance keys beyond the source (" + extra.join(", ") + ")");
  ok(store.fixtures.length === 21 && store.context_gate_cases.length === 13 && store.named_absences.length === 7,
    "store: 21 fixture series, 13 context-gate cases, 7 named absences");

  // ---------------------------------------------------------------- 2. WIRED
  const storeIdx = pageText.indexOf('<script src="rts_intraday.js"></script>');
  const guruIdx = pageText.indexOf('<script src="rts_guru.js"></script>');
  const engineIdx = pageText.indexOf('<script src="modules/desk_intraday_engine.js"></script>');
  const modIdx = pageText.indexOf('<script src="modules/desk_intraday.js"></script>');
  const guruModIdx = pageText.indexOf('<script src="modules/desk_guru.js"></script>');
  ok(storeIdx !== -1 && guruIdx !== -1 && storeIdx > guruIdx,
    "WIRED: rts_intraday.js script tag present, in file order after rts_guru.js");
  ok(engineIdx !== -1 && modIdx !== -1 && guruModIdx !== -1 && engineIdx > guruModIdx && modIdx > engineIdx,
    "WIRED: modules/desk_intraday_engine.js + modules/desk_intraday.js present, in file order after modules/desk_guru.js");
  ok(/<section[^>]*id="screen-intraday"[^>]*>/.test(pageText) && /id="nav-intraday"[^>]*>INTRADAY LANE</.test(pageText) &&
    /id="intraday-body"/.test(pageText),
    "WIRED: #screen-intraday section + #nav-intraday tab carrying the verbatim label INTRADAY LANE + #intraday-body");
  const navStrip = pageText.slice(pageText.indexOf('id="screen-nav"'), pageText.indexOf("</nav>"));
  ok(navStrip.indexOf('id="nav-guru"') !== -1 && navStrip.indexOf('id="nav-intraday"') !== -1 &&
    navStrip.indexOf('id="nav-guru"') < navStrip.indexOf('id="nav-intraday"') &&
    navStrip.indexOf('id="nav-intraday"') < navStrip.indexOf('data-screen="events"'),
    "WIRED: the INTRADAY LANE tab sits after GURU FILE and before Events in the tab strip");
  const gameJs = fs.readFileSync(path.join(SATMAPS, "design", "prototype", "rts_game.js"), "utf8");
  ok(/var ROUTES = \[[^\]]*'guru', 'intraday', 'events'/.test(gameJs),
    "WIRED: 'intraday' sits right after 'guru' in ROUTES (the number keys stay in nav order)");
  ok(/state\.screen === 'intraday' && DeskIntraday\) DeskIntraday\.renderLane\(\$\('intraday-body'\)\)/.test(gameJs) &&
    (gameJs.match(/DeskIntraday\.renderLane/g) || []).length >= 2,
    "WIRED: renderAll() and renderActiveRoute() both dispatch the intraday lane");
  ok(/if \(k === 'i'\) \{ e\.preventDefault\(\); setScreen\('intraday'/.test(gameJs),
    "WIRED: the letter key (I) opens the lane");
  const css = fs.readFileSync(path.join(SATMAPS, "design", "prototype", "rts_app.css"), "utf8");
  ok(/\.si-screen\b/.test(css) && /\.si-row\b/.test(css) && /\.si-banner\b/.test(css) && /border-radius: 0/.test(css.slice(css.indexOf(".si-screen"))),
    "WIRED: the si-* style block exists (radius 0, existing tokens only)");
  ok(!/#[0-9a-fA-F]{3,6}\b/.test(css.slice(css.indexOf(".si-screen"))),
    "WIRED: the si-* block introduces no hex colour of its own (existing tokens only)");

  // ---------------------------------------------------------------- 3. engine states vs fixtures
  const decisions = E.decideAll(store, {});
  const byId = new Map(decisions.map((d) => [d.fixture_id, d]));
  const stateBad = [], ruleBad = [], flagBad = [];
  store.fixtures.forEach((fx) => {
    const d = byId.get(fx.id);
    if (!d || d.state !== fx.expect.state) stateBad.push(fx.id + " want " + fx.expect.state + " got " + (d && d.state));
    if (fx.expect.reason_rule !== undefined && (!d || d.reason_rule !== fx.expect.reason_rule)) ruleBad.push(fx.id);
    if (fx.expect.flags !== undefined && canon(d.flags) !== canon(fx.expect.flags)) flagBad.push(fx.id + " " + JSON.stringify(d.flags));
  });
  ok(stateBad.length === 0, "states: all " + store.fixtures.length + " declared fixture states are what the engine returns (" + JSON.stringify(stateBad.slice(0, 3)) + ")");
  ok(ruleBad.length === 0 && flagBad.length === 0,
    "states: declared reason_rule + flags match on every fixture (" + JSON.stringify(ruleBad.concat(flagBad).slice(0, 3)) + ")");
  const statesSeen = [...new Set(decisions.map((d) => d.state))].sort();
  ok(statesSeen.length >= 9, "states: the lane reaches " + statesSeen.length + " distinct states (" + statesSeen.join(", ") + ")");

  // ---------------------------------------------------------------- 4. the 6 fixed mismatches
  const ss = byId.get("ss-triggered");
  ok(ss.features.opening_rvol === 1.683 && ss.features.opening_rvol_raw === 101000 / 60000,
    "fix 1: opening_rvol is the store's 3-dp value 1.683 (unrounded ratio 1.6833333 kept in features.opening_rvol_raw)");
  ok(ss.stop_pct === 0.007856 && Math.abs(ss.features.stop_pct_raw - (101.85 - 101.05) / 101.85) < 1e-12,
    "fix 2: ss stop_pct == store 0.007856, computed from the UNROUNDED entry/stop (raw " + ss.features.stop_pct_raw + ")");
  const bt = byId.get("busted-triggered");
  ok(bt.stop_pct === 0.011192 && Math.abs(bt.features.stop_pct_raw - (bt.entry - bt.stop) / bt.entry) < 1e-12,
    "fix 3: busted stop_pct == store 0.011192, computed from the UNROUNDED entry/stop (raw " + bt.features.stop_pct_raw + ")");
  ok(Math.abs(ss.entry - 101.85) < 1e-9 && Math.abs(ss.stop - 101.05) < 1e-9 &&
    Math.abs(bt.entry - 214.45) < 1e-9 && Math.abs(bt.stop - 212.05) < 1e-9,
    "fix 2/3: the displayed levels are the store's levels (101.85/101.05 and 214.45/212.05)");
  const slq = byId.get("spot-low-quality-base");
  ok(slq.state === "SPOT_LOW_QUALITY" && slq.reason_rule === "max_base_range_pct" &&
    canon(slq.flags) === canon(["base_range_over_max"]),
    "fix 4/5: spot-low-quality-base -> SPOT_LOW_QUALITY / max_base_range_pct / base_range_over_max (" +
    slq.features.base_range_pct + " > " + E.val(store.config, "spot_burst.max_base_range_pct") + ")");
  const srv = byId.get("spot-rejected-below-vwap");
  ok(srv.state === "SPOT_REJECTED" && srv.reason_rule === "base_bars_above_vwap_ratio" && srv.features.base_bars_above_vwap === 0,
    "fix 6: spot-rejected-below-vwap (no base bar above VWAP) -> SPOT_REJECTED / base_bars_above_vwap_ratio");
  ok(slq.features.base_bars_above_vwap > 0 && slq.features.base_bars_above_vwap_ratio < E.val(store.config, "spot_burst.min_base_bars_above_vwap_ratio"),
    "fix 4/5: the wide base DID hold above VWAP for some bars, so the tightness gate is the reason (no gate order is violated)");

  // ---------------------------------------------------------------- 5. no lookahead
  let reruns = 0;
  const divergences = [];
  store.fixtures.forEach((fx) => {
    const seriesKey = fx.inputs && fx.inputs.bars_1m ? "bars_1m" : (fx.inputs && fx.inputs.bars_15m ? "bars_15m" : null);
    if (!seriesKey) return;
    const bars = fx.inputs[seriesKey];
    for (let k = 0; k < bars.length; k++) {
      const truncated = JSON.parse(JSON.stringify(fx));
      truncated.inputs[seriesKey] = bars.slice(0, k + 1);
      const a = E.decide(fx, store.config, { basket: store.basket, until: k });
      const b = E.decide(truncated, store.config, { basket: store.basket });
      reruns++;
      const same = a.state === b.state && a.reason_rule === b.reason_rule && canon(a.flags) === canon(b.flags) &&
        a.entry === b.entry && a.stop === b.stop && a.stop_pct === b.stop_pct && a.as_of === b.as_of;
      if (!same) divergences.push(fx.id + "@" + k);
      const limit = bars[k][0];
      const future = (a.inputs_used || []).filter((t) => bars.map((x) => x[0]).indexOf(t) > k);
      if (future.length) divergences.push(fx.id + "@" + k + ":read-future");
      /* an off-basket name computes nothing at all (the basket gate returns before any bar is read),
         so it carries no as_of and no inputs_used - that is the honest behaviour, not a lookahead. */
      if (a.state !== "NOT_TRACKED_LIVE" && a.as_of !== limit) divergences.push(fx.id + "@" + k + ":as_of");
      if (a.state === "NOT_TRACKED_LIVE" && (a.as_of !== null || (a.inputs_used || []).length !== 0))
        divergences.push(fx.id + "@" + k + ":off-basket-read-bars");
    }
  });
  ok(reruns > 0 && divergences.length === 0,
    "no lookahead: " + reruns + " truncated re-runs reproduce the decision at that bar exactly (" + JSON.stringify(divergences.slice(0, 3)) + ")");
  ok(decisions.every((d) => d.no_order_sent === true && d.entry === null || d.no_order_sent === true),
    "no order path: every decision carries no_order_sent=true (entry/stop are display levels only)");

  // ---------------------------------------------------------------- 6. config audit + literals
  const audit = E.configAudit(store.config);
  const numeric = audit.filter((t) => t.numeric);
  ok(audit.length === 42 && numeric.length === 27,
    "config audit: " + audit.length + " entries, " + numeric.length + " numeric (" + audit.length + "/" + numeric.length + ")");
  ok(audit.every((t) => t.tag === "UNCALIBRATED"),
    "config audit: every entry is tagged UNCALIBRATED (" + audit.length + "/" + audit.length + ")");
  ok(E.uncalibratedCount(store.config) === numeric.length,
    "config audit: uncalibratedCount() == the numeric entry count (" + numeric.length + ")");
  const engineSrc = fs.readFileSync(ENGINE_JS, "utf8").replace(/^[\s\S]*?\*\//, "").replace(/\/\*[\s\S]*?\*\//g, "").replace(/\/\/[^\n]*/g, "");
  const lits = [...new Set((engineSrc.match(/(?<![\w.$])\d+(?:\.\d+)?(?:e-?\d+)?/g) || []).map(Number))].sort((a, b) => a - b);
  const allow = E.LITERAL_ALLOWLIST.slice().sort((a, b) => a - b);
  ok(canon(lits) === canon(allow),
    "literals: the engine's numeric literals are exactly the declared allowlist (" + lits.join(",") + ")");
  const cfgNums = [...new Set(audit.filter((t) => t.numeric).map((t) => t.value))];
  const collisions = lits.filter((l) => cfgNums.indexOf(l) !== -1);
  ok(canon(collisions) === canon([3]),
    "literals: no literal is a rule threshold — the only value shared with the config store is 3, documented as the OHLC tuple's low-column index / display precision (" + collisions.join(",") + ")");
  const configPaths = audit.map((t) => t.key);
  ok(decisions.some((d) => d.thresholds_used.length > 0) &&
    decisions.every((d) => d.thresholds_used.every((t) => configPaths.indexOf(t.key) !== -1)),
    "config audit: every threshold a decision used is a recorded config read, never a literal");

  // ---------------------------------------------------------------- 7. provenance separation
  const gates = E.gateAll(store, {});
  ok(gates.length === 13 && gates.every((g) => g.upgraded === false),
    "provenance: all " + gates.length + " context-gate cases report upgraded=false (a context read never upgrades a trigger)");
  const ladder = E.PERMISSION_LADDER;
  const rose = gates.filter((g) => {
    const neutral = E.permissionOf(byId.get(g.fixture_id) || { state: g.trigger_state, flags: [] });
    return ladder.indexOf(g.permission) > ladder.indexOf(neutral);
  });
  ok(rose.length === 0, "provenance: the ladder is downgrade-only — no case ends above its neutral permission (" + rose.length + ")");
  const gateExpect = store.context_gate_cases.filter((c) => {
    const g = gates.filter((x) => x.case_id === c.id)[0];
    return !g || g.permission !== c.expect.permission || canon(g.downgrades) !== canon(c.expect.downgrades);
  });
  ok(gateExpect.length === 0, "provenance: every gate case matches its declared permission + downgrades (" + JSON.stringify(gateExpect.slice(0, 2).map((c) => c.id)) + ")");
  const maxGap = E.read(store.config, "strong_start.max_gap_pct");
  const prefGap = E.read(store.config, "strong_start.gap_preferred_max_pct");
  const rejectedMaxGap = byId.get("ss-rejected-max-gap");
  const extended = byId.get("ss-gap-extended");
  ok(maxGap.value === 0.1 && prefGap.value === 0.05 && rejectedMaxGap.state === "SS_REJECTED" &&
    rejectedMaxGap.reason_rule === "max_gap_pct",
    "V29-CONFLICT-01: max_gap_pct " + maxGap.value + " is a HARD gate (ss-rejected-max-gap -> SS_REJECTED / max_gap_pct)");
  ok(extended.state === "SS_TRIGGERED" && canon(extended.flags) === canon(["gap_extended"]) &&
    extended.permission_under_neutral_context === "REDUCED" && extended.gap_pct === undefined,
    "V29-CONFLICT-01: gap_preferred_max_pct " + prefGap.value + " is downgrade-only (ss-gap-extended stays SS_TRIGGERED, flag gap_extended, neutral permission REDUCED)");
  const extGate = gates.filter((g) => g.fixture_id === "ss-gap-extended")[0];
  ok(!extGate || extGate.downgrades.every((x) => x.indexOf("gap_extended") !== -1 || x.indexOf("breadth") !== -1),
    "V29-CONFLICT-01: the extended-gap case never rewrites the trigger state, it only downgrades the permission");

  // ---------------------------------------------------------------- off-basket honesty (engine)
  const offBasket = byId.get("off-basket-name");
  ok(offBasket.state === "NOT_TRACKED_LIVE" && offBasket.features.off_basket_label === "not tracked live" &&
    offBasket.entry === null && offBasket.stop === null,
    "off-basket: OFFBASK1 -> NOT_TRACKED_LIVE / '" + offBasket.features.off_basket_label + "' and computes no level");
  ok(store.basket.declared_in_fixture.length === 20 && store.basket.size === 200,
    "off-basket: the fixture tape declares 20 of the " + store.basket.size + "-name live basket (the rest render 'not tracked live')");

  // ---------------------------------------------------------------- 8/9/10. the page
  const browser = await chromium.launch({ headless: true });
  const page = await browser.newPage({ viewport: { width: 1440, height: 900 }, colorScheme: "light" });
  const pageErrs = [];
  page.on("pageerror", (e) => pageErrs.push(e.message));
  await page.goto("file:///" + PAGE_FILE.replace(/\\/g, "/"), { waitUntil: "load" });
  await page.waitForSelector('body[data-ready="true"]');
  ok(pageErrs.length === 0, "boot: zero page errors on the real page (" + pageErrs.length + " " + JSON.stringify(pageErrs.slice(0, 2)) + ")");
  const pre = await page.evaluate(() => ({
    store: typeof window.RTS_INTRADAY, engine: typeof window.DeskIntradayEngine, module: typeof window.DeskIntraday,
    screen: !!document.getElementById("screen-intraday"), body: !!document.getElementById("intraday-body"),
    navTab: (function () { var b = document.getElementById("nav-intraday"); return b ? b.textContent : null; })(),
    routes: window.__RTS_API.routes()
  }));
  ok(pre.store === "object" && pre.engine === "object" && pre.module === "object" && pre.screen && pre.body &&
    pre.navTab === "INTRADAY LANE",
    "WIRED: the page itself boots RTS_INTRADAY + DeskIntradayEngine + DeskIntraday and the tab is '" + pre.navTab + "'");
  ok(pre.routes.indexOf("intraday") === pre.routes.indexOf("guru") + 1,
    "WIRED: 'intraday' sits right after 'guru' in ROUTES (" + pre.routes.join(",") + ")");

  // the synthetic mount: the module renders the store through the engine, page untouched
  const mount = await page.evaluate(() => {
    const host = document.createElement("div");
    host.id = "si-test-host";
    document.body.appendChild(host);
    const lane = window.DeskIntraday.create({ announce: function (m) { window.__SI_ANNOUNCE = m; } });
    lane.renderLane(host);
    const rows = Array.from(host.querySelectorAll("[data-si-fixture]"));
    return {
      rows: rows.length, gates: host.querySelectorAll("[data-si-gate]").length,
      cfg: host.querySelectorAll("[data-si-config-key]").length,
      na: host.querySelectorAll("[data-si-na]").length,
      naIds: Array.from(host.querySelectorAll("[data-si-na]")).map((n) => n.getAttribute("data-si-na")),
      banner: (host.querySelector("[data-si-banner]") || {}).textContent || "",
      bannerName: (host.querySelector("[data-si-banner]") || {}).getAttribute ? host.querySelector("[data-si-banner]").getAttribute("aria-label") : "",
      states: rows.map((r) => r.getAttribute("data-si-state")),
      off: rows.filter((r) => r.getAttribute("data-si-state") === "NOT_TRACKED_LIVE").map((r) => r.textContent).join(" "),
      announce: window.__SI_ANNOUNCE || "",
      names: rows.map((r) => r.getAttribute("aria-label") || ""),
      texts: rows.map((r) => r.textContent || ""),
      controls: host.querySelectorAll('button, input, select, textarea, a[href], [role="button"], [role="link"]').length,
      styled: host.querySelectorAll("[style]").length,
      colorish: Array.from(host.querySelectorAll("*")).filter((el) => /color|background|#[0-9a-f]{3,6}|rgb/i.test(el.getAttribute("style") || "")).length,
      colorClasses: Array.from(host.querySelectorAll("*")).filter((el) => /(^|[-_])(red|green|amber|yellow|blue|orange|colour|color)([-_]|$)/i.test(el.className || "")).length,
      scoreWords: (host.textContent.match(/\b(score|scored|scores|ranking|rank|ranked|confidence|conviction)\b/gi) || []).length,
      scoreAttrs: Array.from(host.querySelectorAll("*")).filter((el) =>
        Array.from(el.attributes).some((a) => /^data-(score|rank|confidence)/i.test(a.name))).length,
      lists: host.querySelectorAll("ul[role='list']").length,
      lis: host.querySelectorAll("ul[role='list'] > li").length,
      cfgCounts: (function () { var e = host.querySelector("[data-si-config-total]"); return e ? e.getAttribute("data-si-config-total") + "/" + e.getAttribute("data-si-config-numeric") + "/" + e.getAttribute("data-si-config-uncalibrated") : ""; })(),
      gatesUpgraded: Array.from(host.querySelectorAll("[data-si-gate]")).map((g) => g.getAttribute("data-si-gate-upgraded"))
    };
  });
  ok(mount.rows === store.fixtures.length && mount.gates === store.context_gate_cases.length &&
    mount.cfg === 42 && mount.na === store.named_absences.length,
    "screen: " + mount.rows + " decision rows, " + mount.gates + " gate rows, " + mount.cfg + " config rows, " + mount.na + " named-absence rows");
  ok(mount.naIds.indexOf("NA-V95-LIVE") !== -1,
    "screen: the V95 parked-live absence is visible in the UI (" + mount.naIds.join(", ") + ")");
  ok(canon(mount.states) === canon(decisions.map((d) => d.state)),
    "screen: the rendered states are the engine's states, in fixture order");
  ok(mount.cfgCounts === "42/27/27", "screen: the config panel prints 42 entries / 27 numeric / 27 UNCALIBRATED (" + mount.cfgCounts + ")");
  ok(mount.gatesUpgraded.every((x) => x === "false"), "screen: every gate row prints upgraded: false");
  ok(/LIVE MODE UNAVAILABLE \(V95 PARKED\)/.test(mount.banner) && /fixtures-only/.test(mount.banner) &&
    /LIVE MODE UNAVAILABLE \(V95 PARKED\)/.test(mount.bannerName),
    "banner: the parked-live banner is in words on the screen and in its accessible name");
  ok(/not tracked live/.test(mount.off) && /NOT_TRACKED_LIVE/.test(mount.off),
    "off-basket: the off-basket row renders NOT_TRACKED_LIVE with the store's own words ('not tracked live')");
  ok(mount.names.every((n) => n.length > 60) && mount.names.length === mount.rows,
    "a11y: every decision row carries a non-trivial accessible name (" + mount.names.length + "/" + mount.rows + ")");
  ok(mount.texts.every((t, i) => mount.names[i].indexOf(mount.states[i]) !== -1 && t.indexOf(mount.states[i]) !== -1),
    "a11y: every row's state word is in the row text AND in the accessible name (no colour-only cue)");
  ok(mount.controls === 0, "no controls: the rendered lane carries zero order controls (button/input/select/anchor/role=button) (" + mount.controls + ")");
  ok(mount.styled === 0 && mount.colorish === 0 && mount.colorClasses === 0,
    "no-colour-only: zero inline styles, zero colour declarations, zero colour-named classes (" + mount.styled + "/" + mount.colorish + "/" + mount.colorClasses + ")");
  ok(mount.scoreWords === 0 && mount.scoreAttrs === 0,
    "no-scores: the rendered lane carries no score/rank/confidence/conviction word and no data-score/rank attribute (" + mount.scoreWords + "/" + mount.scoreAttrs + ")");
  ok(mount.lists > 0 && mount.lis === mount.rows + mount.gates + mount.cfg + mount.na,
    "a11y: role=list with one li per row (" + mount.lis + " li in " + mount.lists + " lists)");
  ok(/INTRADAY LANE/.test(mount.announce) && /V95 PARKED/.test(mount.announce),
    "announce: the lane announces itself and the parked state (" + mount.announce + ")");
  ok(mount.texts.every((t) => t.indexOf("no order sent") !== -1),
    "no order path: every row states the display-only no-order contract in words");

  // honest degrade: store missing -> stated, nothing invented
  const unavailable = await page.evaluate(() => {
    const saved = window.RTS_INTRADAY;
    delete window.RTS_INTRADAY;
    const host = document.createElement("div");
    document.body.appendChild(host);
    window.DeskIntraday.create({}).renderLane(host);
    const out = { text: host.textContent.slice(0, 160), flag: !!host.querySelector("[data-si-unavailable]") };
    window.RTS_INTRADAY = saved;
    return out;
  });
  ok(unavailable.flag && /nothing invented/.test(unavailable.text),
    "honest degrade: with the store missing the module states it (" + unavailable.text.slice(0, 60) + "…)");

  // ---------------------------------------------------------------- 11. WIRED route
  const wired = await page.evaluate(() => {
    const tab = document.getElementById("nav-intraday");
    tab.click();
    return {
      screen: document.body.getAttribute("data-screen"),
      visible: !document.getElementById("screen-intraday").hidden,
      othersHidden: Array.from(document.querySelectorAll(".screen")).every((s) => s.id === "screen-intraday" ? !s.hidden : s.hidden),
      selected: tab.getAttribute("aria-selected"), role: tab.getAttribute("role"),
      rows: document.querySelectorAll("#intraday-body [data-si-fixture]").length,
      gates: document.querySelectorAll("#intraday-body [data-si-gate]").length,
      banner: (document.querySelector("#intraday-body [data-si-banner]") || {}).textContent || "",
      controls: document.querySelectorAll('#intraday-body button, #intraday-body input, #intraday-body select, #intraday-body a[href]').length,
      styled: document.querySelectorAll("#intraday-body [style]").length,
      focusables: window.__RTS_API.focusables("intraday"),
      announce: document.getElementById("live").textContent
    };
  });
  ok(wired.screen === "intraday" && wired.visible && wired.othersHidden && wired.selected === "true" && wired.role === "tab",
    "WIRED route: the INTRADAY LANE tab opens the screen (body[data-screen=intraday], only it visible, aria-selected)");
  ok(wired.rows === store.fixtures.length && wired.gates === store.context_gate_cases.length,
    "WIRED route: the wired screen renders " + wired.rows + " decision rows + " + wired.gates + " gate rows");
  ok(/LIVE MODE UNAVAILABLE \(V95 PARKED\)/.test(wired.banner) && wired.controls === 0 && wired.styled === 0,
    "WIRED route: parked-live banner in words, zero order controls, zero inline styles (" + wired.controls + "/" + wired.styled + ")");
  ok(wired.focusables > 0, "WIRED route: the screen is focusable when shown (" + wired.focusables + " focusable — the desk's per-route keyboard gate)");
  ok(/INTRADAY LANE/.test(wired.announce), "WIRED route: opening the screen announces itself (" + wired.announce + ")");

  await page.evaluate(() => window.__RTS_API.setScreen("stack"));
  await page.keyboard.press("6");
  await page.waitForTimeout(80);
  const byNumber = await page.evaluate(() => ({
    screen: document.body.getAttribute("data-screen"), index: window.__RTS_API.routes().indexOf("intraday"),
    rows: document.querySelectorAll("#intraday-body [data-si-fixture]").length
  }));
  ok(byNumber.screen === "intraday" && byNumber.index === 5 && byNumber.rows === store.fixtures.length,
    "WIRED route: the number key opens it in nav order (key 6 == ROUTES[5] == 'intraday', " + byNumber.rows + " rows)");
  await page.evaluate(() => window.__RTS_API.setScreen("stack"));
  await page.keyboard.press("i");
  await page.waitForTimeout(80);
  const byLetter = await page.evaluate(() => document.body.getAttribute("data-screen"));
  ok(byLetter === "intraday", "WIRED route: the letter key (I) opens it (body[data-screen=" + byLetter + "])");

  // ---------------------------------------------------------------- page untouched + no errors
  ok(fs.readFileSync(PAGE_FILE, "utf8") === pageText, "page file: rts_game.html on disk is byte-identical to the start of this run");
  ok(pageErrs.length === 0, "errors: still zero page errors after every route change (" + pageErrs.length + ")");
  ok(await page.evaluate(() => document.body.getAttribute("data-ready")) === "true", "final: the desk is still booted and ready");

  await browser.close();
  console.log("\n=== V29 INTRADAY LANE: " + pass + " PASSED, " + fail + " FAILED ===");
  process.exit(fail === 0 ? 0 : 1);
}

run().catch((e) => { console.error("HARNESS ERROR: " + (e && e.stack || e)); process.exit(2); });
