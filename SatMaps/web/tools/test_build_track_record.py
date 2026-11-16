#!/usr/bin/env python3
"""Checks for build_track_record.py (16 Nov 2026). Script-style: python web/tools/test_build_track_record.py (needs $BHAV; about 4 minutes).

1. byte-stable: a fresh build equals the files on disk byte for byte; the payload is under 1 MB and carries no verdict or edge words.
2. second implementation: 20 seeded-random calls re-scored by a plain loop that reads the raw NSE CSV files itself (no panel, no numpy).
3. cut-store: the store cut at 2026-11-11 (STALK_UNTIL) gives the same inputs for every call and the same fill and result for every
   call that had filled or closed by the cut; no call reads a session before its own first session.
4. denominators: the S1 states add up to the frozen rows, recounted straight from the jsonl files.
5. report: every number in design/TRACK_RECORD_AUDIT_2026-11-16.md equals a number in its frozen source design/data/track_record_audit_2026-11-16.json
   (the dated report is point-in-time; the nightly track_record_audit.json keeps moving).
"""
import csv
import glob
import json
import os
import random
import re
import sys
from datetime import datetime
from pathlib import Path

H = Path(__file__).resolve().parent
SAT = H.parents[1]
sys.path.insert(0, str(H))

FAILS = []


def check(cond, msg):
    print(("ok   " if cond else "FAIL ") + msg)
    if not cond:
        FAILS.append(msg)


# ---------------------------------------------------------------- 2. plain second implementation from the raw files
def raw_store(symbols):
    bhav = os.environ["BHAV"]
    by_date = {}
    for p in glob.glob(os.path.join(bhav, "*.csv")):
        with open(p, encoding="utf-8", errors="ignore") as fh:
            r = csv.reader(fh)
            head = [h.strip().upper() for h in next(r, [])]
            if "DATE1" not in head:
                continue
            first = next(r, None)
            if not first:
                continue
            d = datetime.strptime(first[head.index("DATE1")].strip(), "%d-%b-%Y").strftime("%Y-%m-%d")
            if d not in by_date or os.path.basename(p).lower().startswith("sec_"):
                by_date[d] = p
    dates = sorted(by_date)
    bars = {s: {} for s in symbols}
    for d in dates:
        with open(by_date[d], encoding="utf-8", errors="ignore") as fh:
            r = csv.reader(fh)
            head = [h.strip().upper() for h in next(r, [])]
            ix = {k: head.index(k) for k in ("SYMBOL", "SERIES", "PREV_CLOSE", "OPEN_PRICE", "HIGH_PRICE", "LOW_PRICE", "CLOSE_PRICE")}
            for row in r:
                s = row[ix["SYMBOL"]].strip()
                if s not in bars or row[ix["SERIES"]].strip() not in ("EQ", "BE"):
                    continue
                try:
                    v = [float(row[ix[k]]) for k in ("OPEN_PRICE", "HIGH_PRICE", "LOW_PRICE", "CLOSE_PRICE", "PREV_CLOSE")]
                except ValueError:
                    continue
                if v[3] <= 0 or v[4] <= 0:
                    continue
                bars[s][d] = v
    return dates, bars


