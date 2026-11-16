#!/usr/bin/env python3
"""Consolidated report of the asymmetric-edge studies (13 to 16 Nov 2026): the three studies, the follow-up tests, ride the wave,
the loader fix comparison, stock strength x group strength, and the newly-liquid correction of 16 Nov 2026.

Writes design/ASYMMETRIC_EDGE_STUDIES_2026-11-14.md. Every number in the report is
formatted from a loaded value: the audited result files below, or (for audit history
that lives only in prose) a regex match on TASKS.md or one of the two study MDs, with
the source named in the sentence. No statistic is computed here.

Run from SatMaps/:  python web/tools/asym_edge_report.py
Check:              python tools/research/check_asym_edge_report.py
"""
import json
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]  # SatMaps/
OUT = ROOT / "design" / "ASYMMETRIC_EDGE_STUDIES_2026-11-14.md"


def load(rel):
    return json.loads((ROOT / rel).read_text())


A = load("design/data/asym_map.json")
P = load("design/data/asym_portfolio.json")
BD = load("web/public/data/asym_board.json")
LG = load("design/data/paper_ledger_asym.json")
E = load("design/data/explosion_signs.json")
W = load("web/public/data/explosion_watch.json")
MDA = (ROOT / "design" / "ASYMMETRY_MAP_2026-11-13.md").read_text()
MDE = (ROOT / "design" / "EXPLOSION_SIGNS_2026-11-14.md").read_text()
T = (ROOT / "TASKS.md").read_text()
C = load("design/data/combo_factors.json")
CP = load("web/public/data/combo_pool.json")
MDC = (ROOT / "design" / "COMBINED_FACTORS_2026-11-14.md").read_text()
TC = T[T.index("## 2026-11-14 (cloud) Combined-factor study"):]
TC = TC[:TC.index("\n## ", 5)]  # the combined-factor study's own TASKS.md entry
FU = load("design/data/followup_tests.json")          # follow-up tests A1-A3 (14 Nov)
RW = load("design/data/ride_the_wave.json")           # ride the wave (14 Nov)
CFX = load("design/data/chain_fix_comparison.json")   # loader fix re-run comparison (15 Nov)
RG = load("design/data/rs_group_strength.json")       # stock strength x group strength (16 Nov)
XA = load("design/data/rs_group_audit_extra.json")    # its audit's newly-liquid measures (16 Nov)
S12 = load("design/data/first_entry_check_s12.json")         # first-entry check of studies 1 and 2 (16 Nov): with / without newly-liquid stocks
SAU = load("design/data/first_entry_check_s12_audit.json")   # its independent audit's own output (commit 9596453): definitions 10 / 40, accounts without top N
TCR = load("design/data/tier_corrections.json")              # the dated correction layer the builders apply (MOTION_20 EDGE -> LEAD)

AM = A["_meta"]
U = AM["universe"]
LAKH = f"Rs {P['_meta']['start_equity'] / 1e5:g} lakh"   # unit change for print only
COST = f"{LG['_meta']['cost_pct']:.2f}%"
NULLN = f"{AM['null']['model']['trades']:,}"
R = {r["id"]: r for r in A["rows"]}
BASE = A["base"]
ROB = A["robustness"]
EDGE_ID = AM["edge_rows"][0]
ER = R[EDGE_ID]
EROB = ROB[EDGE_ID]
# the 16 Nov correction, every figure by key from the check (S12) and its audit (SAU)
M12 = [r_ for r_ in S12["study1"]["rows"] if r_["row"] == EDGE_ID][0]
MW, MO = M12["with"], M12["without"]
MA = SAU["study1"]["MOTION_20"]
MNL = MA["newly_liquid_trades"]
ACC = {k_: (S12["portfolios"]["lanes"][k_]["with"], S12["portfolios"]["lanes"][k_]["without"]) for k_ in ("LEADER_95", "MOTION_20", "NEARHIGH_95")}
ACA = {k_: (SAU["accounts"][k_]["with"], SAU["accounts"][k_]["without"]) for k_ in ("LEADER_95", "MOTION_20", "NEARHIGH_95")}
TC0 = [c_ for c_ in TCR["corrections"] if c_["row"] == EDGE_ID][0]
assert (MW["tier"], MO["tier"]) == (TC0["original_tier"], TC0["corrected_tier"]) == ("EDGE", "LEAD")
PASS_W, PASS_O = S12["study1"]["tiers_with"]["EDGE"], S12["study1"]["tiers_without"]["EDGE"]
LANES = P["lanes"]
EB = E["base"]
EV = E["verdict"]
CAP = E["capture"]
RS = E["results_sign"]


# ---------- formatting (no arithmetic on results: only rounding for print) ----------
def f(x, d=2):
    return f"{x:.{d}f}"


def s(x, d=2):
    return f"{x:+.{d}f}"


def shu(x, d=2):
    """signed, half-up on the JSON's decimal value (the correction figures print as in combo_report / wave_report: a stored 0.0445 is +0.045)"""
    from decimal import Decimal, ROUND_HALF_UP
    return f"{float(Decimal(repr(float(x))).quantize(Decimal(1).scaleb(-d), rounding=ROUND_HALF_UP)):+.{d}f}"


def n(x):
    return f"{int(round(x)):,}"


def inr(x):
    """Indian digit grouping: 118003 -> 1,18,003."""
    v = str(int(round(abs(x))))
    if len(v) > 3:
        head, tail = v[:-3], v[-3:]
        parts = []
        while len(head) > 2:
            parts.insert(0, head[-2:])
            head = head[:-2]
        if head:
            parts.insert(0, head)
        v = ",".join(parts + [tail])
    return ("-" if x < 0 else "") + v


def rg(d, k=2):
    return f"({d['lo']:+.{k}f} to {d['hi']:+.{k}f})"


def mr(d, k=2):
    return f"{d['mean']:+.{k}f} {rg(d, k)}"


def tx(pattern, text=T, group=1):
    m = re.search(pattern, text)
    if not m:
        raise SystemExit(f"pattern not found in source text: {pattern}")
    return m.group(group)


def txg(pattern, text=T):
    m = re.search(pattern, text)
    if not m:
        raise SystemExit(f"pattern not found in source text: {pattern}")
    return m.groups()


def binrow(sign, label):
    for b in E["signs"][sign]["bins"]:
        if b["bin"] == label or (label.endswith("*") and b["bin"].startswith(label[:-1])):
            return b
    raise SystemExit(f"bin not found: {sign} {label}")


out = []
w = out.append


# ======================= values used in several places =======================
null_low3 = AM["null"]["LOW3"]
null_adr1 = AM["null"]["ADR1"]
bl3 = BASE["NEXT_OPEN|LOW3"]
ba1 = BASE["NEXT_OPEN|ADR1"]
tight = R["D|ALL|coil3|0..0.8|LOW3"]
loose = R["D|ALL|coil3|1.8..99|LOW3"]
conc = EROB["concentration"]
L95 = LANES["LEADER_95"]
M20 = LANES["MOTION_20"]
NH95 = LANES["NEARHIGH_95"]
bench = P["benchmark"]
ctrl1 = P["control"]["1.0%"]
rv1 = RS["results_v1"]
rv2 = RS["results_v2"]
rv3 = RS["results_v3"]
b_today = binrow("since10_split", "today")
b_2to5 = binrow("since10_split", "2-5 sessions ago")
comp = E["compression_summary"]
VOLHALF = "today's volume under half its 50-session median"
VOL3HALF = "last 3 sessions' volume under half the median"
learned_late = E["learned"]["late"]
s5_late = E["stacks"]["S5"]["late"]
s5c_late = CAP["S5"]["take"]["late"]
s5c_whole = CAP["S5"]["take"]["whole"]
ctl_late = CAP["CONTROL_ALL"]["take"]["late"]
reach = E["reachable"]
tiers_e = {lab: [k for k, v in EV.items() if v["label"] == lab] for lab in ("MAKES MONEY", "BEATS RANDOM ONLY", "NOTHING")}

# ======================= study 3: combined factors =======================
CPO = C["pools"]
CTI = C["tiers"]
CD = C["dose"]
CA = C["account"]


def cl(nm, out="x20", k="lift", win="whole"):
    """lift dict {'lift','lo','hi',...} of pool nm, outcome out, against every stock ('lift') or same volatility ('lift_matched')."""
    return CPO[nm]["rates"][win][out][k]


def lx(b, k=2):
    return f"{b['lift']:.{k}f}x"


def lxr(b, k=2):
    return f"{b['lift']:.{k}f}x ({b['lo']:.{k}f} to {b['hi']:.{k}f})"


def cbs(nm, b="pess", entry="bs20", win="whole"):
    return CPO[nm]["R"][entry][win][b]


def dose(k, out="x20", kk="lift"):
    return CD[f"COUNT_{k}"]["first_entry"]["rates"]["whole"][out][kk]


oc = CPO["OWNER_COMBO"]
oc_b = cbs("OWNER_COMBO")
c3r = CPO["C3R"]
pi_b = cbs("PI")
psf_b = cbs("PS_FII")
oc_acc = CA["lanes"]["OWNER_COMBO"]
c_ctrl = CA["control"]
c_bench = CA["benchmark"]
n_pools = len(CTI)
c_tiers = {lab: [k for k, v in CTI.items() if v["tier"] == lab] for lab in ("MAKES MONEY", "BEATS RANDOM ONLY")}
DOSE_K = [k for k in range(8) if CD[f"COUNT_{k}"]["first_entry"]["n"] >= 60]
# audit-only figures for study 3 (printed by tools/research/combo_audit.py, recorded in its TASKS.md entry; not in the JSON)
MONTHS = {"Jan": "January", "Feb": "February", "Mar": "March", "Apr": "April", "Jun": "June", "Jul": "July", "Aug": "August", "Sep": "September", "Oct": "October", "Nov": "November", "Dec": "December"}
pi_months = txg(r"Fills only ([A-Z][a-z]+)-([A-Z][a-z]+) \(the R window", TC)
pi_fall = tx(r"\(the R window ends with signals on [\d-]+\), (\d+) in falling markets", TC)
pi_up5, pi_up10 = txg(r"(\d+)% of events rose 5%\+ and (\d+)% rose 10%\+", TC)
pi_med_up = tx(r"had risen a median of (\+[\d.]+%)", TC)
pi_late = txg(r"([\d,]+) of ([\d,]+) purchase filings \((\d+)%\) are stamped 15:30 or later", TC)
pi_moved = txg(r"Moving them to the next evening anyway: (\d+) events, ([\d.]+)x same volatility, (\d+) fills, \+([\d.]+)R a trade", TC)
pi_lt5 = txg(r"Events under 5%: (\d+), X20 ([\d.]+)x plain, ([\d.]+)x \(([\d.]+) to ([\d.]+)\) same volatility, only (\d+) fills", TC)
pi_wo5_aud = tx(r"\+([\d.]+)R a trade without them\. Audit checks", TC)
pi_month_lift = txg(r"the X20 lift is ([\d.]+)x to ([\d.]+)x in every month", TC)
psf_q = txg(r"Fills by the quarter of the filing: March (\d+), June (\d+)\. It rests on two quarters of change, one of them carrying (\d+)% of the fills", TC)
c_audit = txg(r"(\d+) PASS, (\d+) FAIL", TC)
vol_fair = txg(r"pool median normal day ([\d.]+)% vs its band-mates' ([\d.]+)%; against the 20 stocks with the nearest normal day that evening the lift is ([\d.]+)x", TC)
q_one = txg(r"moves PI's q from ([\d.]+) to ([\d.]+)", TC)
sh_rows = tx(r"`shareholding.jsonl` IS in this copy \(an earlier brief said it was not\): ([\d,]+) rows", TC)
reentry = txg(r"(\d+) of (\d+) events are stocks that were out of the universe", TC)

# ======================= corrections and later studies (16 Nov 2026) =======================
PIR = FU["buystops"]["A3"]["pi_risen"]               # risen 5%+ by the FILING evening (the follow-up tests' registered measure)
PIR_TXT = f"{f(PIR['share_5plus_pct'], 0)}% of its events ({PIR['5plus']} of {PIR['events']})"
XNL = XA["newly_liquid"]; XG = XNL["groups"]; XTC = XG["turnover_crossers"]; XF20 = XG["first_20_liquid_evenings"]; XCS = XA["contamination"]["studies"]
XPI = XCS["study3|PI"]; XPa, XPb = XPI["all"], XPI["without_newly_liquid"]
assert XPb["bs20"]["net_R_without_top5"] < 0 < XPa["bs20"]["net_R_without_top5"] and XPb["bs20"]["net_R_per_trade"] < XPa["bs20"]["net_R_per_trade"]  # "weaker", "a loss without its top five"
FPP = FU["buystops"]["A3"]["pools"]
fpo = lambda k: FPP[k]["orders"]["bs20_l5"]["whole"]["pess"]
PSC = fpo("PSF_C3R")
RWG = RW["part2_grid"]; RWC = RWG["cells"]; RWB = {p: RWG["ranking"][p][0] for p in RWG["ranking"]}
RG_AMR = RG["diagnostic_after_registration"]["all_member_rows"]; RG_ARS = RG["diagnostic_after_registration"]["all_rows_by_seasoning"]
RG_OK = [c for c, v in RG_AMR.items() if (v["REF"].get("excess_vs_STR_per_day") or {}).get("lo", -1) > 0]
RG_CAND = RG["_meta"]["candidates_for_forward_paper"]
CFS = CFX["summary"]
CF_TIER_CHANGES = sum(v["tier_or_verdict_changes"] for v in CFS.values())
TRAP_TXT = (f"first-time turnover crossers rose a median {shu(XTC['prior20_return_median_pct'], 1)}% in the 20 sessions before joining and moved {shu(XTC['next20_return_median_pct'], 1)}% in the 20 after; "
            f"{f(XTC['explosion_in_prior_20_pct'], 0)}% had an explosion in the 20 sessions before, against {f(XNL['all_rows']['explosion_in_prior_20_pct'], 1)}% of all liquid stock-evenings")

# ======================= header =======================
w("# Asymmetric-edge studies, all of them: units of risk, the signs before an upper-circuit day, combining factors, the follow-ups, riding the wave, the loader fix and group strength (14 Nov 2026, updated 16 Nov 2026)")
w("")
w("Attribution-ID: attr-satmaps-cloud-asymmetric-edge-report-20261114-062")
w("")
w("Updated: attr-satmaps-cloud-asymmetric-edge-report-20261114-065")
w("")
w("Updated: attr-satmaps-cloud-newly-liquid-corrections-20261116-097 (sections 20 to 24 added; the insider statements in sections 1, 2 and 19 corrected; the verdict brought up to date)")
w("")
w("Updated: attr-satmaps-cloud-edge-to-lead-correction-20261116-105 (section 25 added: the one setup that passed the pre-set rule no longer passes once stocks newly on the liquid list are removed; verdict points 1, 5 and 6, what the studies agree on and the decisions brought up to date; the original numbers stay, marked as before the correction)")
w("")
w("Written on the owner's request (\"Record the latest studies in a MD like you did last time\"), and updated on his request \"If all the studies are done, can you update them in the MD as well?\". "
  "The three studies answer what he asked: "
  "\"can you think extra hard on making this tool a medium of finding asymmetric edge\" (study 1, the asymmetry map, 13 Nov); "
  "\"you're not finding asymmetric return potential, just generic leaders based... On a daily basis, good stocks hit UC... need to spot their signs\" "
  "(study 2, the upper-circuit precursor study, 14 Nov); and \"What about combining factors like the stage (1&2), history of big moves, already some presence being spotted by DIIs and FIIs etc?\" "
  "and \"Also factors like high ADR, base formation, VCP like signs, valid RHS\" (study 3, the combined-factor study, 14 Nov). "
  "The later studies (follow-up tests, ride the wave, the loader fix comparison, stock strength by group strength, and the audit finding about newly-liquid stocks) are summarised in sections 20 to 24, each with a pointer to its own report; "
  "section 25 is the 16 Nov correction of study 1's one passing setup. "
  "Every number below is read from the result files listed in section 29 (a few audit-history "
  "figures come from `TASKS.md` or the three study reports, and the sentence says so). Ranges in brackets are 90% ranges from a 10-session block bootstrap "
  "over days: if the study were re-run on reshuffled stretches of the same days, the figure would land inside that range nine times in ten. "
  f"Results are after a {COST} round-trip cost unless stated. \"Per trade\" means the average over trades; \"per day\" means the average over signal "
  "days of each day's average (every day counts once). \"Own net R\" is a list's own average result in R after cost; \"excess\" is that minus the average liquid stock's "
  "on the same days. Research for paper trading only; nothing here is a recommendation to trade.")
w("")

