#!/usr/bin/env python3
"""Independent audit of the v3 data payloads (16 Nov 2026): web/public/data/outcome_shapes.json (build_outcome_shapes.py) and
web/public/data/group_history.json (build_group_history.py). Recomputes their numbers with its own plain loops. Does NOT import the two
builders, asym_core.simulate / _exit_vec, wave_core or liquid_age for the recompute. Reuses asym_audit.py's per-trade loops (walk,
half3_trail, type_of). poly_core / explosion_core / asym_core / liquid_age are imported ONLY in the look-ahead section, to run the
engine's own routing on cut stores and compare it with the routing recomputed here.

Own definitions (from the briefs):
  universe on t   score_day(t)["liq"] minus the fund-like range rule (median (high-low)/close over rows max(0,t-249)..t under 0.4%) minus
                  the exact fund tickers of asym_map.json _meta.universe.fund_symbol_lists.rule_list
  liquid age      evenings strictly before t in (universe and raw close >= Rs 20) (first_entry_check_s12_audit.py's rule); seasoned = 20+
  type            asym_audit.type_of
  routing         first of: MOTION_20 (type IN_MOTION and 5-session move >= 20%); DAY_TWO (today up 7%+, volume 3x+ the 50-session median
                  volume, close in the top 15% of the range, not locked); RESULTS_OUT (results-feed row for that symbol filed that day,
                  timing not Pre/During, timestamp on that day after 15:30 IST, first row per symbol-day in file order; only when the
                  feed's last filing day is on or after the evening); JUST_EXPLODED (the latest 10%+ day within 250 sessions is 1-4
                  sessions before the evening); else the type
  trades          next-open LOW3 (floor 0.5 / ceiling 2.5 normal days) for every universe stock; DAY_TWO buy-stop (high x 1.001, stop =
                  the evening's low with the bounds from the trigger, fill at max(trigger, open), not on a locked day); HALF3_TRAIL 40 bars;
                  cost 0.004 x entry / risk
  marks           value at each session's close, an exited trade keeps its realised result; session 0 = the entry session's close
  never worked    ride the wave: the close falls to 0.85 x entry within 40 sessions and no high reached 1.10 x entry on an earlier session
Usage, from SatMaps/: BHAV=<folder> python3 tools/research/v3_data_audit.py [--shapes FILE] [--groups FILE] [--cloud-groups FILE] [--out FILE]
  The store is cut with STALK_UNTIL (default 2026-11-13, the store the payloads were built on).
"""
import argparse, csv, json, os, subprocess, sys, time, warnings
from datetime import date as _date, datetime, timedelta, timezone
from pathlib import Path
import numpy as np
HERE = Path(__file__).resolve().parent; ROOT = HERE.parents[1]
sys.path.insert(0, str(ROOT / "web" / "tools")); sys.path.insert(0, str(HERE))
warnings.simplefilter("ignore", RuntimeWarning); np.seterr(all="ignore")
from asym_audit import walk, half3_trail, type_of
DATA, PUB = ROOT / "design" / "data", ROOT / "web" / "public" / "data"
H, COST = 40, 0.004
FIRST_SIGNAL, LAST_SIGNAL = "2025-06-17", "2026-09-15"
TYPES = ["YOUNG", "BOUNCE", "IN_MOTION", "NEAR_HIGH", "PULLBACK", "QUIET"]; STATES = ["rising", "choppy", "falling"]
PBS = ["MOTION_20", "DAY_TWO", "RESULTS_OUT", "JUST_EXPLODED"] + TYPES
QLEV = list(range(1, 100, 2)); FAN_K = (0, 1, 2, 3, 5, 10, 20); FAN_Q = (10, 25, 50, 75, 90)
CELLS = [("NEAR_HIGH", "choppy"), ("QUIET", "choppy"), ("BOUNCE", "choppy"), ("IN_MOTION", "choppy"), ("MOTION_20", "all"), ("PULLBACK", "rising"),
         ("MOTION_20", "choppy")]
RES = []; OUT = {}


def chk(name, claimed, mine, tol=0.0):
    if isinstance(claimed, bool) or isinstance(mine, bool) or claimed is None or mine is None: ok = claimed == mine
    else: ok = abs(float(claimed) - float(mine)) <= tol + 1e-9
    RES.append((name, ok)); print(f"  {'PASS' if ok else 'FAIL'}  {name:78} builder {claimed!s:>14}  mine {mine!s:>14}  (tol {tol})", flush=True)
    return ok


def own_universe(P, t, S, fundsym, rng_all):
    mf = np.nanmedian(rng_all[max(0, t - 249):t + 1], axis=0)
    return S["liq"] & ~(np.isfinite(mf) & (mf < 0.004)) & ~fundsym


def results_index(P):
    """(covered evenings' last day, {date: set of symbol indices}) by the after-close rule, first row per (symbol, day) in file order"""
    IST = timezone(timedelta(hours=5, minutes=30)); idx = {s: j for j, s in enumerate(P.syms)}; seen = set(); out = {}; last = ""; first = "9999"; detail = {}
    for line in open(DATA / "feeds" / "ep_earnings_merged.jsonl", encoding="utf-8"):
        r = json.loads(line); s, fd, tm, ts = r.get("symbol"), r.get("filing_day"), r.get("timing"), r.get("event_ts")
        if fd: last = max(last, fd); first = min(first, fd)
        if not s or not fd or s not in idx or (s, fd) in seen: continue
        seen.add((s, fd))
        if tm in ("Pre", "During") or not ts: continue
        dt = datetime.fromtimestamp(ts / 1000, IST)
        if dt.strftime("%Y-%m-%d") == fd and dt.hour * 60 + dt.minute > 930:
            out.setdefault(fd, set()).add(idx[s]); detail[(fd, idx[s])] = dt
    return last, first, out, detail


