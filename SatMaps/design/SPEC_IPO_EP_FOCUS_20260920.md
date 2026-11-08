# SPEC — IPO & EP Focus Layer (the two best Indian swing setups, surfaced as game territories)

Attribution-ID: attr-satmaps-ipo-ep-spec-20260920-047
Date: 2026-09-20 · Author: claude · Status: PROPOSED (read-only; no graph node added yet)
Companion to: `SPEC_RTS_GAME_2026-09-19.md` (the desk), `unidesk/design/specs/ipo_ep_consolidated_technical_spec.md` (the craft), `DESIGN_EARNINGS_AWARE_EP.md` (the EP data spine).

---

## 0. The claim, verified live (not pattern-matched)

Owner hypothesis: IPO + EP are the top two Indian swing opportunities, and the data to surface them already exists. Checked against the real artifacts:

| Check | Result | Certainty |
|---|---|---|
| v1 payload carries an IPO flag | **`ipo` col idx 13; 422 IPO names** of 2575 (cutoff in builder `:1858`), real `listed` date from `EQUITY_L.csv`/`SME_EQUITY_L.csv` (`:165`) | Certain |
| 2026-listed cohort (youngest, unscouted) | **349 names** with `listed` starting 2026 | Certain |
| v1 carries an EP catalyst field | `epCatalyst` col — **71 names** have a real catalyst string | Certain |
| v1 emits EP setups | `DAY1_EP` ×3, `DELAYED_EP` ×2 live; **36 names** carry an EP-family setup tag | Certain |
| The golden combo (UniDesk spec §8: IPO + EP together) | **11 names** live: GANESHCP, CAPILLARY, OMNI, VITAL, ASTAR, GRAUWEIL, QUINT, TIMEX, CMRGREEN, SHUKRAPHAR | Certain |
| Earnings intelligence layer | `design/data/ep_earnings.jsonl` — **1985 filings**, 1969 symbols, 50 cols (eps_yoy/qoq, revenue_yoy, quality, gap reaction, ed_low_broken, market_cap, sector) | Certain |
| UniDesk EP detectors exist & are principled | `ep_signature.py` (5-component S_ep, honest coverage, circuit guard) + `episodic_pivot_delayed.py` (circuit-stalled repricing, REVIEW_REQUIRED-at-birth) | Certain |
| v2 RTS game surface has IPO/EP | **One stray string** in `desk_gameplay.js`. Effectively absent. | Certain |

**Conclusion: hypothesis true, gap real.** Payload flags, a rich earnings store, and principled detectors all exist — but nothing surfaces them as a first-class focus. v1 scatters them as tags; v2 ignores them.

---

## 1. What each asset is good for (reuse, don't rebuild)

