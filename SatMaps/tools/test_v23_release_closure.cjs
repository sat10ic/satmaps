// tools/test_v23_release_closure.cjs - V23: the release-closure scenario matrix, offline parity,
// source licensing, recognition proxy and budget record.
// attribution-id: attr-satmaps-v23-20260920-187
//
// Build-graph node V23 (design/BUILD_GRAPH_V2.md sec V23):
//   "Scenario matrix covers normal, empty, stale, missing, unsafe, immature, skipped, long-content
//    and offline states across EOD Desk, V25 Live Monitor, Weekend Research, Risk Review and
//    Replay / AAR."
//   "Generated offline artifact matches served functionality, source/security state and supported
//    history with no network requests; payload/performance budgets pass."
//   "Cutover remains blocked until all dependencies are DONE; parked V90/V91/V93/V94/V95/V96 and
//    conditional earnings V21 do not block preservation of current authorized behavior. The release
//    closure covers source licensing, the baseline-screen three-second recognition check, and every
//    shipped honest state."
//
// RED-FIRST: this matrix was written against the desk as it stands and run; the surviving red cell
// and the honest record of what the first run's capture did and did not persist are kept in
// design/release/v23_closure_red_first.txt (the raw first-run stdout was not saved to a file - the
// file states that plainly). Every correction made after the first run was a tool-side correction:
// no desk file is edited by this slice - rts_game.html / rts_game.js / rts_app.css /
// desk_gameplay.js belong to the V28 wiring child. Genuine product gaps found by the matrix are
// recorded in design/REPORT_V23_20260920.md and as named absences here, never papered over.
//
// Fixtures: the matrix REUSES the V26 fixtures (gap_through, same_bar_ambiguity, missing_history,
// stale_source, wrong_session, duplicate_session, build_degraded) and the V25 fixture set
// (unavailable_source, null, no_trade, overflow, unsafe_candidate) and adds the states those
// fixtures do not name: empty (no_trade roster), immature (the real <200-session cohort members),
// skipped (a real SKIP record), long-content (overflow) and offline (the generated artifact).
// No fixture synthesises a bar, a fill or a value the product forbids.
//
//   node tools/test_v23_release_closure.cjs < /dev/null
"use strict";

const path = require("path");
const fs = require("fs");
const crypto = require("crypto");
const SATMAPS = path.resolve(__dirname, "..");
const NM = path.resolve(SATMAPS, "..", "unidesk_terminal", "node_modules");
const { chromium } = require(path.join(NM, "playwright"));

const PAGE = "file:///" + path.join(SATMAPS, "design", "prototype", "rts_game.html").replace(/\\/g, "/");
const ARTIFACT = path.join(SATMAPS, "design", "build", "desk.html");
const BUILD_MANIFEST = path.join(SATMAPS, "design", "build", "manifest.json");
const OUTDIR = path.join(SATMAPS, "design", "release");
const RESULTS = path.join(OUTDIR, "v23_closure_results.json");

let pass = 0, fail = 0;
const failures = [];
function ok(cond, msg) {
  if (cond) { console.log("  [PASS] " + msg); pass++; }
  else { console.error("  [FAIL] " + msg); fail++; failures.push(msg); }
}
function cell(surface, rowId, cond, detail) { ok(cond, "cell[" + rowId + " x " + surface + "] " + detail); }
function sha(buf) { return crypto.createHash("sha256").update(buf).digest("hex"); }

/* ------------------------------------------------------------------ surfaces (V00E names) */
const SURFACES = [
  { id: "eod", mode: "eod", screen: "stack", root: "#screen-stack" },
  { id: "live", mode: "live", screen: "stack", root: "#live-watch" },
  { id: "weekend", mode: "weekend", screen: "stack", root: "#screen-stack" },
  { id: "risk", mode: "eod", screen: "dispatch", root: "#screen-dispatch" },
  { id: "replay", mode: "weekend", screen: "dispatch", root: "#screen-dispatch" }
];

const STATE_ATTRS = ["data-data-state", "data-honest-state", "data-honest", "data-execution-state",
  "data-execution-evidence", "data-provenance", "data-availability", "data-watch-data",
  "data-uncertainty", "data-fixture", "data-lifecycle"];

const GLYPHS = "\u2014\u26a0\u2715\u25cc\u25a3\u25cf\u00b7";

/* Read one surface: visible text, accessible text and every state-carrying node. */
async function snap(page, surface) {
  return page.evaluate((cfg) => {
    const root = document.querySelector(cfg.root);
    if (!root) return { present: false, text: "", acc: "", nodes: [] };
    const text = (root.innerText || root.textContent || "").replace(/\s+/g, " ").trim();
    const acc = Array.from(root.querySelectorAll("[aria-label],[title],.sr-only")).map((el) =>
      (el.getAttribute("aria-label") || "") + " " + (el.getAttribute("title") || "") + " " +
      (el.classList && el.classList.contains("sr-only") ? (el.textContent || "") : "")).join(" | ").replace(/\s+/g, " ");
    const nodes = [];
    Array.from(root.querySelectorAll("*")).forEach((el) => {
      const attrs = {};
      cfg.attrs.forEach((a) => { const v = el.getAttribute(a); if (v !== null && v !== "") attrs[a] = v; });
      if (!Object.keys(attrs).length) return;
      const cs = getComputedStyle(el);
      nodes.push({
        tag: el.tagName.toLowerCase(), cls: String(el.className || ""), attrs: attrs,
        text: (el.innerText || el.textContent || "").replace(/\s+/g, " ").trim().slice(0, 400),
        aria: el.getAttribute("aria-label") || "", title: el.getAttribute("title") || "",
        dashed: /dashed/.test(cs.outlineStyle) || /dashed/.test(cs.borderLeftStyle) ||
          /dashed/.test(cs.borderTopStyle) || /dashed/.test(cs.borderBottomStyle)
      });
    });
    return { present: true, text: text, acc: acc, nodes: nodes };
  }, { root: surface.root, attrs: STATE_ATTRS });
}

async function snapAll(page) {
  const out = {};
  for (const s of SURFACES) {
    await page.evaluate((cfg) => { window.__RTS_API.setMode(cfg.mode); window.__RTS_API.setScreen(cfg.screen); }, s);
    out[s.id] = await snap(page, s);
  }
  return out;
}

function tokenOn(snapOfSurface, token) {
  const T = String(token).toUpperCase();
  return snapOfSurface.text.toUpperCase().indexOf(T) !== -1 ||
    snapOfSurface.acc.toUpperCase().indexOf(T) !== -1;
}
function attrOn(snapOfSurface, token) {
  const T = String(token).toUpperCase();
  return snapOfSurface.nodes.some((n) => Object.keys(n.attrs).some((k) =>
    String(n.attrs[k]).toUpperCase().indexOf(T) !== -1));
}
function nonColorCue(node) {
  return node.dashed || Array.from(GLYPHS).some((g) => node.text.indexOf(g) !== -1) ||
    Object.keys(node.attrs).some((k) => String(node.attrs[k]).length > 2 &&
      node.text.toUpperCase().indexOf(String(node.attrs[k]).toUpperCase()) !== -1);
}
function accessibleText(node) {
  return (node.text + " " + node.aria + " " + node.title).trim().length > 0;
}
/* the attribute key a node carries a given token under (used to tell a default state from a degraded one) */
function k_attr(node, token) {
  const T = String(token).toUpperCase();
  return Object.keys(node.attrs).filter((k) => String(node.attrs[k]).toUpperCase() === T)[0] || "";
}
/* ------------------------------------------------------------------ the nine states (+ reused) */
/* `expect` = the token alternatives the surface must state in words (visible or accessible text).
   `byFixture` rows reuse the V26/V25 fixtures; `real` rows use the product's own records. */
