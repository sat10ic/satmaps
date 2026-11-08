# UX overhaul brief 12 — Coherence fix round for the shared layer and the four signed-off screens (TONIGHT, MARKET, COMMAND, FLOW)

Same environment and rules as brief 1 (`UX_TONIGHT_2026-11-08.md` header). This round changes definitions in the shared layer, so it runs alone: no other UI executor is active while it runs. Product data producers are not touched (another executor is building `web/tools` payload fields: `graded`, `backdrop`, `state_used`, `dvwap120`; read them if present, never edit `web/tools`).

## Read first
1. `design/ux_overhaul/COHERENCE_ADDENDUM_2026-11-08.md` — all three sections (rules, decision, polymorphic addendum). Binding.
2. `design/ux_overhaul/COHERENCE_AUDIT_2026-11-08.md` — §B (definition conflicts, with file:line), §C (33 contradictions), §D (missing explainers per screen). Every C-item below is there with its code lines.
3. The four accepted captures (`design/screens/overhaul/{tonight/r14, market/r5, command/r5, flow/r5}_1600.png`) and reports.

## The single definitions (decided; implement in `web/src/lib/plain.ts` as data + functions, with tests; every screen reads these)
| concept | one definition | on the face | retire from the face |
|---|---|---|---|
| breadth | `regime.breadthPct` = share of the 785-name list above its 50-day average, today | "43 of every 100 stocks are above their 50-day average: mixed" (band on the ROUNDED integer: weak < 40, mixed 40–60, strong > 60; one function `breadthWord`) | "rising" for a 50-day share (C-01, C-16); the monitor a50 series stays on charts labelled "wider NSE list" (C-14) |
| rose today | advances ÷ (advances + declines) | "36 of 100 rose today" | — |
| tight | true RMV: ULTRA ≤ 10, TIGHT ≤ 15, NEAR ≤ 25, LOOSE > 25 | "tight" = ULTRA or TIGHT; "coiled" = NEAR or better; "tightest zone" = tight AND strength ≥ 85 | ladder "tight range ≤ 25" (C-04): ladder uses the same bands; "tight stop" → "close stop"; "tight day" → "narrow day" |
| strength | RS63 percentile, 3 months | "stronger than 86 of 100 stocks over 3 months"; strong = 75+; tightest-zone cut = 85 | ladder default 80 (C-19) → 75; TODAY "Strongest first" → "Highest return first (money-weighted)" (C-12) |
| unusual buying | presence tier PRESENT or IGNITED | "unusual buying" only for this | radar score → "group activity" (dot at 2+, C-24); reactor → "volume surge" (5+); 4% movers → "big movers" |
| market mood / phase | mood = router state (EXPANDING / CHOPPY…) as "Trend: expanding"; phase = router phase (FLUSH, BOUNCE, FAILED_RALLY, ROTATION, TREND) as "washout · bounce · failed rally · rotation · trend" | StateCard phase row shows the router phase words; sentence `stateSentence` uses the same phase word | the 4-word legacy phase (sell-off/recovering/normal) and regime labels FLUSH/STRIKE/RECOVERY → hover; monitor verdict → drawer |
| size | ONE function (`regimeSay.sizeWords` wrapped by `plain.sizeWord`) returning words WITH the cause | "Half size tonight: not a strike day" / "Half size tonight: brake on (last 40 dip-buys lost)" | COMMAND's hard-coded "(not a strike day)" (C-06) |
| calls | BUY (ACT only, blue) · READY, UNTESTED · WATCH · AVOID | these four words only | "Worth watching", "Ready to buy tonight" on non-ACT rows (C-28); "forming" excludes ready (C-08) |
| verdict words | `verdictWord(evidence, state_used)` with the mood | "Works in choppy markets" / "Being tested in expanding markets" / "Not working in choppy markets" / "Not enough proof yet (choppy)" / "Tested across all moods" when pooled | "Working so far" without the mood |
| ◆ | edge case on FLOW only | — | the five other ◆ uses become words (C-11) |
| minimum count | 5 | any k/n share with n < 5 is hatched, unranked, "n too small" (C-03, C-22) | — |
| rank basis | every ranked list header names its basis | "ranked by unusual activity", "ranked by graded score (shadow)" | — |
| windows | every count/percent names its window | "1 of 3 up today", "13.5 points in 5 sessions" | — |

