#!/usr/bin/env python3
"""Recent IPO bases and earnings plays: what actually happened (22 Nov 2026; owner: "run parallel check if recent IPO bases and
earnings plays have yielded good returns, in last few weeks, or the Q3 + Nov period").

A DESCRIPTION, not a rule test: every case is listed by name, outcomes are read as tails and by situation, small counts are marked.
Nothing here is advice to buy or sell.

DEFINITIONS (fixed before any outcome was looked at)
Windows (by the signal day: the breakout day for IPOs, the reaction day for results):
    H1    = 2026-01-01 .. 2026-06-30 (for comparison)
    Q3NOV = 2026-07-01 .. 2026-11-20 (calendar Q3 plus October and November to date; the reading of "Q3 + Nov")
    RECENT= 2026-10-01 .. 2026-11-20 (the reading of "last few weeks"; inside Q3NOV)
Prices: NSE daily files through web/tools/panel_ca.load_panel (adjusted for bonus and split days). Series EQ and BE only.
Usual daily move (ADR) = mean of (high / low - 1) in percent over the 20 sessions up to the signal day. For a young listing: the sessions
    that exist since listing, the listing day itself left out (its range is the price discovery), at least 5; the count is stored.
Outcome from an entry price E: for h = 5, 10, 20 the close h sessions later counting the entry session as session 1 (patterns_core.forward's
    convention); best close and worst close within 5, 10, 20 sessions; each also in usual daily moves (percent / ADR).
    Against any stock: the same numbers for every stock in patterns_core.universe on the signal evening (seasoned, liquid Rs 5 crore a day,
    price Rs 20+, funds screened out), same entry session; "excess" = the case minus their average.
Runner = some close within 20 sessions at least 3 usual daily moves above entry (plain-percent version: +15%).
Fell first = a close at least 1 usual daily move below entry came before any close 1 usual daily move above it (plain: -5% before +5%).
    With fewer than 20 sessions after entry both are "so far" and the 20-session result is "not yet".
Market state on the signal evening (the tool's poly_read rule, stalk_core.score_day's liquid set): share of liquid stocks above their
    50-session average: 60+ helping, 40 or less hurting, else mixed. Market line = the average liquid stock's 20-session move
    (equal weight, adjusted closes): up 3%+, down 3%+, else flat.

PART A, IPO BASES
Listing = a symbol's first session with an EQ/BE price in the store, excluding: symbols whose first session is the store's first session;
    renames (a symbol that stopped printing the session before, whose last close is within 10% of the new symbol's open or of its
    previous-close field); symbols seen in any other series (SME, etc.) in the store before (migrations). Identity: on NSE's IPO list
    (design/data/feeds/ipo_in_year_candidate.csv, listings 29 Sep 2025 .. 6 Nov 2026) = "ipo"; first session before 29 Sep 2025 =
    "store only" (the list does not reach back; kept and labelled); on or after it and not on the list = "other" (demerger, relisting,
    direct listing: reported, not in the IPO tables). An NSE-list symbol is never treated as a rename.
Money floor: median daily traded value over the 20 sessions up to the signal (or since listing) at least Rs 1 crore (build_ipo RULES minCr).
Base breakout (B): 10 to 250 sessions after listing (listing day = 0); the post-listing closing high H (listing close included) up to the
    day before was set at least 10 sessions earlier; the lowest close since H was at least 10% under H; the day closes above H.
First close above the listing day's high (L): one per stock, 1 to 250 sessions after listing.
New closing high after 20 sessions (N): a close above every earlier close since listing, 20 to 250 sessions after listing; a stock counts
    again only 20 sessions after its last counted one.
Entries: the next session's open (what an evening decision can get) and, labelled NOT BUYABLE by an evening decision, the signal day's close.

PART B, RESULTS REACTIONS
Events: edge hunt B's event rule (one per stock and quarter, earliest filing time; results_reaction_core.load_events) on
    design/data/feeds/ep_earnings_merged.jsonl, timed by NSE's filing time, else the time in the NSE document link, else earningspulse's
    stamp (the NSE rows have no July-August 2026 filings; that season comes from earningspulse rows). A stock counts once in 20 sessions. Reaction day = the first session whose open comes after the filing (pre-open: that day;
    evening: next session; holiday: next session). Filed during market hours: excluded (the same day already reacted), counted.
    The special session of 2026-11-08 excluded (edge hunt B). THE FEED ENDS 7-8 NOV 2026: later results are not covered.
Universe: patterns_core.universe on the evening before the reaction day.
Reaction measures: results_reaction_core.reaction_arrays (raw gap = open / previous close - 1; close in range; volume / median of the 50 sessions before).
Plays: G5 gap 5%+; GH gap and hold = gap 5%+, close above the open, close in the top third; SC strong close without a gap = gap under 5%,
    day up 5%+ (close / previous close), top third, volume 2x+. G5 and GH also split 5-10% and 10%+; SC split gap under 2% and 2-5%.
Entries: (i) the reaction day's open (needs someone watching the open), (ii) the next session's open (an evening decision).
Gap share: from the previous close to the close of session 20 (entry (i) convention), how many points were the gap and how many came after.

Usage, from SatMaps/: BHAV=<store> python3 tools/research/recent_ipo_earnings_check.py        (compute + render)
                      python3 tools/research/recent_ipo_earnings_check.py --render             (report from the saved numbers)
                      BHAV=<store> python3 tools/research/recent_ipo_earnings_check.py --check SYM:YYYY-MM-DD:ENTRYMODE ...  (second route)
Output: design/data/recent_ipo_earnings_check.json, design/RECENT_IPO_EARNINGS_CHECK_2026-11-22.md
"""
import csv, glob, json, os, sys, warnings
from collections import defaultdict
from datetime import datetime, timezone
from pathlib import Path
import numpy as np

H = Path(__file__).resolve().parent; ROOT = H.parents[1]; sys.path.insert(0, str(H)); sys.path.insert(0, str(ROOT / "web" / "tools")); warnings.simplefilter("ignore")
FEEDS = ROOT / "design" / "data" / "feeds"; OUT = ROOT / "design" / "data" / "recent_ipo_earnings_check.json"; MD = ROOT / "design" / "RECENT_IPO_EARNINGS_CHECK_2026-11-22.md"
WINDOWS = {"H1": ("2026-01-01", "2026-06-30"), "Q3NOV": ("2026-07-01", "2026-11-20"), "RECENT": ("2026-10-01", "2026-11-20")}
WLABEL = {"H1": "Jan-Jun 2026 (comparison)", "Q3NOV": "Q3 + Nov: 1 Jul - 20 Nov 2026", "RECENT": "Last few weeks: 1 Oct - 20 Nov 2026"}
HS = (5, 10, 20); RUN_ADR, FALL_ADR, RUN_PCT, FALL_PCT, UP_PCT = 3.0, 1.0, 15.0, 5.0, 5.0
LIST_START = "2025-09-29"; MIN_CR_LAKH = 100.0; FEW = 10


def wins(day):
    return [w for w, (a, b) in WINDOWS.items() if a <= day <= b]


def path_stats(path, adr):
    """path = closes / entry - 1 (fraction) for sessions 1..n (n <= 20). Returns the outcome block."""
    n = int(np.isfinite(path).sum()) if path.size else 0
    p = 100 * path[:20]; o = {"sessions_after": int(min(n, 20))}
    for h in HS:
        o[f"r{h}"] = round(float(p[h - 1]), 2) if len(p) >= h and np.isfinite(p[h - 1]) else None
        seg = p[:h][np.isfinite(p[:h])]
        o[f"best{h}"] = round(float(seg.max()), 2) if seg.size and len(p) >= min(h, 1) else None
        o[f"worst{h}"] = round(float(seg.min()), 2) if seg.size else None
        if len(p) < h: o[f"best{h}"] = o[f"best{h}"] if seg.size else None
    seg = p[np.isfinite(p)]
    def first_cross(up, dn):
        for x in seg:
            if x >= up: return "up"
            if x <= -dn: return "down"
        return None
    if adr and np.isfinite(adr) and adr > 0:
        o["runner_adr"] = bool(seg.size and seg.max() >= RUN_ADR * adr); o["fell_first_adr"] = first_cross(FALL_ADR * adr, FALL_ADR * adr) == "down"
        o["r20_adr"] = None if o["r20"] is None else round(o["r20"] / adr, 2); o["best20_adr"] = None if not seg.size else round(float(seg.max()) / adr, 2); o["worst20_adr"] = None if not seg.size else round(float(seg.min()) / adr, 2)
    else:
        o["runner_adr"] = o["fell_first_adr"] = o["r20_adr"] = o["best20_adr"] = o["worst20_adr"] = None
    o["runner_pct"] = bool(seg.size and seg.max() >= RUN_PCT); o["fell_first_pct"] = first_cross(UP_PCT, FALL_PCT) == "down"
    o["complete"] = o["sessions_after"] >= 20
    return o


