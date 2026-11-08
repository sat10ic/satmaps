// tools/test_v26_honest_state_matrix.cjs — V26: the release-blocking core honest-state matrix.
//
// Spec:      design/V00E_HONEST_STATE_CONTRACT_2026-09-19.md (canonical state + command vocabulary,
//            decision/reveal contract, honest-state rendering, five working surfaces)
// Acceptance: design/BUILD_GRAPH_V2.md §V26
//   "V26 is the release-blocking core honest-state matrix for the canonical V00E dimensions and V25
//    declared-plan monitoring across EOD Desk, Live Monitor, Weekend Research / Investment Committee,
//    Risk Review and Replay / AAR. Core fixtures separately cover gap-through, same-bar trigger/stop
//    ambiguity, LOCKED_MARKET, NO_FILL, FILL_UNKNOWN, MISSING history, STALE source, WRONG_SESSION,
//    DUPLICATE_SESSION, BUILD_DEGRADED and UNAVAILABLE supply/heat. No matrix cell collapses
//    ambiguous evidence into pass/fail or labels daily-OHLC modeling as ACTUAL. Every cell includes a
//    non-color indicator and accessible equivalent. The matrix verifies the same append-only decision
//    record, reveal attachment and T0 / T1 / T2 evidence/provenance statement through every working
//    surface, including Live Monitor UNAVAILABLE for an unapproved source."
// attribution-id: attr-satmaps-v26-20260920-182
//
// RED-FIRST: this matrix was written against the desk as it stood before this wave, run, and its
// failing/absent cells recorded (131 failures / 97 passes). The honest product gaps it exposed were
// then fixed in the desk files, and the matrix re-run to green. The pre-fix RED set was:
//   * no fixture could exercise gap-through or same-bar trigger/stop ambiguity at all;
//   * the resolved replay outcome (MODELED / NO_FILL / LOCKED_MARKET / RESOLVED) was rendered
//     NOWHERE: the roster card, the Live Watch row and the AAR either said nothing or said the
//     blanket "execution evidence UNAVAILABLE" while the plan carried a MODELED outcome — the
//     surfaces disagreed about the same plan;
//   * the reveal attachment never carried the plan's evidence, execution state, source data
//     condition or provenance, so the AAR could not state what the replay mechanics knew;
//   * every dataState row (MISSING / STALE / WRONG_SESSION / DUPLICATE_SESSION / BUILD_DEGRADED)
//     and every execution row (NO_FILL / FILL_UNKNOWN / LOCKED_MARKET) was carried by a bare
//     data-* attribute with no words on the working surfaces: 98 of 110 state nodes were
//     colour-or-attribute-only, i.e. exactly the "no color-only state, no bare icon" failure.
//
// WHAT THIS ADDS OVER tools/test_v25_live_monitor.cjs (which stays as-is and keeps passing):
//   * the CROSS-SURFACE dimension — the same state read on all five working surfaces;
//   * the NON-COLLAPSE dimension — ambiguous evidence is never a pass/fail verdict and daily-OHLC
//     modeling is never ACTUAL (executionEvidence vocabulary UNAVAILABLE / MODELED / ACTUAL);
//   * the RECORD-INTEGRITY dimension — a reveal attaches evidence without rewriting the pre-reveal
//     decision record, and the evidence / execution state / data state / provenance statement is
//     identical everywhere;
//   * the reachability census — which V06 ladder statuses the real frozen tape actually reaches.
//
// The five working surfaces are addressed the way the contract names them:
//   EOD Desk (Tonight)      -> #screen-stack (the live-watch block lives inside it)
//   Live Monitor            -> setMode('live')    + #live-watch
//   Weekend Review          -> setMode('weekend') + #screen-stack
//   Risk Review             -> setScreen('dispatch') (the dispatch letter + journal)
//   Replay / AAR            -> setScreen('dispatch') (the replay mechanics: AAR + plan outcome nodes)
//
// NAMED ABSENCES (declared in the harness, never faked, never weakened):
//   [NA-1] The frozen cohort with its derived plans (trigger = stored pivot, stop = stored base low)
//          never reaches the V06 no-chase branch RAN_AWAY, nor the same-bar trigger/stop branch
//          FILL_UNKNOWN: no session opens > 1.0 ADR past a locked pivot and no single frozen bar
//          spans trigger and stop. Both states are therefore covered by DECLARED offline fixture
//          conditions (fixtures `gap_through` and `same_bar_ambiguity`) routed through the SAME V06
//          ladder — never by a synthesised bar (the product forbids synthetic bars/proxies). The
//          reachability census prints the real-tape evidence for this absence.
//   [NA-2] The same-bar branch identity is asserted against the single ladder
//          (DeskAnalytics.resolveAmbush) — the product keeps ONE fill ladder (G4 absorption), so the
//          matrix proves the branch there and the rendering on the surfaces, never a second engine.
//   [NA-3] "T0 / T1 / T2 evidence/provenance statement" is verified as ONE provenance token
//          (data-provenance) that must be identical on every surface carrying the plan evidence; the
//          tier split itself (T0 glance / T1 reason / T2 raw) is already frozen by
//          tools/test_v20_unify_disclosure.cjs and tools/test_metric_cards.cjs and is not re-derived.
//   [NA-4] Supply/heat UNAVAILABLE is desk chrome (the command-bar scarcity block), shared by all
//          five surfaces; the matrix asserts it once per surface context (mode x screen) plus "no
//          invented cap", rather than pretending it is a per-surface panel.
//
//   node tools/test_v26_honest_state_matrix.cjs < /dev/null
"use strict";

const path = require("path");
const SATMAPS = path.resolve(__dirname, "..");
const NM = path.resolve(SATMAPS, "..", "unidesk_terminal", "node_modules");
const { chromium } = require(path.join(NM, "playwright"));

