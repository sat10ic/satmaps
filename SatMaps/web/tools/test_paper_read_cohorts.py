#!/usr/bin/env python3
"""Tests for web/tools/paper_read_cohorts.py (no prices needed). Run from SatMaps/:  python3 web/tools/test_paper_read_cohorts.py
 1. its copies of the who and wave read statistics equal the ledgers' own read functions on synthetic ready lanes;
 2. the three-rule and asym cohort choice follows the read-rule text; the verdict words follow the registered rule;
 3. on today's four ledgers, build() reproduces every ledger summary read and leaves all eight ledger files byte-identical;
 4. the committed output equals build() on today's ledgers with the committed liquid ages (byte-stable), in both copies."""
import copy, hashlib, json, sys
from pathlib import Path
import numpy as np
H = Path(__file__).resolve().parent; sys.path.insert(0, str(H))
import paper_read_cohorts as PRC
import paper_ledger_who as WHO
import paper_ledger_wave as WAVE
fails, passes = [], [0]


def check(ok, name, info=""):
    (passes.__setitem__(0, passes[0] + 1) if ok else fails.append(f"FAIL  {name}  {json.dumps(info, default=str)[:300]}"))


rng = np.random.default_rng(5)
days = [f"2027-01-{d:02d}" for d in range(1, 29)] + [f"2027-02-{d:02d}" for d in range(1, 29)]

# ---- 1a. who: stats_who == WHO.read once ready
rows = [{"lane": "PI", "sym": f"S{i}", "signal_date": days[i % 40], "status": "closed", "r_final_net": float(rng.normal(0.3, 1)), "r_net_vs_control": float(rng.normal(0.2, 1))} for i in range(70)]
reg = WHO.read(rows); mine = PRC.stats_who([r for r in rows if r["status"] == "closed"])
check(reg["ready"] and all(reg[k] == mine[k] for k in ("own_net_r_per_day", "excess_per_day", "keep")), "who: the seasoned-read statistics equal paper_ledger_who.read", [reg, mine])

# ---- 1b. wave: stats_wave == WAVE.read_lane once ready (candidate with a reference)
def wrow(lane, i, mu):
    g = float(rng.normal(mu, 4)); return {"lane": lane, "sym": f"S{i % 23}", "signal_date": days[i % 45], "fill_date": days[i % 45], "status": "closed", "gross_pct": g, "net_pct": g - 0.4, "net_R": (g - 0.4) / 5}
cand = [wrow("C3R_TRAIL", i, 1.0) for i in range(80)]; ref = [wrow("C3R_REF", i, 0.0) for i in range(80)]
reg = WAVE.read_lane(cand, ref); co = PRC.wave_cohort(cand, WAVE.READ_AT)
last = co[-1]["signal_date"]; mine = PRC.stats_wave(co, [r for r in ref if r.get("fill_date") and r["signal_date"] <= last])
keys = ("own_net_pct_per_evening", "mean_net_pct_per_trade", "top5_stocks", "net_pct_per_trade_without_top5", "minus_reference_per_evening", "keep")
check(reg["ready"] and all(reg[k] == mine[k] for k in keys), "wave: the seasoned-read statistics equal paper_ledger_wave.read_lane", {k: [reg.get(k), mine.get(k)] for k in keys})
regr = WAVE.read_lane(ref); mr = PRC.stats_wave(PRC.wave_cohort(ref, WAVE.READ_AT))
check(all(regr[k] == mr[k] for k in keys[:4]), "wave: reference-lane statistics equal read_lane")
check(len(co) == WAVE.READ_AT, "wave: the cohort is the first 60 filled trades")

# ---- 2. cohort choice and verdict words
def arow(i, picked, last):
    return {"lane": "LEADER_95", "sym": f"S{i}", "signal_date": days[i % 30], "status": "closed", "picked": picked, "last_date": last, "r_final_net": 0.1, "r_net_vs_base": 0.05}
ar = [arow(i, i % 2 == 0, f"2027-03-{1 + i // 10:02d}") for i in range(130)]       # 65 picked close before any 200th
res, co = PRC.read_asym(ar)
check(res["ready"] and res["cohort"] == "first 60 closed picked" and len(co) == 60 and all(r["picked"] for r in co), "asym: 60 closed picked come first -> the first 60 picked", res.get("cohort"))
ar2 = [arow(i, i % 10 == 0, f"2027-03-{1 + i // 20:02d}") for i in range(210)]
res2, co2 = PRC.read_asym(ar2)
check(res2["ready"] and res2["cohort"] == "first 200 closed" and len(co2) == 200, "asym: 200 closed come first -> the first 200 closed", res2.get("cohort"))
check(not PRC.read_asym(ar[:50])[0]["ready"], "asym: not ready under both counts")
tr = [{"engine": "A_CORE", "sym": f"S{i}", "signal_date": days[i % 25], "window": "forward" if i < 35 else "gap", "status": "closed", "last_date": days[(i % 25) + 3], "net_pct": 1.0, "vs_avg_net_pct": 0.5} for i in range(40)]
r3, c3 = PRC.read_3rule(tr)
check(r3["ready"] and len(c3) == 30 and all(r["window"] == "forward" for r in c3) and r3["closed"] == 35, "three-rule: the first 30 forward trades to close; gap rows never counted", r3)
check([PRC.verdict(False, False, False), PRC.verdict(True, True, True), PRC.verdict(True, True, False), PRC.verdict(True, False, True), PRC.verdict(True, True, True, judged=False)]
      == [PRC.NOT_YET, PRC.SUPPORTED, PRC.NEW_ONLY, PRC.NOT_SUP, PRC.REPORTED], "verdict words: supported only if both pass; registered alone = passes on newly-liquid entries only")
