# Edge hunt D: hold the core, enter without chasing (18 Nov 2026)

Attribution-ID: attr-satmaps-cloud-edge-hunt-d-20261118-122

**EXPLORATORY, on a used window.** Signals 2025-06-17 .. 2026-09-15, prices to 2026-11-13. The leader rule, the dip and the gap and limit signs were all first seen on this same stretch, so every number here flatters. Rules written down first (`design/EDGE_HUNT_D_PREREG_2026-11-18.md`). The 2010 re-run and the paper accounts decide. Generated from `design/data/edge_hunt_d.json`.

## Reading

1. **Fixing the prices shook the baseline.** Same leader rule, corrected bonus and split days: the worst of ten starts fell from +23.9% to +7.1%; the median stayed (+33.9% to +34.8%). Single starts moved by as much as 23 points. **Treat any gap under about 15 points between two rows below as noise.**
2. **Cupid is a large part of the baseline.** Without it the swing account's median is +19.7%, not +34.8%.
3. **Holding the core helps only with the faster of the two slow exits.** On the same leaders: swing exit median +34.8% (worst +7.1%, drawdown -30.3%); core to the 10-week average +30.2% (worst +16.1%): no better; core to two closes under the 20-session average +43.8% (worst +22.1%, drawdown -32.6%), and +45.2% without Cupid against the swing account's +19.7%.
4. **Best row: leaders bought on a dip at the next open, core held on the 20-session exit:** worst +39.7%, median +68.9%, best +78.8%, drawdown -31.9%; +53.0% at 0.25% a side; +52.7% without Cupid. The dip cut was chosen on this same window, so this is the most flattered number in the report.
5. **Resting limit orders did worse, not better.** Dip leaders with the same exit: next open +68.9%, limit at the close +43.6%. Gaps: +38.6% against +5.8%. A limit at the close fills on the stocks that fall the next day and misses the ones that leave. Not chasing has a cost.
6. **The strongest sign in the scan is not a trade.** Two limit-style closes, bought next open: median -25.1%.
7. **A gap that held is the calmest candidate:** with a core, median +38.6%, worst +19.5%, drawdown -23.8%, on about 109 trades.
8. **The unseen two months were bad for all of it:** leaders swing +1.1%, leaders core -0.3%, dip core -7.8%, gap core -5.9%; holding every stock -0.7%.
9. **Accounts passing every pre-set condition: 4 of 20**: leaders, bought at the next open (the baseline entry) + core held to two closes under the 20-session average; leaders on a dip, next open + core held to two closes under the 20-session average; gap up 5%+ that held, next open + core held to a weekly close under the 10-week average; gap up 5%+ that held, next open + core held to two closes under the 20-session average.

## Part 0. The price loader

341 days in the store were flagged as corporate actions. 213 now get their share ratio; 3 were real crashes the old rule had flattened (INDUSINDBK 2025-03-11 -27.2%, IEX 2025-07-24 -29.6%, POLICYBZR 2026-09-24 -36.0%); 125 stay flat (rises beyond 25%, listing prints, no ratio fits).
CUPID 2026-03-09 resolves to a ratio of 5 (4:1 bonus), day's move +13.9%.
Edge hunt A's baseline, ten starts: old loader worst +23.9%, median +33.9%, best +53.1%; new loader worst +7.1%, median +34.8%, best +63.7%.

## Parts 1 and 2. Every entry with every exit (Rs 1,50,000, ten starts, 0.20% a side)

Holding every seasoned stock from the same starts: median +4.7%.

