#!/usr/bin/env python3
"""The long-history test (18 Nov 2026): every candidate of edge hunts A, C, D, D2 on back-to-back windows from 2010. EXPLORATORY until read.

Registration: design/EDGE_HUNT_LONG_PREREG_2026-11-18.md (written and committed before any pre-2024 price was loaded; md5-guarded).
  --plan            print the windows (needs BHAV = the joined store)
  --window K        run window K (0 = the seen window ending 2026-11-13; 1, 2, ... earlier) and write <cache>/win_K.json
  --collect         read every win_K.json, apply the pre-set reading rules, write design/data/edge_hunt_long.json and the report
Each window runs in its own process: BHAV, STALK_SINCE and STALK_UNTIL are read when the loader is imported.
Engine, orders, exits and stops are edge_hunt_d / edge_hunt_d2 / edge_hunt_c's, imported.
Usage, from SatMaps/: BHAV=<joined store> python3 tools/research/edge_hunt_long.py --plan | --window K | --collect
"""
import argparse, hashlib, json, os, sys, time, warnings
from math import comb
from pathlib import Path
import numpy as np

HERE = Path(__file__).resolve().parent; ROOT = HERE.parents[1]
sys.path.insert(0, str(ROOT / "web" / "tools")); sys.path.insert(0, str(HERE)); warnings.simplefilter("ignore")
REG = ROOT / "design" / "EDGE_HUNT_LONG_PREREG_2026-11-18.md"; REG_MD5 = "86bf3912d5c4af9e85b94b5eae784512"
OUT = ROOT / "design" / "data" / "edge_hunt_long.json"; MD = ROOT / "design" / "EDGE_HUNT_LONG_2026-11-18.md"
CACHE = Path(os.environ.get("EDGE_LONG_CACHE", "/tmp/claude-0/-home-user-satmaps/3467cc17-2127-5e00-9e29-237fc5d330e6/scratchpad/edge_long"))
LAST, SPAN, STEP, MIN_EVENINGS, N_RANDOM = "2026-11-13", 476, 309, 200, 100
ENTRIES = ("LEADER", "DIP", "GAP"); STOPS = ("std", "wide", "atr2", "atr25"); EXITS = ("SWING", "CORE_E20", "CORE10W")
COSTS = (0.002, 0.0025)


def check_registration():
    h = hashlib.md5(REG.read_bytes()).hexdigest()
    if h != REG_MD5: raise SystemExit(f"registration changed (md5 {h} != {REG_MD5}); refusing to run")


def windows():
    import bhav_store as B
    ds = [d for d, _ in B.sessions(upto=LAST)]; out = []; hi = len(ds) - 1; k = 0
    while hi - SPAN + 1 >= 0:
        out.append({"k": k, "since": ds[hi - SPAN + 1], "until": ds[hi], "signals_from": ds[hi - SPAN + 1 + 126], "signals_to": ds[hi - 41]}); hi -= STEP; k += 1
    return out


def atr_days(P, days, k):
    """exit price a fixed k usual daily moves under the next open (no floor, no ceiling)"""
    out = {}
    for t, d in days.items():
        js = d["js"]; e = t + 1; adr = d["adr"]; o = P.AO[e, js]
        with np.errstate(all="ignore"):
            nod = ~np.isfinite(o) | ~np.isfinite(P.AC[e, js]) | ~np.isfinite(adr); locked = P.AH[e, js] == P.AL[e, js]; st = o * (1 - k * adr / 100)
            out[t] = dict(d, entry=o, stop=st, status=np.where(nod, 1, np.where(locked, 2, np.where(~(o - st > 0), 3, 0))).astype(np.int8))
    return out