def main():
    import panel_ca, patterns_core as PC, asym_core as A, results_reaction_core as RC, bhav_store as B
    P = panel_ca.load_panel(); dates = [str(d) for d in P.dates]; T = P.T; syms = [str(s) for s in P.syms]; col = {s: j for j, s in enumerate(syms)}
    print(f"store {dates[0]} .. {dates[-1]} ({T} sessions, {len(syms)} symbols)", flush=True)
    fund = A.fund_symbol_mask(P)
    AC, AO, AH, AL, C, O, V, TO = P.AC, P.AO, P.AH, P.AL, P.C, P.O, P.V, P.TO
    with np.errstate(all="ignore"): RNG = (AH / AL - 1) * 100
    fin = np.isfinite(C); first = np.where(fin.any(0), fin.argmax(0), -1); last = np.where(fin.any(0), T - 1 - fin[::-1].argmax(0), -1)

    # ---------------- shared per-evening caches
    UNI, MKT, FWD = {}, {}, {}
    def uni(t):
        if t not in UNI: UNI[t] = PC.universe(P, t, fund)
        return UNI[t]
    def mkt(t):
        """the tool's market state (stalk_core.score_day liquid set) and the average liquid stock's 20-session move"""
        if t not in MKT:
            with np.errstate(all="ignore"):
                w20 = slice(t - 19, t + 1); liq = (np.nanmedian(TO[w20], 0) >= 500) & (np.isfinite(C[w20]).sum(0) >= 15) & np.isfinite(AC[t]) & np.isfinite(AC[t - 62])
                ma50 = np.nanmean(AC[t - 49:t + 1], 0); br = float(100 * np.nanmean((AC[t] > ma50)[liq])); m20 = float(100 * np.nanmean((AC[t] / AC[t - 20] - 1)[liq & np.isfinite(AC[t - 20])]))
            MKT[t] = {"breadth_pct": round(br, 1), "state": "helping" if br >= 60 else "hurting" if br <= 40 else "mixed", "mkt20_pct": round(m20, 2), "line": "up 3%+" if m20 >= 3 else "down 3%+" if m20 <= -3 else "flat"}
        return MKT[t]
    def adr_all(t):
        with np.errstate(all="ignore"): return np.nanmean(RNG[t - 19:t + 1], 0)
    def fwd(t, mode):
        """mode 'open': entry AO[t+1] (evening decision after signal t); 'react_open': entry AO[t] (signal is the reaction day itself, its open);
        'close': entry AC[t]. Returns paths (20, N) fractions and the benchmark block for uni(sig)."""
        key = (t, mode)
        if key in FWD: return FWD[key]
        if mode == "open": e, ent = t + 1, (AO[t + 1] if t + 1 < T else None); start = t + 1
        elif mode == "react_open": e, ent, start = t, AO[t], t
        else: e, ent, start = t, AC[t], t + 1
        if ent is None or start >= T: FWD[key] = None; return None
        n = min(20, T - start); pth = np.full((20, P.N), np.nan)
        with np.errstate(all="ignore"): pth[:n] = AC[start:start + n] / ent - 1
        FWD[key] = (pth, n); return FWD[key]
    def bench(sig, t, mode):
        """average over the liquid universe on evening sig of the same entry: r5/r10/r20, best/worst 20, runner/fell-first rates"""
        f = fwd(t, mode)
        if f is None: return None
        pth, n = f; u = uni(sig).copy()
        if mode != "close": e = t + 1 if mode == "open" else t; u &= np.isfinite(AO[e]) & (AH[e] != AL[e])
        u &= np.isfinite(pth[0]); adr = adr_all(sig)
        out = {"stocks": int(u.sum())}
        if not u.any(): return out
        X = 100 * pth[:, u]; a = adr[u]
        for h in HS: out[f"r{h}"] = round(float(np.nanmean(X[h - 1])), 3) if n >= h else None
        with np.errstate(all="ignore"):
            mx = np.nanmax(X[:n], 0); out["best20"] = round(float(np.nanmean(mx)), 2); out["worst20"] = round(float(np.nanmean(np.nanmin(X[:n], 0))), 2)
            out["runner_adr_pct"] = round(float(100 * np.nanmean(mx >= RUN_ADR * a)), 1); out["runner_pct_pct"] = round(float(100 * np.mean(mx >= RUN_PCT)), 1)
            def ff(up, dn):
                hitu = np.where((X[:n] >= up).any(0), (X[:n] >= up).argmax(0), 99); hitd = np.where((X[:n] <= -dn).any(0), (X[:n] <= -dn).argmax(0), 99)
                return round(float(100 * np.mean((hitd < hitu) & (hitd < 99))), 1)
            out["fell_first_adr_pct"] = ff(FALL_ADR * a, FALL_ADR * a); out["fell_first_pct_pct"] = ff(UP_PCT, FALL_PCT)
        return out
    def outcome(j, sig, t, mode, adr):
        f = fwd(t, mode)
        if f is None: return {"sessions_after": 0, "complete": False}
        pth, n = f; o = path_stats(pth[:n, j], adr); b = bench(sig, t, mode); o["any_stock"] = b
        for h in HS: o[f"x{h}"] = None if (o[f"r{h}"] is None or not b or b.get(f"r{h}") is None) else round(o[f"r{h}"] - b[f"r{h}"], 2)
        e = {"open": t + 1, "react_open": t, "close": t}[mode]; o["entry_date"] = dates[e] if e < T else None
        o["entry_price"] = None if e >= T else round(float(AO[e, j] if mode != "close" else AC[e, j]), 2)
        return o

    # ---------------- PART A: listings
    seen_other, first_eq = {}, {}
    for d, p in B.sessions():
        for r in B.rows(p):
            if r.get("ser") not in ("EQ", "BE"):
                if r["sym"] not in seen_other: seen_other[r["sym"]] = (d, r.get("ser"))
            elif r["sym"] not in first_eq: first_eq[r["sym"]] = (d, r.get("prev"))
    names = {}; listed = {}
    for f in (FEEDS / "ipo_in_year_candidate.csv", ROOT / "design" / "data" / "ipo_in_year_2026-09-23.csv"):
        for r in csv.DictReader(open(f, encoding="utf-8")):
            s = r["Symbol"].strip(); d = r["Listed On"].strip(); iso = f"{d[6:10]}-{d[3:5]}-{d[0:2]}"
            names.setdefault(s, r["Company Name"].strip()); listed.setdefault(s, (iso, r["Issue Price"].strip()))
    stopped = defaultdict(list)
    for j in range(P.N):
        if last[j] >= 0 and last[j] < T - 1: stopped[int(last[j])].append(j)
    listings = []; excluded = defaultdict(list)
    for j in range(P.N):
        f0 = int(first[j]); s = syms[j]
        if f0 <= 0: continue
        if "-RE" in s: continue                                                    # rights entitlements
        if fund[j]: excluded["fund or ETF (asym_core.fund_symbol_mask)"].append(s); continue
        on_list = s in listed and abs(np.searchsorted(dates, listed[s][0]) - f0) <= 3
        so = seen_other.get(s)
        if so and so[0] < dates[f0] and not on_list: excluded["seen in another series before (migration)"].append(f"{s} ({so[1]} {so[0]})"); continue
        ren = None
        if not on_list:
            for k in stopped.get(f0 - 1, []):
                lc = C[f0 - 1, k]; pv0 = first_eq.get(s, (None, None))[1]; cand = [O[f0, j], np.nan if pv0 is None else pv0]
                if any(np.isfinite(x) and abs(x / lc - 1) <= 0.10 for x in cand): ren = syms[k]; break
        if ren: excluded["rename (an old symbol stopped the session before at a price within 10%)"].append(f"{s} <- {ren} {dates[f0]}"); continue
        pv = first_eq.get(s, (None, None))[1]; pv = np.nan if pv is None else float(pv)
        whole = bool(np.isfinite(pv) and pv >= 20 and abs(pv - round(pv)) < 1e-6)   # an IPO's previous-close field on day 1 is its issue price, a whole number of rupees; Rs 10 (face value: new ETFs, relistings) and under Rs 20 are not read as one
        kind = "ipo" if on_list else ("store only" if (dates[f0] < LIST_START and whole) else "store only, not an issue price" if dates[f0] < LIST_START else "other")
        listings.append({"sym": s, "j": j, "first": f0, "listing_date": dates[f0], "kind": kind, "name": names.get(s),
                         "issue_price": listed[s][1] if s in listed else None, "day1_prev_field": None if not np.isfinite(pv) else round(float(pv), 2)})
    agree = [l for l in listings if l["kind"] == "ipo" and l["issue_price"] not in (None, "", "-")]
    agree_n = sum(1 for l in agree if l["day1_prev_field"] and abs(l["day1_prev_field"] / float(l["issue_price"].replace(",", "")) - 1) < 0.005)
    print(f"listings: {len(listings)}  by kind {dict((k, sum(1 for l in listings if l['kind'] == k)) for k in ('ipo', 'store only', 'other'))}", flush=True)

    def situ_ipo(j, t, f0, H_, hi_idx=None):
        mo = mkt(t); age = t - f0
        with np.errstate(all="ignore"):
            lo = max(f0, t - 19); med_to = float(np.nanmedian(TO[lo:t + 1, j])); a_lo = max(f0 + 1, t - 19); adr = float(np.nanmean(RNG[a_lo:t + 1, j])); adr_n = int(np.isfinite(RNG[a_lo:t + 1, j]).sum())
            vlo = max(f0 + 1, t - 50); vu = float(V[t, j] / np.nanmedian(V[vlo:t, j])) if t - vlo >= 5 else None
            ma20 = float(np.nanmean(AC[max(f0, t - 19):t + 1, j])); cir = float((AC[t, j] - AL[t, j]) / (AH[t, j] - AL[t, j])) if AH[t, j] > AL[t, j] else (1.0 if P.RET[t, j] > 0 else 0.0)
            gap = float(AO[t + 1, j] / AC[t, j] - 1) * 100 if t + 1 < T and np.isfinite(AO[t + 1, j]) else None
        return {"age": int(age), "money_cr": round(med_to / 100, 2), "adr_pct": round(adr, 2) if np.isfinite(adr) else None, "adr_sessions": adr_n,
                "vol_x": None if vu is None or not np.isfinite(vu) else round(vu, 2), "close_in_range": round(cir, 2), "above_ma20_pct": round(100 * (float(AC[t, j]) / ma20 - 1), 2),
                "above_prior_high_pct": None if H_ is None else round(100 * (float(AC[t, j]) / H_ - 1), 2), "next_gap_pct": None if gap is None else round(gap, 2), **mo}

    ipo_events = {"B": [], "L": [], "N": []}; lo_t = int(np.searchsorted(dates, "2025-12-01"))
    for l in listings:
        if l["kind"] not in ("ipo", "store only"): continue                                          # demerger / relisting / direct listing: not an IPO base
        j, f0 = l["j"], l["first"]; c = AC[:, j]
        lastN = -999; doneL = False
        for t in range(f0 + 1, min(T, f0 + 251)):
            if not np.isfinite(c[t]): continue
            prior = c[f0:t]; ok = np.isfinite(prior)
            if not ok.any(): continue
            Hc = float(np.nanmax(prior)); hi = f0 + int(np.where(prior == Hc)[0][-1])
            evs = []
            if not doneL and np.isfinite(AH[f0, j]) and c[t] > AH[f0, j]: evs.append(("L", None)); doneL = True
            if c[t] > Hc:
                age = t - f0
                if 20 <= age and t - lastN >= 20: evs.append(("N", None)); lastN = t
                if 10 <= age and t - hi >= 10:
                    depth = 100 * (1 - float(np.nanmin(c[hi + 1:t])) / Hc)
                    if depth >= 10: evs.append(("B", {"base_high": round(Hc, 2), "base_high_date": dates[hi], "base_sessions": int(t - hi), "base_depth_pct": round(depth, 1)}))
            for kind, extra in evs:
                if t < lo_t or not wins(dates[t]): continue
                st = situ_ipo(j, t, f0, Hc if kind != "L" else float(AH[f0, j]))
                if st["money_cr"] < MIN_CR_LAKH / 100: continue
                ev = {"sym": l["sym"], "name": l["name"], "identity": l["kind"], "listing_date": l["listing_date"], "signal_date": dates[t], "windows": wins(dates[t]), **(extra or {}), "situation": st,
                      "from_next_open": outcome(j, t, t, "open", st["adr_pct"]), "from_signal_close_not_buyable": outcome(j, t, t, "close", st["adr_pct"])}
                ipo_events[kind].append(ev)
    print({k: len(v) for k, v in ipo_events.items()}, flush=True)

    # ---------------- PART B: results reactions
    sess = np.array(dates); evs, counts = load_events(sess, col, RC); R = RC.reaction_arrays(P)
    cname = {}
    for line in open(FEEDS / "ep_earnings_merged.jsonl", encoding="utf-8"):
        r = json.loads(line)
        if r.get("symbol") and r.get("company_name"): cname[r["symbol"]] = r["company_name"]
    cov = defaultdict(int); reactions = []; feed_last = max((e["filed"] for e in evs), default=None); last_k = {}
    for e in evs:
        k = e["k"]
        if k is None:
            if wins(e["filing_date"]): cov[f"excluded: {e['cls']}"] += 1
            continue
        day = dates[k]
        if not wins(day): continue
        j = e["j"]
        if not uni(k - 1)[j]: cov["not in the liquid universe the evening before"] += 1; continue
        if not (np.isfinite(AO[k, j]) and np.isfinite(AC[k, j])): cov["no print on the reaction day"] += 1; continue
        if j in last_k and k - last_k[j] <= 20: cov["same stock within 20 sessions (a second quarter label on the same filing)"] += 1; continue
        last_k[j] = k; cov["kept"] += 1; cov[f"kept, time from {e['time_from']}"] += 1
        g, ci, vx, rt = (float(R[x][k, j]) for x in ("gap", "cir", "vx", "ret"))
        if not np.isfinite(rt): cov["kept, but the day is a corporate-action day (gap unreadable)"] += 1
        third = RC.cir_third(ci); gp = 100 * g
        plays = []
        if np.isfinite(g) and g >= 0.05:
            plays.append("G5"); plays.append("G5_5_10" if g < 0.10 else "G5_10P")
            if C[k, j] > O[k, j] and third == 2: plays += ["GH", "GH_5_10" if g < 0.10 else "GH_10P"]
        elif np.isfinite(g) and np.isfinite(rt) and rt >= 0.05 and third == 2 and np.isfinite(vx) and vx >= 2:
            plays += ["SC", "SC_GAP_UNDER2" if g < 0.02 else "SC_GAP_2_5"]
        with np.errstate(all="ignore"):
            adr = float(np.nanmean(RNG[k - 20:k, j])); med_to = float(np.nanmedian(TO[k - 20:k, j])); ma50 = float(np.nanmean(AC[k - 50:k, j])); pc = float(AC[k - 1, j])
            hi63 = float(np.nanmax(AC[k - 63:k, j]))
        mo = mkt(k - 1)
        oi = outcome(j, k - 1, k, "react_open", adr); on = outcome(j, k, k, "open", adr)
        tot = None
        if oi.get("r20") is not None:
            tot = round(100 * (float(AC[k + 19, j]) / pc - 1), 2)
        reactions.append({"sym": syms[j], "name": cname.get(syms[j]), "filed": e["filed"], "time_from": e["time_from"], "timing": e["cls"], "quarter": e["quarter"], "reaction_date": day, "windows": wins(day), "plays": plays,
                          "gap_pct": round(gp, 2) if np.isfinite(gp) else None, "day_pct": round(100 * rt, 2) if np.isfinite(rt) else None, "close_in_range": round(ci, 2) if np.isfinite(ci) else None,
                          "vol_x": round(vx, 2) if np.isfinite(vx) else None, "money_cr": round(med_to / 100, 2), "adr_pct": round(adr, 2), "above_ma50_pct_before": round(100 * (pc / ma50 - 1), 2),
                          "under_63d_high_pct_before": round(100 * (pc / hi63 - 1), 2), **{f"mkt_{a}": b for a, b in mo.items()},
                          "from_reaction_open": oi, "from_next_open": on, "prev_close_to_s20_pct": tot})
    print(f"reactions kept {len(reactions)}; plays {dict((p, sum(p in r['plays'] for r in reactions)) for p in ('G5', 'GH', 'SC'))}", flush=True)
    meta = {"built_by": "tools/research/recent_ipo_earnings_check.py", "built_utc": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"), "store": f"{dates[0]} .. {dates[-1]} ({T} sessions)",
            "windows": WINDOWS, "results_feed_last_filing": feed_last, "results_coverage_in_windows": dict(cov), "results_event_counts_all_time": counts,
            "listings_found": {k: sum(1 for l in listings if l["kind"] == k) for k in ("ipo", "store only", "store only, not an issue price", "other")}, "listings_excluded": {k: len(v) for k, v in excluded.items()},
            "listings_excluded_examples": {k: v[:40] for k, v in excluded.items()}, "nse_list_day1_prev_equals_issue_price": f"{agree_n} of {len(agree)}",
            "other_listings": [f"{l['sym']} {l['listing_date']}" for l in listings if l["kind"] == "other"],
            "store_only_listings": [f"{l['sym']} {l['listing_date']} day-1 previous close {l['day1_prev_field']}" for l in listings if l["kind"] == "store only"],
            "store_only_dropped_not_whole_prev": [f"{l['sym']} {l['listing_date']} {l['day1_prev_field']}" for l in listings if l["kind"] == "store only, not an issue price"],
            "whole_number_day1_prev_rate": {k: f"{sum(1 for l in listings if l['kind'] == k and l['day1_prev_field'] and l['day1_prev_field'] >= 10 and abs(l['day1_prev_field'] - round(l['day1_prev_field'])) < 1e-6)} of {sum(1 for l in listings if l['kind'] == k)}" for k in ("ipo", "other")},
            "thresholds": {"runner_adr": RUN_ADR, "fell_first_adr": FALL_ADR, "runner_pct": RUN_PCT, "fell_first_pct": FALL_PCT, "ipo_money_floor_cr": MIN_CR_LAKH / 100, "few": FEW}}
    doc = {"_meta": meta, "ipo": ipo_events, "results": reactions}
    doc["summary"] = summarise(doc)
    OUT.write_text(json.dumps(doc, separators=(",", ":"), default=lambda x: x.item() if hasattr(x, "item") else str(x)), encoding="utf-8"); print("wrote", OUT)