# ======================= 1. Verdict =======================
w("## 1. Verdict")
w("")
w(f"1. **No edge is established.** Of {n(AM['rows_total'])} rows (setups, stock types and traits, each with a stop) measured in study 1, {'none passes' if not PASS_O else f'{PASS_O} pass'} the rule set before the results "
  f"once stocks newly on the liquid list are removed ({'one' if PASS_W == 1 else PASS_W} did before the 16 Nov correction, resting on five stocks; section 25). In study 2, no list of names fixed in advance makes money. In study 3, none of {n_pools} factor pools fixed in advance makes money; "
  f"one, promoter and insider market purchases ({', '.join(c_tiers['BEATS RANDOM ONLY'])}), beats a random stock, on a short window. "
  f"The work since (sections 20 to 24) establishes none either, and the two \"who is buying\" leads are weaker than first reported (point 18).")
w(f"2. **R and the zero line.** R is a trade's own risk: the distance from the entry to its first stop. +3R means the trade made three times what it risked; "
  f"-1R is the stop. The zero line was measured, not assumed: {n(AM['null']['model']['trades'])} synthetic trades in a price that drifts neither up nor down, "
  f"through the same code, reached +3R before the stop {f(null_low3['p_hit_pct']['3R'])}% of the time (theory {f(null_low3['theory_pct']['3R'],1)}%) "
  f"and made {s(null_low3['gross_mean_r']['HALF3_TRAIL'],3)}R per trade before cost, {s(null_low3['net_mean_r']['HALF3_TRAIL'],3)}R after it.")
w(f"3. **The average liquid stock lost money in R.** Bought at the next open on every evening with a stop under the last three days' low: "
  f"{s(bl3['net_mean_r']['HALF3_TRAIL'],3)}R per trade ({s(bl3['day_weighted_net_mean_r']['HALF3_TRAIL'],3)}R per day) over {n(bl3['n'])} trades, "
  f"worse than the zero line. \"Beats a random stock\" is therefore a low bar.")
w(f"4. **Tightness does not create asymmetry.** The tightest stocks (last 3 days' span under 0.8 normal days; a normal day is the stock's average daily range) were stopped out within 3 sessions "
  f"{f(tight['stopped_within_3_pct'])}% of the time against {f(loose['stopped_within_3_pct'],1)}% for the loosest, reached +3R slightly less often "
  f"({f(tight['p_hit_pct']['3R'])}% against {f(loose['p_hit_pct']['3R'])}%), and averaged {s(tight['net_mean_r']['HALF3_TRAIL'],3)}R per trade against "
  f"{s(loose['net_mean_r']['HALF3_TRAIL'],3)}R.")
w(f"5. **The one setup that passed the pre-set rule no longer passes.** Before the 16 Nov correction, a stock already in motion that rose 20%+ in 5 sessions "
  f"({n(ER['n'])} trades, {n(ER['stocks'])} stocks) passed: own net {mr(ER['day_net_mean_r_primary_exit'])}R per day, {s(ER['net_mean_r']['HALF3_TRAIL'],3)}R per trade, and it rested on five stocks "
  f"({', '.join(conc['top_5_stocks'])}, {f(conc['top_5_stocks_share_of_total']*100,1)}% of its total gain in R before cost; without them "
  f"{s(conc['net_mean_r_per_trade_without_top_5_stocks'],3)}R per trade). Correction, 16 Nov: {f(M12['newly_liquid_share_pct'],1)}% of its trades were in stocks in their first 20 evenings on the liquid list; "
  f"with those removed from the row and from its benchmark, {n(MO['trades'])} trades remain, {s(MO['net_r_per_trade'],3)}R per trade, own {mr(MO['net_r_per_day'],3)}R per day, "
  f"excess {mr(MO['excess_per_day'],3)}R: it beats a random stock but is not shown to make money (LEAD), and that holds for 10- and 40-evening definitions and for removal from the row only (section 25).")
w(f"6. **The leader approach's lead over holding the market disappears without its five best stocks.** Buying the strongest 5% of stocks by 3-month move (LEADER_95) on "
  f"{LAKH} at 1% risk a trade made {s(L95['by_risk']['1.0%']['total_return_pct'],1)}% (the best of ten start dates; median "
  f"{s(L95['start_dates']['return_median_pct'],1)}%), against {s(bench['total_return_pct'],1)}% for holding every stock; without its top five stocks "
  f"{s(L95['without_top5_stocks']['return_pct'],1)}%, without its top ten {s(L95['without_top10_stocks']['return_pct'],1)}%. One simulated path through one 15-month window. "
  f"Correction, 16 Nov: with signals in newly-liquid stocks removed and the slots re-filled, {s(ACC['LEADER_95'][1]['return_pct'],1)}% from the first start (median of ten starts "
  f"{s(ACC['LEADER_95'][1]['starts_median_pct'],1)}%), and {s(ACA['LEADER_95'][1]['without']['top3']['return_pct'],1)}% / {s(ACA['LEADER_95'][1]['without']['top5']['return_pct'],1)}% / "
  f"{s(ACA['LEADER_95'][1]['without']['top10']['return_pct'],1)}% without its top 3 / 5 / 10 stocks (section 25).")
w(f"7. **About {f(EB['explosions_a_day'],1)} liquid stocks a day explode** (inferred upper circuit or a 10%+ day; the whole market prints about "
  f"{f(EB['all_prints_explosions_a_day'],1)} a day, most of them illiquid). Most are reachable: {f(reach['b_buy_stop_on_every_stock_price_reached_pct'],1)}% "
  f"traded through the previous day's high; {f(reach['a_gapped_5pct_or_locked_pct'],1)}% opened 5%+ up or were locked all day.")
w(f"8. **Price, volume and delivery signs the evening before are right 3 to 5 times in 100, against 0.5 in 100 for any stock.** On the last 40% of evenings "
  f"the learned top 20 (a score combining {len(E['learned']['signs'])} signs, top 20 names a day) was right {f(learned_late['p_pct'])}% of the time and the day-two list "
  f"(up 7%+ today on 3x volume, closing near the high) {f(s5_late['p_pct'])}%, against {f(learned_late['base_pct'])}% for any stock.")
w(f"9. **Two signs raise the odds; compression and dry-up lower them.** Results filed after the close and by midnight (the strict version): {f(rv1['lift'])}x the normal rate, "
  f"on {f(rv1['share_of_stock_days_pct'])}% of stock-days, holding {f(rv1['recall_pct'],1)}% of the day's explosions, but {n(rv1['flagged_explosions_gapped_5pct_share_pct'])}% "
  f"of those gapped 5%+ at the open. The stock just had a big day: up 10%+ today {f(b_today['lift'],1)}x ({f(b_today['share_of_stock_days_pct'])}% of stock-days, "
  f"{f(b_today['recall_pct'],1)}% of explosions); last 10%+ day 2 to 5 sessions ago {f(b_2to5['lift'])}x ({f(b_2to5['share_of_stock_days_pct'])}%, {f(b_2to5['recall_pct'],1)}%). "
  f"A 3-day span under 1 normal day gives {f(comp['3-day span under 1 normal day']['lift'])}x and volume under half its median "
  f"{f(comp[VOLHALF]['lift'])}x.")
w(f"10. **No list makes money; the one positive list is a wide-stop trade resting on one quarter and five stocks.** The day-two list made "
  f"{s(EV['S5']['net_pess_HALF3_per_trade_late'],3)}R per trade on the late 40% of evenings with a median risk of {f(s5c_late['median_risk_pct'])}% of the entry; "
  f"{s(s5c_late['concentration']['net_pess_HALF3_per_trade_without_top5'],3)}R without its top five stocks; by quarter only 2026Q2 is strong "
  f"({s(s5c_whole['by_quarter_net_pess_HALF3_per_trade']['2026Q2']['net'],3)}R per trade). Needed next: the content of results (growth numbers), "
  f"announced results dates, intraday bars for the fill day, and a re-run on the store from 2010.")
ocx, ocxm = cl("OWNER_COMBO"), cl("OWNER_COMBO", k="lift_matched")
w(f"11. **The owner's combination finds explosive stocks, mostly because they are volatile** (study 3: stage 1 or early stage 2, three or more 10% days in the past year but none in the last five sessions, "
  f"and a delivery footprint; {oc['n']} first entries). It was followed by an explosion within 20 sessions {lx(ocx)} as often as any stock, but only {lxr(ocxm)} "
  f"as often as stocks with the same daily range.")
w(f"12. **It does not beat its strongest part, and it raises 15% falls too.** The history of big moves alone (three or more 10% days, now resting; {c3r['n']} first entries) gives "
  f"{lx(cl('C3R'))} against any stock and {lx(cl('C3R', k='lift_matched'))} against same-volatility stocks. The combination's stocks also fell 15% or more within 20 sessions {lx(cl('OWNER_COMBO','fall20'))} as often as any stock.")
w(f"13. **Lining up more of the seven factors raises big moves AND falls against all stocks, but flattens at about 1.3x against same-volatility stocks.** Against all stocks the explosion lift rises from "
  f"{lx(dose(DOSE_K[0]))} (no factor) to {lx(dose(DOSE_K[-1]))} ({DOSE_K[-1]} factors), and the fall lift from {lx(dose(DOSE_K[0],'fall20'))} to {lx(dose(DOSE_K[-2],'fall20'))} ({DOSE_K[-2]} factors); "
  f"against same-volatility stocks the explosion lift is {lx(dose(DOSE_K[0],kk='lift_matched'))} with none, {lx(dose(4,kk='lift_matched'))} with 4, {lx(dose(DOSE_K[-1],kk='lift_matched'))} with {DOSE_K[-1]}.")
w(f"14. **Stage by itself adds almost nothing, and high ADR is volatility.** Stage 1 or 2: {lx(cl('STAGE12'))} against all stocks, {lx(cl('STAGE12', k='lift_matched'))} against same-volatility stocks. "
  f"A normal day of 4%+: {lx(cl('ADR4'))} against all stocks, {lx(cl('ADR4', k='lift_matched'))} against same-volatility stocks.")
w(f"15. **A contraction sequence inside a base behaves differently from plain tightness on rates, but does not convert into R.** Two shrinking ranges in a base (VCP2, {CPO['VCP2']['n']} first entries): "
  f"{lx(cl('VCP2', k='lift_matched'))} against same-volatility stocks, falls {lx(cl('VCP2','fall20'))}; plain 3-day tightness: {lx(cl('TIGHT3', k='lift_matched'))}, falls {lx(cl('TIGHT3','fall20'))}. "
  f"Traded with a buy-stop, VCP2 made {s(cbs('VCP2')['net_per_trade'],3)}R per trade over {cbs('VCP2')['trades']} fills.")
w(f"16. **Traded, the combination makes nothing.** A standing buy-stop at its 20-session high: {oc_b['trades']} fills, {s(oc_b['net_per_trade'],3)}R per trade, "
  f"{s(oc_b['concentration']['net_per_trade_without_top5'],3)}R without its five best stocks; the median stop sits {f(oc_b['median_risk_pct'],1)}% under the entry. Tier NOTHING.")
w(f"17. **On {LAKH}, the combination returned {s(oc_acc['one_percent_risk']['total_return_pct'],1)}%** (drawdown {f(oc_acc['one_percent_risk']['max_drawdown_pct'],1)}%; one path through one window), "
  f"{s(oc_acc['without_top3']['return_pct'],1)}% / {s(oc_acc['without_top5']['return_pct'],1)}% / {s(oc_acc['without_top10']['return_pct'],1)}% without its top 3 / 5 / 10 stocks, "
  f"against {s(c_bench['return_pct'],1)}% for holding every stock; random picks grew in {f(c_ctrl['share_of_runs_that_grew_pct'],1)}% of {c_ctrl['runs']} runs.")
w(f"18. **Two short-window leads about who is buying; both are weaker than first reported and neither can be judged yet.** Promoter and insider market purchases ({CPO['PI']['window']}): {lx(cl('PI', k='lift_matched'))} against same-volatility stocks, "
  f"{pi_b['trades']} fills, {s(pi_b['net_per_trade'],3)}R per trade but {s(pi_b['concentration']['net_per_trade_without_top5'],3)}R without its five best stocks; fills only {MONTHS.get(pi_months[0], pi_months[0])} to {MONTHS.get(pi_months[1], pi_months[1])} 2026, "
  f"none in falling markets (the audit's figures). By the filing evening, the first moment one could act, {PIR_TXT} had already risen 5%+ since the insider's trade (the follow-up tests; this replaces an earlier, superseded figure, section 2). "
  f"{XPI['in_first_20_liquid_evenings']} of its {XPI['first_entries']} first entries were stocks in their first 20 evenings on the liquid list; without them it makes {shu(XPb['bs20']['net_R_per_trade'],3)}R per trade over {XPb['bs20']['trades']} fills, "
  f"a loss without its five best stocks ({shu(XPb['bs20']['net_R_without_top5'],3)}R; {shu(XPa['bs20']['net_R_without_top5'],3)}R with them in, the five ranked by gross % as the audit does, against {shu(cbs('PI')['concentration']['net_per_trade_without_top5'],3)}R ranked by gross R above), and {f(XPb['x20_lift_vs_same_volatility'])}x against same-volatility stocks (section 24). Rising foreign holding ({CPO['PS_FII']['window']}, not pre-registered): "
  f"{psf_b['trades']} fills, {s(psf_b['net_per_trade'],3)}R per trade, {s(psf_b['concentration']['net_per_trade_without_top5'],3)}R without its five best stocks, resting on two quarters of change, one carrying {psf_q[2]}% of the fills; "
  f"crossed with a history of big moves it lost {s(PSC['net_per_trade'],3)}R per trade over {PSC['trades']} fills (section 20); its newly-liquid share was not measured.")
w(f"19. **The later studies add no edge.** The follow-up tests found no support for any of their three ideas; one insider cell had too few fills to read (section 20). Riding the wave: {RWG['fdr']['cells_q_le_0.10']} of {RWG['fdr']['cells_tested']} entry, stop and exit cells survive the many-tests correction, "
  f"{len(RWG['fdr']['candidates_for_forward_paper'])} {'meets' if len(RWG['fdr']['candidates_for_forward_paper']) == 1 else 'meet'} the support rule (section 21). The corrected price loader changes {CF_TIER_CHANGES} tiers or verdicts across the four result files (section 22). "
  f"A stock in a strong group has {lx(RG_AMR['GROUP_STRONG']['x20_lift_vs_STR'])} the big-move odds of same-strength stocks, and {'no' if not RG_OK else len(RG_OK)} group cell earns R beyond same-strength stocks with a range clear of zero (section 23).")
w(f"20. **A recurring trap: rules that count first entries over-sample stocks that have just joined the liquid list,** and those have usually already run: {TRAP_TXT}. "
  f"Traded, they lose. They carried part of the insider lead and the registered group-strength candidates (section 24). Every future first-entry study reports their share and a seasoned-versus-seasoned control.")
w("")

# ======================= 2. Audit =======================
pass1_e = txg(r"pass 1 (\d+)/(\d+) checks; final pass (\d+)/(\d+)")
p4 = txg(r"\*\*Pass 4: (\d+) of (\d+) PASS")
r1_audit = txg(r"own plain loops, imports neither asym_core nor asym_map; (\d+) of (\d+) checks PASS")
board_v1 = tx(r"board: (\d+) names, every one from a passing row")
v1_pass = txg(r"(\d+) of (\d+) tested rows pass the written rule")
r1edge = txg(r"IN_MOTION with a 5-session move of 20%\+ \(LOW3\): ([\d,]+) trades on (\d+) days, P\(\+3R\) ([\d.]+)%, day-weighted net \+([\d.]+)R \(\+([\d.]+) to \+([\d.]+)\)")
r1late = txg(r"late 40% \+([\d.]+)R on (\d+) days, q ([\d.]+)\. The other")
wording = txg(r'say "net HALF3_TRAIL (-[\d.]+)R vs (-[\d.]+)R a trade" but those are day-weighted means \(the table above it shows (-[\d.]+) vs (-[\d.]+) a trade\); "(-[\d.]+)R a trade" for the average stock is also day-weighted \((-[\d.]+) a trade\)')
silver = txg(r"traded silver funds (\d+) times \(-Rs ([\d,]+)\)")
missed = tx(r"\*\*missed ten funds\*\*: ([A-Z0-9, ]+)\.")
flags = txg(r"Pass 1 flagged ([\d,]+) of ([\d,]+) results flags")
r1_tight = txg(r"tightest 3-day span \(under 0\.8 normal days\): ([\d,]+) trades, P\(\+3R\) ([\d.]+)%, stopped within 3 sessions ([\d.]+)%, net HALF3_TRAIL (-[\d.]+)R a trade")
r1_str = txg(r"strength 95\+: net \+([\d.]+)R \((-[\d.]+) to \+([\d.]+)\), excess \+([\d.]+)R with a placebo excess of \+([\d.]+)R")
aud_boot = txg(r"Own block bootstrap \+([\d.]+) to \+([\d.]+) \(claimed \+([\d.]+) to \+([\d.]+)\)")
hours4 = tx(r"the audit counted (\d+); that count is not stored", MDE)
infy = AM["universe"]["infy"]
fc = AM["universe"]["fund_counts_by_clause"]
br2 = AM["before_round3_fund_screen"]
bf1 = AM["before_fund_symbol_fix"]["base"]

