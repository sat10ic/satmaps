#!/usr/bin/env python3
"""Study findings for the screens (14 Nov 2026): one file the clean screens read, web/public/data/findings.json.

Generated from the two audited studies' result files (the asymmetry map of 13 Nov and the upper-circuit precursor study of
14 Nov) and the two forward paper ledgers. Nothing here is typed: every number in a finding is read from a result file and
recorded in the finding's `numbers` with its `source` (file and key path); every sentence is formatted from those numbers.
Definitional numbers in a sentence (the "3" of "three times its risk", the "20" of "20% in five sessions") are listed in
`terms` with the key path that holds them in its name or text. web/tools/test_build_findings.py re-reads every one.

Key paths: a list of keys; a segment "[k=v]" picks the element of a list whose field k equals v.
Verdict phrases (exactly three, or "not_measured" for a description such as the zero line):
  shown to make money                             study 1 tier EDGE (own result's range above zero, and the other pre-set rules)
  beats a random stock; not shown to make money   study 1 tier LEAD, study 2 BEATS RANDOM ONLY, a sign with lift above 1
  no advantage shown                              study 1 tier NONE, study 2 NOTHING, a sign with lift at or under 1

Run from SatMaps/:  python web/tools/build_findings.py
Test:               python web/tools/test_build_findings.py
"""
import hashlib
import json
from datetime import date
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]  # SatMaps/
OUT = ROOT / "web" / "public" / "data" / "findings.json"

F_MAP = "design/data/asym_map.json"
F_PORT = "design/data/asym_portfolio.json"
F_EXP = "design/data/explosion_signs.json"
F_BOARD = "web/public/data/asym_board.json"
F_WATCH = "web/public/data/explosion_watch.json"
F_LGA = "web/public/data/paper_ledger_asym.json"
F_LG = "web/public/data/paper_ledger.json"
F_CF = "design/data/combo_factors.json"
F_CP = "web/public/data/combo_pool.json"
F_FU = "design/data/followup_tests.json"
F_X = "design/data/rs_group_audit_extra.json"      # the group-strength audit's newly-liquid measures (16 Nov 2026; descriptive)
F_RG = "design/data/rs_group_strength.json"
# the 16 Nov LAB wave (exploratory studies since the last LAB update; LAB only)
F_RW = "design/data/ride_the_wave.json"
F_TS = "design/data/tool_signals.json"
F_TSX = "design/data/tool_signals_audit_extra.json"
F_CFX = "design/data/chain_fix_comparison.json"
F_SA = "web/public/data/stock_axes.json"           # market block: the market-state transition table (REGIME_TRANSITION_TABLE)
F_PW = "web/public/data/paper_ledger_who.json"     # the lane count on LAB's head line
F_PV = "web/public/data/paper_ledger_wave.json"
# the 16 Nov tier correction (EDGE -> LEAD for the in-motion-20 row), a dated layer on top of the audited files, which stay as audited
F_TC = "design/data/tier_corrections.json"         # web/tools/build_tier_corrections.py
F_S12 = "design/data/first_entry_check_s12.json"   # the first-entry check of studies 1 and 2 (with / without newly-liquid stocks)
F_AUD = "design/data/first_entry_check_s12_audit.json"   # its independent audit's own output (definition robustness, account without top N)
# the 18 Nov long-history tests (2010-2026 daily files downloaded in the cloud; registered before each run; main session alone, no independent auditor)
F_LONG = "design/data/edge_hunt_long.json"         # every evening-rule account on 11 unseen windows
F_EE = "design/data/edge_hunt_e.json"              # new listings
F_EF = "design/data/edge_hunt_f.json"              # slow momentum portfolio
F_EF2 = "design/data/edge_hunt_f2.json"            # its robustness sweep
F_EG = "design/data/edge_hunt_g.json"              # tightening ranges with drying volume
F_EH = "design/data/edge_hunt_h.json"              # softening the momentum rule's fall
FILES = [F_MAP, F_PORT, F_EXP, F_BOARD, F_WATCH, F_LGA, F_LG, F_CF, F_CP, F_FU, F_X, F_RG, F_RW, F_TS, F_TSX, F_CFX, F_SA, F_PW, F_PV, F_TC, F_S12, F_AUD, F_LONG, F_EE, F_EF, F_EF2, F_EG, F_EH]
DOCS = {f: json.loads((ROOT / f).read_text()) for f in FILES}

SHOWN, BEATS, NONE_, NM = "shown to make money", "beats a random stock; not shown to make money", "no advantage shown", "not_measured"
TIER_VERDICT = {"EDGE": SHOWN, "LEAD": BEATS, "NONE": NONE_, "MAKES MONEY": SHOWN, "BEATS RANDOM ONLY": BEATS, "NOTHING": NONE_}
SENTENCE = "replay evidence from NSE daily files; history ranks ideas, forward paper judges them"


def resolve(doc, path):
    x = doc
    for seg in path:
        if isinstance(seg, str) and seg.startswith("[") and seg.endswith("]") and "=" in seg and isinstance(x, list):
            k, v = seg[1:-1].split("=", 1)
            hit = [e for e in x if isinstance(e, dict) and str(e.get(k)) == v]
            if len(hit) != 1:
                raise KeyError(f"{seg}: {len(hit)} matches")
            x = hit[0]
        else:
            x = x[seg]
    return x


def md5(f):
    return hashlib.md5((ROOT / f).read_bytes()).hexdigest()


def dword(iso, year=True):
    d = date.fromisoformat(iso[:10])
    return f"{d.day} {d.strftime('%b')}" + (f" {d.year}" if year else "")


# ---------- print formatting (rounding only) ----------
MINUS = "−"


def sg(x, d=2):
    s = f"{abs(x):.{d}f}"
    return (MINUS if x < 0 and float(s) != 0 else "+") + s


def sgh(x, d=3):
    """sg with half-up rounding of the JSON's decimal value: the 16 Nov corrections print as the study reports do (a stored 0.0445 is +0.045)"""
    from decimal import Decimal, ROUND_HALF_UP
    return sg(float(Decimal(repr(float(x))).quantize(Decimal(1).scaleb(-d), rounding=ROUND_HALF_UP)), d)


def p1(x, d=1):
    return f"{x:.{d}f}%"


def tx(x, d=2):
    return f"{x:.{d}f} times"


def n(x):
    return f"{int(round(x)):,}"


WORDS = {0: "none", 1: "one", 2: "two", 3: "three", 4: "four", 5: "five", 6: "six", 7: "seven", 8: "eight", 9: "nine", 10: "ten"}


class Finding:
    def __init__(self, fid, study, window, as_of):
        self.d = {"id": fid, "study": study, "window": window["text"], "window_source": window["source"], "as_of": as_of,
                  "headline": "", "verdict": NM, "numbers": {}, "source": {}, "terms": {}}

    def num(self, key, f, path):
        v = resolve(DOCS[f], path)
        self.d["numbers"][key] = v
        self.d["source"][key] = {"file": f, "path": path}
        return v

    def term(self, tok, f, path):
        resolve(DOCS[f], path)  # the path must exist
        self.d["terms"][tok] = {"file": f, "path": path}
        return tok

    def set(self, **kw):
        self.d.update(kw)
        return self.d


A, P, E, LGA, LG = DOCS[F_MAP], DOCS[F_PORT], DOCS[F_EXP], DOCS[F_LGA], DOCS[F_LG]
AW = A["_meta"]["window"]
ES = E["_meta"]["split"]

WIN = {
    "map": {"text": f"{AW['signal_days']} trading days of signals, {dword(AW['first_signal'])} to {dword(AW['last_signal'])}",
            "source": {"days": [F_MAP, ["_meta", "window", "signal_days"]], "first": [F_MAP, ["_meta", "window", "first_signal"]], "last": [F_MAP, ["_meta", "window", "last_signal"]]}},
    "port": {"text": f"one simulated account, signal days {dword(P['_meta']['signals'][:10])} to {dword(P['_meta']['signals'][-10:])}, held to {dword(P['benchmark']['marked_to'])}",
             "source": {"first": [F_PORT, ["_meta", "signals"]], "last": [F_PORT, ["benchmark", "marked_to"]]}},
    "exp": {"text": f"{E['base']['signal_days']} trading days, {dword(E['_meta']['signal_window'][:10])} to {dword(E['_meta']['signal_window'][12:22])}",
            "source": {"days": [F_EXP, ["base", "signal_days"]], "first": [F_EXP, ["_meta", "signal_window"]]}},
    "late": {"text": f"the last {ES['late_days']} trading days, {dword(ES['late'][:10], False)} to {dword(ES['late'][-10:])}",
             "source": {"days": [F_EXP, ["_meta", "split", "late_days"]], "range": [F_EXP, ["_meta", "split", "late"]]}},
    "lga": {"text": f"forward from the {dword(LGA['_meta']['first_signal'])} close, each trading day",
            "source": {"first": [F_LGA, ["_meta", "first_signal"]]}},
}
CF = DOCS[F_CF]
OCW = CF["pools"]["OWNER_COMBO"]["window"]


def pool_win(k):
    pl = CF["pools"][k]
    w = pl["window"]
    return {"text": f"{pl['evenings']} trading days, {dword(w[:10])} to {dword(w[-10:])}",
            "source": {"days": [F_CF, ["pools", k, "evenings"]], "first": [F_CF, ["pools", k, "window"]], "last": [F_CF, ["pools", k, "window"]]}}


WIN["combo"] = pool_win("OWNER_COMBO")
ASOF = {"combo": CF["_meta"]["built_at"][:10], "map": A["_meta"]["generated_on_session"], "port": P["benchmark"]["marked_to"], "exp": E["_meta"]["built_at"][:10],
        "lga": LGA["_meta"]["session"], "lg": LG["_meta"]["session"]}

out = {}


def add(fd):
    out[fd["id"]] = fd


def row(rid):
    return ["rows", f"[id={rid}]"]


H = "HALF3_TRAIL"

# ======================= the zero line and the average stock =======================
f = Finding("zero_line", "asymmetry map", WIN["map"], ASOF["map"])
t = f.num("trades", F_MAP, ["_meta", "null", "model", "trades"])
p3 = f.num("reach_3x_pct", F_MAP, ["_meta", "null", "LOW3", "p_hit_pct", "3R"])
th = f.num("theory_3x_pct", F_MAP, ["_meta", "null", "LOW3", "theory_pct", "3R"])
g = f.num("gross_per_trade", F_MAP, ["_meta", "null", "LOW3", "gross_mean_r", H])
nt = f.num("net_per_trade", F_MAP, ["_meta", "null", "LOW3", "net_mean_r", H])
f.term("3", F_MAP, ["_meta", "null", "LOW3", "p_hit_pct", "3R"])
add(f.set(headline=f"A trade with no edge, run through the same rules on {n(t)} made-up prices that drift neither up nor down, reached 3x its risk "
                   f"{p1(p3, 2)} of the time (theory {p1(th)}) and averaged {sg(nt)} per ₹1 risked after cost ({sg(g, 3)} before it).",
          verdict=NM, kind="zero"))

f = Finding("average_stock", "asymmetry map", WIN["map"], ASOF["map"])
b = ["base", "NEXT_OPEN|LOW3"]
net = f.num("net_per_trade", F_MAP, b + ["net_mean_r", H])
nn = f.num("trades", F_MAP, b + ["n"])
p3 = f.num("reach_3x_pct", F_MAP, b + ["p_hit_pct", "3R"])
f.num("net_per_day", F_MAP, b + ["day_net_mean_r_primary_exit", "mean"])
f.num("net_per_day_lo", F_MAP, b + ["day_net_mean_r_primary_exit", "lo"])
f.num("net_per_day_hi", F_MAP, b + ["day_net_mean_r_primary_exit", "hi"])
f.term("3", F_MAP, b + ["p_hit_pct", "3R"])
add(f.set(headline=f"A random liquid stock, bought at the next open every evening with a stop under its last three days' low, averaged {sg(net)} per ₹1 risked "
                   f"after cost over {n(nn)} trades; {p1(p3)} reached 3x their risk before the stop.",
          verdict=NM, kind="zero"))

# ======================= tightness =======================
TIGHT, LOOSE = "D|ALL|coil3|0..0.8|LOW3", "D|ALL|coil3|1.8..99|LOW3"
f = Finding("tightness", "asymmetry map and upper-circuit study", WIN["map"], ASOF["map"])
ts = f.num("tight_stopped3_pct", F_MAP, row(TIGHT) + ["stopped_within_3_pct"])
ls = f.num("loose_stopped3_pct", F_MAP, row(LOOSE) + ["stopped_within_3_pct"])
t3 = f.num("tight_reach_3x_pct", F_MAP, row(TIGHT) + ["p_hit_pct", "3R"])
l3 = f.num("loose_reach_3x_pct", F_MAP, row(LOOSE) + ["p_hit_pct", "3R"])
tn = f.num("tight_net_per_trade", F_MAP, row(TIGHT) + ["net_mean_r", H])
ln = f.num("loose_net_per_trade", F_MAP, row(LOOSE) + ["net_mean_r", H])
f.num("tight_trades", F_MAP, row(TIGHT) + ["n"])
f.num("loose_trades", F_MAP, row(LOOSE) + ["n"])
f.num("tight_tier", F_MAP, row(TIGHT) + ["tier"])
cl = f.num("span_under_1_lift", F_EXP, ["compression_summary", "3-day span under 1 normal day", "lift"])
vl = f.num("volume_under_half_lift", F_EXP, ["compression_summary", "today's volume under half its 50-session median", "lift"])
f.term("3", F_MAP, row(TIGHT) + ["p_hit_pct", "3R"])
add(f.set(headline=f"The tightest stocks were stopped out within three sessions {p1(ts, 1)} of the time against {p1(ls, 1)} for the loosest, reached 3x their risk "
                   f"less often ({p1(t3)} against {p1(l3)}) and averaged {sg(tn, 3)} per ₹1 risked a trade against {sg(ln, 3)}; the evening after a tight three days a "
                   f"big up day came {tx(cl)} as often as for any stock, after a very quiet volume day {tx(vl)}.",
          note=f"Coiling describes the chart; in the replay it was not a sign that a move is near: tight stocks lost more per ₹1 risked than loose ones "
               f"({sg(tn, 3)} against {sg(ln, 3)}) and had a big up day the next day {tx(cl)} as often as any stock.",
          verdict=TIER_VERDICT[DOCS[F_MAP]["rows"][[r["id"] for r in A["rows"]].index(TIGHT)]["tier"]],
          caveat="A tight stock gives a small stop; the small stop is hit sooner and the cost is a bigger share of it. One window of history.", kind="study1",
          defs={"tight": f"last three days' span under {TIGHT.split('|')[3].split('..')[1]} normal days", "loose": f"{LOOSE.split('|')[3].split('..')[0]} normal days or more"}))

# ======================= rule sets and stalk lists =======================
RULES = [("stalk_list", "C|STALK_TOP12|LOW3", "The stalk list's top 12 names each evening", ("12", "STALK_TOP12")),
         ("stalk_fires", "C|STALK_FIRE|LOW3", "Stalk names bought the day they fired", None),
         ("rule_first_push", "C|A_CORE|own:MID", "The first-push rule", None),
         ("rule_quiet_buying", "C|ENGINE_B|own:CL15", "Quiet buying near the high", None),
         ("rule_tight_above_cost", "C|AVWAP|own:LOW5P", "Tight above the average cost", None),
         ("rule_ignition", "C|IGN|own:MID", "The ignition-day rule", None),
         ("rule_ignition_gated", "C|GATED|own:MID", "Ignition days that pass the gates", None),
         ("rule_group_push", "C|A_GROUP|own:MID", "The first push with its group", None)]
for fid, rid, name, tm in RULES:
    f = Finding(fid, "asymmetry map", WIN["map"], ASOF["map"])
    tier = f.num("tier", F_MAP, row(rid) + ["tier"])
    net = f.num("net_per_trade", F_MAP, row(rid) + ["net_mean_r", H])
    tr = f.num("trades", F_MAP, row(rid) + ["n"])
    dm = f.num("own_per_day", F_MAP, row(rid) + ["day_net_mean_r_primary_exit", "mean"])
    f.num("own_per_day_lo", F_MAP, row(rid) + ["day_net_mean_r_primary_exit", "lo"])
    f.num("own_per_day_hi", F_MAP, row(rid) + ["day_net_mean_r_primary_exit", "hi"])
    ex = f.num("excess_per_day", F_MAP, row(rid) + ["excess", H, "mean"])
    exlo = f.num("excess_per_day_lo", F_MAP, row(rid) + ["excess", H, "lo"])
    exhi = f.num("excess_per_day_hi", F_MAP, row(rid) + ["excess", H, "hi"])
    f.num("median_risk_pct", F_MAP, row(rid) + ["median_risk_pct"])
    if tm:
        f.term(tm[0], F_MAP, row(rid) + ["id"])
    vs = ("better than a random stock" if ex >= 0 else "worse than a random stock")
    tail = {"LEAD": f"{sg(ex)} a day {vs}, still a loss on its own" if dm < 0 else f"{sg(ex)} a day {vs}",
            "NONE": (f"{sg(ex)} a day {vs}, not by enough to count" if exlo > 0 else f"{sg(ex)} a day against a random stock, and that range crosses zero" if exhi > 0 else f"{sg(ex)} a day {vs}"),
            "EDGE": f"{sg(ex)} a day {vs}"}[tier]
    extra = ""
    fd = {}
    if fid == "rule_first_push":
        ss = "C|A_CORE|STRONG_START|MID"
        sn = f.num("strong_start_net_per_trade", F_MAP, row(ss) + ["net_mean_r", H])
        st = f.num("strong_start_trades", F_MAP, row(ss) + ["n"])
        f.num("strong_start_tier", F_MAP, row(ss) + ["tier"])
        f.num("strong_start_own_per_day", F_MAP, row(ss) + ["day_net_mean_r_primary_exit", "mean"])
        f.num("strong_start_own_per_day_lo", F_MAP, row(ss) + ["day_net_mean_r_primary_exit", "lo"])
        f.num("strong_start_own_per_day_hi", F_MAP, row(ss) + ["day_net_mean_r_primary_exit", "hi"])
        extra = f"; bought at the next close after a strong start, {sg(sn)} a trade over {n(st)} trades, its range crossing zero"
    add(f.set(headline=f"{name} averaged {sg(net)} per ₹1 risked a trade after cost over {n(tr)} trades; {tail}{extra}.",
              verdict=TIER_VERDICT[tier], name=name, kind="study1",
              caveat="Each rule with its own stop; one window of history; a random liquid stock itself lost money in this window, so beating it is a low bar."))

# ======================= stock types by market state =======================
TYPE_WORD = {"YOUNG": "Recent listings", "BOUNCE": "Beaten-down stocks", "IN_MOTION": "Stocks already moving", "NEAR_HIGH": "Strong stocks near their high",
             "PULLBACK": "Strong stocks pulling back", "QUIET": "Quiet stocks (the rest)"}
for typ in TYPE_WORD:
    for st in ("rising", "choppy", "falling"):
        rid = f"B|{typ}|{st}|LOW3"
        f = Finding(f"type_{typ}_{st}", "asymmetry map", WIN["map"], ASOF["map"])
        tier = f.num("tier", F_MAP, row(rid) + ["tier"])
        net = f.num("net_per_trade", F_MAP, row(rid) + ["net_mean_r", H])
        tr = f.num("trades", F_MAP, row(rid) + ["n"])
        f.num("own_per_day", F_MAP, row(rid) + ["day_net_mean_r_primary_exit", "mean"])
        f.num("own_per_day_lo", F_MAP, row(rid) + ["day_net_mean_r_primary_exit", "lo"])
        f.num("own_per_day_hi", F_MAP, row(rid) + ["day_net_mean_r_primary_exit", "hi"])
        ex = f.num("excess_per_day", F_MAP, row(rid) + ["excess", H, "mean"])
        f.num("excess_per_day_lo", F_MAP, row(rid) + ["excess", H, "lo"])
        f.num("excess_per_day_hi", F_MAP, row(rid) + ["excess", H, "hi"])
        ld = f.num("late_days", F_MAP, row(rid) + ["net_late", "days"])
        w5t = f.num("without_top5_per_trade", F_MAP, ["robustness", rid, "concentration", "net_mean_r_per_trade_without_top_5_stocks"]) if rid in A["robustness"] else None
        f.term(st, F_MAP, row(rid) + ["id"])
        cav = "Market state here is the study's own measure: the share of liquid stocks above their 50-day average (60 in 100 or more rising, 40 or fewer falling)."
        if ld < 20:
            cav += f" The falling-market figures of the last part of the window rest on {ld} days."
        add(f.set(headline=f"{TYPE_WORD[typ]} in a {st} market averaged {sg(net)} per ₹1 risked a trade after cost over {n(tr)} trades" + (f", but {sg(w5t)} without its five best stocks" if w5t is not None and net > 0 else "") + f", {sg(ex)} a day against a random stock.",
                  verdict=TIER_VERDICT[tier], name=TYPE_WORD[typ], state=st, type=typ, caveat=cav, kind="study1"))

