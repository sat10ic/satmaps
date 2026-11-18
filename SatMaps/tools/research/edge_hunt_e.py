#!/usr/bin/env python3
"""Edge hunt E (18 Nov 2026): new listings. EXPLORATORY until read.

Registration: design/EDGE_HUNT_E_PREREG_2026-11-18.md (committed before any old price was analysed; md5-guarded).
  --window K   signals of window K (the windows of edge_hunt_long; the store slice is extended 20 sessions so every signal has 60 ahead)
  --collect    pool the windows, apply the pre-set reading rule, write design/data/edge_hunt_e.json and the report
A new listing has no 63-session history, so nothing here goes through score_day: listings are found from the first print.
Usage, from SatMaps/: BHAV=<joined store> python3 tools/research/edge_hunt_e.py --window K | --collect
"""
import argparse, hashlib, json, os, pickle, sys, warnings
from pathlib import Path
import numpy as np

HERE = Path(__file__).resolve().parent; ROOT = HERE.parents[1]
sys.path.insert(0, str(ROOT / "web" / "tools")); sys.path.insert(0, str(HERE)); warnings.simplefilter("ignore")
import edge_hunt_long as LG
REG = ROOT / "design" / "EDGE_HUNT_E_PREREG_2026-11-18.md"; REG_MD5 = "81991acc67fab91c75f77b625b58a50e"
OUT = ROOT / "design" / "data" / "edge_hunt_e.json"; MD = ROOT / "design" / "EDGE_HUNT_E_2026-11-18.md"; CACHE = LG.CACHE
SIGS = ("E0", "E1", "E2", "E3"); KS = (1.0, 2.5, None); H = 60; EXTRA = 20
WORDS = {"E0": "Any new listing (base rate)", "E1": "New high after a 10-session rest", "E2": "Pullback of 15%+ that turned up", "E3": "Break of a tight 10-session range", "LEADER": "A seasoned leader's first signal"}


def check_registration():
    h = hashlib.md5(REG.read_bytes()).hexdigest()
    if h != REG_MD5: raise SystemExit(f"registration changed (md5 {h} != {REG_MD5}); refusing to run")


def outcome(P, t, j, adr):
    """bought at the open of t+1: (result with each exit price in KS, touched within 10 at 2.5, +50%, +100%) or None"""
    e = t + 1
    if e + H > P.T: return None
    entry = P.AO[e, j]
    if not (np.isfinite(entry) and np.isfinite(adr)) or P.AH[e, j] == P.AL[e, j]: return None
    lo = P.AL[e:e + H, j] / entry - 1; hi = P.AH[e:e + H, j] / entry - 1; cl = P.AC[e:e + H, j] / entry - 1
    fin = np.nonzero(np.isfinite(cl))[0]
    if fin.size < 30: return None
    last = cl[fin[-1]]; res = {}
    for k in KS:
        if k is None: res["none"] = float(last) * 100 - 0.4; continue
        s = -k * adr / 100; h = np.nonzero(lo <= s)[0]; res[str(k)] = (s if h.size else float(last)) * 100 - 0.4
        if k == 2.5: res["touch10"] = bool(h.size and h[0] < 10)
    res["up50"] = bool(np.nanmax(hi) >= 0.5); res["up100"] = bool(np.nanmax(hi) >= 1.0)
    return res


