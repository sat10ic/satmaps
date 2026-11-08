# V2 brief — TONIGHT (overhaul v2 grammar pass)

Owner order 8 Nov 2026 22:50: Opus designs and codes every screen. Bar: "what's the point of a dashboard if you're turning them into excel sheets?" · "I just don't want AI slop design". Designer + executor: claude-opus-5-5. Written before code, 8 Nov 21:30.

Markers: Certain / `Likely:` / `Assumption:` / `Unverified:`.

## 1. The one question

**"Tonight, in ten minutes: what does the market say, what works in it, who is on my list, and what do I do at the open?"** (Manas 15-minute evening routine.)

Three-second gate question for every capture: *Looking only at the picture, can I tell (a) the mood and whether it is getting better or worse, (b) which setup families work in this mood, (c) who has big buyers tonight, (d) whether I place any order at the open?*

## 2. Premises checked against the payloads (8 Nov 21:25)

- Certain: v1 TONIGHT prints "Mood: sunny (expanding)" (router, large caps) while `decision_strip.state.effective_state` = CHOPPY (small and mid, where the tool trades). v1 hero contradicts the desk. v2 prints both tiers, effective first (direction §4a).
- Certain: `decision_strip.lanes[].by_mood.<mood>` carries `word`, `number`, `n`, `insufficient`, `asof`; mean and CI are inside the `number` text (parsed by `lib/deskData.parseMeanCi`). Lift is ADR lift vs random at 20 sessions, not R.
- Certain: `lane_ledgers.json lanes[*]` has `n_frozen/n_open/n_resolved/n_unresolvable` and `net_r.winPct`; zero resolved fills in every lane tonight. The visual-standard "20-trade outcome dot strip" can only show pending and unscorable entries tonight. IPO and PRESENCE lanes have no ledger block.
- Certain: `presence.json` 74 rows, `counts.PRESENT` 29, `hindcast.status` NO_ARCHIVE.
- Certain: `positions_copilot.json` holds no positions.

## 3. Kill list (v1 grammar on this screen)

| v1 element | file:line | fate |
|---|---|---|
| Black section bar "ROUTINE" (spine kicker) | `web/src/views/tonight/TonightView.tsx:242`, `tonight.css` `.tn-kicker` | gone; routine order = block numbers 1–4 |
| Black section bar "WHAT IS THE WEATHER · Step 1 of 4" | `TonightView.tsx:258` | gone; block question in 15 px type over a 1 px rule |
| Left spine (five step buttons, one panel visible at a time) | `TonightView.tsx:241-256` | gone from the face: all four steps visible at once (small multiples of the routine); v1 routine kept whole in LAB › Retired and at `#holdings` |
| Phase chip row washout/bounce/failed rally/rotation/trend | `components/StateCard.tsx` `ol.tn-phase` (rendered at `TonightView.tsx:104`) | gone; phase is the ribbon's top stripe, word in the band side line |
| Lanes number table Lane · Tonight · Status · Names | `DecisionStrip.tsx:73-81` | replaced by bars-with-whiskers + dot strips + squares (block 2) |
| Verdict pills (boxed word stamps) | `DecisionStrip.tsx:78` `.tn-verdict` | gone; verdict word is plain bold text carrying the mood |
| Repeated row text "N names", "Watch", "Not enough proof yet" ×3 | `DecisionStrip.tsx:77,79` | count → squares; action word once in block 4; "Not enough proof yet" once as a group header |
| Explainer paragraph (5 lines) | `TonightView.tsx:105` (`explainer("tonight")`) | one line, ≤ 3 terms |
| "Tonight: only names with unusual buying…" | `TonightView.tsx:106` | replaced by the decision_strip implication as the action line (block 4) |
| 10-session tick history + "last 10 sessions" | `StateCard.tsx` `.tn-hist` | consolidated into the 120-session ribbon (same sessions, phase stripe); v1 ticks in LAB › Retired |
| `[ NEXT → UNUSUAL ]` button + step counter | `TonightView.tsx:258,267` | gone (no steps); keys `n`/`N` move the focus ring across blocks |
| Toggles | none on v1 | — |

## 4. Replacement encoding per block (form chosen by question)