let pass = 0, fail = 0;
const failures = [];
function ok(cond, msg) {
  if (cond) { console.log("  [PASS] " + msg); pass++; }
  else { console.error("  [FAIL] " + msg); fail++; failures.push(msg); }
}
function cell(surface, rowId, cond, detail) {
  ok(cond, "cell[" + rowId + " x " + surface + "] " + detail);
}

const PAGE = "file:///" + path.join(SATMAPS, "design", "prototype", "rts_game.html").replace(/\\/g, "/");

/* ------------------------------------------------------------------ surfaces */
const SURFACES = [
  { id: "eod", mode: "eod", screen: "stack", root: "#screen-stack" },
  { id: "live", mode: "live", screen: "stack", root: "#live-watch" },
  { id: "weekend", mode: "weekend", screen: "stack", root: "#screen-stack" },
  { id: "risk", mode: "eod", screen: "dispatch", root: "#screen-dispatch", subjectScoped: true },
  // the replay mechanics read the same route, but only its evidence nodes (AAR + plan outcome)
  { id: "replay", mode: "weekend", screen: "dispatch", root: "#screen-dispatch", subjectScoped: true,
    nodeSelector: "[data-aar],[data-plan-outcome],[data-execution-state],[data-provenance],[data-cmd-state]" }
];

const ATTRS = ["data-data-state", "data-honest-state", "data-honest", "data-execution-state",
  "data-execution-evidence", "data-provenance", "data-availability", "data-watch-data",
  "data-uncertainty", "data-fixture"];

const GLYPHS = "\u2014\u26a0\u2715\u25cc\u25a3\u25cf"; // em dash / warning / cross / dotted / boxed / dot

/* Read one surface: visible text, accessible text (aria-label / title / sr-only) and state nodes.
   For the dispatch route the text is scoped to the subject (the letter + that subject's journal
   rows): the journal is a long historical ledger and the cell is about THIS subject's statement. */
async function snap(page, surface, symbol) {
  return page.evaluate((cfg) => {
    const roots = Array.from(document.querySelectorAll(cfg.root));
    const out = { text: "", acc: "", nodes: [], present: roots.length > 0 };
    const texts = [], accs = [];
    roots.forEach((root) => {
      let textEls = [root];
      if (cfg.subjectScoped && cfg.symbol) {
        textEls = [root.querySelector("#letter") || root].concat(
          Array.from(root.querySelectorAll('[data-journal^="' + cfg.symbol + '@"]')));
      }
      textEls.forEach((el) => texts.push(el.innerText || el.textContent || ""));
      const accEls = root.querySelectorAll("[aria-label],[title],.sr-only");
      accs.push(Array.from(accEls).map((el) => {
        const sr = el.classList && el.classList.contains("sr-only") ? " " + (el.textContent || "") : "";
        return (el.getAttribute("aria-label") || "") + " " + (el.getAttribute("title") || "") + sr;
      }).join(" | "));
      const stateNodes = cfg.nodeSelector
        ? Array.from(root.querySelectorAll(cfg.nodeSelector))
        : Array.from(root.querySelectorAll("*"));
      stateNodes.forEach((el) => {
        const attrs = {};
        cfg.attrs.forEach((a) => { const v = el.getAttribute(a); if (v !== null) attrs[a] = v; });
        if (!Object.keys(attrs).length) return;
        const cs = getComputedStyle(el);
        out.nodes.push({
          tag: el.tagName.toLowerCase(), cls: String(el.className || ""),
          attrs: attrs,
          text: (el.innerText || el.textContent || "").replace(/\s+/g, " ").trim().slice(0, 500),
          aria: el.getAttribute("aria-label") || "",
          title: el.getAttribute("title") || "",
          dashed: /dashed/.test(cs.outlineStyle) || /dashed/.test(cs.borderLeftStyle) ||
            /dashed/.test(cs.borderTopStyle) || /dashed/.test(cs.borderBottomStyle)
        });
      });
    });
    out.text = texts.join(" | ").replace(/\s+/g, " ").trim().slice(0, 200000);
    out.acc = accs.join(" | ").replace(/\s+/g, " ").trim().slice(0, 200000);
    return out;
  }, { root: surface.root, nodeSelector: surface.nodeSelector || null, attrs: ATTRS,
       subjectScoped: !!surface.subjectScoped, symbol: symbol || null });
}

async function snapAll(page, symbol) {
  const out = {};
  for (const s of SURFACES) {
    await page.evaluate((cfg) => {
      window.__RTS_API.setMode(cfg.mode);
      window.__RTS_API.setScreen(cfg.screen);
    }, s);
    out[s.id] = await snap(page, s, symbol);
  }
  return out;
}

/* (a) the invariant for ONE state node: a non-color cue + an accessible text equivalent.
   With no token given, the node's own state attribute values are the tokens that must appear. */
function stateNodeInvariant(node, token) {
  const tokens = token ? [String(token)] : Object.keys(node.attrs).map((k) => String(node.attrs[k]));
  const blob = (node.text + " " + node.aria + " " + node.title).toUpperCase();
  const words = (node.aria + " " + node.title + " " + node.text).trim();
  const hasAccessibleText = tokens.some((t) => t.length > 2 && blob.indexOf(t.toUpperCase()) !== -1) || words.length > 0;
  const nonColor = node.dashed ||
    tokens.some((t) => t.length > 2 && node.text.toUpperCase().indexOf(t.toUpperCase()) !== -1) ||
    Array.from(GLYPHS).some((g) => node.text.indexOf(g) !== -1);
  return { hasAccessibleText: hasAccessibleText, nonColor: nonColor };
}