def run_window(k):
    check_registration()
    W = next(w for w in windows() if w["k"] == k); os.environ["STALK_SINCE"] = W["since"]; os.environ["STALK_UNTIL"] = W["until"]
    import asym_core as A, panel_ca, liquid_age as LA
    import edge_hunt_d as D, edge_hunt_d2 as D2
    E, C = D.E, D.C; r2 = E.r2; t_all = time.time()
    E.SCRATCH = CACHE / f"w{k}"; E.SCRATCH.mkdir(parents=True, exist_ok=True)
    P = panel_ca.load_panel(); P._key = f"long_{k}"; AGE = LA.liquid_age(LA.liquid_list(P)); days = E.prepare(P, AGE); evenings = sorted(days); u_last = P.T - 1
    res = {"window": W, "store": f"{P.dates[0]} .. {P.dates[-1]} ({P.T} sessions)", "evenings_scored": len(evenings), "symbols": int(P.N),
           "corporate_action_days": len(P.ca_days), "resolved_ratios": sum(1 for x in P.ca_days if x.get("accepted")), "real_falls": sum(1 for x in P.ca_days if x.get("real_fall"))}
    if len(evenings) < MIN_EVENINGS:
        res["too_thin"] = True; (CACHE / f"win_{k}.json").write_text(json.dumps(C._clean(res))); print("window", k, "too thin", len(evenings)); return
    res["seasoned_stocks_median"] = int(np.median([(days[t]["age"] >= E.SEASONED_AT).sum() for t in evenings])); res["liquid_stocks_median"] = int(np.median([days[t]["js"].size for t in evenings]))
    res["states"] = {s: int(sum(days[t]["state"] == s for t in evenings)) for s in ("rising", "choppy", "falling")}
    starts = E.ten_starts(days); hold = {t0: r2(100 * (E.basket_curve(P, days, t0, u_last)[-1] / E.EQ0 - 1)) for t0 in starts}; res["hold_every_stock"] = {"runs": list(hold.values()), "median_pct": r2(np.median(list(hold.values())))}
    wk, W10, E20 = D.slow_lines(P); Core = D.core_class(A, wk, W10, E20)
    mk = {"SWING": lambda j, u, en, st: A.HalfTrail(P, j, u, en, st), "CORE_E20": lambda j, u, en, st: Core(P, j, u, en, st, "E20"), "CORE10W": lambda j, u, en, st: Core(P, j, u, en, st, "10W")}
    O = D.build_orders(P, days); kind = {"LEADER": "LOW3", "DIP": "LOW3", "GAP": "DAYLOW"}
    DD = {("LOW3", "std"): D.make_days(P, days, "LOW3", "OPEN"), ("DAYLOW", "std"): D.make_days(P, days, "DAYLOW", "OPEN"), ("LOW3", "wide"): D2.wide_floor_days(P, days, "LOW3"), ("DAYLOW", "wide"): D2.wide_floor_days(P, days, "DAYLOW")}
    a2, a25 = atr_days(P, days, 2.0), atr_days(P, days, 2.5)
    for kk in ("LOW3", "DAYLOW"): DD[(kk, "atr2")] = a2; DD[(kk, "atr25")] = a25
    acc = {}; keep = {}
    for en in ENTRIES:
        for stp in STOPS:
            for ex in EXITS:
                if ex == "CORE10W" and stp not in ("std", "wide"): continue
                key = f"{en}|{stp}|{ex}"; dd = DD[(kind[en], stp)]; a, rs = D.ten(P, dd, O[en], u_last, mk[ex], COSTS[0], hold, keep=True)
                b = D.ten(P, dd, O[en], u_last, mk[ex], COSTS[1]); keep[key] = rs
                acc[key] = {"runs": [x["return_pct"] for x in a["runs"]], "worst_pct": a["worst_pct"], "median_pct": a["median_pct"], "best_pct": a["best_pct"], "worst_drawdown_pct": a["worst_drawdown_pct"],
                            "beat_holding": a["beat_holding_every_stock"], "median_pct_cost025": b["median_pct"], "trades_first_start": a["first_start"]["trades"], "win_rate_pct_first_start": a["first_start"]["win_rate_pct"],
                            "plus5r_first_start": a["first_start_extra"]["plus5r"], "signals_per_evening_median": float(np.median([len(O[en][t]) for t in evenings]))}
    res["accounts"] = acc
    # DIP_BOUNCE: edge hunt C's primary account and its per-trade record
    S = {t: C.signs(P, t, days[t]) for t in evenings}; od = C.dip_orders(days, S, C.PRIMARY)
    db, _ = C.starts_c(P, days, C.DIP_CFG, u_last, lambda t, d: od.get(t), lambda j, u, en, st, d, i: C.QuickExit(P, j, u, en, st, "BOUNCE"), C.dip_stop_of, E.COST_SIDE, hold)
    rec = C.part1_trades(P, days, evenings)[C.PRIMARY]; net = np.array(rec["net"])
    res["dip_bounce"] = {"runs": [x["return_pct"] for x in db["runs"]], "worst_pct": db["worst_pct"], "median_pct": db["median_pct"], "best_pct": db["best_pct"], "worst_drawdown_pct": db["worst_drawdown_pct"],
                         "trades": int(net.size), "win_rate_pct": r2(100 * np.mean(net > 0), 1) if net.size else None, "mean_net_pct": r2(net.mean(), 3) if net.size else None}
    # random-order accounts for LEADER | std | SWING at the median start
    key = "LEADER|std|SWING"; rr = acc[key]["runs"]; mi = int(np.argsort(rr, kind="stable")[4]); t_med = starts[mi]; dd = DD[("LOW3", "std")]
    pools = {t: np.nonzero(d["age"] >= E.SEASONED_AT)[0] for t, d in dd.items()}; ends = []
    for seed in range(1, N_RANDOM + 1):
        rng = np.random.default_rng(seed); ends.append(D.run_account_d(P, dd, D.CFG, t_med, lambda t, d: rng.permutation(pools[t]), u_last, mk["SWING"])["end_equity"])
    ends = np.array(ends); real = keep[key][mi]["end_equity"]
    res["random_picks"] = {"start_signal": str(P.dates[t_med]), "real_pct": r2(100 * (real / E.EQ0 - 1)), "median_random_pct": r2(100 * (np.median(ends) / E.EQ0 - 1)), "p95_random_pct": r2(100 * (np.percentile(ends, 95) / E.EQ0 - 1)),
                           "position_pct": r2(100 * (np.mean(ends < real) + 0.5 * np.mean(ends == real)), 1)}
    # the biggest trades of the baseline (who paid for the window)
    tr = sorted(keep[key][0]["trades"], key=lambda x: -x["pnl"])[:5]; res["baseline_top_trades"] = [[P.syms[x["sym_j"]], r2(x["pnl"], 0), r2(x["r_net"], 1)] for x in tr]
    res["runtime_seconds"] = round(time.time() - t_all); (CACHE / f"win_{k}.json").write_text(json.dumps(C._clean(res)))
    print("window", k, W["signals_from"], W["signals_to"], "evenings", len(evenings), "baseline", acc[key]["median_pct"], "hold", res["hold_every_stock"]["median_pct"], res["runtime_seconds"], "s", flush=True)


