# V2 brief — HOLDINGS (overhaul v2 grammar pass)

Owner order 8 Nov 2026 22:50 (Opus designs and codes every screen), cloud executor brief `design/agent_briefs/_CLOUD_V2_EXECUTOR_COMMON_2026-11-09.md`. Designer + executor: claude-opus-5-5 (cloud). Written before code, 9 Nov 2026.

Markers: Certain / `Likely:` / `Assumption:` / `Unverified:`.

## 1. The one question

**"What do I do with what I hold at the open: hold, trim or exit?"**

The owner's own leaks are late exits and late entries (`.claude/memory/user-trader-profile.md`), so the per-position exit/trim verdict is the hero, drawn as a picture: every holding on its own track from the stop to the first sale, with where price sits today.

Three-second gate question: *Looking only at the picture, can I tell (a) whether anything must be sold at the open, (b) for each holding, how close price is to its stop versus its first sale, (c) how much room the account has left (loss limits, open risk, slots, entries), (d) what the exit rule is in tonight's mood?* In the real-data state (nothing held) the picture must say "nothing to sell" and show how a holding will appear and how to add one.

## 2. Premises checked against the payloads (9 Nov)

- Certain: `positions_copilot.json` asof 2026-11-08, `status` NO_POSITIONS, `positions` [], `exitedWatch` [], `alerts` []. `sources.manual.status` MISSING ("positions.json does not exist…"), `sources.dhan.status` OFF. `summary.message` carries the three ways to add holdings.
- Certain: the same file carries real account data that v1 never showed: `limits.pnl.{day,week,month,account}.{pct,limit_pct,used_fraction,hit}`, `limits.capacity.{open_positions,max_positions,slots_free,open_risk_pct,heat_limit_pct,risk_per_trade_pct,risk_per_trade_rs}`, `limits.{state,reason,capital,profile}`, `guardrails.trade_caps.{today,week}.{count,cap}`, `entries_left_next_session`, `next_session`, `guardrails.cooldown.{cooldown_sessions,active}`, `exit_nags`, `no_stop`, `nags`.
- Certain: `web/tools/copilot.py` emits each position as `{symbol, qty, avg_price, entry_date, planned_stop, setup, trade{close,ret_pct,pnl_rs,r_now,mae_r,mfe_r,days_held,give_back_frac}, levels{trading_stop, R_per_share, catastrophic{level,r_at_level,from_close_pct}, sma50,…}, damage{label}, decision{state, action, qty_action, headline, reasons[], hold_through, exit_nag, exit_policy{primary,hover,router_state,version}}, take_profit, event{sessions_to}}` (`copilot.py:1044-1148`, `decide()` `:766-946`).
- Certain (contract mismatch, display-side fix only): v1 `HoldingsBody` reads `positions[].exit_policy` (`TonightView.tsx:191-194`) but the producer nests it at `positions[].decision.exit_policy` (`copilot.py:945`); v1 would print "Exit plan not built yet" for every real holding. v2 reads both places. `positions[].size` and `positions[].entry_state` are never emitted by the producer (ASK LOCAL).
- Certain: `exit_versions.json poly_default` (the version `archetypes.NEW_PLAN_VERSION` names) has a CHOPPY leg (sell 1/3 at +1R or +5%, stop to entry after the sale, trail on the average it holds most, R81 close) and an EXPANDING leg (no partial, stop to entry at +2.5R, same trail). Per-state data exists, so the exit block is scoped "in this state" with a one-click "all states".
- Certain: `copilot._exit_policy` keys the exit leg on the **router** (large-cap) state (`copilot.py:1131 router_state=AR.router_state(...)`), EXPANDING tonight, while `decision_strip.state.effective_state` (small/mid, where the tool trades) is CHOPPY. Display only here; flagged in the report as a rule question for the owner.
- Certain: no payload carries per-mood outcomes for holdings or guard rails. Those lists print "all states (no per-mood data yet)".

## 3. Kill list (v1 grammar at `#holdings`)