sea = PRC.seasoned_rows([{"_age": 19}, {"_age": 20}, {"_age": None}])
check(len(sea) == 1 and sea[0]["_age"] == 20, "seasoned = liquid age 20 or more; no age = not seasoned")

# ---- 3. today's ledgers: reproduces every summary read; files untouched
md5 = lambda p: hashlib.md5(Path(p).read_bytes()).hexdigest()
paths = [d / f"{nm}.json" for nm in PRC.LEDGERS for d in (PRC.PUB, PRC.DATA)]
before = {p: md5(p) for p in paths}
L = {nm: json.loads((PRC.PUB / f"{nm}.json").read_text(encoding="utf-8")) for nm in PRC.LEDGERS}
OUTJ = json.loads(PRC.OUT.read_text(encoding="utf-8"))
ages = {(r["ledger"], r["lane"], r["sym"], r["signal_date"]): r["liquid_age"] for r in OUTJ["rows"]}
amap = {}
for (lg, ln, sy, sd), a in ages.items(): amap[(sy, sd)] = a
doc = PRC.build(copy.deepcopy(L), lambda s, d: amap.get((s, d)), OUTJ["_meta"]["store"])       # raises if a ledger read is not reproduced
check(all(x["reproduces_ledger_read"] for x in doc["lanes"]), "every lane reproduces its ledger's own read figures", [x["lane"] for x in doc["lanes"] if not x["reproduces_ledger_read"]])
check(len(doc["lanes"]) == 15, "15 lanes: 3 three-rule, 3 asym, 3 who (with PI_under5), 6 wave", len(doc["lanes"]))
check({p: md5(p) for p in paths} == before, "no ledger file changed (8 md5s equal)")
check(all(v["design_copy_identical"] for v in doc["_meta"]["ledgers"].values()), "each ledger's design copy equals its public copy")

# ---- 4. committed output = build() today (byte-stable), both copies
txt = json.dumps(doc, indent=1, ensure_ascii=False) + "\n"
check(txt == PRC.OUT.read_text(encoding="utf-8"), "web/public/data/paper_read_cohorts.json equals build() on today's ledgers and its own ages")
check(PRC.OUT.read_bytes() == PRC.KEEP.read_bytes(), "design/data copy is byte-identical")
check(len(OUTJ["rows"]) == sum(len(L[nm]["rows"]) for nm in PRC.LEDGERS), "every ledger row is listed with its liquid age", len(OUTJ["rows"]))
check(OUTJ["_meta"]["prereg_md5"] == md5(PRC.PREREG), "the registration file is the one the output names (md5)")

# ---- 5. additive (16 Nov 2026): the two new files are read only as new keys
newf = [nm for nm in PRC.NEW_LEDGERS if (PRC.PUB / f"{nm}.json").exists()]
check(set(doc) == {"_meta", "lanes", "rows"} | ({"portfolios"} if "paper_portfolio_leaders" in newf else set()) | ({"results_lane"} if "paper_ledger_results" in newf else set()),
      "new top-level keys only when the new files exist", sorted(doc))
if "paper_portfolio_leaders" in newf:
    PPL = json.loads((PRC.PUB / "paper_portfolio_leaders.json").read_text(encoding="utf-8"))
    check([(x["id"], x["status"], x["first_read"]) for x in doc["portfolios"]["items"]] == [(p["id"], p["status"], p["first_read"]) for p in PPL["portfolios"]],
          "portfolios: registered state as the ledger writes it")
if "paper_ledger_results" in newf:
    check(doc["results_lane"]["reproduces_ledger_read"] and doc["results_lane"]["verdict"] in ("not read yet", "waiting for the comparison", "supported (forward, exploratory)",
          "passes on newly-liquid entries only", "not supported"), "results lane: registered read reproduced, verdict word registered")

for x in fails: print(x)
print(f"{passes[0]} of {passes[0] + len(fails)} PASS")
sys.exit(1 if fails else 0)
