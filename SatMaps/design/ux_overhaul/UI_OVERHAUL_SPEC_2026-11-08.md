# SatMaps UI/UX overhaul — spec for a beginner trader

Owner order, 2026-11-08: "Drop all other work... UI/UX overhaul only... data depth datapoints should not be wiped off.. everything needs to be just visualized better, for me (a beginner trader), to understand everything without having to struggle with the technicals... especially the Quant and advanced analytics; frequent screenshots and visual analysis required... save tokens without degrading quality."

Inputs: `design/UX_DIRECTOR_AUDIT_2026-11-08.md` (defects), `design/ux_overhaul/DATAPOINT_INVENTORY_2026-11-08.md` (every datapoint, being generated), `design/screens/snapshot_2026-11-08/` (before captures). Identity stays brutalist newsprint + Electric Blue (blue = ACT only).

## 1. The lens: what a beginner needs from every panel

Every panel answers four questions in this order, visually not textually where possible:

1. **What is this?** One plain sentence, the panel title. Title = what the reader learns ("Foreign money is leaning long"), never the dataset ("Foreign futures positioning").
2. **Is it unusual?** The hero visual shows today against the stock's / market's own normal (band, percentile strip, or "vs the last 60 sessions"). Words-vs-normal, not percentiles: "highest in 3 months", "about average", "lowest since the flush".
3. **What do I do with it?** One verdict word from a fixed set (§3) plus the action phrase: Watch / Wait / Buy stop above… / Stand aside / Hold.
4. **Why should I believe it?** Behind a hover or a "Why" drawer: the evidence sentence, sample size, study verdict string, data source and build time. All current datapoints live here; nothing is deleted.

Layout rule per screen (one viewport at 1600×1000):
```
[nav]
[one-line plain status: what this screen is · what to do here · data as of 6 Nov close]   ← replaces the debug bar; file names/counts/build time on hover
[STATE CARD, same component on every screen that needs it: market state in words + 1 visual]
[HERO: the screen's answer as a full sentence, 22 px]  [HERO VISUAL: one chart that shows the answer in 3 s]
[ACTION LIST: the names/groups to act on, each with verdict word + plain action + tiny visual]
[▸ Details drawers: every other panel of today's screen, collapsed, each keeping its full data]
```

## 2. Non-negotiables

- **No datapoint wiped.** The inventory ledger maps every pre-overhaul datapoint to its new place (hero / action row / drawer / hover). The ledger column "new place" must have zero "missing". Consolidate duplicate renderings (same number drawn twice) into one, keep the data.
- **Jargon behind hover.** Any phrase in the vocabulary map (§3) renders in body text only in its plain form; the technical phrase appears in a hover card with a one-line meaning and the number.
- **Advanced analytics get a picture first.** Quant/PCA/GARCH/HAC/FDR/R-multiples/percentiles: a visual (band, dots, strip, small multiples) and a one-line meaning precede any number. The number stays.
- **Verdict words, one set, everywhere** (§3). "NOT YET PROVEN" dashed stamps disappear as stamps; the status becomes the word in the panel header.
- **One rendering per panel.** NEW/CLASSIC toggles go; the better rendering stays on the screen, the other moves to LAB › Retired (code kept). Choice per panel recorded in the ledger.
- **Legacy/V1 model text** moves to LAB › Retired with its last date. The live state engine speaks alone.
- **Scale:** body ≥ 13 px, captions ≥ 12 px, hero 22–26 px, mono only for numbers and labels, never for sentences.
- **Blue = ACT only.** Everything else ink/paper/rust/grey as today.
- **No new screens, no removed screens.** Nav stays as is (owner rule). RECORD/COMPARE/LIEFLAT doors: owner decision pending; untouched.

## 3. Vocabulary map (ledger term → body text → hover meaning)

