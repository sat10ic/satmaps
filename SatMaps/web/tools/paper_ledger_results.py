#!/usr/bin/env python3
"""Forward paper lane for the results reaction of edge hunt B (16 Nov 2026). PAPER ONLY: no real order is ever placed.

Registration: design/PAPER_PORTFOLIOS_PREREG_2026-11-16.md (part B; written before any forward row; this script refuses to run if its md5
changes). RESULTS_GAP6 is the edge hunt B auditor's post-hoc lane proposal (design/EDGE_HUNT_B_2026-11-16.md, TASKS.md entry 116);
GAP6_NO_RESULTS is its comparison lane (reported, not judged). Timing, reaction measures, the next-open entry and the exits are
web/tools/results_reaction_core.py's own functions (committed in the edge hunt B release 6527c0a), imported, not re-implemented.

Rows: entry next open (reaction day is the latest session) -> not taken (no print / locked / gapped under the stop / risk under 1%) /
open -> closed. Finished rows (closed, not taken) are kept as first written; a closed row may gain its 20-session excess once, when known.
The results feed in this repository ends 7 Nov 2026 (design/data/feeds/ep_earnings_merged.jsonl): the lanes stay empty until the feed is
refreshed on the local machine (_meta.feed). Byte-stable apart from _meta.built_utc.

Usage, from SatMaps/:
  BHAV=<folder> python3 web/tools/paper_ledger_results.py                     (writes web/public/data + design/data)
  BHAV=<folder> python3 web/tools/paper_ledger_results.py --out FILE          (same rules, FILE only)
  BHAV=<folder> python3 web/tools/paper_ledger_results.py --dry-run 2025-01-01 FILE [--old FILE]   (check only: filings from that date; FILE outside the repo)
Test: python3 web/tools/test_paper_ledger_results.py
"""
# ============================================================================================================== FROZEN 16 Nov 2026
REG_REL = "design/PAPER_PORTFOLIOS_PREREG_2026-11-16.md"
REG_MD5 = "d4cdd03843887af36525b2b676fff24f"
SIGNALS_AFTER = "2026-11-16"     # filings with an IST filing date after 16 Nov 2026; comparison reaction days after it
OUT_OF_HOURS = ("pre-open", "evening", "non-trading day")
GAP_MIN, CIR_THIRD, VOL_X_MIN = 0.06, 2, 2.0
HZ = 20                          # sessions from the entry session (session 1) to the last close
EXIT_RULE = "TRAIL3"             # results_reaction_core.run_exits: trail 3 usual daily moves under the highest close (horizon from the gathered path: 20)
NO_FILING_BEFORE, ONE_PER = 5, 20
SEASONED_AT = 20
READ_AT, COMP_MIN = 30, 10
LANES = {"RESULTS_GAP6": {"role": "candidate",
                          "words": "results filed out of hours; on the liquid list the evening before; reaction-day gap 6%+, close in the top third of the day's range, "
                                   "volume 2x+ its 50-session median; buy the next open; stop at the reaction day's low; trail 3 usual daily moves under the highest "
                                   "close, or out at the close of session 20; cost 0.40%"},
         "GAP6_NO_RESULTS": {"role": "comparison",
                             "words": "the same reaction rule on days with no results filing in the 5 sessions before or on that day; one entry per stock per 20 "
                                      "sessions; only on days on or before the results feed's last filing date; reported, not judged"}}
READ_RULE = ("First read on the first 30 RESULTS_GAP6 trades in reaction-day order (then symbol), once all 30 are closed, their 20-session excess is "
             "known, and no row with an earlier or equal reaction day is pending. Supported only if ALL hold: (1) net R per trade has a 90% range above "
             "zero (asym_core.boot over the 30 in order, blocks of 10, 2,000 draws, seed 11); (2) the 20-session excess (entry open to the close of "
             "session 20, minus the same sessions' mean over every seasoned universe stock of the reaction evening) has a 90% range above zero; (3) the "
             "lane's mean net R is at least the comparison lane's over its closed trades with reaction days up to the cohort's last (fewer than 10: the "
             "read waits); (4) (1) and (2) also pass on the cohort's seasoned rows (under 20: not passed). Never called proven by this file.")
