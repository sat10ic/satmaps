# SatMaps — attention revamp: critical review + plan (no code)

2026-10-28 · builds on `FABLE_REVIEW_2026-10-26.md` (FR) and `PRESENCE_ENGINE_SPEC_2026-10-28.md` (PES) · DRAFT for owner.
Screens: `design/screenshots/live_audit_2026-10-26_v2/<name>.png`. Code: `web/src/…`. Markers: plain = Certain · Likely: · Assumption: … — tell me if wrong. · Unverified:

**Answer:** keep every tab and every analytic. Change what lights up. A 3-level grammar (FLASH / CONTEXT / DRAWER) makes brightness equal the number of metrics sitting at their own extreme today. On a quiet day COMMAND goes almost all ink. On 26-Oct ACUTAAS and HILINFRA would have been the brightest rows; that night no screen showed them.

**Premise fixes:**
1. `rts_tokens.css` is the old RTS prototype palette: SatPixel font, coral/teal (`design/prototype/rts_tokens.css:44-118`). The app imports `web/src/theme/tokens.css` (`main.tsx:6`: Newsprint + `--signal #1f3bff`). This plan uses that file.
2. The screenshots are older than the code. The capture's snipe table has 11 columns (`00_command`); the code has 6 (`CommandScreen.tsx:77`). The drawer KPI tiles and readings are now in Layer 2 (`EdgeDrawer.tsx:291-303`). Counts below give both.
3. `dvz` is a z-score of ln(delivery value) against the stock's own prior 60 sessions (`web/tools/footprint.py:30,117-131,160`), not a multiple. PES §6's "deliv 3.4x" for dvz 3.40 is a unit error (§B.3 fixes it).
4. This replaces FR §5.3 (cut to 5 tabs) and FR §5.2's "cut the tab". Tabs stay; their content is re-drawn.

---

## A. Critical review

Verdicts: **HERO** · **EXC** (draws only as an exception) · **HOVER** · **DRAWER** · **LAB** · **KILL**. "Decides?" = changes a trade decision today.

### COMMAND (`00_command`, `00_command_dark`; `views/command/CommandScreen.tsx`)