| v1 element | file:line | fate |
|---|---|---|
| Black spine kicker "ROUTINE" + five step buttons | `TonightView.tsx:241-256` | gone from `#holdings`; the routine is TONIGHT v2's four blocks; v1 spine whole in LAB › Retired (`RetiredTonightViews.tsx`) |
| Black step bar "④ HOLDINGS · Step 4 of 4" | `TonightView.tsx:260` | gone; block question in 15 px over a 1 px rule |
| Boxed engine state line ("Market phase: bounce…") | `TonightScreen.tsx:55` (`EngineStateLineLive`) | gone; the band carries the state (two-tier headline + ribbon) |
| Boxed empty card "Add holdings: … ▸ (how)" | `TonightView.tsx:176` | replaced by the three-source strip with status dots and the full how-to in its hover / drawer |
| Call-word pill HOLD / TRIM / EXIT (DecisionRow `callKind`) | `TonightView.tsx:189` | gone; verdict word in plain bold text, colour carries urgency |
| Thin stop-gap bar (width = gap×5 %) | `TonightView.tsx:183,188` | replaced by the full stop-to-first-sale track (stop, buy, today, best, first sale) |
| Stacked per-row sentences (exit line, exit primary, sizing, entry vs now) | `TonightView.tsx:191-194` | tile hover + "Read all values" drawer (each line kept verbatim) |
| `[ NEXT → DONE ]` button + step counter + keys footer | `TonightView.tsx:267-269` | gone at `#holdings` (no steps); keys line kept in the drawer row |
| "trades today 0 / 4" spine footer | `TonightView.tsx:265` | face: block 2 entries squares (today 0 of 4, week 0 of 12) |
| "F&O ban list: not tracked yet" caption | `TonightView.tsx:200` | drawer "Read all values" |
| Toggles | none on v1 | — |

## 4. Replacement encoding per block (form chosen by question)

