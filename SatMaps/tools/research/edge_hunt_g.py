#!/usr/bin/env python3
"""Edge hunt G (18 Nov 2026): tightening price ranges with drying volume ("VCP"), seasoned stocks and new listings. EXPLORATORY until read.

Registration: design/EDGE_HUNT_G_PREREG_2026-11-18.md (committed before any run; md5-guarded). Windows, outcome and statistics are edge hunt E's.
  --window K   signals of window K        --collect   pool, read, write design/data/edge_hunt_g.json and the report
  --kanohar    the setup's numbers for KANOHAR on the latest evening of the current store (BHAV = the nightly store)
Usage, from SatMaps/: BHAV=<joined store> python3 tools/research/edge_hunt_g.py --window K | --collect
"""
import argparse, hashlib, json, os, pickle, sys, warnings
from pathlib import Path
import numpy as np

HERE = Path(__file__).resolve().parent; ROOT = HERE.parents[1]
sys.path.insert(0, str(ROOT / "web" / "tools")); sys.path.insert(0, str(HERE)); warnings.simplefilter("ignore")
import edge_hunt_long as LG, edge_hunt_e as EE
REG = ROOT / "design" / "EDGE_HUNT_G_PREREG_2026-11-18.md"; REG_MD5 = "93f1275827a6da9f1c44572e8f629033"
OUT = ROOT / "design" / "data" / "edge_hunt_g.json"; MD = ROOT / "design" / "EDGE_HUNT_G_2026-11-18.md"; CACHE = LG.CACHE
SIGS = ("G1", "G2", "G3", "G4")
WORDS = {"G1": "Seasoned stock: ranges tightening, volume drying up (the setup)", "G2": "Seasoned stock: breakout from that setup on volume", "G3": "New listing: the setup", "G4": "New listing: breakout from the setup",
         "LEADER": "A seasoned leader's first signal", "E0": "Any new listing"}


def check_registration():
    h = hashlib.md5(REG.read_bytes()).hexdigest()
    if h != REG_MD5: raise SystemExit(f"registration changed (md5 {h} != {REG_MD5}); refusing to run")


def widths(P, t, js):
    """(oldest, middle, latest) width of the three 10-session blocks ending at t"""
    with np.errstate(all="ignore"):
        return [np.nanmax(P.AH[t - a:t - b, js], axis=0) / np.nanmin(P.AL[t - a:t - b, js], axis=0) - 1 for a, b in ((29, 19), (19, 9), (9, -1))]


def tight(P, t, js):
    w1, w2, w3 = widths(P, t, js)
    with np.errstate(all="ignore"): return (w1 > w2) & (w2 > w3) & (w3 <= 0.6 * w1)


