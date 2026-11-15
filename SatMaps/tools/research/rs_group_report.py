#!/usr/bin/env python3
"""Report for the stock-strength / group-strength study (16 Nov 2026), generated from JSON only:
design/data/rs_group_strength.json (this study), design/data/rs_group_audit_extra.json (the independent audit's descriptive numbers
on stocks newly crossing the liquidity line and on the earlier studies; written by tools/research/rs_group_audit.py) and, for what the
earlier studies found, design/data/asym_map.json, design/data/asym_portfolio.json and design/data/explosion_signs.json.
Writes design/RS_GROUP_STRENGTH_2026-11-16.md. Usage, from SatMaps/: python3 tools/research/rs_group_report.py"""
import json, re
from pathlib import Path
ROOT = Path(__file__).resolve().parents[2]; D = ROOT / "design" / "data"
J = json.loads((D / "rs_group_strength.json").read_text(encoding="utf-8"))
AX = json.loads((D / "rs_group_audit_extra.json").read_text(encoding="utf-8"))
AM = json.loads((D / "asym_map.json").read_text(encoding="utf-8"))
AP = json.loads((D / "asym_portfolio.json").read_text(encoding="utf-8"))
ES = json.loads((D / "explosion_signs.json").read_text(encoding="utf-8"))
OUT = ROOT / "design" / "RS_GROUP_STRENGTH_2026-11-16.md"
M, CE, PL, AC, DS, CV = J["_meta"], J["cells"], J["placebo"], J["account"], J["description"], J["coverage"]


def f(x, d=2, sign=False):
    if x is None: return "n/a"
    s = f"{x:+,.{d}f}" if sign else f"{x:,.{d}f}"
    return s


def rng(b, d=2, sign=True):
    if not b: return "n/a"
    return f"{f(b['mean'], d, sign)} ({f(b['lo'], d, sign)} to {f(b['hi'], d, sign)})"


def lr(b):
    if not b or b.get("lift") is None: return "n/a"
    return f"{b['lift']:.2f}x" + (f" ({b['lo']:.2f} to {b['hi']:.2f})" if b.get("lo") is not None else "")


def lx(b): return "n/a" if not b or b.get("lift") is None else f"{b['lift']:.2f}x"


# ---------------------------------------------------------------- earlier studies (cited from their JSON)
rs95 = next(r for r in AM["rows"] if r["id"] == "D|ALL|rs63|95..101|LOW3")
L95 = AP["lanes"]["LEADER_95"]; L95r = L95["by_risk"]["1.0%"]
th_up = {b["bin"]: b for b in ES["signs"]["theme_up5_other"]["bins"]}; th_x = {b["bin"]: b for b in ES["signs"]["theme_expl_other"]["bins"]}
s3_late = ES["stacks"]["S3"]["late"]["lift"]["lift"]

H = lambda c: CE[f"industry|{c}"]
x20 = lambda c: c["rates"].get("x20") or {}
fa = lambda c: c["rates"].get("fall20") or {}
ref = lambda c: c["traded"]["REF"]; wide = lambda c: c["traded"]["WIDE"]
cands = M["candidates_for_forward_paper"]
ss_gs, ss_gn, sn_gs, sn_gn, gs = H("SS_GS"), H("SS_GN"), H("SN_GS"), H("SN_GN"), H("GROUP_STRONG")
plg = PL["GROUP_STRONG_x20_lift_vs_STR"]; plr = PL["GROUP_STRONG_REF_excess_vs_STR_per_trade"]
inside = [k for k, v in PL.items() if isinstance(v, dict) and v.get("inside_middle_90")]
outside = [k for k, v in PL.items() if isinstance(v, dict) and not v.get("inside_middle_90")]
PLW = {"GROUP_STRONG_x20_lift_vs_STR": "strong group: big-move odds against same-strength stocks",
       "SS_GS_x20_lift_vs_STR": "strong stock in strong group: big-move odds against same-strength stocks",
       "GROUP_STRONG_REF_excess_vs_STR_per_trade": "strong group: reference trade, R beyond same-strength stocks",
       "GROUP_STRONG_WIDE_excess_vs_STR_per_trade": "strong group: wide-trail trade, R beyond same-strength stocks"}
PLS = {"GROUP_STRONG_x20_lift_vs_STR": "strong-group big-move odds", "SS_GS_x20_lift_vs_STR": "strong stock in strong group",
       "GROUP_STRONG_REF_excess_vs_STR_per_trade": "the reference-trade gain", "GROUP_STRONG_WIDE_excess_vs_STR_per_trade": "the wide-trail gain"}
