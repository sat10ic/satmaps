# Where the edge is, why we keep missing it, and what to look at next (17 Nov 2026; updated 19 Nov 2026)

Attribution-ID: attr-satmaps-cloud-edge-report-20261117-121 (first draft) · attr-satmaps-cloud-edge-report-update-20261119-140 (this update)

**Second draft, 19 Nov.** Two days of tests on sixteen years of prices changed several conclusions of the first draft. Section 0 is new and says what changed; sections 2b, 6b, 7b, 8 and 11 are new or rewritten; lines of the first draft that no longer stand are marked "Corrected 19 Nov" where they sit, not deleted. Main session alone since 17 Nov, no independent auditor.

Builds on `design/ASYMMETRIC_EDGE_STUDIES_2026-11-14.md`. Everything dated after 14 Nov is new. Numbers come from the files named in section 10; the new scan in sections 3 to 6 is **descriptive** (many signs looked at on one 14-month stretch: leads to test, not findings). Nothing here is proven. Web facts about Cupid are from news summaries, not from the filings themselves.

## 0. What changed since the first draft (18 and 19 Nov)

The first draft rested on one 14-month stretch of prices. On 18 Nov I downloaded NSE's daily files back to 2010 and re-ran everything on prices the rules had never seen. In order of importance:

1. **The stretch we had been studying flattered every rule.** The leader account made +34.8% there. On eleven earlier stretches of the same length its middle result was +2.9%, its worst -38.4%, and it beat simply holding every stock in 4 of 11. Of 30 accounts tested, none held up. My "strong candidate" of 16 Nov was wrong.
2. **One rule did hold, and it is slow.** Hold the 15 liquid stocks that rose most over the past year, change them once a month, no stop-loss: +28.9% a year from 2011 to 2026 against +10.9% for holding every liquid stock; ahead in 10 of 15 full years; above every random portfolio it was compared with (200 in the first run, 100 in the run with the locked-day rule, which is the run these figures come from); 13 of 13 one-change versions stayed ahead. **Corrected 21 Nov:** 13 of its 708 sales were of stocks that changed symbol or merged; if that money is frozen for ever instead of taken out at the last price the figure is +20.9% a year, still above all 100 random portfolios, so the result is now quoted as +20.9% to +28.9% (`design/EDGE_HUNT_F_EXECUTION_AUDIT_2026-11-21.md`). It also fell 54.9% once (August 2018 to March 2020) and lost money in 7 calendar years of 16.
3. **The edge that showed up is at the scale of months, not days.** Rules that trade in days to weeks behaved like noise with a cost; random picks under the same rules lost in 8 of 11 stretches.
4. **The fall cannot be reliably softened.** Seven ways tested. Only a "fall brake" passed the pre-set test, narrowly, and 1 of 10 nearby settings pass. Keeping 70% in the rule and 30% in cash gave +20.7% a year with a -40.9% worst fall: plain dilution is the honest tool.
5. **Accumulation and liquidity are visible in the daily file, and worth little on their own.** Seven daily patterns measured over 2011-2026: none earns high confidence. The best lean is +0.30% over 20 sessions; three of them (a surge after a dry spell, a first close above the average on volume, a new high on heavy delivery) were followed by lagging the average stock.
6. **Still untested, and still where I expect the rest to be:** the reason a stock is moving (filings), real costs, and intraday entry. All three are blocked here or sit on your machine.

## 1. The short answer (first draft, 17 Nov)

