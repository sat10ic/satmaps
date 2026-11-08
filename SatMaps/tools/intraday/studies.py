"""Pre-registrable intraday studies for SatMaps (NSE cash, long-only).

Studies (catalogue section E, design/research/catalogue_intraday_microstructure.md):
  orb         I01  opening range breakout on stocks in play (top-N by first-5-minute RVOL)
  gap_go      I02  gap up with high RVOL: long on break of the first-5-minute high
  gap_fade    I02  long-only mirror: gap down with low RVOL, long when price closes back above prior close
  reclaim     I03/I04  VWAP loss then reclaim on above-average volume (anchor_index > 0 gives an AVWAP)
  final_hour  I07  14:30-14:45 accumulation tell: close above VWAP, rising, volume above the day's pace

Mechanics shared by all studies:
- Signals use completed bars only. Entry is the NEXT bar's open plus slippage.
- Stop and target: same-bar stop first. Gap-through fills at the open.
- Time exit at the first bar starting at or after 15:10 (MIS square-off on Dhan).
- Costs: intraday stack per catalogue section 1.3 (STT 0.025% sell, stamp 0.003% buy, transaction
  0.00307% each side, SEBI Rs 10 per crore, brokerage lower of 0.03% or Rs 20 per order, GST 18%).
- Control: for every trade, random entries 10:00-14:00 on the same symbol-day with the same stop
  distance in %, same target R and the time exit (no VWAP exit).
- Verdicts: PROFITABLE AFTER COSTS needs the lower bound of mean net R > 0 AND of the lift over
  control > 0. LIFT ONLY needs only the lift lower bound > 0. Otherwise NO EDGE SEEN.
  Bounds are one-sided bootstrap at alpha / n_variants (Assumption: Bonferroni across the grid).

Usage:
  python tools/intraday/studies.py --init-prereg design/data/intraday/prereg/I01_orb.json
  python tools/intraday/studies.py --prereg design/data/intraday/prereg/I01_orb.json
A spec is identified by its sha256. Each run writes results and appends one line to trials.jsonl.
"""
from __future__ import annotations

import argparse
import csv
import hashlib
import itertools
import json
import random
import statistics
import sys
from collections import Counter
from dataclasses import asdict, dataclass
from datetime import date, datetime
from pathlib import Path

_HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(_HERE.parent))
from intraday import bars as B  # noqa: E402

STUDIES = ("orb", "gap_go", "gap_fade", "reclaim", "final_hour")
VERDICTS = ("PROFITABLE AFTER COSTS", "LIFT ONLY", "NO EDGE SEEN")
MINUTE_BAR_STUDIES = ("orb", "gap_go", "gap_fade", "final_hour")
INDEX_NAMES = {"NIFTY", "MIDCAP"}
REGIME_CUTS = (date(2026, 8, 3), date(2026, 9, 7))
CTRL_LO_M = B.hm("10:00")
CTRL_HI_M = B.hm("14:00")
RECLAIM_AFTER_M = B.hm("09:30")
FINAL_SIGNAL_M = B.hm("14:45")
LAST15_START_M = B.hm("15:15")

COST = {"stt_sell": 0.00025, "stamp_buy": 0.00003, "txn": 0.0000307, "sebi": 10 / 1e7, "gst": 0.18}
DEFAULTS = {
    "tf": "5m", "since": "2021-01-01", "until": None,
    "notional": 100000.0, "slip_bps": 5.0, "brokerage_pct": 0.0003, "brokerage_cap": 20.0,
    "alpha": 0.05, "min_trades": 100, "bootstrap": 1000, "n_draws": 20, "seed": 7,
}
GRID_DEFAULTS = {
    "orb": {"or_minutes": [5, 15, 30, 60], "target_r": [2.0], "topn": [10], "or_min_bps": [20.0]},
    "gap_go": {"gap_bps": [100.0], "topn": [10], "target_r": [2.0]},
    "gap_fade": {"gap_bps": [100.0], "target_r": [2.0]},
    "reclaim": {"target_r": [2.0], "anchor_index": [0], "min_time_m": [B.hm("10:00")]},
    "final_hour": {"target_r": [2.0], "vol_ratio": [1.0]},
}
CAVEATS = [
    "Long-only cash. Short studies are excluded by the house rule.",
    "Fills: next bar open plus slip_bps; first-5-min entries and last-15-min exits add half the bar range (catalogue section 2.4).",
    "Brokerage: lower of 0.03% or Rs 20 per order (Zerodha reference). Dhan's own schedule is Unverified.",
    "F&O names are continuous only to 15:15 from 2026-08-03. Dhan candles after 15:15 are Unverified and are dropped.",
    "Control uses time and target exits only (no VWAP exit). It is a matched random-entry baseline, not a full alternative strategy.",
    "Dhan minute timestamps are assumed to be true epoch seconds, as in web/tools/barfi_15m.py. Check the first bar of a live day reads 09:15 IST.",
]