function findNode(surfaceSnap, token) {
  const T = String(token).toUpperCase();
  const carriers = surfaceSnap.nodes.filter((n) => Object.keys(n.attrs).some((k) =>
    String(n.attrs[k]).toUpperCase() === T));
  /* prefer the node that STATES the state in words (the reader-facing carrier); fall back to any
     attribute carrier — the global scan then holds every carrier to the non-color standard. */
  return carriers.filter((n) => (n.text + " " + n.aria + " " + n.title).toUpperCase().indexOf(T) !== -1)[0]
    || carriers[0] || null;
}
function tokenOnSurface(surfaceSnap, token) {
  const T = String(token).toUpperCase();
  return surfaceSnap.text.toUpperCase().indexOf(T) !== -1 || surfaceSnap.acc.toUpperCase().indexOf(T) !== -1;
}
/* (b) an ACTUAL claim is a claim only when it is NOT negated in the same breath: every occurrence of
   ACTUAL on a surface must sit next to a negation (never / no / not / alone / without). */
function actualClaim(text) {
  const up = text.toUpperCase();
  let i = up.indexOf("ACTUAL");
  while (i !== -1) {
    const win = up.slice(Math.max(0, i - 70), i + 7);
    if (!/(NEVER|NO\b|NOT\b|ALONE|WITHOUT|PARKED|VOCAB|EXECUTIONEVIDENCE)/.test(win)) return win.trim();
    i = up.indexOf("ACTUAL", i + 6);
  }
  return null;
}

/* the per-surface cells for one matrix row */
async function surfaceCells(page, row, token, extraTokens, symbol) {
  const snaps = await snapAll(page, symbol || null);
  const out = {};
  for (const s of SURFACES) {
    const ss = snaps[s.id];
    if (!ss.present) { cell(s.id, row.id, false, "surface root " + s.root + " is missing"); continue; }
    const named = tokenOnSurface(ss, token);
    const node = findNode(ss, token);
    const inv = node ? stateNodeInvariant(node, token) : { hasAccessibleText: false, nonColor: false };
    cell(s.id, row.id, named,
      token + " is rendered on this surface" + (named ? "" : " — not found in its visible or accessible text"));
    cell(s.id, row.id, !!node,
      token + " is carried by a machine-readable non-color state attribute (no color-only state)");
    if (node) {
      cell(s.id, row.id, inv.hasAccessibleText,
        token + " has an accessible text equivalent (text / aria-label / title / sr-only)");
      cell(s.id, row.id, inv.nonColor,
        token + " has a non-color cue (the words themselves, a dashed rule or a glyph), not a bare colour or bare icon");
    }
    if (row.ambiguous) {
      /* (b) NO cell collapses ambiguous evidence into pass/fail or into a fill */
      const up = ss.text.toUpperCase();
      const claimsFill = /\bFILLED\b/.test(up) && !/NEVER|NOT AN ACTUAL|NO FILL|UNRESOLVED/.test(up);
      const claim = actualClaim(ss.text);
      cell(s.id, row.id, !claimsFill, "no cell renders this ambiguous state as a fill (no bare FILLED claim)");
      cell(s.id, row.id, !claim, "no cell labels daily-OHLC modeling ACTUAL" + (claim ? " (found: " + claim + ")" : ""));
      if (extraTokens && extraTokens.length) {
        const extra = extraTokens.filter((t) => tokenOnSurface(ss, t));
        cell(s.id, row.id, extra.length > 0,
          "the ambiguity is named in words (" + extraTokens.join(" / ") + "): " + (extra.join(",") || "none"));
      }
    }
    out[s.id] = { named: named, node: !!node, inv: inv };
  }
  return out;
}

/* ------------------------------------------------------------------ the matrix rows */
const ROWS = [
  { id: "gap_through", kind: "execution", pass: "declared", fixture: "gap_through", symbol: "SANSERA",
    expect: { modelStatus: "RAN_AWAY", executionState: "NO_FILL", evidence: "MODELED" }, ambiguous: true,
    extraTokens: ["no chase"] },
  { id: "same_bar_ambiguity", kind: "execution", pass: "declared", fixture: "same_bar_ambiguity", symbol: "BAFNAPH",
    expect: { modelStatus: "FILL_UNKNOWN", executionState: "FILL_UNKNOWN", evidence: "MODELED" }, ambiguous: true,
    extraTokens: ["unknowable"] },
  { id: "locked_market", kind: "execution", pass: "real", fixture: null, symbol: "BAFNAPH", byStatus: "LOCKED_MARKET",
    expect: { modelStatus: "LOCKED_MARKET", executionState: "LOCKED_MARKET", evidence: "MODELED" }, ambiguous: true,
    extraTokens: ["no fill possible"] },
  { id: "no_fill", kind: "execution", pass: "real", fixture: null, symbol: null, byStatus: "STOPPED_BEFORE_TRIGGER",
    expect: { modelStatus: "STOPPED_BEFORE_TRIGGER", executionState: "NO_FILL", evidence: "MODELED" }, ambiguous: true },
  { id: "fill_unknown", kind: "execution", pass: "declared", fixture: "same_bar_ambiguity", symbol: "BAFNAPH",
    expect: { modelStatus: "FILL_UNKNOWN", executionState: "FILL_UNKNOWN", evidence: "MODELED" }, ambiguous: true,
    extraTokens: ["unknowable"] },
  { id: "missing_history", kind: "data", pass: "data", fixture: "missing_history", symbol: "VELJAN", expect: { dataState: "MISSING" } },
  { id: "stale_source", kind: "data", pass: "data", fixture: "stale_source", symbol: "SANSERA", expect: { dataState: "STALE" } },
  { id: "wrong_session", kind: "data", pass: "data", fixture: "wrong_session", symbol: "SANSERA", expect: { dataState: "WRONG_SESSION" } },
  { id: "duplicate_session", kind: "data", pass: "data", fixture: "duplicate_session", symbol: "SANSERA", expect: { dataState: "DUPLICATE_SESSION" } },
  { id: "build_degraded", kind: "data", pass: "data", fixture: "build_degraded", symbol: "SANSERA", expect: { dataState: "BUILD_DEGRADED" } },
  { id: "unavailable_supply_heat", kind: "supply", pass: "supply", fixture: null, expect: { availability: "UNAVAILABLE" } }
];

