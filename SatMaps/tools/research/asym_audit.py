#!/usr/bin/env python3
"""Independent audit of the asymmetry map (13 Nov 2026). Recomputes the audited numbers of design/data/asym_map.json with its own
plain per-trade loops; it does NOT import asym_core.py or asym_map.py. Uses only the audited loader (stalk_core.load_panel) and
score_day (liquidity, normal day, strength, below-high, 3-day span, market state).

Definitions (from the audit brief; details the brief left open were taken from asym_core.py's header and are listed in the
printed "details" block):
  signal sessions t = 126 .. T-42 (days score_day cannot score are skipped); entry = adjusted open of t+1 (e); risk r = entry - stop;
  universe = score_day(t)["liq"] minus fund-like (median of (high - low) / close over rows max(0, t-249) .. t under 0.004, rows <= t only);
  not fillable = NaN open or NaN close on e, NaN normal day, or high == low on e.
  ADR1 stop = entry x (1 - adr/100). LOW3 stop = lowest low of t-2..t; risk under 0.5 normal days -> widened to 0.5 normal days
  (an open at or under the raw stop included); risk over 2.5 normal days (raw stop) -> trade dropped.
  Walk bars u = e .. e+39, skipping bars with no close. Per bar: open <= stop -> out at the open; open >= target -> target reached;
  low <= stop -> out at the stop (stop first when the same bar's high also reaches the target); else high >= target -> reached.
  HALF3_TRAIL: half sold at +3R (open if the open is at or above it, else the level); stop exits the rest (or all before +3R);
  after a close >= +2R, from the next bar the stop = max(stop, lowest low of the 5 store sessions before the bar); mark the rest
  at the last close in the walk. Net = gross - 0.004 x entry / r.
  Excess = mean over the row's days of (row's mean net R that day - mean net R of every valid universe trade that day, same stop).
Usage: BHAV=<folder> python3 tools/research/asym_audit.py
"""
import json, subprocess, sys
from pathlib import Path
import numpy as np
ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "web" / "tools"))
from stalk_core import load_panel, score_day
import warnings
warnings.simplefilter("ignore", RuntimeWarning)

T_FIRST, H, COST = 126, 40, 0.004
TOL_RATE, TOL_R = 0.05, 0.005          # rates in percentage points, R means in R; counts exact
results = []


def report(name, claimed, mine, kind):
    if kind == "count": ok = int(claimed) == int(mine); tol = "exact"
    elif kind == "rate": ok = abs(claimed - mine) <= TOL_RATE + 1e-9; tol = f"+-{TOL_RATE} pp"
    elif kind == "r": ok = abs(claimed - mine) <= TOL_R + 1e-9; tol = f"+-{TOL_R} R"
    else: ok = bool(mine); tol = kind
    results.append(ok)
    fm = (lambda v: f"{v:,}" if kind == "count" else f"{v:.4f}") if kind in ("count", "rate", "r") else str
    print(f"  {'PASS' if ok else 'FAIL'}  {name:62} claimed {fm(claimed):>12}  mine {fm(mine):>12}  ({tol})")


def walk(O, Hh, L, C, e, last, entry, stop, tgt):
    """first passage to tgt before stop. Returns (hit_code, hit_literal, stopped, t_exit). hit_literal does not count a target
    reached at the open of a bar whose low then reaches the stop (the brief's literal wording)."""
    hit = False
    for u in range(e, last + 1):
        c = C[u]
        if c != c: continue
        before = hit; o = O[u]
        if o == o:
            if o <= stop: return hit, hit, True, u - e
            if o >= tgt: hit = True
        if L[u] <= stop: return hit, before, True, u - e
        if Hh[u] >= tgt: hit = True
    return hit, hit, False, None


