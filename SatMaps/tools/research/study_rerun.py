#!/usr/bin/env python3
"""Re-run an audited study through its own code, unchanged except for named substitutions (16 Nov 2026).

Used by tools/research/first_entry_check_s12.py (studies 1 and 2 with newly-liquid stocks removed) and
tools/research/build_series_sidecars.py (the per-evening series behind each LAB stamp). The study file is read, each substitution must
match its text exactly once (otherwise the run refuses), and the result is executed as a fresh module; its main() runs as written.
Three substitutions are used and nothing else:
  OUT    the study's final write goes to a work folder, never to design/data (the audited result files are never touched);
  KEEP   asym_map only: the evening's universe `A.universe(P, t, S)` becomes `A.universe(P, t, S) & _KEEP(P, t)`;
         variant "orig" keeps every stock (the audited run), "seasoned" keeps stocks with liquid age 20+ (web/tools/liquid_age.py);
  DROP   explosion_signs only: right after its stock-day rows are assembled, variant "seasoned" removes rows with liquid age under 20
         (from every numerator, base, control, list and fit downstream); "orig" removes none;
  DUMP   just before the final write, the study's locals are handed to a capture function that stores per-evening series (exact floats).
Price loader: each study's own (stalk_core.load_panel for both), so the "orig" variant must reproduce the audited file; callers check that.
Work outputs: <work>/<study>_<variant>.json (the study's own output) and <work>/<study>_<variant>_series.json (captured series).
Usage (normally through the two callers): BHAV=<folder> python3 tools/research/study_rerun.py <study> <variant> <work>
"""
import hashlib, json, sys, time
from pathlib import Path
import numpy as np

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
sys.path.insert(0, str(ROOT / "web" / "tools")); sys.path.insert(0, str(HERE))
SEASONED_AT = 20

STUDIES = {"asym_map": HERE / "asym_map.py", "explosion_signs": HERE / "explosion_signs.py"}
VARIANTS = ("orig", "seasoned")

# rows whose per-evening series are captured (every stamped asym_map row, plus the first-entry check's headline rows)
ASYM_CAPTURE = (["C|STALK_TOP12|LOW3", "C|STALK_FIRE|LOW3", "C|A_CORE|own:MID", "C|ENGINE_B|own:CL15", "C|AVWAP|own:LOW5P", "C|AVWAP_TIGHT|own:LOW5P", "C|IGN|own:MID",
                 "C|GATED|own:MID", "C|A_GROUP|own:MID", "D|IN_MOTION|ret5_pct|20..999|LOW3", "D|ALL|rs63|95..101|LOW3", "D|NEAR_HIGH|rs63|95..101|LOW3",
                 "D|ALL|ret5_pct|20..999|LOW3"]
                + [f"D|ALL|coil3|{a}..{b}|LOW3" for a, b in (("0", "0.8"), ("0.8", "1"), ("1", "1.3"), ("1.3", "1.8"), ("1.8", "99"))]
                + [f"B|{ty}|{st}|LOW3" for ty in ("YOUNG", "BOUNCE", "IN_MOTION", "NEAR_HIGH", "PULLBACK", "QUIET") for st in ("rising", "choppy", "falling")])
# rows given the study's own robustness block (concentration = without the top five stocks) in every run, besides its EDGE / LEAD rows
ASYM_EXTRA_ROBUST = ["D|IN_MOTION|ret5_pct|20..999|LOW3", "D|ALL|rs63|95..101|LOW3", "D|NEAR_HIGH|rs63|95..101|LOW3"] + \
                    [f"D|ALL|coil3|{a}..{b}|LOW3" for a, b in (("0", "0.8"), ("0.8", "1"), ("1", "1.3"), ("1.3", "1.8"), ("1.8", "99"))]

EXP_SIGN_BINS = [("ret_today", "10+"), ("since10_split", "2-5 sessions ago"), ("since10_split", "none"), ("n10_60", "3+"), ("deliv_z", "2+"),
                 ("pocket", "yes"), ("vol_x", "4+"), ("theme_expl_other", "1"), ("theme_expl_other", "2+")]
# the five compression rows exactly as explosion_signs.py builds compression_summary (same names, same masks)
EXP_COMPRESSION = {"3-day span under 1 normal day": lambda F: F["coil3"] < 1, "today's volume under half its 50-session median": lambda F: F["vol_x"] < 0.5,
                   "last 3 sessions' volume under half the median": lambda F: F["vol3_x"] < 0.5, "narrowest range of 7": lambda F: F["nr7"] == 1,
                   "inside day": lambda F: F["inside"] == 1}


def _subst(src, old, new):
    k = src.count(old)
    if k != 1:
        raise SystemExit(f"study_rerun: substitution anchor found {k} times (needs exactly 1): {old[:90]!r}")
    return src.replace(old, new)