w("## 2. Audit: what was wrong along the way, and what it changed")
w("")
w("Each study was recomputed by an independent agent with its own code, which imports none of the builder's study scripts "
  "(`tools/research/asym_audit.py`, `tools/research/explosion_audit.py`, `tools/research/combo_audit.py`). Where the audit found an error, the code was fixed, the study re-run and the audit repeated. "
  "The history below is from the dated entries in `TASKS.md` and from the result files.")
w("")
w("**Study 1, the asymmetry map** (audit result by pass, from `TASKS.md`: first round "
  f"{r1_audit[0]} of {r1_audit[1]} checks; second and third passes blocked the release; fourth pass {p4[0]} of {p4[1]}).")
w("")
w(f"- *The first pass rule was too loose.* It let {v1_pass[0]} of {v1_pass[1]} tested rows pass, and {board_v1} names onto a board, on beating the average stock plus an average above the zero line "
  f"with no range required; only one of them had its own result clear of zero. The rule was tightened (rule v2, section 3): to be called EDGE a row must make money on its own, with a range above zero, "
  f"on 20+ late days and in 8+ separate market episodes. Rows that only beat the average stock are now called LEAD and the board lists none of their names "
  f"({n(BD['lead']['names_in_lead_rows_tonight'])} names sat under LEAD rows on 13 Nov: too broad to be a list).")
w(f"- *Averages over days had been quoted as \"per trade\".* `TASKS.md` records that the first report said \"{wording[0]}R vs {wording[1]}R a trade\" for the tightness "
  f"comparison, which were per-day averages (per trade they were {wording[2]} vs {wording[3]}), and \"{wording[4]}R a trade\" for the average stock "
  f"(per trade {wording[5]}). Every figure below says which average it is.")
w(f"- *Funds were in the universe.* An index fund moves with its index and is not a stock pick. Round 1 removed cash funds by their tiny daily range "
  f"({n(AM['universe']['fund_like_excluded_stock_days_in_window'])} stock-days). The first re-audit found that the next screen (matching names such as ETF or BEES) "
  f"missed ten index and silver funds ({missed}); `TASKS.md` records that the leader portfolio had traded silver funds {silver[0]} times (-Rs {silver[1]}) and SMALLCAP "
  f"was on the board. A correlation rule was added; at its first setting it caught Infosys (correlation {f(infy['corr'],4)} with an IT fund) and was tightened, "
  f"before any result was seen, to {tx(r"changed it to ([\d.]+)", U['clause_c_history'])} with a turnover guard. The second re-audit found a defence fund (MODEFENCE) still on the LEAD list; a basket test was added. "
  f"The final screen is an exact list of {n(AM['universe']['excluded_symbols_total'])} tickers ({fc['b seed (in the store)']} named, {fc['c corr']} by correlation with a named fund, "
  f"{fc['d basket']} by the basket test).")
w(f"- *The portfolio headline was the best of ten start dates and rested on a few stocks.* LEADER_95's {s(L95['by_risk']['1.0%']['total_return_pct'],1)}% is its best start; "
  f"the ten starts run from {s(L95['start_dates']['return_min_pct'],1)}% to {s(L95['start_dates']['return_max_pct'],1)}%. Removing its top 3, 5 and 10 stocks was added (section 9).")
w(f"- *The release was blocked twice before passing on the third audit.* Pass 2: the ten missed funds. Pass 3: MODEFENCE. Pass 4: {p4[0]} of {p4[1]} checks equal, including "
  f"every lane's trades and ending equity to the rupee. The auditor's own bootstrap of the passing row gave +{aud_boot[0]} to +{aud_boot[1]}R per day against the "
  f"builder's +{aud_boot[2]} to +{aud_boot[3]} (`TASKS.md`): a different range, the same conclusion (clear of zero).")
w("")
w(f"**Study 2, the upper-circuit precursor study** (`TASKS.md`: first pass {pass1_e[0]}/{pass1_e[1]} numbers matched, and it flagged the problems below; final pass {pass1_e[2]}/{pass1_e[3]}).")
w("")
w("- *Lists were labelled \"pass\" while losing money.* The first rule asked only that a list beat the same order on a random stock. S4, S5, S6 and the learned top 20 were labelled PASS. "
  f"On their own, S4, S6 and the learned list lost money on the late evenings ({s(EV['S4']['own_net_pess_HALF3_per_day_late']['mean'],3)}, {s(EV['S6']['own_net_pess_HALF3_per_day_late']['mean'],3)} "
  f"and {s(EV['LEARNED_TOP20']['own_net_pess_HALF3_per_day_late']['mean'],3)}R per day), and S5's whole-window result {mr(EV['S5']['own_net_pess_HALF3_per_day_whole'],3)}R per day is not clear of zero. "
  "They are now BEATS RANDOM ONLY; a new tier, MAKES MONEY, requires the list's own result to be above zero on both windows. No list reaches it.")
w(f"- *The results sign was checked for look-ahead with timestamps.* The first audit pass flagged {flags[0]} of {flags[1]} results flags as filed after evening t "
  f"(`TASKS.md`), so the sign was rebuilt in three versions by when the filing became public. The strict version (filed after the close and by midnight, "
  f"{n(rv1['n'])} stock-days, {f(rv1['lift'])}x) is the headline; the broadest ({n(rv3['n'])} stock-days) gives {f(rv3['lift'])}x. The study report notes that the "
  f"broadest version also holds a few filings stamped during market hours (the audit counted {hours4}).")
w(f"- *The combined score's advantage was shown to be its stop width.* Against a control matched on risk size (added after the first results, as a check), the learned "
  f"top 20's late excess falls from {mr(EV['LEARNED_TOP20']['excess_late'],3)}R per day to "
  f"{mr(EV['LEARNED_TOP20']['risk_matched_excess_late_diagnostic_added_after_first_results'],3)}R.")
w(f"- *One slip was the auditor's own.* The auditor's count of results rows taken from the earningspulse source was one short of the builder's "
  f"{n(rv3['rows_from_earningspulse'])}, and the builder's figure stood. This was reported by the session that ran the audit; it is not written in the result files or in `TASKS.md`, so it could not be re-checked for this report.")
w("")
w(f"**Study 3, the combined-factor study** (`TASKS.md`: {c_audit[0]} checks passed, {c_audit[1]} failed; re-run for this update with the same result).")
w("")
w("- *Recomputed with its own code.* `tools/research/combo_audit.py` rebuilt the stages, the history of big moves, the delivery footprint, the base, right side and contraction, the insider and "
  "shareholding flags, the first-entry rule, the outcomes, both controls and the buy-stop with its own loops, and matched the study's figures.")
w(f"- *It probed the insider result hardest* (all from its `TASKS.md` entry). Filing times: {pi_late[0]} of {pi_late[1]} purchase filings ({pi_late[2]}%) are stamped at or after the 15:30 close; all are public "
  f"before the next open and orders start the next session, so there is no look-ahead, and moving them a full evening later still gives {pi_moved[0]} events, {pi_moved[1]}x against same-volatility stocks, "
  f"{pi_moved[2]} fills and +{pi_moved[3]}R per trade. Which rows count: market purchases of equity only. Stocks already moving: from the insider's trade to the evening the filing put the stock in the pool "
  f"it had risen a median of {pi_med_up}; {pi_up5}% of events had risen 5%+ and {pi_up10}% 10%+ (measured to the evening the stock entered the pool, which is often later than the filing; "
  f"superseded by the follow-up tests' registered measure to the filing evening, the first moment one could act: {PIR_TXT}, section 20). The {pi_lt5[0]} events that had not yet risen 5% still show {pi_lt5[2]}x against same-volatility stocks, "
  f"but only {pi_lt5[5]} fills. Months and markets: the explosion lift is {pi_month_lift[0]}x to {pi_month_lift[1]}x in every month, but fills come only from "
  f"{MONTHS.get(pi_months[0], pi_months[0])} to {MONTHS.get(pi_months[1], pi_months[1])} and {'none' if pi_fall == '0' else pi_fall} came in falling markets. Without the five best stocks: +{pi_wo5_aud}R per trade.")
w(f"- *It checked the same-volatility control is fair.* The combination's median normal day was {vol_fair[0]}% against {vol_fair[1]}% for its band-mates; against the 20 stocks with the nearest normal day "
  f"the lift is {vol_fair[2]}x, not lower. Putting all the tests into one many-tests family moves the insider pool's q from {q_one[0]} to {q_one[1]}: it keeps its tier.")
w("- *It found three things under-stated in the study's own report,* now fixed there (no number changed): the answer did not say in plain words that most of the combination's lift is volatility; "
  "the insider result was given without its already-moving share, its months and its absence of falling-market fills; and the base rule was worded as \"an advance of at least 25%\", where the code requires the "
  "low of the 60 sessions before the high to be at least 25% under it (an advance of about 33% or more).")
w(f"- *An earlier brief was wrong about the data.* It said the per-company shareholding file was not in this copy; it is (`shareholding.jsonl`, {sh_rows} rows), and the study used it as a labelled "
  "supplementary measure outside the tiers.")
w("")
w("What the corrections changed (before = the figure in the source named; after = the final file):")
w("")
w("| Result | Before | After | Source of the before figure |")
w("|---|---|---|---|")
w(f"| Average stock (stop under the last 3 days' low): trades | {n(bf1['NEXT_OPEN|LOW3']['n'])} | {n(bl3['n'])} | `asym_map.json` before_fund_symbol_fix |")
w(f"| Average stock: reaches +3R | {f(bf1['NEXT_OPEN|LOW3']['p_hit_pct']['3R'])}% | {f(bl3['p_hit_pct']['3R'])}% | same |")
w(f"| Average stock: net R per trade | {f(bf1['NEXT_OPEN|LOW3']['net_mean_r']['HALF3_TRAIL'],4)} | {f(bl3['net_mean_r']['HALF3_TRAIL'],4)} | same |")
w(f"| Rows passing the rule | {v1_pass[0]} (rule v1, first universe) | {AM['tiers']['EDGE']} (rule v2) | `TASKS.md`, 13 Nov |")
w(f"| The passing row: trades / days | {r1edge[0]} / {r1edge[1]} | {n(ER['n'])} / {ER['days']} | `TASKS.md`, 13 Nov |")
w(f"| The passing row: own net R per day | +{r1edge[3]} (+{r1edge[4]} to +{r1edge[5]}) | {mr(ER['day_net_mean_r_primary_exit'],3)} | `TASKS.md`, 13 Nov |")
w(f"| The passing row: late 40%, own net R per day | +{r1late[0]} | {s(ER['net_late']['mean'],3)} | `TASKS.md`, 13 Nov |")
w(f"| Same row before the final fund screen: own net R per day | {mr(br2['edge_row']['day_net_mean_r_primary_exit'],3)} | {mr(ER['day_net_mean_r_primary_exit'],3)} | `asym_map.json` before_round3_fund_screen |")
w(f"| Tiers EDGE / LEAD / NONE | {br2['tiers']['EDGE']} / {br2['tiers']['LEAD']} / {br2['tiers']['NONE']} | {AM['tiers']['EDGE']} / {AM['tiers']['LEAD']} / {AM['tiers']['NONE']} | same |")
w(f"| Tightest 3-day span: trades / stopped in 3 sessions / net R per trade | {r1_tight[0]} / {r1_tight[2]}% / {r1_tight[3]} | {n(tight['n'])} / {f(tight['stopped_within_3_pct'])}% / {s(tight['net_mean_r']['HALF3_TRAIL'],3)} | `TASKS.md`, 13 Nov |")
w(f"| Strength 95+: excess / placebo excess (placebo: section 6), R per day | +{r1_str[3]} / +{r1_str[4]} | {s(R['D|ALL|rs63|95..101|LOW3']['excess']['HALF3_TRAIL']['mean'])} / {s(R['D|ALL|rs63|95..101|LOW3']['placebo_excess']['mean'])} | `TASKS.md`, 13 Nov |")
w(f"| Names on the asymmetry board | {board_v1} | {len(BD['edge'])} edge names; LEAD counted, not listed | `TASKS.md`, 13 Nov |")
w(f"| Upper-circuit lists S4, S5, S6, learned top 20 | {EV['S5']['old_rule_label_superseded']} | {EV['S5']['label']} | `explosion_signs.json` old_rule_label_superseded |")
w(f"| Results sign used as the headline | broadest, {f(rv3['lift'])}x | strict, {f(rv1['lift'])}x | `explosion_signs.json` results_sign |")
w(f"| Learned top 20: late excess, R per day | {s(EV['LEARNED_TOP20']['excess_late']['mean'],3)} (plain control) | {s(EV['LEARNED_TOP20']['risk_matched_excess_late_diagnostic_added_after_first_results']['mean'],3)} (risk-matched) | `explosion_signs.json` verdict |")
w("")
w("Reading: the corrections all moved in one direction, toward less. Funds, loose labels and a lucky start date had each made the results look better than they are.")
w("")

# ======================= 3. What was measured =======================
w("## 3. What was measured")
w("")
w("| | Study 1: asymmetry map | Study 2: upper-circuit precursors |")
w("|---|---|---|")
w(f"| Data | NSE's public daily file, {AM['window']['store_first']} to {AM['window']['store_last']} ({AM['window']['sessions_in_store']} sessions) | the same file and store |")
w(f"| Window | signals {AM['window']['first_signal']} to {AM['window']['last_signal']} ({AM['window']['signal_days']} days), outcomes to {AM['window']['last_outcome_session']} | evenings {E['_meta']['split']['early'][:10]} to {E['_meta']['split']['late'][-10:]} ({EB['signal_days']} evenings), {n(EB['stock_days'])} stock-days |")
w(f"| Early / late split | first 60% / last 40% of signal days | early {E['_meta']['split']['early_days']} / late {E['_meta']['split']['late_days']} evenings |")
w(f"| Universe | liquid stocks (20-session median turnover Rs 5 crore+), minus {n(U['excluded_symbols_total'])} fund tickers | the same, plus price Rs 20+ |")
w("| Entry | next session's open | a buy-stop at the evening's high + 0.1% (fills only if the price trades through it) |")
w("| Stop | LOW3 = the lowest low of the last 3 sessions (main); also one normal day (ADR1) and others | the evening's low |")
w("| Stop limits | risk under 0.5 normal days widened to 0.5; over 2.5 normal days, no trade | the same |")
w("| Exit | HALF3_TRAIL: half sold at +3R, the rest trailed under the lowest low of the prior 5 sessions | the same |")
w(f"| Horizon | {AM['horizon_sessions']} sessions | the same |")
w(f"| Cost | {COST} of the entry round trip, counted in R | the same |")
w(f"| Zero line | {NULLN} driftless synthetic trades (section 4) | the same order on every universe stock that evening (the control) |")
w("")
w("A **normal day** is the stock's average daily range over 20 sessions. **Market state** is the share of liquid stocks above their 50-day average: "
  "60%+ rising, 40% or less falling, else choppy; an **episode** is an unbroken run of one state. **Stock types** (study 1): YOUNG listed within 120 sessions; "
  "BOUNCE 30%+ under its 120-session high with weak strength; IN_MOTION up 20%+ in 20 sessions or very strong above its 20-session high; NEAR_HIGH strong and "
  "within 3 normal days of that high; PULLBACK strong and further under; QUIET the rest. **Excess** = a row's average R minus the average liquid stock's "
  "on the same days, same entry, stop and exit.")
w("")
w(f"An **explosion** (study 2) is a next-day close at an inferred upper circuit at the 20% or 10% band, or a close 10%+ above the previous close. The daily file has no "
  f"band column, so a circuit is inferred: the close is within one tick of the high and the return within 0.15 points of +20%, +10% or +5%. Checked against NSE's "
  f"band list of 8 Nov for {E['uc_check']['vs_price_bands_2026_11_08']['sessions']}: {E['uc_check']['vs_price_bands_2026_11_08']['same']} inferred circuits had the listed band, "
  f"{E['uc_check']['vs_price_bands_2026_11_08']['different']} a different one, {E['uc_check']['vs_price_bands_2026_11_08']['no band (F&O)']} were F&O names with no band. "
  f"**Lift** = how many times the normal next-day explosion rate a group of stock-days shows; **recall** = the share of all explosions that sat in the group.")
