"""EP tab builder -> web/public/data/ep.json + ep_series/<SYM>.json

Rule: chartforge EP shape rule (nse-ipo-ep-strategy.pine:58-62,105-131,156-201; adopted in
web/audit_20261010/legacy_ipo_ep/CHARTFORGE_REVIEW.md section 3):
  gap  >= max(6%, 1.5 x ADR20)      day move >= max(8%, 2 x ADR20)      RVOL >= 2.5 (vs prior 50-day average)
  close in the top 45% of the day range (closeLoc >= 0.55), up candle (close > open)
  context: prior 15-day range <= 18% (or <= 1.4 x the day move) OR RVOL >= 4
  upper-circuit locks excluded (range <= 0.8%, closeLoc >= 0.85, move ~ 2/5/10/20%)
  'big burst' (no gap) also counts: move >= max(10%, 2.5 x ADR20), close >= 75% of range, range > 1.15 x 10-day average range,
  prior 5-day range <= 2 x ADR20 (tight), RVOL >= 2.5 (chartforge burst rule, raised to 'big')
Type: EP  = results / company news filed on the event day or the evening before (chartforge events.json + earnings_pulse_cycle.json)
      Thrust = no filing found. News coverage starts 2026-04-01, so older events are 'no news data' (not Thrust).
Hold (as of a day): Broken = any close below the event-day low since the event (sticky).
      Holding = close >= event low + 0.70 x (event high - low) AND close >= SMA20. Otherwise Pulled back.
Delayed EP = 3-15 sessions old, Holding, and drift since the event close <= 15%.
Liquidity gate: 20-day median turnover >= Rs 1 Cr before the event.  One event per stock per 10 sessions.
Drift study: every event in the last 600 sessions; forward 5/20/60-session returns from the event close.
"""
import json, os, sys, math, re, datetime as dt
import os as _o, sys as _s; _s.path.insert(0, _o.path.dirname(_o.path.abspath(__file__))); import special_sessions as SS  # folder on sys.path first (nightly)
import numpy as np, pandas as pd, pyarrow.parquet as pq, pyarrow as pa

HERE = os.path.dirname(os.path.abspath(__file__)); WEB = os.path.dirname(HERE)
sys.path.insert(0, HERE); from adr import adr20_detail, ADR_DEFINITION   # the one ADR20 (web/tools/adr.py)
from atomic_io import write_json_atomic
import ep_study
ADR_UNKNOWN = []   # (symbol, date, reason): a candidate bar whose ADR is unknown cannot fire a rule
CF = os.environ.get("CHARTFORGE", r"C:/Users/satta/Downloads/koreanguy/chartforge")
OUT = os.path.join(WEB, "public", "data"); SER = os.path.join(OUT, "ep_series")
R = dict(gapMin=6.0, gapAdr=1.5, moveMin=8.0, moveAdr=2.0, rvol=2.5, rvolCtx=4.0, closeLoc=0.55, ctxRange=18.0, ctxMult=1.4,
         burstLoc=0.75, burstRng=1.15, burstMin=10.0, burstAdr=2.5, tight5Adr=2.0, hold=0.70, dEpMin=3, dEpMax=15, dEpDrift=15.0, minCr=1.0, gapSessions=10,
         studySessions=600, listSessions=60, newsFrom="2026-04-01")
FWD = (5, 20, 60)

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

def load():
    years = range(dt.date.today().year - 3, dt.date.today().year + 1)
    T = pa.concat_tables([pq.read_table(os.path.join(CF, "data", "daily", f"daily-{y}.parquet"),
                          columns=["symbol", "series", "date", "open", "high", "low", "close", "prev_close", "volume", "turnover_lacs"]) for y in years])
    D = T.to_pandas(); D = D[D.series.isin(["EQ", "BE"])].drop_duplicates(["symbol", "date"]).sort_values(["symbol", "date"]).reset_index(drop=True)
    return D