| Element | Decides? | Cost | Verdict | Cite |
|---|---|---|---|---|
| FLUSH stamp + sentence | yes: no buys | med | HERO; FLASH only on a regime flip | `RegimeClock.tsx:120-125` |
| Phase ticks, 3-day dumbbell | yes: timing | low | CONTEXT | `RegimeClock.tsx:127-139` |
| Breadth gauge "17" | no: 4 breadth numbers across 4 screens (FR exec #4); dark mode loses the scale | high | CONTEXT word "breadth 17 (usual 51)"; gauge stays MARKET's hero | `RegimeClock.tsx:130-133`, `00_command_dark` |
| Last-40 spark + brake | brake yes; spark no | med | brake CONTEXT, FLASH on flip; spark → LAB (L02 exists) | `RegimeClock.tsx:55-66` |
| "legacy verdict: STAND ASIDE" | no; contradicts FLUSH | med | KILL → hover | `CommandScreen.tsx:248` |
| Captions "TICK GAUGE · REGIME ENGINE" ×3 | no | low | KILL | `00_command` |
| Snipe rows | yes | high in capture (PROVEN·WEAK ×4, STRENGTH ticks, QTY 0 ×4) | keep; footprint cell → C4 | `CommandScreen.tsx:77-92` |
| "▶ Buy now: reclaim bar" on a FLUSH day, 0 shares | contradicts the header | high | KILL in FLUSH | `SnipeChips.tsx:11` |
| Other setups, 5 ARMED rows | watch only, UNTESTED | med | CONTEXT; lights only by its own count | `OtherSetups.tsx:31-41` |
| Cluster card, 70-px sparklines | no (unreadable) | med | → GROUPS (C6); spark → HOVER | `CommandScreen.tsx:119-127` |
| **Two "losing steam" lists that disagree** (Personal Care vs Plastic Products / Gems) | creates doubt | high | one list, one source (alerts EXIT_WATCH) | `CommandScreen.tsx:108` vs `:197` |
| In-play card | partly; score UNTESTED and blind to footprint | med | merge into Presence (catalyst chip + CONTEXT rows) | `CommandScreen.tsx:142-167`; PES §9.2d |
| *(absent)* ACUTAAS / HILINFRA | the miss | — | ADD the Presence panel (PES §6) | PES §0.1 |

### Stock drawer (`drawer_lp_*`, `drawer_arch_*`, `drawer_layer2_forensics`; `views/today/edge/EdgeDrawer.tsx`)

| Element | Decides? | Cost | Verdict | Cite |
|---|---|---|---|---|
| "AI ANALYSIS Pending" bar | no | med | KILL while pending | `EdgeDrawer.tsx:269` |
| Stamp, plan line, gates, dual ruler | yes | low | HERO | `:202-225`, `drawer_arch_top` |
| READINGS ×3 + 7 KPI tiles | no; REACTOR value gates nothing; "Coil READY" contradicts STALK | high | → C5; tiles → DRAWER | `drawer_lp_top`, `:293-303` |
| Barfi cells **Break = "No" and Bid = "No" hard-coded** | never changes | med | KILL; timeframe cells → HOVER | `views/setups/advisor.tsx:206-207` |
| Lollipop + triangle row + "CONSTRUCTIVE 13/20" strip | "who?" yes, three rows for one answer | high | → C1 | `drawer_lp_mid` |
| 150-character chart title | no | med | "Where is the edge?" | `:277` |
| Character rows: "Selling dried up ✗ 209%" under gate "DIPPED · PASS" | yes | low | CONTEXT; the ✗ FLASHes when it contradicts a PASS | `drawer_lp_mid` |
| Forensics, 8 tiles | no | low | DRAWER | `drawer_layer2_forensics` |

### TODAY (`tab_today`; `views/today/TodayScreen.tsx`) and RADAR (`tab_radar`; `views/radar/`)

| Element | Decides? | Cost | Verdict | Cite |
|---|---|---|---|---|
| TODAY 5-KPI strip (breadth 12.6 vs 17 on COMMAND) | no | med | one CONTEXT line | `:137-143` |
| TODAY emerging cards ×6 (reactor gauges, "100 places") | no: reactor gates nothing | high | → C3 | `:290-295, :362-372` |
| TODAY top-6 themes | scan | med | keep; rows lit by member counts | `:164-181` |
| TODAY rail: full copy of the regime clock | no | high | KILL → compact chip | `:414` |
| RADAR "PROVISIONAL – thresholds in cluster_radar.py" | no (developer text) | med | KILL → honesty line | `RadarScreen.tsx:135` |
| RADAR theme tells (4 exit dots + sentence) | yes: act/hold/exit | low | HERO; FLASH at ≥ 3/4 | `ThemeTells.tsx:112` |
| RADAR seismograph | unusual? But W_DVZ = W_TZ = 0 hides delivery and tickets | med | keep + ring for members at n ≥ 4 | `RadarScreen.tsx:31-51` |
| RADAR lifecycle board | repeats the seismograph | high | DRAWER (group click) | `:145-148` |
| RADAR treemap | where's the money | ? | keep + C3 | `:149-152`; Unverified: below the fold |

### MARKET · MAP · FLOW · SETUPS · EP · IPO · LAB

| Element | Decides? | Cost | Verdict | Cite |
|---|---|---|---|---|
| MARKET hero sentence, gauge, barcode | yes | low | HERO | `MarketScreen.tsx:109-129` |
| MARKET "legacy: STAND ASIDE" | no | med | KILL | `tab_market` |
| MAP 6-KPI strip | duplicate | med | KILL → one line | `tab_map` |
| MAP treemap | yes | med | HERO + C3; Reactor colour mode → LAB | `MapScreen.tsx:260` |
| MAP "industries rising" | duplicates TODAY | med | DRAWER | `MapScreen.tsx:383` |
| FLOW scatter, 511 equal dots | coil UNPROVEN; dots open nothing (FR) | high | HERO; grey CONTEXT; lit only at coil3Adr ≤ 1.1 **and** n ≥ 2 | `FlowScreen.tsx:103-137` |
| FLOW "21 clear 4 gates" vs ~47 blue dots | contradiction | med | fix the count | `FlowScreen.tsx:99` |
| SETUPS "21 PASS 4/4 · ACT NOW" | misleads (v1 −0.88R, n 83: FR) | high | KILL "ACT NOW" → "is it working" line | `SetupsScreen.tsx:107` |
| SETUPS 5 focus + 12 watch cards | no | high | EXC: only setup types with a scorecard ≥ 0 (today none) | `views/setups/focus.tsx` |
| SETUPS R-paths + type scorecard | yes (answer: no) | low | HERO | `tab_setups` |
| EP waffle + "Jumps have not paid much" | yes | low | HERO | `EpScreen.tsx:92-105` |
| EP 84 rows, paired bars | partly | high | CONTEXT; a Holding row FLASHes on today's delivery exception | `EpScreen.tsx:130` |
| EP "next day confirmed 1 of 7" (a link) | yes, buried | — | CONTEXT line in the hero | `tab_ep` |
| IPO "55 in 100" / "67 of 123" / "33 in 100" | one fact, three framings | med | one sentence | `IpoScreen.tsx:113-120` |
| IPO card list + table, same names | duplicate | high | KILL the list | `IpoScreen.tsx:134` |
| IPO jitter strip | yes | low | HERO; near-buy dots FLASH | `tab_ipo` |
| LAB (ledger, brake, scatter, registry) | is it working | low | keep all | `LabScreen.tsx:84-107` |

---

## B. The attention model

### B.1 Levels and tokens (`theme/tokens.css`)

| Level | When | Look | Motion |
|---|---|---|---|
| **FLASH-3** | stock n ≥ 6 of 10; group ≥ 2 members at n ≥ 4; regime or brake flip | lit cells `--signal`; row `--signal-tint`; 2 px `--signal` left rule; weight 700 | on a *new* session only: `lf-pop` (`lieflat/lf.css:16`), 40 ms stagger, one 600 ms `--shadow-signal` blink, then static |
| **FLASH-2** | n = 4–5 | lit cells `--signal`; 1 px rule; weight 600 | `lf-fade` once (`lf.css:14`) |
| **CONTEXT** | always (n ≤ 3, all depth) | `--text-muted`, `--fs-meta` mono, `--rule-hair`, no colour | none |
| **DRAWER** | hover / click | raw z, thresholds, history, n/CI | `--dur` 160 ms |

Reserved: solid `--signal` + `--shadow-signal` at rest + the word BUY = ACT only. `--down` = selling or exit; `--amber` = warning; `--up` / `--down` = signed numbers. FLASH never carries a buy word: brightness means "unusual", not "buy" (PES §1.2). Reduced motion is already honoured (`tokens.css:103`). Every tab gets an **honesty line** (CONTEXT): `What · Do · Producing: yes | UNTESTED | stale since <date>`.

### B.2 Routing (the PES §9.1 ten + the audit list)

| Metric | Own-normal basis | FLASH cell if | Copy | Consumer today |
|---|---|---|---|---|
| dvz | z ln(delivery value), 60 sessions | ≥ 2 | "delivery {dvx}× its usual" | footprint class |
| tz | z ticket size | ≥ 1.5 | "bigger tickets ({tx}×)" | footprint class |
| LS | close vs VWAP, in ADR | ≥ 0.5 | "bought into the close" | footprint class |
| DCR | close in the day's range | ≥ 0.85 | "closed at 93% of range" | footprint class |
| volumeZ | z ln volume (`features.py:617`) | ≥ 2 | "volume {rvol20}× usual" | none |
| pocketPivot | (`features.py:605`) | true | "up-volume beat every down day in 2 weeks" | none |
| ret_adr | move ÷ ADR | ≥ 1.5 | "moved {x}× a normal day" | none |
| RS21 | **vs the market, not its own history** | ≥ 90 | "beating 9 in 10 stocks this month" | none |
| NR7 / insideDay | own 7 days | true | "tightest day in 7" | none |
| coil3Adr | 3-day span ÷ ADR | ≤ 1.1 | "3 days inside {x} normal days" | none |
| sas10 | 10-session gates | [why] chip (PES §6) | — | none |
| reactor value | — | never | HOVER; keep the ▲/▼ direction | direction only |
| ddr20, chopState, marketEr15 | — | never | CONTEXT words / HOVER | none |
| basketIgnition | never computed | — | KILL from every spec | — |

Certain (grep of `web/src`): of the audit's display-only fields, only `ddr20` reaches React (`StockCharacter.tsx:11,51`). Presence is the first consumer of the rest.

### B.3 Copy generator (`lib/attention.ts`, new)

`say(metric, today, own)` returns words only when the metric is an exception. It uses ratios: **new nightly fields** `dvx = dv / median(own prior 60)` and `tx` in `footprint.py`, and the existing `rvol20` for volume. Until those fields exist it uses a z ladder: 1–2 "above its usual", 2–3 "well above", ≥ 3 "rare for this stock". The hover keeps the raw "z 3.4 vs its own 60 sessions". Banned in default copy: percentiles, bare z values, metric codes.

### B.4 COMMAND, quiet day (illustrative. Assumption: a calm NORMAL session has 0 names at n ≥ 6 — tell me if wrong)

```
┌ SatMaps COMMAND RADAR TODAY MARKET MAP IPO EP FLOW SETUPS LAB      ‹date› · EOD ┐
│ What: tonight's plan · Do: nothing unusual · Producing: yes / Presence UNTESTED  │
│ NORMAL  no flush in 10 sessions · |········▌| · breadth 54 (usual 51)            │
├ PRESENCE · UNTESTED · nobody at 6+ · 2 at 4–5 · yesterday ‹k/n› moved ──────────┤
│ ‹name› PRESENT  ■■■■□□□□□□ 4  delivery well above usual · closed near high   ⓘ  │ FLASH-2
│ ‹name› BUILDING ■■■■□□□□□□ 4  three days of above-usual delivery             ⓘ  │ FLASH-2
│ 3 news-only names ▸                                                (muted)      │
├ LEADER PULLBACKS · ink only ─────────────────────┬ GROUPS · ink only ────────────┤
│ ‹sym› STALK wait > ‹px›  ▪──◆─▶ ‹R›  ‹spark›     │ ‹group› quiet ‹k/n›          │
├ OTHER SETUPS · UNTESTED · muted ─────────────────┴ positions: none on file ──────┤
```
Loud marks: 2.

### B.5 COMMAND, 26-Oct replay

```
┌ SatMaps COMMAND RADAR TODAY MARKET MAP IPO EP FLOW SETUPS LAB      26 Oct · EOD ┐
│ What: tonight's plan · Do: no buys, stalk · Producing: yes / Presence UNTESTED   │
│ FLUSH day 0 · fell 3.0% in 3 days · |▌······│·· · breadth 17 (usual 51) · brake ON│
├ PRESENCE · UNTESTED · lit: 8 at 6+, 19 at 4–5 · hindcast line (PES §6) ─────────┤
│▐ACUTAAS  PRESENT ■■■■■■□□□□ 6 delivery rare for it · closed 93% · pocket pivot ⓘ│ FLASH-3
│▐         results tomorrow · buy-stop / stop from presence.json                   │
│▐HILINFRA IGNITED ■■■■■■□□□□ 6 delivery + tickets rare · 3-day build · +12.9%  ⓘ│ FLASH-3
│▐DRREDDY  ‹tier›  ■■■■■■■□□□ 7 ‹chips from presence.json› · no catalyst        ⓘ│ FLASH-3
│ ONESOURCE BUILDING ■□□□□□□□□□ 1 closed 91% · results tomorrow           (muted) │
│ +24 lit (SSWL 7; INFY ITCHOTELS MRPL TTML 6; …) · news-only ▸ · LAB →           │
├ LEADER PULLBACKS · 4 · 0 buyable ─────────────────┬ GROUPS ─────────────────────┤
│ SKYGOLD    STALK ✕ results tomorrow ▪─◆─▶ open    │ ▼ Personal Care exit watch  │
│ DPABHUSHAN STALK wait > 2,248       ▪─◆─▶ 4.7R    │ Oil refiners moving 2/12    │
│ SAMBHV · ONEPOINT STALK             ▪─◆─▶ 2.0/7.9R│ positions: none on file     │
├ OTHER SETUPS · UNTESTED · LEMONTREE 2.1R · SAGILITY ⚠ results out · … (muted) ──┤
```
Sources: PES §0.1 and §9.1 (counts, chips, +12.9%), `00_command` (snipe and group rows). DRREDDY is lit honestly: 7 flags, −0.1% the next day (PES §9.3). Unverified: the 4 snipe names' n; their sparks stay ink until `presence.json` exists. Loud marks: about 7, against **about 57** in the capture (Likely: hand count ±5), and the capture showed neither winner.

---

## C. Representation upgrades (more depth, fewer elements)

| # | Element | Replaces | Encodes | Spec · motion |
|---|---|---|---|---|
| C1 | **Exception heat-strip** | 20-day lollipop (`00_command`), footprint word (`CommandScreen.tsx:88-89`), triangle row, CONSTRUCTIVE strip (`drawer_lp_mid`): 4 → 1 | per day: dvz, tz, LS, DCR in 4 stacked cells (inked = own extreme); cap = class | 20×4 in rows, 60×4 in the drawer · today's column pops once |
| C2 | **Presence exception bar** | PES §6 score bar + in-play ticks (`CommandScreen.tsx:156`): 2 → 1 | the 10 §9.1 flags in a fixed order; count printed | 100×12 px; shows PES §2.2's primary term; P score goes in [why]. **Needs owner OK** (changes PES §6) · cells pop on a new session |
| C3 | **Exception-lit treemap** (MAP + RADAR) | lifecycle board, 6 emerging cards, Reactor mode: 3 → 0 | area = traded value (unchanged); blue water level = participation k/n; ink = members at n ≥ 4 | lit from member counts, since W_DVZ = W_TZ = 0 · new tiles pop once |
| C4 | **Row spark + glyphs** | STRENGTH ticks, per-row EVIDENCE, duplicate chips: 3 → 1 | 20-day close (`F2Spark`); ◆ delivery, ▲ close lift, ■ close ≥ 85%, each drawn on its day | 90×22 · static |
| C5 | **Vs-normal row** (drawer) | 7 KPI tiles + 3 readings: 10 → 1 | rvol20, dcr10, adr/adrmax, ti, rs63 as word tokens; inked only when an exception | one line · fade once |
| C6 | **GROUPS card** | cluster card + exit card + 5 sparklines: 2 → 1 | state word, k/n ticks (`TickInline`), ● members at n ≥ 4 | state flip pulses once |
| C7 | **Regime band** | gauge, legacy line, last-40 spark, 3 captions: 6 → 1 line | stamp, phase ticks, breadth word, brake word | flip only |

Untouched: the MARKET breadth gauge and barcode, the FLOW scatter, both treemaps, the seismograph, the theme-tell dots. **RRG:** I don't know where an RRG chart renders; `web/src` has "RRG" only as exit-sign text in `ThemeTells.tsx`. To find out: grep `manas_os/` and `design/prototype/`.

---

## D. Kill list + manifest (element types; Likely: hand counts ±3)

| Screen (stage) | Before: capture / code | After | Kill | Manifest after |
|---|---|---|---|---|
| COMMAND (scan → exit) | 36 / ~30 | 24 | gauge, legacy line, last-40 spark, captions, Buy-now-in-FLUSH chip, In-play card, second exit list, sparklines | honesty; C7 (4); Presence per PES §6 (8, with C2); snipe rows (6, with C4); other setups (4); C6 (3); positions |
| Drawer (entry, size) | 29 / ~26 | 12 above the hero | AI bar, Break/Bid, long title, triangle row, constructive strip | head, dates, stamp+why, plan, gates, dual ruler, C5, EdgeStrip ×3, hero + C1, RS line |
| TODAY (scan) | ~30 | 18 | copied clock, KPI strip, emerging gauges | honesty, breadth line, 5 controls, C3, themes table (6), v1 door |
| RADAR (scan) | ~25 | 17 | caption, lifecycle board → drawer | honesty, lenses, tells (4 parts), seismograph + ring, C3, group detail |
| MARKET (scan) | ~12 | 9 | legacy line | honesty, sentence, gauge, barcode, chip, hairline, 2 folds |
| MAP (scan) | 19 | 14 | KPI strip, Reactor mode, rising dumbbell | honesty, 6 controls, legend, C3, NEW/LOST, sectors, read-all |
| FLOW (entry) | ~10 | 9 | wrong count | honesty, 3 controls, lit scatter, table |
| SETUPS (working?) | 40+ | 10 | ACT NOW, 4 scatters + heatmap → LAB | honesty, working line, scorecard, R-paths, EXC cards, names, door |
| EP (entry) | ~18 | 14 | paired bar | honesty, hero, waffle, dumbbell, confirm line, filters, lit rows, watch list |
| IPO (entry) | ~26 | 17 | card list, 2 framings | honesty, sentence, lit jitter, 3 stats, filters, table, changed |
| LAB (working?) | 9 | 10 | — | + honesty line |

---

## E. Order of work

| Wave | Scope | Reuse | Done-test |
|---|---|---|---|
| **0 (blocker)** | PES §7 steps 1–3 (`presence.json`); `dvx`, `tx` in `footprint.py` | — | 26-Oct replay lists ACUTAAS and HILINFRA (PES §4.5) |
| **1** | COMMAND + Presence; `lib/attention.ts` (one unit test per B.2 row); C2, C4, C6, C7; In-play merge | `components/regime/RegimeClock.tsx`, `components/visual/PlanRulerMini.tsx`, `EventChip.tsx`, `lieflat/F5TickRows`, `lieflat/F2HairlineLine`, `evidence/EvidenceBadge`, `lib/fitRows.ts`, `lieflat/lf.css` | 26-Oct replay at 1600×1000 matches B.5 element for element with no scroll; a quiet replay matches B.4; DOM `[data-att]` FLASH-3 ≤ 5 and FLASH-2 ≤ 12; reloading the same session plays no pulse; dark-mode screenshot shows the lit cells; grep finds no "×" printed from a z |
| **2** | drawer (C1, C5, kills), RADAR, TODAY, MAP (C3) | `components/visual/FootprintStrip.tsx` (`fpDay`, `fpClass`), `views/today/edge/footprint.tsx`, `RadarScreen.tsx` Treemap | drawer ≤ 12 elements above the hero; one breadth number per screen; both treemaps lit the same for one session |
| **3** | FLOW, SETUPS, EP, IPO, MARKET, LAB | existing screens | each tab shows its honesty line and passes its D manifest in a screenshot |

---

## F. Risks

- **Blue does two jobs:** exception and ACT, told apart only by shadow + the word BUY. Fallback: ink-inverted FLASH cells.
- **Count ≠ direction:** DRREDDY and SSWL (7) stayed flat; MAHLOG (DISTRIBUTION) rose 11%. The signature is a volatility tell (PES §1). The hindcast line must stay in the panel header.
- **An equal-weight count of correlated metrics** (dvz/volumeZ/ret_adr; NR7/coil) over-lights big-move days. RS21 is not own-normal. Thresholds are UNTESTED, on 60 sessions.
- PES §9.1's distribution adds up to 1,475, not 1,533. Unverified: why 58 stocks are unscored.
- Stale screenshots (premise 2). The RADAR treemap was not captured. B.4 is illustrative.
- The In-play merge moves news-only names into muted rows: still shown, just quieter.
- Not run: app, DOM counts, replay.