def run_window(k):
    check_registration()
    import bhav_store as B
    ds = [d for d, _ in B.sessions()]; W = next(w for w in LG.windows() if w["k"] == k); i_hi = ds.index(W["until"]); until = ds[min(i_hi + EXTRA, len(ds) - 1)]
    os.environ["STALK_SINCE"] = W["since"]; os.environ["STALK_UNTIL"] = until
    import asym_core as A, panel_ca
    import edge_hunt_d as D
    E = D.E; r2 = E.r2
    P = panel_ca.load_panel(); T, N = P.T, P.N; dates = [str(d) for d in P.dates]; t_lo, t_hi = 126, min(LG.SPAN - 42, T - H - 2)
    fin = np.isfinite(P.C); first = np.where(fin.any(axis=0), fin.argmax(axis=0), -1); listing = np.zeros(N, bool)
    for j in np.nonzero(first >= 30)[0]:
        f = first[j]; later = P.TO[f + 1:f + 20, j]
        if np.isfinite(later).sum() >= 10 and np.isfinite(P.TO[f, j]) and P.TO[f, j] >= 3 * np.nanmedian(later): listing[j] = True
    rows = {s: [] for s in SIGS}; last = {s: {} for s in SIGS}; cand = {}
    with np.errstate(all="ignore"):
        for t in range(t_lo, t_hi + 1):
            ev = []
            for j in np.nonzero(listing & (first <= t - 10) & (first >= t - 120))[0]:
                f = first[j]; c = P.AC[t, j]
                if not np.isfinite(c) or P.C[t, j] < 20 or P.AH[t, j] == P.AL[t, j]: continue
                if np.nanmedian(P.TO[t - 9:t + 1, j]) < 500: continue
                adr = float(np.nanmean(P.rng[t - 9:t + 1, j])); seg = P.AC[f:t, j]; hc = np.nanmax(seg); ih = f + int(np.nanargmax(seg)); sig = {"E0": True}
                sig["E1"] = bool(c > hc and t - ih >= 10)
                run = np.fmax.accumulate(np.nan_to_num(P.AC[f:t + 1, j], nan=-np.inf)); dd = P.AC[t - 9:t + 1, j] / run[-10:]
                sig["E2"] = bool(c > P.AC[f, j] and np.nanmin(dd) <= 0.85 and c > P.AH[t - 1, j])
                if t - f >= 11:
                    hh = np.nanmax(P.AH[t - 10:t, j]); ll = np.nanmin(P.AL[t - 10:t, j]); sig["E3"] = bool((hh / ll - 1) * 100 <= 3 * adr and c > hh)
                else: sig["E3"] = False
                o = None
                for s in SIGS:
                    if not sig[s] or t - last[s].get(j, -999) <= 20: continue
                    last[s][j] = t
                    if o is None: o = outcome(P, t, j, adr)
                    if o is not None: rows[s].append({"t": t, "date": dates[t], "sym": P.syms[j], "age": int(t - f), "adr": round(adr, 2), **o})
                    if s != "E0": ev.append((s, int(j), adr, float(np.nanmedian(P.TO[t - 9:t + 1, j]))))
            if ev: cand[t] = ev
    # seasoned leaders' first signals in the same window (evening arrays of the long run, same symbol order)
    lead_rows = []; pk = CACHE / f"w{k}" / f"days_long_{k}_126_None.pkl"
    if pk.exists():
        days = pickle.loads(pk.read_bytes()); lead = E.leader_orders(days, dict(E.BASE, seasoned=True)); seen = {}
        for t in sorted(days):
            if t > t_hi: break
            for i in lead[t]:
                j = int(days[t]["js"][i])
                if t - seen.get(j, -999) > 20:
                    o = outcome(P, t, j, float(days[t]["adr"][i]))
                    if o is not None: lead_rows.append({"t": t, "date": dates[t], "sym": P.syms[j], **o})
                seen[j] = t
    # accounts: one run from the window's first evening, per signal and exit; candidates walked by turnover high to low, exit price 2.5 moves
    wk, W10, E20 = D.slow_lines(P); Core = D.core_class(A, wk, W10, E20); acc = {}
    mk = {"SWING": lambda j, u, en, st: A.HalfTrail(P, j, u, en, st), "CORE_E20": lambda j, u, en, st: Core(P, j, u, en, st, "E20")}
    for s in ("E1", "E2", "E3"):
        dd = {}; orders = {}
        for t in range(t_lo, min(LG.SPAN - 42, T - 2) + 1):
            c = sorted([x for x in cand.get(t, []) if x[0] == s], key=lambda x: -x[3]); js = np.array([x[1] for x in c], int); adr = np.array([x[2] for x in c]); e = t + 1; o = P.AO[e, js]
            nod = ~np.isfinite(o) | ~np.isfinite(P.AC[e, js]); locked = P.AH[e, js] == P.AL[e, js]
            dd[t] = {"js": js, "entry": o, "f": P.C[e, js] / P.AC[e, js], "adr": adr, "stop": o * (1 - 2.5 * adr / 100), "status": np.where(nod, 1, np.where(locked, 2, 0)).astype(np.int8)}; orders[t] = np.arange(js.size)
        for ex in ("SWING", "CORE_E20"):
            res = D.run_account_d(P, dd, D.CFG, t_lo, lambda t, d: orders.get(t), min(T - 1, LG.SPAN - 1 + EXTRA), mk[ex]); sm = E.summarise(res, P.dates)
            acc[f"{s}|{ex}"] = {"return_pct": sm["return_pct"], "max_drawdown_pct": sm["max_drawdown_pct"], "trades": sm["trades"], "win_rate_pct": sm["win_rate_pct"]}
    out = {"window": W, "store": f"{dates[0]} .. {dates[-1]} ({T} sessions)", "listings_in_slice": int(listing.sum()), "rows": rows, "leader_rows": lead_rows, "accounts": acc}
    (CACHE / f"e_win_{k}.json").write_text(json.dumps(out))
    print("window", k, W["signals_from"], W["signals_to"], "listings", int(listing.sum()), {s: len(v) for s, v in rows.items()}, "leaders", len(lead_rows), flush=True)