const FIXTURE_IDS = ROWS.map((r) => r.fixture).filter(Boolean).filter((v, i, a) => a.indexOf(v) === i);

/* establish one row's mechanism, assert the product's own resolved state, then the surface cells */
async function runExecutionRow(page, row, mode) {
  const r = await page.evaluate((cfg) => {
    const A = window.__RTS_API, S = window.__RTS_STATE;
    if (cfg.mode === "declared") {
      /* the declared offline condition is active while the frozen observation resolves */
      A.setMode("eod"); A.setScreen("stack");
      A.setFixture(cfg.fixture);
      A.setTurn(0);
      delete S.plans[cfg.symbol];
      A.command("act", cfg.symbol, { planType: "DIRECT" });
      A.setTurn(1);
      S.pinned = cfg.symbol;
      A.setScreen("stack");
      const p = S.plans[cfg.symbol];
      const rec = S.decisions.filter((d) => d.symbol === cfg.symbol).pop();
      return { row: cfg.id, applied: S.fixture, symbol: cfg.symbol,
        unitCondition: (A.unitBy(cfg.symbol) || {}).market_condition || null,
        reveal: rec && rec.revealState ? rec.revealState : null,
        outcome: p && p.replayOutcome ? p.replayOutcome : null };
    }
    return { row: cfg.id, applied: S.fixture, symbol: cfg.symbol, outcome: null };
  }, { id: row.id, mode: mode, fixture: row.fixture, symbol: row.symbol });

  if (mode === "declared") {
    ok(r.applied === row.fixture, "[" + row.id + "] the declared fixture is active while the observation resolves (" + r.applied + ")");
    ok(r.unitCondition === row.fixture,
      "[" + row.id + "] the declared condition travels on the ONE unit view (" + r.unitCondition + ")");
  }
  const o = r.outcome;
  ok(!!o, "[" + row.id + "] the product resolves a plan outcome for this state (" + r.symbol + ")");
  if (!o) return null;
  ok(o.modelStatus === row.expect.modelStatus,
    "[" + row.id + "] ladder status is " + row.expect.modelStatus + " (got " + o.modelStatus + ")");
  ok(o.executionState === row.expect.executionState,
    "[" + row.id + "] executionState is " + row.expect.executionState + " (got " + o.executionState + ")");
  ok(o.executionEvidence === row.expect.evidence,
    "[" + row.id + "] executionEvidence is " + row.expect.evidence + " from frozen OHLC (got " + o.executionEvidence + ")");
  ok(o.fillPrice === null,
    "[" + row.id + "] NO fill price is attached to an unresolved/ambiguous state (fillPrice " + JSON.stringify(o.fillPrice) + ")");
  ok(!!o.provenance && /MODELED from the frozen OHLC observation/.test(o.provenance),
    "[" + row.id + "] the outcome carries the MODELED provenance statement (" + o.provenance + ")");
  ok(o.executionEvidence !== "ACTUAL",
    "[" + row.id + "] daily-OHLC modeling is never promoted to ACTUAL");
  return o;
}