| today on screen | body text (plain) | hover card (keeps the technical) |
|---|---|---|
| PROVEN | **Proven** | "Passed the live test: n ≥ 300 trades, lower confidence bound > 0, last 12 months ≥ 0." + the numbers |
| PROMISING-IN-STATE (+0.68 ADR vs random at D20 (n 183)) (chop) | **Working so far** | "In choppy markets, names like this moved +0.68 of a normal day more than random picks over 20 days, in 183 cases. Not yet live-tested." |
| WEAK-IN-STATE / UNPROVEN / INSUFFICIENT-N | **Not enough proof yet** | the cell numbers + why (too few cases / no lift) |
| CONTRADICTED (live paper −0.58R over 40 trades) | **Not working now** | "Last 40 paper trades lost 0.58 of risk each on average. Watch only." |
| ATTENTION-ONLY / WATCH LIST / NOT YET PROVEN | **Watch only** | reason sentence |
| UNDER_TEST / STUDIED, NOT LIVE / UNTESTED | **Being tested** | what test, since when, n so far |
| FAILED · HISTORY STUDY / FAILED · LIVE | **Failed the test** | which test, the number |
| ARMED · UNTESTED | **Ready, untested** | gates passed list |
| STAND ASIDE | **Stand aside** | reason |
| PILOT 0.25× | **Small test size** | "A quarter of normal size, because it is still being tested." |
| EXPANDING · bounce · day 9 after flush | **Market is recovering: 9 days since the washout, more stocks rising** | engine state string + the three rules that set it |
| STRIKE / strike day; sizes ×0.5: not a strike day | **Half size today** / **Full size today** | "Strike day = the market itself is pushing; today it is not, so size is halved." |
| 43 in 100 rising: mixed (strong is 60+) | **43 of every 100 stocks are above their 50-day line: mixed** | thresholds |
| ADR / 1.5 ADR / +0.68 ADR | **a normal day's move** / **1½ normal days** | "ADR = average daily range over 20 sessions = ₹x for this stock" |
| R / −0.58R / +1.02R / mean R | **per ₹1 risked: lost ₹0.58** | "R = profit divided by the risk taken at entry" |
| n 183 / n=0 / too few | **183 cases** / **no cases yet** | — |
| 95% CI / bootstrap CI / CI-low | **likely range** (shown as a band on the visual) | "95% of resamples fall inside this band" |
| HAC t / BH q / FDR | **strength of proof** (3-level: weak / moderate / strong) | the t and q values |
| D1 / D5 / D20 / D60 drift | **next day / 1 week / 1 month / 3 months** | session counts |
| router / router state / chop / CHOPPY / TRENDING | **market mood** (choppy / trending / recovering / expanding) | engine state id |
| W3 index, legacy dip-buy model, V1 | (not in body) → LAB › Retired | last date, why retired |
| PCA absorption / PC1 share | **how much stocks move together** (low / normal / high) | PC1 variance share |
| GARCH vol / realised vol pct | **how jumpy prices are now** (calm / normal / jumpy) | the vol number and percentile |
| DVWAP / AVWAP / VWAP | **average price paid** (by everyone / since the event) | definition |
| dvz / delivery z / turnover z | **far more shares changed hands than usual** (x× normal) | z value |
| RS 97 / RS rank | **stronger than 97 of 100 stocks** | window |
| ER / efficiency ratio | **how straight the trend is** (choppy / clean) | value |
| footprint / presence / in_play | **signs of big buyers** | which signals fired |
| What: … Do: … Producing: yes · 2,643 names (today_slice.json) · built 19:38 7 Nov | **What this screen is · what to do here · data as of 6 Nov close** | file name, row count, build time |

Rule: the map grows; every new phrase an executor meets gets a row before it ships.

## 4. Process (how the overhaul runs)

- **Screen order** (method-first): TONIGHT → MARKET → COMMAND → TODAY → MAP → RADAR → FLOW → EP → IPO → SETUPS → HOLDINGS → LAB. One screen per brief.
- **Per-screen brief** contains: the inventory rows for that screen with the "new place" column filled by the orchestrator, the wireframe ASCII + element manifest (this file §5), the vocabulary rows that apply, the capture command, and the done-test. Executor = the owner's ladder (Grok → Sol → DeepSeek; Haiku when all fail), via `ladder_run.py`.
- **Screenshot loop per screen**: executor captures 1600×1000 + 390 wide after every build (`design/screens/overhaul/<screen>/<round>.png`), compares to the wireframe element by element, fixes, re-captures. Haiku pre-screens the final captures at half scale against the manifest and the vocabulary (grep the rendered DOM for jargon) and returns a pass/fail table. The orchestrator (Fable) views full-size only the final capture and any Haiku-flagged item, then signs off or returns one round of fixes. Owner sees every signed-off screen.
- **Done-test per screen**: (1) one viewport answers in a plain sentence + one hero visual; (2) ledger "new place" zero missing; (3) DOM grep for the §3 left-column phrases = 0 outside hover cards and LAB; (4) zero NEW/CLASSIC toggles; (5) captions ≥ 12 px, body ≥ 13 px (computed style check); (6) `npx tsc --noEmit` clean for touched files, vitest for touched components; (7) blue only on ACT; (8) 390-wide capture has no overflow.
- **Token discipline**: executors do the looping; Haiku does the first read of every capture at 0.5 scale; Fable views ≤ 2 full-size images per screen round; briefs reference files instead of pasting them.

