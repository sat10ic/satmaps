"""IPO tab builder (web/public/data/ipo.json + ipo_series/<SYM>.json + ipo_casebook.json).

Rules are the chartforge rules adopted on 2026-10-11 (web/audit_20261010/legacy_ipo_ep/CHARTFORGE_REVIEW.md):
  window   6 calendar months by default, 8 maximum (chartforge setupFocus.ts:3-8)
  kind     'ipo' = on the NSE IPO list (issue price known); 'unconfirmed' = first traded after that list's last date;
           'other' = direct listing / demerger / relisting / migration (first traded in the window, not on the IPO list).
           Only 'ipo' gets a base shape, buy point or EDGE verdict (chartforge listing kind: Real IPO only).
  shapes   nse-base-map.pine:878-900 (adapted: base top = highest high since listing, not the zigzag pole)
  buy pt   nse-ipo-ep-strategy.pine:203-208 (pause <= 35%, close > prior 20-day high, RVOL >= 1.4, up day, > SMA20, no circuit)
Data (read-only):
  chartforge daily prices  C:/Users/satta/Downloads/koreanguy/chartforge/data/daily/daily-<YYYY>.parquet
  chartforge IPO list      C:/Users/satta/Downloads/koreanguy/chartforge/data/daily/recent_ipos_6m.json (cross-check only)
  NSE IPO list             SatMaps/design/data/ipo_in_year_2026-09-23.csv (NSE IPO tracker: issue price, listing date)
  casebook                 SatMaps/design/data/ipo_casebook.json
  mapping / phases         web/public/data/today_slice.json, web/public/data/edge.json
"""
import csv, json, os, re, statistics as st, datetime as dt, hashlib
import os as _o, sys as _s; _s.path.insert(0, _o.path.dirname(_o.path.abspath(__file__))); import special_sessions as SS  # folder on sys.path first (nightly)
import sys
import pyarrow.parquet as pq, pyarrow as pa

HERE = os.path.dirname(os.path.abspath(__file__)); WEB = os.path.dirname(HERE); SAT = os.path.dirname(WEB)
sys.path.insert(0, HERE); from adr import adr20_detail, ADR_DEFINITION   # the one ADR20 (web/tools/adr.py); young listings use min_bars=5
from atomic_io import write_json_atomic
from footprint import (vdu_chhirag_at, PE_CH_TIGHT_ATR, PE_CH_DRY, PE_CH_CLOSE,   # Chhirag VDU (CK-055/083/085/087) constants, reused
                       PE_CH_SUPPLY_N, PE_CH_SUPPLY_VOL, PE_CH_SUPPLY_DCR)
CF = os.environ.get("CHARTFORGE", r"C:/Users/satta/Downloads/koreanguy/chartforge")
OUT = os.path.join(WEB, "public", "data"); SER = os.path.join(OUT, "ipo_series")
NSE_CSV = os.path.join(SAT, "design", "data", "ipo_in_year_2026-09-23.csv")
RULES = dict(windowMonths=6, maxMonths=8, minAge=5, pauseMaxPct=35.0, boRvol=1.4, nearPct=5.0, waitPct=15.0, minCr=1.0,
             carveDepth=35.0, minBaseDays=5, carveWait=40.0, rightTightPct=12.0, bulkAddDay=15)
SERIES_OK = {"EQ", "BE", "SM", "ST", "BZ"}
SME_SERIES = {"SM", "ST"}

def num(v):
    try: return float(str(v).replace(",", "").strip())
    except Exception: return None

def add_months(d, n):
    m = d.month - 1 + n; y = d.year + m // 12; m = m % 12 + 1
    import calendar; return dt.date(y, m, min(d.day, calendar.monthrange(y, m)[1]))

def months_between(a, b):
    n = (b.year - a.year) * 12 + b.month - a.month
    return n - (1 if b.day < a.day else 0)

def mean(a): return sum(a) / len(a) if a else None
def med(a):
    a = [x for x in a if x is not None]; return st.median(a) if a else None

