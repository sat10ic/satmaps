# Aggressive growth profile: graded risk (owner spec, 2026-09-23, rev 2)

Owner-pasted spec for the coding model — **rev 2 supersedes rev 1's profile table, add-on cap and fixture table**
(owner recomputed the numbers by hand; rev 2 = the numbers below). Status: **queued — Lane 5** (after the addendum
Lane 1 maths fixes, because it builds on `stopBand`/`rr`/liquidity-`binding` from M1/M3/M4).

## Goal

Grow a ₹1.5L account faster by putting more risk only on the best setups. Mediocre setups get *less* risk than today.
Standard-profile behaviour is unchanged, so all existing `test_levels.cjs` fixtures must still pass.

All maths lives in `levels.js` → `computeLevels` (one implementation). Existing profile table: `levels.js:203-205`.

### 1. Setup grade (computed for every row; drives size only in the aggressive profile)

```
grade A  if ALL:  stopBand === 'normal'
                  rr !== null && rr >= 2.0
                  entryState in {'at','extended'}
                  no flag in {'t2t','locked','event-risk','refuse-*'}
                  liquidity cap not binding
                  regime !== 'BEAR'
grade B  if not A, and:  stopBand in {'normal','wide'}
                         rr === null || rr >= 1.5     // no target → at most B
                         entryState !== 'wait'
grade C  otherwise (rr < 1.5, or chase with a wide stop, etc.), unless refused
refuse   unchanged (stopPct > 25, shares < 1, cost floor, illiquid)
```

Return `grade` and `gradeWhy` (a string naming the first condition that failed, e.g. `"B: R:R 1.7 < 2.0"`).

### 2. Profile table (rev 2 — replaces the earlier one)

```js
const RISK_PROFILES = {
  standard:   { riskByGrade:{A:2, B:2, C:2}, maxExpPct:25, maxCombinedExpPct:25,
                maxTotalExpPct:100, maxPositions:6, maxOpenRisk:8,  liqCapPct:1,
                entryShift:0,   stopShift:0 },
  aggressive: { riskByGrade:{A:3, B:2, C:1}, maxExpPct:35, maxCombinedExpPct:50,
                maxTotalExpPct:100, maxPositions:4, maxOpenRisk:12, liqCapPct:2,
                entryShift:0.5, stopShift:1 },
};
```

- `maxExpPct` caps the **first entry**.
- `maxCombinedExpPct` caps **first entry + add-on** together.
- In the standard profile the two caps are equal (25/25), so add-ons are effectively off. That is intended.
- `riskPct` used = `riskByGrade[grade]`, and never above the user's own `riskPct` setting ceiling.
- `maxTotalExpPct: 100` means no margin: the sum of committed capital across open plans is ≤ capital.
- 4 positions × 3% = 12% = `maxOpenRisk`, which is consistent.

### 3. Drawdown brake (automatic de-risking)

Add `STATE.peakCapital` and `STATE.currentCapital` (Settings & Gates, stored in `localStorage`).

```
dd = (peakCapital - currentCapital) / peakCapital
dd >= 10%  → aggressive grades step down one level (A uses 2%, B 1%, C 1%)
dd >= 15%  → use the standard profile until currentCapital recovers to peak × 0.95
```

Show the active brake as a chip in the header: `brake: −12% from peak · A capped at 2%`.

### 4. Add-on plan (rev 2 — pyramid into winners; display only, no position tracking needed)

For grade A and B plans, `computeLevels` also returns:

```
addTrigger = entryPrice + riskPerShare          // +1R
addStop    = entryPrice                         // original stop moves to breakeven
addShares  = min(
  floor( (capital × riskByGrade[grade]/100 × 0.5) / (addTrigger − addStop) ),     // half-budget risk
  floor( (capital × maxCombinedExpPct/100 − shares × entryPrice) / addTrigger ),  // combined exposure room
  liquidity cap on the combined position
)
addBinding = which of the three was smallest ('risk' | 'exposure' | 'liquidity')
max 1 add-on per plan
```