# ======================= leaders and the one passing row =======================
RS95 = "D|ALL|rs63|95..101|LOW3"
f = Finding("leaders", "asymmetry map (account simulation)", WIN["port"], ASOF["port"])
L = ["lanes", "LEADER_95"]
tier = f.num("tier", F_MAP, row(RS95) + ["tier"])
ex = f.num("excess_per_day", F_MAP, row(RS95) + ["excess", H, "mean"])
f.num("excess_per_day_lo", F_MAP, row(RS95) + ["excess", H, "lo"])
f.num("excess_per_day_hi", F_MAP, row(RS95) + ["excess", H, "hi"])
own = f.num("own_per_day", F_MAP, row(RS95) + ["day_net_mean_r_primary_exit", "mean"])
f.num("own_per_day_lo", F_MAP, row(RS95) + ["day_net_mean_r_primary_exit", "lo"])
f.num("own_per_day_hi", F_MAP, row(RS95) + ["day_net_mean_r_primary_exit", "hi"])
full = f.num("lane_return_pct", F_PORT, L + ["by_risk", "1.0%", "total_return_pct"])
smin = f.num("starts_min_pct", F_PORT, L + ["start_dates", "return_min_pct"])
smed = f.num("starts_median_pct", F_PORT, L + ["start_dates", "return_median_pct"])
f.num("starts_max_pct", F_PORT, L + ["start_dates", "return_max_pct"])
w3 = f.num("without_top3_pct", F_PORT, L + ["without_top3_stocks", "return_pct"])
w5 = f.num("without_top5_pct", F_PORT, L + ["without_top5_stocks", "return_pct"])
w10 = f.num("without_top10_pct", F_PORT, L + ["without_top10_stocks", "return_pct"])
bh = f.num("buy_and_hold_pct", F_PORT, ["benchmark", "total_return_pct"])
f.term("95", F_MAP, row(RS95) + ["id"])
f.term("3", F_PORT, L + ["without_top3_stocks"])
f.term("5", F_PORT, L + ["without_top5_stocks"])
f.term("10", F_PORT, L + ["without_top10_stocks"])
# 16 Nov correction: the same account with signals in stocks newly on the liquid list removed and slots re-filled (the check, and its audit's own engine for without top N)
LC = ["portfolios", "lanes", "LEADER_95", "without"]; LA = ["accounts", "LEADER_95", "without"]
c_ret = f.num("corrected_return_pct", F_S12, LC + ["return_pct"])
c_med = f.num("corrected_starts_median_pct", F_S12, LC + ["starts_median_pct"])
f.num("corrected_starts_min_pct", F_S12, LC + ["starts_min_pct"])
f.num("corrected_starts_max_pct", F_S12, LC + ["starts_max_pct"])
c_w3 = f.num("corrected_without_top3_pct", F_AUD, LA + ["without", "top3", "return_pct"])
c_w5 = f.num("corrected_without_top5_pct", F_AUD, LA + ["without", "top5", "return_pct"])
c_w10 = f.num("corrected_without_top10_pct", F_AUD, LA + ["without", "top10", "return_pct"])
f.term("20", F_S12, ["_meta", "newly_liquid"])
add(f.set(headline=f"Leaders (strength rank 95 or more) beat a random stock by {sg(ex)} a day but on their own made about nothing ({sg(own)} a day); as one account, once stocks "
                   f"newly on the liquid list are removed, they returned {sg(c_ret, 1)}% from the first start (median of ten starts {sg(c_med, 1)}%) against {sg(bh, 1)}% for holding "
                   f"every stock, and {sg(c_w5, 1)}% without the top 5 stocks; before that correction {sg(full, 1)}% (median {sg(smed, 1)}%), {sg(w5, 1)}% without the top 5.",
          verdict=TIER_VERDICT[tier], kind="study1",
          caveat="One simulated path through one window of history; the lead over holding the market rests on a few stocks."))
f.d["correction"] = (f"Correction, 16 Nov 2026: with signals in stocks in their first 20 evenings on the liquid list removed and the slots re-filled, the account returned "
                     f"{sg(c_ret, 1)}% (was {sg(full, 1)}%; median of ten starts {sg(c_med, 1)}%, was {sg(smed, 1)}%) and {sg(c_w3, 1)}% / {sg(c_w5, 1)}% / {sg(c_w10, 1)}% "
                     f"without its top 3 / 5 / 10 stocks (was {sg(w3, 1)}% / {sg(w5, 1)}% / {sg(w10, 1)}%).")
f.d["caveat"] += " " + f.d["correction"]

ER = "D|IN_MOTION|ret5_pct|20..999|LOW3"
f = Finding("in_motion_20", "asymmetry map", WIN["map"], ASOF["map"])
# tier: the dated correction's (EDGE -> LEAD, 16 Nov 2026); the study file's own tier kept beside it as tier_original
tier = f.num("tier", F_TC, ["corrections", f"[row={ER}]", "corrected_tier"])
f.num("tier_original", F_MAP, row(ER) + ["tier"])
pt = f.num("net_per_trade", F_MAP, row(ER) + ["net_mean_r", H])
tr = f.num("trades", F_MAP, row(ER) + ["n"])
stk = f.num("stocks", F_MAP, row(ER) + ["stocks"])
f.num("own_per_day", F_MAP, row(ER) + ["day_net_mean_r_primary_exit", "mean"])
f.num("own_per_day_lo", F_MAP, row(ER) + ["day_net_mean_r_primary_exit", "lo"])
f.num("own_per_day_hi", F_MAP, row(ER) + ["day_net_mean_r_primary_exit", "hi"])
C5 = ["robustness", ER, "concentration"]
sh = f.num("top5_share", F_MAP, C5 + ["top_5_stocks_share_of_total"])
w5 = f.num("without_top5_per_trade", F_MAP, C5 + ["net_mean_r_per_trade_without_top_5_stocks"])
f.num("without_top5_per_day", F_MAP, C5 + ["net_mean_r_per_day_without_top_5_stocks", "mean"])
f.num("without_top5_per_day_lo", F_MAP, C5 + ["net_mean_r_per_day_without_top_5_stocks", "lo"])
f.num("without_top5_per_day_hi", F_MAP, C5 + ["net_mean_r_per_day_without_top_5_stocks", "hi"])
ad = f.num("normal_day_stop_per_day", F_MAP, ["robustness", ER, "stops", "ADR1", "day_net_mean_r_primary_exit", "mean"])
f.num("normal_day_stop_per_day_lo", F_MAP, ["robustness", ER, "stops", "ADR1", "day_net_mean_r_primary_exit", "lo"])
f.num("normal_day_stop_per_day_hi", F_MAP, ["robustness", ER, "stops", "ADR1", "day_net_mean_r_primary_exit", "hi"])
f.d["numbers"]["top5_stocks"] = resolve(A, C5 + ["top_5_stocks"]); f.d["source"]["top5_stocks"] = {"file": F_MAP, "path": C5 + ["top_5_stocks"]}
f.num("rows_total", F_MAP, ["_meta", "rows_total"])
f.num("rows_edge", F_MAP, ["_meta", "tiers", "EDGE"])
f.term("20", F_MAP, row(ER) + ["id"])
own0, lo0, hi0 = (out_ := f.d["numbers"])["own_per_day"], out_["own_per_day_lo"], out_["own_per_day_hi"]
# the corrected row (newly-liquid stock-days removed from the row AND its benchmark), by key from the check's JSON
S1 = ["study1", "rows", "[key=MOTION_20]"]
ctr = f.num("corrected_trades", F_S12, S1 + ["without", "trades"])
f.num("corrected_stocks", F_S12, S1 + ["without", "stocks"])
cpt = f.num("corrected_net_per_trade", F_S12, S1 + ["without", "net_r_per_trade"])
cown = f.num("corrected_own_per_day", F_S12, S1 + ["without", "net_r_per_day", "mean"])
clo = f.num("corrected_own_per_day_lo", F_S12, S1 + ["without", "net_r_per_day", "lo"])
chi = f.num("corrected_own_per_day_hi", F_S12, S1 + ["without", "net_r_per_day", "hi"])
cex = f.num("corrected_excess_per_day", F_S12, S1 + ["without", "excess_per_day", "mean"])
cexlo = f.num("corrected_excess_per_day_lo", F_S12, S1 + ["without", "excess_per_day", "lo"])
cexhi = f.num("corrected_excess_per_day_hi", F_S12, S1 + ["without", "excess_per_day", "hi"])
f.num("corrected_q", F_S12, S1 + ["without", "q"])
f.num("excess_per_day", F_S12, S1 + ["with", "excess_per_day", "mean"])
f.num("excess_per_day_lo", F_S12, S1 + ["with", "excess_per_day", "lo"])
f.num("excess_per_day_hi", F_S12, S1 + ["with", "excess_per_day", "hi"])
nls = f.num("newly_liquid_share_pct", F_S12, S1 + ["newly_liquid_share_pct"])
pw_ = f.num("rows_passing_before", F_S12, ["study1", "tiers_with", "EDGE"])
pn_ = f.num("rows_passing_after", F_S12, ["study1", "tiers_without", "EDGE"])
# definition robustness (the independent audit's own code): newly liquid = first 10 / 20 / 40 liquid evenings
for kk, vn in (("10", "without_K10"), ("20", "without_K20"), ("40", "without_K40")):
    f.num(f"k{kk}.trades", F_AUD, ["study1", "MOTION_20", vn, "trades"])
    f.num(f"k{kk}.tier", F_AUD, ["study1", "MOTION_20", vn, "tier_rule", "asym_core.boot", "tier"])
    for e_ in ("mean", "lo", "hi"):
        f.num(f"k{kk}.own_per_day_{e_}", F_AUD, ["study1", "MOTION_20", vn, "own_per_day", "asym_core_boot", e_])
f.term("10", F_AUD, ["study1", "MOTION_20", "without_K10"])
f.term("40", F_AUD, ["study1", "MOTION_20", "without_K40"])
# the account lane (Rs 1.5 lakh, 1% a trade) with newly-liquid signals removed and slots re-filled
ML = ["portfolios", "lanes", "MOTION_20"]
a0 = f.num("account_return_pct", F_S12, ML + ["with", "return_pct"])
a1 = f.num("corrected_account_return_pct", F_S12, ML + ["without", "return_pct"])
m0 = f.num("account_starts_median_pct", F_S12, ML + ["with", "starts_median_pct"])
m1 = f.num("corrected_account_starts_median_pct", F_S12, ML + ["without", "starts_median_pct"])
add(f.set(headline=f"Stocks already moving that rose 20% or more in five sessions beat a random stock but are not shown to make money: once stocks in their first 20 evenings on the "
                   f"liquid list are removed, {n(ctr)} trades averaged {sg(cpt)} per ₹1 risked a trade and {sg(cown)} a day, a range of {sg(clo)} to {sg(chi)} that is not clear of zero, "
                   f"and {sg(cex)} a day against a random stock ({sg(cexlo)} to {sg(cexhi)}).",
          verdict=TIER_VERDICT[tier], kind="study1",
          caveat=(f"Before the newly-liquid correction: {n(tr)} trades in {n(stk)} stocks, {sg(pt)} a trade, own {sg(own0)} a day ({sg(lo0)} to {sg(hi0)}), read then as passing the pre-set rule; "
                  f"five stocks carried {p1(sh * 100)} of that gain ({sg(w5)} a trade without them) and a stop one normal day wide made about nothing ({sg(ad)} a day). "
                  f"The downgrade holds when newly liquid means the first 10 or 40 evenings. One window of history.")))
f.d["correction"] = (f"Correction, 16 Nov 2026: tier EDGE to LEAD. {p1(nls)} of its {n(tr)} trades were in stocks newly on the liquid list; without them its own result a day is "
                     f"{sg(cown)} ({sg(clo)} to {sg(chi)}), no longer clear of zero, and as one account it returned {sg(a1, 1)}% (was {sg(a0, 1)}%; median of ten starts "
                     f"{sg(m1, 1)}%, was {sg(m0, 1)}%). Setups passing the pre-set rule: {pn_} (was {pw_}).")
f.d["caveat"] += " " + f.d["correction"]
f.d["correction_source"] = {"file": F_TC, "audit_commit": DOCS[F_TC]["corrections"][0]["audit_commit"], "check": F_S12, "audit": F_AUD}

# ======================= controls =======================
f = Finding("random_picks", "asymmetry map (account simulation)", WIN["port"], ASOF["port"])
C1 = ["control", "1.0%"]
g1 = f.num("grew_pct", F_PORT, C1 + ["share_of_runs_that_grew_pct"])
g2 = f.num("grew_pct_second_set", F_PORT, C1 + ["second_seed_set", "share_of_runs_that_grew_pct"])
runs = f.num("runs", F_PORT, C1 + ["runs"])
f.num("net_per_trade", F_PORT, C1 + ["mean_expectancy_r_net"])
f.num("end_equity_median", F_PORT, C1 + ["end_equity_pct", "50"])
add(f.set(headline=f"The same stop-and-trail rules on names picked at random grew the account in {p1(g1)} of {n(runs)} runs ({p1(g2)} in a second set): the mechanics alone lose money here.",
          verdict=NM, kind="zero"))

f = Finding("buy_and_hold", "asymmetry map (account simulation)", WIN["port"], ASOF["port"])
r = f.num("return_pct", F_PORT, ["benchmark", "total_return_pct"])
nm = f.num("names", F_PORT, ["benchmark", "names"])
f.num("max_drawdown_pct", F_PORT, ["benchmark", "max_drawdown_pct"])
add(f.set(headline=f"Holding every one of the {n(nm)} stocks, equal weight, made {sg(r)}% over the window.", verdict=NM, kind="zero"))

# ======================= explosive days =======================
f = Finding("explosions_per_day", "upper-circuit study", WIN["exp"], ASOF["exp"])
a = f.num("a_day", F_EXP, ["base", "explosions_a_day"])
tot = f.num("explosions", F_EXP, ["base", "explosions_next_day"])
sd = f.num("stock_days", F_EXP, ["base", "stock_days"])
pr = f.num("rate_pct", F_EXP, ["base", "p_explosion_next_day_pct"])
f.num("all_prints_a_day", F_EXP, ["base", "all_prints_explosions_a_day"])
f.term("10", F_EXP, ["base", "by_kind", "BIG10 not at a band"])
add(f.set(headline=f"About {a:.1f} liquid stocks a day had an explosive day (an upper circuit or a close 10% or more up): {n(tot)} in {n(sd)} stock-days, {pr:.2f}% of them.",
          verdict=NM, kind="study2"))

f = Finding("explosion_reachable", "upper-circuit study", WIN["exp"], ASOF["exp"])
rb = f.num("traded_through_high_pct", F_EXP, ["reachable", "b_buy_stop_on_every_stock_price_reached_pct"])
gp = f.num("gapped_or_locked_pct", F_EXP, ["reachable", "a_gapped_5pct_or_locked_pct"])
f.term("5", F_EXP, ["reachable", "a_gapped_5pct_or_locked_pct"])
add(f.set(headline=f"{p1(rb)} of explosive days traded through the previous day's high, so a buy-stop reaches them; {p1(gp)} opened 5% or more up or were locked all day. "
                   f"Reaching them is not the problem; picking them is.", verdict=NM, kind="study2"))


def binp(sign, label):
    bins = E["signs"][sign]["bins"]
    hit = [b for b in bins if b["bin"] == label]
    assert len(hit) == 1, (sign, label)
    return ["signs", sign, "bins", f"[bin={label}]"]


def lift_verdict(lift):
    return BEATS if lift > 1 else NONE_


RV1 = E["results_sign"]["results_v1"]["label"]
f = Finding("sign_results_filed", "upper-circuit study", WIN["exp"], ASOF["exp"])
R1 = ["results_sign", "results_v1"]
lf = f.num("lift", F_EXP, R1 + ["lift"])
shp = f.num("share_pct", F_EXP, R1 + ["share_of_stock_days_pct"])
rc = f.num("recall_pct", F_EXP, R1 + ["recall_pct"])
gs = f.num("gapped_share_pct", F_EXP, R1 + ["flagged_explosions_gapped_5pct_share_pct"])
lb = f.num("lift_buyable", F_EXP, R1 + ["lift_run_mixed"])
f.num("stock_days", F_EXP, R1 + ["n"])
f.term("5", F_EXP, R1 + ["flagged_explosions_gapped_5pct_share_pct"])
add(f.set(headline=f"The evening a company filed its results after the close, the next day exploded {tx(lf)} as often as for any stock, on {p1(shp, 2)} of stock-days "
                   f"holding {p1(rc)} of explosions; but {n(gs)}% of those opened 5% or more up, and on days that could still be bought the lift is {tx(lb)}.",
          verdict=lift_verdict(lf), kind="study2",
          caveat="Only the date of a filing is known, not whether the numbers were good; about half of these explosions gap at the open and cannot be bought below it."))

f = Finding("sign_just_exploded", "upper-circuit study", WIN["exp"], ASOF["exp"])
lt = f.num("today_lift", F_EXP, binp("ret_today", "10+") + ["lift"])
st_ = f.num("today_share_pct", F_EXP, binp("ret_today", "10+") + ["share_of_stock_days_pct"])
f.num("today_recall_pct", F_EXP, binp("ret_today", "10+") + ["recall_pct"])
l25 = f.num("two_to_five_lift", F_EXP, binp("since10_split", "2-5 sessions ago") + ["lift"])
f.num("two_to_five_share_pct", F_EXP, binp("since10_split", "2-5 sessions ago") + ["share_of_stock_days_pct"])
f.num("two_to_five_recall_pct", F_EXP, binp("since10_split", "2-5 sessions ago") + ["recall_pct"])
f.term("10", F_EXP, binp("ret_today", "10+"))
f.term("2", F_EXP, binp("since10_split", "2-5 sessions ago"))
f.term("5", F_EXP, binp("since10_split", "2-5 sessions ago"))
add(f.set(headline=f"A stock up 10% or more today exploded the next day {tx(lt, 1)} as often as any stock ({p1(st_, 2)} of stock-days); one whose last 10% day was 2 to 5 sessions ago, {tx(l25)}.",
          verdict=lift_verdict(lt), kind="study2", caveat="Rare: these groups hold a small share of all explosions. A lift in explosions is not a measured profit."))

f = Finding("sign_character", "upper-circuit study", WIN["exp"], ASOF["exp"])
l3p = f.num("three_plus_lift", F_EXP, binp("n10_60", "3+") + ["lift"])
f.num("three_plus_share_pct", F_EXP, binp("n10_60", "3+") + ["share_of_stock_days_pct"])
ln_ = f.num("none_in_a_year_lift", F_EXP, binp("since10_split", "none") + ["lift"])
lns = f.num("none_in_a_year_share_pct", F_EXP, binp("since10_split", "none") + ["share_of_stock_days_pct"])
f.term("10", F_EXP, ["signs", "n10_60"])
f.term("60", F_EXP, ["signs", "n10_60"])
add(f.set(headline=f"Stocks with three or more 10% days in the last 60 sessions exploded {tx(l3p)} as often as any stock; the {p1(lns)} of stock-days with no 10% day in a year, {tx(ln_)}.",
          verdict=lift_verdict(l3p), kind="study2", caveat="A lift in explosions is not a measured profit; the list built on repeat exploders lost money on its own."))

f = Finding("sign_delivery", "upper-circuit study", WIN["exp"], ASOF["exp"])
dl = f.num("lift", F_EXP, binp("deliv_z", "2+") + ["lift"])
ds_ = f.num("share_pct", F_EXP, binp("deliv_z", "2+") + ["share_of_stock_days_pct"])
f.num("recall_pct", F_EXP, binp("deliv_z", "2+") + ["recall_pct"])
pl = f.num("pocket_lift", F_EXP, binp("pocket", "yes") + ["lift"])
f.num("pocket_share_pct", F_EXP, binp("pocket", "yes") + ["share_of_stock_days_pct"])
s4l = f.num("list_tier", F_EXP, ["verdict", "S4", "label"])
s4n = f.num("list_own_per_day_late", F_EXP, ["verdict", "S4", "own_net_pess_HALF3_per_day_late", "mean"])
add(f.set(headline=f"Delivered shares far above a stock's own normal: the next day exploded {tx(dl)} as often as any stock, on {p1(ds_, 2)} of stock-days (a pocket pivot, an up day on more volume than any recent down day, {tx(pl)}); "
                   f"the list of heavy-delivery names near their high beat a random stock but averaged {sg(s4n)} per ₹1 risked a day on its own over the last part of the window.",
          verdict=TIER_VERDICT[s4l], kind="study2", caveat="The list's own result is a loss over the last part of the window; a lift in explosions is not a measured profit."))

f = Finding("sign_volume", "upper-circuit study", WIN["exp"], ASOF["exp"])
vl_ = f.num("lift", F_EXP, binp("vol_x", "4+") + ["lift"])
vs_ = f.num("share_pct", F_EXP, binp("vol_x", "4+") + ["share_of_stock_days_pct"])
vr = f.num("recall_pct", F_EXP, binp("vol_x", "4+") + ["recall_pct"])
add(f.set(headline=f"Volume four times its normal or more: the next day exploded {tx(vl_)} as often as any stock, on {p1(vs_, 2)} of stock-days, holding {p1(vr)} of explosions.",
          verdict=lift_verdict(vl_), kind="study2", caveat="Heavy volume is common; a lift in explosions is not a measured profit."))

f = Finding("sign_group_sympathy", "upper-circuit study", WIN["late"], ASOF["exp"])
e1 = f.num("one_peer_lift", F_EXP, binp("theme_expl_other", "1") + ["lift"])
f.num("one_peer_share_pct", F_EXP, binp("theme_expl_other", "1") + ["share_of_stock_days_pct"])
e2 = f.num("two_peers_lift", F_EXP, binp("theme_expl_other", "2+") + ["lift"])
e2s = f.num("two_peers_share_pct", F_EXP, binp("theme_expl_other", "2+") + ["share_of_stock_days_pct"])
s3 = f.num("list_lift", F_EXP, ["stacks", "S3", "late", "lift", "lift"])
s3t = f.num("list_tier", F_EXP, ["verdict", "S3", "label"])
f.num("list_own_per_day_late", F_EXP, ["verdict", "S3", "own_net_pess_HALF3_per_day_late", "mean"])
add(f.set(headline=f"One theme peer exploding barely moves a stock's odds ({tx(e1)}); two or more, {tx(e2)}, but on {p1(e2s, 2)} of stock-days; the list of stocks lagging an "
                   f"exploding peer found explosions {tx(s3)} as often as any stock.",
          verdict=TIER_VERDICT[s3t], kind="study2", caveat="About two in three stock-days have no theme in the map, so this sign is thin."))

f = Finding("sign_compression", "upper-circuit study", WIN["exp"], ASOF["exp"])
CS = ["compression_summary"]
c1 = f.num("span_under_1_lift", F_EXP, CS + ["3-day span under 1 normal day", "lift"])
f.num("span_under_1_days", F_EXP, CS + ["3-day span under 1 normal day", "n"])
c2 = f.num("volume_under_half_lift", F_EXP, CS + ["today's volume under half its 50-session median", "lift"])
f.num("volume_under_half_days", F_EXP, CS + ["today's volume under half its 50-session median", "n"])
f.num("volume3_under_half_lift", F_EXP, CS + ["last 3 sessions' volume under half the median", "lift"])
f.num("volume3_under_half_days", F_EXP, CS + ["last 3 sessions' volume under half the median", "n"])
c3 = f.num("narrowest7_lift", F_EXP, CS + ["narrowest range of 7", "lift"])
f.num("narrowest7_days", F_EXP, CS + ["narrowest range of 7", "n"])
f.num("inside_day_lift", F_EXP, CS + ["inside day", "lift"])
f.num("inside_day_days", F_EXP, CS + ["inside day", "n"])
s1 = f.num("coiled_list_lift_late", F_EXP, ["stacks", "S1", "late", "lift", "lift"])
f.num("coiled_list_tier", F_EXP, ["verdict", "S1", "label"])
f.num("coiled_list_own_per_day_late", F_EXP, ["verdict", "S1", "own_net_pess_HALF3_per_day_late", "mean"])
s7 = f.num("dryup_list_names", F_EXP, ["stacks", "S7", "whole", "names"])
f.num("dryup_list_hits", F_EXP, ["stacks", "S7", "whole", "hits"])
f.num("dryup_list_tier", F_EXP, ["verdict", "S7", "label"])
f.term("3", F_EXP, CS + ["3-day span under 1 normal day"])
f.term("7", F_EXP, CS + ["narrowest range of 7"])
add(f.set(headline=f"Compression lowers the odds of a big move: after a 3-day span under one normal day the next day exploded {tx(c1)} as often as any stock, after a very quiet "
                   f"volume day {tx(c2)}, after the narrowest range of 7 sessions {tx(c3)}; the coiled-spring list {tx(s1)}, and the dry-up list had no explosion in {n(s7)} names.",
          verdict=NONE_, kind="study2",
          caveat=f"These are common conditions, not a small sample; but the dry-up list's zero in {n(s7)} names is not evidence by itself."))