def trade(O, Hh, L, C, e, last, entry, stop):
    """own HALF3_TRAIL walk with per-session marks. Returns (gross, marks[40], exit_k, exit_kind) exit_kind: gap / stop / trail / horizon"""
    r = entry - stop; tgt = entry + 3 * r; cur = stop; trail = half = False; got = 0.0; lastc = entry; marks = []; kx = -1; out = None; kind = "horizon"
    for k, u in enumerate(range(e, last + 1)):
        if out is None:
            c = C[u]
            if c == c:
                if trail:
                    lows = [x for x in L[max(0, u - 5):u] if x == x]
                    if lows: cur = max(cur, min(lows))
                o = O[u]; px = None
                if o == o:
                    if o <= cur: px = o; kind = "gap" if cur <= stop else "trail"
                    elif not half and o >= tgt: half = True; got = (o - entry) / r
                if px is None and L[u] <= cur: px = cur; kind = "stop" if cur <= stop else "trail"
                if px is None:
                    if not half and Hh[u] >= tgt: half = True; got = 3.0
                    if c >= entry + 2 * r: trail = True
                    lastc = c
                else:
                    x = (px - entry) / r; out = 0.5 * got + 0.5 * x if half else x; kx = k
        if out is not None: marks.append(out)
        else: x = (lastc - entry) / r; marks.append(0.5 * got + 0.5 * x if half else x)
    return (out if out is not None else marks[-1]), marks, kx, kind, half


def never_worked(Hh, C, e, entry):
    kf = -1; up = False
    for k in range(H):
        u = e + k
        if u >= len(C): break
        c = C[u]
        if c != c: continue
        if c <= 0.85 * entry: kf = k; break
        if Hh[u] >= 1.10 * entry: up = True
    return kf >= 0 and not up


def run_pass(P, fundsym, with_marks=True, log=print, only=None):
    T, N = P.T, P.N; AO, AH, AL, AC, C = P.AO, P.AH, P.AL, P.AC, P.C
    Oc, Hc, Lc, Cc = (x.T.tolist() for x in (AO, AH, AL, AC))
    from stalk_core import score_day
    d = [str(x) for x in P.dates]; t0, t1 = d.index(FIRST_SIGNAL), d.index(LAST_SIGNAL)
    rng_all = (AH - AL) / AC
    first = np.array([int(np.argmax(np.isfinite(C[:, j]))) if np.isfinite(C[:, j]).any() else T for j in range(N)])
    Uage = np.zeros((T, N), bool); SS = {}; UNI = {}
    for t in range(62, T):
        S = score_day(P, t)
        if S is None: continue
        u = own_universe(P, t, S, fundsym, rng_all); Uage[t] = u & (C[t] >= 20)
        if t0 <= t <= t1: SS[t] = S; UNI[t] = u
    AGE = np.zeros((T, N), int); AGE[1:] = np.cumsum(Uage[:-1], axis=0)
    feed_last, feed_first, resx, resd = results_index(P)
    ret = P.RET * 100; valid = np.isfinite(ret) & np.isfinite(C); is10 = (ret >= 10) & valid
    last10 = np.full((T, N), -1); cur = np.full(N, -1)
    for t in range(T): cur = np.where(is10[t], t, cur); last10[t] = cur
    cir = np.where(AH > AL, (AC - AL) / (AH - AL), np.nan)
    TR = {k: [] for k in ("t", "j", "state", "pb", "ty", "kind", "age", "gross", "cost", "net", "st3", "hit1", "hit3", "stopped", "exit_k", "exit_kind", "half",
                          "never", "entry", "stop", "gap_slip", "half3_chk")}
    MK = []; routes = {pb: [0, 0, 0] for pb in PBS}; res_routed = []; excl = {"no_data": 0, "locked": 0, "too_wide": 0}; bs = {"orders": 0, "not_placed": 0, "not_filled": 0}
    ROUTE = {}
    def add(t, j, st, pb, ty, kind, e, en, s):
        last = min(e + H - 1, T - 1); O, Hh, L, Cl = Oc[j], Hc[j], Lc[j], Cc[j]; r = en - s
        g, mk, kx, ek, hf = trade(O, Hh, L, Cl, e, last, en, s)
        h3, _, stp, tx = walk(O, Hh, L, Cl, e, last, s, en + 3 * r); h1 = walk(O, Hh, L, Cl, e, last, s, en + r)[0]
        cost = COST * en / r
        for k_, v in (("t", t), ("j", j), ("state", st), ("pb", PBS.index(pb)), ("ty", ty), ("kind", kind), ("age", AGE[t, j]), ("gross", g), ("cost", cost),
                      ("net", g - cost), ("st3", bool(stp and tx <= 2)), ("hit1", h1), ("hit3", h3), ("stopped", stp), ("exit_k", kx if kx >= 0 else H - 1),
                      ("exit_kind", ek), ("half", hf), ("never", never_worked(Hh, Cl, e, en)), ("entry", en), ("stop", s),
                      ("gap_slip", (s - O[e + kx]) / r if ek == "gap" else 0.0), ("half3_chk", half3_trail(O, Hh, L, Cl, e, last, en, s))):
            TR[k_].append(v)
        MK.append(mk[:21])
    for t in range(t0, t1 + 1):
        S = SS.get(t)
        if S is None or (only is not None and t not in only): continue
        st = STATES.index(S["state"]); js = np.where(UNI[t])[0]; adr = S["adr"]; rs, below = S["rs"], S["below"]
        hi120 = (AC[t] / np.nanmax(AH[t - 119:t + 1], axis=0) - 1) * 100; r20 = (AC[t] / AC[t - 20] - 1) * 100; ret5 = (AC[t] / AC[t - 5] - 1) * 100
        volx = P.V[t] / np.nanmedian(P.V[t - 49:t + 1], axis=0); locked = np.isfinite(AH[t]) & (AH[t] == AL[t])
        covered = feed_last >= d[t]; rset = resx.get(d[t], set()) if covered else set()
        e = t + 1; low3 = np.nanmin(AL[t - 2:t + 1], axis=0)
        for j in js:
            j = int(j); ty = type_of(t, j, first, hi120, r20, rs, below)
            if ty == 2 and ret5[j] >= 20: pb = "MOTION_20"
            elif ret[t, j] >= 7 and volx[j] >= 3 and cir[t, j] >= 0.85 and not locked[j]: pb = "DAY_TWO"
            elif j in rset: pb = "RESULTS_OUT"; res_routed.append((t, j))
            elif last10[t, j] >= max(0, t - 249) and 1 <= t - last10[t, j] <= 4: pb = "JUST_EXPLODED"
            else: pb = TYPES[ty]
            routes[pb][st] += 1; ROUTE[(t, j)] = pb
            en = AO[e, j]; a = adr[j]
            if not (np.isfinite(en) and np.isfinite(AC[e, j]) and np.isfinite(a)): excl["no_data"] += 1
            elif AH[e, j] == AL[e, j]: excl["locked"] += 1
            elif not np.isfinite(low3[j]) or (en - low3[j]) / en * 100 > 2.5 * a: excl["too_wide"] += 1
            else:
                s0 = low3[j]; s = en * (1 - 0.5 * a / 100) if (en - s0) / en * 100 < 0.5 * a else s0
                if en - s > 0: add(t, j, st, pb, ty, 0, e, en, s)
            if pb == "DAY_TWO":
                trig = AH[t, j] * 1.001; s = float(AL[t, j]); rk = (trig - s) / trig * 100
                if rk < 0.5 * a: s = trig * (1 - 0.5 * a / 100)
                if not (np.isfinite(trig) and np.isfinite(s) and np.isfinite(a)) or rk > 2.5 * a or not s < trig: bs["not_placed"] += 1; continue
                bs["orders"] += 1
                o, h, l, c = AO[e, j], AH[e, j], AL[e, j], AC[e, j]
                if np.isfinite(o) and np.isfinite(h) and np.isfinite(c) and h >= trig and h > l: add(t, j, st, pb, ty, 1, e, max(trig, o), s)
                else: bs["not_filled"] += 1
        if (t - t0) % 50 == 0: log(f"    evening {d[t]}: {len(TR['t']):,} trades", flush=True)
    R = {k: np.array(v) for k, v in TR.items()}; R["marks"] = np.array(MK)
    R.update(syms=list(P.syms), routes=routes, res_routed=res_routed, resd=resd, excl=excl, bs=bs, AGE=AGE, Uage=Uage, ROUTE=ROUTE, dates=d, t0=t0, t1=t1,
             feed_last=feed_last, feed_first=feed_first, UNI=UNI)
    return R