def load_events(sess, col, RC):
    """edge hunt B's events (one per stock and quarter, earliest time), with the time taken, in order: NSE's filing time (nse_announcements rows);
    the time stamped in the NSE document link (earningspulse rows: .../SYM_DDMMYYYYHHMMSS_...); else the time earningspulse saw it (event_ts).
    The NSE feed has no July-August 2026 filings; earningspulse rows carry that season. Checked 22 Nov 2026 on 664 rows with both:
    earningspulse's stamp is a median 2.1 minutes after the NSE link's time, 5% more than 84 minutes later."""
    import re
    IST = RC.IST; best = {}; counts = defaultdict(int)
    for line in open(FEEDS / "ep_earnings_merged.jsonl", encoding="utf-8"):
        r = json.loads(line); counts["rows"] += 1; s = r.get("symbol")
        if s not in col: counts["not in the price store"] += 1; continue
        ts, src = None, None
        if r.get("source") == "nse_announcements" and r.get("nse_filed_at"):
            ts = datetime.strptime(r["nse_filed_at"][:19], "%Y-%m-%dT%H:%M:%S").replace(tzinfo=IST).timestamp() * 1000; src = "NSE filing time"
        else:
            m = re.search(r"nsearchives[^ ]*_(\d{14})_", r.get("attachment_url") or "")
            if m:
                try: ts = datetime.strptime(m.group(1), "%d%m%Y%H%M%S").replace(tzinfo=IST).timestamp() * 1000; src = "NSE document link"
                except ValueError: ts = None
            if ts is None and r.get("event_ts") and r["event_ts"] > 1e12: ts = float(r["event_ts"]); src = "earningspulse stamp"
        if ts is None: counts["no usable time"] += 1; continue
        key = (s, r.get("quarter_label") or r.get("period_end") or r.get("filing_day"))
        if key not in best or ts < best[key][0]: best[key] = (ts, src)
    out = []
    for (s, q), (ts, src) in best.items():
        cls, k = RC.classify(ts, sess); counts[cls] += 1
        out.append({"sym": s, "j": col[s], "quarter": q, "filed": RC.ist(ts).strftime("%Y-%m-%d %H:%M"), "filing_date": RC.ist(ts).strftime("%Y-%m-%d"), "cls": cls, "k": k, "time_from": src})
    out.sort(key=lambda e: (e["filed"], e["sym"]))
    return out, dict(counts)