1. **Big moves are real and frequent.** 151 separate doubling runs (100%+ inside 60 sessions) began in 137 stocks between June 2025 and August 2026. That is about one tradeable stock in ten.
2. **We were not blind to them.** The leader list flagged most. Cupid sat on it for 262 sessions, and the tested rule bought it ten times.
3. **The miss is holding and size, not spotting.** The rule kept about Rs 14,100 from Cupid. One buy on the first leader evening, never sold, turned Rs 37,500 into about Rs 5.8 lakh.
4. **No sign predicts a double.** The best sign found is right 4 times in 100. Asymmetric gains come from how a position is held when right and how little is lost when wrong, not from a better screen. *Corrected 19 Nov: "how it is held" was tested (sections 2b, 6b). Holding a core beat the quick exit in 6 of 12 comparisons across the long history and by a few points; a far exit price was the one steady improvement. Neither made the evening rules beat holding every stock.*
5. **You are right that I have been too mechanical in one specific way:** every test so far reads only price and volume. The reasons stocks re-rate (orders, new owners, capacity, guidance, big buyers) sit in filings the tool never reads. That is the gap to close.
6. **The US playbook fails here in three measurable places:** tight stops, buying at the high, and volume as confirmation. Section 6.

## 2. What has been tested since 14 Nov

| Date | Study | Result | Status |
|---|---|---|---|
| 16 Nov | Newly-liquid trap | Stocks crossing the liquidity line had already risen a median 21.3%, then fell 0.7%. Several earlier results were inflated by them. | Corrected everywhere |
| 16 Nov | The one passing setup (MOTION_20) | Without newly-liquid stocks: +0.123R a trade, range crosses zero. 0 of 487 setups pass. | Downgraded |
| 16 Nov | Stock strength x group strength | Group strength adds 1.07x over same-strength stocks. | Small |
| 16 Nov | Mswing, MBI-EM, Reactor | Unproven in this window. | Not shown here |
| 16 Nov | Your own saved calls | 3,660 calls, 33 closed. Fills came 0.56 usual daily moves above the stated entry. | Late entries confirmed |
| 16 Nov | Edge hunt A: leader portfolio | Rs 1,50,000, ten start dates: worst +23.9%, median +33.9%, best +53.1%; worst drawdown -31.4%; win rate 29.4%. Beat 100% of 500 random-pick runs. Failed one registered condition (needs about 30 months of data; we have 13). | ~~Strong candidate~~ **Corrected 19 Nov: does not hold** (section 2b: worst start +7.1% once bonus and split days were priced correctly; middle result +2.9% on 11 unseen stretches) |
| 16 Nov | Edge hunt B: results reactions | 0 of 12 rules pass. Gap of 6 to 10% on results: +2.89 points over the average stock in 20 sessions. | Not shown here |
| 17 Nov | Edge hunt C: leaders on a dip | 64.9% of 1,677 trades won, +0.78% a trade; account median +17.1%, worst drawdown -10.6%. Lost in the six unseen weeks (-0.77% a trade). | ~~Candidate~~ **Corrected 19 Nov: a steadier ride, not more money** (positive in 9 of 11 unseen stretches, ahead of holding every stock in 5) |
| 17 Nov | Edge hunt C: smaller stocks | Leader rule on stocks trading Rs 0.5 to 5 crore a day: median -36.9%. | Not shown here |
| 17 Nov | Cost | At 0.50% a side instead of 0.20%, both candidates fall to about zero. | Decides everything |
| 17 Nov | Four paper accounts | Running from the 17 Nov close. | The judge |

## 2b. What has been tested since the first draft

Every study below had its rules and its reading rule written and committed before it was run.