| block | question (beginner's words) | form | data (file:field) |
|---|---|---|---|
| Band | Where is the market? | river/strip: StateRibbon, 120 sessions (40 at 390), today outlined; two-tier headline | `decision_strip.json state.effective_state`, `state.router`, `tonight_mood.mood`; `market_state.json phase.value`, `days_since_flush.value`; `mood_calendar.json sessions` |
| 1 (hero) | Hold, trim or exit at the open? | **small multiples**: one track per holding on a shared R scale (catastrophic stop ▪ rust, your stop ▪ ink, your buy ◆, today ●, best so far ˄, first sale ▷ per the exit leg), verdict word on top, sorted exit → trim → hold; "Copy order" on any tile with a sell/buy quantity. Empty: one hero sentence + a grey dashed key track ("each holding draws one track like this", no symbol, no numbers) + a three-source add strip (status dot per source) | `positions[].{symbol, trade.{r_now,mfe_r,days_held,close,ret_pct}, levels.{catastrophic.r_at_level,trading_stop,R_per_share}, decision.{state,action,qty_action,headline,exit_policy}, damage.label}`, `summary.exitToday`; empty: `status`, `sources.manual.{status,message}`, `sources.dhan.{status,message}`, `summary.message`, `asof` |
| 2 | How much room is left? | **band bars**: four loss-limit bars (used vs limit, today / week / month / from peak); open-risk bar vs the 12 % heat cap; **squares**: 8 position slots, entries today (of 4) and this week (of 12) | `limits.state`, `limits.reason`, `limits.pnl.*.{pct,limit_pct,hit}`, `limits.capacity.*`, `guardrails.trade_caps.*`, `guardrails.entries_left_next_session`, `next_session` |
| 3 | When do I leave in this mood? | **ruler**: the exit leg on an R axis (−1R stop … +3R): stop, buy, first sale, stop-to-buy move, trail zone; "in this state" = the mood the copilot's exit leg uses; one click "all states" adds the other leg's ruler beneath | `exit_versions.json[poly_default or positions[].decision.exit_policy.version].{CHOPPY,EXPANDING}.{partial,frac,be,trail}`, `close_rule`, `label`; state from `positions[].decision.exit_policy.router_state` else `decision_strip.state.router` |
| 4 (line under the hero) | Anything else after the open? | three count dots in one line: sold names on re-entry watch, alerts, cooldowns; one grey line when all zero | `exitedWatch.length`, `alerts.length` (+ `position_alerts.json events`), `guardrails.cooldown.active.length`, `guardrails.no_stop`, `guardrails.exit_nags` |

Drawers (closed, one row): **How to add holdings** (summary.message, both source messages verbatim, positions.example fields named), **Read all values** (per position: decision headline, every reason text, exit line `ExitPlanLineLive`, exit_policy.primary + hover, sizing cell or "Sizing not built yet", entry-vs-now sentence, damage words + structure exit suffix, hold-through block; account: capital, profile, limits status, risk per trade; F&O ban line; market regime label from `market.regime.label`), **v1 holdings step** pointer (text link to LAB › Retired).

## 5. Wireframe 1600×1000 (one viewport)

```
┌ masthead (shared) ───────────────────────────────────────────────────────────────────────────────┐
│ honesty line: What I hold · hold, trim or exit at the open · data as of 8 Nov close  ▸ Data behind │
├─ BAND (≈ 92 px) ──────────────────────────────────────────────────────────────────────────────────┤
│ Mood: bumpy for small and mid caps (choppy)        [ribbon: 120 cells, mood colour, phase stripe ▮]│
│ large caps sunny (expanding) · bounce · 10 sessions since the washout   large-cap mood · last 120   │
├─ 1 Hold, trim or exit at the open? ─────────────────────────┬─ 2 How much room is left? ─────────┤
│ Nothing to sell at the open: you hold nothing on file.  (26px)│ Room to trade: loss limits clear   │
│ held now · as of 8 Nov · sorted exit, trim, hold · all states │ today  |··········|−4%             │
│ ┌ key (grey, dashed) ──────────────────────────────────────┐  │ week   |··········|−8%             │
│ │ ▪────────▪──────────◆───────●─────────˄───────▷          │  │ month  |··········|−15%            │
│ │ hard stop your stop your buy today  best   first sale    │  │ peak   |··········|−25%            │
│ └ each holding draws one track like this ──────────────────┘  │ open risk 0% ─────────|12% cap     │
│ Add holdings:                                                 │ slots □□□□□□□□ 0 of 8              │
│  ○ type them in   positions.json       missing                │ entries □□□□ today · □×12 week     │
│  ○ Zerodha CSV    fills the same file  import                 ├─ 3 When do I leave in this mood? ─┤
│  ○ Dhan login     broker feed          off                    │ in this state · sunny (expanding)  │
│ Sold, alerts, cooldowns: none · 8 Nov                         │ −1R  0   +1R  +2R ●+2.5R  +3R     │
│                                                               │ ▪stop ◆buy ...... stop→buy  trail │
│                                                               │ [all states]                      │
├───────────────────────────────────────────────────────────────┴───────────────────────────────────┤
│ one-line explainer (R, first sale, open risk)   ▸ How to add holdings  ▸ Read all values  keys · ? │
└───────────────────────────────────────────────────────────────────────────────────────────────────┘
```

With holdings (fixture capture): block 1 becomes a column of tiles, 2 per row at 1600 (1 at 390):
```
│ EXIT at the open        SYM1   sell 50 shares   [Copy order]│
│ ▪──▪────●──◆─────────˄────▷   (price under your stop)        │
│ fell with the market · day 6                                 │
```

390 stacking: masthead → honesty → band (headline, 40-cell ribbon) → 1 (hero sentence, tiles or key + add strip, after-the-open line) → 2 → 3 → drawers. One scroll, no horizontal overflow; tracks re-flow to full width (never scaled below 12 px labels).

## 6. Datapoint ledger (v1 inventory id → v2 place)

| id (DATAPOINT_INVENTORY §1) | v2 place |
|---|---|
| TN.spine.* (5 step answers), TN.spine.kicker, TN.head.title/of, TN.footer.next | TONIGHT v2 face (accepted) + LAB › Retired v1 routine (unchanged); not repeated at `#holdings` |
| TN.spine.holdings.answer, TN.ans (holdings) | face: hero sentence ("Nothing to sell at the open: you hold nothing on file." / "N held: X to exit, Y to trim at the open.") |
| TN.count.trades | face: block 2 entries squares + "0 of 4 today" label |
| TN.footer.keys | face: drawer row right side |
| TN.H.E0 / E1 / E2 | face: grey line in block 1 (loading / file not read / "holdings as of <d>; latest close <d>") |
| TN.H.empty (+ (how) summary.message) | face: add strip (three sources with status); full message in drawer "How to add holdings" + strip hover |
| TN.H.row.symbol | face: tile name (opens the stock overlay) |
| TN.H.row.reason (damage words + exitSuffix) | face: tile label phrase (damage words); exit suffix in tile hover + drawer |
| TN.H.row.gap bar | face: tile track (stop and today on the same scale; "stop N% below" as chart label) |
| TN.H.row.call | face: tile verdict word |
| TN.H.row.risk | face: chart label on the track |
| TN.H.row.hover | tile hover (decision.headline) |
| TN.H.row.attention | face: rust verdict word + rust marker for exit tiles |
| TN.H.exit line (ExitPlanLineLive) | drawer "Read all values" per position (component unchanged) + block 3 ruler (same exit_versions leg drawn) |
| TN.H.exit primary + hover | tile hover + drawer |
| TN.H.exit calm | drawer (when neither place carries exit_policy) |
| TN.H.size / sizing calm | drawer per position (SizingCellView or "Sizing not built yet") |
| TN.H.entry-vs-router | drawer per position (only when both fields exist; producer emits neither today) |
| TN.H.fo | drawer "Read all values" |
| TN.hon (holdings variant) | face: shared HonestyLine (screen holdings) |
| TN.engine.line (EngineStateLineLive at #holdings) | consolidated into the band (same phase, days, size inputs); v1 line in LAB › Retired routine |
| TN.mast.*, TN.overlay | unchanged (shared masthead current = holdings; StockOverlay from any tile name) |

New on the face (were in the payload, never shown): limits loss bars, open risk vs cap, slots, week cap, entries left next session, exited watch count, alerts count, cooldowns, exit leg ruler. Missing: 0.

## 7. Element manifest (`tools/ux_overhaul/verify_holdings.cjs`)

`main.h2` with `[data-el=H2-BAND]` (`H2-HEAD-SMALL`, `H2-HEAD-LARGE`, `[data-ribbon]` 120 cells at 1600 / 40 at 390, last `.is-today`, 40 px row); blocks `H2-B1..H2-B3` in order, each with an h2 ending "?"; `H2-HERO` sentence; `[data-rank-header]` on the holdings list reading "sorted" + "all states (no per-mood data yet)"; real data: `H2-GHOST` key track (svg, `data-example="1"`, no symbol), `H2-ADD` with 3 `[data-source]` rows; fixture: one `[data-pos]` tile per position, each with an svg track holding `.h2-now` and `.h2-stop`, tiles ordered exit → trim → hold, `Copy order` buttons only on tiles with a quantity, exit tile verdict rust; `H2-AFTER` line; block 2 `H2-LIMITS` 4 bars, `H2-HEAT` bar, `H2-SLOTS` squares = `max_positions`, `H2-ENTRIES` squares = caps; block 3 `H2-EXIT` ruler with "in this state", the "all states" button adds a second ruler; drawers `How to add holdings`, `Read all values` closed; no `.tn-*` spine/pills, no black header bars, no tables; blue only in `[data-act="1"]`; face words ≤ 180 (svg, `[data-chart-label]`, hovers, closed drawers excluded); 1600 height ≤ 1000; 390 no horizontal overflow; a tile name opens the stock overlay; TONIGHT v2 block 4 "open HOLDINGS" lands on `main.h2`; LAB › Retired still opens the v1 routine and its holdings step; no page errors.

## 8. Word budget (face, chart labels excluded)

Band 25 · Block 1 55 (hero 12, list header 12, add strip 20, after line 8) · Block 2 30 · Block 3 25 · drawer row + explainer 25. Total ≤ 165.

## 9. Coherence (rules 1–7)

| rule | v2 HOLDINGS |
|---|---|
| 1 one definition | mood = effective state (small/mid) in the headline; the exit leg names the state the copilot used (router) in words, never "mood" alone |
| 2 windows | ribbon "last 120 sessions"; holdings "as of <asof>"; loss bars "today / this week / this month / from peak"; entries "today / this week"; exit ruler "in this state" |
| 3 min count | no shares or percentages from k ÷ n on this screen; slots and caps are counts drawn as squares |
| 4 rank basis | holdings header "sorted exit, trim, hold"; no other ranked list |
| 5 weak reasons | tiles carry no sub-scores |
| 6 explainers | one line: R (risk per share), first sale, open risk |
| 7 no contradicting markers | rust = exit verdict only; green never used on this face |