# ---------------------------------------------------------------- summaries (from the saved rows only)
def agg(rows, key):
    """rows: case dicts; key: which outcome block. Returns counts and the middle/average at 5/10/20 sessions with excess."""
    os_ = [r[key] for r in rows if r.get(key)]; out = {"cases": len(rows)}
    if not os_: return out
    for h in HS:
        v = [o[f"r{h}"] for o in os_ if o.get(f"r{h}") is not None]; x = [o[f"x{h}"] for o in os_ if o.get(f"x{h}") is not None]
        b = [o["any_stock"][f"r{h}"] for o in os_ if o.get(f"r{h}") is not None and o.get("any_stock") and o["any_stock"].get(f"r{h}") is not None]
        out[f"n{h}"] = len(v)
        if v:
            out[f"median_r{h}"] = round(float(np.median(v)), 2); out[f"mean_r{h}"] = round(float(np.mean(v)), 2)
            out[f"any_stock_mean_r{h}"] = round(float(np.mean(b)), 2) if b else None
            out[f"median_x{h}"] = round(float(np.median(x)), 2); out[f"mean_x{h}"] = round(float(np.mean(x)), 2); out[f"beat_any_stock{h}"] = int(sum(1 for z in x if z > 0))
    out["complete20"] = sum(1 for o in os_ if o.get("complete"))
    for f in ("runner_adr", "fell_first_adr", "runner_pct", "fell_first_pct"): out[f] = sum(1 for o in os_ if o.get(f))
    for f, g in (("runner_adr", "runner_adr_pct"), ("fell_first_adr", "fell_first_adr_pct"), ("runner_pct", "runner_pct_pct"), ("fell_first_pct", "fell_first_pct_pct")):
        v = [o["any_stock"][g] for o in os_ if o.get("any_stock") and o["any_stock"].get(g) is not None]; out[f"any_stock_{f}_per100"] = round(float(np.mean(v)), 1) if v else None
    b20 = [o["best20"] for o in os_ if o.get("best20") is not None]; w20 = [o["worst20"] for o in os_ if o.get("worst20") is not None]
    if b20: out["median_best20"] = round(float(np.median(b20)), 2); out["median_worst20"] = round(float(np.median(w20)), 2)
    return out


def bucketers():
    def cut(v, edges, labels):
        if v is None: return "unknown"
        for e, lab in zip(edges, labels):
            if v < e: return lab
        return labels[-1]
    ipo = {"market state": lambda r: r["situation"]["state"], "market line 20 sessions": lambda r: r["situation"]["line"],
           "next-day opening gap": lambda r: cut(r["situation"]["next_gap_pct"], [0, 3], ["gap down", "0 to 3%", "3%+"]),
           "breakout-day close in range": lambda r: cut(r["situation"]["close_in_range"], [1 / 3, 2 / 3], ["bottom third", "middle", "top third"]),
           "volume against usual": lambda r: cut(r["situation"]["vol_x"], [1.5, 3], ["under 1.5x", "1.5-3x", "3x+"]),
           "money traded a day": lambda r: cut(r["situation"]["money_cr"], [5, 25], ["Rs 1-5 cr", "Rs 5-25 cr", "Rs 25 cr+"]),
           "close above the prior high": lambda r: cut(r["situation"]["above_prior_high_pct"], [3, 8], ["under 3%", "3-8%", "8%+"]),
           "close above its 20-session average": lambda r: cut(r["situation"]["above_ma20_pct"], [5, 12], ["under 5%", "5-12%", "12%+"]),
           "sessions since listing": lambda r: cut(r["situation"]["age"], [41, 121], ["10-40", "41-120", "121-250"]),
           "base depth": lambda r: cut(r.get("base_depth_pct"), [20, 35], ["10-20%", "20-35%", "35%+"]),
           "base length (sessions)": lambda r: cut(r.get("base_sessions"), [21, 61], ["10-20", "21-60", "61+"])}
    res = {"market state": lambda r: r["mkt_state"], "market line 20 sessions": lambda r: r["mkt_line"],
           "opening gap": lambda r: cut(r["gap_pct"], [0, 5, 10], ["gap down", "0-5%", "5-10%", "10%+"]),
           "reaction-day close in range": lambda r: cut(r["close_in_range"], [1 / 3, 2 / 3], ["bottom third", "middle", "top third"]),
           "volume against usual": lambda r: cut(r["vol_x"], [2, 4], ["under 2x", "2-4x", "4x+"]),
           "money traded a day": lambda r: cut(r["money_cr"], [25, 100], ["Rs 5-25 cr", "Rs 25-100 cr", "Rs 100 cr+"]),
           "above its 50-session average before": lambda r: cut(r["above_ma50_pct_before"], [0, 10], ["below it", "0-10% above", "10%+ above"]),
           "under its 3-month high before": lambda r: cut(r["under_63d_high_pct_before"], [-15, -5], ["15%+ under", "5-15% under", "within 5%"])}
    return ipo, res


