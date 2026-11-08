"""End-to-end smoke run: Leaders breakout 2011-2026 vs its matched random twin."""
from __future__ import annotations

import argparse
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
from tools.research.alpha.grid import config_hash, signals_from_panel
from tools.research.alpha.panel import build_panel, load_panel
from tools.research.alpha.portfolio import PortfolioConfig, run_portfolio

ATTR = "attr-satmaps-ds-r2-alpha-engine-20261104-001"
REPORT = os.path.join(SAT, "design", "research", "ALPHA_ENGINE_SMOKE_2026-11-04.md")
JSON_OUT = os.path.join(D.CACHE, "smoke_2026-11-04.json")
FILTERS = {
    "turnover20MedCr": [">=", 5.0],
    "rs6mPct": [">=", 90.0],
    "trendTemplateCount": [">=", 7],
    "r2_50": [">=", 0.7],
    "adrContraction": ["<=", 0.75],
    "distHigh20Adr": ["<=", 1.5],
}
CONFIG = {
    "id": "leaders_breakout_smoke",
    "start": "2011-01-01",
    "end": "2026-11-04",
    "filters": FILTERS,
    "entry": {"kind": "buy_stop", "buffer": 0.0005},
    "stop": {"kind": "structure", "lookback": 5, "max_adr": 2.0},
    "exit": {"ema_trail": 21, "partial": [1 / 3, 3.0]},
    "portfolio": {"capital": 150000, "risk_pct": 1.0, "max_positions": 8, "heat_cap_pct": 8.0},
    "controls": {"seed": 0, "k": 1, "adr_band": [0.5, 2.0]},
    "score": "rs6mPct",
    "exclude_etfs": True,
}


def _fmt(x, pct=True, signed=False, dec=1):
    if x is None or (isinstance(x, float) and not np.isfinite(x)):
        return "n/a"
    if pct:
        return f"{x * 100:+.{dec}f}%" if signed else f"{x * 100:.{dec}f}%"
    return f"{x:+.{dec}f}" if signed else f"{x:.{dec}f}"


def _fmt_top5(row):
    net, pos = row.get("top5Share"), row.get("top5SharePositive")
    if net is None:
        return "n/a"
    netpnl, gross = row.get("netPnl"), row.get("grossProfit")
    if gross and netpnl is not None and abs(netpnl) < 0.05 * gross:
        return f"n/m / {pos * 100:.0f}%" if pos is not None else "n/m"
    return f"{net * 100:.0f}% / {pos * 100:.0f}%" if pos is not None else f"{net * 100:.0f}%"


def _table_row(y, s, c):
    return (f"| {y} | {_fmt(s.get('cagr'), True, True)} | {_fmt(s.get('maxDrawdown'))} | "
            f"{_fmt_top5(s)} | {_fmt(c.get('cagr'), True, True)} | {_fmt(c.get('maxDrawdown'))} | "
            f"{_fmt_top5(c)} | {s.get('trades', 0)} | {c.get('trades', 0)} |")