def main():
    years = sorted({dt.date.today().year - 1, dt.date.today().year})
    T = pa.concat_tables([pq.read_table(os.path.join(CF, "data", "daily", f"daily-{y}.parquet"),
                          columns=["symbol", "series", "date", "open", "high", "low", "close", "prev_close", "volume", "turnover_lacs"]) for y in years])
    D = T.to_pandas(); D = D[D.series.isin(SERIES_OK)].sort_values(["symbol", "date"])
    D = D.drop_duplicates(["symbol", "date"], keep="first")
    session = D.date.max(); win_lo = add_months(session, -RULES["maxMonths"])
    # market index: cumulative median daily return of all EQ names
    E = D[D.series == "EQ"].copy(); E["r"] = E.close / E.prev_close - 1
    mk = E.groupby("date").r.median().sort_index(); idx = {}; lvl = 100.0
    for d, r in mk.items(): lvl *= 1 + (r if r == r else 0); idx[d] = lvl
    dates = sorted(idx)
    n500 = load_n500(years); rs_pct = rs_rating(E)

    nse = {r["Symbol"].strip(): r for r in csv.DictReader(open(NSE_CSV, encoding="utf-8-sig"))}
    nse_last = max(dt.datetime.strptime(r["Listed On"], "%d-%m-%Y").date() for r in nse.values())
    cf_list = {x["symbol"]: x for x in json.load(open(os.path.join(CF, "data", "daily", "recent_ipos_6m.json"), encoding="utf-8"))}
    first = D.groupby("symbol").head(1).set_index("symbol")
    # names first seen in the window; days where many names appear at once are data additions, not listings
    seen = first[first.date >= win_lo]
    per_day = seen.groupby("date").size()
    bulk = {d for d, n in per_day.items() if n >= RULES["bulkAddDay"]}
    junk = re.compile(r"(ETF|BEES|IETF|-RE\d*$|NIFTY|SENSEX|GOLD|SILVER|LIQUID)", re.I)

    rows = {r["s"]: r for r in json.load(open(os.path.join(OUT, "today_slice.json"), encoding="utf-8"))["rows"]}
    edge = json.load(open(os.path.join(OUT, "edge.json"), encoding="utf-8")); ph_ind = (edge.get("phase") or {}).get("industries", {})

    os.makedirs(SER, exist_ok=True)
    for f in os.listdir(SER): os.remove(os.path.join(SER, f))
    items, dropped = [], {"dataAdd": 0, "fund": 0, "nseNoPrices": [k for k in nse if k not in first.index]}
    G = {s: g for s, g in D[D.symbol.isin(seen.index)].groupby("symbol")}
    for sym, f in seen.iterrows():
        if sym in nse: kind = "ipo"
        elif junk.search(sym): dropped["fund"] += 1; continue
        elif f.date in bulk: dropped["dataAdd"] += 1; continue
        elif f.date > nse_last and f.series in ("EQ", "SM", "ST"): kind = "unconfirmed"
        else: kind = "other"
        g = G[sym]; listed = g.date.iloc[0]
        b = dict(d=[x.isoformat() for x in g.date], o=g.open.tolist(), h=g.high.tolist(), l=g.low.tolist(), c=g.close.tolist(),
                 v=g.volume.tolist(), t=(g.turnover_lacs / 100).tolist(), ser=g.series.tolist())
        n = len(b["c"])
        ns = nse.get(sym); issue = num(ns["Issue Price"]) if ns else None
        sme = (b["ser"][0] in SME_SERIES) or any(s in SME_SERIES for s in b["ser"][-5:])
        it = dict(s=sym, kind=kind, sme=sme, listed=listed.isoformat(), company=(ns or {}).get("Company Name"),
                  issue=issue, cf=(cf_list.get(sym) or {}).get("stage"))
        hist = []
        for k in range(max(0, n - 20), n):  # evaluate the last 20 sessions for KPI sparklines
            hist.append(evaluate(b, k, it, listed, idx))
        it.update(hist[-1]); it["hist"] = [[h["d"], h["v"], h["aIssue"], h["aLdh"], h["inBase"]] for h in hist]
        it["lockIns"] = lock_ins(it["listed"], session.isoformat(), sme)
        # what changed over the last 5 sessions (week): verdict then, breakouts in the week, base broken
        wk_from = dates[-5].isoformat() if hasattr(dates[-5], "isoformat") else str(dates[-5])[:10]
        old = [h for h in hist if str(h["d"])[:10] < wk_from]; wk = old[-1] if old else None
        it["vWk"] = wk["v"] if wk else None
        it["newWk"] = it["listed"] >= wk_from
        it["boWk"] = [[str(h["d"])[:10], h["rvol"], h["pivot"]] for h in hist if str(h["d"])[:10] >= wk_from and h["bo"]]
        last = str(hist[-1]["d"])[:10]
        it["lastTrade"] = last; it["stale"] = last < wk_from
        if it["stale"] and kind == "ipo":
            it["v"], it["why"] = "NO EDGE", f"No trade since {last}: suspended or very thin. Not tradeable."
            it["checks"][4] = ["Tradeable", False, f"no trade since {last}"]
        it["brokeWk"] = bool(wk and wk["inBase"] and not hist[-1]["inBase"] and hist[-1]["close"] < wk["baseLow"])
        it["brokeWhy"] = (f"closed under its base low ₹{wk['baseLow']:,.2f}" if it["brokeWk"] else None)
        r = rows.get(sym) or {}
        it["sector"], it["ind"], it["sub"] = r.get("sector"), r.get("ind"), r.get("sub")
        it["phase"] = (ph_ind.get(r.get("ind") or "") or {}).get("ph")
        it["months"] = months_between(listed, session)
        rsx = rs_block(b, n500, rs_pct.get(sym)); it.update(rsx["item"])
        it["tt"] = trend_template(b, it.get("rsPct"))
        cpa = constructive(b["o"], b["h"], b["l"], b["c"], b["v"]); it["cpBase"] = None
        if it.get("since") is not None and it.get("age", 0) >= 5:
            seg = cpa[n - 1 - it["since"]:] if it["since"] else []
            it["cpBase"] = [seg.count(1), seg.count(-1), len(seg)]
        it["cp10"] = round(100 * cpa[-10:].count(1) / max(1, len(cpa[-10:]))); it["cp20"] = round(100 * cpa[-20:].count(1) / max(1, len(cpa[-20:])))
        it["mkt"] = round((idx[session] / idx[listed] - 1) * 100, 2) if listed in idx else None
        it["vsMkt"] = round(it["retL"] - it["mkt"], 2) if it.get("retL") is not None and it["mkt"] is not None else None
        ma = lambda L, k: [round(mean(L[max(0, i - k + 1): i + 1]), 3) if i >= k - 1 else None for i in range(len(L))]
        write_json_atomic(os.path.join(SER, f"{sym}.json"),
                          dict(d=b["d"], o=b["o"], h=b["h"], l=b["l"], c=b["c"], v=b["v"], ma21=ma(b["c"], 21), ma50=ma(b["c"], 50), rs=rsx["line"], rsnh=rsx["nh"], cp=cpa),
                          separators=(",", ":"))
        items.append(it)

    # cohort by listing month (real IPOs only)
    months = {}
    for it in items:
        if it["kind"] != "ipo" or it.get("retL") is None: continue
        months.setdefault(it["listed"][:7], []).append(it)
    cohort = [dict(m=m, n=len(L), ret=round(med([x["retL"] for x in L]), 2), mkt=round(med([x["mkt"] for x in L]), 2),
                   up=sum(1 for x in L if x["retL"] > 0)) for m, L in sorted(months.items())]
    count = lambda key, L: {k: sum(1 for x in L if x.get(key) == k) for k in sorted({x.get(key) for x in L}, key=str)}
    ipo = [x for x in items if x["kind"] == "ipo"]
    out = dict(session=session.isoformat(), adrDefinition=ADR_DEFINITION + " (young listings: min_bars=5)", rules=RULES, classRules=CLASS_RULES, nseListAsOf=nse_last.isoformat(), windowFrom=win_lo.isoformat(),
               sources=dict(prices=f"{CF}/data/daily/daily-<YYYY>.parquet", ipoList=os.path.relpath(NSE_CSV, SAT).replace("\\", "/"),
                            cfList=f"{CF}/data/daily/recent_ipos_6m.json", casebook="design/data/ipo_casebook.json"),
               counts=dict(listings=len(items), kinds=count("kind", items), sme=sum(1 for x in items if x["sme"]),
                           ipoSme=sum(1 for x in ipo if x["sme"]), shapes=count("shape", ipo), baseClass=count("baseClass", ipo),
                           breakPermit=count("breakPermit", ipo), verdicts=count("v", items), legacyVerdicts=count("legacyV", items),
                           dropped={k: (len(v) if isinstance(v, list) else v) for k, v in dropped.items()}, nseNoPrices=dropped["nseNoPrices"]),
               cohort=cohort, items=items, rsBench="NIFTY500 (chartforge index-<YYYY>.parquet)", history=ipo_history())
    write_json_atomic(os.path.join(OUT, "ipo.json"), out, separators=(",", ":"))
    cb = json.load(open(os.path.join(SAT, "design", "data", "ipo_casebook.json"), encoding="utf-8"))
    write_json_atomic(os.path.join(OUT, "ipo_casebook.json"),
                      dict(categories=cb["caseCategories"], cases=[dict(uid=c["uid"], title=c["title"], facts=c["facts"], groups=[g["group"] for g in c.get("groups", [])]) for c in cb["cases"]]),
                      separators=(",", ":"))
    print(json.dumps(out["counts"], indent=1)); print("session", out["session"], "cohort months", len(cohort))

def constructive(o, h, l, c, v):
    """Constructive (+1) / non-constructive (-1) / neutral (0) price action per day (Sattam's rule, 2026-10-11).
    Up day = close above the prior close. Top/bottom half = close location in the day's range. Average volume = prior 50-day average.
    +1: up day closing in the top 50% (any volume), or down day on below-average volume.
    -1: up day closing under 50% on average/above-average volume, or down day closing under 50% on above-average volume."""
    out = [0] * len(c)
    for i in range(1, len(c)):
        va = v[max(0, i - 50):i]; avg = sum(va) / len(va) if va else None
        rg = h[i] - l[i]; loc = (c[i] - l[i]) / rg if rg > 0 else 0.5
        up, dn = c[i] > c[i - 1], c[i] < c[i - 1]
        if avg is None: continue
        if (up and loc >= 0.5) or (dn and v[i] < avg): out[i] = 1
        elif (up and loc < 0.5 and v[i] >= avg) or (dn and loc < 0.5 and v[i] > avg): out[i] = -1
    return out

