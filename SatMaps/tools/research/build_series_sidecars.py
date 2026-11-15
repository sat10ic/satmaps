#!/usr/bin/env python3
"""Per-evening series behind the LAB statistics stamps (16 Nov 2026; build-graph node STAT_NEFF_INSUFFICIENT_N).

Every LAB stamp showed a raw count because no study result file stores the per-evening series an effective sample needs. This writes
SIDECAR files (the audited result files are not edited): for each stamped row of web/tools/build_findings.py whose study can be re-run
here, the row is re-derived through the study's own code (tools/research/study_rerun.py, variant "orig", the study's own loader) and its
per-evening series is stored with a check that aggregating the series reproduces the audited headline for that row.

  design/data/series/asym_map_series.json         study 1 (asymmetry map): 32 stamps
  design/data/series/explosion_signs_series.json  study 2 (explosion signs): 25 stamps

Each entry, keyed "<finding>.<stamp>" as in findings.json: unit, the series [{date, n, value}] where value = that evening's mean net R
(trades) or that evening's explosion rate (stock-days: hits / n), the checks (audited value, value from the series, equal?), and
N = the number of evenings in the series. An entry whose checks do not all pass is NOT stored (listed under _meta.not_stored with why).
Tolerance: exact at the study's own rounding (4 decimals, as asym_core.boot / explosion_signs.r4 round); counts exact.
N_eff = N(1-rho)/(1+rho), rho = lag-1 autocorrelation of the per-evening values over NEIGHBOURING evenings of the study's calendar only
(_meta.calendar; pairs across a gap are not counted, the sum is scaled by (N-1)/pairs), clamped to [0, 1] so N_eff <= N: the formula of
build_findings.n_eff; stored here for the report and recomputed by build_findings from the series.
Usage, from SatMaps/: BHAV=<folder> python3 tools/research/build_series_sidecars.py [--work DIR]     Test: tools/research/test_build_series_sidecars.py
"""
import argparse, hashlib, json, os, sys, tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent; ROOT = HERE.parents[1]
sys.path.insert(0, str(ROOT / "web" / "tools")); sys.path.insert(0, str(HERE))
DATA = ROOT / "design" / "data"; SER = DATA / "series"
DP = 4
PX = "HALF3_TRAIL"

RULES = {"stalk_list": "C|STALK_TOP12|LOW3", "stalk_fires": "C|STALK_FIRE|LOW3", "rule_first_push": "C|A_CORE|own:MID", "rule_quiet_buying": "C|ENGINE_B|own:CL15",
         "rule_tight_above_cost": "C|AVWAP|own:LOW5P", "rule_ignition": "C|IGN|own:MID", "rule_ignition_gated": "C|GATED|own:MID", "rule_group_push": "C|A_GROUP|own:MID"}
TYPES = ("YOUNG", "BOUNCE", "IN_MOTION", "NEAR_HIGH", "PULLBACK", "QUIET")
ER, RS95 = "D|IN_MOTION|ret5_pct|20..999|LOW3", "D|ALL|rs63|95..101|LOW3"
# finding.stamp -> the asym_map row (None = the BASE combination NEXT_OPEN|LOW3); "robust" = the row without its five largest gross-R stocks
ASYM_STAMPS = {"average_stock.main": (None, "plain"), "tightness.tight": ("D|ALL|coil3|0..0.8|LOW3", "plain"), "tightness.loose": ("D|ALL|coil3|1.8..99|LOW3", "plain"),
               **{f"{f}.main": (r, "plain") for f, r in RULES.items()},
               **{f"type_{ty}_{st}.main": (f"B|{ty}|{st}|LOW3", "plain") for ty in TYPES for st in ("rising", "choppy", "falling")},
               "in_motion_20.main": (ER, "plain"), "in_motion_20.robust": (ER, "robust"), "leaders.main": (RS95, "plain")}
