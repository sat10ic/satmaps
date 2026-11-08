# Presence Engine — spec (no code yet)

Date: 2026-10-28 · Author: Fable 5.1 (orchestrator) · Status: DRAFT for owner approval
Attribution-ID: attr-satmaps-presence-spec-20261028-001, attr-satmaps-presence-v2-ege-w3-20261101-001

Companion: `PHASE_D_EDGE_PROVING_LOG.md`, `QUANT_EDGE_UPGRADE_SPEC.md` (Part 2 silent accumulation, Part 4 top movers), `HANDOFF_EDGE_PROVING_2026-10-26.md`, `web/tools/footprint.py`, `web/tools/top_movers_audit.py`, `web/tools/in_play.py`.

---

## 0. Goal, in one line

Every night, rank the whole liquid universe by **yesterday's smart-money signature** (delivery, ticket size, late-session lift, close position, persistence, catalyst window) and put the top of that list on COMMAND as a lane of its own — independent of chart shape — with a nightly scorer that says, per cell, whether that signature actually led anywhere.

**DONE test:** on a replay of 2026-10-26 the Presence list contains ACUTAAS and HILINFRA in its top tier with a plain-English reason, and the 27-Oct hindcast scores them `PRESENCE_HIT`. On every later session the hindcast bucket `PRESENCE_HIT / PRESENCE_MISS / PRESENCE_FALSE` is reported next to the existing buckets.

### 0.1 Why (27-Oct-2026 evidence, verified)

| Stock | T-1 (26-Oct) signature in our own data | Where it was in the tool | 27-Oct |
|---|---|---|---|
| ACUTAAS | ACCUMULATION, dvz 3.40, tz 1.31, svz 2.63, close 93% of range, +6.7%, pocket pivot, RS21 97, results board meeting **known since 22-Oct** | no list | +13.3% |
| HILINFRA | dvz 3.69, tz 2.01, svz 3.42, +12.9% on delivery; previous two days ABSORPTION → ACCUMULATION | no list, and footprint said **QUIET** (ls −0.24 failed `ls >= 0`) | +17.3% |
| ONESOURCE | results meeting known since 21-Oct, +4.7% close 91% of range, footprint QUIET | no list; became EP in `ep.json` only after the close | +13.8% |
| ATHERENERG | day-1 results burst +14%, ACCUMULATION | `archetypes` as **dEP STALKING** ("wait for a flag") | +6.3%, no flag |

Root cause (Certain): `snipes.py` ranks leader-pullback shapes, `archetypes.py` ranks event/structure shapes, `in_play.py` ranks catalysts and treats results-ahead as "a flag, NOT in play" (`in_play.py:4`). No engine ranks by the footprint itself. The footprint is decoration on every screen.

---

## 1. What the data already says (base rates, Certain)

Source: `web/public/data/footprint/*.json` strips, 1,536 stocks, **2026-07-31 → 2026-10-26 only** (60 sessions; the strip is that short — see §5.4). Next-session close-to-close return.

| T-1 tell | n | mean next % | P(next ≥ +4%) | P(next ≤ −3%) |
|---|---:|---:|---:|---:|
| all stock-days | 83,643 | −0.10 | **5.4%** | 8.7% |
| class = ACCUMULATION | 4,630 | −0.03 | 10.5% | 13.7% |
| dvz ≥ 2 & DCR ≥ 0.7 | 1,423 | +0.18 | 14.8% | 16.9% |
| dvz ≥ 3 & tz ≥ 1 & DCR ≥ 0.7 | 371 | +0.41 | 17.5% | 21.8% |
| dvz ≥ 2 & DCR ≥ 0.7 & ret ≥ 3 (ACUTAAS/HILINFRA shape) | 918 | +0.31 | 16.1% | 17.5% |
| dvz ≥ 2 & DCR ≥ 0.7 & 0 ≤ ret < 3 ("quiet accumulation") | 158 | −0.26 | **6.3%** | 10.1% |
| LS ≥ 1.0 & dvz ≥ 1 (late lift on delivery) | 177 | **+0.84** | **26.0%** | 23.2% |
| ret ≥ 4 any (chase control) | 4,349 | +0.12 | 13.2% | 15.2% |
| ret ≥ 4 & dvz < 0 (big day, no delivery) | 371 | +0.48 | 17.5% | 8.9% |