# ================================================================ collect and read
def sign_p(w, n):
    if n == 0: return None
    k = max(w, n - w); return round(min(1.0, 2 * sum(comb(n, i) for i in range(k, n + 1)) / 2 ** n), 4)


def collect():
    check_registration(); wins = []
    for f in sorted(CACHE.glob("win_*.json"), key=lambda p: int(p.stem.split("_")[1])): wins.append(json.loads(f.read_text()))
    seen = [w for w in wins if w["window"]["k"] == 0]; un = [w for w in wins if w["window"]["k"] > 0 and not w.get("too_thin")]; thin = [w for w in wins if w.get("too_thin")]
    n = len(un); need = int(np.ceil(0.75 * n)); keys = list(un[0]["accounts"]) if un else []
    def read(vals, holds):
        beats = sum(v > h for v, h in zip(vals, holds)); med = float(np.median(vals)); worst = float(min(vals))
        cond = {"beats holding every stock in 3 of 4 windows": beats >= need, "median across windows above zero": med > 0, "worst window above -20%": worst > -20}
        return {"windows": n, "beats_holding": beats, "needed": need, "windows_positive": sum(v > 0 for v in vals), "median_of_window_medians_pct": round(med, 2), "worst_window_pct": round(worst, 2), "best_window_pct": round(float(max(vals)), 2),
                "holds": all(cond.values()), "failed": [k for k, v in cond.items() if not v]}
    holds = [w["hold_every_stock"]["median_pct"] for w in un]; accounts = {}
    for key in keys:
        vals = [w["accounts"][key]["median_pct"] for w in un]; a = read(vals, holds)
        a.update(by_window=vals, median_at_cost025_pct=round(float(np.median([w["accounts"][key]["median_pct_cost025"] for w in un])), 2), worst_drawdown_pct=round(float(min(w["accounts"][key]["worst_drawdown_pct"] for w in un)), 2),
                 median_drawdown_pct=round(float(np.median([w["accounts"][key]["worst_drawdown_pct"] for w in un])), 2), seen_window_pct=seen[0]["accounts"][key]["median_pct"] if seen else None)
        accounts[key] = a
    db_vals = [w["dip_bounce"]["median_pct"] for w in un]; db = read(db_vals, holds); wr = [w["dip_bounce"]["win_rate_pct"] for w in un]
    db.update(by_window=db_vals, win_rate_by_window=wr, windows_with_win_rate_60=sum(x is not None and x >= 60 for x in wr), mean_net_pct_by_window=[w["dip_bounce"]["mean_net_pct"] for w in un],
              worst_drawdown_pct=round(float(min(w["dip_bounce"]["worst_drawdown_pct"] for w in un)), 2), seen_window_pct=seen[0]["dip_bounce"]["median_pct"] if seen else None)
    db["high_win_rate_holds"] = db["windows_with_win_rate_60"] >= need and db["holds"]
    def choice(a_key, b_key):
        a = [w["accounts"][a_key]["median_pct"] for w in un]; b = [w["accounts"][b_key]["median_pct"] for w in un]; diff = [x - y for x, y in zip(a, b)]; wn = sum(d > 0 for d in diff)
        da = [w["accounts"][a_key]["worst_drawdown_pct"] for w in un]; dbb = [w["accounts"][b_key]["worst_drawdown_pct"] for w in un]
        return {"a": a_key, "b": b_key, "windows": n, "a_wins": wn, "needed": need, "median_difference_points": round(float(np.median(diff)), 2), "sign_test_p": sign_p(wn, n),
                "a_better": wn >= need and float(np.median(diff)) > 0, "median_drawdown_a_pct": round(float(np.median(da)), 2), "median_drawdown_b_pct": round(float(np.median(dbb)), 2), "differences": [round(d, 1) for d in diff]}
    ch = {}
    for en in ENTRIES:
        for ex in ("SWING", "CORE_E20"):
            for stp in ("wide", "atr2", "atr25"): ch[f"{en} {ex}: {stp} against std"] = choice(f"{en}|{stp}|{ex}", f"{en}|std|{ex}")
        for stp in ("std", "wide"):
            ch[f"{en} {stp}: CORE_E20 against SWING"] = choice(f"{en}|{stp}|CORE_E20", f"{en}|{stp}|SWING"); ch[f"{en} {stp}: CORE10W against SWING"] = choice(f"{en}|{stp}|CORE10W", f"{en}|{stp}|SWING")
    for ex in ("SWING", "CORE_E20"):
        for stp in ("std", "wide"):
            ch[f"{stp} {ex}: DIP against LEADER"] = choice(f"DIP|{stp}|{ex}", f"LEADER|{stp}|{ex}"); ch[f"{stp} {ex}: GAP against LEADER"] = choice(f"GAP|{stp}|{ex}", f"LEADER|{stp}|{ex}")
    pos = [w["random_picks"]["position_pct"] for w in un]
    doc = {"_meta": {"built_by": "tools/research/edge_hunt_long.py", "registration": str(REG.relative_to(ROOT)), "registration_md5": REG_MD5, "unseen_windows": n, "needed_three_of_four": need,
                     "too_thin_windows": [w["window"] for w in thin], "span_sessions": SPAN, "step_sessions": STEP},
           "windows": [{**w["window"], "evenings_scored": w["evenings_scored"], "seasoned_stocks_median": w.get("seasoned_stocks_median"), "states": w.get("states"), "hold_every_stock_median_pct": w.get("hold_every_stock", {}).get("median_pct"),
                        "baseline_median_pct": w.get("accounts", {}).get("LEADER|std|SWING", {}).get("median_pct"), "baseline_worst_pct": w.get("accounts", {}).get("LEADER|std|SWING", {}).get("worst_pct"),
                        "baseline_drawdown_pct": w.get("accounts", {}).get("LEADER|std|SWING", {}).get("worst_drawdown_pct"), "random_position_pct": w.get("random_picks", {}).get("position_pct"),
                        "random_median_pct": w.get("random_picks", {}).get("median_random_pct"), "baseline_top_trades": w.get("baseline_top_trades"), "corporate_action_days": w.get("corporate_action_days"), "too_thin": bool(w.get("too_thin"))} for w in wins],
           "accounts": accounts, "dip_bounce": db, "choices": ch,
           "leader_vs_random": {"positions": pos, "windows_above_95": sum(p > 95 for p in pos), "needed": need, "better_than_random_picks": sum(p > 95 for p in pos) >= need}}
    doc["random_picks_same_rules"] = {"median_by_window": [w["random_picks"]["median_random_pct"] for w in un], "windows_where_random_median_lost": sum(w["random_picks"]["median_random_pct"] < 0 for w in un),
                                      "leader_above_random_median": sum(w["random_picks"]["real_pct"] > w["random_picks"]["median_random_pct"] for w in un)}
    doc["choices_that_hold"] = [k for k, c in ch.items() if c["a_better"]]
    OUT.write_text(json.dumps(doc, indent=1) + "\n", encoding="utf-8"); MD.write_text(render(doc), encoding="utf-8"); picture(doc)
    print("windows", n, "| holding:", [k for k, a in accounts.items() if a["holds"]], "| dip bounce holds:", db["holds"], db["high_win_rate_holds"])