| Date | Study | Result | Status |
|---|---|---|---|
| 18 Nov | Price loader for bonus and split days | 341 days flagged; 213 now get their share ratio, 3 were real crashes the old rule had flattened, 125 stay flat. Same leader rule, corrected: worst of ten starts +7.1% (was +23.9%), median +34.8% (was +33.9%). Without Cupid the median is +19.7%. | Corrected everywhere new; frozen ledgers keep theirs |
| 18 Nov | Edge hunt D: hold a core, enter without chasing | On the studied stretch: core held to two closes under the 20-session average +43.8% against +34.8% for the quick exit; core to the 10-week average +30.2%, no better. Resting limit orders did worse (dip leaders +43.6% against +68.9% at the next open). Two limit-style closes as a trade: -25.1%. In the two unseen months every version was near zero or negative. | Exploratory on a used stretch |
| 18 Nov | Edge hunt D2: wider stop floor, washout sizing | Exit price never closer than one usual daily move or 3.5%: leader account worst start +36.5% (from +7.1%), worst drawdown -21.9% (from -30.3%); stopped within 10 sessions 52.6 of 100 trades (from 61.4; the under-25 target was missed). Risking more after a washout: no clear effect. | Exploratory |
| 18 Nov | How far must the exit price be? | 579 leader signals. Exit price 0.5 usual moves away: touched within 10 sessions 86 times in 100, average result -0.7%. At 2.5 moves: 16.8 in 100, +3.1%. No exit price at all: +4.7%. Of the signals that later traded 50% higher, 76.8 in 100 were stopped first at 0.5 moves and 14.5 at 2.5. | Descriptive |
| 18 Nov | Where an account's profit comes from | Leader account, 249 trades, net Rs 35,048: the best 13 trades made Rs 1,05,607 and the other 236 lost Rs 70,560. | Descriptive |
| 18 Nov | **The long-history test** | 11 unseen stretches, signals Sep 2011 to Jun 2025, 30 accounts: **0 hold**. Leader rule: middle +2.9%, worst -38.4%, best +81.3%; ahead of holding every stock in 4 of 11; above 95% of random accounts in 2 of 11. Random picks with the same rules lost in 8 of 11. Exit price 2.5 moves away: positive in 8 of 11, worst -7.6%, middle +6.0%. | **Does not hold** |
| 18 Nov | Edge hunt E: new listings | 1,904 signals. Buying any new listing after its first days: +2.46% a signal. New high after a rest +4.13% (363 signals); pullback that turns +0.46%; tight-range break +2.58%. None clears the base by the pre-set margin. A stock listed under 63 sessions is invisible to the evening engines (Kanohar). | Not shown here |
| 18 Nov | **Edge hunt F: slow momentum** | Top 15 liquid stocks by the rise from 12 months ago to 1 month ago, changed monthly, sold only on leaving the top 30, no stop: Rs 1,50,000 became Rs 82,15,702 (holding every liquid stock: Rs 7,67,101; middle random portfolio: Rs 6,25,719). +28.9% a year, worst fall -54.9%, +23.3% without its five best stocks, +27.1% at 0.50% a side; about 92 trades a year; a holding kept a median 52 sessions; 49.5 of 100 positions made money. | **Holds by all five pre-set conditions** |
| 18 Nov | Edge hunt F, variants | 6-month ranking +17.6% a year (holds); top 8 instead of 15: +27.2% with a -61.8% fall; out of the market when few stocks are above their 200-session average: +16.4% with a **deeper** fall, -62.1% (fails). | The simple version is the best one |
| 18 Nov | Edge hunt F2: one lucky setting? | 13 of 13 one-change versions 5 points or more ahead of holding every stock. Weakest: only stocks trading Rs 50 crore+ a day, +16.5%. Halves: 2011-2018 +18.4% against +5.4%; 2019-2026 +41.0% against +16.7%. | Not one lucky setting |
| 18 Nov | Edge hunt G: tightening ranges, drying volume ("VCP") | Seasoned setup: 5,628 signals, +2.71% a signal, 36.9 in 100 ended in profit; its breakout +3.48% (739 signals); on new listings +3.88% (301). A leader's first signal: +2.46%. None clears it by the pre-set margin. | Not shown here |
| 18 Nov | Edge hunt H: softening the fall | The rule: +28.9% a year, -54.9%, 504 sessions under an earlier high, 8 falls of 20% or more in 16 years. Fall brake (half size once 20% under the high) +22.5%, -39.5%: passes narrowly, 1 of 10 nearby settings pass, a second calculation gives -40.3%. Nine-month ranking +28.9%, -43.4% (chosen after seeing F2). Size by calm, own-trend filter, half when the market is down, bigger stocks only: 47% to 54% falls. | Not shown to beat plain dilution |
| 18 Nov | First reason reader | Subject lines of filings only: 43 leaders on 17 Nov, 16 with at least one fresh reason in the last 30 days. The filings' text cannot be downloaded here (the session's permission system refused it). | Blocked |
| 19 Nov | Daily patterns | Seven patterns, twelve slices Oct 2011 to Oct 2026, 20 sessions after each signal against the average stock. Quiet accumulation +0.11% (8,950 signals), more volume on up days +0.14% (20,360), bigger tickets +0.12%, liquidity building +0.30% (and more 10% moves both ways). Trend forming -0.87%, new three-month high on heavy delivery -0.23%, dry then a surge -0.87%. | None earns high confidence; three fade |
| 18-19 Nov | Forward paper, first two sessions | Nine accounts and two softer versions running. After two sessions the first leader account stands at Rs 1,46,386 (-2.41%) against -0.18% for holding every stock; 81 leader-lane trades closed, all at the exit price. Two days: nothing can be read. | The judge |