async function run() {
  console.log("=== V26 HONEST-STATE MATRIX (five working surfaces) ===\n");
  const browser = await chromium.launch({ headless: true });
  const page = await browser.newPage({ viewport: { width: 1440, height: 900 }, colorScheme: "light" });
  const pageErrs = [];
  page.on("pageerror", (e) => pageErrs.push(e.message));
  await page.goto(PAGE, { waitUntil: "load" });
  await page.waitForSelector('body[data-ready="true"]');

  /* ---------------------------------------------------------------- 0. vocabulary + fixture inventory */
  console.log("--- VOCABULARY & FIXTURE INVENTORY ---");
  const inv = await page.evaluate(() => ({
    vocab: window.__RTS_API.vocab(),
    fixtures: Array.from(document.querySelectorAll("#fixture-select option")).map((o) => o.value),
    honestStates: window.__RTS_API.honestStates(),
    modes: window.__RTS_API.modes()
  }));
  ok(inv.vocab.executionEvidence.join(",") === "UNAVAILABLE,MODELED,ACTUAL",
    "V00E executionEvidence vocabulary is UNAVAILABLE / MODELED / ACTUAL (" + inv.vocab.executionEvidence.join("/") + ")");
  ok(inv.vocab.executionState.join(",") === "PLANNED,NOT_TRIGGERED,NO_FILL,FILL_UNKNOWN,LOCKED_MARKET,RESOLVED",
    "V00E executionState vocabulary is complete (" + inv.vocab.executionState.join("/") + ")");
  ok(inv.vocab.dataState.join(",") === "AVAILABLE,MISSING,STALE,WRONG_SESSION,DUPLICATE_SESSION,BUILD_DEGRADED",
    "V00E dataState vocabulary is complete (" + inv.vocab.dataState.join("/") + ")");
  ok(inv.modes.sort().join(",") === "eod,live,weekend", "the three professional modes are present (" + inv.modes.join("/") + ")");
  FIXTURE_IDS.forEach((f) => {
    ok(inv.fixtures.indexOf(f) !== -1, "fixture '" + f + "' is declared in the fixture inventory");
  });

  /* ---------------------------------------------------------------- 1. reachability census (real tape) */
  console.log("\n--- REACHABILITY CENSUS: which V06 ladder states the FROZEN tape reaches ---");
  const census = await page.evaluate(() => {
    const A = window.__RTS_API, S = window.__RTS_STATE, D = window.RTS;
    A.setMode("eod"); A.setScreen("stack");
    A.acknowledgeBrief();
    const counts = {}, first = {};
    /* one lock round per session: a plan is locked from session t's evidence and resolved against
       session t+1 (a plan is never resolved against the session it was locked in, and a recorded
       outcome is never silently re-resolved). */
    for (let t = 0; t < D.sessions.length - 1; t++) {
      A.setTurn(t);
      D.units.forEach((u) => {
        delete S.plans[u.symbol];
        A.command("act", u.symbol, { planType: "DIRECT" });
      });
      A.setTurn(t + 1);
      Object.keys(S.plans).forEach((sym) => {
        const p = S.plans[sym];
        if (!p.replayOutcome || p.replayOutcome.turn !== t + 1) return;
        const st = p.replayOutcome.modelStatus;
        counts[st] = (counts[st] || 0) + 1;
        if (!first[st]) first[st] = { sym: sym, turn: t + 1, lockTurn: t,
          ev: p.replayOutcome.executionEvidence, state: p.replayOutcome.executionState,
          fill: p.replayOutcome.fillPrice, reason: p.replayOutcome.reason };
      });
    }
    return { counts: counts, first: first, sessions: D.sessions.length, units: D.units.length };
  });
  console.log("    census over " + census.units + " units x " + (census.sessions - 1) +
    " lock rounds (session t locked, resolved at t+1): " + JSON.stringify(census.counts));
  console.log("    first occurrences: " + JSON.stringify(census.first));
  ok((census.counts.LOCKED_MARKET || 0) >= 1 && (census.counts.STOPPED_BEFORE_TRIGGER || 0) >= 1 &&
     (census.counts.FILLED || 0) >= 1,
    "the real frozen tape reaches LOCKED_MARKET (" + (census.counts.LOCKED_MARKET || 0) + "), NO_FILL (" +
    (census.counts.STOPPED_BEFORE_TRIGGER || 0) + ") and RESOLVED (" + (census.counts.FILLED || 0) + ") with no fixture at all");
  // [NA-1] declared absence: the no-chase and same-bar branches are not on this tape
  ok(!census.counts.RAN_AWAY && !census.counts.FILL_UNKNOWN,
    "[NA-1] the frozen tape reaches neither RAN_AWAY nor FILL_UNKNOWN with derived plans — those two states are covered by DECLARED fixture conditions, never by a synthesised bar");

  /* the real-tape rows are re-established from the census's own first occurrence */
  console.log("\n--- MATRIX: 11 required states x 5 working surfaces ---");
  for (const row of ROWS.filter((r) => r.pass === "real")) {
    const fact = census.first[row.byStatus];
    ok(!!fact, "[" + row.id + "] the real frozen tape resolves this state (" + row.byStatus + ")");
    if (!fact) continue;
    const r = await page.evaluate((cfg) => {
      const A = window.__RTS_API, S = window.__RTS_STATE;
      A.setMode("eod"); A.setScreen("stack");
      A.setTurn(cfg.lockTurn);
      delete S.plans[cfg.symbol];
      A.command("act", cfg.symbol, { planType: "DIRECT" });
      A.setTurn(cfg.lockTurn + 1);
      S.pinned = cfg.symbol;
      A.setScreen("stack");
      const p = S.plans[cfg.symbol];
      const rec = S.decisions.filter((d) => d.symbol === cfg.symbol).pop();
      return { symbol: cfg.symbol, lockTurn: cfg.lockTurn,
        outcome: p && p.replayOutcome ? p.replayOutcome : null,
        reveal: rec && rec.revealState ? rec.revealState : null };
    }, { symbol: fact.sym, lockTurn: fact.lockTurn });
    const o = r.outcome;
    ok(!!o, "[" + row.id + "] re-locking " + fact.sym + " at session " + (fact.lockTurn + 1) + " resolves the state");
    if (!o) continue;
    ok(o.modelStatus === row.expect.modelStatus && o.executionState === row.expect.executionState,
      "[" + row.id + "] real-tape outcome is " + o.modelStatus + " -> " + o.executionState + " (" + r.symbol + " at " + o.session + ")");
    ok(o.executionEvidence === "MODELED" && o.fillPrice === null,
      "[" + row.id + "] real-tape outcome is MODELED with no fill price (evidence " + o.executionEvidence + ", fill " + JSON.stringify(o.fillPrice) + ")");
    ok(!!r.reveal && r.reveal.executionState === o.executionState,
      "[" + row.id + "] the reveal attachment carries the SAME executionState as the plan (" +
      (r.reveal && r.reveal.executionState) + " vs " + o.executionState + ")");
    await surfaceCells(page, row, row.expect.executionState, row.extraTokens, r.symbol);
  }

  /* the declared-condition rows: the fixture is active while the frozen observation resolves */
  for (const row of ROWS.filter((r) => r.pass === "declared")) {
    const o = await runExecutionRow(page, row, "declared");
    if (o) await surfaceCells(page, row, row.expect.executionState, row.extraTokens, row.symbol);
  }

  /* ---------------------------------------------------------------- 2. data-state rows */
  console.log("\n--- DATA-STATE ROWS ---");
  for (const row of ROWS.filter((r) => r.pass === "data")) {
    const r = await page.evaluate((cfg) => {
      const A = window.__RTS_API, S = window.__RTS_STATE;
      A.setMode("eod"); A.setScreen("stack");
      A.setTurn(0);
      delete S.plans[cfg.symbol];
      A.command("act", cfg.symbol, { planType: "DIRECT" });
      /* the source condition is declared BEFORE the forward step, so the reveal attaches the very
         condition the reader is looking at (the same condition every surface then renders) */
      A.setFixture(cfg.fixture);
      A.setTurn(1);
      S.pinned = cfg.symbol;
      A.setScreen("stack");
      const u = A.unitBy(cfg.symbol);
      const rec = S.decisions.filter((d) => d.symbol === cfg.symbol).pop();
      return { applied: S.fixture, unit: u ? { dataState: u.dataState, honest: u.honest } : null,
        reveal: rec && rec.revealState ? rec.revealState : null,
        planOutcome: S.plans[cfg.symbol] && S.plans[cfg.symbol].replayOutcome ? S.plans[cfg.symbol].replayOutcome : null };
    }, { symbol: row.symbol, fixture: row.fixture });
    ok(r.unit && r.unit.dataState === row.expect.dataState,
      "[" + row.id + "] the unit view resolves dataState " + row.expect.dataState +
      " (got " + (r.unit && r.unit.dataState) + " for " + row.symbol + ")");
    ok(!!r.reveal && r.reveal.dataState === row.expect.dataState,
      "[" + row.id + "] the reveal attachment records the source condition (" +
      (r.reveal && r.reveal.dataState) + ")");
    ok(!!r.planOutcome && r.planOutcome.executionEvidence === "MODELED",
      "[" + row.id + "] a degraded source does not fabricate an outcome: the plan is still MODELED, never ACTUAL");
    await surfaceCells(page, row, row.expect.dataState, null, row.symbol);
  }

  /* ---------------------------------------------------------------- 3. UNAVAILABLE supply/heat */
  console.log("\n--- UNAVAILABLE SUPPLY / HEAT (desk chrome, shared by all five surfaces) ---");
  const supply = await page.evaluate(() => {
    const A = window.__RTS_API;
    A.setFixture("normal");
    A.setMode("eod"); A.setScreen("stack");
    const sc = document.getElementById("scarcity");
    const caps = Array.from(sc.querySelectorAll('[data-scarcity$="-cap"]')).map((n) => (n.textContent || "").trim());
    const vals = Array.from(sc.querySelectorAll("[data-scarcity]")).map((n) => (n.textContent || "").trim());
    const perMode = {};
    [["eod", "stack"], ["live", "stack"], ["weekend", "stack"], ["eod", "dispatch"], ["weekend", "dispatch"]].forEach((p) => {
      A.setMode(p[0]); A.setScreen(p[1]);
      const el = document.getElementById("scarcity");
      const cs = getComputedStyle(el);
      perMode[p[0] + "/" + p[1]] = { vis: cs.display !== "none" && cs.visibility !== "hidden",
        avail: el.getAttribute("data-availability"),
        supply: el.getAttribute("data-supply-state"), heat: el.getAttribute("data-heat-state"),
        em: (el.innerText || "").indexOf("\u2014") !== -1 };
    });
    A.setMode("eod"); A.setScreen("stack");
    return { caps: caps, vals: vals, perMode: perMode,
      text: (sc.innerText || "").replace(/\s+/g, " "),
      title: sc.getAttribute("title") || "" };
  });
  const supplyRow = ROWS.filter((r) => r.pass === "supply")[0];
  ok(supply.caps.length === 2 && supply.caps.every((c) => !/\d/.test(c)),
    "[unavailable_supply_heat] supply and heat caps are em dashes — NO cap number is invented (" + JSON.stringify(supply.caps) + ")");
  ok(supply.vals.every((v) => v === "\u2014") || supply.vals.filter((v) => v === "\u2014").length >= 4,
    "[unavailable_supply_heat] the supply/heat values render em dashes, never a default (" + JSON.stringify(supply.vals) + ")");
  ok(/UNAVAILABLE/.test(supply.text.toUpperCase()) && /fail closed|PARKED/i.test(supply.text) && supply.title.length > 0,
    "[unavailable_supply_heat] the block states UNAVAILABLE with its reason and a title, never a default (" + supply.text + ")");
  Object.keys(supply.perMode).forEach((k) => {
    const m = supply.perMode[k];
    cell(k, supplyRow.id, m.vis && m.avail === "UNAVAILABLE" && m.supply === "unavailable" && m.heat === "unavailable" && m.em,
      "[NA-4] supply/heat UNAVAILABLE renders unchanged in this surface context (" + JSON.stringify(m) + ")");
  });
  /* [NA-4] the block is desk chrome, so its own node is asserted once, at document level */
  const chromeSnap = await page.evaluate(() => {
    const sc = document.getElementById("scarcity");
    const cs = getComputedStyle(sc);
    return { present: !!sc, dashed: /dashed/.test(cs.borderLeftStyle) || /dashed/.test(cs.borderTopStyle),
      avail: sc.getAttribute("data-availability"), text: (sc.innerText || "").replace(/\s+/g, " "),
      aria: sc.getAttribute("aria-label") || "", title: sc.getAttribute("title") || "" };
  });
  ok(chromeSnap.present && chromeSnap.avail === "UNAVAILABLE" && /UNAVAILABLE/.test(chromeSnap.text) &&
     /\u2014/.test(chromeSnap.text) && chromeSnap.title.length > 0,
    "[NA-4] the scarcity block states UNAVAILABLE in words, with em dashes and a title (" +
    chromeSnap.text + " | " + chromeSnap.title.slice(0, 90) + ")");

  /* ---------------------------------------------------------------- 4. [NA-2] the one ladder */
  console.log("\n--- [NA-2] SAME-BAR BRANCH IDENTITY AGAINST THE SINGLE LADDER ---");
  const ladder = await page.evaluate(() => {
    const D = window.DeskAnalytics;
    if (!D || !D.resolveAmbush) return null;
    const plan = { trigger: 100, stop: 94, adr: 3.0 };
    return {
      sameBar: D.resolveAmbush(plan, { o: 99, h: 101, l: 93, c: 97 }),      // trigger and stop in one bar
      gap: D.resolveAmbush(plan, { o: 104, h: 106, l: 103, c: 105 }),        // open past the no-chase ceiling
      locked: D.resolveAmbush(plan, { o: 105, h: 105, l: 105, c: 105 }),
      stopped: D.resolveAmbush(plan, { o: 96, h: 97, l: 93, c: 94 }),
      declared: D.resolveAmbush(plan, { o: 99, h: 101, l: 93, c: 97 }, "same_bar_ambiguity"),
      twoArgUnchanged: D.resolveAmbush(plan, { o: 99, h: 101, l: 99, c: 100 }).status
    };
  });
  ok(ladder && ladder.sameBar.status === "FILL_UNKNOWN" && /same-bar|unknowable/.test(ladder.sameBar.note),
    "[NA-2] the ladder's same-bar trigger/stop branch yields FILL_UNKNOWN and says the order is unknowable (" +
    (ladder && ladder.sameBar.note) + ")");
  ok(ladder && ladder.gap.status === "RAN_AWAY" && /no chase/.test(ladder.gap.note),
    "[NA-2] the ladder's no-chase branch yields RAN_AWAY (" + (ladder && ladder.gap.note) + ")");
  ok(ladder && ladder.locked.status === "LOCKED_MARKET" && ladder.stopped.status === "STOPPED_BEFORE_TRIGGER",
    "[NA-2] locked market and stopped-before-trigger stay their own distinct states (" +
    (ladder && (ladder.locked.status + " / " + ladder.stopped.status)) + ")");
  ok(ladder && ladder.declared.status === "FILL_UNKNOWN" && /declared offline fixture condition/.test(ladder.declared.note),
    "[NA-2] a DECLARED condition routes through the same ladder and names itself a fixture state (" +
    (ladder && ladder.declared.note) + ")");
  ok(ladder && ladder.twoArgUnchanged === "FILLED",
    "[NA-2] the two-argument ladder call is unchanged (engine compatibility)");

  /* ---------------------------------------------------------------- 5. record integrity + reveal attachment */
  console.log("\n--- DECISION RECORD, REVEAL ATTACHMENT, PROVENANCE CONSISTENCY ---");
  const integrity = await page.evaluate(() => {
    const A = window.__RTS_API, S = window.__RTS_STATE;
    A.setFixture("normal");
    A.setMode("eod"); A.setScreen("stack"); A.setTurn(0);
    const sym = "SANSERA";
    delete S.plans[sym];
    A.command("act", sym, { planType: "DIRECT" });
    S.pinned = sym;
    A.setScreen("stack");
    const rec = S.decisions.filter((d) => d.symbol === sym).pop();
    const snapOf = () => ({
      uid: rec.uid, symbol: rec.symbol, command: rec.command, action: rec.action, reason: rec.reason,
      planType: rec.planType, timestamp: rec.timestamp, ts: rec.ts, session: rec.session,
      sourceMode: rec.sourceMode, planVersion: rec.planVersion, turn: rec.turn, stance: rec.stance
    });
    const preJSON = JSON.stringify(snapOf());
    const revealBefore = !!rec.revealState;
    A.setTurn(1);                       // a forward step resolves the plan and attaches the reveal
    const postJSON = JSON.stringify(snapOf());
    const plan = S.plans[sym];
    const outcome = plan && plan.replayOutcome ? plan.replayOutcome : null;
    const revealJournal = S.journal.filter((j) => j.uid === rec.uid && j.action === "reveal");
    /* the same statement must be readable on every surface that carries the plan evidence */
    const surfaces = {};
    const revTurn = rec.revealState ? rec.revealState.turn : null;
    const aarSel = '[data-journal-uid="' + rec.uid + '"] [data-aar]';
    [["eod", "eod", "stack", "#screen-stack"], ["live", "live", "stack", "#live-watch"],
     ["weekend", "weekend", "stack", "#screen-stack"], ["risk", "eod", "dispatch", "#screen-dispatch"],
     ["replay", "weekend", "dispatch", "#screen-dispatch"]].forEach((p) => {
      A.setMode(p[1]); A.setScreen(p[2]);
      const root = document.querySelector(p[3]);
      const nodes = root ? Array.from(root.querySelectorAll(
        '[data-plan-outcome="' + sym + '"],[data-live-plan="' + sym + '"],' + aarSel)) : [];
      surfaces[p[0]] = nodes.map((n) => ({
        ev: n.getAttribute("data-execution-evidence"), st: n.getAttribute("data-execution-state"),
        prov: n.getAttribute("data-provenance"), text: (n.innerText || n.textContent || "").replace(/\s+/g, " ").slice(0, 240)
      }));
    });
    A.setMode("eod"); A.setScreen("dispatch");
    return { unchanged: preJSON === postJSON, revealBefore: revealBefore, reveal: rec.revealState || null,
      outcome: outcome, journal: revealJournal.map((j) => ({ uid: j.uid, ev: j.executionEvidence,
        st: j.executionState, dataState: j.dataState, prov: j.provenanceToken, note: j.note })),
      planStatus: plan ? plan.status : null, surfaces: surfaces, vocab: A.vocab() };
  });
  ok(integrity.unchanged,
    "the append-only decision record is byte-identical after the reveal (command / reason / planType / timestamp / session / sourceMode / planVersion / stance unchanged)");
  ok(!integrity.revealBefore && !!integrity.reveal,
    "the reveal ATTACHES evidence to the pre-reveal record instead of rewriting it");
  const rv = integrity.reveal || {};
  ok(!!rv.executionEvidence && integrity.vocab.executionEvidence.indexOf(rv.executionEvidence) !== -1,
    "reveal executionEvidence is canonical (" + rv.executionEvidence + ")");
  ok(!!rv.executionState && integrity.vocab.executionState.indexOf(rv.executionState) !== -1,
    "reveal executionState is canonical (" + rv.executionState + ")");
  ok(!!rv.provenance && /MODELED|UNAVAILABLE/.test(rv.provenance) && !!rv.provenanceToken,
    "reveal carries its provenance statement and token (" + rv.provenanceToken + " / " + rv.provenance + ")");
  ok(rv.executionEvidence === (integrity.outcome ? integrity.outcome.executionEvidence : "UNAVAILABLE") &&
     rv.executionState === (integrity.outcome ? integrity.outcome.executionState : null),
    "reveal evidence/state AGREES with the plan's replay outcome (" + rv.executionEvidence + "/" + rv.executionState +
    " vs " + (integrity.outcome ? integrity.outcome.executionEvidence + "/" + integrity.outcome.executionState : "none") + ")");
  ok(integrity.journal.length === 1 && integrity.journal[0].ev === rv.executionEvidence &&
     integrity.journal[0].st === rv.executionState && integrity.journal[0].prov === rv.provenanceToken,
    "the reveal is also ONE journal append keyed by the record's uid with the same evidence / state / token (" +
    JSON.stringify(integrity.journal) + ")");
  ok(integrity.planStatus === "PLANNED" && !!integrity.outcome && integrity.outcome.executionEvidence === "MODELED",
    "the hypothetical plan stays PLANNED and its daily-OHLC outcome is MODELED, never an actual fill");
  /* (c) the same statement through every surface */
  const surfKeys = Object.keys(integrity.surfaces);
  const token = rv.provenanceToken;
  const withToken = surfKeys.filter((k) => integrity.surfaces[k].some((n) => n.prov === token));
  ok(withToken.length === 5,
    "the identical provenance token (" + token + ") is carried on all five working surfaces (" + withToken.join(",") + ")");
  const withState = surfKeys.filter((k) => integrity.surfaces[k].some((n) =>
    n.st === (rv.executionState || null) && String(n.ev) === rv.executionEvidence));
  ok(withState.length === 5,
    "the identical executionState + evidence pair is carried on all five working surfaces (" + withState.join(",") + ")");
  surfKeys.forEach((k) => {
    const st = integrity.surfaces[k].filter((n) => n.st).map((n) => n.st);
    ok(st.length === 0 || st.every((x) => x === rv.executionState),
      "no surface disagrees about the execution state of " + k + " (" + st.join(",") + ")");
  });

  /* ---------------------------------------------------------------- 6. (a) global non-color / accessible scan */
  console.log("\n--- (a) NON-COLOR INDICATOR + ACCESSIBLE TEXT, SCANNED ON EVERY SURFACE ---");
  await page.evaluate(() => {
    window.__RTS_API.setFixture("stale_source");
    window.__RTS_API.setMode("eod"); window.__RTS_API.setScreen("stack");
  });
  const scans = await snapAll(page);
  let scanned = 0, badColor = 0, badAcc = 0;
  const badDetail = [];
  for (const s of SURFACES) {
    for (const n of scans[s.id].nodes) {
      scanned++;
      const inv3 = stateNodeInvariant(n, null);
      if (!inv3.nonColor) { badColor++; badDetail.push("colour-only " + s.id + ":" + n.tag + "." + n.cls + " " + JSON.stringify(n.attrs)); }
      if (!inv3.hasAccessibleText) { badAcc++; badDetail.push("no-accessible-text " + s.id + " " + JSON.stringify(n.attrs)); }
    }
  }
  ok(scanned > 0 && badColor === 0 && badAcc === 0,
    "every state node on all five surfaces carries a non-color cue AND an accessible text equivalent (" +
    scanned + " nodes scanned, " + badColor + " colour-only, " + badAcc + " without accessible text" +
    (badDetail.length ? "; e.g. " + badDetail.slice(0, 4).join(" | ") : "") + ")");

  /* ---------------------------------------------------------------- 7. (d) Live Monitor UNAVAILABLE for an unapproved source */
  console.log("\n--- (d) LIVE MONITOR: UNAVAILABLE FOR AN UNAPPROVED SOURCE ---");
  const live = await page.evaluate(() => {
    const A = window.__RTS_API, S = window.__RTS_STATE;
    A.setFixture("unavailable_source");
    A.setMode("live"); A.setScreen("stack");
    const src = document.querySelector('[data-component="live-source"]');
    const rows = Array.from(document.querySelectorAll("[data-live-plan]")).map((r) => ({
      sym: r.getAttribute("data-live-plan"), data: r.getAttribute("data-watch-data"),
      exec: r.getAttribute("data-execution-state"), ev: r.getAttribute("data-execution-evidence"),
      text: (r.innerText || "").replace(/\s+/g, " ")
    }));
    const units = window.RTS.units.map((u) => A.unitBy(u.symbol)).filter(Boolean);
    const fixtures = Array.from(document.querySelectorAll("#fixture-select option")).map((o) => o.value);
    A.setFixture("normal");
    return {
      liveSource: src ? src.getAttribute("data-live-source") : null,
      parked: src ? src.getAttribute("data-live-source-parked") : null,
      srcText: src ? (src.innerText || "").replace(/\s+/g, " ") : "",
      rows: rows, fixtures: fixtures,
      unavailableUnits: units.filter((u) => u.dataState === "UNAVAILABLE").length,
      fabricated: units.filter((u) => u.dataState === "UNAVAILABLE" && u.trigger === "hit").length
    };
  });
  ok(live.liveSource === "unavailable" && live.parked === "v95",
    "(d) the live source is explicitly UNAVAILABLE and PARKED in V95");
  ok(/never fabricates a signal/i.test(live.srcText) && /MODELED outcomes, never ACTUAL fill evidence/i.test(live.srcText),
    "(d) the notice states daily OHLC gives MODELED outcomes, never ACTUAL fill evidence, and never fabricates a signal");
  ok(live.rows.length > 0 && live.rows.every((r) => r.data === "UNAVAILABLE"),
    "(d) every watched plan reports dataState UNAVAILABLE under an unapproved source (" +
    live.rows.map((r) => r.sym + ":" + r.data).join(",") + ")");
  ok(live.unavailableUnits > 0 && live.fabricated === 0,
    "(d) no unit invents a trigger under an unapproved source (" + live.fabricated + " fabricated of " +
    live.unavailableUnits + " unavailable)");

  /* ---------------------------------------------------------------- 8. page errors */
  ok(pageErrs.length === 0, "no page errors across the whole matrix (" + pageErrs.length + ")");

  await browser.close();
  console.log("\n=== V26 MATRIX: " + pass + " PASSED, " + fail + " FAILED ===");
  if (fail) {
    console.log("\nFAILED CELLS:");
    failures.forEach((f) => console.log("  - " + f));
  }
  process.exit(fail ? 1 : 0);
}

run().catch((e) => {
  console.error(e);
  process.exit(1);
});
