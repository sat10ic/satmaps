# V27 — post-core honest-state scenario bank (D1–D35): coverage report

Attribution-ID: attr-satmaps-v27-20260920-190
Wave: V27 (build-graph slice) · status: DONE · verification: verified
Bank: `design/DESIGN_GAME_MECHANICS_2026-09-19.md` §10 (35 rows: D1–D9 Discovery, E1–E10 Entry,
X1–X6 Exit, M1–M6 Trade management, N1–N4 The whole night)
Contract: `design/V00E_HONEST_STATE_CONTRACT_2026-09-19.md`
Suite: `tools/test_v27_postcore_scenarios.cjs` (new, playwright, RED-first) — **137 PASSED, 0 FAILED**
Map: `design/data/v27_scenario_coverage.json` (35 rows, written by the suite itself)

## 1. What was asked and what was done

Expand the honest-state work past the release matrix: classify every one of the 35 §10 bank rows as
COVERED-ELSEWHERE / ASSERTED-NEW / ABSENT, assert the classification against the real product, fix
only what the product already holds the data for, and record every unbuildable row as a named
absence with the bank's own proposal — never faked, never silently skipped.

Classification counts: **COVERED-ELSEWHERE 6 · ASSERTED-NEW 8 · ABSENT 21**.

Method (declared in the suite header and in the map):

* **COVERED-ELSEWHERE** — an existing check in `test_v26_honest_state_matrix.cjs` /
  `test_v23_release_closure.cjs` / `test_v19_gates.cjs` / `test_v25_live_monitor.cjs` already asserts
  the scenario's state. The suite asserts that check EXISTS (regex against the suite source) and
  re-asserts the same state on the live product.
* **ASSERTED-NEW** — the product holds and surfaces the scenario's facts; asserted here against the
  real frozen tape and the real stores. Any half of the bank's treatment that is not built is named
  in the row's `gap`.
* **ABSENT** — the product cannot exercise the scenario today. The absence ITSELF is asserted (the
  missing field / the missing renderer / the never-assigned state is measured) and the row carries
  the exact gap plus the bank's own proposal quoted.

## 2. RED-first record (raw first run, before any product change)

`node tools/test_v27_postcore_scenarios.cjs < /dev/null` on the untouched desk: **10 red of 137**.

* **Product gaps — the two rows this slice fixed**
  * `cell[D3] ×3` — the young honest state rendered as a bare word (`AVAILABLE · young`); no session
    count on the roster chip, and the dossier card carried no young badge at all (the state lived in
    the CSS class + aria text only).
  * `cell[D8] ×3` — no per-symbol answer to "why isn't this name in tonight's hand" for the name the
    reader opened; the Dispatch's rejected block named reasons for *its* list, never for the pinned
    subject.
* **Suite-side harness defects that same run exposed in the suite's own cells** (fixed in the suite,
  not in the product): `cell[E3]` read a roster row for a name that was not on the hand;
  `cell[E6] ×2` read the liquidity evidence from the wrong container and at the wrong turn;
  `cell[N1]` expected Live Monitor's empty state while earlier cells had plans locked.

After the two product fixes and the harness fixes: **137 PASSED, 0 FAILED**.

## 3. Product fixes (minimal, documented, in files this slice owns)

Both fixes are text-only additions to `design/prototype/rts_game.js`; **no CSS, no module, no
`.css` colour or size change**, so the style/contrast/type-floor gates are untouched by construction.

1. **V27 D3 — the young badge carries its own basis.** The roster chip now reads
   `AVAILABLE · young · 103/200 sessions` and the dossier card gains a separate tag
   `YOUNG · 103/200 sessions` (`data-component="honest-badge"`, `data-honest-state="young"`,
   `data-basis=…`). The count is the state's own definition (stored sessions against the 200 the
   200DMA verdict needs), so the badge is never a bare word. It is **not** merged into a verdict: the
   row keeps its own opportunity axis (`data-verdict`) and eligibility axis (`data-eligibility`), and
   `hist_sessions` stays a T2 fact (the frozen T0 fact set is unchanged and re-asserted).