def load_n500(years):
    T = pa.concat_tables([pq.read_table(os.path.join(CF, "data", "daily", f"index-{y}.parquet"), columns=["symbol", "date", "close"]) for y in years
                          if os.path.exists(os.path.join(CF, "data", "daily", f"index-{y}.parquet"))]).to_pandas()
    T = T[T.symbol == "NIFTY500"].drop_duplicates("date").sort_values("date")
    return {d.isoformat() if hasattr(d, "isoformat") else str(d)[:10]: c for d, c in zip(T.date, T.close)}

def rs_rating(E):
    """RS rating 1-99: percentile of the 63-session return among all EQ names on the last session (IPOs younger than 63 sessions use their
    return since listing day close, compared with the same 63-session universe; flagged 'short')."""
    last = E.date.max(); g = E.groupby("symbol").close
    r63 = (g.last() / g.nth(-64).reset_index(drop=False).set_index("symbol").close - 1).dropna() if False else None
    out = {}; L = []
    for sym, x in E[["symbol", "close"]].groupby("symbol").close:
        a = x.to_numpy();
        if len(a) >= 2: L.append((sym, a[-1] / a[max(0, len(a) - 64)] - 1, len(a) >= 64))
    full = sorted(r for _, r, ok in L if ok); import bisect
    for sym, r, ok in L: out[sym] = (round(100 * bisect.bisect_left(full, r) / max(1, len(full))), ok)
    return out

def rs_block(b, n500, rsr):
    """RS line = close / Nifty 500 (scaled to 100 on the listing day). RS new high before price: the RS line made a new high (since listing)
    in the last 10 sessions while the close did not (F5: thesetupfactory / Deepvue)."""
    d, c = b["d"], b["c"]; L = []; base = None
    for di, ci in zip(d, c):
        ix = n500.get(di)
        if ix is None or not ci: L.append(None); continue
        r = ci / ix
        if base is None: base = r
        L.append(round(r / base * 100, 2))
    nh = []
    hiR = hiC = -1
    for i, (r, ci) in enumerate(zip(L, c)):
        newR = r is not None and r > hiR and i >= 5; newC = ci > hiC and i >= 5
        if r is not None and r > hiR: hiR = r
        if ci > hiC: hiC = ci
        if newR: nh.append(i)
        b.setdefault("_newC", []).append(newC)
    n = len(c); recent = [i for i in nh if i >= n - 10]
    price_nh10 = any(b["_newC"][max(0, n - 10):])
    before = bool(recent and not price_nh10 and n >= 20)
    gap = round((max(c) / c[-1] - 1) * 100, 1) if c[-1] else None
    rp = (rsr or (None, False))
    return dict(line=L, nh=[i for i in nh if i >= n - 60],
                item=dict(rsNh=bool(recent), rsNhBefore=before, rsNhDay=(d[recent[-1]] if recent else None), pxFromHigh=gap,
                          rsPct=rp[0], rsShort=not rp[1], rsChg20=(round(L[-1] - L[-21], 1) if n > 21 and L[-1] and L[-21] else None)))

def trend_template(b, rs):
    """Minervini trend template, 8 checks. A check needs enough history; None = not checkable yet (young IPO)."""
    c = b["c"]; n = len(c); h, l = b["h"], b["l"]
    sma = lambda k, end=n: (sum(c[end - k:end]) / k) if end >= k else None
    p = c[-1]; s50, s150, s200 = sma(50), sma(150), sma(200); s200m = sma(200, n - 21) if n >= 221 else None
    hi52, lo52 = max(h[-250:]), min(l[-250:])
    T = [["Price above 150 & 200-day", (p > s150 and p > s200) if s150 and s200 else None],
         ["150-day above 200-day", (s150 > s200) if s150 and s200 else None],
         ["200-day rising for a month", (s200 > s200m) if s200 and s200m else None],
         ["50-day above 150 & 200-day", (s50 > s150 and s50 > s200) if s50 and s150 and s200 else None],
         ["Price above 50-day", (p > s50) if s50 else None],
         ["30%+ above the low", p >= lo52 * 1.30],
         ["Within 25% of the high", p >= hi52 * 0.75],
         ["RS rating 70+", (rs >= 70) if rs is not None else None]]
    return dict(checks=T, pass_=sum(1 for _, x in T if x), can=sum(1 for _, x in T if x is not None))

def ipo_history():
    """Own-history IPO base breakout stats. Listings = symbols whose first EQ/SM/ST bar falls 2019-01..(session-60), minus fund/ETF names and
    bulk data-addition days. NSE identity is only known for 2026 IPOs, so older rows can include demergers/relistings (stated in the UI).
    Breakout = the chartforge buy point (evaluate().bo) within the first 8 months; first per 10 sessions. Hold = close above the buy point 20 sessions later."""
    yrs = range(2018, dt.date.today().year + 1)
    T = pa.concat_tables([pq.read_table(os.path.join(CF, "data", "daily", f"daily-{y}.parquet"),
                          columns=["symbol", "series", "date", "open", "high", "low", "close", "volume", "turnover_lacs"]) for y in yrs]).to_pandas()
    T = T[T.series.isin(SERIES_OK)].drop_duplicates(["symbol", "date"]).sort_values(["symbol", "date"])
    first = T.groupby("symbol").head(1).set_index("symbol"); lo = dt.date(2019, 1, 1)
    fs = first[(first.date >= lo) & first.series.isin(["EQ", "SM", "ST"])]
    bulk = {d for d, n in fs.groupby("date").size().items() if n >= RULES["bulkAddDay"]}
    junk = re.compile(r"(ETF|BEES|IETF|-RE\d*$|NIFTY|SENSEX|GOLD|SILVER|LIQUID)", re.I)
    syms = [s for s, f in fs.iterrows() if f.date not in bulk and not junk.search(s)]
    ev = []
    for sym, g in T[T.symbol.isin(syms)].groupby("symbol"):
        b = dict(d=[x.isoformat() for x in g.date], o=g.open.tolist(), h=g.high.tolist(), l=g.low.tolist(), c=g.close.tolist(),
                 v=g.volume.tolist(), t=(g.turnover_lacs / 100).tolist())
        n = len(b["c"]); it = dict(kind="ipo", issue=None); last = -99
        sme = g.series.iloc[0] in SME_SERIES
        for k in range(RULES["minAge"], min(n, 170)):
            e = evaluate(b, k, it, None, None)
            if not e["bo"] or k - last < 10: continue
            last = k
            if not e["liq"]: continue
            f = {x: (round((b["c"][k + x] / b["c"][k] - 1) * 100, 2) if k + x < n else None) for x in (5, 20, 60)}
            ev.append(dict(s=sym, d=b["d"][k], age=k, depth=e["depth"], shape=e["shape"], sme=sme, f=f,
                           hold=(b["c"][k + 20] > e["pivot"]) if k + 20 < n else None, stop=(min(b["c"][k + 1:k + 21]) < b["l"][k]) if k + 20 < n else None))
    def agg(L):
        o = dict(n=len(L))
        for x in (5, 20, 60):
            X = sorted(e["f"][x] for e in L if e["f"][x] is not None); o[f"n{x}"] = len(X)
            o[f"med{x}"] = round(st.median(X), 1) if X else None; o[f"win{x}"] = round(100 * sum(1 for v in X if v > 0) / len(X)) if X else None
        H = [e["hold"] for e in L if e["hold"] is not None]; o["hold"] = round(100 * sum(H) / len(H)) if H else None; o["nHold"] = len(H)
        S = [e["stop"] for e in L if e["stop"] is not None]; o["lostDayLow"] = round(100 * sum(S) / len(S)) if S else None
        return o
    dep = lambda e: "under 15% deep" if (e["depth"] or 0) < 15 else "15-25% deep" if e["depth"] < 25 else "25-35% deep"
    age = lambda e: "first month" if e["age"] < 22 else "months 2-3" if e["age"] < 66 else "months 4-8"
    rows = [dict(dim="All IPO base breakouts", b="all", **agg(ev))]
    for name, fn, order in (("Base depth", dep, ["under 15% deep", "15-25% deep", "25-35% deep"]), ("Age at breakout", age, ["first month", "months 2-3", "months 4-8"]),
                            ("Segment", lambda e: "SME" if e["sme"] else "Mainboard", ["Mainboard", "SME"])):
        for k in order:
            L = [e for e in ev if fn(e) == k]
            if L: rows.append(dict(dim=name, b=k, **agg(L)))
    years = sorted({e["d"][:4] for e in ev})
    return dict(rows=rows, listings=len(syms), fromYear=years[0] if years else None, events=len(ev),
                note="Listings since 2019 found in the price data (not only confirmed IPOs). ₹1 Cr/day gate. Returns from the breakout-day close.")