# ======================= lists fixed in advance =======================
LIST_WORD = {"S1": "coiled spring near the high", "S2": "repeat exploder resting", "S3": "lagging an exploding peer", "S4": "heavy delivery near the high",
             "S5": "day two: a big up day on heavy volume", "S6": "pocket pivot in a base", "S7": "dry-up at the high", "S8": "past exploder near its trigger",
             "LEARNED_TOP20": "learned score, top 20 a day"}
LIST_SHORT = {"S4": "heavy delivery near the high", "S5": "day two", "S6": "pocket pivot in a base", "LEARNED_TOP20": "the learned score",
              "S1": "coiled spring", "S2": "repeat exploder", "S3": "lagging an exploding peer", "S7": "dry-up at the high", "S8": "past exploder near its trigger"}
f = Finding("list_day_two", "upper-circuit study", WIN["late"], ASOF["exp"])
pp = f.num("right_pct", F_EXP, ["stacks", "S5", "late", "p_pct"])
bp = f.num("any_stock_pct", F_EXP, ["stacks", "S5", "late", "base_pct"])
lt_ = f.num("net_per_trade_late", F_EXP, ["verdict", "S5", "net_pess_HALF3_per_trade_late"])
w5_ = f.num("without_top5_per_trade_late", F_EXP, ["verdict", "S5", "concentration_late", "net_pess_HALF3_per_trade_without_top5"])
wh = f.num("own_per_day_whole", F_EXP, ["verdict", "S5", "own_net_pess_HALF3_per_day_whole", "mean"])
f.num("own_per_day_whole_lo", F_EXP, ["verdict", "S5", "own_net_pess_HALF3_per_day_whole", "lo"])
f.num("own_per_day_whole_hi", F_EXP, ["verdict", "S5", "own_net_pess_HALF3_per_day_whole", "hi"])
f.num("own_per_day_late", F_EXP, ["verdict", "S5", "own_net_pess_HALF3_per_day_late", "mean"])
f.num("own_per_day_late_lo", F_EXP, ["verdict", "S5", "own_net_pess_HALF3_per_day_late", "lo"])
f.num("own_per_day_late_hi", F_EXP, ["verdict", "S5", "own_net_pess_HALF3_per_day_late", "hi"])
BQ = ["capture", "S5", "take", "whole", "by_quarter_net_pess_HALF3_per_trade"]
for q in E["capture"]["S5"]["take"]["whole"]["by_quarter_net_pess_HALF3_per_trade"]:
    f.num(f"quarter_{q}", F_EXP, BQ + [q, "net"])
q2 = f.d["numbers"]["quarter_2026Q2"]
mr = f.num("median_risk_pct", F_EXP, ["capture", "S5", "take", "late", "median_risk_pct"])
tier = f.num("tier", F_EXP, ["verdict", "S5", "label"])
ld = f.num("late_days", F_EXP, ["_meta", "split", "late_days"])
f.term("7", F_WATCH, ["lists", "S5", "words"])
f.term("2026", F_EXP, BQ + ["2026Q2"])
add(f.set(headline=f"The day-two list (up 7% or more on heavy volume, closing near the high) was right {p1(pp, 2)} of the time against {p1(bp, 2)} for any stock and made "
                   f"{sg(lt_)} per ₹1 risked a trade over the last {ld} trading days, but {sg(w5_)} without its top five stocks, {sg(wh)} a day over the whole window, "
                   f"and most of it came in one quarter (Apr to Jun 2026, {sg(q2)}); its median stop is {p1(mr, 2)} below the entry.",
          verdict=TIER_VERDICT[tier], kind="study2",
          caveat="A wide-stop trade resting on one quarter and five stocks; over the whole window its result is not clear of zero."))

f = Finding("list_tiers", "upper-circuit study", WIN["late"], ASOF["exp"])
tiers = {}
for k in LIST_WORD:
    tiers[k] = f.num(f"{k}.tier", F_EXP, ["verdict", k, "label"])
    src = ["learned", "late"] if k == "LEARNED_TOP20" else ["stacks", k, "late"]
    f.num(f"{k}.right_pct", F_EXP, src + ["p_pct"])
    f.num(f"{k}.any_stock_pct", F_EXP, src + ["base_pct"])
    f.num(f"{k}.lift", F_EXP, src + ["lift", "lift"])
    f.num(f"{k}.names_a_day", F_EXP, src + ["names_a_day"])
    f.num(f"{k}.own_per_day", F_EXP, ["verdict", k, "own_net_pess_HALF3_per_day_late", "mean"])
    f.num(f"{k}.own_per_day_lo", F_EXP, ["verdict", k, "own_net_pess_HALF3_per_day_late", "lo"])
    f.num(f"{k}.own_per_day_hi", F_EXP, ["verdict", k, "own_net_pess_HALF3_per_day_late", "hi"])
money = [k for k, v in tiers.items() if v == "MAKES MONEY"]
beats = [k for k, v in tiers.items() if v == "BEATS RANDOM ONLY"]
best = SHOWN if money else BEATS if beats else NONE_
add(f.set(headline=(f"{WORDS.get(len(money), len(money)).capitalize()} of the {WORDS.get(len(tiers), len(tiers))} lists fixed in advance made money; "
                    f"{WORDS.get(len(beats), len(beats))} beat a random stock ({', '.join(LIST_SHORT[k] for k in beats)}) and the rest showed no advantage."),
          verdict=best, names=LIST_WORD, kind="study2",
          caveat="Each list's own result is measured on a buy-stop above the evening's high; the learned score's lead disappears against a control with the same stop width."))
PASS_A = ["study1", "tiers_without", "EDGE"]; PASS_B = ["study1", "tiers_with", "EDGE"]


def pass_clause(f_, when="the 16 Nov correction"):
    """'0 of 487 measured setups pass ... after the 16 Nov correction (1 before it)', every number by key"""
    a_ = f_.num("study1_rows_passing", F_S12, PASS_A); b_ = f_.num("study1_rows_passing_before", F_S12, PASS_B); t_ = f_.num("study1_rows_total", F_MAP, ["_meta", "rows_total"])
    return f"{a_} of {t_:,} measured setups of study 1 pass its pre-set rule after {when} ({b_} before it)"


f.d["caveat"] += " Across the replay studies, " + pass_clause(f) + "."

f = Finding("buy_stop_capture", "upper-circuit study", WIN["late"], ASOF["exp"])
fd5 = f.num("day_two_fill_day", F_EXP, ["capture", "S5", "take", "late", "fill_day_R_close_vs_entry", "mean"])
fdc = f.num("any_stock_fill_day", F_EXP, ["capture", "CONTROL_ALL", "take", "late", "fill_day_R_close_vs_entry", "mean"])
fs5 = f.num("day_two_filled_pct", F_EXP, ["capture", "S5", "take", "late", "fill_share_pct"])
f.num("any_stock_filled_pct", F_EXP, ["capture", "CONTROL_ALL", "take", "late", "fill_share_pct"])
f.num("any_stock_net_per_trade", F_EXP, ["capture", "CONTROL_ALL", "take", "late", "net_pess_HALF3_TRAIL_per_trade"])
add(f.set(headline=f"A buy-stop above the evening's high buys at about that day's close: on the fill day the day-two list's orders ({p1(fs5)} filled) averaged {sg(fd5, 3)} per ₹1 risked "
                   f"and the same order on any stock {sg(fdc, 3)}.", verdict=NM, kind="study2",
          caveat="Daily bars cannot say whether the day's low came before or after the fill; these are the pessimistic figures."))

# ======================= forward paper =======================
f = Finding("paper_forward", "forward paper ledgers", WIN["lga"], ASOF["lga"])
LANE_WORD = {"LEADER_95": "leaders", "MOTION_20": "already moving", "NEARHIGH_95": "near the high"}
lane_bits = []
for s in LGA["summary"]:
    k = s["lane"]
    base = ["summary", f"[lane={k}]"]
    w = f.num(f"{k}.waiting", F_LGA, base + ["waiting"])
    f.num(f"{k}.open", F_LGA, base + ["open"])
    c = f.num(f"{k}.closed", F_LGA, base + ["closed"])
    f.num(f"{k}.closed_picked", F_LGA, base + ["closed_picked"])
    f.num(f"{k}.mean_r_net", F_LGA, base + ["mean_r_final_net"])
    f.num(f"{k}.read_at", F_LGA, base + ["read_at"])
    lane_bits.append((LANE_WORD.get(k, k), w, c))
rule_bits = []
for s in [x for x in LG["summary"] if x["window"] == "forward"]:
    k = s["engine"]
    i = [j for j, x in enumerate(LG["summary"]) if x["engine"] == k and x["window"] == "forward"][0]
    base = ["summary", i]
    f.num(f"{k}.waiting", F_LG, base + ["waiting"])
    o = f.num(f"{k}.open", F_LG, base + ["open"])
    c = f.num(f"{k}.closed", F_LG, base + ["closed"])
    f.num(f"{k}.mean_r_net", F_LG, base + ["avg_r_net"])
    ra = f.num(f"{k}.read_at", F_LG, base + ["read_at"])
    f.d["numbers"][f"{k}.label"] = s["label"]; f.d["source"][f"{k}.label"] = {"file": F_LG, "path": base + ["label"]}
    rule_bits.append((s["label"], o, c, ra))
f.term("60", F_LGA, ["summary", 0, "read_at"])
def seq(xs):
    xs = [str(x) for x in xs]
    return xs[0] if len(xs) == 1 else ", ".join(xs[:-1]) + " and " + xs[-1]


def closed_words(cs):
    return "none closed" if not any(cs) else f"{seq(cs)} closed"


lw = f"{seq([w for _, w, _ in lane_bits])} names waiting, {closed_words([c for _, _, c in lane_bits])}"
rw = f"{seq([o for _, o, _, _ in rule_bits])} running, {closed_words([c for _, _, c, _ in rule_bits])}"
ra = rule_bits[0][3] if rule_bits else None
add(f.set(headline=f"Forward paper, no real money: the three leader lanes have {lw}, of the 60 closed picked trades each needs; the three older rules have {rw}"
                   + (f", of the {ra} each needs." if ra is not None else "."),
          verdict=NM, kind="paper", lanes=LANE_WORD, as_of_rules=ASOF["lg"],
          caveat="Nothing is judged until a lane reaches its count; the read rule was set before any trade closed."))



# ======================= the owner's line for the older lists (decision 4, 14 Nov 2026) =======================
f = Finding("descriptive_list", "asymmetry map and upper-circuit study", WIN["map"], ASOF["map"])
tn = f.num("tight_net_per_trade", F_MAP, row(TIGHT) + ["net_mean_r", H])
avn = f.num("average_net_per_trade", F_MAP, ["base", "NEXT_OPEN|LOW3", "net_mean_r", H])
cl = f.num("span_under_1_lift", F_EXP, ["compression_summary", "3-day span under 1 normal day", "lift"])
f.num("stalk_tier", F_MAP, row("C|STALK_TOP12|LOW3") + ["tier"])
y1, y2 = AW["first_signal"][:4], AW["last_signal"][:4]
f.term(y1, F_MAP, ["_meta", "window", "first_signal"])
f.term(y2, F_MAP, ["_meta", "window", "last_signal"])
f.term("3", F_EXP, ["compression_summary", "3-day span under 1 normal day"])
add(f.set(headline=f"A list of names likelier to move, with no measured edge after costs in {y1}-{y2}. Tight 3-day ranges did worse: the tightest lost {sg(tn, 3)} per ₹1 risked a trade "
                   f"against {sg(avn, 3)} for the average stock, and a big up day came the next day {tx(cl)} as often as for any stock.",
          verdict=NONE_, kind="study1", caveat="The owner's line for the watch list, the stalk list and the tight-coil screens (decision 4, 14 Nov 2026)."))

# ======================= study 3: combined factors (design/data/combo_factors.json) =======================
def poolp(k, *rest):
    return ["pools", k] + list(rest)


def rate(k, out="x20", kk="lift"):
    return poolp(k, "rates", "whole", out, kk)


def bs(k):
    return poolp(k, "R", "bs20", "whole", "pess")


CTIERS = CF["tiers"]
f = Finding("combo_owner", "combined-factor study", WIN["combo"], ASOF["combo"])
ne = f.num("first_entries", F_CF, poolp("OWNER_COMBO", "n"))
la = f.num("lift_all", F_CF, rate("OWNER_COMBO") + ["lift"])
lm = f.num("lift_same_vol", F_CF, rate("OWNER_COMBO", kk="lift_matched") + ["lift"])
f.num("lift_same_vol_lo", F_CF, rate("OWNER_COMBO", kk="lift_matched") + ["lo"])
f.num("lift_same_vol_hi", F_CF, rate("OWNER_COMBO", kk="lift_matched") + ["hi"])
lf = f.num("fall_lift_all", F_CF, rate("OWNER_COMBO", "fall20") + ["lift"])
f.num("fall_lift_same_vol", F_CF, rate("OWNER_COMBO", "fall20", "lift_matched") + ["lift"])
tr = f.num("fills", F_CF, bs("OWNER_COMBO") + ["trades"])
nt = f.num("net_per_trade", F_CF, bs("OWNER_COMBO") + ["net_per_trade"])
w5 = f.num("without_top5_per_trade", F_CF, bs("OWNER_COMBO") + ["concentration", "net_per_trade_without_top5"])
mr = f.num("median_risk_pct", F_CF, bs("OWNER_COMBO") + ["median_risk_pct"])
tier = f.num("tier", F_CF, ["tiers", "OWNER_COMBO", "tier"])
f.term("20", F_CF, rate("OWNER_COMBO"))
f.term("1", F_CF, poolp("STAGE12", "words"))
f.term("2", F_CF, poolp("STAGE12", "words"))
add(f.set(headline=f"Your combination (stage 1 or early stage 2, a history of big moves now resting, heavy delivery; {n(ne)} first entries) was followed by a big move within 20 sessions "
                   f"{tx(la)} as often as any stock but only {tx(lm)} as often as stocks just as volatile, and by a sharp fall {tx(lf)} as often as any stock; traded with a buy-stop, "
                   f"{sg(nt)} per ₹1 risked over {n(tr)} fills, {sg(w5)} without its five best stocks, with the stop a median {p1(mr)} below the entry.",
          verdict=TIER_VERDICT[tier], kind="study3",
          caveat="It mostly picks volatile stocks; a sharp fall is 15% or more within 20 sessions (the study's definition). One window of history."))
XS = ["contamination", "studies"]
f.term("20", F_CF, rate("OWNER_COMBO"))
XO = XS + ["study3|OWNER_COMBO"]
xn = f.num("newly_liquid_entries", F_X, XO + ["in_first_20_liquid_evenings"])
xa_ = f.num("audit_net_per_trade", F_X, XO + ["all", "bs20", "net_R_per_trade"])
xb_ = f.num("without_newly_liquid_net_per_trade", F_X, XO + ["without_newly_liquid", "bs20", "net_R_per_trade"])
f.num("without_newly_liquid_lift_same_vol", F_X, XO + ["without_newly_liquid", "x20_lift_vs_same_volatility"])
assert abs(xb_ - xa_) < 0.05 and xa_ == nt                                  # "barely moves"; the audit's 'with' figure is the study's
f.d["correction"] = (f"Correction, 16 Nov 2026: without its {n(xn)} entries in their first 20 evenings on the liquid list it barely moves ({sgh(xa_, 3)} to {sgh(xb_, 3)} per ₹1 risked a trade).")
f.d["caveat"] += " " + f.d["correction"]

f = Finding("combo_big_moves", "combined-factor study", pool_win("C3R"), ASOF["combo"])
ne = f.num("first_entries", F_CF, poolp("C3R", "n"))
la = f.num("lift_all", F_CF, rate("C3R") + ["lift"])
lm = f.num("lift_same_vol", F_CF, rate("C3R", kk="lift_matched") + ["lift"])
f.num("fall_lift_all", F_CF, rate("C3R", "fall20") + ["lift"])
f.num("fills", F_CF, bs("C3R") + ["trades"])
f.num("net_per_trade", F_CF, bs("C3R") + ["net_per_trade"])
tier = f.num("tier", F_CF, ["tiers", "C3R", "tier"])
add(f.set(headline=f"A history of big moves alone (three or more 10% days in a year, now resting; {n(ne)} first entries) gave {tx(la)} against any stock and {tx(lm)} against stocks just as volatile: "
                   f"about what the full combination gives.", verdict=TIER_VERDICT[tier], kind="study3",
          caveat="The combination does not beat its strongest part."))
out["combo_big_moves"]["terms"]["10"] = {"file": F_CF, "path": poolp("C3", "words")}
XC3 = XS + ["study3|C3R"]
xn = f.num("newly_liquid_entries", F_X, XC3 + ["in_first_20_liquid_evenings"])
xa_ = f.num("audit_net_per_trade", F_X, XC3 + ["all", "bs20", "net_R_per_trade"])
xb_ = f.num("without_newly_liquid_net_per_trade", F_X, XC3 + ["without_newly_liquid", "bs20", "net_R_per_trade"])
f.term("20", F_X, ["newly_liquid", "definitions", "first_20_liquid_evenings"])
assert xb_ > xa_ and xa_ == out["combo_big_moves"]["numbers"]["net_per_trade"]   # "improves slightly"
f.d["correction"] = (f"Correction, 16 Nov 2026: without its {n(xn)} entries in their first 20 evenings on the liquid list, its buy-stop result improves slightly "
                     f"({sgh(xa_, 3)} to {sgh(xb_, 3)} per ₹1 risked a trade).")
f.d["caveat"] += " " + f.d["correction"]

f = Finding("combo_ladder", "combined-factor study", WIN["combo"], ASOF["combo"])
ks = [k for k in range(8) if CF["dose"][f"COUNT_{k}"]["first_entry"]["n"] >= 60]
for k in ks:
    D = ["dose", f"COUNT_{k}", "first_entry"]
    f.num(f"{k}.n", F_CF, D + ["n"])
    f.num(f"{k}.lift_all", F_CF, D + ["rates", "whole", "x20", "lift", "lift"])
    f.num(f"{k}.lift_same_vol", F_CF, D + ["rates", "whole", "x20", "lift_matched", "lift"])
    f.num(f"{k}.fall_lift_all", F_CF, D + ["rates", "whole", "fall20", "lift", "lift"])
    f.term(str(k), F_CF, D)
N = f.d["numbers"]
k0, kn = ks[0], ks[-1]
kf = max(ks, key=lambda k: N[f"{k}.fall_lift_all"])
f.term("4", F_CF, ["dose", "COUNT_4"])
add(f.set(headline=f"Lining up more of the seven factors raises big moves against all stocks from {tx(N[f'{k0}.lift_all'])} (no factor) to {tx(N[f'{kn}.lift_all'])} ({kn} factors), and sharp falls with them "
                   f"({tx(N[f'{k0}.fall_lift_all'])} with none, up to {tx(N[f'{kf}.fall_lift_all'])} with {kf}); against stocks just as volatile it stays flat: {tx(N[f'{k0}.lift_same_vol'])} with none, "
                   f"{tx(N['4.lift_same_vol'])} with 4, {tx(N[f'{kn}.lift_same_vol'])} with {kn}.", verdict=NM, kind="study3",
          caveat="Counts with fewer than 60 first entries are left out.", ladder=ks))

for fid, key, nm in (("combo_stage", "STAGE12", "Stage 1 or early stage 2"), ("combo_adr", "ADR4", "A normal daily range of 4% or more")):
    f = Finding(fid, "combined-factor study", pool_win(key), ASOF["combo"])
    ne = f.num("first_entries", F_CF, poolp(key, "n"))
    la = f.num("lift_all", F_CF, rate(key) + ["lift"])
    lm = f.num("lift_same_vol", F_CF, rate(key, kk="lift_matched") + ["lift"])
    f.num("fall_lift_all", F_CF, rate(key, "fall20") + ["lift"])
    tr = f.num("fills", F_CF, bs(key) + ["trades"])
    nt = f.num("net_per_trade", F_CF, bs(key) + ["net_per_trade"])
    tier = f.num("tier", F_CF, ["tiers", key, "tier"])
    if key == "ADR4":
        f.term("4", F_CF, poolp(key, "words"))
    else:
        f.term("1", F_CF, poolp(key, "words"))
        f.term("2", F_CF, poolp(key, "words"))
    tail = "on its own it adds almost nothing" if key == "STAGE12" else "that is volatility, not an edge"
    add(f.set(headline=f"{nm}: big moves {tx(la)} as often as any stock but {tx(lm)} as often as stocks just as volatile ({tail}); traded with a buy-stop, {sg(nt)} per ₹1 risked over {n(tr)} fills.",
              verdict=TIER_VERDICT[tier], kind="study3", caveat=("Stage is the study's own stage line; one window of history." if key == "STAGE12" else "A wide daily range picks volatile stocks; against stocks just as volatile it adds nothing. One window of history.")))