| Entry | Exit | Worst | Median | Best | Worst drawdown | Median at 0.125% / 0.25% a side | Trades (first start) | Win rate | 5x-risk trades | Passes |
|---|---|---|---|---|---|---|---|---|---|---|
| Leaders, bought at the next open (the baseline entry) | Swing exit (as now) | +7.1% | **+34.8%** | +63.7% | -30.3% | +38.5% / +32.2% | 249 | 31.3% | 11 | baseline |
| Leaders, bought at the next open (the baseline entry) | Core held to a weekly close under the 10-week average | +16.1% | **+30.2%** | +73.8% | -31.7% | +33.3% / +25.2% | 154 | 35.1% | 8 | no: D1, D6 |
| Leaders, bought at the next open (the baseline entry) | Core held to two closes under the 20-session average | +22.1% | **+43.8%** | +72.7% | -32.6% | +50.0% / +38.7% | 206 | 30.1% | 8 | YES |
| Leaders on a dip, next open | Swing exit (as now) | +20.7% | **+39.4%** | +64.2% | -38.0% | +51.0% / +35.2% | 336 | 29.2% | 19 | no: D3 |
| Leaders on a dip, next open | Core held to a weekly close under the 10-week average | -11.3% | **+16.6%** | +45.9% | -40.4% | +23.2% / +9.3% | 218 | 24.8% | 9 | no: D1, D2, D3, D6 |
| Leaders on a dip, next open | Core held to two closes under the 20-session average | +39.7% | **+68.9%** | +78.8% | -31.9% | +76.7% / +53.0% | 268 | 30.2% | 15 | YES |
| Leaders on a dip, resting limit at the close | Swing exit (as now) | -6.0% | **+9.0%** | +19.5% | -41.9% | +15.3% / +2.9% | 322 | 25.8% | 15 | no: D1, D2, D3 |
| Leaders on a dip, resting limit at the close | Core held to a weekly close under the 10-week average | +14.2% | **+30.8%** | +37.5% | -32.0% | +37.7% / +28.7% | 223 | 27.4% | 10 | no: D1, D6 |
| Leaders on a dip, resting limit at the close | Core held to two closes under the 20-session average | +12.7% | **+43.6%** | +66.9% | -37.5% | +53.5% / +37.7% | 266 | 25.9% | 12 | no: D3 |
| Gap up 5%+ that held, next open | Swing exit (as now) | +12.5% | **+30.0%** | +32.5% | -21.4% | +31.1% / +26.9% | 122 | 32.8% | 2 | no: D1 |
| Gap up 5%+ that held, next open | Core held to a weekly close under the 10-week average | +18.7% | **+38.0%** | +41.4% | -25.2% | +39.9% / +36.6% | 96 | 30.2% | 5 | YES |
| Gap up 5%+ that held, next open | Core held to two closes under the 20-session average | +19.5% | **+38.6%** | +41.7% | -23.8% | +40.3% / +37.2% | 109 | 32.1% | 4 | YES |
| Gap up 5%+ that held, resting limit at the close | Swing exit (as now) | -7.1% | **+4.2%** | +11.1% | -20.2% | +6.1% / +2.9% | 121 | 28.1% | 0 | no: D1, D2 |
| Gap up 5%+ that held, resting limit at the close | Core held to a weekly close under the 10-week average | +0.7% | **+13.8%** | +28.5% | -21.1% | +15.6% / +12.6% | 98 | 26.5% | 6 | no: D1, D6 |
| Gap up 5%+ that held, resting limit at the close | Core held to two closes under the 20-session average | -6.8% | **+5.8%** | +10.8% | -20.2% | +7.7% / +4.5% | 115 | 26.1% | 2 | no: D1, D2, D6 |
| Two limit-style closes, next open | Swing exit (as now) | -36.1% | **-25.1%** | -4.3% | -41.7% | -21.8% / -28.6% | 223 | 24.2% | 5 | no: D1, D2, D3, D5 |
| Two limit-style closes, next open | Core held to a weekly close under the 10-week average | -25.5% | **-8.9%** | +18.8% | -43.0% | -3.8% / -11.6% | 150 | 25.3% | 6 | no: D1, D2, D3, D5, D6 |
| Two limit-style closes, next open | Core held to two closes under the 20-session average | -18.4% | **-4.2%** | +20.3% | -39.8% | -1.7% / -10.5% | 182 | 24.2% | 9 | no: D1, D2, D3, D5, D6 |
| Two limit-style closes, resting limit at the close | Swing exit (as now) | -44.3% | **-36.3%** | -17.8% | -45.2% | -34.3% / -40.3% | 219 | 23.3% | 4 | no: D1, D2, D3, D5 |
| Two limit-style closes, resting limit at the close | Core held to a weekly close under the 10-week average | -37.1% | **-27.4%** | -5.6% | -43.7% | -24.1% / -28.9% | 169 | 22.5% | 4 | no: D1, D2, D3, D5, D6 |
| Two limit-style closes, resting limit at the close | Core held to two closes under the 20-session average | -31.6% | **-22.9%** | -9.4% | -43.0% | -19.7% / -24.6% | 186 | 22.6% | 5 | no: D1, D2, D3, D5, D6 |

D1 median above the baseline; D2 worst start above zero; D3 drawdown no deeper than -35%; D4 above 95% of random accounts (only where the luck check ran); D5 median above zero at 0.25% a side; D6 median above the baseline without Cupid.

## What holding the core did

