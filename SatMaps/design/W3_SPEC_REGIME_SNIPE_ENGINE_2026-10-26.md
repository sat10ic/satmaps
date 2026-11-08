# W3 Spec — Regime-First Snipe Engine

**Date:** 2026-10-26 · **Supersedes:** the W3 parts of `BUILD_GRAPH_POLYMORPHIC_OVERHAUL_2026-10-26.md` §4/§9 and the provisional rules in `W3_SELECTION_DEBATE_2026-10-26.md` §1–7 · **Evidence:** `design/data/{factor_ic_2026-10-26_v2, snipe_stack_2026-10-26_v2, regime_cells_2026-10-26, ep_dep_study_2026-10-26}.*` (the non-`_v2` factor/snipe files are superseded: ETF contamination)

**Owner aim:** edge in a choppy/bear market via swing snipes: enter early, exit fast, accept the risk the method needs.

---

## 1. What the evidence allows us to build

| Finding (verified twice unless noted) | N | Net R / trade | Design consequence |
|---|---|---|---|
| **LEADER_PULLBACK (LP) bought 1–2 sessions after a market flush.** Agent: N 655, +0.216R [+.06, +.39]. My re-derivation, past-only flush threshold: N 1,930, +0.242R [+.10, +.40]; positive in both halves | 655–1,930 | **+0.22 to +0.24** | **The core edge. Build around it.** |
| …the same, by year (my run): 2022 +1.03, 2023 +0.19, 2024 +0.31, **2025 +0.05, 2026 +0.03** | — | weak now | Size modestly until live evidence returns; track it live (§6) |
| LP on all other days | 1,466 (period A) | ≈ 0 (−0.01) | Show as STALK, reduced size |
| LP hedged with NIFTY 50, period A | 1,466 | +0.07 [−.03, +.16] | Hedge option → owner decision |
| Generic pullbacks, coils, anticipation, snapback, full stacks | thousands | ≈ 0 to −0.1 | **No ACT status.** Display/watch only |
| EP day-1 / dEP flag / dEP reclaim (5y price-only + Q1 FY27 catalysts) | 11,364 | ≈ 0 to −0.05 | **No ACT status.** Catalyst list shown as information |
| Circuit-locked EPs: +0.13R on paper; day-2 open entry −0.12R | 757 / 866 | — | Flag as **UNBUYABLE** |
| Static RS63 IC +; RS acceleration IC − (t −2.7 to −3.3); ER60 IC +; ADR/ADRMAX IC ≤ 0; theme breadth (n ≥ 10) IC + | daily ICs | — | Ranking inputs; no gates on ADRMAX, ER60, tight closes, or the 1.5 ADR stop cap |
| Stop width doesn't change expectancy | 37k proxy days | — | Stop = 5d low (≥ 0.5 ADR); size by fixed rupee risk |
| Exits: time stop ≈ hold-5; ½ at +1R then trail = least-bad elsewhere | — | — | Default time stop; trail optional |

A flush is any session whose 3-day IDX return is at or below the 10th percentile of the past 250 sessions' 3-day returns, using past data only. IDX is the daily equal-weight median return of the liquid, non-ETF universe, with returns clipped at ±20%.

---

## 2. Regime engine — one engine, replaces both

`web/tools/regime.py` (new). Inputs: the liquid universe each day (20d median turnover ≥ ₹10 Cr, close ≥ ₹20, not ETF/fund: `NSE_ETF_list.csv` plus median daily range ≥ 0.4%).

| State | Rule | Meaning for the owner |
|---|---|---|
| `FLUSH` | today is a flush day | Selling climax in progress. Build tomorrow's list; don't enter. |
| `STRIKE` | 1 or 2 sessions after the latest flush | **Snipe window.** LP entries are ACT at full profile size. |
| `RECOVERY` | 3–10 sessions after a flush | LP = STALK at reduced size. |
| `NORMAL` | otherwise | LP = STALK at reduced size. |

Context fields shown alongside (no gating): breadth % > 50SMA, its 10d slope, IDX vs its 50DMA, days since flush, flush depth.

`build_theme_matrix.py:4260` (BULL/CHOP/BEAR) and `build_monitor.py:122` (ATTACK…STAND ASIDE) keep their display labels for now but must read `regime.py` output so all three agree. No module may empty the list on regime grounds (owner rule).

---

## 3. Selection — LEADER_PULLBACK

Computed daily over the liquid universe (not only the 911 tagged setups).