DIFFS = ["comparison lane: 'no filing in the 5 sessions before or on that day' uses results_reaction_core.filing_sessions (the first session on or "
         "after the IST filing date, any timing), as the auditor's comparison did; for an evening filing that is one session before its reaction day",
         "entry: results_reaction_core.next_open also refuses a risk under 1% of the entry ('risk under 1%'), as in the study and the audit",
         "usual daily move for the trail: score_day's adr on the evening before the reaction day, as the study",
         "the read also waits until the 30 trades' 20-session excess is known (20 sessions after entry), since condition (2) needs it",
         "one row per stock and reaction day: a filing the feed carries under two period labels counts once (the study and the audit counted it twice; 1 case in the store: WAAREEENER 2025-04-23)"]
# ==================================================================================================================================
import hashlib, inspect, json, sys, warnings
from datetime import datetime, timezone
from pathlib import Path
import numpy as np
H = Path(__file__).resolve().parent; ROOT = H.parents[1]
sys.path.insert(0, str(H))
warnings.simplefilter("ignore", RuntimeWarning)
import stalk_core
from stalk_core import score_day
import asym_core as A
import explosion_core as X
import panel_fixed as PF
import liquid_age as LA
import results_reaction_core as R
PUB, DATA = ROOT / "web" / "public" / "data", ROOT / "design" / "data"
OUT, KEEP = PUB / "paper_ledger_results.json", DATA / "paper_ledger_results.json"
FEED = DATA / "feeds" / "ep_earnings_merged.jsonl"
REG = ROOT / REG_REL
FINISHED = ("closed", "not taken")
PENDING = ("entry next open",)


def md5(p): return hashlib.md5(Path(p).read_bytes()).hexdigest()


# ---------------------------------------------------------------- rule functions (in the fingerprint)
def passes(gap, cir, vx):
    return bool(np.isfinite(gap) and gap >= GAP_MIN and R.cir_third(cir) == CIR_THIRD and np.isfinite(vx) and vx >= VOL_X_MIN)


def lane_events(evs, start, side_after):
    """out-of-hours events filed after `start` (side_after True) or on/after it (dry run); one per stock and reaction day (the earliest
    filing): the feed can carry one filing under two period labels (edge hunt B audit note), which is one event, not two"""
    out = {}
    for e in sorted(evs, key=lambda e: (e["ts"], str(e["quarter"]))):
        if e["cls"] in OUT_OF_HOURS and e["k"] is not None and e["k"] >= 1 and (e["filing_date"] > start if side_after else e["filing_date"] >= start):
            out.setdefault((e["j"], e["k"]), e)
    return list(out.values())


def comparison_days(P, U, RA, fs, k_lo, k_hi):
    """(j, k) of the comparison lane over reaction days k_lo..k_hi: liquid the evening before, the reaction rule, no filing session in
    k-5..k, one entry per stock per 20 sessions"""
    out = []; last = {}
    for k in range(max(1, k_lo), k_hi + 1):
        g, c, v = RA["gap"][k], RA["cir"][k], RA["vx"][k]
        with np.errstate(invalid="ignore"):
            m = U[k - 1] & np.isfinite(g) & (g >= GAP_MIN) & np.isfinite(c) & (c >= 2 / 3) & np.isfinite(v) & (v >= VOL_X_MIN)
        for j in np.where(m)[0]:
            f = fs.get(int(j))
            if f is not None and np.any((f >= k - NO_FILING_BEFORE) & (f <= k)): continue
            if j in last and k - last[j] <= ONE_PER: continue
            last[j] = k; out.append((int(j), k))
    return out


