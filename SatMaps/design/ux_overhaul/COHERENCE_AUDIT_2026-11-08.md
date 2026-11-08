# Coherence audit: how the web app ranks, shades, stamps and labels (2026-11-08)

Scope: web/src screens TONIGHT, MARKET, COMMAND, FLOW, TODAY, MAP, RADAR, SETUPS, EP and the shared libs they import. Findings only. No code was edited.

Method: read each component and the libs it imports, grepped the backend builders in web/tools for the thresholds the screens depend on, and checked the two brief examples. Line numbers are from the files as they stand on this date.

Markers used: `Certain` = read in code. `Likely:` = inference from code, not run on data. `Assumption: ... tell me if wrong.` = a choice the code makes that the owner should confirm. `Unverified:` = the rule lives in a file I did not read or cannot resolve from source.

Abbreviations: "face" = visible text. "hover" = title or HoverTerm text. "n" = number of names behind a count. "window" = the data span the number uses.

Not read or not resolved (all rules below that depend on these are marked Unverified): `web/src/views/market/BreadthRiver.tsx` internals beyond the labels; `RegimeClock` PhaseTicks; `web/src/lib/edges.ts` (RS-quality and support-floor readings); `EdgeDrawer` PHASES rule; `GroupConstellation` y-axis; `ThemeTells` lead sentence; `cluster_radar.py` state thresholds; `build_theme_matrix` (legacy) windows for turnoverCr, volumeX, adtvCr; `build_ep.py` burst rule; `snipes.py` rank field; the MAP tile-size constants MIN_W and MIN_H (not located by grep in web/src).

---

## A. Rule table

Columns: id | screen | element | rule in words | file:line | window | min n | printed word(s) | what a beginner could misread.

### A1. TONIGHT (web/src/views/tonight, web/src/lib/tonight.ts, presence.ts, StateCard.tsx)

| id | screen | element | rule | file:line | window | min n | printed | misread |
|---|---|---|---|---|---|---|---|---|
| TN-01 | TONIGHT step 1 | breadth number and word | n = round(pct); "weak" if n<40, "mixed" if n<60, else "strong" | StateCard.tsx:15; tonight.ts:40 | regime.breadthPct (share of stocks above 50-day avg), today | none | "N of every 100 stocks rising: weak/mixed/strong" | "rising" reads as today's risers; the value is the 50-day share (C-01). Certain. |
| TN-02 | TONIGHT step 1 | breadth tail sentence | breadthWord: pct<40 weak, pct>60 strong, else mixed (raw value, not rounded) | tonight.ts:39; glossary.ts:170-175 | regime.breadthPct | none | "Most stocks are still weak." / "Most stocks are strong." / "The market is mixed." | At exactly 60 this says mixed while TN-01 says strong (C-02). |
| TN-03 | TONIGHT step 1 | size word | plain.sizeWord: 1 "Full size tonight"; 0.5 "Half size tonight"; 0.25 "Quarter size tonight"; 0 "No new buys tonight"; else "x times normal size tonight"; multiplier = sizeMult or 0.5 if brake active, else 1 | TonightView.tsx:102; plain.ts:18-21 | engine multiplier, today | none | "Full / Half / Quarter size tonight" | No reason given. The same multiplier gets a different sentence from regimeSay.sizeWords (X-08) (C-06). |
| TN-04 | TONIGHT step 1 | phase ticks, last 10 sessions | day count from last flush date: 0 = sell-off (tallest), 1-2 = bounce, 3-10 = recovering, 11+ = normal; sessions before the flush are hatched | tonight.ts:52-60; StateCard.tsx:9, 22-23 | last 10 sessions | none | "sell-off / bounce / recovering / normal" | Looks like a market reading; it is a calendar count from one date. Certain. |
| TN-05 | TONIGHT step 1 | phase row (4 words, one marked ●) | marketPhase maps FLUSH to SELL_OFF, STRIKE to BOUNCE, RECOVERY / FAILED_RALLY / ROTATION to RECOVERING, TREND to NORMAL; falls back from market_state phase to regime state | StateCard.tsx:11, 25; plain.ts:34-39 | today | none | "sell-off / bounce / recovering / normal" | Two phase systems on one step (TN-06 uses five words). Certain. |
| TN-06 | TONIGHT step 1 | router phase strip | fixed order FLUSH, BOUNCE, FAILED_RALLY, ROTATION, TREND; today marked from market_state.phase | TonightView.tsx:82-92; polyEngine.ts:25-27, 450-458 | today | none | "flush day / bounce / failed rally / rotation / trend" | Five words here, four in TN-05. Certain. |
| TN-07 | TONIGHT step 1 | "Tonight: only names with unusual buying are worth a look." | fixed sentence, no rule | TonightView.tsx:104 | n/a | n/a | the sentence | Reads as a conclusion from data; it is hard-coded. Certain. |
| TN-08 | TONIGHT answer | market sentence | stateSentence on market_state: BOUNCE "Market is bouncing after the washout: day N" plus ", more stocks rising" when router state is EXPANDING | plain.ts:103-114; TonightView.tsx:217 | today | none | "more stocks rising" | "rising" used for a trend state, not breadth. Certain. |
| TN-09 | TONIGHT step 2 | unusual count | count = rows with tier PRESENT or IGNITED; BUILDING excluded | presence.ts:59-64 (splitRows, unusualCount) | presence session (one day) | none | "N names had unusual buying" | "unusual buying" means only PRESENT or IGNITED. Certain. |
| TN-10 | TONIGHT step 2 | answer when none ready | nAct = rows with act true; "None is a buy yet." when 0 | tonight.ts:146-150 | today | none | "None is a buy yet." | Fine. Certain. |
| TN-11 | TONIGHT step 2 | row cap and order | top 5 rows; order = backend rank, then score | TonightView.tsx:114; presence.ts:60 | today | none | rows | "rank" is a backend field, definition unread. Unverified. |
| TN-12 | TONIGHT step 2 | reason words per tier | IGNITED "big buyers and price moving (+x%)"; PRESENT "big buyers present" (+ catalyst); BUILDING "building"; other tiers show catalyst only | tonight.ts:94-100 | day | none | those phrases | A row with no tier word shows only catalyst text, or nothing. Certain. |
| TN-13 | TONIGHT step 2 | flags bar "n of 10 flags on" | ten fixed flags in EXC_ORDER, on/off from backend exceptions; bar shows on/off per flag and the count | TonightView.tsx:42-43; presence.ts:67-95; attention.ts:36 | today | none | 10 ticks and a numeral | "flags" is not explained on the face; the aria-label is the only words. Certain. |
| TN-14 | TONIGHT step 2 | row brightness (attention level 0-3) | effective flags >=6 gives 3, >=4 gives 2, >=1 gives 1; volume, delivery and move count at most 2 together; at most 5 rows at level 3; stale data (session before expected) drops levels 2-3 to 1 | attention.ts:8-33; tonight.ts:129-130; TonightView.tsx:214 | today | none (flag count only; stackCount ignored) | no word; brightness only | Bold reads as "strong buy". attention.ts:2 says brightness means unusual, not buy. Certain. |
| TN-15 | TONIGHT step 2 | call word per row | with a decision row: lifecycle word; INVALIDATED shows reason; sell or veto gives "DISTRIBUTION" or "Avoid for now"; "Ready to buy" only when act; no decision row gives "Watch" or "Avoid for now" or "DISTRIBUTION" | tonight.ts:116-125; glossary.ts:156-167 | decision record, today | ACT needs maturity SUPPORTED, lifecycle ARMED or TRIGGERED, actionable, not stale | Watch / Avoid for now / Ready to buy / DISTRIBUTION | "Ready to buy" is a buy call. Certain. |
| TN-16 | TONIGHT step 2 | risk text | "thin volume" if capacityNote; "far from the stop" if stop.note is "wide" | tonight.ts:126; presence.ts:141-142 | today | none | "thin volume" / "far from the stop" | No number on face. Certain. |
| TN-17 | TONIGHT step 2 | hindcast line | "Yesterday's list: X of N moved big, Y fell." plus "Watch, don't chase." when hitRate < 0.5; messages for first night, no archive, unrecognised fields | tonight.ts:75-85 (chase rule at :83; Assumption at :82) | last scored night | none; one night decides the chase line | "moved big" | "moved big" is not defined on the face. The hover (presence.ts:153) gives >=1.75 ADR. Certain. |
| TN-18 | TONIGHT step 2 | "+N more on the Unusual screen · results due this week: W" | N = top rows minus shown; W = windowRows length | tonight.ts:151-154 | presence windowRows | none | "results due this week" | "this week" is the windowRows list, not a calendar week. Unverified: windowRows definition. |
| TN-19 | TONIGHT step 2 | catalyst words | filed today "results out"; results in 1 "results tomorrow"; else weekday of meeting date; fallback "results soon" | tonight.ts:87-92; presence.ts:122-127 | catalyst key | none | "results Mon" | Weekday could be read as the day of the market move. Certain. |
| TN-20 | TONIGHT step 3 | pinned line | "Trigger above Rs x" (trigger from decision row or presence entry) or "Wait for a quiet day after results"; risk "wrong if < Rs x" or "no wrong-if level" | tonight.ts:160-165 | today | none | "Trigger above", "wrong if < Rs" | The presence hover says levels are reference only, not proven (tonight.ts:166; presence.ts:133). Certain. |
| TN-21 | TONIGHT step 3 | "Orders to place tomorrow: N" | N = pinned rows with act true | tonight.ts:169-172 | today | none | "Orders to place tomorrow" | "Orders" reads as live orders; it is a data gate. Certain. |
| TN-22 | TONIGHT step 4 | holding word | EXIT gives "Exit"; TRIM or TAKE_PROFIT gives "Trim"; else "Hold" | TonightView.tsx:158 | positions file | none | Exit / Trim / Hold | Take-profit folded into Trim. Certain. |
| TN-23 | TONIGHT step 4 | "stop x% away" bar | gap = (close - stop) / close x 100; bar width = min(100, gap x 5) | TonightView.tsx:179, 184-185 | position close | none | "stop 3% away" | The x5 scale is not shown; a 20% gap fills the bar. Certain (scale), Likely (reading). |
| TN-24 | TONIGHT step 4 | damage reason | BETA_FLUSH "fell with the market"; RETAIL_SHAKEOUT "small holders shaken out"; DISTRIBUTION "big players selling"; MIXED "mixed cause"; no label "no fall to explain" | TonightView.tsx:159, 183 | positions file | none | the phrases | "no fall to explain" reads as the stock did not fall. Certain. |
| TN-25 | TONIGHT step 4 | entry vs now clause | fixed clause when entry state EXPANDING and now CHOPPY: "so the exit is tighter" | TonightView.tsx:190 | entry vs router | none | "Bought when the market was X; now it is Y" | Only one state pair gets a clause. Certain. |
| TN-26 | TONIGHT step 4 | exit plan text | replaces "router" with "market mood", "xR" with "times the entry risk", "legacy rule" with "older rule" | TonightView.tsx:188 | backend text | none | rewritten backend string | A backend wording change would break the substitution. Certain. |
| TN-27 | TONIGHT step 4 | trade cap | "trades today n / cap", warn when n >= cap | TonightView.tsx:252 | positions guardrails | none | "trades today 2 / 5" | "cap" not explained. Certain. |
| TN-28 | TONIGHT step 5 | finished-evening strip | last 20 weekdays ending at expected session; holidays not modelled; filled dot = finished | tonight.ts:187-192; TonightView.tsx:206 | 20 weekdays | none | filled / hollow dots | Holidays look like missed evenings. Assumption: holidays not modelled (tonight.ts:187). Tell me if wrong. |
| TN-29 | TONIGHT decision strip | lane status word | verdictWord(evidence_word): PROVEN or SUPPORTED "Proven"; PROMISING-IN-STATE "Working so far"; WEAK-IN-STATE, UNPROVEN, INSUFFICIENT-N and any unknown code "Not enough proof yet"; CONTRADICTED "Not working now"; ATTENTION-ONLY, WATCH LIST "Watch only"; UNTESTED, UNDER_TEST "Being tested" | plain.ts:4-13; DecisionStrip.tsx:78 | per lane study | none | the six words | An unknown code reads as "not enough proof". Certain. |
| TN-30 | TONIGHT decision strip | lane count | writer's tonight_count; "not read" when null | DecisionStrip.tsx:77 | today | none | "N names" | Fine. Certain. |
| TN-31 | TONIGHT decision strip | lane action word | PILOT gives "Small test size"; WATCH gives "Watch"; STAND ASIDE gives "Stand aside"; WATCH LIST gives "Watch only" | DecisionStrip.tsx:68 | today | none | action word | "Watch", "Watch only" and "Watch" (verdict) are three different things. Certain. |
| TN-32 | TONIGHT decision strip | Proven sentence | fixed text: "at least 300 trades, lower confidence bound above zero, last 12 months at or above zero" | DecisionStrip.tsx:61; plain.ts:82 | study | n >= 300 (text only) | the sentence | Reads as a live check; the face does not test the data. Certain (text), Unverified (whether the study meets it). |
| TN-33 | TONIGHT presence states | E2 stale line; E3 quiet day completes step 2 | E2 when presence session < expected; E3 when no unusual rows, step auto-complete | TonightView.tsx:115-116, 231 | presence vs freshness | none | "Quiet day: nothing unusual. Done in one step." | Fine. Certain. |