def picture(doc):
    import matplotlib; matplotlib.use("Agg"); import matplotlib.pyplot as plt
    PAGE, INK, BLUE, DOWN, GREY, UP = "#f4f1ea", "#121212", "#1f3bff", "#c8102e", "#8a877f", "#007a50"
    plt.rcParams.update({"font.family": "DejaVu Sans", "font.size": 11, "figure.facecolor": PAGE, "axes.facecolor": PAGE, "axes.spines.top": False, "axes.spines.right": False})
    W = [w for w in doc["windows"] if not w["too_thin"]][::-1]; un_k = [w["k"] for w in doc["windows"] if w["k"] > 0 and not w["too_thin"]]; A_ = doc["accounts"]; db = doc["dip_bounce"]
    def val(key, w):
        if w["k"] == 0: return A_[key]["seen_window_pct"] if key != "DB" else db["seen_window_pct"]
        i = un_k.index(w["k"]); return A_[key]["by_window"][i] if key != "DB" else db["by_window"][i]
    series = [("Holding every stock", GREY, lambda w: w["hold_every_stock_median_pct"]), ("Leader rule, close exit price (as tested since 14 Nov)", INK, lambda w: val("LEADER|std|SWING", w)),
              ("Leader rule, exit price 2.5 moves away", BLUE, lambda w: val("LEADER|atr25|SWING", w)), ("Leaders on a dip, sell the bounce", UP, lambda w: val("DB", w))]
    fig, ax = plt.subplots(figsize=(13, 5.6)); x = np.arange(len(W)); bw = 0.2
    for i, (nm, col, f) in enumerate(series): ax.bar(x + (i - 1.5) * bw, [f(w) for w in W], width=bw, color=col, label=nm)
    ax.axhline(0, color=INK, lw=0.8); ax.set_xticks(x); ax.set_xticklabels([f"{w['signals_from'][2:7]}\nto {w['signals_to'][2:7]}" + ("\n(the one\nwe studied)" if w["k"] == 0 else "") for w in W], fontsize=9)
    ax.set_ylabel("result of Rs 1,50,000 over the window, %"); ax.legend(frameon=False, loc="upper left", fontsize=10)
    fig.suptitle("Twelve 15-month windows: the rules did not beat simply holding every stock", x=0.012, ha="left", fontsize=14, fontweight="bold")
    fig.tight_layout(rect=(0, 0, 1, 0.95)); (ROOT / "design" / "screens" / "edge_report").mkdir(parents=True, exist_ok=True); fig.savefig(ROOT / "design" / "screens" / "edge_report" / "long_history.png", dpi=170); plt.close(fig)