w("")
w("**Pass rules, fixed before the results.** Study 1 (rule v2): **EDGE** = the row's own net R per day has a range above zero, AND its excess over the average stock has a "
  "range above zero, AND it survives a correction for testing many rows at once (BH q 0.10 or less), AND it holds on 20+ late days, AND it appears in 8+ market episodes. "
  "**LEAD** = beats the average stock only. **NONE** = the rest. Study 2: **MAKES MONEY** = the list's own net R per day has a range above zero on the late 40% AND the "
  "whole window, AND it beats the control, AND it survives the many-tests correction, AND it has 60+ late fills. **BEATS RANDOM ONLY** = beats the same order on a random "
  "stock; has not been shown to make money. **NOTHING** = the rest. Both studies take the pessimistic reading where daily bars cannot say which came first.")
w("")
inv = C["inventory"]
CM = C["_meta"]
w("**Study 3, the combined-factor study.**")
w("")
w("| | Study 3: combined factors |")
w("|---|---|")
w(f"| Window | first entries {oc['window']} ({oc['evenings']} evenings); {n(C['factors']['universe_stock_days'])} universe stock-days on {C['factors']['evenings']} evenings with a full outcome |")
w(f"| Why it is shorter | the 150-session line and its 40-session slope need 190 sessions of history, so the stage exists only from {CM['stage_line'].split('stage exists from ')[1].split(' ')[0]}; a first entry also needs 20 evenings before it |")
w("| Universe | the same liquid stocks and fund screen as study 2 |")
w("| Unit | the first entry: the first evening a stock is in the pool after at least 20 sessions out of it (one move is counted once) |")
w("| Outcomes, over 20 sessions | an explosion (as in study 2); a close 15%+ below the evening's close (a 15% fall); and a few volatility-neutral versions |")
w("| Controls | every universe stock on the same evening (\"any stock\"), and stocks in the same normal-daily-range band on the same evening (\"same volatility\") |")
w("| Entries | a standing buy-stop at the 20-session high + 0.1% for 10 sessions, stop at the lowest low of the 5 sessions before the fill; for base pools also a pivot buy-stop at the base high; also the next open |")
w(f"| Exit, horizon, cost | HALF3_TRAIL, 40 sessions, {COST} round trip; both entry-day bounds |")
w("")
w("Why the same-volatility control matters: a stock that moves 7% on a normal day reaches a 10% day far more easily than one that moves 2%. A pool that beats any stock but not stocks of the same daily range has "
  "found volatile stocks, not a useful combination.")
w("")
w("The seven yes-or-no factors, as the code defines them:")
w("")
w("- **Stage 1 or 2:** stage 1 = the close hugs a flat 150-session average; early stage 2 = the close is above a rising 150-session average for at most 60 sessions (later stage 2 = longer).")
w("- **High ADR:** the normal daily range is 4% or more.")
w("- **History of big moves (C3):** three or more days of +10% or more in the prior 250 sessions; *resting* adds: none in the last five sessions.")
w("- **Delivery footprint (PP):** two of three: 3+ up-closes on heavy delivery in 10 sessions; delivered share 5+ points above its earlier level; rupees per trade 1.25x its earlier level. A footprint in the tape, not a record of who bought.")
w("- **Base:** 15 to 120 sessions past the 120-session high, 8% to 40% under it, and the lowest low of the 60 sessions before that high at least 25% under the high (an advance of about 33% or more into it).")
w("- **Right-hand side (RHS):** inside a base, turned up off its low, back in the upper 40% of the base, above rising 20- and 50-session averages, with more volume on up days.")
w("- **Contraction (VCP2):** inside a base of 30+ sessions, the last 10-session range at most 0.75 of the one before, on volume under 0.8x the base's average, in the upper half of the base.")
w("")
w("Three measures of who is buying sit outside the seven: **PD**, an institution was a net bulk or block buyer in 60 sessions; **PI**, a promoter or insider market purchase was filed in 60 sessions; "
  "**PS_FII**, foreign holding rose in the latest quarterly shareholding filing (supplementary, not fixed in advance).")
w("")
w("| Institutional data in this copy | Rows | Covers | Use |")
w("|---|---|---|---|")
dl_ = inv["deals.jsonl"]
w(f"| bulk and block deals | {n(dl_['rows'])} ({dl_['client_class_rows']['FPI']} foreign, {dl_['client_class_rows']['MF']} mutual fund, {dl_['client_class_rows']['INSURANCE']} insurer, {dl_['client_class_rows']['BANK']} bank, {n(dl_['client_class_rows']['BROKER_PROP'])} broker desks) | {dl_['first']} to {dl_['last']} | PD, from {n(dl_['institutional_rows_used'])} institutional rows; no publication time |")
il_ = inv["insider.jsonl"]
w(f"| insider filings | {n(il_['rows'])}; {n(il_['market_purchases_used'])} market purchases | filed {il_['first_filed']} to {il_['last_filed']} | PI, by filing date |")
sh_ = inv["shareholding.jsonl"]
w(f"| per-company shareholding | {n(sh_['rows'])} in {len(sh_['quarters'])} quarters | published {sh_['first_published']} to {sh_['last_published']} | PS_FII, changes from the March 2026 quarter only |")
fp_ = inv["fpi_investment.jsonl"]
w(f"| market-level foreign flow | {n(fp_['rows'])} days | {fp_['first']} to {fp_['last']} | backdrop only |")
w(f"| market-level foreign and domestic cash | {inv['fiidii_cash.jsonl']['rows']} rows | {len(inv['fiidii_cash.jsonl']['dates'])} sessions | too short to use |")
w("")
w("Missing: deals and insider filings before 2026, shareholding before December 2025, a daily domestic-institution flow series, and a client list for the mixed deal classes.")
w("")
w("**Pass rules (study 3):** MAKES MONEY as in study 2, but on the buy-stop at the 20-session high, with the excess measured against same-volatility stocks and 8+ market episodes required. "
  "BEATS RANDOM ONLY = beats the same order on any stock. A pool with fewer than 60 first entries is \"cannot be judged\".")
w("")

# ======================= 4. Zero line & base rates =======================
w("## 4. The zero line and the base rates")
w("")
w(f"The measured null: {n(AM['null']['model']['trades'])} synthetic trades (normal day {f(AM['null']['model']['mean_range_pct'],3)}%, one price a minute) through the same code. Per trade.")
w("")
w("| Stop | reaches +2R | +3R | +5R | +8R | HALF3_TRAIL before cost | after cost |")
w("|---|---|---|---|---|---|---|")
th = null_low3["theory_pct"]
w(f"| theory (no drift) | {f(th['2R'])}% | {f(th['3R'],1)}% | {f(th['5R'])}% | {f(th['8R'])}% | 0 | |")
for nm, nl in (("ADR1 (one normal day)", null_adr1), ("LOW3 (last 3 days' low)", null_low3)):
    w(f"| {nm} | {f(nl['p_hit_pct']['2R'])}% | {f(nl['p_hit_pct']['3R'])}% | {f(nl['p_hit_pct']['5R'])}% | {f(nl['p_hit_pct']['8R'])}% | {s(nl['gross_mean_r']['HALF3_TRAIL'],3)} | {s(nl['net_mean_r']['HALF3_TRAIL'],3)} |")
w("")
w("Reading: with no drift a trade reaches +3R about one time in four and makes about nothing before cost; the cost alone takes about a tenth of R.")
w("")
w("A random liquid stock, bought at the next open on every evening (study 1's BASE):")
w("")
w("| Stop | trades | median risk | reaches +3R | stopped in 3 sessions | net R per trade | net R per day |")
w("|---|---|---|---|---|---|---|")
for key, nm in (("NEXT_OPEN|ADR1", "one normal day"), ("NEXT_OPEN|LOW3", "last 3 days' low"), ("NEXT_OPEN|ADR15", "1.5 normal days"),
                ("NEXT_OPEN|DAYLOW", "the evening's low"), ("NEXT_OPEN|MID", "the evening's midpoint")):
    b = BASE[key]
    w(f"| {nm} | {n(b['n'])} | {f(b['median_risk_pct'],2)}% | {f(b['p_hit_pct']['3R'])}% | {f(b['stopped_within_3_pct'])}% | {s(b['net_mean_r']['HALF3_TRAIL'],3)} | {s(b['day_weighted_net_mean_r']['HALF3_TRAIL'],3)} |")
w("")
w(f"Study 2's control (a buy-stop above the evening's high on every universe stock, late 40%): {n(ctl_late['orders'])} orders, {f(ctl_late['fill_share_pct'],1)}% filled, "
  f"{s(ctl_late['net_pess_HALF3_TRAIL_per_trade'],3)}R per trade (pessimistic) to {s(ctl_late['net_opt_HALF3_TRAIL_per_trade'],3)}R (optimistic).")
w("")
w("Reading: in this window the average stock did worse than the zero line, and the tighter the stop, the more it lost in R. Every \"excess\" below is measured against that losing base.")
w("")

# ======================= 5. 18 cells =======================
w("## 5. Stock types by market state, in R (LOW3 stop)")
w("")
w("| Type | Market | tier | trades | reaches +3R | own net R per trade | own net R per day (range) | excess per day (range) | late 40% own net per day |")
w("|---|---|---|---|---|---|---|---|---|")
for typ in ("YOUNG", "BOUNCE", "IN_MOTION", "NEAR_HIGH", "PULLBACK", "QUIET"):
    for st in ("rising", "choppy", "falling"):
        r = R[f"B|{typ}|{st}|LOW3"]
        late = r["net_late"]
        late_s = s(late["mean"]) + (f" (only {late['days']} days)" if late["days"] < 20 else "")
        w(f"| {typ} | {st} | {r['tier']} | {n(r['n'])} | {f(r['p_hit_pct']['3R'])}% | {s(r['net_mean_r']['HALF3_TRAIL'],3)} | {mr(r['day_net_mean_r_primary_exit'])} | {mr(r['excess']['HALF3_TRAIL'])} | {late_s} |")
w("")
w(f"Reading: no type makes money on its own in any market state with a range above zero. Strong stocks near their high (NEAR_HIGH) beat the average stock in rising and choppy "
  f"markets but still lose in R; QUIET stocks, the most common type, lose more than average everywhere. The falling-market late figures rest on {R['B|YOUNG|falling|LOW3']['net_late']['days']} days.")
w("")

# ======================= 6. Tightness & traits =======================
w("## 6. Tightness, risk size and the other traits, in R")
w("")
w("**Last 3 days' span in normal days (small = tight), all liquid stocks, LOW3 stop**")
w("")
w("| Span | tier | trades | median risk | reaches +3R | stopped in 3 sessions | net R per trade | net R per day | excess per day (range) |")
w("|---|---|---|---|---|---|---|---|---|")
for lo_, hi_, lab in (("0", "0.8", "under 0.8"), ("0.8", "1", "0.8 to 1"), ("1", "1.3", "1 to 1.3"), ("1.3", "1.8", "1.3 to 1.8"), ("1.8", "99", "1.8 and up")):
    r = R[f"D|ALL|coil3|{lo_}..{hi_}|LOW3"]
    w(f"| {lab} | {r['tier']} | {n(r['n'])} | {f(r['median_risk_pct'],3)}% | {f(r['p_hit_pct']['3R'])}% | {f(r['stopped_within_3_pct'])}% | {s(r['net_mean_r']['HALF3_TRAIL'],3)} | {s(r['day_weighted_net_mean_r']['HALF3_TRAIL'],3)} | {mr(r['excess']['HALF3_TRAIL'])} |")
w("")
w("Reading: a tight stock gives a small stop, but the small stop is hit sooner and pays more cost in R, and the tight stock does not reach +3R more often. Small risk does not turn into asymmetry.")
w("")
w("**Stop distance (LOW3) under the signal close, %, all liquid stocks**")
w("")
w("| Stop distance | tier | trades | reaches +3R | stopped in 3 sessions | net R per trade | excess per day (range) | excess before cost |")
w("|---|---|---|---|---|---|---|---|")
for lo_, hi_, lab in (("0", "1.5", "under 1.5%"), ("1.5", "3", "1.5 to 3%"), ("3", "4.5", "3 to 4.5%"), ("4.5", "6", "4.5 to 6%"), ("6", "9", "6 to 9%"), ("9", "100", "9% and up")):
    r = R[f"D|ALL|risk_low3_pct|{lo_}..{hi_}|LOW3"]
    w(f"| {lab} | {r['tier']} | {n(r['n'])} | {f(r['p_hit_pct']['3R'])}% | {f(r['stopped_within_3_pct'])}% | {s(r['net_mean_r']['HALF3_TRAIL'],3)} | {mr(r['excess']['HALF3_TRAIL'])} | {s(r['excess_gross_primary_exit']['mean'])} |")
w("")
w("Reading: wide stops lose less in R per trade (the widest even show a small gain), mostly because the cost is a smaller share of a wide stop (the excess before cost is near zero). Any list of wide-stop names will look better than average for that reason alone.")
w("")
w("**The traits that do beat the average stock, and the placebo** (placebo = the same stocks' trades started 60 sessions before the signal: a trait built only from the last few days should show about zero there)")
w("")
w("| Row | tier | trades | own net R per day (range) | excess per day (range) | placebo excess per day |")
w("|---|---|---|---|---|---|")
for rid, lab in (("D|IN_MOTION|ret5_pct|20..999|LOW3", "in motion, 5-session move 20%+"), ("D|ALL|ret5_pct|20..999|LOW3", "any stock, 5-session move 20%+"),
                 ("D|ALL|rs63|95..101|LOW3", "strength rank 95+ (63 sessions)"), ("D|NEAR_HIGH|rs63|95..101|LOW3", "near high, strength 95+"),
                 ("D|IN_MOTION|below_adr|-99..-0.5|LOW3", "in motion, above its 20-session high"), ("D|NEAR_HIGH|theme_hot_other|1..2|LOW3", "near high, one theme peer up 5%+")):
    r = R[rid]
    w(f"| {lab} | {r['tier']} | {n(r['n'])} | {mr(r['day_net_mean_r_primary_exit'])} | {mr(r['excess']['HALF3_TRAIL'])} | {mr(r['placebo_excess'])} |")
w("")
rs95 = R["D|ALL|rs63|95..101|LOW3"]
w(f"Reading: among these, a recent sharp move is the trait whose placebo is near zero. Strength 95+ shows a placebo excess of {s(rs95['placebo_excess']['mean'])}R per day against a real "
  f"{s(rs95['excess']['HALF3_TRAIL']['mean'])}: strength is measured over the past 63 sessions, so the placebo selects stocks by their past result and cannot clear it of that bias.")
w("")

# ======================= 7. Rules & lists =======================
w("## 7. The existing rules and lists, in R")
w("")
w("The tool's existing rule sets and the stalk list, each with its own stop.")
w("")
w("| Rule or list | tier | trades | median risk | reaches +3R | own net R per trade | own net R per day (range) | excess per day (range) |")
w("|---|---|---|---|---|---|---|---|")
for rid, lab in (("C|IGN|own:MID", "IGN (ignition day)"), ("C|GATED|own:MID", "GATED (ignition through the gates)"), ("C|A_CORE|own:MID", "A_CORE"),
                 ("C|A_GROUP|own:MID", "A_GROUP"), ("C|ENGINE_B|own:CL15", "ENGINE_B"), ("C|AVWAP|own:LOW5P", "AVWAP"),
                 ("C|A_CORE|STRONG_START|MID", "A_CORE, bought at the next close after a strong start"),
                 ("C|STALK_TOP12|LOW3", "stalk list, top 12 each evening"), ("C|STALK_FIRE|LOW3", "stalk-listed names on the day they fire")):
    r = R[rid]
    w(f"| {lab} | {r['tier']} | {n(r['n'])} | {f(r['median_risk_pct'],2)}% | {f(r['p_hit_pct']['3R'])}% | {s(r['net_mean_r']['HALF3_TRAIL'],3)} | {mr(r['day_net_mean_r_primary_exit'])} | {mr(r['excess']['HALF3_TRAIL'])} |")
w("")
w("Reading: none of the existing rules or lists makes money on its own. Four beat the average stock (LEAD); the stalk list's top 12 does not even reach LEAD.")
w("")

