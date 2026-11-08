> **Superseded 2026-09-24** by `SELF_LEARNING_GATES_AND_GROKBOT_V1_2026-09-24.md` (merged ideas, four corrections in its §0.2). Kept for the record; do not build from this file.

# Self-learning gate stack — the architecture (2026-09-24)

**Status:** design spec for review. Nothing here is implemented. The nightly build keeps running on the frozen
stack; nothing about it changes until this is approved.

## 0. The one rule that decides the architecture

**The agent never decides a trade. Deterministic gates decide; the agent orchestrates, explains and proposes.**

Why, concretely:
- Every pass/fail must be reproducible byte-for-byte at 09:20 tomorrow with no model in the loop.
- The owner must be able to ask "why did DMCC pass?" and get a formula, not a sentence from a model.
- A model that drifts is a model that changes risk policy without the owner noticing. The SatMaps law forbids that.
- Zero-fabrication: a learned coefficient is fine **only** if it is measured, frozen, versioned and printed.

The learning therefore happens **offline, on a schedule, against measured outcomes** — never in the render path.

## 1. What the stores already give us (no new data needed)

| Store | Shape | What it settles |
|---|---|---|
| `history/signals_16y.parquet` | **4,140,828 × 51** | per-signal: family, pivot/stop, adr20_pct, rs63_pctile, rmv, tightness, squeeze, stage, **fwd1…fwd126, mfe/mae21/63, r1…r126** — the outcome is already attached |
| `history/regime_16y.parquet` | 3,953 × 19 | regime + substate + breadth slope/above50/nhnl/vol_ratio, with `_fc` causal variants and `window_law` |
| `history/breadth_16y.parquet` | 3,953 × 24 | net_breadth, above10/20/50/200, new_highs/lows, up15in5, up25in20, xp |
| `history/panel_16y.parquet` | **6,920,537 × 52** | per name-day OHLCV + rsi14, macd, atr20, adr20_pct, donch20, dist_hi52w, rvol20, adtv20, rmv, tightness, squeeze, stage_w, rs63_pctile, gap_open_pct, tight20 + forward outcomes |

**The outcome columns already exist.** No backtest engine is needed to produce labels — only to aggregate them
correctly (episode dedup, purge, walk-forward).

## 2. The finding that makes the first gate obvious

From `design/data/chop_quickstudy_20260923.txt` (2020-2026, EQ, ADTV≥5cr, episode-level):

| Family | CHOP med21% | BULL med21% | BEAR med21% |
|---|---:|---:|---:|
| FLAT_BASE_CHEAT | **+0.21** | +1.75 | — |
| BASE_ON_BASE | **+0.04** | +1.26 | — |
| MA_PULLBACK | −0.87 | +1.43 | −0.07 |
| UNDERCUT_RALLY | −1.31 | +0.77 | +1.19 |
| MA_RECLAIM | −0.69 | +1.37 | +0.48 |
| EP | −0.34 | +1.25 | — |
| SQUEEZE | −0.60 | +1.02 | — |
| AVWAP_PP | −0.42 | −0.16 | — |
| HVC_RECLAIM | −0.18 | +1.29 | +0.02 |
| IPO | −1.62 | +1.29 | — |

**In CHOP, 8 of 10 families have a negative 21-day median; in BULL, 8 of 10 are positive.** That single cell is the
highest-value gate in the system, and it is a *measured lookup*, not a model. It also matches the owner's own K
note (RS-90 MA pullbacks hit stops 70% of the time in CHOP) — the data and the intuition agree.

## 3. The gate stack (ordered, binary, each one explains itself)

Every gate returns `{pass: bool, value, threshold, reason, source}`. The card shows **which gate bound** — the
"why" is the gate's own reason string, never prose invented at render time.

| # | Gate | Inputs | Current state |
|---|---|---|---|
| G0 | **Data sufficiency** | listed_sessions, warm-up bars, snapshot freshness | exists (UI) |
| G1 | **Regime admissibility** | regime × family matrix (§2), min n per cell | **NEW — the biggest single win** |
| G2 | **Capacity / liquidity** | adtv20_inr, 1%/2% cap, lot floor (IPO provisional) | exists (M3 + IPO layer) |
| G3 | **Stop geometry** | stop_pct, stop_adr, base/IPO/EP bands, >25% ceiling | exists (M1/M2) |
| G4 | **Structure** | base type, contraction, pivot validity, inside-bar | exists (K1.2, unvalidated) |
| G5 | **Move-quality fit** | per-symbol behaviour (§4) × adr_band | **NEW** |
| G6 | **Risk budget** | exposure caps, open risk, profile | exists (A10) |

Gates are **ANDed in order** — the first failure is the reason shown. A name that fails G1 never reaches the
capacity check, which is also the cheapest ordering.

## 4. G5 — the "what is this stock actually like" gate (the part the owner asked about)

Three measured coefficients per symbol, **all computed point-in-time** (only sessions strictly before the signal):

1. **Clean-move rate** — `share(signals where fwd21 > +1×ADR20)`. A name that historically resolves inside a day
   is a scalper's name, not a swing's; a name that takes three weeks is the reverse. Source columns: `fwd21`,
   `adr20_pct`, `signals_16y`.
2. **Chop persistence** — from `panel_16y`: the fraction of the last 60 sessions where `tightness`/`squeeze_ttm`
   were on AND the next 3 sessions' absolute return stayed under 0.5 ADR. "Compresses and goes nowhere" is a
   measurable property of a name, not a feeling.
