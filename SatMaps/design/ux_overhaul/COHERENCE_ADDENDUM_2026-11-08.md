# Coherence addendum to the UI overhaul spec (owner challenge, 8 Nov 14:50)

Owner: "Tight, strong, coiling etc have no explainers.. also top shortlisted stock and sector cards say there are 0/5 or 1/5 strength areas while they are in the topmost edge blocks on these screens? where is the mislinkage happening... i feel you are just coding over a mess, without considering the synergies and mistakes of the previous tool?"

Confirmed on inspection (Certain):
- `web/src/views/flow/CoilMap.tsx:100`: block shade = coiling ÷ n with no minimum count; a 1-of-1 block is the darkest on the screen; the ◆ edge marker (`:116`) is an unrelated rule.
- `web/src/lib/todaySlice.ts:186-189`: "emerging" ranks by surge share and rank climb; the card prints "1 of 3 up" (1D) while the INFLOW stamp needs ≥ 50 % up over another window (`:67-88`); the card never states its ranking basis.
- The spec put every definition behind hover; a beginner needs the definition inline on first use.

What this means: the overhaul so far re-skins. The audit (`UX_DIRECTOR_AUDIT`) found surface defects; it never audited the rules. This addendum adds the missing layer. It applies to every brief from now on and as a fix round to the four signed-off screens.

## Rules (added to spec §2 as non-negotiables)

1. **One definition per concept, one engine per concept.** Strength = one measure (RS63 percentile, "stronger than N of 100 stocks"); tightness = one (true RMV tightness score 0–100); unusual activity = one engine on screens where a human acts (presence), with radar "unusual score" and reactor renamed to what they measure ("group activity", "volume surge") so three things are not called "unusual"; market state = one card (phase sentence + "Trend:" chip); breadth = one universe on screen, the other labelled. The `COHERENCE_AUDIT` table B lists the current conflicts and the single definition chosen for each; `plain.ts` carries the definitions as data so every screen reads the same text.
2. **Every number names its window.** "1 of 3 up today", "stronger than 97 of 100 over 3 months", "13.5 points in 5 sessions". No bare count.
3. **Shares need a minimum count.** Any shade, bar or percentage computed from k ÷ n renders neutral (hatched, no rank) when n < 5, with "n too small" in words. Tiny groups never out-colour big ones.
4. **Rank basis on the card.** Anything ranked or sorted says what it is ranked by, in words, on the card or list header ("ranked by activity, not by how many rose").
5. **Consistency check per screen.** A verifier rule: an item in the top 5 of a ranked list whose displayed sub-scores read weak/low must carry a reason label ("ranked by X; Y is weak"), else it fails the gate.
6. **Inline explainers.** The first time a term from the vocabulary map appears on a screen, a one-line definition renders in body text under the hero or the panel title ("coiling = its daily range has shrunk to a third of normal; tight = tighter still; strong = stronger than 75 of 100 stocks over 3 months"). Hover keeps the numbers. The checker counts terms without an explainer on that screen.
7. **No contradicting markers.** Two visual encodings on the same element (shade and ◆, stamp and bar) must derive from the same ranking or one must be dropped to the hover.

## Process change
- `COHERENCE_AUDIT_2026-11-08.md` (Haiku, running) lists every rule with file:line, window, min count and printed word, the definition conflicts, the visible contradictions, and the missing explainers.
- Each remaining brief gets a "Coherence" section: the audit rows for its screen with the fix type; the verifier checks rules 2–6.
- The four signed-off screens get one coherence fix round (FLOW min-n shade + explainer line; TODAY-style window labels where present on TONIGHT/MARKET/COMMAND; explainer lines; rank-basis sentences). Owner re-signs after.
- Definition unification that changes which engine feeds a screen (rule 1) is engine work; it is listed with its blast radius for the owner's OK before it runs, because the standing order is UI only.


