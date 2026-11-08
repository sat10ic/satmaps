# Edge Engine Design — SatMaps for one trader

**Date:** 2026-10-26 · **For:** the owner's own use, not a product · **Builds on:**
- `W3_SPEC_REGIME_SNIPE_ENGINE_2026-10-26.md` (in build)
- `W3_SELECTION_DEBATE_2026-10-26.md` §9 (evidence)
- `BUILD_GRAPH_POLYMORPHIC_OVERHAUL_2026-10-26.md`

**Questions answered here:**
- How to snipe EPs and SIPs better in this market.
- Whether the current workflow and polymorphic engine are good enough.
- How to make the analytics and visuals detect institutional presence; why high RS and strong themes often don't move; how to catch a theme surging silently.
- What to test later.

> *Assumption: "SIPs" = **Stocks In Play** (names with a catalyst or abnormal participation today). §5 covers them; §6 covers IPOs in case you meant those. Tell me if wrong.*

---

## 0. Bottom line

1. **The current plan is a sound skeleton, not yet an edge engine.**
   - What is right: regime-first decisions, evidence-gated rules, fail-closed data handling, and a live ledger.
   - What is missing: it sees only price bars. The one proven edge (leader pullbacks 1–2 days after a flush) has thinned to about +0.03–0.05R in 2025–26. Every other mechanical bar pattern tested at about 0 after costs.
2. **Edge in India is most likely in information the bar doesn't show:**
   - who is buying (delivery, ticket size, late-session VWAP, bulk/block deals, F&O open interest);
   - what happened (catalyst quality and timing);
   - when (regime, which we already have);
   - and how *you* execute (your own entry and exit leaks).
3. **The data is already on disk, or one scrape away.** Every bhavcopy already carries:
   - `AVG_PRICE`, the exact day VWAP;
   - `NO_OF_TRADES`, which gives ticket size;
   - `DELIV_QTY`, the delivery quantity.

   NSE's `CLOSE_PRICE` is the **VWAP of the last 30 minutes**, so `CLOSE` vs `AVG_PRICE` measures late-session buying from end-of-day data alone.

   None of these feed a decision today, and `bhav_store.py` doesn't even read them.
4. **Make the engine a hypothesis machine.**
   - Every analytic is registered with an evidence status: PROVEN / PROMISING / UNTESTED / REJECTED.
   - Only PROVEN analytics can make a stock ACT. PROMISING ones can rank.
   - The tests in §10 promote or demote analytics over time.

   That is what "polymorphic" should mean for one trader: the engine changes shape as evidence about *this* market and *your* trading accumulates.

---

## 1. What the evidence already says

| Finding | Source |
|---|---|
| Generic pullbacks, coils, anticipation entries, snapbacks, stacked filters: ≈ 0 to −0.1R net, period A | `snipe_stack_2026-10-26_v2.*` |
| EP day-1 / dEP flag / dEP reclaim, 5 years (11k events) + Q1 FY27 catalysts: ≈ 0 to −0.05R | `ep_dep_study_2026-10-26.*` (independently re-simulated: −0.023R) |
| Circuit-locked EPs +0.13R on paper; day-2 open entry −0.12R. The edge sits in what you can't buy | same |
| **LP 1–2 days after a market flush: +0.24R, N 1,930, CI [+.10, +.40]; 2025 +0.05, 2026 +0.03** | `regime_cells_2026-10-26.*` + my past-only re-derivation |
| RS63 IC weakly +; **RS acceleration IC − (t −2.7 to −3.3)**; ADR/ADRMAX ≤ 0; theme breadth (n ≥ 10) +; theme leader flag −; co-coil ≈ 0 | `factor_ic_2026-10-26_v2.*` |
| The LP edge is **relative**: it is positive against the median stock, while absolute R is ≈ 0 in a falling year | regime cells, hedged-R table |

**Implication:** price-bar geometry is close to fully priced. The next edge has to come from new information or better timing. More bar patterns won't do it.

---

## 2. Why the familiar signals fail in India (the logic)

### 2.1 rVol misleads more here than in the US
- **Volume ≠ ownership change.** Total volume mixes delivery (shares that changed owner overnight) with intraday squaring-off. In active names, especially F&O stocks, intraday churn dominates, so rVol spikes on activity, not accumulation.
- **Delivery can be non-directional in F&O names.** Cash-futures arbitrage buys cash shares (they count as delivery) and sells futures. A delivery spike with rising futures OI, a flat price and a rich basis is likely arbitrage, not conviction. *(Mechanism: Certain. Size per stock: Unverified, test T35.)*
- **Calendar distortions:**
  - F&O expiry days;
  - index-rebalancing days (passive baskets);
  - MSCI/FTSE rebalance closes;
  - block-deal windows;
  - F&O-ban periods;
  - the result day itself.

  These produce volume that carries no edge, so they need masking or annotation.
- **Circuit microstructure.** A cash smallcap locked at the upper circuit shows *low* volume because no one sells. A stock "breaking out" on huge volume with a weak close is often being sold into. Raw rVol reads these backwards.
- **Time of day.** Indian volume is U-shaped. A raw 9:30 rVol overstates early activity, so an intraday rVol must be normalised against each stock's own time-of-day volume curve (needs Dhan intraday history).

**Fix:** stop asking "how much volume" and ask "**whose volume, and did price accept it?**" See §3.