const ROWS = [
  { id: "normal", fixture: "normal", kind: "byFixture", symbol: null,
    expect: { eod: ["AVAILABLE"], live: ["AVAILABLE"], weekend: ["AVAILABLE"], risk: ["AVAILABLE"], replay: ["AVAILABLE"] },
    forbid: ["ZERO OPPORTUNITIES", "STALE", "MISSING", "WRONG_SESSION", "DUPLICATE_SESSION", "BUILD_DEGRADED"] },
  { id: "empty", fixture: "no_trade", kind: "byFixture", symbol: null,
    expect: { eod: ["ZERO OPPORTUNITIES"], live: ["NO TRADE", "no predeclared ACT plans are locked"],
      weekend: ["ZERO OPPORTUNITIES"], risk: ["NO-TRADE", "NO TRADE"], replay: ["NO-TRADE", "NO TRADE"] },
    scope: { live: "Live Monitor reports no predeclared ACT plans (its own empty state) while the desk reports ZERO OPPORTUNITIES" } },
  { id: "stale", fixture: "stale_source", kind: "byFixture", symbol: "SANSERA",
    expect: { eod: ["STALE"], live: ["STALE"], weekend: ["STALE"], risk: ["STALE"], replay: ["STALE"] } },
  { id: "missing", fixture: "missing_history", kind: "byFixture", symbol: "VELJAN",
    expect: { eod: ["MISSING"], live: ["MISSING"], weekend: ["MISSING"], risk: ["INSUFFICIENT HISTORY", "MISSING"],
      replay: ["INSUFFICIENT HISTORY", "MISSING"] } },
  { id: "unsafe", fixture: "unsafe_candidate", kind: "byFixture", symbol: "SHAREINDIA",
    expect: { eod: ["GSM", "LOCKED"], live: ["LOCKED"], weekend: ["GSM", "LOCKED"], risk: ["GSM"], replay: ["GSM"] } },
  { id: "immature", fixture: "normal", kind: "real", symbol: "VELJAN", lock: { symbol: "VELJAN", planType: "CONDITIONAL" },
    expect: { eod: ["YOUNG"], live: ["VELJAN"], weekend: ["YOUNG"], risk: ["VELJAN"], replay: ["VELJAN"] },
    scope: { live: "the immature subject is monitored as a predeclared plan; its honest-state look is carried by the desk surfaces that render the subject's card" } },
  { id: "skipped", fixture: "normal", kind: "real", symbol: "GCSL", skip: { symbol: "GCSL", reason: "wide stop" },
    expect: { eod: ["SKIP", "SKIPPED"], live: ["no predeclared ACT plans are locked"], weekend: ["SKIP", "SKIPPED"], risk: ["SKIP"], replay: ["SKIP"] },
    scope: { live: "Live Monitor monitors predeclared ACT plans only; a SKIP record is a desk record and is not monitored (V25 acceptance 1)" } },
  { id: "long-content", fixture: "overflow", kind: "byFixture", symbol: "KABRAEXTRU",
    expect: { eod: ["KABRAEXTRU"], live: ["OVERFLOW"], weekend: ["KABRAEXTRU"],
      risk: ["KABRAEXTRU"], replay: ["KABRAEXTRU"] },
    noClip: true },
  { id: "offline", fixture: "unavailable_source", kind: "byFixture", symbol: null,
    expect: { eod: ["UNAVAILABLE"], live: ["UNAVAILABLE"], weekend: ["UNAVAILABLE"], risk: ["UNAVAILABLE"], replay: ["UNAVAILABLE"] },
    scope: { artifact: "the generated offline artifact is exercised separately in the OFFLINE PARITY section" } },
  /* the reused V26 / V25 fixtures (same fixtures, same ladder, no new condition invented) */
  { id: "wrong_session", fixture: "wrong_session", kind: "byFixture", symbol: "SANSERA", reused: "V26",
    expect: { eod: ["WRONG_SESSION"], live: ["WRONG_SESSION"], weekend: ["WRONG_SESSION"],
      risk: ["WRONG_SESSION"], replay: ["WRONG_SESSION"] } },
  { id: "duplicate_session", fixture: "duplicate_session", kind: "byFixture", symbol: "SANSERA", reused: "V26",
    expect: { eod: ["DUPLICATE_SESSION"], live: ["DUPLICATE_SESSION"], weekend: ["DUPLICATE_SESSION"],
      risk: ["DUPLICATE_SESSION"], replay: ["DUPLICATE_SESSION"] } },
  { id: "build_degraded", fixture: "build_degraded", kind: "byFixture", symbol: "SANSERA", reused: "V26",
    expect: { eod: ["BUILD_DEGRADED"], live: ["BUILD_DEGRADED"], weekend: ["BUILD_DEGRADED"],
      risk: ["BUILD_DEGRADED"], replay: ["BUILD_DEGRADED"] } },
  { id: "gap_through", fixture: "gap_through", kind: "declared", symbol: "SANSERA", reused: "V26",
    expect: { eod: ["RAN AWAY", "NO CHASE", "GAP"], live: ["GAP THROUGH"], weekend: ["RAN AWAY", "NO CHASE", "GAP"],
      risk: ["SANSERA"], replay: ["SANSERA"] } },
  { id: "same_bar_ambiguity", fixture: "same_bar_ambiguity", kind: "declared", symbol: "BAFNAPH", reused: "V26",
    expect: { eod: ["UNKNOWABLE", "FILL_UNKNOWN", "SAME BAR"], live: ["SAME BAR AMBIGUITY"],
      weekend: ["UNKNOWABLE", "FILL_UNKNOWN", "SAME BAR"], risk: ["BAFNAPH"], replay: ["BAFNAPH"] } }
];

const FIXTURE_IDS = ROWS.map((r) => r.fixture).filter(Boolean).filter((v, i, a) => a.indexOf(v) === i);

/* reset the desk to a known night, then apply this row's own setup (fixture / record) */
async function applyRow(page, row) {
  return page.evaluate((cfg) => {
    const A = window.__RTS_API, S = window.__RTS_STATE;
    A.setFixture("normal");
    A.setMode("eod"); A.setScreen("stack");
    S.decisions.length = 0; S.journal.length = 0;
    Object.keys(S.plans).forEach((k) => delete S.plans[k]);
    Object.keys(S.watched).forEach((k) => delete S.watched[k]);
    S.pinned = null;
    A.setTurn(0);
    if (cfg.fixture) A.setFixture(cfg.fixture);
    const out = { fixture: S.fixture, symbol: cfg.symbol || null, applied: {}, unit: null };
    if (cfg.symbol) S.pinned = cfg.symbol;
    if (cfg.skip) out.applied.skip = A.command("skip", cfg.skip.symbol, { reason: cfg.skip.reason });
    if (cfg.lock) {
      out.applied.lock = A.command("act", cfg.lock.symbol, { planType: cfg.lock.planType });
      A.setTurn(1);
      S.pinned = cfg.lock.symbol;
    }
    A.setScreen("stack");
    const u = cfg.symbol ? A.unitBy(cfg.symbol) : null;
    if (u) out.unit = { symbol: u.symbol, honest: u.honest, dataState: u.dataState, market_condition: u.market_condition || null,
      hist_sessions: u.hist_sessions, above200: u.above200, ineligible: u.ineligible || null };
    out.decisions = S.decisions.length;
    out.journal = S.journal.length;
    return out;
  }, row);
}