def run_window(k):
    check_registration()
    import bhav_store as B
    ds = [d for d, _ in B.sessions()]; W = next(w for w in LG.windows() if w["k"] == k); until = ds[min(ds.index(W["until"]) + EE.EXTRA, len(ds) - 1)]
    os.environ["STALK_SINCE"] = W["since"]; os.environ["STALK_UNTIL"] = until
    import panel_ca
    P = panel_ca.load_panel(); T, N = P.T, P.N; dates = [str(d) for d in P.dates]; t_lo, t_hi = 126, min(LG.SPAN - 42, T - EE.H - 2)
    days = pickle.loads((CACHE / f"w{k}" / f"days_long_{k}_126_None.pkl").read_bytes())
    fin = np.isfinite(P.C); first = np.where(fin.any(axis=0), fin.argmax(axis=0), -1); listing = np.zeros(N, bool)
    for j in np.nonzero(first >= 30)[0]:
        f = first[j]; later = P.TO[f + 1:f + 20, j]
        if np.isfinite(later).sum() >= 10 and np.isfinite(P.TO[f, j]) and P.TO[f, j] >= 3 * np.nanmedian(later): listing[j] = True
    rows = {s: [] for s in SIGS}; last = {s: {} for s in SIGS}; setup_s = np.zeros((T, N), bool); setup_n = np.zeros((T, N), bool); adr_n = np.full((T, N), np.nan)
    with np.errstate(all="ignore"):
        for t in range(t_lo - 1, t_hi + 1):
            d = days.get(t)
            if d is not None:                                   # seasoned
                js = d["js"]; v10 = np.nanmean(P.V[t - 9:t + 1, js], axis=0); v50 = np.nanmean(P.V[t - 59:t - 9, js], axis=0); ma50 = np.nanmean(P.AC[t - 49:t + 1, js], axis=0)
                ok = (d["age"] >= 20) & tight(P, t, js) & (v10 <= 0.7 * v50) & (P.AC[t, js] > ma50) & (np.nan_to_num(d["rs63"], nan=-1) >= 70) & (P.AC[t, js] >= 0.75 * np.nanmax(P.AH[t - 119:t + 1, js], axis=0))
                setup_s[t, js[ok]] = True
            yj = np.nonzero(listing & (first <= t - 30) & (first >= t - 120))[0]
            for j in yj:                                        # new listings
                f = first[j]; c = P.AC[t, j]
                if not np.isfinite(c) or P.C[t, j] < 20 or np.nanmedian(P.TO[t - 9:t + 1, j]) < 500: continue
                base = P.V[f + 5:t - 9, j]
                if np.isfinite(base).sum() < 10: continue
                jj = np.array([j]); adr_n[t, j] = np.nanmean(P.rng[t - 9:t + 1, j])
                if bool(tight(P, t, jj)[0]) and np.nanmean(P.V[t - 9:t + 1, j]) <= 0.7 * np.nanmean(base) and c > P.AC[f, j] and c >= 0.75 * np.nanmax(P.AH[f:t + 1, j]): setup_n[t, j] = True
            if t < t_lo: continue
            adr_s = {int(j): float(a) for j, a in zip(d["js"], d["adr"])} if d is not None else {}
            def emit(sig, j, adr):
                if t - last[sig].get(j, -999) <= 20: return
                last[sig][j] = t; o = EE.outcome(P, t, j, adr)
                if o is not None: rows[sig].append({"t": t, "date": dates[t], "sym": P.syms[j], "adr": round(adr, 2), **o})
            for j in np.nonzero(setup_s[t])[0]:
                if P.AH[t, j] != P.AL[t, j]: emit("G1", int(j), adr_s.get(int(j), np.nan))
            for j in np.nonzero(setup_n[t])[0]:
                if P.AH[t, j] != P.AL[t, j]: emit("G3", int(j), float(adr_n[t, j]))
            brk = (P.AC[t] > np.nanmax(P.AH[t - 10:t], axis=0)) & (P.V[t] >= 1.5 * np.nanmean(P.V[t - 50:t], axis=0)) & (P.AH[t] != P.AL[t])
            for j in np.nonzero(setup_s[t - 1] & brk)[0]: emit("G2", int(j), adr_s.get(int(j), float(np.nanmean(P.rng[t - 19:t + 1, j]))))
            for j in np.nonzero(setup_n[t - 1] & brk)[0]: emit("G4", int(j), float(np.nanmean(P.rng[t - 9:t + 1, j])))
    (CACHE / f"g_win_{k}.json").write_text(json.dumps({"window": W, "rows": rows, "setup_evenings_seasoned": int(setup_s[t_lo:t_hi + 1].sum()), "setup_evenings_new": int(setup_n[t_lo:t_hi + 1].sum())}))
    print("window", k, W["signals_from"], W["signals_to"], {s: len(v) for s, v in rows.items()}, flush=True)