@dataclass
class Trade:
    study: str
    variant: str
    symbol: str
    day: str
    entry_ts: int
    entry_px: float
    exit_ts: int
    exit_px: float
    reason: str
    target_r: float
    risk_ps: float
    qty: int
    gross: float
    cost: float
    net: float
    gross_r: float
    net_r: float
    bars_held: int


# ---- costs and fills -----------------------------------------------------

def intraday_cost(buy_px: float, sell_px: float, qty: int, brokerage_pct: float, brokerage_cap: float) -> float:
    buy_v, sell_v = buy_px * qty, sell_px * qty
    brokerage = min(brokerage_pct * buy_v, brokerage_cap) + min(brokerage_pct * sell_v, brokerage_cap)
    txn = (buy_v + sell_v) * COST["txn"]
    sebi = (buy_v + sell_v) * COST["sebi"]
    stt = sell_v * COST["stt_sell"]
    stamp = buy_v * COST["stamp_buy"]
    gst = COST["gst"] * (brokerage + txn + sebi)
    return stt + stamp + txn + sebi + brokerage + gst


def slip_frac(bar: B.Bar, kind: str, slip_bps: float) -> float:
    frac = slip_bps / 1e4
    if (kind == "entry" and bar.minute < B.FIRST5_END_M) or (kind == "exit" and bar.minute >= LAST15_START_M):
        if bar.open > 0:
            frac += 0.5 * (bar.high - bar.low) / bar.open
    return frac


def walk_long(day_bars, entry_i, stop, target, slip_bps, vwap=None):
    """Walk bars from entry_i. Returns (exit_index, exit_price, reason). Stop is checked before target on the same bar."""
    for i in range(entry_i, len(day_bars)):
        b = day_bars[i]
        if b.minute >= B.MIS_EXIT_M:
            return i, b.open * (1 - slip_frac(b, "exit", slip_bps)), "TIME"
        if vwap is not None and i > entry_i and vwap[i - 1] is not None and day_bars[i - 1].close < vwap[i - 1]:
            return i, b.open * (1 - slip_frac(b, "exit", slip_bps)), "VWAP_LOSS"
        if b.low <= stop:
            return i, min(stop, b.open) * (1 - slip_frac(b, "exit", slip_bps)), "STOP"
        if b.high >= target:
            return i, max(target, b.open) * (1 - slip_frac(b, "exit", slip_bps)), "TARGET"
    last = day_bars[-1]
    return len(day_bars) - 1, last.close * (1 - slip_frac(last, "exit", slip_bps)), "EOD"


