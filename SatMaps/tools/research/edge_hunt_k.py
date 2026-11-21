#!/usr/bin/env python3
"""Edge hunt K (21 Nov 2026): how stretched a leader is when it is bought, and what the overnight gap costs.
Registration: design/EDGE_HUNT_K_PREREG_2026-11-21.md (md5 checked before anything runs). patterns_core.py is used as frozen.
Usage, from SatMaps/: BHAV=<joined 2010-2026 store> EDGE_LONG_CACHE=<cache> python3 tools/research/edge_hunt_k.py
Output: design/data/edge_hunt_k.json, design/EDGE_HUNT_K_2026-11-21.md"""
import hashlib, json, os, sys, warnings
from collections import defaultdict
from pathlib import Path
import numpy as np
H = Path(__file__).resolve().parent; ROOT = H.parents[1]; sys.path.insert(0, str(H)); sys.path.insert(0, str(ROOT / "web" / "tools")); warnings.simplefilter("ignore")
import edge_hunt_j as J                                   # the same bootstrap helpers (resampling evenings)
REG = ROOT / "design" / "EDGE_HUNT_K_PREREG_2026-11-21.md"; REG_MD5 = "09ec24a126de967f6495635b5d20414c"
OUT = ROOT / "design" / "data" / "edge_hunt_k.json"; MD = ROOT / "design" / "EDGE_HUNT_K_2026-11-21.md"
GAP = 20; NEAR, STRETCHED = 1.5, 3.0; EXT = 0.20