def _p(x): return "n/a" if x is None else f"{x:+.1f}%"
EW = {"LEADER": "Leaders", "DIP": "Leaders on a dip", "GAP": "Gap up 5%+ that held"}
SW = {"std": "structure stop, 0.5-move floor", "wide": "structure stop, floor 1.0 move or 3.5%", "atr2": "exit price 2.0 moves under", "atr25": "exit price 2.5 moves under"}
XW = {"SWING": "swing exit", "CORE_E20": "core to the 20-session average", "CORE10W": "core to the 10-week average"}


def render(doc):
    m = doc["_meta"]; W = doc["windows"]; A_ = doc["accounts"]; n = m["unseen_windows"]; L = []
    un = [w for w in W if w["k"] > 0 and not w["too_thin"]]; holding = [k for k, a in A_.items() if a["holds"]]; base = A_["LEADER|std|SWING"]; db = doc["dip_bounce"]; lr = doc["leader_vs_random"]
    L += ["# The long-history test: every candidate on 2010 to 2024 (18 Nov 2026)", "", "Attribution-ID: attr-satmaps-cloud-edge-hunt-long-20261118-126", "",
          f"Rules and reading rules were written and committed before any of these prices were loaded (`design/EDGE_HUNT_LONG_PREREG_2026-11-18.md`). **{n} unseen windows**, each {m['span_sessions']} sessions shaped like the one every study so far used, "
          f"from {un[-1]['signals_from']} to {un[0]['signals_to']}. Rs 1,50,000, ten start dates a window, 0.20% a side. \"Median\" below is the median of the ten starts. Generated from `design/data/edge_hunt_long.json`.", ""]
    best = sorted(A_.items(), key=lambda kv: -kv[1]["median_of_window_medians_pct"])[:1][0]
    L += ["## Reading", "",
          f"1. **The leader rule (baseline):** median across the {n} windows {_p(base['median_of_window_medians_pct'])}, worst window {_p(base['worst_window_pct'])}, best {_p(base['best_window_pct'])}; beat holding every stock in {base['beats_holding']} of {n}. "
          f"In the window we had studied it showed {_p(base['seen_window_pct'])}. Verdict by the pre-set rule: **{'holds' if base['holds'] else 'does not hold: ' + '; '.join(base['failed'])}**.",
          f"2. **Against random picks:** the leader account ended above 95% of random-pick accounts in {lr['windows_above_95']} of {n} windows (needed {lr['needed']}).",
          f"3. **Accounts that hold over the long history: {len(holding)} of {len(A_)}.**" + (" " + "; ".join(f"{EW[k.split('|')[0]]}, {SW[k.split('|')[1]]}, {XW[k.split('|')[2]]}" for k in holding[:8]) + ("; ..." if len(holding) > 8 else "") + "." if holding else ""),
          f"4. **Best account by median across windows:** {EW[best[0].split('|')[0]]}, {SW[best[0].split('|')[1]]}, {XW[best[0].split('|')[2]]}: {_p(best[1]['median_of_window_medians_pct'])} (worst window {_p(best[1]['worst_window_pct'])}, beat holding in {best[1]['beats_holding']} of {n}).",
          f"5. **The high-win-rate dip rule:** win rate 60%+ in {db['windows_with_win_rate_60']} of {n} windows; account median across windows {_p(db['median_of_window_medians_pct'])}, worst window {_p(db['worst_window_pct'])}, beat holding in {db['beats_holding']} of {n}. "
          f"**{'Holds' if db['high_win_rate_holds'] else 'Does not hold'}.** It made money in {db['windows_positive']} of {n} windows, but less than holding every stock in most.",
          f"6. **Why the tight version loses:** random picks traded with the same rules lost money in {doc['random_picks_same_rules']['windows_where_random_median_lost']} of {n} windows. The trade shape (close exit price, many trades, costs) is a headwind before any picking. "
          f"The leader picks beat the random median in {doc['random_picks_same_rules']['leader_above_random_median']} of {n} windows: the picking helps, not enough.",
          f"7. **A far exit price is the one steady improvement.** Leaders with the exit price 2.5 usual moves away: positive in {A_['LEADER|atr25|SWING']['windows_positive']} of {n} windows, worst {_p(A_['LEADER|atr25|SWING']['worst_window_pct'])}, median {_p(A_['LEADER|atr25|SWING']['median_of_window_medians_pct'])}, "
          f"typical drawdown {_p(A_['LEADER|atr25|SWING']['median_drawdown_pct'])} (tight version: {A_['LEADER|std|SWING']['windows_positive']} of {n}, worst {_p(A_['LEADER|std|SWING']['worst_window_pct'])}, drawdown {_p(A_['LEADER|std|SWING']['median_drawdown_pct'])}). Still below holding every stock in {n - A_['LEADER|atr25|SWING']['beats_holding']} of {n}.",
          "8. **Design choices that held across the history** (won in at least three windows of every four): a wider exit price beat the close one in "
          + f"{sum(c['a_better'] for k, c in doc['choices'].items() if 'against std' in k)} of {sum('against std' in k for k in doc['choices'])} comparisons; holding a core beat the swing exit in "
          + f"{sum(c['a_better'] for k, c in doc['choices'].items() if 'against SWING' in k)} of {sum('against SWING' in k for k in doc['choices'])}; a different entry (dip or gap) beat plain leaders in "
          + f"{sum(c['a_better'] for k, c in doc['choices'].items() if 'against LEADER' in k)} of {sum('against LEADER' in k for k in doc['choices'])}. The gains are a few points a window: real, small.",
          f"9. **The window we had been studying was a flattering one.** Almost every account's figure there is far above its median elsewhere (leader rule {_p(base['seen_window_pct'])} against {_p(base['median_of_window_medians_pct'])}).", "",
          "![Window by window](screens/edge_report/long_history.png)", ""]
    L += ["## The windows", "", "| Signals | Evenings | Seasoned stocks | Rising / choppy / falling evenings | Holding every stock | Leader rule (median, worst, drawdown) | Above % of random picks | Its biggest trades |", "|---|---|---|---|---|---|---|---|"]
    for w in W:
        if w["too_thin"]: L.append(f"| {w['signals_from']} to {w['signals_to']} | {w['evenings_scored']} | too thin to score | | | | | |"); continue
        s = w["states"]; L.append(f"| {w['signals_from']} to {w['signals_to']}{' (seen)' if w['k'] == 0 else ''} | {w['evenings_scored']} | {w['seasoned_stocks_median']} | {s['rising']} / {s['choppy']} / {s['falling']} | {_p(w['hold_every_stock_median_pct'])} | "
                                  f"{_p(w['baseline_median_pct'])}, {_p(w['baseline_worst_pct'])}, {_p(w['baseline_drawdown_pct'])} | {w['random_position_pct']} | " + ", ".join(f"{t[0]} {t[2]}x" for t in (w["baseline_top_trades"] or [])[:3]) + " |")
    L += ["", "## Every account", "", f"| Entry | Exit price | Exit | Median across windows | Worst window | Best window | Beat holding | Median at 0.25% a side | Typical / worst drawdown | Seen window | Holds |", "|---|---|---|---|---|---|---|---|---|---|---|"]
    for k, a in sorted(A_.items(), key=lambda kv: -kv[1]["median_of_window_medians_pct"]):
        en, st, ex = k.split("|"); L.append(f"| {EW[en]} | {SW[st]} | {XW[ex]} | **{_p(a['median_of_window_medians_pct'])}** | {_p(a['worst_window_pct'])} | {_p(a['best_window_pct'])} | {a['beats_holding']} of {n} | {_p(a['median_at_cost025_pct'])} | "
                                           f"{_p(a['median_drawdown_pct'])} / {_p(a['worst_drawdown_pct'])} | {_p(a['seen_window_pct'])} | {'YES' if a['holds'] else 'no'} |")
    L += ["", "## Design choices (A against B, window by window)", "", "| Choice | A wins | Median difference | Sign-test p | Typical drawdown A / B | A is better |", "|---|---|---|---|---|---|"]
    for name, c in doc["choices"].items():
        L.append(f"| {name} | {c['a_wins']} of {c['windows']} | {c['median_difference_points']:+.1f} pts | {c['sign_test_p']} | {_p(c['median_drawdown_a_pct'])} / {_p(c['median_drawdown_b_pct'])} | {'YES' if c['a_better'] else 'no'} |")
    L += ["", "## The dip-and-bounce rule, window by window", "", "| Signals | Win rate | Net per trade | Account median |", "|---|---|---|---|"]
    for w, wr, mn, v in zip(un, db["win_rate_by_window"], db["mean_net_pct_by_window"], db["by_window"]): L.append(f"| {w['signals_from']} to {w['signals_to']} | {wr}% | {mn:+.2f}% | {_p(v)} |")
    L += ["", "## Limits", "", "- Share ratios on bonus and split days are estimated from prices; the futures-and-options list is today's; a renamed stock is two symbols; weekend sessions are missing.",
          "- The Rs 5 crore liquidity line is not adjusted for inflation: early windows have fewer stocks." + (f" {len(m['too_thin_windows'])} window(s) were too thin to score." if m["too_thin_windows"] else ""),
          "- Daily prices: entries at the open, no intraday path. Costs 0.20% a side in every year (older years had higher charges).", "- No independent auditor. The engine is the one tested against the audited account in `test_edge_hunt_d.py`.", ""]
    return "\n".join(L)


def main(argv=None):
    ap = argparse.ArgumentParser(); ap.add_argument("--plan", action="store_true"); ap.add_argument("--window", type=int); ap.add_argument("--collect", action="store_true"); a = ap.parse_args(argv)
    if a.plan:
        for w in windows(): print(w)
    elif a.window is not None: run_window(a.window)
    elif a.collect: collect()


if __name__ == "__main__":
    main()