f = Finding("combo_vcp", "combined-factor study", pool_win("VCP2"), ASOF["combo"])
ne = f.num("first_entries", F_CF, poolp("VCP2", "n"))
vm = f.num("lift_same_vol", F_CF, rate("VCP2", kk="lift_matched") + ["lift"])
f.num("lift_all", F_CF, rate("VCP2") + ["lift"])
f.num("tight_lift_all", F_CF, rate("TIGHT3") + ["lift"])
vf = f.num("fall_lift_all", F_CF, rate("VCP2", "fall20") + ["lift"])
tm = f.num("tight_lift_same_vol", F_CF, rate("TIGHT3", kk="lift_matched") + ["lift"])
tf = f.num("tight_fall_lift_all", F_CF, rate("TIGHT3", "fall20") + ["lift"])
tr = f.num("fills", F_CF, bs("VCP2") + ["trades"])
nt = f.num("net_per_trade", F_CF, bs("VCP2") + ["net_per_trade"])
f.num("tight_net_per_trade", F_CF, bs("TIGHT3") + ["net_per_trade"])
tier = f.num("tier", F_CF, ["tiers", "VCP2", "tier"])
add(f.set(headline=f"Two shrinking ranges inside a base ({n(ne)} cases) were followed by big moves {tx(vm)} as often as stocks just as volatile, and by sharp falls (a close fifteen percent or more down within twenty sessions) {tx(vf)} as often as any stock; "
                   f"plain three-day tightness, {tx(tm)} and {tx(tf)} on the same two measures. Bought with an order above the recent high, the contraction made {sg(nt)} per ₹1 risked over {n(tr)} filled orders.",
          verdict=TIER_VERDICT[tier], kind="study3", caveat="It changes how often big moves come, but that does not turn into money per ₹1 risked; one window of history."))

f = Finding("combo_insider", "combined-factor study", pool_win("PI"), ASOF["combo"])
ne = f.num("first_entries", F_CF, poolp("PI", "n"))
lm = f.num("lift_same_vol", F_CF, rate("PI", kk="lift_matched") + ["lift"])
f.num("lift_all", F_CF, rate("PI") + ["lift"])
f.num("fall_lift_all", F_CF, rate("PI", "fall20") + ["lift"])
tr = f.num("fills", F_CF, bs("PI") + ["trades"])
nt = f.num("net_per_trade", F_CF, bs("PI") + ["net_per_trade"])
w5 = f.num("without_top5_per_trade", F_CF, bs("PI") + ["concentration", "net_per_trade_without_top5"])
tier = f.num("tier", F_CF, ["tiers", "PI", "tier"])
PR = ["buystops", "A3", "pi_risen"]
pr5 = f.num("risen_5pct_by_filing_pct", F_FU, PR + ["share_5plus_pct"])
pr5n = f.num("risen_5pct_by_filing_n", F_FU, PR + ["5plus"])
pre = f.num("risen_events", F_FU, PR + ["events"])
XP = XS + ["study3|PI"]
xn = f.num("newly_liquid_entries", F_X, XP + ["in_first_20_liquid_evenings"])
xe = f.num("audit_first_entries", F_X, XP + ["first_entries"])
xf = f.num("without_newly_liquid_fills", F_X, XP + ["without_newly_liquid", "bs20", "trades"])
xb_ = f.num("without_newly_liquid_net_per_trade", F_X, XP + ["without_newly_liquid", "bs20", "net_R_per_trade"])
xw5 = f.num("without_newly_liquid_without_top5", F_X, XP + ["without_newly_liquid", "bs20", "net_R_without_top5"])
xlm = f.num("without_newly_liquid_lift_same_vol", F_X, XP + ["without_newly_liquid", "x20_lift_vs_same_volatility"])
f.num("audit_without_top5", F_X, XP + ["all", "bs20", "net_R_without_top5"])
f.term("20", F_X, ["newly_liquid", "definitions", "first_20_liquid_evenings"])
f.term("5", F_FU, PR + ["share_5plus_pct"])
f.term("2026", F_CF, poolp("PI", "window"))
assert xb_ < nt and xw5 < 0 < w5 and xe == ne                                   # "weaker", "a loss without its five best stocks"
add(f.set(headline=f"Promoter and insider market purchases, on a short window: big moves {tx(lm)} as often as stocks just as volatile; traded, {sg(nt)} per ₹1 risked over {n(tr)} fills, "
                   f"but {sg(w5)} without its five best stocks; without its {n(xn)} entries in their first 20 evenings on the liquid list, {sg(xb_)} over {n(xf)} fills "
                   f"and a loss without its five best stocks ({sg(xw5)}).", verdict=TIER_VERDICT[tier], kind="study3",
          caveat=(f"Insider data begins in 2026, so this is a short window; by the evening the filing was public, the first moment one could act, {pr5:.0f}% of events "
                  f"({pr5n} of {pre}) had already risen 5% or more since the insider's trade (the follow-up tests); the audit adds that its "
                  f"fills fall in a few summer months and none in a falling market (TASKS.md, not in the result file).")))
f.d["correction"] = (f"Correction, 16 Nov 2026: {n(xn)} of its {n(xe)} first entries were stocks in their first 20 evenings on the liquid list, which had usually already run; without them the lead is weaker "
                     f"({sg(xb_)} per ₹1 risked a trade, big moves {tx(xlm)} as often as stocks just as volatile) and a loss without its five best stocks ({sg(xw5)}).")
f.d["caveat"] += " " + f.d["correction"]

f = Finding("combo_foreign", "combined-factor study", pool_win("PS_FII"), ASOF["combo"])
wd = f.num("words", F_CF, poolp("PS_FII", "words"))
tr = f.num("fills", F_CF, bs("PS_FII") + ["trades"])
nt = f.num("net_per_trade", F_CF, bs("PS_FII") + ["net_per_trade"])
w5 = f.num("without_top5_per_trade", F_CF, bs("PS_FII") + ["concentration", "net_per_trade_without_top5"])
f.num("lift_same_vol", F_CF, rate("PS_FII", kk="lift_matched") + ["lift"])
assert "PS_FII" not in CTIERS and "NOT pre-registered" in wd
add(f.set(headline=f"Rising foreign holding (not fixed in advance, so not judged): traded, {sg(nt)} per ₹1 risked over {n(tr)} fills, but {sg(w5)} without its five best stocks.",
          verdict=NM, kind="study3", caveat="Not pre-registered; a short window resting on two quarters of shareholding change (the audit's note)."))

f = Finding("combo_account", "combined-factor study (account simulation)", WIN["combo"], ASOF["combo"])
AC = ["account", "lanes", "OWNER_COMBO"]
r1 = f.num("return_pct", F_CF, AC + ["one_percent_risk", "total_return_pct"])
dd = f.num("max_drawdown_pct", F_CF, AC + ["one_percent_risk", "max_drawdown_pct"])
w3 = f.num("without_top3_pct", F_CF, AC + ["without_top3", "return_pct"])
w5 = f.num("without_top5_pct", F_CF, AC + ["without_top5", "return_pct"])
w10 = f.num("without_top10_pct", F_CF, AC + ["without_top10", "return_pct"])
bh = f.num("buy_and_hold_pct", F_CF, ["account", "benchmark", "return_pct"])
gr = f.num("random_grew_pct", F_CF, ["account", "control", "share_of_runs_that_grew_pct"])
ru = f.num("random_runs", F_CF, ["account", "control", "runs"])
for t_, k_ in (("3", "without_top3"), ("5", "without_top5"), ("10", "without_top10")):
    f.term(t_, F_CF, AC + [k_])
add(f.set(headline=f"As one account, your combination returned {sg(r1, 1)}% (worst drop {sg(dd, 1)}%), and {sg(w3, 1)}% / {sg(w5, 1)}% / {sg(w10, 1)}% without its top 3 / 5 / 10 stocks, "
                   f"against {sg(bh, 1)}% for holding every stock; random picks grew in {p1(gr)} of {n(ru)} runs.",
          verdict=NM, kind="study3", caveat="One simulated path through one window of history."))

f = Finding("combo_pools", "combined-factor study", WIN["combo"], ASOF["combo"])
for k, v in CTIERS.items():
    f.num(f"{k}.tier", F_CF, ["tiers", k, "tier"])
tv = [v["tier"] for v in CTIERS.values()]
npool, nmoney, nbeat = len(tv), tv.count("MAKES MONEY"), tv.count("BEATS RANDOM ONLY")
f.d["numbers"]["pools"] = npool; f.d["source"]["pools"] = {"file": F_CF, "path": ["tiers"], "len": True}
f.d["numbers"]["pools_making_money"] = nmoney; f.d["source"]["pools_making_money"] = {"file": F_CF, "path": ["tiers"], "count": "MAKES MONEY"}
f.d["numbers"]["pools_beating_random"] = nbeat; f.d["source"]["pools_beating_random"] = {"file": F_CF, "path": ["tiers"], "count": "BEATS RANDOM ONLY"}
add(f.set(headline=f"Of {npool} factor pools fixed in advance, {nmoney} made money; {nbeat} beat a random stock (promoter and insider purchases, on a short window).",
          verdict=SHOWN if nmoney else BEATS if nbeat else NONE_, kind="study3"))
f.d["caveat"] = "Across the replay studies, " + pass_clause(f) + "."

f = Finding("combo_tonight", "combined-factor pools tonight", {"text": f"the {dword(DOCS[F_CP]['_meta']['session'])} close", "source": {"session": [F_CP, ["_meta", "session"]]}}, DOCS[F_CP]["_meta"]["session"])
for k in DOCS[F_CP]["pools"]:
    f.num(f"{k}.tonight", F_CP, ["pools", k, "tonight_count"])
    f.num(f"{k}.tier", F_CP, ["pools", k, "tier"])
CPP = DOCS[F_CP]["pools"]
f.d["numbers"]["pools"] = len(CPP); f.d["source"]["pools"] = {"file": F_CP, "path": ["pools"], "len": True}
listed = [k for k, v in CPP.items() if v["tier"] == "MAKES MONEY"]
add(f.set(headline=f"The {len(CPP)} factor pools hold names tonight but list {'no' if not listed else n(len(listed))} names: no pool made money, so they are counted, not listed.",
          verdict=NM, kind="tonight"))


# ======================= follow-up tests (exploratory, design/data/followup_tests.json; LAB only) =======================
FUD = DOCS[F_FU]
EXPL = FUD["_meta"]["status"]
fw = FUD["buystops"]["A1"]["VCP2"]["window"]
WFU = {"text": f"{FUD['buystops']['A1']['VCP2']['evenings']} trading days, {dword(fw[:10])} to {dword(fw[-10:])}",
       "source": {"days": [F_FU, ["buystops", "A1", "VCP2", "evenings"]], "first": [F_FU, ["buystops", "A1", "VCP2", "window"]], "last": [F_FU, ["buystops", "A1", "VCP2", "window"]]}}
AFU = FUD["_meta"]["run_started_utc"][:10]
f = Finding("fu_contraction_10high", "follow-up tests (exploratory)", WFU, AFU)
O = ["buystops", "A1", "VCP2", "orders"]
a20 = f.num("high20_net_per_trade", F_FU, O + ["bs20_l5", "whole", "pess", "net_per_trade"])
a10 = f.num("high10_net_per_trade", F_FU, O + ["bs10_l5", "whole", "pess", "net_per_trade"])
f.num("high10_fills", F_FU, O + ["bs10_l5", "whole", "pess", "trades"])
c10 = f.num("high10_block_stop_net_per_trade", F_FU, O + ["bs10_c10", "whole", "pess", "net_per_trade"])
f.num("high10_block_stop_fills", F_FU, O + ["bs10_c10", "whole", "pess", "trades"])
for k_ in ("bs10_l5", "bs10_c10"):
    f.num(f"verdict_{k_}", F_FU, ["buystops", "A1", "VCP2", "verdict", k_])
f.term("10", F_FU, O + ["bs10_l5"]); f.term("20", F_FU, O + ["bs20_l5"])
add(f.set(headline=f"Exploratory: the contraction bought at its 10-session high averaged {sg(a10)} per ₹1 risked a trade (at the 20-session high {sg(a20)}; with the stop under the "
                   f"whole contraction {sg(c10)}): no support.", verdict=NONE_, kind="followup", caveat=EXPL))

f = Finding("fu_stop_floor", "follow-up tests (exploratory)", WIN["map"], AFU)
V = ["A2", "rows", "SPAN_0_0.8", "variants"]
r05 = f.num("narrow_floor_net_R", F_FU, V + ["F05", "net_R_per_trade"])
r35 = f.num("wide_floor_net_R", F_FU, V + ["P35", "net_R_per_trade"])
p05 = f.num("narrow_floor_net_pct_entry", F_FU, V + ["F05", "net_pct_of_entry_per_trade"])
p35 = f.num("wide_floor_net_pct_entry", F_FU, V + ["P35", "net_pct_of_entry_per_trade"])
f.num("narrow_floor_median_risk_pct", F_FU, V + ["F05", "median_risk_pct"])
f.num("wide_floor_median_risk_pct", F_FU, V + ["P35", "median_risk_pct"])
f.term("3.5", F_FU, ["A2", "variants", "P35"])
VB = ["A2", "rows", "BASE", "variants"]
b05 = f.num("avg_narrow_floor_net_R", F_FU, VB + ["F05", "net_R_per_trade"])
b10 = f.num("avg_wide_floor_net_R", F_FU, VB + ["F10", "net_R_per_trade"])
q05 = f.num("avg_narrow_floor_net_pct_entry", F_FU, VB + ["F05", "net_pct_of_entry_per_trade"])
q10 = f.num("avg_wide_floor_net_pct_entry", F_FU, VB + ["F10", "net_pct_of_entry_per_trade"])
add(f.set(headline=f"Exploratory: for the average stock, a stop at least one normal day wide instead of half a day lifts {sg(b05, 3)} to {sg(b10, 3)} per ₹1 risked a trade, but the loss "
                   f"per trade grows from {sg(q05)}% to {sg(q10)}% of the entry; on the tightest stocks a stop at least 3.5% of the entry wide gives {sg(r05, 3)} to {sg(r35, 3)} per ₹1 risked "
                   f"and {sg(p05)}% to {sg(p35)}% of the entry: it relabels the risk, it does not remove it.", verdict=NM, kind="followup", caveat=EXPL))

f = Finding("fu_who_history", "follow-up tests (exploratory)", WFU, AFU)
PP = ["buystops", "A3", "pools"]
w_ = f.num("who_history_net_per_trade", F_FU, PP + ["WHO_C3R", "orders", "bs20_l5", "whole", "pess", "net_per_trade"])
f.num("who_history_fills", F_FU, PP + ["WHO_C3R", "orders", "bs20_l5", "whole", "pess", "trades"])
pc_ = f.num("insider_history_net_per_trade", F_FU, PP + ["PI_C3R", "orders", "bs20_l5", "whole", "pess", "net_per_trade"])
pf_ = f.num("insider_history_fills", F_FU, PP + ["PI_C3R", "orders", "bs20_l5", "whole", "pess", "trades"])
f.num("foreign_history_net_per_trade", F_FU, PP + ["PSF_C3R", "orders", "bs20_l5", "whole", "pess", "net_per_trade"])
for k_ in ("WHO_C3R", "PI_C3R", "PSF_C3R"):
    f.num(f"verdict_{k_}", F_FU, PP + [k_, "verdict", "bs20_l5"])
mf = f.num("min_fills_to_read", F_FU, ["_meta", "min_fills_to_read"])
add(f.set(headline=f"Exploratory: insider or foreign buying on a stock with a history of big moves averaged {sg(w_)} per ₹1 risked a trade: no support; insider buying alone with "
                   f"that history, {sg(pc_)} over only {pf_} fills, not enough to read (needs {mf}).", verdict=NONE_, kind="followup", caveat=EXPL))

# ======================= first entries and newly-liquid stocks (16 Nov 2026; descriptive, LAB) =======================
XD = DOCS[F_X]; RGM = DOCS[F_RG]["_meta"]
WX = {"text": f"signal evenings {dword(RGM['signal_evenings'][:10])} to {dword(RGM['signal_evenings'][12:22])}, measured on the group-strength study's rows",
      "source": {"first": [F_RG, ["_meta", "signal_evenings"]], "last": [F_RG, ["_meta", "signal_evenings"]]}}
f = Finding("first_entry_trap", "group-strength audit (descriptive, measured after the study)", WX, XD["_meta"]["built_at_utc"][:10])
NLp = ["newly_liquid"]; TC_ = NLp + ["groups", "turnover_crossers"]; F20 = NLp + ["groups", "first_20_liquid_evenings"]
sh_all = f.num("newly_liquid_share_of_stock_evenings_pct", F_X, NLp + ["rows_newly_liquid_share_pct"])
sh_fe = f.num("newly_liquid_share_of_first_entries_pct", F_X, NLp + ["first_entry_2x2_seasoned_only", "SN_GN", "newly_liquid_share_pct"])
pre20 = f.num("crossers_prior20_median_pct", F_X, TC_ + ["prior20_return_median_pct"])
nxt20 = f.num("crossers_next20_median_pct", F_X, TC_ + ["next20_return_median_pct"])
ex20 = f.num("crossers_explosion_prior20_pct", F_X, TC_ + ["explosion_in_prior_20_pct"])
exall = f.num("all_explosion_prior20_pct", F_X, NLp + ["all_rows", "explosion_in_prior_20_pct"])
lvol = f.num("first20_lift_same_vol", F_X, F20 + ["lift_vs_same_volatility", "lift"])
lstr = f.num("first20_lift_same_strength", F_X, F20 + ["lift_vs_same_strength", "lift"])
ref20 = f.num("first20_ref_net_per_trade", F_X, F20 + ["REF", "net_R_per_trade"])
f.num("crossers_stocks", F_X, TC_ + ["stocks"])
f.term("20", F_X, NLp + ["definitions", "first_20_liquid_evenings"])
add(f.set(headline=f"Rules that take a stock's first evening in a pool over-count stocks that have just joined the liquid list: {p1(sh_all)} of liquid stock-evenings, but {p1(sh_fe)} of one group cell's first entries. "
                   f"First-time joiners had already risen a median {sg(pre20, 1)}% in the 20 sessions before and moved {sg(nxt20, 1)}% in the 20 after; {ex20:.0f}% had a big up day in those 20 sessions, against {p1(exall)} of all stocks. "
                   f"In their first 20 evenings on the list they had big moves {tx(lstr)} as often as stocks of the same strength but {tx(lvol)} as often as stocks just as volatile, and traded they averaged {sg(ref20)} per ₹1 risked a trade.",
          verdict=NM, kind="method",
          caveat=("Measured by the audit after the study, descriptive, not pre-registered. Not a sign: the run-up happened before the stock reached the list. "
                  "The insider lead and the group cells leaned on these stocks; every future first-entry study reports their share and a seasoned-versus-seasoned control.")))
# the odds table on LAB (new to the list against seasoned, both controls, with ranges): extra numbers, the sentences above unchanged
G20, GSE = F20, NLp + ["groups", "seasoned_20plus"]
for k_, p_ in (("first20", G20), ("seasoned", GSE)):
    for c_, ck in (("same_strength", "lift_vs_same_strength"), ("same_vol", "lift_vs_same_volatility")):
        if f"{k_}_lift_{c_}" not in f.d["numbers"]:
            f.num(f"{k_}_lift_{c_}", F_X, p_ + [ck, "lift"])
        f.num(f"{k_}_lift_{c_}_lo", F_X, p_ + [ck, "lo"])
        f.num(f"{k_}_lift_{c_}_hi", F_X, p_ + [ck, "hi"])
    f.num(f"{k_}_rows", F_X, p_ + ["rows"])
f.num("seasoned_share_pct", F_X, GSE + ["share_of_rows_pct"])

# ======================= the 16 Nov LAB wave: studies since the last LAB update (exploratory; LAB only) =======================
# Every one is exploratory (the window has been read many times): verdict not_measured, and no sentence says more than
# "exploratory" / "unproven in this window, not rejected". Sources: ride_the_wave.json, rs_group_strength.json (+ the audit's
# rs_group_audit_extra.json), tool_signals.json (+ tool_signals_audit_extra.json), chain_fix_comparison.json, stock_axes.json.


def win_paren(f_, path, lead):
    """a window from a 'YYYY-MM-DD..YYYY-MM-DD (N)' string: its N and both dates are re-read by the test"""
    s_ = resolve(DOCS[f_], path)
    return {"text": f"{s_.split('(')[1].rstrip(')')} {lead}, {dword(s_[:10])} to {dword(s_[12:22])}", "source": {"days": [f_, path], "first": [f_, path], "last": [f_, path]}}


def sumrule(f_, fid, key, path, rule):
    """a number that is a sum / count over a list or dict at `path`, re-computed by the test from the same rule"""
    x = resolve(DOCS[f_], path)
    if rule.startswith("sum:"):
        v = sum(e[rule[4:]] for e in x.values())
    elif rule.startswith("sum_len:"):
        v = sum(len(e[rule[8:]]) for e in x.values())
    elif rule == "top3_wide_trail":
        v = sum(1 for e in x.values() if any(("X3" in c or "X4" in c) for c in e[:3]))
    else:
        raise KeyError(rule)
    out_[fid].d["numbers"][key] = v
    out_[fid].d["source"][key] = {"file": f_, "path": path, "rule": rule}
    return v


out_ = {}
RWD = DOCS[F_RW]
WRW = win_paren(F_RW, ["_meta", "signal_evenings"], "trading days of signals")
ARW = RWD["_meta"]["run_started_utc"][:10]
EXPW = "Exploratory: this window has been read by several studies and the pools were chosen after seeing it; nothing here can be tiered, only forward paper judges."


def PO(p):
    return ["part1_map", p, "whole", "a_path_order"]


f = Finding("wave_path_order", "ride the wave (exploratory)", WRW, ARW)
fa = f.num("c3r_fallers", F_RW, PO("C3R") + ["fallers_close15"])
fu = f.num("c3r_fallers_first_up10_pct", F_RW, PO("C3R") + ["fallers_first_up10_pct"])
f.num("c3r_fallers_first_up20_pct", F_RW, PO("C3R") + ["fallers_first_up20_pct"])
oa = f.num("owner_fallers", F_RW, PO("OWNER_COMBO") + ["fallers_close15"])
ou = f.num("owner_fallers_first_up10_pct", F_RW, PO("OWNER_COMBO") + ["fallers_first_up10_pct"])
wn = f.num("c3r_winners", F_RW, PO("C3R") + ["winners_close20"])
wd = f.num("c3r_winners_first_down10_pct", F_RW, PO("C3R") + ["winners_first_down10_pct"])
f.num("c3r_all_ever_down10_pct", F_RW, PO("C3R") + ["all_entries_ever_down10_pct"])
f.num("c3r_entries", F_RW, PO("C3R") + ["entries"])
f.term("15", F_RW, PO("C3R") + ["fallers_close15"]); f.term("10", F_RW, PO("C3R") + ["fallers_first_up10_pct"]); f.term("20", F_RW, PO("C3R") + ["winners_close20"])
add(f.set(headline=f"Exploratory: of the {n(fa)} history-of-big-moves entries that later closed 15% or more below the entry, only {p1(fu)} had first traded 10% above it "
                   f"({p1(ou)} of {n(oa)} for your combination); of the {n(wn)} that closed 20% up, {p1(wd)} had first traded 10% under it. Most big falls were trades that "
                   f"never worked: the entry and the first stop decide them, not the trailing exit.",
          verdict=NM, kind="wave", caveat="Next-open entries followed for forty sessions, intraday highs and lows before the deciding close; descriptive. " + EXPW))