## 3. Cupid: what the tool saw, what it did, what it missed

![Cupid](screens/edge_report/cupid_signs.png)

- **Seen early.** Strength rank 88 on 17 Jun 2025, on the leader list from 25 Jun 2025. It was a ranked candidate on 228 of 309 evenings.
- **Traded ten times.** Five won. Best trade made 5.2 times its risk. Total about Rs 14,100. It is the third most profitable stock in the audited leader account.
- **Sold ten times.** The exit (trail under the 5-session low, 40-session limit) threw it back each time.
- **The cost of that.** Bought at the 26 Jun 2025 open and held to 13 Nov 2026, the price multiplied 15.55 times: Rs 37,500 became about Rs 5,83,000.
- **No dramatic tape.** No limit-style close in the whole run. Only two days of "up 10% on 3x volume". It climbed steadily. A screen for explosions would have missed it; a strength ranking did not.
- **The reasons were public** (news summaries): income up 70% in the first half of FY26; a promoter change and new product lines; capacity being raised 2.5 times; a Gulf investment; a 4:1 bonus in March 2026; a Rs 127.5 crore block deal; guidance raised after the June 2026 quarter.

So Cupid did not break analysis. Price strength found it in June 2025 and the filings explained it. What broke was a rule that treats a re-rating company like any other strong chart and sells it on the first wobble. A person who knew why it was rising would have held.

## 4. What the doublers looked like on the way in

For every stock and evening I asked: did the price double within the next 60 sessions? Then: which signs were present that evening?

![Signs](screens/edge_report/signs_lift.png)

| Sign (first time in 20 sessions) | Signals | Doubled, per 100 | Up 50%+, per 100 | Typical result after 60 sessions | Tight stop hit within 10 sessions |
|---|---|---|---|---|---|
| Any stock, any evening | 4,24,412 evenings | 0.6 | 4.8 | -2.3% | 70 of 100 |
| Two limit-style closes in 5 sessions | 281 | 4.3 | 17.1 | +0.7% | 22 |
| Leader and a hot industry | 553 | 2.9 | 12.5 | -0.3% | 43 |
| One limit-style close | 629 | 2.9 | 14.1 | +0.1% | 21 |
| On the leader list | 1,064 | 2.1 | 10.0 | -2.0% | 38 |
| Gapped up 5%+ and held | 703 | 2.0 | 13.7 | **+9.7%** | 8 |
| Up 10% on 3x volume, washed-out market | 516 | 1.7 | 11.6 | +5.4% | 10 |
| Up 10% on 3x volume | 1,644 | 1.3 | 8.4 | -2.7% | 11 |
| New 120-session high | 2,883 | 0.8 | 5.7 | -1.5% | 29 |
| Volume 5x usual | 6,287 | 0.7 | 4.9 | -2.7% | 43 |
| Delivery 5x usual | 5,560 | 0.6 | 5.0 | -2.6% | 46 |
| Average order size 2x usual | 5,362 | 0.5 | 4.7 | -2.8% | 52 |

"Limit-style close" = closed at the day's high, up 4.8% or more (the look of a stock pinned at its price limit).

