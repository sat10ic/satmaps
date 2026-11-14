#!/usr/bin/env python3
"""Writes design/FOLLOWUP_TESTS_2026-11-14.md from design/data/followup_tests.json and web/public/data/paper_ledger_who.json. Computes
nothing new: every number is read from those files (rounded for print). Usage, from SatMaps/: python tools/research/followup_report.py"""
import json
from pathlib import Path
ROOT = Path(__file__).resolve().parents[2]
J = json.loads((ROOT / "design" / "data" / "followup_tests.json").read_text(encoding="utf-8"))
LG = json.loads((ROOT / "web" / "public" / "data" / "paper_ledger_who.json").read_text(encoding="utf-8"))
OUT = ROOT / "design" / "FOLLOWUP_TESTS_2026-11-14.md"
ATTR = "attr-satmaps-cloud-followup-tests-20261114-066"
MINF = J["_meta"]["min_fills_to_read"]
L = []
w = L.append


def r(x, d=3, sign=True):
    if x is None: return "n/a"
    return f"{x:+.{d}f}" if sign else f"{x:.{d}f}"


def rng(b, d=3):
    if not b: return "n/a (under 20 days)"
    return f"{b['mean']:+.{d}f} ({b['lo']:+.{d}f} to {b['hi']:+.{d}f})"


def pct(x, d=1): return "n/a" if x is None else f"{x:.{d}f}%"


def top5(c):
    if not c: return "n/a"
    sh = c.get("top5_share_of_total_gross")
    return f"{r(c.get('net_per_trade_without_top5'))} ({', '.join(c['top5_stocks'])}{'; ' + pct(100 * sh, 0) + ' of the gross R' if sh is not None else ''})"


m = J["_meta"]; bs = J["buystops"]; a2 = J["A2"]
w("# Follow-up tests: contraction entry, stop floor, who is buying (14 Nov 2026)\n")
w(f"Attribution-ID: {ATTR}\n")
w("**Every result below is EXPLORATORY.** The three hypotheses were formed after looking at the same 15-month window they are tested on, so none of them can be tiered MAKES MONEY or EDGE from this window, whatever it shows. Only the re-run on the store from 2010 (on the local machine) and forward paper can judge them.\n")
w(f"Registered before any run in `design/FOLLOWUP_TESTS_PREREG_2026-11-14.md` (md5 {m['prereg_md5']}, last changed {m['prereg_modified_utc']}; this run started {m['run_started_utc']}; the script refuses to run if that file changes). "
  f"Store {m['store']}. Owner approval 14 Nov 2026 (decisions 3, 5, 6). Ranges in brackets are 90% ranges from a 10-session block bootstrap over days. Results are after a 0.40% round-trip cost. "
  "\"Per trade\" = average over trades; \"per day\" = average over signal days of each day's average. Buy-stop figures are the pessimistic fill-day bound (the day's low may come after the fill) unless stated. "
  f"\"Without top 5\" = net R per trade without the five stocks with the most gross R, with those stocks and their share of the gross R (a share over 100% means the other stocks lost gross R in total, so the five best made more than the whole pool; no share is printed when the pool's total gross R is zero or below). Cells with under {MINF} fills say \"too few to read\". Research for paper trading only.\n")
rp = bs["reproduction_of_study3"]; rp1 = a2["reproduction_of_study1"]
w(f"Check before reading: this run reproduces study 3 exactly (VCP2 {rp['VCP2|bs20_l5']['here_trades']} fills, {r(rp['VCP2|bs20_l5']['here_net_per_trade'])}R per trade; insider pool {rp['PI|bs20_l5']['here_trades']} fills, {r(rp['PI|bs20_l5']['here_net_per_trade'])}R; history of big moves {rp['C3R|bs20_l5']['here_trades']} fills, {r(rp['C3R|bs20_l5']['here_net_per_trade'])}R) "
  f"and study 1 (average liquid stock {rp1['here_trades']:,} trades, {r(rp1['here_net_per_trade'])}R per trade; all {len(rp1['rows'])} other rows match).\n")

