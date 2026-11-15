#!/usr/bin/env python3
"""Tonight's combined-factor pools (14 Nov 2026): for each pre-registered pool of tools/research/combo_factors.py, its tier from
design/data/combo_factors.json, tonight's count and first entries. Names are listed ONLY for a pool whose tier is MAKES MONEY; every other
pool shows counts only and "has not been shown to make money". Same flags as the study (web/tools/combo_core.py evening_flags).
Writes web/public/data/combo_pool.json. Usage: BHAV=<folder> python3 web/tools/build_combo_pool.py
"""
import json, sys, warnings
from pathlib import Path
import numpy as np
sys.path.insert(0, str(Path(__file__).resolve().parent))
from stalk_core import score_day, DATA, PUB
from panel_fixed import load_panel, PRICE_LOADER   # adjusted chain carried across missing sessions (15 Nov 2026)
import explosion_core as X
import combo_core as K
warnings.simplefilter("ignore", RuntimeWarning)


def jl(p):
    return [json.loads(l) for l in open(p, encoding="utf-8")] if p.exists() else []


def main():
    study = json.loads((DATA / "combo_factors.json").read_text(encoding="utf-8"))
    P = load_panel(); T = P.T; ev = X.events(P); Xc = X.precompute(P, ev)
    C = K.context(P, Xc, jl(DATA / "feeds" / "deals.jsonl"), jl(DATA / "feeds" / "insider.jsonl"))
    names = [n for n in study["tiers"]]
    mem = {n: [] for n in names}; tL = T - 1
    for t in range(tL - K.GAP, tL + 1):
        S = score_day(P, t)
        if S is None:
            for n in names: mem[n].append(np.zeros(P.N, bool))
            continue
        U = X.universe_mask(P, t, S); f, _ = K.evening_flags(P, t, S, U, C)
        for n in names: mem[n].append(K.pool_member(f, n))
    out = {"_meta": {"session": P.dates[tL], "built_by": "web/tools/build_combo_pool.py", "price_loader": PRICE_LOADER, "study": "design/COMBINED_FACTORS_2026-11-14.md", "study_built_at": study["_meta"]["built_at"],
                     "rule": "names are listed only for a pool whose tier is MAKES MONEY; every other pool shows counts only",
                     "caveat": f"PD / PI use deals up to {C.deals_last} and insider filings up to {C.ins_last}; later sessions carry no new deal or filing in this copy"}, "pools": {}}
    for n in names:
        m = np.array(mem[n]); now = m[-1]; first = now & ~m[:-1].any(axis=0)
        tier = study["tiers"][n]["tier"]; po = study["pools"][n]
        b = (po.get("R", {}).get("bs20", {}).get("whole", {}).get("pess") or {}); x20 = (po.get("rates", {}).get("whole", {}).get("x20") or {})
        ent = {"tier": tier, "words": po.get("words"), "tonight_count": int(now.sum()), "first_entries_tonight": int(first.sum()),
               "record": {"first_entry_events": po.get("n"), "x20_lift_vs_all": (x20.get("lift") or {}).get("lift"), "x20_lift_vs_same_volatility": (x20.get("lift_matched") or {}).get("lift"),
                          "buy_stop_trades": b.get("trades"), "buy_stop_net_R_per_trade_pessimistic": b.get("net_per_trade"), "window": po.get("window")}}
        if tier == "MAKES MONEY": ent["names"] = [P.syms[j] for j in np.where(first)[0]]
        else: ent["note"] = "has not been shown to make money"
        out["pools"][n] = ent
    (PUB / "combo_pool.json").write_text(json.dumps(out, indent=1), encoding="utf-8")
    print(f"combo_pool.json: {P.dates[tL]}; " + ", ".join(f"{n} {v['tonight_count']}" for n, v in out["pools"].items() if n in ("OWNER_COMBO", "FULL_A", "FULL_B")))


if __name__ == "__main__":
    main()