ind = CV["levels"]["industry"]
GC_WORDS = {v["cell"]: v["words"] for v in CE.values() if v["level"] in ("industry", "none")}
DG = J["diagnostic_after_registration"]; AMR = DG["all_member_rows"]; SEA = DG["first_entries_by_seasoning"]; ARS = DG["all_rows_by_seasoning"]
aml = lambda c: (AMR[c]["x20_lift_vs_STR"] or {})

L = []
w = L.append
w("# Stock strength and group strength: does a strong group add anything? (16 Nov 2026)")
w("")
w(f"**Status: {M['status']}.** Registered before the run (`design/RS_GROUP_STRENGTH_PREREG_2026-11-16.md`). "
  f"Signal evenings {M['signal_evenings']}; {M['universe_rows']:,} liquid stock-evenings. Numbers: `design/data/rs_group_strength.json` and the earlier studies' JSON.")
w("")
w("## The direct answer")
w("")
w(f"**Did the studies consider a stock's own strength (RS)? Yes.** Study 1 tested strength rank 95+ (63 sessions): it beat a random stock by "
  f"{f(rs95['excess']['HALF3_TRAIL']['mean'], 2, True)}R a day ({f(rs95['excess']['HALF3_TRAIL']['lo'], 2, True)} to {f(rs95['excess']['HALF3_TRAIL']['hi'], 2, True)}); its own result was "
  f"{f(rs95['day_net_mean_r_primary_exit']['mean'], 2, True)}R a day ({rs95['tier']}, not edge). On Rs 1.5 lakh: {f(L95['start_dates']['return_median_pct'], 1, True)}% at the median of ten start dates "
  f"(worst {f(L95['start_dates']['return_min_pct'], 1, True)}%, best {f(L95['start_dates']['return_max_pct'], 1, True)}%); from the first start {f(L95['without_top5_stocks']['return_pct'], 1, True)}% without its top five stocks. Its placebo ({f(rs95['placebo_excess']['mean'], 2, True)}R a day) showed most of the excess is selection on past return.")
w("")
w(f"**Did they consider thematic strength? Only one narrow kind.** Study 2 tested same-day sympathy: one theme peer exploding today gave {th_x['1']['lift']:.2f}x next-day odds, two or more "
  f"{th_x['2+']['lift']:.2f}x; the sympathy list did not beat chance (late {s3_late:.2f}x); {th_up['n/a']['share_of_stock_days_pct']:.1f}% of stock-days had no theme. "
  "A group strong over weeks was never tested.")
w("")
nneg = sum(1 for c, v in CE.items() if v["level"] in ("industry", "none") and (ref(v).get("net_R_per_trade") or 0) < 0)
nhead = sum(1 for c, v in CE.items() if v["level"] in ("industry", "none"))
amr_ok = [c for c, v in AMR.items() if (v["REF"].get("excess_vs_STR_per_day") or {}).get("lo", -1) > 0]
w(f"**What this adds.** Each stock gets an industry group ({f(ind['share_with_counting_group_pct'], 1)}% of liquid stock-evenings) and is compared with stocks of the **same own strength**. "
  f"Read like for like (every evening in a cell), a strong group adds a little to big-move odds, only for stocks not already strong: any stock in a top-fifth group {lr(aml('GROUP_STRONG'))}, a weaker stock in a strong group {lr(aml('SN_GS'))}, the bottom half of a strong group {lr(aml('LAGGARD_IN_LEADER'))}; "
  f"a strong stock in a strong group {lr(aml('SS_GS'))} is no better than a strong stock elsewhere. Read the same way, {'no' if not amr_ok else len(amr_ok)} cell{'' if len(amr_ok) == 1 else 's'} earn{'s' if len(amr_ok) == 1 else ''} R beyond same-strength stocks with a range clear of zero. "
  "The shuffle test (group labels shuffled among stocks of the same strength): " + "; ".join(
      f"{PLS[k]} {'sits outside the shuffles (' + f(PL[k]['share_of_shuffles_at_or_above_real_pct'], 1) + '% at or above it): small, real' if not PL[k]['inside_middle_90'] else 'sits inside the shuffles: nothing beyond stock strength'}" for k in PLW) + ".")
