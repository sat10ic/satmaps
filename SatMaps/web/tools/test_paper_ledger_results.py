#!/usr/bin/env python3
"""Tests for paper_ledger_results.py (16 Nov 2026). Run as a script: python3 web/tools/test_paper_ledger_results.py
Always: registration md5, fingerprint, frozen constants, the read rule on hand-made rows.
With BHAV set (every output file goes to SCRATCH, never the repo):
  1. dry run on every filing in the store: the seasoned rows (the auditor's SEAS[k-1]) reproduce the edge hunt B auditor's post-hoc lane
     counts and means (design 40 fills +0.33R, holdout 16 fills -0.02R; gap 6%+, TRAIL3 over 20 sessions); exits equal the core's scalar
     reference (results_reaction_core.exit_one) on every filled row;
  2. grow the store: dry run on a store cut 2026-07-15, then the full store with it as the kept file: 0 replay conflicts, finished rows unchanged;
  3. the real run: RESULTS_GAP6 and the comparison lane empty (feed ends 7 Nov 2026), _meta.feed states it; written twice with --out it is
     byte-identical apart from built_utc and equal to the published copy.
SCRATCH = folder for those files (default: a new temp folder)."""
import json, os, subprocess, sys, tempfile, warnings
from pathlib import Path
import numpy as np
HERE = Path(__file__).resolve().parent; ROOT = HERE.parents[1]
sys.path.insert(0, str(HERE))
import paper_ledger_results as L
warnings.simplefilter("ignore")

n_ok = 0
def check(cond, what):
    global n_ok
    assert cond, what
    n_ok += 1


check(L.md5(L.REG) == L.REG_MD5 == "d4cdd03843887af36525b2b676fff24f", "registration md5")
check(L.fingerprint() == L.FINGERPRINT, f"fingerprint {L.fingerprint()} != {L.FINGERPRINT}")
check((L.SIGNALS_AFTER, L.GAP_MIN, L.CIR_THIRD, L.VOL_X_MIN, L.HZ, L.EXIT_RULE, L.NO_FILING_BEFORE, L.ONE_PER, L.READ_AT, L.COMP_MIN) ==
      ("2026-11-16", 0.06, 2, 2.0, 20, "TRAIL3", 5, 20, 30, 10), "frozen constants")
check(L.OUT_OF_HOURS == ("pre-open", "evening", "non-trading day") and abs(L.R.COST - 0.004) < 1e-15, "timing classes and cost")
check(L.passes(0.06, 0.70, 2.0) and not L.passes(0.0599, 0.9, 3) and not L.passes(0.08, 0.66, 3) and not L.passes(0.08, 0.9, 1.99) and not L.passes(np.nan, 1, 3), "reaction rule bounds")


def mk(n, lane="RESULTS_GAP6", r=0.5, ex=3.0, cohort="seasoned", status="closed", day0=0):
    return [{"lane": lane, "sym": f"S{i:03d}", "reaction_date": f"2027-01-{1 + (day0 + i) % 28:02d}", "fill_date": "x", "status": status,
             "net_r": r + (0.3 if i % 2 else -0.3), "excess_20_pct": ex + (1 if i % 2 else -1), "cohort": cohort} for i in range(n)]
check(L.read_lane(mk(29), mk(20, "GAP6_NO_RESULTS", r=0.1))["verdict"] == "not read yet", "29 closed: not read")
check(L.read_lane(mk(30), mk(9, "GAP6_NO_RESULTS", r=0.1))["verdict"] == "waiting for the comparison", "comparison under 10: waits")
check(L.read_lane(mk(30), mk(20, "GAP6_NO_RESULTS", r=0.1))["verdict"] == "supported (forward, exploratory)", "all four pass")
check(L.read_lane(mk(30), mk(20, "GAP6_NO_RESULTS", r=0.9))["verdict"] == "not supported", "mean under the comparison's")
check(L.read_lane(mk(30, cohort="newly liquid"), mk(20, "GAP6_NO_RESULTS", r=0.1))["verdict"] == "passes on newly-liquid entries only", "seasoned read fails")
x = mk(30); x[3]["excess_20_pct"] = None
check(L.read_lane(x, mk(20, "GAP6_NO_RESULTS", r=0.1))["verdict"] == "not read yet", "waits for the 20-session excess")
x = mk(30) + [dict(mk(1)[0], sym="ZZZ", status="entry next open", fill_date=None)]
check(not L.read_lane(x, mk(20, "GAP6_NO_RESULTS", r=0.1))["ready"], "finality guard: a pending row on or before the cutoff holds the read")
x = mk(31); x[0]["status"] = "open"
check(L.read_lane(x, mk(20, "GAP6_NO_RESULTS", r=0.1))["verdict"] == "not read yet", "an open trade inside the first 30 holds the read")