def stats(rows, base_half=None):
    if not rows: return {"signals": 0}
    g = lambda key: np.array([r[key] for r in rows], float); v = g("2.5")
    # evenings in blocks of 10 (pooled order: window then session), 2,000 draws, seed 7
    keys = sorted({(r["k"], r["t"]) for r in rows}); pos = {x: i for i, x in enumerate(keys)}; D_ = len(keys); sm = np.zeros(D_); cn = np.zeros(D_)
    for r in rows: i = pos[(r["k"], r["t"])]; sm[i] += r["2.5"]; cn[i] += 1
    nb = int(np.ceil(D_ / 10)); pad = nb * 10 - D_; f = lambda a: np.r_[a, np.zeros(pad)].reshape(nb, 10).sum(1); bs, bc = f(sm), f(cn)
    idx = np.random.default_rng(7).integers(0, nb, size=(2000, nb)); c = bc[idx].sum(1); ok = c > 0; means = bs[idx].sum(1)[ok] / c[ok]; lo, hi = np.percentile(means, [5, 95])
    yrs = {}
    for r in rows: yrs.setdefault(r["date"][:4], []).append(r["2.5"])
    big = {y: round(float(np.mean(x)), 2) for y, x in sorted(yrs.items()) if len(x) >= 20}
    return {"signals": len(rows), "stocks": len({r["sym"] for r in rows}), "mean_result_exit_2_5_pct": round(float(v.mean()), 2), "range90": [round(float(lo), 2), round(float(hi), 2)],
            "median_result_exit_2_5_pct": round(float(np.median(v)), 2), "mean_result_exit_1_0_pct": round(float(g("1.0").mean()), 2), "mean_result_no_exit_pct": round(float(g("none").mean()), 2),
            "touched_2_5_within_10_per_100": round(100 * float(g("touch10").mean()), 1), "up50_per_100": round(100 * float(g("up50").mean()), 1), "doubled_per_100": round(100 * float(g("up100").mean()), 1),
            "win_per_100": round(100 * float((v > 0).mean()), 1), "by_year_20plus": big, "years_positive": sum(x > 0 for x in big.values()), "years_counted": len(big)}