What this says:
- **Limit-style closes are the strongest sign in the file**, seven times the base rate, and the tight stop is rarely hit after them. This is an Indian market feature. It is not in any US book.
- **A gap that holds has the best ordinary outcome**: the typical stock is up 9.7% sixty sessions later, against -2.3% for any stock.
- **Volume, delivery and order size alone tell you nothing.** They fire thousands of times and double at the base rate. My crude "who is buying" signs do not work; that engine needs better definitions, not thresholds.
- **A new high alone is nearly worthless** (0.8 in 100).

*Added 19 Nov.* Two of these leads were then tested as trades. Two limit-style closes bought at the next open lost (median -25.1%, section 2b): the strongest sign in the scan is not a trade, because the stock is bought after the part that could not be bought. The gap that holds became a paper account. And "volume, delivery and order size alone tell you nothing" now has sixteen years behind it (daily patterns, section 2b): they lean the right way by a tenth to three tenths of a percent.

## 5. Why an asymmetric edge is hard to pin down

1. **Rare.** The best sign is wrong 96 times in 100.
2. **Bunched in time.** 59 of the 151 runs began in March 2026, the month only 11.8 of 100 stocks were in an uptrend. In nine of the fourteen months fewer than ten began.

![Births](screens/edge_report/births_by_month.png)

3. **They start from the middle.** The median strength rank at the start was 54. 32 of the 151 runs had no price or volume sign at all near the start.
4. **The path is rough.** Winners in the ride-the-wave study pulled back a median 9.4% on the way. On one leader evening in ten, Cupid then fell about 15% within 10 sessions.
5. **The average trade loses.** The average liquid stock with a tight stop returned -0.272R; 70 of 100 trades ended at the stop.
6. **Cost.** Section 2.
7. **Short history.** One 14-month stretch, mostly choppy: the median liquid stock made 0.0% over the last year.
8. **Traps in the data.** Newly-liquid stocks; a price-adjustment look-ahead (fixed 15 Nov); and one found today: on a bonus or split day the loader assumes a flat day, which closed one Cupid trade wrongly on 9 Mar 2026.

*Added 19 Nov, three more:*

9. **The stretch itself.** Point 7 turned out to be the largest trap of all. The same rule made +34.8% on the stretch it was built on and +2.9% in the middle of eleven others. Nothing tested on one stretch should be believed until it has been run on prices it has never seen.
10. **The shape of the trade is a headwind before any picking.** A close exit price, many trades and their costs lost money for random picks in 8 of 11 stretches. Good picking (leaders beat the random middle in 8 of 11) was not enough to pay for it.
11. **A few trades carry everything.** 13 of 249 trades made three times the account's whole profit. A rule that throws those back, as the quick exit did with Cupid, has nothing left.

## 6. Why the US champions' methods do not transfer as they are

**What our data shows:**

| Their rule | Here |
|---|---|
| Tight stop under a recent low | Hit within 10 sessions on 70 of 100 evenings. Among leader signals that later doubled, still hit on 14 of 100. |
| Buy the breakout at the high | An account buying only the leaders nearest their 20-session high: median -6.0%. Only those furthest below it: +39.0%. |
| Volume confirms | Volume 5x: doubles at the base rate. |
| Tight coil before the move (VCP) | No support in the follow-up test. |
| Sell into strength, trail close | The 5-session trail kept Rs 14,100 of Cupid. Exit under the 20-session average: median +93.4%, but drawdown -40.9%. |
| Small and mid caps for a small account | Smaller stocks lost in all ten starts. |

**6b. The same table after sixteen years of prices (added 19 Nov):**