def trade(P, j, k, adr):
    """the trade for reaction day k of stock j: entry next open, stop = reaction low, exit TRAIL3 over 20 sessions (core functions)"""
    stop = float(P.AL[k, j]); x = R.next_open(P, j, k, stop)
    if isinstance(x, str): return {"reason": x}
    e, entry, _ = x
    ex = R.run_exits(R.gather(P, [j], [e], HZ), [entry], [stop], [adr], EXIT_RULE)
    nr, npct = R.net([entry], [stop], ex["gross_r"], ex["gross_pct"])
    return {"e": e, "entry": entry, "stop": stop, "exit_bar": int(ex["exit_bar"][0]), "exit_px": float(ex["exit_px"][0]), "open": bool(ex["open"][0]),
            "reason_code": int(ex["reason"][0]), "gross_r": float(ex["gross_r"][0]), "net_r": float(nr[0]), "net_pct": float(npct[0])}


def excess20(P, SEAS_k, j, e):
    """the stock's return from the entry open to the close of session 20 minus the mean of every seasoned universe stock of the reaction
    evening over the same sessions; None until known"""
    x = e + HZ - 1
    if x > P.T - 1 or not (np.isfinite(P.AO[e, j]) and np.isfinite(P.AC[x, j])): return None
    with np.errstate(all="ignore"):
        mv = P.AC[x] / P.AO[e] - 1
    ok = SEAS_k & np.isfinite(mv)
    return float(100 * (mv[j] - mv[ok].mean())) if ok.any() else None


def stats(rows):
    return {"trades": len(rows), "net_r": A.boot([r["net_r"] for r in rows]), "excess_20": A.boot([r["excess_20_pct"] for r in rows]),
            "mean_net_r": round(float(np.mean([r["net_r"] for r in rows])), 4) if rows else None}


def above(b): return bool(b and b["lo"] > 0)


def read_lane(rows, comp):
    filled = sorted([r for r in rows if r.get("fill_date")], key=lambda r: (r["reaction_date"], r["sym"]))
    co = filled[:READ_AT]; cl = [r for r in co if r["status"] == "closed"]
    res = {"read_at": READ_AT, "cohort_filled": len(co), "cohort_closed": len(cl), "closed_all": sum(r["status"] == "closed" for r in rows)}
    ready = len(cl) == READ_AT
    if ready:
        last = co[-1]["reaction_date"]
        res["pending_on_or_before_cutoff"] = sum(r["status"] in PENDING and r["reaction_date"] <= last for r in rows)
        res["excess_not_known"] = sum(r.get("excess_20_pct") is None for r in cl)
        ready = res["pending_on_or_before_cutoff"] == 0 and res["excess_not_known"] == 0
    res["ready"] = ready
    if not ready: res["verdict"] = "not read yet"; return res
    cc = [r for r in comp if r["status"] == "closed" and r["reaction_date"] <= last]
    res["comparison_closed"] = len(cc)
    if len(cc) < COMP_MIN: res["verdict"] = "waiting for the comparison"; return res
    allr = stats(cl); sea = stats([r for r in cl if r["cohort"] == "seasoned"])
    comp_mean = float(np.mean([r["net_r"] for r in cc]))
    c1, c2, c3 = above(allr["net_r"]), above(allr["excess_20"]), allr["mean_net_r"] >= comp_mean
    c4 = above(sea["net_r"]) and above(sea["excess_20"])
    res.update(all_trades=allr, seasoned=sea, comparison_mean_net_r=round(comp_mean, 4), conditions={"1_net_r_range_above_zero": c1, "2_excess_range_above_zero": c2,
               "3_mean_at_least_comparison": c3, "4_seasoned_passes": c4})
    res["verdict"] = ("supported (forward, exploratory)" if c1 and c2 and c3 and c4 else "passes on newly-liquid entries only" if c1 and c2 and c3 else "not supported")
    return res


RULE_FUNCS = (passes, lane_events, comparison_days, trade, excess20, stats, above, read_lane)