def cell_sel(R, pb, s):
    m = (R["pb"] == PBS.index(pb)) & (R["kind"] == (1 if pb == "DAY_TWO" else 0))
    return m if s == "all" else m & (R["state"] == STATES.index(s))


def shape(R, sel):
    x = R["net"][sel] * 100; mk = R["marks"][sel] * 100 - R["cost"][sel][:, None] * 100; ek = R["exit_k"][sel]; lost = x < 0; le = ek[lost]
    return {"trades": int(sel.sum()), "q": np.percentile(x, QLEV), "mean": float(x.mean()), "median": float(np.median(x)), "lost": 100 * lost.mean(),
            "st3": 100 * R["st3"][sel].mean(), "hit3": 100 * R["hit3"][sel].mean(), "fan": {q: np.percentile(mk, q, axis=0) for q in FAN_Q},
            "open": [100 * (ek > k).mean() for k in range(21)], "never": 100 * R["never"][sel].mean(),
            "sb100": 100 * (R["stopped"][sel] & ~R["hit1"][sel]).mean(), "out5": 100 * (le <= 5).mean(), "out2": 100 * (le <= 2).mean(),
            "med_cost": float(np.median(R["cost"][sel]) * 100)}


def decomposition(R, sel):
    """why the middle trade sits below -100: exits, slippage, cost"""
    ek = R["exit_kind"][sel]; hf = R["half"][sel]; g = R["gross"][sel] * 100; c = R["cost"][sel] * 100; x = g - c
    stop_lvl = (ek == "stop") & ~hf; gap = (ek == "gap") & ~hf
    risk_pct = (R["entry"][sel] - R["stop"][sel]) / R["entry"][sel] * 100
    lost = x < 0
    return {"trades": int(sel.sum()),
            "out_at_the_stop_level_pct": round(100 * stop_lvl.mean(), 1), "out_on_a_gap_under_the_stop_pct": round(100 * gap.mean(), 1),
            "gap_exits_average_slippage_past_stop_per_100": round(float(100 * R["gap_slip"][sel][gap].mean()), 1) if gap.any() else None,
            "gross_of_stop_level_exits_per_100": round(float(np.median(g[stop_lvl])), 1) if stop_lvl.any() else None,
            "cost_per_100_median": round(float(np.median(c)), 1), "cost_per_100_mean": round(float(c.mean()), 1),
            "cost_per_100_of_stop_level_exits_median": round(float(np.median(c[stop_lvl])), 1) if stop_lvl.any() else None,
            "risk_pct_of_entry_median": round(float(np.median(risk_pct)), 2),
            "gross_median_per_100": round(float(np.median(g)), 1), "net_median_per_100": round(float(np.median(x)), 1),
            "net_minus_gross_equals_cost_once": bool(np.allclose(g - x, c)),
            "losers_out_at_stop_level_or_gap_pct": round(100 * float(((stop_lvl | gap) & lost).sum() / max(1, lost.sum())), 1)}


def compare_cell(label, b, m):
    """b = payload cell (all_stocks or seasoned), m = my shape"""
    dp, fan = b["dot_pile"], b["path_fan"]
    chk(f"{label} trades", b["trades"], m["trades"])
    qd = max(abs(a - c) for a, c in zip(dp["quantiles_per_100"], m["q"]))
    chk(f"{label} 50 quantiles max |diff| (values rounded to 0.1)", 0.0, round(qd, 3), 0.051)
    chk(f"{label} mean per 100", dp["mean_per_100"], round(m["mean"], 2), 0.006)
    chk(f"{label} median per 100", dp["median_per_100"], round(m["median"], 2), 0.006)
    chk(f"{label} lost out of 100", dp["lost_pct"], round(m["lost"], 1), 0.051)
    chk(f"{label} stopped within 3 sessions", dp["stopped_within_3_sessions_pct"], round(m["st3"], 1), 0.051)
    chk(f"{label} reached 3x risk", dp["reached_3x_risk_pct"], round(m["hit3"], 1), 0.051)
    chk(f"{label} median cost per 100", dp["median_cost_per_100"], round(m["med_cost"], 1), 0.051)
    fd = max(abs(fan[f"p{q}"][k] - m["fan"][q][k]) for q in FAN_Q for k in FAN_K)
    chk(f"{label} fan p10..p90 at sessions {FAN_K} max |diff|", 0.0, round(fd, 3), 0.051)
    od = max(abs(fan["open_pct"][k] - m["open"][k]) for k in FAN_K)
    chk(f"{label} share still open, max |diff|", 0.0, round(od, 3), 0.051)
    chk(f"{label} never worked (ride the wave)", fan["never_worked_pct"], round(m["never"], 1), 0.051)
    chk(f"{label} stopped before +100", fan["stopped_before_up_100_pct"], round(m["sb100"], 1), 0.051)
    chk(f"{label} losers out by session 5", fan["losers"]["out_by_session_5_pct"], round(m["out5"], 1), 0.051)


