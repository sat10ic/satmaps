#!/usr/bin/env python3
"""A first reason reader (18 Nov 2026; design/EDGE_HUNT_D_PREREG_2026-11-18.md, part 3). A baseline tagger, NOT a language-model reading.

Reads the category and subject line of NSE announcements (design/data/feeds/announcements.jsonl, or --archive <file> on the local machine:
same row shape) and the bulk / block deals file, and tags seven reasons a company may be re-rated:
  ORDERS      orders or contracts won                  CAPACITY   capacity, expansion, a new plant
  OWNER       a stake bought or changed hands (takeover-code disclosures, open offer, promoter change)
  MONEY       money raised: preferential issue, warrants, QIP, rights (not staff options)
  BONUS_SPLIT bonus or split                           UPDATE     business update, guidance, strong-performance press release, investor presentation
  DEAL        agreement, partnership, licence, acquisition by the company
  FUND_BUY    (deals file) a bulk or block BUY by a mutual fund, insurer, bank or foreign investor
Output design/data/reason_reader.json and design/REASON_READER_2026-11-18.md: tonight's leaders with their fresh reasons, CUPID's rows as a
check, and two descriptive splits (fund buys before leader signals since January 2026; reasons before leader signals in the weeks the feed
is dense). It does not claim that reasons separate winners: that needs the full archive.
Usage, from SatMaps/: BHAV=<folder> python3 tools/research/reason_reader.py [--archive FILE] [--md-only]
"""
import argparse, json, re, sys, warnings
from collections import Counter, defaultdict
from datetime import date, timedelta
from pathlib import Path
import numpy as np

HERE = Path(__file__).resolve().parent; ROOT = HERE.parents[1]
sys.path.insert(0, str(ROOT / "web" / "tools")); sys.path.insert(0, str(HERE)); warnings.simplefilter("ignore")
FEEDS = ROOT / "design" / "data" / "feeds"; OUT = ROOT / "design" / "data" / "reason_reader.json"; MD = ROOT / "design" / "REASON_READER_2026-11-18.md"
FRESH_DAYS = 30
FUND_CLASSES = ("MF", "FPI", "INSURANCE", "BANK")
WORDS = {"ORDERS": "orders won", "CAPACITY": "capacity or a new plant", "OWNER": "a stake changed hands", "MONEY": "money raised", "BONUS_SPLIT": "bonus or split",
         "UPDATE": "business update or guidance", "DEAL": "agreement or acquisition", "FUND_BUY": "a fund bought in a bulk or block deal"}
RX = {
    "ORDERS": re.compile(r"bagging|receiving of orders|order win|wins? .{0,30}order|order(s)? (worth|received|secured|bagged)|letter of (award|intent|acceptance)|contract (awarded|won|received)|secures? .{0,40}(order|contract)", re.I),
    "CAPACITY": re.compile(r"capacity|expansion|commission(ed|ing)|new (plant|facility|unit)|greenfield|brownfield|commencement of (commercial )?production", re.I),
    "OWNER": re.compile(r"regulation 29\s*\(\s*[12]\s*\)|substantial acquisition of shares|open offer|change in promoter|change of control|strategic invest|acquisition of shares by (the )?promoter", re.I),
    "MONEY": re.compile(r"preferential|warrant|qualified institutions? placement|\bqip\b|rights issue|fund ?rais", re.I),
    "BONUS_SPLIT": re.compile(r"\bbonus\b|sub-?division|stock split|split of (equity )?shares", re.I),
    "UPDATE": re.compile(r"business update|guidance|outlook|strong .{0,20}performance|record (revenue|sales|quarter|order)|highest[- ]ever|order book", re.I),
    "DEAL": re.compile(r"agreement|memorandum of understanding|\bmou\b|partnership|joint venture|licen[cs]e|exclusive|acquisition(?! of shares)(?!s? of shares)", re.I),
}
NOT_MONEY = re.compile(r"esop|esos|esps|employee stock|stock option", re.I)
SKIP_CATS = ("Action(s) taken", "Action(s) initiated", "Price movement", "Spurt in Volume", "News Verification", "Clarification", "Reply to Clarification", "Pendency of Litigation", "Trading Window", "Copy of Newspaper Publication", "Certificate under SEBI", "Shareholders meeting", "Board Meeting", "Loss/Duplicate", "Resignation", "Appointment", "Cessation", "Change in Director", "Analysts/Institutional Investor Meet")


