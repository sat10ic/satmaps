# V2 COMMAND brief (overhaul v2 grammar pass) — 8 Nov 2026

Designer and executor: claude-opus-5-5 (Claude Code), owner order 8 Nov 22:50 "Opus designs and codes every screen". Written before code.
Inputs read: OVERHAUL_V2_DIRECTION §2/§2.3/§4a, VISUAL_STANDARD (+ both amendments), COHERENCE_ADDENDUM (rules 1-7, polymorphic addendum, 3-second gate, §15 register, rename-not-merge), UI_OVERHAUL_SPEC §1-§4 + sign-off table; house style = TONIGHT v2 (`v2_r4_1600.png`, `TonightV2.tsx`, `tonight-v2.css`, `tonightV2.ts`) and DESK r5; v1 COMMAND = `r15_1600.png` + `views/command/**`; DATAPOINT_INVENTORY §6.
Markers: Certain / `Likely:` / `Assumption:` / `Unverified:`.

## 1. The one question
**"Who are the big buyers in tonight, how strong is their footprint versus the stock's own normal, and which of them are also on the ready list?"**
COMMAND is the drill-down of DESK block 3's filled dots and TONIGHT block 3. Big buyers (presence) are WATCH-only: never an entry on their own; evidence word UNTESTED (hover only). Said once on the face, in plain words.

Three-second gate question (written before reading any text on a capture): *Can I see (a) which names lead, (b) for each, whether delivery, order size and price-vs-their-cost sit outside the stock's normal band, and (c) whether any of them carries a report-card dot on the ready list?*

Data facts that shape the design (Certain, payloads of 6 Nov read 21:50):
- `presence.json` rows: 29 PRESENT/IGNITED (+35 building, 10 vetoed sellers in rows). Every row carries `deliv_z_20d`, `ticket_z_20d`, `close_vs_dvwap120_pct`, `dvwap120`, `deliv_accum_ratio_10_50`, `graded_absorption_score`, `dvwap_chip_state`, `exceptionCount`, `score`, `retPct`. `state_used` = "pooled" on all rows → lists print "all states (no per-mood data yet)".
- Deal buyers: no presence field; the only deal tell is microTell `T4_DEAL_DAY` and no top row has it tonight → one grey line, no empty column (amendment 21:10).
- Ready list: `setups.json readyAll` (20+) and `deskBoard` (8). Of the 29 big-buyer names, **0** are on readyAll/deskBoard; **3** carry a report card (`stocks[s].graded.score_0_100`: MMFL 55, TEXINFRA 60, VRLLOG 73). The answer to part 3 is "none", drawn, not hidden.
- `decision_strip.lanes[PRESENCE].by_mood.bumpy` = UNTESTED, n 0 → "Not enough proof yet in bumpy markets".
- `snipe_ledger_summary.byMood.bumpy.last40` = n 40, mean −0.35R, CI −0.53 to −0.09 → dipped list verdict "Not working in bumpy markets" (in this state · last 40 trades).