def collect():
    check_registration(); wins = [json.loads(f.read_text()) for f in sorted(CACHE.glob("e_win_*.json"), key=lambda p: int(p.stem.split("_")[2]))]
    def pool(sel, key):
        out = []
        for w in wins:
            if not sel(w["window"]["k"]): continue
            src = w["leader_rows"] if key == "LEADER" else w["rows"][key]
            out += [dict(r, k=w["window"]["k"]) for r in src]
        return out
    doc = {"_meta": {"built_by": "tools/research/edge_hunt_e.py", "registration": str(REG.relative_to(ROOT)), "registration_md5": REG_MD5, "windows": [w["window"] for w in wins],
                     "listings_by_window": {str(w["window"]["k"]): w["listings_in_slice"] for w in wins}, "note": "the store slice of each window is extended 20 sessions so that every signal has 60 sessions ahead; account candidates are walked by turnover, high to low"},
           "unseen": {}, "recent_window": {}}
    for key in SIGS + ("LEADER",):
        doc["unseen"][key] = stats(pool(lambda k: k > 0, key)); doc["recent_window"][key] = stats(pool(lambda k: k == 0, key))
    e0 = doc["unseen"]["E0"]; half = (e0["range90"][1] - e0["range90"][0]) / 2 if e0.get("signals") else None
    for key in ("E1", "E2", "E3"):
        s = doc["unseen"][key]
        if s.get("signals", 0) < 100: s["verdict"] = "too few to read"; continue
        cond = {"mean above zero with its range above zero": s["range90"][0] > 0, "above zero in two thirds of the years with 20+ signals": s["years_counted"] > 0 and s["years_positive"] >= np.ceil(2 * s["years_counted"] / 3),
                "above the base rate for new listings by more than its half-range": s["mean_result_exit_2_5_pct"] - e0["mean_result_exit_2_5_pct"] > half}
        s["verdict"] = "holds" if all(cond.values()) else "does not hold"; s["failed"] = [k for k, v in cond.items() if not v]
    doc["accounts_by_window"] = {str(w["window"]["k"]): w["accounts"] for w in wins}
    med = {}
    for a in ("E1|SWING", "E1|CORE_E20", "E2|SWING", "E2|CORE_E20", "E3|SWING", "E3|CORE_E20"):
        v = [w["accounts"][a]["return_pct"] for w in wins if w["window"]["k"] > 0]; tr = [w["accounts"][a]["trades"] for w in wins if w["window"]["k"] > 0]
        med[a] = {"median_return_pct": round(float(np.median(v)), 2), "worst_pct": round(float(min(v)), 2), "best_pct": round(float(max(v)), 2), "windows_positive": sum(x > 0 for x in v), "windows": len(v), "median_trades": float(np.median(tr)),
                  "worst_drawdown_pct": round(float(min(w["accounts"][a]["max_drawdown_pct"] for w in wins if w["window"]["k"] > 0)), 2)}
    doc["accounts"] = med
    kan = [r for w in wins for s in SIGS for r in w["rows"][s] if r["sym"] == "KANOHAR"]; doc["kanohar_signals"] = kan
    OUT.write_text(json.dumps(doc, indent=1) + "\n", encoding="utf-8"); MD.write_text(render(doc), encoding="utf-8")
    print({k: (v.get("signals"), v.get("mean_result_exit_2_5_pct"), v.get("range90"), v.get("verdict")) for k, v in doc["unseen"].items()})


def _p(x): return "n/a" if x is None else f"{x:+.1f}%"