# ================================================================================================ outcome shapes
def audit_shapes(args):
    import panel_fixed as PF
    from stalk_core import load_panel
    J = json.loads((DATA / "asym_map.json").read_text(encoding="utf-8")); ROWS = {r["id"]: r for r in J["rows"]}
    FSET = set(J["_meta"]["universe"]["fund_symbol_lists"]["rule_list"])
    D = json.loads(Path(args.shapes).read_text(encoding="utf-8")); PB = D["playbooks"]; M = D["_meta"]
    t_ = time.time()
    P = PF.load_panel(); fundsym = np.array([s in FSET for s in P.syms])
    print(f"[shapes] corrected panel {P.T}x{P.N} {P.dates[0]}..{P.dates[-1]}", flush=True)
    import asym_core as A                                   # comparison only: the builder's whole-store fund label vs the JSON list
    fm = A.fund_symbol_mask(P); print(f"  fund label: builder's whole-store screen {int(fm.sum())} symbols, JSON rule_list in store {int(fundsym.sum())}, differ {int((fm != fundsym).sum())} {sorted(P.syms[j] for j in np.where(fm != fundsym)[0])}")
    OUT["fund_label_differs_from_rule_list"] = sorted(P.syms[j] for j in np.where(fm != fundsym)[0])
    R = run_pass(P, fundsym); print(f"  own pass: {R['net'].size:,} trades ({time.time() - t_:.0f}s)", flush=True)
    chk("own HALF3 walk equals asym_audit.half3_trail on every trade (max |diff| R)", 0.0, float(np.max(np.abs(R["gross"] - R["half3_chk"]))), 1e-9)
    print("\n[1] routing: routed stock-evenings per playbook and state (own routing, full store as of each evening)")
    for pb in PBS:
        rs = PB[pb]["routed_stock_days"]
        for i, s in enumerate(STATES): chk(f"routed {pb} {s}", rs[s], R["routes"][pb][i])
    chk("RESULTS_OUT routed stock-evenings", 2484, len(R["res_routed"]))
    late = [(t, j) for t, j in R["res_routed"] if not (R["resd"][(R["dates"][t], j)].strftime("%Y-%m-%d") == R["dates"][t])]
    chk("RESULTS_OUT evenings whose filing is not stamped on that evening after 15:30 IST", 0, len(late))
    after_next_open = sum(1 for t, j in R["res_routed"] if R["resd"][(R["dates"][t], j)] >= datetime.strptime(R["dates"][t + 1], "%Y-%m-%d").replace(hour=9, minute=15, tzinfo=timezone(timedelta(hours=5, minutes=30))))
    chk("RESULTS_OUT filings stamped at or after the next session's 09:15 open", 0, after_next_open)
    print(f"  results feed: first filing day {R['feed_first']}, last {R['feed_last']}; window {FIRST_SIGNAL}..{LAST_SIGNAL}")
    OUT["results_feed"] = {"first": R["feed_first"], "last": R["feed_last"]}
    print("\n[2-3] dot piles and path fans, own trade lists (corrected loader)")
    seas = R["age"] >= 20; OUT["cells"] = {}; OUT["decomposition"] = {}
    for pb, s in CELLS:
        sel = cell_sel(R, pb, s)
        for kind, ss in (("all_stocks", sel), ("seasoned", sel & seas)):
            m = shape(R, ss); b = PB[pb]["states"][s][kind]; compare_cell(f"{pb} {s} {kind}", b, m)
            OUT["cells"][f"{pb}|{s}|{kind}"] = {"trades": m["trades"], "mean": round(m["mean"], 2), "median": round(m["median"], 2), "lost": round(m["lost"], 1),
                                                 "st3": round(m["st3"], 1), "hit3": round(m["hit3"], 1), "never": round(m["never"], 1), "sb100": round(m["sb100"], 1),
                                                 "losers_out5": round(m["out5"], 1), "p50_fan_0_5": [round(float(v), 1) for v in m["fan"][50][:6]],
                                                 "open_pct_0_5": [round(v, 1) for v in m["open"][:6]]}
        dc = decomposition(R, sel); OUT["decomposition"][f"{pb}|{s}"] = dc; print("    decomposition", pb, s, json.dumps(dc))
        nk = PB[pb]["states"][s]["all_stocks"]["path_fan"]["p50"][0]
        chk(f"{pb} {s} fan session 0 is the entry-day close (p50 not 0)", True, nk != 0)
    for nm, sel in (("all routed next-open trades", R["kind"] == 0),):
        OUT["decomposition"]["ALL"] = decomposition(R, sel); print("    decomposition ALL", json.dumps(OUT["decomposition"]["ALL"]))
    # every other cell: counts and means (quick sweep)
    bad = []
    for pb in PBS:
        if PB[pb].get("states") is None: continue
        for s in STATES + ["all"]:
            sel = cell_sel(R, pb, s)
            for kind, ss in (("all_stocks", sel), ("seasoned", sel & seas)):
                b = PB[pb]["states"][s][kind]; n = int(ss.sum())
                mm = round(float(R["net"][ss].mean() * 100), 2) if n and b["dot_pile"] else None
                if b["trades"] != n or (b["dot_pile"] and abs(b["dot_pile"]["mean_per_100"] - mm) > 0.006): bad.append((pb, s, kind, b["trades"], n, b["dot_pile"] and b["dot_pile"]["mean_per_100"], mm))
    chk("all playbook x state x (all/seasoned) cells: count or mean differs", 0, len(bad))
    for x in bad[:10]: print("     ", x)
    print("\n[4] reproduction on the audited loader (stalk_core.load_panel, store cut at 2026-11-13) with own loops")
    del P
    keep = os.environ.get("STALK_UNTIL"); os.environ["STALK_UNTIL"] = "2026-11-13"
    Po = load_panel()
    if keep is None: os.environ.pop("STALK_UNTIL")
    else: os.environ["STALK_UNTIL"] = keep
    Ro = run_pass(Po, np.array([s in FSET for s in Po.syms]))
    k0o = Ro["kind"] == 0; m20 = k0o & (Ro["ty"] == 2) & (Ro["pb"] == 0); so = Ro["age"] >= 20
    rep = M["reproduction"]["cells"]
    chk("MOTION_20 trades (audited loader)", 716, int(m20.sum())); chk("MOTION_20 net R per trade", 0.1614, round(float(Ro["net"][m20].mean()), 4), 0.00005)
    chk("MOTION_20 seasoned trades", 577, int((m20 & so).sum())); chk("MOTION_20 seasoned net R", 0.1228, round(float(Ro["net"][m20 & so].mean()), 4), 0.00005)
    chk("average stock trades", 274062, int(k0o.sum())); chk("average stock net R", -0.2719, round(float(Ro["net"][k0o].mean()), 4), 0.00005)
    nb = 0
    for a, ty in enumerate(TYPES):
        for b_, s in enumerate(STATES):
            sel = k0o & (Ro["ty"] == a) & (Ro["state"] == b_); jr = ROWS[f"B|{ty}|{s}|LOW3"]
            ok = jr["n"] == int(sel.sum()) and abs(jr["net_mean_r"]["HALF3_TRAIL"] - float(Ro["net"][sel].mean())) <= 0.00005 + 1e-9 and \
                 abs(jr["stopped_within_3_pct"] - 100 * float(Ro["st3"][sel].mean())) <= 0.006 and abs(jr["p_hit_pct"]["3R"] - 100 * float(Ro["hit3"][sel].mean())) <= 0.006
            if not ok: nb += 1; print("     differs", ty, s, jr["n"], int(sel.sum()), jr["net_mean_r"]["HALF3_TRAIL"], float(Ro["net"][sel].mean()))
            rc = rep[f"B|{ty}|{s}|LOW3"]
            sc = k0o & (R["ty"] == a) & (R["state"] == b_)
            if rc["corrected_loader"]["trades"] != int(sc.sum()) or abs(rc["corrected_loader"]["net_r_per_trade"] - float(R["net"][sc].mean())) > 0.00005 + 1e-9: nb += 1; print("     corrected differs", ty, s)
    chk("type x state cells where my audited-loader or corrected-loader figure differs from asym_map / _meta.reproduction", 0, nb)
    m20n = (R["kind"] == 0) & (R["pb"] == 0)
    chk("_meta.reproduction MOTION_20 corrected_loader net R", rep["MOTION_20"]["corrected_loader"]["net_r_per_trade"], round(float(R["net"][m20n].mean()), 4), 0.00005)
    chk("_meta.reproduction MOTION_20_seasoned corrected_loader trades", rep["MOTION_20_seasoned"]["corrected_loader"]["trades"], int((m20n & seas).sum()))
    chk("_meta.reproduction average_stock corrected_loader net R", rep["average_stock"]["corrected_loader"]["net_r_per_trade"], round(float(R["net"][R["kind"] == 0].mean()), 4), 0.00005)
    chk("_meta.reproduction every audited_loader_equals_audited true", True, all(v.get("audited_loader_equals_audited") for v in rep.values() if "audited_loader_equals_audited" in v))
    OUT["reproduction"] = {"motion20": [int(m20.sum()), round(float(Ro["net"][m20].mean()), 4)], "motion20_seasoned": [int((m20 & so).sum()), round(float(Ro["net"][m20 & so].mean()), 4)],
                           "average_stock": [int(k0o.sum()), round(float(Ro["net"][k0o].mean()), 4)]}
    del Po, Ro
    return R