# ---------------------------------------------------------------- verdicts
A1v = {n: bs["A1"][n]["verdict"] for n in ("VCP2", "VCP3")}
A2v = {k: a2["rows"]["BASE"]["variants"][k]["verdict"] for k in ("F10", "P35")}
A3v = {n: bs["A3"]["pools"][n]["verdict"]["bs10_l5"] for n in ("PI_C3R", "PSF_C3R", "WHO_C3R")}
w("## 1. Answers\n")
w(f"1. **A1, the contraction pool bought at its 10-session high: no support.** VCP2 with the 5-session-low stop: {A1v['VCP2']['bs10_l5']}; with the contraction-low stop: {A1v['VCP2']['bs10_c10']}. VCP3: {A1v['VCP3']['bs10_l5']} / {A1v['VCP3']['bs10_c10']}. (EXPLORATORY)")
w(f"2. **A2, a wider stop floor: it relabels R, it does not improve the trade.** For the average liquid stock, a 1.0-normal-day floor: {A2v['F10']}; a 3.5% floor: {A2v['P35']}. Net R per trade rises, but the average net return in % of the entry falls. (EXPLORATORY)")
w(f"3. **A3, who is buying AND a history of big moves:** insiders and C3R: {A3v['PI_C3R']}; rising foreign holding and C3R: {A3v['PSF_C3R']}; either and C3R: {A3v['WHO_C3R']}. "
  f"Adding the history of big moves made the foreign-holding pool worse, not better. The insider pool split by the rise between the insider's trade and the filing: {bs['A3']['pi_split_verdict']['bs20_l5']} (20-session-high order), {bs['A3']['pi_split_verdict']['bs10_l5']} (10-session-high order): "
  f"only {bs['A3']['pi_risen']['5plus']} of {bs['A3']['pi_risen']['events']} events had risen 5%+ by the filing. The insider and foreign-holding pools alone, the references, meet the numbers of the support test again in this window; they remain short-window leads and are now forward-paper lanes. (EXPLORATORY)")
w(f"4. **Two forward-paper lanes are frozen** (PI and PS_FII, fingerprint {LG['_meta']['fingerprint']}); they hold {sum(s['signals'] for s in LG['summary'] if s['lane'] in ('PI', 'PS_FII'))} rows tonight because the insider feed ends {LG['_meta']['feeds']['insider.jsonl']['latest_filed_date']} and the shareholding feed {LG['_meta']['feeds']['shareholding.jsonl']['latest_published']}, both before the start rule (signals after the 13 Nov 2026 close). They fill only when the feeds are refreshed on the local machine.\n")