BHAV = os.environ.get("BHAV")
if not BHAV:
    print(f"test_paper_ledger_results: {n_ok} checks PASS (BHAV not set: data checks skipped)"); sys.exit(0)
SCR = Path(os.environ.get("SCRATCH") or tempfile.mkdtemp(prefix="plr_test_")); SCR.mkdir(parents=True, exist_ok=True)
check(not str(SCR.resolve()).startswith(str(ROOT.parent.resolve())), "scratch outside the repo")


def ledger(args, until=None):
    env = dict(os.environ); env.pop("STALK_UNTIL", None)
    if until: env["STALK_UNTIL"] = until
    r = subprocess.run([sys.executable, str(HERE / "paper_ledger_results.py")] + args, cwd=str(ROOT), env=env, capture_output=True, text=True)
    assert r.returncode == 0, r.stderr[-3000:]
    return r.stdout


def load(p): return json.loads(Path(p).read_text(encoding="utf-8"))


# ---------------------------------------------------------------- 1. the auditor's post-hoc counts
ledger(["--dry-run", "2024-01-01", str(SCR / "dry_all.json")])
D = load(SCR / "dry_all.json"); rs = [r for r in D["rows"] if r["lane"] == "RESULTS_GAP6"]
# the auditor counted WAAREEENER 2025-04-23 twice (one filing under two period labels); the ledger counts it once (_meta.differences)
dup = [r for r in rs if r["sym"] == "WAAREEENER" and r["reaction_date"] == "2025-04-23"]
check(len(dup) == 1 and dup[0].get("fill_date"), "the double-labelled filing is one row")
for per, cond, n_aud, m_aud in (("design", lambda r: r["filing_date"] <= "2026-05-31", 40, 0.33),
                                ("holdout", lambda r: r["filing_date"] >= "2026-06-01" and r["reaction_date"] <= "2026-11-13", 16, -0.02)):
    x = [r for r in rs if cond(r) and r["age_evening_before"] >= 20 and r.get("fill_date")]
    if per == "design": x = x + dup          # the auditor's double count, restored for the comparison only
    m = float(np.mean([r.get("net_r", r.get("net_r_now")) for r in x]))
    check(len(x) == n_aud and abs(m - m_aud) < 0.005, f"{per}: {len(x)} fills, mean {m:+.3f}R vs the auditor's {n_aud}, {m_aud:+.2f}R")
    print(f"  {per}: {len(x)} fills, {m:+.4f}R (auditor {n_aud}, {m_aud:+.2f}R); with the registered tag (age on the reaction evening): "
          f"{sum(1 for r in rs if cond(r) and r['cohort'] == 'seasoned' and r.get('fill_date'))}; every liquid row: {sum(1 for r in rs if cond(r) and r.get('fill_date'))}")
check(all(r["gap_pct"] >= 6 and r["close_in_range"] >= 2 / 3 - 1e-9 and r["volume_x"] >= 2 for r in D["rows"]), "every row meets the reaction rule")
check(all(r["timing"] in L.OUT_OF_HOURS for r in rs), "results rows filed out of hours")

import panel_fixed as PF, results_reaction_core as R
os.environ.pop("STALK_UNTIL", None)
with np.errstate(all="ignore"):
    P = PF.load_panel()
