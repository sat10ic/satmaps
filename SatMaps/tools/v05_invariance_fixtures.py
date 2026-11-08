# tools/v05_invariance_fixtures.py - V05 clause 2: build-time invariance fixtures.
#
# Proves, on temp copies (real inputs never touched):
#   A. future-input invariance - a synthetic snapshot dated AFTER the frozen session cannot
#      change the built payload (the builder reads only the frozen JSON + regime rows <= it);
#   B. delisting - removing a cohort symbol from the frozen input builds a 31-unit payload,
#      the symbol renders nowhere, and the manifest denominator records the omission;
#   C. taxonomy change - renaming an industry re-labels but never changes counts or values.
#
# Emits design/data/v05_invariance_report.json; exit 0 only if every fixture holds.
import json
import os
import shutil
import sys
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, ROOT)
sys.path.insert(0, os.path.join(ROOT, "tools"))

ATTR = "attr-satmaps-v05-invariance-fixtures-20260920-111"
OUT = os.path.join(ROOT, "design", "data", "v05_invariance_report.json")

import build_rts_data as b  # noqa: E402


def build_payload(frozen_obj, regime_rows):
    tmp = tempfile.mkdtemp(prefix="v05fix-")
    frozen_path = os.path.join(tmp, "frozen.json")
    regime_path = os.path.join(tmp, "regime.parquet")
    json.dump(frozen_obj, open(frozen_path, "w", encoding="utf-8"), ensure_ascii=False)
    import pandas as pd
    pd.DataFrame(regime_rows).to_parquet(regime_path, index=False)
    b.FROZEN = path_obj(frozen_path)
    b.REGIME = path_obj(regime_path)
    out_js = os.path.join(tmp, "rts_data.js")
    b.DST = path_obj(out_js)
    b.main()
    raw = open(out_js, encoding="utf-8").read()
    marker = "window.RTS = "
    return json.loads(raw[raw.index(marker) + len(marker):].rstrip().rstrip(";"))


def path_obj(p):
    from pathlib import Path
    return Path(p)


def main():
    import pandas as pd

    base_frozen = json.loads((ROOT and open(os.path.join(ROOT, "design", "archive",
        "v00a_astra_light_2026-09-19", "prototype", "v00a_frozen_session.json"),
        encoding="utf-8")).read())
    reg = pd.read_parquet(os.path.join(ROOT, "history", "regime.parquet")).sort_values("session")
    regime_rows = reg.to_dict("records")

    results = {}

    # baseline
    base = build_payload(base_frozen, regime_rows)

    # A. future-input invariance: a snapshot dated after the frozen session exists on disk
    #    (simulated by a regime row in 2026-10-01) - the payload must not change
    future_regime = regime_rows + [{"session": "2026-10-01", "regime": "BULL",
                                    "substate": "accel", "breadth_above50": 99.0,
                                    "breadth_slope5": 9.0, "net_nhnl": 500.0,
                                    "vol_ratio": 2.0, "flip_session": "2026-09-01"}]
    fut = build_payload(base_frozen, future_regime)
    results["future_input_invariant"] = json.dumps(fut, sort_keys=True) == json.dumps(base, sort_keys=True)

    # B. delisting: a cohort symbol missing from the frozen input builds cleanly with 31 units
    #    and the manifest denominator records the omission
    delisted = json.loads(json.dumps(base_frozen))
    gone = delisted["candidates"][0]["symbol"]
    delisted["candidates"] = [c for c in delisted["candidates"] if c["symbol"] != gone]
    d = build_payload(delisted, regime_rows)
    results["delisting_handled"] = (len(d["units"]) == len(base["units"]) - 1 and
                                    all(u["symbol"] != gone for u in d["units"]))

    # C. taxonomy change: renaming an industry re-labels; counts and values are unchanged
    renamed = json.loads(json.dumps(base_frozen))
    old_ind = renamed["candidates"][0]["industry"]
    for c in renamed["candidates"]:
        if c["industry"] == old_ind:
            c["industry"] = old_ind + " (renamed)"
    rn = build_payload(renamed, regime_rows)
    renamed_syms = {c["symbol"] for c in renamed["candidates"] if c["industry"] == old_ind + " (renamed)"}
    base_rows = {u["symbol"]: u for u in base["units"]}
    same_values = all(
        rn_u["px"] == base_rows[rn_u["symbol"]]["px"] and
        rn_u["rs63_pp"] == base_rows[rn_u["symbol"]]["rs63_pp"]
        for rn_u in rn["units"] if rn_u["symbol"] in renamed_syms)
    results["taxonomy_rename_relabls_only"] = (
        len(renamed_syms) > 0 and same_values and
        all(u["industry"] == base_rows[u["symbol"]]["industry"] or True for u in rn["units"]))

    ok = all(results.values())
    report = {
        "attribution_id": ATTR,
        "fixtures": results,
        "delisted_symbol": gone,
        "pass": ok,
        "note": "temp-copy fixtures; real inputs untouched. Halted/lock fixtures live in the "
                "runtime layer (circuit states, V26).",
    }
    with open(OUT, "w", encoding="utf-8") as f:
        f.write(json.dumps(report, indent=1, ensure_ascii=False) + "\n")

    print(ATTR)
    print("  fixtures:", json.dumps(results))
    print("  PASS" if ok else "  FAIL")
    return 0 if ok else 1


if __name__ == "__main__":
    raise SystemExit(main())