# ---------------------------------------------------------------- A1
w("## 2. A1: two contractions in a base, bought at the 10-session high (EXPLORATORY)\n")
w("Three orders on each first-entry evening, each working 10 sessions: the 20-session high with the 5-session-low stop (study 3, the reference), the 10-session high with the same stop, and the 10-session high with the stop fixed at the low of the last 10 sessions (the contraction itself).\n")
names = {"bs20_l5": "20-session high, 5-session-low stop (study 3)", "bs10_l5": "10-session high, 5-session-low stop", "bs10_c10": "10-session high, contraction-low stop"}
for pool in ("VCP2", "VCP3"):
    e = bs["A1"][pool]; th = e["ten_high_equals_twenty_high"]
    same = ("so on about half the evenings or more the two orders are the same order and the test changes less than it seems" if th["share_pct"] >= 45
            else "so on most evenings the 10-session order is a different, lower trigger")
    w(f"**{pool}** ({e['words']}; {e['first_entries']} first entries, {e['window']}). On {th['equal']} of {th['first_entries']} first-entry evenings ({pct(th['share_pct'])}) the 10-session high equals the 20-session high, {same}."
      + (" The pool is small (a few dozen fills per order): read its figures as description only." if pool == "VCP3" else "") + "\n")
    w("| Order | Orders | Fills | Fill rate | Median risk | Reaches +3R | Stopped within 3 sessions | Net R per trade (pess. / opt.) | Net R per day (range) | Excess over same volatility, per day (range) | Without top 5 | Early / late net R per trade | Verdict |")
    w("|---|---|---|---|---|---|---|---|---|---|---|---|---|")
    for o in ("bs20_l5", "bs10_l5", "bs10_c10"):
        b = e["orders"][o]; p, op, od = b["whole"]["pess"], b["whole"]["opt"], b["whole"]["orders"]
        el = f"{r(b.get('early', {}).get('pess', {}).get('net_per_trade'))} / {r(b.get('late', {}).get('pess', {}).get('net_per_trade'))}"
        v = e["verdict"].get(o, "reference")
        if p.get("trades", 0) < MINF:
            w(f"| {names[o]} | {od['orders']} | {od['filled']} | {pct(od['fill_rate_pct'])} | {pct(p.get('median_risk_pct'), 2)} | too few to read | too few to read | too few to read (raw {r(p.get('net_per_trade'))} / {r(op.get('net_per_trade'))}) | too few to read | too few to read | {top5(p.get('concentration'))} | {el} | {v} |")
        else:
            w(f"| {names[o]} | {od['orders']} | {od['filled']} | {pct(od['fill_rate_pct'])} | {pct(p['median_risk_pct'], 2)} | {pct(p['p3R_pct'])} | {pct(p['stopped_within_3_sessions_pct'])} | {r(p['net_per_trade'])} / {r(op['net_per_trade'])} | {rng(p['net_per_day'])} | {rng(p['excess_matched_per_day'])} | {top5(p['concentration'])} | {el} | {v} |")
    w("")
    for o in (("bs10_l5", "bs10_c10") if pool == "VCP2" else ()):
        q = e["orders"][o]["whole"]["pess"].get("by_quarter") or {}
        w(f"- {names[o]}, by quarter of the signal (net R per trade, trades): " + "; ".join(f"{k} {r(v['net_per_trade'])} ({v['trades']})" for k, v in q.items()) + ".")
    w("")
v2 = bs["A1"]["VCP2"]["orders"]
w(f"Reading: the contraction-low stop is the only VCP2 order that loses less than study 3's ({r(v2['bs10_c10']['whole']['pess']['net_per_trade'])} against {r(v2['bs20_l5']['whole']['pess']['net_per_trade'])}R per trade), "
  f"but its range per day still includes zero and it does not beat same-volatility stocks with a range above zero; buying at the 10-session high with the 5-session-low stop makes no difference ({r(v2['bs10_l5']['whole']['pess']['net_per_trade'])}R). "
  "The contraction lifts the rate of big moves (study 3) without turning it into money on a buy-stop.\n")

# ---------------------------------------------------------------- A2
w("## 3. A2: a wider stop floor in study 1 (EXPLORATORY)\n")
w(f"Study 1's entry at the next open, stop under the last three days' low (LOW3), half sold at +3R and the rest trailed, 40 sessions; {a2['window']}. Three floors: {'; '.join(f'{k} = {v}' for k, v in a2['variants'].items())}. "
  "Every variant holds exactly the same trades (the too-wide rule is judged on the raw stop); only the stop moves. "
  "Two ways to count: **net R** (the result in units of the trade's own risk: what a trader risking the same rupees on every trade earns) and **net % of the entry** (the result per rupee put into the stock). "
  "A wider stop makes each R bigger in rupees, so R can rise while the money made per rupee falls. Verdict words: \"support\" = the per-day difference in net % of the entry against the 0.5 floor has a range above zero; \"relabels R only\" = net R rises but the money per rupee does not; \"no support\" = net R does not rise.\n")
SIX = (("BASE", "F10"), ("BASE", "P35"), ("SPAN_0_0.8", "F10"), ("RISK_0_1.5", "F10"), ("MOTION_20", "F10"), ("LEADER_95", "F10"))
w("Six rows that matter (every row and floor of study 1's section 6, 14 rows x 3 floors, is in `design/data/followup_tests.json`, `A2.rows`). Arrows read: the 0.5 floor -> this floor.\n")
w("| Row | Floor | Trades | Median risk | Stopped within 3 sessions | Net R per trade | Net % of entry per trade | Change in net % of entry per day vs the 0.5 floor (range) | Verdict |")
w("|---|---|---|---|---|---|---|---|---|")
for rid, k in SIX:
    row = a2["rows"][rid]; v0, v = row["variants"]["F05"], row["variants"][k]
    w(f"| {row['words']} | {k} | {row['trades']:,} | {pct(v0['median_risk_pct'], 2)} -> {pct(v['median_risk_pct'], 2)} | {pct(v0['stopped_within_3_sessions_pct'])} -> {pct(v['stopped_within_3_sessions_pct'])} | "
      f"{r(v0['net_R_per_trade'])} -> {r(v['net_R_per_trade'])} | {r(v0['net_pct_of_entry_per_trade'], 2)}% -> {r(v['net_pct_of_entry_per_trade'], 2)}% | {rng(v['paired_diff_net_pct_per_day_vs_F05'], 2)} | {v['verdict']} |")