### 2.2 Why high RS often doesn't produce the next move
- RS is a record of past demand. A move needs **fresh** demand to exceed **supply**, and an extended leader has supply built in: recent buyers sitting in profit. That is why RS acceleration and the theme-leader flag test **negative**. Strength that just happened tends to revert over 5 days.
- RS earned the wrong way is fragile. High RS can come from:
  - (a) a gap on news, overnight, often retail;
  - (b) beta in a bounce, which is borrowed strength;
  - (c) churn days with low delivery.

  Only RS earned on **delivered, late-session, big-ticket buying** reflects ownership changing hands.
- **So rate RS by quality, not level** (§3.2): fresh vs spent, earned vs borrowed.

### 2.3 Why strong themes often don't move
- "Strong" (high median return) is a lagging state. By then the theme is often **crowded**:
  - its turnover share is at a high;
  - small tickets are rising (retail arriving);
  - laggards spike in sympathy.

  Crowded themes mean-revert.
- The tradable phases are **accumulation → ignition**, before strength shows. Those phases are visible in participation data (delivery, ticket size, coordination), not in returns.

### 2.4 A theme surging silently: the smart-money signature
Institutions build sector exposure in **baskets**:
- MF sector and thematic funds deploying new money;
- ETF creations;
- FPI country/sector allocations.

A basket purchase leaves a distinctive one-day fingerprint across a theme:
1. **Many members up modestly together.** The mean is positive and dispersion is low; it isn't one name spiking.
2. **Theme turnover share jumps** relative to its own history.
3. **Delivery value and ticket size rise across members.**
4. **Members close above day VWAP, and `CLOSE` (last-30-min VWAP) is above `AVG_PRICE`.** Baskets are often completed into the close.
5. **No news:** no results or announcements for the members, and not an index-event day.

Item 5 is what makes a surge *silent*, and silent surges are the ones the crowd hasn't priced. Thematic MF **NFO money** (from AMFI) gets deployed over the weeks after an NFO closes, which is a predictable flow into that theme's names. *(Mechanism: Likely. Test T13/T16.)*

---

## 3. New analytics

### 3.1 Footprint engine: Reactor v2, signed and normalised to each stock's own history

Per stock per day, all from bhavcopy, history back to 2010:

| Feature | Formula | Reads as |
|---|---|---|
| `DVz` delivery value z | z of ln(`DELIV_QTY` × `AVG_PRICE`) vs own prior 60d | real ownership transfer, in ₹ (not %) |
| `SVz` speculative value z | same on (`TTL_TRD_QNTY` − `DELIV_QTY`) × `AVG_PRICE` | churn |
| `Tz` ticket-size z | z of ln(`TURNOVER_LACS` / `NO_OF_TRADES`) vs own 60d | big-order participation |
| `LS` late strength | (`CLOSE` − `AVG_PRICE`) / `AVG_PRICE` ÷ ADR20% | last-30-min buyers vs the day |
| `VW` close vs VWAP | (`CLOSE` − `AVG_PRICE`) / (H − L) | who controlled the day |
| `DCR` | (C − L) / (H − L) | close location |
| effort vs result | max(`DVz`, `Tz`) against \|ret\| / ADR | absorption vs distribution |
| F&O overlay | Δ futures OI × sign(Δ futures price); basis | long build-up / short cover / short build-up / long unwind; arbitrage flag |

**Daily class** (provisional cut-offs, decile-tested in T04):
- `ACCUMULATION`: ret > 0, DVz ≥ 1, LS ≥ 0, DCR ≥ 0.55.
- `ABSORPTION`: DVz or Tz ≥ 1.5, |ret| ≤ 0.5 ADR, DCR ≥ 0.6, open below the prior close.
- `DISTRIBUTION`: DVz or Tz ≥ 1.5, and either DCR ≤ 0.35, or an upper wick ≥ 50% of range with LS < 0.
- `CHURN`: SVz ≥ 1.5 with DVz < 0.5.
- `QUIET`: everything else.

For F&O names, discount delivery when the arbitrage flag is on.

**Stealth accumulation** (10–20 day pattern):
- DV trending up;
- Tz trending up;
- ADR5/ADR20 < 0.8;
- price inside a ±1 ADR band;
- mean LS > 0.

This is quiet buying before a move, the "early tell" the docs were after. It shows in *participation*, not in RS acceleration, which tested negative.

**Exact anchors.** Daily VWAP is exact, so **anchored VWAP is exact too**: Σ(`AVG_PRICE` × qty) / Σ qty from the EP day, listing day or base low. This replaces the typical-price approximations in `build_ep.py` and `build_ipo.py`.

### 3.2 RS quality, instead of RS level

| Analytic | Definition | Role |
|---|---|---|
| RS63 percentile | kept; weakly positive | rank |
| `RS_fp` footprint-earned share | excess return on ACCUM/ABSORB days ÷ total excess, over 63d | earned vs churned |
| `RS_id` intraday share | RS from open→close returns vs close→open gaps | drift vs news/retail gap *(Lou-Polk-Skouras 2019 found US momentum accrues overnight; India untested: T08)* |
| `RS_cons` consistency | share of the last 13 weeks with positive excess | steady vs one spike |
| stretch percentile | (C − EMA21)/ADR against own 250d | spent vs fresh |
| overhang | price vs AVWAP60 (exact) in ADR units | holders in profit = supply |
| β⁺ / β⁻ | up/down capture | borrowed vs owned strength |

**RS state** per stock:
- `FRESH-EARNED`: RS63 high, not stretched, RS_fp high, a recent pullback. **The snipe zone.**
- `SPENT`: stretched, distribution in the last 5 days.
- `BORROWED`: high β⁺ during an index bounce, low RS_fp.
- `LAGGARD`.

### 3.3 Theme lifecycle and seismograph