def plain_score(call, dates, b):
    """call: dict(entry_rule, entry, stop, horizon, expiry, first_session, data_date, exit_rule). b: date -> [o,h,l,c,prev]."""
    i1 = dates.index(call["first_session"])
    last = len(dates) - 1
    if call["entry_rule"] in ("BS_EXPIRY", "LIMIT_EXPIRY"):
        end = max(i for i, d in enumerate(dates) if d <= call["expiry"]) if call["expiry"] <= dates[-1] else 10 ** 9
    else:
        end = i1 + call["horizon"] - 1
    top = min(end, last)
    ca = None
    for i in range(i1, top + 1):
        v = b.get(dates[i])
        if v and abs(v[3] / v[4] - 1) > 0.25:
            ca = i
            break
    if ca == i1:
        return dict(status="VOID")
    if ca is not None:
        top = ca - 1
    # normal day from the 20 sessions up to the data date
    t0 = dates.index(call["data_date"])
    rngs = [b[d][1] / b[d][2] * 100 - 100 for d in dates[t0 - 19:t0 + 1] if d in b]
    nd = sum(rngs) / len(rngs) if len(rngs) >= 15 else None
    nd_rs = nd / 100 * b[dates[t0]][3] if nd and dates[t0] in b else None
    e, s = call["entry"], call["stop"]
    fk = None
    if call["entry_rule"] == "E2":
        fk, fill = i1, b[dates[i1]][0]
    elif call["entry_rule"] == "E1":
        v = b[dates[i1]]
        if v[1] >= e:
            fk, fill = i1, max(e, v[0])
        else:
            return dict(status="NOT_FILLED", nd=nd)
    else:
        for i in range(i1, top + 1):
            v = b.get(dates[i])
            if v and call["entry_rule"] == "LIMIT_EXPIRY":
                if v[1] != v[2] and (v[0] < e or v[2] <= e - 0.05 + 1e-9):
                    fk, fill = i, min(e, v[0])
                    break
            elif v and v[1] >= e:
                fk, fill = i, max(e, v[0])
                break
        if fk is None:
            return dict(status="VOID" if ca is not None else ("NOT_FILLED" if end <= last else "WAITING"), nd=nd)
    if fill <= s:
        return dict(status="CLOSED", fill=fill, result=-0.40, nd=nd)
    risk = fill - s
    stop_now, half_day, parts, done = s, None, [], False
    for i in range(fk, top + 1):
        o, h, l, c, _ = b[dates[i]]
        if half_day is not None and i > half_day:
            stop_now = max(stop_now, fill, b[dates[i - 1]][2])
        if l <= stop_now:
            px = stop_now if i == fk else min(stop_now, o)
            parts.append((0.5 if half_day is not None else 1.0, px))
            done = True
            break
        if call["exit_rule"] == "X5" and half_day is None and h >= fill + risk:
            half_day = i
            parts.append((0.5, fill + risk))
        if i == end:
            parts.append((0.5 if half_day is not None else 1.0, c))
            done = True
            break
    if not done and ca is not None:
        return dict(status="VOID", fill=fill, nd=nd)
    if not done:
        parts.append((0.5 if half_day is not None else 1.0, b[dates[top]][3]))
    res = sum(w * (px / fill - 1) for w, px in parts) * 100 - 0.40
    return dict(status="CLOSED" if done else "OPEN", fill=fill, result=res, nd=nd)