CP_ = ["part1_map", "C3R", "whole", "c_rider_pullback"]
f = Finding("wave_pullback", "ride the wave (exploratory)", WRW, ARW)
bw = f.num("big_winners", F_RW, CP_ + ["big_winners_mfe30"])
for k_ in ("p10", "p20", "p30", "p40", "p50", "p60", "p70", "p80", "p90"):
    f.num(f"close_{k_}", F_RW, CP_ + ["pullback_close_pct", k_])
a50 = f.num("close_normal_days_p50", F_RW, CP_ + ["pullback_close_adr", "p50"])
a10 = f.num("close_normal_days_p10", F_RW, CP_ + ["pullback_close_adr", "p10"])
l50 = f.num("low_p50", F_RW, CP_ + ["pullback_low_pct", "p50"])
f.term("30", F_RW, CP_ + ["big_winners_mfe30"])
N_ = f.d["numbers"]
add(f.set(headline=f"Exploratory: the {n(bw)} history-of-big-moves entries whose high reached 30% above the entry pulled back before their peak by a median {sg(N_['close_p50'], 1)}% on closes "
                   f"({sg(a50)} normal days) and one in ten by {sg(N_['close_p10'], 1)}% ({sg(a10)} normal days); measured from the day's low the median is {sg(l50, 1)}%. "
                   f"That is the dip a rider must sit through.",
          verdict=NM, kind="wave", caveat="A trail tighter than this dip stops most riders before the peak; descriptive. " + EXPW))

DT_ = ["part1_map", "C3R", "whole", "d_time"]
f = Finding("wave_patience", "ride the wave (exploratory)", WRW, ARW)
rc_ = f.num("winners", F_RW, DT_ + ["reached_close20"])
w5_ = f.num("winners_under3_after5_pct", F_RW, DT_ + ["winners_under3_after5_pct"])
w10_ = f.num("winners_under3_after10_pct", F_RW, DT_ + ["winners_under3_after10_pct"])
m20 = f.num("median_sessions_to_close20", F_RW, DT_ + ["sessions_to_close20", "p50"])
f.num("all_under3_after10_pct", F_RW, DT_ + ["all_under3_after10_pct"])
f.term("3", F_RW, DT_ + ["winners_under3_after10_pct"]); f.term("5", F_RW, DT_ + ["winners_under3_after5_pct"])
f.term("10", F_RW, DT_ + ["winners_under3_after10_pct"]); f.term("20", F_RW, DT_ + ["reached_close20"])
add(f.set(headline=f"Exploratory: of the {n(rc_)} history-of-big-moves entries that closed 20% up, {p1(w5_)} were still under +3% at the close of the 5th session and {p1(w10_)} at the 10th; "
                   f"the median first close at +20% came {m20:.0f} sessions after the entry day. A time stop cuts winners too.",
          verdict=NM, kind="wave", caveat="Descriptive; the entry day counts as the first session. " + EXPW))

G2_ = RWD["part2_grid"]
f = Finding("wave_wide_trail", "ride the wave (exploratory)", WRW, ARW)
out_["wave_wide_trail"] = f
wt = sumrule(F_RW, "wave_wide_trail", "pools_wide_trail_top3", ["part2_grid", "ranking"], "top3_wide_trail")
f.d["numbers"]["pools"] = len(G2_["ranking"]); f.d["source"]["pools"] = {"file": F_RW, "path": ["part2_grid", "ranking"], "len": True}
for p_ in G2_["ranking"]:
    for i_ in range(3):
        f.num(f"{p_}.rank{i_ + 1}", F_RW, ["part2_grid", "ranking", p_, i_])
add(f.set(headline=f"Exploratory: a wider trail (out on a close well under the highest close, recipes X3 and X4) is among the three best-ranked recipes in {wt} of {len(G2_['ranking'])} pools: "
                   f"a candidate for forward paper, not a finding.",
          verdict=NM, kind="wave", caveat="A ranking inside this sample, not a test; best-ranked means best of many, which luck alone produces. " + EXPW))

f = Finding("wave_recipes", "ride the wave (exploratory)", WRW, ARW)
rcp = f.num("recipes", F_RW, ["part2_grid", "recipes"])
pls = f.num("pools", F_RW, ["part2_grid", "pools"])
ctd = f.num("cells_tested", F_RW, ["part2_grid", "fdr", "cells_tested"])
qsv = f.num("cells_q_le_010", F_RW, ["part2_grid", "fdr", "cells_q_le_0.10"])
qth = f.num("q_threshold", F_RW, ["part2_grid", "fdr", "q"])
f.d["numbers"]["support_candidates"] = len(G2_["fdr"]["candidates_for_forward_paper"]); f.d["source"]["support_candidates"] = {"file": F_RW, "path": ["part2_grid", "fdr", "candidates_for_forward_paper"], "len": True}
REFC = f.num("reference", F_RW, ["part2_grid", "reference"])
for p_ in G2_["ranking"]:
    f.num(f"{p_}.top", F_RW, ["part2_grid", "ranking", p_, 0])
    for tag, cell in (("top", G2_["ranking"][p_][0]), ("ref", REFC)):
        C_ = ["part2_grid", "cells", p_, cell]
        f.num(f"{p_}.{tag}_net_pct", F_RW, C_ + ["net_pct_per_trade"])
        f.num(f"{p_}.{tag}_without_top5_pct", F_RW, C_ + ["concentration", "net_pct_per_trade_without_top5"])
        f.num(f"{p_}.{tag}_fills", F_RW, C_ + ["fills"])
        f.num(f"{p_}.{tag}_q", F_RW, C_ + ["q_bh"])
        f.num(f"{p_}.{tag}_evenings", F_RW, C_ + ["days"])
        f.num(f"{p_}.{tag}_net_R", F_RW, C_ + ["net_R_per_trade"])
N_ = f.d["numbers"]
assert qsv == 0 and N_["support_candidates"] == 0 and ctd == rcp * pls
add(f.set(headline=f"Exploratory: {rcp} recipes on {pls} pools make {n(ctd)} cells; after the correction for testing many cells (q {qth:.2f} or less) {qsv} survive and {N_['support_candidates']} meet the "
                   f"registered support rule. Best-ranked for the history of big moves, {N_['C3R.top']}: {sg(N_['C3R.top_net_pct'])}% of the entry a trade over {N_['C3R.top_fills']} fills, "
                   f"{sg(N_['C3R.top_without_top5_pct'])}% without its five best stocks; the reference recipe {sg(N_['C3R.ref_net_pct'])}%.",
          verdict=NM, kind="wave",
          caveat=("Recipes with the add-on (one more lot at a new high) count the result per first lot, while up to about twice that capital is at work, so in share-of-entry terms "
                  "they look better than plain recipes. Best-ranked means best of many in this sample, not an edge. " + EXPW)))

XWC, XWO = XS + ["ride_the_wave|C3R"], XS + ["ride_the_wave|OWNER_COMBO"]
f = Finding("wave_newly_liquid", "ride the wave, newly-liquid correction (audit, descriptive)", WRW, XD["_meta"]["built_at_utc"][:10])
nl_ = f.num("c3r_newly_liquid", F_X, XWC + ["in_first_20_liquid_evenings"])
fe_ = f.num("c3r_first_entries", F_X, XWC + ["first_entries"])
for tag, rcell in (("ref", "E1S1X1A0"), ("wide", "E1S3X4A0")):
    for side, sk in (("with", "all"), ("without", "without_newly_liquid")):
        f.num(f"c3r_{tag}_{side}", F_X, XWC + [sk, rcell, "net_R_per_trade"])
        f.num(f"c3r_{tag}_{side}_fills", F_X, XWC + [sk, rcell, "fills"])
        f.num(f"c3r_{tag}_{side}_without_top5", F_X, XWC + [sk, rcell, "net_R_without_top5"])
        f.num(f"owner_{tag}_{side}", F_X, XWO + [sk, rcell, "net_R_per_trade"])
        f.num(f"owner_{tag}_{side}_fills", F_X, XWO + [sk, rcell, "fills"])
onl = f.num("owner_newly_liquid", F_X, XWO + ["in_first_20_liquid_evenings"])
f.term("20", F_X, ["newly_liquid", "definitions", "first_20_liquid_evenings"])
N_ = f.d["numbers"]
assert N_["c3r_ref_without"] > N_["c3r_ref_with"] and abs(N_["owner_wide_without"] - N_["owner_wide_with"]) < 0.05   # "improves", "barely moves"
add(f.set(headline=f"Newly-liquid correction: {nl_} of the {fe_} history-of-big-moves first entries were stocks in their first 20 evenings on the liquid list; without them the reference recipe "
                   f"goes from {sgh(N_['c3r_ref_with'], 3)} to {sgh(N_['c3r_ref_without'], 3)} per ₹1 risked a trade and the wide trail from {sgh(N_['c3r_wide_with'], 3)} to "
                   f"{sgh(N_['c3r_wide_without'], 3)} ({sgh(N_['c3r_wide_without_without_top5'], 3)} without its five best stocks); your combination barely moves "
                   f"({sgh(N_['owner_wide_with'], 3)} to {sgh(N_['owner_wide_without'], 3)} on the wide trail, {onl} such entries).",
          verdict=NM, kind="wave"))
f.d["correction"] = "Correction, 16 Nov 2026: measured by the group-strength audit after the study; the study's own numbers stay as audited."
f.d["caveat"] = "Descriptive, measured after the study, not pre-registered; nothing here becomes an edge. " + f.d["correction"]

# ---- stock strength and group strength
RGD = DOCS[F_RG]
WRG = win_paren(F_RG, ["_meta", "signal_evenings"], "trading days of signals")
ARG = RGD["_meta"]["run_started_utc"][:10]
AM = ["diagnostic_after_registration", "all_member_rows"]
f = Finding("rs_like_for_like", "stock strength and group strength (exploratory)", WRG, ARG)
for c_ in ("SS_GS", "SS_GN", "SN_GS", "SN_GN", "GROUP_STRONG"):
    f.num(f"{c_}.lift", F_RG, AM + [c_, "x20_lift_vs_STR", "lift"])
    f.num(f"{c_}.lo", F_RG, AM + [c_, "x20_lift_vs_STR", "lo"])
    f.num(f"{c_}.hi", F_RG, AM + [c_, "x20_lift_vs_STR", "hi"])
    f.num(f"{c_}.rows", F_RG, AM + [c_, "rows"])
    f.num(f"{c_}.evenings", F_RG, AM + [c_, "x20_lift_vs_STR", "evenings"])
    f.num(f"{c_}.ref_excess_per_day", F_RG, AM + [c_, "REF", "excess_vs_STR_per_day", "mean"])
    f.num(f"{c_}.ref_excess_per_day_lo", F_RG, AM + [c_, "REF", "excess_vs_STR_per_day", "lo"])
    f.num(f"{c_}.ref_excess_per_day_hi", F_RG, AM + [c_, "REF", "excess_vs_STR_per_day", "hi"])
    f.num(f"{c_}.first_entry_q", F_RG, ["cells", f"industry|{c_}", "q_bh"])
N_ = f.d["numbers"]
assert all(N_[f"{c_}.ref_excess_per_day_lo"] < 0 < N_[f"{c_}.ref_excess_per_day_hi"] for c_ in ("SS_GS", "SS_GN", "SN_GS", "SN_GN"))   # "no cell ... clear of zero"
add(f.set(headline=f"Exploratory, like for like (every evening a stock sits in a cell, against stocks of the same own strength): a weaker stock in a strong group had big moves "
                   f"{tx(N_['SN_GS.lift'])} as often ({N_['SN_GS.lo']:.2f} to {N_['SN_GS.hi']:.2f}), a strong stock in a strong group {tx(N_['SS_GS.lift'])} ({N_['SS_GS.lo']:.2f} to {N_['SS_GS.hi']:.2f}), "
                   f"a strong stock elsewhere {tx(N_['SS_GN.lift'])} and a weaker stock elsewhere {tx(N_['SN_GN.lift'])}; no cell earned money beyond same-strength stocks with a range clear of zero.",
          verdict=NM, kind="group",
          caveat=("Added after registration, so no many-tests correction; the registered first-entry cells leaned on stocks just added to the liquid list. "
                  "Strong stock = strength rank in the top fifth; strong group = its industry in the top fifth by the move of its other members. " + EXPW)))

PB_ = ["placebo"]
f = Finding("rs_placebo", "stock strength and group strength (exploratory)", WRG, ARG)
for k_, s_ in (("group", "GROUP_STRONG_x20_lift_vs_STR"), ("strong_in_strong", "SS_GS_x20_lift_vs_STR")):
    f.num(f"{k_}.real", F_RG, PB_ + [s_, "real_all_member_rows"])
    for q_ in ("placebo_p5", "placebo_p50", "placebo_p95", "share_of_shuffles_at_or_above_real_pct", "inside_middle_90"):
        f.num(f"{k_}.{q_}", F_RG, PB_ + [s_, q_])
shf = f.num("shuffles", F_RG, PB_ + ["shuffles"])
f.num("member_rows", F_RG, PB_ + ["_member_rows_real_GROUP_STRONG"])
N_ = f.d["numbers"]
assert not N_["group.inside_middle_90"] and N_["strong_in_strong.inside_middle_90"]
add(f.set(headline=f"Exploratory: with group labels shuffled {shf} times among stocks of the same strength, the strong-group lift (real {N_['group.real']:.2f}) sits outside the shuffled "
                   f"{N_['group.placebo_p5']:.2f} to {N_['group.placebo_p95']:.2f}: small, but beyond what the shuffles produce; a strong stock in a strong group (real {N_['strong_in_strong.real']:.2f}) sits inside the shuffled "
                   f"{N_['strong_in_strong.placebo_p5']:.2f} to {N_['strong_in_strong.placebo_p95']:.2f}: nothing beyond stock strength.",
          verdict=NM, kind="group", caveat="The shuffled band is the middle nine in ten of the shuffles. " + EXPW))

PS_ = ["description", "persistence"]
f = Finding("rs_persistence", "stock strength and group strength (exploratory)", WRG, ARG)
s20 = f.num("after_20_still_pct", F_RG, PS_ + ["after_20", "still_top_fifth_pct"])
s60 = f.num("after_60_still_pct", F_RG, PS_ + ["after_60", "still_top_fifth_pct"])
ch_ = f.num("chance_pct", F_RG, PS_ + ["after_20", "chance_pct"])
f.num("chance_60_pct", F_RG, PS_ + ["after_60", "chance_pct"])
f.num("after_20_evenings", F_RG, PS_ + ["after_20", "top_fifth_industry_evenings"])
f.num("after_60_evenings", F_RG, PS_ + ["after_60", "top_fifth_industry_evenings"])
f.term("20", F_RG, PS_ + ["after_20"]); f.term("60", F_RG, PS_ + ["after_60"])
add(f.set(headline=f"Group strength lasts weeks, not months: of industries in the top fifth, {p1(s20)} were still there 20 sessions later and {p1(s60)} after 60, against {p1(ch_)} by chance.",
          verdict=NM, kind="group", caveat="Descriptive; the industry map is tonight's, applied to the past. " + EXPW))

# ---- the tool's own signals
TSD, TSX = DOCS[F_TS], DOCS[F_TSX]
EVR = ["_meta", "evenings", "rates"]
WTS = {"text": f"{TSD['_meta']['evenings']['rates'][2]} trading days of signals, {dword(TSD['_meta']['evenings']['rates'][0])} to {dword(TSD['_meta']['evenings']['rates'][1])}",
       "source": {"days": [F_TS, EVR + [2]], "first": [F_TS, EVR + [0]], "last": [F_TS, EVR + [1]]}}
ATS = TSD["_meta"]["run_started_utc"][:10]
UNP = "Unproven in this window, not rejected."
FT_ = ["first_entry_test", "M_TOP10"]
f = Finding("ts_mswing", "the tool's own signals (exploratory)", WTS, ATS)
for k_, s_ in (("same_strength", "member"), ("same_vol", "member_vol")):
    f.num(f"{k_}.lift", F_TSX, FT_ + [s_, "lift"]); f.num(f"{k_}.lo", F_TSX, FT_ + [s_, "lo"]); f.num(f"{k_}.hi", F_TSX, FT_ + [s_, "hi"]); f.num(f"{k_}.n", F_TSX, FT_ + [s_, "n"])
f.num("first_entry_lift_same_strength", F_TS, ["B_mswing", "M_TOP10", "x20", "str", "lift", "lift"])
f.num("first_entry_q", F_TS, ["fdr", "B|M_TOP10|x20_vs_same_strength", "q"])
f.num("rank_corr_with_strength", F_TS, ["B_mswing", "_meta", "spearman_mswing_vs_strength", "median"])
f.term("10", F_TSX, FT_)
N_ = f.d["numbers"]
add(f.set(headline=f"Mswing, exploratory: counting every evening a stock sits in its top 10%, it had big moves {tx(N_['same_strength.lift'])} as often as same-strength stocks "
                   f"({N_['same_strength.lo']:.2f} to {N_['same_strength.hi']:.2f}) but {tx(N_['same_vol.lift'])} as often as stocks just as volatile ({N_['same_vol.lo']:.2f} to {N_['same_vol.hi']:.2f}): "
                   f"it leans to livelier stocks. {UNP}",
          verdict=NM, kind="tool",
          caveat="Every-evening read by the independent audit, not in the study's many-tests family; first entries read higher because many were stocks new to the liquid list. " + EXPW))

SP_ = ["A_mbi", "separation"]
f = Finding("ts_mbi", "the tool's own signals (exploratory)", WTS, ATS)
for s_ in ("GREEN", "NEUTRAL", "RED"):
    f.num(f"{s_.lower()}_evenings_all", F_TS, ["A_mbi", "describe", "counts", s_])
f.num("evenings", F_TS, ["A_mbi", "describe", "evenings"])
f.num("states_last", F_TS, ["A_mbi", "describe", "last"])
f.d["numbers"]["targets"] = len(TSD["A_mbi"]["separation"]); f.d["source"]["targets"] = {"file": F_TS, "path": SP_, "len": True}
MT_ = SP_ + ["MOTION_20_ref_net_R", "mbi_whole"]
for s_ in ("GREEN", "NEUTRAL"):
    k_ = s_.lower()
    f.num(f"{k_}.per_day", F_TS, MT_ + [s_, "mean"]); f.num(f"{k_}.lo", F_TS, MT_ + [s_, "range", 0]); f.num(f"{k_}.hi", F_TS, MT_ + [s_, "range", 1]); f.num(f"{k_}.evenings", F_TS, MT_ + [s_, "evenings"])
for t_ in TSD["A_mbi"]["separation"]:
    f.num(f"{t_}.non_overlapping", F_TS, SP_ + [t_, "mbi_ranges_non_overlapping"])
N_ = f.d["numbers"]
assert not any(N_[f"{t_}.non_overlapping"] for t_ in TSD["A_mbi"]["separation"])                                            # "overlap on all"
assert max(TSD["A_mbi"]["separation"], key=lambda t_: TSD["A_mbi"]["separation"][t_]["mbi_whole"]["_separation"] or 0) == "MOTION_20_ref_net_R"   # "largest gap"
add(f.set(headline=f"MBI-EM, exploratory: GREEN on {N_['green_evenings_all']}, NEUTRAL on {N_['neutral_evenings_all']} and RED on only {N_['red_evenings_all']} of {N_['evenings']} evenings; "
                   f"GREEN against NEUTRAL, the ranges overlap on all {N_['targets']} targets (largest gap: stocks already running hard, {sg(N_['green.per_day'])} per ₹1 risked a day on GREEN "
                   f"evenings against {sg(N_['neutral.per_day'])} on NEUTRAL). {UNP}",
          verdict=NM, kind="tool", caveat=("That MBI-EM picks better evenings. It is a market gate, so it has no same-strength or same-volatility stock control, and GREEN against NEUTRAL is outside the many-tests family. "
                                    f"Its states are counted on every evening to {dword(N_['states_last'])}; its results use the signal evenings of the window. " + EXPW)))

f = Finding("ts_mbi_red", "the tool's own signals (exploratory)", WTS, ATS)
f.num("red_evenings", F_TS, ["A_mbi", "describe", "counts", "RED"])
f.num("evenings", F_TS, ["A_mbi", "describe", "evenings"])
f.num("states_last", F_TS, ["A_mbi", "describe", "last"])
f.d["numbers"]["contrasts"] = sum(1 for k_ in TSD["fdr"] if k_.endswith("GREEN-RED")); f.d["source"]["contrasts"] = {"file": F_TS, "path": ["fdr"], "rule": "count_suffix:GREEN-RED"}
f.num("q", F_TS, ["fdr", "A2|MOTION_20_ref_net_R|GREEN-RED", "q"])
f.num("p", F_TS, ["fdr", "A2|MOTION_20_ref_net_R|GREEN-RED", "p"])
N_ = f.d["numbers"]
assert all(TSD["fdr"][k_]["p"] == 1.0 for k_ in TSD["fdr"] if k_.endswith("GREEN-RED"))
add(f.set(headline=f"MBI-EM GREEN against RED is too few to test: RED on only {N_['red_evenings']} of {N_['evenings']} evenings, so its {N_['contrasts']} contrasts count with p = {N_['p']:.0f} "
                   f"(q {N_['q']:.2f}), as registered; that is not a finding of no difference.",
          verdict=NM, kind="tool", caveat=(f"Forward sessions have to collect RED evenings before this can be read. Its states are counted on every evening to {dword(N_['states_last'])}. " + EXPW)))

AS_ = ["C_reactor", "A_SURGE"]
f = Finding("ts_reactor", "the tool's own signals (exploratory)", WTS, ATS)
for h_, hk in (("next", "x1"), ("x20", "x20")):
    for c_, ck in (("same_vol", "vol"), ("same_strength", "str")):
        f.num(f"{h_}.{c_}.lift", F_TS, AS_ + [hk, ck, "lift", "lift"]); f.num(f"{h_}.{c_}.lo", F_TS, AS_ + [hk, ck, "lift", "lo"])
        f.num(f"{h_}.{c_}.hi", F_TS, AS_ + [hk, ck, "lift", "hi"]); f.num(f"{h_}.{c_}.n", F_TS, AS_ + [hk, ck, "n"])
