#!/usr/bin/env python3
"""Tests for paper_ledger_wave.py (14 Nov 2026). Run as a script: python3 web/tools/test_paper_ledger_wave.py
Always: the fingerprint, the frozen lanes (no add-on, the six recipes), the read rule on hand-made rows, the exit words.
With BHAV set (the NSE daily files), also:
  1. dry run with the start moved back to 2026-06-01 (written to SCRATCH only) against the study's own functions
     (tools/research/ride_the_wave.build / entries / run_walks on the same corrected panel): over the overlap (signals up to the study's last
     signal evening) every lane has the same filled trades, fill dates, entries, exit dates, exit prices and net R / net % (1e-6; optimistic
     bound too), and each finished row's same-day control equals ride_the_wave.control_means for its evening and band;
  2. stop paths agree with the walk's exits (a stop exit sells at or under the stop in force; a next-open exit follows a close signal);
  3. the real run (from 13 Nov) written twice with --out is byte-identical apart from built_utc, and equal to the published copy.
SCRATCH = folder for the dry-run and re-run files (default: the system temp folder)."""
import json, os, subprocess, sys, tempfile, time
from pathlib import Path
import numpy as np
HERE = Path(__file__).resolve().parent; ROOT = HERE.parents[1]
sys.path.insert(0, str(HERE)); sys.path.insert(0, str(ROOT / "tools" / "research"))
import paper_ledger_wave as L

n_ok = 0
def check(cond, what):
    global n_ok
    assert cond, what
    n_ok += 1


# ---------------------------------------------------------------- frozen block
check(L.fingerprint() == L.FINGERPRINT, f"fingerprint {L.fingerprint()} != {L.FINGERPRINT}")
check({k: v["recipe"] for k, v in L.LANES.items()} == {"C3R_REF": "E1S1X1A0", "C3R_TRAIL": "E1S3X4A0", "C3R_TRAIL_NOTIME": "E1S3X3A0", "COMBO_REF": "E1S1X1A0",
                                                         "COMBO_CONFIRM_TRAIL": "E3S1X3A0", "VOL_TRAIL": "E1S3X4A0"}, "lane recipes")
check(all(v["recipe"].endswith("A0") for v in L.LANES.values()), "no add-on in any lane")
check({k: v["pool"] for k, v in L.LANES.items()} == {"C3R_REF": "C3R", "C3R_TRAIL": "C3R", "C3R_TRAIL_NOTIME": "C3R", "COMBO_REF": "OWNER_COMBO",
                                                       "COMBO_CONFIRM_TRAIL": "OWNER_COMBO", "VOL_TRAIL": "ALL_VOLATILE"}, "lane pools")
check(all(L.LANES[v["vs"]]["pool"] == v["pool"] and L.LANES[v["vs"]]["role"] == "reference" for v in L.LANES.values() if "vs" in v), "candidate vs its pool's reference")
check(L.FINGERPRINT_HISTORY[0]["fingerprint"] == "017e9decdd329df0" and L.FINGERPRINT_HISTORY[-1]["fingerprint"] is None and "0 rows" in L.FINGERPRINT_HISTORY[-1]["reason"], "fingerprint history")
check("finality guard" in L.READ_RULE and set(L.PENDING) == {"waiting", "order working", "waiting for confirmation", "entry next open"}, "guard in the rule text")
check(L.FINISHED + L.PENDING + ("open", "exit pending") == L.STATUSES or set(L.FINISHED) | set(L.PENDING) | {"open", "exit pending"} == set(L.STATUSES), "every status is finished, pending or filled")
check(L.SIGNALS_AFTER == "2026-11-13" and L.COST_PCT == 0.40 and L.READ_AT == 60 and abs(L.W.COST - 0.004) < 1e-15, "dates and constants")


# ---------------------------------------------------------------- read rule on hand-made rows
def mk(lane, i, net, day=None, sym=None, status="closed"):
    sd = day or f"2027-{1 + i // 28:02d}-{1 + i % 28:02d}"
    return {"lane": lane, "sym": sym or f"S{i}", "signal_date": sd, "fill_date": sd, "status": status, "net_pct": net, "net_R": net / 10, "gross_pct": net + 0.4}