# ---- Chhirag IPO base taxonomy. Sources: design/research/teachers/chhirag_rules.md (CK-243..CK-284, manual) and
# design/research/POLYMORPHIC_ENGINE_ARCHITECTURE_SOURCE_2026-11-01.md section 2 Tier 4 and section 8.5 Sprint 4 (doc).
# Entries marked PROVISIONAL are doc numbers or placeholders: the manual gives a range, a shape, or nothing.
CLASS_RULES = dict(
    shallowMaxDepth=20.0,        # CK-249 shallow about 15-20 (manual). Upper edge used.
    deepMaxDepth=35.0,           # CK-249 deep about 30-35; CK-255 bottom carving above about 35 (manual). The 20-30 gap is DEEP: doc band 20-35 PROVISIONAL.
    shallowNarrowMaxD=15,        # CK-251 about 3 weeks or less: 15 sessions PROVISIONAL
    deepNarrowMaxD=25,           # CK-253 about 2-5 weeks: 25 sessions (5 weeks) PROVISIONAL
    minBaseD=5,                  # PROVISIONAL (same as RULES minBaseDays)
    jCurveAge=(3, 7),            # CK-247 about 3-7 sessions after listing (guidance, not a window)
    flagTopMax=6, flagLen=(5, 7),  # CK-248 and manual: initial high in the first 5-7 sessions, 5-7 session flag
    rightTightPct=12.0,          # PROVISIONAL: legacy RULES rightTightPct; J-curve range contraction over the last 7 sessions
    initialHighSessions=5,       # PROVISIONAL: listing period = first 5 sessions (doc gives no period)
    initialHighRvol=1.4,         # PROVISIONAL: legacy boRvol (volume on the initial-high break)
    fastTrimR=2.0,               # PROVISIONAL placeholder: doc Row 66 says trim at good R-multiples and gives no number
    anchorLockDays=(30, 90),     # ASSUMPTION from memory of the SEBI anchor lock-in rule. Not in repo or teacher docs; not verified (no network).
    lockAheadD=7, lockPastD=2,   # PROVISIONAL stand-aside window in calendar days around an expiry
)
CLASS_LABEL = {"J_CURVE": "J-curve", "IPO_FLAG": "IPO flag", "SHALLOW_NARROW": "Shallow narrow", "SHALLOW_WIDE": "Shallow wide",
               "DEEP_NARROW": "Deep narrow", "DEEP_WIDE": "Deep wide", "BOTTOM_CARVING": "long repair base"}
CLASS_FAMILY = {"J_CURVE": "J-Curve", "IPO_FLAG": "IPO Flag", "SHALLOW_NARROW": "Shallow Base", "SHALLOW_WIDE": "Shallow Base",
                "DEEP_NARROW": "Deep Base", "DEEP_WIDE": "Deep Base", "BOTTOM_CARVING": "Bottom Carving"}
CLASS_RULE_IDS = {"J_CURVE": ["CK-245", "CK-247", "CK-273"], "IPO_FLAG": ["CK-245", "CK-246", "CK-248", "CK-273"],
                  "SHALLOW_NARROW": ["CK-249", "CK-250", "CK-251"], "SHALLOW_WIDE": ["CK-249", "CK-250", "CK-252"],
                  "DEEP_NARROW": ["CK-249", "CK-250", "CK-253", "CK-256", "CK-257"], "DEEP_WIDE": ["CK-249", "CK-250", "CK-254", "CK-257"],
                  "BOTTOM_CARVING": ["CK-255", "CK-273"]}

class _VduBars:
    """Session view that footprint.vdu_chhirag_at reads (n, v, ok, present, dcr, adj().f/h/l/c). Raw prices: the IPO bars are not split-adjusted here."""
    class _Adj:
        __slots__ = ("h", "l", "c", "f")
    def __init__(self, o, h, l, c, v, dates=None):
        self.dates = dates
        self.h, self.l, self.c, self.v, self.n = h, l, c, v, len(c)
        A = self._Adj(); A.h, A.l, A.c, A.f = h, l, c, [1.0] * self.n; self._a = A
    def _special(self):
        import special_sessions as SS
        return SS.special_flags(self.dates) if self.dates else [False] * self.n
    def present(self, j):
        return 0 <= j < self.n and self.h[j] is not None and self.l[j] is not None and self.c[j] > 0 and self.l[j] > 0 and self.h[j] >= self.l[j]
    def ok(self, j):
        return self.present(j)
    def adj(self):
        return self._a
    def dcr(self, j):
        if not self.present(j): return None
        rg = self.h[j] - self.l[j]
        return (self.c[j] - self.l[j]) / rg if rg > 0 else None