**Eligibility (hard; data and risk only):**
- RS63 percentile ≥ 70 **and** RS5 percentile ≤ 50 (percentiles within the day's liquid universe).
- close > SMA50 **and** SMA50 > SMA50 ten sessions ago.
- ≥ 260 sessions of history; no corporate-action break in the last 250 sessions unless `adr.py` rescaled it.
- Not ASM stage ≥ 2, not GSM, not T2T/BE series, not circuit-locked today.
- Stop distance (close − 5d low) ≥ 0.5 × ADR20 (canonical `adr.py`).

**Rank (soft):** ER60 (rolling path efficiency) and RS63 percentile first, then theme breadth (themes with n ≥ 10 only), then impulse_ER. Ties by symbol. No ADRMAX in ranking (IC ≤ 0).

**Plan per candidate:**
- **Entry:** today's close (the evidence uses close entry). Show tomorrow's open as an acceptable alternative, flagged untested.
- **Stop:** the 5d low.
- **Time stop:** exit at the day-3 close if the trade is below +0.5R; otherwise exit at the day-5 close.
- **Optional exit:** ½ at +1R, then trail the prior-day low (max 10 days).
- **First-supply `room`:** shown as a warning when < 1R. **Not a gate** (untested).

**Status:** `ACT` in STRIKE; `STALK` otherwise. One status per candidate. Reasons are listed (fail-closed: missing input → `UNKNOWN` with the reason).

---

## 4. Sizing

Profile from build graph §9.4: AGGRESSIVE by default, 1.0% risk per trade, max open heat 5%, max 6 concurrent, ADTV cap 10%.

Regime multiplier: STRIKE 1.0 · RECOVERY 0.5 · NORMAL 0.5 · FLUSH 0 (no new entries that day; the list is shown).

**Live-evidence brake:** while the rolling live LP-in-STRIKE expectancy (§6) over the last 40 trades is < 0, STRIKE size is ×0.5. The 2025–26 evidence is +0.03 to +0.05R; this brake is how the tool refuses to over-trust a 5-year average in a year when the edge has thinned.

---

## 5. What happens to the old setups and gates

- `focus_rank.py` v1 gates (ADRMAX ≥ 6, ER60 ≥ 0.314, tight closes ≥ 3, stop ≤ 1.5 ADR) are **retired from decision-making** and kept as v1 in shadow for one release (`selectionV1` in `setups.json`) for comparison.
- Existing detector tags (UNDERCUT_RALLY, MA_RECLAIM, …, EP, IPO) stay visible as **context tags** on each stock. They no longer produce READY by themselves, because none showed positive net R.
- EP/IPO screens keep their information; circuit-locked EPs carry an `UNBUYABLE` flag; nothing in them is labelled ACT.
- The `softMargin` layer (10-21 work) is kept as display.

---

## 6. Live self-measurement (honesty layer)

New `web/tools/snipe_ledger.py`:
- Every session, append each LP candidate: regime state, plan, rank, ACT/STALK.
- Resolve outcomes as bars arrive (stop, time stop, day 5), net of costs at 0.10% + 0.15%.
- Store in `design/data/snipe_ledger.jsonl`.
- Emit `snipe_ledger_summary.json` with rolling net R by regime state (last 20/40/all trades, with CI).
- Backfill the ledger from 2025-10-01 with the same code, so the screen has history on day one.

This is the tool checking itself. If the STRIKE edge stays near zero live, the screen says so.

---

## 7. Outputs and UI (W7)

- `setups.json` gains `regime` (state, days since flush, context), `snipes` (ranked LP list with plan and status), `selectionV1` (shadow), and `ledgerSummary`.
- SETUPS/TODAY screens:
  - a regime badge (`STRIKE · day 1 after flush`);
  - the snipe list with ACT/STALK, entry, stop, time-stop date and rupee size;
  - a live-ledger panel (rolling net R by regime, as a visual);
  - context tags and unbuyable flags.
- Visual rules: newsprint + Electric Blue, 11px floor, TODAY no-scroll at 1600×1000, every analytic gets a visual.
- Screenshot every tab on real data and review element-for-element.

---

## 8. Tests (done-tests)

- Unit:
  - flush detection uses past data only;
  - LP eligibility on synthetic bars;
  - each regime → status/multiplier mapping;
  - ledger resolution: stop, time stop, day 5, costs;
  - fail-closed `UNKNOWN`s.
- Replay: the backfilled ledger for 2025-10 → 2026-10-16 must reproduce §1's period-A LP numbers within sampling noise. Compare with `regime_cells_2026-10-26.json`; same direction, CI overlapping.
- `pytest web/tools` all green; `py_compile` on touched files.
- End-to-end: `refresh_all.py` completes, freshness = latest session, the snipe list renders, screenshots are captured.

## 9. Open owner decisions (added to build graph §6)

1. Risk profile (AGGRESSIVE default).
2. Index hedge for LP (NIFTY 50 hedge measured at +0.07R in period A; impractical at ₹1.5L).
3. Whether to accept next-open entry instead of close entry.
4. GSM stage-0 hard block.