rng = np.random.default_rng(3)
good = [mk("C", i, 3.0 + rng.normal(0, 1)) for i in range(60)]
ref = [mk("R", i, 0.0 + rng.normal(0, 1)) for i in range(60)]
r = L.read_lane(good[:59], ref); check(not r["ready"] and r["cohort_filled"] == 59, "not ready under 60")
r = L.read_lane(good[:59] + [mk("C", 59, 3.0, status="open")], ref); check(not r["ready"] and r["cohort_closed"] == 59, "not ready while one of the 60 is open")
r = L.read_lane(good, ref); check(r["ready"] and r["keep"] and r["verdict"] == "KEPT", f"good lane kept {r}")
r = L.read_lane(good, ref[:-1] + [dict(ref[-1], status="open")]); check(not r["ready"] and r["reference_trades_to_close"] == 1, "waits for the reference")
r = L.read_lane(good + [mk("C", 70, -50.0)], ref); check(r["ready"] and r["cohort_filled"] == 60, "61st trade outside the cohort")
bad_a = [mk("C", i, 0.1 + rng.normal(0, 3)) for i in range(60)]; ref_low = [mk("R", i, -20.0) for i in range(60)]
r = L.read_lane(bad_a, ref_low); check(r["ready"] and not r["keep"] and r["own_net_pct_per_evening"]["lo"] <= 0, "(a) fails: dropped")
r = L.read_lane(good, [mk("R", i, 3.5 + rng.normal(0, 1)) for i in range(60)]); check(r["ready"] and not r["keep"] and r["minus_reference_per_evening"]["lo"] <= 0, "(b) fails: dropped")
conc = [mk("C", i, (200.0 if i < 5 else -0.5), sym=(f"TOP{i}" if i < 5 else f"S{i}")) for i in range(60)]
r = L.read_lane(conc, ref_low); check(r["ready"] and r["net_pct_per_trade_without_top5"] < 0 and not r["keep"] and sorted(r["top5_stocks"]) == [f"TOP{i}" for i in range(5)], "(c) fails: dropped")
few_days = [mk("C", i, 3.0 + rng.normal(0, 1), day=f"2027-01-{1 + i % 10:02d}") for i in range(60)]
r = L.read_lane(few_days, [mk("R", i, -5.0, day=f"2027-01-{1 + i % 10:02d}") for i in range(60)]); check(r["ready"] and r["own_net_pct_per_evening"] is None and not r["keep"], "no range under 20 evenings: not kept")
r = L.read_lane(good); check(r["ready"] and "keep" not in r, "reference / control lanes are not kept or dropped")
# finality guard: an earlier-signal row still pending could fill later and displace one of the first 60
cut = good[-1]["signal_date"]; early = good[10]["signal_date"]
for st in L.PENDING:
    pend = {"lane": "C", "sym": "LATEFILL", "signal_date": early, "status": st}
    r = L.read_lane(good + [pend], ref); check(not r["ready"] and r["pending_on_or_before_cutoff"] == 1, f"pending '{st}' before the cut-off blocks the read")
    r = L.read_lane(good + [dict(pend, signal_date=cut)], ref); check(not r["ready"], f"pending '{st}' on the cut-off evening blocks the read")
r = L.read_lane(good + [{"lane": "C", "sym": "LATER", "signal_date": "2099-01-01", "status": "order working"}], ref); check(r["ready"], "pending after the cut-off does not block")
for st in ("expired", "not working", "no confirmation", "not taken"):
    r = L.read_lane(good + [{"lane": "C", "sym": "DEAD", "signal_date": early, "status": st}], ref); check(r["ready"], f"finished unfilled row '{st}' does not block")