| Their rule | What the long history says |
|---|---|
| Tight stop under a recent low | Confirmed as the main leak. At half a usual daily move the exit price is touched within 10 sessions 86 times in 100 and stops 76.8 of 100 later big winners first. At 2.5 moves: 16.8 and 14.5. A far exit price was positive in 8 of 11 stretches (tight: 6 of 11). |
| Buy the breakout at the high | A new three-month high on heavy delivery was followed by lagging the average stock (-0.23% over 20 sessions; ahead in 1 of 5 slices). |
| Volume confirms | A surge after a dry spell: -0.87% against the average stock; 33.9 in 100 then fell 10% or more against 23.4 for any stock. Buying the visible surge is buying late. |
| Tight coil before the move (VCP) | Tested on 5,628 setups: +2.71% a signal against +2.46% for any leader. Positive, no better. |
| Cross above the 50-day average on volume | -0.87% against the average stock; ahead in 3 of 11 slices. |
| Sell into strength, trail close / hold the core | Holding a core beat the quick exit in 6 of 12 comparisons across the history, by a few points. It did not rescue the rule. |
| Step aside when the market is weak | The market filter made the slow rule worse: +16.4% a year instead of +28.9%, and a deeper fall (-62.1%). It sells late and buys back late. |
| Concentrate (fewer, bigger positions) | Top 8 instead of top 15: about the same return (+27.2%), a deeper fall (-61.8%). |
| What did carry over | Relative strength over a year, held for months. The oldest and plainest of their ideas, and the only one that passed. |

**My judgement (not tested here):**
- **Price limits.** Indian stocks outside F&O have daily bands. A stock that is truly exploding cannot be bought (locked up) and one that is failing cannot be sold (locked down). The champions' entries assume you can always trade.
- **Their entries are intraday.** They buy the first minutes of a breakout and cut within the hour. We test with daily prices and buy the next open, by which time the easy part is gone. This matches your own late-entry record.
- **Their record years were strong, broad uptrends, with borrowed money and 25 to 100% in one stock.** We test 1% risk and a 25% cap in a flat year.
- **Tightly held companies.** Promoters often own half or more. Prices move on a few large buyers and on filings, less on the chart crowd.
- **You hear from the survivors.**
- **They read the story.** Every champion checks why a stock is moving. The tool does not. This is the part of their method we dropped, and it is the part that would have held Cupid.

## 7. What we are probably missing, and how to look for it

Ordered by what I think it is worth.

1. **The reason, read from filings.** A nightly reader that tags each leader with what changed: orders won, capacity, new promoter, share issue to big investors, bonus or split, raised guidance, block and bulk deals. Cupid showed at least six. Rule to test: a leader with a fresh reason is held as a core position; a leader without one is traded as now. A language model can read the filings; that is exactly the "subtle signal" work a price screen cannot do. It needs the announcements archive, which is only on your machine.
2. **Hold, do not re-trade.** Once a leader has paid three times its risk, keep half as a core with a slow exit (for example a weekly close under its 10-week average). Testable now on the data here.
3. **Limit-style closes and gaps that hold.** The two strongest tape signs, both unused. Testable now.
4. **Time the bunches.** After a washout, press; otherwise stay small. Live read: the market washed out again on 23 Oct 2026 (12.4 of 100). Seventeen sessions later 40 stocks are up 30% or more. At the same point after the January low it was 60, after the March low 200. So far this looks like January, which was followed by another fall, not like March.
5. **Themes.** Three industries produced 47 of the 151 runs (Industrial Products 20, Electrical Equipment 14, Industrial Manufacturing 13). A leader in a hot industry doubled 2.9 times in 100 against 2.1.
6. **Who is buying, done properly.** Not one-day spikes: quiet accumulation over weeks, named buyers in bulk and block deals, quarterly holders. The feeds here stop on 7 Nov and 30 Oct.
7. **The first 30 minutes.** Intraday entry to fix lateness. Needs broker intraday data, which is local.

## 7b. Where each of those seven stands (19 Nov)