def news_days():
    ev = json.load(open(os.path.join(CF, "data", "extra-ep", "events.json"), encoding="utf-8"))["events"]
    pu = json.load(open(os.path.join(CF, "data", "extra-ep", "earnings_pulse_cycle.json"), encoding="utf-8"))
    N = {}
    for e in ev:
        d = e.get("filedDate");
        if e.get("symbol") and d: N.setdefault(e["symbol"], {})[d] = ("Results" if e.get("kind") == "results" else "News", None, e.get("filedTime"))
    for p in pu:
        d = p.get("filing_day")
        if p.get("symbol") and d:
            q = p.get("quality"); g = "Results (strong)" if q in ("Excellent", "Great") else "Results (weak)" if q in ("Weak",) else "Results"
            N.setdefault(p["symbol"], {})[d] = (g, q, p.get("timing"))
    # W4a: results events = NSE announcements (dates / timing) merged with Earnings Pulse (quality labels), tools/feeds/results_nse.py.
    # The two chartforge sources above keep precedence; the merged file only adds the filing days they do not carry. Same tuple shape.
    mp = os.path.join(os.path.dirname(WEB), "design", "data", "feeds", "ep_earnings_merged.jsonl")
    if os.path.exists(mp):
        for line in open(mp, encoding="utf-8"):
            try: p = json.loads(line)
            except ValueError: continue
            d = p.get("filing_day")
            if not p.get("symbol") or not d or p.get("isUpcoming"): continue
            q = p.get("quality"); g = "Results (strong)" if q in ("Excellent", "Great") else "Results (weak)" if q in ("Weak",) else "Results"
            N.setdefault(p["symbol"], {}).setdefault(d, (g, q, p.get("timing")))
    return N

UNKNOWN_TIMING_NOTE = "Results, timing unknown"


def prev_day_news(timing):
    """True when a filing made on the PREVIOUS session is still unreacted news for this bar's day.
    No timing at all (None) is the legacy chartforge feed and always means after-hours; 'After' and 'Holiday' react on the next
    session; a clock time at or after 15:30 is after-hours too. 'Unknown' has no session anchor and 'During'/'Pre' already reacted."""
    if timing is None or str(timing).strip() == "": return True
    text = str(timing).strip()
    if text in ("After", "Holiday"): return True
    m = re.match(r"^(\d{1,2}):(\d{2})", text)
    return bool(m) and (int(m.group(1)), int(m.group(2))) >= (15, 30)


def attach_news(news_days, event_day, prev_day):
    """(group, quality, timing, unknown) for an event bar on `event_day` from that symbol's news days.
    A same-day filing always attaches. A previous-day filing attaches only when it was still unreacted (prev_day_news).
    A filing with 'Unknown' timing is reported (group says so) but never anchored: it gets no session anchor and no Day-1 date."""
    if event_day in news_days:
        g, q, t = news_days[event_day]; return dict(group=g, quality=q, timing=t, unknown=False)
    if prev_day and prev_day in news_days:
        g, q, t = news_days[prev_day]
        if prev_day_news(t): return dict(group=g, quality=q, timing=t, unknown=False)
        if str(t or "").strip().lower() == "unknown":
            return dict(group=UNKNOWN_TIMING_NOTE, quality=q, timing="Unknown", unknown=True)
    return dict(group=None, quality=None, timing=None, unknown=False)


def phase_table(D):
    """Group phase per (date, industry) recomputed like the Map (no hysteresis): lead = industry median 63-day return minus the
    market median; strong = lead > 0; rising = lead up over 10 sessions."""
    sl = json.load(open(os.path.join(OUT, "today_slice.json"), encoding="utf-8"))["rows"]
    ind = {r["s"]: r.get("ind") for r in sl}
    X = D[["symbol", "date", "close"]].copy(); X["r63"] = X.groupby("symbol").close.pct_change(63) * 100
    X["ind"] = X.symbol.map(ind); mk = X.groupby("date").r63.median()
    G = X.dropna(subset=["ind"]).groupby(["ind", "date"]).r63.median().unstack(0)
    lead = G.sub(mk, axis=0); d10 = lead - lead.shift(10)
    return ind, lead, d10