def fingerprint():
    parts = (REG_REL, REG_MD5, SIGNALS_AFTER, OUT_OF_HOURS, GAP_MIN, CIR_THIRD, VOL_X_MIN, HZ, EXIT_RULE, NO_FILING_BEFORE, ONE_PER, SEASONED_AT, READ_AT, COMP_MIN,
             LANES, READ_RULE, DIFFS, R.COST, R.RISK_MIN_PCT, R.OPEN_S, R.CLOSE_S, R.SPECIAL_SESSIONS, R.EXITS, X.MIN_PRICE,
             *(inspect.getsource(f) for f in (R.ist, R.classify, R.load_events, R.filing_sessions, R.reaction_arrays, R.cir_third, R.next_open, R.gather,
                                              R.run_exits, R.net, A.boot, A.universe, A.fund_like, A.fund_symbol_mask, A.fund_screen, X.universe_mask, score_day,
                                              stalk_core.load_panel, PF.fix_chain, PF.load_panel, LA.liquid_list, LA.liquid_age)),
             *(inspect.getsource(f) for f in RULE_FUNCS))
    return hashlib.sha256(repr(parts).encode()).hexdigest()[:16]


FINGERPRINT = "a58238d9715b2bbc"


# ---------------------------------------------------------------- display
def rp(x, n=2): return None if x is None or not np.isfinite(x) else round(float(x), n)


EXIT_WORDS = {0: "stop: sold at the stop (or the open, if it opened under it)", 1: "trail: 3 usual daily moves under the highest close",
              2: "session 20: sold at the close", 3: "open"}


def build_row(P, dates, AGE, adr, SEAS_k, lane, j, k, extra):
    row = {"lane": lane, "sym": str(P.syms[j]), **extra, "reaction_date": dates[k], "gap_pct": rp(100 * RA_["gap"][k, j], 3),
           "close_in_range": rp(RA_["cir"][k, j], 3), "volume_x": rp(RA_["vx"][k, j], 3), "liquid_age": int(AGE[k, j]),
           "age_evening_before": int(AGE[k - 1, j]), "cohort": "seasoned" if AGE[k, j] >= SEASONED_AT else "newly liquid", "usual_daily_move_pct": rp(adr, 4)}
    tr = trade(P, j, k, adr)
    if "reason" in tr:
        row["status"] = "entry next open" if tr["reason"] == "no session yet" else "not taken"
        if row["status"] == "not taken": row["not_taken_because"] = tr["reason"]
        return row
    e = tr["e"]; f = float(P.C[e, j] / P.AC[e, j])
    row.update(fill_date=dates[e], entry=rp(tr["entry"] * f), stop=rp(tr["stop"] * f), risk_pct=rp(100 * (tr["entry"] - tr["stop"]) / tr["entry"], 4))
    if tr["open"]:
        row.update(status="open", marked_at=dates[-1], last_price=rp(tr["exit_px"] * f), net_r_now=rp(tr["net_r"], 4), net_pct_now=rp(tr["net_pct"], 4))
    else:
        row.update(status="closed", exit_date=dates[e + tr["exit_bar"]], exit_price=rp(tr["exit_px"] * f), sessions=tr["exit_bar"] + 1,
                   exit_reason=EXIT_WORDS[tr["reason_code"]], gross_r=rp(tr["gross_r"], 4), net_r=rp(tr["net_r"], 4), net_pct=rp(tr["net_pct"], 4))
    ex = excess20(P, SEAS_k, j, e)
    row["excess_20_pct"] = rp(ex, 4) if ex is not None else None
    if ex is None: row["excess_known_from"] = dates[e + HZ - 1] if e + HZ - 1 <= P.T - 1 else f"{HZ} sessions from {dates[e]}"
    return row


RA_ = None