def render(doc):
    U = doc["unseen"]; R = doc["recent_window"]; ws = doc["_meta"]["windows"]; un = [w for w in ws if w["k"] > 0]; L = []
    L += ["# Edge hunt E: new listings (18 Nov 2026)", "", "Attribution-ID: attr-satmaps-cloud-edge-hunt-e-20261118-127", "",
          f"Rules written and committed before any of these prices were analysed (`design/EDGE_HUNT_E_PREREG_2026-11-18.md`). New listings aged 10 to 120 sessions, trading Rs 5 crore+ a day, signals {un[-1]['signals_from']} to {un[0]['signals_to']} "
          f"({len(un)} unseen windows). Bought at the next open, held 60 sessions unless the exit price (2.5 usual daily moves under the entry) is touched; 0.40% round trip taken off. Generated from `design/data/edge_hunt_e.json`.", "",
          "## Reading", ""]
    for i, key in enumerate(("E1", "E2", "E3"), 1):
        s = U[key]
        if not s.get("signals"): L.append(f"{i}. **{WORDS[key]}:** no signals."); continue
        L.append(f"{i}. **{WORDS[key]}: {s.get('verdict', '')}.** {s['signals']:,} signals in {s['stocks']:,} stocks: average {_p(s['mean_result_exit_2_5_pct'])} a signal (90% range {_p(s['range90'][0])} to {_p(s['range90'][1])}), {s['win_per_100']} in 100 made money, "
                 f"{s['up50_per_100']} in 100 traded 50%+ higher, {s['doubled_per_100']} doubled; positive in {s['years_positive']} of {s['years_counted']} years." + (f" Failed: {'; '.join(s['failed'])}." if s.get("failed") else ""))
    e0, ld = U["E0"], U["LEADER"]
    L += [f"4. **For scale.** Any new listing: {_p(e0['mean_result_exit_2_5_pct'])} a signal, {e0['up50_per_100']} in 100 traded 50%+ higher, {e0['doubled_per_100']} doubled. A seasoned leader's first signal in the same years: {_p(ld['mean_result_exit_2_5_pct'])}, {ld['up50_per_100']} and {ld['doubled_per_100']}.", "",
          "## Every signal, unseen windows pooled", "", "| Signal | Signals | Average, exit price 2.5 moves (90% range) | Median | Exit price 1.0 move | No exit price | Exit price touched within 10, per 100 | Traded 50%+ higher, per 100 | Doubled, per 100 | Years positive |", "|---|---|---|---|---|---|---|---|---|---|"]
    for key in ("E0", "E1", "E2", "E3", "LEADER"):
        s = U[key]
        if s.get("signals"): L.append(f"| {WORDS[key]} | {s['signals']:,} | {_p(s['mean_result_exit_2_5_pct'])} ({_p(s['range90'][0])} to {_p(s['range90'][1])}) | {_p(s['median_result_exit_2_5_pct'])} | {_p(s['mean_result_exit_1_0_pct'])} | {_p(s['mean_result_no_exit_pct'])} | "
                                     f"{s['touched_2_5_within_10_per_100']} | {s['up50_per_100']} | {s['doubled_per_100']} | {s['years_positive']} of {s['years_counted']} |")
    L += ["", "## Year by year (average a signal, exit price 2.5 moves; years with 20+ signals)", "", "| Year | " + " | ".join(WORDS[k] for k in ("E0", "E1", "E2", "E3")) + " |", "|---|---|---|---|---|"]
    years = sorted({y for k in ("E0", "E1", "E2", "E3") for y in U[k].get("by_year_20plus", {})})
    for y in years: L.append(f"| {y} | " + " | ".join(_p(U[k].get("by_year_20plus", {}).get(y)) for k in ("E0", "E1", "E2", "E3")) + " |")
    L += ["", "## As Rs 1,50,000 accounts (one run a window, exit price 2.5 moves, 0.20% a side)", "", "| Signal and exit | Median window | Worst | Best | Windows positive | Worst drawdown | Trades a window |", "|---|---|---|---|---|---|---|"]
    for a, v in doc["accounts"].items():
        s, ex = a.split("|"); L.append(f"| {WORDS[s]}, {'swing exit' if ex == 'SWING' else 'core held to the 20-session average'} | {_p(v['median_return_pct'])} | {_p(v['worst_pct'])} | {_p(v['best_pct'])} | {v['windows_positive']} of {v['windows']} | {_p(v['worst_drawdown_pct'])} | {v['median_trades']:.0f} |")
    L += ["", "## The recent window (signals from June 2025; not counted in the verdicts)", "", "| Signal | Signals | Average | Traded 50%+ higher, per 100 |", "|---|---|---|---|"]
    for key in ("E0", "E1", "E2", "E3"):
        s = R[key]
        if s.get("signals"): L.append(f"| {WORDS[key]} | {s['signals']} | {_p(s['mean_result_exit_2_5_pct'])} | {s['up50_per_100']} |")
    k = doc["kanohar_signals"]
    L += ["", "## Kanohar Electricals", "", ("Signals with 60 sessions of prices after them: " + "; ".join(f"{r['date']} ({r['2.5']:+.1f}%)" for r in k) + "." if k else "Listed 16 Sep 2026: no signal yet has 60 sessions of prices after it, so it is not in any number above."), "",
          "## Limits", "", "- A listing is recognised from its first print and a heavy first day; renamed stocks can slip through, and a listing in the first 30 sessions of a window is missed.",
          "- Share ratios on bonus and split days are estimated. Daily prices only. No independent auditor.", ""]
    return "\n".join(L)


def main(argv=None):
    ap = argparse.ArgumentParser(); ap.add_argument("--window", type=int); ap.add_argument("--collect", action="store_true"); a = ap.parse_args(argv)
    if a.window is not None: run_window(a.window)
    elif a.collect: collect()


if __name__ == "__main__":
    main()