# finding.stamp -> (series key in the capture, audited path, which hits)
EXP_STAMPS = {"sign_results_filed.lift": ("results_v1", ["results_sign", "results_v1"], "hits"),
              "sign_results_filed.lift_buyable": ("results_v1", ["results_sign", "results_v1"], "hits_run_mixed"),
              "sign_just_exploded.today_lift": ("ret_today[10+]", ["signs", "ret_today", "10+"], "hits"),
              "sign_just_exploded.two_to_five_lift": ("since10_split[2-5 sessions ago]", ["signs", "since10_split", "2-5 sessions ago"], "hits"),
              "sign_character.three_plus_lift": ("n10_60[3+]", ["signs", "n10_60", "3+"], "hits"),
              "sign_character.none_in_a_year_lift": ("since10_split[none]", ["signs", "since10_split", "none"], "hits"),
              "sign_delivery.lift": ("deliv_z[2+]", ["signs", "deliv_z", "2+"], "hits"), "sign_delivery.pocket_lift": ("pocket[yes]", ["signs", "pocket", "yes"], "hits"),
              "sign_volume.lift": ("vol_x[4+]", ["signs", "vol_x", "4+"], "hits"),
              "sign_group_sympathy.one_peer_lift": ("theme_expl_other[1]", ["signs", "theme_expl_other", "1"], "hits"),
              "sign_group_sympathy.two_peers_lift": ("theme_expl_other[2+]", ["signs", "theme_expl_other", "2+"], "hits"),
              **{f"sign_compression.{k}_lift": (f"compression[{nm}]", ["compression_summary", nm], "hits") for k, nm in (
                  ("narrowest7", "narrowest range of 7"), ("inside_day", "inside day"), ("span_under_1", "3-day span under 1 normal day"),
                  ("volume3_under_half", "last 3 sessions' volume under half the median"), ("volume_under_half", "today's volume under half its 50-session median"))}}
LISTS = ("S1", "S2", "S3", "S4", "S5", "S6", "S7", "S8", "LEARNED_TOP20")


def rnd(x):
    return None if x is None else round(float(x), DP)


def rho_neff(values, pos=None):
    """lag-1 autocorrelation over neighbouring evenings (pos = calendar index; None = contiguous), clamped to [0, 1], and N(1-rho)/(1+rho):
    the formula of web/tools/build_findings.n_eff"""
    x = [float(v) for v in values]; n = len(x)
    if n < 2: return None, None
    m = sum(x) / n; d = sum((v - m) ** 2 for v in x)
    pairs = [i for i in range(n - 1) if pos is None or pos[i + 1] - pos[i] == 1]
    rho = 0.0 if d == 0 or not pairs else min(1.0, max(0.0, sum((x[i] - m) * (x[i + 1] - m) for i in pairs) / d * (n - 1) / len(pairs)))
    return rho, n * (1 - rho) / (1 + rho)


CAL = {}      # the study's calendar of evenings {date: index}, set by build() before the entries are made


def entry(unit, series, checks, note):
    ok = all(c["equal"] for c in checks)
    vals = [s["value"] for s in series]
    rho, ne = rho_neff(vals, [CAL[s["date"]] for s in series] if CAL else None)
    return ok, {"unit": unit, "note": note, "n_evenings": len(series), "n_total": sum(s["n"] for s in series), "rho_lag1": None if rho is None else round(rho, 6),
                "n_eff": None if ne is None else round(ne, 3), "checks": checks, "series": series}


def chk(what, audited, got, rounding=True):
    g = rnd(got) if rounding else got
    return {"what": what, "audited": audited, "from_series": g, "equal": audited == g}