allv = [(rid, k, row["variants"][k]) for rid, row in a2["rows"].items() for k in ("F10", "P35")]
npos = sum(1 for _, _, v in allv if v["paired_diff_net_pct_per_day_vs_F05"] and v["paired_diff_net_pct_per_day_vs_F05"]["lo"] > 0)
vc = {}
for _, _, v in allv: vc[v["verdict"]] = vc.get(v["verdict"], 0) + 1
w(f"\nAcross all {len(allv)} row-and-floor cells, {npos} have a per-day change in net % of the entry with a range above zero; verdicts: " + "; ".join(f"{k} {n}" for k, n in sorted(vc.items())) + ".")
b = a2["rows"]["BASE"]["variants"]
w("")
w(f"Reading: for the average liquid stock the 1.0-normal-day floor cuts the stopped-within-3-sessions share from {pct(b['F05']['stopped_within_3_sessions_pct'])} to {pct(b['F10']['stopped_within_3_sessions_pct'])} and lifts net R per trade from {r(b['F05']['net_R_per_trade'])} to {r(b['F10']['net_R_per_trade'])}, "
  f"but the average net result per trade in % of the entry falls from {r(b['F05']['net_pct_of_entry_per_trade'], 2)}% to {r(b['F10']['net_pct_of_entry_per_trade'], 2)}% (3.5% floor: {r(b['P35']['net_pct_of_entry_per_trade'], 2)}%). "
  "The wider stop is hit less often, but each loss is bigger, and the cost is the same 0.40% of the entry whatever the stop: a wider stop only spreads it over a bigger R. For the average stock the higher R is a relabelling. "
  f"For the strongest stocks (LEADER_95) and the 20%-in-5-sessions movers (MOTION_20) the 1.0 floor raised the money per rupee per trade as well ({r(a2['rows']['LEADER_95']['variants']['F05']['net_pct_of_entry_per_trade'], 2)}% to {r(a2['rows']['LEADER_95']['variants']['F10']['net_pct_of_entry_per_trade'], 2)}%; "
  f"{r(a2['rows']['MOTION_20']['variants']['F05']['net_pct_of_entry_per_trade'], 2)}% to {r(a2['rows']['MOTION_20']['variants']['F10']['net_pct_of_entry_per_trade'], 2)}%), but the per-day change has a range that includes zero, so by the registered rule it counts as not shown. "
  "Rows whose stops were already wide (6%+) are almost unchanged, because the floor rarely binds there.\n")

# ---------------------------------------------------------------- A3
a3 = bs["A3"]
w("## 4. A3: who is buying, crossed with a history of big moves (EXPLORATORY)\n")
w(f"Insider data in this copy: filings {a3['coverage']['insider_filed']}; the insider flag exists from {a3['coverage']['PI_defined_from']}, the foreign-holding change from {a3['coverage']['PS_FII_defined_from']}. A pool combining both starts at the later date.\n")
w("**Counts first.**\n")
w("| Pool | Window | First entries | 10-session-high orders | Fills | 20-session-high orders | Fills |")
w("|---|---|---|---|---|---|---|")
pools = ("C3R", "PI", "PS_FII", "PI_C3R", "PSF_C3R", "WHO_C3R")
for n in pools:
    e = a3["pools"][n]; o10, o20 = e["orders"]["bs10_l5"]["whole"]["orders"], e["orders"]["bs20_l5"]["whole"]["orders"]
    w(f"| {n}: {e['words']} | {e['window']} | {e['first_entries']} | {o10['orders']} | {o10['filled']} | {o20['orders']} | {o20['filled']} |")
