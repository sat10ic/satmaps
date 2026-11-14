#!/usr/bin/env python3
"""Consolidated report of the two asymmetric-edge studies (13 and 14 Nov 2026).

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

# ======================= header =======================
w("# Asymmetric-edge studies: measured in units of risk, and the signs before an upper-circuit day (14 Nov 2026)")
w("")
w("Attribution-ID: attr-satmaps-cloud-asymmetric-edge-report-20261114-062")
w("")
w("Written on the owner's request (\"Record the latest studies in a MD like you did last time\"). The two studies answer two things he asked: "
  "\"can you think extra hard on making this tool a medium of finding asymmetric edge\" (study 1, the asymmetry map, 13 Nov), and "
  "\"you're not finding asymmetric return potential, just generic leaders based... On a daily basis, good stocks hit UC... need to spot their signs\" "
  "(study 2, the upper-circuit precursor study, 14 Nov). Every number below is read from the result files listed in section 17 (a few audit-history "
  "figures come from `TASKS.md` or the two study reports, and the sentence says so). Ranges in brackets are 90% ranges from a 10-session block bootstrap "
  "over days: if the study were re-run on reshuffled stretches of the same days, the figure would land inside that range nine times in ten. "
  f"Results are after a {COST} round-trip cost unless stated. \"Per trade\" means the average over trades; \"per day\" means the average over signal "
  "days of each day's average (every day counts once). \"Own net R\" is a list's own average result in R after cost; \"excess\" is that minus the average liquid stock's "
  "on the same days. Research for paper trading only; nothing here is a recommendation to trade.")
w("")

# ======================= 1. Verdict =======================
w("## 1. Verdict")
w("")
w(f"1. **No edge is established.** Of {n(AM['rows_total'])} rows (setups, stock types and traits, each with a stop) measured in study 1, one passes the rule set before the results, "
  f"and it rests on five stocks. In study 2, no list of names fixed in advance makes money.")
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
w(f"5. **One setup passes the pre-set rule, and it rests on five stocks:** a stock already in motion that rose 20%+ in 5 sessions "
  f"({n(ER['n'])} trades, {n(ER['stocks'])} stocks): own net {mr(ER['day_net_mean_r_primary_exit'])}R per day, {s(ER['net_mean_r']['HALF3_TRAIL'],3)}R per trade. "
  f"Five stocks ({', '.join(conc['top_5_stocks'])}) carry {f(conc['top_5_stocks_share_of_total']*100,1)}% of its total gain in R before cost; without them it is "
  f"{s(conc['net_mean_r_per_trade_without_top_5_stocks'],3)}R per trade.")
w(f"6. **The leader approach's lead over holding the market disappears without its five best stocks.** Buying the strongest 5% of stocks by 3-month move (LEADER_95) on "
  f"{LAKH} at 1% risk a trade made {s(L95['by_risk']['1.0%']['total_return_pct'],1)}% (the best of ten start dates; median "
  f"{s(L95['start_dates']['return_median_pct'],1)}%), against {s(bench['total_return_pct'],1)}% for holding every stock; without its top five stocks "
  f"{s(L95['without_top5_stocks']['return_pct'],1)}%, without its top ten {s(L95['without_top10_stocks']['return_pct'],1)}%. One simulated path through one 15-month window.")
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
  "(`tools/research/asym_audit.py`, `tools/research/explosion_audit.py`). Where the audit found an error, the code was fixed, the study re-run and the audit repeated. "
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
w("## 8. What passes the pre-set rule, and how fragile it is")
w("")
w(f"The one EDGE row: an IN_MOTION stock whose 5-session move is 20%+, bought at the next open, LOW3 stop. {n(ER['n'])} trades, {n(ER['stocks'])} stocks, {ER['days']} days, "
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

# ======================= 14. Agreement =======================
w("## 14. What both studies agree on")
w("")
w(f"1. **Buying everything loses money in R in this window,** whether at the next open ({s(bl3['net_mean_r']['HALF3_TRAIL'],3)}R per trade) or on a buy-stop above the high "
  f"({s(ctl_late['net_pess_HALF3_TRAIL_per_trade'],3)}R per trade, late). Beating that is not the same as making money.")
w(f"2. **Compression is not the signal.** Tight stocks lose more in R (study 1) and explode less often the next day (study 2, {f(comp['3-day span under 1 normal day']['lift'],2)}x).")
w(f"3. **What does show up is a stock already moving hard:** a 20%+ move in 5 sessions is the one EDGE row in study 1 and a {f(binrow('ret5','20+')['lift'],2)}x sign in study 2; "
  f"a 10%+ day today is the strongest price sign ({f(b_today['lift'],1)}x).")
w(f"4. **Wide stops flatter every list.** Wide-risk bins beat the average stock mostly through lower cost in R (study 1); the learned list's lead vanishes against a risk-matched control (study 2).")
w(f"5. **The few positive results rest on the same handful of names in one strong stretch.** TBZ is among the five best stocks of both the EDGE row and S5; STALLION is the first of the EDGE row's five and "
  f"among the most frequent exploders ({E['base']['top_exploders'][0]['explosions']} explosions, the most of any stock); S5's result is mostly 2026Q2.")
w("")

# ======================= 15. Limits =======================
w("## 15. Limits")
w("")
w(f"- **One window.** One store of {AM['window']['sessions_in_store']} sessions (December 2024 to November 2026) and one 60/40 split. Study 1's signal days fall in "
  f"{AM['market_state_episodes']['count']} short market episodes; study 2's late 40% holds one long falling stretch. Many statistics were read at once; the many-tests correction covers each study's own family only.")
w(f"- **Daily bars only.** The order of events inside a day is unknown: study 1 assumes the stop came first; study 2 gives both bounds. Fills are credited exactly at the stop or trigger, with no slippage beyond the {COST} cost.")
w("- **The circuit is inferred,** not printed; band changes by the exchange and surveillance measures are invisible.")
w("- **The fund screen is a heuristic** built from return correlations over the whole store (an instrument label that uses later data). A few unsure tickers were left in because they were never liquid in the window. The real NSE fund list should replace it.")
w("- **Catalysts:** only the results calendar covers the window. It has not been established whether the earningspulse source chose its rows by their later reaction (each version's lift is also given without those rows). The 'results due' bin uses the actual filing date as a stand-in for the announced board-meeting date. Announcements, orders and deals start in 2026 and are too thin to test.")
w("- **Choices made after first results:** the risk-matched control (study 2) and the split of the '1-5 sessions' bin were added after results were seen; both are diagnostics, not part of a tier rule. That the learned score's set of signs was fixed before the late evenings were scored is the builder's statement and cannot be checked from file history.")
w("- **Theme membership** is tonight's map applied to the past. IPOs in their first 62 sessions are outside both universes. A stock that stops printing is marked at its last print.")
w("- **Not verified for this report:** the auditor's earningspulse counting slip (section 2) was reported by the audit session and is not in any result file.")
w("")

# ======================= 16. Decisions =======================
w("## 16. Decisions for the owner")
w("")
w(f"1. **Results PDFs.** Should the results PDFs be downloaded from the NSE archive, slowly and paced, and the growth numbers (sales, profit) extracted? That is the test of what separates "
  f"the filings that explode from those that do not: today only the date of a filing is known: the evening after a filing a stock explodes {f(rv1['lift'])}x as often as on an average evening, and the date alone cannot say which filings will.")
w("2. **Navigation.** Should the navigation collapse to the five pages in your specification, with the thirteen existing screens kept inside them (nothing removed)?")
w("3. **On the local machine:** re-run both studies on the store from 2010 (many more rising, choppy and falling episodes); supply the real NSE fund list, the announced results dates "
  "(board-meeting intimations) and intraday bars for the fill day (to see whether a buy-stop fill comes before or after the day's low).")
w("4. **The older lists on the screens** (watch list, stalk list, tight-coil pages) are not supported by these studies: the stalk list does not beat the average stock in R, and tightness lowers "
  "both the R result and the explosion rate. Until they are replaced, those screens should say so plainly, for example: \"a list of names likelier to move, not a list with a measured edge; "
  "tight setups did worse than average in these studies.\"")
w(f"5. **Forward paper is recording.** Three leader lanes ({', '.join(LG['_meta']['lanes'])}) record every qualifying name from the {LG['_meta']['first_signal']} close, frozen; "
  f"{len(LG['rows'])} rows were waiting on 13 Nov. The read rule was set before any trade closed: judge a lane at 60 closed picked trades or 200 closed trades in all, and keep it only if "
  "its average net R AND its average net R over the same-day average stock both have ranges above zero.")
w("")

# ======================= 17. Files =======================
w("## 17. Files")
w("")
w("Study 1, the asymmetry map:")
w("")
w("- `web/tools/asym_core.py`: shared rules (entry, stops, six exits, cost in R, fund screen); tests in `web/tools/test_asym_core.py`")
w("- `tools/research/asym_null.py`: the measured zero line (written into the map's `_meta.null`)")
w("- `tools/research/asym_map.py` -> `design/data/asym_map.json` (sections 4 to 8)")
w("- `tools/research/asym_portfolio.py` -> `design/data/asym_portfolio.json` (section 9)")
w("- `web/tools/build_asym_board.py` -> `web/public/data/asym_board.json` (the board: no names under LEAD rows)")
w("- `web/tools/paper_ledger_asym.py` -> `web/public/data/paper_ledger_asym.json` and `design/data/paper_ledger_asym.json` (forward paper, section 16)")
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
w("This report:")
w("")
w("- `web/tools/asym_edge_report.py` -> `design/ASYMMETRIC_EDGE_STUDIES_2026-11-14.md` (reads the files above; computes nothing new)")
w("- `tools/research/check_asym_edge_report.py`: checks every number in this report against the result files, the two study reports and the two dated `TASKS.md` entries")
w("- Run, from `SatMaps/`: `python web/tools/asym_edge_report.py` then `python tools/research/check_asym_edge_report.py`. The studies themselves need the NSE daily files: "
  "`BHAV=<folder of NSE daily files> python tools/research/<script>.py` (the map before the portfolio; the study before the watch file and the reports).")

OUT.write_text("\n".join(out) + "\n")
print(f"wrote {OUT.relative_to(ROOT)} ({len(out)} lines)")