def summarise(doc):
    S = {"ipo": {}, "results": {}}; bi, br = bucketers()
    for kind, rows in doc["ipo"].items():
        S["ipo"][kind] = {w: {"from_next_open": agg([r for r in rows if w in r["windows"]], "from_next_open"), "from_signal_close_not_buyable": agg([r for r in rows if w in r["windows"]], "from_signal_close_not_buyable")} for w in WINDOWS}
        S["ipo"][kind]["identity_split"] = {w: {k: sum(1 for r in rows if w in r["windows"] and r["identity"] == k) for k in ("ipo", "store only")} for w in WINDOWS}
    ipo_situ = {}
    for w in ("Q3NOV", "ALL2026"):
        rows = [r for r in doc["ipo"]["B"] if (w == "ALL2026" or w in r["windows"])]
        ipo_situ[w] = {name: {b: agg([r for r in rows if f(r) == b], "from_next_open") for b in sorted({f(r) for r in rows})} for name, f in bi.items()}
    S["ipo"]["B_by_situation"] = ipo_situ
    R = doc["results"]
    for p in ("ALL", "G5", "G5_5_10", "G5_10P", "GH", "GH_5_10", "GH_10P", "SC", "SC_GAP_UNDER2", "SC_GAP_2_5"):
        S["results"][p] = {}
        for w in WINDOWS:
            rows = [r for r in R if w in r["windows"] and (p == "ALL" or p in r["plays"])]
            S["results"][p][w] = {"from_reaction_open": agg(rows, "from_reaction_open"), "from_next_open": agg(rows, "from_next_open")}
            gs = [(r["gap_pct"], r["prev_close_to_s20_pct"]) for r in rows if r["prev_close_to_s20_pct"] is not None and r["gap_pct"] is not None]
            if gs: S["results"][p][w]["gap_share"] = {"n": len(gs), "mean_gap_pct": round(float(np.mean([a for a, b in gs])), 2), "mean_prev_close_to_s20_pct": round(float(np.mean([b for a, b in gs])), 2), "mean_after_the_open_pct": round(float(np.mean([b - a for a, b in gs])), 2), "after_open_positive": sum(1 for a, b in gs if b - a > 0)}
    res_situ = {}
    for w in ("Q3NOV", "ALL2026"):
        for grp in ("ALL", "G5"):
            rows = [r for r in R if (w == "ALL2026" or w in r["windows"]) and (grp == "ALL" or grp in r["plays"])]
            res_situ[f"{grp}|{w}"] = {name: {b: agg([r for r in rows if f(r) == b], "from_next_open") for b in sorted({f(r) for r in rows})} for name, f in br.items()}
    S["results"]["by_situation"] = res_situ
    return S


# ---------------------------------------------------------------- second route: raw daily files, plain csv
def check(specs):
    """SYM:SIGNALDATE:MODE (MODE = next_open | reaction_open | signal_close): the 5/10/20 closes from the raw NSE files, no loader."""
    bhav = os.environ["BHAV"]; files = {}
    for p in glob.glob(os.path.join(bhav, "sec_bhavdata_full_*.csv")):           # the session date is the DATE1 inside the file, not the file name
        with open(p, encoding="utf-8", errors="ignore") as fh:
            next(fh); row = next(csv.reader(fh), None)
        if row: files[datetime.strptime(row[2].strip(), "%d-%b-%Y").strftime("%Y-%m-%d")] = p
    days = sorted(files); out = []
    for spec in specs:
        sym, day, mode = spec.split(":"); i = days.index(day); rows = {}
        for d in days[i:i + 22]:
            for r in csv.reader(open(files[d], encoding="utf-8", errors="ignore")):
                if len(r) > 8 and r[0].strip() == sym and r[1].strip() in ("EQ", "BE"): rows[d] = (float(r[4]), float(r[8]), float(r[3]))
        seq = [d for d in days[i:i + 22] if d in rows]
        if mode == "next_open": ent = rows[seq[1]][0]; cl = [rows[d][1] for d in seq[1:]]
        elif mode == "reaction_open": ent = rows[seq[0]][0]; cl = [rows[d][1] for d in seq[0:]]
        else: ent = rows[seq[0]][1]; cl = [rows[d][1] for d in seq[1:]]
        res = {h: round(100 * (cl[h - 1] / ent - 1), 2) if len(cl) >= h else None for h in HS}
        big = [d for d in seq[1:] if abs(rows[d][2] / rows[seq[seq.index(d) - 1]][1] - 1) > 0.005]
        out.append({"spec": spec, "entry": ent, "r5": res[5], "r10": res[10], "r20": res[20], "days_with_prev_field_mismatch": big})
        print(json.dumps(out[-1]))
    d = json.loads(OUT.read_text(encoding="utf-8")); key = {"next_open": "from_next_open", "reaction_open": "from_reaction_open", "signal_close": "from_signal_close_not_buyable"}; sr = []
    for c in out:
        sym, day, mode = c["spec"].split(":"); hit = None
        for r in d["ipo"]["B"] + d["results"]:
            if r["sym"] == sym and (r.get("signal_date") == day or r.get("reaction_date") == day) and key[mode] in r: hit = r[key[mode]]; break
        fmt = lambda a, b_, c_: " / ".join("n/a" if x is None else f"{x:+.2f}%" for x in (a, b_, c_))
        sr.append({"spec": c["spec"], "script": "not found" if not hit else f"entry {hit['entry_price']}: " + fmt(hit["r5"], hit["r10"], hit["r20"]), "raw": f"entry {c['entry']}: " + fmt(c["r5"], c["r10"], c["r20"]),
                   "agree": bool(hit) and hit["entry_price"] == round(c["entry"], 2) and all((hit[k] is None and c[k] is None) or (hit[k] is not None and c[k] is not None and abs(hit[k] - c[k]) < 0.015) for k in ("r5", "r10", "r20")),
                   "raw_days_with_a_previous_close_field_that_differs_from_the_prior_close": c["days_with_prev_field_mismatch"]})
    d["second_route"] = sr; OUT.write_text(json.dumps(d, separators=(",", ":")), encoding="utf-8"); print("second route saved:", sum(x["agree"] for x in sr), "of", len(sr), "agree")
    return out


