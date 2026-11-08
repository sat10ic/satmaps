# tools/v09_accum_eval.py - V09: activity and distribution evidence evaluation.
#
#   py tools/v09_accum_eval.py            # live cohort evaluation over the desk roster
#   py tools/v09_accum_eval.py --fixtures # numeric fixtures; exit 1 on any failure
#
# Formula (V09 acceptance 1). Windows in sessions. Prices INR. Reactor / net pressure
# in the v1 pipeline's activity units; flatness is a fractional percent of price.
#   reactor       activity_score(volume, num_trades, delivery_pct, prior 20 sessions of
#                 the same three inputs) - the v1 pipeline's own function, imported
#                 unmodified from unidesk/momentum/features/activity.py.
#   direction     ACCUM if close > session VWAP else DIST; None when VWAP missing.
#                 A session-level proxy, never institutional identity or intent.
#   streak_5d     count of the last 5 sessions whose own reactor >= 5.0. A session with
#                 missing delivery or VWAP, or an unscorable reactor, ends the walk
#                 (streaks must be consecutive; gaps do not count and do not resume).
#   divergence    reactor(t) >= 5.0 AND |close(t)/close(t-4) - 1| <= 1% (FLAT_PCT):
#                 flat price under elevated participation. The threshold is
#                 percent-of-price, not ATR-relative; ATR normalization is queued for
#                 the V10 base-structure work.
#   net_pressure  sum over the last 5 sessions of sign(close - vwap) * reactor(session).
#                 Sessions missing delivery / VWAP / close are skipped; fewer than 3
#                 valid sessions in the window -> None (missing-delivery behavior).
#   warmup        fewer than 25 sessions of history -> available: false.
#
# Labels are always activity/pressure PROXIES: never institutional identity, never
# buying intent (V09 acceptance 3).
import json
import os
import sys
from pathlib import Path

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, ROOT)
sys.path.insert(0, os.path.join(ROOT, ".."))

from unidesk.momentum.features.activity import activity_score  # noqa: E402
from build_theme_matrix import load_canonical_data  # noqa: E402

ATTR = "attr-satmaps-v09-fixtures-20260920-133"
OUT = Path(ROOT) / "design" / "data" / "v09_accum_evaluation.json"

FLAT_PCT = 0.01
HOT = 5.0
STREAK_WINDOW = 5
PRESSURE_WINDOW = 5
PRIOR_WINDOW = 20
MIN_HISTORY = 25


def _reactor(vol, trades, deliv, prior_vols, prior_trades, prior_delivs):
    try:
        a = activity_score(
            volume=float(vol), num_trades=float(trades), delivery_pct=float(deliv),
            prior_volumes=prior_vols, prior_num_trades=prior_trades,
            prior_delivery_pcts=[d for d in prior_delivs if d is not None],
        )
    except Exception:
        return None
    if a is None:
        return None
    s = a.get("activity_score")
    return None if s is None else float(s)


def _at(seq, j, default=None):
    if 0 <= j < len(seq) and seq[j] is not None:
        return seq[j]
    return default


def evaluate_symbol(sym, s):
    """One evidence record per symbol. Pure over `s`; shared by live run and fixtures."""
    if not s or len(s["dates"]) < MIN_HISTORY:
        return {"symbol": sym, "available": False, "note": "insufficient history"}
    i = len(s["dates"]) - 1
    vols = [v if v else 0 for v in s["volumes"]]
    trds = [t if t else 0 for t in s["trades"]]
    delivs = s["delivs"]

    def prior(j):
        lo = max(0, j - PRIOR_WINDOW)
        return vols[lo:j], trds[lo:j], delivs[lo:j]

    deliv = _at(delivs, i)
    if deliv is None:
        return {"symbol": sym, "available": False,
                "note": "delivery_pct unavailable for this session"}
    r = _reactor(vols[i], trds[i], deliv, *prior(i))
    if r is None:
        return {"symbol": sym, "available": False,
                "note": "activity_score returned None (missing inputs)"}

    close = _at(s["closes"], i)
    vwap = _at(s["avgvwap"], i)
    direction = ("ACCUM" if close > vwap else "DIST") if (vwap and close) else None

    streak = 0
    for back in range(STREAK_WINDOW):
        j = i - back
        if j < 0:
            break
        dj, vj = _at(delivs, j), _at(s["avgvwap"], j)
        if dj is None or vj is None:
            break
        rj = _reactor(vols[j], trds[j], dj, *prior(j))
        if rj is None:
            break
        if rj >= HOT:
            streak += 1
        else:
            break  # streaks must be consecutive, not "hot days among the last 5"
    chg5 = abs(close / s["closes"][i - 4] - 1.0) if i >= 4 and s["closes"][i - 4] else None
    divergence = (r >= HOT) and chg5 is not None and chg5 <= FLAT_PCT

    terms, valid = 0.0, 0
    for back in range(PRESSURE_WINDOW):
        j = i - back
        if j < 0:
            break
        dj, vj, cj = _at(delivs, j), _at(s["avgvwap"], j), _at(s["closes"], j)
        if dj is None or vj is None or cj is None:
            continue
        rj = _reactor(vols[j], trds[j], dj, *prior(j))
        if rj is None:
            continue
        terms += (1.0 if cj > vj else -1.0) * rj
        valid += 1
    net_pressure = round(terms, 2) if valid >= 3 else None

    return {
        "symbol": sym,
        "activity_score": round(r, 2),
        "direction": direction,
        "streak_5d": streak,
        "divergence": bool(divergence),
        "net_pressure": net_pressure,
        "flat_5d_pct": round(chg5, 5) if chg5 is not None else None,
        "available": True,
    }


