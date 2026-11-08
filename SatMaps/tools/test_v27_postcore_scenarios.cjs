// tools/test_v27_postcore_scenarios.cjs — V27: the post-core honest-state scenario bank (D1-D35).
//
// Bank:      design/DESIGN_GAME_MECHANICS_2026-09-19.md §10 "Scenario bank: how should the tool
//            show…?" — the 35 rows D1-D9 (10.1 Discovery), E1-E10 (10.2 Entry), X1-X6 (10.3 Exit),
//            M1-M6 (10.4 Trade management), N1-N4 (10.5 The whole night).
// Spec:      design/V00E_HONEST_STATE_CONTRACT_2026-09-19.md (canonical state + command vocabulary,
//            honest-state rendering, no cell collapses evidence into pass/fail, daily OHLC is never
//            ACTUAL fill evidence).
// Contract:  every cell carries its bank id (D…/E…/X…/M…/N…), preserves the V00E canonical state
//            dimensions (executionEvidence / executionState / dataState / honest-state / reviewState
//            / cardLifecycle / workflowPhase / commands) and WEAKENS NO existing disclosure or
//            evidence distinction (the NO-WEAKENING GUARD section below re-asserts the frozen T0 fact
//            set, the T2 granular inventory, the MODELED provenance statement, the sizing-withheld
//            disclosure and the honest-state look inventory on the live product).
//
// CLASSIFICATION (each of the 35 rows is classified ONCE, and the classification is itself asserted):
//   COVERED-ELSEWHERE  an existing check in tools/test_v26_honest_state_matrix.cjs /
//                      tools/test_v23_release_closure.cjs / tools/test_v19_gates.cjs /
//                      tools/test_v25_live_monitor.cjs already asserts the scenario's state; this
//                      suite names that check (asserted by regex against the suite source) and
//                      re-asserts the same state on the live product.
//   ASSERTED-NEW       the product genuinely holds and surfaces the scenario's facts; asserted here
//                      against the real frozen tape / the real stores.
//   ABSENT             the product cannot exercise the scenario today. Recorded with the exact gap
//                      and the bank's own proposal quoted, and the absence itself is asserted (the
//                      missing field / the missing renderer / the missing state is measured), never
//                      faked and never silently skipped.
//   The machine-readable result is written to design/data/v27_scenario_coverage.json.
//
// RED-FIRST (this suite was written before the product fixes it asks for, run, and its red cells
// recorded; the raw first-run stdout is quoted in design/REPORT_V27_SCENARIOS_20260920.md):
//   The FIRST run (no product change yet) ended 137 cells with 10 red:
//     * PRODUCT GAPS - cell[D3] x3: the young state rendered as a bare word ("AVAILABLE · young") with
//       no session count on the roster chip, and the dossier card carried no young badge at all (the
//       state lived in the class + aria text only); cell[D8] x3: no per-symbol answer to "why isn't
//       this name in tonight's hand" existed for the name the reader opened (only the Dispatch's
//       rejected block named reasons, never the pinned subject).
//     * SUITE-SIDE harness defects this run exposed in ITS OWN cells (fixed in this file, not in the
//       product): cell[E3] read a roster row for a name that was not on the hand; cell[E6] x2 read the
//       liquidity evidence from the wrong container and at the wrong turn; cell[N1] expected Live
//       Monitor's empty state while earlier cells had plans locked.
//   Both product gaps were then fixed minimally in design/prototype/rts_game.js (documented there as
//   V27 D3 / V27 D8: the young badge carries `N/200 sessions`, and the pinned subject's card states
//   IN TONIGHT'S HAND / FILTERED OUT with the exact rule reason / NOT SELECTED) and the suite re-run to
//   green: 137 PASSED, 0 FAILED.
//
//   node tools/test_v27_postcore_scenarios.cjs < /dev/null   (plain, foreground)
"use strict";

const path = require("path");
const fs = require("fs");
const SATMAPS = path.resolve(__dirname, "..");
const NM = path.resolve(SATMAPS, "..", "unidesk_terminal", "node_modules");
const { chromium } = require(path.join(NM, "playwright"));

const PAGE = "file:///" + path.join(SATMAPS, "design", "prototype", "rts_game.html").replace(/\\/g, "/");
const OUT_JSON = path.join(SATMAPS, "design", "data", "v27_scenario_coverage.json");
const BANK_FILE = path.join(SATMAPS, "design", "DESIGN_GAME_MECHANICS_2026-09-19.md");

let pass = 0, fail = 0;
const failures = [];
function ok(cond, msg) {
  if (cond) { console.log("  [PASS] " + msg); pass++; }
  else { console.error("  [FAIL] " + msg); fail++; failures.push(msg); }
}
function cell(id, cond, detail) { ok(cond, "cell[" + id + "] " + detail); }

/* evidence lines are collected per scenario and written into the coverage map */
const EV = {};
function ev(id, text) { (EV[id] = EV[id] || []).push(text); }

/* the named existing suites this classification cites, read from disk (the check IS the file) */
const SRC = {};
function src(rel) {
  if (SRC[rel] === undefined) SRC[rel] = fs.readFileSync(path.join(SATMAPS, rel), "utf8");
  return SRC[rel];
}
function hasCheck(rel, re) { return re.test(src(rel)); }
const V26 = "tools/test_v26_honest_state_matrix.cjs";
const V23 = "tools/test_v23_release_closure.cjs";
const V25 = "tools/test_v25_live_monitor.cjs";
const V19 = "tools/test_v19_gates.cjs";

