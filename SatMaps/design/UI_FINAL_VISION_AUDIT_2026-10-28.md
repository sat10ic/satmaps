# Final vision audit — binding instructions for the UI revamp

Date: 2026-10-28 · Author: Fable 5.1 (own eyes on the live app, build 19:00 IST 27-Oct, 1600×1000) · Status: BINDING for wave 1–3 · Attribution-ID: attr-satmaps-ui-final-vision-audit-20261028-001

Inputs: `design/screenshots/live_audit_2026-10-28/*.png` (11 captures I took from `localhost:5197`, errors.json = 0), the Opus draft `UI_ATTENTION_REVAMP_2026-10-28.md` (UAR), `PRESENCE_ENGINE_SPEC_2026-10-28.md` (PES), `DISCOVERY_PRIORITY_CONTRACT.md` (DPC), `daily_reasoning_2026-10-28/DECISION_ENGINE.md`.

---

## 0. Owner's two questions, answered

**Is the tool cluttered, dense, technical, info-overload — can it be regular-user friendly?** Yes to all four, with proof from my own captures (§1). The depth is right; the *representation* is wrong: everything is drawn at the same volume, the loudest marks are the least decision-relevant ones, and the same fact is drawn 2–4 times. A regular user can read it once the grammar in §2 is applied: one lit thing per screen, words-vs-normal instead of codes, and brightness = how unusual.

**Can ADR, rVol, reactor, coil, bases etc. *work* for edge detection, dynamically and assertively — not just be drawn?** Yes, and this is now a contract (§3): every metric becomes an *exception* against the stock's own history, exceptions stack into the Presence rank, the nightly hindcast measures which exceptions actually preceded moves, and the weights are re-fitted from that ledger — so the thresholds move with the market instead of sitting as typed constants. "Assertive" = one ranked list, one sentence per row, one call (watch / buy-stop / stand aside), with the hit-rate line beside it so the assertion is accountable.

Agreement with the other session's `DECISION_ENGINE.md` / DPC: yes on discovery-first, whole-universe calendar join, separate attention/readiness/capacity fields, and measuring utility prospectively. Disagreement: the LLM "research workspace" (its §2) is not wave 1–3 work. Presence + hindcast must run live for ≥ 20 sessions first; an LLM layer on top of an unmeasured ranker cannot be evaluated. Keep it as a later slice.

---

## 1. What I saw (Certain; file = `live_audit_2026-10-28/<name>.png`)

| Screen | What shouts | What matters but whispers | Verdict |
|---|---|---|---|
| COMMAND (`tab_command`) | 5 blue "▶ Buy now: reclaim bar" chips under a header that says **0 can be bought**; 5 blue plan rulers; 2 red LOSING STEAM; red Brake line; 3 regime visuals (tick strip, gauge "22", 3-day dumbbell) + last-40 spark | ACUTAAS +13.3% / GANDHAR in the bottom-right "news" card in small grey; "Quiet dip" ×5 identical in the footprint column (carries no information); 18 rows, 13 hidden behind "+13 more" | The eye lands on the contradiction, not the opportunity. Presence panel absent (expected). |
| TODAY (`tab_today`) | 3 red FADING tags on a +0.60% day; 6 tiny equal gauges; 5 KPI boxes; a **second full copy of the regime clock** in the right rail; "LEGACY (V1)" bar | top-6 themes table (good), breadth 16.6% here vs "22 in 100 uptrend" on COMMAND — two breadth numbers, same build | Duplicate clock = kill; KPI strip → one line; red for FADING only when the theme is on exit watch. |
| RADAR (`tab_radar`) | developer text "PROVISIONAL – untested; thresholds in cluster_radar.py constants block"; lifecycle board = 90 numeric cells | Theme-tells hero (4-dot rows + "take profits fast" sentence) is the best element in the tool; seismograph is good | Keep hero + seismograph; lifecycle board → group click; developer text → honesty line. |
| MARKET (`tab_market`) | the index chart area is **empty** (lines not drawn in the capture); 3 "LAB" fold bars | gauge 17-in-100, barcode lollipop, hero sentence — all good | Fix the empty chart (bug, Unverified cause: Plot not mounted in headless or data gap); keep the rest. |
| MAP (`tab_map`) | 6 KPI boxes (dupe of TODAY), 2 filter rows + 2 mode rows, 3 side panels, "READ ALL VALUES" bar; 1,592 px tall | treemap itself (good), "What changed this week" (good) | KPI strip → one line; Reactor mode → LAB; "industries rising" → drawer. |
| FLOW (`tab_flow`) | 593 dots, ~40 blue "prime coil" dots, labels overlapping (RAYMOND/THELEELA/WELSPUNLIV) | the right table "closest to a coil" with 4/4 gates — the only readable part | Lit dots only for coil3Adr ≤ 1.1 **and** an exception elsewhere (presence n ≥ 2); 14 "clear all 4 gates" vs ~40 blue dots is a visible contradiction. |
| SETUPS (`tab_setups`) | 4,490 px tall; "14 PASS 4/4 HARD GATES · 8 ON DESK · ACT NOW"; 5 full cards + 12 watch cards + 4 scatters + heatmap + 4 more charts | setup-type scorecard (§8, bottom): every type −1.0R median — the honest answer is at the very bottom | Worst screen. Scorecard becomes the hero; cards drawn only for types with a non-negative scorecard (today: none → "no setup type is paying; watch list only"). |
| EP (`tab_ep`) | 83 rows with coloured HOLDING / GAVE IT BACK tags; two columns of lists | waffle + "37 in 100 give it back" hero (good); "Did the next day confirm? 1 of 7" is a tiny link | Hero stays; lists → one list; confirm line into the hero. |
| IPO (`tab_ipo`) | "124 companies", "54 in 100", "67 of 124", "36 in 100" — four framings of one fact; card list AND table of the same names | jitter strip (good); "4 in the zone" table | One sentence, one list. |
| LAB (`tab_lab`) | ledger chart area empty; "strong stocks that dipped" plot empty; 56-row registry | registry table itself is the honesty layer and is fine here | Fix the two empty plots (same Unverified cause as MARKET). |
| Drawer ONEPOINT (`drawer_first_snipe`) | STALK stamp + "watch only, not a buy day" headline, and directly under it a blue "▶ Buy now: reclaim bar" chip; "AI ANALYSIS Pending" bar; 4 date stamps in the header | 3 PASS gates, plan line, hero chart with footprint-coloured volume + CONSTRUCTIVE 13/20 strip + RS line — this hero is right | Kill the Buy-now chip when status ≠ ACT; kill the AI bar while pending; one date stamp. |

