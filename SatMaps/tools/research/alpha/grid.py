"""Declarative experiment runner with walk-forward threshold selection and an append-only trial log."""
from __future__ import annotations

import argparse
import copy
import hashlib
import json
import os
import sys
import time
from datetime import datetime, timezone


import numpy as np
import pandas as pd

HERE = os.path.dirname(os.path.abspath(__file__))
SAT = os.path.dirname(os.path.dirname(os.path.dirname(HERE)))
if SAT not in sys.path:
    sys.path.insert(0, SAT)

from tools.research.alpha import data as D
from tools.research.alpha.controls import draw_controls
from tools.research.alpha.panel import load_panel
from tools.research.alpha.portfolio import PortfolioConfig, run_portfolio
from tools.research.alpha.sim import EntryPlan, ExitPlan, Signal, StopPlan

TRIALS = os.path.join(D.CACHE, "trials.jsonl")


def config_hash(cfg: dict) -> str:
    blob = json.dumps(cfg, sort_keys=True, separators=(",", ":"), default=str)
    return hashlib.sha256(blob.encode()).hexdigest()[:16]


def _op(series: pd.Series, spec) -> pd.Series:
    if isinstance(spec, dict):
        op, value = spec.get("op"), spec.get("value")
    else:
        op, value = spec[0], spec[1]
    if op == ">=":
        return series >= value
    if op == ">":
        return series > value
    if op == "<=":
        return series <= value
    if op == "<":
        return series < value
    if op == "==":
        return series == value
    if op == "!=":
        return series != value
    if op == "in":
        return series.isin(value)
    if op == "notna":
        return series.notna()
    if op == "between":
        return (series >= value[0]) & (series <= value[1])
    raise ValueError(f"unknown filter op {op!r}")


def apply_filters(panel: pd.DataFrame, filters: dict) -> pd.DataFrame:
    mask = pd.Series(True, index=panel.index)
    for col, spec in (filters or {}).items():
        if col not in panel.columns:
            raise KeyError(f"filter column {col!r} not in panel")
        mask &= _op(panel[col], spec).fillna(False)
    return panel[mask].copy()


def _exit_plan(cfg: dict) -> ExitPlan:
    e = cfg.get("exit") or {}
    partial = e.get("partial")
    return ExitPlan(
        ema_trail=e.get("ema_trail", 21),
        trail_from_high_pct=e.get("trail_from_high_pct"),
        partial=tuple(partial) if partial else None,
        partials=tuple(tuple(x) for x in (e.get("partials") or ())),
        stretch_exit=tuple(e["stretch_exit"]) if e.get("stretch_exit") else None,
        max_hold=e.get("max_hold"),
        breakeven_after_r=e.get("breakeven_after_r"),
    )


def _stop_plan(cfg: dict) -> StopPlan:
    s = cfg.get("stop") or {}
    return StopPlan(kind=s.get("kind", "structure"), lookback=int(s.get("lookback", 5)),
                    k=float(s.get("k", 2.0)), pct=float(s.get("pct", 5.0)),
                    level=s.get("level"), max_adr=s.get("max_adr", 2.0))


def signals_from_panel(panel: pd.DataFrame, cfg: dict, md: D.MarketData | None = None,
                       sectors: dict | None = None, regimes: dict | None = None) -> list[Signal]:
    df = apply_filters(panel, cfg.get("filters") or {})
    if df.empty:
        return []
    sectors = sectors or {}
    regimes = regimes or {}
    exclude = D.load_etf_symbols() if cfg.get("exclude_etfs") else set()
    if exclude:
        df = df[~df["symbol"].isin(exclude)]
    entry_cfg = cfg.get("entry") or {}
    buffer = float(entry_cfg.get("buffer", 0.0005))
    kind = entry_cfg.get("kind", "buy_stop")
    stop = _stop_plan(cfg)
    exitp = _exit_plan(cfg)
    score_col = cfg.get("score", "rs6mPct")
    out = []
    for r in df.itertuples(index=False):
        if kind == "buy_stop":
            trig = float(getattr(r, "high20")) * (1.0 + buffer) if np.isfinite(getattr(r, "high20")) else None
            entry = EntryPlan(kind="buy_stop", trigger=trig)
        else:
            entry = EntryPlan(kind=kind, allow_signal_close=bool(entry_cfg.get("allow_signal_close", False)))
        score = getattr(r, score_col) if score_col in df.columns else 0.0
        sig = Signal(symbol=str(r.symbol), session=str(r.session), tier=str(r.tier),
                     adr_pct=float(r.adr20Pct) if pd.notna(r.adr20Pct) else None,
                     entry=entry, stop=copy.deepcopy(stop), exit=copy.deepcopy(exitp),
                     score=float(score) if pd.notna(score) else 0.0,
                     sector=sectors.get(str(r.symbol)),
                     adv_cr=float(r.turnover20MedCr) if pd.notna(r.turnover20MedCr) else None)
        sig.regime = regimes.get(str(r.session))
        out.append(sig)
    return out