Per theme with n ≥ 5 liquid members (n < 10 flagged and shown as k/n, never as %):
- turnover share z;
- aggregate DVz and Tz;
- breadth20 and its 5d change;
- accumulation breadth (% of members ACCUM/ABSORB today, and over 5 days);
- **coordination** = mean member return ÷ dispersion;
- median stretch;
- follow-through rate;
- small-ticket share trend (retail crowding);
- news count from filings.

| State | Signature (provisional) |
|---|---|
| DORMANT | turnover share below normal, breadth < 40%, no accumulation |
| **ACCUMULATING** | price flat (±1 theme-ADR over 10d), DV share rising, accumulation breadth ≥ 30% over 5d, Tz > 0 |
| **IGNITING** | breadth20 +25 pts in 5d, or turnover share z ≥ 2 with high coordination and accumulation breadth ≥ 30% today |
| TRENDING | breadth20 ≥ 60, follow-through ≥ 0.6 |
| CROWDED | turnover share z ≥ 2 for 10d, median stretch > 80th pct, small tickets rising, laggards spiking |
| DISTRIBUTING | ≥ 30% of members with distribution in 5d while the theme is within 5% of its 60d high; breadth falling |

**`SILENT_SURGE` flag:** an IGNITING-type day plus mean LS > 0 across members, plus **no member catalyst** in the last 2 sessions, plus not an index or expiry event day. **`NFO_FLOW` marker:** a thematic fund's NFO closed within the last 8 weeks (AMFI).

### 3.4 Catalyst layer
- **Results** (earningspulse.ai):
  - filing timestamp gives the day-1 anchor (an After filing → the next session);
  - quality label;
  - growth fields if the feed carries them;
  - the summary image/PDF goes to the LLM catalyst forensic (core beat vs one-off, margin quality).
- **Announcements:** NSE/BSE order wins, capacity, approvals.
- **Institutional prints:** NSE/BSE **bulk & block deals**. Buyer and seller names are classified (MF / insurer / FPI / prop / individual / unknown) through a hand-kept name map, because self-use allows opinionated curation.
- **Insiders:** SEBI PIT disclosures (promoter open-market buys, pledge release); SAST.
- **Passive and structural events:**
  - index inclusion announcements;
  - ASM/GSM **exits** and price-band widening, which open the stock to more participants;
  - buybacks, QIPs, preferential allotments to named institutions.

---

## 4. EP sniping: where edge can still be

Mechanical EP is ≈ 0, so these hypotheses add **information**, not geometry:

| # | Hypothesis | Why it could work | Test |
|---|---|---|---|
| H-EP1 | **Institutionally confirmed EPs** (day-1 DVz ≥ 2, Tz ≥ 2, LS > 0, close ≥ VWAP) beat retail EPs (small tickets, close < VWAP, `CLOSE` < `AVG_PRICE` = sold all day) | separates sponsorship from gap-and-distribute | T17 |
| H-EP2 | **Catalyst quality**: core-operations beat with margin expansion beats one-off/other-income beats | the drift needs institutions to re-rate the stock, and one-offs don't get re-rated | T18 (prospective) |
| H-EP3 | **Leader + catalyst** beats **neglect + catalyst** in a bear tape | Bonde's neglect thesis is a bull-market idea; in chop, already-owned names get the follow-through | T21 |
| H-EP4 | **Tradable slice of the locked-circuit edge**: day 2 opens inside the band and reclaims day-1 exact VWAP on big tickets | the paper edge is in locked names; this captures the part you can actually buy | T19 |
| H-EP5 | **F&O EPs with futures long build-up** on days 1–3 | institutions express conviction in futures | T20 |
| H-EP6 | **Pre-open read** for After filings: IEP gap + buy/sell quantity imbalance at 9:08 | the first institutional vote, before 9:15 | T23 (prospective, live capture) |

**Execution:** the evening plan says *which EPs are eligible*. The morning live layer (Dhan) says *go or no-go* (pre-open, first-15-minute time-normalised rVol, holding above intraday VWAP). Exits stay fast: time stop, or sell into the day-2/3 extension.

---

## 5. Stocks In Play (SIP) sniping

**Evening SIP list:** tomorrow's names with a reason to move, ranked by **in-play score** = catalyst weight × footprint × liquidity × regime multiplier.

| Catalyst | Weight (provisional) |
|---|---|
| Results (After, today) | 3 |
| Bulk/block buy by MF/insurer/FPI | 3 |
| Order win / material announcement | 2 |
| Promoter open-market buy / pledge release | 2 |
| Theme `SILENT_SURGE` member with own ACCUM day | 2 |
| 52-week high on an ACCUM day | 2 |
| Index inclusion announced | 2 |
| ASM/GSM exit, band widened | 1 |
| F&O OI spike with long build-up | 1 |

Footprint multiplier: ACCUM/ABSORB ×1.5 · QUIET ×1 · CHURN ×0.5 · DISTRIBUTION ×0. Circuit-locked names are marked **UNBUYABLE** and get a day-2 plan instead.

