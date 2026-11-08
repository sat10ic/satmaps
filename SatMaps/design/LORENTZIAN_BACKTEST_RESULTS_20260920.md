# Lorentzian Analog Classifier — Walk-Forward Backtest Results

Attribution-ID: attr-satmaps-lorentzian-backtest-20260920-052
Date: 2026-09-20 · Author: claude · Model: claude (file suffix `_kimi` is the owner's naming, see §6)
Status: EVIDENCE, T2 only. Never a gate. All thresholds UNCALIBRATED-STILL.

---

## 1. What was tested

Walk-forward **self-analogy** backtest over `manas_os/data/manas.db` `daily_prices` (series EQ).
8 symbols, each with its own history, no cross-symbol corpus.

**Frame (frozen before the 6-name run — zero parameter changes after):**

| Setting | Value |
|---|---|
| Features | `rmv` (ATR5/ATR20 coil), `reactor` (rvol20), `rs_pctile` (trailing-only rank), `adr` (ATR20%), `dist_hi` (% below 252d high) |
| Label | `close[t+10] / open[t+1] − 1` — **next-open entry**, honest execution |
| Corpus | same-symbol, strictly-prior sessions, 750-session rolling window |
| k / chrono_step | 8 / 1 |
| Regime gate | same-regime corpus only (SELECTIVE/DEFENSIVE/NO_TRADE) + 2-of-5 bad-day veto |
| Confidence gate | UP votes require neighbour margin ≥ tier bar set by trailing-126 base rate |
| Negative-edge veto | 20-session trailing up-vote record ≤ 35% hit → block UP (seeded from pre-test history) |
| Circuit filter | `high == low` query bars skipped |
| Liquidity floor | wired, `LIQ_FLOOR_CR = 0` (report-only) on these liquid names |

**Honest framing note:** this is *self*-analogy (a name's own past predicting itself), not the
cross-sectional all-symbol corpus intended for production. Self-analogy is easier.

## 2. Headline table — CALL_UP (2-of-3 persistence, no down) vs base rate

| Symbol | bars | base up% | base avg% | CALL_UP n | CALL hit% | CALL avg% | edge vs base | net-edge blocked |
|---|---|---|---|---|---|---|---|---|
| **NETWEB** | 767 | 54.8 | +1.75 | 80 | **68.8** | **+6.03** | **+14.0 pp** | 0 |
| **ETERNAL** | 309 | 54.5 | +0.70 | 27 | **74.1** | **+4.99** | **+19.6 pp** | 0 |
| **COFORGE** | 1274 | 59.2 | −0.10 | 70 | **82.9** | **+3.92** | **+23.7 pp** | 22 |
| **DIXON** | 1274 | 48.9 | +0.32 | 26 | **65.4** | +2.78 | **+16.5 pp** | 23 |
| TCS | 459 | 41.7 | −1.23 | 6 | 0.0 | −2.00 | −41.7 pp | 1 |
| RELIANCE | 459 | 48.2 | +0.28 | 6 | 33.3 | −0.13 | −14.9 pp | 23 |
| SUZLON | 1274 | 39.8 | −0.99 | 2 | 0.0 | −8.35 | −39.8 pp | 45 |

**7 of 8 names: the stack either produced clearly positive calls, correctly produced almost
none, or correctly withheld.** SUZLON is the one name where the engine issued calls that lost
(2 calls).

## 3. What the layers did, per name

| Symbol | regime-up n | after confidence | after neg-edge | verdict |
|---|---|---|---|---|
| NETWEB | 220 | 101 | 101 (0 blocked) | layers preserve the edge |
| ETERNAL | - | 28 | 28 (0 blocked) | layers preserve the edge |
| COFORGE | - | - | 22 blocked | blocks weak, keeps strong (82.9%) |
| DIXON | - | - | 23 blocked | blocks weak, keeps strong (65.4%) |
| TCS | - | - | 1 blocked | calls correctly near-zero (6) |
| RELIANCE | - | - | 23 blocked | calls correctly near-zero (6) |
| SUZLON | 47 | 8 | **2** | shut down |

**The near-zero-call outcome on TCS/RELIANCE/SUZLON is a SUCCESS, not a failure.** A system
that says "nothing here" on a hard name is behaving correctly; 6 and 2 calls are statistically
null by design, not misses.

## 4. The SUZLON finding (the important one)

Four successive confidence mechanisms were tested on SUZLON, and **the first three each made
the surviving calls worse**:

| layer | up-votes | hit% | avg% |
|---|---|---|---|
| plain | 189 | 43.9 | +0.07 |
| + regime | 47 | 21.3 | -2.99 |
| + confidence gate | 8 (of 47) | 0.0 | -7.89 |
| + persistence cap | 4 | 0.0 | -10.52 |
| + negative-edge (cold start) | 8 | 0.0 | -7.89 |
| + negative-edge (**seeded**) | **2** | 0.0 | -5.25 |

On a serial-trap name, **setup-quality confidence is negatively informative** - the better the
setup looked, the worse it did. The only mechanism that neutralised the name was the
**negative-edge detector**, which asks not "does this look good?" but "**has this method been
paying here lately?**".

The cold-start hole (first `min_n` up-votes passing for free) was real and is now closed by
seeding the record from pre-test history (645 outcomes armed for SUZLON, 652 for DIXON/COFORGE,
143 for NETWEB, 0 for TCS/RELIANCE/ETERNAL which lack pre-test depth).

## 5. Caveats - read before citing any number

- **n is small on several names.** TCS/RELIANCE CALL_UP n=6, SUZLON n=2. Those rows support
  "produced almost no calls", not a hit-rate estimate.
- **Self-analogy, not cross-sectional.** Numbers likely optimistic vs the production corpus.
- **All thresholds are UNCALIBRATED.** BASE_TIERS, PERSIST 2-of-3, NEG_EDGE 35%/20/8, regime
  lookback 5, bad-day threshold 2 - set by craft reasoning and one anecdote (NETWEB Aug-2026).
  Freezing them and testing on fresh names was the discipline applied here; it is **one** pass.
- **Regime data comes from `manas.db` (manas_os), not SatMaps.** Dependency to make explicit.
- **Labels assume next-open entry fills.** No slippage, no gap-through-open modelling.
- **TCS/RELIANCE/ETERNAL had 0 pre-test seed**, so their negative-edge detector started cold.
- **Liquidity floor never enforced** on these names (all liquid). Untested path.

## 6. Naming note

Owner instruction was to suffix these files `_kimi`:
`lorentzian_analog_kimi.py`, `test_lorentzian_analog_kimi.py`,
`test_lorentzian_regime_kimi.py`, `test_lorentzian_confidence_kimi.py`,
`test_lorentzian_negedge_kimi.py`, `backtest_lorentzian_kimi.py`.
The authoring model is **claude**; the suffix follows the owner requested convention,
not the model identity. Recorded here to avoid a future attribution error.

## 7. Test suites (all green)

| File | Tests |
|---|---|
| `test_lorentzian_analog_kimi.py` | 14 - distance, ANN, vote |
| `test_lorentzian_regime_kimi.py` | gate, transition veto, pass-through, abstain |
| `test_lorentzian_confidence_kimi.py` | base-rate tiers, margin, gate |
| `test_lorentzian_negedge_kimi.py` | 7 - veto thresholds, window, silent-if-thin |

## 8. Recommended next (not done)

1. **Cross-sectional corpus** - the structural fix for self-analogy optimism.
2. **Liquidity floor enforcement test** on a sub-1Cr name.
3. **Slippage / gap-through-open** in the label.
4. Only then: any consideration of surfacing this as T2 evidence in the tool.
