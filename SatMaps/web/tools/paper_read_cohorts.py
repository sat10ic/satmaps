#!/usr/bin/env python3
"""Forward paper: each lane's registered read, and the same read on its SEASONED cohort (16 Nov 2026). READ ONLY: writes no ledger.

REGISTERED RULE (design/PAPER_READ_COHORTS_PREREG_2026-11-16.md, written 2026-11-15T14:15Z, before any lane had a closed trade: on the
2026-11-13 session every lane of paper_ledger.json (52 rows), paper_ledger_asym.json (84 rows), paper_ledger_who.json (0 rows) and
paper_ledger_wave.json (0 rows) has 0 closed trades):
 1. Liquid age of a row = evenings in the liquid list strictly before its signal evening (web/tools/liquid_age.py: explosion_core.universe_mask
    on stalk_core.score_day, prices from panel_fixed.load_panel). Seasoned = liquid age >= 20. A row whose symbol or evening is not in the
    panel has no age and is not seasoned.
 2. The registered read is computed exactly as the ledger registers it: paper_ledger_who.read and paper_ledger_wave.read_lane are imported
    and called unchanged; the three-rule and asym ledgers' read-rule text is implemented here (first 30 forward trades to close; whichever
    first of the 60th closed picked / 200th closed trade), and every read figure their summaries print must be reproduced, or the run stops.
 3. The seasoned read is taken at the same moment, on the same cohort of trades, keeping only seasoned rows, with the same statistics and
    pass conditions (wave candidates: the reference cohort restricted to seasoned rows too). A range that cannot be formed (fewer than 20
    signal evenings) is not passed. It does not wait for a count of its own.
 4. Verdict: "not read yet" / "supported" (BOTH pass) / "passes on newly-liquid entries only" (registered passes, seasoned does not) /
    "not supported" (registered fails); wave reference lanes and VOL_TRAIL "reported, not judged". The ledgers' own words are unchanged.
Output: web/public/data/paper_read_cohorts.json and an identical design/data/paper_read_cohorts.json, byte-stable (no clock in it).
Additive (16 Nov 2026, design/PAPER_PORTFOLIOS_PREREG_2026-11-16.md part C): when present, paper_portfolio_leaders.json adds the key
"portfolios" (each portfolio's registered kill-check state and counters; no per-lane 60-trade read) and paper_ledger_results.json adds
"results_lane" (its registered read, reproduced by paper_ledger_results.read_lane, with the seasoned read); _meta gains "new_ledgers".
No existing field changes; with neither file present the output is as before.
Usage, from SatMaps/, after the ledgers: BHAV=<folder> python3 web/tools/paper_read_cohorts.py      Test: python3 web/tools/test_paper_read_cohorts.py
"""
import hashlib, json, sys, warnings
from pathlib import Path
import numpy as np
H = Path(__file__).resolve().parent; sys.path.insert(0, str(H))
ROOT = H.parents[1]
PUB, DATA = ROOT / "web" / "public" / "data", ROOT / "design" / "data"
OUT, KEEP = PUB / "paper_read_cohorts.json", DATA / "paper_read_cohorts.json"
PREREG = ROOT / "design" / "PAPER_READ_COHORTS_PREREG_2026-11-16.md"
LEDGERS = ("paper_ledger", "paper_ledger_asym", "paper_ledger_who", "paper_ledger_wave")
SEASONED_AT = 20
READ_AT_3RULE, ASYM_PICKED, ASYM_ALL = 30, 60, 200
NOT_YET, SUPPORTED, NEW_ONLY, NOT_SUP, REPORTED = "not read yet", "supported", "passes on newly-liquid entries only", "not supported", "reported, not judged"


def md5(p): return hashlib.md5(Path(p).read_bytes()).hexdigest()


def r4(x): return None if x is None else round(float(x), 4)


def boot(xs):
    import asym_core as A
    return A.boot(xs)


def day_means(rows, key):
    d = {}
    for r in rows:
        if r.get(key) is not None: d.setdefault(r["signal_date"], []).append(r[key])
    return {k: float(np.mean(v)) for k, v in sorted(d.items())}


def above(b): return bool(b and b["lo"] > 0)


def exit_order(rows): return sorted(rows, key=lambda r: (r.get("last_date") or "", r["signal_date"], r["sym"]))


# ---------------------------------------------------------------- the three-rule ledger (paper_ledger.json)
def stats_3rule(cl):
    b = boot(list(day_means(cl, "vs_avg_net_pct").values()))
    m = r4(np.mean([r["vs_avg_net_pct"] for r in cl])) if cl else None
    return {"trades": len(cl), "mean_vs_avg_net_pct": m, "vs_avg_per_day": b, "pass": bool(m is not None and m > 0 and above(b))}