Element counts (my hand count from the captures, ±3): COMMAND 31, TODAY 32, RADAR 24, MARKET 11, MAP 21, FLOW 9, SETUPS 44, EP 19, IPO 24, LAB 10, drawer above-chart 14. UAR's targets (24/18/17/9/14/9/10/14/17/10/12) are accepted.

Two live bugs found by the audit, outside the revamp: (B1) MARKET and LAB plots render empty in a headless 1600×1000 capture — check whether they also render empty in the owner's browser; (B2) COMMAND "22 in 100 uptrend" vs TODAY/MAP "16.6% above 50-day" on the same build — W5 item 5 made `regime.py` canonical, but the TODAY/MAP KPI still reads a different series. Both go to wave 1 as fixes.

---

## 2. Attention grammar — accepted from UAR §B with amendments

Accepted as written: three levels FLASH / CONTEXT / DRAWER; brightness = exception count; motion once on a new session only; honesty line on every tab; tokens from `web/src/theme/tokens.css` (not `rts_tokens.css`); copy generator `lib/attention.ts` with words-vs-normal; routing table UAR §B.2; representation upgrades C1–C7; kill lists UAR §D; waves UAR §E.

Amendments (mine, binding):
1. **Blue is for ACT only.** UAR's riskiest call (blue for both exception and buy) is rejected. FLASH uses ink-weight + the `--signal-tint` row wash + a 2 px ink left rule; cells are bold ink, never blue. Solid `--signal` + the word BUY appear only on an ACT row. Today that means almost no blue on COMMAND — correct, there is nothing to buy.
2. **Count is not brightness alone.** FLASH level = exception count weighted by the Presence weights (§3), so correlated flags (dvz / volumeZ / ret_adr) do not triple-count. Until the first weight fit exists (≥ 20 live sessions), use the PES §2.2 weights.
3. **No "Buy now" chip anywhere unless `status == ACT`.** `SnipeChips.tsx:11` and the drawer chip are the first wave-1 kills.
4. **One breadth number, one regime clock, one date stamp per screen.** Source: `regime.py` → `breadthPct` (W5 item 5). TODAY's right-rail clock and MAP/TODAY KPI strips are killed, not hidden.
5. **Presence panel** per PES §6 with UAR C2 (exception bar instead of score bar) — approved. Panel order on COMMAND: regime band (C7) → PRESENCE → leader pullbacks → other setups / groups / positions. The window list (`windowRows`, results in 1–3 sessions) is a muted sub-row inside Presence, never a separate card; the in-play card is merged (UAR A).
6. **SETUPS inverts:** scorecard hero first ("which setup types are paying: none this month"), cards only for types with scorecard ≥ 0, everything else behind one "all setups" door. This is the single biggest clutter cut (44 → ≤ 12 elements).
7. **Nothing is hidden by collapsing tabs.** Depth moves to hover/drawer/LAB; every number stays reachable in ≤ 2 clicks; the honesty line says where.

---