/* ------------------------------------------------------------------ the 35 bank rows */
const SCEN = [
  /* 10.1 Discovery */
  { id: "D1", section: "10.1 Discovery", q: "that a \u201cleading theme\u201d is really one or two names carrying the median",
    status: "ABSENT", gap: "the payload's territories carry no concentration / dispersion / contribution field (keys measured on the live payload) and no member-return dispersion metric exists anywhere in the desk, so the share of the median carried by the top names cannot be computed, let alone rendered.",
    proposal: "Theme header shows `led by 2 of 18`; the other members render faded" },
  { id: "D2", section: "10.1 Discovery", q: "a top-decile RS stock sitting in a bottom-quartile industry",
    status: "ABSENT", gap: "the stock's within-industry rank is rendered (dossier: `RS63 percentile 97.1 within Auto Components (rank 3 of 110)`; dispatch: `industry rank 3 of 133`) and the theme median is rendered on the theme surface, but no industry-strength rank or quartile is computed and no divergence tag exists, so the CONFLICT the bank names is never stated. The bank's own data column says `have`; against the current payload that is wrong: `divergent` does not exist on any unit.",
    proposal: "Neutral tag `leader in weak group`, with the industry's rank beside it; no colour judgement" },
  { id: "D3", section: "10.1 Discovery", q: "a base whose history is too short for a 200DMA verdict",
    status: "ASSERTED-NEW", gap: "the badge form the bank proposes carries the session count (`young: 165/200 sessions`); the count was not rendered before this slice (only the state word), and it is added here.",
    proposal: "Separate `young: 165/200 sessions` badge; never merged into pass or fail" },
  { id: "D4", section: "10.1 Discovery", q: "that a candidate's inputs are stale or missing",
    status: "ASSERTED-NEW", gap: "the aggregate count form the bank proposes (`2 of 9 inputs missing`) is not built: the desk names each withheld input with its reason and states the stale as-of age, but never counts them against a declared denominator.",
    proposal: "Coverage line on the card, `2 of 9 inputs missing: delivery, surveillance (stale 09-05)`" },
  { id: "D5", section: "10.1 Discovery", q: "that two candidates are effectively the same bet",
    status: "ABSENT", gap: "no correlation field exists on any unit (measured), no co-movement is computed anywhere in the desk (no `moves with` renderer exists), and the compare rail shows the same five stored fields side by side without computing any shared risk. The bank's own data column already declares this: `partial (correlation not computed)`.",
    proposal: "Pair marker `moves with X`; the second card shows `adds to existing theme exposure`" },
  { id: "D6", section: "10.1 Discovery", q: "a name that has sat on the watchlist for weeks and never triggered",
    status: "ABSENT", gap: "no setupAge / stage-history field exists (measured: no `setupAge`, `setup_age` or `stage` key on any unit) and no surface counts sessions since a watch. The watch record carries a turn stamp (state.watched + the journal), so the age is derivable, but nothing renders it and nothing proposes retiring the name.",
    proposal: "Age counter `28 sessions, no trigger`; after N sessions, suggests retiring it with one click" },
  { id: "D7", section: "10.1 Discovery", q: "that a theme just turned weak while its names still look fine individually",
    status: "ABSENT", gap: "no theme state-change detection and no dated marker exist (no `weakened` renderer in the shipped sources). The per-turn medians ARE real and DO move (measured: auto-components 87.23 pp at turn 1 -> 71.29 pp at turn 13, and the theme order changes between the last two turns), so the data is held; the state statement and its date are not.",
    proposal: "Every card in that theme carries `theme weakened since <date>`" },
  { id: "D8", section: "10.1 Discovery", q: "why a stock you expected isn't in the shortlist",
    status: "ASSERTED-NEW", gap: "the Dispatch already names every rejected symbol with its rule reason, but there was no per-symbol answer for the name you are actually looking at; the pinned subject's dossier now states in tonight's hand / filtered out with the exact rule reason / not selected by the declared rule. No symbol search resolves the gate for an arbitrary name (the theme search filters the matrix by symbol and states no reason).",
    proposal: "Searching a symbol shows `filtered: base 3.2 ADR > 2.5 limit` instead of nothing" },
  { id: "D9", section: "10.1 Discovery", q: "a setup that only qualifies because of one outlier day",
    status: "ABSENT", gap: "no last-bar contribution metric exists: nothing re-evaluates a screen with the latest bar removed, and no `signal depends on today` flag exists. The per-session replay store holds every input the check would need, but the check itself is not built.",
    proposal: "`signal depends on today` flag when removing the last bar drops it out of the screen" },
  /* 10.2 Entry */
  { id: "E1", section: "10.2 Entry", q: "that a trigger ran away",
    status: "COVERED-ELSEWHERE", covers: V26 + " row `gap_through` (executionState NO_FILL, modelStatus RAN_AWAY, evidence MODELED, extraToken `no chase`, asserted on all five working surfaces) + the ladder branch asserted in the [NA-2] section of that suite",
    gap: "the bank's `stays visible for 3 sessions` window is not modelled (a resolved plan keeps its outcome; no session counter exists).",
    proposal: "Card flips to a greyed `ran away +2.1 ADR past trigger, no entry`. No buy action exists on it. It stays visible for 3 sessions so missing it is a normal, visible outcome" },
  { id: "E2", section: "10.2 Entry", q: "a trigger that hit on weak volume",
    status: "ASSERTED-NEW", gap: "the payload carries no delivery or VWAP field (measured on all 32 units), so the `delivery weak` half of the bank's marker cannot be built; the desk also refuses to judge conviction, so only the frozen volume itself is surfaced.",
    proposal: "Trigger marker carries `volume 0.8x, delivery weak`; same icon, dimmer weight" },
  { id: "E3", section: "10.2 Entry", q: "a gap that opened straight past the pivot",
    status: "ASSERTED-NEW", gap: "the ladder already fills a gap-open at the OPEN price on the real frozen bar, but no surface says so in words and no R is recalculated at the open: the fill price sits in the plan outcome, not in a sentence.",
    proposal: "`opened 1.4 ADR above trigger: realistic fill = open, not pivot`; the plan recalculates R at the open price" },
  { id: "E4", section: "10.2 Entry", q: "a stock locked at the upper circuit on trigger day",
    status: "COVERED-ELSEWHERE", covers: V26 + " row `locked_market` (real frozen tape, BAFNAPH: LOCKED_MARKET -> executionState LOCKED_MARKET, evidence MODELED, extraToken `no fill possible`, five surfaces) — distinct from NO_FILL / not-triggered by construction",
    gap: "the bank's own data column already says `partial (band inferred, not looked up)`: the ladder detects high === low >= trigger, it never looks up a circuit band.",
    proposal: "Distinct state `locked: no fill possible`, never merged with `not triggered`" },
  { id: "E5", section: "10.2 Entry", q: "results due inside the expected holding window",
    status: "ABSENT", gap: "the earnings store holds only past filings: 25 of the 32 cohort names have a filing record and 0 carry a forward date (isUpcoming false for every cohort row, measured from design/data/ep_earnings.jsonl), and the events board renders the filing day and the reacting session only. No `results expected in ~N sessions` line and no `results date unknown` state exist.",
    proposal: "`results expected in ~N sessions` on the card when known; `results date unknown` when not" },
  { id: "E6", section: "10.2 Entry", q: "that full-risk size exceeds what liquidity allows",
    status: "ASSERTED-NEW", gap: "the capped-size line cannot be built: sizing is withheld by contract (V91 PARKED), so the desk states the liquidity fact and prints no size at all — which is why an untradeable size can never be printed as tradeable.",
    proposal: "Size line `capped by liquidity: 38 sh (1% of ADTV), not 120`" },
  { id: "E7", section: "10.2 Entry", q: "a stock already above its pivot that never gave a clean trigger",
    status: "ASSERTED-NEW", gap: "reachable exactly once on the frozen tape (CALSOFT, session 2026-09-03, close 43.13 above the stored pivot 43.00). The desk renders the price and the stored pivot beside each other, but the bank's sentence is not built; note the `to pivot %` field is the frozen-session distance, so the reader must read px against pivot.",
    proposal: "`already through pivot, no clean entry: wait for a new base or pullback`" },
  { id: "E8", section: "10.2 Entry", q: "a trigger that fires on the day the regime flips to BEAR",
    status: "ABSENT", gap: "the desk renders ONE regime for the whole tape (the final session's `D.regime`), not a per-session regime: measured at turn 1 (session 2026-09-01) the desk already states BEAR / deterioration while the payload's own regime_series says CHOP / CHOP_BALANCED for that session. Nothing compares a trigger session against a regime flip, the plan outcome carries no regime field, and no flip marker exists.",
    proposal: "Card shows both facts side by side, `triggered \u00b7 regime turned BEAR today`, with no verdict" },
  { id: "E9", section: "10.2 Entry", q: "a near-miss where the high came within a whisker of the trigger",
    status: "ASSERTED-NEW", gap: "the resolved outcome states the high and the trigger (so the miss is readable) and the base-broken case is its own ladder state, but the bank's re-arm / drop prompt is not built.",
    proposal: "`missed by 0.3%: re-arm?` with the base still valid, or `base broken` if the low undercut it" },
  { id: "E10", section: "10.2 Entry", q: "an SME name whose minimum lot is bigger than the risk budget",
    status: "ABSENT", gap: "no lot-size field exists anywhere in the payload (measured across all 32 units: no lot / fno / expiry / delivery / vwap / correlation key) and no lot-budget rendering exists; the risk budget itself is withheld by contract (V91 PARKED), so there is nothing to compare a lot against. The bank's own data column agrees: `missing (no lot size in payload)`.",
    proposal: "`1 lot = \u20b91.2L, exceeds risk budget: not tradeable at this size`" },
  /* 10.3 Exit */
  { id: "X1", section: "10.3 Exit", q: "a stop breached intraday while the close recovered",
    status: "COVERED-ELSEWHERE", covers: V26 + " row `same_bar_ambiguity` (FILL_UNKNOWN, evidence MODELED, NO fill price attached, extraToken `unknowable`, five surfaces) — the ladder's own note names this row `(X1)` verbatim",
    gap: "the honest ambiguity is covered; the bank's exact wording (`low breached stop; with daily data, fill unknown`) is one phrasing of the same branch, and the ladder reaches it only when trigger and stop breach in ONE bar.",
    proposal: "Honest ambiguity: `low breached stop; with daily data, fill unknown`. Never assumes the favourable case" },
  { id: "X2", section: "10.3 Exit", q: "a gap below the stop",
    status: "ABSENT", gap: "the ladder resolves a predeclared plan ONCE from the first frozen session after the lock and never re-reads it (`if (p.replayOutcome) return;` in modules/desk_gameplay.js), so a filled plan is never evaluated against later sessions; there is no gap-below-stop branch and the position-stance evaluator returns UNAVAILABLE (V91/V96 PARKED). Measured: the recorded outcome's turn stays the first session after the lock.",
    proposal: "`gapped through stop: exit at open, \u22121.6R, not \u22121R`; the extra loss is shown as a separate segment" },
  { id: "X3", section: "10.3 Exit", q: "target reached while the trend is still intact",
    status: "ABSENT", gap: "no target level exists: the card renders `target \u2014` with the reason `no target: sizing needs an approved risk policy`, and a plan record stores no rule (measured keys: symbol, planType, trigger, stop, turn, session, stopDistPct, riskNorm, adr, gapExposure, status, health). No trim / trail instruction is rendered for a resolved plan.",
    proposal: "`target 1 reached: plan says trim \u2153, trail rest`, taken from the plan chosen at entry" },
  { id: "X4", section: "10.3 Exit", q: "a trade that has gone nowhere for many sessions",
    status: "ABSENT", gap: "no sessions-held / R-progress counter exists: a resolved plan keeps its outcome but nothing counts holding sessions or R, and the TIME STOP slot on the ENTRY/EXIT sheet renders `\u2014 UNAVAILABLE` (no rule is stored). The parked stance evaluator would carry it and returns UNAVAILABLE today.",
    proposal: "Counter `12 sessions, +0.2R`; `time-stop rule reached` if the plan has one" },
  { id: "X5", section: "10.3 Exit", q: "a trailing reference now far below price after a sharp run",
    status: "ABSENT", gap: "no trailing reference is stored in a plan (measured plan keys: no trail, no ema10, no target) and no giveback-in-R rendering exists; the only giveback code in the desk sits inside the parked discipline scorecard, which returns UNAVAILABLE (V91/V96 PARKED).",
    proposal: "`trail is 2.3R below price: potential giveback 2.3R`, shown before the giveback happens" },
  { id: "X6", section: "10.3 Exit", q: "an exit that was forced by a circuit lock (couldn't sell)",
    status: "ABSENT", gap: "no lower-circuit / lock-day series exists (the frozen OHLC bars carry only t, o, h, l, c, v) and the exit-blocked state is never assigned: `exitblocked` has a defined look in rts_app.css (`.hs-exitblocked`) and is declared in the honest-state inventory, but honestStateOf() can only ever return locked / stale / young / null / none. The bank's own data column says `partial`.",
    proposal: "`locked down: exit blocked N sessions`, recorded as a market event, not a user error" },
  /* 10.4 Trade management */
  { id: "M1", section: "10.4 Trade management", q: "a stock moving into T2T or ASM mid-trade",
    status: "ABSENT", gap: "no surveillance series by date exists (no surveillance / stage field on any unit, measured) and no `T2T` / `ASM` string exists in the shipped sources. The only surveillance state is a DECLARED fixture (unsafe_candidate -> GSM) that never carries a date and is never a mid-trade series change; there is no chart marker for a rule change.",
    proposal: "Event marker on the chart `moved to T2T on <date>` plus a plain note of what changed" },
  { id: "M2", section: "10.4 Trade management", q: "the theme selling off while the stock holds",
    status: "ABSENT", gap: "both series are held (per-turn theme medians and the frozen per-session closes) but no surface renders them together: no stock-vs-theme line exists, and the compare rail shows the same five stored fields per name without any theme-return column.",
    proposal: "Side-by-side mini line, stock vs its theme since entry; no alarm colour" },
  { id: "M3", section: "10.4 Trade management", q: "a split or bonus during the trade",
    status: "ABSENT", gap: "the frozen observation store cannot detect it: every OHLC bar carries only t, o, h, l, c, v (measured) — no previous close and no corporate-action field — so the bank's own detector (`PREV_CLOSE \u2260 prior CLOSE`) has no input, and no level restatement exists. (The word `bonus` occurs once in the shipped sources, inside a GURU FILE vault tip, never as a corporate action.)",
    proposal: "Levels restated with `adjusted for 1:2 bonus on <date>`; the original shown struck through" },
  { id: "M4", section: "10.4 Trade management", q: "an undercut of the pivot that recovered the same day",
    status: "ABSENT", gap: "the V17 chart-event detector models BREAKOUT and FAILED_POKE only (the marker class is chosen by `ev.type === 'BREAKOUT' ? … : 'marker-failed-poke'`, and tools/test_v17_chart_events.cjs asserts those two); no undercut-and-recovered event or state exists. The ladder's only undercut note is about the STOP for an untriggered plan, not about the pivot.",
    proposal: "`undercut and recovered: stop not hit`, shown calmly on the chart" },
  { id: "M5", section: "10.4 Trade management", q: "an F&O stock in expiry week",
    status: "ABSENT", gap: "no `fno` flag exists on any unit (measured) and no expiry calendar is wired. The only `EXPIRY` in the product is the ENTRY sheet's plan expiry (`next session`, DECLARED), which is the plan's own lifetime, not an F&O expiry week. The bank's own data column says `partial (calendar not wired)`.",
    proposal: "`expiry week` band shaded on the chart" },
  { id: "M6", section: "10.4 Trade management", q: "results day arriving while in a trade",
    status: "ABSENT", gap: "same store gap as E5: past filings only, 0 forward dates for the cohort, and nothing renders a countdown or the plan's rule for results day. The events board can show that a filing already happened (day0 + reacting session); it cannot warn that one is coming.",
    proposal: "`results in 2 sessions: decide before`, with the plan's rule if one exists" },
  /* 10.5 The whole night */
  { id: "N1", section: "10.5 The whole night", q: "a night where nothing qualifies",
    status: "COVERED-ELSEWHERE", covers: V23 + " row `empty` (fixture no_trade -> ZERO OPPORTUNITIES on eod/weekend/risk/replay + Live Monitor's own `no predeclared ACT plans are locked` empty state), backed by the desk's five-way no-trade classifier",
    gap: "the bank's `plus the closest near-misses and why they failed` is rendered (the Dispatch's rejected block names the symbols and the rule they failed) but is not asserted by an existing check.",
    proposal: "Designed state `no qualifying setups tonight: this is a result, not an error`, plus the closest near-misses and why they failed" },
  { id: "N2", section: "10.5 The whole night", q: "that tonight's build itself is degraded",
    status: "COVERED-ELSEWHERE", covers: V26 + " row `build_degraded` (dataState BUILD_DEGRADED on five surfaces with words) + " + V23 + " row `build_degraded`; the banner states `Integrity checksum failed. Execution models suspended.`",
    gap: "the bank's per-field `affected fields show \u2014` is carried by the dataState treatment rather than by a per-field banner; the warnings-to-stderr half is build-pipeline work.",
    proposal: "Full-width banner `build degraded: volatility metrics unavailable (unidesk import failed)`; affected fields show `\u2014`" },
  { id: "N3", section: "10.5 The whole night", q: "that the market data is from the wrong or a duplicate session",
    status: "COVERED-ELSEWHERE", covers: V26 + " rows `wrong_session` and `duplicate_session` (dataState on five surfaces with words) + " + V23 + " rows of the same name",
    gap: "the bank's `a mismatch blocks the night` is NOT implemented: measured under the wrong_session fixture the roster still holds its 3 rows and only the banner + dataState change, so the night is warned about, not blocked.",
    proposal: "Header shows the content date; a mismatch blocks the night with a clear message" },
  { id: "N4", section: "10.5 The whole night", q: "how tonight differs from yesterday",
    status: "ABSENT", gap: "no snapshot diff exists: the cohort trail states tonight's funnel (stored -> cohort -> families -> coiled -> roster) and no surface compares it with the previous session, and no `since yesterday` line exists anywhere in the shipped sources. The per-session replay store holds everything a diff would need.",
    proposal: "`since yesterday: 3 new setups, 2 triggered, 1 ran away, theme X weakened` as the first line of the night" }
];