w("")
NL = AX["newly_liquid"]; NG = NL["groups"]; S2 = NL["first_entry_2x2_seasoned_only"]
w(f"**A warning about the registered verdicts.** The registered rule marks {', '.join(cands) if cands else 'no cell'} as candidates for forward paper. A check added after seeing them shows why: they lean on stocks just added to the liquid list, whose big-move odds are {lx(ARS['new_x20_lift_vs_STR'])} those of same-strength stocks "
  f"(seasoned stocks {lx(ARS['seasoned_x20_lift_vs_STR'])}; even the plain cell SN_GN: {lx(SEA['SN_GN']['new_to_the_list']['x20_lift_vs_STR'])} new, {lx(SEA['SN_GN']['seasoned']['x20_lift_vs_STR'])} seasoned). "
  f"{'On every member evening their R beyond same-strength stocks loses its range; trust that reading.' if not amr_ok else ''} "
  f"The independent audit traced this to how the cells were counted, not to group strength: a first entry is very often a stock that has just joined the list "
  f"({f(S2['SN_GN']['newly_liquid_share_pct'], 0)}% of SN_GN first entries, {f(S2['SS_GN']['newly_liquid_share_pct'], 0)}% of SS_GN, against {f(NL['rows_newly_liquid_share_pct'], 0)}% of all stock-evenings), and such stocks are more volatile than the same-strength stocks they are compared with. "
  f"With them removed from both sides, the plain cell SN_GN is {lx(S2['SN_GN']['lift_seasoned_first_entries_vs_seasoned_rows'])} and a weaker stock in a strong group {lr(S2['SN_GS']['lift_seasoned_first_entries_vs_seasoned_rows'])}. See \"Stocks newly crossing the liquidity line\" below.")
w("")
w("## Ten points")
w("")
pts = []
pts.append(f"A **group** is the stock's industry ({CV['levels']['industry']['groups']} in the 8 Nov map). It is **strong** when its other members' 60-session move is in the top fifth of groups; the stock never counts in its own group.")
pts.append(f"The map is tonight's, applied to the past; {f(CV['universe_rows_symbol_not_in_map_pct'], 1)}% of liquid stock-evenings are missing from it.")
pts.append("Each stock is compared with stocks of the **same own-strength decile** that evening. Above 1x = more big moves (explosions within 20 sessions) than they had.")
pts.append(f"Strong stocks: strong group {lx(aml('SS_GS'))}, elsewhere {lx(aml('SS_GN'))}. Weaker stocks: strong group {lx(aml('SN_GS'))}, elsewhere {lx(aml('SN_GN'))}.")
pts.append(f"Group strength persists weeks, not months: {f(DS['persistence']['after_20']['still_top_fifth_pct'], 0)}% of top-fifth industries are still there 20 sessions later, {f(DS['persistence']['after_60']['still_top_fifth_pct'], 0)}% after 60 (chance {f(DS['persistence']['after_20']['chance_pct'], 0)}%).")
pts.append(f"15% falls vs same strength: strong group {lx(AMR['GROUP_STRONG']['fall20_lift_vs_STR'])}, weak group {lx(AMR['GROUP_WEAK']['fall20_lift_vs_STR'])}.")
pts.append(f"Traded: a stock in a strong group earned {f(AMR['GROUP_STRONG']['REF']['excess_vs_STR_per_trade'], 3, True)}R a trade beyond same-strength stocks on the reference recipe and {f(AMR['GROUP_STRONG']['WIDE']['excess_vs_STR_per_trade'], 3, True)}R on the wide trail. "
           f"The reference recipe loses money in {nneg} of {nhead} headline cells.")
pts.append(f"Shuffled group labels ({PL['shuffles']} times): real strong-group big-move odds {f(plg['real_all_member_rows'])}x against a shuffled {f(plg['placebo_p5'])}x to {f(plg['placebo_p95'])}x (real, small); "
           f"reference-trade gain {f(plr['real_all_member_rows'], 3, True)}R inside the shuffled {f(plr['placebo_p5'], 3, True)} to {f(plr['placebo_p95'], 3, True)}R (nothing).")
sw = AC["lanes"]["STOCK_STRONG"]["WIDE"]
best_grp, best_rc = max(((ln, rc) for ln in AC["lanes_chosen"] if ln != "STOCK_STRONG" for rc in ("REF", "WIDE")), key=lambda x: AC["lanes"][x[0]][x[1]]["start_dates"]["median_pct"])
bgs = AC["lanes"][best_grp][best_rc]["start_dates"]
pts.append(f"On Rs 1.5 lakh (median of ten start dates) the best group lane ({best_grp}, {best_rc}) made {f(bgs['median_pct'], 1, True)}% (worst start {f(bgs['worst_pct'], 1, True)}%); "
           f"the stock-strength control on the wide trail {f(sw['start_dates']['median_pct'], 1, True)}% (worst {f(sw['start_dates']['worst_pct'], 1, True)}%; from the first start {f(sw['return_pct'], 1, True)}%, {f(sw['without_top5']['return_pct'], 1, True)}% without its top five).")