f.num("next.same_vol.q", F_TS, ["fdr", "C|A_SURGE|x1_vs_same_volatility", "q"])
f.num("x20.same_strength.q", F_TS, ["fdr", "C|A_SURGE|x20_vs_same_strength", "q"])
shs = f.num("with_other_sign_pct", F_TS, AS_ + ["signs_share_pct", "any"])
f.num("no_sign_x20_lift_same_strength", F_TS, ["C_reactor", "A_NOSIGN", "x20", "str", "lift", "lift"])
f.term("20", F_TS, AS_ + ["x20"])
N_ = f.d["numbers"]
add(f.set(headline=f"Reactor surge, exploratory: an accumulation surge was followed the next day by big moves {tx(N_['next.same_vol.lift'])} as often as stocks just as volatile "
                   f"({N_['next.same_vol.lo']:.2f} to {N_['next.same_vol.hi']:.2f}, q {N_['next.same_vol.q']:.3f}) but over 20 sessions by {tx(N_['x20.same_strength.lift'])} as often as same-strength stocks "
                   f"({N_['x20.same_strength.lo']:.2f} to {N_['x20.same_strength.hi']:.2f}) and {tx(N_['x20.same_vol.lift'])} as often as stocks just as volatile; {shs:.0f}% of its days already carry another sign. {UNP}",
          verdict=NM, kind="tool", caveat="Big move = an explosion; the next-day read and the twenty-session read answer different questions. " + EXPW))

# ---- the price loader fix (a re-run comparison, not a study)
CFD = DOCS[F_CFX]
WCF = {"text": f"the four audited study windows, re-run on the corrected prices on {dword(CFD['_meta']['built_at'][:10])}", "source": {"session": [F_CFX, ["_meta", "built_at"]]}}
f = Finding("loader_fix", "price loader fix (re-run comparison)", WCF, CFD["_meta"]["built_at"][:10])
out_["loader_fix"] = f
f.d["numbers"]["studies"] = len(CFD["studies"]); f.d["source"]["studies"] = {"file": F_CFX, "path": ["studies"], "len": True}
tch = sumrule(F_CFX, "loader_fix", "tier_changes", ["studies"], "sum_len:tier_or_verdict_changes")
tvc = sumrule(F_CFX, "loader_fix", "values_compared", ["studies"], "sum:values_compared")
sms = sumrule(F_CFX, "loader_fix", "screen_numbers_moved", ["studies"], "sum:screen_numbers_moved_beyond_3rd_decimal")
sns = sumrule(F_CFX, "loader_fix", "screen_numbers_shown", ["studies"], "sum_len:screen_numbers")
# the largest move among printed rates (per ₹1 risked a trade or a day; range ends and counts left out), the rule the test re-applies
LARGEST_RULE = lambda e_: "diff" in e_ and isinstance(e_.get("old"), float) and ("per_day" in e_["number"] or "per_trade" in e_["number"]) and not e_["number"].endswith(("_lo", "_hi"))  # noqa: E731
best_ = max(((s_, i_, e_) for s_, v_ in CFD["studies"].items() for i_, e_ in enumerate(v_["screen_numbers"])
             if LARGEST_RULE(e_)), key=lambda t_: abs(t_[2]["diff"]))
LM_ = ["studies", best_[0], "screen_numbers", best_[1]]
lo_ = f.num("largest_old", F_CFX, LM_ + ["old"]); ln_ = f.num("largest_new", F_CFX, LM_ + ["new"])
f.num("largest_finding", F_CFX, LM_ + ["finding"]); f.num("largest_number", F_CFX, LM_ + ["number"])
f.d["largest_rule"] = "the largest |diff| among screen numbers whose name holds per_day or per_trade, range ends (_lo, _hi) left out"
assert (best_[2]["finding"], best_[2]["number"]) == ("rule_first_push", "strong_start_own_per_day")   # the words below name it
add(f.set(headline=f"The price loader fix: every study re-run on the corrected prices gives {tch} tier or verdict changes across {len(CFD['studies'])} studies ({n(tvc)} values compared); "
                   f"the largest move among the results per ₹1 risked that the screens print is the first-push rule's strong-start result, {sg(lo_, 3)} to {sg(ln_, 3)} per ₹1 risked a day. "
                   f"The screens keep the audited figures.",
          verdict=NM, kind="method", caveat="The frozen forward ledgers keep the loader they were frozen on; the follow-up tests were not re-run."))

# ---- the market-state transition table (REGIME_TRANSITION_TABLE: the table in LAB)
SAM = DOCS[F_SA]["market"]
WSA = {"text": f"{SAM['sessions_scored']} scored trading days, {dword(SAM['scored_from'])} to {dword(SAM['session'])}",
       "source": {"days": [F_SA, ["market", "sessions_scored"]], "first": [F_SA, ["market", "scored_from"]], "last": [F_SA, ["market", "session"]]}}
f = Finding("regime_transitions", "market state history (descriptive)", WSA, SAM["session"])
ST3 = ("rising", "choppy", "falling")
for g_, gk in (("next", "next_session"), ("ahead5", "ahead_5_sessions")):
    for a_ in ST3:
        f.num(f"{g_}.{a_}.from", F_SA, ["market", gk, a_, "from_count"])
        for b_ in ST3:
            for x_ in ("count", "p", "thin"):
                f.num(f"{g_}.{a_}.{b_}.{x_}", F_SA, ["market", gk, a_, "to", b_, x_])
for s_ in ST3:
    for x_ in ("runs", "median", "lengths", "thin"):
        f.num(f"runs.{s_}.{x_}", F_SA, ["market", "run_lengths", s_, x_])
for x_ in ("state", "sessions", "past_runs_that_reached_this_length", "of_those_went_longer"):
    f.num(f"current.{x_}", F_SA, ["market", "current_run", x_])
f.num("sessions_scored", F_SA, ["market", "sessions_scored"])
f.num("thin_rule", F_SA, ["market", "thin_rule"])
f.term("5", F_SA, ["market", "ahead_5_sessions"])
N_ = f.d["numbers"]
add(f.set(headline=f"Market state, descriptive: after a rising session the next was rising {p1(N_['next.rising.rising.p'] * 100)} of the time ({N_['next.rising.rising.count']} of {N_['next.rising.from']}), "
                   f"after a choppy one choppy {p1(N_['next.choppy.choppy.p'] * 100)} ({N_['next.choppy.choppy.count']} of {N_['next.choppy.from']}), after a falling one falling "
                   f"{p1(N_['next.falling.falling.p'] * 100)} ({N_['next.falling.falling.count']} of {N_['next.falling.from']}); 5 sessions on, the same state held "
                   f"{p1(N_['ahead5.rising.rising.p'] * 100)}, {p1(N_['ahead5.choppy.choppy.p'] * 100)} and {p1(N_['ahead5.falling.falling.p'] * 100)} of the time. Choppy runs lasted a median "
                   f"{N_['runs.choppy.median']:.0f} sessions over {N_['runs.choppy.runs']} runs.",
          verdict=NM, kind="describe",
          caveat="A count of the market's own state, never a gate. The state is the share of liquid stocks above their fifty-day average; a cell under twenty sessions is thin: read it as a rough count, not a rate."))

# ---- earlier results with and without newly-liquid entries (the first-entry trap card's table)
f = Finding("first_entry_contamination", "group-strength audit (descriptive, measured after the studies)", WX, XD["_meta"]["built_at_utc"][:10])
CROWS = (("study3|PI", "bs20", "trades"), ("study3|C3R", "bs20", "trades"), ("study3|OWNER_COMBO", "bs20", "trades"), ("ride_the_wave|C3R", "E1S1X1A0", "fills"), ("ride_the_wave|OWNER_COMBO", "E1S1X1A0", "fills"))
for s_, r_, fk in CROWS:
    k_ = s_.replace("|", ".")
    f.num(f"{k_}.first_entries", F_X, XS + [s_, "first_entries"]); f.num(f"{k_}.newly_liquid", F_X, XS + [s_, "in_first_20_liquid_evenings"])
    for side, sk in (("with", "all"), ("without", "without_newly_liquid")):
        f.num(f"{k_}.{side}", F_X, XS + [s_, sk, r_, "net_R_per_trade"]); f.num(f"{k_}.{side}_without_top5", F_X, XS + [s_, sk, r_, "net_R_without_top5"])
        f.num(f"{k_}.{side}_fills", F_X, XS + [s_, sk, r_, fk])
N_ = f.d["numbers"]
add(f.set(headline=f"How much earlier results rested on newly-liquid entries (bought on a buy-stop, per ₹1 risked a trade, with and without them): insider purchases "
                   f"{sgh(N_['study3.PI.with'], 3)} and {sgh(N_['study3.PI.without'], 3)}, and {sgh(N_['study3.PI.with_without_top5'], 3)} and {sgh(N_['study3.PI.without_without_top5'], 3)} without the "
                   f"five best stocks; the history of big moves {sgh(N_['study3.C3R.with'], 3)} and {sgh(N_['study3.C3R.without'], 3)}; your combination {sgh(N_['study3.OWNER_COMBO.with'], 3)} and "
                   f"{sgh(N_['study3.OWNER_COMBO.without'], 3)}.",
          verdict=NM, kind="method",
          caveat="The audit's recomputation; its five best stocks are ranked by summed gain as a share of the entry, so they differ slightly from the studies' own. Descriptive, measured after the studies."))

# ======================= the board and the watch file (tonight) =======================
BD, W = DOCS[F_BOARD], DOCS[F_WATCH]
f = Finding("tonight_lists", "asymmetry board and explosion watch", {"text": f"the {dword(BD['_meta']['session'])} close", "source": {"session": [F_BOARD, ["_meta", "session"]]}}, BD["_meta"]["session"])
f.d["numbers"]["board_edge_names"] = len(BD["edge"]); f.d["source"]["board_edge_names"] = {"file": F_BOARD, "path": ["edge"], "len": True}
nl = f.num("board_lead_names", F_BOARD, ["lead", "names_in_lead_rows_tonight"])
f.num("board_lead_rows", F_BOARD, ["lead", "lead_rows"])
f.num("board_plain", F_BOARD, ["lead", "plain"])
f.num("watch_headline", F_WATCH, ["headline"])
for k in W["lists"]:
    f.num(f"watch.{k}.names_tonight", F_WATCH, ["lists", k, "names_tonight"])
    f.num(f"watch.{k}.tier", F_WATCH, ["lists", k, "label"])
pc_ = pass_clause(f, "the newly-liquid correction")
add(f.set(headline=f"Nothing clears the bar tonight: {pc_}, so {'no' if not BD['edge'] else n(len(BD['edge']))} names are listed; {n(nl)} sit under setups "
                   f"that only beat a random stock (counted, not listed), and the explosion watch lists no names because no list made money.",
          verdict=NM, kind="tonight", names=LIST_WORD))


# ======================= 18 Nov 2026: the long-history tests (LAB only) =======================
LG_, EF_, EF2_, EE_, EG_, EH_ = DOCS[F_LONG], DOCS[F_EF], DOCS[F_EF2], DOCS[F_EE], DOCS[F_EG], DOCS[F_EH]
assert [w["k"] for w in LG_["windows"]] == list(range(12)) and len(EE_["_meta"]["windows"]) == 12 and len(EG_["_meta"]["windows"]) == 12 and LG_["_meta"]["unseen_windows"] == 11
ASOF_LONG = "2026-11-18"
def long_win(fl, base):
    w1, w11 = resolve(DOCS[fl], base + ["[k=1]"]), resolve(DOCS[fl], base + ["[k=11]"])
    return {"text": f"{LG_['_meta']['unseen_windows']} windows of prices the rules had not seen, signals {dword(w11['signals_from'])} to {dword(w1['signals_to'])}",
            "source": {"days": [F_LONG, ["_meta", "unseen_windows"]], "first": [fl, base + ["[k=11]", "signals_from"]], "last": [fl, base + ["[k=1]", "signals_to"]]}}
WLONG = long_win(F_LONG, ["windows"])
WMOM = {"text": f"{EF_['_meta']['rebalances']} monthly changes, {dword(EF_['_meta']['first_trade'])} to {dword(EF_['_meta']['store'].split(' .. ')[1][:10])}",
        "source": {"days": [F_EF, ["_meta", "rebalances"]], "first": [F_EF, ["_meta", "first_trade"]], "last": [F_EF, ["_meta", "store"]]}}
assert EF_["_meta"]["store"].split(" .. ")[1][:10] == "2026-11-17", EF_["_meta"]["store"]
LONG_CAVEAT = ("Tested on 18 Nov 2026 on daily files from 2010, rules registered before each run; one history, and no independent auditor read it. "
               "Not shown here is not the same as no edge: these are the rules as written, on daily prices.")

BASE_ = ["accounts", "LEADER|std|SWING"]
f = Finding("long_accounts", "long-history test", WLONG, ASOF_LONG)
W_ = f.num("windows", F_LONG, ["_meta", "unseen_windows"])
f.d["numbers"]["accounts"] = len(LG_["accounts"]); f.d["source"]["accounts"] = {"file": F_LONG, "path": ["accounts"], "len": True}
f.d["numbers"]["accounts_holding"] = sum(v["holds"] for v in LG_["accounts"].values()); f.d["source"]["accounts_holding"] = {"file": F_LONG, "path": ["accounts"], "rule": "sum:holds"}
mid = f.num("leader_middle_window_pct", F_LONG, BASE_ + ["median_of_window_medians_pct"]); wst = f.num("leader_worst_window_pct", F_LONG, BASE_ + ["worst_window_pct"]); f.num("leader_best_window_pct", F_LONG, BASE_ + ["best_window_pct"])
bh = f.num("leader_beats_holding", F_LONG, BASE_ + ["beats_holding"]); f.num("leader_windows_positive", F_LONG, BASE_ + ["windows_positive"]); seen = f.num("leader_seen_window_pct", F_LONG, BASE_ + ["seen_window_pct"])
f.num("leader_windows_above_95_of_random", F_LONG, ["leader_vs_random", "windows_above_95"]); f.num("random_lost_windows", F_LONG, ["random_picks_same_rules", "windows_where_random_median_lost"])
for k_ in range(1, 12):
    f.num(f"leader.{k_}", F_LONG, ["windows", f"[k={k_}]", "baseline_median_pct"]); f.num(f"hold.{k_}", F_LONG, ["windows", f"[k={k_}]", "hold_every_stock_median_pct"]); f.num(f"from.{k_}", F_LONG, ["windows", f"[k={k_}]", "signals_from"])
N_ = f.d["numbers"]; assert N_["accounts_holding"] == 0 and sum(N_[f"leader.{k_}"] > N_[f"hold.{k_}"] for k_ in range(1, 12)) == bh
add(f.set(headline=f"On {W_} windows of prices the rules had never seen, none of the {N_['accounts']} evening-rule accounts held up. The leader account made {sg(mid, 1)}% in its middle window and {sg(wst, 1)}% in its worst, "
                   f"beat holding every stock in {bh} of {W_}, and had made {sg(seen, 1)}% on the prices it was built on.",
          verdict=NONE_, kind="long", caveat="That these ideas can never pay: the rules were run as written, on daily prices, with no reading of news or filings. The window they were built on flattered every one of them. " + LONG_CAVEAT))

f = Finding("long_dip_bounce", "long-history test", WLONG, ASOF_LONG)
DB_ = ["dip_bounce"]; W_ = f.num("windows", F_LONG, DB_ + ["windows"]); pos = f.num("windows_positive", F_LONG, DB_ + ["windows_positive"]); bh = f.num("beats_holding", F_LONG, DB_ + ["beats_holding"])
mid = f.num("middle_window_pct", F_LONG, DB_ + ["median_of_window_medians_pct"]); wst = f.num("worst_window_pct", F_LONG, DB_ + ["worst_window_pct"]); wr = f.num("windows_with_win_rate_60", F_LONG, DB_ + ["windows_with_win_rate_60"])
f.num("worst_drawdown_pct", F_LONG, DB_ + ["worst_drawdown_pct"]); f.term("60", F_LONG, DB_ + ["windows_with_win_rate_60"])
add(f.set(headline=f"Leaders bought on a sharp dip and sold on the first bounce were positive in {pos} of {W_} unseen windows ({sg(mid, 1)}% in the middle one, {sg(wst, 1)}% in the worst) and won at least 60% of their trades in {wr}, "
                   f"but beat holding every stock in only {bh}: a steadier ride, not more money.",
          verdict=NONE_, kind="long", caveat="That buying dips cannot pay: this is one fixed rule, sold on the first bounce. " + LONG_CAVEAT))

LK_ = ["lock_rule", "MOM12_1"]
f = Finding("momentum_15y", "slow momentum portfolio", WMOM, ASOF_LONG)
y = f.num("yearly_return_pct", F_EF, LK_ + ["yearly_return_pct"]); fall = f.num("worst_fall_pct", F_EF, LK_ + ["worst_drawdown_pct"]); f.num("end_value_rs", F_EF, LK_ + ["end_value_rs"])
ya = f.num("years_ahead", F_EF, LK_ + ["years_beating_all"]); fy = f.num("full_years", F_EF, ["MOM12_1", "full_years"]); f.num("without_top5_yearly_pct", F_EF, LK_ + ["yearly_return_without_top5_pct"])
f.num("cost050_yearly_pct", F_EF, LK_ + ["yearly_return_pct_cost050"]); f.num("above_random_pct", F_EF, LK_ + ["position_vs_100_random_pct"]); rr = f.num("random_runs", F_EF, ["RANDOM", "runs"])
ay = f.num("all_yearly_pct", F_EF, ["ALL", "yearly_return_pct"]); f.num("all_worst_fall_pct", F_EF, ["ALL", "worst_drawdown_pct"]); f.num("all_end_value_rs", F_EF, ["ALL", "end_value_rs"]); f.num("random_median_yearly_pct", F_EF, ["RANDOM", "median_yearly_return_pct"])
f.num("positions", F_EF, ["MOM12_1", "positions_opened"]); f.num("second_route_yearly_pct", F_EF, ["checks", "second_route_full_monthly_rebalance_close_to_close", "MOM12_1_yearly_return_pct"])
f.num("by_year_pct", F_EF, LK_ + ["by_year_pct"]); f.num("all_by_year_pct", F_EF, ["ALL", "by_year_pct"])
v13 = f.num("versions_ahead", F_EF2, ["rows_5_points_ahead"]); vall = f.num("versions", F_EF2, ["one_change_rows"]); f.num("both_halves_ahead", F_EF2, ["both_halves_5_points_ahead"])
VER_ = [k for k in EF2_["rows"] if not k.startswith("primary")]; assert len(VER_) == vall
f.num("primary_ahead_points", F_EF2, ["rows", next(k for k in EF2_["rows"] if k.startswith("primary")), "ahead_by_points"]);
for i_, k in enumerate(VER_):
    f.num(f"version.{i_}.ahead_points", F_EF2, ["rows", k, "ahead_by_points"]); f.num(f"version.{i_}.worst_fall_pct", F_EF2, ["rows", k, "worst_drawdown_pct"]); f.d["numbers"][f"version.{i_}.name"] = k; f.d["source"][f"version.{i_}.name"] = {"file": F_EF2, "path": ["rows", k, "yearly_return_pct"], "name_of": True}
for hk, hv in EF2_["halves"].items():
    f.num(f"half.{hk[:4]}.yearly_pct", F_EF2, ["halves", hk, "primary_yearly_pct"]); f.num(f"half.{hk[:4]}.all_yearly_pct", F_EF2, ["halves", hk, "every_liquid_stock_yearly_pct"])
f.term("15", F_EF, ["top15_at_last_month_end", "date"])
assert f.d["numbers"]["above_random_pct"] == 100.0
add(f.set(headline=f"One rule held on the long history: the strongest 15 liquid stocks, changed monthly, made {sg(y, 1)}% a year against {sg(ay, 1)}% for holding every liquid stock, ahead in {ya} of {fy} full years "
                   f"and above every one of {rr} random portfolios; {v13} of {vall} one-change versions stayed ahead. It fell {abs(fall):.1f}% from a high once.",
          verdict=NM, kind="long", caveat="That it will repeat: it held by its five pre-set conditions on one history that no independent auditor has read, so it carries no verdict word and forward paper judges it. No stop-loss, so the falls are the price: every version tested fell 43% to 61% at its worst. Runs forward as the paper account MOMENTUM_15 from the first month-end after 17 Nov 2026. " + LONG_CAVEAT))
for k in [x for x in f.d["source"] if f.d["source"][x].get("name_of")]:      # a version's name is the key of its row: keep the path, read the key
    del f.d["numbers"][k]; del f.d["source"][k]
out["momentum_15y"]["version_names"] = VER_

f = Finding("momentum_soften", "slow momentum portfolio", WMOM, ASOF_LONG)
M_ = ["main"]; f.num("rule_yearly_pct", F_EH, M_ + ["primary", "yearly_return_pct"]); pf_ = f.num("rule_worst_fall_pct", F_EH, M_ + ["primary", "worst_drawdown_pct"])
f.d["numbers"]["falls_of_20"] = len(EH_["main"]["primary_falls"]); f.d["source"]["falls_of_20"] = {"file": F_EH, "path": M_ + ["primary_falls"], "len": True}
SOFT_ = list(EH_["main"]["softeners"])
f.d["numbers"]["softeners"] = len(SOFT_); f.d["source"]["softeners"] = {"file": F_EH, "path": M_ + ["softeners"], "len": True}
for i_, k in enumerate(SOFT_):
    f.num(f"soft.{i_}.yearly_pct", F_EH, M_ + ["softeners", k, "yearly_return_pct"]); f.num(f"soft.{i_}.worst_fall_pct", F_EH, M_ + ["softeners", k, "worst_drawdown_pct"]); f.num(f"soft.{i_}.over_dilution_points", F_EH, M_ + ["softeners", k, "over_dilution_points"])
    f.num(f"soft.{i_}.verdict", F_EH, M_ + ["softeners", k, "verdict"])
for w_ in EH_["main"]["control_cash_w"]:
    f.num(f"cash.{w_}.yearly_pct", F_EH, M_ + ["control_cash_w", w_, "yearly_return_pct"]); f.num(f"cash.{w_}.worst_fall_pct", F_EH, M_ + ["control_cash_w", w_, "worst_drawdown_pct"])