# ======================= 8. EDGE row =======================
hz = EROB["horizon"]
cs = EROB["cost"]
bs = EROB["by_state"]
ep = EROB["by_episode"]
st = EROB["stops"]
w("## 8. What passed the pre-set rule, and how fragile it was")
w("")
w(f"The one EDGE row before the 16 Nov correction (LEAD after it, once stocks newly on the liquid list are removed; section 25): an IN_MOTION stock whose 5-session move is 20%+, bought at the next open, LOW3 stop. {n(ER['n'])} trades, {n(ER['stocks'])} stocks, {ER['days']} days, "
  f"{ER['episodes']} episodes; median risk {f(ER['median_risk_pct'],3)}% of the entry; reaches +3R {f(ER['p_hit_pct']['3R'])}%; own net {mr(ER['day_net_mean_r_primary_exit'],3)}R per day, "
  f"{s(ER['net_mean_r']['HALF3_TRAIL'],3)}R per trade; excess {mr(ER['excess']['HALF3_TRAIL'],3)}R per day; late 40% own net {s(ER['net_late']['mean'],3)}R per day on {ER['net_late']['days']} days.")
w("")
w("| Test | Result |")
w("|---|---|")
w(f"| Five best stocks' share of gross R | {f(conc['top_5_stocks_share_of_total']*100,1)}% ({', '.join(conc['top_5_stocks'])}) |")
w(f"| Without those five | {s(conc['net_mean_r_per_trade_without_top_5_stocks'],4)}R per trade; {mr(conc['net_mean_r_per_day_without_top_5_stocks'],3)}R per day |")
w(f"| Best 5% of trades' share of gross R | {f(conc['top_5pct_share_of_total']*100,1)}% (the other trades lost in total) |")
w(f"| Horizon 40 vs 80 sessions (same {n(hz['40']['trades'])} trades): reaches +10R | {f(hz['40']['p_hit_pct']['10R'])}% vs {f(hz['80']['p_hit_pct']['10R'])}% |")
w(f"| Horizon 40 vs 80: net R per trade | {s(hz['40']['net_mean_r_per_trade']['HALF3_TRAIL'],3)} vs {s(hz['80']['net_mean_r_per_trade']['HALF3_TRAIL'],3)} |")
w(f"| Cost 0.20% / 0.40% / 0.60%: own net R per day | {s(cs['0.20%']['own_net_r']['mean'],3)} / {s(cs['0.40%']['own_net_r']['mean'],3)} / {s(cs['0.60%']['own_net_r']['mean'],3)} |")
w(f"| Rising market: own net R per day ({bs['rising']['days']} days) | {mr(bs['rising']['own_net_r'])} |")
w(f"| Choppy market ({bs['choppy']['days']} days) | {mr(bs['choppy']['own_net_r'])} |")
w(f"| Falling market ({bs['falling']['days']} days) | {mr(bs['falling']['own_net_r'])} |")
w(f"| Episodes with a positive excess | {f(ep['share_with_positive_excess_pct'],1)}% of {ep['episodes']} |")
w(f"| Excess without the best episode | {mr(ep['excess_without_best_episode'])}R per day |")
w(f"| Same signals with a one-normal-day stop (ADR1): own net R per day | {mr(st['ADR1']['day_net_mean_r_primary_exit'])} |")
w("")
w("Reading: the row survives cost changes and losing its best episode, but not losing its five best stocks, and inside any one market state its own result is not clear of zero. "
  "With a different stop the same signals make about nothing. A longer horizon finds more very large winners but barely changes the average. It passes a rule set before the result, and it rests on five stocks in one 15-month window.")
w("")

# ======================= 9. Portfolio =======================
w(f"## 9. Can it be traded on {LAKH}")
w("")
w(f"A simulation of a real account: start Rs {inr(P['_meta']['start_equity'])}, at most 2 new positions a day and 8 open, risk 1% of equity a trade, names ranked by strength, "
  f"exit HALF3_TRAIL, cost 0.20% on every buy and every sale. Signals {P['_meta']['signals']}, marked to {bench['marked_to']}. Control: the same rules on random names, "
  f"{ctrl1['runs']} runs. Every rupee figure is one simulated path through one 15-month window.")
w("")
w("| Lane | tier of its row | return | max drawdown | trades | win rate | net R per trade | closed by the 40-session limit | random runs it beat |")
w("|---|---|---|---|---|---|---|---|---|")
for nm, L in (("MOTION_20 (the EDGE row)", M20), ("LEADER_95 (strength 95+)", L95), ("NEARHIGH_95 (near high, strength 95+)", NH95)):
    b = L["by_risk"]["1.0%"]
    w(f"| {nm} | {list(L['tiers'].values())[0]} | {s(b['total_return_pct'],1)}% | {f(b['max_drawdown_pct'])}% | {b['trades']} | {f(b['win_rate_pct'],1)}% | {s(b['expectancy_r_net'],3)} | {f(b['closed_by_40_session_limit_pct'],1)}% (mean {s(b['closed_by_40_session_limit_mean_r_net'],2)}R) | {f(b['vs_control']['end_equity_percentile'],1)}% |")
w(f"| Random-pick control (median of {ctrl1['runs']}) | | Rs {inr(ctrl1['end_equity_pct']['50'])} end | {f(ctrl1['max_drawdown_pct']['50'])}% | | | {s(ctrl1['mean_expectancy_r_net'],3)} | | grew in {f(ctrl1['share_of_runs_that_grew_pct'],1)}% (second set {f(ctrl1['second_seed_set']['share_of_runs_that_grew_pct'],1)}%) |")
w(f"| Hold all {bench['names']} names, equal weight | | {s(bench['total_return_pct'],2)}% | {f(bench['max_drawdown_pct'])}% | | | | | |")
w("")
w("| Lane | ten start dates: min / median / max | starts that beat holding the market | without top 3 stocks | without top 5 | without top 10 |")
w("|---|---|---|---|---|---|")
for nm, L in (("MOTION_20", M20), ("LEADER_95", L95), ("NEARHIGH_95", NH95)):
    sd = L["start_dates"]
    w(f"| {nm} | {s(sd['return_min_pct'],1)}% / {s(sd['return_median_pct'],1)}% / {s(sd['return_max_pct'],1)}% | {sd['starts_beating_buy_and_hold']} of 10 | {s(L['without_top3_stocks']['return_pct'],1)}% | {s(L['without_top5_stocks']['return_pct'],1)}% | {s(L['without_top10_stocks']['return_pct'],1)}% |")
w("")
w(f"Reading: the random-pick control shows the stop-and-trail mechanics alone lose money in this window. MOTION_20 and NEARHIGH_95 are not shown to beat simply holding the market once "
  f"their three best stocks are set aside. LEADER_95 still ends above it without its top three ({s(L95['without_top3_stocks']['return_pct'],1)}% against {s(bench['total_return_pct'],1)}%), "
  f"but {s(L95['without_top5_stocks']['return_pct'],1)}% without its top five and {s(L95['without_top10_stocks']['return_pct'],1)}% without its top ten; it is built on a LEAD row, not an edge.")
w("")

# ======================= 10. Explosive days =======================
bk = EB["by_kind"]
sh = EB["by_shape"]
w("## 10. Explosive days: how many, what kind, how reachable")
w("")
w(f"{n(EB['explosions_next_day'])} next-day explosions on {n(EB['stock_days'])} stock-days ({f(EB['p_explosion_next_day_pct'],3)}%), in {EB['distinct_stocks']} distinct stocks; "
  f"{EB['stocks_with_5plus_explosions']} stocks exploded 5+ times and {f(EB['serial_repeat_within_5_sessions']['share_pct'],1)}% of explosions came within 5 sessions of an earlier one in the same stock.")
w("")
w("| Kind or shape | Count | Share |")
w("|---|---|---|")
for k in ("UC20", "UC10", "BIG10 not at a band"):
    lab = {"UC20": "upper circuit, 20% band", "UC10": "upper circuit, 10% band", "BIG10 not at a band": "10%+ close, not at a band"}[k]
    w(f"| {lab} | {n(bk[k]['count'])} | {f(bk[k]['share_pct'],1)}% |")
w(f"| RUN: opened under 3% up and ran during the day | {n(sh['RUN']['count'])} | {f(sh['RUN']['share_pct'],1)}% |")
w(f"| MIXED: opened 3 to 5% up | {n(sh['MIXED']['count'])} | {f(sh['MIXED']['share_pct'],1)}% |")
w(f"| GAP: opened 5%+ up | {n(sh['GAP']['count'])} | {f(sh['GAP']['share_pct'],1)}% |")
w(f"| locked at one price all session | {EB['locked_all_session']['count']} | {f(EB['locked_all_session']['share_pct'],1)}% |")
w("")
w("| Market state | Evenings | Explosions a day | RUN or MIXED a day |")
w("|---|---|---|---|")
for k, v in EB["by_state"].items():
    w(f"| {k} | {v['days']} | {f(v['explosions_a_day'])} | {f(v['run_or_mixed_a_day'])} |")
w("")
w(f"How reachable: {f(reach['b_buy_stop_on_every_stock_price_reached_pct'],1)}% traded through the previous day's high + 0.1% on a session that was not locked; "
  f"{f(reach['b_with_order_placed_risk_ceiling_pct'],1)}% once orders with too wide a stop are dropped; {f(reach['b_with_gap_skip_pct'],1)}% also skipping opens 4%+ above the trigger. "
  f"Larger stocks (Rs 25 crore+ turnover) hold {f(EB['larger_tier']['share_of_stock_days_pct'],1)}% of stock-days but {f(EB['larger_tier']['share_of_all_explosions_pct'],1)}% of explosions.")
w("")
w("Reading: an explosive day comes in every market state, most of them start as a normal open and run, and a buy-stop reaches nearly all of them. Reaching them is not the problem; picking them is.")
w("")

# ======================= 11. Signs =======================
w("## 11. Signs the evening before")
w("")
w(f"Normal rate {f(EB['p_explosion_next_day_pct'],3)}% a stock-day. A large lift on a rare group is a curiosity, not a tool: read the size column with it.")
w("")
w("| Sign the evening before | Size (share of stock-days) | Next-day rate | Lift | Lift, RUN or MIXED days only | Recall |")
w("|---|---|---|---|---|---|")
picks = [("ret_today", "10+", "up 10%+ today"), ("results_v1", "(i)*", "results filed after the close, by midnight (strict)"),
         ("top5_2x", "yes", "closed in the top 5% of its range on 2x+ volume"), ("uc_today", "yes", "today was an inferred upper circuit"),
         ("ret5", "20+", "5-session move 20%+"), ("ret20", "40+", "20-session move 40%+"), ("n10_60", "3+", "3+ days of 10%+ in the prior 60 sessions"),
         ("adr", "6.5-9", "normal day 6.5 to 9%"), ("since10_split", "2-5 sessions ago", "last 10%+ day 2 to 5 sessions ago"),
         ("vol_x", "4+", "volume 4x+ its 50-session median"), ("deliv_z", "2+", "delivered quantity far above its own normal (z 2+)"),
         ("pocket", "yes", "pocket pivot today")]
for sg, bl, lab in picks:
    b = binrow(sg, bl)
    w(f"| {lab} | {f(b['share_of_stock_days_pct'],2)}% | {f(b['p_pct'],2)}% | {f(b['lift'],2)}x | {f(b['lift_run_mixed'],2)}x | {f(b['recall_pct'],1)}% |")
w("")
w("Reading: the strongest signs are a results filing and a big day that has just happened; both are rare (around 1% of stock-days or less) and each holds under a tenth of the explosions. Heavy volume is common and holds a fifth.")
w("")
w("**The results sign in three versions** (by when the filing became public):")
w("")
w("| Version | Stock-days | Explosions | Lift | Lift, RUN or MIXED only | Recall | Explosions that opened 5%+ up | Lift without earningspulse rows |")
w("|---|---|---|---|---|---|---|---|")
for lab, rv in (("(i) filed after the close and by midnight (headline)", rv1), ("(ii) also filed on a holiday before the next session", rv2), ("(iii) every filing public before the next open", rv3)):
    w(f"| {lab} | {n(rv['n'])} | {rv['explosions']} | {f(rv['lift'])}x | {f(rv['lift_run_mixed'])}x | {f(rv['recall_pct'],1)}% | {rv['flagged_explosions_gapped_5pct']} ({n(rv['flagged_explosions_gapped_5pct_share_pct'])}%) | {f(rv['lift_without_earningspulse_rows'])}x |")
fil = RS["explosions_with_a_filing_in_sessions_d-2..d+1"]
w("")
w(f"Reading: results are the strongest single sign, but about half of those explosions gap at the open and cannot be bought below it; counting only days that can be bought, the lift roughly halves. "
  f"About a fifth of all explosions are results-driven: {fil['count']} of {n(fil['of'])} ({f(fil['share_pct'],1)}%) had a filing within two sessions before to one after.")
w("")
b_6to20 = binrow("since10_split", "6-20")
b_none = binrow("since10_split", "none")
w("**Sessions since the last 10%+ day** (first built as one '1-5' group that included today's own 10%+ day; split on audit)")
w("")
w("| Bin | Size | Lift | Recall |")
w("|---|---|---|---|")
for lab, b in (("today", b_today), ("2 to 5 sessions ago", b_2to5), ("6 to 20", b_6to20), ("never in the prior 250 sessions", b_none)):
    w(f"| {lab} | {f(b['share_of_stock_days_pct'],2)}% | {f(b['lift'],2)}x | {f(b['recall_pct'],1)}% |")
w("")
w("Reading: a stock that exploded recently is likelier to explode again, and the effect fades over weeks; half of all stock-days had no 10%+ day in a year and they rarely explode.")
w("")
w("**Compression and dry-up** (the coiled-spring idea)")
w("")
w("| Sign | Stock-days | Explosions | Lift |")
w("|---|---|---|---|")
for k, v in comp.items():
    w(f"| {k} | {n(v['n'])} | {v['explosions']} | {f(v['lift'],2)}x |")
sp = binrow("spread5", "tightest third")
w(f"| last 5 closes in the tightest third of the evening | {f(sp['share_of_stock_days_pct'],1)}% of stock-days | | {f(sp['lift'],2)}x |")
s7 = E["stacks"]["S7"]["whole"]
w("")
w(f"Reading: compression and dry-up LOWER the next-day explosion rate; these are common conditions (from {n(comp[VOL3HALF]['n'])} to {n(comp['narrowest range of 7']['n'])} stock-days each), so this is not a small-sample result. "
  f"The dry-up-at-the-high list (S7) had no explosion in {n(s7['names'])} names, which by itself is not evidence (`TASKS.md`: P = {tx(r"\(P = ([\d.]+) at the base rate\)")} at the normal rate).")
w("")
w("**Group sympathy** (other members of the same theme)")
w("")
w("| Sign | Bin | Size | Lift | Recall |")
w("|---|---|---|---|---|")
for sg, bl, lab in (("theme_up5_other", "1", "peers up 5%+ today"), ("theme_up5_other", "3-4", "peers up 5%+ today"), ("theme_up5_other", "5+", "peers up 5%+ today"),
                    ("theme_expl_other", "1", "peers that exploded today"), ("theme_expl_other", "2+", "peers that exploded today")):
    b = binrow(sg, bl)
    w(f"| {lab} | {bl} | {f(b['share_of_stock_days_pct'],2)}% | {f(b['lift'],2)}x | {f(b['recall_pct'],1)}% |")
w(f"| sympathy list S3 (a peer exploded, the stock rose under 3%), late | | | {f(E['stacks']['S3']['late']['lift']['lift'],2)}x | {f(E['stacks']['S3']['late']['recall_pct'],1)}% |")
w("")
w(f"Reading: one exploding peer barely moves the odds ({f(binrow('theme_expl_other','1')['lift'],2)}x); two or more raise them ({f(binrow('theme_expl_other','2+')['lift'],2)}x) but happen on "
  f"{f(binrow('theme_expl_other','2+')['share_of_stock_days_pct'],2)}% of stock-days, and the sympathy list itself did not beat chance. About {f(binrow('theme_up5_other','n/a')['share_of_stock_days_pct'],1)}% of stock-days have no theme in the map, so this sign is also thin.")
w("")

# ======================= 12. Lists =======================
w("## 12. Lists fixed in advance, and the combined score")
w("")
w("Eight lists were written down before the results (S1 to S8); a ninth, the learned top 20, combines fourteen signs with weights fitted on the first 60% of evenings only. Late 40% of evenings.")
w("")
w("| List | Rule (short) | Names a day | Right next day | Lift (range) | Recall | Tier | Own net R per day (range) | Excess over control per day | Excess vs risk-matched control |")
w("|---|---|---|---|---|---|---|---|---|---|")
short = {"S1": "coiled spring near the high", "S2": "repeat exploder resting", "S3": "sympathy with an exploding peer", "S4": "delivery footprint near the high",
         "S5": "day two: up 7%+ on 3x volume, near the high", "S6": "pocket pivot in a base", "S7": "dry-up at the high", "S8": "past exploder near its trigger"}