# ================================================================================================ look-ahead on cut stores
def audit_cuts(R, cuts):
    import panel_fixed as PF, asym_core as A, explosion_core as X, poly_core as PC, liquid_age as LA
    from stalk_core import score_day
    print("\n[5] no look-ahead: the engine's own routing, liquid age and fills on stores cut at", cuts)
    J = json.loads((DATA / "asym_map.json").read_text(encoding="utf-8")); FSET = set(J["_meta"]["universe"]["fund_symbol_lists"]["rule_list"])
    rows = [json.loads(l) for l in open(DATA / "feeds" / "ep_earnings_merged.jsonl", encoding="utf-8")]; by_day = {}
    for r in rows: by_day.setdefault(r.get("filing_day"), []).append(r)
    feed_last = max(r.get("filing_day") or "" for r in rows)
    keep = os.environ.get("STALK_UNTIL"); OUT["cuts"] = {}
    for cut in cuts:
        os.environ["STALK_UNTIL"] = cut
        try: P = PF.load_panel()
        finally:
            if keep is None: os.environ.pop("STALK_UNTIL", None)
            else: os.environ["STALK_UNTIL"] = keep
        T = P.T; d = [str(x) for x in P.dates]; t = T - 1; ev = X.events(P); Xc = X.precompute(P, ev); A.fund_symbol_mask(P)
        tf = R["dates"].index(d[t]); S = score_day(P, t)
        # engine routing, as build_outcome_shapes / build_poly_read route, on the cut store
        U = A.universe(P, t, S); Ux = X.universe_mask(P, t, S); js = np.where(U)[0]
        f = X.day_features(P, t, S, Ux, Xc, ev); ty = A.stock_types(P, t, S, Xc.first)
        res = PC.results_tonight(by_day.get(d[t], []), d[t], P.syms) if feed_last >= d[t] else None
        pb = PC.route(PC.overlays(f, ty, res), ty)
        fsyms = R["syms"]; cj = {s: j for j, s in enumerate(P.syms)}
        mine = {fsyms[j]: R["ROUTE"][(tf, j)] for j in np.where(R["UNI"][tf])[0]} if tf in R["UNI"] else {}
        own_u = set(mine); eng_u = {P.syms[j] for j in js}
        diff = [(s, pb[cj[s]], mine[s]) for s in own_u & eng_u if pb[cj[s]] != mine[s]]
        print(f"  cut {cut}: engine universe {len(eng_u)}, own full-store universe {len(own_u)}, only-engine {sorted(eng_u - own_u)}, only-own {sorted(own_u - eng_u)}")
        chk(f"cut {cut}: universe on the cut store vs own full store, stocks in one only", 0, len(eng_u ^ own_u))
        chk(f"cut {cut}: engine routing on the cut store vs own routing on the full store, stocks that differ", 0, len(diff))
        for x in diff[:5]: print("     ", x)
        # liquid age: engine (liquid_age.py) on the cut store vs own on the full store
        LU = LA.liquid_list(P); LAGE = LA.liquid_age(LU)
        fj = {s: j for j, s in enumerate(fsyms)}
        ag = sum(1 for j, s in enumerate(P.syms) if (LU[t, j] or R["Uage"][tf, fj[s]]) and (LAGE[t, j] >= 20) != (R["AGE"][tf, fj[s]] >= 20))
        agx = sum(1 for j, s in enumerate(P.syms) if (LU[t, j] or R["Uage"][tf, fj[s]]) and LAGE[t, j] != R["AGE"][tf, fj[s]])
        print(f"  cut {cut}: liquid list on the evening, engine {int(LU[t].sum())} vs own {int(R['Uage'][tf].sum())}; exact age differs on {agx}")
        chk(f"cut {cut}: seasoned flag on the evening, engine on cut store vs own on full store, stocks that differ", 0, ag)
        # fills: evening t-1's next-open trades enter at the cut's last session: entry/stop ratio and validity on the cut vs the full store
        tp = t - 1; tpf = tf - 1; Sp = score_day(P, tp); Up = A.universe(P, tp, Sp); jp = np.where(Up)[0]
        px = P.AO[t, jp]; adr = Sp["adr"][jp]; sto, _, tw, _ = A.apply_bounds(px, A.stop_raw(P, "LOW3", tp, jp, px, adr), adr)
        ok = np.isfinite(px) & np.isfinite(P.AC[t, jp]) & np.isfinite(adr) & ~(P.AH[t, jp] == P.AL[t, jp]) & ~tw & np.isfinite(sto) & (px - sto > 0)
        cut_ratio = {P.syms[int(j)]: float(s_ / p_) for j, s_, p_, k in zip(jp, sto, px, ok) if k}
        sel = R["t"] == tpf; full_ratio = {fsyms[int(j)]: float(s_ / e_) for j, s_, e_, kd in zip(R["j"][sel], R["stop"][sel], R["entry"][sel], R["kind"][sel]) if kd == 0}
        common = set(cut_ratio) & set(full_ratio)
        md = max((abs(cut_ratio[j] - full_ratio[j]) for j in common), default=0.0)
        print(f"  cut {cut}: evening {d[tp]} next-open fills on the cut store {len(cut_ratio)}, own full store {len(full_ratio)}, common {len(common)}")
        chk(f"cut {cut}: fills present in one store only", 0, len(set(cut_ratio) ^ set(full_ratio)))
        chk(f"cut {cut}: max |stop/entry difference| cut vs full", 0.0, md, 1e-9)
        OUT["cuts"][cut] = {"routing_differs": len(diff), "seasoned_differs": ag, "fills_only_one": len(set(cut_ratio) ^ set(full_ratio)), "max_ratio_diff": md}
        del P