### A2. MARKET (web/src/views/market, plain.ts, polyEngine.ts)

| id | screen | element | rule | file:line | window | min n | printed | misread |
|---|---|---|---|---|---|---|---|---|
| MK-01 | MARKET hero | headline sentence | stateSentence on market_state: BOUNCE "bouncing after the washout: day N"; RECOVERING "recovering: N days since the washout"; SELL_OFF "in a sell-off. Wait for the close."; NORMAL "normal" | MarketScreen.tsx:126; plain.ts:103-114 | today | none | the sentences | "washout" and "sell-off" are used by several screens for different states. Certain. |
| MK-02 | MARKET hero | older headline (hover) | regimeSay head (4 regime states) and monitor verdict | MarketScreen.tsx:114-115, 126 | today | none | hover only | Can disagree with MK-01 on the same screen. Likely. |
| MK-03 | MARKET hero | size sentence | sizeWord(snipes.sizeMultiplier or brake fallback) | MarketScreen.tsx:127 | today | none | "Half size tonight" | Same conflict as TN-03 (C-06). Certain. |
| MK-04 | MARKET hero | mood word | moodWord(router state): CHOPPY "Trend: choppy, be selective"; EXPANDING "Trend: expanding" | MarketScreen.tsx:128; plain.ts:14-17 | today | none | "Trend: ..." | Hover says "the index is above its 200-session average with the 21-session cycle on" for every state. Certain (hard-coded). |
| MK-05 | MARKET hero | "Nerves: calm / normal / high" | India VIX 1-year percentile: below 33 "calm", above 67 "high", else "normal" | MarketScreen.tsx:129 | 1 year | none | calm / normal / high | Hover says VIX under 18 was called calm by the older rule. Two calm definitions. Certain. |
| MK-06 | MARKET hero breadth | headline breadth | regime.breadthPct, fallback monitor a50; feeds the compact breadth river | MarketScreen.tsx:118, 131 | today | none | breadth river | River rules unread beyond labels (BreadthRiver.tsx:87, 142, 194). Unverified. |
| MK-07 | MARKET KPI tiles | position bar | fixed positions by zone: below 40 gives 10; above 60 gives 90; else 50 | MarketScreen.tsx:160 | today | none | "weak" and "strong" ends | Looks like a percentile; it is a three-zone bar. Certain. |
| MK-08 | MARKET KPI tiles | hover "higher than X% of all sessions since 2016" | monitor percentile since 2016 | MarketScreen.tsx:73 | since 2016 | none | hover | Different universe from the 50-day figure on the same tile (C-14). Certain. |
| MK-09 | MARKET daily table | shading | is-hi at percentile 90 or above; is-lo at 10 or below (since 2016) | MarketScreen.tsx:57, 288 | since 2016 | none | ink / pink cells | Shading means extreme history, not good or bad. Certain. |
| MK-10 | MARKET uptrend chart | "STOCKS IN AN UPTREND: ABOVE 20 / 50 / 200-DAY AVG" | monitor a50 series, monitor universe | MarketScreen.tsx:164, 224 | monitor history | none | "50d X%" | Same "50-day" wording as the headline, different universe (MarketScreen.tsx:118 comment). Certain. |
| MK-11 | MARKET where-the-move-is | themes with 2+ stocks moving 4%+ on higher volume | cutoff of 2 (text); rule: close +/-4% and volume above prior day | MarketScreen.tsx:175-177, 265, 323 | today or last 5 sessions | 2 | "up 4%" / "down 4%"; title says "this week" for 5 sessions | "this week" is 5 sessions. Certain. |
| MK-12 | MARKET breadth thrust | thrust day = 4%-up count in top 3% of days since 2016 | per Learn text; washout provisional | MarketScreen.tsx:323; polyEngine.ts:77 | history since 2016 | none | "strong buying day" / "no strong buying day" | Thrust is a rank rule on counts, not a breadth percent. Certain (text), Unverified (backend rule). |
| MK-13 | MARKET gauges | market nerves word | pct thirds: below 33 "low", above 67 "high", else "normal" | MarketReadings.tsx:12-13 | 1-year percentile | none | "Market nerves: low / normal / high" | MK-05 prints "calm" for the same pct. Certain. |
| MK-14 | MARKET gauges | FII cash word | "buying" if today's net > 0 else "selling"; bar fixed at 75 or 25 | MarketReadings.tsx:12; polyEngine.ts:79 | today only | 1 session | "FII cash net, today only, 1 session" | One day's sign printed as a stance. Label does say one session. Certain. |
| MK-15 | MARKET gauges | trend persistence (Hurst) word | "near random" if value rounds to 0.50; "reversing" if below 0.5; else "persistent" | MarketReadings.tsx:12 | none | none | "Trend persistence: near random / reversing / persistent" | Exact string match on a rounded value. Certain. |
| MK-16 | MARKET gauges | stocks moving together, 20-day | bar = 100 x mean pairwise correlation; no word | polyEngine.ts:74-75 | 20 days | none | number | Bar scale not explained. Certain. |
| MK-17 | MARKET gauges | stock spread today | sd and 1-year percentile | polyEngine.ts:72-73 | 1 year | none | "x% sd" and "th pct" | "sd" undefined on face. Certain. |
| MK-18 | MARKET gauges | thrust / washout | thrust yes/no and washout yes/no; bar 100 when thrust | polyEngine.ts:76-77 | today | none | "thrust / no thrust · washout / no washout" | "PROVISIONAL rules" only in hover. Certain. |
| MK-19 | MARKET flow panel | FII index-futures long share sentence | bottom decile (lowest tenth of history) gives "unusually bearish on the index"; long share below 50 gives "more bets against"; else "more bets for"; "x of every 100 bets are long" | FlowPanel.tsx:72-73; plain.ts:52-53 | as-of session; expanding history | sparkline needs 2 points | the sentence | Index futures long share, not cash; "bearish" is a history rank. Certain. |
| MK-20 | MARKET flow panel | 5-day change in long share | positive "bought back x points"; negative "fell"; zero "unchanged" | FlowPanel.tsx:76 | 5 sessions | none | the phrases | Any non-zero change is named; no size cutoff. Certain. |
| MK-21 | MARKET flow panel | cash bars | needs 20 paired sessions; else "not enough history yet: N of 20" | FlowPanel.tsx:55-57 | last 20 paired | 20 | bars | Fine. Certain. |
| MK-22 | MARKET flow panel | "usual range (these 20 sessions)" band | band = 2nd to 19th of the same 20 sorted values | FlowPanel.tsx:86-89 | same 20 sessions | 20 | shaded band | Self-referential: "usual" is only these 20 days. Certain. |
| MK-23 | MARKET flow panel | big vs small companies | spread = large minus small return over 20 sessions; diverge bar clipped at 50 points | FlowPanel.tsx:60-65, 103; plain.ts:54 | 20 sessions | none | "Big companies lead by x points" | Bar saturates above 50 points. Certain. |
| MK-24 | MARKET flow panel | block tiers | under Rs 10 cr, Rs 10-50 cr, 50 cr and above, by daily trading size; net totals over 20 sessions | FlowPanel.tsx:107; plain.ts:55 | 20 sessions | none | tier labels | "Block buying by daily trading size" explained; "classified blocks" count not explained. Certain. |
| MK-25 | MARKET sector heat | "SECTORS: SHARE OF STOCKS IN AN UPTREND, LAST 30 DAYS" | darker = higher share above 50-day | MarketScreen.tsx:174 | 30 sessions | none | "uptrend" | Likely: "uptrend" means above 50-day here. Unverified backend rule (secHeat). |
| MK-26 | MARKET Nifty 500 panel | title "uptrend / not in an uptrend" | from monitor index check (1 of 4 verdict checks) | MarketScreen.tsx:153 | monitor | none | "uptrend" | Index check is one of four verdict inputs, not a trend definition. Certain. |
| MK-27 | MARKET Nifty chart | headline "over this range the Nifty 500 is +x%" | change from first common day, rebased 100 | MarketScreen.tsx:235-247 | selected range (3M, 6M, 1Y, 3Y, ALL) | none | % change | Fine. Certain. |
| MK-28 | MARKET Nifty chart | event markers | up triangle = strong buying day (THRUST); dot = buying confirmed (FTD); down triangle = heavy selling day (DIST) | MarketScreen.tsx:238 | event history | none | legend | "distribution" only in hover. Certain. |
| MK-29 | MARKET verdict (drawer, Learn) | ATTACK 4 checks, SELECTIVE 3, DEFENSIVE 2, STAND ASIDE 0-1 | count of 4 monitor checks; shown verdict changes only after calmK sessions | MarketScreen.tsx:330, 338; V_PLAIN :53 | monitor | 4 checks | the four labels | Labels drawn in BreadthRiver as stance words too (BreadthRiver.tsx:21). Certain. |
| MK-30 | MARKET drawer "older rule's call" | words per verdict | "broad and rising" / "be selective" / "be defensive" / "stand aside" | MarketScreen.tsx:140 | monitor | none | the four phrases | "rising" again (C-01). Certain. |
| MK-31 | MARKET setups caption | "being tested · attention only" | verdictWord("UNDER_TEST") | MarketScreen.tsx:145 | n/a | n/a | caption | Fine. Certain. |
| MK-32 | MARKET river (compact) | "Usual breadth, wider list" and "Rising minus falling, share" | typical = monitor a50 median; share = (adv - dec)/(adv + dec) | BreadthRiver.tsx:194 | history | none | hover | "usual" from a wider list, not the 785-name breadth. Certain. |
| MK-33 | MARKET river | run labels | runs of 7 or more sessions get a stance word (ATTACK / SELECTIVE / DEFENSIVE / STAND ASIDE) | BreadthRiver.tsx:138-139 | runs | 7 sessions | stance words in river | Runs of 6 get no label. Certain. |
| MK-34 | MARKET river | river axis labels | "RISING" (all stocks) or "UP 4%+" (movers) | BreadthRiver.tsx:142 | history | none | label | Fine. Certain. |

### A3. COMMAND (web/src/views/command)