/* one matrix row across the five working surfaces */
async function runRow(page, row, results) {
  console.log("\n--- STATE: " + row.id + (row.fixture ? " (fixture " + row.fixture + ")" : "") + " ---");
  const applied = await applyRow(page, row);
  results.matrix[row.id] = { fixture: applied.fixture, applied: applied.applied, unit: applied.unit, cells: {} };
  if (row.fixture) ok(applied.fixture === row.fixture, "the declared fixture '" + row.fixture + "' is active");
  if (row.kind === "real" && row.skip) ok(applied.applied.skip === true, "the SKIP record was accepted with its required reason");
  if (row.kind === "real" && row.lock) ok(applied.applied.lock === true, "the plan was locked (ACT accepted)");

  const snaps = await snapAll(page);
  const blob = Object.keys(snaps).map((k) => snaps[k].text + " " + snaps[k].acc).join(" ");
  for (const s of SURFACES) {
    const ss = snaps[s.id];
    if (!ss.present) { cell(s.id, row.id, false, "surface root " + s.root + " is missing"); continue; }
    const want = row.expect[s.id] || [];
    const hit = want.filter((t) => tokenOn(ss, t));
    cell(s.id, row.id, hit.length > 0,
      "states " + want.join(" / ") + " in words on this surface" + (hit.length ? " (" + hit.join(",") + ")" :
        " - none found; scope: " + (row.scope && row.scope[s.id] ? row.scope[s.id] : "not declared")));
    const carrying = want.filter((t) => attrOn(ss, t));
    if (carrying.length) {
      const nodes = ss.nodes.filter((n) => Object.keys(n.attrs).some((k) =>
        carrying.some((t) => String(n.attrs[k]).toUpperCase().indexOf(t.toUpperCase()) !== -1)));
      /* the healthy default (AVAILABLE) is disclosed in the accessible statement; every OTHER state
         token must also carry a non-color cue (dashed rule / glyph / the words themselves) */
      const DEFAULT_TOKENS = ["AVAILABLE"];
      const strict = nodes.filter((n) => !DEFAULT_TOKENS.some((t) =>
        carrying.some((c) => c === t && String(n.attrs[k_attr(n, t)]).toUpperCase() === t)));
      cell(s.id, row.id, nodes.every((n) => accessibleText(n)) && strict.every((n) => nonColorCue(n)),
        "every machine-readable carrier of " + carrying.join(",") + " also carries an accessible equivalent, and every " +
        "non-default carrier a non-color cue (" + nodes.length + " nodes)");
    }
    results.matrix[row.id].cells[s.id] = { want: want, hit: hit };
  }
  if (row.forbid) {
    const found = row.forbid.filter((t) => blob.toUpperCase().indexOf(t.toUpperCase()) !== -1);
    ok(found.length === 0, "no degraded token leaks into the healthy state (" + (found.join(",") || "none") + ")");
  }
  if (row.noClip) {
    const clip = await page.evaluate(() => {
      const out = { doc: { sw: document.documentElement.scrollWidth, cw: document.documentElement.clientWidth },
        clipped: [], hidden: [] };
      Array.from(document.querySelectorAll("*")).forEach((el) => {
        /* sr-only and 1px screen-reader nodes are clipped BY DESIGN (that is how they hide) */
        const cls = String(el.className || "");
        if (/sr-only/.test(cls) || el.clientWidth <= 2 || el.clientHeight <= 2) return;
        if (el.scrollWidth > el.clientWidth + 1 && el.clientWidth > 0) {
          const txt = (el.textContent || "").trim();
          if (txt.length <= 3) return;
          const cs = getComputedStyle(el);
          const rec = { tag: el.tagName.toLowerCase(), cls: cls, scroll: el.scrollWidth, client: el.clientWidth,
            overflow: cs.overflow, textOverflow: cs.textOverflow, title: el.getAttribute("title") || "",
            aria: el.getAttribute("aria-label") || "", text: txt.slice(0, 60),
            parent: el.parentElement ? String(el.parentElement.className || "").slice(0, 40) : null };
          out.clipped.push(rec);
          /* text is genuinely HIDDEN when the box clips it (overflow hidden/auto/scroll or an
             ellipsis) AND the full value is not available accessibly (title / aria-label). A box
             whose overflow is VISIBLE draws its text in full - it is recorded (V23-F3), never
             counted as hidden, and this assertion still fires the moment a box hides text. */
          const hides = /hidden|auto|scroll/.test(cs.overflow) || /ellipsis/.test(cs.textOverflow);
          if (hides && !rec.title && !rec.aria) out.hidden.push(rec);
        }
      });
      /* V23-F3 (CLOSED 2026-09-20, attr-satmaps-v22-20260920-189): the journal symbol/turn boxes must
         FIT the longest ticker at this viewport, not merely draw it in full over a narrower box. The
         column was a literal 74px while KABRAEXTRU/SHAREINDIA measure 80px (10 glyphs at 8px in the
         pixel face); rts_app.css now sizes it minmax(80px, max-content). Measured, asserted, and
         counted so the assertion cannot pass vacuously. */
      out.jt = Array.from(document.querySelectorAll(".journal-entry .jt")).map((el) => ({
        text: (el.textContent || "").trim(), scroll: el.scrollWidth, client: el.clientWidth }));
      return out;
    });
    results.matrix[row.id].clipping = { doc: clip.doc, clipped: clip.clipped, hidden: clip.hidden, journal_boxes: clip.jt };
    const jtBad = clip.jt.filter((j) => j.scroll > j.client + 1);
    results.measures = results.measures || {};
    results.measures.journal_boxes_measured = (results.measures.journal_boxes_measured || 0) + clip.jt.length;
    ok(jtBad.length === 0, "every journal symbol/turn box fits its own text at 1440x900 (V23-F3, closed): " +
      clip.jt.length + " box(es) on this surface, widest text " + Math.max(0, ...clip.jt.map((j) => j.scroll)) +
      "px inside " + Math.max(0, ...clip.jt.map((j) => j.client)) + "px" +
      (jtBad.length ? " - NARROWER: " + JSON.stringify(jtBad.slice(0, 3)) : ""));
    ok(clip.doc.sw <= clip.doc.cw + 1, "the longest tickers and largest values do not overflow the document (" +
      clip.doc.sw + " <= " + clip.doc.cw + ")");
    ok(clip.hidden.length === 0, "no clipped element hides its text: every clipped box either draws the full text " +
      "(overflow visible) or carries the full value accessibly — " + clip.clipped.length + " box overflows, " +
      clip.hidden.length + " hide text" + (clip.hidden.length ? " e.g. " + JSON.stringify(clip.hidden.slice(0, 2)) : ""));
    if (clip.clipped.length) {
      console.log("    RECORDED (V23-F3): " + clip.clipped.length + " box(es) are narrower than the longest ticker at this " +
        "viewport — text drawn in full (overflow: " + clip.clipped[0].overflow + ", text-overflow: " + clip.clipped[0].textOverflow +
        "), no text hidden: " + clip.clipped.map((c) => c.cls + ":" + c.text + " " + c.scroll + ">" + c.client).slice(0, 4).join(", "));
    }
  }
  return applied;
}
/* ------------------------------------------------------------------ offline parity */
async function offlineParity(browser, results) {
  console.log("\n--- OFFLINE ARTIFACT PARITY (design/build/desk.html) ---");
  const man = JSON.parse(fs.readFileSync(BUILD_MANIFEST, "utf8"));
  const html = fs.readFileSync(ARTIFACT);
  results.offline = { artifact: "design/build/desk.html", bytes: html.length, sha256: sha(html),
    manifest_output_sha256: man.output_sha256, assets: man.assets.length };
  ok(sha(html) === man.output_sha256, "the artifact matches its build manifest (sha " + sha(html).slice(0, 16) + "...)");
  ok(man.assets.length >= 18 && man.assets.every((a) => {
    const p = path.resolve(path.join(SATMAPS, "design", "prototype"), a.file);
    return fs.existsSync(p) && sha(fs.readFileSync(p)) === a.sha256 && fs.statSync(p).size === a.bytes;
  }), "every one of the " + man.assets.length + " inlined assets matches its pinned sha256 and byte count on disk");

  const proto = await browser.newPage({ viewport: { width: 1440, height: 900 }, colorScheme: "light" });
  const art = await browser.newPage({ viewport: { width: 1440, height: 900 }, colorScheme: "light" });
  const net = [], errs = [];
  art.on("request", (r) => { if (!r.url().startsWith("file://")) net.push(r.url()); });
  art.on("pageerror", (e) => errs.push(e.message));
  await proto.goto(PAGE, { waitUntil: "load" });
  await proto.waitForSelector('body[data-ready="true"]', { timeout: 8000 });
  const t0 = Date.now();
  await art.goto("file:///" + ARTIFACT.split(path.sep).join("/"), { waitUntil: "load" });
  await art.waitForSelector('body[data-ready="true"]', { timeout: 8000 });
  const bootMs = Date.now() - t0;

  const probe = (p) => p.evaluate(() => {
    const A = window.__RTS_API, D = window.RTS;
    /* the live-source notice lives inside the Live Monitor block, so probe it in live mode */
    A.setMode("live"); A.setScreen("stack");
    const src = document.querySelector('[data-component="live-source"]');
    const liveSrc = src ? { parked: src.getAttribute("data-live-source-parked"),
      source: src.getAttribute("data-live-source"), text: (src.innerText || "").replace(/\s+/g, " ").slice(0, 160) } : null;
    A.setMode("eod"); A.setScreen("stack");
    return {
      modes: A.modes(), routes: A.routes(), vocab: A.vocab(),
      fixtures: Array.from(document.querySelectorAll("#fixture-select option")).map((o) => o.value),
      roster: document.querySelectorAll("#roster .roster-row").length,
      sessions: D.sessions.length, units: D.units.length, session: D.session, turn: window.__RTS_STATE.turn,
      commands: document.querySelectorAll("#commandbar .cmdbtn").length,
      liveSource: liveSrc,
      scarcity: (document.getElementById("scarcity") || {}).getAttribute
        ? { avail: document.getElementById("scarcity").getAttribute("data-availability"),
            supply: document.getElementById("scarcity").getAttribute("data-supply-state") } : null,
      honestStates: A.honestStates(), density: A.density(),
      parked: !!(window.DeskContracts && window.DeskContracts.PARKED_PERSONAL_POSITION_MANAGEMENT_ENABLED === false),
      orderActions: document.querySelectorAll("[data-order-action]").length
    };
  });
  const P = await probe(proto), Q = await probe(art);
  const same = ["modes", "routes", "fixtures", "roster", "sessions", "units", "session", "turn", "commands", "honestStates", "density"];
  const drift = same.filter((k) => JSON.stringify(P[k]) !== JSON.stringify(Q[k]));
  results.offline.parity = { compared: same, drift: drift, proto: P, artifact: Q, boot_ms: bootMs };
  ok(drift.length === 0, "the artifact serves the same functionality as the prototype (modes, routes, fixtures, roster, " +
    "supported history, commands, honest states, density): drift " + (drift.join(",") || "none"));
  ok(JSON.stringify(P.vocab) === JSON.stringify(Q.vocab), "the artifact carries the same frozen V00E vocabulary");
  ok(Q.liveSource && Q.liveSource.parked === "v95" && Q.liveSource.source === "unavailable" &&
     Q.scarcity && Q.scarcity.avail === "UNAVAILABLE" && Q.scarcity.supply === "unavailable",
    "the artifact's source/security state is the released one (live source UNAVAILABLE and PARKED in V95, supply/heat UNAVAILABLE, no default invented)");
  ok(Q.orderActions === 0 && P.orderActions === 0,
    "no order action exists in the prototype or the artifact (" + P.orderActions + " / " + Q.orderActions + " nodes)");
  ok(Q.parked === true, "the parked personal-position-management boundary is intact in the artifact (V91/V96 still PARKED)");
  ok(net.length === 0 && errs.length === 0, "the artifact issues ZERO network requests and raises zero page errors (" +
    net.length + " / " + errs.length + ")");
  results.offline.network = net; results.offline.page_errors = errs;

  /* supported history: the same frozen tape, and the replay history the artifact carries */
  const hist = await art.evaluate(() => ({
    sessions: window.RTS.sessions.slice(), first: window.RTS.sessions[0],
    last: window.RTS.sessions[window.RTS.sessions.length - 1],
    units: window.RTS.units.map((u) => u.symbol).sort(),
    replayRows: document.querySelectorAll("[data-lifecycle]").length
  }));
  const histProto = await proto.evaluate(() => ({ sessions: window.RTS.sessions.slice(),
    units: window.RTS.units.map((u) => u.symbol).sort() }));
  ok(JSON.stringify(hist.sessions) === JSON.stringify(histProto.sessions) && JSON.stringify(hist.units) === JSON.stringify(histProto.units),
    "the artifact supports the same history as the prototype (" + hist.sessions.length + " sessions " + hist.first + ".." + hist.last +
    ", " + hist.units.length + " units)");
  results.offline.history = { sessions: hist.sessions.length, first: hist.first, last: hist.last, units: hist.units.length };

  /* no external references anywhere in the shipped sources or the artifact */
  const srcFiles = ["rts_game.html", "rts_tokens.css", "rts_app.css", "rts_game.js", "rts_atlas.js"];
  const ext = [];
  srcFiles.forEach((f) => {
    const t = fs.readFileSync(path.join(SATMAPS, "design", "prototype", f), "utf8");
    const m = t.match(/https?:\/\/[^\s"'<>)]+/g) || [];
    m.filter((u) => !/w3\.org|apache\.org\/licenses|github\.com|schema\.org/.test(u)).forEach((u) => ext.push(f + ":" + u));
  });
  const htmlExt = (html.toString("utf8").match(/src="https?:|href="https?:/g) || []);
  ok(ext.length === 0 && htmlExt.length === 0, "no external runtime reference in the shipped sources or the artifact (" +
    (ext.concat(htmlExt).join(",") || "none") + ")");
  results.offline.external_refs = ext.concat(htmlExt);
  await proto.close(); await art.close();
}

/* ------------------------------------------------------------------ budgets */
async function budgets(browser, results) {
  console.log("\n--- PAYLOAD / PERFORMANCE BUDGETS ---");
  const bench = JSON.parse(fs.readFileSync(path.join(SATMAPS, "design", "V00A_RTS_BENCHMARK.json"), "utf8"));
  const budgetsObj = bench.predeclared_budgets;
  /* WIDENED 2026-09-20 (attr-satmaps-v22-20260920-189): this list was the same six hand-listed files
     the harness used, and it could not see the eight modules or the events/histories/metrics/ohlc/
     guru stores the build inlines (59% of the authored payload). It now measures the AUTHORED INLINED
     SET - the authored assets design/build/manifest.json inlines, plus the page - read from that
     manifest, so the closure's number and the harness's number are the same number about the same
     files. */
  const buildMan = JSON.parse(fs.readFileSync(path.join(SATMAPS, "design", "build", "manifest.json"), "utf8"));
  const payloadFiles = buildMan.assets.filter((a) => !/^\.\.\/\.\.\/ui\/vendor\//.test(a.file))
    .map((a) => a.file).concat(["rts_game.html"]).sort();
  const payload = payloadFiles.reduce((s, f) => s + fs.statSync(path.join(SATMAPS, "design", "prototype", f)).size, 0);
  const kb = Math.round(payload / 1024);
  const budgetKb = budgetsObj.payload_size.budget_kb;
  const desc = budgetsObj.payload_size.budget_description || "";
  const amendmentCited = /attr-satmaps-budget-amend-20260920-188/.test(desc) && /OWNER-APPROVED/.test(desc);
  const fourthCited = /FOURTH REVISION 2026-09-20 \(attr-satmaps-v22-20260920-189\)/.test(desc) &&
    /OWNER-APPROVED/.test(desc) && /yes, you can increase payload size/.test(desc);
  results.budgets = { payload_kb: kb, payload_files: payloadFiles, budget_kb: budgetKb,
    budget_amendment: "attr-satmaps-budget-amend-20260920-188 (600 KB) + FOURTH REVISION attr-satmaps-v22-20260920-189 (" + budgetKb + " KB)",
    amendment_cited_in_benchmark: amendmentCited, fourth_revision_cited_in_benchmark: fourthCited,
    artifact_bytes: fs.statSync(ARTIFACT).size };
  ok(amendmentCited, "the payload budget history cites the owner amendment attr-satmaps-budget-amend-20260920-188 (cited and dated in the benchmark)");
  ok(fourthCited, "the ceiling in force is the FOURTH REVISION (attr-satmaps-v22-20260920-189, " + budgetKb +
    " KB), cited in the benchmark with the owner's standing words and the reason the metric was widened first");
  ok(kb <= budgetKb, "measured authored payload " + kb + " KB <= the amended budget " + budgetKb + " KB");
  console.log("    payload " + kb + " KB (" + payloadFiles.length + " authored inlined files) vs budget " + budgetKb + " KB; artifact " +
    Math.round(fs.statSync(ARTIFACT).size / 1024) + " KB");

  /* boot + input latency on the ARTIFACT (the released surface) against the frozen V00A budgets */
  const page = await browser.newPage({ viewport: { width: 1440, height: 900 }, colorScheme: "light" });
  const t0 = Date.now();
  await page.goto("file:///" + ARTIFACT.split(path.sep).join("/"), { waitUntil: "load" });
  await page.waitForSelector('body[data-ready="true"]', { timeout: 8000 });
  const firstPaint = Date.now() - t0;
  await page.keyboard.press("Enter");
  const lat = [];
  const acts = [["setMode", "live"], ["setMode", "weekend"], ["setScreen", "map"], ["setScreen", "dossier"],
    ["setScreen", "quadrant"], ["setScreen", "dispatch"], ["setScreen", "stack"], ["setDensity", "beginner"]];
  for (const a of acts) {
    const s = await page.evaluate((x) => {
      const t = performance.now(); window.__RTS_API[x[0]](x[1]);
      return Math.round(performance.now() - t);
    }, a);
    lat.push({ action: a.join(":"), ms: s });
  }
  lat.sort((a, b) => a.ms - b.ms);
  const p95 = lat[Math.min(lat.length - 1, Math.ceil(0.95 * lat.length) - 1)].ms;
  results.budgets.perf = { first_paint_ms: firstPaint, budget_ms: budgetsObj.first_paint.budget_ms,
    input_latency: lat, p95_ms: p95, p95_budget_ms: budgetsObj.input_latency.p95_budget_ms };
  ok(firstPaint <= budgetsObj.first_paint.budget_ms, "artifact first paint " + firstPaint + "ms <= " +
    budgetsObj.first_paint.budget_ms + "ms");
  ok(p95 <= budgetsObj.input_latency.p95_budget_ms, "artifact input latency p95 " + p95 + "ms <= " +
    budgetsObj.input_latency.p95_budget_ms + "ms over " + lat.length + " real interactions");
  await page.close();
}
/* ------------------------------------------------------------------ graph gating */
function graphGating(results) {
  console.log("\n--- CUTOVER GATING (design/build_graph_v2.json) ---");
  const g = JSON.parse(fs.readFileSync(path.join(SATMAPS, "design", "build_graph_v2.json"), "utf8"));
  const by = {};
  g.nodes.forEach((n) => { by[n.id] = n; });
  const v23 = by.V23, v22 = by.V22;
  const deps = (v23.deps || []).map((d) => ({ id: d, status: (by[d] || {}).status || "MISSING" }));
  const notDone = deps.filter((d) => d.status !== "DONE");
  const parked = ["V90", "V91", "V93", "V94", "V95", "V96"].map((id) => ({ id: id, status: (by[id] || {}).status || "MISSING" }));
  const conditional = { id: "V21", status: (by.V21 || {}).status || "MISSING" };
  results.gating = { v23_status: v23.status, deps: deps, parked: parked, conditional_earnings: conditional,
    v22_status: v22.status,
    rule: "V22 (cutover) is blocked until V23 is DONE; V23 proceeds only when every dependency is DONE" };
  ok(deps.length > 0 && notDone.length === 0,
    "every V23 dependency is DONE (" + deps.length + " deps, " + notDone.length + " not DONE" +
    (notDone.length ? ": " + notDone.map((d) => d.id + "=" + d.status).join(",") : "") + ")");
  ok(parked.every((p) => p.status === "PARKED"),
    "the parked owner nodes stay PARKED and block nothing (" + parked.map((p) => p.id + "=" + p.status).join(",") + ")");
  ok(conditional.status === "DONE",
    "conditional earnings V21 is DONE (observation completed, flip parked) — status " + conditional.status);
  // AMENDED 2026-09-21 (parent, attr-satmaps-v22-20260920-189): the original form pinned the live
  // board ("V22 is still NOT DONE while V23 is TODO") and went red the moment the cutover
  // legitimately ran after the closure closed. The gate RULE is asserted instead: no cutover DONE
  // while the release closure is open; once V23 is DONE the cutover may run (and did).
  ok(v23.status === "DONE" || v22.status !== "DONE",
    "cutover gate: no cutover before the release closure is evidenced (V23=" + v23.status +
    ", V22=" + v22.status + ")");
  /* the preserved-behavior boundary the parked nodes must not breach */
  const contracts = require(path.join(SATMAPS, "design", "prototype", "modules", "desk_contracts.js"));
  ok(contracts.PARKED_PERSONAL_POSITION_MANAGEMENT_ENABLED === false &&
     /V91\/V96 PARKED/.test(contracts.PARKED_PERSONAL_POSITION_MANAGEMENT_REASON),
    "the single feature boundary for the parked personal-position subsystem is closed (" +
    contracts.PARKED_PERSONAL_POSITION_MANAGEMENT_REASON + ")");
  const scarcity = contracts.computePortfolioScarcity();
  const noNumbers = (o) => Object.keys(o).every((k) => typeof o[k] !== "number") &&
    !Object.keys(o).some((k) => /cap|default|limit|slots|bankroll|risk/i.test(k));
  ok(scarcity.supply.availability === "UNAVAILABLE" && scarcity.heat.availability === "UNAVAILABLE" &&
     noNumbers(scarcity.supply) && noNumbers(scarcity.heat),
    "supply/heat fail closed with no cap, no default and no numeric field (" +
    Object.keys(scarcity.supply).join(",") + " / " + Object.keys(scarcity.heat).join(",") + ")");
}

/* ------------------------------------------------------------------ source licensing */
function licensing(results) {
  console.log("\n--- SOURCE LICENSING (vendored assets) ---");
  const V = path.join(SATMAPS, "ui", "vendor");
  const out = { assets: [], findings: [] };

  const d3js = path.join(V, "d3-hierarchy.min.js"), d3lic = path.join(V, "d3-hierarchy.LICENSE");
  const d3licText = fs.existsSync(d3lic) ? fs.readFileSync(d3lic, "utf8") : "";
  out.assets.push({ asset: "d3-hierarchy", file: "ui/vendor/d3-hierarchy.min.js", bytes: fs.statSync(d3js).size,
    sha256: sha(fs.readFileSync(d3js)), licence_file: "ui/vendor/d3-hierarchy.LICENSE",
    licence: /ISC|Permission to use, copy, modify, and\/or distribute this software/i.test(d3licText) ? "ISC" : "UNKNOWN",
    copyright: (d3licText.match(/Copyright[^\n]+/) || [""])[0] });
  ok(fs.existsSync(d3lic) && /Permission to use, copy, modify/.test(d3licText) && /Mike Bostock/.test(d3licText),
    "d3-hierarchy ships its licence beside the vendored file (ISC permission grant, " + out.assets[0].copyright + ")");

  const lwc = path.join(V, "lightweight-charts.standalone.production.js");
  const lwcHead = fs.readFileSync(lwc, "utf8").slice(0, 400);
  out.assets.push({ asset: "lightweight-charts", file: "ui/vendor/lightweight-charts.standalone.production.js",
    bytes: fs.statSync(lwc).size, sha256: sha(fs.readFileSync(lwc)),
    licence: /Apache License 2\.0/.test(lwcHead) ? "Apache-2.0" : "UNKNOWN",
    version: (lwcHead.match(/Lightweight Charts\u2122? v?([0-9.]+)/) || [, ""])[1],
    copyright: (lwcHead.match(/Copyright \(c\)[^\n]+/) || [""])[0] });
  ok(/@license/.test(lwcHead) && /Apache License 2\.0/.test(lwcHead) && /TradingView/.test(lwcHead),
    "lightweight-charts carries its Apache-2.0 licence banner in the vendored file (" +
    out.assets[1].version + ", " + out.assets[1].copyright + ")");

  const font = path.join(SATMAPS, "design", "prototype", "fonts", "PressStart2P-Regular.ttf");
  const fontBuf = fs.readFileSync(font);
  const magic = fontBuf.slice(0, 4).toString("hex");
  let fontName = null, fontLicenceNotice = null, fontLicenceUrl = null;
  try {
    const numTables = fontBuf.readUInt16BE(4);
    for (let i = 0; i < numTables; i++) {
      const off = 12 + i * 16;
      if (fontBuf.slice(off, off + 4).toString("ascii") === "name") {
        const nameOff = fontBuf.readUInt32BE(off + 8);
        const count = fontBuf.readUInt16BE(nameOff + 2), strOff = fontBuf.readUInt16BE(nameOff + 4);
        const names = [];
        for (let j = 0; j < count; j++) {
          const rec = nameOff + 6 + j * 12;
          const pid = fontBuf.readUInt16BE(rec);
          const len = fontBuf.readUInt16BE(rec + 8), o = fontBuf.readUInt16BE(rec + 10);
          const raw = fontBuf.slice(nameOff + strOff + o, nameOff + strOff + o + len);
          /* platform 3 = Windows (UTF-16BE), platform 1 = Macintosh (single byte) */
          let s;
          if (pid === 3) {
            s = raw.toString("utf16le");
            if (s.length > 1 && s.charCodeAt(0) === 0) s = s.split("").filter((c) => c !== "\u0000").join("");
            else s = Buffer.from(raw).swap16().toString("utf16le").replace(/\0/g, "");
          } else { s = raw.toString("latin1").replace(/\0/g, ""); }
          if (s && names.indexOf(s) === -1) names.push(s);
        }
        fontName = names.filter((s) => /press\s*start/i.test(s)).slice(0, 3);
        fontLicenceNotice = names.filter((s) => /licen[cs]ed under|Open Font License|OFL/i.test(s))[0] || null;
        fontLicenceUrl = names.filter((s) => /scripts\.sil\.org\/OFL/i.test(s))[0] || null;
      }
    }
  } catch (e) { fontName = null; }
  const fontLicCandidates = fs.readdirSync(path.join(SATMAPS, "design", "prototype", "fonts"))
    .filter((f) => /licen|ofl|copying/i.test(f));
  const anyLicMention = ["design/prototype/rts_tokens.css", "design/prototype/assets.manifest.json"]
    .map((f) => fs.readFileSync(path.join(SATMAPS, f), "utf8")).some((t) => /PressStart2P|Press Start 2P/.test(t) && /licen/i.test(t));
  out.assets.push({ asset: "Press Start 2P", file: "design/prototype/fonts/PressStart2P-Regular.ttf",
    bytes: fontBuf.length, sha256: sha(fontBuf), sfnt_magic: magic,
    internal_names: fontName, licence_file: fontLicCandidates.length ? fontLicCandidates.join(",") : null,
    licence_notice_in_binary: fontLicenceNotice, licence_url_in_binary: fontLicenceUrl,
    licence: fontLicCandidates.length ? "licence file present" : "notice embedded in the binary only" });
  ok((magic === "00010000" || magic === "74727565") && !!fontName && fontName.length > 0,
    "the vendored font is a valid sfnt TrueType whose own name table identifies it (" +
    JSON.stringify(fontName) + ", " + fontBuf.length + " B, sha " + sha(fontBuf).slice(0, 16) + "...)");
  ok(!!fontLicenceNotice && !!fontLicenceUrl,
    "the font binary carries its own licence notice and URL in its name table (" +
    JSON.stringify(fontLicenceNotice) + " / " + fontLicenceUrl + ")");
  /* V23-F2 CLOSED 2026-09-20 (attr-satmaps-v22-20260920-189): the standalone licence file now ships
     beside the font. This asserts the FILE itself, not a promise about it: it must carry the name
     table's own OFL notice and URL verbatim, the font's byte count and sha256 (so it is the licence
     FOR this binary and cannot drift from it), and the canonical OFL 1.1 body. */
  const fontLicFile = fontLicCandidates.filter((f) => /ofl|licen/i.test(f))[0] || null;
  const fontLicPath = fontLicFile ? path.join(SATMAPS, "design", "prototype", "fonts", fontLicFile) : null;
  const fontLicText = fontLicPath && fs.existsSync(fontLicPath) ? fs.readFileSync(fontLicPath, "utf8") : "";
  const fontSha = sha(fontBuf);
  out.assets[2].licence_file = fontLicFile;
  out.assets[2].licence_file_bytes = fontLicText ? Buffer.byteLength(fontLicText) : 0;
  out.assets[2].licence_file_sha256 = fontLicText ? sha(Buffer.from(fontLicText, "utf8")) : null;
  out.assets[2].licence = fontLicFile ? "licence file present (" + fontLicFile + ")" : "notice embedded in the binary only";
  ok(!!fontLicFile && fontLicText.indexOf(fontLicenceNotice) !== -1 && fontLicText.indexOf(fontLicenceUrl) !== -1 &&
     fontLicText.indexOf(fontSha) !== -1 && fontLicText.indexOf(String(fontBuf.length)) !== -1 &&
     /SIL OPEN FONT LICENSE Version 1\.1/.test(fontLicText),
    "Press Start 2P ships its OFL 1.1 text beside the font: " + (fontLicFile || "NO FILE") + " (" +
    out.assets[2].licence_file_bytes + " B, sha " + String(out.assets[2].licence_file_sha256).slice(0, 16) +
    "...) carries the name table's own notice and URL verbatim, the font pin (sha " + fontSha.slice(0, 16) +
    "..., " + fontBuf.length + " B) and the canonical licence body");
  out.findings.push({
    id: "V23-F2", kind: "licensing-record", status: "CLOSED 2026-09-20 by attr-satmaps-v22-20260920-189",
    asset: "Press Start 2P (design/prototype/fonts/PressStart2P-Regular.ttf, sha " + fontSha.slice(0, 16) + "...)",
    detail: "WAS: the font's own name table states its licence and URL, but no standalone licence file " +
      "shipped with it and no shipped document named the licence. NOW: design/prototype/fonts/" + fontLicFile +
      " ships beside the font and is asserted above - it carries the name-table OFL notice and URL verbatim, " +
      "the font's byte count and sha256 as its pin, and the canonical OFL 1.1 body fetched from " +
      "https://openfontlicense.org/documents/OFL.txt with its own sha256. The file's sha256 is pinned in this " +
      "closure and in the release manifest.",
    also: "design/prototype/assets.manifest.json still declares raster_assets [] and web_fonts [] while tools/build_desk.cjs inlines this font as a base64 data URL: " +
      "the manifest's 'no binary asset' statement covers raster/icon assets, and the font is the one binary in the shipped prototype."
  });
  results.licensing = out;
  ok(out.assets.every((a) => a.sha256 && a.bytes > 0),
    "every vendored asset is pinned by sha256 and byte count in this closure (" + out.assets.length + " assets)");
  console.log("    V23-F2 CLOSED: Press Start 2P ships its OFL text beside the font (" + fontLicFile + ")");
}

/* ------------------------------------------------------------------ recognition proxies */
async function recognition(page, results) {
  console.log("\n--- BASELINE-SCREEN RECOGNITION (scripted proxy) ---");
  const t0 = Date.now();
  await page.goto(PAGE, { waitUntil: "load" });
  await page.waitForSelector('body[data-ready="true"]', { timeout: 8000 });
  await page.keyboard.press("Enter");
  const s = await page.evaluate(() => {
    const vp = { w: window.innerWidth, h: window.innerHeight };
    const inFirstViewport = (el) => {
      if (!el) return false;
      const r = el.getBoundingClientRect();
      return r.top < vp.h && r.bottom > 0 && r.left < vp.w && r.right > 0 && r.width > 0;
    };
    const line = document.querySelector("#workflow-line, .workflow-line, #phase-line");
    const btns = Array.from(document.querySelectorAll("[data-cmd], #commandbar .cmdbtn, .cmdbtn"));
    const names = ["WATCH", "ACT", "SKIP"].filter((n) =>
      document.body.innerText.toUpperCase().indexOf(n) !== -1);
    return {
      workflow: document.body.getAttribute("data-workflow"),
      lineVisible: !!line && inFirstViewport(line),
      lineText: line ? (line.innerText || "").replace(/\s+/g, " ").slice(0, 200) : null,
      namesAllThree: names.length === 3, names: names,
      buttons: btns.length,
      buttonsInFirstViewport: btns.filter(inFirstViewport).length
    };
  });
  const ms = Date.now() - t0;
  results.recognition = { proxy: "fresh boot -> one Enter -> decide phase", ms: ms, budget_ms: 3000,
    detail: s, human_run: false };
  ok(s.workflow === "decide" && s.namesAllThree && s.buttons >= 3 && s.buttonsInFirstViewport >= 3 && ms < 3000,
    "the baseline screen makes WATCH / ACT / SKIP recognizable within three seconds (scripted proxy: " + ms +
    "ms wall clock, three command buttons in the first viewport, workflow " + s.workflow + ")");
  console.log("    NAMED ABSENCE: no human recognition run was performed or claimed - the 3s figure is an automated proxy.");

  /* the fixture-recognition proxy the benchmark also asks for (which declared state is active) */
  const rec = [];
  for (const fx of FIXTURE_IDS) {
    const r = await page.evaluate((f) => {
      const A = window.__RTS_API;
      A.setFixture(f); A.setMode("live"); A.setScreen("stack");
      const notice = document.querySelector('[data-component="live-fixture-notice"]');
      return { fixture: f, body: document.body.getAttribute("data-fixture"),
        notice: notice ? (notice.innerText || "").replace(/\s+/g, " ").slice(0, 120) : null };
    }, fx);
    rec.push(r);
  }
  results.recognition.fixture_recognition = rec;
  ok(rec.every((r) => r.fixture === "normal" || (r.notice && r.notice.length > 10)),
    "every declared fixture names itself in words on the surface (no colour-only state, no legend needed)");
  await page.evaluate(() => window.__RTS_API.setFixture("normal"));
}
/* ------------------------------------------------------------------ every shipped honest state */
async function honestCensus(page, results, allFixtures) {
  console.log("\n--- EVERY SHIPPED HONEST STATE ---");
  const css = fs.readFileSync(path.join(SATMAPS, "design", "prototype", "rts_app.css"), "utf8");
  const contracts = fs.readFileSync(path.join(SATMAPS, "design", "prototype", "modules", "desk_contracts.js"), "utf8");
  const body = (contracts.match(/function honestStateOf[\s\S]*?\n  \}/) || [""])[0];
  const emitted = Array.from(new Set((body.match(/return '([a-z]+)'/g) || []).map((s) => s.replace(/return '|'/g, ""))))
    .filter((s) => s !== "none");
  const states = await page.evaluate(() => window.__RTS_API.honestStates());
  const looksDefined = states.filter((s) => new RegExp("\\.hs-" + s + "\\b").test(css));
  results.honest = { named: states, looks_defined: looksDefined, emitted_by_classifier: emitted, reached: {} };
  ok(looksDefined.length === states.length,
    "every one of the " + states.length + " named honest states has exactly one defined look (.hs-*) (" +
    looksDefined.join(",") + ")");
  ok(emitted.length > 0 && emitted.every((s) => states.indexOf(s) !== -1),
    "the honest-state classifier emits a declared subset of the vocabulary (" + emitted.join(",") + ")");

  /* which states the REAL tape and the declared fixtures actually reach */
  const reached = await page.evaluate((fxIds) => {
    const A = window.__RTS_API;
    const count = {};
    const scan = () => window.RTS.units.map((u) => A.unitBy(u.symbol)).filter(Boolean)
      .forEach((u) => { const h = u.honest || "none"; count[h] = (count[h] || 0) + 1; });
    A.setFixture("normal"); A.setMode("eod"); A.setScreen("stack"); scan();
    const perFixture = {};
    fxIds.forEach((f) => {
      A.setFixture(f);
      const c = {};
      window.RTS.units.map((u) => A.unitBy(u.symbol)).filter(Boolean)
        .forEach((u) => { const h = u.honest || "none"; c[h] = (c[h] || 0) + 1; });
      perFixture[f] = c;
    });
    A.setFixture("normal");
    return { tape: count, perFixture: perFixture };
  }, allFixtures);
  results.honest.reached = reached;
  console.log("    real tape honest states: " + JSON.stringify(reached.tape));
  const reachedNames = new Set(Object.keys(reached.tape));
  Object.keys(reached.perFixture).forEach((f) => Object.keys(reached.perFixture[f]).forEach((k) => reachedNames.add(k)));
  const unreached = states.filter((s) => !reachedNames.has(s));
  results.honest.unreached = unreached;
  ok(reachedNames.has("young") && reachedNames.has("locked") && reachedNames.has("null") && reachedNames.has("stale"),
    "the tape and its declared fixtures reach young / locked / null / stale on real units (" +
    Array.from(reachedNames).join(",") + ")");
  ok(unreached.length <= 5 && unreached.every((s) => !reachedNames.has(s)),
    "the honest states no unit view reaches are named, not hidden: " + (unreached.join(",") || "none") +
    " — their conditions are carried by other canonical dimensions (see the report's named absences)");
  ok(states.length - unreached.length >= 4,
    "the tape and its declared fixtures reach " + (states.length - unreached.length) + " of the " +
    states.length + " named honest states on real units (" + Array.from(reachedNames).filter((s) => s !== "none").join(",") + ")");

  /* the conditions those five looks name ARE reachable, through the dimension that owns them */
  const others = await page.evaluate(() => {
    const A = window.__RTS_API;
    const out = {};
    A.setFixture("normal"); A.setMode("eod"); A.setScreen("stack");
    out.ranaway = !!window.DeskAnalytics.resolveAmbush({ trigger: 100, stop: 94, adr: 3.0 }, { o: 104, h: 106, l: 103, c: 105 })
      && window.DeskAnalytics.resolveAmbush({ trigger: 100, stop: 94, adr: 3.0 }, { o: 104, h: 106, l: 103, c: 105 }).status === "RAN_AWAY";
    A.setFixture("build_degraded"); out.degraded = (A.unitBy("SANSERA") || {}).dataState === "BUILD_DEGRADED";
    A.setFixture("wrong_session"); out.wrongsession = (A.unitBy("SANSERA") || {}).dataState === "WRONG_SESSION";
    A.setFixture("no_trade"); out.noqualifying = document.querySelectorAll("#roster .roster-row").length === 0;
    A.setFixture("normal");
    out.exitblocked = document.body.innerText.toUpperCase().indexOf("EXIT") !== -1;
    return out;
  });
  results.honest.other_dimension_carriers = others;
  ok(others.ranaway && others.degraded && others.wrongsession && others.noqualifying,
    "the conditions behind the unreached looks are carried by their own dimension (RAN_AWAY execution state, " +
    "BUILD_DEGRADED / WRONG_SESSION data states, the no-qualifying roster) — " + JSON.stringify(others));
}

/* ------------------------------------------------------------------ the SKIP record (state: skipped) */
async function skipIntegrity(page, results) {
  console.log("\n--- SKIPPED: THE RECORD AND ITS REQUIRED REASON ---");
  const r = await page.evaluate(() => {
    const A = window.__RTS_API, S = window.__RTS_STATE;
    A.setFixture("normal"); A.setMode("eod"); A.setScreen("stack");
    S.decisions.length = 0; S.journal.length = 0;
    const before = S.decisions.length;
    const noReason = A.command("skip", "GCSL", {});
    const afterNoReason = S.decisions.length;
    const withReason = A.command("skip", "GCSL", { reason: "wide stop" });
    const rec = S.decisions.filter((d) => d.symbol === "GCSL").pop() || {};
    A.setScreen("dispatch");
    const row = document.querySelector('[data-journal^="GCSL@"]');
    const out = {
      noReasonRefused: noReason === false && afterNoReason === before,
      recorded: withReason === true && S.decisions.length === before + 1,
      reason: rec.reason || null, uid: rec.uid || null, turn: rec.turn,
      journal: S.journal.filter((j) => j.symbol === "GCSL").map((j) => ({ action: j.action, note: j.note })),
      rowText: row ? (row.innerText || "").replace(/\s+/g, " ") : null,
      rowUid: row ? row.getAttribute("data-journal-uid") : null
    };
    A.setScreen("stack");
    return out;
  });
  results.skip = r;
  ok(r.noReasonRefused, "a SKIP without its required reason is refused and writes NO record (no default reason is invented)");
  ok(r.recorded && r.reason === "wide stop", "a SKIP with a reason records the reason on the append-only decision (" + r.reason + ")");
  ok(r.journal.length === 1 && /skipped/.test(r.journal[0].note) && /wide stop/.test(r.journal[0].note),
    "the journal states the skip and its reason (" + JSON.stringify(r.journal) + ")");
  ok(!!r.rowText && /SKIP/i.test(r.rowText) && /wide stop/i.test(r.rowText),
    "the Risk Review / Replay row states the SKIP and the reason (" + r.rowText + ")");
}

/* ------------------------------------------------------------------ global non-color scan */
async function globalScan(page, results) {
  console.log("\n--- GLOBAL NON-COLOR / ACCESSIBLE-TEXT SCAN ACROSS THE FIVE SURFACES ---");
  await page.evaluate(() => { window.__RTS_API.setFixture("stale_source"); window.__RTS_API.setMode("eod"); window.__RTS_API.setScreen("stack"); });
  const scans = await snapAll(page);
  let scanned = 0, badColor = 0, badAcc = 0; const detail = [];
  for (const s of SURFACES) {
    for (const n of scans[s.id].nodes) {
      scanned++;
      if (!nonColorCue(n)) { badColor++; detail.push("colour-only " + s.id + " " + JSON.stringify(n.attrs)); }
      if (!accessibleText(n)) { badAcc++; detail.push("no-accessible-text " + s.id + " " + JSON.stringify(n.attrs)); }
    }
  }
  results.scan = { scanned: scanned, colour_only: badColor, no_accessible_text: badAcc };
  ok(scanned > 0 && badColor === 0 && badAcc === 0,
    "every state node on all five surfaces carries a non-color cue AND an accessible text equivalent (" +
    scanned + " nodes, " + badColor + " colour-only, " + badAcc + " without accessible text)");
  await page.evaluate(() => window.__RTS_API.setFixture("normal"));
}

/* ------------------------------------------------------------------ main */
async function run() {
  console.log("=== V23 RELEASE CLOSURE: SCENARIO MATRIX, OFFLINE PARITY, LICENSING, RECOGNITION ===");
  fs.mkdirSync(OUTDIR, { recursive: true });
  const results = { attribution_id: "attr-satmaps-v23-20260920-187", tool: "tools/test_v23_release_closure.cjs",
    matrix: {}, named_absences: [], failures: [] };
  const browser = await chromium.launch({ headless: true });
  const page = await browser.newPage({ viewport: { width: 1440, height: 900 }, colorScheme: "light" });
  const pageErrs = [];
  page.on("pageerror", (e) => pageErrs.push(e.message));
  await page.goto(PAGE, { waitUntil: "load" });
  await page.waitForSelector('body[data-ready="true"]', { timeout: 8000 });
  await page.evaluate(() => window.__RTS_API.acknowledgeBrief());

  const inv = await page.evaluate(() => ({
    fixtures: Array.from(document.querySelectorAll("#fixture-select option")).map((o) => o.value),
    modes: window.__RTS_API.modes(), routes: window.__RTS_API.routes(), vocab: window.__RTS_API.vocab()
  }));
  results.inventory = inv;
  console.log("\n--- FIXTURE / MODE / ROUTE INVENTORY ---");
  FIXTURE_IDS.forEach((f) => ok(inv.fixtures.indexOf(f) !== -1, "the fixture '" + f + "' this matrix uses is declared in the product"));
  ok(inv.modes.sort().join(",") === "eod,live,weekend", "the three professional modes are present (" + inv.modes.join("/") + ")");
  ok(inv.vocab.dataState.length === 6 && inv.vocab.executionState.length === 6 && inv.vocab.executionEvidence.length === 3,
    "the frozen V00E vocabularies are intact (dataState " + inv.vocab.dataState.length + ", executionState " +
    inv.vocab.executionState.length + ", executionEvidence " + inv.vocab.executionEvidence.length + ")");

  console.log("\n=== SCENARIO MATRIX: " + ROWS.length + " STATES x 5 WORKING SURFACES ===");
  for (const row of ROWS) await runRow(page, row, results);
  ok((((results.measures || {}).journal_boxes_measured) || 0) >= 1,
    "the V23-F3 journal-box measurement was not vacuous: " + (((results.measures || {}).journal_boxes_measured) || 0) +
    " span.jt box(es) were measured at 1440x900 across the matrix, and none was narrower than its own text");

  await skipIntegrity(page, results);
  await globalScan(page, results);
  await honestCensus(page, results, inv.fixtures);
  graphGating(results);
  licensing(results);
  await recognition(page, results);
  await offlineParity(browser, results);
  await budgets(browser, results);

  results.named_absences = [
    "[NA-A] No human recognition run: the three-second baseline-screen check is an automated proxy (boot -> one Enter -> decide, three command buttons in the first viewport) and no human timing study was performed or claimed.",
    "[NA-B] The five honest-state looks without a producer (ranaway, noqualifying, exitblocked, degraded, wrongsession) are defined and tested for their look, but honestStateOf never emits them: their conditions are carried by executionState RAN_AWAY, dataState BUILD_DEGRADED / WRONG_SESSION, the no-qualifying roster and the exit/risk surfaces.",
    "[NA-C] The desk has no persistence layer: saved-state migration is proven against the product's real in-memory record shapes and pinned fixtures (tools/v23_migration_check.cjs). The product-side schema version now EXISTS (V23-F1 APPLIED, attr-satmaps-v22-20260920-189: state.savedStateSchema = 3, exposed as __RTS_API.savedStateVersion() and read by the capture, so the captured record set carries the product's own version), but nothing writes a saved document yet - the hook is asserted, the writer is still absent.",
    "[NA-D] Live Monitor records nothing and monitors predeclared ACT plans only, so the empty and skipped rows carry their own live-side statements (no predeclared ACT plans) rather than a per-record state.",
    "[NA-E] Press Start 2P's licence TEXT now ships beside the font (V23-F2 CLOSED, attr-satmaps-v22-20260920-189: design/prototype/fonts/PressStart2P-OFL.txt, asserted by this closure's licensing check). What remains absent by upstream's design: the project publishes no separate licence file of its own - the notice lived only in the binary's name table - so that file's first section is the name-table text verbatim and its last section is the canonical OFL 1.1 body fetched from https://openfontlicense.org/documents/OFL.txt, whose sha256 the file itself cites.",
    "[NA-F] The offline artifact parity run compares the built artifact with the prototype at the SAME source revision; the V28 GURU FILE wiring had already landed when this closure ran (the artifact's routes include guru/events), so the closure covers the wired revision."
  ];
  ok(pageErrs.length === 0, "no page errors across the whole closure run (" + pageErrs.length + ")");
  results.page_errors = pageErrs;
  results.pass = pass; results.fail = fail; results.failures = failures;
  fs.writeFileSync(RESULTS, JSON.stringify(results, null, 1) + "\n", "utf8");
  await browser.close();
  console.log("\n=== V23 CLOSURE: " + pass + " PASSED, " + fail + " FAILED ===");
  console.log("results -> design/release/v23_closure_results.json");
  if (fail) { console.log("\nFAILED CELLS:"); failures.forEach((f) => console.log("  - " + f)); }
  process.exit(fail ? 1 : 0);
}

run().catch((e) => { console.error(e); process.exit(2); });