/* ------------------------------------------------------------------ run */
async function run() {
  console.log("=== V27 POST-CORE SCENARIO BANK (D1-D35, design/DESIGN_GAME_MECHANICS_2026-09-19.md \u00a710) ===\n");
  const bankText = fs.readFileSync(BANK_FILE, "utf8");
  /* the bank itself must still carry all 35 ids */
  const bankIds = SCEN.map((s) => s.id);
  const missingInBank = bankIds.filter((id) => !new RegExp("\\| " + id + " \\|").test(bankText));
  ok(bankIds.length === 35 && missingInBank.length === 0,
    "the bank carries all 35 scenario ids in its \u00a710 tables (" + bankIds.length + " classified, missing: " + (missingInBank.join(",") || "none") + ")");
  ok(/^### 10\.1 Discovery/m.test(bankText) && /^### 10\.5 The whole night/m.test(bankText),
    "the five \u00a710 subsections (10.1 Discovery .. 10.5 The whole night) are present in the bank");

  const browser = await chromium.launch({ headless: true });
  const page = await browser.newPage({ viewport: { width: 1600, height: 1000 }, colorScheme: "light" });
  const pageErrs = [];
  page.on("pageerror", (e) => pageErrs.push(e.message));
  await page.goto(PAGE, { waitUntil: "load" });
  await page.waitForSelector('body[data-ready="true"]');
  await page.evaluate(() => {
    window.__RTS_API.acknowledgeBrief();
    window.__RTS_API.setMode("eod");
    window.__RTS_API.setScreen("stack");
    window.__RTS_API.setTurn(window.RTS.sessions.length - 1);
  });

  /* ================================================================ A. V00E invariants + no-weakening guard */
  console.log("--- A. V00E CANONICAL DIMENSIONS + NO-WEAKENING GUARD ---");
  const inv = await page.evaluate(() => {
    const A = window.__RTS_API, D = window.RTS;
    const honest = {};
    D.units.forEach((u) => {
      const v = A.unitBy(u.symbol);
      honest[v.honest] = (honest[v.honest] || 0) + 1;
      (v.dataState in honest) ? 0 : 0;
    });
    return {
      vocab: A.vocab(), honestStates: A.honestStates(), modes: A.modes(), routes: A.routes(),
      t0: A.t0Facts(), granular: A.granularFacts(), honestCounts: honest,
      dataStates: D.units.map((u) => A.unitBy(u.symbol).dataState),
      ladderProvenance: window.DeskAnalytics.provenanceOf("MODELED"),
      noActualSource: window.DeskAnalytics.PROVENANCE ? null : null,
      parked: window.DeskContracts.PARKED_PERSONAL_POSITION_MANAGEMENT_ENABLED,
      plans: Object.keys(window.__RTS_STATE.plans).length
    };
  });
  cell("A1", inv.vocab.executionEvidence.join(",") === "UNAVAILABLE,MODELED,ACTUAL" &&
    inv.vocab.executionState.join(",") === "PLANNED,NOT_TRIGGERED,NO_FILL,FILL_UNKNOWN,LOCKED_MARKET,RESOLVED" &&
    inv.vocab.dataState.join(",") === "AVAILABLE,MISSING,STALE,WRONG_SESSION,DUPLICATE_SESSION,BUILD_DEGRADED" &&
    inv.vocab.reviewState.join(",") === "UNREVIEWED,REVIEWED" &&
    inv.vocab.cardLifecycle.join(",") === "HAND,RESERVE,LOCKED,RESOLVED,CRUMBLED" &&
    inv.vocab.workflowPhase.join(",") === "BRIEF,DECIDE,REVEAL,REVIEW" &&
    inv.vocab.commands.join(",") === "WATCH,ACT,SKIP",
    "every cell in this suite runs against the frozen V00E vocabulary, unchanged (evidence " + inv.vocab.executionEvidence.join("/") +
    "; executionState " + inv.vocab.executionState.join("/") + "; dataState " + inv.vocab.dataState.join("/") + ")");
  cell("A1", inv.honestStates.join(",") === "null,stale,young,locked,ranaway,noqualifying,exitblocked,degraded,wrongsession",
    "the honest-state inventory is unchanged (" + inv.honestStates.join("/") + ")");
  cell("A1", inv.t0.join(",") === "pillar-status,edge-count,action",
    "no-weakening guard: the frozen T0 fact set is untouched by this slice (" + inv.t0.join("/") + ")");
  cell("A1", inv.granular.length === 21 && inv.granular.indexOf("hist_sessions") !== -1,
    "no-weakening guard: the T2 granular inventory still holds its 21 keys (hist_sessions stays a T2 fact, so the D3 badge does not demote a raw field to T0)");
  cell("A1", /never an actual fill/.test(inv.ladderProvenance.line) && inv.ladderProvenance.token === "MODELED-frozen-ohlc-v06",
    "no-weakening guard: the MODELED provenance statement is verbatim (`" + inv.ladderProvenance.line + "`)");
  cell("A1", inv.parked === false,
    "no-weakening guard: the parked personal-position boundary is still false (V91/V96 PARKED)");
  cell("A1", inv.dataStates.every((s) => inv.vocab.dataState.concat(["UNAVAILABLE"]).indexOf(s) !== -1),
    "every unit resolves a canonical dataState on the live desk (" + Object.keys(inv.honestCounts).join("/") + " honest states in use)");
  const liveDisclosure = await page.evaluate(() => {
    const A = window.__RTS_API, S = window.__RTS_STATE;
    A.setScreen("stack"); S.pinned = "BAFNAPH"; A.setScreen("stack");
    const txt = (document.getElementById("screen-stack").innerText || "");
    const sc = document.getElementById("scarcity");
    return { sizingWithheld: /no approved risk policy|sizing withheld/i.test(txt),
      scarcity: sc.getAttribute("data-availability"), scarcityDash: /\u2014/.test(sc.innerText || ""),
      noOrderAction: document.querySelectorAll("[data-order-action]").length === 0 ||
        Array.from(document.querySelectorAll("[data-order-action]")).every((n) => n.getAttribute("data-order-action") === "none") };
  });
  cell("A1", liveDisclosure.sizingWithheld && liveDisclosure.scarcity === "UNAVAILABLE" && liveDisclosure.scarcityDash && liveDisclosure.noOrderAction,
    "no-weakening guard: the desk still withholds sizing, still fails closed on supply/heat (UNAVAILABLE, em dashes) and still carries no order action (" +
    JSON.stringify(liveDisclosure) + ")");

  /* ================================================================ B. the real-tape census (shared evidence) */
  console.log("\n--- B. REAL-TAPE CENSUS (the same V06 ladder, 32 units x 12 lock rounds) ---");
  const census = await page.evaluate(() => {
    const A = window.__RTS_API, D = window.RTS, DeskA = window.DeskAnalytics;
    const bars = window.RTS_OHLC.bars;
    const counts = {}, first = {};
    for (let t = 0; t < D.sessions.length - 1; t++) {
      const next = D.sessions[t + 1];
      D.units.forEach((u) => {
        const bar = (bars[u.symbol] || []).filter((b) => (b.t || b.session) === next)[0];
        if (!bar) return;
        const r = DeskA.resolveAmbush({ trigger: u.base_hi, stop: u.base_lo, adr: u.adr20 }, bar);
        counts[r.status] = (counts[r.status] || 0) + 1;
        if (!first[r.status]) first[r.status] = { sym: u.symbol, lockTurn: t, nextTurn: t + 1, next: next,
          bar: { o: bar.o, h: bar.h, l: bar.l, c: bar.c }, trigger: u.base_hi, stop: u.base_lo, adr: u.adr20,
          fillType: r.fillType || null, fill: r.fillPrice, note: r.note };
      });
    }
    return { counts: counts, first: first, rounds: (D.sessions.length - 1) * D.units.length };
  });
  console.log("    census: " + JSON.stringify(census.counts) + " over " + census.rounds + " plan-rounds");
  cell("B1", (census.counts.FILLED || 0) + (census.counts.NOT_TRIGGERED || 0) + (census.counts.STOPPED_BEFORE_TRIGGER || 0) + (census.counts.LOCKED_MARKET || 0) === census.rounds,
    "every real-tape plan-round resolves to a canonical ladder state (" + census.rounds + " rounds)");
  cell("B1", !census.counts.RAN_AWAY && !census.counts.FILL_UNKNOWN,
    "[NA-V27-1] the frozen tape reaches neither RAN_AWAY nor FILL_UNKNOWN with derived plans (" +
    JSON.stringify(census.counts) + ") — those two states stay declared-fixture states, exactly as V26 [NA-1] records");

  /* ================================================================ C. 10.1 DISCOVERY */
  console.log("\n--- C. 10.1 DISCOVERY (D1-D9) ---");

  /* D1 — ABSENT: no concentration field, no member-contribution metric */
  const d1 = await page.evaluate(() => {
    const D = window.RTS;
    const keys = {};
    D.territories.forEach((t) => { Object.keys(t).forEach((k) => { keys[k] = 1; }); (t.sub_territories || []).forEach((s) => Object.keys(s).forEach((k) => { keys[k] = 1; })); });
    return { keys: Object.keys(keys).sort(), hasConc: /concentration|dispersion|contribution|top_share/i.test(Object.keys(keys).join(",")) };
  });
  cell("D1", d1.hasConc === false,
    "ABSENT: no territory carries a concentration / dispersion / contribution field (" + d1.keys.length + " keys measured, none matches) — `led by 2 of 18` cannot be computed");
  ev("D1", "territory keys measured: " + d1.keys.join(", "));
  cell("D1", !/led by \d/i.test(src("design/prototype/rts_game.js")) && !/led by \d/i.test(src("design/prototype/modules/desk_p0.js")),
    "ABSENT: no surface or renderer states a `led by N of M` concentration line (checked the two shipped theme/card renderers)");
  cell("D1", SCEN[0].status === "ABSENT" && /led by 2 of 18/.test(SCEN[0].proposal),
    "ABSENT recorded with the gap and the bank's own proposal quoted: " + SCEN[0].proposal);

  /* D2 — ABSENT: no industry-strength rank/quartile, no divergence tag */
  const d2 = await page.evaluate(() => {
    const A = window.__RTS_API, S = window.__RTS_STATE;
    A.setScreen("dispatch");
    const dispatch = (document.getElementById("letter") || {}).innerText || "";
    S.pinned = "VELJAN"; A.setScreen("dossier");
    const dossier = (document.getElementById("dossier-evidence") || {}).innerText || "";
    A.setScreen("stack");
    return { dispatchRank: /industry rank \d+ of \d+/.test(dispatch), dossierRank: /rank \d+ of \d+/.test(dossier),
      unitHasDivergent: window.RTS.units.some((u) => Object.prototype.hasOwnProperty.call(u, "divergent")) };
  });
  cell("D2", d2.dispatchRank && d2.dossierRank && d2.unitHasDivergent === false,
    "ABSENT: the stock's within-industry rank IS rendered (dispatch + dossier) but no `divergent` field exists on any unit and no industry-strength rank/quartile is computed — the conflict is never stated");
  ev("D2", "dispatch states `industry rank N of M`; dossier states `rank N of M`; `divergent` absent on all units");
  cell("D2", !/leader in weak|weak group/.test(src("design/prototype/rts_game.js")) && !/leader in weak|weak group/.test(src("design/prototype/rts_app.css")),
    "ABSENT: no `leader in weak group` tag exists in the shipped renderers or styles");
  cell("D2", SCEN[1].status === "ABSENT" && /leader in weak group/.test(SCEN[1].proposal),
    "ABSENT recorded with the gap and the bank's own proposal quoted: " + SCEN[1].proposal);

  /* D3 — ASSERTED-NEW: the young badge carries its session count, never merged into pass/fail */
  const d3 = await page.evaluate(() => {
    const A = window.__RTS_API, S = window.__RTS_STATE, D = window.RTS;
    A.setFixture("normal"); A.setMode("eod"); A.setScreen("stack"); A.setTurn(D.sessions.length - 1);
    const young = D.units.filter((u) => u.hist_sessions !== null && u.hist_sessions < 200);
    const sym = young[0].symbol;
    S.pinned = sym;
    if (!S.watched[sym]) A.command("watch", sym);
    A.setScreen("stack");
    const row = document.querySelector('#roster .roster-row[data-unit="' + sym + '"]');
    const chip = row ? row.querySelector(".ticket-state") : null;
    S.pinned = sym; A.setScreen("dossier");
    const card = document.getElementById("dossier-card");
    const tag = card.querySelector('[data-component="honest-badge"]');
    A.setScreen("stack");
    const u = A.unitBy(sym);
    return { sym: sym, hist: young[0].hist_sessions, above200: young[0].above200, count: young.length,
      honest: u.honest, rowPresent: !!row,
      chipText: chip ? (chip.innerText || "").replace(/\s+/g, " ") : null,
      chipAttrs: chip ? { ds: chip.getAttribute("data-data-state"), hs: chip.getAttribute("data-honest-state") } : null,
      chipTitle: chip ? (chip.title || "") : "",
      rowVerdict: row ? row.getAttribute("data-verdict") : null,
      rowElig: row ? row.getAttribute("data-eligibility") : null,
      tagText: tag ? (tag.innerText || "").replace(/\s+/g, " ") : null,
      tagAttrs: tag ? { hs: tag.getAttribute("data-honest-state"), ds: tag.getAttribute("data-data-state") } : null,
      cardHasYoungWord: /young/i.test(card.innerText || "") };
  });
  cell("D3", d3.count > 0 && d3.honest === "young" && d3.above200 === null,
    "the tape carries " + d3.count + " young bases (e.g. " + d3.sym + ": " + d3.hist + " stored sessions, above200 null) and the unit view resolves honest-state young");
  cell("D3", d3.rowPresent && /young/i.test(d3.chipText || "") && new RegExp(d3.hist + "/200 sessions").test(d3.chipText || ""),
    "the roster chip states the young state WITH its session count (`" + d3.chipText + "`) — never a bare colour, never a bare word");
  cell("D3", d3.chipAttrs && d3.chipAttrs.hs === "young" && d3.chipAttrs.ds === "AVAILABLE",
    "the chip carries the canonical dimensions machine-readably (data-honest-state young / data-data-state AVAILABLE)");
  cell("D3", /watch/i.test(d3.rowVerdict || "") && d3.rowElig === "eligible",
    "the young badge is NOT merged into a verdict: the row keeps its own opportunity axis (verdict " + d3.rowVerdict +
    ") and its eligibility axis (eligibility " + d3.rowElig + ")");
  cell("D3", d3.tagText && new RegExp(d3.hist + "/200 sessions").test(d3.tagText),
    "the dossier carries the same badge as a separate tag (`" + d3.tagText + "`), so the state is visible on the card face, not only in aria text");
  cell("D3", d3.cardHasYoungWord === true && d3.tagAttrs && d3.tagAttrs.hs === "young",
    "the dossier's young state is now stated in words AND machine-readably (" + JSON.stringify(d3.tagAttrs) + ")");
  ev("D3", "young bases: " + d3.sym + " " + d3.hist + "/200 sessions; roster chip: " + d3.chipText + "; dossier tag: " + d3.tagText);
  cell("D3", hasCheck(V23, /id: "immature"/) && hasCheck(V23, /YOUNG/),
    "cross-reference (not a substitute): " + V23 + " row `immature` already asserts the YOUNG state itself on the eod/weekend surfaces; this cell adds the badge's own session count");
  cell("D3", SCEN[2].status === "ASSERTED-NEW" && /young: 165\/200 sessions/.test(SCEN[2].proposal),
    "ASSERTED-NEW recorded; the bank's proposal quoted: " + SCEN[2].proposal);

  /* D4 — ASSERTED-NEW: stale/missing inputs are named per input, with the stale age */
  const d4 = await page.evaluate(() => {
    const A = window.__RTS_API, S = window.__RTS_STATE;
    A.setFixture("null"); A.setMode("eod"); S.pinned = "MENONBE"; A.setScreen("dossier");
    const u = A.unitBy("MENONBE");
    const unknowns = Array.from(document.querySelectorAll("#dossier-evidence *"))
      .map((n) => (n.innerText || "").replace(/\s+/g, " ")).filter((t) => /UNKNOWNS/i.test(t))[0] || "";
    const nullFields = Object.keys(u.nullFields || {});
    const namedEach = nullFields.every((f) => new RegExp(f + " \\u2014|" + f + " —").test(unknowns));
    const card = (document.getElementById("dossier-card").innerText || "");
    A.setFixture("stale_source"); S.pinned = "SANSERA"; A.setScreen("dossier");
    const su = A.unitBy("SANSERA");
    const chip = document.getElementById("src-chip");
    const banner = document.getElementById("banner");
    const stale = { ds: su.dataState, asof: document.getElementById("src-asof").textContent,
      banner: (banner.innerText || "").replace(/\s+/g, " "), state: chip.getAttribute("data-state") };
    A.setFixture("normal"); A.setScreen("stack");
    return { nullDs: u.dataState, nullHonest: u.honest, nullFields: nullFields, unknowns: unknowns, namedEach: namedEach,
      cardShowsDash: /—/.test(card), stale: stale,
      aggregateCountExists: /of \d+ inputs missing/.test(document.body.innerText) };
  });
  cell("D4", d4.nullDs === "MISSING" && d4.nullHonest === "null" && d4.nullFields.length === 3,
    "a candidate with withheld inputs resolves dataState MISSING with honest-state null (" + d4.nullFields.join(",") + ")");
  cell("D4", d4.namedEach && d4.unknowns.length > 0,
    "every withheld input is named with its reason on the card's own unknowns list (" + d4.unknowns.slice(0, 140) + "…)");
  cell("D4", d4.cardShowsDash === true,
    "a withheld value renders as an em dash with its reason, never as a number or a zero");
  cell("D4", d4.stale.ds === "STALE" && /2026-09-10/.test(d4.stale.asof) && /not refreshed/i.test(d4.stale.banner),
    "a stale source states its age in words on the chrome (`" + d4.stale.asof + "`) and the banner says the scouted fields are not refreshed");
  cell("D4", d4.aggregateCountExists === false,
    "the bank's aggregate count form (`N of M inputs missing`) is NOT built — recorded as this row's gap");
  ev("D4", "null fixture: dataState MISSING, withheld inputs named (" + d4.nullFields.join(", ") + "); stale fixture: " + d4.stale.asof);
  cell("D4", hasCheck(V26, /id: "missing_history"/) && hasCheck(V26, /id: "stale_source"/),
    "cross-reference: " + V26 + " rows `missing_history` / `stale_source` already assert the two states themselves across the five surfaces");
  cell("D4", SCEN[3].status === "ASSERTED-NEW",
    "ASSERTED-NEW recorded; the unbuilt aggregate count is named in the gap: " + SCEN[3].gap);

  /* D5 — ABSENT: no correlation, no pair marker */
  const d5 = await page.evaluate(() => {
    const D = window.RTS;
    return { anyCorr: D.units.some((u) => Object.keys(u).some((k) => /corr/i.test(k))),
      railText: (document.getElementById("desk-trays") || {}).innerText || "" };
  });
  cell("D5", d5.anyCorr === false,
    "ABSENT: no unit carries a correlation field, so two candidates cannot be proven to be the same bet");
  cell("D5", !/moves with/i.test(src("design/prototype/rts_game.js")) && !/adds to existing theme exposure/i.test(src("design/prototype/rts_game.js")),
    "ABSENT: no pair marker renderer exists in the shipped desk");
  cell("D5", SCEN[4].status === "ABSENT" && /moves with X/.test(SCEN[4].proposal),
    "ABSENT recorded with the gap and the bank's own proposal quoted: " + SCEN[4].proposal);

  /* D6 — ABSENT: no setup age counter */
  const d6 = await page.evaluate(() => {
    const D = window.RTS;
    return { anyAge: D.units.some((u) => Object.keys(u).some((k) => /setupAge|setup_age|^stage$/i.test(k))) };
  });
  cell("D6", d6.anyAge === false && !/sessions, no trigger/.test(src("design/prototype/rts_game.js")),
    "ABSENT: no setupAge / stage field on any unit and no age counter renderer in the shipped desk");
  cell("D6", SCEN[5].status === "ABSENT" && /28 sessions, no trigger/.test(SCEN[5].proposal),
    "ABSENT recorded with the gap and the bank's own proposal quoted: " + SCEN[5].proposal);

  /* D7 — ABSENT: no theme-weakened marker (but the per-turn medians are real and move) */
  const d7 = await page.evaluate(() => {
    const A = window.__RTS_API, D = window.RTS;
    const at = (t) => A.territoriesAtTurn(t, "industry", null);
    const t0 = at(0).filter((x) => x.id === "auto-components")[0].median_rs63_pp;
    const tN = at(D.sessions.length - 1).filter((x) => x.id === "auto-components")[0].median_rs63_pp;
    const last = at(D.sessions.length - 1).map((x) => x.id).join(",");
    const prev = at(D.sessions.length - 2).map((x) => x.id).join(",");
    return { t0: t0, tN: tN, orderChanged: last !== prev };
  });
  cell("D7", d7.t0 > d7.tN && d7.orderChanged,
    "the per-turn theme medians are real and move (auto-components " + d7.t0 + " pp at turn 1 -> " + d7.tN +
    " pp at turn 13; the theme order changes between the last two turns)");
  cell("D7", !/weakened since|theme weakened/i.test(src("design/prototype/rts_game.js")) && !/weakened/i.test(src("design/prototype/modules/desk_p0.js")),
    "ABSENT: no dated `theme weakened since <date>` marker exists on any surface or card");
  cell("D7", SCEN[6].status === "ABSENT" && /theme weakened since <date>/.test(SCEN[6].proposal),
    "ABSENT recorded with the gap and the bank's own proposal quoted: " + SCEN[6].proposal);

  /* D8 — ASSERTED-NEW: the per-symbol gate answer on the name you opened */
  const d8 = await page.evaluate(() => {
    const A = window.__RTS_API, S = window.__RTS_STATE, D = window.RTS;
    A.setFixture("normal"); A.setMode("eod"); A.setScreen("stack");
    const out = {};
    const readGate = (sym) => {
      S.pinned = sym; A.setScreen("dossier");
      const el = document.querySelector('#dossier-card [data-component="hand-gate"]');
      const card = document.getElementById("dossier-card");
      const row = { state: el ? el.getAttribute("data-hand-gate") : null,
        text: el ? (el.innerText || el.textContent || "").replace(/\s+/g, " ") : null,
        title: el ? (el.title || "") : null, focusable: el ? !!el.querySelector("a,button,[tabindex]") : null,
        inTier: el ? !!el.closest("[data-tier]") : null };
      row.cardHonest = card.getAttribute("data-honest-state");
      row.cardDs = card.getAttribute("data-data-state");
      return row;
    };
    out.filtered = readGate("TBZ");                 // base depth 32.36 > 30 -> filtered
    out.selected = readGate(D.roster[0]);           // in tonight's roster
    out.notSelected = readGate("WELENT");           // coiled, but not among the top 3
    A.setScreen("dispatch");
    const rejected = Array.from(document.querySelectorAll("[data-rejected]")).map((n) => n.getAttribute("data-rejected") + " " +
      (n.innerText || "").replace(/\s+/g, " "));
    A.setScreen("stack");
    out.rejected = rejected;
    out.depths = { TBZ: A.unitBy("TBZ").base_depth_pct, WELENT: A.unitBy("WELENT").base_depth_pct };
    out.roster = D.roster.slice();
    return out;
  });
  cell("D8", d8.filtered.state === "filtered" && /base depth 32.36%|deeper than the 30%/.test(d8.filtered.text || ""),
    "the pinned subject's dossier answers `why isn't this in the shortlist` in words (`" + d8.filtered.text + "`)");
  cell("D8", d8.selected.state === "selected" && new RegExp(d8.roster[0]).test(d8.selected.text || ""),
    "a name that IS in the hand says so, from the declared rule (" + (d8.selected.text || "").slice(0, 120) + "…)");
  cell("D8", d8.notSelected.state === "not-selected" && /not among|did not place|top 3|top-3/.test(d8.notSelected.text || ""),
    "a coiled name the top-3 rule did not select states exactly that, with no invented reason (" + (d8.notSelected.text || "").slice(0, 140) + "…)");
  cell("D8", d8.rejected.some((r) => /^TBZ /.test(r) && /base deeper than the 30% readiness line/.test(r)),
    "the dossier's reason AGREES with the Dispatch's rejected block for the same name (cross-surface agreement)");
  cell("D8", !d8.filtered.focusable,
    "the gate line is not a control: it adds no focusable element (the dossier's frozen focus order is unchanged)");
  cell("D8", d8.filtered.cardHonest === "none" && d8.filtered.inTier === false,
    "the gate line is not a verdict and not a tier fact: a filtered name keeps its own honest-state (" +
    d8.filtered.cardHonest + ") and the line sits outside every disclosure tier slot");
  ev("D8", "filtered: " + d8.filtered.text + " | selected: " + (d8.selected.text || "").slice(0, 90) + " | not-selected: " + (d8.notSelected.text || "").slice(0, 90));
  cell("D8", SCEN[7].status === "ASSERTED-NEW",
    "ASSERTED-NEW recorded; the remaining gap is named: " + SCEN[7].gap);

  /* D9 — ABSENT: no last-bar contribution metric */
  cell("D9", !/signal depends on today|last.bar contribution|without the last bar/i.test(src("design/prototype/rts_game.js")) &&
    !/signal depends on today/i.test(src("design/prototype/modules/desk_analytics.js")),
    "ABSENT: no `signal depends on today` flag and no last-bar contribution re-evaluation exists in the desk");
  cell("D9", SCEN[8].status === "ABSENT" && /signal depends on today/.test(SCEN[8].proposal),
    "ABSENT recorded with the gap and the bank's own proposal quoted: " + SCEN[8].proposal);

  /* ================================================================ D. 10.2 ENTRY */
  console.log("\n--- D. 10.2 ENTRY (E1-E10) ---");

  /* E1 — COVERED-ELSEWHERE (V26 gap_through) */
  cell("E1", hasCheck(V26, /id: "gap_through"/) && hasCheck(V26, /modelStatus: "RAN_AWAY"/) && hasCheck(V26, /executionState: "NO_FILL"/) && hasCheck(V26, /extraTokens: \["no chase"\]/),
    "COVERED-ELSEWHERE: " + V26 + " row `gap_through` asserts RAN_AWAY -> NO_FILL, evidence MODELED and the words `no chase` on all five working surfaces");
  const e1 = await page.evaluate(() => {
    const DeskA = window.DeskAnalytics;
    const r = DeskA.resolveAmbush({ trigger: 100, stop: 94, adr: 3.0 }, { o: 104, h: 106, l: 103, c: 105 });
    return { status: r.status, note: r.note, fill: r.fillPrice };
  });
  cell("E1", e1.status === "RAN_AWAY" && /no chase/.test(e1.note) && e1.fill === null,
    "re-asserted on the live ladder: the no-chase branch yields RAN_AWAY with no fill price (`" + e1.note + "`)");
  cell("E1", hasCheck(V25, /data-order-action is strictly 'none'/) && hasCheck(V25, /zero order buttons/),
    "the bank's `no buy action exists on it` boundary is asserted by " + V25 + " (data-order-action none, zero buttons on a watched plan)");
  cell("E1", SCEN[9].status === "COVERED-ELSEWHERE",
    "COVERED-ELSEWHERE recorded; the unbuilt 3-session visibility window is named in the gap: " + SCEN[9].gap);

  /* E2 — ASSERTED-NEW: the trigger-day volume is the frozen volume; no conviction verdict invented */
  const e2 = await page.evaluate(() => {
    const A = window.__RTS_API, S = window.__RTS_STATE, D = window.RTS;
    A.setFixture("normal"); A.setMode("eod"); A.setScreen("stack");
    const turn = D.sessions.length - 1;
    A.setTurn(turn);
    const sym = "BAFNAPH";
    const u = A.unitBy(sym);
    const replay = D.units.filter((x) => x.symbol === sym)[0].replay;
    return { sym: sym, turnRvol: u.rvol20, frozenRvol: replay ? replay[turn].rvol20 : null,
      anyDelivery: D.units.some((x) => Object.keys(x).some((k) => /delivery|vwap/i.test(k))) };
  });
  cell("E2", e2.turnRvol !== null && e2.turnRvol === e2.frozenRvol,
    "the trigger-day volume IS the frozen volume of that session (" + e2.sym + " rVol " + e2.turnRvol + "x at turn 13, equal to the replay store's own value)");
  cell("E2", e2.anyDelivery === false,
    "the payload carries no delivery or VWAP field on any unit, so no `delivery weak` claim can be made — and none is invented");
  cell("E2", !/delivery weak|weak volume|low.conviction/i.test(src("design/prototype/rts_game.js")),
    "no conviction judgement is rendered anywhere: the desk states the number and refuses the verdict");
  ev("E2", "frozen trigger-day rVol " + e2.turnRvol + "x (" + e2.sym + "); no delivery/vwap field exists");
  cell("E2", SCEN[10].status === "ASSERTED-NEW",
    "ASSERTED-NEW recorded; the unbuildable delivery half is named in the gap: " + SCEN[10].gap);

  /* E3 — ASSERTED-NEW: the gap-open fill is at the OPEN of the real frozen bar */
  const e3 = await page.evaluate(() => {
    const A = window.__RTS_API, S = window.__RTS_STATE, D = window.RTS, DeskA = window.DeskAnalytics;
    const bars = window.RTS_OHLC.bars;
    A.setFixture("normal"); A.setMode("eod"); A.setScreen("stack");
    const lockTurn = 1, sym = "CALSOFT";
    A.setTurn(lockTurn);
    delete S.plans[sym];
    const locked = A.command("act", sym, { planType: "DIRECT" });
    const plan = S.plans[sym];
    A.setTurn(lockTurn + 1);
    const bar = (bars[sym] || []).filter((b) => (b.t || b.session) === D.sessions[lockTurn + 1])[0];
    const direct = DeskA.resolveAmbush({ trigger: plan.trigger, stop: plan.stop, adr: plan.adr }, bar);
    const out = S.plans[sym].replayOutcome;
    S.pinned = sym;
    if (!S.watched[sym]) A.command("watch", sym);
    A.setScreen("stack");
    const row = document.querySelector('#roster .roster-row[data-unit="' + sym + '"]');
    const outLine = document.querySelector('[data-plan-outcome="' + sym + '"]');
    return { locked: locked, plan: { trigger: plan.trigger, stop: plan.stop, adr: plan.adr }, bar: { o: bar.o, h: bar.h, l: bar.l, c: bar.c },
      direct: { status: direct.status, fillType: direct.fillType || null, fill: direct.fillPrice },
      outcome: out ? { exec: out.executionState, ev: out.executionEvidence, fill: out.fillPrice, reason: out.reason } : null,
      rowText: row ? (row.innerText || "").replace(/\s+/g, " ") : null,
      outcomeLine: outLine ? (outLine.innerText || "").replace(/\s+/g, " ") : null };
  });
  cell("E3", e3.direct.status === "FILLED" && e3.direct.fillType === "GAP_OPEN" && e3.direct.fill === e3.bar.o && e3.direct.fill !== e3.plan.trigger,
    "the ladder fills a gap-open at the OPEN of the real frozen bar (" + e3.bar.o + "), not at the pivot (" + e3.plan.trigger + ") — fillType GAP_OPEN");
  cell("E3", e3.outcome && e3.outcome.fill === e3.bar.o && e3.outcome.ev === "MODELED",
    "the plan's recorded outcome carries the same open-price fill with MODELED evidence (" + JSON.stringify(e3.outcome) + ")");
  cell("E3", e3.outcomeLine && !/pivot/i.test(e3.outcomeLine) && e3.outcome.ev !== "ACTUAL",
    "the surface line never claims a pivot-price fill and never promotes daily OHLC to ACTUAL");
  ev("E3", "CALSOFT locked at turn 2 fills at the open " + e3.bar.o + " (pivot " + e3.plan.trigger + "), fillType GAP_OPEN, evidence MODELED");
  cell("E3", SCEN[11].status === "ASSERTED-NEW",
    "ASSERTED-NEW recorded; the unbuilt sentence + R recalculation are named in the gap: " + SCEN[11].gap);

  /* E4 — COVERED-ELSEWHERE (V26 locked_market) */
  cell("E4", hasCheck(V26, /id: "locked_market"/) && hasCheck(V26, /byStatus: "LOCKED_MARKET"/) && hasCheck(V26, /extraTokens: \["no fill possible"\]/),
    "COVERED-ELSEWHERE: " + V26 + " row `locked_market` asserts LOCKED_MARKET -> NO_FILL with the words `no fill possible` on five surfaces, on the REAL tape");
  cell("E4", census.counts.LOCKED_MARKET >= 1 && census.first.LOCKED_MARKET && census.first.LOCKED_MARKET.bar.h === census.first.LOCKED_MARKET.bar.l,
    "re-asserted on the real tape: " + (census.first.LOCKED_MARKET ? census.first.LOCKED_MARKET.sym + " on " + census.first.LOCKED_MARKET.next +
    " (high === low === " + census.first.LOCKED_MARKET.bar.h + " >= trigger " + census.first.LOCKED_MARKET.trigger + ")" : "none") +
    " resolves LOCKED_MARKET, distinct from NO_FILL");
  cell("E4", SCEN[12].status === "COVERED-ELSEWHERE",
    "COVERED-ELSEWHERE recorded; the inferred-band limitation is named in the gap: " + SCEN[12].gap);

  /* E5 — ABSENT: no forward earnings date for any cohort name */
  const e5 = await page.evaluate(() => {
    const A = window.__RTS_API;
    A.setScreen("events");
    const evText = (document.getElementById("screen-events").innerText || "");
    A.setScreen("stack");
    return { filed: /\(filed\)/.test(evText), forward: /results (expected|in) \d|results date unknown/i.test(evText) };
  });
  const earnLines = fs.readFileSync(path.join(SATMAPS, "design", "data", "ep_earnings.jsonl"), "utf8").split("\n").filter((l) => l.trim());
  const cohortSet = new Set(JSON.parse(fs.readFileSync(path.join(SATMAPS, "design", "prototype", "rts_data.js"), "utf8")
    .match(/window\.RTS = (\{[\s\S]*\});?\s*$/)[1]).units.map((u) => u.symbol));
  let cohortFiled = 0, cohortUpcoming = 0;
  earnLines.forEach((l) => {
    let r = null; try { r = JSON.parse(l); } catch (e) { return; }
    if (!cohortSet.has(r.symbol)) return;
    cohortFiled++;
    if (r.isUpcoming === true) cohortUpcoming++;
  });
  cell("E5", cohortFiled > 0 && cohortUpcoming === 0,
    "ABSENT: the earnings store carries " + cohortFiled + " filing rows for the frozen cohort and ZERO forward dates (isUpcoming false on every cohort row)");
  cell("E5", e5.filed === true && e5.forward === false,
    "the events board renders PAST filings only (`day0 <date> (filed)` + reacting session) and no `results expected in ~N sessions` / `results date unknown` line exists");
  ev("E5", "cohort filing rows " + cohortFiled + ", forward dates " + cohortUpcoming);
  cell("E5", SCEN[13].status === "ABSENT" && /results date unknown/.test(SCEN[13].proposal),
    "ABSENT recorded with the gap and the bank's own proposal quoted: " + SCEN[13].proposal);

  /* E6 — ASSERTED-NEW: no size is ever printed, the liquidity fact is stated */
  const e6 = await page.evaluate(() => {
    const A = window.__RTS_API, S = window.__RTS_STATE, D = window.RTS;
    A.setFixture("normal"); A.setMode("eod"); A.setTurn(D.sessions.length - 1);
    S.pinned = "VELJAN"; A.setScreen("dossier");
    const ev = (document.getElementById("evidence-counter").textContent || "");
    const card = (document.getElementById("dossier-card").innerText || "");
    const sheet = (document.getElementById("dossier-evidence").innerText || "");
    const statblock = Array.from(document.querySelectorAll("#dossier-card .stat")).map((s) => (s.innerText || "").replace(/\s+/g, " "));
    const targetStat = document.querySelector('#dossier-card [data-stat="target"]');
    A.setScreen("stack");
    S.pinned = "VELJAN"; A.setScreen("stack");
    const stack = (document.getElementById("screen-stack").innerText || "");
    return { liquidityLine: /thin turnover \(0\.09 Cr\)/.test(ev) && /capped by liquidity/.test(ev),
      adtv: /liquidity/i.test(sheet) && /ADTV/i.test(sheet), evSnippet: ev.replace(/\s+/g, " ").slice(0, 200),
      targetText: targetStat ? (targetStat.innerText || "").replace(/\s+/g, " ") : null,
      targetTitle: targetStat ? targetStat.title : "",
      anyQty: /(^|\s)(\d+(\.\d+)?)\s*(sh|shares|qty)\b/i.test(stack + " " + card),
      statblock: statblock };
  });
  cell("E6", e6.anyQty === false && /no approved risk policy/.test(e6.targetTitle),
    "no size is printed anywhere (no `N sh` text exists) and the target slot is withheld with its reason (`" + e6.targetTitle + "`)");
  cell("E6", e6.liquidityLine === true,
    "the liquidity fact is stated in words for a thin name: `thin turnover (0.09 Cr) — size would be capped by liquidity` (contrary block: " + e6.evSnippet + ")");
  cell("E6", e6.adtv === true,
    "the raw liquidity field (ADTV) sits in the name sheet's own liquidity slot, so the reader sees the constraint and no number that pretends to respect it");
  ev("E6", "sizing withheld (`" + e6.targetTitle + "`); thin-turnover line present; no `N sh` anywhere");
  cell("E6", SCEN[14].status === "ASSERTED-NEW",
    "ASSERTED-NEW recorded; the parked-policy reason for the unbuilt cap line is named in the gap: " + SCEN[14].gap);

  /* E7 — ASSERTED-NEW: one real above-pivot session, px and pivot readable */
  const e7 = await page.evaluate(() => {
    const A = window.__RTS_API, S = window.__RTS_STATE, D = window.RTS;
    const bars = window.RTS_OHLC.bars;
    const hits = [];
    D.units.forEach((u) => {
      (bars[u.symbol] || []).forEach((b) => {
        const s = b.t || b.session;
        if (D.sessions.indexOf(s) === -1) return;
        if (b.c != null && u.base_hi != null && b.c > u.base_hi) hits.push({ sym: u.symbol, session: s, turn: D.sessions.indexOf(s), px: b.c, pivot: u.base_hi });
      });
    });
    A.setFixture("normal"); A.setMode("eod");
    let blot = null;
    if (hits.length) {
      const h = hits[0];
      A.setTurn(h.turn);
      S.pinned = h.sym;
      if (!S.watched[h.sym]) A.command("watch", h.sym);
      A.setScreen("stack");
      const row = document.querySelector('#roster .roster-row[data-unit="' + h.sym + '"]');
      blot = row ? (row.querySelector(".ticket-blot") || {}).innerText : null;
    }
    A.setTurn(D.sessions.length - 1);
    return { hits: hits, blot: blot ? blot.replace(/\s+/g, " ") : null, vocabCommands: A.vocab().commands };
  });
  cell("E7", e7.hits.length >= 1,
    "the frozen tape reaches " + e7.hits.length + " in-window session where a cohort close sits above its stored pivot (" +
    e7.hits.map((h) => h.sym + " " + h.session + " " + h.px + " > " + h.pivot).join("; ") + ")");
  cell("E7", /PX/.test(e7.blot || "") && /PIVOT/.test(e7.blot || "") && /43\.13/.test(e7.blot || "") && /43\.00/.test(e7.blot || ""),
    "at that session the ticket states the price beside the stored pivot, so `already above the pivot` is readable on the real desk (`" + e7.blot + "`)");
  cell("E7", e7.vocabCommands.join(",") === "WATCH,ACT,SKIP",
    "no entry action exists beyond the three canonical commands — nothing offers to buy mid-air");
  ev("E7", "above-pivot sessions in window: " + e7.hits.map((h) => h.sym + "@" + h.session).join(", "));
  cell("E7", SCEN[15].status === "ASSERTED-NEW",
    "ASSERTED-NEW recorded; the unbuilt sentence and the frozen `to pivot %` caveat are named in the gap: " + SCEN[15].gap);

  /* E8 — ABSENT: one regime for the whole tape; no flip-vs-trigger comparison */
  const e8 = await page.evaluate(() => {
    const A = window.__RTS_API, D = window.RTS;
    A.setTurn(0);
    const at0 = { weather: document.getElementById("weather-text").textContent,
      ladder: (document.querySelector('#ladder .pillar-row[data-p="1"]') || {}).innerText || "" };
    A.setTurn(D.sessions.length - 1);
    const series0 = (D.regime_series || []).filter((r) => r.session === D.sessions[0])[0] || {};
    const planKeys = Object.keys(window.__RTS_STATE.plans || {});
    return { at0: at0, series0: series0.regime + "/" + series0.substate, flip: D.regime.flip_session };
  });
  cell("E8", /BEAR/i.test(e8.at0.weather) && /CHOP/.test(e8.series0),
    "ABSENT: the desk renders ONE regime for the whole tape — at turn 1 (session 2026-09-01) it states `" + e8.at0.weather +
    "` while the payload's own regime_series says " + e8.series0 + " for that session, so `regime turned BEAR today` cannot be stated per turn");
  cell("E8", !/regime turned|flip_session marker/i.test(src("design/prototype/rts_game.js")),
    "ABSENT: nothing compares a trigger session against a regime flip (no marker, and the plan outcome carries no regime field)");
  ev("E8", "turn 1 weather `" + e8.at0.weather + "` vs regime_series " + e8.series0 + "; flip_session " + e8.flip);
  cell("E8", SCEN[16].status === "ABSENT" && /regime turned BEAR today/.test(SCEN[16].proposal),
    "ABSENT recorded with the gap and the bank's own proposal quoted: " + SCEN[16].proposal);

  /* E9 — ASSERTED-NEW: the real near-miss states both numbers; the base-broken case is its own state */
  const e9 = await page.evaluate((stoppedCase) => {
    const A = window.__RTS_API, S = window.__RTS_STATE, D = window.RTS, DeskA = window.DeskAnalytics;
    const bars = window.RTS_OHLC.bars;
    A.setFixture("normal"); A.setMode("eod"); A.setScreen("stack");
    const sym = "TFCILTD", lockTurn = 1;
    A.setTurn(lockTurn);
    delete S.plans[sym];
    A.command("act", sym, { planType: "DIRECT" });
    A.setTurn(lockTurn + 1);
    const p = S.plans[sym];
    const bar = (bars[sym] || []).filter((b) => (b.t || b.session) === D.sessions[lockTurn + 1])[0];
    const missPct = ((p.trigger - bar.h) / p.trigger * 100);
    const stopped = stoppedCase;
    A.setTurn(D.sessions.length - 1);
    return { status: p.replayOutcome.modelStatus, reason: p.replayOutcome.reason, high: bar.h, trigger: p.trigger,
      missPct: Math.round(missPct * 100) / 100, stopped: stopped ? { sym: stopped.sym, note: stopped.note } : null };
  }, census.first.STOPPED_BEFORE_TRIGGER || null);
  cell("E9", e9.status === "NOT_TRIGGERED" && new RegExp(String(e9.high)).test(e9.reason) && new RegExp(String(e9.trigger)).test(e9.reason),
    "a real near-miss states both numbers in its outcome (`" + e9.reason + "` — a " + e9.missPct + "% miss), so the miss distance is readable");
  cell("E9", e9.stopped && /undercut stop before trigger touched/.test(e9.stopped.note),
    "the base-broken sibling is its own ladder state, never merged with the near-miss (" + (e9.stopped ? e9.stopped.sym + ": " + e9.stopped.note : "n/a") + ")");
  cell("E9", !/re-arm|rearm/i.test(src("design/prototype/rts_game.js")),
    "no re-arm / drop verdict is invented — the desk states the facts and stops");
  ev("E9", "TFCILTD " + e9.missPct + "% miss (`" + e9.reason + "`); STOPPED_BEFORE_TRIGGER: " + (e9.stopped ? e9.stopped.note : "n/a"));
  cell("E9", SCEN[17].status === "ASSERTED-NEW",
    "ASSERTED-NEW recorded; the unbuilt re-arm prompt is named in the gap: " + SCEN[17].gap);

  /* E10 — ABSENT: no lot size anywhere */
  cell("E10", !JSON.stringify(inv).includes("lot_size") && !/minimum lot|1 lot =|lot size/i.test(src("design/prototype/rts_game.js")) &&
    !/minimum lot|lot size/i.test(src("design/prototype/modules/desk_p0.js")),
    "ABSENT: no lot-size field on any unit and no lot-budget renderer exists (the risk budget itself is withheld, V91 PARKED)");
  cell("E10", SCEN[18].status === "ABSENT" && /1 lot = .1\.2L/.test(SCEN[18].proposal),
    "ABSENT recorded with the gap and the bank's own proposal quoted: " + SCEN[18].proposal);

  /* ================================================================ E. 10.3 EXIT */
  console.log("\n--- E. 10.3 EXIT (X1-X6) ---");

  /* X1 — COVERED-ELSEWHERE (V26 same_bar_ambiguity; the ladder names X1) */
  cell("X1", hasCheck(V26, /id: "same_bar_ambiguity"/) && hasCheck(V26, /modelStatus: "FILL_UNKNOWN"/) && hasCheck(V26, /extraTokens: \["unknowable"\]/),
    "COVERED-ELSEWHERE: " + V26 + " row `same_bar_ambiguity` asserts FILL_UNKNOWN with the word `unknowable`, evidence MODELED, no fill price, on five surfaces");
  const x1 = await page.evaluate(() => {
    const r = window.DeskAnalytics.resolveAmbush({ trigger: 100, stop: 94, adr: 3.0 }, { o: 99, h: 101, l: 93, c: 97 });
    return { status: r.status, note: r.note, fill: r.fillPrice };
  });
  cell("X1", x1.status === "FILL_UNKNOWN" && /\(X1\)/.test(x1.note) && x1.fill === null,
    "re-asserted on the live ladder: the same-bar branch is FILL_UNKNOWN with NO fill price and the note names this bank row verbatim (`" + x1.note + "`)");
  cell("X1", SCEN[19].status === "COVERED-ELSEWHERE",
    "COVERED-ELSEWHERE recorded; the one-bar-only reachability is named in the gap: " + SCEN[19].gap);

  /* X2 — ABSENT: the plan resolves once; no gap-below-stop branch; the stance evaluator is parked */
  const x2 = await page.evaluate(() => {
    const A = window.__RTS_API, S = window.__RTS_STATE, D = window.RTS, DeskA = window.DeskAnalytics;
    A.setFixture("normal"); A.setMode("eod"); A.setScreen("stack");
    const sym = "MENONBE";
    A.setTurn(0); delete S.plans[sym];
    A.command("act", sym, { planType: "DIRECT" });
    A.setTurn(1);
    const t1 = S.plans[sym].replayOutcome ? S.plans[sym].replayOutcome.turn : null;
    const s1 = S.plans[sym].replayOutcome ? S.plans[sym].replayOutcome.modelStatus : null;
    A.setTurn(2);
    const t2 = S.plans[sym].replayOutcome ? S.plans[sym].replayOutcome.turn : null;
    const s2 = S.plans[sym].replayOutcome ? S.plans[sym].replayOutcome.modelStatus : null;
    A.setTurn(D.sessions.length - 1);
    const stance = DeskA.evaluatePositionStance({ entryPrice: 100, stopPrice: 95, initialRisk: 5 }, { o: 100, h: 101, l: 99, c: 100 }, 99, 3);
    return { t1: t1, s1: s1, t2: t2, s2: s2, stance: stance };
  });
  cell("X2", x2.t1 === 1 && x2.t2 === 1 && x2.s1 === x2.s2,
    "ABSENT: the plan's outcome is recorded ONCE (turn " + x2.t1 + " -> after two forward steps it still reads turn " + x2.t2 + " / " + x2.s2 + "), so a filled plan is never re-read against later sessions");
  cell("X2", x2.stance && x2.stance.availability === "UNAVAILABLE" && /PARKED/.test(x2.stance.reason),
    "ABSENT: the position-stance evaluator (which would carry the gap-below-stop exit) returns UNAVAILABLE — `" + (x2.stance && x2.stance.reason) + "`");
  cell("X2", !/gapped through stop|exit at open/i.test(src("design/prototype/rts_game.js")) &&
    !/gapped through stop/i.test(src("design/prototype/modules/desk_gameplay.js")),
    "ABSENT: no gap-below-stop branch or renderer exists anywhere in the desk");
  cell("X2", SCEN[20].status === "ABSENT" && /\u22121\.6R/.test(SCEN[20].proposal),
    "ABSENT recorded with the gap and the bank's own proposal quoted: " + SCEN[20].proposal);

  /* X3 — ABSENT: no target, no plan rule */
  const x3 = await page.evaluate(() => {
    const A = window.__RTS_API, S = window.__RTS_STATE, D = window.RTS;
    A.setFixture("normal"); A.setMode("eod"); A.setScreen("stack");
    const sym = "SANSERA";
    A.setTurn(D.sessions.length - 2); delete S.plans[sym];
    A.command("act", sym, { planType: "CONDITIONAL" });
    const keys = Object.keys(S.plans[sym]);
    A.setTurn(D.sessions.length - 1);
    S.pinned = sym; A.setScreen("dossier");
    const target = document.querySelector('#dossier-card [data-stat="target"]');
    const out = { keys: keys, targetText: target ? (target.innerText || "").replace(/\s+/g, " ") : null,
      targetTitle: target ? target.title : "" };
    A.setScreen("stack");
    return out;
  });
  cell("X3", x3.targetText && /\u2014/.test(x3.targetText) && /no target/.test(x3.targetTitle),
    "ABSENT: the target level is withheld by contract (`" + x3.targetText + "`, `" + x3.targetTitle + "`)");
  cell("X3", x3.keys.indexOf("target") === -1 && !/trim \u2153|plan says trim/i.test(src("design/prototype/rts_game.js")),
    "ABSENT: a plan record stores no target and no trim/trail rule (" + x3.keys.join(",") + "), and no trim instruction is rendered");
  cell("X3", SCEN[21].status === "ABSENT" && /trim \u2153, trail rest/.test(SCEN[21].proposal),
    "ABSENT recorded with the gap and the bank's own proposal quoted: " + SCEN[21].proposal);

  /* X4 — ABSENT: no sessions-held / R counter */
  const x4 = await page.evaluate(() => {
    const A = window.__RTS_API, S = window.__RTS_STATE, D = window.RTS;
    A.setFixture("normal"); A.setMode("eod"); A.setScreen("stack");
    const sym = "GCSL";
    A.setTurn(1); delete S.plans[sym];
    A.command("act", sym, { planType: "DIRECT" });
    A.setTurn(2);
    const p = S.plans[sym];
    const held = ["turnsHeld", "currentR", "sessionsHeld"].filter((k) => Object.prototype.hasOwnProperty.call(p, k));
    S.pinned = sym; A.setScreen("dossier");
    const sheet = (document.getElementById("dossier-evidence").innerText || "");
    const timeStop = /TIME STOP/.test(sheet) && /\u2014/.test(sheet);
    A.setScreen("stack");
    return { held: held, timeStop: timeStop };
  });
  cell("X4", x4.held.length === 0 && !/sessions, \+?\d|turns held/i.test(src("design/prototype/rts_game.js")),
    "ABSENT: a resolved plan carries no sessions-held / R field and no surface counts holding sessions or R");
  cell("X4", x4.timeStop === true,
    "ABSENT: the TIME STOP slot is present but renders an em dash (no rule is stored, so no rule can be reached)");
  cell("X4", SCEN[22].status === "ABSENT" && /12 sessions, \+0\.2R/.test(SCEN[22].proposal),
    "ABSENT recorded with the gap and the bank's own proposal quoted: " + SCEN[22].proposal);

  /* X5 — ABSENT: no trail reference, giveback code is parked */
  const x5 = await page.evaluate(() => {
    const DeskA = window.DeskAnalytics;
    const sc = DeskA.computeDisciplineScorecard([], []);
    return { sc: sc, trailInPlan: /trail/.test(JSON.stringify(Object.keys(window.__RTS_STATE.plans))) };
  });
  cell("X5", x5.sc && x5.sc.availability === "UNAVAILABLE" && /PARKED/.test(x5.sc.reason),
    "ABSENT: the only giveback arithmetic in the desk sits in the parked discipline scorecard (UNAVAILABLE — `" + x5.sc.reason + "`)");
  cell("X5", !/potential giveback/i.test(src("design/prototype/rts_game.js")) && !/trail is [\d.]+R/i.test(src("design/prototype/rts_game.js")),
    "ABSENT: no trail reference is stored or rendered and no giveback-in-R line exists");
  cell("X5", SCEN[23].status === "ABSENT" && /potential giveback 2\.3R/.test(SCEN[23].proposal),
    "ABSENT recorded with the gap and the bank's own proposal quoted: " + SCEN[23].proposal);

  /* X6 — ABSENT: exitblocked has a look but is never assigned; no lock-day series */
  const x6 = await page.evaluate(() => {
    const A = window.__RTS_API, D = window.RTS;
    const inUse = {};
    D.units.forEach((u) => { const v = A.unitBy(u.symbol); inUse[v.honest] = (inUse[v.honest] || 0) + 1; });
    const barKeys = Object.keys(window.RTS_OHLC.bars[D.units[0].symbol][0]);
    return { inventory: A.honestStates(), inUse: Object.keys(inUse), barKeys: barKeys };
  });
  const cssText = fs.readFileSync(path.join(SATMAPS, "design", "prototype", "rts_app.css"), "utf8");
  cell("X6", /\.hs-exitblocked/.test(cssText) && x6.inventory.indexOf("exitblocked") !== -1 && x6.inUse.indexOf("exitblocked") === -1,
    "ABSENT: `exitblocked` has a declared look (.hs-exitblocked) and sits in the honest-state inventory, but honestStateOf can only ever return " +
    x6.inUse.join("/") + " — the state is never assigned");
  cell("X6", x6.barKeys.join(",") === "t,o,h,l,c,v",
    "ABSENT: the frozen bars carry no lock / lower-circuit flag (" + x6.barKeys.join(",") + "), so an exit-blocked day cannot be detected");
  cell("X6", SCEN[24].status === "ABSENT" && /exit blocked N sessions/.test(SCEN[24].proposal),
    "ABSENT recorded with the gap and the bank's own proposal quoted: " + SCEN[24].proposal);

  /* ================================================================ F. 10.4 TRADE MANAGEMENT */
  console.log("\n--- F. 10.4 TRADE MANAGEMENT (M1-M6) ---");

  /* M1 — ABSENT: no dated surveillance series */
  const m1 = await page.evaluate(() => {
    const A = window.__RTS_API, S = window.__RTS_STATE, D = window.RTS;
    A.setFixture("normal"); A.setMode("eod"); A.setScreen("stack");
    const noFlag = D.units.every((u) => !Object.keys(u).some((k) => /surveillance|stage|t2t|asm/i.test(k)));
    A.setFixture("unsafe_candidate");
    const gsm = A.unitBy("SHAREINDIA").ineligible;
    A.setFixture("normal");
    return { noFlag: noFlag, gsm: gsm };
  });
  cell("M1", m1.noFlag === true && /GSM/.test(m1.gsm || ""),
    "ABSENT: no unit carries a surveillance/stage series; the only surveillance state is the DECLARED fixture (`" + m1.gsm + "`) and it carries no date");
  cell("M1", !/T2T|ASM/i.test(src("design/prototype/rts_game.js")),
    "ABSENT: no T2T / ASM string or rule-change marker exists in the shipped desk");
  cell("M1", SCEN[25].status === "ABSENT" && /moved to T2T on <date>/.test(SCEN[25].proposal),
    "ABSENT recorded with the gap and the bank's own proposal quoted: " + SCEN[25].proposal);

  /* M2 — ABSENT: no stock-vs-theme line */
  const m2 = await page.evaluate(() => {
    const A = window.__RTS_API, D = window.RTS;
    const themes = A.territoriesAtTurn(D.sessions.length - 1, "industry", null).length;
    const rails = Array.from(document.querySelectorAll("[data-component='comparison'] .rail-row, #desk-trays .rail-row")).length;
    return { themes: themes, rails: rails };
  });
  cell("M2", m2.themes === 8 && !/theme since entry|vs its theme/i.test(src("design/prototype/rts_game.js")),
    "ABSENT: both series are held (" + m2.themes + " theme medians per turn + per-session closes) but no stock-vs-theme line exists");
  cell("M2", !/stock vs its theme/i.test(src("design/prototype/modules/desk_p0.js")),
    "ABSENT: the compare rail carries the same stored fields per name and no theme-return column");
  cell("M2", SCEN[26].status === "ABSENT" && /no alarm colour/.test(SCEN[26].proposal),
    "ABSENT recorded with the gap and the bank's own proposal quoted: " + SCEN[26].proposal);

  /* M3 — ABSENT: the observation store cannot detect a corporate action */
  const m3 = await page.evaluate(() => {
    const D = window.RTS;
    const keys = Object.keys(window.RTS_OHLC.bars[D.units[0].symbol][0]);
    return { keys: keys, anyPrevClose: keys.some((k) => /prev/i.test(k)) };
  });
  cell("M3", m3.anyPrevClose === false && m3.keys.join(",") === "t,o,h,l,c,v",
    "ABSENT: the frozen bars carry only " + m3.keys.join(",") + " — no previous close and no corporate-action field, so `PREV_CLOSE != prior CLOSE` has no input");
  cell("M3", !/adjusted for 1:2|bonus on </.test(src("design/prototype/rts_game.js")),
    "ABSENT: no level restatement renderer exists (the word `bonus` appears once in the shipped sources, inside a GURU FILE vault tip, never as a corporate action)");
  cell("M3", SCEN[27].status === "ABSENT" && /adjusted for 1:2 bonus on <date>/.test(SCEN[27].proposal),
    "ABSENT recorded with the gap and the bank's own proposal quoted: " + SCEN[27].proposal);

  /* M4 — ABSENT: the chart-event detector models BREAKOUT / FAILED_POKE only */
  const m4src = src("design/prototype/modules/desk_gameplay.js");
  cell("M4", /ev\.type === 'BREAKOUT' \? 'marker-breakout' : 'marker-failed-poke'/.test(m4src) &&
    /No breakout or failed-poke events recorded up to/.test(m4src),
    "ABSENT: the V17 chart-event detector models BREAKOUT and FAILED_POKE only (marker class + the empty line name exactly those two)");
  cell("M4", hasCheck("tools/test_v17_chart_events.cjs", /failed-poke/) && !/undercut and recovered|undercut_recovered/i.test(m4src),
    "ABSENT: tools/test_v17_chart_events.cjs asserts the two modelled events; no undercut-and-recovered event or state exists");
  cell("M4", SCEN[28].status === "ABSENT" && /undercut and recovered: stop not hit/.test(SCEN[28].proposal),
    "ABSENT recorded with the gap and the bank's own proposal quoted: " + SCEN[28].proposal);

  /* M5 — ABSENT: no F&O flag, no expiry calendar */
  const m5 = await page.evaluate(() => {
    const D = window.RTS;
    return { anyFno: D.units.some((u) => Object.keys(u).some((k) => /fno/i.test(k))),
      sheetExpiry: (document.getElementById("commandbar") || {}).innerText || "" };
  });
  cell("M5", m5.anyFno === false && !/expiry week/i.test(src("design/prototype/rts_game.js")),
    "ABSENT: no F&O flag exists on any unit and no expiry calendar is wired (the only EXPIRY in the product is the ENTRY sheet's plan lifetime, `next session`)");
  cell("M5", SCEN[29].status === "ABSENT" && /expiry week. band shaded/.test(SCEN[29].proposal),
    "ABSENT recorded with the gap and the bank's own proposal quoted: " + SCEN[29].proposal);

  /* M6 — ABSENT: same store gap as E5 */
  cell("M6", cohortUpcoming === 0 && !/results in \d+ sessions/i.test(src("design/prototype/rts_game.js")),
    "ABSENT: no forward earnings date exists for the cohort and no results countdown line exists, so a results day cannot be announced while in a trade");
  cell("M6", SCEN[30].status === "ABSENT" && /results in 2 sessions: decide before/.test(SCEN[30].proposal),
    "ABSENT recorded with the gap and the bank's own proposal quoted: " + SCEN[30].proposal);

  /* ================================================================ G. 10.5 THE WHOLE NIGHT */
  console.log("\n--- G. 10.5 THE WHOLE NIGHT (N1-N4) ---");

  /* N1 — COVERED-ELSEWHERE (V23 empty) */
  cell("N1", hasCheck(V23, /id: "empty"/) && hasCheck(V23, /ZERO OPPORTUNITIES/),
    "COVERED-ELSEWHERE: " + V23 + " row `empty` asserts ZERO OPPORTUNITIES across the four desk surfaces plus Live Monitor's own empty state under the no_trade fixture");
  const n1 = await page.evaluate(() => {
    const A = window.__RTS_API, S = window.__RTS_STATE;
    /* a clean night: no locked plans (the Live Monitor's own empty state is the point of this cell) */
    Object.keys(S.plans).forEach((k) => delete S.plans[k]);
    A.setFixture("no_trade"); A.setMode("eod"); A.setScreen("stack");
    const empty = document.querySelector("#roster [data-empty]");
    const out = { kind: empty ? empty.getAttribute("data-empty") : null,
      text: empty ? (empty.innerText || "").replace(/\s+/g, " ") : null,
      rows: document.querySelectorAll("#roster .roster-row").length,
      banner: (document.getElementById("banner").innerText || "").replace(/\s+/g, " ") };
    A.setMode("live");
    const liveEmpty = document.querySelector("#live-lines [data-live-empty]");
    out.liveEmpty = liveEmpty ? (liveEmpty.innerText || "").replace(/\s+/g, " ") : null;
    A.setMode("eod"); A.setFixture("normal"); A.setScreen("stack");
    return out;
  });
  cell("N1", n1.rows === 0 && n1.kind === "zero-opportunities" && /Cash is the position/.test(n1.text || ""),
    "re-asserted on the live desk: an empty night is its own designed state (`" + n1.kind + "`) and states `Cash is the position` rather than falling through to a pick");
  cell("N1", /no predeclared ACT plans are locked/.test(n1.liveEmpty || ""),
    "Live Monitor states its own empty state under the same night, distinct from the desk's classifier");
  cell("N1", SCEN[31].status === "COVERED-ELSEWHERE",
    "COVERED-ELSEWHERE recorded; the unasserted near-miss list is named in the gap: " + SCEN[31].gap);

  /* N2 — COVERED-ELSEWHERE (V26 + V23 build_degraded) */
  cell("N2", hasCheck(V26, /id: "build_degraded"/) && hasCheck(V23, /id: "build_degraded"/),
    "COVERED-ELSEWHERE: " + V26 + " row `build_degraded` (five surfaces) and " + V23 + " row `build_degraded` both assert the state");
  const n2 = await page.evaluate(() => {
    const A = window.__RTS_API, S = window.__RTS_STATE;
    A.setFixture("build_degraded"); A.setMode("eod"); S.pinned = "SANSERA"; A.setScreen("stack");
    const u = A.unitBy("SANSERA");
    const out = { ds: u.dataState, banner: (document.getElementById("banner").innerText || "").replace(/\s+/g, " ") };
    A.setFixture("normal"); A.setScreen("stack");
    return out;
  });
  cell("N2", n2.ds === "BUILD_DEGRADED" && /Execution models suspended/.test(n2.banner),
    "re-asserted on the live desk: a degraded build resolves BUILD_DEGRADED and the banner says execution models are suspended (" + n2.banner.slice(0, 90) + "…)");
  cell("N2", SCEN[32].status === "COVERED-ELSEWHERE",
    "COVERED-ELSEWHERE recorded; the per-field em-dash half is named in the gap: " + SCEN[32].gap);

  /* N3 — COVERED-ELSEWHERE (V26 + V23 wrong/duplicate session) */
  cell("N3", hasCheck(V26, /id: "wrong_session"/) && hasCheck(V26, /id: "duplicate_session"/) &&
    hasCheck(V23, /id: "wrong_session"/) && hasCheck(V23, /id: "duplicate_session"/),
    "COVERED-ELSEWHERE: " + V26 + " rows `wrong_session` / `duplicate_session` and the same rows in " + V23 + " assert both states across the five surfaces");
  const n3 = await page.evaluate(() => {
    const A = window.__RTS_API, S = window.__RTS_STATE;
    A.setFixture("wrong_session"); A.setMode("eod"); S.pinned = "SANSERA"; A.setScreen("stack");
    const u = A.unitBy("SANSERA");
    const out = { ds: u.dataState, rows: document.querySelectorAll("#roster .roster-row").length,
      banner: (document.getElementById("banner").innerText || "").replace(/\s+/g, " ") };
    A.setFixture("normal"); A.setScreen("stack");
    return out;
  });
  cell("N3", n3.ds === "WRONG_SESSION" && /expected 2026-09-18/.test(n3.banner),
    "re-asserted on the live desk: the mismatch resolves WRONG_SESSION and the banner names the expected session (`" + n3.banner + "`)");
  cell("N3", n3.rows > 0,
    "the bank's `a mismatch blocks the night` is NOT implemented — measured: the roster still holds " + n3.rows + " rows under the mismatch, so the night is warned about, not blocked (recorded as this row's gap)");
  cell("N3", SCEN[33].status === "COVERED-ELSEWHERE",
    "COVERED-ELSEWHERE recorded; the unimplemented block-the-night behaviour is named in the gap: " + SCEN[33].gap);

  /* N4 — ABSENT: no snapshot diff */
  const n4 = await page.evaluate(() => {
    const A = window.__RTS_API;
    A.setScreen("stack");
    const stack = (document.getElementById("screen-stack").innerText || "");
    const trail = (document.querySelector("[data-cohort-sheet]") || {}).innerText || "";
    return { anySinceYesterday: /since yesterday|yesterday/i.test(stack), trailSteps: (trail.match(/\u2192/g) || []).length };
  });
  cell("N4", n4.anySinceYesterday === false && !/since yesterday/i.test(src("design/prototype/rts_game.js")),
    "ABSENT: no `since yesterday` line exists on the desk or in the shipped sources");
  cell("N4", !/snapshot diff|diff vs|previous session/i.test(src("design/prototype/rts_game.js")),
    "ABSENT: no snapshot diff is computed anywhere (the cohort trail states tonight's funnel only)");
  cell("N4", SCEN[34].status === "ABSENT" && /since yesterday: 3 new setups/.test(SCEN[34].proposal),
    "ABSENT recorded with the gap and the bank's own proposal quoted: " + SCEN[34].proposal);

  /* ================================================================ H. page errors + coverage map */
  console.log("\n--- H. PAGE ERRORS + COVERAGE MAP ---");
  ok(pageErrs.length === 0, "no page errors across the whole scenario run (" + pageErrs.length + ")");

  const counts = { "COVERED-ELSEWHERE": 0, "ASSERTED-NEW": 0, "ABSENT": 0 };
  SCEN.forEach((s) => { counts[s.status] = (counts[s.status] || 0) + 1; });
  ok(SCEN.length === 35 && Object.keys(counts).join(",") === "COVERED-ELSEWHERE,ASSERTED-NEW,ABSENT",
    "all 35 bank rows carry exactly one of the three statuses (" + JSON.stringify(counts) + ")");
  const coverage = {
    attribution_id: "attr-satmaps-v27-scenario-coverage-20260920-190",
    generated_by: "tools/test_v27_postcore_scenarios.cjs",
    generated_at: new Date().toISOString(),
    bank: { file: "design/DESIGN_GAME_MECHANICS_2026-09-19.md", section: "\u00a710 Scenario bank (D1-D35)" },
    contract: "design/V00E_HONEST_STATE_CONTRACT_2026-09-19.md",
    method: "COVERED-ELSEWHERE = an existing check in the V26 / V23 / V19 / V25 suites already asserts the scenario's state (named); ASSERTED-NEW = asserted here against the real frozen tape / real stores; ABSENT = the product cannot exercise it today (exact gap + the bank's own proposal quoted, and the absence itself is asserted).",
    counts: counts,
    scenarios: SCEN.map((s) => ({
      id: s.id, section: s.section, question: s.q, status: s.status,
      evidence: EV[s.id] || [], covers: s.covers || null, gap: s.gap || null, proposal: s.proposal
    })),
    suite: { tool: "tools/test_v27_postcore_scenarios.cjs", pass: pass, fail: fail },
    named_absences: [
      "[NA-V27-1] The frozen tape reaches neither RAN_AWAY nor FILL_UNKNOWN with derived plans (measured census, all 384 plan-rounds): both remain DECLARED fixture states routed through the one V06 ladder, exactly as V26 [NA-1] records.",
      "[NA-V27-2] 21 of the 35 bank rows are ABSENT: the product holds no field and no state for them today. Every one carries its exact gap and the bank's own proposal; none is faked and none is silently skipped.",
      "[NA-V27-3] The post-entry / trade-management half of the bank (X2-X6, M1-M6, and the size-dependent half of E6/E10) sits behind the parked personal-position boundary (V91/V96 PARKED, off by default): the desk deliberately models no holding, no R accounting and no exit mechanics, so those rows cannot be exercised until that boundary is opened by an owner decision."
    ]
  };
  fs.writeFileSync(OUT_JSON, JSON.stringify(coverage, null, 1) + "\n");
  ok(fs.existsSync(OUT_JSON), "coverage map written to design/data/v27_scenario_coverage.json (" +
    fs.statSync(OUT_JSON).size + " B, " + SCEN.length + " rows)");
  /* finalise the map's own counters AFTER the write assertion, so the file states the same totals
     this run reports (never a number that lags the suite it describes) */
  coverage.suite = { tool: "tools/test_v27_postcore_scenarios.cjs", pass: pass, fail: fail,
    counted_through: "every scenario cell, the shared invariants and the coverage-map write assertion" };
  fs.writeFileSync(OUT_JSON, JSON.stringify(coverage, null, 1) + "\n");

  await browser.close();
  console.log("\n=== V27 SCENARIOS: " + pass + " PASSED, " + fail + " FAILED ===");
  console.log("    classification: " + JSON.stringify(counts));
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