def main():
    import numpy as np
    import build_track_record as B
    import panel_fixed
    import liquid_age

    # ---- 1. full build, byte stability
    P = panel_fixed.load_panel()
    U = liquid_age.liquid_list(P)
    AGE = liquid_age.liquid_age(U)
    pub, audit, rows = B.build(P, AGE, U)
    s_pub = B.dumps(B.clean(pub)) + "\n"
    s_aud = B.dumps(B.clean(audit)) + "\n"
    check(s_pub == B.OUT_PUB.read_text(encoding="utf-8"), "payload on disk equals a fresh build byte for byte")
    check(s_aud == B.OUT_AUDIT.read_text(encoding="utf-8"), "audit JSON on disk equals a fresh build byte for byte")
    check(len(s_pub.encode("utf-8")) < 1_000_000, f"payload under 1 MB ({len(s_pub.encode('utf-8'))} bytes)")
    low = s_pub.lower()
    bad = [w for w in ("edge", "proven", "verdict", "winner", "reject", "adopt", "alpha", "keep it", "works") if re.search(r"\b" + w + r"\b", low)]
    check(not bad, f"no verdict or edge words in the payload {bad}")
    rc = pub["recent_calls"]
    sess = [x["provenance"]["first_session"] for x in rc]
    check(len(set(sess)) == B.RECENT_SESSIONS and sess == sorted(sess, reverse=True), f"recent calls: {B.RECENT_SESSIONS} call sessions, most recent first {sorted(set(sess))}")
    per = {d: sess.count(d) for d in set(sess)}
    check(all(v <= B.RECENT_PER_SESSION for v in per.values()), f"recent calls: at most {B.RECENT_PER_SESSION} per session {per}")
    nov9 = [x["provenance"]["source"] for x in rc if x["provenance"]["first_session"] == "2026-11-09"]
    check(nov9.count("S1") == nov9.count("S2") > 0, f"recent calls: 9 Nov shows frozen lane calls and Muhurat plans alike ({nov9.count('S1')} / {nov9.count('S2')})")
    check(all(x["provenance"].get("group") for x in rc), "every recent call carries its save-time evidence group")
    check(pub["_meta"].get("what_this_is_not") and any("three call days" in t for t in pub["_meta"]["what_this_is_not"]), "_meta.what_this_is_not says there are only three call days")
    check(all(k in pub["_meta"] for k in ("uniform_rule", "what_this_is_not", "latest_price_session")), "_meta carries the rule, what_this_is_not and the data date")

    by_id = {r["id"]: r for r in rows}
    # ---- no session before a call's own first session
    early = [r["id"] for r in rows if r.get("uniform") and r["uniform"].get("fill_date") and r["uniform"]["fill_date"] < r["first_session"]]
    check(not early, f"no fill before the call's first session ({len(early)})")
    dd = [r["id"] for r in rows if r.get("uniform") and not (r["data_date"] < r["first_session"])]
    check(not dd, f"every data date is before the call's first session ({len(dd)})")

    # ---- 2. second implementation on 20 random calls
    pool = sorted([r for r in rows if r.get("uniform") and r["uniform"]["status"] in ("CLOSED", "OPEN", "NOT_FILLED")], key=lambda r: r["id"])
    rnd = random.Random(20261116)
    pick = rnd.sample(pool, 20)
    dates, bars = raw_store({r["symbol"] for r in pick})
    agree = 0
    for r in pick:
        q = plain_score(r, dates, bars[r["symbol"]])
        u = r["uniform"]
        same = q["status"] == u["status"] and (q.get("fill") is None or abs(q["fill"] - u["fill"]) < 1e-6) and \
            (q.get("result") is None or (u["result_pct"] is not None and abs(q["result"] - u["result_pct"]) < 1e-6)) and \
            (q.get("nd") is None or r.get("nd_pct") is None or abs(q["nd"] - r["nd_pct"]) < 0.006)
        if not same:
            print("   mismatch", r["id"], q, {k: u.get(k) for k in ("status", "fill", "result_pct")}, r.get("nd_pct"))
        agree += same
    check(agree == 20, f"plain re-scoring from the raw files agrees on {agree} of 20 random calls "
                       f"({sum(1 for r in pick if r['source'] == 'S1')} S1, {sum(1 for r in pick if r['source'] == 'S2')} S2)")

    # ---- 4. denominators recounted from the files
    ent = res = 0
    for p in glob.glob(str(SAT / "design" / "data" / "lane_ledgers" / "*.jsonl")):
        for line in open(p, encoding="utf-8"):
            t = json.loads(line).get("type")
            ent += t == "entry"
            res += t == "resolution"
    ll = [x for x in audit["reconciliation"] if x["file"] == "web/public/data/lane_ledgers.json"][0]["counted"]
    check(ll["entries"] == ent and ll["resolution_rows"] == res, f"lane ledger rows recounted: {ent} entries, {res} resolutions")
    tot = ll["stated_rule_closed_by_13nov"] + ll["stated_rule_not_filled_by_13nov"] + ll["stated_rule_open_13nov"] + ll["stated_rule_void"]
    check(tot == ent - ll["no_plan"], f"stated states add up: {tot} = {ent} - {ll['no_plan']} without a plan")
    s2n = sum(1 for line in open(SAT / B.S2_FILE, encoding="utf-8") if json.loads(line).get("lifecycle_state") == "ARMED")
    check(audit["counts"]["by_source"]["S2"] == s2n, f"S2 ARMED rows recounted: {s2n}")

    # ---- 3. cut store
    cut = "2026-11-11"
    os.environ["STALK_UNTIL"] = cut
    Pc = panel_fixed.load_panel()
    del os.environ["STALK_UNTIL"]
    check(str(Pc.dates[-1]) == cut, f"cut store ends {Pc.dates[-1]}")
    Uc = liquid_age.liquid_list(Pc)
    _, _, rows_c = B.build(Pc, liquid_age.liquid_age(Uc), Uc)
    diff_in, diff_out, n_cmp, n_out = [], [], 0, 0
    for rc in rows_c:
        rf = by_id.get(rc["id"])
        if not rf or not rc.get("uniform") or not rf.get("uniform"):
            continue
        n_cmp += 1
        for k in ("nd_pct", "ret5", "ret20", "ret20_vs_avg", "liquid_age", "liquid_on_data_date", "entry_vs_close_nd", "data_date", "first_session"):
            x, y = rc.get(k), rf.get(k)
            # unrounded floats (ret5/ret20/ret20_vs_avg): the cut store chains the same returns in a different order, so allow 1e-9
            same = abs(x - y) <= 1e-9 * max(1.0, abs(y)) if isinstance(x, float) and isinstance(y, float) else x == y
            if not same:
                diff_in.append((rc["id"], k, x, y))
        uc, uf = rc["uniform"], rf["uniform"]
        if uc.get("fill") is not None:
            n_out += 1
            if uc["fill"] != uf["fill"] or uc["fill_date"] != uf["fill_date"]:
                diff_out.append((rc["id"], "fill"))
        if uc["status"] == "CLOSED":
            if not (uf["status"] == "CLOSED" and abs(uc["result_pct"] - uf["result_pct"]) < 1e-9 and uc["exit_date"] == uf["exit_date"]):
                diff_out.append((rc["id"], "closed result"))
        if uc["status"] == "NOT_FILLED" and uf["status"] != "NOT_FILLED":
            diff_out.append((rc["id"], "not filled"))
        if any(x.startswith("price reached the entry") for x in rc["flags"]) != any(x.startswith("price reached the entry") for x in rf["flags"]):
            diff_out.append((rc["id"], "pre-session flag"))
    print("   input diffs", diff_in[:5], "outcome diffs", diff_out[:5])
    check(not diff_in, f"cut store: identical inputs on {n_cmp} calls")
    check(not diff_out, f"cut store: identical fills and closed results ({n_out} filled by the cut)")

    # ---- 5. report numbers
    md = (SAT / "design" / "TRACK_RECORD_AUDIT_2026-11-16.md").read_text(encoding="utf-8")
    import build_track_record_report as BR
    txt = BR.SRC.read_text(encoding="utf-8"); frozen = json.loads(txt)
    nums = set()
    for m in re.finditer(r"-?\d+(?:\.\d+)?", txt):
        nums.add(float(m.group()))
    body = re.sub(r"`[^`]*`", " ", md)
    body = re.sub(r"\d{4}-\d{2}-\d{2}(T[\d:+]+)?", " ", body)
    body = re.sub(r"\b\d{1,2}(-\d{1,2})? (Nov|Oct|Sept)\b|Sept-Oct|\+1R|\b[SEX]\d\b|90%", " ", body)
    missing = []
    for m in re.finditer(r"-?\d[\d,]*(?:\.\d+)?", body):
        x = float(m.group().replace(",", ""))
        if not any(abs(x - v) <= 0.0051 for v in nums):
            missing.append(m.group())
    check(not missing, f"every number in the report is in its frozen audit JSON {BR.SRC.name} (missing: {missing[:10]})")
    words = len([t for t in md.split() if any(ch.isalnum() for ch in t)])
    check(words < 1500, f"report under 1,500 words ({words})")
    first = md.splitlines()[2]
    closed = [x for x in frozen["reconciliation"] if x["file"] == "web/public/data/lane_ledgers.json"][0]["counted"]["stated_rule_closed_by_13nov"]
    check(first.startswith(f"**Only {closed} ") and "closed" in first, "line 1 of the report states how few calls have closed")
    check("git shows" in md and "own freeze stamps only" in md, "the report separates calls whose save time git shows from stamp-only calls")

    print("\nALL PASS" if not FAILS else f"\n{len(FAILS)} FAILED")
    sys.exit(1 if FAILS else 0)


if __name__ == "__main__":
    main()