def _recent_dry_up(o, h, l, c, v, k, lookback=15, base_min=10, sp=None):
    """Chhirag VDU (footprint.vdu_chhirag_at definition: 5 tight sessions, volume dried up against the stock's own median, closes in the upper
    half, no heavy poor-close bar in the last 10) applied to the most recent part of the base: a 5-session window ending within the last
    `lookback` sessions. Median and ATR use the bars before the window (up to 50, at least base_min). PROVISIONAL: the manual gives no window
    length; the footprint definition uses 50 sessions."""
    sp = sp if sp is not None else [False] * len(v)
    def tr(j): return max(h[j] - l[j], abs(h[j] - c[j - 1]), abs(l[j] - c[j - 1]))
    def dcr(j):
        rg = h[j] - l[j]; return (c[j] - l[j]) / rg if rg > 0 else None
    for end in range(k, max(-1, k - lookback), -1):
        ws = end - 4
        if ws < max(base_min, 1): continue
        base_v = SS.tail_list(v, sp, ws, 50)
        if len(base_v) < base_min: continue
        med = st.median(base_v)
        if med <= 0: continue
        win = range(ws, end + 1)
        atr = mean([tr(j) for j in range(max(1, end - 49), end + 1)])
        dc = [dcr(j) for j in win]
        if not atr or any(x is None for x in dc): continue
        tight = mean([tr(j) for j in win]) / atr <= PE_CH_TIGHT_ATR
        dry = mean([v[j] for j in win if not sp[j]] or [float('nan')]) / med <= PE_CH_DRY
        close5 = mean(dc) >= PE_CH_CLOSE
        supply = sum(1 for j in range(max(0, end - PE_CH_SUPPLY_N + 1), end + 1)
                     if not sp[j] and v[j] >= PE_CH_SUPPLY_VOL * med and dcr(j) is not None and dcr(j) <= PE_CH_SUPPLY_DCR)
        if tight and dry and close5 and supply == 0:
            return dict(fired=True, endIdx=end, sessionsAgo=k - end, baselineBars=len(base_v))
    return dict(fired=False, endIdx=None, sessionsAgo=None, baselineBars=None)

def classify_ipo_base(bars, adr=None, rules=CLASS_RULES):
    """Chhirag IPO base class as of the last bar. bars = dict of lists o,h,l,c,v, oldest first, index 0 = listing day.
    Depth = (highest high since listing - lowest low after it) / highest high. Duration = sessions since that high (the base clock, CK-277).
    adr = optional ADR % (edge_v1) for the J-curve tightness band. baseClass None = no class yet (note says why)."""
    R = rules; o, h, l, c, v = bars["o"], bars["h"], bars["l"], bars["c"], bars["v"]
    sp_ipo = SS.special_flags(bars['d']) if bars.get('d') else [False] * len(v)
    n = len(c); k = n - 1
    out = dict(baseClass=None, family=None, depthPct=None, durationD=None, depthToDuration=None, cheatPocket=None, classPivot=None,
               baseLow=None, topIdx=None, ageD=k, rFromPivot=None, fastTrimZone=None, timeCompression=None, initialHigh=None, ruleIds=[], note="",
               cheatPocket50=None, cheatWindow=None)
    if n == 0 or not c[k]:
        out["note"] = "no bars"; return out
    # base high = highest high BEFORE today, so a breakout bar that makes a new high does not erase its own base (the pivot is the prior high)
    top_i = max(range(k), key=lambda i: h[i]) if k >= 1 else 0; top = h[top_i]; since = k - top_i
    low_i = min(range(top_i, n), key=lambda i: l[i]); low = l[low_i]
    depth = round((top - low) / top * 100, 2) if top else None
    out.update(topIdx=top_i, durationD=since, depthPct=depth, classPivot=round(top, 2), baseLow=round(low, 2),
               depthToDuration=round(depth / since, 3) if (depth is not None and since > 0) else None)
    # time-compression raw features (CK-256): sessions from the low to the first close back at 95% of the high; no score
    back = next((i for i in range(low_i + 1, n) if c[i] >= 0.95 * top), None)
    out["timeCompression"] = dict(sessionsLowToRecover=(back - low_i) if back is not None else None, sessionsSinceLow=k - low_i,
                                  note="raw features only (CK-256); no score")
    # right-side tightness over the last 7 sessions (J-curve, CK-247): range within the band and close in the upper 55% of it
    lo7 = max(0, k - 6); rh7, rl7 = max(h[lo7:k + 1]), min(l[lo7:k + 1])
    band = max(R["rightTightPct"], adr * 2.2) if adr is not None else R["rightTightPct"]
    right_tight = rh7 > rl7 and (rh7 - rl7) / c[k] * 100 <= band and c[k] >= rl7 + (rh7 - rl7) * 0.55
    # timing classes first (manual: J-Curve and Flag are early-listing patterns); they need depth inside the deep band
    timing = None
    if depth is not None and depth <= R["deepMaxDepth"]:
        if top_i <= R["flagTopMax"] and R["flagLen"][0] <= since <= R["flagLen"][1]:
            timing = "IPO_FLAG"
        elif R["jCurveAge"][0] <= k <= R["jCurveAge"][1] and right_tight:
            timing = "J_CURVE"
    if timing:
        cls = timing
    elif since < R["minBaseD"]:
        cls = None; out["note"] = f"base too young: {since} sessions since the high (minimum {R['minBaseD']})"
    elif depth > R["deepMaxDepth"]:
        cls = "BOTTOM_CARVING"
    elif depth <= R["shallowMaxDepth"]:
        cls = "SHALLOW_NARROW" if since <= R["shallowNarrowMaxD"] else "SHALLOW_WIDE"
    else:
        cls = "DEEP_NARROW" if since <= R["deepNarrowMaxD"] else "DEEP_WIDE"
    # right-side dry-up / cheat pocket: Chhirag VDU on the most recent part of the base (window ends within the last 15 sessions, PROVISIONAL)
    rd = _recent_dry_up(o, h, l, c, v, k, sp=sp_ipo)
    out["cheatPocket"] = rd["fired"]; out["cheatWindow"] = rd
    # the strict 50-session version (pe_vdu_chhirag as written, needs 51 bars): kept for comparison only
    vdu = vdu_chhirag_at(_VduBars(o, h, l, c, v, dates=bars.get('d')), k)
    out["cheatPocket50"] = None if vdu is None else bool(vdu["fired"])
    # R from the last prior high (pivot, bars before today) to the lowest low since then: today's high can be the new top, so the pivot is taken before it
    pt_i = max(range(k), key=lambda i: h[i]) if k >= 1 else None
    rm = None
    if pt_i is not None:
        pt = h[pt_i]; lw = min(l[pt_i:k + 1])
        rm = (c[k] - pt) / (pt - lw) if pt > lw else None
    out["rFromPivot"] = round(rm, 2) if rm is not None else None
    out["fastTrimZone"] = bool(rm is not None and rm >= R["fastTrimR"])
    # initial-high breakout (doc Row 63, PROVISIONAL period and volume): close above the listing-period high on volume
    S = R["initialHighSessions"]; ih = dict(level=None, sessions=S, firstBreakIdx=None, breakToday=False, rvolAtBreak=None,
                                            rule="doc (Pryzby) Row 63; period and volume PROVISIONAL")
    if n > S:
        lvl = max(h[:S]); ih["level"] = round(lvl, 2)
        for i in range(S, n):
            va = SS.tail_list(v, sp_ipo, i, 50); m = mean(va) if len(va) >= 5 else None
            rv = v[i] / m if m else None
            if c[i] > lvl and rv is not None and rv >= R["initialHighRvol"]:
                ih.update(firstBreakIdx=i, rvolAtBreak=round(rv, 2)); break
        ih["breakToday"] = ih["firstBreakIdx"] == k
    out["initialHigh"] = ih
    out["baseClass"] = cls
    if cls:
        out["family"] = CLASS_FAMILY[cls]; out["ruleIds"] = list(CLASS_RULE_IDS[cls])
    return out