| # | Idea | What happened | Now |
|---|---|---|---|
| 1 | The reason, read from filings | A first reader on subject lines works as plumbing (16 of 43 leaders had a fresh reason). The filings' text cannot be fetched here: the permission system refused the downloads and I did not work around it. | **Blocked.** Needs your "add the allow rule", or the local machine |
| 2 | Hold, do not re-trade | Tested on the used stretch and on eleven others. Helps a little, with the faster of the two slow exits; 6 of 12 comparisons. | Small and real; on paper in three accounts |
| 3 | Limit-style closes, gaps that hold | Limit-style closes lose as a trade. The gap that holds was the calmest candidate on the used stretch. | Gap account on paper |
| 4 | Time the bunches | Risking more after a washout: no clear effect on any of four accounts. | Not shown here |
| 5 | Themes | Not tested further. Group strength added 1.07x earlier. | Open |
| 6 | Who is buying, done properly | Quiet accumulation over 10 sessions, up-day volume, trade size: visible, and worth +0.11% to +0.14% over 20 sessions on price data alone. Named buyers and quarterly holders still need feeds that stop on 7 Nov and 30 Oct. | Noticed every evening; not an edge by itself |
| 7 | The first 30 minutes | Not possible here. | Needs intraday data from your broker |

Two things the first draft did not list, and should have:

8. **The time scale.** Everything above trades in days to weeks. The one result that held trades once a month and holds for a median 52 sessions. The question worth asking next is not "which better daily signal" but "what else works at a month and longer", and whether a reason from filings can tell the leaders that keep going from the ones that do not.
9. **What a person can sit through.** A rule that falls 54.9% and spends 504 sessions under an earlier high is only an edge for someone who does not stop it at the bottom. Position size (how much of the account is in it) is the only softener that survived testing.

## 8. What was done, and what is next (19 Nov)

Done from the first draft's list: core-hold test (1); limit-style and gap rules (2); washout sizing (3); a first reason reader on the small feeds (4); the bonus-day loader (5). The local 2010 re-run was replaced by doing it here: NSE's daily files from 2010 are now in the cloud copy.

Running, with nothing to decide until the counts are reached:
- Nine paper accounts of Rs 1,50,000: eight evening rules and the monthly strongest-15 (first buys at the 1 Dec open), plus two softer versions of it (the fall brake, and a steady 70/30 as its control).
- Fourteen forward lanes, read at 60 picked trades or 26 weeks.
- A nightly list of the seven daily patterns with each one's grade, in the evening report and on Tonight's read.

Next, in this order:
1. Finish the step-screen pictures (two of five redrawn).
2. Look for other rules at the monthly scale on the 2010-2026 store, registered first. First question: do the daily accumulation patterns add anything to a stock already in the top 15? The nine-month ranking looked best in two tests, but this store has no prices left that it has not seen, so it can only be judged forward.
3. The reason reader, the moment the filings can be fetched.

Needs you: the allow rule for filing downloads; your contract notes, to measure real cost; intraday data; the refreshed deal and shareholding feeds.

## 9. Limits

- One 14-month stretch. The scan looks at 21 signs with no correction for looking at many; evenings overlap.
- "Doubled" is measured from the evening's close to the highest close in 60 sessions: the best case, not a trade.
- Cupid's hold figure uses the file's own price adjustment, which understates the bonus day; the true figure is somewhat higher.
- No independent auditor since 17 Nov; checks are my own second route.
- A sign that fails here is not shown here. It is not rejected.

*Added 19 Nov:*
- Sixteen years is still one history. The slow rule's result is one path through it, with one deep fall that dominates every risk figure.
- The 2010-2026 store holds the stocks that printed on each day; it was not checked name by name against delisted companies.
- The slow rule, its softeners and the daily patterns ignore whole-share limits in places (stated in each report) and use no contract-note costs; 0.20% a side is assumed, 0.50% is shown beside it for the slow rule only.
- Delivery-based patterns have about seven years of data.
- The daily-pattern grades are close to close with no cost: a lean, not a trade.
- Two forward sessions exist. Nothing forward can be read yet.

## 10. Files

