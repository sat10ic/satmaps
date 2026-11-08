"""
Calibration script for SatMaps Snapshot Store (126 historical sessions)
Measures forward returns (+1, +3, +10 sessions) for setup families across regimes and liquidity cohorts.
"""
import glob
import os
import json
import numpy as np
import pandas as pd

SNAPSHOT_DIR = "SatMaps/history/snapshots"
REGIME_FILE = "SatMaps/history/regime.parquet"

def run():
    files = sorted(glob.glob(os.path.join(SNAPSHOT_DIR, "*.parquet")))
    if not files:
        print("No snapshots found")
        return

    # Load regime lookup
    regime_df = pd.read_parquet(REGIME_FILE)
    regime_map = dict(zip(regime_df["session"], regime_df["regime"]))
    substate_map = dict(zip(regime_df["session"], regime_df["substate"]))

    # Load all snapshots into price dictionary: (session_idx, symbol) -> price
    # and records of detected setups
    sessions = []
    symbol_prices = {} # symbol -> {session_idx: px}
    symbol_records = {} # (session_idx, symbol) -> dict

    print(f"Loading {len(files)} snapshot parquets...")
    for idx, f in enumerate(files):
        session_date = os.path.basename(f).replace(".parquet", "")
        sessions.append(session_date)
        df = pd.read_parquet(f)
        for _, row in df.iterrows():
            sym = row["symbol"]
            px = row["px"]
            if sym not in symbol_prices:
                symbol_prices[sym] = {}
            symbol_prices[sym][idx] = px
            symbol_records[(idx, sym)] = {
                "session": session_date,
                "session_idx": idx,
                "symbol": sym,
                "px": px,
                "adtv_cr": row.get("adtv_cr", 0.0),
                "setups": row.get("setups", []),
                "regime": regime_map.get(session_date, "UNKNOWN"),
                "substate": substate_map.get(session_date, "UNKNOWN"),
            }

    num_sessions = len(sessions)
    print(f"Loaded {num_sessions} sessions. Total symbols tracked: {len(symbol_prices)}")

    # Liquidity cohort helper
    def get_liq_cohort(adtv):
        if adtv is None or np.isnan(adtv):
            return "unknown"
        if adtv < 1.0:
            return "<1 Cr"
        elif adtv < 10.0:
            return "1-10 Cr"
        elif adtv < 100.0:
            return "10-100 Cr"
        else:
            return ">100 Cr"

    # Setup families to evaluate
    setup_families = ["DAY1_EP", "DELAYED_EP", "SQUEEZE", "MA_PULLBACK", "IPO_BREAKOUT", "IPO_SETUP"]

    # Collect outcomes
    outcomes = {s: [] for s in setup_families}
    baseline_outcomes = []

    for (s_idx, sym), rec in symbol_records.items():
        px0 = rec["px"]
        if px0 <= 0 or np.isnan(px0):
            continue

        # Forward prices
        px1 = symbol_prices[sym].get(s_idx + 1, None)
        px3 = symbol_prices[sym].get(s_idx + 3, None)
        px10 = symbol_prices[sym].get(s_idx + 10, None)

        fwd1 = (px1 / px0 - 1.0) if (px1 is not None and px1 > 0) else None
        fwd3 = (px3 / px0 - 1.0) if (px3 is not None and px3 > 0) else None
        fwd10 = (px10 / px0 - 1.0) if (px10 is not None and px10 > 0) else None

        liq = get_liq_cohort(rec["adtv_cr"])
        reg = rec["regime"]
        subst = rec["substate"]

        entry = {
            "session": rec["session"],
            "session_idx": s_idx,
            "symbol": sym,
            "regime": reg,
            "substate": subst,
            "liq": liq,
            "fwd1": fwd1,
            "fwd3": fwd3,
            "fwd10": fwd10,
        }

        # Check setups
        setups_present = rec["setups"]
        for s in setup_families:
            if s in setups_present:
                outcomes[s].append(entry)

        baseline_outcomes.append(entry)

    # Compute summary stats
    def calc_stats(entries, fwd_key):
        valid = [e[fwd_key] for e in entries if e[fwd_key] is not None]
        n = len(valid)
        if n == 0:
            return {"n": 0, "win_rate": None, "mean": None, "median": None, "p25": None, "p75": None}
        wins = sum(1 for r in valid if r > 0)
        win_rate = wins / n * 100.0
        mean = float(np.mean(valid) * 100.0)
        median = float(np.median(valid) * 100.0)
        p25 = float(np.percentile(valid, 25) * 100.0)
        p75 = float(np.percentile(valid, 75) * 100.0)
        return {
            "n": n,
            "win_rate": round(win_rate, 1),
            "mean": round(mean, 2),
            "median": round(median, 2),
            "p25": round(p25, 2),
            "p75": round(p75, 2),
        }

    results = {}
    print("\n--- BASELINE UNIVERSE FORWARD RETURNS ---")
    b_stats = {
        "+1d": calc_stats(baseline_outcomes, "fwd1"),
        "+3d": calc_stats(baseline_outcomes, "fwd3"),
        "+10d": calc_stats(baseline_outcomes, "fwd10"),
    }
    results["baseline"] = b_stats
    print(json.dumps(b_stats, indent=2))

    for s in setup_families:
        print(f"\n==================== SETUP: {s} ====================")
        s_entries = outcomes[s]
        overall = {
            "+1d": calc_stats(s_entries, "fwd1"),
            "+3d": calc_stats(s_entries, "fwd3"),
            "+10d": calc_stats(s_entries, "fwd10"),
        }
        
        # By Regime
        by_regime = {}
        for r in ["BULL", "CHOP", "BEAR"]:
            r_subset = [e for e in s_entries if e["regime"] == r]
            by_regime[r] = {
                "+1d": calc_stats(r_subset, "fwd1"),
                "+3d": calc_stats(r_subset, "fwd3"),
                "+10d": calc_stats(r_subset, "fwd10"),
            }

        # By Liquidity
        by_liq = {}
        for l in ["<1 Cr", "1-10 Cr", "10-100 Cr", ">100 Cr"]:
            l_subset = [e for e in s_entries if e["liq"] == l]
            by_liq[l] = {
                "+1d": calc_stats(l_subset, "fwd1"),
                "+3d": calc_stats(l_subset, "fwd3"),
                "+10d": calc_stats(l_subset, "fwd10"),
            }

        setup_res = {
            "overall": overall,
            "by_regime": by_regime,
            "by_liq": by_liq,
        }
        results[s] = setup_res
        print(f"OVERALL (+3d): {overall['+3d']}")
        for r in ["BULL", "CHOP", "BEAR"]:
            print(f"  Regime {r} (+3d): {by_regime[r]['+3d']}")
        for l in ["<1 Cr", "1-10 Cr", "10-100 Cr", ">100 Cr"]:
            print(f"  Liq {l} (+3d): {by_liq[l]['+3d']}")

    with open("SatMaps/tools/calibration_results.json", "w") as f:
        json.dump(results, f, indent=2)
    print("\nSaved full calibration results to SatMaps/tools/calibration_results.json")

if __name__ == "__main__":
    run()