def read_3rule(rows):
    fw = [r for r in rows if r["window"] == "forward"]; cl = [r for r in fw if r["status"] == "closed"]
    res = {"closed": len(cl), "read_at": READ_AT_3RULE, "ready": len(cl) >= READ_AT_3RULE,
           "avg_net_pct": round(float(np.mean([r["net_pct"] for r in cl])), 2) if cl else None,
           "avg_vs_avg_net_pct": round(float(np.mean([r["vs_avg_net_pct"] for r in cl])), 2) if cl else None}
    co = exit_order(cl)[:READ_AT_3RULE] if res["ready"] else []
    if res["ready"]: res.update(stats_3rule(co))
    return res, co


# ---------------------------------------------------------------- the asym ledger
def stats_asym(cl):
    bo = boot(list(day_means(cl, "r_final_net").values())); be = boot(list(day_means(cl, "r_net_vs_base").values()))
    return {"trades": len(cl), "mean_r_final_net": r4(np.mean([r["r_final_net"] for r in cl])) if cl else None, "own_net_r_per_day": bo, "excess_vs_base_per_day": be,
            "pass": above(bo) and above(be)}


def read_asym(rows):
    cl = exit_order([r for r in rows if r["status"] == "closed"]); pc = [r for r in cl if r.get("picked")]
    mean = lambda xs: round(float(np.mean(xs)), 4) if xs else None
    res = {"closed": len(cl), "closed_picked": len(pc), "read_at": "60 closed picked or 200 closed", "mean_r_final_net": mean([r["r_final_net"] for r in cl]),
           "mean_r_final_net_picked": mean([r["r_final_net"] for r in pc]), "mean_r_net_vs_base": mean([r["r_net_vs_base"] for r in cl if r.get("r_net_vs_base") is not None])}
    d60 = pc[ASYM_PICKED - 1]["last_date"] if len(pc) >= ASYM_PICKED else None
    d200 = cl[ASYM_ALL - 1]["last_date"] if len(cl) >= ASYM_ALL else None
    co = []
    if d60 is not None and (d200 is None or d60 <= d200): co, res["cohort"] = pc[:ASYM_PICKED], "first 60 closed picked"
    elif d200 is not None: co, res["cohort"] = cl[:ASYM_ALL], "first 200 closed"
    res["ready"] = bool(co)
    if co: res.update(stats_asym(co))
    return res, co


# ---------------------------------------------------------------- the who ledger (its own read, imported)
def stats_who(cl):
    """the statistics of paper_ledger_who.read once ready, on any set of closed rows (test: equal to read() on its own rows)"""
    days = sorted({r["signal_date"] for r in cl})
    own = [float(np.mean([r["r_final_net"] for r in cl if r["signal_date"] == d])) for d in days]
    ex = [float(np.mean([r["r_net_vs_control"] for r in cl if r["signal_date"] == d and r.get("r_net_vs_control") is not None])) for d in days
          if any(r.get("r_net_vs_control") is not None for r in cl if r["signal_date"] == d)]
    bo, be = boot(own), boot(ex)
    return {"trades": len(cl), "own_net_r_per_day": bo, "excess_per_day": be, "keep": bool(bo and bo["lo"] > 0 and be and be["lo"] > 0)}


# ---------------------------------------------------------------- the wave ledger (its own read, imported)
def stats_wave(cl, ref=None):
    """the statistics of paper_ledger_wave.read_lane once ready, on any cohort of closed rows (ref: the reference cohort); test: equal to read_lane"""
    own = day_means(cl, "net_pct"); a = boot(list(own.values()))
    per = {}
    for r in cl: per[r["sym"]] = per.get(r["sym"], 0.0) + r["gross_pct"]
    top = sorted(per, key=lambda s: (-per[s], s))[:5]; rest = [r["net_pct"] for r in cl if r["sym"] not in top]
    w5 = float(np.mean(rest)) if rest else None
    res = {"trades": len(cl), "own_net_pct_per_evening": a, "mean_net_pct_per_trade": r4(np.mean([r["net_pct"] for r in cl])) if cl else None,
           "top5_stocks": top, "net_pct_per_trade_without_top5": r4(w5)}
    if ref is not None:
        rd = day_means(ref, "net_pct"); b = boot([own[k] - rd[k] for k in own if k in rd])
        res["minus_reference_per_evening"] = b
        res["keep"] = bool(a and a["lo"] > 0 and b and b["lo"] > 0 and w5 is not None and w5 > 0)
    return res