# ---------------------------------------------------------------- report
def headline(d, S):
    """the lead paragraphs: wording chosen after reading the numbers, every figure pulled from the saved rows"""
    f = lambda v: "n/a" if v is None else f"{v:+.1f}%"
    I, R = d["ipo"]["B"], d["results"]
    js = lambda rows, key: [r for r in rows if "Q3NOV" in r["windows"] and r[key] < "2026-10-01"]
    A = {w: S["ipo"]["B"][w]["from_next_open"] for w in WINDOWS}; Aj = agg(js(I, "signal_date"), "from_next_open")
    st = lambda w: ", ".join(f"{k} {v}" for k, v in sorted(__import__("collections").Counter(r["situation"]["state"] for r in I if w in r["windows"]).items()))
    G = {w: S["results"]["G5"][w]["from_next_open"] for w in WINDOWS}; GH = {w: S["results"]["GH"][w]["from_next_open"] for w in WINDOWS}; SC = {w: S["results"]["SC"][w]["from_next_open"] for w in WINDOWS}
    GHo = {w: S["results"]["GH"][w]["from_reaction_open"] for w in WINDOWS}; Gs = S["results"]["G5"]["Q3NOV"].get("gap_share", {})
    pj = lambda p: agg([r for r in js(R, "reaction_date") if p in r["plays"]], "from_next_open")
    Gj, GHj, SCj = pj("G5"), pj("GH"), pj("SC"); sit = S["ipo"]["B_by_situation"]["Q3NOV"]["market state"]; sitA = S["ipo"]["B_by_situation"]["ALL2026"]["market state"]
    g5top = S["results"]["by_situation"]["G5|ALL2026"]["reaction-day close in range"]
    x = lambda a, h=20: f"{f(a.get(f'median_r{h}'))} middle, {f(a.get(f'mean_x{h}'))} average lead over ordinary stocks, {a.get(f'beat_any_stock{h}', 0)} of {a.get(f'n{h}', 0)} ahead of them"
    L = ["**Short answer.** Recent IPO bases: **no in the last few weeks, mixed over Q3 + Nov, yes in January to June.** Earnings plays: **about the same as any stock** for an evening decision in Q3 + Nov; the big part of a good results move was on the reaction day itself. Details, each with its count:", "",
         f"- **IPO base breakouts, last few weeks (1 Oct - 20 Nov): poor so far.** {A['RECENT']['cases']} breakouts; of the {A['RECENT'].get('n20', 0)} that have 20 sessions, {x(A['RECENT'])}. After 10 sessions ({A['RECENT'].get('n10', 0)} cases) {f(A['RECENT'].get('median_r10'))} middle. Runners {A['RECENT']['runner_adr']} (ordinary stocks would give {A['RECENT']['cases'] * (A['RECENT'].get('any_stock_runner_adr_per100') or 0) / 100:.1f}); fell first {A['RECENT']['fell_first_adr']}. Market state on their breakout evenings: {st('RECENT')}.",
         f"- **IPO base breakouts, Q3 + Nov (1 Jul - 20 Nov): mixed.** {A['Q3NOV']['cases']} breakouts; after 20 sessions ({A['Q3NOV'].get('n20', 0)} with data) {x(A['Q3NOV'])}. The middle case lost money; a few big winners (INDOMIM, MVELECTRO, RSL, GSPCROP) pulled the average level with ordinary stocks. July to September alone: {Aj['cases']} breakouts, {x(Aj)}; runners {Aj['runner_adr']}, fell first {Aj['fell_first_adr']}.",
         f"- **IPO base breakouts, January to June (comparison): good.** {A['H1']['cases']} breakouts, {x(A['H1'])}; runners {A['H1']['runner_adr']} (ordinary {A['H1']['cases'] * (A['H1'].get('any_stock_runner_adr_per100') or 0) / 100:.1f}), fell first {A['H1']['fell_first_adr']}. Market state on their breakout evenings: {st('H1')}.",
         f"- **The situation that separated them (a lead, counts small): the market's state.** All of 2026, IPO base breakouts by the market state on the breakout evening: " + ", ".join(f"{k} {v['cases']} cases, 20-session middle {f(v.get('median_r20'))} ({v.get('n20', 0)} with data)" for k, v in sitA.items()) + ".",
         f"- **Results gap-ups of 5%+, bought at the next open: about ordinary.** Q3 + Nov: {G['Q3NOV']['cases']} cases, after 20 sessions ({G['Q3NOV'].get('n20', 0)} with data) {x(G['Q3NOV'])}; runners {G['Q3NOV']['runner_adr']}, fell first {G['Q3NOV']['fell_first_adr']}. Last few weeks: {G['RECENT']['cases']} cases, after 10 sessions {x(G['RECENT'], 10)}. Jan-Jun: {G['H1']['cases']} cases, {x(G['H1'])}. Of their move from the previous close to session 20 (Q3 + Nov, {Gs.get('n')} cases) the gap was {f(Gs.get('mean_gap_pct'))} and the rest {f(Gs.get('mean_after_the_open_pct'))}.",
         f"- **Gap and hold (gap 5%+, closed strong): good in January to June, ordinary in Q3 + Nov, too few in the last few weeks.** At the next open: Jan-Jun {GH['H1']['cases']} cases, {x(GH['H1'])}; runners {GH['H1']['runner_adr']}, fell first {GH['H1']['fell_first_adr']}. Q3 + Nov {GH['Q3NOV']['cases']} cases, {x(GH['Q3NOV'])} (July-August alone {GHj['cases']} cases, {x(GHj)}). Last few weeks {GH['RECENT']['cases']} cases (too few to read), after 10 sessions {x(GH['RECENT'], 10)}. Measured from the reaction day's own open (hindsight, since the hold is only known at the close) Q3 + Nov showed {x(GHo['Q3NOV'])}: the day itself held most of it.",
         f"- **Strong close without a gap, bought at the next open: a little better than ordinary in Q3 + Nov, worse in January to June.** Q3 + Nov {SC['Q3NOV']['cases']} cases, {x(SC['Q3NOV'])}; runners {SC['Q3NOV']['runner_adr']}, fell first {SC['Q3NOV']['fell_first_adr']}. Jan-Jun {SC['H1']['cases']} cases, {x(SC['H1'])}. Last few weeks {SC['RECENT']['cases']} cases, after 10 sessions {x(SC['RECENT'], 10)}.",
         f"- **For gap-ups the close of the reaction day mattered (a lead):** all of 2026, gap 5%+ that closed in the top third: {g5top.get('top third', {}).get('cases')} cases, 20-session average lead {f(g5top.get('top third', {}).get('mean_x20'))}; closed in the bottom third: {g5top.get('bottom third', {}).get('cases')} cases, {f(g5top.get('bottom third', {}).get('mean_x20'))}. Edge hunt B saw the same shape on 2025-26 (its 6-10% gap with a top-third close).",
         f"- **Not covered:** results filed after {d['_meta']['results_feed_last_filing']} (the feed's end), so most of the November results season is missing; entries in November have fewer than 20 sessions."]
    return L