## 2. Kill list (v1 grammar → removed from the face; data kept per §6)
| v1 element | file:line | why killed | goes to |
|---|---|---|---|
| Boxed StateCard band (compact, phase ticks, size/breadth sentence row) | `TopBand.tsx:39-46` | box grammar, sentence chain | band = two-tier headline + StateRibbon; TopBand whole in drawer "Market today" |
| Answer h1 + 6-term explainer paragraph | `PresenceWheel.tsx:47-48` | paragraph on face | hero sentence ≤18 words + one explainer line (3 terms) |
| "Unusual buying as an entry:" boxed pill + hindcast sentence | `PresenceWheel.tsx:49-50` | stamp/pill | one watch-only line, verdict word with mood; hindcast in hover + drawer |
| Ranked rows with 10 black squares + "8/10 today" + "buyers + price moving" + "+19.9% today" + industry + "WATCH 78/100 · older rules" | `PresenceWheel.tsx:63-80` | number table, repeated row text ("WATCH", "older rules", "today" ×10) | ranked score bar + footprint small multiples + move bar + report-card strip; words in hover |
| "Ranked by signs on; close location, big-buyer evidence, pattern weak" repeated per row | `PresenceWheel.tsx:70,74` | repeated row text | only top-5 rows with a weak displayed strip carry a 2-4 word reason |
| "show all 29" button + "Wheel view" boxed drawer | `PresenceWheel.tsx:56-58` | toggle/box | drawers "All big-buyer names", "Wheel view" |
| Black section bar "Strong stocks that dipped · 49" + "Tested across all moods" pill + 6-column table | `CommandScreen.tsx:85-112`, `command.css` `.cm-snipes .cm-h` | black bar, pill, table | block 4: verdict word in mood + 3 rows (spark + ruler); full SnipeTable in drawer |
| WATCH boxed chips per row | `CommandScreen.tsx:103` | stamps | dropped (all rows are watch; said once) |
| Five boxed drawer buttons row | `CommandScreen.tsx:160-164`, `117-118` | boxes | plain summary row like TONIGHT |
| NEW/CLASSIC & building toggles | `PresenceWheel.tsx:165`, `GroupsCard.tsx:52` | toggles | wheel stays inside its drawer unchanged |