Three-session forward (same data): the delivery tells lift P(≥ +4% in 3 sessions) from 11.5% to 23–26%, and lift P(≤ −3%) from 23.5% to 30–38%. Results-day move given T-1 ACCUMULATION (n 84): P(≥ +4%) 20.2% vs 15.8% base, P(≤ −3%) 35.7% vs 32.9%.

What this means, plainly:
1. The signature **is** informative: 2–5× the base rate of a +4% next day. The 27-Oct names were not luck.
2. It is a **volatility tell more than a direction tell** — the downside tail grows too. A Presence list is a candidate generator with a tilt, not a "predict with confidence" oracle. Confidence has to come from stacking (§2.3) and from the forward ledger (§4), cell by cell.
3. "Silent/quiet accumulation" (delivery without a price move) is *worse* than base at T+1 in this sample. The Part-2 `sas10` idea must be tested as a multi-day setup, not a next-day call. The engine must not assume it.
4. Month-by-month the best cell flips sign (Sep +0.53, Oct −0.14) → regime must be a conditioning axis from day one.

Unverified: everything above on only 60 sessions and one regime cycle. §5.4 makes the 2-year strip a prerequisite for any PROVEN claim.

---

## 2. Signature

### 2.1 Inputs per stock per session (all already computed nightly)

| Field | Source | Meaning |
|---|---|---|
| `dvz`, `svz`, `tz`, `LS`, `DCR`, `ret_adr`, `upper_wick` | `footprint.py` | delivery z, intraday value z, ticket z, late-session lift (close vs day VWAP in ADR), close position in range |
| `class` + `class_reason` | `footprint.py` | ACCUMULATION / ABSORPTION / DISTRIBUTION / CHURN / QUIET (keep, but see §5.1) |
| `pocketPivot`, `volumeZ`, `coil3Adr`, `nr7`, `insideDay`, `rs21`, `rs63`, `sas10Gates`, `wickNoise` | `features.py` | structure context |
| `meetingDate`, `sessionsAhead` | `in_play.board_meetings` | results date known ahead (NSE board-meeting intimation) |
| `RESULTS_AFTER`, `INSTITUTION_BUY`, `ORDER_WIN`, `PROMOTER_BUY`, `INSIDER_BUY`, `FNO_LONG_BUILDUP`, `CLUSTER_ACCUM` | `in_play.py` catalysts | public catalysts |
| theme state, `basketIgnition`, `coiledSympathyPeers` | `theme_tells.py` | group context |
| liquidity tier (MDVT), BE/BZ, circuit count 60d | `top_movers_audit.py` gates | anti-operator |

### 2.2 Presence score — continuous, no cliffs

`P = w1·f(dvz) + w2·f(tz) + w3·f(LS) + w4·g(DCR) + w5·persist + w6·catalystWindow + w7·stack` with every weight `# PROVISIONAL - untested`, registered UNTESTED in `feature_registry.json`.

