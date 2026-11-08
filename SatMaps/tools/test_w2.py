import sys
import hashlib
from pathlib import Path
import pandas as pd

HERE = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(HERE))

import build_theme_matrix as b

def run_tests():
    results = {}
    history_dir = HERE / "history"
    snap_dir = history_dir / "snapshots"
    themes_dir = history_dir / "themes"
    regime_file = history_dir / "regime.parquet"

    # Check 1: --rebuild-history produces one snapshot file per canonical session, keyed by DATE1 content date.
    sessions = b.session_files(126)
    expected_dates = {day.isoformat() for day, _ in sessions}
    actual_snaps = {p.stem for p in snap_dir.glob("*.parquet")}
    actual_themes = {p.stem for p in themes_dir.glob("*.parquet")}
    
    check1_pass = (expected_dates == actual_snaps) and (expected_dates == actual_themes) and len(actual_snaps) == 126
    results["1_rebuild_history_canonical_dates"] = {
        "pass": bool(check1_pass),
        "expected_count": len(expected_dates),
        "snapshots_count": len(actual_snaps),
        "themes_count": len(actual_themes),
    }

    # Check 2: Re-running a build for an existing session overwrites that session's rows and creates no duplicate.
    reg_before = pd.read_parquet(regime_file)
    latest_sess = sessions[-1][0].isoformat()
    rows_before = len(reg_before[reg_before["session"] == latest_sess])
    
    # Save snapshot again for latest session
    payload = b.build_payload(sessions[-1][1])
    b.main(["--file", str(sessions[-1][1])])
    reg_after = pd.read_parquet(regime_file)
    rows_after = len(reg_after[reg_after["session"] == latest_sess])
    
    check2_pass = (rows_before == 1 and rows_after == 1 and len(reg_before) == len(reg_after))
    results["2_overwrite_no_duplicates"] = {
        "pass": bool(check2_pass),
        "rows_for_session": rows_after,
        "total_regime_rows": len(reg_after)
    }

    # Check 3: rank_rs63 for one industry, read from two consecutive snapshots, differs — i.e. rank delta is computable.
    sess_sorted = sorted(list(expected_dates))
    t1_sess = sess_sorted[-2]
    t2_sess = sess_sorted[-1]
    df_t1 = pd.read_parquet(themes_dir / f"{t1_sess}.parquet").set_index("industry")
    df_t2 = pd.read_parquet(themes_dir / f"{t2_sess}.parquet").set_index("industry")
    common_ind = df_t1.index.intersection(df_t2.index)
    
    rank_deltas = {}
    for ind in common_ind:
        r1 = df_t1.loc[ind, "rank_rs63"]
        r2 = df_t2.loc[ind, "rank_rs63"]
        if pd.notna(r1) and pd.notna(r2) and r1 != r2:
            rank_deltas[ind] = int(r2 - r1)
            
    check3_pass = len(rank_deltas) > 0
    results["3_rank_rs63_delta_computable"] = {
        "pass": bool(check3_pass),
        "themes_with_rank_change": len(rank_deltas),
        "sample_change": list(rank_deltas.items())[:3] if rank_deltas else []
    }

    # Check 4: regime.parquet flip_session is derived from the series, NOT hardcoded. Delete the literal 10 at :394.
    reg_df = pd.read_parquet(regime_file)
    latest_reg = reg_df.iloc[-1]
    flip_session = latest_reg.get("flip_session")
    check4_pass = (flip_session is not None and flip_session != "10" and flip_session in expected_dates)
    results["4_regime_flip_session_derived"] = {
        "pass": bool(check4_pass),
        "flip_session": flip_session,
        "regime": latest_reg.get("regime"),
        "substate": latest_reg.get("substate")
    }

    # Check 5: --no-history produces a byte-identical HTML to a run with history enabled.
    html_path = HERE / f"market_map_{latest_sess}.html"
    b.main(["--file", str(sessions[-1][1])])
    h_with_history = hashlib.sha256(html_path.read_bytes()).hexdigest()
    
    b.main(["--file", str(sessions[-1][1]), "--no-history"])
    h_no_history = hashlib.sha256(html_path.read_bytes()).hexdigest()
    
    check5_pass = (h_with_history == h_no_history)
    results["5_no_history_byte_identical"] = {
        "pass": bool(check5_pass),
        "hash_with_history": h_with_history,
        "hash_no_history": h_no_history
    }

    # Check 6: A session with a missing symbol writes null for that symbol, not a carried-forward value.
    latest_snap = pd.read_parquet(snap_dir / f"{latest_sess}.parquet")
    missing_syms = latest_snap[latest_snap["px"].isna()]
    check6_pass = len(missing_syms) > 0 and missing_syms["c1"].isna().all() and missing_syms["rs20_pp"].isna().all()
    results["6_missing_symbol_writes_null"] = {
        "pass": bool(check6_pass),
        "missing_count": len(missing_syms),
        "sample_missing": missing_syms["symbol"].iloc[0] if len(missing_syms) else None
    }

    import json
    print(json.dumps(results, indent=2))
    all_pass = all(v["pass"] for v in results.values())
    sys.exit(0 if all_pass else 1)

if __name__ == "__main__":
    run_tests()