pts.append("Nothing here is an edge; forward paper on new sessions decides.")
for i, p in enumerate(pts, 1): w(f"{i}. {p}")
w("")
# ---------------------------------------------------------------- tables
w("## Coverage of group membership")
w("")
w("| Level | Groups in map | Liquid stock-evenings with a label | With a group that counts (5+ liquid members) |")
w("|---|---|---|---|")
for lvl in ("industry", "sector", "sub_industry", "theme"):
    c = CV["levels"][lvl]; w(f"| {lvl.replace('_', '-')} | {c['groups']} | {f(c['share_with_label_pct'], 1)}% | {f(c['share_with_counting_group_pct'], 1)}% |")
w("")
w(f"Map of {CV['taxonomy_session']}; {CV['stocks_in_two_or_more_themes']} stocks in two themes keep the first. First printed after 2025-06-30: {CV['symbols_first_print_after_2025_06_30']} symbols "
  f"({CV['of_them_in_universe_on_a_signal_evening']} liquid; {f(CV['their_share_of_universe_rows_pct'], 1)}% of stock-evenings).")
w("")
w("## The 2x2: stock strength by group strength (industry, first entries)")
w("")
w("| Cell | First entries | Big move in 20 sessions | vs all stocks | vs same volatility | vs same strength (range) | q | 15% fall vs same strength | Late 40% | Rising / choppy / falling | Support |")
w("|---|---|---|---|---|---|---|---|---|---|---|")
for nm, c in (("SS_GS strong stock, strong group", ss_gs), ("SS_GN strong stock, other group", ss_gn), ("SN_GS weaker stock, strong group", sn_gs), ("SN_GN weaker stock, other group", sn_gn)):
    x = x20(c); bs = x.get("by_state") or {}; st = " / ".join("too few" if (bs.get(s_) or {}).get("note") else lx(bs.get(s_)) for s_ in ("rising", "choppy", "falling"))
    w(f"| {nm} | {c['rates']['first_entries']:,} | {f(x.get('rate_pct'), 2)}% | {lx(x.get('lift_vs_ALL'))} | {lx(x.get('lift_vs_VOL'))} | {lr(x.get('lift_vs_STR'))} | {f(c['q_bh'], 3)} | {lx(fa(c).get('lift_vs_STR'))} | {lx(x.get('late_lift_vs_STR'))} | {st} | {'candidate' if c['support'].startswith('candidate') else 'none'} |")
w("")
w("| Cell | Recipe | Fills | Net R a trade | Net R a day (range) | Net % of entry | Beyond same strength, R a day (range) | Without top 5: beyond same strength | Median risk % |")
w("|---|---|---|---|---|---|---|---|---|")
for nm, c in (("SS_GS", ss_gs), ("SS_GN", ss_gn), ("SN_GS", sn_gs), ("SN_GN", sn_gn)):
    for rc in ("REF", "WIDE"):
        t = c["traded"][rc]; w(f"| {nm} | {rc} | {t['fills']:,} | {f(t.get('net_R_per_trade'), 3, True)} | {rng(t.get('net_R_per_day'))} | {f(t.get('net_pct_per_trade'), 2, True)} | {rng(t.get('excess_vs_STR_per_day'))} | {f((t.get('concentration') or {}).get('excess_vs_STR_per_trade_without_top5'), 3, True)} | {f(t.get('median_risk_pct'), 2)} |")
w("")
w("REF = study 1's next-open trade; WIDE = ride-the-wave E1S3X4A0. Strong stock = rank 80+; strong group = top fifth. Candidate = meets the registered rule (see the warning).")
w("")
w("## The other headline cells (industry level, first entries)")
w("")
w("LEADER_IN_LEADER = rank 90+ and top two of a top-fifth group; LAGGARD_IN_LEADER = bottom half of a top-fifth group; LEADER_IN_LAGGARD = rank 90+ in a bottom-two-fifths group; GROUP_THRUST = group breadth up 25+ points in 10 sessions, stock near its 60-session high; RISING_STRENGTH = rank 60-90 rising 10+ points, top-two-fifths group. Exact rules: registration section 5.")
w("")
w("| Cell | First entries | Big move vs same strength (range) | q | REF net R a trade | REF beyond same strength, R a day (range) | WIDE beyond same strength, R a day (range) | Rising / choppy / falling: big move vs same strength | Support |")
w("|---|---|---|---|---|---|---|---|---|")
for c in list(J["cells"]):
    v = CE[c]
    if v["level"] not in ("industry", "none") or v["cell"] in ("SS_GS", "SS_GN", "SN_GS", "SN_GN"): continue
    bs = x20(v).get("by_state") or {}
    st = " / ".join("too few" if (bs.get(s) or {}).get("note") else lx(bs.get(s)) for s in ("rising", "choppy", "falling"))
    w(f"| {v['cell']} | {v['rates']['first_entries']:,} | {lr(x20(v).get('lift_vs_STR'))} | {f(v['q_bh'], 3)} | {f(ref(v).get('net_R_per_trade'), 3, True)} | {rng(ref(v).get('excess_vs_STR_per_day'))} | {rng(wide(v).get('excess_vs_STR_per_day'))} | {st} | {'candidate' if v['support'].startswith('candidate') else 'none'} |")