def make_trade(study, variant, symbol, day_bars, entry_i, stop, p, vwap=None):
    """Long trade with entry at day_bars[entry_i].open plus slippage. Returns None when the setup is not tradeable."""
    eb = day_bars[entry_i]
    if eb.minute >= B.MIS_EXIT_M or eb.open <= 0 or stop is None:
        return None
    entry_px = eb.open * (1 + slip_frac(eb, "entry", p["slip_bps"]))
    risk = entry_px - stop
    if risk <= 0:
        return None
    target = entry_px + p["target_r"] * risk
    qty = int(p["notional"] // eb.open)
    if qty < 1:
        return None
    xi, xpx, reason = walk_long(day_bars, entry_i, stop, target, p["slip_bps"], vwap)
    cost = intraday_cost(entry_px, xpx, qty, p["brokerage_pct"], p["brokerage_cap"])
    gross = qty * (xpx - entry_px)
    net = gross - cost
    risk_total = qty * risk
    return Trade(study=study, variant=variant, symbol=symbol, day=eb.day.isoformat(), entry_ts=eb.ts,
                 entry_px=round(entry_px, 4), exit_ts=day_bars[xi].ts, exit_px=round(xpx, 4), reason=reason,
                 target_r=p["target_r"], risk_ps=round(risk, 4), qty=qty, gross=gross, cost=cost, net=net,
                 gross_r=gross / risk_total, net_r=net / risk_total, bars_held=xi - entry_i)


# ---- universe and ranking -----------------------------------------------

def build_universe(tf: str, since: date, until: date, root):
    """{symbol: {day: continuous session bars}} for stock folders under root/tf. Indices excluded."""
    base = Path(root) / tf
    uni = {}
    if not base.exists():
        return uni
    for sym_dir in sorted(base.iterdir()):
        if not sym_dir.is_dir():
            continue
        sym = sym_dir.name.upper()
        if sym in INDEX_NAMES:
            continue
        days = {}
        for day, dbars in B.by_day(B.session_bars(B.load(tf, sym, since, until, root))).items():
            cont = B.continuous(sym, dbars)
            if cont:
                days[day] = cont
        if days:
            uni[sym] = days
    return uni


def first5_volume(day_bars) -> float:
    return sum(b.volume for b in day_bars if b.minute < B.FIRST5_END_M)


def rvol_by_day(uni, lookback: int = 20):
    """{day: {symbol: first-5-minute volume / mean of the prior `lookback` sessions}}."""
    table = {}
    for sym, days in uni.items():
        dl = sorted(days)
        vols = {d: first5_volume(days[d]) for d in dl}
        for k, d in enumerate(dl):
            prior = dl[max(0, k - lookback):k]
            if len(prior) < 5:
                continue
            base = statistics.fmean(vols[x] for x in prior)
            if base > 0:
                table.setdefault(d, {})[sym] = vols[d] / base
    return table


def _cutoffs(rmap: dict, topn: int):
    vals = sorted(rmap.values(), reverse=True)
    top_cut = vals[topn - 1] if len(vals) >= topn else float("-inf")
    return top_cut, statistics.median(vals)


def _volume_above_mean(day_bars, j: int, n: int) -> bool:
    prior = [b.volume for b in day_bars[max(0, j - n):j]]
    return bool(prior) and day_bars[j].volume > statistics.fmean(prior)


# ---- studies -------------------------------------------------------------

def study_orb(uni, rv, variant, p):
    out = []
    for day in sorted(rv):
        ranked = sorted(rv[day].items(), key=lambda kv: -kv[1])[:p["topn"]]
        for sym, _ in ranked:
            bl = uni[sym].get(day)
            if not bl:
                continue
            orr = B.opening_range(bl, p["or_minutes"])
            if not orr:
                continue
            hi, lo = orr
            mid = (hi + lo) / 2
            if mid <= 0 or (hi - lo) / mid * 1e4 < p["or_min_bps"]:
                continue
            or_end = B.OPEN_M + p["or_minutes"]
            sig = next((i for i, b in enumerate(bl) if b.minute >= or_end and b.close > hi), None)
            if sig is None or sig + 1 >= len(bl):
                continue
            t = make_trade("orb", variant, sym, bl, sig + 1, lo, p)
            if t:
                out.append(t)
    return out


def study_gap(uni, rv, arm, variant, p):
    out = []
    for sym, days in uni.items():
        dl = sorted(days)
        for k in range(1, len(dl)):
            d, prev = dl[k], dl[k - 1]
            rmap = rv.get(d)
            if not rmap or sym not in rmap:
                continue
            top_cut, med = _cutoffs(rmap, p["topn"])
            bl = days[d]
            pc = days[prev][-1].close
            if pc <= 0 or bl[0].minute != B.OPEN_M:
                continue
            gap = (bl[0].open - pc) / pc * 1e4
            f5 = [b for b in bl if b.minute < B.FIRST5_END_M]
            if not f5:
                continue
            if arm == "gap_go":
                if gap < p["gap_bps"] or rmap[sym] < top_cut:
                    continue
                hi5 = max(b.high for b in f5)
                sig = next((i for i, b in enumerate(bl) if b.minute >= B.FIRST5_END_M and b.close > hi5), None)
                stop = min(b.low for b in f5)
            else:
                if gap > -p["gap_bps"] or rmap[sym] > med:
                    continue
                sig = next((i for i, b in enumerate(bl) if b.minute >= B.FIRST5_END_M and b.close > pc), None)
                stop = min(b.low for b in bl[:sig + 1]) if sig is not None else None
            if sig is None or sig + 1 >= len(bl):
                continue
            t = make_trade(arm, variant, sym, bl, sig + 1, stop, p)
            if t:
                out.append(t)
    return out


def study_reclaim(uni, variant, p):
    out = []
    for sym, days in uni.items():
        for d in sorted(days):
            bl = days[d]
            vw = B.vwap_series(bl, p["anchor_index"])
            lost, pull, trade = False, None, None
            for j in range(1, len(bl) - 1):
                b, v = bl[j], vw[j]
                if v is None:
                    continue
                if not lost:
                    if b.close < v and b.minute >= RECLAIM_AFTER_M:
                        lost, pull = True, b.low
                    continue
                pull = min(pull, b.low)
                if b.close > v and b.minute >= p["min_time_m"] and _volume_above_mean(bl, j, 20):
                    trade = make_trade("reclaim", variant, sym, bl, j + 1, pull, p, vwap=vw)
                    break
            if trade:
                out.append(trade)
    return out


def study_final_hour(uni, variant, p):
    out = []
    for sym, days in uni.items():
        for d in sorted(days):
            bl = days[d]
            sig = next((i for i, b in enumerate(bl) if b.minute == FINAL_SIGNAL_M), None)
            if sig is None or sig + 1 >= len(bl):
                continue
            win = [b for b in bl[:sig + 1] if b.minute >= B.FINAL_HOUR_M]
            pre = [b for b in bl if b.minute < B.FINAL_HOUR_M]
            if not win or not pre:
                continue
            v = B.vwap_series(bl)[sig]
            if v is None or not (bl[sig].close > v and bl[sig].close > win[0].open):
                continue
            base = statistics.fmean(b.volume for b in pre)
            if base <= 0 or statistics.fmean(b.volume for b in win) / base < p["vol_ratio"]:
                continue
            t = make_trade("final_hour", variant, sym, bl, sig + 1, min(b.low for b in win), p)
            if t:
                out.append(t)
    return out


# ---- controls and statistics ---------------------------------------------

def control_means(trades, uni, rng, p):
    """Per trade: mean net R of n_draws random entries (10:00-14:00) with the same stop % and target R."""
    means = []
    for t in trades:
        bl = uni[t.symbol][date.fromisoformat(t.day)]
        cands = [j for j in range(1, len(bl)) if CTRL_LO_M <= bl[j].minute < CTRL_HI_M]
        if not cands:
            means.append(None)
            continue
        risk_pct = t.risk_ps / t.entry_px
        vals = []
        for _ in range(p["n_draws"]):
            j = rng.choice(cands)
            ep = bl[j].open * (1 + slip_frac(bl[j], "entry", p["slip_bps"]))
            c = make_trade("control", t.variant, t.symbol, bl, j, ep * (1 - risk_pct), p)
            if c:
                vals.append(c.net_r)
        means.append(statistics.fmean(vals) if vals else None)
    return means


def boot_lower(xs, q: float, n_boot: int, rng) -> float:
    """One-sided bootstrap lower bound of the mean at quantile q."""
    n = len(xs)
    if n == 0:
        return float("nan")
    means = []
    for _ in range(n_boot):
        s = 0.0
        for _ in range(n):
            s += xs[rng.randrange(n)]
        means.append(s / n)
    means.sort()
    return means[min(n_boot - 1, max(0, int(q * n_boot)))]


def regime_of(day: date) -> str:
    if day < REGIME_CUTS[0]:
        return "pre_2026-08-03"
    if day < REGIME_CUTS[1]:
        return "cas_2026-08-03_to_2026-09-06"
    return "post_2026-09-07"


def stats_block(trades, controls, q: float, rng, p, years: float) -> dict:
    n = len(trades)
    if n == 0:
        return {"n": 0, "verdict": "NO EDGE SEEN", "reason": "no trades"}
    nets = [t.net_r for t in trades]
    mean_net = statistics.fmean(nets)
    net_lo = boot_lower(nets, q, p["bootstrap"], rng)
    diffs = [t.net_r - c for t, c in zip(trades, controls) if c is not None]
    lift = statistics.fmean(diffs) if diffs else float("nan")
    lift_lo = boot_lower(diffs, q, p["bootstrap"], rng) if diffs else float("nan")
    gross_abs = sum(abs(t.gross) for t in trades)
    cost = sum(t.cost for t in trades)
    if n < p["min_trades"]:
        verdict, reason = "NO EDGE SEEN", f"underpowered: n={n} < min_trades={p['min_trades']}"
    elif net_lo > 0 and lift_lo > 0:
        verdict, reason = "PROFITABLE AFTER COSTS", "net R and lift over control both lower-bounded above 0"
    elif lift_lo > 0:
        verdict, reason = "LIFT ONLY", "beats matched random entries, but net R lower bound is not above 0"
    else:
        verdict, reason = "NO EDGE SEEN", "neither net R nor lift over control has a lower bound above 0"
    by_regime = {}
    for label in ("pre_2026-08-03", "cas_2026-08-03_to_2026-09-06", "post_2026-09-07"):
        rr = [t.net_r for t in trades if regime_of(date.fromisoformat(t.day)) == label]
        by_regime[label] = {"n": len(rr), "mean_net_r": round(statistics.fmean(rr), 4) if rr else None}
    return {
        "n": n, "mean_net_r": round(mean_net, 4), "net_r_lower": round(net_lo, 4),
        "lift_vs_control": round(lift, 4) if diffs else None, "lift_lower": round(lift_lo, 4) if diffs else None,
        "hit_rate": round(sum(1 for x in nets if x > 0) / n, 4),
        "trades_per_year": round(n / years, 2) if years > 0 else None,
        "cost_to_gross": round(cost / gross_abs, 4) if gross_abs else None,
        "exit_reasons": dict(Counter(t.reason for t in trades)),
        "by_regime": by_regime, "verdict": verdict, "reason": reason,
    }


# ---- spec and run --------------------------------------------------------

def canonical_hash(spec: dict) -> str:
    return hashlib.sha256(json.dumps(spec, sort_keys=True, separators=(",", ":")).encode("utf-8")).hexdigest()


def load_spec(path: Path) -> dict:
    spec = json.loads(Path(path).read_text(encoding="utf-8"))
    if not str(spec.get("name", "")).strip():
        raise SystemExit("spec needs a name")
    if not str(spec.get("registered", "")).strip():
        raise SystemExit("spec needs a 'registered' date: freeze the spec before running it")
    hyp = str(spec.get("hypothesis", "")).strip()
    if not hyp or hyp.startswith("EDIT"):
        raise SystemExit("spec needs a real hypothesis (replace the EDIT placeholder) before it can run")
    grid = spec.get("grid") or {}
    unknown = set(grid) - set(STUDIES)
    if unknown:
        raise SystemExit(f"unknown studies in grid: {sorted(unknown)}")
    tf = spec.get("tf", DEFAULTS["tf"])
    if tf not in ("1m", "5m", "15m"):
        raise SystemExit(f"tf must be 1m, 5m or 15m, got {tf}")
    if tf == "15m" and set(grid) & set(MINUTE_BAR_STUDIES):
        raise SystemExit("orb, gap and final_hour need 1m or 5m bars")
    return spec


def expand_grid(grid: dict):
    out = []
    for study in STUDIES:
        if study not in grid:
            continue
        g = {**GRID_DEFAULTS[study], **grid[study]}
        keys = sorted(g)
        for combo in itertools.product(*(g[k] for k in keys)):
            out.append((study, dict(zip(keys, combo))))
    if not out:
        raise SystemExit("grid expands to zero variants")
    return out


def run(spec_path: Path, data_root=B.DATA_ROOT) -> dict:
    spec = load_spec(spec_path)
    digest = canonical_hash(spec)
    p = {**DEFAULTS, **{k: v for k, v in spec.items() if k in DEFAULTS}}
    until = date.fromisoformat(p["until"]) if p["until"] else datetime.now(B.IST).date()
    since = date.fromisoformat(p["since"])
    uni = build_universe(p["tf"], since, until, data_root)
    rv = rvol_by_day(uni)
    variants = expand_grid(spec["grid"])
    q = p["alpha"] / len(variants)
    rng = random.Random(p["seed"])
    years = max((until - since).days / 365.25, 1 / 365.25)
    results, trade_rows = {}, []
    for study, params in variants:
        vid = f"{study}|{json.dumps(params, sort_keys=True)}"
        full = {**p, **params}
        if study == "orb":
            trades = study_orb(uni, rv, vid, full)
        elif study in ("gap_go", "gap_fade"):
            trades = study_gap(uni, rv, study, vid, full)
        elif study == "reclaim":
            trades = study_reclaim(uni, vid, full)
        else:
            trades = study_final_hour(uni, vid, full)
        controls = control_means(trades, uni, rng, full) if trades else []
        results[vid] = {"study": study, "params": params, **stats_block(trades, controls, q, rng, full, years)}
        trade_rows.extend(asdict(t) for t in trades)
    out_dir = Path(data_root) / "results"
    out_dir.mkdir(parents=True, exist_ok=True)
    stem = f"{spec['name']}_{digest[:8]}"
    payload = {
        "name": spec["name"], "spec_sha256": digest, "spec_path": str(spec_path), "registered": spec["registered"],
        "run_at": datetime.now(B.IST).isoformat(timespec="seconds"), "tf": p["tf"],
        "window": [since.isoformat(), until.isoformat()], "stocks": len(uni), "n_variants": len(variants),
        "alpha": p["alpha"], "alpha_per_variant": q, "results": results, "caveats": CAVEATS,
    }
    (out_dir / f"{stem}.json").write_text(json.dumps(payload, indent=1, sort_keys=True), encoding="utf-8")
    if trade_rows:
        with open(out_dir / f"{stem}_trades.csv", "w", newline="", encoding="utf-8") as fh:
            writer = csv.DictWriter(fh, fieldnames=list(trade_rows[0].keys()))
            writer.writeheader()
            writer.writerows(trade_rows)
    with open(Path(data_root) / "trials.jsonl", "a", encoding="utf-8") as fh:
        fh.write(json.dumps({"at": payload["run_at"], "name": spec["name"], "spec_sha256": digest,
                             "n_variants": len(variants), "verdicts": {k: v["verdict"] for k, v in results.items()}},
                            sort_keys=True) + "\n")
    payload["_written"] = str(out_dir / f"{stem}.json")
    return payload


def expand_template(name: str) -> dict:
    return {
        "name": name, "registered": datetime.now(B.IST).date().isoformat(),
        "hypothesis": "EDIT: one sentence stating the edge and the direction (long-only).",
        "tf": "5m", "since": "2021-01-01", "until": None,
        "grid": {k: {kk: list(vv) for kk, vv in v.items()} for k, v in GRID_DEFAULTS.items()},
        "notional": 100000.0, "slip_bps": 5.0, "brokerage_pct": 0.0003, "brokerage_cap": 20.0,
        "alpha": 0.05, "min_trades": 100, "bootstrap": 1000, "n_draws": 20, "seed": 7,
    }


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description="Pre-registered intraday studies (SatMaps).")
    ap.add_argument("--prereg", help="frozen spec JSON to run")
    ap.add_argument("--init-prereg", help="write a template spec here (refuses to overwrite)")
    ap.add_argument("--data-root", default=str(B.DATA_ROOT))
    args = ap.parse_args(argv)
    if args.init_prereg:
        path = Path(args.init_prereg)
        if path.exists():
            print(f"refusing to overwrite {path}")
            return 2
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(json.dumps(expand_template(path.stem), indent=1), encoding="utf-8")
        print(f"template written: {path}. Edit the hypothesis and grid, then run with --prereg.")
        return 0
    if not args.prereg:
        ap.error("give --prereg SPEC or --init-prereg PATH")
    res = run(Path(args.prereg), Path(args.data_root))
    print(f"{res['name']} sha256 {res['spec_sha256'][:12]}  window {res['window'][0]}..{res['window'][1]}  "
          f"stocks {res['stocks']}  variants {res['n_variants']}  alpha/variant {res['alpha_per_variant']:.4f}")
    for vid, r in res["results"].items():
        print(f"  {vid[:70]:70s} n={r['n']:<6} meanR={r.get('mean_net_r')} lift={r.get('lift_vs_control')} -> {r['verdict']}")
    print(f"written {res['_written']}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