def wave_cohort(rows, READ_AT):
    filled = sorted([r for r in rows if r.get("fill_date")], key=lambda r: (r["signal_date"], r["fill_date"], r["sym"]))
    return [r for r in filled[:READ_AT] if r["status"] == "closed"]


# ---------------------------------------------------------------- verdict
def verdict(ready, reg_pass, sea_pass, judged=True):
    if not judged: return REPORTED
    if not ready: return NOT_YET
    if not reg_pass: return NOT_SUP
    return SUPPORTED if sea_pass else NEW_ONLY


def lane_entry(ledger, lane, rows, reg, seas, ready, reg_pass, sea_pass, judged, ledger_read, reproduces):
    agev = [r["_age"] for r in rows]
    return {"ledger": ledger, "lane": lane, "rows": len(rows), "seasoned_rows": sum(1 for a in agev if a is not None and a >= SEASONED_AT),
            "newly_liquid_rows": sum(1 for a in agev if a is not None and a < SEASONED_AT), "rows_without_age": sum(1 for a in agev if a is None),
            "closed": sum(r["status"] == "closed" for r in rows), "registered_read": reg, "seasoned_read": seas, "verdict": verdict(ready, reg_pass, sea_pass, judged),
            "ledger_summary_read": ledger_read, "reproduces_ledger_read": reproduces}


def seasoned_rows(rs): return [r for r in rs if r["_age"] is not None and r["_age"] >= SEASONED_AT]