w("")
w("## Side rows: big move vs same strength (q) at the other levels, first entries")
w("")
w("| Cell | Sector | Sub-industry | Theme |")
w("|---|---|---|---|")
for c in sorted({v["cell"] for v in CE.values() if v["level"] not in ("industry", "none")}, key=lambda z: list(GC_WORDS).index(z)):
    cols = []
    for lvl in ("sector", "sub_industry", "theme"):
        v = CE[f"{lvl}|{c}"]; cols.append(f"{lx(x20(v).get('lift_vs_STR'))} ({f(v['q_bh'], 2)}){' *' if v['support'].startswith('candidate') else ''}")
    w(f"| {c} | " + " | ".join(cols) + " |")
w("")
w(f"No side row meets the support rule; {sum(1 for v in CE.values() if v['level'] not in ('industry', 'none') and v['q_bh'] <= 0.10)} of {sum(1 for v in CE.values() if v['level'] not in ('industry', 'none'))} pass the many-tests correction.")
w("")
w("## Placebo: group labels shuffled among stocks of the same strength (200 shuffles, every member evening)")
w("")
w("| Measure | Real | Shuffled 5th / 50th / 95th | Shuffles at or above real | Inside the middle 90%? |")
w("|---|---|---|---|---|")
for k in PLW:
    v = PL[k]; d = 2 if "lift" in k else 3
    w(f"| {PLW[k]} | {f(v['real_all_member_rows'], d)} | {f(v['placebo_p5'], d)} / {f(v['placebo_p50'], d)} / {f(v['placebo_p95'], d)} | {f(v['share_of_shuffles_at_or_above_real_pct'], 1)}% | {'yes: adds nothing measurable beyond stock strength' if v['inside_middle_90'] else 'no'} |")
w("")
w("## Added after registration: every member evening, and first entries by how long the stock has been liquid")
w("")
w("| Cell | Member evenings | Big move vs same strength (range) | REF beyond same strength, R a day (range) | WIDE beyond, R a trade | First entries: seasoned / new to list |")
w("|---|---|---|---|---|---|")
for c, v in AMR.items():
    sd = SEA[c]
    w(f"| {c} | {v['rows']:,} | {lr(v['x20_lift_vs_STR'])} | {rng(v['REF'].get('excess_vs_STR_per_day'), 3)} | {f(v['WIDE'].get('excess_vs_STR_per_trade'), 3, True)} | "
      f"{lx(sd['seasoned']['x20_lift_vs_STR'])} / {lx(sd['new_to_the_list']['x20_lift_vs_STR'])} |")
w("")
w(f"Seasoned = liquid on each of the 20 evenings before ({f(ARS['seasoned_share_pct'], 1)}% of stock-evenings). STOCK_STRONG is 1.00x by construction.")
w("")
# ---------------------------------------------------------------- the audit's descriptive section (rs_group_audit_extra.json)
w("## Stocks newly crossing the liquidity line")
w("")
w(f"**{NL['label']}.** Measured by the independent audit (`tools/research/rs_group_audit.py`) to settle whether \"a stock that has just joined the liquid list\" is a measurement artefact or a sign. "
  "A stock joins the list when its 20-session median turnover reaches Rs 5 crore (and it has 63 sessions of prices), so it usually joins because it is already being traded hard.")
w("")
GW = {"turnover_crossers": "Turnover crossed Rs 5 crore after 20 sessions below, first time ever, not a new listing",
      "turnover_crossers_any_history": "Turnover crossed Rs 5 crore after 20 sessions below (any history)",
      "age_gate_new_listings": "New listing reaching 63 sessions of prices", "back_on_the_list": "Back on the list after dropping out",
      "first_20_liquid_evenings": "Any stock in its first 20 evenings on the list", "seasoned_20plus": "On the list on each of the 20 evenings before"}
w("| Stocks on the evening they are on the list | Stock-evenings (stocks) | Big move in 20 sessions | vs all stocks | vs same volatility (range) | vs same strength (range) | Median move, 20 sessions before | Median move, 20 sessions after | Normal day | REF net R a trade (without top 5) | WIDE net R a trade (without top 5) |")
w("|---|---|---|---|---|---|---|---|---|---|---|")
for g, nm in GW.items():
    q = NG[g]
    w(f"| {nm} | {q['rows']:,} ({q['stocks']:,}) | {f(q['x20_rate_pct'], 1)}% | {lx(q['lift_vs_all'])} | {lr(q['lift_vs_same_volatility'])} | {lr(q['lift_vs_same_strength'])} | {f(q['prior20_return_median_pct'], 1, True)}% | "
      f"{f(q['next20_return_median_pct'], 1, True)}% | {f(q['median_adr_pct'], 1)}% | {f(q['REF']['net_R_per_trade'], 3, True)} ({f(q['REF']['net_R_without_top5'], 3, True)}) | {f(q['WIDE']['net_R_per_trade'], 3, True)} ({f(q['WIDE']['net_R_without_top5'], 3, True)}) |")