for k in ("S1", "S2", "S3", "S4", "S5", "S6", "S7", "S8", "LEARNED_TOP20"):
    v = EV[k]
    lt = learned_late if k == "LEARNED_TOP20" else E["stacks"][k]["late"]
    w(f"| {k} | {short.get(k, 'learned score, top 20')} | {f(lt['names_a_day'],1)} | {f(lt['p_pct'],2)}% | {f(lt['lift']['lift'],2)}x {('(%.2f to %.2f)' % (lt['lift']['lo'], lt['lift']['hi']))} | {f(lt['recall_pct'],1)}% | {v['label']} | {mr(v['own_net_pess_HALF3_per_day_late'],3)} | {s(v['excess_late']['mean'],3)} | {s(v['risk_matched_excess_late_diagnostic_added_after_first_results']['mean'],3)} |")
w("")
w(f"Reading: two lists (S5 and the learned top 20) find explosions several times better than chance, and still no list makes money. The learned list held {f(learned_late['recall_pct'],1)}% of the day's "
  f"explosions ({learned_late['hits']} hits in {n(learned_late['names'])} names); its advantage over the control disappears once the control has the same stop width.")
w("")
w("**The day-two list (S5) by quarter of the signal**, whole window, net R per trade (pessimistic), trades in brackets; the control is the same order on every stock:")
w("")
qs = ("2025Q2", "2025Q3", "2025Q4", "2026Q1", "2026Q2", "2026Q3")
w("| List | " + " | ".join(qs) + " |")
w("|---|" + "---|" * len(qs))
for k in ("S5", "S4", "CONTROL_ALL"):
    bq = CAP[k]["take"]["whole"]["by_quarter_net_pess_HALF3_per_trade"]
    w(f"| {k} | " + " | ".join(f"{s(bq[q]['net'],3)} ({n(bq[q]['trades'])})" for q in qs) + " |")
plc = E["placebo"]["lists"]["S5"]["whole"]
w("")
w(f"Reading: S5's result is one strong quarter; the market itself (the control row) was also at its best in 2026Q2. S5's five best stocks ({', '.join(s5c_late['concentration']['top5_stocks'])}) carry "
  f"{f(s5c_late['concentration']['top5_gross_R'],1)}R of its {f(s5c_late['concentration']['total_gross_R_pess_HALF3'],1)}R total gain before cost on the late evenings; the placebo (same names, 60 sessions earlier) "
  f"reproduces {n(plc['placebo_share_of_signal_excess']*100)}% of its whole-window excess, so part of it is the kind of stock, not the timing.")
w("")

# ======================= 13. Buy-stop capture =======================
w("## 13. Can a buy-stop capture them")
w("")
w("The order placed the evening before: buy-stop at the high + 0.1%, stop at the low. Daily bars cannot tell whether the day's low came before or after the fill, so two bounds are given: "
  "pessimistic (a low under the stop on the fill day stops the trade) and optimistic (that low is ignored if the day closes at or above the entry). Late 40% of evenings.")
w("")
w("| List | Orders | Filled | Fill day was an explosion | Fill-day R, close vs entry: mean / median | Net R per trade: pessimistic / optimistic | Median risk | Trades risking under 5% |")
w("|---|---|---|---|---|---|---|---|")
for k in ("S2", "S4", "S5", "S6", "LEARNED_TOP20", "CONTROL_ALL"):
    c = CAP[k]["take"]["late"]
    fd = c["fill_day_R_close_vs_entry"]
    w(f"| {k} | {n(c['orders'])} | {f(c['fill_share_pct'],1)}% | {f(c['fill_day_explosion_pct'],1)}% | {s(fd['mean'],3)} / {s(fd['median'],3)} | {s(c['net_pess_HALF3_TRAIL_per_trade'],3)} / {s(c['net_opt_HALF3_TRAIL_per_trade'],3)} | {f(c['median_risk_pct'],2)}% | {f(c['share_risk_under_5pct'],1)}% ({n(c['trades_risk_under_5pct'])}) |")
w("")
w(f"Reading: the fill day itself returns about zero even for the best list: a buy-stop above the high buys at about that day's close. S5 fills on most orders, but almost every trade risks "
  f"more than 5% of the entry; it is a wide-stop trade, not a cheap entry into an upper circuit.")
w("")

# ======================= 14. Study 3: factors alone and in pairs =======================
w("## 14. Combining factors: each factor alone, and in pairs")
w("")
w("First entries over the whole study-3 window. \"Explosion\" = an explosion within 20 sessions; \"15% fall\" = a close 15%+ down within 20 sessions. Lift against any stock / against same-volatility stocks; ranges in brackets. The last column is the share of all the window's explosions whose stock was in the pool on one of the 10 evenings before.")
w("")
w("| Factor or pair | First entries | Explosion: any stock | Explosion: same volatility | 15% fall: any stock | 15% fall: same volatility | Share of the day's explosions it held beforehand |")
w("|---|---|---|---|---|---|---|")
SINGLE = (("STAGE12", "stage 1 or early stage 2"), ("S1", "stage 1"), ("S2E", "early stage 2"), ("S2L", "later stage 2"), ("C3", "history of big moves (3+ 10% days)"),
          ("C3R", "history of big moves, now resting"), ("PP", "delivery footprint"), ("ADR4", "normal day 4%+"), ("ADR5", "normal day 5%+"), ("BASE", "in a base"),
          ("RHS", "right-hand side of a base"), ("VCP2", "contraction in a base"), ("TIGHT3", "plain 3-day tightness"),
          ("PAIR_STAGE_CHAR", "stage + history of big moves"), ("PAIR_STAGE_PP", "stage + delivery footprint"), ("PAIR_CHAR_PP", "history of big moves + delivery footprint"))
for nm, lab in SINGLE:
    rc = C["recall"].get(nm)
    w(f"| {lab} | {n(CPO[nm]['n'])} | {lxr(cl(nm))} | {lxr(cl(nm, k='lift_matched'))} | {lx(cl(nm, 'fall20'))} | {lx(cl(nm, 'fall20', 'lift_matched'))} | {f(rc['share_pct'], 1) + '%' if rc else 'n/a'} |")
w("")
w(f"Reading: the history of big moves is the strongest single factor and still keeps an edge over same-volatility stocks ({lx(cl('C3', k='lift_matched'))}); stage adds nothing once volatility is matched, "
  f"high ADR is volatility by construction ({lx(cl('ADR4', k='lift_matched'))}), and nearly every factor that raises explosions also raises 15% falls against any stock.")
w("")

# ======================= 15. Study 3: the owner's combination and fuller pools =======================
w("## 15. The owner's combination and the fuller pools")
w("")
w("| Pool | First entries | Names on a median evening | Explosion: any stock | Explosion: same volatility | 15% fall: any stock | 15% fall: same volatility | Share of the day's explosions it held beforehand | Tier |")
w("|---|---|---|---|---|---|---|---|---|")
FULLP = (("OWNER_COMBO", "the owner's combination: stage 1 / early 2 + history of big moves, resting + delivery footprint"), ("OC_S2L", "the same with any stage 2"),
         ("OC_PDorPP", "the same with institutional deals or the footprint (short window)"), ("FULL_A", "stage 1/2 + ADR 4%+ + history of big moves + base + right side"),
         ("FULL_B", "FULL_A + delivery footprint (the owner's whole list)"), ("FULL_A_PN", "FULL_A within 5% of the base high"), ("FULL_VCP", "stage 1/2 + ADR 4%+ + history + base + contraction"))
for nm, lab in FULLP:
    rc = C["recall"].get(nm)
    w(f"| {lab} | {n(CPO[nm]['n'])} | {CPO[nm]['size']['names_per_evening']['median']:.0f} | {lxr(cl(nm))} | {lxr(cl(nm, k='lift_matched'))} | {lx(cl(nm, 'fall20'))} | {lx(cl(nm, 'fall20', 'lift_matched'))} | {f(rc['share_pct'], 1) + '%' if rc else 'n/a'} | {CTI[nm]['tier']} |")
plc_c = C["placebo"]["OWNER_COMBO"]["rates"]["x20"]
w("")
w(f"Reading: the owner's pool is small (about {oc['size']['names_per_evening']['median']:.0f} names an evening) and held only {f(C['recall']['OWNER_COMBO']['share_pct'], 1)}% of the window's explosions beforehand. "
  f"The same stocks measured 60 sessions earlier show {lx(plc_c['lift'])} against any stock and {lx(plc_c['lift_matched'])} against same-volatility stocks, so the timing adds nothing shown "
  f"(this placebo leans upward by construction: some of the 10% days that qualify a stock fall inside its window). {reentry[0]} of the {reentry[1]} first entries were stocks re-entering the universe.")
w("")

# ======================= 16. Study 3: does combining add anything =======================
w("## 16. Does combining add anything?")
w("")
w("A combination earns its place only if its whole range clears its strongest single part (for falls: its calmest part).")
w("")
w("| Pool | Outcome | Against | Pool lift (range) | Strongest part's lift | Verdict |")
w("|---|---|---|---|---|---|")
for nm in ("OWNER_COMBO", "PAIR_CHAR_PP", "FULL_A", "FULL_B"):
    it = C["interaction"][nm]
    for key, outc, ag in (("x20_lift", "explosion", "any stock"), ("x20_lift_matched", "explosion", "same volatility"), ("fall20_lift", "15% fall", "any stock")):
        if key in it:
            v = it[key]
            w(f"| {nm} | {outc} | {ag} | {lxr(v['pool'])} | {f(v['best_component'], 2)}x | {v['verdict']} |")
w("")
w("Lining up more of the seven factors (first entries at exactly k factors):")
w("")
w("| Factors on | First entries | Explosion: any stock | Explosion: same volatility | 15% fall: any stock |")
w("|---|---|---|---|---|")
for k in DOSE_K:
    w(f"| {k} | {n(CD[f'COUNT_{k}']['first_entry']['n'])} | {lxr(dose(k))} | {lxr(dose(k, kk='lift_matched'))} | {lxr(dose(k, 'fall20'))} |")
w("")
w("Reading: no combination beats its strongest part. More factors pick more volatile stocks: big moves and falls both rise against all stocks, while against same-volatility stocks the lift stays near 1.3x from four factors on.")
w("")

# ======================= 17. Study 3: contraction vs tightness =======================
w("## 17. Contraction and the right-hand side, beside plain tightness")
w("")
w("| Pool | First entries | Explosion: any stock | Explosion: same volatility | 15% fall: any stock | 15% fall: same volatility | Buy-stop: trades | Net R per trade | Median risk |")
w("|---|---|---|---|---|---|---|---|---|")
for nm, lab in (("TIGHT3", "plain 3-day tightness"), ("VCP2", "two contractions in a base"), ("VCP3", "three contractions in a base"), ("RHS", "right-hand side of a base"),
                ("BASE", "any base"), ("SETUP_BOTH", "base + right side + contraction")):
    b = cbs(nm)
    w(f"| {lab} | {n(CPO[nm]['n'])} | {lxr(cl(nm))} | {lxr(cl(nm, k='lift_matched'))} | {lx(cl(nm, 'fall20'))} | {lx(cl(nm, 'fall20', 'lift_matched'))} | {n(b['trades'])} | {s(b['net_per_trade'], 3)} | {f(b['median_risk_pct'], 2)}% |")
w("")
w(f"Reading: plain tightness does nothing over 20 sessions (and lowered next-day explosions to {f(comp['3-day span under 1 normal day']['lift'], 2)}x in study 2), while a contraction sequence inside a base "
  f"raises explosions against same-volatility stocks and lowers falls. The rare three-contraction version ({CPO['VCP3']['n']} first entries) is too thin to read. None of them makes money with a buy-stop.")
w("")

# ======================= 18. Study 3: traded =======================
w("## 18. Combining factors, traded: in R and on " + LAKH)
w("")
w("Standing buy-stop at the 20-session high (pessimistic and optimistic entry-day bounds); the next-open entry with the LOW3 stop for comparison. Whole window; per trade unless stated.")
w("")
w("| Pool | Orders | Filled | Trades | Net R per trade: pessimistic / optimistic | Net R per day (range) | Excess over same volatility, per day | Median risk | Risking under 5% | Without its top 5 stocks | Next open, net R per trade |")
w("|---|---|---|---|---|---|---|---|---|---|---|")
for nm in ("OWNER_COMBO", "C3R", "PP", "STAGE12", "FULL_A", "FULL_B", "RHS", "VCP2"):
    R0 = CPO[nm]["R"]["bs20"]["whole"]
    bp, bo = R0["pess"], R0["opt"]
    op = CPO[nm]["R"]["open"]["whole"]["pess"]
    w(f"| {nm} | {n(R0['orders']['orders'])} | {f(R0['orders']['fill_share_pct'], 1)}% | {n(bp['trades'])} | {s(bp['net_per_trade'], 3)} / {s(bo['net_per_trade'], 3)} | {mr(bp['net_per_day'], 3)} | "
      f"{mr(bp['excess_matched_per_day'], 3)} | {f(bp['median_risk_pct'], 2)}% | {f(bp['share_risk_under_5pct'], 1)}% | {s(bp['concentration']['net_per_trade_without_top5'], 3)} | {s(op['net_per_trade'], 3)} |")
fa_pv = CPO["FULL_A"]["R"]["pivot"]["whole"]["pess"]
fb_b = cbs("FULL_B")
oc_q = oc_b["by_quarter_net_per_trade"]
w("")
w(f"FULL_A with the pivot entry at its base high: {fa_pv['trades']} trades, {s(fa_pv['net_per_trade'], 3)}R per trade. The owner's combination by quarter of the signal (net R per trade, trades): "
  + "; ".join(f"{q} {s(v['net'], 3)} ({v['trades']})" for q, v in oc_q.items()) + ".")
w("")
w(f"Reading: the combination's small positive average rests on its five best stocks ({', '.join(oc_b['concentration']['top5_stocks'])}) and swings by quarter from "
  f"{s(min(v['net'] for v in oc_q.values()), 3)} to {s(max(v['net'] for v in oc_q.values()), 3)}R per trade; its stops are wide (none of its trades risked under 5%). The one pool with a range above zero, "
  f"FULL_B ({s(fb_b['net_per_day']['mean'], 3)}R per day), has only {fb_b['trades']} fills, under the 60 its tier needs, and turns to {s(fb_b['concentration']['net_per_trade_without_top5'], 3)}R per trade without its five best stocks.")
w("")
w(f"On {LAKH} (study 1's account engine; one path through one window, {CA['window']}):")
w("")
w("| Lane | Return at 1% risk | Max drawdown | Trades | Without top 3 / 5 / 10 stocks | Ten start dates: min / median / max | Random runs it beat |")
w("|---|---|---|---|---|---|---|")
for nm, Lr in CA["lanes"].items():
    o1 = Lr["one_percent_risk"]
    w(f"| {nm} | {s(o1['total_return_pct'], 1)}% | {f(o1['max_drawdown_pct'], 1)}% | {o1['trades']} | {s(Lr['without_top3']['return_pct'], 1)}% / {s(Lr['without_top5']['return_pct'], 1)}% / {s(Lr['without_top10']['return_pct'], 1)}% | "
      f"{s(Lr['start_dates']['min'], 1)}% / {s(Lr['start_dates']['median'], 1)}% / {s(Lr['start_dates']['max'], 1)}% | {f(Lr['vs_control_end_equity_percentile'], 1)}% |")
w(f"| Random-pick control ({c_ctrl['runs']} runs) | median end Rs {inr(c_ctrl['end_equity_pct']['50'])} | median {f(c_ctrl['max_drawdown_pct']['50'], 1)}% | | grew in {f(c_ctrl['share_of_runs_that_grew_pct'], 1)}% of runs | | |")
w(f"| Hold all {c_bench['names']} names, equal weight | {s(c_bench['return_pct'], 1)}% | {f(c_bench['max_drawdown_pct'], 1)}% | | | | |")
w("")
w("Reading: every lane ends below holding the market once its three best stocks are removed, and several start dates gave very different results: one path through one window settles nothing.")
w("")

# ======================= 19. Study 3: institutional presence =======================
w("## 19. Who is buying: institutional deals, insiders and foreign holding")
w("")
w("These measures exist only from 2026 in this copy, so every result here is a short-window result.")
w("")
w("| Measure | Window | First entries | Explosion: same volatility | 15% fall: any stock | Buy-stop trades | Net R per trade | Without its top 5 stocks | Market episodes | Tier |")
w("|---|---|---|---|---|---|---|---|---|---|")
for nm, lab in (("PD", "an institution was a net bulk or block buyer"), ("PD_DII", "a domestic institution was"), ("PD_FII", "a foreign institution was"),
                ("PI", "a promoter or insider market purchase was filed"), ("PS_FII", "foreign holding rose last quarter (supplementary)")):
    b = cbs(nm)
    w(f"| {lab} | {CPO[nm]['window']} | {CPO[nm]['n']} | {lxr(cl(nm, k='lift_matched'))} | {lx(cl(nm, 'fall20'))} | {b['trades']} | {s(b['net_per_trade'], 3)} | {s(b['concentration']['net_per_trade_without_top5'], 3)} | {b['episodes']} | {CTI.get(nm, {}).get('tier', 'not tiered')} |")