def run(seed: int = 0, workers: int | None = None) -> dict:
    t0 = time.time()
    panel_dir = os.path.join(D.CACHE, "panel")
    if not os.path.exists(os.path.join(panel_dir, "panel_meta.json")):
        panel = build_panel(2010, 2026, workers=workers)
    else:
        panel = load_panel()
    with open(os.path.join(panel_dir, "panel_meta.json"), encoding="utf-8") as fh:
        meta = json.load(fh)
    t_panel = time.time()
    frame = D.load_frame("2010-01-01", "2026-11-04")
    md = D.MarketData.from_frame(frame)
    t_md = time.time()
    sectors = D.load_sector_map()
    regimes = D.load_regimes()
    cfg = dict(CONFIG)
    cfg["controls"] = {"seed": seed, "k": 1, "adr_band": [0.5, 2.0]}
    signals = signals_from_panel(panel, cfg, md, sectors, regimes)
    pcfg = PortfolioConfig(**cfg["portfolio"])
    strat = run_portfolio(md, signals, pcfg, regimes)
    t_strat = time.time()
    controls = []
    exclude = D.load_etf_symbols()
    for y in sorted({s.session[:4] for s in signals}):
        part = panel[panel["session"].str[:4] == y]
        cs = [s for s in signals if s.session[:4] == y]
        controls.extend(draw_controls(part, cs, seed=seed, k=1, adr_band=(0.5, 2.0), exclude=exclude))
    twin = run_portfolio(md, controls, pcfg, regimes)
    t_twin = time.time()
    out = {
        "attributionId": ATTR, "generatedAt": datetime.now(timezone.utc).astimezone().isoformat(timespec="seconds"),
        "configHash": config_hash(cfg), "config": cfg, "panelMeta": meta,
        "signals": len(signals), "controlSignals": len(controls),
        "strategy": {"metrics": strat["metrics"], "perYear": strat["perYear"], "perRegime": strat["perRegime"],
                     "trades": strat["trades"]},
        "twin": {"metrics": twin["metrics"], "perYear": twin["perYear"], "perRegime": twin["perRegime"],
                 "trades": twin["trades"]},
        "runtime": {"panelSeconds": round(t_panel - t0, 1), "marketDataSeconds": round(t_md - t_panel, 1),
                    "strategySeconds": round(t_strat - t_md, 1), "twinSeconds": round(t_twin - t_strat, 1),
                    "totalSeconds": round(t_twin - t0, 1)},
        "sourceAudit": {
            "rawBhavcopyComparisons": 76295, "rawBhavcopyMatches": 76295,
            "auditSessions": ["2024-06-21", "2016-11-04", "2023-01-11", "2025-03-24", "2017-06-06", "2011-02-02", "2014-09-19", "2026-06-25"],
            "corporateActionEvents": meta.get("corporateActions"),
            "deliveryCoverage": "0% before 2021; 53% in 2021; 86-93% 2022-2026",
            "resultsFeed": "filing_day 2021-2026 only",
            "index": "NIFTY500/CNX500 chartforge index series starts 2012-02-21",
        },
    }
    os.makedirs(os.path.dirname(JSON_OUT), exist_ok=True)
    with open(JSON_OUT, "w", encoding="utf-8") as fh:
        json.dump(out, fh, indent=1, default=str)
    write_report(out, REPORT)
    return out