# ================================================================================================ group history
def audit_groups(args):
    import panel_fixed as PF
    from stalk_core import score_day
    G = json.loads(Path(args.groups).read_text(encoding="utf-8")); CG = json.loads(Path(args.cloud_groups).read_text(encoding="utf-8"))
    J = json.loads((DATA / "asym_map.json").read_text(encoding="utf-8")); FSET = set(J["_meta"]["universe"]["fund_symbol_lists"]["rule_list"])
    P = PF.load_panel(); T, N = P.T, P.N; AC, AH, AL = P.AC, P.AH, P.AL; d = [str(x) for x in P.dates]
    print(f"\n[6] group history: panel {T}x{N} {d[0]}..{d[-1]}", flush=True)
    fundsym = np.array([s in FSET for s in P.syms]); rng_all = (AH - AL) / AC
    # weeks (own): last session of each ISO week
    wk = [_date(*map(int, x.split("-"))).isocalendar()[:2] for x in d]
    ends = [t for t in range(T - 1) if wk[t] != wk[t + 1]] + [T - 1]
    snaps = ends[-30:]; weeks = [d[t] for t in snaps[-26:]]
    chk("weeks equal _meta.weeks", True, weeks == G["_meta"]["weeks"])
    last_partial = _date(*map(int, d[-1].split("-"))).weekday() < 4
    print(f"  newest weekly snapshot {d[-1]} weekday {_date(*map(int, d[-1].split('-'))).strftime('%A')}: part week = {last_partial}")
    OUT["groups_newest_part_week"] = last_partial
    # membership (own read of the taxonomy and theme files)
    ts = json.loads((PUB / "today_slice.json").read_text(encoding="utf-8")); cfg = json.loads((ROOT / "config" / "super_themes.json").read_text(encoding="utf-8"))
    tax = {r["s"]: (r.get("sector"), r.get("ind"), r.get("sub")) for r in ts["rows"]}; ix = {s: j for j, s in enumerate(P.syms)}
    GM = {"sector": {}, "industry": {}, "sub_industry": {}, "theme": {}}
    for s, (a, b, c) in tax.items():
        if s not in ix: continue
        for lv, g in (("sector", a), ("industry", b), ("sub_industry", c)):
            if g: GM[lv].setdefault(g, []).append(ix[s])
    for th in cfg["themes"]:
        mem = {s for s, (a, b, c) in tax.items() if c in set(th.get("subs") or []) or b in set(th.get("inds") or [])} | set(th.get("symbols") or [])
        GM["theme"][th["name"]] = [ix[s] for s in mem - set(th.get("exclude_symbols") or []) if s in ix]
    Ucache = {}
    def U(t):
        if t not in Ucache:
            S = score_day(P, t); mf = np.nanmedian(rng_all[max(0, t - 249):t + 1], axis=0)
            Ucache[t] = S["liq"] & ~(np.isfinite(mf) & (mf < 0.004)) & ~fundsym
        return Ucache[t]
    def gret(t, k, lv):
        u = U(t); out = {}
        for g, js in GM[lv].items():
            xs = [(AC[t, j] / AC[t - k, j] - 1) * 100 for j in js if u[j] and AC[t, j] == AC[t, j] and AC[t - k, j] == AC[t - k, j]]
            if len(xs) >= 4: out[g] = sum(xs) / len(xs)
        return out
    def rank(v): return {g: i + 1 for i, g in enumerate(sorted(v, key=lambda g: (-v[g], g)))}
    def mkt60(t):
        u = U(t); xs = [(AC[t, j] / AC[t - 60, j] - 1) * 100 for j in range(N) if u[j] and AC[t, j] == AC[t, j] and AC[t - 60, j] == AC[t - 60, j]]
        return sum(xs) / len(xs)
    L = G["levels"]
    # latest snapshot vs cloud_groups.json
    tl = T - 1; nb = 0; ng = 0
    for lv in ("sector", "industry", "sub_industry", "theme"):
        cg = {r["name"]: r for r in CG["levels"][lv]["rows"]}
        for g, r in cg.items():
            ng += 1; h = L[lv]["rows"].get(g)
            if h is None or h["latest"] is None: nb += 1; continue
            w = h["weekly"]
            if not (w["ret20_pct"][-1] == r["ret_20d_pct"] and w["rank20"][-1] == r["rank"] and w["members"][-1] == r["members_liquid"] and
                    h["latest"]["members"] == r["liquid_symbols"] and w["above50_pct"][-1] == r["above_50d_pct"] and w["ret60_pct"][-1] == r["ret_60d_pct"]):
                nb += 1; print("     differs", lv, g)
        extra = [g for g, h in L[lv]["rows"].items() if h["latest"] is not None and g not in cg]
        nb += len(extra)
    chk(f"latest snapshot equals cloud_groups.json ({ng} groups): groups that differ", 0, nb)
    chk("groups in cloud_groups.json", 148, ng)
    # 12 groups x 6 weeks: ret20 / ret60 / ranks with plain loops
    pick = [("sector", g) for g in sorted(L["sector"]["rows"])[:3]] + [("industry", g) for g in sorted(L["industry"]["rows"])[::12][:3]] + \
           [("sub_industry", g) for g in sorted(L["sub_industry"]["rows"])[::20][:3]] + [("theme", g) for g in sorted(L["theme"]["rows"])[:3]]
    wsel = [0, 5, 10, 15, 20, 25]; bad = 0; n = 0
    for wi in wsel:
        t = snaps[-26 + wi] if wi < 25 else snaps[-1]
        for lv in {x for x, _ in pick}:
            r20, r60 = gret(t, 20, lv), gret(t, 60, lv); k20, k60 = rank(r20), rank(r60)
            for lv2, g in pick:
                if lv2 != lv: continue
                w = L[lv]["rows"][g]["weekly"]; n += 1
                mine = (None if g not in r20 else round(r20[g], 2), k20.get(g), None if g not in r60 else round(r60[g], 2), k60.get(g))
                theirs = (w["ret20_pct"][wi], w["rank20"][wi], w["ret60_pct"][wi], w["rank60"][wi])
                if any((a is None) != (b is None) or (a is not None and abs(a - b) > 0.0101) for a, b in zip(mine, theirs)): bad += 1; print("     differs", lv, g, d[t], mine, theirs)
    chk(f"12 groups x 6 weeks ret20/rank20/ret60/rank60 cells that differ (of {n})", 0, bad)
    # rank climbs
    def climbs(lv):
        rows = L[lv]["rows"]; return sorted(((h["rank20_change_12_weeks"], g) for g, h in rows.items() if h["rank20_change_12_weeks"] is not None), reverse=True)[:4]
    for lv in ("industry", "sub_industry", "sector", "theme"): print(f"  top rank climbs (12 weeks) {lv}: {climbs(lv)}")
    tq = snaps[-1]; t12 = snaps[-13]
    for lv, g, claim in (("industry", "Cement & Cement Products", 36), ("theme", "PSU Banks", 10), ("theme", "Railways", 7), ("theme", "Capital Markets", 7)):
        gg = next((x for x in L[lv]["rows"] if x.lower().startswith(g.lower()[:6])), None)
        if gg is None: print("     not found", lv, g); continue
        a, b = rank(gret(t12, 20, lv)), rank(gret(tq, 20, lv))
        chk(f"rank climb {lv} '{gg}' (own: rank 12 weeks ago - latest)", L[lv]["rows"][gg]["rank20_change_12_weeks"], (a.get(gg) - b.get(gg)) if gg in a and gg in b else None)
    # rotation 10 groups x 5 weeks
    rot = [(lv, g) for lv, g in pick[:10]]; bad = 0; mk = {}
    for wi in (4, 10, 16, 22, 25):
        t = snaps[4 + wi]; t4 = snaps[wi]
        for tt in (t, t4):
            if tt not in mk: mk[tt] = mkt60(tt)
        for lv, g in rot:
            a, b = gret(t, 60, lv), gret(t4, 60, lv)
            rs = round(a[g] - mk[t], 2) if g in a else None; rs4 = (a and g in b) and (b[g] - mk[t4])
            mom = round((a[g] - mk[t]) - (b[g] - mk[t4]), 2) if (g in a and g in b) else None
            q = None if rs is None or mom is None else ("leading" if rs > 0 and mom > 0 else "fading" if rs > 0 else "improving" if mom > 0 else "lagging")
            w = L[lv]["rows"][g]["weekly"]
            if not ((rs is None and w["rel_strength"][wi] is None) or (rs is not None and w["rel_strength"][wi] is not None and abs(rs - w["rel_strength"][wi]) <= 0.0101)) or \
               not ((mom is None and w["momentum"][wi] is None) or (mom is not None and w["momentum"][wi] is not None and abs(mom - w["momentum"][wi]) <= 0.0101)) or q != w["quadrant"][wi]:
                bad += 1; print("     rotation differs", lv, g, d[t], (rs, mom, q), (w["rel_strength"][wi], w["momentum"][wi], w["quadrant"][wi]))
    chk("rotation: 10 groups x 5 weeks (rel strength, momentum, quarter) that differ", 0, bad)
    chk("market ret60 latest", G["market"]["ret60_pct"][-1], round(mkt60(snaps[-1]), 2), 0.0101)
    # quadrant counts (from the payload's own rows vs its summary, plus the claimed counts)
    for lv, claim in (("sector", (3, 3, 4, 1)), ("industry", (11, 8, 11, 13)), ("sub_industry", (16, 13, 20, 26)), ("theme", (2, 4, 4, 1))):
        q = {}
        for h in L[lv]["rows"].values():
            w = h["weekly"]["quadrant"][-1]
            if w: q[w] = q.get(w, 0) + 1
        mine = tuple(q.get(k, 0) for k in ("leading", "fading", "lagging", "improving"))
        print(f"  quadrants {lv}: payload summary {L[lv]['quadrants_latest']}, recounted (leading, fading, lagging, improving) {mine}, brief {claim}")
        chk(f"quadrant summary {lv} equals recount", True, q == L[lv]["quadrants_latest"])
    # members and turnover for 5 groups vs raw rows
    special = {e["date"] for e in json.loads((DATA / "special_sessions.json").read_text(encoding="utf-8"))["sessions"] if e.get("volume_excluded", True)}
    raw = {}
    fn = Path(os.environ["BHAV"]) / f"sec_bhavdata_full_{d[-1][8:10]}{d[-1][5:7]}{d[-1][:4]}.csv"
    with open(fn, newline="") as fh:
        for row in csv.DictReader(fh):
            row = {k.strip(): (v or "").strip() for k, v in row.items()}
            if row.get("SERIES") in ("EQ", "BE", "BZ", "SM", "ST"): raw.setdefault(row["SYMBOL"], row)
    u = U(tl); bad = 0
    vs = [x for x in range(tl, -1, -1) if d[x] not in special][:20]
    print(f"  turnover normal sessions: {d[min(vs)]}..{d[max(vs)]}, special sessions inside that span skipped: {[x for x in special if d[min(vs)] <= x <= d[max(vs)]]}")
    for lv, g in (("sector", sorted(L["sector"]["rows"])[0]), ("industry", sorted(L["industry"]["rows"])[5]), ("sub_industry", sorted(L["sub_industry"]["rows"])[7]),
                  ("theme", "Railways" if "Railways" in L["theme"]["rows"] else sorted(L["theme"]["rows"])[1]), ("theme", sorted(L["theme"]["rows"])[-1])):
        h = L[lv]["rows"][g]
        if h["latest"] is None: continue
        mem = sorted(P.syms[j] for j in GM[lv][g] if u[j])
        if mem != h["latest"]["members"]: bad += 1; print("     members differ", lv, g)
        tot = 0.0
        for s in mem:
            j = ix[s]; st = G["stocks"][s]; rw = raw.get(s)
            to_raw = float(rw["TURNOVER_LACS"]) / 100 if rw else None; tot += to_raw or 0
            r1 = (float(rw["CLOSE_PRICE"]) / float(rw["PREV_CLOSE"]) - 1) * 100 if rw else None
            med = float(np.nanmedian([P.TO[x, j] for x in vs])) / 100
            r5 = (AC[tl, j] / AC[tl - 5, j] - 1) * 100; r20 = (AC[tl, j] / AC[tl - 20, j] - 1) * 100
            if not (abs(st["turnover_today_cr"] - to_raw) <= 0.0101 and abs(st["ret_1d_pct"] - r1) <= 0.0101 and abs(st["turnover_20d_median_cr"] - med) <= 0.0101
                    and abs(st["ret_5d_pct"] - r5) <= 0.0101 and abs(st["ret_20d_pct"] - r20) <= 0.0101):
                bad += 1; print("     stock differs", s, st, (to_raw, r1, med, r5, r20))
        if abs(h["latest"]["turnover_today_cr"] - tot) > 0.02 * max(1, len(mem)): bad += 1; print("     group turnover differs", g, h["latest"]["turnover_today_cr"], tot)
    chk("5 groups: members, per-stock 1/5/20-session moves, turnover today (raw file) and 20-session normal that differ", 0, bad)
    mto = sum(float(raw[P.syms[j]]["TURNOVER_LACS"]) / 100 for j in np.where(u)[0] if P.syms[j] in raw)
    chk("market turnover today, Rs crore (raw file rows of the universe)", G["market"]["turnover_today_cr"], round(mto, 2), 0.5)
    chk("universe stocks today", G["market"]["universe_stocks_today"], int(u.sum()))
    for lv in L: chk(f"membership-as-of note on level {lv}", True, bool(L[lv]["membership"].get("as_of")) and "every past week" in L[lv]["membership"]["rule"])