def tag(row):
    """reasons for one announcement row (category + subject words; the feed's own tags are not used: they mark regulators' orders as orders won)"""
    cat = row.get("category") or ""; sub = row.get("subject") or ""; out = set()
    if any(cat.startswith(s) for s in SKIP_CATS): return out
    text = f"{cat} {sub}"
    for k, rx in RX.items():
        if rx.search(text): out.add(k)
    if "MONEY" in out and NOT_MONEY.search(text): out.discard("MONEY")
    if "CAPACITY" in out and re.search(r"branch|registered office|corporate office", text, re.I): out.discard("CAPACITY")
    if re.search(r"significant movement in price|movement in (price|volume)", text, re.I): return set()
    if cat.startswith("Press Release") and not out and re.search(r"financial results|un-?audited|audited", sub, re.I): return set()
    return out


def load_announcements(path):
    rows = []
    for line in Path(path).read_text(encoding="utf-8").splitlines():
        if not line.strip(): continue
        r = json.loads(line)
        if r.get("kind", "ANNOUNCEMENT") != "ANNOUNCEMENT" or not r.get("symbol") or not r.get("date"): continue
        t = tag(r)
        if t: rows.append({"sym": r["symbol"], "date": r["date"][:10], "reasons": sorted(t), "subject": (r.get("subject") or "")[:220], "category": r.get("category")})
    return rows


def load_fund_buys():
    rows = []
    for line in (FEEDS / "deals.jsonl").read_text(encoding="utf-8").splitlines():
        r = json.loads(line)
        if r.get("side") == "BUY" and r.get("client_class") in FUND_CLASSES and not r.get("round_trip"):
            rows.append({"sym": r["symbol"], "date": r["date"][:10], "client": r["client"], "kind": r["kind"], "value_cr": r.get("value_cr"), "cls": r["client_class"]})
    return rows