def collect():
    check_registration(); wins = [json.loads(f.read_text()) for f in sorted(CACHE.glob("g_win_*.json"), key=lambda p: int(p.stem.split("_")[2]))]; E_ = json.loads((ROOT / "design" / "data" / "edge_hunt_e.json").read_text())
    pool = lambda sel, key: [dict(r, k=w["window"]["k"]) for w in wins if sel(w["window"]["k"]) for r in w["rows"][key]]
    doc = {"_meta": {"built_by": "tools/research/edge_hunt_g.py", "registration": str(REG.relative_to(ROOT)), "registration_md5": REG_MD5, "windows": [w["window"] for w in wins],
                     "setup_evenings": {"seasoned": sum(w["setup_evenings_seasoned"] for w in wins if w["window"]["k"] > 0), "new_listings": sum(w["setup_evenings_new"] for w in wins if w["window"]["k"] > 0)}},
           "unseen": {s: EE.stats(pool(lambda k: k > 0, s)) for s in SIGS}, "recent_window": {s: EE.stats(pool(lambda k: k == 0, s)) for s in SIGS},
           "compare": {"LEADER": E_["unseen"]["LEADER"], "E0": E_["unseen"]["E0"]}}
    for s in SIGS:
        u = doc["unseen"][s]; cmp_ = doc["compare"]["LEADER" if s in ("G1", "G2") else "E0"]; half = (cmp_["range90"][1] - cmp_["range90"][0]) / 2
        if u.get("signals", 0) < 100: u["verdict"] = "too few to read"; continue
        cond = {"mean above zero with its range above zero": u["range90"][0] > 0, "above zero in two thirds of the years with 20+ signals": u["years_counted"] > 0 and u["years_positive"] >= np.ceil(2 * u["years_counted"] / 3),
                "above its comparison by more than the comparison's half-range": u["mean_result_exit_2_5_pct"] - cmp_["mean_result_exit_2_5_pct"] > half}
        u["verdict"] = "holds" if all(cond.values()) else "does not hold"; u["failed"] = [k for k, v in cond.items() if not v]
    kf = CACHE / "g_kanohar.json"; doc["kanohar"] = json.loads(kf.read_text()) if kf.exists() else None
    OUT.write_text(json.dumps(doc, indent=1, default=lambda o: o.item() if hasattr(o, "item") else str(o)) + "\n", encoding="utf-8"); MD.write_text(render(json.loads(OUT.read_text())), encoding="utf-8")
    print({k: (v.get("signals"), v.get("mean_result_exit_2_5_pct"), v.get("range90"), v.get("verdict")) for k, v in doc["unseen"].items()})


def kanohar():
    import panel_ca
    os.environ.pop("STALK_SINCE", None); os.environ.pop("STALK_UNTIL", None); P = panel_ca.load_panel(); j = P.syms.index("KANOHAR"); T = P.T; out = []
    fin = np.isfinite(P.C[:, j]); f = int(np.argmax(fin))
    for t in range(T - 6, T):
        jj = np.array([j]); w = [float(x[0]) for x in widths(P, t, jj)]; v10 = float(np.nanmean(P.V[t - 9:t + 1, j])); base = float(np.nanmean(P.V[f + 5:t - 9, j]))
        out.append({"date": str(P.dates[t]), "age": int(t - f), "width_oldest_pct": round(100 * w[0], 1), "width_middle_pct": round(100 * w[1], 1), "width_latest_pct": round(100 * w[2], 1), "price_tightening": bool(w[0] > w[1] > w[2] and w[2] <= 0.6 * w[0]),
                    "volume_last10_vs_before": round(v10 / base, 2), "volume_drying": bool(v10 <= 0.7 * base), "above_listing_close": bool(P.AC[t, j] > P.AC[f, j]), "within_25pct_of_high": bool(P.AC[t, j] >= 0.75 * np.nanmax(P.AH[f:t + 1, j])),
                    "close": float(P.C[t, j])})
        out[-1]["setup"] = out[-1]["price_tightening"] and out[-1]["volume_drying"] and out[-1]["above_listing_close"] and out[-1]["within_25pct_of_high"]
    CACHE.mkdir(parents=True, exist_ok=True); (CACHE / "g_kanohar.json").write_text(json.dumps(out)); print(json.dumps(out[-3:], indent=1))


def _p(x): return "n/a" if x is None else f"{x:+.1f}%"