def breakout_permitted(base_class, cheat_pocket, since=None, rules=CLASS_RULES):
    """Class-dependent breakout gate (replaces the static depth bins). Returns (permitted, reason).
    since = sessions since the base high. Bottom carving is labelled 'long repair base' and follows the manual's own conditions."""
    if base_class in ("J_CURVE", "IPO_FLAG", "SHALLOW_NARROW", "SHALLOW_WIDE"):
        return True, "class allows a breakout entry"
    if base_class in ("DEEP_NARROW", "DEEP_WIDE"):
        if cheat_pocket:
            tail = "; DEEP_NARROW also needs the time-compression check (raw features only)" if base_class == "DEEP_NARROW" else ""
            return True, "deep base with a right-side VDU pocket (cheat)" + tail
        return False, "no right-side VDU pocket (cheat) in the last 15 sessions yet"
    if base_class == "BOTTOM_CARVING":
        # CK-255: prolonged correction, long accumulation or recovery; structural, not a veto. Breakout only after a prolonged base
        # (more sessions than the deep-narrow window) with a recent right-side dry-up. PROVISIONAL conditions.
        if since is not None and since > rules["deepNarrowMaxD"] and cheat_pocket:
            return True, "long repair base: prolonged (over 25 sessions) with a recent right-side VDU pocket (CK-255, PROVISIONAL)"
        if since is not None and since <= rules["deepNarrowMaxD"]:
            return False, "long repair base not yet prolonged (sessions since high at or under 25)"
        return False, "long repair base: no recent right-side VDU pocket yet"
    return False, "no base class yet"

def lock_ins(listed_iso, session_iso, is_sme):
    """Anchor lock-in expiries from the listing date (30 and 90 calendar days). Mainboard only (SME issues have no anchor book).
    ASSUMPTION: anchor allocation and lock-in rule are not in the data; the rows are the rule's dates, not confirmed anchor holdings."""
    if is_sme or not listed_iso or not session_iso: return None
    L, S = dt.date.fromisoformat(listed_iso), dt.date.fromisoformat(session_iso)
    rows = []
    for d in CLASS_RULES["anchorLockDays"]:
        e = L + dt.timedelta(days=d); to = (e - S).days
        rows.append(dict(days=d, expires=e.isoformat(), daysToExpiry=to, standAside=(0 <= to <= CLASS_RULES["lockAheadD"]) or (-CLASS_RULES["lockPastD"] <= to < 0)))
    return dict(rows=rows, standAside=any(r["standAside"] for r in rows),
                basis="ASSUMPTION: 30/90-day anchor lock-in from listing date; anchor allocation not in data; not verified this session")

def _legacy_verdict(kind, age, liq, close, ldl, issue, turn, shape, depth, bo, dist, rvol, pause, hi20, fast, in_base, sma20, R):
    """The pre-2026-11-01 cascade (static depth bins in shape, no class gate). Kept per item as legacyV / legacyWhy for comparison."""
    if kind != "ipo":
        return ["—", "Not a real IPO (direct listing, demerger, relisting or not on the NSE IPO list yet). No IPO base is read."]
    if age < R["minAge"]:
        return ["WATCH", f"Listing week (day {age + 1}). Price is still being discovered; no base yet."]
    if not liq:
        return ["NO EDGE", f"Too thin to trade: about ₹{(turn or 0):.1f} Cr a day (need ₹{R['minCr']:.0f} Cr)."]
    if close < ldl or (issue and close < issue):
        return ["NO EDGE", "Below the listing-day low or the issue price. Buyers from the listing are losing money."]
    if shape == "Bottom carving":
        return ["WATCH", f"Bottom carving: {depth:.0f}% below its high. " + ("Wait for a developed bottom." if depth >= R["carveWait"] else "Too deep to buy yet.")]
    if bo and dist is not None and -dist <= R["nearPct"]:
        return ["EDGE", f"Breaking out today above ₹{hi20:,.2f} on {rvol:.1f}x volume after a {pause:.0f}% pause."]
    if fast:
        return ["WAIT", "Deep base came back to its high in under two weeks: too fast. Let it build a proper base."]
    if in_base and dist is not None and 0 <= dist <= R["nearPct"] and sma20 and close >= sma20:
        return ["EDGE", f"{dist:.1f}% under the buy point ₹{hi20:,.2f}. Base: {shape.lower()}, {depth:.0f}% deep."]
    if in_base and dist is not None and dist < 0:
        return ["WAIT", f"Above the buy point already ({-dist:.1f}%). Wait for a new pause."]
    if in_base and dist is not None and dist <= R["waitPct"]:
        return ["WAIT", f"In a base, {dist:.1f}% under the buy point ₹{hi20:,.2f}. Wait until it is within 5%."]
    return ["WATCH", f"No usable base yet ({shape.lower() if shape else 'no shape'}{f', pause {pause:.0f}%' if pause is not None else ''})."]