def asym_entries(cap, aud):
    rows = {r["id"]: r for r in aud["rows"]}; out, bad = {}, {}
    for key, (rid, kind) in ASYM_STAMPS.items():
        if rid is None:
            ser = [{"date": s["date"], "n": s["n"], "value": s["mean"]} for s in cap["base"]["NEXT_OPEN|LOW3"]]
            a = aud["base"]["NEXT_OPEN|LOW3"]
            checks = [chk("trades (n)", a["n"], sum(s["n"] for s in ser), False),
                      chk(f"net R per trade ({PX})", a["net_mean_r"][PX], sum(s["n"] * s["value"] for s in ser) / sum(s["n"] for s in ser)),
                      chk("net R per day (mean over evenings)", a["day_net_mean_r_primary_exit"]["mean"], sum(s["value"] for s in ser) / len(ser)),
                      chk("evenings", a["day_net_mean_r_primary_exit"]["days"], len(ser), False)]
            note = "the average liquid stock (BASE, next open, LOW3 stop): each evening's mean net R a trade"
        elif kind == "plain":
            c = cap["rows"][rid]; r = rows[rid]
            ser = [{"date": s["date"], "n": s["n"], "value": s["mean"]} for s in c["series"] if s["n"]]
            exs = [s["mean"] - s["base_mean"] for s in c["series"] if s["n"]]
            checks = [chk("trades (n)", r["n"], sum(s["n"] for s in ser), False),
                      chk(f"net R per trade ({PX})", r["net_mean_r"][PX], sum(s["n"] * s["value"] for s in ser) / sum(s["n"] for s in ser)),
                      chk("net R per day (mean over evenings)", r["day_net_mean_r_primary_exit"]["mean"], sum(s["value"] for s in ser) / len(ser)),
                      chk("excess over BASE per day", r["excess"][PX]["mean"], sum(exs) / len(exs)),
                      chk("evenings", r["days"], len(ser), False)]
            note = f"asym_map row {rid}: each signal evening's mean net R a trade ({PX}, cost in)"
        else:
            c = cap["rows"][rid]; cc = aud["robustness"][rid]["concentration"]
            ser = [{"date": s["date"], "n": s["n"], "value": s["mean"]} for s in c["without_top5"]["series"]]
            checks = [chk("net R per trade without the top five", cc["net_mean_r_per_trade_without_top_5_stocks"], sum(s["n"] * s["value"] for s in ser) / sum(s["n"] for s in ser)),
                      chk("net R per day without the top five", cc["net_mean_r_per_day_without_top_5_stocks"]["mean"], sum(s["value"] for s in ser) / len(ser)),
                      chk("evenings", cc["net_mean_r_per_day_without_top_5_stocks"]["days"], len(ser), False),
                      chk("the five stocks", cc["top_5_stocks"], c["without_top5"]["stocks"], False)]
            note = f"asym_map row {rid} without its five largest gross-R stocks (the robustness check): each evening's mean net R a trade"
        ok, e = entry("trades", ser, checks, note)
        (out if ok else bad)[key] = e if ok else {"why": [c_ for c_ in checks if not c_["equal"]]}
    return out, bad


def exp_entries(cap, aud):
    out, bad = {}, {}; base = cap["signs"]["__base__"]
    def get(path):
        if path[0] == "signs": return next(b for b in aud["signs"][path[1]]["bins"] if b["bin"] == path[2])
        return aud[path[0]][path[1]]
    for key, (sk, path, hk) in EXP_STAMPS.items():
        s_ = cap["signs"][sk]; a = get(path)
        H, N = sum(x[hk] for x in s_), sum(x["n"] for x in s_); HB, NB = sum(x[hk] for x in base), sum(x["n"] for x in base)
        lift_key = "lift_run_mixed" if hk == "hits_run_mixed" else "lift"
        checks = [chk("stock-days (n)", a["n"], N, False), chk(lift_key, a[lift_key], (H / N) / (HB / NB))]
        ser = [{"date": x["date"], "n": x["n"], "hits": x[hk], "value": x[hk] / x["n"]} for x in s_ if x["n"]]
        note = (f"explosion_signs {'/'.join(path)}: each signal evening's next-day explosion rate among its stock-days"
                + (" (RUN or MIXED explosions only)" if hk == "hits_run_mixed" else "") + "; evenings with no stock-day in the sign carry no value")
        ok, e = entry("stock-days", ser, checks, note)
        (out if ok else bad)[key] = e if ok else {"why": [c_ for c_ in checks if not c_["equal"]]}
    for nm in LISTS:
        key = f"list_tiers.{nm}"; s_ = cap["lists"][nm]; v = aud["verdict"][nm]
        ser = [{"date": x["date"], "n": x["n"], "value": x["mean"]} for x in s_]
        exs = [x["mean"] - x["control_mean"] for x in s_]
        checks = [chk("late fills with a full horizon", v["late_fills_full_horizon"], sum(x["n"] for x in ser), False),
                  chk("own net R per day, late (pessimistic, HALF3_TRAIL)", v["own_net_pess_HALF3_per_day_late"]["mean"], sum(x["value"] for x in ser) / len(ser)),
                  chk("net R per trade, late", v["net_pess_HALF3_per_trade_late"], sum(x["n"] * x["value"] for x in ser) / sum(x["n"] for x in ser)),
                  chk("excess over the control per day, late", v["excess_late"]["mean"], sum(exs) / len(exs))]
        ok, e = entry("trades", ser, checks, f"explosion_signs list {nm}, last 40% of evenings, take-the-gap: each evening's mean net R a fill (pessimistic, HALF3_TRAIL)")
        (out if ok else bad)[key] = e if ok else {"why": [c_ for c_ in checks if not c_["equal"]]}
    return out, bad


