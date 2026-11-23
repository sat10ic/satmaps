# The slow strength rule (written up 22 Nov 2026)

The one rule in SatMaps that held up on 15 years of NSE prices. This page states the rule exactly, what the history showed, what it cost, and what is still not settled. It is a description of a tested rule on past prices. It is not a recommendation, nothing here has been traded with real money, and it is one history.

Sources, so every number can be checked: `design/EDGE_HUNT_F_PREREG_2026-11-18.md` (the rule, fixed before any run), `design/EDGE_HUNT_F_2026-11-18.md` (results), `design/EDGE_HUNT_F2_2026-11-18.md` (was it one lucky setting), `design/EDGE_HUNT_F_EXECUTION_AUDIT_2026-11-21.md` (the range), `design/PAPER_PORTFOLIO_MOMENTUM_PREREG_2026-11-18.md` (the forward paper account).

## The rule in one line

Once a month, hold the 15 liquid stocks that rose most over the past year (leaving out the latest month), and change a holding only when it drops out of the top 30. No stop-loss.

## The rule, exactly

1. **When:** after the close of the last trading session of each month. Trades are done at the next session's open.
2. **Which stocks are looked at ("liquid"):** on that evening the stock trades Rs 5 crore or more a day (the middle value of the last 20 sessions), its price is Rs 20 or more, it has about a year of prices (the paper account uses 240 trading days of the last 252; the study used 250 sessions of prices), and it is not a fund.
3. **The ranking:** each stock's rise from its close 252 sessions ago to its close 21 sessions ago. That is about twelve months of rise with the latest month skipped.
4. **What is held:** the top 15 of that ranking, in equal parts. Each new buy is one fifteenth of the account. Whole shares only.
5. **When a holding is sold:** only at a month-end, and only if it has fallen out of the top 30. A holding ranked 16 to 30 is kept. This buffer is there to cut trading.
6. **Filling places:** each place freed is filled from the top of the ranking, with a stock not already held.
7. **No stop-loss.** Nothing is sold between month-ends, whatever the price does.
8. **Locked days:** nothing is bought on a day the stock is pinned at its upper limit, and nothing is sold on a day it is pinned at its lower limit.
9. **Cost counted in the test:** 0.20% of the traded value on each side (0.50% was also run).

For an account of Rs 1,50,000, one fifteenth is Rs 10,000 a stock.

## What the history showed (Feb 2011 to 17 Nov 2026, 190 monthly changes)

| | A year | Rs 1,50,000 became | Worst fall |
|---|---|---|---|
| The rule, with the locked-day rule (the published figure) | +28.9% | Rs 82,15,702 | -54.9% |
| The rule, with 13 renamed or merged holdings treated the harshest way | +20.9% | Rs 30,11,958 | -47.8% |
| Holding every liquid stock in equal parts, rebalanced monthly | +10.9% | Rs 7,67,101 | -54.2% |
| 15 random liquid stocks traded as often (middle of 200) | +9.5% | Rs 6,25,719 | |

**How it is quoted: +20.9% to +28.9% a year, against +10.9% for holding every liquid stock.** The two ends differ only in how 13 holdings whose symbol stopped pricing are treated. Ten of the 13 were changes of name or mergers (for example MAGMA to POONAWALLA, TWL to TITAGARH), where the stock went on trading under a new symbol and the price store lost track of it. The harsh end locks that money away for ever; the other end books it at the last close. The true figure lies between and has not been measured.

- **Against chance:** above every one of the random portfolios it was compared with, under either treatment (the best random one made +17.4% a year in the first run, +16.5% in the harsh run).
- **Years ahead of holding everything:** 10 of 15 full calendar years (9 of 15 under the harsh treatment).
- **Not one stock:** the five best holdings made 50.2% of the result; without them the rule still made +23.2% a year (+23.3% with the locked-day rule).
- **At a higher cost of 0.50% a side:** +27.1% a year.
- **Activity (run as registered):** about 92 trades a year; a holding is kept a middle 52 sessions; 49.5 of 100 positions made money. The gain comes from a minority of large winners, not from being right often.

## The price of it

- **It fell 54.9% at its worst.** In the run as registered, before the locked-day rule (worst fall 54.1%), the fall ran from 28 Aug 2018 to 24 Mar 2020 and was made back by 14 Sep 2020. Holding every liquid stock fell 54.2% at its worst. With no stop-loss, the rule falls with the market.
- **It lost money in 7 of the 16 calendar years** shown below, and was behind holding everything in 5 of the 15 full years (2013, 2016, 2019, 2022, 2025).
- **Losing years came in runs:** 2018 and 2019 were both down.

| Year | The rule | Every liquid stock |
|---|---|---|
| 2011 (from Feb) | -13.0% | -30.0% |
| 2012 | +60.1% | +34.0% |
| 2013 | -21.5% | -10.7% |
| 2014 | +71.0% | +47.3% |
| 2015 | +15.0% | +4.0% |
| 2016 | -21.5% | +0.4% |
| 2017 | +150.4% | +49.3% |
| 2018 | -10.2% | -21.3% |
| 2019 | -9.8% | -5.8% |
| 2020 | +83.0% | +27.8% |
| 2021 | +135.3% | +49.5% |
| 2022 | -17.2% | +1.1% |
| 2023 | +58.7% | +46.8% |
| 2024 | +68.5% | +24.4% |
| 2025 | -9.8% | -4.7% |
| 2026 (to 17 Nov) | +85.9% | +6.7% |