## 3. Replacement encoding per block (chart form by question)
| block | question (beginner's words) | hero form | data |
|---|---|---|---|
| Band | Where is the market? | two-tier mood headline + 120-cell StateRibbon (TONIGHT band, same components) + size word | decision_strip.state, tonight_mood, mood_calendar, market_state, snipes.sizeMultiplier/brake |
| Hero | What's the answer? | one sentence + one watch-only line with the verdict word in the mood | presence counts, setups readyAll/graded, decision_strip lanes[PRESENCE].by_mood |
| 1 | Who are the big buyers, strongest first? | **ranked bars** (big-buyer score 0-100, end label "signs on, of 10") + per-row **small multiples of the footprint stack**: three band strips vs own normal (delivery, order size: dot on a −2…+8 axis with the grey "normal" band −1…+1; price vs big buyers' 6-month cost: dot on −25…+35 % with the "at their cost" band ±5 %) + a tiny **today-move bar** | presence rows: score, exceptionCount, deliv_z_20d, ticket_z_20d, close_vs_dvwap120_pct, retPct |
| 1 (link) | Is it on the ready list? | **dot-strip link** per row: 0-100 report-card track, dot at the graded score, ring if on readyAll; empty track when unscored | setups.stocks[s].graded.score_0_100, readyAll |
| 2 | Which are also on the ready list? | **dot strip** 0-100: every graded stock as a grey dot (swarm), big-buyer names as ink dots with labels, ready-list names outlined; count line | setups.stocks[].graded, readyAll, presence top |
| 3 | Do they bunch in an industry? | **stacked bar of signs by industry** (visual standard addition): one bar per industry with ≥2 names, segment = one name, width = signs on; rest folded into one grey line | useWheel model items (today_slice industry) |
| 4 | And the strong stocks that dipped? | verdict word in the mood + 3 rows: name, 20-session spark (RowSpark), plan ruler (PlanRuler) | setups.snipes.candidates, snipe_ledger_summary.byMood |
| Drawers | depth | closed: All big-buyer names · Wheel view · Strong stocks that dipped (N) · Other setups forming (N) · Groups moving together · Four specialist coaches · Market today · Read all values | v1 components unchanged |

Blue: only `[data-act="1"]` on a big-buyer row whose decision record is ACT (none tonight) via theme/act.css.

## 4. ASCII wireframe, 1600×1000 (one viewport)
```
[masthead ............................................................................................] 0-58
[honesty line: names with big buyers today · watch, nothing is ready · data as of 6 Nov close ▸ data] 58-96
[Mood: bumpy for small and mid caps (choppy)        ][▮▮▮▮▮▮▮▮▮▮▮▮▮▮ 120-cell ribbon ▮▮▮▮▮▮▮▮▮▮▮▮▮▮▮▮▮▮]
[large caps sunny (expanding) · bounce · 9 sessions · half size tonight][sunny bumpy stormy · last 120]  96-170
29 names had big buyers today; 3 have a report card, none is on the ready list.    (22 px)          ~205
Big buyers are a watch signal, never an entry on their own · Not enough proof yet in bumpy markets  ~230
────────────────────────────────────────────────────────┬───────────────────────────────────────────
1 Who are the big buyers, strongest first?   open SETUPS→│2 Which are also on the ready list?
ranked by big-buyer score today · all states (no per-mood│ report card 0–100 · ready list today
           score          delivery  order size  vs cost   move  report card                       │ ·· ·:··:·:·::··:··  (grey = every scored stock)
MMFL      ████████████ 8/10  ─[▒●]──  ─[▒]─●─   ─▒─●─   ▇     ──●──                              │        ● MMFL  ● TEXINFRA  ● VRLLOG
ACE       ██████████   5/10  ─[▒]●─   ●[▒]──    ─▒●──   ▂     ─────   order size normal           │ 0 of 29 on the ready list · 3 scored
... 12 rows at 1600 (fit), "+17 more in All big-buyer names"                                       ├───────────────────────────────────────────
                                                                                                    │3 Do they bunch in an industry?
                                                                                                    │ Pharma  ▇▇▇▇|▇▇▇▇▇|▇▇▇     3 names
                                                                                                    │ Banks   ▇▇▇▇|▇▇▇▇           2 names
                                                                                                    ├───────────────────────────────────────────
                                                                                                    │4 Strong stocks that dipped
                                                                                                    │ Not working in bumpy markets · in this state · last 40 trades
                                                                                                    │ ADANIPORTS ~~spark~~ ──■──|──◆── 
                                                                                                    │ GCSL ...  NAVINFLUOR ...
──────────────────────────────────────────────────────────────────────────────────────────────────────
Big buyers = … · cost = … · other setups = …   (explainer, one line)
▸ All big-buyer names ▸ Wheel view ▸ Strong stocks that dipped (49) ▸ Other setups forming (25) ▸ Groups moving together ▸ Four specialist coaches ▸ Market today ▸ Read all values     ≤ 995
```
Grid: left 1.25fr (block 1), right 0.75fr (blocks 2/3/4 stacked). Rules, not boxes; no black bars.

**390 stacking order:** masthead → honesty → band (headline, 40-cell ribbon) → hero + watch line → block 1 (each row: name + score bar on line 1, three strips + move + card on line 2) → block 2 → block 3 → block 4 → explainer → drawers. One scroll, no horizontal overflow in `main.c2`.

## 5. Datapoint ledger (v1 id → v2 place; nothing dropped)
| v1 id (DATAPOINT_INVENTORY §6) | v2 place |
|---|---|
| CM.hon | face: shared HonestyLine (what/do rewritten to v2 words; files in its hover) |
| CM.engine | drawer "Market today" (TopBand → StateCard keeps the engine line context) |
| CM.band.ticks | drawer "Market today" (TopBand PhaseTicks); face: "9 sessions since the washout" in band |
| CM.band.breadth | drawer "Market today" (TopBand) |
| CM.band.brake | face: band size word (sizeWords face) + hover (sizeWords.hover, brake reason) |
| CM.band.older | drawer "Market today" (TopBand hover) |
| CM.lp.title / sub / evidence / right / const / head | drawer "Strong stocks that dipped (N)" (SnipeTable unchanged); face block 4 title + verdict word |
| CM.lp.rk / badge.buy / chips / badge.watch / event / lq / sf / row.hover / empty / more / pill / warnroom | drawer (SnipeTable); face block 4 rows keep name + hover sentence |
| CM.lp.spark, CM.spark.path, CM.spark.events | face block 4 (top 3 RowSpark) + drawer (all) |
| CM.lp.ruler, CM.ruler.marks, CM.ruler.room | face block 4 (top 3 PlanRuler) + drawer (all) |
| CM.chips.trigger / flags | drawer (SnipeTable SnipeChips) |
| CM.pw.pick | LAB › Retired (classic list via RetiredCommandViews, unchanged) |
| CM.pw.filter, legend, spokes, labels, counts, clusters, selling, status | drawer "Wheel view" (PresenceWheel unchanged) |
| CM.pw.hover | face row hover (unusualRows hover: plain reason, ten signs with raw values, call tip) + wheel drawer |
| CM.pw.ready | face hero ("none is on the ready list" / ready-to-buy count via decision record) |
| CM.pw.context (maturity, hindcast, replay, stale, weights) | face: verdict word (maturity → mood verdict); hover of the watch line (hindcast, weights); "Read all values" (all); stale/replay → grey line on face when true |
| v1 bars: rank, signs on (10 squares), older-score parts (6 meters), tier word, move %, industry, call word, score/100 | face: rank order, score bar, "N of 10" end label, move bar; hover: tier word, industry, call word, six parts; drawer "All big-buyer names" (PresenceBars all, with CandidateContext) |
| v1 explainer('command') paragraph | LAB › Retired (PresenceWheelPanel header) + "Read all values" |
| CM.os.* (OtherSetups) | drawer "Other setups forming (N)" |
| CM.gc.* (GroupsCard incl. positions) | drawer "Groups moving together" |
| TeacherLanes (four coaches, in-state verdict) | drawer "Four specialist coaches" |
| presence fields new to the face | deliv_z_20d, ticket_z_20d, close_vs_dvwap120_pct (strips); dvwap120, deliv_accum_ratio_10_50, graded_absorption_score, dvwap_chip_state, backdrop_sentence (row hover) |
| setups graded + readyAll | face block 1 report-card strip + block 2 dot strip |
Zero rows "missing".

## 6. Word budget (face, chart labels/svg/hovers/closed drawers excluded)
Band ≤ 30 · hero + watch line ≤ 32 · block 1 header + caption + weak reasons ≤ 35 · block 2 ≤ 20 · block 3 ≤ 15 · block 4 ≤ 25 · explainer ≤ 25 · drawer summaries ≤ 25. Total target ≤ 180 (checker textDensity / verifier faceWords).

## 7. Element manifest (verify_command.cjs)
| data-el | must hold |
|---|---|
| C2-BAND | StateRibbon 120 cells at 1600 (40 at 390), today outlined; C2-HEAD-SMALL names effective_state mood; C2-HEAD-LARGE "large caps" |
| C2-HERO | count = presence PRESENT+IGNITED; says how many are on the ready list |
| C2-WATCH | "never an entry on their own" + verdict word containing the effective mood |
| C2-B1 / C2-RANK | rows ≥ 8 at 1600, `[data-rank]` 1..k in score order; each row: `.c2-score` bar, three `.c2-fp` svg strips with a dot and a band, `.c2-move` bar, `.c2-card` track; header `[data-rank-header]` with "ranked by" and "all states (no per-mood data yet)" (or "in this state") |
| weak top-5 | a row with a displayed strip inside/below normal carries `data-weak-reason` text visible in the row |
| C2-B2 / C2-READY | svg dot strip: grey dots = graded stocks count; ink dots = big-buyer names with a score; ready-list count line |
| C2-B3 / C2-IND | ≥1 stacked bar; segments = names; folded line for singletons |
| C2-B4 / C2-DIP | verdict word with the mood; "in this state · last N trades"; ≤3 rows each with RowSpark svg and PlanRuler |
| C2-EXPLAIN | one line, `.coherence-explainer[data-explains=command]` |
| C2-DRAWERS | 8 closed drawers in the order of §3; opening "Strong stocks that dipped" mounts the v1 SnipeTable; "Wheel view" mounts the wheel |
| kill | no black bars (>200×18 dark fill), no `.word-pill`/`.cm-chip` stamps, no tables on the face |
| blue | blue only inside `[data-act="1"]` |
| fit | scrollHeight ≤ 1000 at 1600; face words ≤ 180; every block has a visual; main.c2 no overflow at 390 |
| interaction | a row name opens the stock drawer (EdgeStockDrawer); Esc closes |