- **`ep_earnings.jsonl`** = the EP *intelligence spine*. Already has what makes an EP tradeable: eps/revenue growth (neglect-breaker), `quality` grade, gap-reaction columns (`post_earnings_gap_pct`, `ed_low_broken` = did the day-0 low hold — the EP-failure tell), provenance URLs. Richer than bhavcopy. **Consume, don't recompute.**
- **UniDesk `ep_signature.py`** = honest Day-0 quality score (S_ep). Weighted mean over *available* components, missing inputs named not faked, circuit-locked days excluded from close-quality — exactly the no-fabrication rule. **Port the logic, keep the guards.**
- **UniDesk `episodic_pivot_delayed.py`** = delayed-EP / circuit-lock detector. Catches what a single-day gap score structurally misses. **Port it.**
- **v1 payload `ipo`/`listed`/`epCatalyst`/`baseYoung`** = the IPO spine. Already computed, just not surfaced.
- **The announcements feed** (`DESIGN_EARNINGS_AWARE_EP.md` §1) = forward-looking EP. **But stale** (last partition 2026-09-04; zero "Board Meeting Intimation" rows — can't yet answer "results due next week"). Revive before relying on it for the *upcoming* half.

## 2. The focus layer - two new territories on the campaign map

Per the RTS spec, these render as **named territories**, not filter checkboxes:

### Territory A - "New Blood" (IPO)
A bordered region holding the 422-flag cohort, the 349 youngest (2026) as the frontier. Each node shows:
- **listed date + age in sessions** (the unscouted-territory timer)
- **baseYoung flag** (young base = provisional levels, honest label)
- base state (coiling yet? from the COIL composite)
- the **IPO+EP badge** when it also carries a catalyst (the 11-name golden set gets a distinct marker - the highest-octane intersection in Indian swing)

### Territory B - "Catalyst Watch" (EP)
Three bands, from the UniDesk EP lifecycle:
1. **Reacting now** (Day 0/1): `DAY1_EP` names + S_ep quality + the gap-hold check (`ed_low_broken`). A Day-0 that *broke its low* renders as a failed EP, not a live one.
2. **Delayed / circuit-stalled** (the `episodic_pivot_delayed` set): repricing completing over k sessions. The quiet edge sits here.
3. **Pullback / reset**: EP names coiling back to the 10/21EMA (the EP-pullback entry) - the second-chance trade.

Each EP node carries an **evidence line**: catalyst text + filing date + eps/revenue growth, traced to `ep_earnings.jsonl`. Never a bare "EP" badge.

## 3. The plain-English output (PART H integration)

The nightly dispatch gains one block:

```
CATALYSTS TONIGHT
  New Blood:  3 coiling (GANESHCP day 12, tight; CAPILLARY base forming)
  Reacting:   AAREYDRUGS - earnings EP, gap held, low intact. Watch (price).
  Delayed:    EQUITASBNK - circuit-stalled, completing day 3 of repricing.
  Golden:     2 names are BOTH new listings AND reacting to a catalyst.
```

Every clause traces to a field. If the earnings store is stale, the block says "catalyst feed N days old" instead of inventing freshness.

## 4. What this must NOT do (guardrails)

- **No fabricated fundamentals.** Only what `ep_earnings.jsonl` carries (eps/revenue/quality). Float%, BSE/NSE checks beyond it - omitted, not faked.
- **No fake freshness.** Announcements feed is stale (2026-09-04). Surface the staleness; dont imply tonights filings.
- **EP score stays evidence, not gate.** S_ep ranks; it doesnt auto-green-light. The UniDesk detectors were built REVIEW_REQUIRED-at-birth - keep that humility; wire them through the V07 calibration gate like every other composite.
- **Young bases stay labelled provisional.** `baseYoung` = honest disclosure, per the base-store contract.

## 5. Honest limits (whats missing before this is complete)

- **Forward-looking "results due" calendar**: absent. The feed has no intimation rows. Territory B band 1 can only show *reacting*, not *upcoming*, until the ingest grows intimations. Flagged, not worked around.
- **Float% / shares-outstanding**: not in any store. The IPO "low-float = faster moves" nuance cant be computed. Omitted, not faked.
- **Deep IPO-base taxonomy** (VCP/TVCP/IHS/cheat entries from the UniDesk spec): the craft exists in the spec doc but no detector computes it. Separate build node; this spec surfaces the *cohort* and *state*, not the full pattern library.

## 6. Suggested graph placement (proposal, not added)

One node: **`V## - IPO & EP Focus territories`**, deps: the composites (COIL for base state), the calibration gate (V07, for S_ep), an ingest-revival precondition for the upcoming half. Acceptance: (a) both territories render from the live 2575-name payload (not the 32-name fixture); (b) EP nodes show traced evidence lines; (c) the 11 IPO+EP names get the golden marker; (d) stale-feed state renders the staleness warning; (e) zero page errors.

---

Risks: **Certain** on all row-counts, field presence, and the v2 absence (extracted live). **Likely** the two-territory layout is the right spatial call, but its a design judgment - your eye arbitrates. **Unverified** - I did not run the UniDesk detectors or the earnings ingest; I read their logic and the store, not their live output. The S_ep weights (gap 25 / rvol 20 / close 20 / compression 20 / delivery 15) are UniDesks craft constants, uncalibrated on your snapshot store - provisional until V07.

---

## 7. Verification addendum (Hermes, 2026-09-20 · attr-satmaps-ep-tuning-20260920-165)

Ran the live counts against the frozen payload (`window.DATA`, `market_map_2026-09-18.html`, 91 cols x 2,575 rows). Results:

- **Confirmed:** `ipo` = **422** · `listed` 2026 = **349** · `epCatalyst` non-empty = **71** · EP-family setups = **36**. All certain.
- **Corrected — the golden set is 11 names, and the list in §0 missed one:** the full `ipo && epCatalyst` set is `ALUFLUOR, ASTAR, CAPILLARY, CMRGREEN, GANESHCP, GRAUWEIL, OMNI, QUINT, SHUKRAPHAR, TIMEX, VITAL` (11). §0 printed 10 of them. Also note a **stricter** definition exists: `ipo && EP-family setup` = **5** (CMRGREEN, GANESHCP, OMNI, SHUKRAPHAR, VITAL) — state which definition any badge uses.
- **Not reproducible:** the literal setup codes `DAY1_EP x3` / `DELAYED_EP x2`. The frozen payload's only EP-family setup value is **`EP_DELAYED` x36**. Recheck the source of that row before relying on it (it may come from a different build/snapshot).
- **Updated limit — Float% now exists for the cohort:** `design/data/float_cohort.json` (31/32 parsed + 1 named absence; prom%/public%/FII/DII + float proxy + turnover-on-float). Universe-wide float remains deferred. §5's "not in any store" is now only true at universe scale.

Picked up into the build docs: territory vocabulary (NEW BLOOD / CATALYST WATCH), the three EP bands, the S_ep + delayed-detector port items, the feed staleness clause, the nightly "CATALYSTS TONIGHT" block. See `design/SETTINGS_TIERS_20260920.md` §B/§C and the board doc §5.