| id | screen | element | rule | file:line | window | min n | printed | misread |
|---|---|---|---|---|---|---|---|---|
| CM-01 | COMMAND top band | breadth number and word | number = Math.round(breadthPct); word = breadthWord on the raw value (strong above 60; weak below 40; else mixed) | TopBand.tsx:35, 44; glossary.ts:170-175 | regime.breadthPct, today | none | "N of every 100 stocks rising: weak/mixed/strong" | Same value shows "weak" here and "mixed" on TONIGHT at 39.5-40 (C-02). Certain. |
| CM-02 | COMMAND top band | size word | sizeWord(sizeMult) plus regime sizeWords hover | TopBand.tsx:41 | today | none | "Half size tonight" | See TN-03 / C-06. Certain. |
| CM-03 | COMMAND top band | mood word | moodWord(router state) | TopBand.tsx:42 | today | none | "Trend: ..." | Certain. |
| CM-04 | COMMAND top band | phase ticks, 12 ticks | PhaseTicks (RegimeClock, not read) | TopBand.tsx:43 | days since flush | none | ticks | Unverified: tick rule. |
| CM-05 | COMMAND header | honesty line "Producing: not yet proven" | kind is "not yet proven" when nothingProven list is passed | CommandScreen.tsx:152; honesty.ts:52-53 | file freshness | none | "Producing: not yet proven" | Reads as "screen does not produce"; means no proven rule. Certain. |
| CM-06 | COMMAND snipe card | title "Strong stocks that dipped · N" with sub "Watch only until proven." | rows = engine candidates (optionally filtered by teacher setup) | CommandScreen.tsx:68, 84-85; snipes.ts:16-21 | today | none | title, sub | "Strong" = RS63 >= 70 gate (lpGates). Hover explains; face does not. Certain. |
| CM-07 | COMMAND snipe rows | row number "1, 2, 3" | index in engine candidate order | CommandScreen.tsx:68, 96 | today | none | row number | Looks like a rank; engine rank field exists (snipes.ts:9) and is not shown. Likely. |
| CM-08 | COMMAND snipe row | "beats N in 100" | N = round(rs63), 3-month strength | CommandScreen.tsx:103 | 63 sessions | none | "beats N in 100" | "beats" = outperforms N% of stocks over 3 months, not a buy. Hover only for the RS63 code. Certain. |
| CM-09 | COMMAND snipe row | "Buy window" chip | status ACT from engine; hover text is a fixed string for all rows | CommandScreen.tsx:54, 98 | today | engine rule (not in web) | "Buy window" | Fixed hover text says "Stop = 5-day low" for every row. Certain (text). |
| CM-10 | COMMAND snipe row | "Watch" chip | shown when not ACT and no trigger chip | CommandScreen.tsx:100 | today | none | "Watch" | Fine. Certain. |
| CM-11 | COMMAND snipe chips | trigger chips | RECLAIMED shows only when ACT: "recovered the buy level"; WAIT_RECLAIM: "waiting to recover the buy level" | SnipeChips.tsx:13-14; plain.ts:47-48 | today | none | the phrases | Code comment says "Buy now: reclaim bar" (SnipeChips.tsx:4) but the face text differs. Certain. |
| CM-12 | COMMAND snipe chips | "Little room before sellers" | supplyWall flag: first supply less than 1R above entry | SnipeChips.tsx:15 | today | none | "⚠ Little room before sellers" | "1R" is undefined on the face. Certain. |
| CM-13 | COMMAND snipe chips | "Day-3 target sits above supply" | timeStopAboveSupply flag | SnipeChips.tsx:16 | today | none | the phrase | "Day-3" and "target" undefined on face. Certain. |
| CM-14 | COMMAND snipe chips | "Gave back a recent jump" | gaveItBack flag: jumped on news in last 40 sessions and gave it back | SnipeChips.tsx:17 | 40 sessions | none | phrase | Fine. Certain. |
| CM-15 | COMMAND snipe row | footprint word | FP_WORD: ACCUMULATION "Buyers adding"; HEAVY_DELIVERY_UP "Heavy delivery, late lift missing"; ABSORPTION "Buyers soaking up supply"; QUIET "Quiet dip"; CHURN "Churning"; DISTRIBUTION "big holders selling (x% of volume)" | CommandScreen.tsx:65, 91 | last session | none | the words | "x% of volume" is rvol20 x 100, a ratio to 20-day usual, not a share of today's volume. Likely. |
| CM-16 | COMMAND snipe row | support floors | count of floors meeting the pullback and their text | CommandScreen.tsx:104; edges.ts (not read) | today | none | "n meet under the pullback" | Unverified: floorsOf rule. |
| CM-17 | COMMAND snipe row | 20-day strip glyphs | legend in header: diamond = delivery well above usual; triangle = close lifted late; square = closed near high | CommandScreen.tsx:87 | last 20 sessions | none | ◆ ▲ ■ | "◆" has four other meanings (C-11). Certain. |
| CM-18 | COMMAND snipe row | plan ruler "wrong below → buy at → one risk up" | stop, entry, entry plus one R (oneR from optionalExit, else entry + (entry - stop)) | CommandScreen.tsx:89, 106 | today | none | prices | "one risk up" explained in plain.ts:46 only. Certain. |
| CM-19 | COMMAND snipe row | room warning | warnRoom when first-supply room is below 1R | CommandScreen.tsx:89 | today | none | display not confirmed | Unverified: whether a warning is drawn. |
| CM-20 | COMMAND drawer "Size & risk tonight" | size line | sizeWord(mult) plus " (not a strike day)" when mult is exactly 0.5; then "x% of the account per trade ? y% open risk limit" | CommandScreen.tsx:114 | today | none | "Half size tonight (not a strike day)" | The parenthetical is added even when the brake caused the 0.5. The stray "?" is a defect (C-07). Certain. |
| CM-21 | COMMAND drawer "How this list is made" | fixed facts | "Tested on 2021-26 sell-offs"; "Exit check: day-3 close if it has not gained half its risk, else day 5" | CommandScreen.tsx:79 | n/a | n/a | fixed text | Reads as computed; it is fixed. Certain. |
| CM-22 | COMMAND presence panel | "Unusual buying as an entry: Being tested · watch only" | verdictWord of the top row's maturity (default EXPERIMENTAL) | PresenceWheel.tsx:45 | today | none | the sentence | Uses the top row only. Certain. |
| CM-23 | COMMAND wheel | centre number | IGNITED plus PRESENT count | PresenceWheel.tsx:195 | today | none | large number | Same unusual count as TN-09. Certain. |
| CM-24 | COMMAND wheel | tier colours and legend | IGNITED rust, PRESENT ink, BUILDING grey, SELLING paper-with-rust-edge; words from plain.ts | PresenceWheel.tsx:70, 139; plain.ts:41-45 | today | none | legend | Fine. Certain. |
| CM-25 | COMMAND wheel | spoke length | length from score (domain 0.24-0.92 mapped to 14-118); selling spokes point inward | PresenceWheel.tsx:68-69, 110 | today | none | spokes | "Longer = more unusual" (PresenceWheel.tsx:8). Certain. |
| CM-26 | COMMAND wheel | labelled names | top 8 by flag count | PresenceWheel.tsx:102 | today | none | tickers | "exc" = flag count. Certain. |
| CM-27 | COMMAND wheel | rim band | black band when an industry has 3 or more IGNITED or PRESENT names | PresenceWheel.tsx:149, 158; conceptPresence.ts:26 | today | 3 | black arc | Not explained on the face. Certain. |
| CM-28 | COMMAND wheel | cluster list | industries with 2 or more IGNITED or PRESENT names; "×N" count | PresenceWheel.tsx:126, 243 | today | 2 | "Clusters" rows | Threshold differs from CM-27 (C-10). Certain. |
| CM-29 | COMMAND wheel | "READY TO BUY TONIGHT: N" | model.ready = rows whose call is "Ready to buy" (act only); if 0: "Every unusual name is watch only: buying this signal lost money when tested." | PresenceWheel.tsx:239-240; conceptPresence.ts:68; glossary.ts:164 | today | ACT gate | count | The zero-line is hard-coded. Certain. |
| CM-30 | COMMAND wheel | "Selling (avoid for now)" list | avoid flag (DISTRIBUTION or NOISE tier) | PresenceWheel.tsx:127, 252-258; tonight.ts:121 | today | none | "Avoid for now" | Also "STAND ASIDE" in presence callOf (presence.ts:139). Three words for one state. Certain. |
| CM-31 | COMMAND wheel hover | raw codes | tier, rank and lifecycle printed raw (for example IGNITED, PRESENT, missing) | PresenceWheel.tsx:216, 230 | today | none | raw codes | Codes on the face in hover. Certain. |
| CM-32 | COMMAND other setups | summary count "Other setups forming (N)" | N regex-parsed from otherLead sentence; counts TRIGGER_READY plus STALK | CommandScreen.tsx:2, 158; archetypes.ts:127-130 | today | none | "forming (N)" | Ready names counted as forming; count read back from text. Certain. |
| CM-33 | COMMAND other setups header and foot | "Other setups forming: N, watch only"; foot "+N forming" | lead counts TRIGGER_READY plus STALK; foot = hidden ready plus forming | OtherSetups.tsx:24, 29, 53 | today | none | the lines | Ready counted as forming. Certain. |
| CM-34 | COMMAND other setups row | status word | TRIGGER_READY with no backtest: "ARMED · UNTESTED"; TRIGGER_READY otherwise "Watch · trigger set"; STALK "Watch"; WATCH "Watch" | archetypes.ts:51-53, 64-66; OtherSetups.tsx:43 | today | none | status words | STALK and WATCH both print "Watch", but WATCH means already triggered or blocked (archetypes.ts:53). Certain. |
| CM-35 | COMMAND other setups | stale trigger | STALK with price more than 2% above trigger flagged "trigger stale" | archetypes.ts:78; OtherSetups.tsx:43 | today | 2% | hover | Fine. Certain. |
| CM-36 | COMMAND other setups | row order | all TRIGGER_READY first, then best STALK per group, then remaining STALK | archetypes.ts:113-120 | today | none | list order | Order implies rank; it is a tier order. Certain. |
| CM-37 | COMMAND groups head | "Groups: N starting to move, N losing steam" | nMove = rows worded "Moving together" or "Starting to move" (ACTIVE and EMERGING); nExit = EXIT_WATCH stories | GroupsCard.tsx:73, 78 | cluster radar session | none | the header | "Starting to move" count includes "Moving together" groups. Certain. |
| CM-38 | COMMAND groups rows | state words | EMERGING "Starting to move"; ACTIVE "Moving together"; COOLING "Cooling"; EXIT_WATCH "Losing steam"; DORMANT "Quiet" | radar.ts:24-31; GroupsCard.tsx:64-70 | radar session | none | state words | Thresholds in cluster_radar.py (unread). Unverified. |
| CM-39 | COMMAND groups ticks | one tick per member with big buyers adding (k of n); share bar hatched when n is under 5 | accBreadth k/n; ShareBar hatch below 5 | GroupsCard.tsx:64, 87; RankedBarList.tsx:52 | radar window (unverified) | hatch below 5 | "k/n" | "Few" hatch rule is the 5-name rule. Certain. |
| CM-40 | COMMAND groups "● n" | members lit in presence (4 or more flags, not NOISE) | exceptionCount >= 4 and tier not NOISE | CommandScreen.tsx:142; GroupsCard.tsx:62, 88 | presence today | 4 flags | "● 3" | "4 flags" is the FLASH-2 level (attention.ts:8) under another name. Certain. |
| CM-41 | COMMAND groups "+N quiet" | rows beyond fit | GroupsCard.tsx:81 | fit by height | n/a | n/a | "+N quiet" | "quiet" here means not shown for space, not DORMANT. Likely. |
| CM-42 | COMMAND positions | action words | EXIT "▼ Exit"; TRIM_HALF_RECLAIM_WATCH "◆ Trim half, watch the reclaim"; HOLD "■ Hold"; TAKE_PROFIT "▲ Take profit"; RE_ENTER "▶ Re-enter"; HOLD_THROUGH "■ Hold through" | GroupsCard.tsx:26 | positions file | none | words | "◆" again (C-11). Certain. |

### A4. FLOW (web/src/views/flow, conceptCoil.ts, coilLadder.ts, vizCore.ts)