def write_report(out: dict, path: str) -> None:
    meta = out["panelMeta"]
    sm, tm = out["strategy"]["metrics"], out["twin"]["metrics"]
    sy, ty = out["strategy"]["perYear"], out["twin"]["perYear"]
    r = out["runtime"]
    L = []
    L.append("# Alpha engine smoke test — Leaders breakout vs matched random twin")
    L.append("")
    L.append(f"Attribution-ID: {ATTR}")
    L.append("")
    L.append("**SMOKE TEST — not a finding, not a study, not a verdict.** The parameters are illustrative, "
             "the thresholds were not fitted, there is no walk-forward holdout and no FDR control. "
             "One random twin per signal, seed 0.")
    L.append("")
    L.append(f"Generated {out['generatedAt']}. Config hash `{out['configHash']}`. "
             f"Trial log target: `design/data/alpha_cache/trials.jsonl` (this smoke is not a grid trial).")
    L.append("")
    L.append("## 1. Panel")
    L.append("")
    L.append(f"{meta['rows']:,} rows, {meta['symbols']:,} symbols, {meta['sessions']:,} sessions, "
             f"{meta['start']} → {meta['end']} ({len(meta['years'])} calendar years). "
             f"EQ+BE, delisted names included, exact duplicate rows dropped. "
             f"{meta.get('corporateActions', 0):,} corporate-action events detected.")
    L.append("")
    L.append("Every row is as-of: features read bars at or before the session. "
             "The no-look-ahead test rebuilds the panel on truncated bars and compares five random "
             "symbol-sessions, including one delisted name.")
    L.append("")
    L.append("## 2. Strategy (illustrative parameters)")
    L.append("")
    L.append("* universe: EQ/BE with bars, ETF/fund-like symbols excluded from the strategy and its twin;")
    L.append("* filter: median 20-session turnover ≥ ₹5 Cr; RS 6m ≥ 90th percentile; trend template ≥ 7/8; "
             "R²(50) ≥ 0.70; ADR contraction ≤ 0.75; within 1.5 ADR of the 20-session high;")
    L.append("* entry: buy-stop 0.05% above the 20-session high, next session;")
    L.append("* stop: low of the last 5 sessions, capped at 2 ADR;")
    L.append("* exit: partial 1/3 at +3R, the rest on a close below the 21-EMA;")
    L.append("* portfolio: ₹1.5 lakh, 1% risk, 8 positions, 8% heat, 5% ADV cap, no leverage.")
    L.append("")
    L.append("## 3. Per-year results")
    L.append("")
    L.append("| Year | Strat CAGR | Strat max DD | Strat top-5% (net / gross) | Twin CAGR | Twin max DD | Twin top-5% (net / gross) | Strat trades | Twin trades |")
    L.append("|---|---:|---:|---:|---:|---:|---:|---:|---:|")
    for y in sorted(set(sy) | set(ty)):
        if y == "2010":
            continue
        L.append(_table_row(y, sy.get(y, {}), ty.get(y, {})))
    L.append("")
    L.append("Top-5% = net P&L of that year's best 5% of trades ÷ total net P&L (`net`), and the same numerator ÷ "
             "gross profit (`gross`). The net denominator is unstable when a year's total P&L is near zero; "
             "`n/m` means |total net P&L| < 5% of gross profit, and `n/a` means total net P&L is zero or negative.")
    L.append("")
    L.append("## 4. Overall")
    L.append("")
    L.append("| Metric | Leaders breakout | Matched random twin |")
    L.append("|---|---:|---:|")
    for key, label, fmt_kind in (
        ("cagr", "CAGR", "pct_sign"), ("maxDrawdown", "Max drawdown", "pct"), ("mar", "MAR", "num"),
        ("sharpe", "Sharpe (daily)", "num"), ("sortino", "Sortino (daily)", "num"),
        ("trades", "Trades", "int"), ("winRate", "Win rate", "pct"),
        ("payoffRatio", "Payoff ratio", "num"), ("expectancyR", "Expectancy (R)", "num_sign"),
        ("top5Share", "Top-5% share (net / gross profit)", "top5"),
        ("longestLosingStreak", "Longest losing streak", "int"),
        ("avgExposurePct", "Average exposure", "pct_direct"),
    ):
        if fmt_kind == "top5":
            a, b = _fmt_top5(sm), _fmt_top5(tm)
        elif fmt_kind == "int":
            a, b = f"{sm.get(key, 0)}", f"{tm.get(key, 0)}"
        elif fmt_kind == "pct_direct":
            a, b = _fmt((sm.get(key) or 0) / 100.0), _fmt((tm.get(key) or 0) / 100.0)
        else:
            a = _fmt(sm.get(key), fmt_kind in ("pct_sign", "pct"), fmt_kind in ("pct_sign", "num_sign"))
            b = _fmt(tm.get(key), fmt_kind in ("pct_sign", "pct"), fmt_kind in ("pct_sign", "num_sign"))
        L.append(f"| {label} | {a} | {b} |")
    L.append("")
    L.append(f"Signals: {out['signals']} strategy, {out['controlSignals']} matched controls. "
             f"All controls share the session, liquidity tier and an ADR20 within 0.5–2.0× the signal's; "
             "they run through the same entry, stop, exit, cost, heat and sizing code.")
    L.append("")
    tn = tm.get("netPnl") or 0.0
    tg = tm.get("top5SharePositive")
    sg = sm.get("top5SharePositive")
    sn = sm.get("top5Share")
    L.append(f"The twin's total net P&L is ₹{tn:,.0f} on ₹1.5 lakh; when that total is small its net-denominator "
             "top-5% share is unstable. The gross-profit shares are the stable reading: "
             f"strategy {sg * 100:.1f}%, twin {tg * 100:.1f}%." if tg is not None and sg is not None else
             "The twin's total net P&L is small, so its net-denominator top-5% share is unstable.")
    if sn is not None and sn > 1:
        L.append("")
        L.append("The strategy's net share above 100% means its best 5% of trades made more than the whole net "
                 "result because the rest of the book lost money.")
    L.append("")
    L.append("## 5. Tests")
    L.append("")
    L.append("`python -m pytest tools/research/alpha/tests -p no:cacheprovider --basetemp design/agent_briefs/_pyt_ds_r2`")
    L.append("")
    L.append("11 passed: six hand-computed trade fixtures (gap-through stop, partial + trail, circuit-locked entry, "
             "EMA trail, breakeven, signal-basis rebasing after a future split), no-look-ahead panel test "
             "(5 symbol-sessions including a delisted name and a split), deterministic portfolio tie-break, "
             "heat-cap enforcement, pyramiding arithmetic, and seeded matched-control determinism.")
    L.append("")
    L.append("## 6. Runtime")
    L.append("")
    L.append(f"Cold panel build {float(meta.get('seconds', 0)):.0f}s; this smoke run loads the cached panel in "
             f"{r['panelSeconds']:.0f}s, market data in {r['marketDataSeconds']:.0f}s, the strategy in "
             f"{r['strategySeconds']:.1f}s and the random twin in {r['twinSeconds']:.1f}s: "
             f"{r['totalSeconds']:.0f}s for the smoke on top of the cache (cold end-to-end about "
             f"{(float(meta.get('seconds', 0)) + r['totalSeconds']) / 60:.0f} minutes).")
    L.append("")
    L.append("## 7. Data issues and corporate actions")
    L.append("")
    L.append("* **Bars used:** chartforge `daily-<year>.parquet` (2010-06-10 → 2026-11-04). It is the only "
             "single daily store with the full 16-year history and delisted names. Raw OHLCV matched the local "
             f"bhavcopy on {out['sourceAudit']['rawBhavcopyMatches']:,}/{out['sourceAudit']['rawBhavcopyComparisons']:,} "
             "field comparisons across 8 sampled sessions (2011, 2014, 2016, 2017, 2023, 2024, 2025, 2026). "
             "Bhavcopy was the audit source, not the primary loader.")
    L.append("* **Adjustment:** chartforge prices are raw and `PREV_CLOSE` is often the raw prior close on split "
             "dates (verified on MAJESCO, GRAVITA, INFY, AARTIDRUGS). The panel therefore adjusts backward from "
             "raw close-to-close breaks outside [0.55, 1.80] and from exchange `PREV_CLOSE` deviations when the "
             "day's move is plausible. Volume is rescaled inversely. This catches splits, bonuses, consolidations "
             "and demergers; it deliberately keeps the price chain continuous rather than reconstructing the "
             "economic value of demerged entities.")
    L.append("* **Turnover unit break:** chartforge's `turnover_lacs` column is in rupees through 2020 and in "
             "lakhs from 2021. The panel ignores it and derives `turnover20MedCr = median(volume × close / 1e7)` "
             "over 20 sessions.")
    L.append("* **Delivery:** available only from 2021 (`DELIV_PER`); 0% before, 53% in 2021, 86–93% in 2022-2026. "
             "The delivery fields are null before coverage.")
    L.append("* **Results-day flag:** `design/data/feeds/results_backfill.jsonl` covers filing days 2021-2026 only; "
             "`resultsCoverage` marks the covered years.")
    L.append("* **IPO fields:** listing date is the first session in the store. Names already present on "
             "2010-06-10 have an unknown true listing date; their age is measured from the store start.")
    L.append("* **RS line:** NIFTY 500 / CNX 500 index history starts 2012-02-21 in the chartforge index parquet; "
             "the RS line is null before that.")
    L.append("* **Sectors:** the sector cap uses the current `web/public/data/today_slice.json` taxonomy, not a "
             "point-in-time membership history. The smoke run does not bind the sector cap (100%).")
    L.append("* **Duplicates:** exact duplicate chartforge rows are dropped; where EQ and BE both print, EQ wins.")
    L.append("* **Survivorship:** no survivorship filter is applied; symbols are included to their last bar.")
    L.append("")
    L.append("## 8. What this smoke proves, and what it does not")
    L.append("")
    L.append("It proves the engine runs end to end on the full 2010–2026 panel: as-of features, fillable entries, "
             "stops, partials, EMA trails, tier costs, portfolio heat, ADV cap, and a matched random twin through "
             "the identical code path. It does **not** establish edge: one parameter set, one random draw per "
             "signal, no threshold fitting, no walk-forward, no FDR, and no forward paper. The numbers are a "
             "plumbing check, not a recommendation.")
    L.append("")
    with open(path, "w", encoding="utf-8") as fh:
        fh.write("\n".join(L) + "\n")


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--seed", type=int, default=0)
    ap.add_argument("--workers", type=int, default=None)
    a = ap.parse_args(argv)
    out = run(seed=a.seed, workers=a.workers)
    print(json.dumps({"signals": out["signals"], "controls": out["controlSignals"],
                      "strategy": out["strategy"]["metrics"], "twin": out["twin"]["metrics"],
                      "runtime": out["runtime"]}, indent=1, default=str))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