def render(doc):
    U = doc["unseen"]; C_ = doc["compare"]; ws = [w for w in doc["_meta"]["windows"] if w["k"] > 0]; L = []
    L += ["# Edge hunt G: tightening price ranges with drying volume (18 Nov 2026)", "", "Attribution-ID: attr-satmaps-cloud-edge-hunt-g-20261118-129", "",
          f"Rules committed before any run (`design/EDGE_HUNT_G_PREREG_2026-11-18.md`). The setup: three 10-session ranges each narrower than the one before (the last at most 0.6 of the first), with the last 10 sessions' volume at most 0.7 of the volume before, in a stock still in an uptrend. "
          f"Signals {ws[-1]['signals_from']} to {ws[0]['signals_to']} ({len(ws)} unseen windows). Bought at the next open, 60 sessions, exit price 2.5 usual daily moves under the entry, 0.40% round trip. Generated from `design/data/edge_hunt_g.json`.", "", "## Reading", ""]
    for i, s in enumerate(SIGS, 1):
        u = U[s]; cmp_ = C_["LEADER" if s in ("G1", "G2") else "E0"]
        if not u.get("signals"): L.append(f"{i}. **{WORDS[s]}:** no signals."); continue
        L.append(f"{i}. **{WORDS[s]}: {u.get('verdict')}.** {u['signals']:,} signals in {u['stocks']:,} stocks: average {_p(u['mean_result_exit_2_5_pct'])} a signal (90% range {_p(u['range90'][0])} to {_p(u['range90'][1])}); {u['win_per_100']} in 100 made money; "
                 f"{u['up50_per_100']} in 100 traded 50%+ higher; {u['doubled_per_100']} doubled; positive in {u['years_positive']} of {u['years_counted']} years. Its comparison: {_p(cmp_['mean_result_exit_2_5_pct'])}, {cmp_['up50_per_100']} and {cmp_['doubled_per_100']}."
                 + (f" Failed: {'; '.join(u['failed'])}." if u.get("failed") else ""))
    L += ["", "## Every signal, unseen windows pooled", "", "| Signal | Signals | Average, exit price 2.5 moves (90% range) | Median | Exit price 1.0 move | No exit price | Exit price touched within 10, per 100 | Traded 50%+ higher, per 100 | Doubled, per 100 | Years positive |", "|---|---|---|---|---|---|---|---|---|---|"]
    for key, s in [(k, U[k]) for k in SIGS] + [("LEADER", C_["LEADER"]), ("E0", C_["E0"])]:
        if s.get("signals"): L.append(f"| {WORDS[key]} | {s['signals']:,} | {_p(s['mean_result_exit_2_5_pct'])} ({_p(s['range90'][0])} to {_p(s['range90'][1])}) | {_p(s['median_result_exit_2_5_pct'])} | {_p(s['mean_result_exit_1_0_pct'])} | {_p(s['mean_result_no_exit_pct'])} | "
                                     f"{s['touched_2_5_within_10_per_100']} | {s['up50_per_100']} | {s['doubled_per_100']} | {s['years_positive']} of {s['years_counted']} |")
    L += ["", "## Year by year (average a signal; years with 20+ signals)", "", "| Year | " + " | ".join(k for k in SIGS) + " |", "|---|---|---|---|---|"]
    for y in sorted({y for k in SIGS for y in U[k].get("by_year_20plus", {})}): L.append(f"| {y} | " + " | ".join(_p(U[k].get("by_year_20plus", {}).get(y)) for k in SIGS) + " |")
    L += ["", "G1 = seasoned setup, G2 = seasoned breakout, G3 = new-listing setup, G4 = new-listing breakout.", ""]
    k = doc.get("kanohar")
    if k:
        x = k[-1]; L += ["## Kanohar Electricals on the latest evening", "", f"{x['date']} (session {x['age']} since listing, close Rs {x['close']:,.2f}): the three 10-session ranges are {x['width_oldest_pct']}%, {x['width_middle_pct']}% and {x['width_latest_pct']}% wide "
                         f"({'tightening by the rule' if x['price_tightening'] else 'not tightening by the rule'}); the last 10 sessions' volume is {x['volume_last10_vs_before']} of the volume before ({'drying up' if x['volume_drying'] else 'not under 0.7'}). "
                         f"**{'The setup is present.' if x['setup'] else 'The setup is not present by this rule.'}**", ""]
    L += ["## Limits", "", "- One mechanical definition of a pattern people draw by eye; a different definition could give a different answer.", "- Daily prices, estimated bonus / split ratios, no independent auditor.", ""]
    return "\n".join(L)


def main(argv=None):
    ap = argparse.ArgumentParser(); ap.add_argument("--window", type=int); ap.add_argument("--collect", action="store_true"); ap.add_argument("--kanohar", action="store_true"); a = ap.parse_args(argv)
    if a.window is not None: run_window(a.window)
    elif a.kanohar: kanohar()
    elif a.collect: collect()


if __name__ == "__main__":
    main()