| id | screen | element | rule | file:line | window | min n | printed | misread |
|---|---|---|---|---|---|---|---|---|
| FL-01 | FLOW per name | coil state | ULTRA at or below 10; TIGHT at or below 15; NEAR at or below 25; LOOSE above 25; measured on true RMV (today_slice rows rmv, 0-100) | vizCore.ts:6-12; coil_breadth.py:13-15 | today | none | ultra tight / tight / near tight / loose | "tight" here is 15 or less. Certain. |
| FL-02 | FLOW coil map | block shade | darker = share of names coiling (ULTRA, TIGHT or NEAR) over block size; scale 0 to 0.6 (clamped) | CoilMap.tsx:53, 100; conceptCoil.ts:52-58 | today | none | block shade; "x/n coiling" | Confirmed from the brief: a 1-of-1 block is the darkest possible; 13-of-33 (39%) is lighter. Dashed border only when n is under 3 (CoilMap.tsx:100). Certain. |
| FL-03 | FLOW coil map | edge-case diamond | block has a name that is tight or ultra AND RS >= 75 | CoilMap.tsx:114-119; conceptCoil.ts:7, 35 | today | none | diamond; count shown if more than 1 and block is big | ◆ means edge case here, coiling-together in FL-15. Certain. |
| FL-04 | FLOW coil map | block tag "x% coiling" dark at 35% or more | CoilMap.tsx:130 | today | none | tag | Threshold not in legend. Certain. |
| FL-05 | FLOW coil map | hover "thin sample" | when block n is under 3 | CoilMap.tsx:131 | today | 3 | hover | Fine. Certain. |
| FL-06 | FLOW edge list | "Tightest and strongest (always shown)" | tight or ultra and RS >= 75 (EDGE_RS), not filtered by the view | CoilMap.tsx:156-157, 166; conceptCoil.ts:7 | today | none | "stronger than 75 of 100" | "always shown" bypasses the filters. Certain. |
| FL-07 | FLOW list KPIs | coiling; tight or ultra-tight; in the tightest zone; both tight and strong | coiling = ULTRA/TIGHT/NEAR; tight = ULTRA/TIGHT (<=15); prime = primeCoil (RS >= 85 and RMV <= 25); edges = tight and RS >= 75 | CoilMap.tsx:150-155; conceptCoil.ts:76-82; coil_breadth.py:50-52 | today | none | the four numbers | Two strength zones, 75 for edges and 85 for prime (C-19). Certain. |
| FL-08 | FLOW hero sentence | "Of N names on the list, X are coiling and Y are both tight and strong." | counts from flowCohort | conceptCoil.ts:88-91 | today | none | sentence | "names on the list" = flowCohort; the cohort rule is backend (unread). Unverified. |
| FL-09 | FLOW zoom | band labels ultra tight, tight, near, loose | band edges = data midpoints between state min and max; if any band empty, thirds of x-axis | conceptCoil.ts:61-68; CoilMap.tsx:183, 188 | today | none | band labels | Band edges move with the data, while the hover says 15 and 10. Certain (rule), Likely (effect). |
| FL-10 | FLOW zoom | "BOTH TIGHT AND STRONG" box | strength at or above 75; tightness left of the data-derived TIGHT/NEAR edge | CoilMap.tsx:198-199 | today | none | box label | Box width uses bnd[1], not 15. Likely. |
| FL-11 | FLOW zoom | ring | ring = prime (in the tightest zone); dashed rust ring = edge | CoilMap.tsx:215-216 | today | none | rings; legend "RING = in the tightest zone" | Two rings on one dot with different meanings. Certain. |
| FL-12 | FLOW ladder | which groups show | group shown when at least minTight strong names have RMV <= 25; strong = rs63Pctile >= rsMin (default 80; toolbar 70/80/85); liquidity floor Rs 3 cr (toolbar 3 or 5) | coilLadder.ts:14, 18-20, 37-38; CoilLadder.tsx:139-145 | today | minTight 3 (toolbar 2 or 3) | "N industries with 3+ strong names trading in a tight range" | "tight" here is 25 or less (NEAR included), while FL-01 tight is 15. Certain. |
| FL-13 | FLOW ladder | "On their own" bucket | tight names whose group fails minTight | coilLadder.ts:38, 49; CoilLadder.tsx:61 | today | none | "On their own" | Fine. Certain. |
| FL-14 | FLOW ladder | row order | group rank (industry rankTrajectory last value, 1 = strongest), then coiling share | coilLadder.ts:48; FlowScreen.tsx:84 | rank window (unread) | none | row order | Rank definition unread. Unverified. |
| FL-15 | FLOW ladder | diamond "the group is coiling together" | coiling/strong >= 50% AND group up share today >= 50 (1D window) | CoilLadder.tsx:66, 201; FlowScreen.tsx:85 | 1D | none | diamond (tooltip only) | Same glyph as FL-03 and CM-17. Certain. |
| FL-16 | FLOW ladder sentence | "Tight base in a group that is also coiling" | coiling/strong >= 50% | CoilLadder.tsx:112 | today | none | sentence | Same 50% cut as FL-15 without the 1D test. Certain. |
| FL-17 | FLOW ladder labels | ready (up to 3); lowest tightness (4); highest RS with RMV <= 15 (3) | coilLadder.ts:62-72 | today | none | ticker labels | "ready" = STRICT_READY (FlowScreen.tsx:82). Certain. |
| FL-18 | FLOW ladder rail | "Tightest strong names · tighter is longer" | RMV ascending, RS >= rsMin, top 12; bar domain 0-50 reversed | coilLadder.ts:55-59; CoilLadder.tsx:217 | today | none | rail | Reversed axis is the reverse of CoilMap's "lower = tighter" reading. Likely. |
| FL-19 | FLOW scatter x-axis | tightness, lower is tighter | x = rmv; domain from 2nd to 97th percentile of shown rows | FlowScreen.tsx:91-96, 100 | today | none | axis; hover "Tightness score (0 to 100)" | Fine. Certain. |
| FL-20 | FLOW scatter y-axis | "Strength" = rsPct; "Volume" = min(100, rvol20 x 50) | FlowScreen.tsx:98 | today | none | axis label | Volume scaled so 2x usual reaches the top; reads like a percent. Certain. |
| FL-21 | FLOW scatter prime | strength at or above 85 and RMV at or below 25; counted as "in the tightest and strongest zone" | FlowScreen.tsx:103-105, 148 | today | none | count | Same rule written in coil_breadth.py:16, 50-52; two code paths (C-19). Certain. |
| FL-22 | FLOW setup tiers | STRICT_READY "passes all gates"; NEAR_MISS_READY "nearly"; FORMING_WATCH "forming"; VETOED "blocked" | plain.ts:125-133 | today | none | tier words | "passes all gates" = 4 hard gates; gate list unread here. Certain (mapping). |
| FL-23 | FLOW strength words | "stronger than N of 100 stocks" | strengthWord(rsPct), rounded | plain.ts:135-138 | today | none | phrase | Percentile of RS, not money-weighted (TD-01). Certain. |
| FL-24 | FLOW breadth | hover "Weak below 40, mixed from 40 to below 60, strong from 60" plus word via breadthWord | FlowScreen.tsx:225; glossary.ts:170-175 | regime.context.breadthPct | today | none | breadth word | At exactly 60 the hover says strong, the word says mixed (C-02). Certain. |
| FL-25 | FLOW list header | "N names on the flow list" with hover "missing" | model.missing | CoilMap.tsx:148 | today | none | header | Fine. Certain. |

### A5. TODAY (web/src/views/today, web/src/lib/todaySlice.ts)

