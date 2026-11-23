# Edge hunt F3: the slow strength rule with symbol continuity, a delisting haircut, Indian tax and itemised small-account costs (registration, 23 Nov 2026)

Source: a specification the owner supplied on 23 Nov 2026, saved unchanged at `design/reviews/EDGE_HUNT_F3_ISIN_TAX_SPEC_SUPPLIED_2026-11-23.md` (md5 69a3f088b5e9958a30d87ce7548dd163). This registration adopts it, with the changes listed in the item ledger below, each forced by the data on file or by the cloud's data rules. Written before any F3 number exists; the code checks this file's md5 first. Paper study on past prices; nothing is traded; not a recommendation.

The rule tested is unchanged from edge hunt F (`design/EDGE_HUNT_F_2026-11-18.md`, primary MOM12_1 with the lock rule = the paper account MOMENTUM_15): rank liquid stocks by the rise from 252 to 21 sessions ago, hold the top 15 in equal parts, sell a holding only when it leaves the top 30 at a month-end, trade at the next open, no stop-loss, no trading on a locked bar, Rs 1,50,000, whole shares, 2011-02-01 to 2026-11-17 on the joined store.

## Item ledger of the supplied specification

| Spec item | Here |
|---|---|
| A1. ISIN as the key, read from the bhavcopy | **Changed.** The daily files on file (`sec_bhavdata_full`, 2010-2026) carry no ISIN column. Replaced by the continuity rule below, inferred from prices and applied to every portfolio alike. |
| A2. NSE's official symbol-change archive for older years | **Not fetched here.** The cloud may download only NSE's daily file and results documents (owner, 12 and 14 Nov). Recorded as a local-machine step in TASKS.md; when the file arrives, the run is repeated with it as a check. |
| A3. No look-ahead in renames | Adopted: a link takes effect from the new symbol's first priced session; each date uses only that date's prices. |
| A4. Three delisting arms (last close, 50%, zero) on rule, benchmark and random portfolios | Adopted. |
| A5. Vanished-holding log | Adopted (`vanished_audit_log`), with `resolution_type` INFERRED_RENAME instead of ISIN_MATCH / SYMBOL_CHANGE_TABLE. |
| B1. FIFO lots; 365-day split; STCG 20% + 4% cess = 20.80%; LTCG 12.5% + 4% cess = 13.00% above Rs 1,25,000 a financial year; set-off and 8-year carry-forward; STT not deductible; tax paid from the account each 31 March | Adopted as written, current law applied to every year 2011-2026, pre-tax shown beside. Not modelled: surcharge, the basic exemption limit, grandfathering, the owner's other income. |
| B2. Itemised costs: STT 0.10% each side; levies about 0.02% buy, 0.005% sell; Rs 16 DP charge per sale; 0.15% slippage each side | Adopted as the primary cost model. Edge hunt F's 0.20% a side and a 0.50% a side stress test reported beside. Zero brokerage assumed. |
| B3. The reference tax ledger code | Adopted in `tools/research/indian_tax_ledger.py`, with its own tests (below). |
| C1. Arms: MOMENTUM_15 x 3 delisting arms, pre and post tax; MOMENTUM_15_CASH70 (30% cash at 0% and 6%); the equal-weight liquid benchmark; 100 random portfolios with matched turnover | Adopted. The 6% sleeve's return is taxed each year at 20.80% (a stand-in: debt fund gains are taxed at the owner's slab rate, unknown here). |
| C2. The go / no-go bars | Adopted as the registered readings below, called "the specification's bars". They state what the history shows; this study does not tell anyone to deploy money. |
| C3. Rs 20 crore and Rs 50 crore liquidity versions | Adopted (reported, not read). |
| C4. Hand-check of two financial years | Adopted: FY2017-18 (a winning year) and FY2018-19 plus FY2019-20 (a losing year carrying short-term losses forward), recomputed by separate code from the trade list. |
| Comparison with "a passive index fund" | **Not possible here**: the daily file has no index series. The equal-weight liquid benchmark is a monthly-rebalanced basket, which realises gains every month and so pays more tax than a held index fund would. Stated beside every post-tax comparison. |

## Part A: symbol continuity, inferred from prices (fixed now)

A symbol **vanishes** at its last priced session L when it has no price in the 10 sessions after L and L is at least 10 sessions before the store's end. A **candidate successor** is a symbol whose first priced session F in the store is from L - 20 to L + 10 sessions, whose first raw close is within 10% of the vanished symbol's last raw close, and whose median money traded over its first 20 sessions is between one third and three times the vanished symbol's over its last 20. Pairs are matched one to one, closest price first. A matched pair is stitched into one entity: its history is the old symbol's to L and the new symbol's from max(F, L + 1); a holding carries its share count across, with no sale. An unmatched vanished symbol is a **true delisting** and goes through the three arms, valued from the session after L: last close (parity with F), 50% of last close, zero. The same stitching and arms apply to the rule, the benchmark and the random portfolios. Every stitch and every true delisting that touched any portfolio is listed in the output.

## Part B: tax and costs

As in the item ledger. Trades of the rule and of the random portfolios are whole positions (one lot each); the benchmark's monthly trims are matched FIFO. Gains in rupees: sale value less deductible sale charges (levies, DP charge, not STT) minus purchase value plus deductible purchase charges (levies and stamp, not STT). Slippage moves the fill price. Tax for a financial year is computed on 31 March (or the last session before it) and paid from the account's cash; if cash is short, the shortfall is taken from the next month-end rebalance before new buys.

## Readings (the specification's bars, primary arm: MOMENTUM_15, DELIST_HAIR_50, itemised costs, post-tax)

1. **Continuity:** at least 10 of the 13 vanished holdings listed in `design/data/edge_hunt_f_execution_audit.json` are stitched by the rule above.
2. **Post-tax growth:** at least +16.0% a year AND at least 5.0 points a year ahead of the post-tax benchmark (same delisting arm, same cost model).
3. **Against chance after tax:** above at least 98 of the 100 post-tax random portfolios.
4. **Hand-check:** the two financial-year checks agree with the ledger to the rupee (rounding aside).

The study's word: **"holds after tax and costs"** if 1, 2 and 3 are all met; **"does not hold after tax and costs"** if 2 or 3 fails; if only 1 fails, "holds, continuity unsettled". Reported beside it, with no verdict: every arm and cost model pre- and post-tax, CASH70, the Rs 20 crore and Rs 50 crore versions, the worst fall, the worst financial year, tax paid by year, and the share of gains that were short-term.

## Checks by a second route

- `indian_tax_ledger.py` unit tests: a short-term gain, a long-term gain over and under Rs 1,25,000, short-term loss offsetting long-term gain, long-term loss not offsetting short-term gain, carry-forward use and expiry after 8 years.
- With continuity, delisting arms, tax and itemised costs all switched off, the F3 engine must reproduce edge hunt F's published run (Rs 82,15,702 with the lock rule) to the rupee, and the benchmark Rs 7,67,101.
- The two hand-checked financial years.

## Files

`tools/research/indian_tax_ledger.py`, `tools/research/test_indian_tax_ledger.py`, `tools/research/edge_hunt_f3_isin_tax.py` -> `design/data/edge_hunt_f3_isin_tax.json`, report `design/EDGE_HUNT_F3_2026-11-23.md`.