- New: `tools/research/doubler_signatures.py` -> `design/data/doubler_signatures.json`; pictures in `design/screens/edge_report/`.
- `design/ASYMMETRIC_EDGE_STUDIES_2026-11-14.md`, `design/EDGE_HUNT_A_2026-11-16.md`, `design/EDGE_HUNT_B_2026-11-16.md`, `design/EDGE_HUNT_C_2026-11-17.md`, `design/FIRST_ENTRY_CHECK_STUDIES_1_2_2026-11-16.md`, `design/RS_GROUP_STRENGTH_2026-11-16.md`, `design/TOOL_SIGNALS_2026-11-16.md`, `design/TRACK_RECORD_AUDIT_2026-11-16.md`, `design/data/doublers_scan.json`.
- Added 19 Nov: `design/EDGE_HUNT_D_2026-11-18.md`, `EDGE_HUNT_D2_2026-11-18.md`, `BARRIER_CURVE_2026-11-18.md`, `EDGE_HUNT_LONG_2026-11-18.md`, `EDGE_HUNT_E_2026-11-18.md`, `EDGE_HUNT_F_2026-11-18.md`, `EDGE_HUNT_F2_2026-11-18.md`, `EDGE_HUNT_G_2026-11-18.md`, `EDGE_HUNT_H_2026-11-18.md`, `REASON_READER_2026-11-18.md`, `DAILY_PATTERNS_2026-11-19.md`, each with its `*_PREREG_*` registration and its `design/data/*.json`; paper accounts `web/public/data/paper_portfolio_*.json`; tonight's patterns `web/public/data/patterns_tonight.json`. Pictures: `screens/edge_report/barrier_curve.png`, `long_history.png`, `momentum_portfolio.png`, `soften_the_fall.png`.
- Cupid news: [Business Today](https://www.businesstoday.in/markets/stocks/story/cupid-shares-hit-all-time-high-up-over-550-in-2025-heres-trigger-behind-todays-rally-508664-2025-12-30), [Business Standard](https://www.business-standard.com/markets/news/cupid-soars-45-in-dec-stock-up-529-in-2025-what-s-driving-smallcap-125122600188_1.html), [Angel One](https://www.angelone.in/news/stocks/cupid-share-price-surges-nearly-60-in-1-month-company-raises-fy27-revenue-guidance), [IIFL](https://www.indiainfoline.com/news/companies/cupid-limited-hits-fresh-52-week-high-after-128-crore-block-deal-and-strong-fy27-revenue-outlook), [Swastika](https://www.swastika.co.in/blog/this-smallcap-stock-turned-5x-in-2025--what-changed).

## 11. What these two days taught about the method itself (added 19 Nov)

Written so the same mistakes are not made again.

1. **Test on prices the rule has never seen before believing anything.** One stretch turned +2.9% into +34.8%. Every "candidate" of the first draft came from that stretch.
2. **Write the reading rule before the run.** It is what stopped me calling the fall brake a find: it passed its four tests, and the rule made me say by how little (-39.5% against a -40.0% line).
3. **A pass by the letter is not a result.** After any narrow pass, try the neighbours. 1 of 10 brake settings passed; 13 of 13 versions of the slow rule did. Those two numbers are the difference between luck and a finding.
4. **Always have a plain control.** Random picks under the same rules showed the evening rules' problem was the trade shape. "Keep part in cash" showed that every clever softener was dilution with extra steps.
5. **Check every result by a second route.** It caught a bonus-day pricing error that had moved one result by nearly 17 points (+23.9% to +7.1%), a fall-softening calculation that charged the first buys twice, and a "years ahead" figure I had counted over the wrong set of years (it is 10 of 15 full years).
6. **Noticing is not trading.** Accumulation can be seen and measured, and its lean is real and tiny. A screen may show it; no order should follow from it alone.
7. **Simple beat clever, every time it was tested.** Fewer holdings, a market filter, sizing by calm, limit orders, tighter stops: each made the result worse or no better.
8. **Say what was wrong.** "Strong candidate" (16 Nov), "holding a core helps" (17 Nov) and "some in-progress items are probably finished" (19 Nov) were each wrong and each corrected in the open.
9. **"Not shown here" is still not "no edge".** Every negative above is one fixed rule on daily prices. The untested parts are named in section 0, point 6.