w("")
tc, ta = NG["turnover_crossers"], NG["turnover_crossers_any_history"]
loses = all((NG[g]["REF"]["net_R_per_trade"] or 0) < 0 and (NG[g]["WIDE"]["net_R_per_trade"] or 0) < 0 for g in ("turnover_crossers", "turnover_crossers_any_history", "first_20_liquid_evenings"))
w(f"**Read.** Against all stocks or same-strength stocks, newly-liquid stocks have far more big moves. Against stocks of the **same normal daily range** most of that goes: "
  f"what is left is {lx(ta['lift_vs_same_volatility'])} for turnover crossers of any history (range {f(ta['lift_vs_same_volatility']['lo'])} to {f(ta['lift_vs_same_volatility']['hi'])}), {lx(NG['back_on_the_list']['lift_vs_same_volatility'])} for stocks back on the list, {lx(NG['age_gate_new_listings']['lift_vs_same_volatility'])} for new listings. "
  f"The first-time turnover crossers had already risen {f(tc['prior20_return_median_pct'], 1, True)}% (median) in the 20 sessions before crossing, {f(tc['explosion_in_prior_20_pct'], 0)}% with an explosion in that time (all liquid stocks: {f(AX['newly_liquid']['all_rows']['explosion_in_prior_20_pct'], 1)}%), "
  f"and then moved {f(tc['next20_return_median_pct'], 1, True)}% in the next 20. "
  + (f"Traded, every newly-liquid group loses money on both recipes, and more without its top five stocks. So it is a **measurement artefact** for this study (the first-entry rule over-samples these stocks and the same-strength control does not match their volatility), and **not a usable sign**: the run-up happened before the stock reached the list."
     if loses else "Traded, the result is mixed; see the JSON. Not a sign to trade before forward paper."))
w("")
w("**The 2x2 again, first entries, with stocks newly on the list removed from the cell and from the control:**")
w("")
w("| Cell | First entries | Of them newly on the list | Registered reading (all first entries vs every row) | Seasoned first entries vs seasoned rows (range) |")
w("|---|---|---|---|---|")
for c, q in S2.items():
    w(f"| {c} | {q['first_entries_all']:,} | {f(q['newly_liquid_share_pct'], 1)}% | {lr(q['lift_all_first_entries_vs_all_rows'])} | {lr(q['lift_seasoned_first_entries_vs_seasoned_rows'])} |")
w("")
w(f"Of all liquid stock-evenings, {f(NL['rows_newly_liquid_share_pct'], 1)}% are newly on the list.")
w("")
CT_ = AX["contamination"]
w("**Earlier studies (report only; those studies are not changed).** Share of each pool's first entries made by stocks in their first 20 evenings on the list, and the headline numbers without them "
  f"(each study's own event list, re-derived through the frozen cores; study 3 on its own loader). Threshold: {CT_['threshold']}.")
w("")
w("| Study, pool | First entries | In first 20 liquid evenings | Big move in 20 sessions: rate, vs all, vs same volatility (with / without) | Net R a trade (with / without) | Material change |")
w("|---|---|---|---|---|---|")
SW = {"study3|OWNER_COMBO": "Combined factors, owner's combination", "study3|C3R": "Combined factors, C3R", "study3|PI": "Combined factors, insider purchase (PI)",
      "ride_the_wave|C3R": "Ride the wave, C3R", "ride_the_wave|OWNER_COMBO": "Ride the wave, owner's combination"}