3. **ADR band fit** — the existing `adr_band` (tight/normal/wide) cross the family's measured `stop_adr` median and
   `med_mfeR`: a wide-ADR name with a 0.5-ADR stop will be shaken out (the study's `stop_hit%` column already shows
   this: MA_PULLBACK 61-67% vs FLAT_BASE_CHEAT 12-17% in the same regime).

Then one rule: **a setup may only be published if its stop ADR sits inside the band's measured sweet spot for that
family+regime** (the interval where `stop_hit%` is below the family's median). This is a lookup from a frozen
table, printed on the card, not a score.

**What is explicitly NOT done:** no per-symbol "confidence", no blending into a single number, no ranking by
learned weight. A stop-ADR rule is falsifiable; a composite score is not.

## 5. The learning loop (offline, versioned, out-of-sample)

```
NIGHTLY   frozen stack runs; zero learning. One JSON per session:
          every gate's pass rate, the binding-gate histogram, the outcome-vs-prediction table.
WEEKLY    the agent reads the night's + the week's tables and asks ONE question:
          "which gate's pass set has drifted from its measured expectancy?"
          → if yes, it PROPOSES a diff (threshold + the cell that justifies it + before/after n) and stops.
MONTHLY   the agent re-derives the regime matrix, the per-family stop-ADR sweet spots and the move-quality
          coefficients on a purged walk-forward, and proposes a version bump.
```

Every proposal is a **changelog entry with a diff and numbers**, written to `design/GATE_CHANGELOG.md`, and
**nothing is applied without the owner's quoted approval** (the standing gate law, unchanged).

**Version pinning:** each build stamps `gateStackVersion` + the sha256 of `config/gates.json` into the payload.
Two artifacts built a week apart are then comparable, and a silent threshold change becomes impossible.

## 6. Anti-overfit discipline (the failure mode that kills these systems)

4.14M rows are **not** 4.14M independent observations — 710k episodes at ~180 overlapping signals per session.
A filter tuned on overlapping rows will "discover" noise with enormous apparent significance.

Mandatory controls:
1. **Episode dedup** — one observation per (name, setup, window); overlapping signals collapse.
2. **Purged walk-forward** — fit 2010-2018 → test 2019-2021 → fit 2021-2023 → test 2023-2026. A gate that only
   works in-sample is dead on arrival.
3. **Minimum cell n** — n≥100 for a cell to be publishable, n≥30 to appear at all (the existing plan rule).
4. **Configuration counter** — every proposal records how many configurations were tried to find it. A gate found
   on the 400th try needs a much larger effect to be believed. This number goes in the changelog beside the diff.
5. **Never tune and validate on the same cohort** — the fresh-IPO addendum's exact warning, applied to every family.
6. **Ablation receipts** — each gate's marginal contribution reported (what the stack returns with and without it),
   so a gate that adds nothing is deleted, not defended.

## 7. Build order (TDD, each step independently shippable)

| Step | Deliverable | Done when |
|---|---|---|
| S1 | `tools/build_gate_tables.py` — regime×family matrix, stop-ADR sweet spots, move-quality coefficients, all purged walk-forward | tables + JSON; **episode-deduped**, 4 control checks printed |
| S2 | `tools/score_gate_tables.py` — the nightly evaluator: reads signals+regime+breadth+panel, applies the frozen tables, emits per-gate pass rates + outcomes | re-runs deterministically; the outcome table matches a hand-checked fixture |
| S3 | `config/gates.json` (the ONE threshold file) + `gateStackVersion` stamped into the payload | the builder reads it; a version change is visible in the artifact |
| S4 | `tools/gate_calibration_probe.cjs` — the UI half: the binding-gate reason on the card, the R-ladder's gate note, the blocked list | every card's reason == the gate's reason string (byte-equal) |
| S5 | `design/GATE_CHANGELOG.md` + the proposal generator (the agent's weekly output) | a proposal is a diff + numbers + the config counter; it never edits config by itself |
| S6 | The ablation receipt in the nightly report | each gate's marginal value printed every night |

**S1 is the whole prize.** Everything else is plumbing. If the regime matrix and the stop-ADR sweet spots survive
walk-forward, the tool's hit rate moves more than any UI change ever could.

## 8. Risks, stated plainly

- **Sample independence** — the biggest one; controls 1-2 above exist because of it.
- **Regime definitions are ours** — `_fc` vs the as-built era; a gate on a regime that later changes definition is
  a gate on a moving target. The `window_law` column is the receipt; gate tables are versioned per regime definition.
- **Survivorship in the 16-year tape** — the bhavcopy corpus is what traded; delisted names are absent by
  construction. Every expectancy is therefore **long-only-on-survivors** and must be labelled as such.
- **The fresh-IPO capacity rule stays provisional** until point-in-time fills validate it (owner's guard).
- **Over-trading temptation** — a gate stack that passes 400 names is worse than one that passes 20. The regime
  cap (8/5/3) and the exposure budget stay the final say, regardless of what the tables say.
- **An agent that proposes too much** is noise. The weekly loop proposes **at most one** change and only with a
  measured drift; silence is the default.

## 9. Open questions for the owner (decided under the standing order, reversible)

1. **Conservative default** — if the tables are ambiguous, does the stack *exclude* (fail-closed)? **Decision:
   yes**, fail-closed, because the tool's job is not to produce names.
2. **Learning cadence** — weekly proposals, monthly re-derivation? **Decision: yes** (above); the owner can slow
   it to monthly-only by changing one config key.
3. **Does a failing gate hide the name or label it?** **Decision: label it** (`Blocked · G1 regime`) — the owner's
   standing "near-miss" behaviour; the names stay visible and the reason is one click away.