## Decision (orchestrator, owner delegated 8 Nov 15:00: "You decide")
- **Unify** where two engines measure the same thing: strength = RS63 percentile everywhere ("stronger than N of 100 over 3 months"); tightness = the true RMV tightness score everywhere (the flow-cohort daily-swing % is renamed "daily swing" and never called tight); market state = the shared StateCard only (phase sentence + "Trend:" chip; legacy verdict words ATTACK/SELECTIVE/… and the W3 model live in hover and LAB); breadth = the 785-name list on screen, the wider list labelled wherever shown; surge = one threshold set (reactor ≥ 5 = "volume surge") with the 4% movers called "big movers" and never "surge".
- **Rename, do not merge**, where engines measure different things: presence = "big buyers" (delivery/ticket footprint on a stock), radar unusual score = "group activity" (a group moving together vs its own normal), reactor = "volume surge" (a stock's volume/price burst). Three words, three meanings, each defined inline on first use. Merging them would hide information; the contradiction came from one word covering three.
- Engine edits allowed by this decision are limited to the display layer and `plain.ts` definitions plus the web/tools payload builders that emit the renamed fields; no study, sizing or ranking rule changes (standing order). Any change that alters which names appear in a ranked list is reported with before/after lists in the screen's report.


## Polymorphic addendum (owner challenge, 8 Nov 15:10: "no input from the polymorphic direction at all")
Confirmed: the four rebuilt screens re-skin existing payloads; none of the v2.6 organising ideas is visible. My verdict map even dropped the state: "PROMISING-IN-STATE (chop)" rendered as "Working so far". Binding from now:
1. **Verdict words carry the mood.** `verdictWord(evidence_word, state_used)` renders "Works in choppy markets" / "Works when the market is expanding" / "Not working in choppy markets" / "Being tested in …" / "Not enough proof in …". The mood is the point of the polymorphic engine; it never hides in hover. Fix on TONIGHT, MARKET, COMMAND, FLOW in the coherence round.
2. **Graded, not cliffs.** Any candidate row shows a 0-100 score with its sub-score bars (base / nature / readiness / big buyers, per v2.6 §1.2 and §14.2) once `FUNNEL_GRADED` emits them; until then the existing score parts render as bars and the row says "scored by the older rules". Never "PASS 4/4 HARD GATES" as the headline.
3. **Backdrop sentence (L0-L7).** Every candidate card and the stock card carry the state-vector sentence ("World: neutral · Nerves: calm · Domestic funds buying · Market: choppy-recovering · Capital goods leading · Foreign holdings rising · Pattern: cheat entry"); L0-L5 exist in `market_state.json` today, L6/L7 from archetype/IPO class where present, else the phrase is omitted (never a blank).
4. **Teacher lanes organise the entry screens.** SETUPS and COMMAND group candidates by the four engines (Manas · Umang · Sakata/Homma · Chhirag) with each engine's one-line core edge as its explainer and its in-state verdict as its header word.
5. **Mother/child on the stock card.** Weekly mother structure and daily child entry ladder (v2.6 §2.4, §14.3) are the chart card's two layers.
6. **Data layer counts as UI work.** `FUNNEL_GRADED` shadow A/B, `PRESENCE_DVWAP120` chip, the L0-L7 stamp and in-state labels in payloads are un-parked and built first (author drop-in code in v2.6 §13.3, reconciled in design/research/POLYDOC_V2_AUTHOR_CODE2_RECONCILED_2026-11-08.md), with honest "not computed yet" only where a feed truly does not exist.
7. **Ledger before done.** `POLYDOC_V26_UI_LEDGER_2026-11-08.md` (running) maps every §1-§12/§14 item to graph node + payload + screen; MISSING rows become brief items or graph nodes; nothing is "done" on screen that the ledger marks MISSING.


## 3-second gate (owner, 8 Nov 16:05: "I see no improvements in usability, UI, UX, data viz")
Binding for every screen, every round, including the four already signed off:
1. The brief states the one question the screen answers.
2. The hero visual must answer it in three seconds without reading any sentence; the orchestrator writes down what the capture shows before reading its text, and rejects the round if that is not the answer.
3. Compression is not design: fitting the old panels into one viewport is rejected. The hero visual is chosen by the dataviz form heuristic (small multiples for "which of these N", ranked bars for "who is highest", a band/strip for "is this unusual vs normal", a river/line for "how is it changing"); the old panels stay reachable in drawers.
4. Self-attack on the signed-off four (orchestrator, 16:10): TONIGHT strip + ticks answer "how is the market, what size" (keep). MARKET river answers "how broad is the market" (keep); "Who is buying" is sentences, acceptable. COMMAND's radial wheel does NOT answer "who had big buyers today" in three seconds (29 spokes, no ranking) → replace on the face with ranked bars (top names by signs on, the 10-sign bar beside each, the wheel moves to a drawer). FLOW's treemap answers "which industries are coiling" only after the min-n fix (keep, fix shade).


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


## Owner decisions from edition-2 contradictions (delta ledger section D, 8 Nov 15:40)
1. **Order routing**: edition 2 §5 Phase 2 has the system placing Dhan orders; Page 4 translation and the ledger say the tool never places or cancels an order. Until the owner says otherwise: never (buttons read "Copy order").
2. **Open-heat cap**: Pryzby 5% vs the owner's ULTRA_HIGH 12%. Owner's number stands (12%); Pryzby's 5% is the SHADOW_0_5PCT arm.
3. **+4R trim**: 20% (x = 1/(m+1) at 4R) vs 25% (SAKATA_CHHIRAG_DERISK_4R). Both are study arms; the UI shows the arm actually simulated and names it.
4. PCA gates 55/35 (author) vs terciles (house): house terciles on the face, author's fixed bucket as a second label (reconciliation 3.6).
5. Cold/Hot operator state: DEFER (reconciliation 3.4); the "you: calm" chip is owner input only.
6. GARCH: as-of refit only (reconciliation 4.1); never the look-ahead version.
7. Dalton's 94% figure: hypothesis, never a constant.


VISUAL STANDARD (8 Nov 18:50, binding): design/ux_overhaul/VISUAL_STANDARD_2026-11-08.md: text budget per face (textDensity <= 180 words), a visual per panel chosen by chart form, minimum visualsOnFace, the per-screen additions table, clutter removals; a round that lowers visuals on the face is rejected.