RW_ = {"open": "next open", "bs20": "buy-stop", "E1S1X1A0": "buy-stop, reference", "E1S3X4A0": "buy-stop, wide trail"}
MCW = {"x20_rate_pct": "big-move rate", "x20_lift_vs_all": "big-move odds vs all", "x20_lift_vs_same_volatility": "big-move odds vs same volatility", "winners_close20_pct": "winners", "fallers_close15_pct": "fallers"}
for k, nm in SW.items():
    v = CT_["studies"][k]; a, b = v["all"], v["without_newly_liquid"]
    if "x20_rate_pct" in a:
        rates = (f"{f(a['x20_rate_pct'], 1)}% / {f(b['x20_rate_pct'], 1)}%; {f(a['x20_lift_vs_all'])}x / {f(b['x20_lift_vs_all'])}x; {f(a['x20_lift_vs_same_volatility'])}x / {f(b['x20_lift_vs_same_volatility'])}x")
    else:
        rates = f"winners (close +20%) {f(a['winners_close20_pct'], 1)}% / {f(b['winners_close20_pct'], 1)}%; fallers (close -15%) {f(a['fallers_close15_pct'], 1)}% / {f(b['fallers_close15_pct'], 1)}%"
    rr = "; ".join(f"{RW_[e]} {f(a[e]['net_R_per_trade'], 3, True)} / {f(b[e]['net_R_per_trade'], 3, True)} ({a[e].get('fills', a[e].get('trades'))} / {b[e].get('fills', b[e].get('trades'))} trades)" for e in RW_ if e in a)
    mc = ", ".join(RW_.get(x, MCW.get(x, x)) for x in v["material_changes"]) or "none"
    w(f"| {nm} | {v['first_entries']:,} | {v['in_first_20_liquid_evenings']} ({f(v['share_pct'], 1)}%) | {rates} | {rr} | {mc} |")
w("")
mat = [SW[k] for k in SW if CT_["studies"][k]["material_changes"]]
pi = CT_["studies"]["study3|PI"]
pi_down = "bs20" in pi["material_changes"] and pi["without_newly_liquid"]["bs20"]["net_R_per_trade"] < pi["all"]["bs20"]["net_R_per_trade"]
up = [SW[k] for k, v in CT_["studies"].items() if any(e in v["material_changes"] and v["without_newly_liquid"][e]["net_R_per_trade"] > v["all"][e]["net_R_per_trade"] for e in RW_)]
fall_all = all(v["without_newly_liquid"]["x20_lift_vs_all"] < v["all"]["x20_lift_vs_all"] for v in CT_["studies"].values() if "x20_lift_vs_all" in v["all"])
w(("Material changes in: " + "; ".join(mat) + ". " if mat else "No headline changes materially. ")
  + (f"The insider-purchase pool is the one where the newly-liquid entries carried the result: without them its buy-stop R falls from {f(pi['all']['bs20']['net_R_per_trade'], 3, True)} to {f(pi['without_newly_liquid']['bs20']['net_R_per_trade'], 3, True)} a trade "
     f"({f(pi['without_newly_liquid']['bs20']['net_R_without_top5'], 3, True)} without its top five; with them {f(pi['all']['bs20']['net_R_without_top5'], 3, True)}) and its big-move odds against same-volatility stocks from {f(pi['all']['x20_lift_vs_same_volatility'])}x to {f(pi['without_newly_liquid']['x20_lift_vs_same_volatility'])}x: "
     "that needs a note on the combined-factors report and on the findings on screen. " if pi_down else "")
  + (f"Where removing them raises R ({', '.join(up)}), the newly-liquid entries were losers. " if up else "")
  + ("The big-move odds against all stocks fall in every study-3 pool without them." if fall_all else ""))
w("")
w("## The account: Rs 1,50,000 at 1% risk")
w("")
w(f"| Lane | Recipe | Ten starts: median (worst / best) | Worst drawdown over the starts | Starts beating holding every stock | From the first start ({AC['starts'][0]}): return, drawdown, trades | Without top 3 / 5 / 10 (first start) | Random runs ending lower |")
w("|---|---|---|---|---|---|---|---|")
for ln in AC["lanes_chosen"]:
    for rc in ("REF", "WIDE"):
        s = AC["lanes"][ln][rc]; sd = s["start_dates"]
        w(f"| {ln} | {rc} | **{f(sd['median_pct'], 1, True)}%** ({f(sd['worst_pct'], 1, True)} / {f(sd['best_pct'], 1, True)}%) | {f(sd['worst_drawdown_pct'], 1)}% | {sd['starts_beating_hold']} of {len(sd['runs'])} | "
          f"{f(s['return_pct'], 1, True)}%, {f(s['max_drawdown_pct'], 1)}%, {s['trades']} | "
          f"{f(s['without_top3']['return_pct'], 1, True)} / {f(s['without_top5']['return_pct'], 1, True)} / {f(s['without_top10']['return_pct'], 1, True)}% | {f(s['share_of_random_runs_ending_lower_pct'], 1)}% |")
hb = AC["hold_every_stock"][AC["starts"][0]]
w("")
w(f"Holding every liquid stock from {AC['starts'][0]}: {f(hb['return_pct'], 1, True)}%. Random picks, 5th / 50th / 95th: REF "
  + " / ".join(f(AC['random_picks']['REF']['return_pct'][q], 1, True) for q in ('5', '50', '95')) + "%; WIDE " + " / ".join(f(AC['random_picks']['WIDE']['return_pct'][q], 1, True) for q in ('5', '50', '95'))
  + f"%. Ranked in advance: {', '.join(AC['ranking'][:3])}. 6 open at most, 0.20% cost a side.")
