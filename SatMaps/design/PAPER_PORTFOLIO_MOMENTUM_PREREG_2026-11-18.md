# Paper account MOMENTUM_15: the strongest 15, monthly (pre-registration, 18 Nov 2026)

Attribution-ID: attr-satmaps-cloud-paper-portfolio-momentum-20261118-131

Written before any forward row exists: the store ends at the 17 Nov 2026 close and this account's first rebalance is the first month-end after it. PAPER ONLY: no real order is ever placed. Code `web/tools/paper_portfolio_momentum.py` (md5 guard on this file; fingerprint over its rule text, constants and every imported rule function). Output `web/public/data/paper_portfolio_momentum.json` and `design/data/paper_portfolio_momentum.json`, the document shape of the other paper accounts.

## Plain statements

1. The rule is edge hunt F's primary (`design/EDGE_HUNT_F_2026-11-18.md`): it passed its five registered conditions on 2011-2026 (+28.9% a year against +10.9% for every liquid stock, with the lock rule) and the robustness sweep (`design/EDGE_HUNT_F2_2026-11-18.md`, 13 of 13). It also fell 54.9% once and lost money in seven calendar years of sixteen. One history; no independent auditor. This account is the forward check.
2. This file never calls the account proven, and never a recommendation.

## The rule (unchanged from edge hunt F, lock rule on)

- Engine: `tools/research/edge_hunt_f.py` `build_inputs`, `run_portfolio`, `run_all_liquid`, imported. Prices `web/tools/panel_ca.load_panel`.
- Liquid on a rebalance evening: 20-session median turnover Rs 5 crore+, raw close Rs 20+, at least 240 prints in the last 252 sessions, not a fund.
- Rank by the return from 252 sessions ago to 21 sessions ago. Hold the top 15. At each month's last session: sell a holding only if it has left the top 30; fill free places from the top; each new buy is a fifteenth of the account; trades at the next session's open; whole shares; 0.20% a side. No stop-loss. No buying on a bar locked at its limit; no selling on a bar locked under the last price.
- Start: Rs 1,50,000; the first rebalance is the first month-end strictly after the 17 Nov 2026 close.
- Benchmark: every liquid stock, equal weight, rebalanced monthly, same cost, from the same day.
- Between rebalances the file shows what the account holds, and what it would buy and sell if the month ended tonight (a preview, not an order).

## Finality

Equity points and finished trades are kept as first written; the account is replayed from the start each run and differences are counted in `_meta.replay_conflicts`.

## Read rules

1. **Kill check** at the first run with 12 or more monthly rebalances done: "stopped" if the account is more than 60% under its high (deeper than anything in the 16-year history), or it is behind the benchmark by more than 25 points over those months. Otherwise "kill check passed: keep running". Written once.
2. **Yearly note** after each 12 rebalances: return against the benchmark, worst fall, trades; no verdict. The decisive read is years away; the history is the evidence, this account is the check that the rule can be followed in practice.
