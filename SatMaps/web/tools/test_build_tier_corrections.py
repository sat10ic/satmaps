#!/usr/bin/env python3
"""Tests for the dated tier-correction layer (16 Nov 2026). Run from SatMaps/: python3 web/tools/test_build_tier_corrections.py
(1) design/data/tier_corrections.json is what build_tier_corrections.build() writes (generated, not hand-written) and every figure
re-reads from its key path; (2) load(): absent file = [], unknown row id = hard error, stale original tier = hard error; (3) the poly
read's applier (build_poly_read.correct_matrix / annotate_corrected) on hand-made poly_core-shaped cells: applied, no file = no change,
a correction no cell reads = hard error; (4) the board's applier (build_asym_board.apply_corrections): applied on copies, none = same
objects, unknown row id = hard error; (5) the shipped payloads carry the correction (poly_read.json, asym_board.json)."""
import copy, json, sys, tempfile
from pathlib import Path
H = Path(__file__).resolve().parent; sys.path.insert(0, str(H))
import build_tier_corrections as TC

ROOT = TC.ROOT
n_ok = 0


def check(cond, what):
    global n_ok
    assert cond, what
    n_ok += 1


def raises(fn):
    try:
        fn()
    except SystemExit:
        return True
    return False


# ---- (1) generated, every figure by key
doc = json.loads(TC.OUT.read_text(encoding="utf-8"))
fresh = TC.build()
check(json.dumps(fresh["corrections"], sort_keys=True) == json.dumps(doc["corrections"], sort_keys=True), "tier_corrections.json equals build() (generated, not hand-written)")
check(fresh["_meta"]["inputs"] == doc["_meta"]["inputs"], "input md5s are current")
c = doc["corrections"][0]
check(c["row"] == "D|IN_MOTION|ret5_pct|20..999|LOW3" and c["key"] == "MOTION_20", "the one correction is MOTION_20's row")
check((c["original_tier"], c["corrected_tier"], c["date"], c["audit_commit"]) == ("EDGE", "LEAD", "2026-11-16", "9596453"), "EDGE -> LEAD, 16 Nov, audit commit 9596453")
check(c["source"]["file"] == "design/data/first_entry_check_s12.json", "source is the check's JSON")
check(c["tier_words"]["long"] == "beats a random stock; not shown to make money (corrected 16 Nov: was 'shown to make money' before stocks newly on the liquid list were removed)", "long tier words")
check(c["tier_words"]["short"] == "Beats random only", "short tier words")
check(set(c["figures"]) == set(c["figure_sources"]), "every figure has a key path")
docs = {}
for k, s in c["figure_sources"].items():
    d = docs.setdefault(s["file"], json.loads((ROOT / s["file"]).read_text(encoding="utf-8")))
    check(TC.resolve(d, s["path"]) == c["figures"][k], f"figure {k} re-reads from {s['file']}")
F = c["figures"]
check((F["original.trades"], F["corrected.trades"]) == (716, 577), "716 -> 577 trades (the check's own figures)")
check(F["corrected.net_r_per_day.lo"] < 0 < F["corrected.excess_per_day.lo"], "corrected: own range crosses zero, excess range above zero (LEAD, not EDGE)")
check(F["rows_passing.with"] == 1 and F["rows_passing.without"] == 0, "rows passing the pre-set rule: 1 before, 0 after")
check(all(F[f"robust.{k}.tier"] == "LEAD" for k in ("k10", "k20", "k40", "row_only")), "LEAD under 10 / 20 / 40-evening definitions and row-only removal")