## 5. Wireframes (element manifests)

Manifests list every element; "keeps" names the inventory ids that move into it. Filled per screen as the inventory lands. First two below.

### 5.1 TONIGHT (routine, 4 steps)
```
┌ nav ───────────────────────────────────────────────────────────────── 6 Nov · close ┐
│ Tonight's routine: four steps, about ten minutes.                    (hover: 74 names · presence.json · built 19:34) │
├ ROUTINE rail (keep as is) ┬─ STEP 1 · THE WEATHER ────────────────────────────────────┤
│ ① Weather  now            │ Market is recovering: 9 days since the washout, more stocks  │  ← hero sentence 24 px
│ ② Unusual  29 · 0 ready   │ rising each day. Trade half size tonight.                     │  ← action in the hero
│ ③ My list  0 pinned       │ [STATE CARD: breadth strip 43/100 with the 60+ "strong" mark │  ← ONE visual (the gauge+lollipop+legacy
│ ④ Holdings none           │  + 10-session dot row; words: "mixed, improving"]             │     timeline consolidate here)
│ ✓ Done                    │ Tonight: only names with unusual buying are worth a look.     │  ← 16 px, not 11 px grey
│                           ├─ LANES TONIGHT ──────────────────────────────────────────────┤
│ trades today 0/4          │ lane (plain words)      · how many · status word · names     │
│                           │ New listings resting    · 1        · Working so far · SYMBIOTEC (small test size) │
│                           │ Results jump 8–12%      · 3        · Working so far · VEDPOWER SATIN OMAXE        │
│                           │ Strong stock pulled back· 70       · Being tested   · ADANIPORTS GCSL NAVINFLUOR  │
│                           │ Washout dip             · 5        · Not working now· (stand aside) DEEPINDS …    │
│                           │ Unusual buying          · 29       · Watch only     · MMFL ACE TTKPRESTIG         │
│                           │ (each status word hovers to the evidence sentence from the ledger; each name opens its card) │
│                           ├ ▸ Why this state · ▸ Engine tonight (teacher counts 422/32/68/57) · ▸ Market in detail ┤
│                           │                                                     [ NEXT → UNUSUAL ] │
└───────────────────────────┴───────────────────────────────────────────────────────────────┘
```
Keeps: state banner (once), breadth 43/100, 10-session row, strike-day sizing (as "half size"), the ENGINE TONIGHT teacher counts (drawer), the MARKET summary block (drawer "Market in detail", full text), the lane table with every evidence string (hover), forward-paper line (drawer), keyboard hints (footer).

### 5.2 MARKET (one viewport; the rest in drawers)
```
┌ nav ─────────────────────────────────────────────────────────────────────────────────┐
│ How strong the market is, and how much risk to take.                  (hover: today_slice.json · 2,643 names · built 19:38) │
├ STATE CARD (same component as TONIGHT) ──────────────┬─ FOREIGN & DOMESTIC MONEY (new flow panel, keep; retitle) ─┤
│ Market is recovering: 9 days since the washout.      │ Foreign money is leaning long: 24.6% of their index bets are │
│ Half size tonight.                                   │ long, highest in months.   [sparkline + band]               │
│ [breadth river, 60 sessions — the hero visual]       │ Foreign vs domestic cash: not enough history yet (plain)      │
│ [50-day strip under it, 36.7% with the 50% line]     │ Big buyers this month: ₹46 cr mid-size · ₹77 cr large blocks  │
├ ▸ Why this state (the 4 gates as ✓/✗ sentences)  ▸ Nine market gauges (VIX, spread, co-movement…, each as a band with a plain word)  ▸ Which setups fire today (teacher grid, full)  ▸ Index lines (Nifty vs Smallcap)  ▸ Where the move is (sectors, LAB) │
└───────────────────────────────────────────────────────────────────────────────────────┘
```
Keeps: everything on today's MARKET page: gates row (drawer, each tile becomes "word + band"), teacher setup grid (drawer, unchanged data), hairline index chart (drawer), gauge + lollipop (consolidated into the state card; data kept), river + strip (hero), disclaimer footer.