- `f(z)` = clipped z-score, `min(z, 4)/4`, floor 0. A dvz 3.69 day cannot score 0 because LS is −0.24 (the HILINFRA bug).
- `g(DCR)` = close position mapped 0..1 over [0.4, 0.9].
- `persist` = count of the last 5 sessions with dvz ≥ 1 and DCR ≥ 0.55 (HILINFRA: 22-Oct ABSORPTION, 23-Oct ACCUMULATION, 26-Oct heavy = 3).
- `catalystWindow` = results board meeting in the next 1–3 sessions **as a boost** (ACUTAAS, ONESOURCE), plus any `in_play` catalyst filed today. In this lane the results window is a reason to look, never a veto (the snipes lane keeps its veto; §3.4).
- `stack` = number of independent confirmations present today: pocket pivot, volumeZ ≥ 2, cluster peers also ACCUMULATION (≥ 2), bulk/block deal buy, insider/promoter buy, F&O OI build-up with price up, RS21 ≥ 80. Each is a chip the user can read.
- Hard rejects (not score): BE/BZ series, ≥ 3 circuit-locked sessions in 60, MDVT < ₹5 Cr, `wickNoise ≥ 0.78`, DISTRIBUTION class today, corporate-action break.

Direction tilt is read from the stack, not from the delivery alone (§1 point 2): with 0 stack items the row is `PRESENT (direction unknown)`; with ≥ 2 it is `PRESENT + CONFIRMED`.

### 2.3 Tiers (what the user sees)

| Tier | Rule | Plain text |
|---|---|---|
| `PRESENT` | P in top 2% of the liquid universe today (≈ 30 names) | "Big buyers were here yesterday: delivery 3.4× normal, ticket size up, closed near the high." |
| `BUILDING` | persist ≥ 3 and P in top 10% | "Three days of above-normal delivery, no breakout yet." |
| `IGNITED` | PRESENT and `ret_adr ≥ 2` today | "Already moved on heavy delivery — continuation lane, entry only on a fillable rule (§3.3)." |
| `NOISE` | everything else | not shown |

Every row carries `evidence: "UNTESTED"` until §4 promotes a cell.

---

## 3. Ranking and output

### 3.1 Pipeline position

`refresh_all.py`: after `footprint_build`, `features`, `in_play`, `theme_tells`, `cluster_radar`; before `build_setups` / `notify`. New module `web/tools/presence.py`, output `web/public/data/presence.json`, archive copy of the day's symbols into `design/data/candidate_archive/<session>.json` under a new key `presence` (the hindcast needs yesterday's list, not today's).

### 3.2 `presence.json` schema

```json
{"session":"2026-10-26","status":"UNTESTED ...","regime":{"state":"FLUSH"},
 "rows":[{"s":"ACUTAAS","tier":"PRESENT","score":0.81,"rank":4,
   "parts":{"dvz":3.40,"tz":1.31,"ls":0.39,"dcr":0.93,"persist":1,"catalystWindow":"results in 1 session (meeting 27-Oct, intimated 22-Oct)","stack":["pocketPivot","volumeZ 3.0","RS21 91"]},
   "plain":"Big buyers were here on Monday: delivery 3.4x normal ... Results due tomorrow.",
   "entry":{"basis":"next-session buy-stop above today's high","level":1234.5,"alt":"next open"},
   "stop":{"basis":"today's low","level":1180.0},
   "lane":"PRESENCE","evidence":"UNTESTED","cell":"FLUSH|PRESENT|results_in_1|ge50cr"}],
 "counts":{"PRESENT":31,"BUILDING":44,"IGNITED":9}}
```

### 3.3 Fillable entry only

Same rule as Wave 5: primary `buy-stop above T-1 high, next session`; `entryNextOpen` as the alternative; close-of-signal-day only in live mode. The ledger (§4) scores both. For `IGNITED` rows the buy-stop is above a 2-ADR day — the ledger will tell us if chasing it pays; the UI says so.

### 3.4 Lane rules

- Presence is a **separate lane** with its own ledger. It never produces ACT. It never changes snipes ranking, the registry gate, or the Wave 5 size vetoes.
- Contradiction made explicit on screen: snipes vetoes size when results are 0–1 sessions ahead (D11 says exit before results is +0.07R *for trades already open*); Presence shows pre-results accumulation as a candidate. Both are true until the Presence ledger says otherwise for that cell. The row text says: "Results tomorrow: this lane treats it as the reason to look; the pullback lane treats it as a reason to size 0. Untested."
- Max rows on COMMAND: 8 (PRESENT + IGNITED by score), rest behind "show all" in LAB.

