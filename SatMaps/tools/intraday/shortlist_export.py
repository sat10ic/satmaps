"""Evening exporter: web/public/data/intraday_shortlist.json from SatMaps' existing evening payloads.

Sources (all read-only, all in web/public/data):
  poly_read.json                  every liquid stock tonight: close, 20-session median turnover, normal day (ADR20), rs63
  in_play.json                    PROMOTER_BUY catalysts with their filing dates
  paper_portfolio_momentum.json   MOMENTUM_15 "if the month ended tonight" queue (buy / sell)
  cloud_market.json               50-day breadth and its 5-session change; its history dates are the session calendar
Optional:
  --liquid-age FILE   {"session": "YYYY-MM-DD", "ages": {SYMBOL: int}} written on the owner's machine by web/tools/liquid_age.py
  --bars-root DIR     the collector's store; gives the 20-session time-of-day volume curve per candidate

A field the payloads do not carry is left null with the reason in "null_fields"; nothing is invented.
seasoned_days must be known and above 20 for a candidate to be admitted (fail closed). Stdlib only.

Usage (owner's machine, after the nightly):
  python tools/intraday/shortlist_export.py --liquid-age design/data/intraday/liquid_age_latest.json
"""
from __future__ import annotations

import argparse
import hashlib
import json
import statistics
import sys
from datetime import date, datetime, timedelta
from pathlib import Path

_HERE = Path(__file__).resolve().parent
if str(_HERE.parent) not in sys.path:
    sys.path.insert(0, str(_HERE.parent))
from intraday import bars as B  # noqa: E402
from intraday import gate_config as G  # noqa: E402
from intraday.gate_adapter import BAR  # noqa: E402
from intraday.paper_ledger_intraday import atomic_write_json  # noqa: E402

DATA = B.REPO / "web" / "public" / "data"
OUT = DATA / "intraday_shortlist.json"

NULL_FIELDS = {
    "isin": "not in any evening payload (the daily file loaders key on symbol)",
    "upper_circuit_price": "price bands are not in the daily file; the live feed supplies them at 09:15 (Phase 2); replay uses a band only if the CSV carries one",
    "lower_circuit_price": "as upper_circuit_price",
    "market_context.nifty50_prev_close": "no index series in the daily file; replay reads the collector's NIFTY bars",
    "market_context.equal_weight_liquid_prev_close": "not in the payloads; the equal-weight fallback uses the breadth set's own previous closes instead",
}


def load(path: Path):
    with open(path, encoding="utf-8") as fh:
        return json.load(fh)


def next_weekday(d: date) -> date:
    d += timedelta(days=1)
    while d.weekday() >= 5:
        d += timedelta(days=1)
    return d


def sessions_between(calendar: list, a: str, b: str):
    """Sessions after a up to and including b, from the calendar (sorted ISO dates); None if a is before the calendar."""
    if not calendar or a < calendar[0]:
        return None
    return sum(1 for d in calendar if a < d <= b)


# ---- time-of-day volume curve --------------------------------------------------------

def cum_by_slot(symbol: str, day_bars) -> dict:
    """{bar-end 'HH:MM': cumulative volume} for one session's continuous bars."""
    out, cum = {}, 0.0
    for b in B.continuous(symbol, day_bars):
        cum += b.volume
        end = datetime.fromtimestamp(b.ts, B.IST) + BAR
        out[f"{end.hour:02d}:{end.minute:02d}"] = cum
    return out