def fingerprint(study):
    """md5 of the study file and this harness: a cached work output is reused only while both are unchanged"""
    h = hashlib.md5(STUDIES[study].read_bytes()); h.update(Path(__file__).read_bytes())
    return h.hexdigest()


# ------------------------------------------------------------------ keep / drop masks (liquid age, web/tools/liquid_age.py)
_AGE = {}


def _age(P):
    if id(P) not in _AGE:
        import liquid_age as LA
        _AGE[id(P)] = LA.liquid_age(LA.liquid_list(P))
    return _AGE[id(P)]


def keep_fn(variant):
    if variant == "orig":
        return lambda P, t: True
    return lambda P, t: _age(P)[t] >= SEASONED_AT


def drop_fn(variant):
    def drop(P, C, F, SK):
        if variant == "orig":
            return C, F, SK
        k = _age(P)[C["t"], C["j"]] >= SEASONED_AT
        return ({a: v[k] for a, v in C.items()}, {a: v[k] for a, v in F.items()}, {a: v[k] for a, v in SK.items()})
    return drop


# ------------------------------------------------------------------ captures (per-evening series, exact floats)
def _fl(x):
    return None if x is None or not np.isfinite(x) else float(x)


def capture_asym(L, sink):
    """per stamped row: each signal evening's valid trades, mean net R (primary exit, cost in), the base mean that evening (same entry,
    stop, exit) and, for the rows given a concentration block, the same series without the row's five largest gross-R stocks"""
    P, SEL, C, R_t, R_j, T_FIRST, BASE_DAY, PX = L["P"], L["SEL"], L["C"], L["R_t"], L["R_j"], L["T_FIRST"], L["BASE_DAY"], L["PRIMARY_EXIT"]
    T = P.T; key = f"n_{PX}"; gkey = f"g_{PX}"
    rows = {}
    for rid in ASYM_CAPTURE:
        if rid not in SEL:
            continue
        sel, c = SEL[rid]; d = C[c]; sel = sel[R_t[sel] >= T_FIRST] if sel.size else sel
        v = sel[d["valid"][sel]]
        vals = d[key][v]; ok = np.isfinite(vals); tt = R_t[v][ok]
        s = np.bincount(tt, weights=vals[ok], minlength=T); n = np.bincount(tt, minlength=T)
        days = [int(x) for x in np.unique(R_t[v])]
        ser = [{"date": str(P.dates[t]), "n": int(n[t]), "mean": _fl(s[t] / n[t]) if n[t] else None, "base_mean": _fl(BASE_DAY[c][key][t])} for t in days]
        # without the five stocks with the largest total gross R (the study's own robust() C5 rule)
        g = d[gkey][v]; sj = {}
        for j_, x_ in zip(R_j[v], g):
            sj[j_] = sj.get(j_, 0.0) + x_
        top5 = sorted(sj, key=sj.get, reverse=True)[:5]; keep = ~np.isin(R_j[v], top5); nt = d[key][v]
        wo = []
        for t in days:
            m = keep & (R_t[v] == t)
            if m.any():
                wo.append({"date": str(P.dates[t]), "n": int(m.sum()), "mean": float(nt[m].mean())})
        rows[rid] = {"combo": list(c), "series": ser, "without_top5": {"stocks": [P.syms[j] for j in top5], "series": wo}}
    base = {}
    for c in (("NEXT_OPEN", "LOW3"), ("NEXT_OPEN", "ADR1")):
        d = C[c]; allr = np.where(R_t >= T_FIRST)[0]; v = allr[d["valid"][allr]]
        vals = d[key][v]; ok = np.isfinite(vals); tt = R_t[v][ok]
        s = np.bincount(tt, weights=vals[ok], minlength=T); n = np.bincount(tt, minlength=T)
        days = [t for t in range(T_FIRST, T) if n[t] > 0]
        base["|".join(c)] = [{"date": str(P.dates[t]), "n": int(n[t]), "mean": float(s[t] / n[t])} for t in days]
    sink.update({"rows": rows, "base": base, "primary_exit": PX})