(Year by year is the published run, with the locked-day rule.)

## After Indian tax and small-account costs (edge hunt F3, 23 Nov 2026)

Re-run with renamed stocks followed into their new symbols (matched from prices; see the caution below), the itemised costs of a Rs 10,000 trade (STT 0.10% each side, levies, Rs 16 depository charge per sale, 0.15% slippage each side) and today's capital-gains tax applied to every year (short-term 20.80%, long-term 13.00% above Rs 1,25,000 a year, losses set off and carried forward; no surcharge, basic exemption or other income modelled). A holding that truly stopped trading is valued at half its last close. Source: `design/EDGE_HUNT_F3_2026-11-23.md`, `design/data/edge_hunt_f3_isin_tax.json`.

| Feb 2011 to 17 Nov 2026 | A year | Rs 1,50,000 became | Worst fall |
|---|---|---|---|
| The rule, before tax | +25.8% | Rs 56,02,449 | -57.2% |
| The rule, after tax | +23.1% | Rs 39,90,269 | -56.9% |
| Holding every liquid stock, after tax | +9.7% | Rs 6,50,061 | |

- After tax it stayed above all 100 random portfolios (their middle +6.9% a year after tax).
- Tax paid over the whole period: Rs 4,57,681; 82.4% of the gains were short-term (686 short-term sales, 30 long-term). The largest bill was FY2023-24, Rs 2,20,454. Selling everything on the last day would cost another Rs 2,07,052 in tax.
- Costs Rs 2,04,630 over the period. Worst financial year after tax: FY2022-23, -28.7%.
- **Caution on renamed stocks:** the matching rule joined 10 of the 13 vanished holdings to a new symbol, but by name 3 of those 10 went to a different company. The check against NSE's official symbol-change list is a local-machine step. The three ways of valuing a truly delisted holding (last close, half, zero) gave +23.3%, +23.1% and +22.7% a year after tax.

## Was it one lucky setting?

No. Thirteen versions, each with one thing changed, were all 5 points a year or more ahead of holding every liquid stock:

| Changed | A year | Worst fall |
|---|---|---|
| The rule as written | +28.9% | -54.9% |
| 10 holdings | +25.7% | -60.9% |
| 20 holdings | +26.0% | -53.9% |
| 30 holdings | +22.6% | -53.4% |
| 6-month ranking | +17.6% | -51.3% |
| 9-month ranking | +28.9% | -43.4% |
| Latest month not skipped | +26.8% | -51.0% |
| Change on the 10th session of the month | +27.8% | -50.6% |
| Only stocks trading Rs 20 crore+ a day | +19.0% | -46.9% |
| Only stocks trading Rs 50 crore+ a day | +16.5% | -49.9% |
| Only stocks priced Rs 100+ | +25.9% | -54.8% |
| No buffer (sold on leaving the top 15) | +30.4% | -55.1% |
| Change every second month | +25.4% | -50.5% |
| Change every third month | +21.2% | -55.1% |

Both halves of the history were ahead: 2011 to 2018 +18.4% a year against +5.4%; 2019 to 2026 +41.0% against +16.7%.

Three things this table says plainly:
- **Fewer holdings did not help.** Eight holdings made +27.2% a year with a worst fall of -61.8%; ten made +25.7% with -60.9%.
- **Sitting in cash when the market was weak made it worse:** +16.4% a year, worst fall -62.1%, ahead in only 7 of 15 years.
- **The result leans on smaller liquid stocks.** Among stocks trading Rs 50 crore+ a day it made +16.5% against +9.0% for that pool: still ahead, by much less.

## What is not settled

- **Renamed and merged stocks.** The right treatment is to follow a stock into its new symbol, for the rule, the random portfolios and the benchmark alike. That needs a table of symbol changes and has not been done. Until then the result is a range.
- **Taxes are not counted.** Holdings are kept a middle 52 sessions, so most gains are sold inside a year.
- **Market impact is not counted,** and a stock that truly stops trading is valued at its last close on every side.
- **Split and bonus ratios are estimated** from the price files.
- **The Rs 5 crore line is not adjusted for inflation,** so the early years draw from far fewer stocks (214 at the start, 875 in November 2026).
- **One history, no independent auditor.** Fifteen years of one market is not a promise about the next fifteen.

## The forward check

A paper account, MOMENTUM_15, follows this rule from the first month-end after 17 Nov 2026 with Rs 1,50,000. Paper only: no order is ever placed.

- Where: `web/public/data/paper_portfolio_momentum.json`, built each evening by `web/tools/paper_portfolio_momentum.py`. Between month-ends it shows what the account holds and what it would buy and sell if the month ended tonight (a preview, not an order).
- **Stop check, fixed in advance:** at 12 monthly changes, the account is marked "stopped" if it is more than 60% under its high (deeper than anything in the history), or more than 25 points behind holding every liquid stock over those months.
- A note after each 12 changes: return against holding everything, worst fall, trades. No verdict. The history is the evidence; the account checks that the rule can be followed in practice.
- Known gap: a held stock that changes symbol would be booked as sold at its last close.

## What following it would ask of a person

Read from the history above, not advice:

- One sitting a month. Nothing to do on the other days.
- Holding through a fall of about half the account without selling. The rule's result includes those falls; a version that stepped aside in weak markets did worse.
- Accepting that about half the positions lose and that two losing years can come in a row.
- About 92 trades a year, each near one fifteenth of the account.