def build(L, age_fn, store):
    """L: {ledger name: ledger JSON}; age_fn(sym, date) -> liquid age or None. Returns the output document (pure; writes nothing)."""
    import paper_ledger_who as WHO
    import paper_ledger_wave as WAVE
    for nm in LEDGERS:
        for r in L[nm]["rows"]: r["_age"] = age_fn(r["sym"], r["signal_date"])
    lanes, mism = [], []

    def chk(name, mine, theirs):
        ok = mine == theirs
        if not ok: mism.append([name, mine, theirs])
        return ok
    # three-rule ledger: one lane per engine (forward window counted)
    for s in [x for x in L["paper_ledger"]["summary"] if x["window"] == "forward"]:
        rs = [r for r in L["paper_ledger"]["rows"] if r["engine"] == s["engine"]]
        reg, co = read_3rule(rs)
        rep = chk(f"paper_ledger {s['engine']}", [reg["closed"], reg["avg_net_pct"], reg["avg_vs_avg_net_pct"]], [s["closed"], s["avg_net_pct"], s["avg_vs_avg_net_pct"]])
        sea = stats_3rule(seasoned_rows(co)) if reg["ready"] else None
        lanes.append(lane_entry("paper_ledger", s["engine"], rs, reg, sea, reg["ready"], reg.get("pass", False), bool(sea and sea["pass"]), True,
                                {k: s[k] for k in ("closed", "avg_net_pct", "avg_vs_avg_net_pct", "read_at")}, rep))
    # asym ledger
    for s in L["paper_ledger_asym"]["summary"]:
        rs = [r for r in L["paper_ledger_asym"]["rows"] if r["lane"] == s["lane"]]
        reg, co = read_asym(rs)
        keys = ("closed", "closed_picked", "mean_r_final_net", "mean_r_final_net_picked", "mean_r_net_vs_base")
        rep = chk(f"paper_ledger_asym {s['lane']}", [reg[k] for k in keys], [s[k] for k in keys])
        sea = stats_asym(seasoned_rows(co)) if reg["ready"] else None
        lanes.append(lane_entry("paper_ledger_asym", s["lane"], rs, reg, sea, reg["ready"], reg.get("pass", False), bool(sea and sea["pass"]), True,
                                {k: s[k] for k in keys + ("read_at",)}, rep))
    # who ledger: PI, PS_FII, and the PI under5 cohort
    WR = L["paper_ledger_who"]["rows"]
    for s in L["paper_ledger_who"]["summary"]:
        rs = [r for r in WR if r["lane"] == "PI" and r.get("risen") == "under5"] if s["lane"] == "PI_under5" else [r for r in WR if r["lane"] == s["lane"]]
        reg = WHO.read(rs)
        rep = chk(f"paper_ledger_who {s['lane']}", reg, s["read"])
        cl = [r for r in rs if r["status"] == "closed"]
        sea = stats_who(seasoned_rows(cl)) if reg["ready"] else None
        lanes.append(lane_entry("paper_ledger_who", s["lane"], rs, reg, sea, reg["ready"], bool(reg.get("keep")), bool(sea and sea["keep"]), True, s["read"], rep))
    # wave ledger
    VL = L["paper_ledger_wave"]["_meta"]["lanes"]; VR = L["paper_ledger_wave"]["rows"]
    by = {l: [r for r in VR if r["lane"] == l] for l in VL}
    for s in L["paper_ledger_wave"]["summary"]:
        l = s["lane"]; spec = VL[l]; ref_rows = by[spec["vs"]] if "vs" in spec else None
        reg = WAVE.read_lane(by[l], ref_rows)
        if "beside" in spec: reg["beside"] = spec["beside"]
        rep = chk(f"paper_ledger_wave {l}", reg, s["read"])
        sea = None
        if reg["ready"]:
            co = wave_cohort(by[l], WAVE.READ_AT)
            ref = None
            if ref_rows is not None:
                last = co[-1]["signal_date"]
                ref = seasoned_rows([r for r in ref_rows if r.get("fill_date") and r["signal_date"] <= last])
            sea = stats_wave(seasoned_rows(co), ref)
        judged = spec.get("role") == "candidate"
        lanes.append(lane_entry("paper_ledger_wave", l, by[l], reg, sea, reg["ready"], bool(reg.get("keep")), bool(sea and sea.get("keep")), judged, s["read"], rep))
    if mism:
        raise SystemExit(f"the registered read does not reproduce the ledger's own read figures: {json.dumps(mism)[:1500]}")
    rows = []
    for nm in LEDGERS:
        for r in L[nm]["rows"]:
            rows.append({"ledger": nm, "lane": r.get("engine") or r.get("lane"), "sym": r["sym"], "signal_date": r["signal_date"], "status": r["status"],
                         **({"window": r["window"]} if "window" in r else {}), "liquid_age": r["_age"],
                         "cohort": None if r["_age"] is None else ("seasoned" if r["_age"] >= SEASONED_AT else "newly liquid")})
    rows.sort(key=lambda x: (x["ledger"], x["lane"], x["signal_date"], x["sym"]))
    tally = {}
    for x in lanes: tally[x["verdict"]] = tally.get(x["verdict"], 0) + 1
    meta = {"built_by": "web/tools/paper_read_cohorts.py", "read_only": True, "prereg": "design/PAPER_READ_COHORTS_PREREG_2026-11-16.md", "prereg_md5": md5(PREREG),
            "rule": ("a lane counts as supported only if BOTH its registered read and the same read on its seasoned rows (liquid age 20+ on the signal evening) pass; "
                     "the registered read alone passing is reported as 'passes on newly-liquid entries only'"),
            "liquid_age": "evenings in the liquid list (explosion_core.universe_mask on stalk_core.score_day) strictly before the signal evening; web/tools/liquid_age.py",
            "seasoned_at": SEASONED_AT, "loader": "panel_fixed", "store": store,
            "ledgers": {nm: {"file": f"web/public/data/{nm}.json", "md5": md5(PUB / f"{nm}.json"), "design_copy_identical": md5(PUB / f"{nm}.json") == md5(DATA / f"{nm}.json"),
                             "session": L[nm]["_meta"]["session"], "rows": len(L[nm]["rows"])} for nm in LEDGERS},
            "closed_trades_now": {f"{x['ledger']}|{x['lane']}": x["closed"] for x in lanes}, "verdicts": tally,
            "three_rule_gap_window": "rows of the three-rule ledger's gap window are listed with their age but never counted, as that ledger says"}
    doc = {"_meta": meta, "lanes": lanes, "rows": rows}
    doc.update(read_new_ledgers(meta))      # additive (16 Nov 2026): nothing is added when the two new files are absent
    return doc


# ---------------------------------------------------------------- additive (16 Nov 2026): paper portfolios and the results lane
NEW_LEDGERS = ("paper_portfolio_leaders", "paper_ledger_results")
NEW_PREREG = "design/PAPER_PORTFOLIOS_PREREG_2026-11-16.md"


