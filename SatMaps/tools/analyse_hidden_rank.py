"""Infer bananapatterns' hidden selection rank: compare the 103 published book
trades against the full scanner population (episodes.csv) on every entry-time
feature the scanner itself records."""
import csv, json, statistics as st
from collections import Counter
from datetime import datetime
from pathlib import Path

AUD = Path(r"C:\Users\satta\Downloads\Tradetm\bananapatterns-audit")

trades = json.load(open(AUD / "raw" / "data_data.json", encoding="utf-8"))["trades"]
episodes = list(csv.DictReader(open(AUD / "fresh" / "extracts" / "episodes.csv", encoding="utf-8")))

tok_map = {}
try:
    for r in csv.DictReader(open(AUD / "fresh" / "identity_join.csv", encoding="utf-8")):
        tok_map[r["token"]] = r["sym"].upper()
except FileNotFoundError:
    pass

def real_sym(ep):
    s = (ep.get("public_sym") or "").upper()
    return tok_map.get(s, s)

pop_by_sym = {}
for e in episodes:
    pop_by_sym.setdefault(real_sym(e), []).append(e)

def num(v):
    try:
        return float(v)
    except (TypeError, ValueError):
        return None

def dte(s):
    try:
        return datetime.strptime(s[:10], "%Y-%m-%d").date()
    except Exception:
        return None

FEATURES = ["entry_rs", "entry_coil", "entry_dry", "entry_dryDepth", "entry_udBase",
            "entry_vs50", "entry_vs200", "entry_fromHigh", "entry_aboveLow",
            "entry_distpiv", "entry_baseWk", "entry_baseDepth"]

sample_syms = [real_sym(e) for e in episodes[:5]]
print("sample resolved population symbols:", sample_syms)

matched, unmatched = [], []
for t in trades:
    sym = t["symbol"].upper()
    ed = dte(t["entry_date"])
    cands = pop_by_sym.get(sym, [])
    best, best_gap = None, 999
    for e in cands:
        bd = dte(e.get("bo_date") or "")
        if bd and ed:
            gap = abs((ed - bd).days)
            if gap < best_gap:
                best, best_gap = e, gap
    rec = {"trade": t, "ep": best, "gap": best_gap}
    if best and best_gap <= 10:
        matched.append(rec)
    else:
        unmatched.append(rec)

print(f"\ntrades: {len(trades)} | matched to a population leg within 10d: {len(matched)} | unmatched: {len(unmatched)}")
if unmatched:
    print("sample unmatched trade symbols:", [t['trade']['symbol'] for t in unmatched[:6]])

pop_vals = {f: [num(e.get(f)) for e in episodes if num(e.get(f)) is not None] for f in FEATURES}
trade_vals = {f: [num(r["ep"].get(f)) for r in matched if num(r["ep"].get(f)) is not None] for f in FEATURES}

print()
print("== FEATURE SELECTION PROFILE (matched trades vs full population) ==")
print(f"{'feature':18} {'trades med':>10} {'pop med':>10} {'trades Q1':>10} {'trades Q3':>10} {'pop in Q1-Q3':>12}")
for f in FEATURES:
    tv, pv = trade_vals[f], pop_vals[f]
    if not tv or not pv:
        continue
    tv_s, pv_s = sorted(tv), sorted(pv)
    t_med = tv_s[len(tv_s)//2]
    p_med = pv_s[len(pv_s)//2]
    q1, q3 = tv_s[len(tv_s)//4], tv_s[len(tv_s)*3//4]
    inband = sum(1 for v in pv_s if q1 <= v <= q3)
    share = 100.0 * inband / len(pv_s)
    print(f"{f:18} {t_med:10.2f} {p_med:10.2f} {q1:10.2f} {q3:10.2f} {share:11.1f}%")

tr_r = [t["R"] for t in trades]
print(f"\nbook trades: n={len(tr_r)} win={sum(1 for x in tr_r if x > 0)} avgR={st.mean(tr_r):.2f}")
ep_played = [e for e in episodes if e.get("outcome") == "played" and num(e.get("ret_pct")) is not None]
ep_rets = [num(e["ret_pct"]) for e in ep_played]
print(f"population played legs: n={len(ep_rets)} win={sum(1 for x in ep_rets if x > 0)} avg={st.mean(ep_rets):.2f}%")
m_ep_ret = [num(r['ep'].get('ret_pct')) for r in matched if num(r['ep'].get('ret_pct')) is not None]
if m_ep_ret:
    print(f"matched legs' own ret_pct: n={len(m_ep_ret)} median={st.median(m_ep_ret):.2f}% avg={st.mean(m_ep_ret):.2f}%")

bn = Counter(int(num(r['ep'].get('base_num'))) for r in matched if num(r['ep'].get('base_num')) is not None)
print("\nbase_num distribution (matched):", dict(sorted(bn.items())))

ind = Counter((r['ep'].get('subgroup') or r['ep'].get('industry') or '?') for r in matched)
print("\nindustry concentration (matched, top 8):")
for k, c in ind.most_common(8):
    print(f"  {k}: {c}")

gaps = [r["gap"] for r in matched]
print(f"\nentry lag after breakout (days): median={st.median(gaps):.0f} mean={st.mean(gaps):.1f} "
      f"<=2d: {sum(1 for g in gaps if g <= 2)}  3-7d: {sum(1 for g in gaps if 2 < g <= 7)}  >7d: {sum(1 for g in gaps if g > 7)}")

mc = []
try:
    for r in csv.DictReader(open(AUD / "fresh" / "stock_industry_map_resolved.csv", encoding="utf-8")):
        sym = r["sym"].upper()
        if any(x["trade"]["symbol"].upper() == sym for x in matched) and r["mcap_cr"]:
            mc.append(float(r["mcap_cr"]))
    if mc:
        print(f"\ntraded-name mcap (Cr): median={st.median(mc):.0f}  min={min(mc):.0f}  max={max(mc):.0f}")
except FileNotFoundError:
    pass

json.dump({"matched": len(matched), "unmatched": len(unmatched)},
          open(AUD / "fresh" / "hidden_rank_analysis.json", "w"), indent=1)
print("\nsaved: hidden_rank_analysis.json")