**Morning strike panel** (Dhan live, 9:00–9:45):
1. **Pre-open (9:00–9:08):** IEP gap vs ADR, buy/sell quantity imbalance.
2. **9:15–9:30 opening range:** time-normalised rVol (against the stock's own minute-volume curve built from Dhan intraday history), price vs intraday VWAP, range width vs ADR.
3. **Go / no-go** plus a pre-computed size. **Day-trade-to-swing rule:** if the stock closes strong (`CLOSE` > `AVG_PRICE` and DCR ≥ 0.6), hold as a swing with a time stop; otherwise exit the same day. That lets "enter early, exit quickly" use cheaper intraday costs when the move fails. *(Cost model per your Dhan charges: Unverified, see §8.)*

---

## 6. IPOs, if that is what "SIPs" meant

- **Exact listing-day AVWAP** from `AVG_PRICE` as the master anchor.
- **QIB subscription multiple and anchor-book quality** (named MFs vs unknown funds) from the issue's subscription data. That is the institutional vote before listing.
- **Lock-in calendar:** anchor 30/90 days, pre-IPO 6-month cliff (SEBI text to verify), with the footprint on unlock days. **Absorption** of unlocked supply (ABSORPTION class on the unlock day) followed by a reclaim of the unlock-day VWAP is the setup.
- Gates remain IPO-specific (no 200-DMA logic).

---

## 7. Is the engine good enough? Upgrades

| Gap today | Upgrade |
|---|---|
| Sees only OHLCV | Footprint + catalyst + institutional-event layers (§3) |
| One thin proven edge | Feature registry and test pipeline (§10) to find and promote more edges; the LP-post-flush edge gets the footprint filter test first (T31) |
| Rules hard-coded; status implicit | **Feature registry** `design/data/feature_registry.json`: id, formula, source, status (PROVEN / PROMISING / UNTESTED / REJECTED), allowed role (gate / rank / display), evidence link, last tested. The engine reads it; the UI shows each metric's status as a badge |
| No intraday confirmation | Dhan morning strike panel (§5) |
| Ignores *your* leaks: late entries, late exits, micro-size, over-trading | **Personal layer** (traderlog integration):<br>• match your fills to signals; measure entry lag (sessions and ADR from plan), exit lag vs time stop, size vs plan;<br>• your personal expectancy by setup type, and the outcomes of signals you skipped;<br>• nudges: "time stop due on X today", a pre-computed position size, a daily trade cap |
| 9 generic tabs | **One evening Command screen + one morning Strike panel.** Everything else becomes a drill-down (owner rule: subtract before add; one no-scroll daily screen; screens follow the scan/entry/size/manage/exit workflow) |
| Feeds silently stale | Freshness registry per feed; stale feeds fail closed and show it on the screen |

**What self-use (not SaaS) lets us do:**
- Calibrate to *your* account (₹1.5L, so a ₹3–10 Cr ADTV name is easily tradable; T34 tests whether that tier holds edge institutions can't reach).
- Use *your* broker cost table and *your* fills.
- Use opinionated name maps (which bulk-deal buyers count as smart money).
- Scrape sites you're entitled to, at polite rates with caching.
- Keep no generic onboarding and accept strong defaults.
- Learn from which signals you take or skip, and whether skipping helps.

---

## 8. Data feeds to add

| Feed | Fields | Cadence | Status |
|---|---|---|---|
| Bhavcopy extension (`bhav_store.py` FULL map) | `AVG_PRICE`, `NO_OF_TRADES`, `DELIV_QTY`, `LAST_PRICE` | daily | **already in every `sec_bhavdata_full` file (verified 10-23 header)**; just not read |
| NSE F&O bhavcopy | futures/options OI, settle price, contracts → OI change, basis | daily | new |
| NSE participant-wise OI | FII/DII/Pro/Client index futures and options positions | daily | new (regime context only, T30) |
| NSE + BSE bulk & block deals | client name, buy/sell, quantity, price | daily | the old ChartsMazeExtract feed is stale since 09-03; replace with direct NSE/BSE |
| NSE corporate announcements, PIT insider, SAST, pledge | category, filer, quantity, mode | daily | new |
| earningspulse.ai results | `filing_day`, `timing`, `quality`, growth fields, summary | per filing | exists (`ep_earnings.jsonl`) but **stale since 09-21**; restore, and build multi-season history going forward |
| AMFI | monthly scheme portfolios (MF holding change per stock); NFO collections by category | monthly | new |
| Shareholding pattern | promoter/FII/DII % by quarter | quarterly | new |
| IPO data | subscription by category, anchor allocation names, listing date | per IPO | IPO identity list is stale (F6) |
| Index events | inclusion/exclusion announcements and effective dates | event | manual list + NSE indices notices |
| **Dhan API** | intraday history (time-of-day volume curves, intraday VWAP, ORB tests); live feed (LTP, volume, depth) for the morning panel; option chain for F&O names | intraday / live | `barfi_15m.py` already imports `chartforge/tools/dhan_history`; extend. *(API limits/fields: verify against Dhan docs.)* |

Credentials come only from `.env`. The Fyers token appears expired since 10-04; Dhan becomes the primary live source.

---

## 9. Visuals that show who is behind the move

Design rules (owner): advanced and attractive but low-load; one no-scroll daily screen; every analytic gets a visual and motion; newsprint + Electric Blue, 11px floor; never regress Flow/Breadth/treemap/RRG.

| Visual | What it shows at a glance |
|---|---|
| **Footprint strip** (under every price chart, 20–60 days) | one glyph per day: colour = class (accumulation / absorption / distribution / churn / quiet), height = DVz, dot above or below = late strength (`CLOSE` vs VWAP). "Who has been buying" in two seconds |
| **Exact AVWAP rails** | event, listing and base-low AVWAPs from real daily VWAP; bands at ±1 ADR |
| **RS quality map** | x = RS63 pct, y = footprint-earned share, bubble = stretch; quadrants FRESH-EARNED / SPENT / BORROWED / LAGGARD; 10-day comet tails |
| **Theme seismograph** (Command screen centrepiece) | a horizon chart, one row per theme, last 60 days, intensity = anomaly score. Silent surges glow with a "no news" marker; the lifecycle state sits at the right edge; NFO-flow markers |
| **Theme lifecycle board** | themes laid out DORMANT → ACCUMULATING → IGNITING → TRENDING → CROWDED → DISTRIBUTING, with 5-day transition arrows animated |
| **Regime clock** | FLUSH / STRIKE / RECOVERY / NORMAL, days since flush, live-ledger edge sparkline with CI band |
| **Snipe card** | price + AVWAP rails + footprint strip + plan ruler (entry / stop / time-stop date / room) + an evidence badge per metric |
| **In-play board** | evening SIP list; in the morning, live state per name (pre-open gap, ORB status, time-normalised rVol gauge, VWAP hold) |
| **Personal mirror** | your entry lag and exit lag distributions, expectancy by setup, outcomes of skipped signals |

The Command screen holds: regime clock · exits due · snipe list (ACT/STALK) · SIP list · top 5 seismograph themes · open risk. All other screens are drill-downs.

---

## 10. Testing menu (to run later)

**Pre-registered pass bars:**
- **Trade rules:** N ≥ 100; net R after your actual cost model with CI95 lower bound > 0; positive in both halves **and** in 2025-10 → present; must beat the baseline rule in a paired comparison.
- **Features:** period-A IC with Newey-West t ≥ 2; same sign in bull period B (or a stated regime-specific reason); must add value over the existing rank (ablation).
- **Bookkeeping:** log every test in `tools/experiment_ledger.py` with the count of tests run; hold out the most recent 3 months for confirmation.

| ID | Hypothesis | Data | Priority |
|---|---|---|---|
| **T31** | **Footprint filter (DVz/Tz/LS) rescues the post-flush LP edge in 2025–26** | bhav ext | **P1** |
| T01 | Delivery-value z predicts fwd 5/10d excess and LP/EP trade R | bhav ext | P1 |
| T02 | Ticket-size z, same | bhav ext | P1 |
| T03 | Late strength (`CLOSE` vs `AVG_PRICE`) and LS streaks predict | bhav ext | P1 |
| T04 | Footprint classes: fwd returns + transition matrix; tune cut-offs by decile | bhav ext | P1 |
| T05 | Stealth accumulation pattern → 10/20d fwd and breakout follow-through | bhav ext | P1 |
| T06 | Reactor v1 vs signed Reactor v2, head to head | bhav ext | P1 |
| T07 | Exact AVWAP anchors improve dEP-B / IPO reclaim R vs typical-price AVWAP | bhav ext | P1 |
| T08 | Overnight vs intraday RS decomposition | bhav | P1 |
| T09 | RS_fp and RS_cons add value over RS63 | bhav ext | P1 |
| T10 | RS state (FRESH-EARNED / SPENT / BORROWED) → LP R by state | bhav ext | P1 |
| T11 | Overhang (price vs AVWAP60) → breakout follow-through | bhav ext | P2 |
| T12 | Theme lifecycle state → next 10d theme return and member LP R | bhav ext + theme map | P1 |
| T13 | SILENT_SURGE → theme fwd 1/3/5/10d; silent vs with-news | bhav ext + filings | P1 |
| T14 | Coordination (low dispersion, positive mean) → theme fwd | bhav | P1 |
| T15 | Crowding signature → negative fwd (avoid list) | bhav ext | P2 |
| T16 | Thematic NFO flow window → theme fwd | AMFI | P2 |
| T17 | Institutionally confirmed EP vs retail EP | bhav ext | P1 |
| T18 | Catalyst quality / forensic class → EP R | earningspulse (prospective) | P2 |
| T19 | Locked-UC day-2 tradable slice | bhav ext | P2 |
| T20 | F&O EP with long build-up | F&O bhav | P2 |
| T21 | Leader + catalyst vs neglect + catalyst in a bear tape | bhav + earnings | P1 |
| T22 | SIP in-play score → next-day and 5d R (daily approximation first) | multiple | P2 |
| T23 | Pre-open IEP gap + imbalance → day outcome | live capture (prospective) | P3 |
| T24 | Time-normalised first-15-minute rVol → day/swing outcome | Dhan intraday history | P2 |
| T25 | Bulk/block buys (sells) by MF/insurer/FPI → fwd 5/20d | deals feed | P2 |
| T26 | Promoter/insider open-market buys → fwd 20/60d | PIT feed | P2 |
| T27 | MF monthly holding increase → fwd 1–2 months | AMFI | P3 |
| T28 | ASM/GSM exit, price-band widening → fwd | surveillance history | P2 |
| T29 | Index inclusion announcement → fwd to effective date | events | P3 |
| T30 | FII index-futures long ratio sharpens FLUSH/STRIKE timing | participant OI | P2 |
| T32 | Per-stock time stop N (burst anatomy) vs fixed 3 | bhav | P2 |
| T33 | **Your fills: cost of late entry / late exit in R; your expectancy by setup** | traderlog | **P1** |
| T34 | ₹3–10 Cr liquidity tier + footprint filter (a small-account edge) | bhav ext | P2 |
| T35 | Expiry/rebalance-day masking and the arbitrage flag improve footprint signals | F&O bhav + calendar | P2 |

---

## 11. Build sequence (adds to the build graph)

1. **W3, in build:** regime engine + LP snipe list + live ledger. The `footprint()` hook is already requested.
2. **W4a feeds:** bhavcopy field extension (cheapest, highest value) → F&O bhavcopy → bulk/block deals → earnings restore → PIT/announcements → AMFI → IPO data. Each feed gets a freshness entry.
3. **W4b analytics:** footprint engine (Reactor v2), RS quality, theme lifecycle + seismograph + SILENT_SURGE, catalyst layer, SIP list.
4. **W4c feature registry** + evidence badges. The engine gates on registry status.
5. **Tests P1** (T31, T01–T10, T12–T14, T17, T21, T33) as each feature lands; promote or demote in the registry.
6. **W5 live layer:** Dhan morning strike panel (pre-open, ORB, time-normalised rVol), exit alerts, trade cap.
7. **W6 personal layer:** traderlog integration, personal mirror.
8. **W7 visuals:** Command screen and drill-downs; screenshot review against the wireframes.

---

## 12. Risks
- Many hypotheses will fail. That is expected, and the registry and pass bars stop failures from reaching decisions.
- Delivery data in F&O names is contaminated by arbitrage; the arbitrage flag (T35) is required before trusting DVz there.
- Scraped feeds break. Freshness fail-closed is mandatory, and every external fact here (Dhan limits, block-deal rules, SEBI lock-in text) needs verifying before code depends on it.
- Survivorship and unadjusted prices affect all historical tests. `adr.py` handles splits for ADR only; tests need the same guard.


---

## 13. Worked example — sugar / dairy / tea (owner's case, verified 2026-10-26)

**What SatMaps showed (10-16 payload):**
- Sugar ranked #8 of 185 on 5d (+6.4% money-weighted, 79% up) and #9 on 1M (+14.4%), but was labelled `NEUTRAL`.
- The visible top-5 was taken by 1–2-stock "themes" (Dealers-CV n = 1, Web media n = 1, Precious Metals n = 2).
- Screens have been stale since 10-16 because the refresh fails on memory.

**What the raw NSE data shows (to Fri 10-23):**
- **Sugar:** a real cluster. UTTAMSUGAR +32% / 20d (₹13 Cr/day), DCMSRIND +31%, MAWANASUG +21%, AVADHSUGAR +18%. Group median 20d +0.8% vs market −11.7%. Leaders then fell 6–14% in the last 5 sessions.
- **Dairy:** ran earlier. MILKYMIST +47% / 40d, PARAGMILK +16% / 40d, then −17% / −20% over 10d.
- **Tea:** the movers were illiquid (TERAI, DTIL < ₹0.1 Cr/day; MCLEODRUSS ₹1.7 Cr). Only 3 liquid tea names.
- **IT:** the other October cluster (20d −0.5% vs market −11.7%).

**Prototype anomaly score** (raw bhavcopy: coordination + turnover-share z + accumulation breadth + late strength; `scratchpad/theme_probe.py`):
- Sugar ranked #8 / #3 / #5 of 88 groups on 10-05 / 10-12 / 10-21.
- IT ranked #1 on 10-09, 10-13 and 10-16.

**Lessons, now built into the Cluster Radar:**
- Group lists require ≥ 5 liquid members; 2–4 member groups go to a separate micro-cluster list.
- Rank by anomaly vs the group's own history, not by return level.
- Super-themes across buckets (Agri & Rural Staples), plus data-driven emergent clusters.
- An illiquid lens with warnings.
- EMERGING → ACTIVE → COOLING → EXIT_WATCH states with alerts.
- Leaders show pullback-entry distance and a "chasing" flag.

**New tests:**
- **T36:** cluster EMERGING → (a) buy leaders next day vs (b) buy the leaders' first pullback to EMA21 vs (c) skip. Net R, the T-series pass bars.
- **T37:** the value of EXIT_WATCH. R saved vs holding to time stop / 5d / 10d on cluster members; false-exit rate.
- **T38:** super-theme and emergent-cluster lenses vs sub-industry lens. Which lens flags first, and which flag predicts the next 5–10d group excess return.


---

## 14. Position Copilot — dynamic exits instead of static rules (owner's APOLLO case, 2026-10-26)

**Correction to §7/§10:** `traderlog/` tracks *other traders'* posted positions (17 handles, `positions` / `position_events`). It does **not** hold the owner's fills. The owner's positions, trades and orders come from the **Dhan API** (`DHAN_CLIENT_ID` / `DHAN_ACCESS_TOKEN` in `.env`). T33 and the personal layer read Dhan. *(Endpoint names and token expiry: verify against the Dhan docs.)* Telegram credentials also exist (`TELEGRAM_BOT_TOKEN`, `TELEGRAM_CHAT_ID`), so the alert channel is ready but off until the owner enables it.

**Guardrail from the owner's own record** (memory: 420-trade broker audit): his verified leak is **late exits** (86 late exits ≈ −₹4,381; one unmanaged −91% position). The copilot exists to tell **noise from damage**. It is not a licence to hold. Every hold-through has a hard catastrophic stop and a 3-session expiry, and a `DISTRIBUTION` read makes the copilot nag the exit the same day. Positions may also sit at **Zerodha** (only Dhan credentials exist), so a CSV import or a Kite subscription is needed for those. Owner decision.

### 14.1 The case, as data (to Fri 10-23; the 10-26 move is unconfirmed until the bhavcopy publishes)

| | Reading |
|---|---|
| Price | 429.00 (10-16) → 374.75 (10-23): −12.6% in 4 sessions; −14.6% from its 60d high |
| Market median, same days | ≈ −7.5% (the flush week). With APOLLO's high beta, most of the drop is market-explained |
| Ticket-size z on the down days | −1.4 / −2.1 / −2.0. **Small tickets: retail-sized selling** |
| Delivery-value z | +0.3 / −0.6 / +0.6. **No delivery-heavy distribution** |
| Late strength (last-30-min VWAP vs day VWAP, ADR) | −0.64 on 10-21 (late selling), **+0.14 on 10-23 (first late support)** |
| Precedent in the same stock | 09-15: −8.4% on delivery z +2.1, close at the low, late strength −1.17. A heavier dump, and it was still back above 400 within 5 sessions. **Shakeout-prone character** |
| Event | results imminent (owner: "earnings call last week"). Our results feed is stale since 09-21, so the tool didn't know |

**What a static rule does:** a stop at −1R or below the base low gets hit, and you sell into a beta flush, on retail-sized selling, right before the event.

**What the dynamic lens says:**
- The damage is mostly market.
- The sellers are small and there is no distribution.
- Late support has appeared.
- It is a flush week. The evidence (§1) shows the 1–2 sessions *after* a flush are the best time to own leaders, not to sell them.
- Results are imminent, so **the stop isn't the risk control; position size is**, because results gap through stops.

Verdict for Friday: **HOLD-REDUCED or HOLD with a catastrophic stop, plus a reclaim add-back trigger. Not EXIT.**

**Hindsight warning:** one bounce proves nothing. In the same week PARAGMILK and the sugar leaders kept falling. This must be a tested policy (T39–T43) with a hard left-tail cap, never "it'll come back".

### 14.2 Daily per open position

| Lens | Computation | Source |
|---|---|---|
| **Damage attribution** | stock return vs market median and theme over the drawdown days, beta-adjusted → idiosyncratic damage in ADR | `footprint.decline_forensics` |
| **Decline footprint** | down days' ticket z, delivery z, DCR, late strength → `BETA_FLUSH` / `RETAIL_SHAKEOUT` / `DISTRIBUTION` / `MIXED` | `footprint.py` |
| **Structure** | thesis level (base low / setup stop), exact AVWAP from entry and from base low, SMA50; close vs those | bhavcopy `AVG_PRICE` |
| **Event clock** | days to results (NSE board-meeting intimations give the date in advance), this stock's historical results-day gap distribution | announcements feed + bhavcopy history |
| **Character** | the stock's own shakeout habit (how often it undercut the base or EMA21 by ≥ 1 ADR and reclaimed within 3 sessions); MAE distribution of its past winning swings → stock-specific stop width | bhavcopy history |
| **Theme / regime** | Cluster Radar state of its group (ACTIVE / COOLING / EXIT_WATCH); market regime (FLUSH / STRIKE / …) | radar + `regime.py` |
| **Trade state** | current R, MAE, MFE, give-back from MFE, days held vs time stop | Dhan positions + ledger |

### 14.3 Decision states (provisional; every hold-through has a defined maximum loss and an expiry)

| State | Rule |
|---|---|
| **EXIT** (always honoured) | close below the catastrophic level (thesis level − 1 ADR, or 2R from entry, whichever is tighter) **or** a `DISTRIBUTION` decline with idiosyncratic damage ≥ 1.5 ADR **or** theme EXIT_WATCH while the stock is below SMA50 |
| **TRIM ½ + RECLAIM watch** | trading stop breached **but** the decline is `BETA_FLUSH` / `RETAIL_SHAKEOUT`, the regime is FLUSH, and the theme is not EXIT_WATCH. Add back on a reclaim of the prior-day high or day VWAP with late strength > 0. **Time box: no reclaim in 3 sessions → EXIT** |
| **HOLD-WATCH** | no breach, but the decline footprint is worsening or an event is ≤ 3 sessions away. Shows the pre-event choice (§14.4) |
| **HOLD** | thesis intact, no adverse footprint |
| **TAKE PROFIT** | tranche 1 at +1R / first supply; tranche 2 at the stock's own stretch percentile; trail the runner. In chop, give back ≤ 50% of MFE |
| **RE-ENTER** | after an EXIT, a SHAKEOUT_WATCH reclaim trigger with an institutional footprint (late strength > 0, ticket z ≥ 0) |

### 14.4 Pre-results decision (stops don't protect through a results gap)

The copilot shows:
- this stock's last N results-day moves (median, 10th/90th percentile, worst);
- current R and the rupee loss at the 10th-percentile gap for the full, half, and zero size options.

The owner chooses. The tool never pretends a stop caps a gap. *(Results dates come from NSE board-meeting intimations, which the announcements feed must ingest.)*

### 14.5 Alerts
Nightly digest plus intraday (Dhan live): EXIT / TRIM / RECLAIM-ADD / TAKE-PROFIT / event-in-N-days. Telegram when enabled, toast, log. Each alert carries its reasons and its evidence status.

### 14.6 Tests (to run later; same pass bars as §10, plus a **left-tail cap**: the policy's 5% CVaR must not be worse than exit-at-stop)

| ID | Hypothesis |
|---|---|
| T39 | Soft-breach policy (TRIM ½ + reclaim add-back + 3-session time box) beats exit-at-stop and hold-with-catastrophic-stop for leader positions breached in FLUSH regimes with non-distribution footprints: net R, CVaR, max drawdown |
| T40 | The decline-footprint label (BETA_FLUSH / RETAIL_SHAKEOUT / DISTRIBUTION) predicts 5/10d forward return and the probability of a reclaim |
| T41 | A stock-specific stop width from its own past winners' MAE beats a fixed ADR stop |
| T42 | Pre-results hold / trim / exit by pre-event footprint and theme state; results-day gap distribution as the risk model |
| T43 | Selling held leaders on FLUSH days vs holding through the flush (cross-check with the post-flush LP evidence) |
| T44 | Give-back rule (≤ 50% of MFE in chop) vs time stop vs trail-prior-low |


---

## 15. Edge / Pitch / Risk / Execution check (owner-shared framework, 2026-10-26)

Mapped against the four-pillar frame (edge = what, pitch = when, risk = how much, execution = whether it matters):

| Pillar | SatMaps today | Gap → node |
|---|---|---|
| **Edge** (setup + probability + R:R, proven over a large sample) | LEADER_PULLBACK after a flush: N ≈ 2,000, +0.24R/trade, ≈ 51% win, 5 years; replayed in production. Most other setups tested ≈ 0 and were rejected | **Missing: "know its drawdowns before you trade it."** The ledger summary must show win %, avg win/avg loss, expectancy, **max drawdown in R, longest losing streak, and the worst 20-trade window** for the edge, per regime and per year. 2026 is the ugly stretch (−0.08R) and should be visible as such. → **W3.6 edge-stats panel** in the regime clock / LAB |
| **Pitch** (market state that cooperates; systematic checkboxes) | Regime engine FLUSH / STRIKE / RECOVERY / NORMAL; ACT only in STRIKE; live brake halves size when the last 40 trades are negative | Pitch checklist shown as ticks on COMMAND (flush detected · days since flush · breadth context · brake state) → W7-B |
| **Risk** (stop where the setup is proven wrong; size from stop and risk %; limits per trade/day/week/month/account) | Stop = 5d low (≥ 0.5 ADR); size = fixed rupee risk (AGGRESSIVE 1%), heat 5%, max 6 positions, 10% ADTV cap | **Missing: daily, weekly, monthly and account loss limits.** → **W6.2** loss-limit governor: provisional −2% day / −4% week / −8% month / −15% account from peak, as owner-set numbers. When a limit is hit, ACT turns to STALK, a message says why, and it resets on schedule |
| **Execution** (write down flaws and their trigger chains; a hard rule per trap) | Designed (§7 personal layer, §14 copilot); not built | Hard rules from the owner's verified leaks (broker audit): **late exits** → same-day EXIT nag plus a catastrophic stop; **over-trading** (~7/week, 64 same-day round trips) → a daily trade cap; **revenge re-entries** (27) → a re-entry cooldown after a stop-out unless a RE-ENTER signal fires; **micro-sizing** → pre-computed size, with a flag below ₹10k. → **W6.3 guardrails** |


---

## 16. Correction + polymorphic test protocol (owner, 2026-10-26; **run last, after the build**)

**Correction.** The 10-26 studies (`factor_ic`, `snipe_stack`, `ep_dep_study`, `regime_cells`) **pooled** stocks and regimes, with at most one-way slices, and **had no footprint data**. Their nulls mean "no edge on average across a mixed population", **not** "no edge". Status language changes everywhere:
- generic pullbacks, coils/anticipation, EP/dEP, snapback, chasing strength: **UNPROVEN (pooled ≈ 0)**, not REJECTED;
- RS acceleration and the theme-leader flag: **pooled-negative**, with conditional cells untested.

Main-screen placement (W7 §10) keeps them off COMMAND until a conditional cell proves out. They stay visible in RADAR / STOCK / LAB as context, with an UNPROVEN badge.

**Why pooled tests can mislead here.** NSE microstructure differs sharply across subpopulations:
- F&O names (no hard circuits, algo mean-reversion, arbitrage-contaminated delivery) vs cash smallcaps (circuit bands, operator flow);
- liquidity tiers;
- shakeout-prone vs clean-trending characters;
- institutional vs retail footprints;
- regime states.

An edge in one cell and an anti-edge in another cancel out when pooled.

### 16.1 Conditioning axes

| Axis | Levels |
|---|---|
| Regime | FLUSH · STRIKE · RECOVERY · NORMAL (+ breadth tercile) |
| Archetype | LP · generic pullback/reclaim · coil/anticipation · breakout · EP day-1 · dEP-A · dEP-B · EP_SPRING · IPO base · snapback |
| Stock character | F&O / cash · liquidity tier (₹1–3 / 3–10 / 10–50 / 50+ Cr) · ADR tier · circuit band (5/10/20/none) · wick-noise tercile · shakeout-prone flag |
| Footprint (day of signal and 5d) | ACCUMULATION · ABSORPTION · QUIET · CHURN · DISTRIBUTION; delivery-value z, ticket z, late-strength terciles; F&O OI class |
| Theme | lifecycle state · SILENT_SURGE · theme breadth tercile (n ≥ 10) |
| Catalyst | none · results (quality) · bulk/block by institution · insider buy · index event |

### 16.2 Guardrails against overfitting the cells
1. **Pre-register** the cell list and pass bars before running (logged in `tools/experiment_ledger.py`).
2. **Minimum N per cell** (≥ 100 trades for an ACT decision; 30–99 shown as "thin").
3. **Hierarchical / empirical-Bayes shrinkage** of each cell's mean toward its parent (archetype → archetype×regime → …), so small cells don't win by noise.
4. **Walk-forward:** fit cell selection on data up to t, evaluate on t+1…; final **holdout = the most recent 4 months**, untouched until the end.
5. **FDR control** (Benjamini–Hochberg at 10%) across all cells tested; report how many were tried.
6. **Stability:** same sign in both halves and in the holdout; net of the owner's broker costs; left-tail check (CVaR).
7. **Interaction, not just slices:** report 2- and 3-way cells (e.g. dEP-B × F&O × ACCUMULATION × STRIKE), not only one-way splits.

### 16.3 Output
A **polymorphic edge map**: a grid of cells with shrunk net R, CI, N and status. It feeds the feature registry. Only cells that pass become **PROVEN** and can drive ACT for **that cell only**. That is how the engine changes shape: the same setup is ACT in one regime/character/footprint combination and STALK in another.

**Sequencing:** all T-series tests (T01–T44) and this grid run **after** the build (footprint, radar, copilot, feeds, UI) is complete, per owner instruction.