- First start, leaders: the swing exit held a finished trade 9.8 sessions on average (longest 40); the core exit 16.5 (longest 126). Trades making 5x their risk or more: 11 against 8; 10x or more: 1 against 1. Cost paid: Rs 23,489 against Rs 14,843.
- Cupid under the core exit (first start): 4 trades, Rs 35,524, best 23.1 times its risk. Under the swing exit it was 10 trades and about Rs 14,100.
- Its biggest trades: CUPID Rs 26,563 (23.1x risk, 2025-07-24 to 2026-01-27); STLTECH Rs 13,760 (9.1x risk, 2026-03-06 to 2026-07-20); SIGMAADV Rs 13,585 (7.4x risk, 2026-06-16 to 2026-10-26); DEEDEV Rs 11,385 (8.6x risk, 2026-05-07 to 2026-07-27); QPOWER Rs 10,286 (8.6x risk, 2025-07-02 to 2025-11-10); CUPID Rs 9,136 (5.0x risk, 2026-07-30 to still open).
- Open positions at the end carry 13.9% of the first-start result (1 open): that part is not banked.

## Extra rows (leaders)

| Account | Worst | Median | Best | Worst drawdown |
|---|---|---|---|---|
| Core (10-week), 12 slots instead of 8 | -0.8% | +15.9% | +30.2% | -41.2% |
| Swing exit, bigger after a washout (1.5% / 0.75% risk) | +12.5% | +38.8% | +48.5% | -27.2% |
| Core (10-week), bigger after a washout | +22.1% | +30.6% | +48.7% | -28.0% |

The bigger size applied on 17 of 309 evenings.

## Is it the picking or just the holding? (200 random-pick accounts with the same exit)

- Leaders, bought at the next open (the baseline entry), core held to a weekly close under the 10-week average (start 2025-07-29): real +30.1%; random picks median -12.2%, 95th best +14.3%, best +28.0%. Above 100.0% of them.
- Leaders on a dip, next open, core held to two closes under the 20-session average (start 2025-08-20): real +68.2%; random picks median -16.2%, 95th best +11.3%, best +31.9%. Above 100.0% of them.
- Added after the run, for a passing account: Leaders, bought at the next open (the baseline entry), core held to two closes under the 20-session average (start 2025-12-31): real +41.7%; random picks median -7.5%, 95th best +12.8%. Above 100.0% of them.
- Added after the run, for a passing account: Gap up 5%+ that held, next open, core held to a weekly close under the 10-week average (start 2025-09-11): real +37.7%; random picks median -14.9%, 95th best +14.8%. Above 100.0% of them.
- Added after the run, for a passing account: Gap up 5%+ that held, next open, core held to two closes under the 20-session average (start 2025-09-11): real +38.2%; random picks median -18.9%, 95th best +3.1%. Above 100.0% of them.

## The unseen stretch (signals 2026-09-16 .. 2026-11-16, marked to 2026-11-17; holding every stock -0.7%)

| Entry | Swing | Core (10-week) | Core (20-session) |
|---|---|---|---|
| Leaders, bought at the next open (the baseline entry) | +1.1% (36 trades) | -4.6% (36 trades) | -0.3% (36 trades) |
| Leaders on a dip, next open | -8.8% (56 trades) | -5.8% (42 trades) | -7.8% (44 trades) |
| Leaders on a dip, resting limit at the close | -4.8% (53 trades) | -9.0% (49 trades) | -9.6% (49 trades) |
| Gap up 5%+ that held, next open | -5.3% (26 trades) | -5.9% (26 trades) | -5.9% (26 trades) |
| Gap up 5%+ that held, resting limit at the close | -5.1% (24 trades) | -5.7% (24 trades) | -5.7% (24 trades) |
| Two limit-style closes, next open | -18.1% (43 trades) | -23.1% (45 trades) | -21.2% (45 trades) |
| Two limit-style closes, resting limit at the close | -20.2% (48 trades) | -25.6% (48 trades) | -22.6% (48 trades) |

Two months is too short for a core exit to show anything: no trade has had time to be held.

## Limits

- A used window: the entries and the idea of holding were both suggested by this same data. Expect less on new data.
- The core exit's result leans on a handful of long trades; open positions at the end are marked, not sold.
- Limit fills are judged from daily lows; a real resting order can miss a fill the low suggests, or fill and keep falling.
- The bonus / split ratios are estimated from prices, not read from the exchange's corporate-action list.
- No independent auditor; second-route checks in `tools/research/test_edge_hunt_d.py`.