# ---- (2) load()
check(TC.load(Path(tempfile.gettempdir()) / "no_such_tier_corrections.json") == [], "absent file -> no corrections")
amap = json.loads((ROOT / "design/data/asym_map.json").read_text(encoding="utf-8"))
TIERS = {r["id"]: r.get("tier") for r in amap["rows"]}
check(len(TC.load(TC.OUT, known_rows=set(TIERS), tiers=TIERS)) == 1, "the shipped file loads against asym_map.json")
with tempfile.TemporaryDirectory() as td:
    bad = copy.deepcopy(doc); bad["corrections"][0]["row"] = "D|NO_SUCH|row|0..1|LOW3"
    pb = Path(td) / "bad.json"; pb.write_text(json.dumps(bad))
    check(raises(lambda: TC.load(pb, known_rows=set(TIERS), tiers=TIERS)), "unknown row id -> hard error")
    stale = copy.deepcopy(doc); stale["corrections"][0]["original_tier"] = "LEAD"
    ps = Path(td) / "stale.json"; ps.write_text(json.dumps(stale))
    check(raises(lambda: TC.load(ps, known_rows=set(TIERS), tiers=TIERS)), "original tier not the study's -> hard error")

# ---- (3) the poly read's applier on hand-made cells (poly_core field names)
import build_poly_read as BPR
import poly_core as PC
ROW = c["row"]


def cell(tier="EDGE", cls="money", state="choppy"):
    return {"row": ROW, "tested": True, "tier": tier, "tier_words": f"shown to make money ({PC.POOLED})", "scope": PC.scope_pooled(state), "trades": 716, "days": 232,
            "market_phases": 38, "net_r_per_trade": 0.1614, "net_r_per_day": {"mean": 0.1889, "lo": 0.0401, "hi": 0.4366, "days": 232},
            "excess_over_random_per_day": {"mean": 0.4627, "lo": 0.2992, "hi": 0.7194, "days": 232}, "q": 0.0052, "tier_class": cls, "tonight": state == "choppy"}


def mx():
    return {"MOTION_20": {s: cell(state=s) for s in ("rising", "choppy", "falling")},
            "QUIET": {s: {"row": f"B|QUIET|{s}|LOW3", "tested": True, "tier": "NONE", "tier_words": "no advantage shown", "tier_class": "none"} for s in ("rising", "choppy", "falling")}}


m0 = mx(); before = copy.deepcopy(m0)
check(BPR.correct_matrix(m0, []) == {} and m0 == before, "no corrections -> the matrix is unchanged")
m1 = mx(); hit = BPR.correct_matrix(m1, [c])
x = m1["MOTION_20"]["choppy"]
check(list(hit) == ["MOTION_20"], "the MOTION_20 playbook is the corrected one")
check(x["tier"] == "LEAD" and x["tier_class"] == "beats", "applied: tier LEAD, class beats")
check(x["tier_words"] == c["tier_words"]["long"] + f" ({PC.POOLED})", "applied: long tier words, pooled scope kept")
check(x["trades"] == 577 and x["net_r_per_trade"] == F["corrected.net_r_per_trade"] and x["net_r_per_day"]["lo"] == F["corrected.net_r_per_day.lo"]
      and x["excess_over_random_per_day"]["mean"] == F["corrected.excess_per_day.mean"] and x["q"] == F["corrected.q"], "applied: the corrected pooled record, from the file")
check(x["original"]["tier"] == "EDGE" and x["original"]["trades"] == 716 and x["original"]["net_r_per_day"]["mean"] == 0.1889, "the original kept under `original`")
check(x["correction"]["date"] == "2026-11-16" and "market_phases" in x["correction"]["not_corrected"], "correction note, with the figures it does not correct named")
check(m1["QUIET"] == before["QUIET"], "other playbooks untouched")
check(raises(lambda: BPR.correct_matrix({"QUIET": mx()["QUIET"]}, [c])), "a correction no cell reads -> hard error")
# annotate: board sentences for the corrected tiers
rows = [{"sym": "AAA", "playbook": {"id": "MOTION_20"}, "plan": {"status": "stop too wide: no plan"}, "evidence": {"tier": "LEAD", "tier_class": "beats", "overlays": {"MOTION_20": dict(x)}}},
        {"sym": "BBB", "playbook": {"id": "QUIET"}, "plan": {"status": "plan"}, "evidence": {"tier": "NONE", "tier_class": "none", "overlays": {}}}]
for r in rows:
    r["evidence"]["overlays"].get("MOTION_20", {}).pop("correction", None)