w("")
w("**Results, 10-session-high order** (and the 20-session-high order for comparison with study 3).\n")
w("| Pool | Order | Fills | Median risk | Stopped within 3 sessions | Net R per trade | Net R per day (range) | Excess over same volatility, per day (range) | Without top 5 | Early / late net R per trade | Verdict |")
w("|---|---|---|---|---|---|---|---|---|---|---|")
REF = ("C3R", "PI", "PS_FII")
def a3row(label, e, o, ref=False):
    b = e["orders"][o]; p = b["whole"]["pess"]
    if ref: e = dict(e, verdict={k: "reference, not a test cell" + (" (meets the numbers of the support test)" if v == "support" else "") for k, v in e["verdict"].items()})
    el = f"{r(b.get('early', {}).get('pess', {}).get('net_per_trade'))} / {r(b.get('late', {}).get('pess', {}).get('net_per_trade'))}"
    if p.get("trades", 0) < MINF:
        w(f"| {label} | {o} | {p.get('trades', 0)} | {pct(p.get('median_risk_pct'), 2)} | too few to read | too few to read | too few to read | too few to read | too few to read | too few to read | {e['verdict'][o]} |")
    else:
        w(f"| {label} | {o} | {p['trades']} | {pct(p['median_risk_pct'], 2)} | {pct(p['stopped_within_3_sessions_pct'])} | {r(p['net_per_trade'])} | {rng(p['net_per_day'])} | {rng(p['excess_matched_per_day'])} | {top5(p['concentration'])} | {el} | {e['verdict'][o]} |")
for n in pools:
    for o in ("bs10_l5", "bs20_l5"): a3row(n, a3["pools"][n], o, ref=n in REF)
w("")
pr = a3["pi_risen"]; dv = pr["to_event_evening_descriptive"]
w("**The insider pool split by how far the stock rose between the insider's trade and the filing evening** (pre-registered).\n")
w(f"Of {pr['events']} insider first entries, {pr['under5']} had risen under 5% between the trade and the filing evening and {pr['5plus']} by 5% or more ({pct(pr['share_5plus_pct'])}; median {r(pr['median_risen_pct'], 1)}%); {pr['unknown']} had no trade date. "
  f"On {pr['event_evening_is_the_filing_evening']} of {pr['events']} the first-entry evening is the filing evening; the rest entered the pool later, almost always because the stock was outside the liquid universe on the filing evening and joined it weeks later, often after a run. "
  f"Measured instead to the first-entry evening (descriptive, not pre-registered), {dv['5plus']} events had risen 5% or more ({pct(dv['share_5plus_pct'])}) and {dv['under5']} under 5%. "
  "The earlier audit's figure is this same trade-to-first-entry measure; it is a little higher because it picked the triggering filing by filing date alone, so where one stock had several filings on its latest filing day it could take a different trade date from the registered rule (latest trade date). "
  "For the question \"had the stock already run before I could act\", the trade-to-filing measure is the right one: the filing evening is the first evening anyone outside the company can act. "
  f"So the counts say most of the rise the audit saw came after the filing evening, not between the insider's trade and the filing; the pre-registered split leaves only {pr['5plus']} events in the 5%+ cohort.\n")
w("| Cohort | Order | Fills | Median risk | Stopped within 3 sessions | Net R per trade | Net R per day (range) | Excess over same volatility, per day (range) | Without top 5 | Early / late net R per trade | Verdict |")
w("|---|---|---|---|---|---|---|---|---|---|---|")
lab = {"under5": "risen under 5% (trade to filing)", "5plus": "risen 5%+ (trade to filing)", "ev_under5": "risen under 5% to the event evening (descriptive)", "ev_5plus": "risen 5%+ to the event evening (descriptive)"}
for c in ("under5", "5plus"):
    for o in ("bs20_l5", "bs10_l5"):
        e = a3["pi_split"][c]; e = dict(e, verdict={k: f"pool rule: {v}; split (needs both cohorts): {a3['pi_split_verdict'][k]}" for k, v in e["verdict"].items()}); a3row(lab[c], e, o)