| id | screen | element | rule | file:line | window | min n | printed | misread |
|---|---|---|---|---|---|---|---|---|
| TD-01 | TODAY default order | "Strongest first" | sorts by money-weighted return over the selected window (tw) | TodayScreen.tsx:114, 118 | selected window (default 1D) | groups with 5+ stocks (MICRO_MIN) | "#rank" | "Strongest" is money-weighted return, not RS (C-12). Certain. |
| TD-02 | TODAY | micro groups | groups under 5 stocks are not ranked and listed as micro clusters | TodayScreen.tsx:35, 105, 133, 189, 221 | today | under 5 | "Small groups (under 5 stocks)" | Certain. |
| TD-03 | TODAY sort | "Reactor: busiest first" | sorts by share of members surging (surgeShare), then top reactor | TodayScreen.tsx:40, 120 | today | none | sort label | "busiest" reads as top reactor; it sorts by share (C-21). Certain. |
| TD-04 | TODAY toggle | "Surging only" | groups with at least one member with reactorSurge (reactor >= 5.0) | TodayScreen.tsx:108, 171 | today | 1 | toggle | Fine. Certain. |
| TD-05 | TODAY sort | "Rising inflow first / only" | rising flag: rank by leaders' return over 3M, 1M, 5D, 1D; each step must improve; climb at least ceil(0.15 x groups); today's rank no worse than 3M rank; at least half of stocks up over 5D; count at least 3 | todaySlice.ts:65-92; TodayScreen.tsx:116 | 3M, 1M, 5D, 1D ranks; 5D breadth | 3 | "▲ MONEY FLOWING IN"; "INFLOW"; "▲" | Ranks use leaders' return (top 3 / 20%), not the money-weighted hero. Certain. |
| TD-06 | TODAY group card | climb text "▲ N places up since 3M" | rank at 3M minus rank at 5D | TodayScreen.tsx:291; todaySlice.ts:85 | 3M to 5D | none | "places up since 3M" | "places" = rank positions among groups. Certain. |
| TD-07 | TODAY emerging list | list rule | count at least 3; climb above 0; surgeShare at least 20 or surgeAccum at least 2; surgeAccum at least surgeDist; sorted by surgeShare then climb | todaySlice.ts:186-190; EM_RULE TodayScreen.tsx:382 | today (surge) and 3M to 5D | 3 | "Emerging" section | Section title "Emerging" but stamp reads "Gaining" (TD-10). Certain. |
| TD-08 | TODAY emerging card | "k of n up today" | win["1D"] up over n, regardless of the page window | TodayScreen.tsx:390, 395; RankedBarList.tsx:50-56 | 1D | hatch below 5 | "1 of 3 up" | Shows the 1D breadth while TD-09 uses 5D. Certain (confirmed on brief example). |
| TD-09 | TODAY emerging card | "INFLOW" stamp | flow.rising (5D breadth at least half, rank rule TD-05) | TodayScreen.tsx:394; todaySlice.ts:88 | 5D | 3 | "INFLOW" | No tooltip on the stamp; the same card can show "1 of 3 up" and INFLOW. Certain. |
| TD-10 | TODAY group stamp | state word from legacy state | LEADING "Leading"; EMERGING "Gaining"; NEUTRAL "Steady"; FADING "Fading"; LOW_SAMPLE "Few stocks" | todaySlice.ts:56-63; TodayScreen.tsx:263-269 | legacy build (1 month, per hover) | LOW_SAMPLE under 4 | stamp words | Hover states rules (2 points, 65%, 1.2x) this code does not compute; Unverified. LOW_SAMPLE uses 4, the rest use 3 or 5. Certain. |
| TD-11 | TODAY top list | top 6 groups shown; "Show all N" | slice(0, 6) | TodayScreen.tsx:132, 193-194 | today | none | "Top 6 themes" | Fine. Certain. |
| TD-12 | TODAY group hero | money-weighted return over the window; each stock weighted by traded value, capped at 25% | TodayScreen.tsx:288 | window | none | hero percent | Fine. Certain. |
| TD-13 | TODAY group hover | "Leaders (top 3 / 20%)" return | lead field | TodayScreen.tsx:288 | window | none | hover | Leaders basis differs from hero (TD-12). Certain. |
| TD-14 | TODAY group | "x% pass trend" | share of members passing 8 trend-template checks (250+ sessions) | TodayScreen.tsx:289 | current | none | "x% pass trend" | "trend template" undefined on face. Likely. |
| TD-15 | TODAY group | "STOCKS UP u of n" bar | win[period] up over n; hatched under 5 | TodayScreen.tsx:339; RankedBarList.tsx:52 | window | 5 | "u of n" | Fine. Certain. |
| TD-16 | TODAY group | "TRADED Rs x Cr" with rank among groups | turnoverCr; rank by value | TodayScreen.tsx:340 | "Money traded today" (window unread) | none | "₹ Cr" | MAP says 20-day for the same kind of value (MP-10). Unverified: window. |
| TD-17 | TODAY group | "VS NIFTY 500 1M" | vsMarketTw1M minus Nifty, percentage points; bar scale plus or minus 20 | TodayScreen.tsx:341, 331 | 1 month, money-weighted | none | "x pts" | "pts" undefined. Certain. |
| TD-18 | TODAY group | "VOLUME x x usual" | volumeX (legacy themeRvol); hover says today against 20-day usual | TodayScreen.tsx:342 | today vs 20-day (hover) | none | "1.2x usual" | Window unread. Unverified. |
| TD-19 | TODAY reactor dial | ticks at 3.15 (usual) and 5.0 (surge); scale 0-6 | REACTOR_USUAL 3.15; REACTOR_SURGE 5.0 | TodayScreen.tsx:310-312; todaySlice.ts:172-174 | today | none | dial | Dial shows the group's busiest stock (TodayScreen.tsx:315), not the group median. Certain. |
| TD-20 | TODAY reactor word | Quiet below 2.5; Usual below 4; Busy below 5; Surge at 5 or above | reactorWord | todaySlice.ts:175-181 | today | none | Quiet / Usual / Busy / Surge | Usual band includes 3.15. Certain. |
| TD-21 | TODAY reactor line | "x% surging · N closed strong · M closed weak" | surgeShare = % of members with reactorSurge; closed strong = direction ACCUM (close above day's average price) | TodayScreen.tsx:320-321; group_weights.py:82; export_today_slice.cjs:87-93 | today | none | "% surging" | "closed strong" defined only in hover (todaySlice.ts:182). Certain. |
| TD-22 | TODAY header "Risers − fallers" | advances minus declines | statRow | TodayScreen.tsx:156 | today | none | "+N ▲" | Fine. Certain. |
| TD-23 | TODAY header "Above 50-day avg" | regime.breadthPct as "N in 100" | TodayScreen.tsx:145, 157; finetune.ts:87-91 | 50-day share | none | "N in 100" | Same label concept as TN-01 but a different phrase (C-01). Certain. |
| TD-24 | TODAY header "Nifty 500 today: N of 100 rose today" | advances over advances plus declines | TodayScreen.tsx:147, 159; finetune.ts:80-85 | today | none | "N of 100 rose today" | Second breadth number on the same row (C-01). Likely: universe is the statRow universe. |
| TD-25 | TODAY chips | glyphs EP, IPO, E, ■ | EP if ep; IPO if listed within 60 sessions; E if results within 10 sessions; ■ if other setup | todaySlice.ts:155-165 | sessions | none | glyphs | Legend exists (IdLegend). Certain. |
| TD-26 | TODAY chips | thin dot | traded value under Rs 50 lakh a day (0.5 Cr); 0.5-2 Cr in tooltip | todaySlice.ts:166-167; TodayScreen.tsx:350, 354 | adtvCr window (unread) | none | dot | Window unread. Unverified. |
| TD-27 | TODAY chips | 5-session strip | last 5 sessions; flat when absolute move under 0.25% | TodayScreen.tsx:351-362 | 5 sessions | none | strip; hover "x of 5 days up" | 0.25% flat cut not stated on face. Certain. |
| TD-28 | TODAY chips | "EDGE ENGINE" / EDGE / WAIT / CHECK tag | legacy edge verdict | TodayScreen.tsx:358, 172 | legacy | none | tag | Legacy context, not shared eligibility (hover says so). Certain. |
| TD-29 | TODAY legacy rail (v1) | "N setups clear all 4 hard gates tonight" / "No setup clears all 4 hard gates" | shortlist length; 4 hard gates | TodayScreen.tsx:477-496 (v1 section) | focus file | 4 | legacy rail text | Retired per title (TodayScreen.tsx:477), still printed. Certain. |
| TD-30 | TODAY group card | gold rank and "leading" frame | rank === 1 or rising gives sm-leading class; gold for rank 1 | TodayScreen.tsx:279, 281 | current sort | none | gold #1 | "Leading" frame is the sort's #1, not the state. Likely. |
| TD-31 | TODAY row | 20-session up strip | up20Cells(20) | TodayScreen.tsx:448 | 20 sessions | none | cells | Fine. Certain. |

### A6. MAP (web/src/views/map/MapScreen.tsx)

| id | screen | element | rule | file:line | window | min n | printed | misread |
|---|---|---|---|---|---|---|---|---|
| MP-01 | MAP colour = return | ramp span per window: 1D 3%, 3D 5%, 5D 6%, 7D 7%, 14D 9%, 1M 12%, 3M 20%, 6M 30%; 9-step ramp | MapScreen.tsx:26, 39-42 | selected window | none | none | up/down colour + ▲/▼ | Same colour means different sizes across windows. Certain. |
| MP-02 | MAP colour = vs Nifty 500 | relative value | MapScreen.tsx:27-28, valOf (unread) | window | none | none | colour | Unverified rule. |
| MP-03 | MAP colour = phase | industry or sub-industry edge phase (TURNING UP, POWERING UP, FALLING BACK and one more); under 4 stocks gives FEW STOCKS (sunken) | MapScreen.tsx:166, 281, 364; EdgeDrawer.tsx:55-58 | industry phase | under 4 | legend phases; "FEW STOCKS under 4, no phase" | "phase" here is industry edge phase, not market phase (C-05 / C-16). Certain. |
| MP-04 | MAP colour = rank change | rank change window chip 5D or 20D | MapScreen.tsx:268 | 5 or 20 sessions | none | "Rank change" | Rank rule unread. Unverified. |
| MP-05 | MAP colour = unusual activity (stock tiles) | own reactor: 5 or more blue; 4 or more sky; 3.15 or more light; else sunken | MapScreen.tsx:49-51 | today | none | legend | Legend swatches show share buckets (C-23). Certain. |
| MP-06 | MAP colour = unusual activity (industry and sub tiles) | share of stocks surging: 40 or more blue; 20 or more sky; above 0 light; else sunken | MapScreen.tsx:43-45 | today | none | "none / some / 20%+ / 40%+" | Fine for group tiles. Certain. |
| MP-07 | MAP colour = edge | EDGE up; WAIT blue; WATCH and NARROW light; CHECK amber; THIN and NO EDGE sunken | MapScreen.tsx:52, 280 | legacy verdict | none | legend | Legacy. Certain. |
| MP-08 | MAP colour = flow | stock tiles with funds or promoters buying (structure.json) | MapScreen.tsx:168, 284 | structure file | none | "(untested)" | Rule in structure.json (unread). Unverified. |
| MP-09 | MAP liquidity floor | floors Rs 0, 0.5, 2, 10 cr per day; dim or hide | MapScreen.tsx:29, 273, 301 | 20-day traded value (comment) | floor | "≥ Rs 2 Cr/day" | Window differs from TD-16 (C-x). Certain. |
| MP-10 | MAP tile area | area = 20-day traded value, Rs cr | MapScreen.tsx:23, 37 | 20 days (comment) | none | "₹x Cr" | Window unread at source; TODAY says "traded today". Unverified. |
| MP-11 | MAP small tiles | tiles below MIN_W x MIN_H folded into "+N more" | MapScreen.tsx:69-90 | none | none | "+N more" | Constant values not located. Unverified. |
| MP-12 | MAP labels | name label only when tile is at least 90 wide and 36 high; value label on 8 largest by abs(return) x value | MapScreen.tsx:244, 299 | window | 8 labels | labels | Labelled tiles chosen by return x value, not size. Certain. |
| MP-13 | MAP breadth underline | share of members up over window | MapScreen.tsx:241 | window | none | underline | Rule detail unread. Unverified. |
| MP-14 | MAP "What changed this week (5 sessions)" | phase moves; edge gained or lost; entered or left top 25 | MapScreen.tsx:427-443 | 5 sessions | none | heading | "week" = 5 sessions. Certain. |
| MP-15 | MAP sign glyph | ▲ or ▼ from the sign of the value; none when null | MapScreen.tsx:35 | window | none | glyph | Colour-blind cue. Certain. |
| MP-16 | MAP "Which industries are rising?" | panel list | MapScreen.tsx:407-408 | unread | unread | heading | Unverified. |

### A7. RADAR (web/src/views/radar, web/src/lib/radar.ts)

| id | screen | element | rule | file:line | window | min n | printed | misread |
|---|---|---|---|---|---|---|---|---|
| RD-01 | RADAR state words | EMERGING "Starting to move"; ACTIVE "Moving together"; COOLING "Cooling"; EXIT_WATCH "Losing steam"; DORMANT "Quiet" | radar.ts:24-31 | radar session | backend (unread) | none | state words | Backend thresholds unread. Unverified. |
| RD-02 | RADAR seismograph title | "N of the top groups are moving together" | N = count ACTIVE or EMERGING | RadarScreen.tsx:57-58, 90-92 | session | none | title | EMERGING is labelled "Starting to move" (C-25). Certain. |
| RD-03 | RADAR seismograph | dot shown only for unusual score >= 2 | RadarScreen.tsx:65-68 | last 20 sessions | none | 2 | dot; sub "dot = unusual score 2 or more" | Fine. Certain. |
| RD-04 | RADAR F10 dot heat | tooltip "unusual score x" when value > 0; "normal or quieter" otherwise | RadarScreen.tsx:103 | last 30 sessions | none | above 0 | tooltip | Threshold differs from RD-03 (C-24). Certain. |
| RD-05 | RADAR seismograph | underline = run of 3 or more sessions moving together | RadarScreen.tsx:60 (sub text) | last 20 sessions | 3 | underline | Implementation unread. Unverified. |
| RD-06 | RADAR seismograph | ringed dot = biggest spike | RadarScreen.tsx:58, 60 | last 20 sessions | none | ring | Fine. Certain. |
| RD-07 | RADAR sort | "together in last 5" (mean of last 5 unusual scores) or "rank today" | RadarScreen.tsx:47, 61 | 5 sessions | none | sort | Fine. Certain. |
| RD-08 | RADAR rank heat strip | darker = higher rank by unusual activity (1 = most); top 10% in ink | RadarScreen.tsx:120, 131; vizCore.ts:91-94 | last 20 sessions | top ceil(0.1 n) | ▲ / ▼ places | "rank" here is unusual-activity rank, not strength (C-12). Certain. |
| RD-09 | RADAR lifecycle title | "N groups are starting to move or moving together, M are losing steam" | up = EMERGING plus ACTIVE | RadarScreen.tsx:166-169 | session | none | title | "moving together" counts EMERGING (C-25). Certain. |
| RD-10 | RADAR treemap | area = 20-day traded value; lightness = (score + 1) / 5 clamped; 40 largest ranked groups, small groups excluded | RadarScreen.tsx:175-190, 234; sub line 181 | 20 days | smallN excluded | "stronger shade = more unusual today" | Lightness mapping assumes score range about -1 to 4. Unverified. |
| RD-11 | RADAR constellation x-axis | 5-session median momentum, symlog | GroupConstellation.tsx:1 | 5 sessions | none | "Momentum (5s)" | Fine. Certain. |
| RD-12 | RADAR constellation fill | green above +0.25; rust below -0.25 | GroupConstellation.tsx:18-19 | 5 sessions | none | fill | Units of the 0.25 cut not stated. Unverified. |
| RD-13 | RADAR constellation size | dashed circle when group n under 5; radius by n | GroupConstellation.tsx:180, 291 | none | 5 | dashed | "few" uses 5 here, as in TD-15. Certain. |
| RD-14 | RADAR constellation readout | rt = x above 0 and y above 50; ft = x below 0 and y below 50 | GroupConstellation.tsx:120-121 | current | none | counts | y-axis definition unread. Unverified. |
| RD-15 | RADAR constellation hover | raw state code printed (EMERGING, ACTIVE, ... or "no state") | GroupConstellation.tsx:219 | current | none | raw codes | Raw codes on face in hover. Certain. |
| RD-16 | RADAR theme tells | ROLLING OVER (down): state ROLLING_OVER and at least 3 of 4 exit signs; TRENDING (up): tag; SILENT SURGE: silent-surge flag; EARLY ROTATION (up): preRotation; FADE-PRONE (diamond): tag FADE_PRONE | ThemeTells.tsx:35-50 | 60 sessions (tooltips) | at least 3 signs for ROLLING | badge words | Tooltips hard-code 60%, 35% and 5 sessions. Certain. |
| RD-17 | RADAR theme tells | display order | SILENT 100, EARLY 90, ROLLING 70, TRENDING 60, FADE 8; first 5 shown, 3 collapsed | ThemeTells.tsx:52-54 | current | none | list order | Order is a fixed score, not data rank. Certain. |
| RD-18 | RADAR exit signs | rotation turning down; fewer stocks above 20-day; breakouts not holding; leader slipping (21-day, above-median volume) | ThemeTells.tsx:62-67 | current | none | sign labels | Fine. Certain. |
| RD-19 | RADAR exit words | FAST (down) "take profits fast"; TIGHTEN (diamond) "tighten the stop"; LET RUN (up); STANDARD | ThemeTells.tsx:58-61 | current | none | words | Diamond again (C-11). Certain. |
| RD-20 | RADAR theme tells header | "UNTESTED" badge; only follow-through is PROMISING | ThemeTells.tsx:113 | n/a | n/a | badge | Fine. Certain. |

### A8. SETUPS (web/src/views/setups, armed.tsx)

| id | screen | element | rule | file:line | window | min n | printed | misread |
|---|---|---|---|---|---|---|---|---|
| SU-01 | SETUPS | score 0-100 | tooltip: trend checks 30, RS rank 25, theme rank 15, constructive days 15, tight stop 15 | SetupsScreen.tsx:115 | today | none | integer | Weights only in hover; the number has no inline meaning. Certain. |
| SU-02 | SETUPS | hard gates | 4 hard gates; "N of 4 hard gates pass"; soft gates excluded | focus.tsx:36-41; SetupsScreen.tsx:128, 149-153 | today | 4 | "N of 4" | Fine. Certain. |
| SU-03 | SETUPS | STRICT | STRICT_READY = all 4 hard gates | SetupsScreen.tsx:105, 149-153; build_setups.py:551 | today | 4 | "Strict: 4 of 4 hard gates"; "N setups clear all 4 hard gates tonight" | Fine. Certain. |
| SU-04 | SETUPS | NEAR | READY with any hard gate failing shown as NEAR; never ARMED or sized | focus.tsx:34-41; armed.tsx:17-19 | today | none | NEAR; "Not armed and not sized until all 4 pass." | Fine. Certain. |
| SU-05 | SETUPS | ARMED · UNTESTED | legacy READY shown as ARMED · UNTESTED, outline only; only COMMAND may say Buy | armed.tsx:1-2, 6, 10, 21 | today | none | "ARMED · UNTESTED" | Hover only explains. Certain. |
| SU-06 | SETUPS | entry-state words | below -0.5: "below the trigger"; up to +0.5: "at the trigger"; up to 1.5: "just past the trigger"; up to 3.0: "too far past"; beyond: "ran away" | SetupsScreen.tsx:55; build_setups.py:69, 209 | today | none | five state words | "past" units are not confirmed as ADR. Assumption: past measured in ADR; tell me if wrong. |
| SU-07 | SETUPS | status words in build | "Trigger tomorrow" (at), "Breakout today", "Extended" | build_setups.py:366-368 | today | none | not shown on this screen | Unverified: whether printed. |
| SU-08 | SETUPS | market stamp | "N PASS 4/4 HARD GATES · N ON DESK" | SetupsScreen.tsx:128 | today | 4 | stamp | Fine. Certain. |
| SU-09 | SETUPS | past picks | "since <date>: n · triggered · avg +x R" | SetupsScreen.tsx:151 | since date | n shown, no minimum | line | No minimum stated; n is shown. Certain. |
| SU-10 | SETUPS | sizing text | "Risk is one R from the trigger to the stop. Size assumes Rs 1,50,000 and 1% risk." | SetupsScreen.tsx:135 | fixed | n/a | paragraph | Capital and risk hard-coded in text. Certain. |
| SU-11 | SETUPS | stop cap | "over the 1.5-day cap" or "inside the 1.5-day cap" | focus.tsx:100 | fixed | n/a | text | 1.5 hard-coded in text. Certain. |
| SU-12 | SETUPS | R ruler | marker at 3 R on a 3.5 R axis | SetupsScreen.tsx:165 | today | none | ruler | Axis hard-coded. Certain. |
| SU-13 | SETUPS | "too few" hatching | not located in the setups folder by grep | none | n/a | n/a | n/a | Unverified where "too few" hatching lives. The only hatch rule found is the 5-name ShareBar (RankedBarList.tsx:52). |
| SU-14 | SETUPS | flush line | "Legacy dip-buy model: flush day. These setups are watch-only under that model." | armed.tsx:8, 26-30 | regime FLUSH | n/a | line | Fine. Certain. |

### A9. EP (web/src/views/ep/EpScreen.tsx)

| id | screen | element | rule | file:line | window | min n | printed | misread |
|---|---|---|---|---|---|---|---|---|
| EP-01 | EP hold state HOLDING | close above the 70% line AND above 20-day average | EpScreen.tsx:45, 204; why text 185 (70% line = event low + 70% of event range) | today | 20-day average | none | HOLDING | Rule source in build_ep.py unread for the state itself. Unverified. |
| EP-02 | EP PULLED BACK | tooltip: under the 70% line, above event low; detail text: under the 70% line or the 20-day average, above event low | EpScreen.tsx:45 vs 204 | today | none | PULLED BACK | Tooltip and detail text disagree. Certain. |
| EP-03 | EP GAVE IT BACK | close below event-day low (the stop) | EpScreen.tsx:44-45, 204 | today | none | GAVE IT BACK | Fine. Certain. |
| EP-04 | EP chip | "Worth watching: N" | actionable = within 1 ADR of jump-day close, or delayed jump holding; readyN also passes shared check | EpScreen.tsx:116, 148 | last 60 sessions | none | "Worth watching" | Reads as a buy recommendation; it means can still be bought (C-29). Certain. |
| EP-05 | EP chip | "In the strongest groups: N" | group rank 20 or better and not GAVE IT BACK | EpScreen.tsx:74, 117 | group rank out of nInd | none | chip | Fine. Certain. |
| EP-06 | EP headline | "N stocks jumped sharply in the last 60 days" | R list | EpScreen.tsx:97 | 60 sessions | none | headline | Fine. Certain. |
| EP-07 | EP study line | "38 in 100 give it all back within a month" | fixed text | EpScreen.tsx:98 | 1 month | n/a | "38 in 100" | Not computed from ep.json (C-17). Certain. |
| EP-08 | EP study line | "last 60 sessions: N of R.length" | count from list | EpScreen.tsx:98 | 60 sessions | none | count | Fine. Certain. |
| EP-09 | EP legacy table | 5, 20 and 60-day medians of pooled legacy study | EpScreen.tsx:107-113 | 5, 20, 60 days | none | "Legacy pooled study context" | Labelled legacy; still on face. Certain. |
| EP-10 | EP day 2 | "Did the next day confirm? N of M did." jumps aged 1-10 sessions; ft flag | EpScreen.tsx:84, 157 | 1-10 sessions | none | count | ft definition unread. Unverified. |
| EP-11 | EP day 2 sentence | "History: buying on a follow-through day 2 gave X at 20 days (n) vs Y without (n). Day 2 is not an edge here." | final clause is fixed text | EpScreen.tsx:159 | 20 days | n shown | sentence | Conclusion stays even if numbers change (C-17). Certain. |
| EP-12 | EP drawer checks | "Gap up" is gap >= 6 only; "Big move" is move >= 10; heavy volume >= 2.5x; strong close >= 55% of range; above 70% line; above 20-day average | EpScreen.tsx:180-184 | event day | none | check marks | build_ep.py:29 sets moveMin 8; build_ep.py:157 requires gap AND move (both above their floors). Drawer checks differ (C-18). Certain. |
| EP-13 | EP why text | "a gap of 6%+ (or 1.5 ADR) and a day of 8%+, or a 10%+ burst from a tight week" | text | EpScreen.tsx:185 | event | none | text | Matches build_ep.py, not the drawer check in EP-12. Certain. |
| EP-14 | EP learn text | "Groups under 100 events are noisy" | group event count below 100 | EpScreen.tsx:238 | history | 100 | text | Fixed threshold. Certain. |
| EP-15 | EP learn text | phase on the day from industry's 3-month lead and 10-session change | rule text | EpScreen.tsx:238 | 3 months, 10 sessions | none | text | "phase" is industry edge phase (MP-03). Certain. |
| EP-16 | EP bars | bar left = jump-day low (stop); right = jump-day high; dashed = 70% line | EpScreen.tsx:48-52, 137 | event | none | bar | Fine. Certain. |

### A10. Shared rules (plain.ts, honesty.ts, attention.ts, glossary.ts, regimeSay.ts, armed.tsx, finetune.ts)

| id | screen | element | rule | file:line | window | min n | printed | misread |
|---|---|---|---|---|---|---|---|---|
| SH-01 | all screens with honesty line | "Producing" word | yes; not yet proven (when nothingProven passed); stale since date (frozen, lag, or asOf before expected); failed; loading | honesty.ts:50-53 | file session vs expected | none | "Producing: yes" | "yes" means the file exists and is current, not that the rule works. Certain. |
| SH-02 | shared | attention levels | described in TN-14 | attention.ts:8-33 | today | none | brightness | Certain. |
| SH-03 | shared | say() words per metric | dvz: z 1-2 "above its usual", 2-3 "well above", 3+ "rare for this stock" (delivery); tz at 1.5+ (ticket size); ls at 0.5+ "bought into the close"; dcr at 0.85+ "closed at x% of its range"; retAdr at 1.5+ "moved x times a normal day"; rs21 at 90+ "beating N in 10 stocks this month"; compression "tightest day in 7"; coil at 1.1 or less "3 days inside x normal days" | attention.ts:55-64 | per metric | none | words | "this month" for rs21 is a 21-session figure; "bought into the close" is a 0.5 ADR figure. Likely. |
| SH-04 | shared | sizeWords face | null: "size not read"; 0 or less: "no new size"; 1 or more: "sizes normal"; brake active: "sizes halved: brake on"; else "sizes x: not a strike day" | regimeSay.ts:36-43 | today | none | these words | Different vocabulary from plain.sizeWord (TN-03). Certain. |
| SH-05 | shared | brakeLine | fewer sessions than needed: "Not enough sessions to judge the size brake yet (x of y needed), so full size"; active: "Recent snipes have lost (x avg over n), so size is halved"; else "holding up, so full size" | regimeSay.ts:45-55 | last n dip-buys | minSessions (the one min-n guard on size) | words | Good example of a min-n guard. Certain. |
| SH-06 | shared | regime line (regimeSay) | FLUSH "Sharp sell-off today. Don't buy into it."; STRIKE "strong stocks that dipped" (day N after flush); RECOVERY "Rebound under way"; NORMAL "No sell-off now" | regimeSay.ts:70-87 | days since flush | none | lines | Four phase words of the legacy regime. Certain. |
| SH-07 | shared | verdict words | verdictWord and moodWord mappings (see TN-29, MK-04) | plain.ts:4-17 | study | none | words | Certain. |
| SH-08 | shared | breadth words (glossary) | pct below 40 "weak"; above 60 "strong"; else "mixed"; null gives no word | glossary.ts:170-175 | regime.breadthPct | none | words | Boundary differs from StateCard (C-02). Certain. |
| SH-09 | shared | ACT gate | ACT needs actionable, maturity SUPPORTED, lifecycle ARMED or TRIGGERED, and not stale | glossary.ts:156-161 | today | n/a | "Ready to buy" | Certain. |
| SH-10 | shared | ARMED stamp | status READY shown ARMED · UNTESTED | armed.tsx:6-10 | today | n/a | stamp | Certain. |
| SH-11 | shared | trade and step codes E1, E2, E3 | CalmState codes for missing or stale data | TonightView.tsx:98, 113, 116, 120, 164, 169 | n/a | n/a | codes | Codes on the face. Likely (codes rendered by CalmState, not read). |

---

## B. Definition-conflict table

| concept | each definition in use (file:line, formula, window) | screens using it | proposed single definition |
|---|---|---|---|
| breadth and "rising" | (1) regime.breadthPct, share above 50-day, today (StateCard.tsx:15; TopBand.tsx:44; TodayScreen.tsx:157). (2) monitor a50, share above 50-day, monitor universe (MarketScreen.tsx:164). (3) advances over advances plus declines, "rose today" (TodayScreen.tsx:147, 159). (4) a40, share above 40-day, T2108 (MarketScreen.tsx:173 table). (5) BreadthRiver typical, wider list (BreadthRiver.tsx:194). (6) legacy verdict breadth checks (MarketScreen.tsx:140). | TONIGHT, COMMAND, TODAY, MARKET, FLOW | "above 50-day average" = regime.breadthPct only; "rose today" = advances share; never say "rising" for a 50-day share. |
| tight | (1) ULTRA at 10, TIGHT at 15, NEAR at 25 on true RMV (vizCore.ts:6-12). (2) ladder "tight" at 25 or less (coilLadder.ts:37; CoilLadder.tsx:148). (3) "tightest zone" = RS 85+ and RMV 25 or less (plain.ts:139; FlowScreen.tsx:103). (4) plain.ts RMV "tight at 15 or less" (plain.ts:78). (5) "COILING tight" stage word (ThemeTells.tsx:57). (6) "tight stop" score part (SetupsScreen.tsx:115). (7) "tight day" for NR7-type compression (attention.ts:63). | FLOW, MARKET (compression), SETUPS, RADAR | "tight" = RMV 15 or less (TIGHT or ULTRA); "coiled" = 25 or less (NEAR); "tightest zone" = RS 85 and RMV 25; rename "tight stop" and "tight day". |
| strength | (1) RS63 percentile, "beats N in 100" (CommandScreen.tsx:103). (2) rs63Pctile, ladder cut 80 (coilLadder.ts:20). (3) rsPct, "stronger than N of 100" (plain.ts:135-138). (4) edge cut 75 (conceptCoil.ts:7). (5) prime cut 85 (FlowScreen.tsx:103; coil_breadth.py:16). (6) money-weighted return sort "Strongest first" (TodayScreen.tsx:114, 118). (7) presence "strong" = IGNITED or PRESENT (conceptPresence.ts:26). (8) lpGates RS63 >= 70 (snipes.ts:21). | COMMAND, FLOW, TODAY, TONIGHT | Strength = RS63 percentile only, always printed with its cut; TODAY's sort says "by money-weighted return"; one named cut per zone (edge, prime, ladder). |
| unusual, surge and big mover | (1) presence tier PRESENT or IGNITED (presence.ts:59-64). (2) attention flags: 4 or more = FLASH-2, 6 or more = FLASH-3 (attention.ts:8-15). (3) radar unusual score: dot at 2 or more (RadarScreen.tsx:65), tooltip at above 0 (RadarScreen.tsx:103). (4) reactor surge at 5.0 (todaySlice.ts:173; export_today_slice.cjs:87). (5) group share surging (surgeShare, TodayScreen.tsx:320). (6) monitor 4% movers: close +/-4% on higher volume (MarketScreen.tsx:323). (7) MAP surge colour at 20 and 40 share (MapScreen.tsx:43-45). | TONIGHT, COMMAND, TODAY, MAP, RADAR, MARKET | "unusual buying" = PRESENT or IGNITED; "surge" = reactor 5.0 per name; "share surging" always named as share; "big mover" = 4% move plus higher volume. |
| market state, phase and verdict | (1) router state EXPANDING or CHOPPY (polyEngine.ts:62; plain.ts:15). (2) router phase FLUSH, BOUNCE, FAILED_RALLY, ROTATION, TREND (polyEngine.ts:25-27, 450). (3) legacy 4-word phase SELL_OFF, BOUNCE, RECOVERING, NORMAL (plain.ts:38; StateCard.tsx:25). (4) regime state FLUSH, STRIKE, RECOVERY, NORMAL (regimeSay.ts:70-87). (5) monitor verdict ATTACK, SELECTIVE, DEFENSIVE, STAND ASIDE (MarketScreen.tsx:53). (6) breadth word weak, mixed, strong (glossary.ts:170). (7) industry edge phase TURNING UP, POWERING UP, FALLING BACK (EdgeDrawer.tsx:55-58). (8) group state Leading, Gaining, Steady, Fading (todaySlice.ts:56-62). | TONIGHT, MARKET, COMMAND, MAP, TODAY | Market mood = router state (EXPANDING or CHOPPY) only; market phase = router phase only; retire the 4-word and regime labels from the face; verdict stays in the drawer; name industry phases "industry edge phase". |
| size | (1) plain.sizeWord: "Full / Half / Quarter size tonight" (plain.ts:18-21). (2) regimeSay.sizeWords: "sizes normal / sizes halved: brake on / sizes x: not a strike day" (regimeSay.ts:36-43). (3) brakeLine (regimeSay.ts:45-55). (4) COMMAND's "(not a strike day)" suffix on any 0.5 (CommandScreen.tsx:114). | TONIGHT, MARKET, COMMAND | One size function (regimeSay.sizeWords) on every screen, cause in the face text. |
| call words and "watch" | "Ready to buy" = ACT only (glossary.ts:164); "READY TO BUY TONIGHT" (PresenceWheel.tsx:239); "Watch" with trigger set, "ARMED · UNTESTED", "Watch" for STALK and WATCH (archetypes.ts:51-66); "Worth watching" = can still be bought (EpScreen.tsx:116); "Watch only" and "Watch" for lanes (DecisionStrip.tsx:68); "forming" counts ready names (OtherSetups.tsx:24); "passes all gates" for STRICT_READY (plain.ts:126); "Avoid for now" vs "STAND ASIDE" vs "Selling (avoid for now)" (tonight.ts:121, presence.ts:139, PresenceWheel.tsx:252). | TONIGHT, COMMAND, EP, SETUPS, FLOW | Four calls only: BUY (ACT only), READY UNTESTED, WATCH, AVOID; retire "Worth watching"; "forming" excludes ready. |
| "◆" glyph | (1) edge case (CoilMap.tsx:116). (2) coiling together (CoilLadder.tsx:201). (3) delivery well above usual (CommandScreen.tsx:87). (4) FADE-PRONE badge (ThemeTells.tsx:40). (5) TIGHTEN exit (ThemeTells.tsx:59). (6) Trim half (GroupsCard.tsx:26). | FLOW, COMMAND, RADAR | One glyph per meaning; edge case keeps ◆, the others get words. |
| "emerging", "leading", "starting to move" | EMERGING rule (todaySlice.ts:186-190) shown as "Emerging" section (TodayScreen.tsx:388); EMERGING stamp "Gaining" (todaySlice.ts:58); radar EMERGING "Starting to move" (radar.ts:25); "moving together" counts EMERGING too (RadarScreen.tsx:57-58); LEADING stamp (todaySlice.ts:57). | TODAY, RADAR, COMMAND | Use radar wording (Starting to move / Moving together) on every screen; name the TODAY section by its stamp. |
| rank | TODAY rank by money-weighted return (TodayScreen.tsx:118); TODAY inflow rank by leaders' return (todaySlice.ts:76-77); RADAR rank by unusual activity (RadarScreen.tsx:131); MAP rank change over 5D or 20D (MapScreen.tsx:268); ladder rank by rankTrajectory (coilLadder.ts:48; FlowScreen.tsx:84); COMMAND row number = list position (CommandScreen.tsx:96). | TODAY, RADAR, MAP, FLOW, COMMAND | Every rank names its basis in the face ("rank by unusual activity", "rank by return"). |
| windows for "up" counts | EmergingNew "k of n up today" = 1D (TodayScreen.tsx:390); INFLOW breadth = 5D (todaySlice.ts:88); coil ladder group up = 1D (FlowScreen.tsx:85); group stocks-up = selected window (TodayScreen.tsx:339); radar accBreadth = unread window (GroupsCard.tsx:64). | TODAY, FLOW, COMMAND | Print the window next to every "up" count. |
| traded value | TODAY "TRADED Rs cr" = turnoverCr, "money traded today" (TodayScreen.tsx:340); MAP tile area = 20-day traded value (MapScreen.tsx:23); MAP liquidity floor (MapScreen.tsx:29); TODAY thin dot from adtvCr (todaySlice.ts:166); PRESENCE "Cr/day" (PresenceWheel.tsx:222). | TODAY, MAP, COMMAND | "Rs cr traded, 20-day average" everywhere; window unread at source (Unverified). |
| "FII" | FII cash net, one session, buying or selling (MarketReadings.tsx:12; polyEngine.ts:79); FII index-futures long share, expanding history (FlowPanel.tsx:72; plain.ts:52); "Money flowing in" for groups (TodayScreen.tsx:290). | MARKET, TODAY | "Foreign cash today" and "Foreign index bets" as two labels with windows; "money flowing in" only for TODAY inflow. |
| "edge" | legacy edge verdict EDGE, WAIT, WATCH, CHECK, THIN, NO EDGE (TodayScreen.tsx:110, 358; MapScreen.tsx:52); edge case diamond (CoilMap.tsx:116); "edge" in the product name (TodayScreen.tsx:172). | TODAY, MAP, FLOW | "Edge engine (legacy)" for the verdict; "edge case" for the coil diamond. |
| "results" and event | "Results due tomorrow" (presence.ts:123-125); "results out" / "results tomorrow" / "results Mon" (tonight.ts:87-92); "Event risk: don't enter" (plain.ts:120); "Wait for a quiet day after results" (tonight.ts:163); EP "delayed jump" (EpScreen.tsx:116). | TONIGHT, COMMAND, EP | One event vocabulary: results in N sessions; "event risk" only when the guard blocks. |

---

## C. Contradiction list

Ranked by visibility on the signed-off screens (TONIGHT, MARKET, COMMAND, FLOW first), then by how many screens show the clash. "Fix type" is one of: label the window; add min-n guard; unify definition; move to drawer.

| rank | visibility (screens) | what the screen shows | what the rule means | fix type |
|---|---|---|---|---|
| C-01 | TONIGHT, COMMAND, TODAY, MARKET | "N of every 100 stocks rising" (StateCard.tsx:15; TopBand.tsx:44); "Above 50-day avg" (TodayScreen.tsx:157); "Nifty 500 today: N of 100 rose today" (TodayScreen.tsx:159); two 50-day figures on MARKET (headline regime.breadthPct, MarketScreen.tsx:118; chart monitor a50, MarketScreen.tsx:164). | "rising" is a 50-day share on three screens and today's advances on one. The MARKET headline and chart use different universes. | unify definition; label the window |
| C-02 | TONIGHT vs COMMAND vs FLOW | At breadth exactly 60, TONIGHT gauge says "strong" (StateCard.tsx:15, uses n >= 60); COMMAND and FLOW word says "mixed" (glossary.ts:173 uses >60; TopBand.tsx:44; FlowScreen.tsx:225 hover says strong from 60). At 39.5 to 40 COMMAND says "weak" (raw value) and TONIGHT says "mixed" (rounded to 40). | Three boundary rules for one breadth reading. | unify definition |
| C-03 | FLOW (the brief's example) | A block of 1 name coiling is the darkest shade (CoilMap.tsx:53, 100) while 13 of 33 is lighter. | Shade = share with no minimum n; n=1 is 100%. | add min-n guard (blank or hatched when n under 3; or shade by count) |
| C-04 | FLOW (coil map KPIs vs ladder on one screen) | Map and KPIs say "tight" for 15 or less (CoilMap.tsx:151-152; vizCore.ts:9); ladder says "tight range" for 25 or less (coilLadder.ts:37; CoilLadder.tsx:148). | "tight" means two different cut-offs on one screen. | unify definition |
| C-05 | TODAY (emerging card; the brief's example) | "1 of 3 up" is the 1D window (TodayScreen.tsx:390, 395) next to an INFLOW stamp that needs at least half up over 5D (todaySlice.ts:88; TodayScreen.tsx:394). "climbed N places" ranks by leaders' return (todaySlice.ts:76-77; TodayScreen.tsx:397) not the money-weighted return shown on the group cards (TodayScreen.tsx:288). The card title does not say the rank is by activity or return. | Three windows and two ranking bases on one card, with no window on the face. | label the window; move rank basis into hover |
| C-06 | COMMAND, TONIGHT, MARKET | "Half size tonight" on TONIGHT (TonightView.tsx:102) and MARKET (MarketScreen.tsx:127); COMMAND adds "(not a strike day)" to every 0.5 (CommandScreen.tsx:114) even when the brake caused it. regimeSay has its own words (regimeSay.ts:36-43). | Same multiplier, different sentence and different cause. | unify definition; move cause to hover |
| C-07 | COMMAND drawer | "x% of the account per trade ? y% open risk limit" (CommandScreen.tsx:114). | A stray "?" is printed where a separator was meant. | defect fix (text), no rule change |
| C-08 | COMMAND other setups | "Other setups forming: N, watch only" counts READY names as forming (OtherSetups.tsx:24; archetypes.ts:129); foot "+N forming" includes hidden ready names (OtherSetups.tsx:53); the summary count is parsed from that sentence (CommandScreen.tsx:2, 158); the row says "Watch · trigger set" (archetypes.ts:51) and archetypes.ts:128 says "ready" is reserved for ACT. | "forming" includes "ready"; the count is read back from text. | unify definition; label |
| C-09 | COMMAND groups header | "Groups: N starting to move" counts groups worded "Moving together" too (GroupsCard.tsx:73, 78). | Header word and count disagree. | unify definition |
| C-10 | COMMAND wheel | Cluster list says "two or more unusual names" (PresenceWheel.tsx:126, 243); the rim band is black at three or more (PresenceWheel.tsx:149, 158). | Two thresholds for "cluster" on one panel. | unify definition; label the band |
| C-11 | FLOW, COMMAND, RADAR | Diamond ◆ means edge case (CoilMap.tsx:116), coiling together (CoilLadder.tsx:201), delivery well above usual (CommandScreen.tsx:87), FADE-PRONE (ThemeTells.tsx:40), TIGHTEN (ThemeTells.tsx:59), Trim half (GroupsCard.tsx:26). | One glyph, six meanings. | unify glyph (use words for five of them) |
| C-12 | TODAY vs FLOW, COMMAND, RADAR | "Strongest first" sorts by money-weighted return (TodayScreen.tsx:118); "strength" on FLOW and COMMAND is RS percentile (plain.ts:135-138; CommandScreen.tsx:103); RADAR "rank" is unusual activity (RadarScreen.tsx:131). | The word "strong" and "rank" change meaning across screens. | label the basis |
| C-13 | MARKET | "Nerves: calm / normal / high" (MarketScreen.tsx:129) and "Market nerves: low / normal / high" (MarketReadings.tsx:12) use the same 33 and 67 cut-offs; hover says VIX under 18 is calm (MarketScreen.tsx:129). | Three names for one pair of cut-offs. | unify definition |
| C-14 | MARKET | Headline breadth (regime.breadthPct, MarketScreen.tsx:118) and the 20/50/200 chart (monitor a50, MarketScreen.tsx:164) both say "50-day"; the KPI tile shows the regime value with monitor percentile hover (MarketScreen.tsx:73, 160). | One screen, two 50-day numbers. | unify definition; label universe |
| C-15 | MARKET | Hover says "the index is above its 200-session average with the 21-session cycle on" for every router state (MarketScreen.tsx:128). | Describes one state as if it were the current state. | make data-driven or move to drawer |
| C-16 | MARKET, TONIGHT | "Market is bouncing ..., more stocks rising" (plain.ts:109) uses "rising" for router state EXPANDING; "older rule's call: broad and rising" (MarketScreen.tsx:140). | "rising" again, for a trend state. | label (relabel) |
| C-17 | EP | "38 in 100 give it all back within a month" (EpScreen.tsx:98) and "Day 2 is not an edge here" (EpScreen.tsx:159) are fixed sentences beside live counts. | Conclusion does not follow from the numbers shown. | derive from data or move to drawer |
| C-18 | EP | Drawer check "Big move" is move >= 10 (EpScreen.tsx:183); gap check is gap >= 6 alone (EpScreen.tsx:180); backend requires gap and move above floors of 6 and 8 (build_ep.py:29, 157). The why text matches the backend (EpScreen.tsx:185). | Drawer checks disagree with the rule the screen itself describes. | unify definition with build_ep.py |
| C-19 | FLOW | Edge cut 75 (conceptCoil.ts:7); ladder strength default 80 with toolbar 70, 80, 85 (coilLadder.ts:14; CoilLadder.tsx:141-142); prime cut 85 (FlowScreen.tsx:103; coil_breadth.py:16). | Three strength cut-offs for "strong" on one screen. | unify definition; name the cut on the face |
| C-20 | COMMAND groups, COMMAND presence | "● n lit" counts flags of 4 or more (CommandScreen.tsx:142; GroupsCard.tsx:88) and attention FLASH-2 is 4 or more (attention.ts:8) under another name. | Same number, two names. | label |
| C-21 | TODAY | "Reactor: busiest first" sorts by share of members surging (TodayScreen.tsx:120); the dial beside it shows the busiest single stock (TodayScreen.tsx:315). | Sort name and sort key disagree. | unify definition (rename the sort) |
| C-22 | TODAY, MAP, FLOW | Few-stock thresholds: "Few stocks" under 4 (todaySlice.ts:61); micro groups under 5 (TodayScreen.tsx:35); emerging and inflow need 3 (todaySlice.ts:69, 187); hatch under 5 (RankedBarList.tsx:52); MAP phase FEW under 4 (MapScreen.tsx:281). | Five minimum counts for "too few". | add min-n guard; unify minimum |
| C-23 | MAP | Legend: "share of stocks surging (stock tiles: own reactor)" with swatches none, some, 20%+, 40%+ (MapScreen.tsx:283); stock tiles colour by reactor 3.15, 4, 5 (MapScreen.tsx:49-51). | Legend swatches describe share; tiles show score. | unify definition; split legend |
| C-24 | RADAR | Seismograph dot at unusual score 2 or more (RadarScreen.tsx:65); F10 tooltip calls anything above 0 "unusual" (RadarScreen.tsx:103). | Two cut-offs for "unusual". | unify definition |
| C-25 | RADAR | Title "N of the top groups are moving together" counts EMERGING (RadarScreen.tsx:57-58) which the stamp calls "Starting to move" (radar.ts:25). | Title and stamp disagree. | unify definition |
| C-26 | COMMAND snipe rows | "(x% of volume)" on distribution rows (CommandScreen.tsx:91) is the ratio to 20-day usual (CommandScreen.tsx:156). | Ratio printed as percent of today's volume. | label the unit |
| C-27 | FLOW scatter | "Volume" axis is min(100, rvol x 50) (FlowScreen.tsx:98) and reads like a percent. | Scale not labelled. | label the scale |
| C-28 | TONIGHT, COMMAND, EP | "Ready to buy", "READY TO BUY TONIGHT", "ARMED · UNTESTED", "Worth watching" all carry buy-like weight (TonightView, PresenceWheel.tsx:239, archetypes.ts:64-66, EpScreen.tsx:116). | Buy vocabulary on non-ACT rows. | unify words; retire "Worth watching" |
| C-29 | TONIGHT | "Trigger above Rs x" (tonight.ts:163) beside "reference only" (presence.ts:133; tonight.ts:166). | Price framed as a trigger while the hover says reference only. | label (reference) |
| C-30 | COMMAND | "Producing: not yet proven" (CommandScreen.tsx:152) reads as "screen not producing". | Means no proven rule. | label (reword) |
| C-31 | TODAY | Stamps "Leading", "Gaining", "Steady", "Fading" (todaySlice.ts:56-62) with hover rules this code does not compute. | Legacy labels presented as computed here. | label the source (Unverified rule) |
| C-32 | TODAY | "▲ MONEY FLOWING IN" tooltip says "most stocks up this week"; the rule is at least half (todaySlice.ts:88). | "most" versus "at least half". | minor wording fix |
| C-33 | TODAY | Group card state "Few stocks" under 4 (todaySlice.ts:61) sits beside groups hidden under 5 (TodayScreen.tsx:35). | The label can only appear via search or micro list. | unify minimum (minor) |

---

## D. Missing explainers (terms on the face with no inline definition)

"Inline" means visible text on the face, not hover. Derived from source strings; not rendered. Likely: a few items may be explained by a nearby legend that I did not read (noted).

**TONIGHT**
- "rising" as breadth (TN-01): the face does not say 50-day share.
- "unusual buying" (step title): definition only in hover (presence.ts:59-64).
- "flags" (ExcBar, TN-13): no inline meaning for the ten bars.
- "IGNITED / PRESENT / BUILDING": not on face, but the reason words depend on them.
- "ADR" and "R": used only in hovers and sentences ("wrong if < Rs x").
- "moved big" (TN-17): no threshold on face.
- "catalyst" and "results due this week" (TN-18, TN-19): undefined.
- "Watch, don't chase" (TN-17): no reason given.
- "trades today n / cap" (TN-27): cap not explained.
- "lane", "Evidence", "Being tested" (decision strip): lane and study not defined inline.
- "F&O ban list: not tracked yet": no meaning inline.

**MARKET**
- "breadth", "above 50-day", "uptrend": no inline definition of the 50-day line (chart header gives it for one chart only).
- "Nerves", "calm / normal / high": cut-offs only in hover (MarketScreen.tsx:129).
- "thrust", "washout" (MarketReadings): "washout" has no inline meaning.
- "Trend persistence" (Hurst): no inline meaning.
- "Stocks moving together", "Stock spread today (sd)": sd undefined.
- "FII index-futures long share", "bets for / against", "unusually bearish": bottom-decile rule only in hover.
- "usual range (these 20 sessions)": self-referential band not explained.
- "block", "classified blocks": not explained.
- "4% up / 4% down", "distribution day", "follow-through day": explained only in the Learn drawer (MarketScreen.tsx:323-329).
- "ATTACK / SELECTIVE / DEFENSIVE / STAND ASIDE": explained only in Learn.
- "percentile since 2016" (KPI tiles): in hover.

**COMMAND**
- "Strong stocks that dipped": the RS63 gate is in code (snipes.ts:21), not inline.
- "beats N in 100": inline phrase has no definition; RS63 explained in hover only.
- "support floors", "late lift", "delivery", "footprint words" (Buyers adding, Churning): definitions in header tooltips only.
- "one risk up", "room", "first supply", "day-3 close", "time stop": terms used inline, not defined inline.
- "BUY WINDOW", "Watch" chips: definition in hover; hover text is the same for every row (CommandScreen.tsx:54).
- "lit" (● n): definition in hover only.
- "+N quiet", "Groups moving together": no meaning inline.
- "Other setups", "ARMED · UNTESTED": hover only.
- "Clusters ×N" (wheel): explained in sub-line, but the rim band is not.
- "IGNITED / PRESENT" in the hover card (raw codes).

**FLOW**
- "ultra tight" (legend shows solid, grey, hollow only): ultra has no legend entry.
- "tightest zone" and "in the tightest zone": KPI shows the phrase, the rule (RS 85 and RMV 25) is hover only.
- "prime" ring vs "edge" dashed ring: legend gives "RING = in the tightest zone" only inside the zoom view.
- "RMV" and "tightness score": ladder sub-line says "tightness score" in a hover only.
- "coiled together" diamond: tooltip only.
- "rank" on the ladder: basis not stated on face.
- "shape" words (K4): undefined.
- "pivot", "distance to pivot": hover only.

**TODAY**
- "INFLOW" stamp: no inline meaning and no tooltip.
- "▲ MONEY FLOWING IN": hover only.
- "reactor", "surging": explained in the group-card title (hover), not inline.
- "closed strong / closed weak": inline words, definition in hover only.
- "money-weighted": inline "money-weighted, 1D", not defined inline.
- "Leading", "Gaining", "Steady", "Fading": rule text in hover only.
- "trend pass" ("x% pass trend"): hover only.
- "EDGE ENGINE" tag: hover says legacy; face does not.
- "IPO", "EP", "E", "■": IdLegend only.
- "VS NIFTY 500 1M", "pts": "pts" undefined.
- "VOLUME x usual": window not stated on face.
- "Legacy (v1)", "FOCUS / ADVISOR": labelled legacy, no reason inline.

**MAP**
- "Rank change" chip (5D or 20D): no inline meaning.
- "Unusual activity", "Edge", "Flow": legend exists for some, definitions in title only.
- "+N more": no inline meaning.
- "breadth underline": no inline meaning.
- "liquidity floor" ("≥ Rs 2 Cr/day"): floor basis (20-day) not stated.

**RADAR**
- "unusual score": inline in dot legend text only; no scale.
- "run of 3+ sessions": in sub-line.
- "illiquid" lens: no inline meaning.
- "RRG" / "rotation chart": referenced in exit signs, not defined.
- "silent surge", "early rotation", "fade-prone": explained in tooltips only.
- "Momentum (5s)": symlog axis not explained.

**SETUPS**
- "score" (0-100): weights in hover only.
- "pivot", "stop", "entry": no inline definition.
- "at the trigger", "below the trigger", "just past", "ran away": band not stated inline.
- "PILOT": small test size explained in plain.ts hover only.
- "room R" (ruler): no inline meaning.
- "past picks avg R": R defined only in the sizing sentence.

**EP**
- "HOLDING / PULLED BACK / GAVE IT BACK": definitions in hover; face shows words only.
- "70% line" and "20-day average": inline in the bar caption (EpScreen.tsx:137) but not in the state word.
- "Worth watching": hover only.
- "delayed EP": row label; rule in chip hover.
- "legacy pooled study context", "mixed router history": no meaning inline.
- "follow-through day": no inline meaning.
- "in the strongest groups": hover only.

---

## E. Unverified and not resolved

- Not read: `RegimeClock` PhaseTicks; `edges.ts` RS-quality and support-floor readings; `EdgeDrawer` PHASES rule; `GroupConstellation` y-axis; `ThemeTells` lead sentence; `cluster_radar.py` state thresholds; `build_ep.py` burst rule and state; `snipes.py` rank field.
- Windows unresolved in source: turnoverCr, volumeX, adtvCr (legacy build). Affects TD-16, TD-18, TD-26, MP-09, MP-10.
- MAP constants MIN_W and MIN_H not located.
- "too few" hatch rule not located in the setups folder (SU-13).
- Setup entry-state units (SU-06) assumed ADR. Assumption: tell me if wrong.
- Work log: not appended. The workspace CLAUDE.md asks for a MODEL_WORK_LOG.jsonl record, but this task allowed writing only the one output file.
- Not compared against design/ux_overhaul/COHERENCE_ADDENDUM_2026-11-08.md. Some findings may overlap it.

Counts: section A has about 240 rule rows across 10 sub-tables; B has 15 concepts; C has 33 contradictions; D covers 9 screens.