def _portfolio_cfg(cfg: dict) -> PortfolioConfig:
    p = cfg.get("portfolio") or {}
    return PortfolioConfig(
        capital=float(p.get("capital", 150000.0)), risk_pct=float(p.get("risk_pct", 1.0)),
        max_positions=int(p.get("max_positions", 8)), heat_cap_pct=float(p.get("heat_cap_pct", 8.0)),
        max_sector_pct=float(p.get("max_sector_pct", 100.0)), adv_cap_pct=float(p.get("adv_cap_pct", 5.0)),
        pyramiding=tuple(tuple(x) for x in (cfg.get("pyramiding") or ())),
        regime_scaling=p.get("regime_scaling") or {},
    )


def _slice_period(signals: list[Signal], start: str | None, end: str | None) -> list[Signal]:
    return [s for s in signals if (start is None or s.session >= start) and (end is None or s.session <= end)]


def run_config(panel: pd.DataFrame, md: D.MarketData, cfg: dict, regimes: dict | None = None,
               sectors: dict | None = None, with_controls: bool = True, append: bool = True) -> dict:
    t0 = time.time()
    start, end = cfg.get("start"), cfg.get("end")
    p = panel
    if start:
        p = p[p["session"] >= start]
    if end:
        p = p[p["session"] <= end]
    signals = signals_from_panel(p, cfg, md, sectors, regimes)
    port = run_portfolio(md, signals, _portfolio_cfg(cfg), regimes)
    out = {"id": cfg.get("id"), "configHash": config_hash(cfg), "period": [start, end],
           "signals": len(signals), "metrics": port["metrics"], "perYear": port["perYear"] if "perYear" in port else None,
           "perRegime": port.get("perRegime"), "seconds": round(time.time() - t0, 1)}
    if with_controls:
        ccfg = cfg.get("controls") or {}
        exclude = D.load_etf_symbols() if cfg.get("exclude_etfs") else set()
        controls = []
        years = sorted({str(s.session)[:4] for s in signals})
        for y in years:
            part = p[p["session"].str[:4] == y]
            cs = [s for s in signals if s.session[:4] == y]
            if len(cs):
                controls.extend(draw_controls(part, cs, seed=int(ccfg.get("seed", 0)), k=int(ccfg.get("k", 1)),
                                              adr_band=tuple(ccfg.get("adr_band", (0.5, 2.0))), exclude=exclude))
        cport = run_portfolio(md, controls, _portfolio_cfg(cfg), regimes)
        out["controls"] = {"signals": len(controls), "metrics": cport["metrics"]}
    if append:
        record = {"ts": datetime.now(timezone.utc).astimezone().isoformat(timespec="seconds"),
                  "configHash": out["configHash"], "id": out["id"], "period": out["period"],
                  "signals": out["signals"], "metrics": out["metrics"],
                  "controls": out.get("controls"), "seconds": out["seconds"], "config": cfg}
        os.makedirs(os.path.dirname(TRIALS), exist_ok=True)
        with open(TRIALS, "a", encoding="utf-8") as fh:
            fh.write(json.dumps(record, default=str, separators=(",", ":")) + "\n")
    return out


def walk_forward(panel: pd.DataFrame, md: D.MarketData, cfg: dict, param: str, values: list,
                 eval_years: list[int], fit_metric: str = "expectancyR", regimes: dict | None = None,
                 sectors: dict | None = None) -> list[dict]:
    results = []
    for y in eval_years:
        fit = panel[panel["year"] < int(y)]
        best_v, best_score = None, -np.inf
        for v in values:
            c = copy.deepcopy(cfg)
            c["filters"] = dict(c.get("filters") or {})
            c["filters"][param] = [">=", v]
            c["start"], c["end"] = str(fit["session"].min()), str(fit["session"].max())
            r = run_config(fit, md, c, regimes, sectors, with_controls=False, append=True)
            score = r["metrics"].get(fit_metric)
            score = float(score) if score is not None and np.isfinite(score) else -np.inf
            if score > best_score:
                best_v, best_score = v, score
        c = copy.deepcopy(cfg)
        c["filters"] = dict(c.get("filters") or {})
        c["filters"][param] = [">=", best_v]
        c["start"], c["end"] = f"{int(y)}-01-01", f"{int(y)}-12-31"
        r = run_config(panel[panel["year"] == int(y)], md, c, regimes, sectors, with_controls=True, append=True)
        r.update({"evalYear": int(y), "chosen": {param: best_v}, "fitMetric": fit_metric, "fitScore": best_score})
        results.append(r)
    return results


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--config", required=True)
    ap.add_argument("--panel-year", type=int, action="append")
    a = ap.parse_args(argv)
    with open(a.config, encoding="utf-8") as fh:
        cfg = json.load(fh)
    years = a.panel_year or sorted(int(n[6:-8]) for n in os.listdir(os.path.join(D.CACHE, "panel"))
                                   if n.startswith("panel-") and n.endswith(".parquet"))
    panel = pd.concat([load_panel(y) for y in years], ignore_index=True)
    frame = D.load_frame(panel["session"].min(), panel["session"].max(), years=years)
    md = D.MarketData.from_frame(frame)
    out = run_config(panel, md, cfg, D.load_regimes(), D.load_sector_map())
    print(json.dumps({k: out[k] for k in ("id", "period", "signals", "metrics", "controls")}, indent=1, default=str))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