## 3. Dynamic signal contract — how the metrics do work (binding for presence.py v2 and the UI)

| Rule | Meaning |
|---|---|
| D1 Own-normal | Every metric on COMMAND/TODAY is expressed as a z-score or percentile **against the stock's (or theme's) own trailing 60–250 sessions**, never as a raw value or a universe percentile. ADR → `adr/adr250`; rVol → `volumeZ`; coil → `coil3Adr` vs own 250-day distribution; reactor → its A/D direction only (value gates nothing, Certain); bases → `coil3Adr` + `pullbackVdu` + `nr7`. |
| D2 Exception flag | A metric is *on* only when its own-normal reading crosses its threshold. Off = not drawn (CONTEXT ink only on hover). |
| D3 Stack, don't gate | Exceptions add to the Presence score (PES §2.2); none of them is a hard gate except the anti-operator rejects. The leader-pullback lane keeps its own gates — it is one lane, not the tool. |
| D4 Learn the weights | Nightly hindcast (Job C) records, per exception, P(≥ 1.75 ADR move next 1/3 sessions) vs base. Every 20 sessions `presence.py` re-fits weights = shrunk lift per exception, per regime (EB shrinkage, cells per PES §4.3). Thresholds are re-fitted the same way (quantile that maximises lift at ≥ 100 samples). Both written to `design/data/presence_weights.json` with the fit date; the panel shows "weights fitted <date> on <n> sessions". No fit before 20 sessions → PES defaults, labelled. |
| D5 Decay | A cell whose rolling-12m lift turns ≤ 0 is auto-demoted: its exceptions stop lighting, and the panel says so. The lp_post_flush lesson applied to every metric. |
| D6 Assert | Each Presence row carries one of three calls: `WATCH` (presence, no fillable plan), `BUY-STOP <px> / STOP <px>` (fillable plan exists; still UNTESTED → size 0 until the registry can_act), `STAND ASIDE` (DISTRIBUTION / capacity / event veto) — with the reason in plain words. Never a bare score. |
| D7 Accountable | The panel header always shows yesterday's hit / miss / false counts and the fitted-weights date. A metric that never earns lift in 60 sessions is removed from the stack and goes to LAB with its ledger. |

What this changes for the named metrics: ADR becomes a *normaliser and a sizing input*, never a gate (ADRMAX ≥ 6 gate goes to label-only, UAR B.2); rVol/volumeZ and delivery are the heaviest stack members; coil/tightness is an exception that *multiplies* presence (compression + delivery = BUILDING tier) rather than a FLOW-only picture; reactor keeps its ▲/▼ as a chart glyph; "bases" are read through coil + VDU + persistence instead of a base-type taxonomy.

---

## 4. Order of work (replaces UAR §E where different)

| Wave | Scope | Owner | Done-test (screenshot vs ASCII, by me) |
|---|---|---|---|
| **1** (now) | COMMAND: C7 regime band, PRESENCE panel (PES §6 + C2 + window sub-row + hindcast line), snipe rows with C4, in-play merge, kills (Buy-now chips, legacy line, captions, second exit list, gauge → MARKET); `lib/attention.ts` + tests; bug B2 (one breadth); drawer kills (AI bar, Buy-now chip, 3 of 4 date stamps) | Sonnet (UI), Haiku (token/css plumbing) | COMMAND at 1600×1000 matches PES §6 + UAR B.5 element for element, no page scroll; `[data-att="3"]` ≤ 5 rows; zero blue outside ACT rows; replay 26-Oct shows ACUTAAS + HILINFRA lit; dark mode captured |
| **2** | SETUPS inversion; TODAY (kill clock copy, KPI → line, C3 on themes); RADAR (honesty line, board → drawer); MAP (KPI → line, Reactor → LAB); drawer C1 + C5; bug B1 | Sonnet | each screen ≤ its UAR §D count; one breadth number across all tabs (grep + screenshot) |
| **3** | FLOW lit rule + count fix; EP one list + confirm line; IPO one sentence/one list; MARKET/LAB honesty lines; `presence.py` v2 weight fit (D4) once ≥ 20 sessions exist | Sonnet | screenshots per screen; `presence_weights.json` present with fit date |

Each wave: Opus reviews the diff before I accept; I take the screenshots myself; counts and contradictions are checked against this file, not against the coder's report.

---

## 5. Risks

- D4 weight fitting needs ≥ 20 live sessions; until then the stack is PES defaults and the panel must say so. Owner may see "weights: default" for a month.
- Rejecting blue-for-exception means FLASH is ink-weight only; on dark mode the wash must be tested (UAR risk 1 moved, not removed).
- SETUPS inversion will show "no setup type is paying" on most days in this regime — that is the honest state, not a bug.
- B1/B2 are Unverified as to cause; wave 1 must diagnose before fixing.