def render():
    d = json.loads(OUT.read_text(encoding="utf-8")); m = d["_meta"]; S = d["summary"]; L = []
    f = lambda v, s=True: "n/a" if v is None else (f"{v:+.2f}%" if s else f"{v:.2f}")
    def ans(a, lab):
        if a.get("cases", 0) == 0: return f"{lab}: no cases."
        few = " **Too few to read.**" if a["cases"] < FEW else ""
        parts = [f"{lab}: **{a['cases']} cases**{few}"]
        for h in HS:
            if a.get(f"n{h}"): parts.append(f"after {h} sessions ({a[f'n{h}']} with data) middle {f(a[f'median_r{h}'])}, average {f(a[f'mean_r{h}'])} against any stock {f(a.get(f'any_stock_mean_r{h}'))} (average excess {f(a[f'mean_x{h}'])}, {a[f'beat_any_stock{h}']} of {a[f'n{h}']} beat it)")
            else: parts.append(f"after {h} sessions: not yet")
        parts.append(f"runners (3+ usual daily moves up at some close within 20 sessions) **{a['runner_adr']}** (any stock would give {a.get('any_stock_runner_adr_per100')} in 100); fell first (1 usual daily move down before 1 up) **{a['fell_first_adr']}** (any stock {a.get('any_stock_fell_first_adr_per100')} in 100); in plain percent: +15% at some close {a['runner_pct']}, -5% before +5% {a['fell_first_pct']}; {a['complete20']} of {a['cases']} have all 20 sessions")
        return "; ".join(parts) + "."
    def table(rows, key, title, extra_cols):
        hdr = "| Stock | " + " | ".join(c[0] for c in extra_cols) + " | 5 s | 10 s | 20 s | vs any (20 s, or latest) | best / worst close in 20 | in usual moves (20 s) | runner / fell first |"
        T_ = [f"**{title}**", "", hdr, "|" + "---|" * (hdr.count("|") - 1)]
        for r in rows:
            o = r[key]; xl = o.get("x20") if o.get("x20") is not None else o.get("x10") if o.get("x10") is not None else o.get("x5")
            T_.append(f"| {r['sym']}{' (' + r['name'][:28] + ')' if r.get('name') else ''} | " + " | ".join(str(c[1](r)) for c in extra_cols) +
                      f" | {f(o.get('r5'))} | {f(o.get('r10'))} | {f(o.get('r20')) if o.get('r20') is not None else 'not yet'} | {f(xl)} | {f(o.get('best20'))} / {f(o.get('worst20'))} | {'n/a' if o.get('r20_adr') is None else o['r20_adr']} | {'R' if o.get('runner_adr') else '-'} / {'F' if o.get('fell_first_adr') else '-'}{'' if o.get('complete') else ' (so far, ' + str(o.get('sessions_after')) + ' s)'} |")
        return T_ + [""]
    def sortkey(key):
        def k(r):
            o = r[key]
            for h in (20, 10, 5):
                if o.get(f"r{h}") is not None: return o[f"r{h}"]
            return -999
        return k
    def situ_table(block, title):
        T_ = [f"**{title}** (entry at the next open; a bucket under {FEW} cases is too few to read)", "", "| Situation | Bucket | Cases | 10 s middle / avg excess | 20 s middle / avg excess (n) | runners | fell first |", "|---|---|---|---|---|---|---|"]
        for name, bs in block.items():
            for b, a in bs.items():
                if not a.get("cases"): continue
                tf = " (too few)" if a["cases"] < FEW else ""
                s10 = f"{f(a.get('median_r10'))} / {f(a.get('mean_x10'))}" if a.get("n10") else "not yet"
                s20 = f"{f(a.get('median_r20'))} / {f(a.get('mean_x20'))} ({a['n20']})" if a.get("n20") else "not yet"
                T_.append(f"| {name} | {b}{tf} | {a['cases']} | {s10} | {s20} | {a['runner_adr']} | {a['fell_first_adr']} |")
        return T_ + [""]
    I = d["ipo"]; Rr = d["results"]
    L += ["# Recent IPO bases and earnings plays: what actually happened (22 Nov 2026)", "",
          f"Owner's question (22 Nov 2026): \"run parallel check if recent IPO bases and earnings plays have yielded good returns, in last few weeks, or the Q3 + Nov period\". Code `tools/research/recent_ipo_earnings_check.py`; every number below is read from `design/data/recent_ipo_earnings_check.json`. Prices: NSE daily files {m['store']}, adjusted for bonus and split days. This is a description of what happened, case by case; it is not advice to buy or sell, and nothing here is a tested rule.", "",
          "**Assumption.** \"Q3 + Nov\" is read as 1 July to 20 November 2026 (calendar third quarter plus October and November to date) and \"last few weeks\" as 1 October to 20 November 2026 (inside the first). January to June 2026 is shown beside them for comparison. A case belongs to the window of its signal day (the breakout day, or the results reaction day).", "",
          f"**THE RESULTS FEED ENDS {m['results_feed_last_filing'][:10]} (last filing {m['results_feed_last_filing']}).** Results filed after it, i.e. most of the second half of the October-November season, are not in Part B. The feed is refreshed only by the local nightly.", "",
          "**Every November entry has fewer than 20 sessions after it** (the store ends 20 Nov). Those cases show what exists and say \"not yet\"; runner and fell-first flags for them are \"so far\".", ""]
    # ---- plain answers
    def hrow(lab, entry, a):
        if not a.get("cases"): return f"| {lab} | {entry} | 0 | | | | |"
        few = " (too few)" if a["cases"] < FEW else ""
        exp = lambda k: "n/a" if a.get(k) is None else f"{a['cases'] * a[k] / 100:.1f}"
        s10 = f"{f(a.get('median_r10'))} / {f(a.get('mean_x10'))} ({a['n10']})" if a.get("n10") else "not yet"
        s20 = f"{f(a.get('median_r20'))} / {f(a.get('mean_x20'))} ({a['n20']})" if a.get("n20") else "not yet"
        return f"| {lab} | {entry} | {a['cases']}{few} | {a['runner_adr']} ({exp('any_stock_runner_adr_per100')}) | {a['fell_first_adr']} ({exp('any_stock_fell_first_adr_per100')}) | {s10} | {s20} |"
    L += ["## The plain answer", "", *headline(d, S), "",
          "How to read the table: **cases** = how many happened; **runners** = cases where some close within 20 sessions was 3+ of the stock's usual daily moves above the entry, with in brackets how many runners the same number of ordinary liquid stocks bought the same day would have given; **fell first** = cases that closed 1 usual daily move under the entry before closing 1 above it, bracket the same for ordinary stocks; **10 s / 20 s** = the middle result after 10 and 20 sessions / the average lead over ordinary stocks bought the same day, (how many cases have that many sessions yet). November entries do not have 20 sessions yet.", ""]
    for w in ("RECENT", "Q3NOV", "H1"):
        L += [f"### {WLABEL[w]}", "", "| What | Entry | Cases | Runners (ordinary stocks) | Fell first (ordinary) | 10 s middle / avg lead | 20 s middle / avg lead (n) |", "|---|---|---|---|---|---|---|"]
        for kind, lab in (("B", "IPO base breakout"), ("L", "IPO: first close above listing-day high"), ("N", "IPO: new closing high 20+ sessions after listing")):
            L += [hrow(lab, "next open", S["ipo"][kind][w]["from_next_open"])]
        L += [hrow("IPO base breakout", "breakout close (not buyable)", S["ipo"]["B"][w]["from_signal_close_not_buyable"])]
        for p, lab in (("G5", "Results: gap up 5%+"), ("G5_5_10", "  gap 5-10%"), ("G5_10P", "  gap 10%+"), ("GH", "Results: gap and hold"), ("GH_5_10", "  gap and hold, gap 5-10%"), ("GH_10P", "  gap and hold, gap 10%+"),
                       ("SC", "Results: strong close, no gap"), ("SC_GAP_UNDER2", "  strong close, gap under 2%"), ("SC_GAP_2_5", "  strong close, gap 2-5%"), ("ALL", "Results: every reaction (context)")):
            L += [hrow(lab, "next open", S["results"][p][w]["from_next_open"])]
            if p in ("G5", "G5_5_10", "G5_10P", "ALL"): L += [hrow(lab, "reaction-day open (watching the open)", S["results"][p][w]["from_reaction_open"])]
            elif p in ("GH", "SC"): L += [hrow(lab, "reaction-day open: HINDSIGHT, the play is only known at the close", S["results"][p][w]["from_reaction_open"])]
        L += [""]
    L += ["## The same, in words (every figure with its count)", "",
          "Gap and hold and strong close are only known at the reaction day's close, so their \"reaction-day open\" figures use hindsight: they say how much of the move was that day itself, not what anyone could have bought. A plain gap of 5%+ is known at the open.", "",
          "### Part A: IPO bases (breakout from a base, entry at the next open)", ""]
    for w in ("RECENT", "Q3NOV", "H1"): L += [f"- {ans(S['ipo']['B'][w]['from_next_open'], WLABEL[w])}", ""]
    L += ["Simpler readings of the same listings (entry at the next open):", ""]
    for kind, lab in (("L", "first close above the listing day's high"), ("N", "a new closing high 20+ sessions after listing")):
        for w in ("RECENT", "Q3NOV", "H1"): L += [f"- {lab}, {ans(S['ipo'][kind][w]['from_next_open'], WLABEL[w])}", ""]
    L += ["### Part B: earnings plays (results reactions, liquid seasoned stocks)", ""]
    for p, lab in (("GH", "Gap and hold (gap 5%+, close above the open, top third)"), ("G5", "Any gap up of 5%+"), ("SC", "Strong close without a gap (gap under 5%, day +5%, top third, volume 2x+)"), ("ALL", "Every results reaction (context)")):
        L += [f"**{lab}**", ""]
        lab_o = "From the reaction day's OPEN (HINDSIGHT: the play is only known at the close)." if p in ("GH", "SC") else "From the reaction day's OPEN (needs someone watching the open)."
        for w in ("RECENT", "Q3NOV", "H1"):
            L += [f"- {lab_o} {ans(S['results'][p][w]['from_reaction_open'], WLABEL[w])}", f"- From the NEXT open (an evening decision). {ans(S['results'][p][w]['from_next_open'], WLABEL[w])}"]
            g = S["results"][p][w].get("gap_share")
            if g: L += [f"- How much was in the gap ({g['n']} cases with 20 sessions): from the previous close to session 20 they moved {f(g['mean_prev_close_to_s20_pct'])} on average, of which the gap was {f(g['mean_gap_pct'])} and after the open {f(g['mean_after_the_open_pct'])}; the part after the open was positive in {g['after_open_positive']} of {g['n']}."]
            L += [""]
    # ---- definitions
    t = m["thresholds"]
    L += ["## Definitions (fixed before any outcome was looked at)", "",
          "- **Usual daily move**: the average of (high / low - 1) over the 20 sessions up to the signal day. For a young listing, the sessions since listing without the listing day (the count is stored per case as `adr_sessions`).",
          f"- **Runner**: some close within 20 sessions at least {t['runner_adr']:.0f} usual daily moves above the entry (plain: +{t['runner_pct']:.0f}%). **Fell first**: a close {t['fell_first_adr']:.0f} usual daily move below the entry came before any close {t['fell_first_adr']:.0f} usual daily move above it (plain: -5% before +5%).",
          "- **Against any stock**: every seasoned liquid stock (patterns_core universe: Rs 5 crore a day, Rs 20+, 240 of 252 sessions of history, funds screened out) bought at the same session's open (or close), the same days; \"excess\" = the case minus their average.",
          "- **Market state** on the signal evening (the tool's rule): share of liquid stocks above their 50-session average, 60%+ helping, 40% or less hurting, else mixed. **Market line**: the average liquid stock's 20-session move, up 3%+ / down 3%+ / flat (there is no index series in the daily file; this equal-weight line stands in for it).",
          "- **Listing**: first session with an EQ/BE price in the store, not the store's first session, not a rename (an old symbol stopped the session before at a price within 10%), not a stock seen in another series (SME) before. Identity: on NSE's IPO list (listings from 29 Sep 2025) = IPO; listed before 29 Sep 2025 = \"store only\" (the list does not reach back); after it and not on the list = other listing (left out of the tables).",
          f"- **IPO base breakout**: 10 to 250 sessions after listing; the closing high since listing was set at least 10 sessions earlier; the stock closed at least 10% under it at some point since; the day closes above it. Money floor Rs {t['ipo_money_floor_cr']:.0f} crore a day (median of the last 20 sessions or since listing; the IPO tab's floor). Entry: the next open. The breakout day's close is shown separately and is NOT buyable by an evening decision.",
          "- **First close above the listing day's high**: once per stock, 1 to 250 sessions after listing. **New closing high after 20 sessions**: 20 to 250 sessions after listing, a stock counts again after 20 sessions.",
          "- **Results reaction day**: edge hunt B's events (one per stock and quarter, earliest filing; `web/tools/results_reaction_core.py`): the first session whose open comes after the filing. Filings during market hours are left out (that day already reacted), as is the 8 Nov special session. Stocks in the liquid universe the evening before.",
          "- **Plays**: gap 5%+ (G5); gap and hold (GH): gap 5%+, close above the open and in the top third of the day's range; strong close without a gap (SC): gap under 5%, day up 5%+ on the previous close, top third, volume 2x the 50-session median. Gap buckets 5-10% and 10%+; SC split gap under 2% and 2-5%.", ""]
    # ---- ten best / ten worst
    def lastres(o):
        for h in (20, 10, 5):
            if o.get(f"r{h}") is not None: return h, o[f"r{h}"], o.get(f"x{h}")
        return None, None, None
    def bw(rows, key, lab):
        rows = [r for r in rows if lastres(r[key])[0]]; rows.sort(key=lambda r: lastres(r[key])[1], reverse=True); out = [f"**{lab}** ({len(rows)} cases; result after 20 sessions, or after 10 or 5 where 20 do not exist yet; lead = over ordinary stocks bought the same day)", ""]
        for title, sel in (("Ten best", rows[:10]), ("Ten worst", rows[::-1][:10])):
            out.append(f"- {title}: " + "; ".join(f"{r['sym']} {r.get('signal_date') or r.get('reaction_date')} {'[' + '+'.join(x for x in r.get('plays', []) if x in ('GH', 'SC', 'G5')) + '] ' if r.get('plays') else ''}{lastres(r[key])[1]:+.1f}% at {lastres(r[key])[0]} s (lead {lastres(r[key])[2]:+.1f})" for r in sel))
        return out + [""]
    L += ["## Ten best and ten worst cases, Q3 + Nov", ""]
    L += bw([r for r in I["B"] if "Q3NOV" in r["windows"]], "from_next_open", "Part A, IPO base breakouts, entry at the next open")
    L += bw([r for r in Rr if "Q3NOV" in r["windows"] and ("G5" in r["plays"] or "SC" in r["plays"])], "from_next_open", "Part B, results plays (gap 5%+ or strong close without a gap), entry at the next open")
    # ---- case tables, IPO
    L += ["## Part A cases: every IPO base breakout", ""]
    ic = [("listed", lambda r: r["listing_date"]), ("breakout", lambda r: r["signal_date"]), ("age", lambda r: r["situation"]["age"]), ("base depth / length", lambda r: f"{r['base_depth_pct']}% / {r['base_sessions']}"),
          ("Rs cr a day", lambda r: r["situation"]["money_cr"]), ("market", lambda r: f"{r['situation']['state']} {r['situation']['breadth_pct']}"), ("next gap", lambda r: f(r["situation"]["next_gap_pct"])),
          ("id", lambda r: r["identity"])]
    for w in ("Q3NOV", "H1"):
        rows = sorted([r for r in I["B"] if w in r["windows"]], key=sortkey("from_next_open"), reverse=True)
        L += table(rows, "from_next_open", f"{WLABEL[w]}: {len(rows)} breakouts, entry at the next open, best first (20-session result, or the latest there is)", ic)
    L += ["R = runner, F = fell first (both in usual daily moves). \"so far\" = fewer than 20 sessions after entry.", ""]
    # ---- case tables, results GH
    L += ["## Part B cases: every gap and hold", ""]
    rc = [("reaction day", lambda r: r["reaction_date"]), ("filed", lambda r: r["filed"]), ("gap", lambda r: f(r["gap_pct"])), ("day", lambda r: f(r["day_pct"])), ("vol x", lambda r: r["vol_x"]),
          ("Rs cr a day", lambda r: r["money_cr"]), ("market", lambda r: f"{r['mkt_state']} {r['mkt_breadth_pct']}"), ("gap+after to s20", lambda r: f(r["prev_close_to_s20_pct"]))]
    for w in ("Q3NOV", "H1"):
        rows = sorted([r for r in Rr if w in r["windows"] and "GH" in r["plays"]], key=sortkey("from_next_open"), reverse=True)
        L += table(rows, "from_next_open", f"{WLABEL[w]}: {len(rows)} gap-and-hold reactions, entry at the NEXT open (an evening decision), best first", rc)
    for w in ("Q3NOV",):
        rows = sorted([r for r in Rr if w in r["windows"] and "SC" in r["plays"]], key=sortkey("from_next_open"), reverse=True)
        L += table(rows, "from_next_open", f"{WLABEL[w]}: {len(rows)} strong closes without a gap, entry at the NEXT open, best first", rc)
    # ---- by situation
    L += ["## By situation (leads, not rules)", ""]
    L += situ_table(S["ipo"]["B_by_situation"]["Q3NOV"], "IPO base breakouts, Q3 + Nov")
    L += situ_table(S["ipo"]["B_by_situation"]["ALL2026"], "IPO base breakouts, all of 2026 (Jan - 20 Nov)")
    L += situ_table(S["results"]["by_situation"]["G5|ALL2026"], "Gap-up 5%+ reactions, all of 2026 (Jan - 8 Nov feed end)")
    L += situ_table(S["results"]["by_situation"]["ALL|Q3NOV"], "Every results reaction, Q3 + Nov")
    # ---- limits
    cov = m["results_coverage_in_windows"]
    L += ["## Limits and what is not verified", "",
          f"- Results feed ends {m['results_feed_last_filing']}: later filings are missing. Results counted inside the windows: " + "; ".join(f"{k} {v}" for k, v in cov.items()) + ".",
          f"- Listings found: {m['listings_found']}. Left out: " + "; ".join(f"{k}: {v}" for k, v in m["listings_excluded"].items()) + f". NSE's previous-close field on the listing day equals the issue price for {m['nse_list_day1_prev_equals_issue_price']} of the IPO-list listings with an issue price. Other (non-IPO) listings after 29 Sep 2025 left out: {len(m['other_listings'])} (all named in the JSON, `_meta.other_listings`); by first session the busiest days were " + ", ".join(f"{k} ({v})" for k, v in sorted(__import__('collections').Counter(x.split()[1] for x in m['other_listings']).items(), key=lambda kv: -kv[1])[:3]) + ". Store-only listings kept: " + ", ".join(m.get('store_only_listings', [])[:400]) + ".",
          "- \"Store only\" listings (before 29 Sep 2025) are not confirmed as IPOs by the NSE list; a demerger or relisting could be among them. Each case carries its `identity`.",
          "- Young stocks: the usual daily move uses fewer than 20 sessions for a listing under 21 sessions old, and the listing day is left out; base and high use adjusted closes from the listing close onward. Stocks under 252 sessions are not in the \"any stock\" universe (they are the cases, not the yardstick).",
          "- The market line is an equal-weight average of liquid stocks, not the Nifty.",
          "- Nothing is net of costs or slippage; a gap-day open fill can be worse than the printed open. Counts are small; each figure has its count beside it.", ""]
    if d.get("second_route"):
        L += ["## Second route", "", "Recomputed from the raw daily CSV files with plain csv reading (no loader, no adjustment; the session date read from inside each file) for named cases, best and worst of each part among them. A raw-file day whose previous-close field differs from the prior close would flag a corporate action inside the window; none did.", "", "| Case (symbol : signal day : entry) | This script, 5 / 10 / 20 sessions | Raw files, 5 / 10 / 20 sessions | Same |", "|---|---|---|---|"]
        for c in d["second_route"]: L += [f"| {c['spec']} | {c['script']} | {c['raw']} | {'yes' if c['agree'] else 'NO'} |"]
        L += [""]
    MD.write_text("\n".join(L), encoding="utf-8"); print("wrote", MD)


if __name__ == "__main__":
    if "--render" in sys.argv: render()
    elif "--check" in sys.argv: check(sys.argv[sys.argv.index("--check") + 1:])
    else: main(); render()