def evaluate(b, k, it, listed, idx):
    """Evaluate one IPO as of bar k (0-based since listing)."""
    R = RULES; c, o, h, l, v, t = b["c"], b["o"], b["h"], b["l"], b["v"], b["t"]
    age = k  # sessions since the listing day
    close = c[k]; ldh, ldl = h[0], l[0]
    issue = it["issue"]
    retI = round((close / issue - 1) * 100, 2) if issue else None
    retL = round((close / c[0] - 1) * 100, 2)
    turn = med(t[max(0, k - 19): k + 1]); liq = turn is not None and turn >= R["minCr"]
    _ad = adr20_detail(h[max(0, k - 29): k + 1], l[max(0, k - 29): k + 1], c[max(0, k - 29): k + 1], o[max(0, k - 29): k + 1], min_bars=5)
    adr = _ad.value   # None = ADR unknown (under 5 prior bars, or an un-rescalable split): rules that need it stay off
    top_i = max(range(0, k + 1), key=lambda i: h[i]); top = h[top_i]; since = k - top_i
    low_since = min(l[top_i: k + 1]); depth = round((top - low_since) / top * 100, 2) if top else None
    # buy point: prior 20-day high (fewer bars while young), pause = (20d high - 10d low) / 20d high
    p0 = max(0, k - 20); hi20 = max(h[p0:k]) if k >= 1 else None; lo10 = min(l[max(0, k - 9): k + 1])
    pause = round((hi20 - lo10) / hi20 * 100, 2) if hi20 else None
    sma20 = mean(c[max(0, k - 19): k + 1]) if k >= 9 else None
    va = SS.tail_list(v, SS.special_flags(b['d']), k, 50); rvol = round(v[k] / mean(va), 2) if len(va) >= 5 and mean(va) else None
    rng = h[k] - l[k]; cl = (c[k] - l[k]) / rng if rng > 0 else 0.5; chg = (c[k] / c[k - 1] - 1) * 100 if k >= 1 else 0
    circuit = c[k] > 0 and rng / c[k] * 100 <= 0.8 and cl >= 0.85 and any(abs(abs(chg) - x) <= 0.4 for x in (2, 5, 10, 20))
    dist = round((hi20 - close) / hi20 * 100, 2) if hi20 else None  # + = below the buy point
    bo = bool(hi20 and age >= R["minAge"] and pause is not None and pause <= R["pauseMaxPct"] and close > hi20 and rvol is not None
              and rvol >= R["boRvol"] and close > o[k] and sma20 is not None and close > sma20 and not circuit)
    # base shape (nse-base-map.pine:878-900; top = highest high since listing)
    shape, fast = None, False
    if it["kind"] == "ipo":
        r7 = c[max(0, k - 6): k + 1]; rh, rl = max(h[max(0, k - 6): k + 1]), min(l[max(0, k - 6): k + 1])
        right_tight = adr is not None and close > 0 and (rh - rl) / close * 100 <= max(R["rightTightPct"], adr * 2.2) and close >= rl + (rh - rl) * 0.55
        if age < R["minAge"]: shape = "Listing week"
        elif top_i <= 6 and top_i >= 2 and 5 <= since <= 7: shape = "IPO flag"
        elif 3 <= age <= 7 and right_tight: shape = "J-curve"
        elif depth is not None and depth > R["carveDepth"]: shape = "Bottom carving"
        elif depth is not None and 10 <= depth <= 20 and since <= 15: shape = "Shallow base"
        elif depth is not None and depth < 20 and 63 <= since <= 126: shape = "Shallow wide base"
        elif depth is not None and 30 <= depth <= 35 and 10 <= since <= 25: shape = "Deep base"
        elif depth is not None and 30 <= depth <= 35 and since >= 126: shape = "Deep wide base"
        elif top_i <= 25: shape = "IPO base"
        else: shape = "Late base"
        fast = bool(depth is not None and depth >= 30 and since < 10 and close >= top * 0.96)
    in_base = shape not in (None, "Listing week", "Bottom carving") and since >= R["minBaseDays"] and pause is not None and pause <= R["pauseMaxPct"]
    # class-dependent base and breakout gate (replaces the static depth bins for the entry decision; `shape` / `in_base` stay as legacy)
    if it["kind"] == "ipo":
        cl = classify_ipo_base({x: b[x][:k + 1] for x in ("o", "h", "l", "c", "v", "d")}, adr=adr)
    else:
        cl = classify_ipo_base(dict(o=[], h=[], l=[], c=[], v=[]))
    cls = cl["baseClass"]; cls_label = CLASS_LABEL.get(cls, "no class")
    permitted, permit_why = breakout_permitted(cls, cl["cheatPocket"], cl["durationD"])
    in_base_c = cls is not None and pause is not None and pause <= R["pauseMaxPct"]
    checks = [["Above issue", bool(issue and close >= issue), f"{retI:+.1f}% vs issue" if retI is not None else "issue price unknown"],
              ["Above listing-day high", close >= ldh, f"{(close / ldh - 1) * 100:+.1f}% vs day-1 high"],
              ["Base formed", in_base_c, (cls_label if cls else "no base class") + (f", {depth:.0f}% deep" if cls and depth is not None else "")],
              ["Near buy point", bool(dist is not None and (bo or (0 <= dist <= R["nearPct"]))), "breaking out today" if bo else (f"{dist:.1f}% below" if dist is not None and dist >= 0 else (f"{-dist:.1f}% above" if dist is not None else "-"))],
              ["Tradeable", liq, f"₹{turn:.1f} Cr/day" if turn is not None else "-"]]
    # verdict (class-gated). The pre-2026-11-01 cascade is kept as legacyV / legacyWhy.
    legacy_vd = _legacy_verdict(it["kind"], age, liq, close, ldl, issue, turn, shape, depth, bo, dist, rvol, pause, hi20, fast, in_base, sma20, R)
    if it["kind"] != "ipo":
        vd = ["—", "Not a real IPO (direct listing, demerger, relisting or not on the NSE IPO list yet). No IPO base is read."]
    elif age < R["minAge"]:
        vd = ["WATCH", f"Listing week (day {age + 1}). Price is still being discovered; no base yet."]
    elif not liq:
        vd = ["NO EDGE", f"Too thin to trade: about ₹{(turn or 0):.1f} Cr a day (need ₹{R['minCr']:.0f} Cr)."]
    elif close < ldl or (issue and close < issue):
        vd = ["NO EDGE", "Below the listing-day low or the issue price. Buyers from the listing are losing money."]
    elif cls == "BOTTOM_CARVING" and not permitted:
        vd = ["WATCH", f"Long repair base, {depth:.0f}% below its high: stand aside until {permit_why}."]
    elif bo and dist is not None and -dist <= R["nearPct"] and permitted:
        vd = ["EDGE", f"Breaking out today above ₹{hi20:,.2f} on {rvol:.1f}x volume. {cls_label} base, {depth:.0f}% deep."]
    elif bo and not permitted:
        vd = ["WAIT", f"Breakout blocked: {permit_why}."]
    elif fast:
        vd = ["WAIT", "Deep base came back to its high in under two weeks: too fast. Let it build a proper base."]
    elif in_base_c and not permitted:
        vd = ["WAIT", f"{cls_label} base, {depth:.0f}% deep: {permit_why}."]
    elif in_base_c and dist is not None and 0 <= dist <= R["nearPct"] and sma20 and close >= sma20:
        vd = ["EDGE", f"{dist:.1f}% under the buy point ₹{hi20:,.2f}. {cls_label} base, {depth:.0f}% deep."]
    elif in_base_c and dist is not None and dist < 0:
        vd = ["WAIT", f"Above the buy point already ({-dist:.1f}%). Wait for a new pause."]
    elif in_base_c and dist is not None and dist <= R["waitPct"]:
        vd = ["WAIT", f"In a base, {dist:.1f}% under the buy point ₹{hi20:,.2f}. Wait until it is within 5%."]
    else:
        vd = ["WATCH", f"No usable base yet ({cls_label.lower() if cls else 'no class'}{f', pause {pause:.0f}%' if pause is not None else ''})."]
    # volume trend: 10-day average volume vs the 40 days before it (<0.8 drying up, >1.25 rising)
    v10, v40 = v[max(0, k - 9): k + 1], v[max(0, k - 49): max(0, k - 9)]
    vtr = round(mean(v10) / mean(v40), 2) if len(v40) >= 10 and mean(v40) else None
    # weak closes near the high and failed breaks over the base (chartforge setupFocus.ts squats / failedPokes)
    sq = sum(1 for i in range(top_i + 1, k + 1) if h[i] >= top * 0.985 and (h[i] - l[i]) > 0 and (c[i] - l[i]) / (h[i] - l[i]) < 0.45)
    pk = sum(1 for i in range(top_i + 1, k + 1) if h[i] >= top and c[i] < top)
    new = dict(baseClass=cls, family=cl["family"], depthPct=cl["depthPct"], durationD=cl["durationD"], depthToDuration=cl["depthToDuration"],
               cheatPocket=cl["cheatPocket"], cheatPocket50=cl["cheatPocket50"], cheatWindow=cl["cheatWindow"], classPivot=cl["classPivot"], rFromPivot=cl["rFromPivot"], fastTrimZone=cl["fastTrimZone"],
               timeCompression=cl["timeCompression"], initialHigh=cl["initialHigh"], classRuleIds=cl["ruleIds"], classNote=cl["note"],
               breakPermit=permitted, permitReason=permit_why, inBaseC=in_base_c, legacyV=legacy_vd[0], legacyWhy=legacy_vd[1],
               legacyShape=shape, legacyInBase=in_base)
    return dict(**new, adr=None if adr is None else round(adr, 2), adrWhy=None if adr is not None else "ADR unknown: " + _ad.reason,
                d=b["d"][k], v=vd[0], why=vd[1], checks=checks, passes=sum(1 for x in checks if x[1]), age=age, close=close,
                ldh=ldh, ldl=ldl, ldc=c[0], retI=retI, retL=retL, turn=round(turn, 2) if turn is not None else None, liq=liq,
                top=top, since=since, depth=depth, shape=shape, fast=fast, pivot=round(hi20, 2) if hi20 else None, pause=pause,
                dist=dist, rvol=rvol, bo=bo, sma20=round(sma20, 2) if sma20 else None, sq=sq, pk=pk, inBase=in_base,
                aIssue=bool(issue and close >= issue), aLdh=close >= ldh, baseLow=low_since, volTrend=vtr)