def main():
    if hashlib.md5(REG.read_bytes()).hexdigest() != REG_MD5: raise SystemExit("the registration file changed: nothing is run")
    os.environ["STALK_SINCE"] = "2020-04-01"; os.environ["STALK_UNTIL"] = "2026-11-20"
    import panel_ca, patterns_core as PC, asym_core as A
    P = panel_ca.load_panel(); dates = [str(d) for d in P.dates]; T = P.T; AC, AO, RG = P.AC, P.AO, P.rng
    try: fund = A.fund_symbol_mask(P); fund_from = "asym_core.fund_symbol_mask on this panel"
    except Exception:
        import edge_hunt_f as F; fs = set()
        for f in sorted(F.CACHE.glob("b*.npz")):
            b = np.load(f, allow_pickle=False); fs |= {s for s, m in zip(b["syms"].tolist(), b["fund"].tolist()) if m}
        fund = np.array([str(s) in fs for s in P.syms]); fund_from = "edge hunt F's fund list (the frozen screen failed on this long panel)"
    # 10-session exponential average of the close, carried forward (alpha 2/11), restarted after a gap in prices
    ema = np.full(AC.shape, np.nan); a = 2 / 11
    for t in range(T):
        prev = ema[t - 1] if t else np.full(AC.shape[1], np.nan); x = AC[t]
        ema[t] = np.where(np.isfinite(x), np.where(np.isfinite(prev), prev + a * (x - prev), x), np.nan)
    last = np.full(AC.shape[1], -10 ** 9); rows = []; lo = PC.LEAD + 5
    for t in range(lo, T - 1):
        u = PC.universe(P, t, fund)
        with np.errstate(all="ignore"):
            st = AC[t] / AC[t - 63] - 1; ok = u & np.isfinite(st)
            if ok.sum() < 100: continue
            cut = np.nanpercentile(st[ok], 95); lead = ok & (st >= cut); new = lead & (t - last > GAP); last[lead] = t
            if not new.any(): continue
            fw = PC.forward(P, t); gap = 100 * (AO[t + 1] / AC[t] - 1)
            usual = np.nanmean(RG[t - 19:t + 1], axis=0); ma20 = np.nanmean(AC[t - 19:t + 1], axis=0); stretch = 100 * (AC[t] / ma20 - 1) / usual; ext = AC[t] / ema[t] - 1
            gm = u & np.isfinite(gap); base_gap = float(np.nanmean(gap[gm]))
            if fw is not None:
                m = u & fw["ok"]; base20 = float(np.nanmean(fw["r20"][m])); c20 = AC[t + 20] / AC[t] - 1 if t + 20 < T else None; basec = float(np.nanmean(c20[u & np.isfinite(c20)])) if c20 is not None else None
            for j in np.nonzero(new)[0]:
                if not np.isfinite(gap[j]) or not np.isfinite(usual[j]) or usual[j] <= 0: continue
                r = {"t": t, "entry": dates[t + 1], "gap": float(gap[j]), "gap_x": float(gap[j] - base_gap), "gap_moves": float(gap[j] / usual[j]), "stretch": float(stretch[j]), "ext": float(ext[j]), "x20": None, "x20_close": None}
                if fw is not None and fw["ok"][j]:
                    r["x20"] = 100 * (float(fw["r20"][j]) - base20)
                    if c20 is not None and np.isfinite(c20[j]): r["x20_close"] = 100 * (float(c20[j]) - basec)
                rows.append(r)
    rng = np.random.default_rng(20261121)
    def by_t(rs, key):
        g = defaultdict(list)
        for r in rs: g[r["t"]].append(r[key])
        return g
    def mean_of(rs, key): b = J.boot_mean(by_t(rs, key), rng); return None if b is None else {"mean": b[0], "range90": b[1:]}
    per = {"design": [r for r in rows if r["entry"] <= "2024-12-31"], "holdout": [r for r in rows if r["entry"] >= "2025-01-01"]}
    out = {"_meta": {"built_by": "tools/research/edge_hunt_k.py", "registration": str(REG.relative_to(ROOT)), "registration_md5": REG_MD5, "store": f"{dates[0]} .. {dates[-1]} ({T} sessions)", "fund_list": fund_from,
                     "leader_signals": len(rows), "with_20_sessions_after": sum(1 for r in rows if r["x20"] is not None), "cuts": {"near_its_average_under": NEAR, "stretched_at_or_over": STRETCHED, "extended_over_10_session_exponential_average_pct": 100 * EXT}}}
    out["K1"] = {}
    for p, rs in per.items():
        both = [r for r in rs if r["x20"] is not None and r["x20_close"] is not None]
        out["K1"][p] = {"signals": len(rs), "gap_pct": mean_of(rs, "gap"), "gap_against_the_universe_pct": mean_of(rs, "gap_x"), "gap_in_usual_daily_moves": mean_of(rs, "gap_moves"), "middle_gap_pct": round(float(np.median([r["gap"] for r in rs])), 3),
                        "share_opening_higher_pct": round(100 * float(np.mean([r["gap"] > 0 for r in rs])), 1), "excess_20_from_the_signal_close_pct": mean_of(both, "x20_close"), "excess_20_from_the_next_open_pct": mean_of(both, "x20")}
    def diff(rs, a_fn, b_fn):
        A_ = [r for r in rs if r["x20"] is not None and a_fn(r)]; B_ = [r for r in rs if r["x20"] is not None and b_fn(r)]; d = J.boot_diff(by_t(A_, "x20"), by_t(B_, "x20"), rng)
        return {"first_side": len(A_), "second_side": len(B_), "first_side_excess_pct": round(float(np.mean([r["x20"] for r in A_])), 3) if A_ else None, "second_side_excess_pct": round(float(np.mean([r["x20"] for r in B_])), 3) if B_ else None,
                "difference_pct": None if d is None else d[0], "range90_pct": None if d is None else d[1:]}
    def reading(res):
        if any(res[p]["first_side"] < 200 or res[p]["second_side"] < 200 for p in per): return "too few to read"
        if all(res[p]["range90_pct"][0] > 0 for p in per): return "shown on history"
        if all(res[p]["range90_pct"][1] < 0 for p in per): return "the opposite is shown on history"
        return "not shown here"
    out["K2"] = {p: diff(rs, lambda r: r["stretch"] < NEAR, lambda r: r["stretch"] >= STRETCHED) for p, rs in per.items()}; out["K2"]["reading"] = reading(out["K2"])
    out["K3"] = {p: diff(rs, lambda r: r["ext"] <= EXT, lambda r: r["ext"] > EXT) for p, rs in per.items()}; out["K3"]["reading"] = reading(out["K3"])
    OUT.write_text(json.dumps(out, indent=1), encoding="utf-8"); print(json.dumps(out, indent=1))


if __name__ == "__main__":
    main()