---

## 4. Hindcast scorer and forward ledger (how it gets proven, live)

### 4.1 Nightly hindcast (extend `top_movers_audit.py`)

Add a bucket `PRESENCE_HIT` (mover was in yesterday's `presence` archive, any tier) and report, per session: hit rate = movers caught / movers; precision = movers caught / rows shown. Add the inverse table: of yesterday's PRESENT rows, how many moved ≥ 1.75 ADR (`PRESENCE_HIT`), stayed flat (`PRESENCE_MISS`), fell ≤ −1 ADR (`PRESENCE_FALSE`). This runs every night and is written into `presence.json → hindcast` so the panel shows "yesterday's list: 6 of 31 moved, 9 fell". That is the honesty layer.

### 4.2 Forward ledger (snipe_ledger scoring mode `presence`)

Every PRESENT/IGNITED row is a paper trade from the next session: E1 buy-stop and E2 next-open, exits X1 time3, X2 hold5, X6 triple barrier, tiered costs. Written to `design/data/presence_ledger.jsonl`. Nothing is back-filled by hand.

### 4.3 Cells — polymorphic, never pooled

Cell key = `regime (FLUSH/STRIKE/RECOVERY/NORMAL) × tier (PRESENT/BUILDING/IGNITED) × catalystWindow (results_in_1..3 / none / filed_today) × liquidity tier × stack (0 / 1 / ≥2)`. Two-way cuts first; three-way only at n ≥ 30. Empirical-Bayes shrinkage to the lane mean; BH-FDR 10% across cells; date-clustered CI.

### 4.4 Dynamic rules

- Rolling last-12-month mean R reported per cell; a cell whose rolling 12m turns negative is auto-demoted to UNPROVEN (the lp_post_flush lesson).
- Regime age: report R by `daysSinceFlush` bucket (0–2, 3–10, 11+).
- Walk-forward once the 2-year strip exists (§5.4): discovery 2024-10-28 → 2026-06-26, holdout 2026-06-27 → now, same windows as Phase D.
- Live forward ledger is the final gate: a cell is PROMISING on history alone; PROVEN needs ≥ 100 live-ledger trades over ≥ 40 distinct sessions with CI low > 0 net of costs and last-12m ≥ 0 — the registry `can_promote` machine fields, no typed labels.

### 4.5 Pass/fail for the build itself (not the edge)

1. Replay 2026-10-26: ACUTAAS and HILINFRA in PRESENT; ONESOURCE in PRESENT or BUILDING (catalystWindow = results_in_1). Fail if any is absent.
2. No look-ahead: appending the 27-Oct bar does not change any 26-Oct score (unit test, same pattern as Wave 4).
3. Hindcast on 2026-10-27 reports `PRESENCE_HIT` for the names above and a precision number.
4. Counts sane: PRESENT ≈ 25–40 on a normal day; > 80 or < 5 is a bug, not a market.
5. Full suite stays green (926 passed baseline).

---

## 5. Seam fixes found on the way (each gets a regression test)

| # | Seam | Evidence | Fix |
|---|---|---|---|
| 5.1 | `footprint._classify` cliff: ACCUMULATION needs `ls >= 0` | HILINFRA 26-Oct dvz 3.69, +12.9% → QUIET | Add class `HEAVY_DELIVERY_UP` (ret > 0, dvz ≥ 2, DCR ≥ 0.55, any LS) or drop the LS sign test; keep `class_reason`. Re-emit strips. |
| 5.2 | Day-1 results burst → `dEP STALKING` | ATHERENERG 26-Oct, ACUTAAS/ONESOURCE 27-Oct in `archetype_state.json` as dEP day 1 | `classify_day1`: a Burst (gap < 2.5% but move ≥ 2 ADR, close ≥ 0.8, vol ≥ 3×) is `EP`, state `TRIGGER_READY` with the fillable buy-stop; dEP starts day 2. Reconcile with `build_ep.py` (which already calls it EP) — one definition. |
| 5.3 | `in_play.eventsAhead` = "a flag, NOT in play" | ACUTAAS, ONESOURCE results known 4–5 sessions ahead; no lane used it | Presence lane consumes `eventsAhead` as `catalystWindow`. in_play unchanged. |
| 5.4 | Footprint strip is 60 sessions (since 2026-07-31) | `ACUTAAS.json` strip len 60 | Rebuild strips for the 2-year window (bhav history exists; `footprint_build` as-of loop). Prerequisite for §4.4 walk-forward. Runtime estimate needed. |
| 5.5 | `sas10` four binary gates: 7 of 1,533 stocks had 2 gates on 26-Oct | Phase D log §1.1 | Keep as a chip; the continuous score in §2.2 replaces it as the ranker. |
| 5.6 | Intraday filings (timing During) are invisible until the nightly | ONESOURCE 27-Oct 12:50 | Not fixable EOD. Live-mode item: poll NSE results filings 09:15–15:00 via the polite client; owner decision, separate spec. |
| 5.7 | Two results readers (`archetypes.load_results` vs `build_ep`) | both read `ep_earnings_merged.jsonl` but classify day 1 differently | Covered by 5.2. |

---

## 6. UI — one panel on COMMAND

Kill list (subtract first): the second footprint chip row in the snipe drawer; the "sas10 gates" mini-table (becomes one chip inside the Presence row).

```
┌ PRESENCE — who was buying yesterday ──────────────── UNTESTED · yesterday: 6/31 moved, 9 fell ┐
│ ACUTAAS   PRESENT  ████████ 0.81  deliv 3.4x · tickets up · closed 93%  Results tomorrow   │
│           Big buyers were here Monday. Buy-stop 1234.5 / stop 1180 (next session). [why]   │
│ HILINFRA  IGNITED  ███████  0.77  deliv 3.7x · 3-day build · already +12.9%  no catalyst   │
│ ONESOURCE BUILDING ████     0.52  closed 91% · results tomorrow · delivery normal          │
│ … 5 more                                                                 show all in LAB → │
└───────────────────────────────────────────────────────────────────────────────────────────┘
```

Element manifest: header (title, UNTESTED badge, yesterday's hindcast line), per row: symbol, tier, score bar, 3 chips max, catalyst window, one plain sentence, entry/stop, [why] drawer (≤ 7 elements: the §2.2 parts, the cell, the cell's ledger n/mean/CI). Brutalist newsprint + Electric Blue, no restyle.

---

## 7. Order of work

1. §5.1 classifier fix + strip re-emit (small, unblocks everything).
2. `presence.py` + `presence.json` + archive key + no-look-ahead test + replay test on 26-Oct (§4.5 items 1–2, 4).
3. Hindcast extension in `top_movers_audit.py` (§4.1) and wire both into `refresh_all.py`.
4. UI panel (§6) built to the wireframe; screenshot vs ASCII is the done-test.
5. Ledger mode `presence` (§4.2) — scores from the first live night onward.
6. §5.2 EP day-1 fix (separate PR; touches archetypes + build_ep).
7. §5.4 2-year strip rebuild, then the walk-forward study — **last**, per the standing rule.

Coders: Sonnet for 1–6 (one job per step, briefs in `design/agent_briefs/`), Haiku for strip re-emit and archive plumbing. Main thread verifies each step against §4.5 before the next starts.

Owner decisions needed: (a) approve the lane contradiction wording in §3.4; (b) PRESENT cut at top 2% vs a fixed 30 rows; (c) whether §5.6 live polling is wanted at all.

---

## 8. Risks

- Base rates are from 60 sessions in one regime cycle; the Sep/Oct sign flip says the tilt is regime-dependent. Expect the first honest ledger month to look mediocre.
- A Presence list of 30 names with a 15–25% next-day hit rate will *feel* noisy. The hindcast line on the panel is there so nobody mistakes it for a buy list.
- 5.1 changes a class used by Wave 5 size vetoes (DISTRIBUTION unchanged, so no veto changes expected) — regression test required.
- Rebuilding 2-year strips for 1,536 stocks is CPU time on the owner's machine or a remote runner (see HANDOFF §9).

---

## 9. Addendum 2026-10-28 (after `design/missed_signals_2026-10-28/REVIEW.md` and the exception-count test)

### 9.1 The existing metrics already find the names — nothing stacks them (Certain)

Test: on the reconstructed 26-Oct features (1,533 stocks, `reconstructed_26_features.json`) count, per stock, how many of 10 existing metrics sat at an "unusual" level that day — `dvz ≥ 2`, `tz ≥ 1.5`, `LS ≥ 0.5`, `DCR ≥ 0.85`, `volumeZ ≥ 2`, `pocketPivot`, `ret ≥ 1.5 ADR`, `RS21 ≥ 90`, `NR7/inside day`, `coil3Adr ≤ 1.1`. Rank by the count.

| Rank on 26-Oct | Stock | flags | 27-Oct |
|---:|---|---:|---:|
| 1 | DRREDDY | 7 | −0.1% |
| 2 | SSWL | 7 | −0.6% |
| **3** | **ACUTAAS** | **6** | **+13.3%** |
| **4** | **HILINFRA** | **6** | **+17.3%** |
| 5–8 | INFY, ITCHOTELS, MRPL, TTML | 6 | −0.3 / +1.2 / +3.7 / +0.8 |

Distribution: 630 stocks had 0 flags, 595 had 1, 186 had 2, 37 had 3, 13 had 4, 6 had 5, 6 had 6, 2 had 7. The two biggest smallcap movers of 27-Oct were in the top 8 of 1,533 using nothing but numbers the tool already computes every night. ONESOURCE (1 flag) and BBL (1 flag) are catalyst-calendar cases, not footprint cases: only "results tomorrow" would have surfaced them. ATHERENERG had 4 flags (continuation). MAHLOG (2 flags, DISTRIBUTION class) also rose +11% — negative-evidence fixture: unusual ≠ buy.

Consequence for §2.2: the Presence score's primary term is the **exception count across existing metrics**, each metric measured against its own history (z-score or percentile), with the delivery z-scores as the heaviest-weighted members. A metric that cannot be expressed as "unusual today vs its own normal" does not belong on COMMAND; it belongs in LAB.

### 9.2 Extra seams from REVIEW.md, verified in code

| # | Seam | Evidence | Fix |
|---|---|---|---|
| 9.2a | Phase D never tested EP/dEP: `study_phase_d.py:300` passes the `(A, why)` tuple from `day1_anchors` into `classify_day1`, TypeError swallowed by `except Exception: pass` (`:316-317`); saved dataset has 0 EP/dEP events | `repro_dep_extraction.py` reproduces | Unpack the tuple, assert family coverage counts > 0 before any study may report on a family. Phase D's "0 PROVEN" says nothing about EPs. |
| 9.2b | Liquidity floor ₹20 Cr (`archetypes.py:64 MIN_TURN_CR`) vs ₹1 Cr (`build_ep.py:16`) | BBL (₹6 Cr) and LTTS (₹18.5 Cr) vanish from the new EP engine, survive on the old tab | Capacity is a **label** (measured median turnover, max shares at 1% impact), never a discovery gate. One floor, ₹1 Cr, for visibility; size caps handle the rest. |
| 9.2c | LP requires `RS5 ≤ 50` (`snipes.py:676-678`) | strong recent movers excluded by design | Correct for the pullback lane; Presence lane has no RS5 ceiling. |
| 9.2d | `in_play.eventsAhead` has no frontend consumer; `sas10` has no frontend consumer | REVIEW §2 | Presence panel is the consumer of both (§3, §6). |
| 9.2e | `top_movers_audit` calls any archived membership CAUGHT and labels same-session filings OVERNIGHT_NEWS_SHOCK (`:545-580`) | REVIEW §3 | Hindcast must archive rank + status + exclusion reason, not membership; split `INTRADAY_FILING` from `OVERNIGHT`. |
| 9.2f | Results filed intraday (ONESOURCE 10:07, ACUTAAS 12:50, BBL 14:01) | feed timestamps | Same as §5.6: live runtime decision for the owner. |

### 9.3 Acceptance fixtures (replay 2026-10-26 → 2026-10-27)

PRESENT must contain ACUTAAS, HILINFRA. Catalyst-window rows must contain ACUTAAS, BBL, ONESOURCE (meetings intimated 22-Oct, 24-Sep, 21-Oct). Continuation row: ATHERENERG. Negative fixture: MAHLOG shows in `negativeRows` (tier NOISE, DISTRIBUTION chip, no entry/stop) — built 2026-10-28 that way; a DISTRIBUTION day is never in the PRESENT set. DRREDDY/SSWL (7 flags, flat next day) are the honest false-positive fixtures the panel's hindcast line must count.

---

## 10. Adopted contracts (2026-10-28)

`DISCOVERY_PRIORITY_CONTRACT.md` (owner correction) and `daily_reasoning_2026-10-28/DECISION_ENGINE.md` (other session) are adopted as follows. Build graph: `build_graph_v2.json` nodes PRESENCE_ENGINE, PRESENCE_HINDCAST, PRESENCE_UI_W1, PRESENCE_WEIGHT_FIT, CHOP_BACKTEST_PHASE1, DISCOVERY_REASONER.

| Contract item | Where it lives in the build | Status |
|---|---|---|
| DPC 1 — presence/catalyst-led attention, whole universe, calendar joined before any cap | `presence.py` rows + `windowRows` (all 228 results-in-1..3 names, no top-N) | built |
| DPC 2 — shape decides formation/entry, not attention | Presence tiers vs snipes/archetypes lanes kept separate; `call` field (WATCH / BUY-STOP / STAND ASIDE) | built (call wording in wave 1 UI) |
| DPC 3 — attention, readiness, capacity as separate fields | `tier`, `entry/stop` presence, `capacityNote` + `mdvtCr` | built |
| DPC 4 — continuation/catalyst cases survive legacy gates | Presence lane has no RS5 ceiling, ₹1 Cr visibility floor | built |
| DPC 5 — weak-RS absorption into results = reclaim hypothesis, labelled | `direction` + RS chips on the row; copy rule for wave 1 UI | partial (copy pending) |
| DPC 6 — dEP pause keeps its lane using preceding participation | archetypes dEP lane unchanged; §5.2 day-1 burst fix pending | pending |
| DPC 7 — exception counts are heuristics, correlated signals not independent votes | D4 weight fit (PRESENCE_WEIGHT_FIT) replaces equal weights after 20 live sessions; panel header carries the hindcast line | planned |
| DPC review checks (dispositions, archived ranks, challengeable rejections) | `candidate_archive/<session>.json` presence rows + exclusions (Job C) | built |
| DECISION_ENGINE §1 exhaustive discovery | = PRESENCE_ENGINE | built |
| DECISION_ENGINE §2–§4 research workspace / decision contract | DISCOVERY_REASONER node, **deferred** until ≥ 20 live hindcast sessions | deferred |
| DECISION_ENGINE §5 publish daily, freeze pre-session | refresh_all wiring + archive (Job C); dashboard = wave 1 UI | built / in progress |
| DECISION_ENGINE §6 measure utility prospectively | hindcast + presence ledger + D4 | built / planned |