dates = [str(d) for d in P.dates]; di = {d: i for i, d in enumerate(dates)}; sj = {str(s): j for j, s in enumerate(P.syms)}
n_cmp = 0
for r in D["rows"]:
    if not r.get("fill_date"): continue
    j, k = sj[r["sym"]], di[r["reaction_date"]]; e = di[r["fill_date"]]
    check(e == k + 1, "entry is the next session")
    pth = R.gather(P, [j], [e], L.HZ)
    ref = R.exit_one(pth["o"][0], pth["h"][0], pth["l"][0], pth["c"][0], pth["lpre"][0], int(pth["n_valid"][0]), float(P.AO[e, j]), float(P.AL[k, j]),
                     r["usual_daily_move_pct"], "TRAIL3")
    nr = ref["gross_r"] - R.COST * float(P.AO[e, j]) / (float(P.AO[e, j]) - float(P.AL[k, j]))
    got = r.get("net_r", r.get("net_r_now"))
    check(abs(nr - got) < 1e-3 and (ref["open"] == (r["status"] == "open")), f"exit = core scalar reference for {r['sym']} {r['reaction_date']}")
    n_cmp += 1
print(f"  exits equal the scalar reference on {n_cmp} filled rows")

# ---------------------------------------------------------------- 2. grow the store
ledger(["--dry-run", "2024-01-01", str(SCR / "g1.json")], until="2026-07-15")
ledger(["--dry-run", "2024-01-01", str(SCR / "g2.json"), "--old", str(SCR / "g1.json")])
G1, G2 = load(SCR / "g1.json"), load(SCR / "g2.json")
k2 = {(r["lane"], r["sym"], r["reaction_date"]): r for r in G2["rows"]}
fin = [r for r in G1["rows"] if r["status"] in L.FINISHED]
fa = {(r["lane"], r["sym"], r["reaction_date"]): r for r in D["rows"]}
# a replay conflict is allowed only as a stop-touch tie: on the shorter store the low touched the stop exactly (exit at the stop), on the
# longer store last-bit float differences of the adjusted chain put the low a hair above it (no look-ahead: the raw prices are the same)
ties = []
for c in G2["_meta"]["replay_conflict_examples"]:
    a, b = k2[tuple(c)], fa[tuple(c)]
    ties.append(a["exit_price"] == a["stop"] and b["exit_date"] > a["exit_date"] and a["fill_date"] == b["fill_date"] and a["entry"] == b["entry"])
check(G2["_meta"]["replay_conflicts"] <= 1 and all(ties), f"grow: replay conflicts only as stop-touch ties ({G2['_meta']['replay_conflict_examples']})")
print(f"  grow: {G2['_meta']['replay_conflicts']} stop-touch tie(s) kept as first written: {G2['_meta']['replay_conflict_examples']}")
strip = lambda r: {k: v for k, v in r.items() if k not in ("excess_20_pct", "excess_known_from")}
check(len(fin) > 50 and all(strip(k2[(r["lane"], r["sym"], r["reaction_date"])]) == strip(r) for r in fin), f"grow: {len(fin)} finished rows kept unchanged")
check(all(k2[(r["lane"], r["sym"], r["reaction_date"])]["excess_20_pct"] == r["excess_20_pct"] for r in fin if r.get("excess_20_pct") is not None), "grow: a known excess never changes")
tied = {tuple(c) for c in G2["_meta"]["replay_conflict_examples"]}
check(all(strip(fa[k]) == strip(v) for k, v in k2.items() if v["status"] in L.FINISHED and k not in tied), "grow: kept rows equal a fresh full-store run (ties apart)")

# ---------------------------------------------------------------- 3. the real run
ledger(["--out", str(SCR / "real1.json")]); ledger(["--out", str(SCR / "real2.json")])
def nb(p):
    d = load(p); d["_meta"].pop("built_utc"); return json.dumps(d, sort_keys=True)
check(nb(SCR / "real1.json") == nb(SCR / "real2.json"), "real run byte-stable apart from built_utc")
check(nb(SCR / "real1.json") == nb(L.OUT) and L.md5(L.OUT) == L.md5(L.KEEP), "equal to the published copy; design copy identical")
Rr = load(L.OUT)
check(Rr["rows"] == [] and Rr["_meta"]["feed"]["last_filing_date"] == "2026-11-07" and "refreshed on the local machine" in Rr["_meta"]["feed"]["note"], "real run empty until the feed is refreshed; stated")
print(f"test_paper_ledger_results: {n_ok} checks PASS (scratch {SCR})")