w("")
w(f"Why the insider result is a lead, not a finding: its {pi_b['trades']} fills come from {pi_b['days']} signal evenings in {pi_b['episodes']} market episodes, only from "
  f"{MONTHS.get(pi_months[0], pi_months[0])} to {MONTHS.get(pi_months[1], pi_months[1])} 2026 and none in falling markets; its five best stocks ({', '.join(pi_b['concentration']['top5_stocks'])}) "
  f"made {f(pi_b['concentration']['top5_gross_R'], 1)} of its {f(pi_b['concentration']['total_gross_R'], 1)}R before cost (the months and the falling-market count are the audit's, recorded in `TASKS.md`). "
  f"By the filing evening, the first moment one could act, {PIR_TXT} had already risen 5%+ since the insider's trade (the follow-up tests' registered measure; it supersedes the audit's earlier figure, which was measured to the later evening the stock entered the pool).")
w(f"Correction, 16 Nov 2026 (newly-liquid entries, section 24): {XPI['in_first_20_liquid_evenings']} of the insider pool's {XPI['first_entries']} first entries ({f(XPI['share_pct'], 1)}%) were stocks in their first 20 evenings on the liquid list. "
  f"Without them: explosion {f(XPa['x20_lift_vs_all'])}x -> {f(XPb['x20_lift_vs_all'])}x against any stock and {f(XPa['x20_lift_vs_same_volatility'])}x -> {f(XPb['x20_lift_vs_same_volatility'])}x against same-volatility stocks; "
  f"buy-stop {XPa['bs20']['trades']} -> {XPb['bs20']['trades']} fills, {shu(XPa['bs20']['net_R_per_trade'],3)}R -> {shu(XPb['bs20']['net_R_per_trade'],3)}R per trade, and without its five best stocks {shu(XPa['bs20']['net_R_without_top5'],3)}R -> {shu(XPb['bs20']['net_R_without_top5'],3)}R "
  f"(the audit ranks the five by summed gross % of the entry; the table's {s(pi_b['concentration']['net_per_trade_without_top5'],3)} ranks them by gross R). "
  "The insider lead is weaker than reported and does not survive the loss of its five best stocks once newly-liquid entries are removed. The table above keeps the audited figures.")
w(f"Why rising foreign holding is a lead, not a finding: it was not fixed in advance; the change exists only for two quarters, and by the audit's count the March quarter's filings gave {psf_q[0]} fills and June's {psf_q[1]} "
  f"({psf_q[2]}% of them); without its five best stocks it makes {s(psf_b['concentration']['net_per_trade_without_top5'], 3)}R per trade.")
w("")
w("Reading: the institutional deal data says nothing yet; insider purchases and rising foreign holding are the only measures in all three studies that point somewhere new, both are weaker than first reported, and both need more quarters and forward paper before they can be judged.")
w("")

# ======================= 20-24. Later studies and the newly-liquid correction (16 Nov 2026) =======================
LGW = load("design/data/paper_ledger_who.json"); LGV = load("design/data/paper_ledger_wave.json")
a1 = FU["buystops"]["A1"]["VCP2"]["orders"]; a1p = lambda k: a1[k]["whole"]["pess"]
a2b = FU["A2"]["rows"]["BASE"]["variants"]
w("## 20. Follow-up tests A1 to A3 (14 Nov 2026, exploratory)")
w("")
w(f"Full report: `design/FOLLOWUP_TESTS_2026-11-14.md` (`design/data/followup_tests.json`). Exploratory: the ideas were formed on this same window, so nothing here can be tiered.")
w("")
w(f"- **A1, two contractions in a base, bought at the 10-session high:** {s(a1p('bs10_l5')['net_per_trade'],3)}R per trade over {a1p('bs10_l5')['trades']} fills (at the 20-session high {s(a1p('bs20_l5')['net_per_trade'],3)}R); "
  f"with the stop under the whole contraction {s(a1p('bs10_c10')['net_per_trade'],3)}R: no support.")
w(f"- **A2, a wider stop floor:** for the average liquid stock, a floor of one normal day lifts net R per trade from {s(a2b['F05']['net_R_per_trade'],3)} to {s(a2b['F10']['net_R_per_trade'],3)}, "
  f"but the loss per trade grows from {f(-a2b['F05']['net_pct_of_entry_per_trade'])}% to {f(-a2b['F10']['net_pct_of_entry_per_trade'])}% of the entry: it relabels R.")
fpo10 = lambda k: FPP[k]["orders"]["bs10_l5"]["whole"]["pess"]
w(f"- **A3, who is buying plus a history of big moves** (bought at the 20-session high, as study 3 traded it): either kind of buying with that history {s(fpo('WHO_C3R')['net_per_trade'],3)}R per trade over {fpo('WHO_C3R')['trades']} fills; "
  f"insiders with it {s(fpo('PI_C3R')['net_per_trade'],3)}R over only {fpo('PI_C3R')['trades']} fills (needs {FU['_meta']['min_fills_to_read']} to read); foreign holding with it {s(PSC['net_per_trade'],3)}R over {PSC['trades']}; at the 10-session high (the follow-ups' main order) {s(fpo10('WHO_C3R')['net_per_trade'],3)}R over {fpo10('WHO_C3R')['trades']}, {s(fpo10('PI_C3R')['net_per_trade'],3)}R over {fpo10('PI_C3R')['trades']} and {s(fpo10('PSF_C3R')['net_per_trade'],3)}R over {fpo10('PSF_C3R')['trades']}. "
  f"Of the insider pool's events, {f(PIR['share_5plus_pct'], 0)}% ({PIR['5plus']} of {PIR['events']}) had already risen 5%+ by the filing evening.")
w(f"- **Forward paper:** lanes {', '.join(LGW['_meta']['lanes'])} are frozen and hold {len(LGW['rows'])} rows (the feeds end before their start rule).")
w("")
w("## 21. Riding the wave: entries, stops and exits (14 Nov 2026, exploratory)")
w("")
rw3, rwo = RWC["C3R"]["E1S1X1A0"], RWC["OWNER_COMBO"]["E1S1X1A0"]; rb3, rbo = RWC["C3R"][RWB["C3R"]], RWC["OWNER_COMBO"][RWB["OWNER_COMBO"]]
pa3 = RW["part1_map"]["C3R"]["whole"]["a_path_order"]
w(f"Full report: `design/RIDE_THE_WAVE_2026-11-14.md` (`design/data/ride_the_wave.json`). {RWG['recipes']} recipes on {RWG['pools']} pools = {RWG['fdr']['cells_tested']} cells; "
  f"{RWG['fdr']['cells_q_le_0.10']} survive the many-tests correction and {len(RWG['fdr']['candidates_for_forward_paper'])} {'meets' if len(RWG['fdr']['candidates_for_forward_paper']) == 1 else 'meet'} the support rule. "
  f"History of big moves (C3R), reference recipe: {s(rw3['net_R_per_trade'],3)}R per trade over {rw3['fills']} fills; best-ranked cell {RWB['C3R']} {s(rb3['net_R_per_trade'],3)}R over {rb3['fills']}, "
  f"{s(rb3['concentration']['net_pct_per_trade_without_top5'])}% of the entry per trade without its five best stocks. Owner's combination: reference {s(rwo['net_R_per_trade'],3)}R, best-ranked {RWB['OWNER_COMBO']} {s(rbo['net_R_per_trade'],3)}R. "
  f"Most big falls never worked: only {f(pa3['fallers_first_up10_pct'],1)}% of C3R's 15% fallers first traded 10% above the entry. "
  f"Without newly-liquid entries (section 24) C3R improves slightly; the owner's combination barely moves. "
  f"{len(LGV['_meta']['lanes'])} forward lanes are frozen and hold {len(LGV['rows'])} rows.")
w("")
w("## 22. The price loader fix: every study re-run on the corrected loader (15 Nov 2026)")
w("")
w(f"Full report: `design/LOADER_FIX_2026-11-15.md` (`design/data/chain_fix_comparison.json`). The shared loader restarted its split adjustment at a missed session; `web/tools/panel_fixed.py` carries it through. "
  "Each study was re-run on the corrected loader into scratch and compared value by value:")
w("")
w("| Result file | Values compared | Moved beyond the 3rd decimal | Tier or verdict changes | Screen numbers moved (of shown) |")
w("|---|---|---|---|---|")
for k_, v_ in CFX["studies"].items():
    w(f"| {v_['study']} | {n(v_['values_compared'])} | {n(v_['moved_beyond_3rd_decimal'])} | {len(v_['tier_or_verdict_changes'])} | {v_['screen_numbers_moved_beyond_3rd_decimal']} of {len(v_['screen_numbers'])} |")
w("")
w("The study files and the screens keep the audited old-loader numbers; each frozen ledger keeps the loader it was frozen on.")
w("")
w("## 23. Stock strength and group strength (16 Nov 2026, exploratory)")
w("")
w(f"Full report: `design/RS_GROUP_STRENGTH_2026-11-16.md` (`design/data/rs_group_strength.json`). Each stock's industry group (the stock itself left out) against stocks of the same own strength. "
  f"Over every member evening: any stock in a top-fifth group {lxr(RG_AMR['GROUP_STRONG']['x20_lift_vs_STR'])} big-move odds, a weaker stock in a strong group {lxr(RG_AMR['SN_GS']['x20_lift_vs_STR'])}, "
  f"a strong stock in a strong group {lxr(RG_AMR['SS_GS']['x20_lift_vs_STR'])}; {'no' if not RG_OK else len(RG_OK)} cell earns R beyond same-strength stocks with a range clear of zero. "
  f"The registered rule marked {len(RG_CAND)} cells as forward-paper candidates; they lean on newly-liquid stocks ({lx(RG_ARS['new_x20_lift_vs_STR'])} against same-strength stocks; seasoned {lx(RG_ARS['seasoned_x20_lift_vs_STR'])}). "
  f"With those removed from cell and control, a weaker stock in a strong group is {lxr(XNL['first_entry_2x2_seasoned_only']['SN_GS']['lift_seasoned_first_entries_vs_seasoned_rows'])}. Nothing here is an edge.")
w("")
w("## 24. A recurring trap: first entries and newly-liquid stocks")
w("")
w(f"Source: the audit of section 23 (`tools/research/rs_group_audit.py` -> `design/data/rs_group_audit_extra.json`; descriptive, measured after the study). "
  "A stock joins the liquid list when its 20-session median turnover reaches Rs 5 crore with 63 sessions of prices, so it usually joins because it is already traded hard. "
  "A first-entry rule (the first evening in a pool after 20 out of it, used by studies 3, ride the wave and group strength) catches it on joining: "
  f"{f(XNL['rows_newly_liquid_share_pct'], 1)}% of liquid stock-evenings are newly on the list, but {f(XNL['first_entry_2x2_seasoned_only']['SN_GN']['newly_liquid_share_pct'], 1)}% of the first entries of the group study's plain cell (a stock under rank 80 in a group outside the top fifth).")
w("")
w(f"- **They have already run:** {TRAP_TXT}.")
w(f"- **Their extra big moves are mostly volatility:** in their first 20 evenings on the list, {f(XF20['lift_vs_same_volatility']['lift'])}x against stocks of the same normal daily range but {f(XF20['lift_vs_same_strength']['lift'])}x against same-strength stocks "
  f"(normal day {f(XF20['median_adr_pct'], 1)}% against {f(XG['seasoned_20plus']['median_adr_pct'], 1)}% for seasoned stocks).")
w(f"- **Traded, they lose:** reference recipe {shu(XF20['REF']['net_R_per_trade'],3)}R per trade ({shu(XF20['REF']['net_R_without_top5'],3)}R without the five best stocks).")
w("")
w("How much each earlier headline rested on them (with / without the entries in their first 20 evenings on the list; buy-stop, pessimistic bound; all figures are the audit's recomputation, whose top five are ranked by summed gross % of the entry as in ride the wave, so study 3's own without-top-5 figures, ranked by gross R (verdict points 16 and 18, sections 18 and 19), differ slightly):")
w("")
w("| Study, pool | First entries | Newly liquid | Explosion vs any stock | vs same volatility | Reference buy-stop, net R per trade | Without its top 5 (by gross %) | Wide trail, net R per trade |")
w("|---|---|---|---|---|---|---|---|")
for k_, lab_ in (("study3|OWNER_COMBO", "Study 3, owner's combination"), ("study3|C3R", "Study 3, history of big moves"), ("study3|PI", "Study 3, insider purchases"),
                 ("ride_the_wave|C3R", "Ride the wave, history of big moves"), ("ride_the_wave|OWNER_COMBO", "Ride the wave, owner's combination")):
    c_ = XCS[k_]; a_, b_ = c_["all"], c_["without_newly_liquid"]; st3 = k_.startswith("study3")
    ra, rb = (a_["bs20"], b_["bs20"]) if st3 else (a_["E1S1X1A0"], b_["E1S1X1A0"])
    w(f"| {lab_} | {c_['first_entries']} | {c_['in_first_20_liquid_evenings']} | " + (f"{f(a_['x20_lift_vs_all'])}x / {f(b_['x20_lift_vs_all'])}x | {f(a_['x20_lift_vs_same_volatility'])}x / {f(b_['x20_lift_vs_same_volatility'])}x" if st3 else "not measured | not measured") +
      f" | {shu(ra['net_R_per_trade'],3)} / {shu(rb['net_R_per_trade'],3)} | {shu(ra['net_R_without_top5'],3)} / {shu(rb['net_R_without_top5'],3)} | " +
      (f"{shu(a_['E1S3X4A0']['net_R_per_trade'],3)} / {shu(b_['E1S3X4A0']['net_R_per_trade'],3)}" if not st3 else "not measured") + " |")
w("")
w("Reading: the insider lead is weaker than reported and does not survive the loss of its five best stocks once newly-liquid entries are removed; the history-of-big-moves results improve slightly; "
  "the owner's combination barely moves. Each study report carries this as a dated correction; its original numbers remain as audited. "
  "The guard for future work: `web/tools/liquid_age.py` gives every stock-evening's liquid age; `design/STUDY_METHOD_ADDENDUM_2026-11-16.md` requires the newly-liquid share and a seasoned-versus-seasoned control in every first-entry study, "
  "and same-strength controls that also match volatility; `web/tools/paper_read_cohorts.py` adds a seasoned-cohort read beside each forward-paper lane's registered read "
  "(`design/PAPER_READ_COHORTS_PREREG_2026-11-16.md`): a lane counts as supported only if both pass.")
w("")

# ======================= 25. The 16 Nov correction =======================
w("## 25. Correction, 16 Nov 2026: the one passing setup no longer passes")
w("")
w("Source: the first-entry check of studies 1 and 2 (`tools/research/first_entry_check_s12.py` -> `design/data/first_entry_check_s12.json`, report `design/FIRST_ENTRY_CHECK_STUDIES_1_2_2026-11-16.md`) "
  "and its independent audit (`tools/research/first_entry_check_s12_audit.py` -> `design/data/first_entry_check_s12_audit.json`, commit `9596453`). Each study was re-run through its own unchanged code "
  "and loader; the unchanged run reproduced its audited result exactly; then stock-days in a stock's first 20 evenings on the liquid list were removed from the rows AND from their benchmark. "
  "The audited study files stay as they are; the correction is the dated layer `design/data/tier_corrections.json`, which the board, tonight's read, the findings and this report apply.")
w("")
w(f"- **The row:** {n(MW['trades'])} trades, {n(MNL['trades'])} of them newly liquid ({f(M12['newly_liquid_share_pct'],1)}%). Without them in row and benchmark: {n(MO['trades'])} trades, "
  f"{s(MO['net_r_per_trade'],3)}R a trade (was {s(MW['net_r_per_trade'],3)}); own {s(MO['net_r_per_day']['mean'],3)}R a day {rg(MO['net_r_per_day'],3)} (was {mr(MW['net_r_per_day'],3)}); "
  f"excess over the average stock {mr(MO['excess_per_day'],3)}R a day; q {f(MO['q'],3)}. Under the study's own rule it reads LEAD (\"beats a random stock; not shown to make money\"), "
  f"lacking only \"{MO['lacks'][0]}\". Rows passing the pre-set rule: {PASS_W} before, {PASS_O} after.")
