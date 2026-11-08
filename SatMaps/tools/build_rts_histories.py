# tools/build_rts_histories.py - Generate exact RMV and Activity/Pressure histories for the RTS cohort.
# Attribution-ID: attr-satmaps-v18-histories-20260920-147
import json
import os
import sys
from pathlib import Path

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, ROOT)
sys.path.insert(0, os.path.join(ROOT, ".."))

from build_theme_matrix import load_canonical_data, compute_rmv
from unidesk.momentum.features.activity import activity_score

HOT = 5.0
STREAK_WINDOW = 5
PRESSURE_WINDOW = 5
PRIOR_WINDOW = 20
MIN_HISTORY = 25
FLAT_PCT = 0.01

COHORT = [
    "MENONBE", "SSWL", "VELJAN", "SANSERA", "SHARDUL", "SHAREINDIA",
    "ALMONDZ", "GCSL", "UNIVASTU", "WELENT", "SETUINFRA", "IL&FSENGG",
    "TBZ", "BLUESTONE", "DPABHUSHAN", "UNIVPHOTO", "VIJIFIN", "TFCILTD",
    "PAISALO", "TAMBOLIIN", "CALSOFT", "SUBEXLTD", "3IINFOLTD", "63MOONS",
    "KABRAEXTRU", "SETL", "MACPOWER", "CYIENTDLM", "INDSWFTLAB",
    "MOREPENLAB", "BAFNAPH", "VALIANTLAB"
]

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