def read_new_ledgers(meta):
    """registered state of the leader portfolios (kill check and counters; no per-lane 60-trade read) and of the results lane (its
    registered read, reproduced by paper_ledger_results.read_lane, and the seasoned read). Adds new keys only."""
    have = [nm for nm in NEW_LEDGERS if (PUB / f"{nm}.json").exists()]
    if not have: return {}
    out = {}
    meta["new_ledgers"] = {nm: {"file": f"web/public/data/{nm}.json", "md5": md5(PUB / f"{nm}.json"),
                                "design_copy_identical": (DATA / f"{nm}.json").exists() and md5(PUB / f"{nm}.json") == md5(DATA / f"{nm}.json")} for nm in have}
    meta["new_ledgers_prereg"] = NEW_PREREG
    if "paper_portfolio_leaders" in have:
        D = json.loads((PUB / "paper_portfolio_leaders.json").read_text(encoding="utf-8")); keys = ("weeks_run", "signal_evenings", "falling_evenings", "closed_trades",
            "open_positions", "return_pct", "hold_every_seasoned_stock_pct", "max_drawdown_pct", "plus5r_per_100_closed", "study_plus5r_per_100", "random_picks_plus5r_per_100",
            "net_r_per_closed_trade", "cost_paid_rs")
        out["portfolios"] = {"session": D["_meta"]["session"], "registered_read": D["_meta"]["read_rule"], "gate_vs_base": D["_meta"]["gate_vs_base"],
                             "items": [{"id": p["id"], "status": p["status"], "first_signal_evening": p["first_signal_evening"],
                                        "kill_check": p["first_read"]["result"] if p["first_read"] else "not due",
                                        "first_read": p["first_read"], "counters": {k: p["counters"].get(k) for k in keys}} for p in D["portfolios"]]}
    if "paper_ledger_results" in have:
        import paper_ledger_results as PLR
        D = json.loads((PUB / "paper_ledger_results.json").read_text(encoding="utf-8"))
        rs = [r for r in D["rows"] if r["lane"] == "RESULTS_GAP6"]; comp = [r for r in D["rows"] if r["lane"] == "GAP6_NO_RESULTS"]
        reg = PLR.read_lane(rs, comp); s = next(x for x in D["summary"] if x["lane"] == "RESULTS_GAP6")
        if reg != s["read"]: raise SystemExit(f"the results lane's registered read does not reproduce its ledger's read: {json.dumps([reg, s['read']])[:1500]}")
        sea = reg.get("seasoned")
        out["results_lane"] = {"session": D["_meta"]["session"], "lane": "RESULTS_GAP6", "rows": len(rs), "seasoned_rows": sum(r["cohort"] == "seasoned" for r in rs),
                               "newly_liquid_rows": sum(r["cohort"] == "newly liquid" for r in rs), "closed": sum(r["status"] == "closed" for r in rs),
                               "registered_read": reg, "seasoned_read": sea, "verdict": reg["verdict"], "reproduces_ledger_read": True,
                               "comparison_lane": {"lane": "GAP6_NO_RESULTS", "rows": len(comp), "closed": sum(r["status"] == "closed" for r in comp), "verdict": REPORTED},
                               "feed_last_filing_date": D["_meta"]["feed"]["last_filing_date"]}
    return out


def main():
    import liquid_age as LA
    import panel_fixed as PF
    before = {p: md5(p) for nm in LEDGERS for p in (PUB / f"{nm}.json", DATA / f"{nm}.json")}
    L = {nm: json.loads((PUB / f"{nm}.json").read_text(encoding="utf-8")) for nm in LEDGERS}
    with warnings.catch_warnings(), np.errstate(all="ignore"):
        warnings.simplefilter("ignore", RuntimeWarning)
        P = PF.load_panel()
    dates = [str(d) for d in P.dates]; di = {d: i for i, d in enumerate(dates)}; si = {str(s): j for j, s in enumerate(P.syms)}
    AGE = LA.liquid_age(LA.liquid_list(P))
    age_fn = lambda sym, d: (int(AGE[di[d], si[sym]]) if d in di and sym in si else None)
    doc = build(L, age_fn, f"{dates[0]}..{dates[-1]} ({len(dates)} sessions)")
    txt = json.dumps(doc, indent=1, ensure_ascii=False) + "\n"
    OUT.write_text(txt, encoding="utf-8"); KEEP.write_text(txt, encoding="utf-8")
    after = {p: md5(p) for p in before}
    if after != before: raise SystemExit("a ledger file changed during the run")
    m = doc["_meta"]
    print(f"paper read cohorts ({m['store']}): " + "; ".join(f"{x['ledger'].replace('paper_ledger', 'L') or 'L'}|{x['lane']} rows {x['rows']} "
                                                            f"(seasoned {x['seasoned_rows']}, new {x['newly_liquid_rows']}, no age {x['rows_without_age']}) closed {x['closed']}: {x['verdict']}" for x in doc["lanes"]))
    print(f"wrote {OUT.relative_to(ROOT)} and {KEEP.relative_to(ROOT)}; ledgers unchanged ({len(before)} files, md5 equal)")


if __name__ == "__main__":
    main()