| block | question (beginner's words) | form | data (file:field) |
|---|---|---|---|
| Band | Where is the market and is it changing? | **river/strip**: StateRibbon, 120 sessions, today outlined, 40 px; two-tier headline | `mood_calendar.json sessions[*].mood/router/phase`, `decision_strip.json state.effective_state`, `state.router`, `tonight_mood.mood`, `market_state.json phase.value`, `days_since_flush.value` |
| 1 | What does the market say about size? | **band strip**: four-stop size meter (none · quarter · half · full) with tonight's dot; breadth band 0–100 with the 40/60 marks and today's dot; **two bars** large vs small caps, 1 month | `setups.json snipes.sizeMultiplier` (via `useRegimeEngine`), brake; `decision_strip.state.pct_above_50d`; `state.nifty_1m_pct`, `state.smallcap_1m_pct` |
| 2 | Which setup families work in this mood? | **ranked bars with whiskers** (lift vs random, likely range) for rows with ≥ 20 cases; **dot strip** of the last 20 paper entries per lane; **squares** = names tonight; rows below 20 cases collapse under one grey header | `decision_strip.lanes[].by_mood[effective].{word,number,n}`, `lanes[].tonight_count`, `examples`; `lane_ledgers.json lanes[F17_LEADER_N10|WASHOUT|EP].{n_frozen,n_open,n_unresolvable,n_resolved,net_r.winPct}` |
| 3 | Who had big buyers today? | **ranked bars** (big-buyer score 0–100) top 6, "N of 10 signs" as bar end label | `presence.json rows[].{s,score,exceptionCount,tier,microTells,sequenceTags}` via `lib/tonight.unusualRows`; `counts.PRESENT` |
| 4 | What do I do at the open? | one action sentence + order count; my list as rulers (stop ▪ entry ◆ target ▷); holdings as stop-distance bars or one grey line; finished-evenings **dot strip** (20 weekdays) + "Mark tonight done" | `decision_strip.sentence.implication`; `lib/mylist` pins + `pinModel`; `positions_copilot.json positions[]`, `guardrails.trade_caps.today`; localStorage done days |

Drawers (closed, one row under the blocks): **Why this state** (sentence header, numbers, implication, every lane evidence string, forward paper, missing), **Engine tonight** (teacher bars), **Read all values** (lane by_mood text for all three moods, presence hindcast line, "+N more" line, results-due count).

## 5. Wireframe 1600×1000 (one viewport)

```
┌ masthead (shared) ───────────────────────────────────────────────────────────────────────────────┐
│ honesty line: Tonight's routine · what to do here · data as of 6 Nov close            ▸ Data behind │
├─ BAND (≈ 92 px) ──────────────────────────────────────────────────────────────────────────────────┤
│ Mood: bumpy for small and mid caps (choppy)        [ribbon: 120 cells, mood colour, phase stripe  ▮]│
│ large caps sunny (expanding) · bounce · 9 sessions since the washout     large-cap mood, last 120 s │
├─ 1 What does the market say? ─────────────┬─ 2 What works in bumpy markets? ──────────────────────┤
│ Half size tonight                (26 px)   │ in this state · studies to 3 Nov · paper last 5 sess. │
│ none──quarter──[●half]──full   (meter)     │ name              lift ─┼──■■■■── whisker │○○○○○○ │■ 1│
│ 43 of 100 above 50-day today: mixed        │ New listings…   Works in bumpy   ═══●══  ·  (no paper)  │
│ 0────40──●──60────100          (band)      │ Jumped 8–12%…   Being tested…    ═════●═  ○○○○○○○○○○ ■■■│
│ Large caps  ███████████ +10.7%  1 month    │ Not enough proof yet in bumpy markets (fewer than 20)   │
│ Small caps ▓▓ −3.0%                        │  Strong stocks pulled back   ○○○○○○○○○○○○○○○○○○○○ ■×12 70│
│                                            │  Washout dip                 ○○○○○○×××××××××  ■■■■■ 5   │
│                                            │  Unusual buying              (no paper yet)  ■×12 29   │
│                                            │ names: SYMBIOTEC · VEDPOWER SATIN OMAXE · …  (links)   │
├─ 3 Who had big buyers today? ─────────────┼─ 4 What do I do at the open? ─────────────────────────┤
│ ranked by big-buyer score today · bar=0–100│ Favour liquid pullback reclaims; skip small-cap         │
│ MMFL      ███████████████████  7 of 10     │ breakouts. 0 orders.                    (18 px)        │
│ ACE       ████████████████     6 of 10     │ My list: nothing pinned · press p on a name (grey)     │
│ … 6 rows                                   │ Holdings: nothing held on file   open HOLDINGS →       │
│ 29 had unusual buying today · open COMMAND →│ ●●○○●… finished evenings, last 20 weekdays [Mark done]│
├────────────────────────────────────────────┴─────────────────────────────────────────────────────┤
│ ▸ Why this state   ▸ Engine tonight   ▸ Read all values                  p pin · n next block · ? │
└───────────────────────────────────────────────────────────────────────────────────────────────────┘
```

390 stacking: masthead → honesty → band (headline, 40-cell ribbon) → 1 → 2 (rows wrap: name line, then bar + dots + squares) → 3 → 4 → drawers. One scroll, no horizontal overflow.

## 6. Datapoint ledger (v1 inventory id → v2 place)

| id | v2 place |
|---|---|
| TN.spine.kicker, TN.head.title, TN.head.of, TN.footer.next | killed as grammar; the routine order = block numbers 1–4 (`data-step`), full v1 spine in LAB › Retired (Retired TONIGHT) |
| TN.spine.weather.title/answer, TN.ans (weather) | face: band headline (effective tier) + side line (large caps, phase, days) |
| TN.spine.unusual.answer, TN.ans (unusual) | face: block 3 footer "29 had unusual buying today · none is a buy yet" |
| TN.spine.mylist.answer, TN.ans (mylist), TN.L.sub, TN.L.empty | face: block 4 "My list" line |
| TN.spine.holdings.answer, TN.ans (holdings), TN.H.empty | face: block 4 "Holdings" line |
| TN.spine.done.mark, TN.ans (done), TN.D.line, TN.D.strip | face: block 4 done strip + button |
| TN.count.trades | face: block 4 order line ("trades today 0 / 4") |
| TN.footer.keys | face: drawer row right side |
| TN.W.gauge, TN.W.gauge.none, TN.W.breadthLine | face: block 1 breadth band + word; hover = thresholds |
| TN.W.phase.strip | face: ribbon phase stripe + band side word; hover per cell |
| TN.W.legacy.label, TN.W.phase.hist | consolidated into the ribbon (last 10 of 120 cells); v1 ticks in LAB › Retired |
| TN.W.brake | face: block 1 size word + meter; hover = brake reason |
| TN.W.tonight | replaced by implication (block 4 action line); old sentence in LAB › Retired |
| TN.W.engine | drawer "Engine tonight" (unchanged bars) |
| TN.W.decision header/numbers/implication/why/context/forward paper | drawer "Why this state" (all text); implication also on face (block 4) |
| TN.W.decision lanes table | face: block 2 (bars, dots, squares, names); evidence strings in row hover + drawer |
| TN.W.E1 | face: block 1 one grey line when the regime is not read |
| TN.U.hind, TN.U.E2, TN.U.E3 | drawer "Read all values" (hindcast line); E2/E3 one grey line in block 3 |
| TN.U.rows, TN.U.cells, TN.U.row.hover | face: block 3 ranked bars (top 6), signs as bar-end label; full row hover kept (title) |
| TN.U.more | drawer "Read all values" + block 3 open link |
| TN.L.row, TN.L.unpin, TN.L.orders | face: block 4 ruler rows with [unpin]; orders count in the action line |
| TN.H.E0/E1/E2, TN.H.row.* , TN.H.exit*, TN.H.size, TN.H.entry-vs-router, TN.H.fo | unchanged at `#holdings` (v1 routine, holdings step) + block 4 holdings bars when positions exist; F&O line in "Read all values" |
| TN.hon | shared HonestyLine (unchanged) |
| TN.engine.line | killed on TONIGHT (the band carries the state); unchanged on `#holdings` |
| TN.mast.*, TN.overlay | unchanged (shared masthead, StockOverlay from any name) |

Missing: 0.

## 7. Element manifest (`tools/ux_overhaul/verify_tonight.cjs`)

`[data-el=T2-BAND]` with `T2-HEAD-SMALL` and `T2-HEAD-LARGE`; `[data-ribbon]` cells 120 at 1600 / 40 at 390, last cell `.is-today`; blocks `T2-B1..T2-B4` in order, each with an h2 question; `T2-SIZE` meter dot; `T2-BREADTH` band dot; `T2-CAPS` two bars; `T2-LANES` rows with `data-lane`, proof rows with a bar, grey group header printed once, `T2-PAPER` dot strips; `T2-UNUSUAL` ≤ 6 ranked rows with a `[data-rank-header]` reading "ranked by"; `T2-ACTION` line; `T2-DONE` strip 20 dots; drawers `Why this state` (contains "Forward paper"), `Engine tonight` (4 teacher counts), `Read all values`; window words on every list header; no `.tn-verdict` pills, no `.tn-kicker`, no black-background header bars in `.t2`; blue only inside `[data-act="1"]`; face words ≤ 180 (svg text and `[data-chart-label]` excluded); 1600 height ≤ 1000; 390 no horizontal overflow; a lane name opens the stock overlay; `n` moves the focus ring to the next block.

## 8. Word budget (face, chart labels excluded)

Band 25 · Block 1 30 · Block 2 45 (names are links, counted) · Block 3 30 · Block 4 35 · drawer row 10. Total ≤ 175.

## 9. Coherence (rules 1–7)

| rule | v2 TONIGHT |
|---|---|
| 1 one definition | mood = effective state for small/mid (decision_strip), router for large caps; breadth = 785-name list, above 50-day today |
| 2 windows | ribbon "last 120 sessions"; breadth "today"; caps "1 month"; lanes "in this state · studies to <asof> · paper last 5 sessions"; unusual "today"; done "last 20 weekdays" |
| 3 min count | lift bars only when n ≥ 20, else the grey group; paper strips show pending as hollow, never a share |
| 4 rank basis | block 3 header "ranked by big-buyer score today"; block 2 header "ordered by proof, then names tonight" |
| 5 weak reasons | block 3 rows carry no sub-scores on the face |
| 6 explainers | one line under block 2 for the terms used (lift, paper entries) |
| 7 no contradicting markers | bar colour green only when the verdict word is "Works"; otherwise ink |