def main():
    all_dates, series_data = load_canonical_data(253)
    out = {
        "attribution_id": "attr-satmaps-v18-histories-20260920-147",
        "asof": "2026-09-18",
        "symbols": len(COHORT),
        "histories": {}
    }

    for sym in COHORT:
        s = series_data.get(sym)
        if not s:
            continue
        n_dates = len(s["dates"])
        vols = [v if v else 0 for v in s["volumes"]]
        trds = [t if t else 0 for t in s["trades"]]
        delivs = s["delivs"]
        closes = s["closes"]
        highs = s["highs"]
        lows = s["lows"]
        vwaps = s["avgvwap"]

        def prior(j):
            lo = max(0, j - PRIOR_WINDOW)
            return vols[lo:j], trds[lo:j], delivs[lo:j]

        # We will extract history for all sessions up to 33 most recent dates
        # but focused on the latest 20 trading sessions
        start_idx = max(0, n_dates - 20)
        sym_history = {
            "symbol": sym,
            "rmv_series": [],
            "activity_series": [],
            "summary": {}
        }

        # Precompute reactors and RMVs
        reactors = []
        for i in range(n_dates):
            deliv_i = _at(delivs, i)
            if deliv_i is None or vols[i] is None or trds[i] is None:
                reactors.append(None)
            else:
                reactors.append(_reactor(vols[i], trds[i], deliv_i, *prior(i)))

        for i in range(start_idx, n_dates):
            d_str = str(s["dates"][i])
            
            # RMV calculation
            rmv_val, is_tight = compute_rmv(highs[:i + 1], lows[:i + 1], closes[:i + 1], period=5)
            rmv_gap = None
            if rmv_val is None:
                rmv_gap = "warmup (< 15 sessions)"
            
            sym_history["rmv_series"].append({
                "date": d_str,
                "value": rmv_val,
                "is_tight": bool(is_tight),
                "is_ultra": bool(rmv_val is not None and rmv_val <= 10.0),
                "gap": rmv_gap
            })

            # Activity & Net Pressure calculation
            r_i = reactors[i]
            act_gap = None
            if i < MIN_HISTORY:
                act_gap = "warmup (< 25 sessions)"
            elif _at(delivs, i) is None:
                act_gap = "delivery_pct unavailable"
            elif r_i is None:
                act_gap = "activity unscorable"

            close_i = _at(closes, i)
            vwap_i = _at(vwaps, i)
            direction = None
            if vwap_i is not None and close_i is not None:
                direction = "ACCUM" if close_i > vwap_i else "DIST"

            # Net pressure over last 5 sessions
            terms, valid = 0.0, 0
            for back in range(PRESSURE_WINDOW):
                j = i - back
                if j < 0:
                    break
                dj, vj, cj = _at(delivs, j), _at(vwaps, j), _at(closes, j)
                rj = reactors[j]
                if dj is None or vj is None or cj is None or rj is None:
                    continue
                terms += (1.0 if cj > vj else -1.0) * rj
                valid += 1
            net_press = round(terms, 2) if valid >= 3 else None

            # 5-session streak
            streak = 0
            for back in range(STREAK_WINDOW):
                j = i - back
                if j < 0 or reactors[j] is None:
                    break
                if reactors[j] >= HOT:
                    streak += 1
                else:
                    break

            chg5 = abs(close_i / closes[i - 4] - 1.0) if i >= 4 and closes[i - 4] else None
            divergence = bool((r_i is not None and r_i >= HOT) and (chg5 is not None and chg5 <= FLAT_PCT))

            sym_history["activity_series"].append({
                "date": d_str,
                "activity_score": round(r_i, 2) if r_i is not None else None,
                "direction": direction,
                "net_pressure": net_press,
                "streak_5d": streak,
                "divergence": divergence,
                "is_hot": bool(r_i is not None and r_i >= HOT),
                "gap": act_gap
            })

        # Summary calculations for current session
        last_rmv = sym_history["rmv_series"][-1]["value"]
        rmv_5d_ago = sym_history["rmv_series"][-5]["value"] if len(sym_history["rmv_series"]) >= 5 else None
        slope = round(last_rmv - rmv_5d_ago, 2) if (last_rmv is not None and rmv_5d_ago is not None) else None

        last_act = sym_history["activity_series"][-1]
        sym_history["summary"] = {
            "rmv": last_rmv,
            "rmv_slope_5d": slope,
            "tight": bool(last_rmv is not None and last_rmv <= 15.0),
            "ultra_tight": bool(last_rmv is not None and last_rmv <= 10.0),
            "falling": bool(slope is not None and slope < 0),
            "activity_score": last_act["activity_score"],
            "direction": last_act["direction"],
            "streak_5d": last_act["streak_5d"],
            "divergence": last_act["divergence"],
            "net_pressure": last_act["net_pressure"],
            "activity_available": last_act["gap"] is None,
            "activity_gap_note": last_act["gap"]
        }

        out["histories"][sym] = sym_history

    # Write JSON and JS
    json_path = Path(ROOT) / "design" / "data" / "rts_histories.json"
    js_path = Path(ROOT) / "design" / "prototype" / "rts_histories.js"

    # Shared dates for the replay/history window
    first_sym = COHORT[0]
    hist_dates = [x["date"] for x in out["histories"][first_sym]["rmv_series"]]
    compact = {
        "attribution_id": "attr-satmaps-v18-histories-20260920-147",
        "asof": "2026-09-18",
        "dates": hist_dates,
        "symbols": {}
    }
    for sym, h in out["histories"].items():
        compact["symbols"][sym] = {
            "rmv": [x["value"] for x in h["rmv_series"]],
            "rmv_tight": [x["is_tight"] for x in h["rmv_series"]],
            "rmv_ultra": [x["is_ultra"] for x in h["rmv_series"]],
            "rmv_gap": [x["gap"] for x in h["rmv_series"]],
            "activity": [x["activity_score"] for x in h["activity_series"]],
            "direction": [x["direction"] for x in h["activity_series"]],
            "net_pressure": [x["net_pressure"] for x in h["activity_series"]],
            "streak_5d": [x["streak_5d"] for x in h["activity_series"]],
            "divergence": [x["divergence"] for x in h["activity_series"]],
            "activity_gap": [x["gap"] for x in h["activity_series"]],
            "summary": h["summary"]
        }
    
    with open(json_path, "w", encoding="utf-8") as f:
        json.dump(compact, f, indent=1)
    
    with open(js_path, "w", encoding="utf-8") as f:
        f.write("// GENERATED by tools/build_rts_histories.py - do not edit.\n")
        f.write("// attribution-id: attr-satmaps-v18-histories-20260920-147\n")
        f.write("window.RTS_HISTORIES = " + json.dumps(compact, separators=(',', ':')) + ";\n")

    print(f"Emitted {json_path} and {js_path} for {len(out['histories'])} symbols.")

if __name__ == "__main__":
    main()