def md5(p):
    return hashlib.md5(Path(p).read_bytes()).hexdigest()


def build(work):
    import study_rerun as SR
    res = {}
    for study, fn in (("asym_map", asym_entries), ("explosion_signs", exp_entries)):
        aud_p = DATA / f"{study}.json"; aud = json.loads(aud_p.read_text(encoding="utf-8"))
        _, cap = SR.run(study, "orig", work)
        cal = [x["date"] for x in (cap["base"]["NEXT_OPEN|LOW3"] if study == "asym_map" else cap["signs"]["__base__"])]
        CAL.clear(); CAL.update({d: i for i, d in enumerate(cal)})
        good, bad = fn(cap, aud)
        extra = {"base_series": [{"date": x["date"], "n": x["n"], "hits": x["hits"], "hits_run_mixed": x["hits_run_mixed"]} for x in cap["signs"]["__base__"]]} if study == "explosion_signs" else {}
        res[study] = {**extra, "_meta": {"built_by": "tools/research/build_series_sidecars.py", "study": f"tools/research/{study}.py", "study_md5": md5(HERE / f"{study}.py"),
                                "audited_file": f"design/data/{study}.json", "audited_md5": md5(aud_p), "rerun": "tools/research/study_rerun.py variant orig (the study's own code and loader, stalk_core.load_panel)",
                                "N": "evenings: the number of signal evenings in the series (an evening with no trade or stock-day in the row carries no value)",
                                "n_eff": ("N(1-rho)/(1+rho), rho = lag-1 autocorrelation of the per-evening values over neighbouring evenings of the calendar "
                                          "only (a gap is not bridged; sum scaled by (N-1)/pairs), clamped to [0, 1] so N_eff <= N (build_findings.n_eff)"),
                                "calendar": cal, "calendar_rule": ("every signal evening of the study's window, in order (BASE evenings for study 1, "
                                                                   "the signal evenings for study 2): neighbours for rho"),
                                "tolerance": "exact at the study's own rounding (4 decimals); counts exact", "stored": len(good), "not_stored": bad}, "stamps": good}
    return res


def dumps(doc):
    return json.dumps(doc, indent=0, separators=(",", ":")) + "\n"


def main():
    ap = argparse.ArgumentParser(); ap.add_argument("--work", default=os.environ.get("FIRST_ENTRY_WORK", str(Path(tempfile.gettempdir()) / "first_entry_check_s12"))); a = ap.parse_args()
    if not os.environ.get("BHAV"): raise SystemExit("BHAV (folder of NSE daily files) is required")
    SER.mkdir(parents=True, exist_ok=True)
    for study, doc in build(a.work).items():
        (SER / f"{study}_series.json").write_text(dumps(doc), encoding="utf-8")
        m = doc["_meta"]; print(f"{study}: {m['stored']} stored, {len(m['not_stored'])} not stored {list(m['not_stored'])}")


if __name__ == "__main__":
    main()