def study(archive):
    import edge_hunt_d as D, paper_portfolio_leaders as PL
    from stalk_core import score_day
    E = D.E; ann = load_announcements(archive); fb = load_fund_buys()
    feed_dates = sorted({r["date"] for r in ann}); feed_last = feed_dates[-1]; per_month = Counter(r["date"][:7] for r in ann)
    by_sym = defaultdict(list)
    for r in ann: by_sym[r["sym"]].append(r)
    fb_sym = defaultdict(list)
    for r in fb: fb_sym[r["sym"]].append(r)
    P, AGE = D.load(""); T = P.T; dates = [str(d) for d in P.dates]; t = T - 1
    js, rs, adr, state, breadth = PL.evening_pool(P, AGE, t, score_day(P, t)); lo = (date.fromisoformat(feed_last) - timedelta(days=FRESH_DAYS)).isoformat()
    leaders = []
    for j, r in zip(js, rs):
        s = P.syms[int(j)]; items = [x for x in by_sym.get(s, []) if x["date"] >= lo]; fbs = [x for x in fb_sym.get(s, []) if x["date"] >= lo]
        reasons = sorted({k for x in items for k in x["reasons"]} | ({"FUND_BUY"} if fbs else set()))
        leaders.append({"sym": s, "rank": round(float(r), 1), "reasons": reasons, "count": len(reasons),
                        "rows": [{"date": x["date"], "reasons": x["reasons"], "subject": x["subject"]} for x in sorted(items, key=lambda x: x["date"], reverse=True)[:6]],
                        "fund_buys": [{"date": x["date"], "client": x["client"], "value_cr": x["value_cr"]} for x in sorted(fbs, key=lambda x: x["date"], reverse=True)[:3]]})
    # --- leader first-time signals (strength rank 95+, seasoned, no such evening in the previous 20 sessions), full store
    days = E.prepare(P, AGE, 126, T - 2); cfg = dict(E.BASE, seasoned=True); lead = E.leader_orders(days, cfg); last_seen = {}; events = []
    for tt in sorted(days):
        for i in lead[tt]:
            j = int(days[tt]["js"][i])
            if tt - last_seen.get(j, -999) > 20: events.append((tt, j))
            last_seen[j] = tt
    def fwd(tt, j, n):
        if tt + n > T - 1 or not np.isfinite(P.AC[tt, j]): return None, None
        seg = P.AC[tt + 1:tt + 1 + n, j]
        if not np.isfinite(seg).any(): return None, None
        return float(np.nanmax(seg) / P.AC[tt, j] - 1), (float(P.AC[tt + n, j] / P.AC[tt, j] - 1) if np.isfinite(P.AC[tt + n, j]) else None)
    def block(rows):
        mx = [r[0] for r in rows if r[0] is not None]; en = [r[1] for r in rows if r[1] is not None]
        return {"signals": len(mx), "doubled_per_100": None if not mx else round(100 * float(np.mean(np.array(mx) >= 1.0)), 2), "up50_per_100": None if not mx else round(100 * float(np.mean(np.array(mx) >= 0.5)), 1),
                "typical_result_pct": None if not en else round(100 * float(np.median(en)), 1), "down20_per_100": None if not en else round(100 * float(np.mean(np.array(en) <= -0.2)), 1)}
    # split 1: fund buys in the previous 20 sessions, signals from 2026-01-29 (the deals file starts 2026-01-01), 60-session outcome
    fb_idx = defaultdict(set)
    for r in fb:
        if r["date"] in dates: fb_idx[r["sym"]].add(dates.index(r["date"]))
    w, wo = [], []
    for tt, j in events:
        if dates[tt] < "2026-01-29" or tt + 60 > T - 1: continue
        (w if any(tt - 20 <= u <= tt for u in fb_idx.get(P.syms[j], ())) else wo).append(fwd(tt, j, 60))
    split_fund = {"signals_from": "2026-01-29", "signals_to": dates[T - 61], "outcome_sessions": 60, "with_fund_buy": block(w), "without": block(wo)}
    # split 2: any reason in the previous 30 calendar days, only in the weeks the feed is dense, 20-session outcome
    d_lo = (date.fromisoformat(feed_dates[0]) + timedelta(days=FRESH_DAYS)).isoformat()
    by_reason = defaultdict(list); w, wo = [], []
    if d_lo:
        for tt, j in events:
            dt = dates[tt]
            if dt < d_lo or dt > feed_last or tt + 20 > T - 1: continue
            lo2 = (date.fromisoformat(dt) - timedelta(days=FRESH_DAYS)).isoformat(); s = P.syms[j]
            rs_ = {k for x in by_sym.get(s, []) if lo2 <= x["date"] <= dt for k in x["reasons"]} | ({"FUND_BUY"} if any(lo2 <= x["date"] <= dt for x in fb_sym.get(s, [])) else set())
            f = fwd(tt, j, 20); (w if rs_ else wo).append(f)
            for k in rs_: by_reason[k].append(f)
    def blk20(rows):
        en = [r[1] for r in rows if r[1] is not None]; mx = [r[0] for r in rows if r[0] is not None]
        return {"signals": len(en), "typical_result_pct": None if not en else round(100 * float(np.median(en)), 1), "up20_per_100": None if not mx else round(100 * float(np.mean(np.array(mx) >= 0.2)), 1),
                "down10_per_100": None if not en else round(100 * float(np.mean(np.array(en) <= -0.1)), 1)}
    split_reason = {"signals_from": d_lo, "signals_to": feed_last, "outcome_sessions": 20, "with_a_reason": blk20(w), "without": blk20(wo), "by_reason": {k: blk20(v) for k, v in sorted(by_reason.items())}}
    cup = sorted(by_sym.get("CUPID", []), key=lambda x: x["date"])
    return {"_meta": {"built_by": "tools/research/reason_reader.py", "baseline_tagger_not_a_language_model": True, "announcements_file": str(Path(archive).name), "tagged_rows": len(ann),
                      "feed_first": feed_dates[0], "feed_last": feed_last, "tagged_rows_by_month": dict(sorted(per_month.items())), "fund_buys": len(fb), "prices_to": dates[-1], "fresh_days": FRESH_DAYS,
                      "caution": "subject lines only; the feed is dense for about its last 90 days; splits are descriptive and thin"},
            "reason_counts": dict(Counter(k for r in ann for k in r["reasons"]).most_common()),
            "leaders_tonight": {"evening": dates[t], "market_state": state, "count": len(leaders), "with_a_reason": sum(1 for x in leaders if x["count"]), "with_two_or_more": sum(1 for x in leaders if x["count"] >= 2),
                                "reason_counts": dict(Counter(k for x in leaders for k in x["reasons"]).most_common()), "rows": leaders},
            "cupid": [{"date": x["date"], "reasons": x["reasons"], "subject": x["subject"]} for x in cup], "split_fund_buy": split_fund, "split_reason": split_reason}


