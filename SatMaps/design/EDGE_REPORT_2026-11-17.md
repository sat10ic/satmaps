# Where the edge is, why we keep missing it, and what to look at next (17 Nov 2026)

Attribution-ID: attr-satmaps-cloud-edge-report-20261117-121

Builds on `design/ASYMMETRIC_EDGE_STUDIES_2026-11-14.md`. Everything dated after 14 Nov is new. Numbers come from the files named in section 10; the new scan in sections 3 to 6 is **descriptive** (many signs looked at on one 14-month stretch: leads to test, not findings). Nothing here is proven. Web facts about Cupid are from news summaries, not from the filings themselves.

## 1. The short answer

1. **Big moves are real and frequent.** 151 separate doubling runs (100%+ inside 60 sessions) began in 137 stocks between June 2025 and August 2026. That is about one tradeable stock in ten.
2. **We were not blind to them.** The leader list flagged most. Cupid sat on it for 262 sessions, and the tested rule bought it ten times.
3. **The miss is holding and size, not spotting.** The rule kept about Rs 14,100 from Cupid. One buy on the first leader evening, never sold, turned Rs 37,500 into about Rs 5.8 lakh.
4. **No sign predicts a double.** The best sign found is right 4 times in 100. Asymmetric gains come from how a position is held when right and how little is lost when wrong, not from a better screen.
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
| 16 Nov | Edge hunt A: leader portfolio | Rs 1,50,000, ten start dates: worst +23.9%, median +33.9%, best +53.1%; worst drawdown -31.4%; win rate 29.4%. Beat 100% of 500 random-pick runs. Failed one registered condition (needs about 30 months of data; we have 13). | Strong candidate |
| 16 Nov | Edge hunt B: results reactions | 0 of 12 rules pass. Gap of 6 to 10% on results: +2.89 points over the average stock in 20 sessions. | Not shown here |
| 17 Nov | Edge hunt C: leaders on a dip | 64.9% of 1,677 trades won, +0.78% a trade; account median +17.1%, worst drawdown -10.6%. Lost in the six unseen weeks (-0.77% a trade). | Candidate |
| 17 Nov | Edge hunt C: smaller stocks | Leader rule on stocks trading Rs 0.5 to 5 crore a day: median -36.9%. | Not shown here |
| 17 Nov | Cost | At 0.50% a side instead of 0.20%, both candidates fall to about zero. | Decides everything |
| 17 Nov | Four paper accounts | Running from the 17 Nov close. | The judge |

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

## 8. What I am doing next

Decided, on the data here, by me, each written down before it is run:
1. Core-hold test for the leader account (item 2).
2. Limit-style close and gap-and-hold rules with wide stops (item 3).
3. Washout sizing rule (item 4).
4. A first reason-reader on the small filings feeds that are in this copy, to prove the idea before the full archive.
5. Fix the bonus-day price adjustment in a new loader; frozen ledgers keep theirs.

Needs you (local machine): the announcements archive and nightly refresh; the 2010 re-run; your contract notes, to measure real cost; intraday data.

## 9. Limits

- One 14-month stretch. The scan looks at 21 signs with no correction for looking at many; evenings overlap.
- "Doubled" is measured from the evening's close to the highest close in 60 sessions: the best case, not a trade.
- Cupid's hold figure uses the file's own price adjustment, which understates the bonus day; the true figure is somewhat higher.
- No independent auditor since 17 Nov; checks are my own second route.
- A sign that fails here is not shown here. It is not rejected.

## 10. Files

- New: `tools/research/doubler_signatures.py` -> `design/data/doubler_signatures.json`; pictures in `design/screens/edge_report/`.
- `design/ASYMMETRIC_EDGE_STUDIES_2026-11-14.md`, `design/EDGE_HUNT_A_2026-11-16.md`, `design/EDGE_HUNT_B_2026-11-16.md`, `design/EDGE_HUNT_C_2026-11-17.md`, `design/FIRST_ENTRY_CHECK_STUDIES_1_2_2026-11-16.md`, `design/RS_GROUP_STRENGTH_2026-11-16.md`, `design/TOOL_SIGNALS_2026-11-16.md`, `design/TRACK_RECORD_AUDIT_2026-11-16.md`, `design/data/doublers_scan.json`.
- Cupid news: [Business Today](https://www.businesstoday.in/markets/stocks/story/cupid-shares-hit-all-time-high-up-over-550-in-2025-heres-trigger-behind-todays-rally-508664-2025-12-30), [Business Standard](https://www.business-standard.com/markets/news/cupid-soars-45-in-dec-stock-up-529-in-2025-what-s-driving-smallcap-125122600188_1.html), [Angel One](https://www.angelone.in/news/stocks/cupid-share-price-surges-nearly-60-in-1-month-company-raises-fy27-revenue-guidance), [IIFL](https://www.indiainfoline.com/news/companies/cupid-limited-hits-fresh-52-week-high-after-128-crore-block-deal-and-strong-fy27-revenue-outlook), [Swastika](https://www.swastika.co.in/blog/this-smallcap-stock-turned-5x-in-2025--what-changed).