def half3_trail(O, Hh, L, C, e, last, entry, stop):
    r = entry - stop; tgt = entry + 3 * r; cur = stop; trail = False; half = False; got = 0.0; lastc = entry
    def out(px):
        x = (px - entry) / r
        return 0.5 * got + 0.5 * x if half else x
    for u in range(e, last + 1):
        c = C[u]
        if c != c: continue
        if trail:
            lows = [x for x in L[max(0, u - 5):u] if x == x]
            if lows: cur = max(cur, min(lows))
        o = O[u]
        if o == o:
            if o <= cur: return out(o)
            if not half and o >= tgt: half = True; got = (o - entry) / r
        if L[u] <= cur: return out(cur)
        if not half and Hh[u] >= tgt: half = True; got = 3.0
        if c >= entry + 2 * r: trail = True
        lastc = c
    return out(lastc)


def my_boot(xs, n=2000, block=10, seed=777):
    xs = np.asarray(xs, float); m = xs.size; rng = np.random.default_rng(seed); means = np.empty(n)
    nb = -(-m // block)
    for i in range(n):
        idx = []
        for s in rng.integers(0, m - block + 1, nb): idx.extend(range(s, s + block))
        means[i] = xs[idx[:m]].mean()
    return float(xs.mean()), float(np.percentile(means, 5)), float(np.percentile(means, 95))


def main():
    J = json.loads((ROOT / "design" / "data" / "asym_map.json").read_text(encoding="utf-8")); M = J["_meta"]; ROWS = {r["id"]: r for r in J["rows"]}
    P = load_panel(); T, N = P.T, P.N; T_LAST = T - 42
    AO, AH, AL, AC = P.AO, P.AH, P.AL, P.AC
    Oc, Hc, Lc, Cc = (X.T.tolist() for X in (AO, AH, AL, AC))           # per-stock python lists for the plain loops
    first = np.array([int(np.argmax(np.isfinite(P.C[:, j]))) if np.isfinite(P.C[:, j]).any() else T for j in range(N)])
    rng_all = (AH - AL) / AC
    tr = {k: [] for k in ("t", "j", "a_ok", "a_hit", "a_hit_lit", "l_ok", "l_hit", "l_st3", "l_net", "l_gross", "ty", "state", "ret5", "rs", "coil")}
    fund_days = 0; skipped = 0; win_days = []
    print("audit: walking every universe stock-day ...", flush=True)
    for t in range(T_FIRST, T_LAST + 1):
        S = score_day(P, t)
        if S is None: skipped += 1; continue
        win_days.append(t)
        w0 = max(0, t - 249)
        med = np.nanmedian(rng_all[w0:t + 1], axis=0)                     # rows <= t only
        fund = np.isfinite(med) & (med < 0.004)
        fund_days += int((S["liq"] & fund).sum())
        js = np.where(S["liq"] & ~fund)[0]; e = t + 1; last = min(e + H - 1, T - 1)
        adr, rs, below, coil = S["adr"], S["rs"], S["below"], S["coil"]
        hi120 = (AC[t] / np.nanmax(AH[t - 119:t + 1], axis=0) - 1) * 100; r20 = (AC[t] / AC[t - 20] - 1) * 100; ret5 = (AC[t] / AC[t - 5] - 1) * 100
        st_code = ["rising", "choppy", "falling"].index(S["state"])
        for j in js:
            j = int(j); en = AO[e, j]; a = adr[j]
            if not (np.isfinite(en) and np.isfinite(AC[e, j]) and np.isfinite(a)) or AH[e, j] == AL[e, j]: continue
            # type on the evening of t
            if t - first[j] <= 120: ty = 0
            elif hi120[j] <= -30 and rs[j] < 50: ty = 1
            elif r20[j] >= 20 or (rs[j] >= 90 and below[j] <= 0): ty = 2
            elif rs[j] >= 70 and 0 < below[j] <= 3: ty = 3
            elif rs[j] >= 70 and below[j] > 3: ty = 4
            else: ty = 5
            O, Hh, L, C = Oc[j], Hc[j], Lc[j], Cc[j]
            # ADR1
            sa = en * (1 - a / 100)
            h_, hl_, _, _ = walk(O, Hh, L, C, e, last, en, sa, en + 3 * (en - sa))
            # LOW3
            lows = [x for x in (L[t - 2], L[t - 1], L[t]) if x == x]
            l_ok = False; l_hit = False; st3 = False; net = np.nan; gross = np.nan
            if lows:
                s0 = min(lows); risk = (en - s0) / en * 100
                if risk <= 2.5 * a:
                    s = en * (1 - 0.5 * a / 100) if risk < 0.5 * a else s0
                    if en - s > 0:
                        l_ok = True; r = en - s
                        l_hit, _, stp, tx = walk(O, Hh, L, C, e, last, en, s, en + 3 * r)
                        st3 = stp and tx <= 2
                        gross = half3_trail(O, Hh, L, C, e, last, en, s); net = gross - COST * en / r
            for k, v in (("t", t), ("j", j), ("a_ok", True), ("a_hit", h_), ("a_hit_lit", hl_), ("l_ok", l_ok), ("l_hit", l_hit), ("l_st3", st3), ("l_net", net), ("l_gross", gross),
                         ("ty", ty), ("state", st_code), ("ret5", ret5[j]), ("rs", rs[j]), ("coil", coil[j])): tr[k].append(v)
    X = {k: np.array(v) for k, v in tr.items()}
    L3 = X["l_ok"]; tt = X["t"]
    # per-day base mean net R (LOW3, HALF3_TRAIL)
    base_day = {}
    for t in win_days:
        m = L3 & (tt == t)
        if m.any(): base_day[t] = float(X["l_net"][m].mean())

    def row(sel):
        s = sel & L3; days = sorted(set(tt[s].tolist()))
        dm = {d: float(X["l_net"][s & (tt == d)].mean()) for d in days}
        ex = [dm[d] - base_day[d] for d in days]
        return {"n": int(s.sum()), "p3": 100 * float(X["l_hit"][s].mean()), "st3": 100 * float(X["l_st3"][s].mean()), "net_tw": float(X["l_net"][s].mean()),
                "net_dw": float(np.mean(list(dm.values()))), "excess": float(np.mean(ex)), "days": len(days), "ex_series": ex}

    print(f"\nwindow {P.dates[T_FIRST]} .. {P.dates[T_LAST]}: {len(win_days)} signal days scored, {skipped} not scored")
    print("\n[universe] fund-like filter (my implementation, rows <= t only)")
    report("fund-like stock-days removed in the window", M["universe"]["fund_like_excluded_stock_days_in_window"], fund_days, "count")
    report("signal days", M["window"]["signal_days"], len(win_days), "count")

    print("\n[1] BASE, ADR1 stop")
    b = J["base"]["NEXT_OPEN|ADR1"]
    report("BASE ADR1 n", b["n"], int(X["a_ok"].sum()), "count")
    report("BASE ADR1 P(+3R) %", b["p_hit_pct"]["3R"], 100 * float(X["a_hit"].mean()), "rate")
    print(f"        (brief's literal wording, open-gap target on a stop bar counted as stop: {100 * float(X['a_hit_lit'].mean()):.4f}%; "
          f"trades that differ: {int((X['a_hit'] != X['a_hit_lit']).sum())})")

    print("\n[4] BASE, LOW3 stop")
    b = J["base"]["NEXT_OPEN|LOW3"]
    report("BASE LOW3 n", b["n"], int(L3.sum()), "count")
    report("BASE LOW3 P(+3R) %", b["p_hit_pct"]["3R"], 100 * float(X["l_hit"][L3].mean()), "rate")
    report("BASE LOW3 stopped within 3 sessions %", b["stopped_within_3_pct"], 100 * float(X["l_st3"][L3].mean()), "rate")
    report("BASE LOW3 net HALF3_TRAIL (trade-weighted) R", b["net_mean_r"]["HALF3_TRAIL"], float(X["l_net"][L3].mean()), "r")
    report("BASE LOW3 net HALF3_TRAIL (day-weighted) R", b["day_weighted_net_mean_r"]["HALF3_TRAIL"], float(np.mean([base_day[t] for t in win_days])), "r")

    print("\n[2] all stocks with a 5-session move of 20%+, LOW3 stop, HALF3_TRAIL")
    jr = ROWS["D|ALL|ret5_pct|20..999|LOW3"]; r2 = row(np.isfinite(X["ret5"]) & (X["ret5"] >= 20))
    report("n", jr["n"], r2["n"], "count"); report("days", jr["days"], r2["days"], "count")
    report("day-weighted excess over BASE R", jr["excess"]["HALF3_TRAIL"]["mean"], r2["excess"], "r")
    report("own day-weighted net R", jr["day_weighted_net_mean_r"]["HALF3_TRAIL"], r2["net_dw"], "r")
    report("own trade-weighted net R", jr["net_mean_r"]["HALF3_TRAIL"], r2["net_tw"], "r")

    print("\n[3] NEAR_HIGH in a rising market, LOW3 stop")
    jr = ROWS["B|NEAR_HIGH|rising|LOW3"]; r3 = row((X["ty"] == 3) & (X["state"] == 0))
    report("n", jr["n"], r3["n"], "count"); report("days", jr["days"], r3["days"], "count")
    report("P(+3R) %", jr["p_hit_pct"]["3R"], r3["p3"], "rate")
    report("trade-weighted net HALF3_TRAIL R", jr["net_mean_r"]["HALF3_TRAIL"], r3["net_tw"], "r")
    report("day-weighted excess over BASE R", jr["excess"]["HALF3_TRAIL"]["mean"], r3["excess"], "r")
    print("    all 18 type x state cells (LOW3):")
    names = ["YOUNG", "BOUNCE", "IN_MOTION", "NEAR_HIGH", "PULLBACK", "QUIET"]
    for a, tn in enumerate(names):
        for s_, sn in enumerate(["rising", "choppy", "falling"]):
            jr = ROWS[f"B|{tn}|{sn}|LOW3"]; rr = row((X["ty"] == a) & (X["state"] == s_))
            report(f"cell {tn}|{sn} n", jr["n"], rr["n"], "count")

    print("\n[5] tightness: 3-day span in normal days (score_day coil), LOW3 stop")
    fin = np.isfinite(X["coil"])
    for rid, sel in (("D|ALL|coil3|0..0.8|LOW3", fin & (X["coil"] < 0.8)), ("D|ALL|coil3|1.8..99|LOW3", fin & (X["coil"] >= 1.8))):
        jr = ROWS[rid]; rr = row(sel)
        report(f"{rid} n", jr["n"], rr["n"], "count"); report(f"{rid} P(+3R) %", jr["p_hit_pct"]["3R"], rr["p3"], "rate")
        report(f"{rid} stopped within 3 %", jr["stopped_within_3_pct"], rr["st3"], "rate")
        report(f"{rid} trade-weighted net R", jr["net_mean_r"]["HALF3_TRAIL"], rr["net_tw"], "r")
        report(f"{rid} day-weighted net R", jr["day_weighted_net_mean_r"]["HALF3_TRAIL"], rr["net_dw"], "r")

    print("\n[6] strength 95+ (all stocks), LOW3 stop")
    jr = ROWS["D|ALL|rs63|95..101|LOW3"]; r6 = row(np.isfinite(X["rs"]) & (X["rs"] >= 95))
    report("n", jr["n"], r6["n"], "count")
    report("day-weighted excess R", jr["excess"]["HALF3_TRAIL"]["mean"], r6["excess"], "r")
    m, lo, hi = my_boot(r6["ex_series"])
    print(f"        my block bootstrap (10-session blocks, 2,000 draws, seed 777): {m:+.4f} ({lo:+.4f} to {hi:+.4f}); claimed "
          f"{jr['excess']['HALF3_TRAIL']['mean']:+.4f} ({jr['excess']['HALF3_TRAIL']['lo']:+.4f} to {jr['excess']['HALF3_TRAIL']['hi']:+.4f})")
    report("90% range clears zero on both sides' bootstraps", "lo > 0", lo > 0 and jr["excess"]["HALF3_TRAIL"]["lo"] > 0, "same sign")
    report("range ends within 0.05R of the claimed ends", "", abs(lo - jr["excess"]["HALF3_TRAIL"]["lo"]) <= 0.05 and abs(hi - jr["excess"]["HALF3_TRAIL"]["hi"]) <= 0.05, "+-0.05 R")

    print("\n[stats] BH q-values and the pass rule, recomputed from the JSON's own p-values")
    fam = [r for r in J["rows"] if r["primary_family"] and r.get("tested")]
    ps = np.array([r["excess"]["HALF3_TRAIL"]["p"] for r in fam]); m_ = ps.size
    order = sorted(range(m_), key=lambda i: ps[i]); q = [0.0] * m_; run = 1.0
    for rank in range(m_, 0, -1):
        i = order[rank - 1]; run = min(run, ps[i] * m_ / rank); q[i] = min(run, 1.0)
    report("family size (tested primary rows)", M["rows_tested_in_bh_family"], m_, "count")
    worst = max(abs(q[i] - fam[i]["q"]) for i in range(m_))
    report("max |q mine - q JSON| over the family (JSON rounds to 4 dp)", 0.0, worst, "r")
    for rid in ("D|ALL|ret5_pct|20..999|LOW3", "B|NEAR_HIGH|rising|LOW3", "D|ALL|rs63|95..101|LOW3", "B|YOUNG|falling|LOW3", "C|GATED|own:MID"):
        i = next(k for k, r in enumerate(fam) if r["id"] == rid)
        print(f"        {rid:36} p {ps[i]:.4f} rank {sorted(ps.tolist()).index(ps[i]) + 1} of {m_}: q mine {q[i]:.4f}, JSON {fam[i]['q']}")
    passing = []
    for r in fam:
        late = r["excess_late"].get("mean")
        ok = (r["day_net_mean_r_primary_exit"]["mean"] > r["null_gross_mean_r_primary_exit"]) and r["excess"]["HALF3_TRAIL"]["lo"] > 0 and r["q"] <= 0.10 and late is not None and late >= 0
        if ok: passing.append(r["id"])
    report("rows passing the written rule (from the JSON's fields)", len(M["passing_rows"]), len(passing), "count")
    report("same passing set", "", set(passing) == set(M["passing_rows"]), "set equality")
    own_clear = [i for i in passing if ROWS[i]["day_net_mean_r_primary_exit"]["lo"] > 0]
    print(f"        passing rows whose own day-weighted net R range is clear of zero: {own_clear}")

    print("\n[ledger] paper_ledger.json vs the committed version")
    old = json.loads(subprocess.run(["git", "show", "HEAD:SatMaps/design/data/paper_ledger.json"], cwd=ROOT, capture_output=True, text=True, check=True).stdout)
    new = json.loads((ROOT / "design" / "data" / "paper_ledger.json").read_text(encoding="utf-8"))
    key = lambda r: (r["engine"], r["sym"], r["signal_date"]); nk = {key(r): r for r in new["rows"]}
    missing = [k for k in (key(r) for r in old["rows"]) if k not in nk]
    changed = [(key(r), f) for r in old["rows"] if key(r) in nk for f, v in r.items() if nk[key(r)].get(f) != v and r["status"] in ("closed", "no entry")]
    open_changed = [(key(r), f) for r in old["rows"] if key(r) in nk and r["status"] not in ("closed", "no entry") for f, v in r.items() if nk[key(r)].get(f, "<gone>") != v]
    gone_fields = [(key(r), f) for r in old["rows"] if key(r) in nk for f in r if f not in nk[key(r)]]
    report("old rows still present (missing count)", 0, len(missing), "count")
    report("finished rows with a changed field", 0, len(changed), "count")
    report("old fields removed from any row", 0, len(gone_fields), "count")
    print(f"        rows: old {len(old['rows'])}, new {len(new['rows'])}; open/waiting rows re-marked (allowed by design): {len(open_changed)} field changes")
    ent = [r for r in new["rows"] if "risk_pct" in r][:2]
    for r in ent:
        rk = (r["entry"] - r["stop"]) / r["entry"] * 100
        report(f"risk_pct {r['sym']} {r['signal_date']}", r["risk_pct"], round(rk, 3), "r")
        report(f"r_now {r['sym']} {r['signal_date']}", r["r_now"], round(r["ret_pct"] / rk, 3), "r")

    print("\n[board] asym_board.json names vs passing rows and tonight's type / state")
    bd = json.loads((ROOT / "web" / "public" / "data" / "asym_board.json").read_text(encoding="utf-8"))
    t = T - 1; S = score_day(P, t); state = S["state"]
    hi120 = (AC[t] / np.nanmax(AH[t - 119:t + 1], axis=0) - 1) * 100; r20 = (AC[t] / AC[t - 20] - 1) * 100; rs, below = S["rs"], S["below"]
    def ty_of(j):
        if t - first[j] <= 120: return 0
        if hi120[j] <= -30 and rs[j] < 50: return 1
        if r20[j] >= 20 or (rs[j] >= 90 and below[j] <= 0): return 2
        if rs[j] >= 70 and 0 < below[j] <= 3: return 3
        if rs[j] >= 70 and below[j] > 3: return 4
        return 5
    sidx = {s: i for i, s in enumerate(P.syms)}; bad = []
    tv = {"rs63": rs, "close_in_range": P.cir[t], "below_adr": below, "ret5_pct": (AC[t] / AC[t - 5] - 1) * 100}
    for c in bd["board"]:
        j = sidx[c["sym"]]; myty = names[ty_of(j)]
        if c["type"] != myty or c["market"] != state: bad.append((c["sym"], "type/state", c["type"], myty, c["market"], state))
        for rid in c["passing_rows"]:
            if rid not in M["passing_rows"]: bad.append((c["sym"], "row not passing", rid)); continue
            sl = ROWS[rid]["select"]
            if sl["kind"] == "cell": ok = sl["type"] == myty and sl["state"] == state
            elif sl["kind"] == "trait":
                x = tv[sl["trait"]][j]; ok = (sl["universe"] in ("ALL", myty)) and np.isfinite(x) and (sl["first"] or x >= sl["lo"]) and (sl["last"] or x < sl["hi"])
            else: ok = False
            if not ok: bad.append((c["sym"], "not a member", rid))
        if c["cell_record"] and c["cell_record"]["row"] != f"B|{myty}|{state}|LOW3": bad.append((c["sym"], "cell record", c["cell_record"]["row"]))
    report(f"board names checked: {len(bd['board'])}; mismatches", 0, len(bad), "count")
    for x in bad[:10]: print("        ", x)
    etf_like = [c["sym"] for c in bd["board"] + bd["geometry"] if c["sym"].endswith(("BEES", "ETF", "IETF")) or c["sym"] in ("MONQ50", "MON100", "MAFANG", "MASPTOP50")]
    print(f"        ETF-like symbols on the board or geometry list (index ETFs are not excluded in the cloud copy): {sorted(set(etf_like)) or 'none'}")

    print(f"\nAUDIT: {sum(results)} of {len(results)} checks PASS" + ("" if all(results) else "  -- FAILURES ABOVE"))
    return 0 if all(results) else 1


if __name__ == "__main__":
    sys.exit(main())