def capture_explosion(L, sink):
    """per signal evening: stock-days in the sign / the base and the next-day explosions in each (y1; RUN or MIXED days too), and per list
    (late window, take-the-gap variant) the full-horizon fills, their mean net R (pessimistic, HALF3_TRAIL) and the control mean"""
    P, C, F, SK, LT, tt, SIG, y1, yrm = L["P"], L["C"], L["F"], L["SK"], L["LT"], L["tt"], L["SIG"], L["y1"], L["yrm"]
    X, sig_days, late, binned, CM = L["X"], L["sig_days"], L["late"], L["binned"], L["CM"]
    T = P.T

    def per_day(mask):
        m = SIG & mask
        n = np.bincount(tt[m], minlength=T); h = np.bincount(tt[m & y1], minlength=T); hr = np.bincount(tt[m & yrm], minlength=T)
        return [{"date": str(P.dates[t]), "n": int(n[t]), "hits": int(h[t]), "hits_run_mixed": int(hr[t])} for t in sig_days]
    signs = {"__base__": per_day(np.ones(tt.size, bool))}
    for nm, lab in EXP_SIGN_BINS:
        i = (list(X.SIGNS[nm][1]) + ["n/a"]).index(lab)
        signs[f"{nm}[{lab}]"] = per_day(binned[nm] == i)
    signs["results_v1"] = per_day(F["results_v1"] == 1)
    for nm, fn in EXP_COMPRESSION.items():
        signs[f"compression[{nm}]"] = per_day(fn(F))
    LISTS = {s: SK[s] for s in X.STACK_NAMES}; LISTS["LEARNED_TOP20"] = LT
    dl = np.zeros(T, bool); dl[late] = True; cm = CM[("take", "p", "HALF3_TRAIL")][0]
    lists = {}
    for nm, mem in LISTS.items():
        RE = mem & dl[tt] & C["placed"] & C["filled"] & C["full"]
        vals = C["net_p_HALF3_TRAIL"]; s = np.bincount(tt[RE], weights=vals[RE], minlength=T); n = np.bincount(tt[RE], minlength=T)
        lists[nm] = [{"date": str(P.dates[t]), "n": int(n[t]), "mean": float(s[t] / n[t]), "control_mean": _fl(cm[t])} for t in late if n[t] > 0]
    sink.update({"signs": signs, "lists": lists, "late_first": str(P.dates[late[0]]), "signal_days": len(sig_days)})


CAPTURE = {"asym_map": capture_asym, "explosion_signs": capture_explosion}


# ------------------------------------------------------------------ the run
def run(study, variant, work, force=False):
    """run (or reuse) one study variant; returns (study output dict, captured series dict)"""
    assert study in STUDIES and variant in VARIANTS, (study, variant)
    work = Path(work); work.mkdir(parents=True, exist_ok=True)
    out_p, ser_p = work / f"{study}_{variant}.json", work / f"{study}_{variant}_series.json"
    fp = fingerprint(study)
    if not force and out_p.exists() and ser_p.exists():
        ser = json.loads(ser_p.read_text(encoding="utf-8"))
        if ser.get("_fingerprint") == fp:
            return json.loads(out_p.read_text(encoding="utf-8")), ser
    src = STUDIES[study].read_text(encoding="utf-8")
    sink = {}
    g = {"__name__": f"study_rerun_{study}", "__file__": str(STUDIES[study]), "OUT_DIR": work, "_DUMP": lambda L: CAPTURE[study](L, sink)}
    if study == "asym_map":
        src = _subst(src, "js = np.where(A.universe(P, t, S))[0]", "js = np.where(A.universe(P, t, S) & _KEEP(P, t))[0]")
        src = _subst(src, 'rob_ids = [r["id"] for r in sorted(edge + lead, key=lambda r: -r["excess"][PRIMARY_EXIT]["mean"])][:15]',
                     'rob_ids = [r["id"] for r in sorted(edge + lead, key=lambda r: -r["excess"][PRIMARY_EXIT]["mean"])][:15]; '
                     'rob_ids += [i_ for i_ in _EXTRA_ROBUST if i_ not in rob_ids and i_ in SEL]')
        src = _subst(src, '    (DATA / "asym_map.json").write_text(', '    _DUMP({**globals(), **locals()}); (OUT_DIR / f"asym_map_' + variant + '.json").write_text(')
        g.update({"_KEEP": keep_fn(variant), "_EXTRA_ROBUST": ASYM_EXTRA_ROBUST})
    else:
        line = '    C = {k: np.concatenate(v) for k, v in cols.items()}; F = {k: np.concatenate(v) for k, v in feats.items()}; SK = {k: np.concatenate(v) for k, v in stk.items()}\n'
        src = _subst(src, line, line + "    C, F, SK = _DROP(P, C, F, SK)\n")
        src = _subst(src, '    (DATA / "explosion_signs.json").write_text(', '    _DUMP({**globals(), **locals()}); (OUT_DIR / f"explosion_signs_' + variant + '.json").write_text(')
        g.update({"_DROP": drop_fn(variant)})
    t0 = time.time()
    exec(compile(src, str(STUDIES[study]), "exec"), g)
    g["main"]()
    sink["_fingerprint"] = fp; sink["_runtime_s"] = round(time.time() - t0, 1); sink["_variant"] = variant
    ser_p.write_text(json.dumps(sink, separators=(",", ":")), encoding="utf-8")
    return json.loads(out_p.read_text(encoding="utf-8")), sink


if __name__ == "__main__":
    if len(sys.argv) != 4:
        raise SystemExit(__doc__)
    run(sys.argv[1], sys.argv[2], sys.argv[3], force=True)