(5.3–5.12 are written per screen when its inventory rows are in; same format.)

## 6. Sign-off record

| screen | brief | rounds | Haiku pre-screen | Fable gate | owner |
|---|---|---|---|---|---|
| TONIGHT | UX_TONIGHT_2026-11-08 (+R2) | 13 (+R2) | checker r13 pass (1 justified hit) | 12:35 accepted after R2 (r14) | signed off 8 Nov 14:40 |
| COMMAND | UX_COMMAND_2026-11-08 | 5 (Sol 1-3, Haiku 4-5) | checker r5 all pass | 14:12 accepted | signed off 8 Nov 14:40 |
| FLOW | UX_FLOW_2026-11-08 | 5 (Haiku) | checker r5 pass (9 label repeats justified) | 14:35 accepted | signed off 8 Nov 14:40 |
| IPO | UX_IPO v1 + V2_VISUAL + coherence | 19 | checker r19 pass | 18:15 accepted (3-s gate yes) | signed off 18:25 by orchestrator on delegation, conditional on FOLLOWUPS_A |
| COHERENCE round (TONIGHT r19, MARKET r10, COMMAND r15, FLOW r12) | UX_COHERENCE | — | all five pass | 18:15 accepted | signed off 18:25 by orchestrator on delegation, conditional on FOLLOWUPS_A |
| SETUPS | UX_SETUPS v2 (+R2) | 13 | r13 pass (fits 1,000) | 19:00 signed off conditionally (orchestrator on delegation) | — |
| TODAY | UX_TODAY_2026-11-08 | 7 (Haiku) | r7 pass (masthead font/overflow shared) | 19:40 signed off conditionally (orchestrator on delegation; 3-s gate yes) | FOLLOWUPS_A item 15 |
| MAP | UX_MAP_2026-11-08 | 5 (Haiku) | r5 pass (tile min-font, shared masthead open) | 19:50 signed off conditionally (orchestrator on delegation; 3-s gate: money yes, leaders no) | FOLLOWUPS_A item 16 |
| RADAR | UX_RADAR_2026-11-08 | 7 (Haiku) | r7 fits 1,000; words 327 | 20:50 structure accepted, NOT signed off (visuals on face decreased) | v2 grammar pass restores Quiet row + third dot row |
| DESK (v2) | OVERHAUL_V2 step 2 + comps round 4 | 5 (Haiku) | r5 verify 29/29, checker clean (masthead shared) | 22:05 accepted by orchestrator on delegation (3-s gate: all three yes) | by-mood CI fields; coach rows; masthead in grammar pass |
| TONIGHT (v2) | V2_TONIGHT_2026-11 | 4 (Opus 5.5, designer+executor) | checker v2_r4 clean except shared masthead (11px labels, 390 overflow); verify 41/41; 178 face words | 21:45 self-gated on the 3-s test (mood, what works, big buyers, action all answered); orchestrator gate pending | owner pending; report design/agent_briefs/_V2_TONIGHT_report.md |
| STOCK CARD (P3) | UX_STOCK_CARD_2026-11-08 | 2 (Haiku) | verify cardAgreesWithRow 8/8 + 6/6; vitest 648 | 22:40 accepted as structure (orchestrator on delegation) | 227 words, Retired move, boxes -> v2 grammar pass |
| MARKET | UX_MARKET_2026-11-08 (+R2) | 4 (+R2) | checker r4 all pass | 13:08 accepted after R2 (r5) | signed off 8 Nov 14:40 |
| MARKET (v2) | V2_MARKET_2026-11 | 6 (Opus 5.5, designer+executor) | checker v2_r6 all pass (fits 1,000; overflow390 0); verify 54/54; 177 face words (≈231 strict); tsc 0; vitest 668 | 21:50 self-gated on the 3-s test (mood two tiers, rising vs usual, will it hold, who leads: all yes); orchestrator gate pending | owner pending; report design/agent_briefs/_V2_MARKET_report.md |
| TODAY (v2) | V2_TODAY_2026-11 | 5 (Opus 5.5, designer+executor) | checker v2_r5 clean except shared masthead (11px labels); overflow390 0; fits 1,000; verify 49/49; 158 face words (308 strict); tsc 0; vitest 692 | 22:08 self-gated on the 3-s test (which moved + unusual today, broad vs narrow, who climbs: all yes); orchestrator gate pending | owner pending (emerging min 3 vs 5 still open); report design/agent_briefs/_V2_TODAY_report.md |
| COMMAND (v2) | V2_COMMAND_2026-11 | 4 (Opus 5.5, designer+executor) | checker v2_r4 clean except shared masthead (11px labels, 390 overflow at div.sm-root); verify 45/45; 179 face words; tsc 0; vitest 692 | 22:07 self-gated on the 3-s test (who leads, footprint vs own normal, none on the ready list, industries, dip verdict: all yes); orchestrator gate pending | owner pending; report design/agent_briefs/_V2_COMMAND_report.md |
| MAP (v2) | V2_MAP_2026-11 | 7 (Opus 5.5, designer+executor) | checker v2_r7 clean except shared masthead (11px labels, 390 overflow 22 at div.sm-root); fits 1,000; verify 53/53; 158 face words; tsc 0; vitest 705 (52 files) | 22:33 self-gated on the 3-s test (money to industrials, banks/IT flat-down; IT the only 20-session leader, fading; Transport Infrastructure climbing; week's phase moves mostly down: all yes); orchestrator gate pending | owner pending (hero now ranks by money moved, not money traded; rank-slope window fix); report design/agent_briefs/_V2_MAP_report.md |
| DESK (v2 final, 10 Nov) | open-rounds brief + reviews 9 Nov | cloud pass (Opus builds, Fable 5.2 finish) | checker r130 clean; verify 85/85; tsc 0; vitest 775/776 (lab_provenance baseline, source file not in the cloud copy) | 10 Nov gated by the cloud orchestrator from the r130 capture; not yet seen by the owner | edge book (block 2), conviction list (block 3), order line from the conviction list; 179 face words |
| TONIGHT (v2 final, 10 Nov) | open-rounds brief + reviews 9 Nov | cloud pass (Opus builds, Fable 5.2 finish) | checker r130 clean; verify 62/62; tsc 0; vitest 775/776 (lab_provenance baseline, source file not in the cloud copy) | 10 Nov gated by the cloud orchestrator from the r130 capture; not yet seen by the owner | review FIX items applied 9 Nov |
| MARKET (v2 final, 10 Nov) | open-rounds brief + reviews 9 Nov | cloud pass (Opus builds, Fable 5.2 finish) | checker r130 clean; verify 82/82; tsc 0; vitest 775/776 (lab_provenance baseline, source file not in the cloud copy) | 10 Nov gated by the cloud orchestrator from the r130 capture; not yet seen by the owner | Muhurat hatched; null odds stated plainly |
| COMMAND (v2 final, 10 Nov) | open-rounds brief + reviews 9 Nov | cloud pass (Opus builds, Fable 5.2 finish) | checker r130 clean; verify 65/65; tsc 0; vitest 775/776 (lab_provenance baseline, source file not in the cloud copy) | 10 Nov gated by the cloud orchestrator from the r130 capture; not yet seen by the owner | coach lanes on face; whole names beside industry bars |
| TODAY (v2 final, 10 Nov) | open-rounds brief + reviews 9 Nov | cloud pass (Opus builds, Fable 5.2 finish) | checker r130 clean; verify 79/79; tsc 0; vitest 775/776 (lab_provenance baseline, source file not in the cloud copy) | 10 Nov gated by the cloud orchestrator from the r130 capture; not yet seen by the owner | 8 review items |
| MAP (v2 final, 10 Nov) | open-rounds brief + reviews 9 Nov | cloud pass (Opus builds, Fable 5.2 finish) | checker r130 clean; verify 73/73; tsc 0; vitest 775/776 (lab_provenance baseline, source file not in the cloud copy) | 10 Nov gated by the cloud orchestrator from the r130 capture; not yet seen by the owner | rotation map; two rule changes still with the owner |
| FLOW (v2 final, 10 Nov) | open-rounds brief + reviews 9 Nov | cloud pass (Opus builds, Fable 5.2 finish) | checker r130 clean; verify 50/50; tsc 0; vitest 775/776 (lab_provenance baseline, source file not in the cloud copy) | 10 Nov gated by the cloud orchestrator from the r130 capture; not yet seen by the owner | lead groups first; tightness x strength plot |
| EP (v2 final, 10 Nov) | open-rounds brief + reviews 9 Nov | cloud pass (Opus builds, Fable 5.2 finish) | checker r130 clean; verify 55/55; tsc 0; vitest 775/776 (lab_provenance baseline, source file not in the cloud copy) | 10 Nov gated by the cloud orchestrator from the r130 capture; not yet seen by the owner | independent review not run; one flaky height reading on load (1016 once, 1000 on two re-runs) |
| IPO (v2 final, 10 Nov) | open-rounds brief + reviews 9 Nov | cloud pass (Opus builds, Fable 5.2 finish) | checker r130 clean; verify 53/53; tsc 0; vitest 775/776 (lab_provenance baseline, source file not in the cloud copy) | 10 Nov gated by the cloud orchestrator from the r130 capture; not yet seen by the owner | review F1-F9 applied |
| SETUPS (v2 final, 10 Nov) | open-rounds brief + reviews 9 Nov | cloud pass (Opus builds, Fable 5.2 finish) | checker r130 clean; verify 53/53; tsc 0; vitest 775/776 (lab_provenance baseline, source file not in the cloud copy) | 10 Nov gated by the cloud orchestrator from the r130 capture; not yet seen by the owner | watch list + per-row edge mark; independent review not run |
| HOLDINGS (v2 final, 10 Nov) | open-rounds brief + reviews 9 Nov | cloud pass (Opus builds, Fable 5.2 finish) | checker r130 clean; verify 89/89; tsc 0; vitest 775/776 (lab_provenance baseline, source file not in the cloud copy) | 10 Nov gated by the cloud orchestrator from the r130 capture; not yet seen by the owner | populated face proven on a synthetic fixture only |
| LAB (v2 final, 10 Nov) | open-rounds brief + reviews 9 Nov | cloud pass (Opus builds, Fable 5.2 finish) | checker r130 clean; verify 45/45; tsc 0; vitest 775/776 (lab_provenance baseline, source file not in the cloud copy) | 10 Nov gated by the cloud orchestrator from the r130 capture; not yet seen by the owner | edge table drawer; checker jargon 1 = evidence word UNTESTED in the LAB legend, allowed on LAB |


See also: design/ux_overhaul/AUTHOR_P1_FLOW_LAYMAN_2026-11-08.md (author Page 1 flow dashboard translated into this lens; updates 5.2).

See also: design/ux_overhaul/AUTHOR_P2_FUNNEL_LAYMAN_2026-11-08.md (author Page 2 graded funnel translated; feeds SETUPS and COMMAND briefs).

See also: design/ux_overhaul/AUTHOR_P3_WORKBENCH_LAYMAN_2026-11-08.md (author Page 3 single-stock workbench translated; feeds the stock-card brief).

See also: design/ux_overhaul/AUTHOR_P4_LIVE_SENTINEL_LAYMAN_2026-11-08.md (author Page 4 live sentinel translated; feeds the HOLDINGS brief, live mode).

See also: design/ux_overhaul/AUTHOR_P5_LAB_LAYMAN_2026-11-08.md (author Page 5 research lab translated; feeds the LAB brief).

COHERENCE ADDENDUM (8 Nov 14:50, binding): design/ux_overhaul/COHERENCE_ADDENDUM_2026-11-08.md: one definition per concept, window on every number, min-n on shares, rank basis on the card, inline explainers on first use, no contradicting markers.


VISUAL STANDARD (8 Nov 18:50, binding): design/ux_overhaul/VISUAL_STANDARD_2026-11-08.md: text budget per face (textDensity <= 180 words), a visual per panel chosen by chart form, minimum visualsOnFace, the per-screen additions table, clutter removals; a round that lowers visuals on the face is rejected.