dvf = {c: {o: a3["pi_split"][c]["orders"][o]["whole"]["pess"].get("trades", 0) for o in ("bs20_l5", "bs10_l5")} for c in ("ev_under5", "ev_5plus")}
w("")
w(f"Descriptive cohorts by the rise to the first-entry evening (not pre-registered): under 5% {dvf['ev_under5']['bs20_l5']} / {dvf['ev_under5']['bs10_l5']} fills, 5%+ {dvf['ev_5plus']['bs20_l5']} / {dvf['ev_5plus']['bs10_l5']} fills (20- / 10-session-high order): too few to read; raw figures in the JSON.")
w("")
w(f"Verdict on the split: {a3['pi_split_verdict']['bs20_l5']} (20-session-high order), {a3['pi_split_verdict']['bs10_l5']} (10-session-high order). Raw figures for every cell are in `design/data/followup_tests.json` (`buystops.A3`).\n")

# ---------------------------------------------------------------- forward lanes
fm = LG["_meta"]; fs = fm["feeds"]
w("## 5. The two new forward-paper lanes (owner decision 6)\n")
w(f"`web/tools/paper_ledger_who.py` -> `web/public/data/paper_ledger_who.json` (copy in `design/data/`). Frozen {fm['frozen_on']}, fingerprint {fm['fingerprint']} (rule text and the code it relies on; the ledger refuses to run if either changes). "
  f"Lanes: PI ({fm['lanes']['PI']}) and PS_FII ({fm['lanes']['PS_FII']}). Order, stop, exit and cost: study 3's 20-session-high test, written out in the ledger's `_meta`. "
  f"Every PI row carries `risen_since_trade` and the tag under5 or 5plus. Read rule: {fm['read_rule']}\n")
w("| Lane | Rows | Waiting | Order working | Closed | Read at |")
w("|---|---|---|---|---|---|")
for s in LG["summary"]: w(f"| {s['lane']} | {s['signals']} | {s['waiting']} | {s['order_working']} | {s['closed']} | {s['read']['read_at']} closed |")
w("")
w(f"Feeds: insider filings to {fs['insider.jsonl']['latest_filed_date']} ({fs['insider.jsonl']['calendar_days_before_ledger_session']} calendar days before the ledger's session {fs['ledger_session']}); "
  f"shareholding publications to {fs['shareholding.jsonl']['latest_published']} ({fs['shareholding.jsonl']['calendar_days_before_ledger_session']} days; latest quarter {fs['shareholding.jsonl']['latest_quarter_end']}). "
  "Signals count only after the 13 Nov 2026 close, so both lanes start empty; that is correct. They get new events only when these feeds are refreshed, which happens on the local machine.\n")

w("## 6. Limits\n")
w("- One window (the same 15 months the hypotheses came from): every result is exploratory.")
w("- Insider filings start in 2026 and the foreign-holding change covers two quarters: every who-is-buying cell is a short-window cell.")
w("- Daily bars only: the fill day's order is unknown; the pessimistic bound is shown (the optimistic is in the JSON, and for A1 in the table).")
w("- The fund screen is the heuristic of study 1; the official list replaces it in the local re-run.")
w("- The A2 \"net % of the entry\" assumes the same rupees in every trade; net R assumes the same rupees at risk. They answer different questions; the report gives both.\n")
w("## 7. Files\n")
w("- Registration: `design/FOLLOWUP_TESTS_PREREG_2026-11-14.md` (written before the run; section 6 = the local re-run)")
w("- Helpers: `web/tools/followup_core.py`; tests `web/tools/test_followup_core.py`")
w("- Tests: `tools/research/followup_tests.py` -> `design/data/followup_tests.json`; this report: `tools/research/followup_report.py`")
w("- Forward paper: `web/tools/paper_ledger_who.py` -> `web/public/data/paper_ledger_who.json`, `design/data/paper_ledger_who.json`")
w("- Local re-run: `tools/research/run_local_2010.py`; tests `tools/research/test_run_local_2010.py`")
OUT.write_text("\n".join(L) + "\n", encoding="utf-8")
print(f"wrote {OUT} ({len(L)} lines)")