# ================================================================================================ descriptive-only and sizes
WORDS = ("edge", "proven", "buy ", "sell ", "avoid", "should", "best ", "winner", "tier", "makes money", "beats", "recommend", "strong buy", "lead ")
def audit_words(args):
    print("\n[7] descriptive only")
    for fn in (args.shapes, args.groups, str(ROOT / "design" / "V3_DATA_FIELD_GUIDE_2026-11-16.md")):
        txt = Path(fn).read_text(encoding="utf-8"); low = txt.lower()
        hits = {w: low.count(w) for w in WORDS if w in low}
        print(f"  {Path(fn).name}: {Path(fn).stat().st_size:,} bytes; word hits {hits}")
        for w in hits:
            i = low.find(w); print(f"     '{w}': ...{txt[max(0, i - 80):i + 60]!r}...")
    for fn in (args.shapes, args.groups):
        m = json.loads(Path(fn).read_text(encoding="utf-8"))["_meta"]; print(f"  {Path(fn).name} what_this_is_not: {m.get('what_this_is_not') or m.get('not_this')}")


def main():
    ap = argparse.ArgumentParser(); ap.add_argument("--shapes", default=str(PUB / "outcome_shapes.json")); ap.add_argument("--groups", default=str(PUB / "group_history.json"))
    ap.add_argument("--cloud-groups", default=str(PUB / "cloud_groups.json")); ap.add_argument("--out", default=None)
    ap.add_argument("--part", default="all"); ap.add_argument("--cuts", default="2025-12-15,2026-06-01"); a = ap.parse_args()
    os.environ.setdefault("STALK_UNTIL", "2026-11-13")
    if a.part in ("all", "words"): audit_words(a)
    if a.part in ("all", "groups"): audit_groups(a)
    if a.part in ("all", "shapes"):
        R = audit_shapes(a); audit_cuts(R, a.cuts.split(","))
    if a.part == "cuts":
        import panel_fixed as PF
        J = json.loads((DATA / "asym_map.json").read_text(encoding="utf-8")); FSET = set(J["_meta"]["universe"]["fund_symbol_lists"]["rule_list"])
        P = PF.load_panel(); d = [str(x) for x in P.dates]; only = set()
        for c in a.cuts.split(","): k = d.index(c); only |= {k, k - 1}
        R = run_pass(P, np.array([s in FSET for s in P.syms]), only=only); del P; audit_cuts(R, a.cuts.split(","))
    print(f"\nAUDIT: {sum(ok for _, ok in RES)} of {len(RES)} checks PASS" + ("" if all(ok for _, ok in RES) else "  -- FAILURES: " + "; ".join(n for n, ok in RES if not ok)))
    OUT["checks"] = {"pass": sum(ok for _, ok in RES), "total": len(RES), "failed": [n for n, ok in RES if not ok]}
    if a.out: Path(a.out).write_text(json.dumps(OUT, indent=1, default=str), encoding="utf-8")
    return 0 if all(ok for _, ok in RES) else 1


if __name__ == "__main__":
    sys.exit(main())