## Per-screen fixes (all C-items that touch the four screens; keep every datapoint)
- **TONIGHT**: C-01/C-02 (breadth sentence + one band function), C-06 (size with cause), C-16 (no "rising" for trend), C-28/C-29 (calls; "Trigger above ₹x" → "reference level ₹x (not a trigger until proven)"), verdict words with mood on the lanes table (state from `decision_strip.json state_used` when present else the evidence string's state word), inline explainer line under the hero for: unusual buying, half size, the lane status words (audit §D rows for TONIGHT).
- **MARKET**: C-01/C-13/C-14/C-15/C-16 (one breadth definition on the headline, wider list labelled on the chart; nerves one name; the Trend hover data-driven from the router tests; no "rising"), verdict words with mood in the "Which setups fire" drawer caption, explainer line under the state card for: trend, nerves, breadth, foreign index bets.
- **COMMAND**: C-06/C-07/C-08/C-09/C-10/C-20/C-26/C-28/C-30 (size with cause; stray "?"; forming excludes ready and the count is not parsed from text; groups header matches its count; one cluster threshold on the wheel (2+) and label the rim band; "n lit" = "4+ signs on"; "(x% of volume)" → "x× its usual volume"; calls; HonestyLine "Producing: not yet proven" → "No rule here is proven yet"), verdict words with mood on the dipped table's pill, explainer line for: unusual buying, big buyers present, beats N in 100, support, one risk up.
- **FLOW**: C-03 (min-n shade: n < 5 → hatched neutral, "n too small"), C-04/C-19 (tight bands and strength cuts unified across map, KPIs, ladder, scatter; report before/after counts of tight / coiled / tightest-zone names), C-11 (◆ = edge case only), C-27 (scatter volume axis labelled "× usual volume (capped at 2×)"), explainer line under the hero: "coiling = daily range has shrunk (tightness score 25 or less) · tight = 15 or less · strong = stronger than 75 of 100 stocks over 3 months · tightest zone = tight and 85+".
- **Shared**: `plain.ts` definitions + tests; `StateCard.tsx` phase row (router phase words); `glossary.ts` band function used everywhere; `regimeSay.sizeWords` as the one size function; HonestyLine wording.

## Checker and verifier additions (tools/ux_overhaul)
- `check_screen.cjs`: a `windowless` count (numbers followed by "up", "rose", "of 100", "%" with no window word within the same text node), a `rankBasis` check (every element with class/role list header containing "ranked by" or "sorted"), an `explainers` count (terms from the §D list present on the screen without an explainer line), a `glyphMeanings` check (◆ only inside `.coil-edge`), a `minN` check (any element with data-share and data-n < 5 must carry the "n too small" text). Report them in the table.
- Verifiers for the four screens: add the top-5 weak-sub-score reason rule where the screen has a ranked list.

## Loop, done-test, report
Rounds on all four screens (`--round` continues each screen's numbering); all four checkers pass the old and new fields; tsc; vitest for `src/lib`, `src/components`, `src/views/{tonight,market,command,flow}`; `verify_{tonight,market,command,flow}.cjs`. Report `design/ux_overhaul/briefs/_UX_COHERENCE_report.md`: per C-item the fix and file:line, the definition table as implemented, before/after counts for tight / coiled / tightest zone / ladder strong, the four final checker tables, residual hits, not done. Work-log id `attr-satmaps-ux-coherence-20261108-001`. After this round the four screens go back to the owner for re-sign.


## 3-second gate item (added 16:10)
COMMAND: the radial PresenceWheel does not answer 'who had big buyers today' in three seconds. Replace it on the face with a ranked bar list: top 10 names by signs on (the 10-cell sign bar beside each name, tier word, +x% today, cluster name), a 'show all 29' control, the wheel moved to a drawer 'Wheel view' (unchanged). Report the 3-second answers for all four screens (question · what the capture shows before reading · yes/no).


## Author's plain-English register (v2.6 edition 2, §15) — use these words on the face
The owner's second edition carries a plain-English guide. Its register is the one to use in explainer lines and hover first sentences (keep our definitions; borrow the analogies):
- Market mood: **Sunny** (EXPANDING) · **Bumpy** (CHOPPY) · **Stormy** (FLUSH/washout). Render as "Mood: bumpy (choppy)" with the engine word in brackets once, then the plain word.
- Graded score: "a **0-to-100 report card**, not a pass/fail checklist: a stock that scores 89.9 is not thrown out because a rule said 90".
- The four engines: "**four specialist coaches**: Manas runs the 15-minute morning and evening routine; Umang hunts big news catalysts and checks market health; Sakata & Dalton read the multi-day buyer/seller tug-of-war; Chhirag maps new listings and early low-risk entries inside calm pockets".
- Presence: "**following the footprints of market elephants**: how many shares were actually taken home (delivery), whether orders came in huge shopping carts (ticket size), and the average price those big buyers paid over six months (so you buy near their cost)".
- Sensors: "Kalman = a smart trend line that resets after big news gaps; Hurst = are trends sticking or snapping back; PCA = are all stocks falling together in herd panic; GARCH = are the daily swings calming like a coiling spring".
- Sizing: "**never going broke while pressing winners**: size shrinks in a cold streak, grows from profits, never more than a quarter of the account in one stock, a server-side stop so a freak gap never ruins the year".
- Reg 30 reader: "**a night-shift PDF intern** that reads exchange notices from small companies nobody covers and flags order wins big against yearly sales".
Put these into `plain.ts` as `explainer(term)` strings; the §15 table (edition 2, lines 247–254) is the source; the delta ledger lists every §15 term.


## Added 15:45 (after the IPO v2 gate)
0. **First**: vitest currently reports 3 failures outside views/ipo (a blue token in command.css; concepts coil map; presence wheel tests). Find whether they come from the shared edits of the last two executors or from stale expectations; fix the code or the expectation that is wrong, and state which in the report. The suite must be green before the round's captures.
1. **IPO polish** (the v2 face is accepted as the template; keep its structure): chart labels collide ("buy point ₹678" over the path on BONFIG, "5% zone" on TONBO, EDELALTS cramped) — place labels with a simple collision rule (nudge up/down, never over the line); add one chip on each card stating its main "why" in two words ("no base yet", "listing week", "above buy point: wait", "deep base, no pocket") so the why is visible without reading the caption; the two faded cards must say why they are faded ("IPO rules: no setup / wait") at the top of the card.
2. Apply the 3-second gate to all five screens and write the answers.


VISUAL STANDARD (8 Nov 18:50, binding): design/ux_overhaul/VISUAL_STANDARD_2026-11-08.md: text budget per face (textDensity <= 180 words), a visual per panel chosen by chart form, minimum visualsOnFace, the per-screen additions table, clutter removals; a round that lowers visuals on the face is rejected.