nb = f.num("brake_nearby_useful", F_EH, M_ + ["fall_brake_nearby_useful"]); f.d["numbers"]["brake_nearby"] = len(EH_["main"]["fall_brake_nearby_settings"]); f.d["source"]["brake_nearby"] = {"file": F_EH, "path": M_ + ["fall_brake_nearby_settings"], "len": True}
f.num("brake_second_route_fall_pct", F_EH, M_ + ["checks", "fall_brake_second_route", "worst_drawdown_pct"])
N_ = f.d["numbers"]; bi = SOFT_.index("FALL-BRAKE"); assert EH_["main"]["useful"] == ["FALL-BRAKE"]
f.term("70", F_EH, M_ + ["control_cash_w", "0.70", "yearly_return_pct"]); f.term("30", F_EH, M_ + ["control_cash_w", "0.30", "yearly_return_pct"])
add(f.set(headline=f"Softening the rule's {abs(pf_):.1f}% fall: of {N_['softeners']} fixed ways, only a fall brake passed the pre-set tests ({sg(N_[f'soft.{bi}.yearly_pct'], 1)}% a year, worst fall {sg(N_[f'soft.{bi}.worst_fall_pct'], 1)}%), "
                   f"and narrowly: {nb} of {N_['brake_nearby']} nearby settings pass. Simply keeping 70% in the rule and 30% in cash gave {sg(N_['cash.0.70.yearly_pct'], 1)}% a year with a {sg(N_['cash.0.70.worst_fall_pct'], 1)}% worst fall.",
          verdict=NM, kind="long", caveat=f"That the fall cannot be softened: these are {N_['softeners']} fixed ways at one setting each. The deep falls are few ({N_['falls_of_20']} of 20% or more in 16 years), so this rests on one or two episodes. Cash earns nothing in these figures; rows computed on the account's daily results do not model whole shares. " + LONG_CAVEAT))
out["momentum_soften"]["softener_names"] = SOFT_

f = Finding("long_new_listings", "long-history test", long_win(F_EE, ["_meta", "windows"]), ASOF_LONG)
for k, nm in (("E0", "any"), ("E1", "new_high"), ("E2", "pullback"), ("E3", "tight_break"), ("LEADER", "leader")):
    f.num(f"{nm}.signals", F_EE, ["unseen", k, "signals"]); f.num(f"{nm}.mean_pct", F_EE, ["unseen", k, "mean_result_exit_2_5_pct"]); f.num(f"{nm}.lo", F_EE, ["unseen", k, "range90", 0]); f.num(f"{nm}.hi", F_EE, ["unseen", k, "range90", 1])
    f.num(f"{nm}.win_per_100", F_EE, ["unseen", k, "win_per_100"]); f.num(f"{nm}.up50_per_100", F_EE, ["unseen", k, "up50_per_100"])
N_ = f.d["numbers"]; assert all(EE_["unseen"][k]["verdict"] == "does not hold" for k in ("E1", "E2", "E3"))
add(f.set(headline=f"New listings: buying any of them after the first days averaged {sg(N_['any.mean_pct'])}% a signal; a new high after a rest {sg(N_['new_high.mean_pct'])}% ({N_['new_high.signals']} signals), "
                   f"a pullback turn {sg(N_['pullback.mean_pct'])}%, a tight-range break {sg(N_['tight_break.mean_pct'])}%. None clears buying any new listing by the pre-set margin.",
          verdict=NONE_, kind="long", caveat="That new listings hold nothing: these are three fixed setups on daily prices. Per signal, 60 sessions, exit 2.5 usual moves under the entry, 0.40% cost. A stock listed under 63 sessions is still invisible to the evening engines. " + LONG_CAVEAT))

f = Finding("long_tight_ranges", "long-history test", long_win(F_EG, ["_meta", "windows"]), ASOF_LONG)
for k, nm in (("G1", "setup"), ("G2", "breakout"), ("G3", "new_listing_setup"), ("G4", "new_listing_breakout")):
    f.num(f"{nm}.signals", F_EG, ["unseen", k, "signals"]); f.num(f"{nm}.mean_pct", F_EG, ["unseen", k, "mean_result_exit_2_5_pct"]); f.num(f"{nm}.lo", F_EG, ["unseen", k, "range90", 0]); f.num(f"{nm}.hi", F_EG, ["unseen", k, "range90", 1])
    f.num(f"{nm}.win_per_100", F_EG, ["unseen", k, "win_per_100"]); f.num(f"{nm}.verdict", F_EG, ["unseen", k, "verdict"])
f.num("leader.signals", F_EG, ["compare", "LEADER", "signals"]); f.num("leader.mean_pct", F_EG, ["compare", "LEADER", "mean_result_exit_2_5_pct"]); f.num("leader.lo", F_EG, ["compare", "LEADER", "range90", 0]); f.num("leader.hi", F_EG, ["compare", "LEADER", "range90", 1])
N_ = f.d["numbers"]; assert N_["new_listing_breakout.verdict"] == "too few to read" and all(N_[f"{k}.verdict"] == "does not hold" for k in ("setup", "breakout", "new_listing_setup"))
add(f.set(headline=f"Tightening ranges with drying volume: the setup averaged {sg(N_['setup.mean_pct'])}% a signal ({n(N_['setup.signals'])} signals) and its breakout {sg(N_['breakout.mean_pct'])}%, "
                   f"against {sg(N_['leader.mean_pct'])}% for a leader's first signal; {N_['setup.win_per_100']:.1f}% of setups ended in profit. Positive, and not clear of the comparison by the pre-set margin.",
          verdict=NONE_, kind="long", caveat=f"That tight ranges never lead anywhere: this is one fixed definition on daily prices. On new listings the setup averaged {sg(N_['new_listing_setup.mean_pct'])}% on {N_['new_listing_setup.signals']} signals; its breakout has {N_['new_listing_breakout.signals']} signals, too few to read. " + LONG_CAVEAT))


# ======================= short forms (one sentence, at most 110 characters; the screens' face) =======================
def NN(fid):
    return out[fid]["numbers"]


TYPE_SHORT = {"YOUNG": "Recent listings", "BOUNCE": "Beaten-down stocks", "IN_MOTION": "Stocks already moving", "NEAR_HIGH": "Strong, near their high",
              "PULLBACK": "Strong, pulling back", "QUIET": "Quiet stocks"}


def xx(v, d=2):
    return f"{v:.{d}f}x"


SHORT = {
    "zero_line": f"A trade with no edge loses after cost: {sg(NN('zero_line')['net_per_trade'])} per ₹1 risked a trade.",
    "average_stock": f"A random liquid stock lost {sg(NN('average_stock')['net_per_trade'])} per ₹1 risked a trade after cost: the bar to beat.",
    "tightness": f"The tightest stocks did worse: {sg(NN('tightness')['tight_net_per_trade'], 3)} per ₹1 risked a trade against {sg(NN('tightness')['loose_net_per_trade'], 3)} for the loosest.",
    "stalk_list": f"The stalk list's top 12 lost {sg(NN('stalk_list')['net_per_trade'])} per ₹1 risked a trade; not clearly better than a random stock.",
    "stalk_fires": f"Stalk names bought on the fire day lost {sg(NN('stalk_fires')['net_per_trade'])} per ₹1 risked a trade; better than a random stock, still a loss.",
    "rule_first_push": f"The first-push rule lost {sg(NN('rule_first_push')['net_per_trade'])} per ₹1 risked a trade; better than a random stock, still a loss.",
    "rule_quiet_buying": f"Quiet buying near the high: {sg(NN('rule_quiet_buying')['net_per_trade'])} per ₹1 risked a trade; its range crosses zero.",
    "rule_tight_above_cost": f"Tight above the average cost: {sg(NN('rule_tight_above_cost')['net_per_trade'])} per ₹1 risked a trade, worse than a random stock.",
    "rule_ignition": f"The ignition-day rule lost {sg(NN('rule_ignition')['net_per_trade'])} per ₹1 risked a trade; better than a random stock, still a loss.",
    "rule_ignition_gated": f"Gated ignition days lost {sg(NN('rule_ignition_gated')['net_per_trade'])} per ₹1 risked a trade; better than a random stock, still a loss.",
    "rule_group_push": f"The first push with its group lost {sg(NN('rule_group_push')['net_per_trade'])} per ₹1 risked a trade.",
    "leaders": f"Leaders account minus newly liquid stocks: {sg(NN('leaders')['corrected_return_pct'], 1)}% first start (was {sg(NN('leaders')['lane_return_pct'], 1)}%), {sg(NN('leaders')['corrected_without_top5_pct'], 1)}% without top 5.",
    "in_motion_20": f"Up 20% in five sessions: {sg(NN('in_motion_20')['corrected_net_per_trade'])} per ₹1 risked a trade minus newly liquid stocks; own result not clear of zero.",
    "random_picks": f"Random picks under the same rules grew the account in {p1(NN('random_picks')['grew_pct'])} of {NN('random_picks')['runs']} runs.",
    "buy_and_hold": f"Holding all {n(NN('buy_and_hold')['names'])} stocks equally made {sg(NN('buy_and_hold')['return_pct'])}% over the window.",
    "explosions_per_day": f"About {NN('explosions_per_day')['a_day']:.1f} liquid stocks a day have an explosive day (an upper circuit or a 10% close).",
    "explosion_reachable": f"A buy-stop reaches nearly every explosive day ({p1(NN('explosion_reachable')['traded_through_high_pct'])}); picking them is the hard part.",
    "sign_results_filed": f"Results filed after the close: next day explodes {xx(NN('sign_results_filed')['lift'])} as often as any stock, but {NN('sign_results_filed')['gapped_share_pct']:.0f}% gap up.",
    "sign_just_exploded": f"Up 10% or more today: next day explodes {xx(NN('sign_just_exploded')['today_lift'], 1)} as often as any stock; a lift is not a profit.",
    "sign_character": f"Three or more 10% days in 60 sessions: next-day explosions {xx(NN('sign_character')['three_plus_lift'])} as often as any stock.",
    "sign_delivery": f"Heavy delivery: next-day big moves {xx(NN('sign_delivery')['lift'])} the usual rate; its list lately lost {sg(NN('sign_delivery')['list_own_per_day_late'])} per ₹1 risked a day.",
    "sign_volume": f"Volume four times normal: next-day big moves {xx(NN('sign_volume')['lift'])} as often as any stock; a lift is not a profit.",
    "sign_group_sympathy": f"Lagging an exploding theme peer: next-day big moves only {xx(NN('sign_group_sympathy')['list_lift'])} as often as any stock.",
    "sign_compression": f"Compression lowers the odds: after a tight 3-day span, next-day big moves {xx(NN('sign_compression')['span_under_1_lift'])} as often as any stock.",
    "list_day_two": f"The day-two list made {sg(NN('list_day_two')['net_per_trade_late'])} per ₹1 risked a trade lately, {sg(NN('list_day_two')['without_top5_per_trade_late'])} without its top five stocks.",
    "list_tiers": f"None of the nine lists fixed in advance made money; four beat a random stock.",
    "buy_stop_capture": f"A buy-stop above the high buys near that day's close: the fill day returns {sg(NN('buy_stop_capture')['day_two_fill_day'], 3)} per ₹1 risked.",
    "descriptive_list": f"Likelier to move, not a measured edge; tight setups did worse than average ({sg(NN('descriptive_list')['tight_net_per_trade'], 3)} vs {sg(NN('descriptive_list')['average_net_per_trade'], 3)} per ₹1 risked).",
    "combo_owner": f"Your combination: big moves {xx(NN('combo_owner')['lift_same_vol'])} as often as equally volatile; {sg(NN('combo_owner')['net_per_trade'])} a trade, {sg(NN('combo_owner')['without_top5_per_trade'])} without five stocks.",
    "combo_big_moves": f"A history of big moves alone: big moves {xx(NN('combo_big_moves')['lift_same_vol'])} as often as equally volatile stocks, like the combination.",
    "combo_ladder": f"More factors at once raise big moves against all stocks, but stay near {xx(NN('combo_ladder')[str(out['combo_ladder']['ladder'][-1]) + '.lift_same_vol'])} against equally volatile ones.",
    "combo_stage": f"Stage 1 or early stage 2 alone: big moves {xx(NN('combo_stage')['lift_same_vol'])} as often as equally volatile stocks; almost nothing.",
    "combo_adr": f"A wide daily range alone: big moves {xx(NN('combo_adr')['lift_same_vol'])} as often as equally volatile stocks; that is volatility.",
    "combo_vcp": f"Shrinking ranges in a base: big moves {xx(NN('combo_vcp')['lift_same_vol'])} as often as equally volatile stocks; {sg(NN('combo_vcp')['net_per_trade'])} per ₹1 risked a trade.",
    "combo_insider": f"Insider buying, short window: {sg(NN('combo_insider')['net_per_trade'])} per ₹1 risked; {sg(NN('combo_insider')['without_newly_liquid_net_per_trade'])} minus newly liquid stocks, a loss if top five go too.",
    "first_entry_trap": f"New to the liquid list: already up a median {sg(NN('first_entry_trap')['crossers_prior20_median_pct'], 1)}% before, then a loss; first-entry rules over-count them.",
    "combo_foreign": f"Rising foreign holding, not fixed in advance: {sg(NN('combo_foreign')['net_per_trade'])} per ₹1 risked, {sg(NN('combo_foreign')['without_top5_per_trade'])} without five stocks.",
    "combo_account": f"As one account your combination returned {sg(NN('combo_account')['return_pct'], 1)}%, against {sg(NN('combo_account')['buy_and_hold_pct'], 1)}% for holding every stock.",
    "combo_pools": f"Of {NN('combo_pools')['pools']} factor pools fixed in advance, {NN('combo_pools')['pools_making_money']} made money; {NN('combo_pools')['pools_beating_random']} beat a random stock on a short window.",
    "combo_tonight": f"{NN('combo_tonight')['pools']} factor pools hold names tonight; none made money, so no names are listed.",
    "tonight_lists": (f"Nothing clears the bar tonight: {NN('tonight_lists')['study1_rows_passing']} of {NN('tonight_lists')['study1_rows_total']} setups pass after the newly-liquid correction "
                      f"({NN('tonight_lists')['study1_rows_passing_before']} before)."),
    "fu_contraction_10high": f"Exploratory: the contraction bought at its 10-session high averaged {sg(NN('fu_contraction_10high')['high10_net_per_trade'])} per ₹1 risked a trade; no support.",
    "fu_stop_floor": f"Exploratory, wider stop, average stock: {sg(NN('fu_stop_floor')['avg_narrow_floor_net_R'], 3)} to {sg(NN('fu_stop_floor')['avg_wide_floor_net_R'], 3)} per ₹1 risked; per trade {sg(NN('fu_stop_floor')['avg_narrow_floor_net_pct_entry'])}% to {sg(NN('fu_stop_floor')['avg_wide_floor_net_pct_entry'])}% of entry.",
    "fu_who_history": f"Exploratory: insider or foreign buying plus a big-move history: {sg(NN('fu_who_history')['who_history_net_per_trade'])} per ₹1 risked a trade; no support.",
    # the 16 Nov LAB wave
    "wave_path_order": f"Exploratory: of {NN('wave_path_order')['c3r_fallers']} big falls only {p1(NN('wave_path_order')['c3r_fallers_first_up10_pct'])} first rose 10%; most were trades that never worked.",
    "wave_pullback": f"Exploratory: big winners first dipped a median {sg(NN('wave_pullback')['close_p50'], 1)}% on closes, one in ten {sg(NN('wave_pullback')['close_p10'], 1)}%, before the peak.",
    "wave_patience": f"Exploratory: {p1(NN('wave_patience')['winners_under3_after10_pct'])} of the +20% winners were still under +3% after 10 sessions; a time stop cuts them.",
    "wave_wide_trail": f"Exploratory: a wide trail ranks in the top three in {NN('wave_wide_trail')['pools_wide_trail_top3']} of {NN('wave_wide_trail')['pools']} pools; a paper candidate, not a finding.",
    "wave_recipes": f"Exploratory: {NN('wave_recipes')['cells_q_le_010']} of {n(NN('wave_recipes')['cells_tested'])} exit recipes survive the many-tests check; none is an edge.",
    "wave_newly_liquid": f"Correction: without newly-liquid entries the big-move history improves slightly ({sgh(NN('wave_newly_liquid')['c3r_ref_with'], 3)} to {sgh(NN('wave_newly_liquid')['c3r_ref_without'], 3)} a trade).",
    "rs_like_for_like": f"Exploratory: like for like, a weaker stock in a strong group had {xx(NN('rs_like_for_like')['SN_GS.lift'])} the big moves; strong in strong {xx(NN('rs_like_for_like')['SS_GS.lift'])}.",
    "rs_placebo": f"Exploratory: the strong-group lift {NN('rs_placebo')['group.real']:.2f} sits outside {NN('rs_placebo')['shuffles']} shuffles; strong-in-strong does not.",
    "rs_persistence": f"Group strength lasts weeks: {p1(NN('rs_persistence')['after_20_still_pct'])} of top-fifth industries stay after 20 sessions, {p1(NN('rs_persistence')['after_60_still_pct'])} after 60.",
    "ts_mswing": f"Mswing: {xx(NN('ts_mswing')['same_strength.lift'])} same-strength big moves, {xx(NN('ts_mswing')['same_vol.lift'])} same-volatility; unproven in this window, not rejected.",
    "ts_mbi": f"MBI-EM: GREEN and NEUTRAL evenings overlap on all {NN('ts_mbi')['targets']} targets; unproven in this window, not rejected.",
    "ts_mbi_red": f"MBI-EM GREEN against RED: too few to test (RED on {NN('ts_mbi_red')['red_evenings']} of {NN('ts_mbi_red')['evenings']} evenings).",
    "ts_reactor": f"Reactor surge: next day {xx(NN('ts_reactor')['next.same_vol.lift'])}, over 20 sessions {xx(NN('ts_reactor')['x20.same_strength.lift'])}; unproven in this window, not rejected.",
    "loader_fix": f"Studies re-run on corrected prices: {NN('loader_fix')['tier_changes']} tier changes; largest move per ₹1 risked {sg(NN('loader_fix')['largest_old'], 3)} to {sg(NN('loader_fix')['largest_new'], 3)} a day.",
    "regime_transitions": f"After a choppy session the next was choppy {p1(NN('regime_transitions')['next.choppy.choppy.p'] * 100)} of the time ({NN('regime_transitions')['next.choppy.choppy.count']} of {NN('regime_transitions')['next.choppy.from']}).",
    "first_entry_contamination": f"Without newly-liquid entries the insider lead falls ({sgh(NN('first_entry_contamination')['study3.PI.with'], 3)} to {sgh(NN('first_entry_contamination')['study3.PI.without'], 3)} a trade).",
}
pfn = out["paper_forward"]["numbers"]
cl_all = [v for k, v in pfn.items() if k.endswith(".closed") or k.endswith(".closed_picked")]
SHORT["paper_forward"] = ("Forward paper, no real money: no lane has a closed trade yet; leader lanes need 60, older rules 30." if not any(cl_all)
                          else "Forward paper, no real money: lanes are filling toward their counts; none is read yet.")
for t in TYPE_SHORT:
    for st in ("rising", "choppy", "falling"):
        k = f"type_{t}_{st}"
        w5t = NN(k).get("without_top5_per_trade")
        SHORT[k] = (f"{TYPE_SHORT[t]}, {st} market: {sg(NN(k)['net_per_trade'])} per ₹1 risked a trade, {sg(w5t)} without five stocks." if w5t is not None and NN(k)['net_per_trade'] > 0
                    else f"{TYPE_SHORT[t]}, {st} market: {sg(NN(k)['net_per_trade'])} per ₹1 risked a trade; {sg(NN(k)['excess_per_day'])} a day vs a random stock.")
SHORT.update({
    "long_accounts": f"Unseen prices: none of {NN('long_accounts')['accounts']} evening-rule accounts held; leaders beat holding in {NN('long_accounts')['leader_beats_holding']} of {NN('long_accounts')['windows']}.",
    "long_dip_bounce": f"Dip-and-bounce: positive in {NN('long_dip_bounce')['windows_positive']} of {NN('long_dip_bounce')['windows']} unseen windows, ahead of holding in {NN('long_dip_bounce')['beats_holding']}.",
    "momentum_15y": f"Strongest 15, monthly: {sg(NN('momentum_15y')['yearly_return_pct'], 1)}% a year against {sg(NN('momentum_15y')['all_yearly_pct'], 1)}%; fell {abs(NN('momentum_15y')['worst_fall_pct']):.1f}% once.",
    "momentum_soften": f"Softening the fall: {NN('momentum_soften')['brake_nearby_useful']} of {NN('momentum_soften')['brake_nearby']} brake settings pass; not shown to beat part in cash.",
    "long_new_listings": f"New listings: no setup clears buying any new listing ({sg(NN('long_new_listings')['any.mean_pct'])}% a signal).",
    "long_tight_ranges": f"Tight ranges, drying volume: {sg(NN('long_tight_ranges')['setup.mean_pct'])}% a signal against {sg(NN('long_tight_ranges')['leader.mean_pct'])}% for any leader.",
})
missing = [k for k in out if k not in SHORT]
assert not missing, missing
for k, v in SHORT.items():
    assert len(v) <= 110, (k, len(v), v)
    out[k]["short"] = v
out["tightness"]["note"] = f"Coiling describes the chart, not a sign a move is near: tight stocks lost {sg(NN('tightness')['tight_net_per_trade'], 3)} per ₹1 risked a trade."
assert len(out["tightness"]["note"]) <= 110
NEW_WAVE = ["wave_path_order", "wave_pullback", "wave_patience", "wave_wide_trail", "wave_recipes", "wave_newly_liquid", "rs_like_for_like", "rs_placebo", "rs_persistence",
            "ts_mswing", "ts_mbi", "ts_mbi_red", "ts_reactor", "loader_fix", "regime_transitions", "first_entry_contamination"]
for k in ("in_motion_20", "leaders", "tonight_lists"):   # 16 Nov correction: no present-tense claim that a setup made money
    assert "made money" not in (out[k]["short"] + out[k]["headline"]).replace("no list made money", ""), k
for k in NEW_WAVE + ["first_entry_trap"]:
    assert "made money" not in (out[k]["short"] + out[k]["headline"]).replace("not shown to make money", ""), k   # nothing stronger than exploratory
    assert out[k]["verdict"] == NM, k