w(f"- **Why it fell:** the {n(MNL['trades'])} newly-liquid trades made {s(MNL['net_r_per_trade'],3)}R a trade, {f(MNL['share_of_row_gross_r_pct'],1)}% of the row's gross R; of the five stocks carrying "
  f"{f(MNL['top5_share_of_row_gross_pct'],1)}% of it, " + ", ".join(f"{k_} ({v_})" for k_, v_ in MNL['top5_with_newly_liquid_trades'].items() if v_) + " had newly-liquid trades, "
  + ", ".join(k_ for k_, v_ in MNL['top5_with_newly_liquid_trades'].items() if not v_) + " none.")
w(f"- **Robust to the definition:** newly liquid as the first 10 liquid evenings: {MA['without_K10']['tier_rule']['asym_core.boot']['tier']} (own {mr(MA['without_K10']['own_per_day']['asym_core_boot'],3)}); "
  f"first 40: {MA['without_K40']['tier_rule']['asym_core.boot']['tier']} (own {mr(MA['without_K40']['own_per_day']['asym_core_boot'],3)}); removed from the row only, benchmark untouched: "
  f"{MA['without_K20_row_only']['tier_rule']['asym_core.boot']['tier']} (excess {mr(MA['without_K20_row_only']['excess_per_day']['asym_core_boot'],3)}).")
w("")
w(f"Accounts ({LAKH}, 1% risk a trade, the ten fixed start dates; signals in newly-liquid stocks removed before the run, slots re-filled by the same ranking; with / without):")
w("")
w("| Lane | Return, first start | Median of ten starts | Best / worst start | Drawdown | Without top 3 / 5 / 10 stocks |")
w("|---|---|---|---|---|---|")
for k_ in ("LEADER_95", "MOTION_20", "NEARHIGH_95"):
    a_, b_ = ACA[k_]
    w(f"| {k_} | {s(a_['return_pct'],1)}% / {s(b_['return_pct'],1)}% | {s(a_['starts_median_pct'],1)}% / {s(b_['starts_median_pct'],1)}% | "
      f"{s(a_['starts_best_pct'],1)}%, {s(a_['starts_worst_pct'],1)}% / {s(b_['starts_best_pct'],1)}%, {s(b_['starts_worst_pct'],1)}% | {f(a_['max_dd_pct'],1)}% / {f(b_['max_dd_pct'],1)}% | "
      + " / ".join(s(a_['without'][t_]['return_pct'],1) + '%' for t_ in ('top3', 'top5', 'top10')) + " ; " + " / ".join(s(b_['without'][t_]['return_pct'],1) + '%' for t_ in ('top3', 'top5', 'top10')) + " |")
w("")
w(f"Deleting the newly-liquid trades from the old path instead of re-running would give {s(ACA['LEADER_95'][0]['naive_deletion_from_old_path']['return_pct_if_deleted'],1)}% and "
  f"{s(ACA['MOTION_20'][0]['naive_deletion_from_old_path']['return_pct_if_deleted'],1)}%: re-filling matters for MOTION_20. Study 2's signs and list labels hold (base rate "
  f"{f(S12['study2']['base']['with']['rate_pct'],4)}% with, {f(S12['study2']['base']['without']['rate_pct'],4)}% without newly-liquid stock-days; no list's label changes).")
w("")
w("Decision taken on the owner's behalf (16 Nov): the tool stops saying any setup made money. Tonight's read shows the in-motion row as \"Beats random only\", the board's money list is empty by correction, "
  "and the forward-paper MOTION_20 lane (rule unchanged, `web/tools/paper_ledger_asym.py` frozen) is now the test.")
w("")

# ======================= 14. Agreement =======================
w("## 26. What the studies agree on")
w("")
w(f"1. **Volatility explains most of what looks like a sign.** Large daily ranges make 10% days easy by arithmetic: wide stops flatter every list in R (study 1); the learned list's lead vanishes against a "
  f"risk-matched control (study 2); the owner's combination falls from {lx(cl('OWNER_COMBO'))} to {lx(cl('OWNER_COMBO', k='lift_matched'))} against same-volatility stocks, and high ADR alone to "
  f"{lx(cl('ADR4', k='lift_matched'))} (study 3).")
w(f"2. **Nothing built from end-of-day price, volume and delivery makes money in this window.** Buying everything loses in R ({s(bl3['net_mean_r']['HALF3_TRAIL'],3)}R per trade at the next open; "
  f"{s(ctl_late['net_pess_HALF3_TRAIL_per_trade'],3)}R on a buy-stop), and no row, list or pool built on these data clears the pre-set bar once newly-liquid stocks are removed "
  f"(one row did before the 16 Nov correction, resting on five stocks; section 25).")
w(f"3. **Tightness alone lowers the odds; a contraction sequence does not.** Tight stocks lose more in R (study 1), explode less often the next day ({f(comp['3-day span under 1 normal day']['lift'],2)}x, study 2) "
  f"and do nothing over 20 sessions ({lx(cl('TIGHT3', k='lift_matched'))}, study 3); two shrinking ranges inside a base give {lx(cl('VCP2', k='lift_matched'))} with fewer falls, but still no money with a buy-stop.")
w(f"4. **Recent explosive behaviour and news raise the odds.** A 20%+ move in 5 sessions was the one EDGE row (study 1; LEAD after the 16 Nov correction, section 25) and a {f(binrow('ret5','20+')['lift'],2)}x sign (study 2); a 10%+ day today is {f(b_today['lift'],1)}x and "
  f"results filed after the close {f(rv1['lift'])}x (study 2); the history of big moves is the strongest of the owner's factors ({lx(cl('C3', k='lift_matched'))} against same-volatility stocks, study 3).")
w(f"5. **The few winners are shared across studies.** TBZ is among the five best stocks of both the in-motion row (EDGE before the correction) and the day-two list; STALLION is the first of that row's five and among the most frequent exploders "
  f"({E['base']['top_exploders'][0]['explosions']} explosions); STLTECH is among the five best of that row, the owner's combination and the insider pool; and the positive stretches cluster in 2026Q2 in studies 2 and 3.")
w(f"6. **The new information worth pursuing is who is buying.** Promoter and insider market purchases ({lx(cl('PI', k='lift_matched'))} against same-volatility stocks) and rising foreign holding are the only "
  f"measures that point somewhere the price data does not; both rest on short windows and a few stocks, and both are weaker than first reported (point 18).")
w(f"7. **Counting first entries flatters a rule.** A pool's first entries over-sample stocks that have just joined the liquid list, which have usually already run and then lose (section 24); "
  f"a same-strength control does not catch it because those stocks are more volatile. The owner's combination, the history of big moves, the insider pool and the group cells all carried some, "
  f"and so did study 1's one passing row, which no longer passes without them (section 25).")
w("")

# ======================= 15. Limits =======================
w("## 27. Limits")
w("")
w(f"- **One window.** One store of {AM['window']['sessions_in_store']} sessions (December 2024 to November 2026) and one 60/40 split. Study 1's signal days fall in "
  f"{AM['market_state_episodes']['count']} short market episodes; study 2's late 40% holds one long falling stretch. Many statistics were read at once; the many-tests correction covers each study's own family only.")
w(f"- **Daily bars only.** The order of events inside a day is unknown: study 1 assumes the stop came first; studies 2 and 3 give both bounds. Fills are credited exactly at the stop or trigger, with no slippage beyond the {COST} cost.")
w("- **The circuit is inferred,** not printed; band changes by the exchange and surveillance measures are invisible.")
w("- **The fund screen is a heuristic** built from return correlations over the whole store (an instrument label that uses later data). A few unsure tickers were left in because they were never liquid in the window. The real NSE fund list should replace it.")
w("- **Catalysts:** only the results calendar covers the window. It has not been established whether the earningspulse source chose its rows by their later reaction (each version's lift is also given without those rows). The 'results due' bin uses the actual filing date as a stand-in for the announced board-meeting date. Announcements, orders and deals start in 2026 and are too thin to test.")
w("- **Choices made after first results:** the risk-matched control (study 2) and the split of the '1-5 sessions' bin were added after results were seen; both are diagnostics, not part of a tier rule. That the learned score's set of signs was fixed before the late evenings were scored is the builder's statement and cannot be checked from file history.")
w("- **Theme membership** is tonight's map applied to the past. IPOs in their first 62 sessions are outside all three universes. A stock that stops printing is marked at its last print.")
w(f"- **Study 3 is shorter:** first entries run {oc['window']} ({oc['evenings']} evenings) because the stage needs 190 sessions of history; its R windows end in September 2026.")
w(f"- **Study 3's institutional data is thin:** deals and insider filings start in 2026, and the shareholding change covers two quarters; the insider and foreign-holding results are short-window leads.")
w("- **Study 3's placebo leans upward by construction:** pools built on past 10% days count some of those days inside the placebo's own window, so the placebo can only show the timing is not proven, not that it is worthless.")
w(f"- **Pools with fewer than 60 first entries are not judged** ({', '.join(k for k, v in CTI.items() if v['tier'].startswith('cannot'))}).")
w(f"- **Stocks re-entering the universe count as first entries** ({reentry[0]} of the owner's {reentry[1]}).")
w("- **Newly-liquid entries** were measured after the studies, by the group-strength audit (section 24) and, for studies 1 and 2, by a re-run without them (section 25); the studies' own files stay as audited and the corrections sit beside them.")
w("- **Not verified for this report:** the auditor's earningspulse counting slip (section 2) was reported by the audit session and is not in any result file.")
w("")

# ======================= 16. Decisions =======================
w("## 28. Decisions for the owner")
w("")
w(f"1. **Results PDFs.** Should the results PDFs be downloaded from the NSE archive, slowly and paced, and the growth numbers (sales, profit) extracted? That is the test of what separates "
  f"the filings that explode from those that do not: today only the date of a filing is known; the evening after a filing a stock explodes {f(rv1['lift'])}x as often as on an average evening, and the date alone cannot say which filings will. (The shareholding question needs no download: the per-company file is already in this copy; the results PDFs still do.)")
w("2. **Navigation.** Should the navigation collapse to the five pages in your specification, with the thirteen existing screens kept inside them (nothing removed)?")
w("3. **On the local machine:** re-run all three studies on the store from 2010 (many more rising, choppy and falling episodes); supply the real NSE fund list, the announced results dates "
  "(board-meeting intimations), deal and insider history before 2026, more quarters of shareholding, and intraday bars for the fill day (to see whether a buy-stop fill comes before or after the day's low).")
w("4. **The older lists on the screens** (watch list, stalk list, tight-coil pages) are not supported by these studies: the stalk list does not beat the average stock in R, and tightness lowers "
  "both the R result and the explosion rate. Until they are replaced, those screens should say so plainly, for example: \"a list of names likelier to move, not a list with a measured edge; "
  "tight setups did worse than average in these studies.\"")
w(f"5. **Forward paper is recording.** Three leader lanes ({', '.join(LG['_meta']['lanes'])}) record every qualifying name from the {LG['_meta']['first_signal']} close, frozen; "
  f"{len(LG['rows'])} rows were waiting on 13 Nov. The read rule was set before any trade closed: judge a lane at 60 closed picked trades or 200 closed trades in all, and keep it only if "
  "its average net R AND its average net R over the same-day average stock both have ranges above zero.")
w(f"6. **The two \"who is buying\" lanes are frozen** (14 Nov, owner's yes): {', '.join(LGW['_meta']['lanes'])}, read rule set before any signal. Their replay results ({pi_b['trades']} and {psf_b['trades']} fills, two quarters of data) cannot settle either one; only new quarters can. "
  "Each forward lane now also has a seasoned-cohort read registered beside its own (section 24).")
w("7. **Taken on the owner's behalf (16 Nov): no setup is called \"made money\".** After the correction (section 25) no measured setup passes the pre-set rule, so the screens say "
  "\"beats a random stock; not shown to make money\" for the in-motion row, the board's money list is empty, and the forward-paper lanes, whose rules are unchanged, are the test. "
  "The audited study files are not edited; the correction is a dated, traceable layer (`design/data/tier_corrections.json`, `web/tools/build_tier_corrections.py`).")
w("")

# ======================= 17. Files =======================
w("## 29. Files")
w("")
w("Study 1, the asymmetry map:")
w("")
w("- `web/tools/asym_core.py`: shared rules (entry, stops, six exits, cost in R, fund screen); tests in `web/tools/test_asym_core.py`")
w("- `tools/research/asym_null.py`: the measured zero line (written into the map's `_meta.null`)")
w("- `tools/research/asym_map.py` -> `design/data/asym_map.json` (sections 4 to 8)")
w("- `tools/research/asym_portfolio.py` -> `design/data/asym_portfolio.json` (section 9)")
w("- `web/tools/build_asym_board.py` -> `web/public/data/asym_board.json` (the board: no names under LEAD rows)")
w("- `web/tools/paper_ledger_asym.py` -> `web/public/data/paper_ledger_asym.json` and `design/data/paper_ledger_asym.json` (forward paper, section 28)")
w("- `web/tools/asym_report.py` -> `design/ASYMMETRY_MAP_2026-11-13.md` (the full study report)")
w("- Audit: `tools/research/asym_audit.py` (own code; imports none of the study scripts)")
w("")
w("Study 2, the upper-circuit precursors:")
w("")
w("- `web/tools/explosion_core.py`: definitions (explosion, inferred circuit, signs, lists); tests in `web/tools/test_explosion_core.py`")
w("- `tools/research/explosion_signs.py` -> `design/data/explosion_signs.json` (sections 10 to 13)")
w("- `web/tools/build_explosion_watch.py` -> `web/public/data/explosion_watch.json` (lists no names: no list makes money)")
w("- `web/tools/explosion_report.py` -> `design/EXPLOSION_SIGNS_2026-11-14.md` (the full study report)")
w("- Audit: `tools/research/explosion_audit.py` (own code)")
w("")
w("Study 3, the combined factors:")
w("")
w("- `web/tools/combo_core.py`: definitions (stages, history of big moves, footprint, base, right side, contraction, insider and shareholding flags, first entry); tests in `web/tools/test_combo_core.py`")
w("- `tools/research/combo_factors.py` -> `design/data/combo_factors.json` (sections 14 to 19)")
w("- `web/tools/build_combo_pool.py` -> `web/public/data/combo_pool.json` (counts only; no names, since no pool makes money)")
w("- `web/tools/combo_report.py` -> `design/COMBINED_FACTORS_2026-11-14.md` (the full study report; its three wording fixes were made for this update)")
w("- Audit: `tools/research/combo_audit.py` (own code; run with `BHAV=<folder of NSE daily files>`)")
w("")
w("Later studies (sections 20 to 24), each with its own report:")
w("")
w("- Follow-up tests: `tools/research/followup_tests.py` -> `design/data/followup_tests.json`, report `design/FOLLOWUP_TESTS_2026-11-14.md`")
w("- Ride the wave: `tools/research/ride_the_wave.py` -> `design/data/ride_the_wave.json`, report `design/RIDE_THE_WAVE_2026-11-14.md` (`tools/research/wave_report.py`)")
w("- Loader fix: `web/tools/panel_fixed.py`; comparison `design/data/chain_fix_comparison.json`, report `design/LOADER_FIX_2026-11-15.md`")
w("- Stock strength x group strength: `web/tools/group_core.py`, `design/data/rs_group_strength.json`, report `design/RS_GROUP_STRENGTH_2026-11-16.md`; audit `tools/research/rs_group_audit.py` -> `design/data/rs_group_audit_extra.json`")
w("- Newly-liquid guard: `web/tools/liquid_age.py`, `design/STUDY_METHOD_ADDENDUM_2026-11-16.md`; forward cohort read `web/tools/paper_read_cohorts.py` -> `web/public/data/paper_read_cohorts.json`")
w("- The 16 Nov correction (section 25): `tools/research/first_entry_check_s12.py` -> `design/data/first_entry_check_s12.json`, report `design/FIRST_ENTRY_CHECK_STUDIES_1_2_2026-11-16.md`; "
  "audit `tools/research/first_entry_check_s12_audit.py` -> `design/data/first_entry_check_s12_audit.json`; correction layer `web/tools/build_tier_corrections.py` -> `design/data/tier_corrections.json`")
w("")
w("This report:")
w("")
w("- `web/tools/asym_edge_report.py` -> `design/ASYMMETRIC_EDGE_STUDIES_2026-11-14.md` (reads the files above; computes nothing new)")
w("- `tools/research/check_asym_edge_report.py`: checks every number in this report against the result files, the three study reports and the studies' dated `TASKS.md` entries")
w("- Run, from `SatMaps/`: `python web/tools/asym_edge_report.py` then `python tools/research/check_asym_edge_report.py`. The studies themselves need the NSE daily files: "
  "`BHAV=<folder of NSE daily files> python tools/research/<script>.py` (the map before the portfolio; each study before its board, watch or pool file and its report).")

OUT.write_text("\n".join(out) + "\n")
print(f"wrote {OUT.relative_to(ROOT)} ({len(out)} lines)")
