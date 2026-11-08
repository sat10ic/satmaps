"""PE_TESTKIT: dynamics-aware polymorphic test harness (build-graph node PE_TESTKIT).

Modules
  ops.py        causal rolling helpers (every output at row t uses rows <= t only)
  universe.py   liquid universe as of each session (trailing 20/60-session median turnover)
  state.py      market-state vector per session, from market_state.compute_series (one causal pass)
  design.py     experiment specs: intended router x phase states, joint conditioning, event anchors, mechanism filters
  panel.py      bhav_store loader for a bar panel (float64 prices; Rs lakh turnover)
  run.py        fills (E1/E2/E3, same-bar stop-first, gap at open from day 2), costs (snipe_ledger.tier_costs),
                state-cell matched controls, clustered CIs, N_eff, residual alpha hook
  factors.py    Nifty 500 daily returns and the 12-1 month momentum factor (top-minus-bottom decile)
  stats.py      clustered bootstrap, N_eff (Bartlett-weighted win/loss autocorrelation), BH-FDR, Newey-West OLS
  trials.py     append-only hash-chained trial ledger (design/data/polykit/trials.jsonl); FDR across all trials
  verdict.py    historical vocabulary (UNPROVEN (state-conditioned) / PROMISING-IN-STATE / WEAK-IN-STATE)
                and forward_score(lane) reading the lane ledger (primary once n >= 30)
  sprints.py    the doc section 8.5 single-variable sprints S1-S5 as lock-baseline mechanics (NOT run here)
  hygiene.py    delisted-symbol count, unadjusted corporate-action signature, bonus back-adjustment function
  smoke.py      pipeline check only (one existing-shape setup inside its state cell, 2023-11-01..2025-10-31)

Verdicts are never PROVEN or REJECTED. Every trial that completes is appended to the trial ledger.
"""