Card line (expanded card only): `Add at ₹315.35 (+1R) · +72 sh · move stop to ₹297.00 (breakeven)`.

### 5. UI

- Status column (row col 11): chip `A · 3%` / `B · 2%` / `C · 1%`; hover shows `gradeWhy`.
- "Why N sh" line names the grade: `Why 176 sh: grade A, first-entry cap 35% binds`.
- Profile switch in Settings & Gates: **Standard / Aggressive**. Aggressive shows the drawdown table above so the
  trade-off is explicit.

### 6. Fixtures (rev 2 — replaces the whole table; capital 150000, regime BULL unless stated)

| Case | Inputs | Expected |
|---|---|---|
| **REFEX aggressive A** | pivot 297.00, stop 278.65, px 293.20, adr20 3.11, target 340 (synthetic), ADTV ₹6.2Cr | rr 2.34 · grade A · riskPct 3 · risk allows 245 · first-entry cap 52,500/297 → shares **176** · binding `exposure` · committed ₹52,272 · riskRupees ₹3,229.60 |
| **REFEX aggressive, BEAR** | same, regime BEAR | grade **B** (`regime BEAR`) · riskPct 2 · shares **163** (3000/18.35) · binding `risk` |
| **REFEX standard** | same, standard | shares **126** · binding `exposure` (existing fixture unchanged) |
| **Grade B** | pivot 100, stop 94, target 109, adr20 3, px 99, aggressive | rr 1.50 · grade B · shares **500** (3000/6; the cap allows 525) · binding `risk` |
| **Grade C** | pivot 100, stop 92, target 110, adr20 3, px 99, aggressive | rr 1.25 · grade C · shares **187** (1500/8) |
| **No target** | REFEX aggressive, target null | grade B at most · gradeWhy names `no target` · shares 163 |
| **Drawdown brake** | REFEX aggressive A, peak 150000, current 132000 (−12%) | grade A, riskPct **2** · shares **163** · brake chip shown |
| **Add-on** | REFEX aggressive A (176 sh held) | addTrigger **315.35** · addStop **297.00** · half-budget allows 122 · combined room (75,000 − 52,272)/315.35 → **72** · addShares **72** · addBinding `exposure` · combined committed ₹74,977 (≤ 75,000) · risk on the add ₹1,321.20, original position at breakeven |
| **Add-on, standard** | REFEX standard (126 sh) | combined room (37,500 − 37,422)/315.35 = 0 → addShares **0** · card shows no add-on line |

Card line for the REFEX add-on: `Add at ₹315.35 (+1R) · +72 sh · move stop to ₹297.00 (breakeven)`.

### 7. Checkpoint

- All old fixtures and the 9 new ones pass.
- On tonight's radar, log the count of A / B / C / refuse rows under both profiles. In the aggressive profile, total
  planned open risk across the top 4 A/B rows must be ≤ 12%.
- **Before the owner enables Aggressive for real money:** run the §2.6 band backtest with graded risk vs flat 2%, and
  report CAGR, max drawdown and the longest losing streak for each. The owner decides from that report.
  (This depends on the analytics tape/cube — it is a gating item on the analytics wave, NOT part of Lane 5.)

Risks (owner): Unverified whether this graded setup beats a flat 2% on the history — run the §7 backtest before real
money. With the first entry capped at 35%, a tight-stop A setup like REFEX puts ₹3.2k at risk, not ₹4.5k: the cap, not
the 3% budget, sets the size. The add-on is what takes it to about 50%, and only after the trade has moved 1R in your
favour. 10 straight losses at 3% cost about 26% of the account; the brake cuts risk once 10% below peak, but only if
`currentCapital` is kept up to date in Settings.

**Note**: rev 1's "keep 50% combined cap → addShares 7" orchestrator decision is SUPERSEDED by this revision
(first-entry 35% / combined 50% → addShares 72; standard → 0).