def slot_medians(symbol: str, bars, before: date, n: int = G.SLOT_LOOKBACK_SESSIONS):
    """Median cumulative volume by slot over the last n sessions before `before`; None with fewer than n sessions."""
    days = sorted(d for d in B.by_day(B.session_bars(bars)) if d < before)[-n:]
    if len(days) < n:
        return None
    grouped = B.by_day(B.session_bars(bars))
    per_day = [cum_by_slot(symbol, grouped[d]) for d in days]
    slots = sorted({k for p in per_day for k in p})
    return {s: statistics.median(p[s] for p in per_day if s in p) for s in slots
            if sum(1 for p in per_day if s in p) >= n // 2}


def pooled_shape(curves: dict) -> dict:
    """Median share of the day's volume reached by each slot, pooled over every curve given (no hand-drawn curve)."""
    shares = {}
    for c in curves.values():
        if not c:
            continue
        total = max(c.values())
        if total <= 0:
            continue
        for s, v in c.items():
            shares.setdefault(s, []).append(v / total)
    return {s: statistics.median(v) for s, v in sorted(shares.items())}


# ---- build -----------------------------------------------------------------------------

def build(data_dir: Path, trade_date: date = None, liquid_age: dict = None, bars_root=None, rebalance: bool = None,
          now: datetime = None) -> dict:
    poly = load(data_dir / "poly_read.json")
    inplay = load(data_dir / "in_play.json")
    mom = load(data_dir / "paper_portfolio_momentum.json")
    mkt = load(data_dir / "cloud_market.json")
    evening = poly["_meta"]["session"]
    trade_date = trade_date or next_weekday(date.fromisoformat(evening))
    calendar = sorted((mkt.get("history") or {}).get("date") or [])
    rows = {r["sym"]: r for r in poly["rows"]}
    flags = []

    ages = None
    if liquid_age:
        if liquid_age.get("session") == evening:
            ages = liquid_age.get("ages") or {}
        else:
            flags.append(f"liquid-age file is for {liquid_age.get('session')}, not {evening}: ignored")

    # lanes
    lane_of, tags = {}, {}
    mt = (mom.get("portfolios") or [{}])[0].get("tonight") or {}
    is_rebal = mt.get("month_end_tonight_likely") if rebalance is None else rebalance
    side = {}
    if is_rebal:
        for r in mt.get("rows") or []:
            if r.get("action") in ("buy", "sell"):
                lane_of[r["sym"]] = "MOMENTUM_15_REBALANCE"
                side[r["sym"]] = r["action"]
    promo = {}
    for r in inplay.get("rows") or []:
        for c in r.get("catalysts") or []:
            if c.get("type") == "PROMOTER_BUY":
                last = max(c.get("filed") or [""])
                n = sessions_between(calendar, last, evening) if last else None
                if n is not None and n <= G.PROMOTER_LOOKBACK_SESSIONS:
                    promo[r["s"]] = last
    for s in promo:
        tags.setdefault(s, []).append("PROMOTER_BUY_60D")
        lane_of.setdefault(s, "CATALYST_PROMOTER")
    leaders = sorted((r for r in poly["rows"] if (r["state"].get("rs63") or 0) >= G.LEADER_RS63_MIN),
                     key=lambda r: -r["state"]["rs63"])
    for r in leaders:
        tags.setdefault(r["sym"], []).append("LEADER_RS63_95")
        lane_of.setdefault(r["sym"], "LEADER_SEASONED")

    # curves
    curves, store_days = {}, {}
    if bars_root and Path(bars_root).exists():
        for s in lane_of:
            bs = B.load("5m", s, trade_date - timedelta(days=60), trade_date - timedelta(days=1), bars_root)
            store_days[s] = len(B.by_day(bs))
            curves[s] = slot_medians(s, bs, trade_date) if bs else None
    shape = pooled_shape(curves)

    order = {"MOMENTUM_15_REBALANCE": 0, "CATALYST_PROMOTER": 1, "LEADER_SEASONED": 2}
    cands, rejected = [], []
    for s in sorted(lane_of, key=lambda s: (order[lane_of[s]], -(rows.get(s, {}).get("state", {}).get("rs63") or 0), s)):
        lane, r = lane_of[s], rows.get(s)
        if r is None:
            rejected.append({"symbol": s, "lane": lane, "reason": "not on tonight's liquid list (poly_read.json)"})
            continue
        sd = ages.get(s) if ages is not None else None
        if sd is None:
            rejected.append({"symbol": s, "lane": lane, "reason": "seasoned_days unknown (no liquid-age file for this evening)"})
            continue
        if sd <= G.SEASONED_DAYS_MIN_EXCLUSIVE:
            rejected.append({"symbol": s, "lane": lane, "reason": f"seasoned_days {sd} <= 20"})
            continue
        adr = (r["state"].get("normal_day_pct") or 0) / 100.0
        if adr <= 0:
            rejected.append({"symbol": s, "lane": lane, "reason": "no ADR20 (normal_day_pct)"})
            continue
        curve, basis = curves.get(s), "own_20_sessions"
        if curve is None:
            if shape and r.get("turnover_20d_median_cr") and r.get("close"):
                est_vol = r["turnover_20d_median_cr"] * 1e7 / r["close"]
                curve = {k: v * est_vol for k, v in shape.items()}
                basis = "pooled_shape_x_turnover_estimate"
            else:
                basis = "none: no collected bars; sig_relvol fails"
        cands.append({"symbol": s, "isin": None, "lane": lane, "side": side.get(s, "buy"),
                      "catalyst_tags": tags.get(s, []) + (["MOMENTUM_15_" + side[s].upper()] if s in side else []),
                      "promoter_filed": promo.get(s), "seasoned_days": sd, "prev_close": r["close"], "adr20_pct": adr,
                      "rs63": r["state"].get("rs63"), "median_20d_turnover_cr": r.get("turnover_20d_median_cr"),
                      "upper_circuit_price": None, "lower_circuit_price": None,
                      "slot_median_cum_vol": curve, "relvol_basis": basis, "store_sessions": store_days.get(s)})
    gate = [c for c in cands if c["lane"] in G.GATE_LANES]
    if len(gate) > G.MAX_CANDIDATES:
        for c in gate[G.MAX_CANDIDATES:]:
            rejected.append({"symbol": c["symbol"], "lane": c["lane"], "reason": f"over the {G.MAX_CANDIDATES}-name cap"})
        keep = {c["symbol"] for c in gate[:G.MAX_CANDIDATES]}
        cands = [c for c in cands if c["lane"] not in G.GATE_LANES or c["symbol"] in keep]

    top = sorted((r for r in poly["rows"] if r.get("turnover_20d_median_cr")), key=lambda r: (-r["turnover_20d_median_cr"], r["sym"]))
    breadth_set = [{"symbol": r["sym"], "prev_close": r["close"], "median_20d_turnover_cr": r["turnover_20d_median_cr"]}
                   for r in top[:G.BREADTH_TOP_N]]
    today = mkt.get("today") or {}
    b5 = today.get("breadth_change_5_sessions_pts")
    now = now or datetime.now(B.IST)
    out = {
        "schema": "intraday_shortlist_v1", "paper_only": True, "trade_date": str(trade_date), "evening_session": evening,
        "trade_date_rule": "next weekday after the evening session unless --trade-date is given (no holiday calendar here)",
        "generated_at_ist": now.isoformat(timespec="seconds"),
        "market_context": {"breadth_5d_surge_flag": None if b5 is None else b5 > G.BREADTH_5D_SURGE_PTS,
                           "breadth_change_5_sessions_pts": b5, "breadth_50d_pct": today.get("breadth_50d_pct"),
                           "market_session": today.get("date"), "nifty50_prev_close": None, "equal_weight_liquid_prev_close": None},
        "breadth_set_rule": f"the {G.BREADTH_TOP_N} liquid stocks with the highest 20-session median turnover tonight (poly_read.json), fixed for the day",
        "breadth_set": breadth_set,
        "candidates": cands, "not_admitted": rejected, "null_fields": NULL_FIELDS, "flags": flags,
        "sources": {"poly_read.json": evening, "in_play.json": inplay.get("meta", {}).get("session"),
                    "paper_portfolio_momentum.json": mom.get("_meta", {}).get("session"),
                    "cloud_market.json": mkt.get("_meta", {}).get("session"),
                    "liquid_age": (liquid_age or {}).get("session"), "bars_root": str(bars_root) if bars_root else None},
        "rebalance_day": bool(is_rebal),
        "thresholds_label": G.CHOSEN_NOT_TESTED,
    }
    out["frozen_md5"] = hashlib.md5(json.dumps({"trade_date": out["trade_date"], "candidates": cands, "breadth_set": breadth_set,
                                                "market_context": out["market_context"]}, sort_keys=True).encode()).hexdigest()
    return out


def write(shortlist: dict, path: Path = OUT, now: datetime = None) -> None:
    """Freeze rule: a shortlist for a trade date cannot be written or replaced at or after 09:15 IST on that date."""
    now = now or datetime.now(B.IST)
    td = date.fromisoformat(shortlist["trade_date"])
    if now >= datetime.fromtimestamp(B.epoch(td, B.OPEN_M), B.IST):
        raise RuntimeError(f"too late: the shortlist for {td} must be frozen before 09:15 IST")
    atomic_write_json(path, shortlist)


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--data-dir", default=str(DATA))
    ap.add_argument("--out", default=str(OUT))
    ap.add_argument("--trade-date")
    ap.add_argument("--liquid-age")
    ap.add_argument("--bars-root", default=str(B.DATA_ROOT))
    ap.add_argument("--rebalance", choices=("auto", "yes", "no"), default="auto")
    a = ap.parse_args(argv)
    la = load(Path(a.liquid_age)) if a.liquid_age else None
    reb = None if a.rebalance == "auto" else a.rebalance == "yes"
    sl = build(Path(a.data_dir), date.fromisoformat(a.trade_date) if a.trade_date else None, la, a.bars_root, reb)
    write(sl, Path(a.out))
    print(f"{a.out}: trade date {sl['trade_date']}, {len(sl['candidates'])} admitted, {len(sl['not_admitted'])} not admitted")
    return 0


if __name__ == "__main__":
    sys.exit(main())
