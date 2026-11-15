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
FILES = [F_MAP, F_PORT, F_EXP, F_BOARD, F_WATCH, F_LGA, F_LG, F_CF, F_CP, F_FU, F_X, F_RG]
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
add(f.set(headline=f"Leaders (strength rank 95 or more) beat a random stock by {sg(ex)} a day but on their own made about nothing ({sg(own)} a day); as one account they made "
                   f"{sg(full, 1)}% at their best start (median of ten starts {sg(smed, 1)}%) against {sg(bh, 1)}% for holding every stock, but {sg(w3, 1)}% without the top 3 stocks, "
                   f"{sg(w5, 1)}% without the top 5 and {sg(w10, 1)}% without the top 10.",
          verdict=TIER_VERDICT[tier], kind="study1",
          caveat="One simulated path through one window of history; the lead over holding the market rests on a few stocks; the best of ten start dates is the headline figure."))

ER = "D|IN_MOTION|ret5_pct|20..999|LOW3"
f = Finding("in_motion_20", "asymmetry map", WIN["map"], ASOF["map"])
tier = f.num("tier", F_MAP, row(ER) + ["tier"])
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
add(f.set(headline=f"A stock already moving that rose 20% or more in five sessions averaged {sg(pt)} per ₹1 risked a trade over {n(tr)} trades in {n(stk)} stocks, "
                   f"but five stocks carry {p1(sh * 100)} of its gain: without them {sg(w5)} a trade; with a stop one normal day wide, about nothing ({sg(ad)} a day).",
          verdict=TIER_VERDICT[tier], kind="study1",
          caveat="Rests on five stocks in one window of history; inside any one market state its result is not clear of zero; with a different stop the same signals make about nothing."))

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
add(f.set(headline=f"Nothing clears the bar tonight: {"no" if not BD['edge'] else n(len(BD['edge']))} names sit under the one setup that made money in the replay (a gain resting on five stocks), {n(nl)} sit under setups "
                   f"that only beat a random stock (counted, not listed), and the explosion watch lists no names because no list made money.",
          verdict=NM, kind="tonight", names=LIST_WORD))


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
    "leaders": f"Leaders as one account: {sg(NN('leaders')['lane_return_pct'], 1)}% at the best of ten starts, {sg(NN('leaders')['without_top5_pct'], 1)}% without the top 5 stocks; holding all {sg(NN('leaders')['buy_and_hold_pct'], 1)}%.",
    "in_motion_20": f"Stocks up 20% or more in five sessions: {sg(NN('in_motion_20')['net_per_trade'])} per ₹1 risked a trade, but five stocks carry it ({sg(NN('in_motion_20')['without_top5_per_trade'])} without).",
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
    "tonight_lists": (f"Nothing clears the bar tonight: no names under the one setup that made money (it rests on five stocks)." if not NN('tonight_lists')['board_edge_names']
                      else f"{NN('tonight_lists')['board_edge_names']} names under the one setup that made money; it rests on five stocks."),
    "fu_contraction_10high": f"Exploratory: the contraction bought at its 10-session high averaged {sg(NN('fu_contraction_10high')['high10_net_per_trade'])} per ₹1 risked a trade; no support.",
    "fu_stop_floor": f"Exploratory, wider stop, average stock: {sg(NN('fu_stop_floor')['avg_narrow_floor_net_R'], 3)} to {sg(NN('fu_stop_floor')['avg_wide_floor_net_R'], 3)} per ₹1 risked; per trade {sg(NN('fu_stop_floor')['avg_narrow_floor_net_pct_entry'])}% to {sg(NN('fu_stop_floor')['avg_wide_floor_net_pct_entry'])}% of entry.",
    "fu_who_history": f"Exploratory: insider or foreign buying plus a big-move history: {sg(NN('fu_who_history')['who_history_net_per_trade'])} per ₹1 risked a trade; no support.",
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
missing = [k for k in out if k not in SHORT]
assert not missing, missing
for k, v in SHORT.items():
    assert len(v) <= 110, (k, len(v), v)
    out[k]["short"] = v
out["tightness"]["note"] = f"Coiling describes the chart, not a sign a move is near: tight stocks lost {sg(NN('tightness')['tight_net_per_trade'], 3)} per ₹1 risked a trade."
assert len(out["tightness"]["note"]) <= 110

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
    "lab_title_numbers": {"rows_total": A["_meta"]["rows_total"], "rows_edge": A["_meta"]["tiers"]["EDGE"], "lists_making_money": len(money), "lists": len(tiers)},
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
ttl_edge = A["_meta"]["tiers"]["EDGE"]
meta["lab_title"] = (f"Three replays: {ttl_edge} of {A['_meta']['rows_total']:,} measured setups made money, resting on five stocks; {len(money)} of {len(tiers)} lists and "
                     f"{out['combo_pools']['numbers']['pools_making_money']} of {out['combo_pools']['numbers']['pools']} factor pools fixed in advance made money; "
                     f"{out['combo_pools']['numbers']['pools_beating_random']} pool beats a random stock, on a short window")

OUT.write_text(json.dumps({"_meta": meta, "findings": out}, indent=1, ensure_ascii=False) + "\n")
print(f"wrote {OUT.relative_to(ROOT)}: {len(out)} findings")