def run(start, side_after, out_paths, old_path):
    global RA_
    h = md5(REG)
    if h != REG_MD5: raise SystemExit(f"registration {REG_REL} changed (md5 {h} != {REG_MD5}); refusing to run")
    if fingerprint() != FINGERPRINT: raise SystemExit(f"frozen rules or the code they rely on changed (fingerprint {fingerprint()} != {FINGERPRINT}): start a new ledger file instead")
    with warnings.catch_warnings(), np.errstate(all="ignore"):
        warnings.simplefilter("ignore", RuntimeWarning)
        P = PF.load_panel(); T = P.T; dates = [str(d) for d in P.dates]; syms = [str(s) for s in P.syms]
        U = LA.liquid_list(P); AGE = LA.liquid_age(U); SEAS = U & (AGE >= SEASONED_AT)
        RA_ = R.reaction_arrays(P)
        evs, ecount = R.load_events(FEED, dates, syms)
        fs = R.filing_sessions(FEED, dates, syms)
        feed_last = max(e["filing_date"] for e in evs) if evs else None
        adr_cache = {}
        def adr_of(t, j):
            if t not in adr_cache:
                S = score_day(P, t); adr_cache[t] = None if S is None else S["adr"]
            a = adr_cache[t]; return float(a[j]) if a is not None else np.nan
        old = {}
        if old_path is not None and Path(old_path).exists():
            old = {(r["lane"], r["sym"], r["reaction_date"]): r for r in json.loads(Path(old_path).read_text(encoding="utf-8"))["rows"]}
        rows = []; skipped = {"not on the liquid list the evening before": 0, "reaction rule not met": 0}
        cand = lane_events(evs, start, side_after)
        after_store = sum(1 for e in evs if e["cls"] == "after the store" and (e["filing_date"] > start if side_after else e["filing_date"] >= start))
        for e in sorted(cand, key=lambda e: (e["k"], e["sym"], e["ts"])):
            j, k = e["j"], e["k"]
            if not U[k - 1, j]: skipped["not on the liquid list the evening before"] += 1; continue
            if not passes(RA_["gap"][k, j], RA_["cir"][k, j], RA_["vx"][k, j]): skipped["reaction rule not met"] += 1; continue
            rows.append(build_row(P, dates, AGE, adr_of(k - 1, j), SEAS[k], "RESULTS_GAP6", j, k,
                                  {"quarter": e["quarter"], "filed_ist": e["filed"], "filing_date": e["filing_date"], "timing": e["cls"]}))
        k_lo = int(np.searchsorted(np.array(dates), start, side="right" if side_after else "left"))
        k_hi = max([k for k in range(T) if feed_last and dates[k] <= feed_last] or [-1])
        for j, k in comparison_days(P, U, RA_, fs, k_lo, k_hi):
            rows.append(build_row(P, dates, AGE, adr_of(k - 1, j), SEAS[k], "GAP6_NO_RESULTS", j, k, {}))
    conflicts = []
    out_rows = []
    for r in rows:
        key = (r["lane"], r["sym"], r["reaction_date"]); o = old.get(key)
        if o is not None and o["status"] in FINISHED:
            if o.get("excess_20_pct") is None and r.get("excess_20_pct") is not None and o["status"] == "closed":
                o = dict(o, excess_20_pct=r["excess_20_pct"]); o.pop("excess_known_from", None)
            cmp_o = {k_: v for k_, v in o.items() if k_ not in ("excess_20_pct", "excess_known_from")}
            cmp_r = {k_: v for k_, v in r.items() if k_ not in ("excess_20_pct", "excess_known_from")}
            if cmp_o != cmp_r: conflicts.append(list(key))
            out_rows.append(o)
        else: out_rows.append(r)
    seen = {(r["lane"], r["sym"], r["reaction_date"]) for r in rows}
    out_rows += [r for k_, r in old.items() if k_ not in seen and r["status"] in FINISHED]
    out_rows.sort(key=lambda r: (r["lane"], r["reaction_date"], r["sym"]))
    by = {l: [r for r in out_rows if r["lane"] == l] for l in LANES}
    summary = []
    for l, L_ in LANES.items():
        rs = by[l]
        s = {"lane": l, "role": L_["role"], "rule": L_["words"], "rows": len(rs), "seasoned": sum(r["cohort"] == "seasoned" for r in rs),
             "newly_liquid": sum(r["cohort"] == "newly liquid" for r in rs), **{st.replace(" ", "_"): sum(r["status"] == st for r in rs) for st in ("entry next open", "not taken", "open", "closed")}}
        cl = [r for r in rs if r["status"] == "closed"]
        s["mean_net_r_closed"] = round(float(np.mean([r["net_r"] for r in cl])), 4) if cl else None
        s["read"] = read_lane(rs, by["GAP6_NO_RESULTS"]) if l == "RESULTS_GAP6" else {"verdict": "reported, not judged"}
        summary.append(s)
    meta = {"built_by": "web/tools/paper_ledger_results.py", "built_utc": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"), "paper_only": True,
            "session": dates[-1], "store": f"{dates[0]}..{dates[-1]} ({T} sessions)", "registration": REG_REL, "registration_md5": REG_MD5, "fingerprint": FINGERPRINT,
            "filings_after": start if side_after else None, "filings_from": None if side_after else start,
            "status": "EXPLORATORY: the edge hunt B auditor's post-hoc lane proposal (no registered cell passed); forward rows judge it; never called proven by this file",
            "lanes": LANES, "read_rule": READ_RULE, "differences_from_the_words": DIFFS,
            "feed": {"file": "design/data/feeds/ep_earnings_merged.jsonl", "md5": md5(FEED), "last_filing_date": feed_last, "rows": ecount.get("rows"),
                     "note": (f"the results feed here ends {feed_last}: RESULTS_GAP6 stays empty until the feed is refreshed on the local machine "
                              "(design/LOCAL_CHECKLIST_2026-11-16.md); next season (December-quarter results): 10% of filings by about 22-23 Jan 2027"),
                     "comparison_days_counted_to": dates[k_hi] if k_hi >= 0 else None, "events_after_the_store": after_store},
            "skipped_events": skipped, "rules_from": "web/tools/results_reaction_core.py (classify, load_events, filing_sessions, reaction_arrays, cir_third, next_open, gather, run_exits, net), imported",
            "loader": "web/tools/panel_fixed.load_panel; liquid list and age web/tools/liquid_age.py",
            "prices": "rupees at the entry session's share count; R and % are ratio-free; net = after the 0.40% round trip",
            "cohort": "seasoned = liquid age 20+ on the reaction evening (registered); age_evening_before is shown for the audit's definition (SEAS[k-1])",
            "replay_conflicts": len(conflicts), "replay_conflict_examples": conflicts[:5],
            "starts_empty_when": "no out-of-hours filing after 16 Nov 2026 is in the feed (the feed ends 7 Nov 2026 here): correct, not a fault"}
    out = {"_meta": meta, "summary": summary, "rows": out_rows}
    txt = json.dumps(out, indent=1, ensure_ascii=False) + "\n"
    for p in out_paths: Path(p).write_text(txt, encoding="utf-8")
    print(f"results paper ledger {dates[-1]} (feed to {feed_last}): " + "; ".join(f"{s['lane']} rows {s['rows']} closed {s['closed']} open {s['open']}: {s['read']['verdict']}" for s in summary))
    return out


def main(argv):
    if "--dry-run" in argv:
        i = argv.index("--dry-run"); start, dst = argv[i + 1], Path(argv[i + 2]).resolve()
        if str(dst).startswith(str(ROOT.parent.resolve())): raise SystemExit(f"dry run writes outside the repo only: {dst}")
        return run(start, False, [dst], Path(argv[argv.index("--old") + 1]) if "--old" in argv else None)
    if "--out" in argv: return run(SIGNALS_AFTER, True, [Path(argv[argv.index("--out") + 1])], KEEP)
    return run(SIGNALS_AFTER, True, [OUT, KEEP], KEEP)


if __name__ == "__main__":
    main(sys.argv[1:])