bd = PC.board(rows, "choppy", m1)
out = {"board": bd, "playbooks": {pb: {"by_state": cells} for pb, cells in m1.items()}, "rows": rows}
BPR.annotate_corrected(out, hit, "choppy")
check(bd["shown_to_make_money"]["count"] == 0 and bd["shown_to_make_money"]["routed_but_stop_too_wide"] == 0, "no money list, no money rows too wide")
check(bd["beats_random_only"]["by_playbook"].get("MOTION_20") == 1, "the corrected playbook's row counts under 'beats a random stock'")
check("no playbook has been shown to make money" in bd["nothing_to_do_sentence"] and "forward-paper lanes are the test now" in bd["nothing_to_do_sentence"], "nothing-to-do sentence says no playbook made money")
check(bd["correction"]["date"] == "2026-11-16", "board correction block: dated")
check(bd["correction"]["routed_stop_too_wide"] == 1 and bd["correction"]["legend_money"].startswith("none tonight"), "board correction block: the too-wide name counted, legend note")
check(rows[0]["evidence"]["correction"]["corrected_tier"] == "LEAD" and rows[0]["evidence"]["original"]["tier"] == "EDGE", "row evidence carries original + note")
check("correction" in rows[0]["evidence"]["overlays"]["MOTION_20"], "overlay evidence carries the note")
check("correction" not in rows[1]["evidence"], "rows of other playbooks carry no note")
check(all("original" in v and "correction" in v for v in bd["matrix"]["MOTION_20"].values()), "board cells carry original + note")

# ---- (4) the board's applier
import build_asym_board as BAB
mm = {"edge_rows": [ROW], "lead_rows": ["X"], "tiers": {"EDGE": 1, "LEAD": 1, "NONE": 0}}
rr = {ROW: {"id": ROW, "tier": "EDGE"}, "X": {"id": "X", "tier": "LEAD"}}
mm2, rr2 = BAB.apply_corrections(mm, rr, [])
check(mm2 is mm and rr2 is rr, "board: no corrections -> the same objects")
mm3, rr3 = BAB.apply_corrections(mm, rr, [c])
check(mm3["edge_rows"] == [] and mm3["lead_rows"] == ["X", ROW] and mm3["tiers"] == {"EDGE": 0, "LEAD": 2, "NONE": 0}, "board: EDGE list empty, row counted LEAD")
check(rr3[ROW]["tier"] == "LEAD" and rr3[ROW]["tier_original"] == "EDGE" and rr[ROW]["tier"] == "EDGE" and mm["edge_rows"] == [ROW], "board: copies corrected, loaded rows untouched")
check(raises(lambda: BAB.apply_corrections(mm, {"X": rr["X"]}, [c])), "board: unknown row id -> hard error")

# ---- (5) shipped payloads
PR = json.loads((ROOT / "web/public/data/poly_read.json").read_text(encoding="utf-8"))
check(all(v.get("tier_class") != "money" for cells in PR["board"]["matrix"].values() for v in cells.values()), "poly_read.json: no board cell is 'money'")
check(all(v["tier"] == "LEAD" and v["original"]["tier"] == "EDGE" for v in PR["board"]["matrix"]["MOTION_20"].values()), "poly_read.json: MOTION_20 LEAD with the EDGE original kept")
check(PR["board"]["shown_to_make_money"]["count"] == 0 and PR["board"]["correction"]["playbook"] == "MOTION_20", "poly_read.json: empty money list by correction")
check(PR["_meta"]["tier_corrections"]["md5"] == TC._md5(TC.OUT), "poly_read.json: built from the current correction file")
AB = json.loads((ROOT / "web/public/data/asym_board.json").read_text(encoding="utf-8"))
check(AB["edge"] == [] and AB["_meta"]["edge_rows"] == [] and AB["_meta"]["tiers"]["EDGE"] == 0 and AB["_meta"]["tier_corrections"]["tiers_in_map"]["EDGE"] == 1, "asym_board.json: edge empty by correction, map counts kept beside")
print(f"{n_ok} checks PASS")