def main_study_only():
    """Add only the IPO outcome study to ipo.json; do not rebuild or delete ipo_series."""
    import ipo_study
    import ep_study

    listing_rows = []
    with open(NSE_CSV, encoding="utf-8-sig", newline="") as fh:
        csv_rows = list(csv.DictReader(fh))
    source_hash = hashlib.sha256(open(NSE_CSV, "rb").read()).hexdigest()
    identity_path = os.path.join(SAT, "design", "data", "ipo_identity.parquet")
    identity = {}
    if os.path.exists(identity_path):
        for r in pq.read_table(identity_path, columns=["symbol", "listing_day", "first_seen_at", "identity_state",
                                                       "ipo_origin", "mapped", "tradable", "source_as_of",
                                                       "replay_label"]).to_pylist():
            identity[(str(r["symbol"]), str(r["listing_day"])[:10])] = r
    for r in csv_rows:
        symbol = str(r.get("Symbol") or "").strip()
        try:
            listed = dt.datetime.strptime(str(r.get("Listed On") or ""), "%d-%m-%Y").date().isoformat()
        except ValueError:
            listed = ""
        match = identity.get((symbol, listed))
        listing_rows.append(dict(symbol=symbol, listed_on=listed, identity_match=match is not None,
                                 identity_first_seen_at=(match or {}).get("first_seen_at"),
                                 identity_state=(match or {}).get("identity_state"),
                                 identity_origin=(match or {}).get("ipo_origin"),
                                 identity_mapped=(match or {}).get("mapped"),
                                 identity_tradable=(match or {}).get("tradable"),
                                 identity_source_as_of=(match or {}).get("source_as_of"),
                                 identity_replay_label=(match or {}).get("replay_label")))
    symbols = sorted({r["symbol"] for r in listing_rows if r["symbol"]})
    years = sorted({dt.date.fromisoformat(r["listed_on"]).year for r in listing_rows if r["listed_on"]}
                   | {dt.date.today().year})
    session_dates = set()
    price_tables = []
    for year in years:
        path = os.path.join(CF, "data", "daily", f"daily-{year}.parquet")
        if not os.path.exists(path):
            continue
        session_dates.update(str(x)[:10] for x in pq.read_table(path, columns=["date"])["date"].to_pylist())
        price_tables.append(pq.read_table(path,
            columns=["symbol", "series", "date", "open", "high", "low", "close", "prev_close", "volume", "turnover_lacs"],
            filters=[("symbol", "in", symbols)]))
    if not price_tables:
        raise RuntimeError("No canonical daily parquet files available for the IPO listing cohort")
    D = pa.concat_tables(price_tables).to_pandas()
    D = D[D.series.isin(SERIES_OK)].sort_values(["symbol", "date"]).drop_duplicates(["symbol", "date"])
    bars_by_symbol = {}
    for symbol, g in D.groupby("symbol", sort=False):
        bars_by_symbol[str(symbol)] = dict(
            d=[x.isoformat() if hasattr(x, "isoformat") else str(x)[:10] for x in g.date],
            o=g.open.tolist(), h=g.high.tolist(), l=g.low.tolist(), c=g.close.tolist(),
            pc=g.prev_close.tolist(), v=g.volume.tolist(), t=(g.turnover_lacs / 100).tolist())
    router_history, router_provenance, router_info = ep_study.load_router_history(os.path.join(SAT, "design", "data", "market_state"))
    feed_meta_path = os.path.join(SAT, "design", "data", "feeds", "ipo_identity.meta.json")
    feed_meta = json.load(open(feed_meta_path, encoding="utf-8")) if os.path.exists(feed_meta_path) else {}
    identity_rows = list(identity.values())
    first_seen = sorted({str(r.get("first_seen_at")) for r in identity_rows if r.get("first_seen_at")})
    listing_dates = sorted(r["listed_on"] for r in listing_rows if r["listed_on"])
    reference_meta = dict(
        source_csv=os.path.relpath(NSE_CSV, SAT).replace("\\", "/"), source_sha256=source_hash,
        source_rows=len(csv_rows), unique_symbols=len(symbols), listing_date_min=listing_dates[0] if listing_dates else None,
        listing_date_max=listing_dates[-1] if listing_dates else None,
        feed_asof=feed_meta.get("asof"), feed_fetched_at=feed_meta.get("fetched_at"),
        feed_reported_row_count=feed_meta.get("row_count"), identity_parquet_rows=len(identity_rows),
        exact_identity_join_rows=sum(1 for r in listing_rows if r["identity_match"]),
        first_seen_at_values=first_seen,
        replay_labels=sorted({str(r.get("replay_label")) for r in identity_rows if r.get("replay_label")}),
        historical_point_in_time=False,
        cohort_note="Retrospective current NSE IPO tracker reference cohort. Source filename predates its Oct 2026 contents; all listed symbols retained, including old-only identities and rows without price history. Not a complete or point-in-time certified IPO universe.",
        metadata_note="Current identity metadata reports 205 rows while the raw tracker CSV contains 239 unique rows; use the full 239-row CSV cohort and do not filter by current mapped/tradable flags.",
        router_history=router_info)
    ladder = ipo_study.build_study(listing_rows, bars_by_symbol, sorted(session_dates), router_history,
                                   evaluate, CLASS_LABEL, reference_meta=reference_meta,
                                   router_provenance=router_provenance)
    out_path = os.path.join(OUT, "ipo.json")
    with open(out_path, encoding="utf-8") as fh:
        out = json.load(fh)
    out.setdefault("study", {})["ladder"] = ladder
    write_json_atomic(out_path, out, separators=(",", ":"), ensure_ascii=False)
    print(json.dumps({"reference_rows": len(csv_rows), "price_symbols": len(bars_by_symbol),
                      "signals": ladder["diagnostics"]["signals"],
                      "listing_coverage": ladder["listing_coverage"]["statuses"],
                      "study_file": out_path}, indent=1))


def run_default_build():
    main()
    main_study_only()


if __name__ == "__main__":
    if sys.argv[1:] == ["--study-only"]:
        main_study_only()
    else:
        run_default_build()