def render(doc):
    m = doc["_meta"]; L = doc["leaders_tonight"]; sf = doc["split_fund_buy"]; sr = doc["split_reason"]; out = []
    out += ["# A first reason reader: what changed at tonight's leaders (18 Nov 2026)", "", "Attribution-ID: attr-satmaps-cloud-edge-hunt-d-20261118-122", "",
            f"**A baseline tagger, not a language-model reading.** It reads only the category and subject line of each filing ({m['tagged_rows']:,} tagged rows, {m['feed_first']} to {m['feed_last']}; dense only from about September 2026) "
            f"and {m['fund_buys']:,} fund purchases in bulk and block deals. The filings' text is not in this copy. Prices to {m['prices_to']}; filings stop {m['feed_last']}, so anything filed since is missing. Generated from `design/data/reason_reader.json`.", "",
            "## Tonight's leaders and their reasons", "",
            f"{L['count']} leaders on {L['evening']}. **{L['with_a_reason']} have at least one fresh reason** (filed in the {m['fresh_days']} days to {m['feed_last']}); {L['with_two_or_more']} have two or more; {L['count'] - L['with_a_reason']} have none.", "",
            "Most common: " + ", ".join(f"{WORDS[k]} ({v})" for k, v in L["reason_counts"].items()) + ".", "",
            "| Leader | Strength rank | Reasons | Latest filing that says so |", "|---|---|---|---|"]
    for x in sorted(L["rows"], key=lambda x: (-x["count"], -x["rank"])):
        why = "; ".join(WORDS[k] for k in x["reasons"]) or "none found"
        last = (x["rows"][0]["date"] + ": " + re.sub(r"^.*?has informed the Exchange (about|regarding) ", "", x["rows"][0]["subject"])[:120]) if x["rows"] else (f"{x['fund_buys'][0]['date']}: {x['fund_buys'][0]['client'][:60]} bought Rs {x['fund_buys'][0]['value_cr']} crore" if x["fund_buys"] else "")
        out.append(f"| {x['sym']} | {x['rank']:.0f} | {why} | {last.replace('|', '/')} |")
    out += ["", "## Check: does it see Cupid's reasons?", "", f"{len(doc['cupid'])} tagged Cupid filings in the feed:", ""]
    out += [f"- {x['date']}: {', '.join(WORDS[k] for k in x['reasons'])}. \"{re.sub(r'^.*?has informed the Exchange (about|regarding) ', '', x['subject'])[:150]}\"" for x in doc["cupid"]]
    a, b = sf["with_fund_buy"], sf["without"]
    out += ["", "## Two thin, descriptive splits", "",
            f"**Fund bought in the 20 sessions before a new leader signal** (signals {sf['signals_from']} to {sf['signals_to']}, 60 sessions on):", "",
            "| | Signals | Doubled, per 100 | Up 50%+, per 100 | Typical result | Down 20%+, per 100 |", "|---|---|---|---|---|---|",
            f"| With a fund buy | {a['signals']} | {a['doubled_per_100']} | {a['up50_per_100']} | {a['typical_result_pct']}% | {a['down20_per_100']} |", f"| Without | {b['signals']} | {b['doubled_per_100']} | {b['up50_per_100']} | {b['typical_result_pct']}% | {b['down20_per_100']} |", ""]
    a, b = sr["with_a_reason"], sr["without"]
    out += [f"**Any tagged reason in the 30 days before a new leader signal** (signals {sr['signals_from']} to {sr['signals_to']}, 20 sessions on):", ""]
    if a["signals"] + b["signals"] < 20:
        out += [f"Only {a['signals'] + b['signals']} signals qualify: the feed starts {m['feed_first']}, so a signal needs 30 days of filings behind it and 20 sessions of prices ahead. Too few to print.", ""]
    else:
        out += ["| | Signals | Typical result | Up 20%+ at some point, per 100 | Down 10%+, per 100 |", "|---|---|---|---|---|",
                f"| With a reason | {a['signals']} | {a['typical_result_pct']}% | {a['up20_per_100']} | {a['down10_per_100']} |", f"| Without | {b['signals']} | {b['typical_result_pct']}% | {b['up20_per_100']} | {b['down10_per_100']} |"]
        out += [f"| ... {WORDS[k]} | {v['signals']} | {v['typical_result_pct']}% | {v['up20_per_100']} | {v['down10_per_100']} |" for k, v in sr["by_reason"].items() if v["signals"] >= 5]
    out += ["", "Neither split can carry a conclusion: a handful of signals on one stretch.", "",
            "## What this is and is not", "",
            "- It shows the idea works mechanically: a leader list with a reason column, built from filings.",
            "- It cannot yet say whether a reason separates the Cupids from ordinary strong charts. That needs the full archive (years of filings, so that 60-session and longer outcomes exist) and a reading of the filing text, not the subject line.",
            "- On the local machine: `python tools/research/reason_reader.py --archive <announcements archive file>` runs the same code on the full archive. A language-model tagger then has this table as the baseline to beat.", ""]
    return "\n".join(out)


def main(argv=None):
    ap = argparse.ArgumentParser(); ap.add_argument("--archive", default=str(FEEDS / "announcements.jsonl")); ap.add_argument("--md-only", action="store_true"); a = ap.parse_args(argv)
    if not a.md_only: OUT.write_text(json.dumps(study(a.archive), indent=1, ensure_ascii=False) + "\n", encoding="utf-8")
    doc = json.loads(OUT.read_text(encoding="utf-8")); MD.write_text(render(doc), encoding="utf-8")
    L = doc["leaders_tonight"]; print("leaders", L["count"], "with a reason", L["with_a_reason"], "| fund split", doc["split_fund_buy"]["with_fund_buy"], doc["split_fund_buy"]["without"], "| reason split", doc["split_reason"]["with_a_reason"], doc["split_reason"]["without"])


if __name__ == "__main__":
    main()