# ======================= statistics stamps (STAT_BH_FDR_Q, STAT_NEFF_INSUFFICIENT_N) =======================
# On every LAB row that shows a result: the study's own many-tests q where its file carries one (threshold 0.10), else "not corrected"
# (never invented); and the effective sample N_eff = N(1-rho)/(1+rho), rho the lag-1 autocorrelation of the per-evening series. No study
# file here stores a per-evening series (checked 16 Nov 2026: ride_the_wave, rs_group_strength, tool_signals and their audits, asym_map,
# combo_factors, explosion_signs, followup_tests, stock_axes keep means, ranges and counts only), so every stamp carries the raw count with
# its unit and n_eff null; n_eff() below is the formula. "Too few to judge": N_eff, or the raw count where N_eff cannot be computed, under 30.
# 16 Nov 2026: tools/research/build_series_sidecars.py re-derives rows of studies 1 and 2 through their own code and stores each row's
# per-evening series BESIDE the audited files (design/data/series/<study>_series.json, the audited files untouched), with a check that the
# series reproduces the audited headline. A stamp whose row has a sidecar series gets n_eff = n_eff(series) over its evenings, provided the
# sidecar names today's audited file (md5); the rest keep the raw count and NEFF_NOTE.
Q_LINE, NEFF_MIN = 0.10, 30
NEFF_NOTE = "not computable from the stored result: the study file keeps no per-evening series"
SERIES_DIR = "design/data/series"
SERIES = {}
for p_ in sorted((ROOT / SERIES_DIR).glob("*_series.json")):
    d_ = json.loads(p_.read_text(encoding="utf-8")); m_ = d_["_meta"]
    if md5(m_["audited_file"]) != m_["audited_md5"]:
        continue                                                     # stale: the audited result changed after the sidecar was built
    cal_ = {d: i for i, d in enumerate(m_["calendar"])}                  # the study's evenings, in order (gaps between pairs are not bridged)
    for k_, e_ in d_["stamps"].items():
        SERIES[k_] = {"file": f"{SERIES_DIR}/{p_.name}", "path": ["stamps", k_, "series"], "values": [s_["value"] for s_ in e_["series"]],
                      "pos": [cal_[s_["date"]] for s_ in e_["series"]], "stored_n_eff": e_["n_eff"], "rho": e_["rho_lag1"]}


def n_eff(series, pos=None):
    """N(1-rho)/(1+rho), rho = lag-1 autocorrelation of the per-evening series, clamped to [0, 1] (a negative rho never inflates the count:
    N_eff <= N). pos = each value's evening index in the study's own calendar of evenings: only NEIGHBOURING evenings (pos differs by 1) are
    paired, and their sum is scaled by (N-1)/pairs, so a value is never paired across a gap (an evening with no trade in the row, or the
    next market-state episode of a type x state cell). Without pos the series is taken as contiguous (every consecutive pair counts)."""
    x = [float(v) for v in series]
    m_ = sum(x) / len(x)
    d_ = sum((v - m_) ** 2 for v in x)
    pairs = [i for i in range(len(x) - 1) if pos is None or pos[i + 1] - pos[i] == 1]
    rho = 0.0 if d_ == 0 or not pairs else min(1.0, max(0.0, sum((x[i] - m_) * (x[i + 1] - m_) for i in pairs) / d_ * (len(x) - 1) / len(pairs)))
    return len(x) * (1 - rho) / (1 + rho)


def xnum(fid, key, f_, path):
    F_ = out[fid]
    F_["numbers"][key] = resolve(DOCS[f_], path)
    F_["source"][key] = {"file": f_, "path": path}
    return key


def stamp(fid, sk, n=None, unit="trades", q=None, q_note=None):
    """q / n: a key already in the finding's numbers, or (file, path) read into numbers as stat.<sk>.q / .n"""
    if isinstance(q, tuple):
        q = xnum(fid, f"stat.{sk}.q", *q)
    if isinstance(n, tuple):
        n = xnum(fid, f"stat.{sk}.n", *n)
    nv = out[fid]["numbers"][n] if n else None
    assert q is None or isinstance(out[fid]["numbers"][q], (int, float)), (fid, sk, q)
    rec = {"q": q, "q_line": Q_LINE, "q_note": q_note or ("" if q else "not corrected: the study has no many-tests correction for this row"),
           "n": n, "unit": unit, "n_eff": None, "n_eff_note": NEFF_NOTE,
           "too_few": bool(nv is not None and nv < NEFF_MIN), "too_few_basis": "raw count (N_eff not computable)"}
    se = SERIES.get(f"{fid}.{sk}")
    if se:      # the real figure, ADDED beside the unchanged raw-count fields (the screens' pill contract reads n_eff / too_few as before)
        ne = n_eff(se["values"], se["pos"])
        assert abs(ne - se["stored_n_eff"]) < 1e-3, (fid, sk, ne, se["stored_n_eff"])    # the sidecar's own figure, recomputed here
        rec["effective"] = {"n_eff": round(ne, 1), "rho": se["rho"], "n_evenings": len(se["values"]), "too_few": bool(ne < NEFF_MIN),
                            "series": {"file": se["file"], "path": se["path"]},
                            "note": (f"effective sample {ne:.0f} of {len(se['values'])} evenings (evenings that move together counted once), "
                                     f"from the per-evening series in {se['file']}")}
    out[fid].setdefault("stats", {})[sk] = rec


ROWQ = lambda rid: (F_MAP, row(rid) + ["q"])                                                        # noqa: E731
stamp("zero_line", "main", n="trades", unit="made-up trades")
stamp("average_stock", "main", n="trades")
stamp("random_picks", "main", n="runs", unit="random runs")
stamp("tightness", "tight", n="tight_trades", q=ROWQ(TIGHT))
stamp("tightness", "loose", n="loose_trades", q=ROWQ(LOOSE))
for fid, rid, _nm, _tm in RULES:
    stamp(fid, "main", n="trades", q=ROWQ(rid))
for typ in TYPE_WORD:
    for st in ("rising", "choppy", "falling"):
        stamp(f"type_{typ}_{st}", "main", n="trades", q=ROWQ(f"B|{typ}|{st}|LOW3"))
stamp("in_motion_20", "main", n="trades", q=ROWQ(ER))
stamp("in_motion_20", "robust", n="trades", q_note="not corrected: a robustness check of the row, outside the many-tests family")
# the 16 Nov correction: the row without newly-liquid stocks (its q is the study's own, from the check's re-run of the family), and the
# definition checks (newly liquid = first 10 / 40 liquid evenings; the independent audit's own code)
stamp("in_motion_20", "corrected", n="corrected_trades", q="corrected_q")
stamp("in_motion_20", "k10", n="k10.trades", q_note="not corrected: a definition check of the row, outside the many-tests family")
stamp("in_motion_20", "k40", n="k40.trades", q_note="not corrected: a definition check of the row, outside the many-tests family")
stamp("leaders", "main", n=(F_MAP, row(RS95) + ["n"]), q=ROWQ(RS95))
SIGN_N = {("sign_just_exploded", "today_lift"): binp("ret_today", "10+"), ("sign_just_exploded", "two_to_five_lift"): binp("since10_split", "2-5 sessions ago"),
          ("sign_character", "three_plus_lift"): binp("n10_60", "3+"), ("sign_character", "none_in_a_year_lift"): binp("since10_split", "none"),
          ("sign_delivery", "lift"): binp("deliv_z", "2+"), ("sign_delivery", "pocket_lift"): binp("pocket", "yes"), ("sign_volume", "lift"): binp("vol_x", "4+"),
          ("sign_group_sympathy", "one_peer_lift"): binp("theme_expl_other", "1"), ("sign_group_sympathy", "two_peers_lift"): binp("theme_expl_other", "2+"),
          ("sign_results_filed", "lift"): ["results_sign", "results_v1"], ("sign_results_filed", "lift_buyable"): ["results_sign", "results_v1"]}
for (fid, lk), p_ in SIGN_N.items():
    stamp(fid, lk, n=(F_EXP, p_ + ["n"]), unit="stock-days")
for lk in ("narrowest7", "inside_day", "span_under_1", "volume3_under_half", "volume_under_half"):
    stamp("sign_compression", f"{lk}_lift", n=f"{lk}_days", unit="stock-days")
for k in LIST_WORD:
    stamp("list_tiers", k, n=(F_EXP, ["verdict", k, "late_fills_full_horizon"]), q=(F_EXP, ["verdict", k, "q_late"]))
for fid, key in (("combo_owner", "OWNER_COMBO"), ("combo_big_moves", "C3R"), ("combo_stage", "STAGE12"), ("combo_adr", "ADR4"), ("combo_vcp", "VCP2"), ("combo_insider", "PI")):
    stamp(fid, "main", n="fills" if "fills" in out[fid]["numbers"] else None, q=(F_CF, ["tiers", key, "q_matched"]))
stamp("combo_vcp", "tight", n=(F_CF, bs("TIGHT3") + ["trades"]), q=(F_CF, ["tiers", "TIGHT3", "q_matched"]))
for k in out["combo_ladder"]["ladder"]:
    stamp("combo_ladder", str(k), n=f"{k}.n", unit="first entries")
stamp("fu_contraction_10high", "high10", n="high10_fills")
stamp("fu_contraction_10high", "block", n="high10_block_stop_fills")
stamp("fu_stop_floor", "narrow", n=(F_FU, ["A2", "rows", "SPAN_0_0.8", "variants", "F05", "net_R_per_day", "days"]), unit="evenings")
stamp("fu_stop_floor", "wide", n=(F_FU, ["A2", "rows", "SPAN_0_0.8", "variants", "P35", "net_R_per_day", "days"]), unit="evenings")
stamp("fu_who_history", "main", n="who_history_fills")
# the new cards
stamp("wave_path_order", "fallers", n="c3r_fallers", unit="falls", q_note="not corrected: a description, not a test")
stamp("wave_path_order", "winners", n="c3r_winners", unit="winners", q_note="not corrected: a description, not a test")
stamp("wave_wide_trail", "main", q_note="not corrected: a ranking inside the sample, not a test")
stamp("wave_pullback", "main", n="big_winners", unit="big winners", q_note="not corrected: a description, not a test")
stamp("wave_patience", "main", n="winners", unit="winners", q_note="not corrected: a description, not a test")
for p_ in G2_["ranking"]:
    for tag in ("top", "ref"):
        stamp("wave_recipes", f"{p_}.{tag}", n=f"{p_}.{tag}_fills", q=f"{p_}.{tag}_q")
stamp("wave_newly_liquid", "ref_with", n="c3r_ref_with_fills"); stamp("wave_newly_liquid", "ref_without", n="c3r_ref_without_fills")
stamp("wave_newly_liquid", "wide_with", n="c3r_wide_with_fills"); stamp("wave_newly_liquid", "wide_without", n="c3r_wide_without_fills")
for c_ in ("SS_GS", "SS_GN", "SN_GS", "SN_GN"):
    stamp("rs_like_for_like", c_, n=f"{c_}.rows", unit="stock-evenings", q_note="not corrected: this read was added after registration (the registered first-entry cell carries its own q)")
stamp("rs_placebo", "main", n="member_rows", unit="stock-evenings", q_note="not corrected: the shuffle band is the test")
stamp("rs_persistence", "after_20", n="after_20_evenings", unit="industry-evenings", q_note="not corrected: a description, not a test")
stamp("rs_persistence", "after_60", n="after_60_evenings", unit="industry-evenings", q_note="not corrected: a description, not a test")
stamp("ts_mswing", "same_strength", n="same_strength.n", unit="stock-evenings", q_note="not corrected: the audit's every-evening read is outside the many-tests family")
stamp("ts_mswing", "same_vol", n="same_vol.n", unit="stock-evenings", q_note="not corrected: the audit's every-evening read is outside the many-tests family")
stamp("ts_mbi", "green", n="green.evenings", unit="evenings", q_note="not corrected: GREEN against NEUTRAL is outside the many-tests family")
stamp("ts_mbi", "neutral", n="neutral.evenings", unit="evenings", q_note="not corrected: GREEN against NEUTRAL is outside the many-tests family")
stamp("ts_mbi_red", "main", n="red_evenings", unit="evenings", q="q")
stamp("ts_reactor", "next.same_vol", n="next.same_vol.n", unit="surges", q="next.same_vol.q")
stamp("ts_reactor", "next.same_strength", n="next.same_strength.n", unit="surges", q_note="not corrected: not in the study's many-tests family")
stamp("ts_reactor", "x20.same_strength", n="x20.same_strength.n", unit="surges", q="x20.same_strength.q")
stamp("ts_reactor", "x20.same_vol", n="x20.same_vol.n", unit="surges", q_note="not corrected: not in the study's many-tests family")
for a_ in ST3:
    stamp("regime_transitions", f"next.{a_}", n=f"next.{a_}.from", unit="sessions", q_note="not corrected: a count, not a test")
    stamp("regime_transitions", f"ahead5.{a_}", n=f"ahead5.{a_}.from", unit="sessions", q_note="not corrected: a count, not a test")
stamp("first_entry_trap", "crossers", n="crossers_stocks", unit="stocks", q_note="not corrected: descriptive, measured after the study")
stamp("first_entry_trap", "first20", n="first20_rows", unit="stock-evenings", q_note="not corrected: descriptive, measured after the study")
stamp("first_entry_trap", "seasoned", n="seasoned_rows", unit="stock-evenings", q_note="not corrected: descriptive, measured after the study")
LQ_ = "not corrected: one registered reading a study, no many-tests family"
stamp("momentum_15y", "main", n="positions", unit="positions", q_note=LQ_)
for nm_ in ("any", "new_high", "pullback", "tight_break"): stamp("long_new_listings", nm_, n=f"{nm_}.signals", unit="signals", q_note=LQ_)
for nm_ in ("setup", "breakout", "new_listing_setup", "new_listing_breakout"): stamp("long_tight_ranges", nm_, n=f"{nm_}.signals", unit="signals", q_note=LQ_)
for s_, _r, _fk in CROWS:
    k_ = s_.replace("|", ".")
    stamp("first_entry_contamination", f"{k_}.with", n=f"{k_}.with_fills", q_note="not corrected: descriptive, measured after the study")
    stamp("first_entry_contamination", f"{k_}.without", n=f"{k_}.without_fills", q_note="not corrected: descriptive, measured after the study")

# ======================= meta =======================
EV = E["verdict"]
meta = {
    "combo_tiers_cannot_judge": {k: v["tier"] for k, v in DOCS[F_CP]["pools"].items() if v["tier"].startswith("cannot")},
    "cost_pct": LGA["_meta"]["cost_pct"],
    "built_by": "web/tools/build_findings.py",
    "price_loader": "panel_fixed",
    "price_loader_note": ("Tonight's lists now come from the corrected price loader (web/tools/panel_fixed.py, a split next to a day a stock did not trade is "
                          "adjusted through that day); the study numbers here are still the audited old-loader ones, which the corrected loader moves by little and "
                          "changes no verdict (design/LOADER_FIX_2026-11-15.md)."),
    "sentence": SENTENCE,
    "verdicts": [SHOWN, BEATS, NONE_],
    "verdict_rule": {"EDGE / MAKES MONEY": SHOWN, "LEAD / BEATS RANDOM ONLY / sign lift above 1": BEATS, "NONE / NOTHING / sign lift at or under 1": NONE_, "description only": NM},
    "windows": {k: v["text"] for k, v in WIN.items()},
    "sessions": ASOF,
    "files": {fn: {"md5": md5(fn)} for fn in FILES},
    "tonight_state": {"value": sorted({r["market"] for r in LGA["rows"] if r.get("signal_date") == LGA["_meta"]["session"]}),
                      "source": {"file": F_LGA, "path": ["rows", "*", "market"], "rule": "rows whose signal_date equals _meta.session"},
                      "session": LGA["_meta"]["session"],
                      "measure": "the study's own market measure: the share of liquid stocks above their 50-day average (60 in 100 or more rising, 40 or fewer falling)"},
    "lab_title_numbers": {"rows_total": A["_meta"]["rows_total"], "rows_edge": DOCS[F_S12]["study1"]["tiers_without"]["EDGE"], "rows_edge_before_correction": A["_meta"]["tiers"]["EDGE"],
                          "lists_making_money": len(money), "lists": len(tiers)},
    "tier_corrections": {"file": F_TC, "applied": [{"finding": "in_motion_20", "row": c_["row"], "from": c_["original_tier"], "to": c_["corrected_tier"], "date": c_["date"],
                                                     "audit_commit": c_["audit_commit"]} for c_ in DOCS[F_TC]["corrections"]]},
}
# LAB card g: the signs on one chart (label = the study's definition in plain words; values are read from the findings named)
meta["sign_chart"] = [
    {"label": "up 10% or more today", "finding": "sign_just_exploded", "lift": "today_lift", "share": "today_share_pct"},
    {"label": "results filed after the close", "finding": "sign_results_filed", "lift": "lift", "share": "share_pct"},
    {"label": "results filed, days that could still be bought", "finding": "sign_results_filed", "lift": "lift_buyable", "share": "share_pct"},
    {"label": "last 10% day 2 to 5 sessions ago", "finding": "sign_just_exploded", "lift": "two_to_five_lift", "share": "two_to_five_share_pct"},
    {"label": "three or more 10% days in 60 sessions", "finding": "sign_character", "lift": "three_plus_lift", "share": "three_plus_share_pct"},
    {"label": "volume four times its normal or more", "finding": "sign_volume", "lift": "lift", "share": "share_pct"},
    {"label": "delivery far above its own normal", "finding": "sign_delivery", "lift": "lift", "share": "share_pct"},
    {"label": "two or more theme peers exploded", "finding": "sign_group_sympathy", "lift": "two_peers_lift", "share": "two_peers_share_pct"},
    {"label": "a pocket pivot today", "finding": "sign_delivery", "lift": "pocket_lift", "share": "pocket_share_pct"},
    {"label": "one theme peer exploded", "finding": "sign_group_sympathy", "lift": "one_peer_lift", "share": "one_peer_share_pct"},
    {"label": "narrowest range of 7 sessions", "finding": "sign_compression", "lift": "narrowest7_lift", "days": "narrowest7_days", "compression": True},
    {"label": "an inside day", "finding": "sign_compression", "lift": "inside_day_lift", "days": "inside_day_days", "compression": True},
    {"label": "3-day span under one normal day", "finding": "sign_compression", "lift": "span_under_1_lift", "days": "span_under_1_days", "compression": True},
    {"label": "last 3 sessions' volume under half its normal", "finding": "sign_compression", "lift": "volume3_under_half_lift", "days": "volume3_under_half_days", "compression": True},
    {"label": "today's volume under half its normal", "finding": "sign_compression", "lift": "volume_under_half_lift", "days": "volume_under_half_days", "compression": True},
    {"label": "no 10% day in a year", "finding": "sign_character", "lift": "none_in_a_year_lift", "share": "none_in_a_year_share_pct", "compression": True},
]
for r_ in meta["sign_chart"]:
    assert r_["lift"] in out[r_["finding"]]["numbers"] and (r_.get("share") or r_.get("days")) in out[r_["finding"]]["numbers"], r_
out["explosions_per_day"]["numbers"]  # stock_days for the share of a compression row: explosions_per_day.numbers.stock_days
ts_ = meta["tonight_state"]["value"]
meta["tonight_state"]["value"] = ts_[0] if len(ts_) == 1 else None
ttl_edge = DOCS[F_S12]["study1"]["tiers_without"]["EDGE"]; ttl_edge0 = A["_meta"]["tiers"]["EDGE"]   # after / before the 16 Nov correction
# the studies behind LAB (16 Nov 2026): one entry per study result file; the loader re-run and the newly-liquid audit are checks, not studies
STUDIES = [("asymmetry map", F_MAP), ("upper-circuit signs", F_EXP), ("combined factors", F_CF), ("follow-up tests", F_FU), ("ride the wave", F_RW),
           ("stock and group strength", F_RG), ("the tool's own signals", F_TS)]
meta["studies"] = [{"name": a_, "file": b_} for a_, b_ in STUDIES]
nst = len(STUDIES)
# "no ... held up": no factor pool made money, no exit recipe survived the many-tests check, no tool-signal money cell has q 0.10 or under
tool_money_pass = sum(1 for k_, v_ in TSD["fdr"].items() if v_["q_le_0.10"] and ("net_R" in k_ or "net_pct" in k_))
assert out["combo_pools"]["numbers"]["pools_making_money"] == 0 and out["wave_recipes"]["numbers"]["cells_q_le_010"] == 0 and tool_money_pass == 0
meta["lab_title"] = (f"{WORDS[nst].capitalize()} studies, no edge established: {ttl_edge} of {A['_meta']['rows_total']:,} setups pass after the 16 Nov correction "
                     f"({ttl_edge0} before); no factor pool, exit recipe or tool signal held up")
PLANES = [(LG, "closed"), (LGA, "closed"), (DOCS[F_PW], "closed"), (DOCS[F_PV], "closed")]
n_lanes = sum(len(d_["summary"]) for d_, _ in PLANES)
n_closed = sum(int(r_.get(k_) or 0) for d_, k_ in PLANES for r_ in d_["summary"])
meta["lab_numbers"] = {"studies": nst, "paper_lanes": n_lanes, "paper_closed": n_closed}
meta["lab_sub"] = (f"On forward paper: {n_lanes} lanes are recording, {'none has closed a trade yet' if not n_closed else f'{n_closed} trades closed, none read yet'}; "
                   f"history ranks ideas, forward paper judges them, and the newer studies are exploratory")
n_stamps = sum(len(f_.get("stats") or {}) for f_ in out.values()); n_neff = sum(1 for f_ in out.values() for s_ in (f_.get("stats") or {}).values() if s_.get("effective"))
meta["stat_rule"] = {"q_line": Q_LINE, "n_eff_min": NEFF_MIN, "n_eff_formula": "N(1-rho)/(1+rho), rho = lag-1 autocorrelation of the per-evening series",
                     "n_eff_pairs": ("rho pairs only neighbouring evenings of the study's calendar (sidecar _meta.calendar), scaled by (N-1)/pairs, and is clamped "
                                     "to [0, 1], so N_eff never exceeds N and no value is paired across a gap (a type x state cell's next market-state episode)"),
                     "n_eff_note": NEFF_NOTE,
                     "explainer": ("q: the chance a result is luck once the many cells a study tested are allowed for; 0.10 or under passes, 'not corrected' means the study made no such "
                                   "allowance for that row. The effective sample (the count once evenings that move together are allowed for) is computed for "
                                   f"{n_neff} of {n_stamps} rows, from per-evening series stored beside studies 1 and 2; the other rows show a raw count, marked as such. "
                                   "Under 30 (effective, or raw where no effective sample exists): not enough to judge."),
                     "effective_explainer": ("The effective sample (the count once evenings that move together are allowed for) is computed for "
                                             f"{n_neff} of {n_stamps} rows (studies 1 and 2) from per-evening series stored beside the study files; it is in each stamp's "
                                             "'effective' field. Under 30 effective evenings: not enough to judge."),
                     "n_eff_rows": n_neff, "rows": n_stamps, "series_files": {f_: {"md5": md5(f_)} for f_ in sorted({v_["file"] for v_ in SERIES.values()})}}

OUT.write_text(json.dumps({"_meta": meta, "findings": out}, indent=1, ensure_ascii=False) + "\n")
print(f"wrote {OUT.relative_to(ROOT)}: {len(out)} findings")