def phase_of(lead, d10):
    if lead is None or d10 is None or lead != lead or d10 != d10: return None
    if lead > 0: return "POWERING UP" if d10 > 0 else "COOLING OFF"
    return "TURNING UP" if d10 > 0 else "FALLING BACK"

def main():
    D = load(); N = news_days(); ind_of, LEAD, D10 = phase_table(D)
    dates = sorted(D.date.unique()); session = dates[-1]; study_from = dates[-R["studySessions"]]; list_from = dates[-R["listSessions"]]
    ladder_from = dates[max(0, len(dates) - R["studySessions"] - R["dEpMax"])]
    didx = {d: i for i, d in enumerate(dates)}
    edge = json.load(open(os.path.join(OUT, "edge.json"), encoding="utf-8")); PH = (edge.get("phase") or {}).get("industries", {})
    nInd = len(PH)
    sl = {r["s"]: r for r in json.load(open(os.path.join(OUT, "today_slice.json"), encoding="utf-8"))["rows"]}
    events, series = [], {}
    for sym, g in D.groupby("symbol", sort=False):
        if len(g) < 70: continue
        o, h, l, c, pc, v = (g[k].to_numpy(float) for k in ("open", "high", "low", "close", "prev_close", "volume"))
        t = (g.turnover_lacs.to_numpy(float) / 100); d = g.date.to_numpy()
        n = len(c)
        adr = np.full(n, np.nan)   # canonical ADR20 (prior 20 bars / event-day close), filled below at the candidate bars only
        vavg = SS.roll_stat(v, SS.special_flags(d), 50, 20, 'mean', shift=1)
        rvol = v / np.where(vavg > 0, vavg, np.nan)
        gap = (o / pc - 1) * 100; move = (c / pc - 1) * 100
        rg = h - l; cl = np.where(rg > 0, (c - l) / np.where(rg > 0, rg, 1), 0.5)
        hh15 = pd.Series(h).rolling(15).max().shift(1).to_numpy(); ll15 = pd.Series(l).rolling(15).min().shift(1).to_numpy()
        ctxr = (hh15 / ll15 - 1) * 100
        avgrg10 = pd.Series(rg).rolling(10).mean().shift(1).to_numpy()
        turn20 = SS.roll_stat(t, SS.special_flags(d), 20, 10, 'median', shift=1)
        sma20 = pd.Series(c).rolling(20).mean().to_numpy()
        circuit = (rg / c * 100 <= 0.8) & (cl >= 0.85) & np.any([np.abs(np.abs(move) - x) <= 0.4 for x in (2, 5, 10, 20)], axis=0)
        base = (rvol >= R["rvol"]) & (c > o) & ~circuit & (turn20 >= R["minCr"])
        for k in np.where(base & (move >= min(R["moveMin"], R["burstMin"])))[0]:   # superset of every bar a gap/burst rule could fire on
            lo_ = max(0, k - 29); dd = adr20_detail(h[lo_:k + 1], l[lo_:k + 1], c[lo_:k + 1], o[lo_:k + 1])
            if dd.value is None: ADR_UNKNOWN.append((sym, str(d[k])[:10], dd.reason))
            else: adr[k] = dd.value
        known = np.isfinite(adr); A = np.where(known, adr, 0.0)   # unknown ADR: A is a placeholder, both rules are masked off by `known`
        ctx = (ctxr <= R["ctxRange"]) | (ctxr <= R["ctxMult"] * move) | (rvol >= R["rvolCtx"])
        gapsig = base & (gap >= np.maximum(R["gapMin"], R["gapAdr"] * A)) & (move >= np.maximum(R["moveMin"], R["moveAdr"] * A)) & (cl >= R["closeLoc"]) & ctx & known
        hh5 = pd.Series(h).rolling(5).max().shift(1).to_numpy(); ll5 = pd.Series(l).rolling(5).min().shift(1).to_numpy()
        tight5 = (hh5 / ll5 - 1) * 100 <= R["tight5Adr"] * A
        burst = base & (move >= np.maximum(R["burstMin"], R["burstAdr"] * A)) & (cl >= R["burstLoc"]) & (rg > R["burstRng"] * avgrg10) & tight5 & ~gapsig & known
        sig = np.where(gapsig | burst)[0]; last = -99; keep = []
        for k in sig:
            if k - last >= R["gapSessions"] and d[k] >= ladder_from: keep.append(k); last = k
            elif k - last >= R["gapSessions"]: last = k
        if not keep: continue
        for k in keep:
            ev_d = str(d[k])[:10]; prev_d = str(d[k - 1])[:10] if k else None
            # Unknown timing: reported, but no session anchor and no Day-1 date (it must not be dated to the previous session).
            news = attach_news(N.get(sym, {}), ev_d, prev_d)
            covered = ev_d >= R["newsFrom"]
            typ = "EP" if (news["group"] or news["unknown"]) else ("Thrust" if covered else "Unknown")
            lo, hi = l[k], h[k]; hold = lo + R["hold"] * (hi - lo)
            def state_at(j):
                if j >= n: return None
                if np.min(c[k + 1: j + 1], initial=np.inf) < lo: return "Broken"
                if j == k: return "Holding"
                return "Holding" if (c[j] >= hold and c[j] >= sma20[j]) else "Pulled back"
            fwd = {f: (round((c[k + f] / c[k] - 1) * 100, 2) if k + f < n else None) for f in FWD}
            fwd2 = {f: (round((c[k + 1 + f] / c[k + 1] - 1) * 100, 2) if k + 1 + f < n else None) for f in FWD}  # from the second day's close
            brk = {f: (state_at(k + f) == "Broken" if k + f < n else None) for f in FWD}
            j = n - 1; age = j - k; st = state_at(j)
            ft = None
            if k + 1 < n: ft = bool(c[k + 1] > c[k] and v[k + 1] > v[k] * 0.5 and (h[k + 1] - l[k + 1] <= 0 or (c[k + 1] - l[k + 1]) / (h[k + 1] - l[k + 1]) >= 0.5))
            ftHi = bool(k + 1 < n and c[k + 1] > h[k])
            indn = ind_of.get(sym); lead = d10 = None
            if indn is not None and indn in LEAD.columns and d[k] in LEAD.index:
                lead = LEAD.at[d[k], indn]; d10 = D10.at[d[k], indn]
            e = dict(s=sym, d=ev_d, k=int(didx[d[k]]), type=typ, shape="Gap" if gapsig[k] else "Burst", tag=news["group"], q=news["quality"], timing=news["timing"],
                     gap=round(float(gap[k]), 1), move=round(float(move[k]), 1), rvol=round(float(rvol[k]), 1), cl=round(float(cl[k]), 2),
                     adr=round(float(adr[k]), 2) if adr[k] == adr[k] else None, o=o[k], h=hi, l=lo, c=c[k], hold=round(hold, 2), turn=round(float(turn20[k]), 2),
                     ph0=phase_of(lead, d10), fwd=fwd, brk=brk, ft=ft, ftHi=ftHi, fwd2=fwd2)
            if d[k] >= list_from:
                adr_now = adr20_detail(h[-30:], l[-30:], c[-30:], o[-30:]).value   # canonical, today included in the close only
                cur = c[j]; e.update(age=int(age), state=st, close=cur, sma20=round(float(sma20[j]), 2) if sma20[j] == sma20[j] else None,
                    drift=round((cur / c[k] - 1) * 100, 2), adrNow=None if adr_now is None else round(adr_now, 2),
                    risk=round((cur - lo) / cur * 100, 2))
                e["riskAdr"] = round(e["risk"] / e["adrNow"], 2) if e["adrNow"] else None
                e["entryAdr"] = round(((cur / c[k] - 1) * 100) / e["adrNow"], 2) if e["adrNow"] else None
                e["delayed"] = bool(R["dEpMin"] <= age <= R["dEpMax"] and st == "Holding" and e["drift"] <= R["dEpDrift"])
                e["actionable"] = bool(st != "Broken" and ((e["entryAdr"] is not None and abs(e["entryAdr"]) <= 1) or e["delayed"]))
                r = sl.get(sym) or {}; e["ind"], e["sub"], e["sector"] = r.get("ind"), r.get("sub"), r.get("sector")
                p = PH.get(r.get("ind") or "") or {}; e["ph"], e["rk"], e["rk20"] = p.get("ph"), p.get("rk"), p.get("rk20")
                e["rs"] = r.get("rs63Pctile")
                cpa = constructive(o.tolist(), h.tolist(), l.tolist(), c.tolist(), v.tolist())
                after = cpa[k + 1:]; e["cpUp"], e["cpDn"], e["cpN"] = after.count(1), after.count(-1), len(after)
                L10 = cpa[-10:]; L20 = cpa[-20:]; e["cp10"] = round(100 * L10.count(1) / 10); e["cp20"] = round(100 * L20.count(1) / 20)
                s0 = max(0, k - 60); sl_ = slice(s0, n)
                series[sym] = dict(d=[str(x)[:10] for x in d[sl_]], o=o[sl_].tolist(), h=h[sl_].tolist(), l=l[sl_].tolist(), c=c[sl_].tolist(), v=v[sl_].tolist(), cp=cpa[sl_],
                                   ma20=[round(x, 2) if x == x else None for x in sma20[sl_]], ma50=[round(x, 2) if x == x else None for x in pd.Series(c).rolling(50).mean().to_numpy()[sl_]])
            events.append(e)
    # ---- drift study ----
    # Keep the legacy pooled study at exactly its original event-day window; the ladder sees a
    # 15-session source buffer so a dEP formed at the window edge is not lost or backdated.
    study_events = [e for e in events if e["d"] >= str(study_from)[:10]]
    def stats(L, key="fwd"):
        o = {"n": len(L)}
        for f in FWD:
            X = [e[key][f] for e in L if e[key][f] is not None]
            B = [e["brk"][f] for e in L if e["brk"][f] is not None]
            o[f"n{f}"] = len(X); o[f"med{f}"] = round(float(np.median(X)), 2) if X else None
            o[f"avg{f}"] = round(float(np.mean(X)), 2) if X else None; o[f"win{f}"] = round(100 * sum(1 for x in X if x > 0) / len(X)) if X else None
            o[f"brk{f}"] = round(100 * sum(B) / len(B)) if B else None
        return o
    def bucket(name, fn, order):
        out = []
        for b in order:
            L = [e for e in study_events if fn(e) == b]
            if L: out.append(dict(dim=name, b=b, **stats(L)))
        return out
    gb = lambda e: "6-8%" if e["gap"] < 8 else "8-12%" if e["gap"] < 12 else "12-20%" if e["gap"] < 20 else "20%+"
    vb = lambda e: "2.5-4x" if e["rvol"] < 4 else "4-8x" if e["rvol"] < 8 else "8x+"
    covered = [e for e in study_events if e["d"] >= R["newsFrom"]]
    study = dict(all=stats(study_events), rows=bucket("Gap at the open", lambda e: gb(e) if e["shape"] == "Gap" else None, ["6-8%", "8-12%", "12-20%", "20%+"])
                 + bucket("Shape", lambda e: e["shape"], ["Gap", "Burst"])
                 + bucket("Volume vs normal", vb, ["2.5-4x", "4-8x", "8x+"])
                 + [dict(dim="News (since Apr 2026 only)", b=b, **stats([e for e in covered if e["type"] == t])) for b, t in (("With results/news", "EP"), ("No news found", "Thrust"))]
                 + bucket("Group phase on the day", lambda e: e["ph0"], ["POWERING UP", "TURNING UP", "COOLING OFF", "FALLING BACK"])
                 + [dict(dim="Second day (returns from day-2 close)", b=b, **stats([e for e in study_events if e["ft"] is t], "fwd2")) for b, t in (("Followed through", True), ("No follow-through", False))],
                 sessions=R["studySessions"], from_=str(study_from)[:10], to=str(session)[:10])
    router_history, router_provenance, router_history_info = ep_study.load_router_history(os.path.join(os.path.dirname(WEB), "design", "data", "market_state"))
    study["ladder"] = ep_study.build_ladder(events, D, router_history, router_history_info, delayed_rules=R,
                                           sample_from=str(study_from)[:10], sample_to=str(session)[:10],
                                           router_provenance_by_date=router_provenance)
    recent = [e for e in study_events if "state" in e]
    cnt = lambda key, L: {str(k): sum(1 for x in L if x.get(key) == k) for k in sorted({x.get(key) for x in L}, key=str)}
    mature = [e for e in study_events if e["brk"][20] is not None]
    counts = dict(events=len(study_events), recent=len(recent), recentTypes=cnt("type", recent), recentStates=cnt("state", recent),
                  types=cnt("type", study_events), shapes=cnt("shape", study_events),
                  brokenShare20=round(100 * sum(e["brk"][20] for e in mature) / len(mature), 1) if mature else None, matured20=len(mature),
                  brokenShareRecent=round(100 * sum(1 for e in recent if e["state"] == "Broken") / len(recent), 1) if recent else None,
                  actionable=sum(1 for e in recent if e["actionable"]), delayed=sum(1 for e in recent if e["delayed"]),
                  topGroup=sum(1 for e in recent if e.get("rk") and e["rk"] <= 20 and e["state"] != "Broken"))
    for e in events: e.pop("k", None); e.pop("fwd2", None)
    os.makedirs(SER, exist_ok=True)
    for f in os.listdir(SER): os.remove(os.path.join(SER, f))
    for s, S in series.items(): write_json_atomic(os.path.join(SER, f"{s}.json"), S, separators=(",", ":"))
    def clean(x):
        if isinstance(x, float) and (math.isnan(x) or math.isinf(x)): return None
        if isinstance(x, (np.floating,)): return clean(float(x))
        if isinstance(x, (np.integer,)): return int(x)
        if isinstance(x, (np.bool_,)): return bool(x)
        if isinstance(x, dict): return {str(k): clean(v) for k, v in x.items()}
        if isinstance(x, list): return [clean(v) for v in x]
        return x
    out = clean(dict(session=str(session)[:10], adrDefinition=ADR_DEFINITION, adrUnknown=dict(n=len(ADR_UNKNOWN), why="candidate bar skipped: ADR unknown", sample=[list(x) for x in ADR_UNKNOWN[-30:]]), rules=R, nInd=nInd, counts=counts, study=study, recent=sorted(recent, key=lambda e: e["d"], reverse=True),
                     sources=dict(prices=f"{CF}/data/daily/daily-<YYYY>.parquet", news=[f"{CF}/data/extra-ep/events.json", f"{CF}/data/extra-ep/earnings_pulse_cycle.json"])))
    write_json_atomic(os.path.join(OUT, "ep.json"), out, separators=(",", ":"))
    print(json.dumps(counts, indent=1)); print(json.dumps(study["all"])); [print(r) for r in study["rows"]]

if __name__ == "__main__":
    main()