# the displacement itself: once that row fills (here a big loss), it enters the 60 and the 60th trade drops out
filled_late = mk("C", 10, -40.0, day=early, sym="LATEFILL"); filled_late["fill_date"] = early
r_without = L.read_lane(good, ref); r_with = L.read_lane(good + [filled_late], ref)
check(r_with["ready"] and r_with["mean_net_pct_per_trade"] < r_without["mean_net_pct_per_trade"] - 0.5, "the late fill displaces the 60th trade and changes the read")
r = L.read_lane(good, ref + [{"lane": "R", "sym": "REFPEND", "signal_date": early, "status": "waiting for confirmation"}])
check(not r["ready"] and r["reference_pending_on_or_before_cutoff"] == 1, "a pending reference row before the cut-off blocks (b)")
check(L.exit_words(0, True, None, "X3", 3).startswith("opened under") and L.exit_words(1, False, "time stop", "X4", 7).startswith("not up 3%")
      and L.exit_words(2, False, None, "X3", 39).startswith("40 sessions: sold at the close"), "exit words")
print(f"fast checks: {n_ok} passed")


# ---------------------------------------------------------------- data checks
if not os.environ.get("BHAV"):
    print("BHAV not set: data checks skipped"); sys.exit(0)
t0 = time.time(); SCR = Path(os.environ.get("SCRATCH") or tempfile.gettempdir()); SCR.mkdir(parents=True, exist_ok=True)
dry = SCR / "paper_ledger_wave_dry_20260601.json"
subprocess.run([sys.executable, str(HERE / "paper_ledger_wave.py"), "--dry-run", "2026-06-01", str(dry)], check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
D = json.loads(dry.read_text(encoding="utf-8")); rows = D["rows"]
print(f"dry run written ({time.time()-t0:.0f}s): {len(rows)} rows")

import ride_the_wave as RW
import combo_core as K, wave_core as W
P = L.CFR.load_panel_chainfix(); T = P.T; dates = [str(d) for d in P.dates]
B = RW.build(P, t0, pools=("C3R", "OWNER_COMBO", "ALL_VOLATILE")); cap = B["cap"]; k0 = int(np.searchsorted(np.array(dates), "2026-06-01", side="left"))
AUX = {"VX": W.volx_all(P), "M10": None, "M20": None}
rw_rows = B["rows"]; NB = len(K.ADR_BANDS) - 1
print(f"study build on the same panel ({time.time()-t0:.0f}s); overlap signals {dates[k0]}..{dates[cap]}")
report = {}
cache = {}
for lane, LL in L.LANES.items():
    rec = LL["recipe"]; e_, s_, x_ = rec[:2], rec[2:4], rec[4:6]
    if (e_, s_) not in cache: cache[(e_, s_)] = RW.entries(P, B, e_, s_, **AUX)
    TT = cache[(e_, s_)]
    wk = RW.run_walks(P, TT, e_, s_, keep_events=True, only={(x_, "A0", "p"), (x_, "A0", "o")})
    p, o = wk[(x_, "A0", "p")], wk.get((x_, "A0", "o"))
    tt = rw_rows["t"][TT["row"]]; band_all = rw_rows["band"][TT["row"]]
    CTp = RW.control_means(T, tt, band_all, p["net_pct"]); CTr = RW.control_means(T, tt, band_all, p["net_R"])
    sel = np.where(rw_rows["first"][LL["pool"]][TT["row"]] & (tt >= k0))[0]
    study = {}
    for i in sel:
        j = int(TT["j"][i]); d = int(TT["d"][i]); f = TT["f"][i]
        study[(P.syms[j], dates[int(tt[i])])] = {"fill": dates[d], "entry": TT["entry"][i] * f, "exit": dates[d + int(p["exit_k"][i])], "exit_px": p["exit_px"][i] * f,
                                                 "net_R": p["net_R"][i], "net_pct": p["net_pct"][i], "opt_R": o["net_R"][i] if o is not None else None}
    mine = {(r["sym"], r["signal_date"]): r for r in rows if r["lane"] == lane and r.get("fill_date") and r["signal_date"] <= dates[cap]}
    both = set(study) & set(mine); bad = []
    for k in both:
        s, m = study[k], mine[k]
        ok = (m["status"] == "closed" and s["fill"] == m["fill_date"] and abs(s["entry"] - m["entry"]) <= 1e-4 and s["exit"] == m["exit_date"] and abs(s["exit_px"] - m["exit_price"]) <= 1e-4
              and abs(s["net_R"] - m["net_R"]) <= 1e-6 and abs(s["net_pct"] - m["net_pct"]) <= 1e-6 and (s["opt_R"] is None or abs(s["opt_R"] - m["net_R_optimistic"]) <= 1e-6))
        if not ok: bad.append(k)
    only_mine = sorted(set(mine) - set(study)); only_study = sorted(set(study) - set(mine))
    # ledger-only trades are allowed only for E3 entries later than T-40 (FORWARD_DIFF)
    fwd = [k for k in only_mine if e_ == "E3" and dates.index(mine[k]["fill_date"]) > T - W.HORIZON]
    check(not bad, f"{lane}: {len(bad)} trades differ, e.g. {bad[:3]}")
    check(not only_study, f"{lane}: study trades missing from the ledger {only_study[:3]}")
    check(len(fwd) == len(only_mine), f"{lane}: ledger-only trades not explained by FORWARD_DIFF {sorted(set(only_mine) - set(fwd))[:3]}")
    # controls (finished rows of the overlap with a known control)
    nc = 0; badc = []
    for r in rows:
        if r["lane"] != lane or "control_same_day" not in r or r["signal_date"] > dates[cap]: continue
        t = dates.index(r["signal_date"]); b = r["band"]; cs = r["control_same_day"]
        exp = CTp[t, b] if b >= 0 else np.nan
        if np.isfinite(exp):
            nc += 1
            if not (abs(cs["net_pct"] - exp) <= 1e-6 and abs(cs["net_R"] - CTr[t, b]) <= 1e-6): badc.append((r["sym"], r["signal_date"]))
        elif cs.get("trades", 0) != 0: badc.append((r["sym"], r["signal_date"], "band should have no control"))
    check(not badc, f"{lane}: controls differ {badc[:3]}")
    report[lane] = {"study_trades": len(study), "ledger_trades": len(mine), "matched": len(both) - len(bad), "ledger_only_E3_after_T-40": len(fwd), "controls_matched": nc - len(badc)}
    print(f"  {lane}: {report[lane]}")

# stop paths vs exits
nsp = 0
for r in rows:
    if r["status"] != "closed": continue
    sp = r["stop_path"]; last = sp[-1]
    check(last[0] == r["exit_date"], f"path ends on the exit session {r['lane']} {r['sym']}")
    if r["exit_reason"].startswith("stop"): check(last[1] is not None and abs(r["exit_price"] - last[1]) <= 2e-4, f"stop exit at the stop {r['lane']} {r['sym']} {r['exit_price']} {last}")
    if r["exit_reason"].startswith("opened under"): check(last[1] is not None and r["exit_price"] <= last[1] + 2e-4, f"gap exit under the stop {r['lane']} {r['sym']}")
    if "next open" in r["exit_reason"]: check(r["recipe"][4:6] in ("X3", "X4") and len(sp) >= 2 and sp[-2][2] is not None, f"next-open exit follows a close rule {r['lane']} {r['sym']}")
    if r["recipe"][2:4] == "S3": check(all(x[1] is None for x in sp[:3]) and all(x[1] is not None for x in sp[3:]), f"S3 has no stop for 3 sessions {r['sym']}")
    nsp += 1
print(f"  stop paths checked on {nsp} closed rows")

# real run: byte-stable apart from built_utc, equal to the published copy
outs = [SCR / "paper_ledger_wave_run1.json", SCR / "paper_ledger_wave_run2.json"]
for o in outs: subprocess.run([sys.executable, str(HERE / "paper_ledger_wave.py"), "--out", str(o)], check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
def strip(p):
    d = json.loads(Path(p).read_text(encoding="utf-8")); d["_meta"].pop("built_utc", None); return json.dumps(d, indent=1)
check(strip(outs[0]) == strip(outs[1]), "real run byte-stable on re-run apart from built_utc")
if L.OUT.exists(): check(strip(outs[0]) == strip(L.OUT) and L.OUT.read_bytes() == L.KEEP.read_bytes(), "published copy equals the re-run; public and design copies identical")
R = json.loads(outs[0].read_text(encoding="utf-8"))
print("  real run: " + "; ".join(f"{s['lane']} signals {s['signals']} waiting {s['waiting']}" for s in R["summary"]))
print(f"all checks passed: {n_ok} ({time.time()-t0:.0f}s)")