# ---------------------------------------------------------------- fixtures ----
def _series(closes, vwap_off, delivs, vols, trades):
    n = len(closes)
    return {
        "dates": [f"2026-{8 + k // 21:02d}-{1 + k % 21:02d}" for k in range(n)],
        "closes": closes,
        "avgvwap": [c * (1 + vwap_off[k]) for k, c in enumerate(closes)],
        "delivs": delivs, "volumes": vols, "trades": trades,
    }


BASE = dict(vol=100_000.0, trd=1_000.0, dv=40.0)


def _mk(n, closes, vwap_off, last=None, gap_last=False):
    delivs = [BASE["dv"]] * n
    vols = [BASE["vol"]] * n
    trds = [BASE["trd"]] * n
    if last:
        delivs[-1], vols[-1], trds[-1] = last["dv"], last["vol"], last["trd"]
    if gap_last:
        delivs[-1] = None
    return _series(closes, vwap_off, delivs, vols, trds)


# measured response of the v1 function (log-compressed): 100x vol + 80% delivery
# scores 5.11, 300x + 90% scores 5.58, baseline tape 3.15 (the known neutral)
SPIKE = dict(vol=30_000_000.0, trd=300_000.0, dv=90.0)


def run_fixtures():
    n = 30
    flat = [100.2, 100.0, 100.1, 99.95] + [100.0] * (n - 4)
    f1 = _mk(n, flat, [-0.001] * n, last=SPIKE)  # close 100.0 > vwap 99.9 -> ACCUM
    drift = [95.0 * (1.004 ** k) for k in range(n)]
    f2 = _mk(n, drift, [-0.002] * n, last=SPIKE)  # one-day spike after a quiet drift
    down = [100.0 * (0.999 ** k) for k in range(n)]
    f3 = _mk(n, down, [0.002] * n, last=SPIKE)  # close below vwap throughout -> DIST
    f4 = _mk(n, flat, [-0.001] * n, last=SPIKE, gap_last=True)  # missing delivery today

    cases = [
        ("F1 flat-price elevated activity -> divergence", f1,
         lambda r: r.get("available") and r["activity_score"] >= HOT
         and r["divergence"] is True and r["streak_5d"] >= 1 and r["direction"] == "ACCUM"),
        ("F2 one-day spike -> streak 1, no divergence", f2,
         lambda r: r.get("available") and r["streak_5d"] == 1 and r["divergence"] is False),
        ("F3 down-direction distribution -> DIST, negative pressure", f3,
         lambda r: r.get("available") and r["direction"] == "DIST"
         and r["net_pressure"] is not None and r["net_pressure"] < 0),
        ("F4 missing delivery -> unavailable with note", f4,
         lambda r: r.get("available") is False and "delivery" in (r.get("note") or "")),
    ]
    fails = 0
    for name, series, ok in cases:
        r = evaluate_symbol("FIXTURE", series)
        passed = bool(ok(r))
        fails += 0 if passed else 1
        print(f"  {'PASS' if passed else 'FAIL'}  {name}  measured={r}")
    print(f"FIXTURES {'PASS' if fails == 0 else 'FAIL'} ({len(cases) - fails}/{len(cases)})")
    return 1 if fails else 0


# ------------------------------------------------------------------- live ----
def main():
    if "--fixtures" in sys.argv:
        return run_fixtures()

    dates, by_sym = load_canonical_data(253)
    raw = (Path(ROOT) / "design" / "prototype" / "rts_data.js").read_text(encoding="utf-8")
    js = raw[raw.index("window.RTS = ") + len("window.RTS = "):].rstrip().rstrip(";")
    D = json.loads(js)
    cohort = [u["symbol"] for u in D["units"]]

    results = [evaluate_symbol(sym, by_sym.get(sym)) for sym in cohort]
    scored = [r for r in results if r.get("available")]
    hot = [r for r in scored if (r.get("activity_score") or 0) >= HOT]
    div = [r for r in scored if r.get("divergence")]
    dist = [r for r in scored if r.get("direction") == "DIST"]
    strongest_dist = max(dist, key=lambda r: r.get("activity_score") or 0) if dist else None
    out = {
        "attribution_id": ATTR,
        "cohort": len(cohort),
        "scored": len(scored),
        "hot_5plus": len(hot),
        "divergent": len(div),
        "note": "activity/pressure proxy only: participation footprint, never "
                "institutional identity or buying intent",
        "strongest_distribution": strongest_dist,
        "features": sorted(results, key=lambda x: x.get("activity_score") or 0, reverse=True),
    }
    OUT.write_text(json.dumps(out, indent=1, ensure_ascii=False, default=str) + "\n", encoding="utf-8")

    print(ATTR)
    print(f"  cohort {out['cohort']} | scored {out['scored']} | hot(>=5) {out['hot_5plus']}"
          f" | divergent {out['divergent']}")
    if strongest_dist:
        print(f"  strongest DIST: {strongest_dist['symbol']} score={strongest_dist['activity_score']}"
              f" net_pressure={strongest_dist['net_pressure']}")
    for r in scored[:8]:
        print(f"  {r['symbol']:<14} score={r['activity_score']} dir={r['direction']}"
              f" streak={r['streak_5d']} div={r['divergence']} np={r['net_pressure']}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
