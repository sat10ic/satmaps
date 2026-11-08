"""PIPELINE CHECK ONLY. One simplified setup (UR_SWEEP_SMOKE) inside its intended CHOPPY states, 2023-11-01..2025-10-31.

Not a sprint, not a verdict on the setup. Its result is registered in the trial ledger as pipeline_check=True.
Run from the SatMaps root:  python -m tools.testlab.polykit.smoke
"""
from __future__ import annotations

import json
import sys
import time
from pathlib import Path

import numpy as np

from . import design, factors, hygiene, panel, run, state, stats

ROOT = Path(__file__).resolve().parents[3]
OUT = ROOT / "design" / "data" / "polykit" / "smoke_pipeline_check.json"
WIN = ("2023-11-01", "2025-10-31")
WARM_SINCE = "2022-08-01"
LABEL = "PIPELINE CHECK ONLY - not a verdict on UR_SWEEP and not a sprint"


def _t(msg, t0):
    print(f"[{time.time() - t0:7.1f}s] {msg}", flush=True)


def _etf_mask(syms):
    if str(ROOT / "web" / "tools") not in sys.path:
        sys.path.insert(0, str(ROOT / "web" / "tools"))
    import regime  # noqa: WPS433
    etf = regime.etf_symbols()
    if not etf:
        return None
    return np.array([str(s).upper() in etf for s in syms], dtype=bool)


def main() -> dict:
    t0 = time.time()
    P = panel.load_panel(upto=WIN[1], since=WARM_SINCE)
    _t(f"panel: {len(P['dates'])} sessions x {len(P['syms'])} symbols ({P['dates'][0]}..{P['dates'][-1]})", t0)
    states_all = state.compute_states(P["dates"])
    state.save_cache(states_all)
    _t("states: one causal pass written to design/data/polykit/states_cache.json", t0)
    ver = state.verify_against_state_at(WIN[1], states_all)
    _t(f"state_at vs cached pass on {WIN[1]}: match={ver['match']} diffs={ver['diffs']}", t0)
    ctx = run.prepare(P, states_all, etf=_etf_mask(P["syms"]), window=WIN)
    spec = design.spec_from_registry("UR_SWEEP_SMOKE")
    sig = design.SETUPS[spec.setup](P)
    res = run.run_spec(spec, ctx, sig, pipeline_check=True, extra={"label": LABEL})
    _t(f"run_spec: filled={res['n_filled']} netR_mean={res['netR_mean']} verdict={res['verdict']['label']}", t0)
    # residual alpha on the daily strategy series (window sessions only)
    mkt = factors.nifty500_returns(P["dates"])
    mom = factors.momentum_factor(P["c"], ctx["liq"])
    strat = res.pop("_daily_returns")
    inw = ctx["in_window"]
    m = inw & np.isfinite(mkt) & np.isfinite(mom) & np.isfinite(strat)
    fit = {}
    if m.sum() > 30:
        X = np.column_stack([np.ones(int(m.sum())), mkt[m], mom[m]])
        f = stats.ols_nw(strat[m], X, lags=5)
        fit = dict(n_days=f["n"], alpha_daily=f["coef"][0], alpha_t_nw=f["t"][0], alpha_annualised=f["coef"][0] * 252,
                   beta_nifty500=f["coef"][1], beta_momentum=f["coef"][2], r2=f["r2"],
                   note="equal-weight daily return of open positions, zero on flat days, costs at entry and exit")
    _t("residual alpha regression done", t0)
    hyg = dict(delisted=hygiene.delisted_report(P), unadjusted_jumps=hygiene.unadjusted_jump_report(P),
               known_bonus_case=hygiene.known_bonus_case())
    out = dict(label=LABEL, window=list(WIN), warmup_since=WARM_SINCE, spec=spec.canonical(), spec_sha256=spec.sha(),
               result=res, residual_alpha=fit, state_verification=ver, hygiene=hyg,
               pipeline_check_notes=[
                   "Signal is a simplified undercut-and-rally (sweep below prior 20-session low, same-day reclaim, DCR >= 0.58); "
                   "it is not the archetypes.py UR state machine.",
                   "Universe: as-of trailing 20/60-session median turnover; no whole-panel filter.",
                   "Only sessions <= 2025-10-31 are read for bars; the state feeds are parsed whole (see LOCKED_YEAR_LOG entry).",
               ],
               survivorship=run.SURVIVORSHIP)
    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text(json.dumps(out, indent=1, ensure_ascii=False, default=float), encoding="utf-8")
    _t(f"wrote {OUT}", t0)
    return out


if __name__ == "__main__":
    main()