2. **V27 D8 — "why isn't this in the shortlist?" answered for the name you opened.** A new
   `handGateOf(u)` reads only facts the payload already holds (roster membership, `base_depth_pct`,
   the `insufficient` / `ineligible` flags, the coiled step of the cohort trail) plus the declared
   roster rule, and the dossier renders one line: `IN TONIGHT'S HAND` / `FILTERED OUT` with the exact
   reason (`base depth 32.4% is deeper than the 30% readiness line`) / `NOT SELECTED` (passes the
   readiness line, not among the top 3 the rule selected) / `NOT EVALUATED` when the input is
   missing. It recomputes no rank, invents no reason, adds no focusable element (the dossier's frozen
   focus order is unchanged) and sits outside every disclosure tier slot. Its reason strings agree
   with the Dispatch's rejected block for the same name (asserted).

## 4. The 35 rows

| id | status | evidence / gap |
|---|---|---|
| D1 | ABSENT | gap: the payload's territories carry no concentration / dispersion / contribution field (keys measured on the live payload) and no member-return dispersion metric exists anywhere in the desk, so the share of the median carried by the top names cannot be computed, let alone rendered. \|\| proposal: Theme header shows `led by 2 of 18`; the other members render faded |
| D2 | ABSENT | gap: the stock's within-industry rank is rendered (dossier: `RS63 percentile 97.1 within Auto Components (rank 3 of 110)`; dispatch: `industry rank 3 of 133`) and the theme median is rendered on the theme surface, but no industry-strength rank or quartile is computed and no divergence tag exists, so the CONFLICT the bank names is never stated. The bank's own data column says `have`… \|\| proposal: Neutral tag `leader in weak group`, with the industry's rank beside it; no colour judgement |
| D3 | ASSERTED-NEW | evidence: young bases: VELJAN 103/200 sessions; roster chip: AVAILABLE · young · 103/200 sessions dataState AVAILABLE — source as-of 2026-09-18. honest-state young.; dossier tag: YOUNG · 103/200 sessions \|\| gap: the badge form the bank proposes carries the session count (`young: 165/200 sessions`); the count was not rendered before this slice (only the state word), and it is added here. |
| D4 | ASSERTED-NEW | evidence: null fixture: dataState MISSING, withheld inputs named (rvol20, adtv_cr, adr20); stale fixture: 2026-09-10 (5 turns old) \|\| gap: the aggregate count form the bank proposes (`2 of 9 inputs missing`) is not built: the desk names each withheld input with its reason and states the stale as-of age, but never counts them against a declared denominator. |
| D5 | ABSENT | gap: no correlation field exists on any unit (measured), no co-movement is computed anywhere in the desk (no `moves with` renderer exists), and the compare rail shows the same five stored fields side by side without computing any shared risk. The bank's own data column already declares this: `partial (correlation not computed)`. \|\| proposal: Pair marker `moves with X`; the second card shows `adds to existing theme exposure` |
| D6 | ABSENT | gap: no setupAge / stage-history field exists (measured: no `setupAge`, `setup_age` or `stage` key on any unit) and no surface counts sessions since a watch. The watch record carries a turn stamp (state.watched + the journal), so the age is derivable, but nothing renders it and nothing proposes retiring the name. \|\| proposal: Age counter `28 sessions, no trigger`; after N sessions, suggests retiring it with one click |
| D7 | ABSENT | gap: no theme state-change detection and no dated marker exist (no `weakened` renderer in the shipped sources). The per-turn medians ARE real and DO move (measured: auto-components 87.23 pp at turn 1 -> 71.29 pp at turn 13, and the theme order changes between the last two turns), so the data is held; the state statement and its date are not. \|\| proposal: Every card in that theme carries `theme weakened since <date>` |
| D8 | ASSERTED-NEW | evidence: filtered: FILTERED OUT. TBZ is not in tonight’s hand: base depth 32.4% is deeper than the 30% readiness line. \| selected: IN TONIGHT’S HAND. BAFNAPH was selected by the declared rule: prototype rule: top 3 coiled \| not-selected: NOT SELECTED. WELENT passes the readiness line (base depth 15.5% <= 30%) but the declared \|\| gap: the Dispatch already names every rejected symbol with its rule reason, but there was no per-symbol answer for the name you are actually looking at; the pinned subject's dossier now states in tonight's hand / filtered ou… |
| D9 | ABSENT | gap: no last-bar contribution metric exists: nothing re-evaluates a screen with the latest bar removed, and no `signal depends on today` flag exists. The per-session replay store holds every input the check would need, but the check itself is not built. \|\| proposal: `signal depends on today` flag when removing the last bar drops it out of the screen |
| E1 | COVERED-ELSEWHERE | covers: tools/test_v26_honest_state_matrix.cjs row `gap_through` (executionState NO_FILL, modelStatus RAN_AWAY, evidence MODELED, extraToken `no chase`, asserted on all five working surfaces) + the ladder branch asserted in the [NA-2] section of that suite \|\| gap: the bank's `stays visible for 3 sessions` window is not modelled (a resolved plan keeps its outcome; no session counter exists). |
| E2 | ASSERTED-NEW | evidence: frozen trigger-day rVol 0.55x (BAFNAPH); no delivery/vwap field exists \|\| gap: the payload carries no delivery or VWAP field (measured on all 32 units), so the `delivery weak` half of the bank's marker cannot be built; the desk also refuses to judge conviction, so only the frozen volume itself is … |
| E3 | ASSERTED-NEW | evidence: CALSOFT locked at turn 2 fills at the open 43.09 (pivot 43), fillType GAP_OPEN, evidence MODELED \|\| gap: the ladder already fills a gap-open at the OPEN price on the real frozen bar, but no surface says so in words and no R is recalculated at the open: the fill price sits in the plan outcome, not in a sentence. |
| E4 | COVERED-ELSEWHERE | covers: tools/test_v26_honest_state_matrix.cjs row `locked_market` (real frozen tape, BAFNAPH: LOCKED_MARKET -> executionState LOCKED_MARKET, evidence MODELED, extraToken `no fill possible`, five surfaces) — distinct from NO_FILL / not-triggered by construction \|\| gap: the bank's own data column already says `partial (band inferred, not looked up)`: the ladder detects high === low >= trigger, it never looks up a circuit band. |
| E5 | ABSENT | gap: the earnings store holds only past filings: 25 of the 32 cohort names have a filing record and 0 carry a forward date (isUpcoming false for every cohort row, measured from design/data/ep_earnings.jsonl), and the events board renders the filing day and the reacting session only. No `results expected in ~N sessions` line and no `results date unknown` state exist. \|\| proposal: `results expected in ~N sessions` on the card when known; `results date unknown` when not |
| E6 | ASSERTED-NEW | evidence: sizing withheld (`no target: sizing needs an approved risk policy (no approved risk policy)`); thin-turnover line present; no `N sh` anywhere \|\| gap: the capped-size line cannot be built: sizing is withheld by contract (V91 PARKED), so the desk states the liquidity fact and prints no size at all — which is why an untradeable size can never be printed as tradeable. |
| E7 | ASSERTED-NEW | evidence: above-pivot sessions in window: CALSOFT@2026-09-03 \|\| gap: reachable exactly once on the frozen tape (CALSOFT, session 2026-09-03, close 43.13 above the stored pivot 43.00). The desk renders the price and the stored pivot beside each other, but the bank's sentence is not built;… |
| E8 | ABSENT | gap: the desk renders ONE regime for the whole tape (the final session's `D.regime`), not a per-session regime: measured at turn 1 (session 2026-09-01) the desk already states BEAR / deterioration while the payload's own regime_series says CHOP / CHOP_BALANCED for that session. Nothing compares a trigger session against a regime flip, the plan outcome carries no regime field, and n… \|\| proposal: Card shows both facts side by side, `triggered · regime turned BEAR today`, with no verdict |
| E9 | ASSERTED-NEW | evidence: TFCILTD 0.06% miss (`high 147.3 < trigger 147.39`); STOPPED_BEFORE_TRIGGER: low undercut stop before trigger touched \|\| gap: the resolved outcome states the high and the trigger (so the miss is readable) and the base-broken case is its own ladder state, but the bank's re-arm / drop prompt is not built. |
| E10 | ABSENT | gap: no lot-size field exists anywhere in the payload (measured across all 32 units: no lot / fno / expiry / delivery / vwap / correlation key) and no lot-budget rendering exists; the risk budget itself is withheld by contract (V91 PARKED), so there is nothing to compare a lot against. The bank's own data column agrees: `missing (no lot size in payload)`. \|\| proposal: `1 lot = ₹1.2L, exceeds risk budget: not tradeable at this size` |
| X1 | COVERED-ELSEWHERE | covers: tools/test_v26_honest_state_matrix.cjs row `same_bar_ambiguity` (FILL_UNKNOWN, evidence MODELED, NO fill price attached, extraToken `unknowable`, five surfaces) — the ladder's own note names this row `(X1)` verbatim \|\| gap: the honest ambiguity is covered; the bank's exact wording (`low breached stop; with daily data, fill unknown`) is one phrasing of the same branch, and the ladder reaches it only when trigger and stop breach in ONE bar. |
| X2 | ABSENT | gap: the ladder resolves a predeclared plan ONCE from the first frozen session after the lock and never re-reads it (`if (p.replayOutcome) return;` in modules/desk_gameplay.js), so a filled plan is never evaluated against later sessions; there is no gap-below-stop branch and the position-stance evaluator returns UNAVAILABLE (V91/V96 PARKED). Measured: the recorded outcome's turn st… \|\| proposal: `gapped through stop: exit at open, −1.6R, not −1R`; the extra loss is shown as a separate segment |
| X3 | ABSENT | gap: no target level exists: the card renders `target —` with the reason `no target: sizing needs an approved risk policy`, and a plan record stores no rule (measured keys: symbol, planType, trigger, stop, turn, session, stopDistPct, riskNorm, adr, gapExposure, status, health). No trim / trail instruction is rendered for a resolved plan. \|\| proposal: `target 1 reached: plan says trim ⅓, trail rest`, taken from the plan chosen at entry |
| X4 | ABSENT | gap: no sessions-held / R-progress counter exists: a resolved plan keeps its outcome but nothing counts holding sessions or R, and the TIME STOP slot on the ENTRY/EXIT sheet renders `— UNAVAILABLE` (no rule is stored). The parked stance evaluator would carry it and returns UNAVAILABLE today. \|\| proposal: Counter `12 sessions, +0.2R`; `time-stop rule reached` if the plan has one |
| X5 | ABSENT | gap: no trailing reference is stored in a plan (measured plan keys: no trail, no ema10, no target) and no giveback-in-R rendering exists; the only giveback code in the desk sits inside the parked discipline scorecard, which returns UNAVAILABLE (V91/V96 PARKED). \|\| proposal: `trail is 2.3R below price: potential giveback 2.3R`, shown before the giveback happens |
| X6 | ABSENT | gap: no lower-circuit / lock-day series exists (the frozen OHLC bars carry only t, o, h, l, c, v) and the exit-blocked state is never assigned: `exitblocked` has a defined look in rts_app.css (`.hs-exitblocked`) and is declared in the honest-state inventory, but honestStateOf() can only ever return locked / stale / young / null / none. The bank's own data column says `partial`. \|\| proposal: `locked down: exit blocked N sessions`, recorded as a market event, not a user error |
| M1 | ABSENT | gap: no surveillance series by date exists (no surveillance / stage field on any unit, measured) and no `T2T` / `ASM` string exists in the shipped sources. The only surveillance state is a DECLARED fixture (unsafe_candidate -> GSM) that never carries a date and is never a mid-trade series change; there is no chart marker for a rule change. \|\| proposal: Event marker on the chart `moved to T2T on <date>` plus a plain note of what changed |
| M2 | ABSENT | gap: both series are held (per-turn theme medians and the frozen per-session closes) but no surface renders them together: no stock-vs-theme line exists, and the compare rail shows the same five stored fields per name without any theme-return column. \|\| proposal: Side-by-side mini line, stock vs its theme since entry; no alarm colour |
| M3 | ABSENT | gap: the frozen observation store cannot detect it: every OHLC bar carries only t, o, h, l, c, v (measured) — no previous close and no corporate-action field — so the bank's own detector (`PREV_CLOSE ≠ prior CLOSE`) has no input, and no level restatement exists. (The word `bonus` occurs once in the shipped sources, inside a GURU FILE vault tip, never as a corporate action.) \|\| proposal: Levels restated with `adjusted for 1:2 bonus on <date>`; the original shown struck through |
| M4 | ABSENT | gap: the V17 chart-event detector models BREAKOUT and FAILED_POKE only (the marker class is chosen by `ev.type === 'BREAKOUT' ? … : 'marker-failed-poke'`, and tools/test_v17_chart_events.cjs asserts those two); no undercut-and-recovered event or state exists. The ladder's only undercut note is about the STOP for an untriggered plan, not about the pivot. \|\| proposal: `undercut and recovered: stop not hit`, shown calmly on the chart |
| M5 | ABSENT | gap: no `fno` flag exists on any unit (measured) and no expiry calendar is wired. The only `EXPIRY` in the product is the ENTRY sheet's plan expiry (`next session`, DECLARED), which is the plan's own lifetime, not an F&O expiry week. The bank's own data column says `partial (calendar not wired)`. \|\| proposal: `expiry week` band shaded on the chart |
| M6 | ABSENT | gap: same store gap as E5: past filings only, 0 forward dates for the cohort, and nothing renders a countdown or the plan's rule for results day. The events board can show that a filing already happened (day0 + reacting session); it cannot warn that one is coming. \|\| proposal: `results in 2 sessions: decide before`, with the plan's rule if one exists |
| N1 | COVERED-ELSEWHERE | covers: tools/test_v23_release_closure.cjs row `empty` (fixture no_trade -> ZERO OPPORTUNITIES on eod/weekend/risk/replay + Live Monitor's own `no predeclared ACT plans are locked` empty state), backed by the desk's five-way no-trade classifier \|\| gap: the bank's `plus the closest near-misses and why they failed` is rendered (the Dispatch's rejected block names the symbols and the rule they failed) but is not asserted by an existing check. |
| N2 | COVERED-ELSEWHERE | covers: tools/test_v26_honest_state_matrix.cjs row `build_degraded` (dataState BUILD_DEGRADED on five surfaces with words) + tools/test_v23_release_closure.cjs row `build_degraded`; the banner states `Integrity checksum failed. Execution models suspended.` \|\| gap: the bank's per-field `affected fields show —` is carried by the dataState treatment rather than by a per-field banner; the warnings-to-stderr half is build-pipeline work. |
| N3 | COVERED-ELSEWHERE | covers: tools/test_v26_honest_state_matrix.cjs rows `wrong_session` and `duplicate_session` (dataState on five surfaces with words) + tools/test_v23_release_closure.cjs rows of the same name \|\| gap: the bank's `a mismatch blocks the night` is NOT implemented: measured under the wrong_session fixture the roster still holds its 3 rows and only the banner + dataState change, so the night is warned about, not blocked. |
| N4 | ABSENT | gap: no snapshot diff exists: the cohort trail states tonight's funnel (stored -> cohort -> families -> coiled -> roster) and no surface compares it with the previous session, and no `since yesterday` line exists anywhere in the shipped sources. The per-session replay store holds everything a diff would need. \|\| proposal: `since yesterday: 3 new setups, 2 triggered, 1 ran away, theme X weakened` as the first line of the night |

## 5. Named absences (21 ABSENT rows, grouped)

* **No field in the payload at all**: D1 (`concentration`), D2 (`divergent` / industry-strength rank),
  D5 (`correlation`), D6 (`setupAge`), E10 (lot size), M5 (`fno` flag + expiry calendar) — measured
  across all 32 units and 8 territories.
* **No forward data in the store**: E5, M6 (earnings store holds 26 cohort filing rows, 0 forward
  dates), M3 (OHLC bars carry only `t,o,h,l,c,v` — no previous close, so a split/bonus is not
  detectable).
* **No renderer / no state exists**: D7 (dated theme weakening), D9 (last-bar contribution), E8
  (trigger-vs-regime-flip), M1 (dated surveillance change), M2 (stock-vs-theme line), M4 (undercut
  and recovered — the V17 chart detector models BREAKOUT / FAILED_POKE only), N4 (snapshot diff).
* **Behind the parked personal-position boundary (V91/V96 PARKED, off by default)**: X2, X3, X4, X5,
  X6 (exit and holding mechanics), and the size-dependent half of E6 / E10 — the desk deliberately
  models no holding, no R accounting and no exit mechanics. `hs-exitblocked` even has a defined look
  in `rts_app.css` and sits in the honest-state inventory, but `honestStateOf()` can never return it
  (measured); that gap is recorded, not papered over.

Each of the 21 carries the exact gap and the bank's own proposal in
`design/data/v27_scenario_coverage.json`.

## 6. Gates (all foreground, plain, one command per line)

| gate | command | result |
|---|---|---|
| V27 (new) | `node tools/test_v27_postcore_scenarios.cjs < /dev/null` | **137 PASSED, 0 FAILED** (exit 0) |
| V26 | `node tools/test_v26_honest_state_matrix.cjs < /dev/null` | **370 PASSED, 0 FAILED** (exit 0) |
| V23 closure | `node tools/test_v23_release_closure.cjs < /dev/null` | **183 PASSED, 1 FAILED** — see §7 (the one red is a graph-state assertion, not a product check) |
| V19 | `node tools/test_v19_gates.cjs < /dev/null` | **47 PASSED, 0 FAILED** (exit 0) |
| V18 | `node tools/test_v18_rmv_activity.cjs < /dev/null` | **55 PASSED, 0 FAILED** (exit 0) |
| guru | `node tools/test_guru_file.cjs < /dev/null` | **74 PASSED, 0 FAILED** (exit 0) |
| events | `node tools/test_events_board.cjs < /dev/null` | **52 PASSED, 0 FAILED** (exit 0) |
| metric_cards | `node tools/test_metric_cards.cjs < /dev/null` | **44 PASSED, 0 FAILED** (exit 0) |
| v20 | `node tools/test_v20_unify_disclosure.cjs < /dev/null` | **141 PASSED, 0 FAILED** (exit 0) |
| v25 | `node tools/test_v25_live_monitor.cjs < /dev/null` | **60 PASSED, 0 FAILED** (exit 0) |
| p0 | `node tools/test_p0_feedin.cjs < /dev/null` | **68 PASSED, 0 FAILED** (exit 0) |
| gameplay | `node tools/test_gameplay_mechanics.cjs < /dev/null` | **ALL 13 GAMEPLAY TESTS PASSED CLEANLY** (exit 0) |
| v17 | `node tools/test_v17_chart_events.cjs < /dev/null` | **28 PASSED, 0 FAILED** (exit 0) |
| rts_events | `.venv-orderflow/Scripts/python.exe tools/test_rts_events.py < /dev/null` | **RTS EVENTS E1: 107 PASSED, 0 FAILED** (exit 0) |
| lint | `node tools/lint_desk.cjs < /dev/null` | **lint pass: true \| violations: 0** (exit 0) |
| build | `node tools/build_desk.cjs --twice < /dev/null` | **1,496,408 B, sha 11ee645911848973…, second build byte-identical, smoke 0 network / 0 pageErrors** (exit 0) |
| capture | `node tools/capture_pixel_desk.cjs < /dev/null` | **{"errs":[],"ready":true}** (exit 0) |
| verify_rts_game | `node tools/verify_rts_game.cjs < /dev/null` | **checks: 189, failed: 1 — FAILED: a11y.size_budget** (exit 1) |

The rebuilt artifact keeps the closure's own consistency checks green: artifact ↔ build manifest sha
match, all 20 inlined assets match their pinned sha/byte count, offline parity **drift none**, the
artifact carries the same frozen V00E vocabulary, 0 order-action nodes, 0 external references,
payload 1134 KB ≤ the amended 1300 KB, first paint 172 ms, input latency p95 52 ms.

## 7. The one red in the V23 closure (reported honestly, not amended)

```
[FAIL] cutover V22 is still NOT DONE while V23 is DONE (the gate holds: no cutover before the release closure is evidenced)
```

The check is `ok(v22.status !== "DONE", …)` inside `graphGating()` in
`tools/test_v23_release_closure.cjs` (line ~478). It reads ONLY `design/build_graph_v2.json`
(`g.nodes` → `V22.status`), a file this slice does not own and never wrote. The graph file was last
written **2026-09-21 00:34:32** — the parent's V22 cutover node flip — while this slice's first write
to any file is **00:59:39** (`rts_game.js`). The assertion therefore went red before this slice began:
the historical ordering gate ("V22 blocked until V23 is DONE") cannot hold once the parent marks V22
DONE. Every other closure assertion — including all four that touch the rebuilt artifact — passes
(183/1). Amending either the graph node (parent-owned) or the closure suite (explicitly not owned by
this slice) was not done.

## 8. Carried red: verify_rts_game

`node tools/verify_rts_game.cjs < /dev/null` → **checks: 189, failed: 1**, exit 1, and it **ran to
completion** (no abort, no harness error). The FAIL-set is exactly the one carried, owner-gated red:

```
[FAIL] a11y.size_budget :: {"share_below_13":0.976,"share_16_plus":0.024,"distinct":5,"min_px":8,"total_text_nodes":1599,"hist":{"8":1490,"10":6,"12":64,"16":37,"24":2}}
```

unchanged in kind from the V22 cutover record (97.6% of rendered text below 13px against the
owner-declared 0.85 cap). The product fixes in §3 add text at inherited sizes and did **not** turn it
green and did **not** add a second red. The SIZE-BUDGET declaration lives in `rts_tokens.css`, which
this slice does not own; nothing was trimmed or amended.

## 9. Observations (honest notes, not fixed here — outside the §10 bank)

* **One regime for the whole tape.** The desk renders `D.regime` (the final session's regime) at every
  turn: at turn 1 (2026-09-01) it states `BEAR · deterioration` while the payload's own `regime_series`
  says `CHOP / CHOP_BALANCED` for that session. The per-session series is carried but no surface reads
  it. This is what makes E8 unbuildable today; it is also a correctness question of its own, and it is
  outside this slice's ownership.
* **`to pivot %` is the frozen-session distance, `PX` is the turn's price.** At turn 3 CALSOFT shows
  `PX 43.13`, `PIVOT 43.00` and `TO PIVOT +9.72%` (the final-session distance) — the pair is readable
  but the percentage is not recomputed per turn. Noted while asserting E7; not changed here.

## 10. Files

* `tools/test_v27_postcore_scenarios.cjs` (new) — 35 scenario cells + shared invariants +
  no-weakening guard; writes the coverage map.
* `design/data/v27_scenario_coverage.json` (new) — bank id → status → evidence / gap / proposal.
* `design/REPORT_V27_SCENARIOS_20260920.md` (new) — this report.
* `design/prototype/rts_game.js` — the two documented V27 fixes (§3).
* `design/build/desk.html` + `design/build/manifest.json` — rebuilt by `tools/build_desk.cjs --twice`
  (1,496,408 B, sha 11ee645911848973…).
* `design/MODEL_WORK_LOG.jsonl` — one line, attr-satmaps-v27-20260920-190.

Not touched (owned elsewhere): `tools/verify_rts_game.cjs`, the V26/V23/V19/V18/V25/events/metric_cards/
p0/gameplay/v17/guru suites, the python builders, `rts_metrics.js` / `rts_guru.js` / `guru_tips.json`,
`design/release/*`, `rts_tokens.css`, and every build-graph node (the parent marks those).