w("")
SN = J["sensitivity_new_symbols_removed"]
w("## Sensitivity: symbols first printed after June 2025 removed")
w("")
w("Big move vs same strength, first entries, with / without them: " + "; ".join(f"{c} {lx(x20(H(c)).get('lift_vs_STR'))} / {lx(SN[c]['x20_lift_vs_STR'])}" for c in ("SS_GS", "SN_GS", "GROUP_STRONG", "LAGGARD_IN_LEADER")) +
  f"; STOCK_STRONG {lx(x20(CE['STOCK_STRONG']).get('lift_vs_STR'))} / {lx(SN['STOCK_STRONG']['x20_lift_vs_STR'])}. REF beyond same strength, R a day: " +
  "; ".join(f"{c} {f((ref(H(c)).get('excess_vs_STR_per_day') or {}).get('mean'), 2, True)} / {f((SN[c]['REF_excess_vs_STR_per_day'] or {}).get('mean'), 2, True)}" for c in ("SS_GS", "SN_GS", "GROUP_STRONG", "LAGGARD_IN_LEADER")) + ".")
w("")
w("## Description (no test)")
w("")
w("Evenings with a top-fifth industry that is up over 60 sessions with half its members above the 50-day average: " + "; ".join(f"{k} {v['with_a_top_fifth_industry_up_over_60_sessions_breadth_50plus']} of {v['evenings']}" for k, v in DS["by_state"].items()) + ".")
p20, p60 = DS["persistence"]["after_20"], DS["persistence"]["after_60"]
w("")
w(f"**{DS['evening']} ({DS['state']} market; {DS['industries_counting']} industries count).** Description only, not picks.")
w("")
w("| | Industry | 60-session move | Above 50-day average | Breadth change, 10 sessions |")
w("|---|---|---|---|---|")
for lab, key in (("strongest", "strongest5"), ("weakest", "weakest5")):
    for r in DS[key]: w(f"| {lab} | {r['industry']} | {f(r['r60_pct'], 1, True)}% | {f(r['breadth_pct'], 0)}% | {f(r['thrust_points'], 0, True)} |")
w("")
w("| Cell tonight | Count | First names (strongest first) |")
w("|---|---|---|")
for c, v in DS["cells_tonight"].items(): w(f"| {c} | {v['count']} | {', '.join(v['names'][:2])}{' ...' if v['count'] > 2 else ''} |")
w("")
w("## Registration, checks and limits")
w("")
wc = M["walk_check"]["REF"]
w(f"- md5 `{M['prereg_md5']}`, saved {M['prereg_modified_utc']}, run started {M['run_started_utc']}. Changed after registration: one diagnostic added after seeing results (marked); registered rules and numbers unchanged.")
w("- The cloud container's clock runs one day behind the date in the file names (16 Nov 2026), so the saved and start times read 15 Nov; the order (registration first) is what counts.")
w(f"- Reference walk = `asym_core.simulate` ({wc['trades']} trades, difference {wc['max_abs_diff_R']:.0e}R).")
dt_ = AX["group_thrust_member_evenings_words_vs_builder"]; cs_ = AX["cut_store"]
w(f"- Independent audit (`tools/research/rs_group_audit.py`, own code): every registered number above recomputed. Two small deviations, neither moving a figure in this report: GROUP_THRUST's breadth 10 sessions earlier counts only members with a 60-session return "
  f"(registered words: every other liquid member), {dt_['builder']:,} against {dt_['words']:,} member evenings and the same first entries; and the shared universe's fund screen (frozen `asym_core`) reads the whole store, "
  f"so a store cut at an evening changes up to {max(v['universe'] for v in cs_.values())} liquid stocks that evening (cut-store test on {len(cs_)} evenings; with the universe held fixed the group figures and cells are identical).")
w("- Limits: one window after many looks; tonight's map; 63-session strength selects on past return, which this study cannot clear.")
w("")
w("Code: `web/tools/group_core.py`, `tools/research/rs_group_strength.py`, `tools/research/rs_group_report.py`.")
txt = "\n".join(L) + "\n"
OUT.write_text(txt, encoding="utf-8")
words = len(re.findall(r"[A-Za-z0-9][A-Za-z0-9'.,%+\-/]*", txt)); prose = len(re.findall(r"[A-Za-z0-9][A-Za-z0-9'.,%+\-/]*", "\n".join(x for x in txt.splitlines() if not x.startswith("|"))))
print(f"wrote {OUT} ({words} words, {prose} outside tables)")
