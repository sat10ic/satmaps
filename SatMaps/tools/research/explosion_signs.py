#!/usr/bin/env python3
"""Explosion signs (14 Nov 2026). Owner: "you're not finding asymmetric return potential, just generic leaders... On a daily basis, good
stocks hit UC... need to spot their signs." The target is the explosive day itself (inferred upper circuit at the 20% or 10% band, or a
10%+ close-to-close day). Questions: (1) how many such days, of what kind; (2) what the stock showed on the evening before (signs A-H,
fixed bins); (3) eight pre-registered stacks and one learned score (fitted on the first 60% of signal days, scored on the last 40%);
(4) can a buy-stop placed that evening above the day's high capture them with a small defined risk (both entry-day bounds, against a
control of the same order on every universe stock). Definitions: web/tools/explosion_core.py (fixed in the orchestrator's brief before
any result was seen). Writes design/data/explosion_signs.json. Usage: BHAV=<folder> python3 tools/research/explosion_signs.py
"""
import hashlib, json, os, sys, time, warnings
from datetime import datetime, timezone, timedelta
from pathlib import Path
import numpy as np
ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "web" / "tools"))
from stalk_core import load_panel, score_day, DATA
import asym_core as A
import explosion_core as X
warnings.simplefilter("ignore", RuntimeWarning)

T_SIG0 = 125            # first signal evening (the store starts 125 sessions before it, as in winners_polymorphic.py)
T_U0 = 62               # first session score_day can score (universe, hot-tape counts)
T_CAP0 = 65             # first evening with a control order (placebo needs outcomes 60 sessions before a signal)
PLACEBO_SHIFT = 60
SPLIT = 0.6
N_DRAWS = 200
TOPK = 20
MIN_BIN_N_FOR_D = 300
PRIMARY = ("pess", "HALF3_TRAIL")
RISK_EDGES = [0, 2, 3, 4, 5, 6.5, 9, 12, 1e9]      # risk % bins for the risk-matched control (diagnostic; needs 3+ control trades in the day's bin)
SIGN_WORDS = {
    "n10_250": "days of +10% or more in the prior 250 sessions", "n10_60": "days of +10% or more in the prior 60 sessions", "nuc_250": "inferred upper-circuit closes (5/10/20 bands) in the prior 250 sessions",
    "since10": "sessions since its last +10% day (counted to the next session)", "adr": "normal daily range % (20-session average of high/low)", "price": "raw price, Rs",
    "turnover": "20-session median turnover, Rs crore", "young": "listed within 120 sessions", "below20": "normal days under the prior 20-session high",
    "from_hi250": "% under the 250-session high", "above50": "close against its 50-day average", "rs63": "63-session strength rank (percentile)", "ret5": "5-session move %",
    "ret20": "20-session move %", "coil3": "3-day span in normal days", "nr7": "today's range the narrowest of the last 7", "inside": "inside day",
    "vol_x": "today's volume / 50-session median", "vol3_x": "last 3 sessions' average volume / 50-session median", "spread5": "spread of the last 5 closes in normal days (thirds of that evening's universe)",
    "deliv_z": "delivered quantity today, z-score of the log against its prior 20 sessions", "accum10": "up-closes on heavy delivery (z above 1) in the last 10 sessions",
    "ticket_x": "rupees per trade, last 5 sessions / prior 55", "cir": "close position in today's range (0 low, 1 high)", "today_adr": "today's move in normal days",
    "pocket": "pocket pivot today (up day, volume above every down day's volume of the prior 10 sessions)", "upstreak": "consecutive up closes",
    "ret_today": "today's return %", "uc_today": "today was an inferred upper-circuit close", "top5_2x": "today closed in the top 5% of its range on 2x+ volume",
    "theme_up5_other": "other members of its theme up 5%+ today", "theme_expl_other": "other members of its theme that were an EXPLOSION today", "theme5d": "theme's 5-session move over the market's, points",
    "since10_split": "sessions since its last +10% day, 'today' split out (display only; the learned score does not use either version)",
    "results_v1": "results filed after the close on t, by midnight (strict)", "results_v2": "results filed after the close on t or on a non-trading day before t+1",
    "results_v3": "results filing dated before t+1, first reaction t+1 (every flag; includes filings stamped earlier)",
    "state": "market state today", "hot_tape": "today's EXPLOSION count in the top quarter of the last 60 sessions", "results": "results calendar (NSE financial-results filings)"}
RES_VERSIONS = {"results_v1": "(i) results filed on evening t after the 15:30 close and by midnight IST",
                "results_v2": "(ii) version (i) plus results filed on a non-trading day between t and t+1",
                "results_v3": "(iii) every results filing dated before t+1 whose first reaction session is t+1 (public before t+1's open)"}
RES_LABELS = ["reaction day is t+1, filing dated before t+1 (= version iii)", "due within the next 3 sessions, not filed by tonight", "reaction day was today", "reaction day 1-3 sessions ago", "none within 3 sessions"]


def md5_list(xs): return hashlib.md5("\n".join(sorted(xs)).encode()).hexdigest()


def r4(x):
    return None if x is None or not np.isfinite(x) else round(float(x), 4)


def boot_ratio(hl, nl, hb, nb, n=2000, block=10, seed=11):
    """90% range of lift = (sum hl / sum nl) / (sum hb / sum nb), 10-session block bootstrap over days in order"""
    hl, nl, hb, nb = (np.asarray(x, float) for x in (hl, nl, hb, nb)); D = hl.size
    if D < 2 * block or nl.sum() == 0: return None
    rng = np.random.default_rng(seed); nbk = int(np.ceil(D / block))
    st = rng.integers(0, D - block + 1, size=(n, nbk)); idx = (st[:, :, None] + np.arange(block)[None, None, :]).reshape(n, -1)[:, :D]
    with np.errstate(all="ignore"):
        lift = (hl[idx].sum(1) / nl[idx].sum(1)) / (hb[idx].sum(1) / nb[idx].sum(1))
    lo, hi = np.nanpercentile(lift, [5, 95])
    return {"lift": r4((hl.sum() / nl.sum()) / (hb.sum() / nb.sum())), "lo": r4(lo), "hi": r4(hi)}


def runs_of(states):
    out = []
    for s in states:
        if not out or out[-1][0] != s: out.append([s, 0])
        out[-1][1] += 1
    return out


def results_calendar(P):
    """T x N code (0..4, RES_LABELS) from design/data/feeds/ep_earnings_merged.jsonl. Reaction session = the filing session for timing Pre /
    During, else the first session after the filing day. 'Due' uses the ACTUAL filing date as a stand-in for the board-meeting date the
    company must announce beforehand (SEBI LODR reg. 29: at least two working days ahead for results): see the honesty block."""
    path = DATA / "feeds" / "ep_earnings_merged.jsonl"; T, N = P.T, P.N
    code = np.full((T, N), 4, int); dates = np.array(P.dates); idx = {s: j for j, s in enumerate(P.syms)}; used = 0; seen = set()
    tcls = np.full((T, N), -1, int); src_ep = np.zeros((T, N), bool); fsess = {}
    IST = timezone(timedelta(hours=5, minutes=30))
    if not path.exists(): return code, {"file": None}, tcls, src_ep, fsess
    fds = []
    for line in open(path, encoding="utf-8"):
        r = json.loads(line); s, fd, tm = r.get("symbol"), r.get("filing_day"), r.get("timing"); ts = r.get("event_ts")
        if not s or not fd or s not in idx or (s, fd) in seen: continue
        seen.add((s, fd)); fds.append(fd)
        if fd < dates[0] or fd > dates[-1]: continue
        k = int(np.searchsorted(dates, fd, side="left"))       # first session on or after the filing day
        if k < T and dates[k] == fd and tm not in ("Pre", "During"): k += 1
        if k >= T: continue
        j = idx[s]; known = fd < dates[k]; used += 1
        fsess.setdefault(j, []).append(int(np.searchsorted(dates, fd, side="left")))      # filing session = first session on/after the filing date
        if known and k - 1 >= 0:
            # timestamp class of the evening-of-t flag (k-1 = t): 0 = filed on t after 15:30 IST, 1 = filed on a non-trading day between t and t+1, 2 = other
            t_ = k - 1; c_ = 2
            if ts:
                dt = datetime.fromtimestamp(ts / 1000, IST); ds = dt.strftime("%Y-%m-%d"); hm = dt.hour * 60 + dt.minute
                if ds == dates[t_] and hm > 930: c_ = 0
                elif dates[t_] < ds < dates[k]: c_ = 1
            tcls[t_, j] = c_; src_ep[t_, j] = (r.get("source") == "earningspulse")
        for t, c in ((k - 3, 1), (k - 2, 1), (k - 1, 0 if known else 1), (k, 2), (k + 1, 3), (k + 2, 3), (k + 3, 3)):
            if 0 <= t < T: code[t, j] = min(code[t, j], c)
    fds = sorted(fds)
    return code, {"file": "design/data/feeds/ep_earnings_merged.jsonl", "filings_matched_to_panel_symbols": len(seen), "filings_inside_store": used, "first_filing": fds[0] if fds else None, "last_filing": fds[-1] if fds else None}, tcls, src_ep, fsess


def catalyst_inventory():
    """what dates a catalyst per stock, and its coverage (report only)"""
    out = {}
    def span(path, key):
        p = DATA / path
        if not p.exists(): return None
        ds = []; n = 0; cats = {}
        for line in open(p, encoding="utf-8"):
            r = json.loads(line); n += 1; d = r.get(key)
            if d: ds.append(d[:10])
            c = r.get("category") or r.get("kind")
            if c: cats[c] = cats.get(c, 0) + 1
        ds.sort(); months = {}
        for d in ds:
            if d >= "2024-12": months[d[:7]] = months.get(d[:7], 0) + 1
        return {"rows": n, "first": ds[0] if ds else None, "last": ds[-1] if ds else None, "rows_by_month_from_2024_12": months,
                "top_categories": dict(sorted(cats.items(), key=lambda kv: -kv[1])[:8]) if len(cats) > 1 else None}
    out["ep_earnings_merged.jsonl (results filings: NSE announcements + earningspulse)"] = span("feeds/ep_earnings_merged.jsonl", "filing_day")
    out["ep_earnings.jsonl (earningspulse page dump)"] = span("ep_earnings.jsonl", "filing_day")
    out["announcements.jsonl (NSE announcements + board-meeting intimations)"] = span("feeds/announcements.jsonl", "date")
    out["deals.jsonl (bulk / block deals)"] = span("feeds/deals.jsonl", "date")
    out["insider.jsonl (insider trades, by filing date)"] = span("feeds/insider.jsonl", "filed_date")
    out["corp_actions.jsonl (current snapshot, by ex-date)"] = span("feeds/corp_actions.jsonl", "ex_date")
    return out


def main():
    t0 = time.time()
    ac_path = ROOT / "web" / "tools" / "asym_core.py"
    P = load_panel(); T, N = P.T, P.N
    ev = X.events(P); Xc = X.precompute(P, ev); Po = X.OptPanel(P)
    fundmask = A.fund_symbol_mask(P); excluded = [s for s, m in zip(P.syms, fundmask) if m]
    print(f"panel {T}x{N} {P.dates[0]}..{P.dates[-1]}; fund screen excludes {len(excluded)} md5 {md5_list(excluded)} ({time.time()-t0:.0f}s)")
    res_code, res_info, res_tcls, res_ep, res_fsess = results_calendar(P)

    # ---- universes and day-level counts
    SS, UU = {}, {}
    nexp = np.full(T, np.nan); n_fundlike = 0; n_liq = 0
    for t in range(T_U0, T):
        S = score_day(P, t)
        if S is None: continue
        U = X.universe_mask(P, t, S); UU[t] = U
        SS[t] = {k: S[k] for k in ("adr", "below", "rs", "coil", "nr7", "inside", "state", "liq")}
        nexp[t] = (ev["expl"][t] & U).sum()
        if t >= T_SIG0: n_liq += int(S["liq"].sum()); n_fundlike += int((S["liq"] & ~U).sum())
    hot = np.full(T, np.nan)
    for t in range(T_U0 + 59, T):
        w = nexp[t - 59:t + 1]
        if np.isfinite(w).all(): hot[t] = float(nexp[t] >= np.quantile(w, 0.75))
    print(f"universes done ({time.time()-t0:.0f}s)")

    # ---- rows: one per (evening t, universe stock j)
    cols = {k: [] for k in ("t", "j", "valid1", "y1", "yrm", "y3", "v3", "uc5n", "shape1", "locked1", "gap1", "big", "state",
                            "placed", "filled", "skip", "expl_d", "close5", "risk", "full", "res", "res_tcls", "res_ep", "day_r",
                            "hit3_p", "hit5_p", "hit3_o", "hit5_o", "gross_p_H", "saved")}
    for ex in X.EXITS:
        for b in ("p", "o"): cols[f"net_{b}_{ex}"] = []
    feats = {k: [] for k in X.SIGNS}; stk = {k: [] for k in X.STACK_NAMES}
    excl_next = 0; excl_next_sig = 0
    for t in range(T_CAP0, T - 1):
        if t not in UU: continue
        U = UU[t]; js = np.where(U)[0]; n = js.size; d = t + 1; S = SS[t]
        cols["t"].append(np.full(n, t)); cols["j"].append(js)
        v1 = ev["valid"][d, js]; cols["valid1"].append(v1)
        if t >= T_SIG0: excl_next_sig += int((~v1).sum())
        e1 = ev["expl"][d, js] & v1; cols["y1"].append(e1)
        cols["yrm"].append(e1 & np.isin(ev["shape"][d, js], (0, 1)))
        v3 = (t + 3 <= T - 1); cols["v3"].append(np.full(n, v3))
        cols["y3"].append((ev["expl"][d:min(T, t + 4)][:, js] & ev["valid"][d:min(T, t + 4)][:, js]).any(axis=0))
        cols["uc5n"].append((ev["uc"][d, js] == 5) & v1)
        cols["shape1"].append(ev["shape"][d, js]); cols["locked1"].append(ev["locked"][d, js]); cols["gap1"].append(ev["gap"][d, js])
        with np.errstate(invalid="ignore"):
            cols["big"].append(np.nanmedian(P.TO[t - 19:t + 1, js], axis=0) >= X.LARGE_TO_LAKH)
        cols["state"].append(np.full(n, X.STATES.index(S["state"])))
        cols["res"].append(res_code[t, js]); cols["res_tcls"].append(res_tcls[t, js]); cols["res_ep"].append(res_ep[t, js])
        # buy-stop
        trig, stop, ok = X.order(P.AH[t, js], P.AL[t, js], S["adr"][js])
        fl, entry, skip = X.fill(P.AO[d, js], P.AH[d, js], P.AL[d, js], P.AC[d, js], trig)
        fl = fl & ok
        cols["placed"].append(ok); cols["filled"].append(fl); cols["skip"].append(skip & fl)
        with np.errstate(invalid="ignore"):
            cols["expl_d"].append(ev["expl"][d, js] & fl); cols["close5"].append(fl & (P.AC[d, js] >= 1.05 * entry))
            cols["risk"].append(np.where(fl, (entry - stop) / entry * 100, np.nan))
            cols["day_r"].append(np.where(fl, (P.AC[d, js] - entry) / (entry - stop), np.nan))       # fill-day R: the fill day's close against the entry
        cols["full"].append(np.full(n, t + A.HORIZON <= T - 1))
        z = {k: np.full(n, np.nan) for k in ("hit3_p", "hit5_p", "hit3_o", "hit5_o", "gross_p_H", "saved")}
        for ex in X.EXITS:
            for b in ("p", "o"): z[f"net_{b}_{ex}"] = np.full(n, np.nan)
        fi = np.where(fl)[0]
        if fi.size:
            out = X.capture(P, Po, d, js[fi], entry[fi], stop[fi])
            z["hit3_p"][fi] = out["pess"]["hit3"]; z["hit5_p"][fi] = out["pess"]["hit5"]; z["hit3_o"][fi] = out["opt"]["hit3"]; z["hit5_o"][fi] = out["opt"]["hit5"]
            z["gross_p_H"][fi] = out["pess"]["gross"]["HALF3_TRAIL"]; z["saved"][fi] = out["opt"]["saved"]
            for ex in X.EXITS:
                z[f"net_p_{ex}"][fi] = out["pess"]["net"][ex]; z[f"net_o_{ex}"][fi] = out["opt"]["net"][ex]
        for k, v in z.items(): cols[k].append(v)
        # signs and stacks (signal evenings only)
        if t >= T_SIG0:
            Sfull = dict(SS[t]); f = X.day_features(P, t, Sfull, U, Xc, ev, hot_tape=hot[t])
            for k in X.SIGNS: feats[k].append(f[k][js])
            st = X.stacks({k: v[js] for k, v in f.items()})
            for k in X.STACK_NAMES: stk[k].append(st[k])
        else:
            for k in X.SIGNS: feats[k].append(np.full(n, np.nan))
            for k in X.STACK_NAMES: stk[k].append(np.zeros(n, bool))
        if t % 50 == 0: print(f"  t={t} {P.dates[t]} ({time.time()-t0:.0f}s)")
    C = {k: np.concatenate(v) for k, v in cols.items()}; F = {k: np.concatenate(v) for k, v in feats.items()}; SK = {k: np.concatenate(v) for k, v in stk.items()}
    F["results"] = C["res"].astype(float)
    v3_ = C["res"] == 0
    F["results_v1"] = (v3_ & (C["res_tcls"] == 0)).astype(float)
    F["results_v2"] = (v3_ & np.isin(C["res_tcls"], (0, 1))).astype(float)
    F["results_v3"] = v3_.astype(float)
    tt, jj = C["t"], C["j"]
    print(f"rows {tt.size} ({time.time()-t0:.0f}s)")

    sig_days = [t for t in range(T_SIG0, T - 1) if t in UU]
    cut = int(len(sig_days) * SPLIT); early, late = sig_days[:cut], sig_days[cut:]
    t_late0 = late[0]; t_full_last = T - 1 - A.HORIZON
    SIG = (tt >= T_SIG0) & C["valid1"]
    y1, yrm, y3, v3, big = C["y1"], C["yrm"], C["y3"], C["v3"], C["big"]
    base1 = y1[SIG].mean(); base_rm = yrm[SIG].mean(); base3 = y3[SIG & v3].mean()
    baseL1 = y1[SIG & big].mean(); baseL_rm = yrm[SIG & big].mean(); baseL3 = y3[SIG & big & v3].mean()
    out = {"_meta": {}}

    # ================= 1. base rates
    def day_counts(mask_rows, flag):
        cnt = np.bincount(tt[mask_rows & flag], minlength=T); return cnt
    nd = len(sig_days); st_of = {t: SS[t]["state"] for t in sig_days}
    base = {"signal_days": nd, "stock_days": int(SIG.sum()), "explosions_next_day": int(y1[SIG].sum()), "explosions_a_day": r4(y1[SIG].sum() / nd),
            "p_explosion_next_day_pct": r4(100 * base1), "p_run_or_mixed_explosion_pct": r4(100 * base_rm), "p_explosion_within_3_pct": r4(100 * base3),
            "uc5_next_day": int(C["uc5n"][SIG].sum()), "uc5_a_day": r4(C["uc5n"][SIG].sum() / nd), "p_uc5_pct": r4(100 * C["uc5n"][SIG].mean())}
    ev_rows = SIG & y1; d_of = tt + 1
    kinds = {"UC20": ev["uc"][d_of[ev_rows], jj[ev_rows]] == 20, "UC10": ev["uc"][d_of[ev_rows], jj[ev_rows]] == 10}
    kinds["BIG10 not at a band"] = ~(kinds["UC20"] | kinds["UC10"])
    base["by_kind"] = {k: {"count": int(v.sum()), "a_day": r4(v.sum() / nd), "share_pct": r4(100 * v.mean())} for k, v in kinds.items()}
    sh = C["shape1"][ev_rows]; lk = C["locked1"][ev_rows]
    base["by_shape"] = {nm: {"count": int((sh == i).sum()), "share_pct": r4(100 * (sh == i).mean())} for i, nm in enumerate(X.SHAPES)}
    base["locked_all_session"] = {"count": int(lk.sum()), "share_pct": r4(100 * lk.mean())}
    base["by_kind_x_shape"] = {k: {nm: int(((sh == i) & v).sum()) for i, nm in enumerate(X.SHAPES)} | {"locked": int((lk & v).sum())} for k, v in kinds.items()}
    base["by_state"] = {}
    for si, s in enumerate(X.STATES):
        ds = [t for t in sig_days if st_of[t] == s]; m = SIG & (C["state"] == si)
        if not ds: continue
        base["by_state"][s] = {"days": len(ds), "explosions_a_day": r4(y1[m].sum() / len(ds)), "p_pct": r4(100 * y1[m].mean()), "run_or_mixed_a_day": r4(yrm[m].sum() / len(ds)), "uc5_a_day": r4(C["uc5n"][m].sum() / len(ds))}
    base["larger_tier"] = {"stock_days": int((SIG & big).sum()), "share_of_stock_days_pct": r4(100 * big[SIG].mean()), "explosions": int(y1[SIG & big].sum()), "a_day": r4(y1[SIG & big].sum() / nd),
                           "p_pct": r4(100 * baseL1), "p_run_or_mixed_pct": r4(100 * baseL_rm), "p_within_3_pct": r4(100 * baseL3),
                           "share_of_all_explosions_pct": r4(100 * y1[SIG & big].sum() / y1[SIG].sum())}
    ej = jj[ev_rows]; et = tt[ev_rows] + 1
    base["distinct_stocks"] = int(np.unique(ej).size)
    order_ = np.lexsort((et, ej)); ej_s, et_s = ej[order_], et[order_]
    rep = np.zeros(ej_s.size, bool); rep[1:] = (ej_s[1:] == ej_s[:-1]) & (et_s[1:] - et_s[:-1] <= 5)
    base["serial_repeat_within_5_sessions"] = {"count": int(rep.sum()), "share_pct": r4(100 * rep.mean())}
    cnts = np.bincount(ej, minlength=N); base["stocks_with_5plus_explosions"] = int((cnts >= 5).sum())
    base["top_exploders"] = [{"sym": P.syms[j], "explosions": int(cnts[j])} for j in np.argsort(-cnts)[:10]]
    allpx = np.zeros(T, int)
    for t in sig_days: allpx[t + 1] = int((ev["expl"][t + 1] & ev["valid"][t + 1] & (P.C[t] >= X.MIN_PRICE)).sum())
    base["all_prints_explosions_a_day"] = r4(sum(allpx[t + 1] for t in sig_days) / nd)
    base["note_all_prints"] = "every EQ/BE print with a raw close of Rs 20+ the evening before, liquid or not, funds included: the universe's share of the market's explosion list"
    out["base"] = base
    print("BASE", json.dumps({k: base[k] for k in ("explosions_a_day", "p_explosion_next_day_pct", "p_run_or_mixed_explosion_pct", "uc5_a_day", "all_prints_explosions_a_day")}))

    # ---- UC inference check
    W = slice(T_SIG0 + 1, T)
    ah = ev["at_high"][W] & ev["valid"][W]; rr = ev["ret"][W]
    uc_chk = {"closes_at_high_with_return_1pct_plus": int((ah & (rr >= 1)).sum())}
    for b in (2, 5, 10, 20):
        uc_chk[f"band_{b}"] = {"within_0.15": int((ah & (np.abs(rr - b) <= 0.15)).sum()), "shoulder_below_(b-1, b-0.15)": int((ah & (rr >= b - 1) & (rr < b - 0.15)).sum()),
                               "shoulder_above_(b+0.15, b+1]": int((ah & (rr > b + 0.15) & (rr <= b + 1)).sum())}
    # cross-check against NSE's band list of 2026-11-08 (sec_list.csv) for events in the 10 sessions around it, and the F&O list
    pb, fno = {}, set()
    try:
        for line in open(DATA / "feeds" / "price_bands.jsonl", encoding="utf-8"):
            r = json.loads(line)
            if r.get("series") in ("EQ", "BE"): pb[r["symbol"]] = r.get("band_str")
        fno = {json.loads(l)["symbol"] for l in open(DATA / "feeds" / "fno_symbols.jsonl", encoding="utf-8")}
    except FileNotFoundError: pass
    near = [t for t in range(T) if "2026-11-02" <= P.dates[t] <= P.dates[-1]]
    agree = {"same": 0, "different": 0, "not listed": 0, "no band (F&O)": 0}; diffs = []
    for t in near:
        for j in np.where(ev["uc"][t] > 0)[0]:
            s = P.syms[j]; b = pb.get(s)
            if b is None: agree["not listed"] += 1
            elif b == "No Band": agree["no band (F&O)"] += 1
            elif b == f"{ev['uc'][t, j]}%": agree["same"] += 1
            else: agree["different"] += 1; diffs.append(f"{P.dates[t]} {s} inferred {ev['uc'][t, j]}% listed {b}")
    uc_chk["vs_price_bands_2026_11_08"] = {"sessions": f"{near[0] and P.dates[near[0]]}..{P.dates[-1]}", **agree, "examples_different": diffs[:10]}
    fj = np.array([s in fno for s in P.syms])
    ucW = ev["uc"][W] > 0
    uc_chk["inferred_uc_on_current_fno_names"] = {"count": int((ucW & fj[None, :]).sum()), "of_all_inferred_uc": int(ucW.sum()),
                                                  "note": "F&O stocks have no band: these are coincidences (closing at the high at +5/10/20%) or names that joined F&O later (the list is tonight's)"}
    out["uc_check"] = uc_chk

    # ================= 2. sign tables
    binned = {k: X.bin_index(k, F[k]) if k != "results" else F["results"].astype(int) for k in X.SIGNS}
    binned["results"] = np.where(np.isfinite(F["results"]), F["results"], 4).astype(int)
    def table(name, labels, rows_mask):
        b = binned[name][rows_mask]; ya, yr, y3_, v3_, bg = y1[rows_mask], yrm[rows_mask], y3[rows_mask], v3[rows_mask], big[rows_mask]
        tot1, totr = ya.sum(), yr.sum(); totL = (ya & bg).sum(); out_ = []
        for i, lab in enumerate(labels + ["n/a"]):
            m = b == i; n = int(m.sum())
            if n == 0: continue
            p1 = ya[m].mean(); prm = yr[m].mean(); m3 = m & v3_; p3 = y3_[m3].mean() if m3.any() else np.nan; mL = m & bg
            out_.append({"bin": lab, "n": n, "share_of_stock_days_pct": r4(100 * n / b.size), "p_pct": r4(100 * p1), "lift": r4(p1 / base1),
                         "p_run_mixed_pct": r4(100 * prm), "lift_run_mixed": r4(prm / base_rm), "p_within3_pct": r4(100 * p3), "lift_within3": r4(p3 / base3),
                         "recall_pct": r4(100 * ya[m].sum() / tot1), "recall_run_mixed_pct": r4(100 * yr[m].sum() / totr),
                         "larger": {"n": int(mL.sum()), "p_pct": r4(100 * ya[mL].mean()) if mL.any() else None, "lift": r4(ya[mL].mean() / baseL1) if mL.any() else None,
                                    "lift_run_mixed": r4(yr[mL].mean() / baseL_rm) if mL.any() else None, "recall_pct": r4(100 * (ya[mL]).sum() / totL) if mL.any() else None}})
        return out_
    signs_out = {}
    fam_of = {s: f for f, ss in X.FAMILY.items() for s in ss}; fam_of["results"] = "H"; fam_of["since10_split"] = "A"
    for v_ in RES_VERSIONS:
        fam_of[v_] = "H"; binned[v_] = F[v_].astype(int)
    for name in list(X.SIGNS) + ["results"] + list(RES_VERSIONS):
        labels = RES_LABELS if name == "results" else ["no", RES_VERSIONS[name]] if name in RES_VERSIONS else X.SIGNS[name][1]
        signs_out[name] = {"family": fam_of[name], "words": SIGN_WORDS[name], "bins": table(name, labels, SIG)}
    out["signs"] = signs_out
    # results sign, three versions side by side (strict one = headline), with the gap share, RUN/MIXED lift and the earningspulse-free lift
    rs_out = {}
    for v_, lab in RES_VERSIONS.items():
        m = SIG & (F[v_] == 1); e = m & y1; mx = m & ~C["res_ep"]
        rs_out[v_] = {"label": lab, "n": int(m.sum()), "share_of_stock_days_pct": r4(100 * m.sum() / SIG.sum()), "explosions": int(e.sum()), "p_pct": r4(100 * y1[m].mean()),
                      "lift": r4(y1[m].mean() / base1), "lift_run_mixed": r4(yrm[m].mean() / base_rm), "recall_pct": r4(100 * e.sum() / y1[SIG].sum()),
                      "flagged_explosions_gapped_5pct": int((e & (C["shape1"] == 2)).sum()), "flagged_explosions_gapped_5pct_share_pct": r4(100 * (e & (C["shape1"] == 2)).sum() / max(1, e.sum())),
                      "rows_from_earningspulse": int((m & C["res_ep"]).sum()), "n_without_earningspulse": int(mx.sum()),
                      "lift_without_earningspulse_rows": r4(y1[mx].mean() / base1) if mx.any() else None, "explosions_without_earningspulse_rows": int((mx & y1).sum())}
    near = 0; E_ = np.where(SIG & y1)[0]
    for i in E_:
        dd = int(tt[i]) + 1
        if any(dd - 2 <= k <= dd + 1 for k in res_fsess.get(int(jj[i]), [])): near += 1
    rs_out["explosions_with_a_filing_in_sessions_d-2..d+1"] = {"count": near, "of": int(E_.size), "share_pct": r4(100 * near / E_.size),
                                                               "rule": "filing session = first session on or after the filing date; d = the explosion day"}
    rs_out["headline"] = "results_v1"
    out["results_sign"] = rs_out
    # compression / dry-up, broad statements (carry the claim instead of S7's zero)
    cmp_ = {}
    for nm_, mm in (("3-day span under 1 normal day", SIG & (F["coil3"] < 1)), ("today's volume under half its 50-session median", SIG & (F["vol_x"] < 0.5)),
                    ("last 3 sessions' volume under half the median", SIG & (F["vol3_x"] < 0.5)), ("narrowest range of 7", SIG & (F["nr7"] == 1)), ("inside day", SIG & (F["inside"] == 1))):
        cmp_[nm_] = {"n": int(mm.sum()), "explosions": int(y1[mm].sum()), "lift": r4(y1[mm].mean() / base1)}
    out["compression_summary"] = cmp_
    # strongest bins (by lift), with their size
    allb = [{"sign": nm, "words": v["words"], "family": v["family"], **{k: b_[k] for k in ("bin", "n", "share_of_stock_days_pct", "p_pct", "lift", "lift_run_mixed", "recall_pct", "recall_run_mixed_pct", "lift_within3")}}
            for nm, v in signs_out.items() for b_ in v["bins"] if b_["bin"] != "n/a" and b_["n"] >= MIN_BIN_N_FOR_D and nm not in ("results", "since10") and b_["bin"] != "no"]
    out["strongest_bins"] = sorted(allb, key=lambda x: -(x["lift"] or 0))[:30]
    out["strongest_bins_holding_1pct_plus"] = sorted([b_ for b_ in allb if b_["share_of_stock_days_pct"] >= 1], key=lambda x: -(x["lift"] or 0))[:20]

    # ================= 3. stacks and learned score: next-day explosion
    per_day_idx = {}
    order_t = np.argsort(tt, kind="stable"); bounds_ = np.searchsorted(tt[order_t], np.arange(T + 1))
    for t in sig_days: per_day_idx[t] = order_t[bounds_[t]:bounds_[t + 1]]
    rng = np.random.default_rng(7)

    def precision(member, days):
        """member: bool over rows (selection at the evening, valid next day or not); stats on rows with a valid next day"""
        hl, nl, hb, nb, hr, hbr, h3, n3, hb3, nb3, recall_n, recall_d, recall_rm_n, recall_rm_d = ([] for _ in range(14))
        for t in days:
            ix = per_day_idx[t]; v = C["valid1"][ix]; m = member[ix] & v
            hl.append(y1[ix][m].sum()); nl.append(m.sum()); hb.append(y1[ix][v].sum()); nb.append(v.sum()); hr.append(yrm[ix][m].sum()); hbr.append(yrm[ix][v].sum())
            if t + 3 <= T - 1: h3.append(y3[ix][m].sum()); n3.append(m.sum()); hb3.append(y3[ix][v].sum()); nb3.append(v.sum())
        hl, nl, hb, nb, hr, hbr = (np.array(x, float) for x in (hl, nl, hb, nb, hr, hbr))
        if nl.sum() == 0: return {"names": 0}
        o = {"days": len(days), "days_with_names": int((nl > 0).sum()), "names": int(nl.sum()), "names_a_day": r4(nl.sum() / len(days)),
             "p_pct": r4(100 * hl.sum() / nl.sum()), "base_pct": r4(100 * hb.sum() / nb.sum()), "lift": boot_ratio(hl, nl, hb, nb),
             "p_run_mixed_pct": r4(100 * hr.sum() / nl.sum()), "base_run_mixed_pct": r4(100 * hbr.sum() / nb.sum()), "lift_run_mixed": boot_ratio(hr, nl, hbr, nb),
             "p_within3_pct": r4(100 * np.sum(h3) / max(1, np.sum(n3))), "base_within3_pct": r4(100 * np.sum(hb3) / max(1, np.sum(nb3))),
             "recall_pct": r4(100 * hl.sum() / hb.sum()), "recall_run_mixed_pct": r4(100 * hr.sum() / hbr.sum()), "hits": int(hl.sum())}
        return o

    def random_k(days, k=TOPK, draws=N_DRAWS, seed=7):
        r = np.random.default_rng(seed); p = np.zeros(draws); prm = np.zeros(draws); p3 = np.zeros(draws); rec = np.zeros(draws)
        H = np.zeros(draws); Hr = np.zeros(draws); Nn = np.zeros(draws); H3 = np.zeros(draws); N3 = np.zeros(draws); tot = 0
        for t in days:
            ix = per_day_idx[t]; tot += y1[ix][C["valid1"][ix]].sum()
            for g in range(draws):
                pick = ix[r.choice(ix.size, size=min(k, ix.size), replace=False)]; v = C["valid1"][pick]
                H[g] += y1[pick][v].sum(); Hr[g] += yrm[pick][v].sum(); Nn[g] += v.sum()
                if t + 3 <= T - 1: H3[g] += y3[pick][v].sum(); N3[g] += v.sum()
        pr = 100 * H / Nn; prr = 100 * Hr / Nn; pr3 = 100 * H3 / np.maximum(1, N3); rc = 100 * H / tot
        f = lambda a: {"mean": r4(a.mean()), "lo": r4(np.percentile(a, 5)), "hi": r4(np.percentile(a, 95))}
        return {"p_pct": f(pr), "p_run_mixed_pct": f(prr), "p_within3_pct": f(pr3), "recall_pct": f(rc), "draws": draws, "names_a_day": k}

    stacks_out = {}
    for s in X.STACK_NAMES:
        stacks_out[s] = {"words": X.STACK_WORDS[s], "whole": precision(SK[s], sig_days), "early": precision(SK[s], early), "late": precision(SK[s], late)}
    # learned score: weights on early signal rows with a valid next day; top 20 each late evening
    tr = SIG & (tt < t_late0)
    w, b0 = X.fit_weights({k: binned[k][tr] for k in X.LEARNED_SIGNS}, y1[tr])
    score = X.score_rows({k: binned[k] for k in X.LEARNED_SIGNS}, w)
    to20 = np.nan_to_num(F["turnover"], nan=-1)
    LT = np.zeros(tt.size, bool)
    for t in late:
        ix = per_day_idx[t]; o = ix[np.lexsort((-to20[ix], -score[ix]))[:TOPK]]; LT[o] = True
    # rows on the latest evening are scored by build_explosion_watch.py with the same weights
    learned = {"signs": X.LEARNED_SIGNS, "prior_stock_days": X.PRIOR_N, "fit_days": len(early), "fit_from": P.dates[early[0]], "fit_to": P.dates[early[-1]], "fit_base_pct": r4(100 * b0),
               "weights": {k: {lab: r4(float(w[k][i])) for i, lab in enumerate(list(X.SIGNS[k][1]) + ["n/a"])} for k in X.LEARNED_SIGNS},
               "late": precision(LT, late), "random_20_late": random_k(late),
               "weight_spread": {k: r4(float(np.ptp(w[k]))) for k in X.LEARNED_SIGNS}}
    out["learned"] = learned
    out["random_20"] = {"late": learned["random_20_late"], "whole": random_k(sig_days, seed=8)}
    out["stacks"] = stacks_out
    print("LEARNED late", json.dumps({k: learned["late"].get(k) for k in ("p_pct", "base_pct", "lift", "recall_pct")}), "random", learned["random_20_late"]["p_pct"])
    for s in X.STACK_NAMES: print(s, json.dumps({k: stacks_out[s]["late"].get(k) for k in ("names_a_day", "p_pct", "base_pct", "lift", "recall_pct")}))

    # ================= 4. capture
    LISTS = {s: SK[s] for s in X.STACK_NAMES}; LISTS["LEARNED_TOP20"] = LT
    syms = np.array(P.syms)
    def ctrl_means(variant, bound, exit_):
        key = f"net_{bound}_{exit_}"; ok = C["filled"] & C["full"] & np.isfinite(C[key])
        if variant == "skip": ok &= ~C["skip"]
        s_ = np.bincount(tt[ok], weights=C[key][ok], minlength=T); n_ = np.bincount(tt[ok], minlength=T)
        with np.errstate(invalid="ignore"): return s_ / n_, n_
    CM = {(v, b, e): ctrl_means(v, b, e) for v in ("take", "skip") for b in ("p", "o") for e in X.EXITS}
    RM = {}
    for v in ("take", "skip"):
        ok = C["filled"] & C["full"] & np.isfinite(C["net_p_HALF3_TRAIL"])
        if v == "skip": ok &= ~C["skip"]
        kk = tt[ok] * len(RISK_EDGES) + np.digitize(C["risk"][ok], RISK_EDGES[1:-1]); M_ = T * len(RISK_EDGES)
        s_ = np.bincount(kk, weights=C["net_p_HALF3_TRAIL"][ok], minlength=M_); n_ = np.bincount(kk, minlength=M_)
        with np.errstate(invalid="ignore"): RM[v] = np.where(n_ >= 3, s_ / np.maximum(n_, 1), np.nan)
    state_seq = [st_of[t] for t in sig_days]; runs = runs_of(state_seq); run_id = {}
    k_ = 0
    for ri, (s_, n_) in enumerate(runs):
        for _ in range(n_): run_id[sig_days[k_]] = ri; k_ += 1

    def cap(member, days, variant="take", with_random=True):
        dset = np.zeros(T, bool); dset[days] = True
        rows_ = member & dset[tt]
        orders = rows_ & C["placed"]; fills = orders & C["filled"]
        if variant == "skip": fills &= ~C["skip"]
        RE = fills & C["full"]
        o = {"members": int(rows_.sum()), "orders": int(orders.sum()), "not_placed_risk_over_2.5_normal_days": int((rows_ & ~C["placed"]).sum()),
             "fills": int(fills.sum()), "fill_share_pct": r4(100 * fills.sum() / max(1, orders.sum())),
             "fill_day_explosion_pct": r4(100 * C["expl_d"][fills].mean()) if fills.any() else None, "fill_day_close_5pct_above_entry_pct": r4(100 * C["close5"][fills].mean()) if fills.any() else None,
             "fills_full_horizon": int(RE.sum()), "median_risk_pct": r4(np.nanmedian(C["risk"][RE])) if RE.any() else None,
             "gap_fills_open_above_trigger_x1.04": int((orders & C["filled"] & C["skip"]).sum())}
        if RE.sum() == 0: return o
        o["entry_day_rescued_by_optimistic_pct"] = r4(100 * np.nanmean(C["saved"][RE]))
        for b, nm in (("p", "pess"), ("o", "opt")):
            o[f"p3R_{nm}_pct"] = r4(100 * np.nanmean(C[f"hit3_{b}"][RE])); o[f"p5R_{nm}_pct"] = r4(100 * np.nanmean(C[f"hit5_{b}"][RE]))
            for ex in X.EXITS: o[f"net_{nm}_{ex}_per_trade"] = r4(np.nanmean(C[f"net_{b}_{ex}"][RE]))
        # per day: list mean, control mean, excess; bootstrap over days in order
        tl = tt[RE]; ud = np.unique(tl)
        for b, nm in (("p", "pess"), ("o", "opt")):
            for ex in X.EXITS:
                key = f"net_{b}_{ex}"; s_ = np.bincount(tl, weights=C[key][RE], minlength=T); n_ = np.bincount(tl, minlength=T)
                lm = s_[ud] / n_[ud]; cm = CM[(variant, b, ex)][0][ud]
                o[f"net_{nm}_{ex}_per_day"] = A.boot(lm)
                o[f"excess_{nm}_{ex}_per_day"] = A.boot(lm - cm)
                o[f"control_{nm}_{ex}_per_trade"] = None
        # control per trade over the same days
        dl = np.zeros(T, bool); dl[days] = True; CR = C["filled"] & C["full"] & dl[tt]
        if variant == "skip": CR &= ~C["skip"]
        for b, nm in (("p", "pess"), ("o", "opt")):
            for ex in X.EXITS: o[f"control_{nm}_{ex}_per_trade"] = r4(np.nanmean(C[f"net_{b}_{ex}"][CR]))
            o[f"control_p3R_{nm}_pct"] = r4(100 * np.nanmean(C[f"hit3_{b}"][CR])); o[f"control_p5R_{nm}_pct"] = r4(100 * np.nanmean(C[f"hit5_{b}"][CR]))
        o["control_fill_share_pct"] = r4(100 * (C["filled"] & C["placed"] & dl[tt] & ((~C["skip"]) if variant == "skip" else True)).sum() / max(1, (C["placed"] & dl[tt]).sum()))
        o["control_fill_day_explosion_pct"] = r4(100 * C["expl_d"][C["filled"] & dl[tt]].mean())
        o["control_median_risk_pct"] = r4(np.nanmedian(C["risk"][CR]))
        # concentration: top 5 stocks' share of total gross R (pessimistic, HALF3_TRAIL) and net per trade without them
        g = C["gross_p_H"][RE]; js_ = jj[RE]; per = np.bincount(js_, weights=g, minlength=N); top5 = np.argsort(-per)[:5]
        tot = g.sum(); keep = ~np.isin(js_, top5)
        o["concentration"] = {"total_gross_R_pess_HALF3": r4(tot), "top5_stocks": [str(syms[j]) for j in top5], "top5_gross_R": r4(per[top5].sum()),
                              "top5_share_of_total_gross": r4(per[top5].sum() / tot) if tot > 0 else None,
                              "net_pess_HALF3_per_trade_without_top5": r4(np.nanmean(C["net_p_HALF3_TRAIL"][RE][keep])) if keep.any() else None,
                              "net_opt_HALF3_per_trade_without_top5": r4(np.nanmean(C["net_o_HALF3_TRAIL"][RE][keep])) if keep.any() else None,
                              "trades_without_top5": int(keep.sum()), "distinct_stocks": int(np.unique(js_).size)}
        # diagnostic (not part of the pass rule): control matched on the day AND the trade's risk size, since R results depend on stop width
        rb = np.digitize(C["risk"][RE], RISK_EDGES[1:-1]); key_ = tt[RE] * len(RISK_EDGES) + rb
        cmr = RM[variant][key_]; ok_ = np.isfinite(cmr); exr = C["net_p_HALF3_TRAIL"][RE][ok_] - cmr[ok_]
        s_ = np.bincount(tt[RE][ok_], weights=exr, minlength=T); n_ = np.bincount(tt[RE][ok_], minlength=T); dd = np.where(n_ > 0)[0]
        o["excess_pess_HALF3_vs_risk_matched_control_per_day"] = A.boot(s_[dd] / n_[dd])
        o["excess_pess_HALF3_vs_risk_matched_control_per_trade"] = r4(exr.mean()) if exr.size else None
        o["share_risk_under_5pct"] = r4(100 * np.mean(C["risk"][RE] < 5)); o["trades_risk_under_5pct"] = int((C["risk"][RE] < 5).sum())
        dr = C["day_r"][RE]; o["fill_day_R_close_vs_entry"] = {"mean": r4(np.nanmean(dr)), "median": r4(np.nanmedian(dr))}
        qq = np.array([P.dates[t_][:4] + "Q" + str((int(P.dates[t_][5:7]) - 1) // 3 + 1) for t_ in tt[RE]])
        o["by_quarter_net_pess_HALF3_per_trade"] = {q: {"trades": int((qq == q).sum()), "net": r4(np.nanmean(C["net_p_HALF3_TRAIL"][RE][qq == q]))} for q in sorted(set(qq))}
        o["days_with_fills"] = int(ud.size); o["episodes"] = int(len({run_id[t] for t in ud if t in run_id}))
        o["by_state_net_pess_HALF3_per_trade"] = {s: r4(np.nanmean(C["net_p_HALF3_TRAIL"][RE][C["state"][RE] == i])) if (C["state"][RE] == i).any() else None for i, s in enumerate(X.STATES)}
        o["by_state_trades"] = {s: int((C["state"][RE] == i).sum()) for i, s in enumerate(X.STATES)}
        o["truncated_trades"] = 0
        if with_random:
            r = np.random.default_rng(13); res_ = np.zeros(N_DRAWS); nn = np.zeros(N_DRAWS)
            for t in days:
                if t > t_full_last: continue
                ix = per_day_idx[t]
                ok = C["placed"][ix] & C["filled"][ix] & C["full"][ix]
                if variant == "skip": ok &= ~C["skip"][ix]
                vals = np.where(ok, C["net_p_HALF3_TRAIL"][ix], np.nan)
                for gdraw in range(N_DRAWS):
                    pk = vals[r.choice(ix.size, size=min(TOPK, ix.size), replace=False)]; f_ = np.isfinite(pk)
                    res_[gdraw] += pk[f_].sum(); nn[gdraw] += f_.sum()
            m_ = res_ / np.maximum(1, nn); own = o["net_pess_HALF3_TRAIL_per_trade"]
            o["random20_net_pess_HALF3_per_trade"] = {"mean": r4(m_.mean()), "lo": r4(np.percentile(m_, 5)), "hi": r4(np.percentile(m_, 95)),
                                                     "list_above_share_of_draws": r4(float((own > m_).mean()))}
        return o

    capture = {}
    for nm, mem in LISTS.items():
        capture[nm] = {}
        for variant in ("take", "skip"):
            wins = {"late": late} if nm == "LEARNED_TOP20" else {"whole": sig_days, "early": early, "late": late}
            capture[nm][variant] = {wn: cap(mem, ds, variant, with_random=(variant == "take" and wn != "early")) for wn, ds in wins.items()}
        c = capture[nm]["take"]["late"]
        print(f"CAP {nm:14} late fills {c.get('fills_full_horizon')} pess {c.get('net_pess_HALF3_TRAIL_per_trade')} opt {c.get('net_opt_HALF3_TRAIL_per_trade')} "
              f"ctrl {c.get('control_pess_HALF3_TRAIL_per_trade')} excess {c.get('excess_pess_HALF3_TRAIL_per_day')} ({time.time()-t0:.0f}s)")
    allU = np.ones(tt.size, bool)
    capture["CONTROL_ALL"] = {v: {wn: cap(allU, ds, v, with_random=False) for wn, ds in (("whole", sig_days), ("early", early), ("late", late))} for v in ("take", "skip")}
    out["capture"] = capture

    # BH q across the 9 lists on the primary measure (late window)
    names = list(LISTS); ps = []
    for nm in names:
        bt = capture[nm]["take"]["late"].get("excess_pess_HALF3_TRAIL_per_day"); ps.append(bt["p"] if bt else 1.0)
    qs = A.bh(ps); psW = []
    for nm in names:
        bt = capture[nm]["take"].get("whole", {}).get("excess_pess_HALF3_TRAIL_per_day") if nm != "LEARNED_TOP20" else capture[nm]["take"]["late"].get("excess_pess_HALF3_TRAIL_per_day")
        psW.append(bt["p"] if bt else 1.0)
    qsW = A.bh(psW)
    verdict = {}
    for i, nm in enumerate(names):
        pr = (learned["late"] if nm == "LEARNED_TOP20" else stacks_out[nm]["late"]); lf = pr.get("lift") or {}
        cl = capture[nm]["take"]["late"]; ex = cl.get("excess_pess_HALF3_TRAIL_per_day")
        lift_ok = bool(lf and lf.get("lo") is not None and lf["lo"] > 1)
        cap_ok = bool(ex and ex["lo"] > 0 and qs[i] <= 0.10 and cl.get("fills_full_horizon", 0) >= 60)
        own_l = cl.get("net_pess_HALF3_TRAIL_per_day"); own_w = capture[nm]["take"].get("whole", {}).get("net_pess_HALF3_TRAIL_per_day") if nm != "LEARNED_TOP20" else None
        money = bool(cap_ok and own_l and own_l["lo"] > 0 and own_w and own_w["lo"] > 0)
        tier = "MAKES MONEY" if money else "BEATS RANDOM ONLY" if (ex and ex["lo"] > 0 and qs[i] <= 0.10) else "NOTHING"
        verdict[nm] = {"label": tier, "old_rule_label_superseded": "PASS" if (lift_ok and cap_ok) else "LEAD" if lift_ok else "NONE",
                       "own_net_pess_HALF3_per_day_late": own_l, "own_net_pess_HALF3_per_day_whole": own_w,
                       "tier_why": "; ".join([f"own net R per day late (pess) {('n/a' if not own_l else str(own_l['mean']) + ' (' + str(own_l['lo']) + ' to ' + str(own_l['hi']) + ')')}",
                                              "own net R per day whole (pess) " + ("n/a (the learned list has no whole-window test: its weights come from the early 60%)" if nm == "LEARNED_TOP20" else ('n/a' if not own_w else str(own_w['mean']) + ' (' + str(own_w['lo']) + ' to ' + str(own_w['hi']) + ')')),
                                              f"excess over control late {('n/a' if not ex else str(ex['mean']) + ' (' + str(ex['lo']) + ' to ' + str(ex['hi']) + ')')}", f"q {qs[i]:.4f}", f"late fills {cl.get('fills_full_horizon', 0)}"]), "p_late": r4(ps[i]), "q_late": r4(qs[i]), "p_whole": r4(psW[i]), "q_whole": r4(qsW[i]),
                       "lift_late": lf, "excess_late": ex, "late_fills_full_horizon": cl.get("fills_full_horizon", 0),
                       "net_pess_HALF3_per_trade_late": cl.get("net_pess_HALF3_TRAIL_per_trade"), "net_opt_HALF3_per_trade_late": cl.get("net_opt_HALF3_TRAIL_per_trade"),
                       "concentration_late": cl.get("concentration"), "risk_matched_excess_late_diagnostic_added_after_first_results": cl.get("excess_pess_HALF3_vs_risk_matched_control_per_day"),
                       "old_rule_why": ("lift range above 1" if lift_ok else "lift range not above 1") + "; " + ("capture shown" if cap_ok else
                               "capture not shown (" + ", ".join(x for x, c_ in (("excess range not above 0", not (ex and ex['lo'] > 0)), (f"q {qs[i]:.3f} > 0.10", qs[i] > 0.10), ("fewer than 60 late fills", cl.get('fills_full_horizon', 0) < 60)) if c_) + ")")}
    out["verdict"] = verdict
    print("VERDICT", {k: v["label"] for k, v in verdict.items()})

    # placebo for the two strongest (lowest late primary p)
    strongest = [names[i] for i in np.argsort(ps, kind="stable")[:2]]
    key = {(int(a), int(b)): i for i, (a, b) in enumerate(zip(tt, jj))}
    cmP = CM[("take", "p", "HALF3_TRAIL")][0]
    plac = {}
    for nm in strongest:
        mem = LISTS[nm]; o = {}
        for wn, ds in (("whole", sig_days), ("late", late)):
            if nm == "LEARNED_TOP20" and wn == "whole": continue
            dset = np.zeros(T, bool); dset[ds] = True; idxs = np.where(mem & dset[tt])[0]
            vals = {}
            for i in idxs:
                t_, j_ = int(tt[i]) - PLACEBO_SHIFT, int(jj[i]); k2 = key.get((t_, j_))
                if k2 is None or not (C["filled"][k2] and C["placed"][k2] and C["full"][k2]): continue
                vals.setdefault(t_, []).append(C["net_p_HALF3_TRAIL"][k2])
            ud = sorted(vals); ex_ = [np.mean(vals[t_]) - cmP[t_] for t_ in ud]
            bt_ = A.boot(ex_); sg_ = capture[nm]["take"][wn].get("excess_pess_HALF3_TRAIL_per_day")
            o[wn] = {"placebo_fills": int(sum(len(v) for v in vals.values())), "excess_pess_HALF3_per_day": bt_,
                     "placebo_share_of_signal_excess": r4(bt_["mean"] / sg_["mean"]) if (bt_ and sg_ and sg_["mean"] > 0) else None,
                     "net_pess_HALF3_per_trade": r4(np.mean([x for v in vals.values() for x in v])) if vals else None,
                     "signal": capture[nm]["take"][wn].get("excess_pess_HALF3_TRAIL_per_day")}
        plac[nm] = o
    out["placebo"] = {"shift_sessions": PLACEBO_SHIFT, "rule": "same list membership on evening t; the same buy-stop order measured as if placed on evening t-60 (its own trigger, stop and control day)", "lists": plac}

    # ================= 5. reachable share of next-day explosions
    E = SIG & y1; nE = int(E.sum())
    gap_or_lock = E & ((C["shape1"] == 2) | C["locked1"])
    with np.errstate(invalid="ignore"):
        price_fill = E & (P.AH[tt + 1, jj] >= P.AH[tt, jj] * X.TRIG_X) & ~C["locked1"]
    on_stack = np.zeros(tt.size, bool)
    for s in X.STACK_NAMES: on_stack |= SK[s]
    liftmap = {nm: {b_["bin"]: b_["lift"] for b_ in v["bins"] if b_["n"] >= MIN_BIN_N_FOR_D} for nm, v in signs_out.items() if v["family"] in "ABCDEFG" and nm != "since10_split"}
    anyhi = np.zeros(tt.size, bool); nhi = np.zeros(tt.size, int)
    for nm, lm in liftmap.items():
        labels = X.SIGNS[nm][1] + ["n/a"]; hi_bins = [i for i, lab in enumerate(labels) if lm.get(lab) is not None and lm[lab] >= 1.5]
        h_ = np.isin(binned[nm], hi_bins); anyhi |= h_; nhi += h_
    reach = {"next_day_explosions": nE,
             "a_gapped_5pct_or_locked_pct": r4(100 * gap_or_lock.sum() / nE), "a_count": int(gap_or_lock.sum()),
             "a_locked_all_session_pct": r4(100 * (E & C["locked1"]).sum() / nE),
             "b_buy_stop_on_every_stock_price_reached_pct": r4(100 * price_fill.sum() / nE),
             "b_with_order_placed_risk_ceiling_pct": r4(100 * (E & C["filled"] & C["placed"]).sum() / nE),
             "b_with_gap_skip_pct": r4(100 * (E & C["filled"] & C["placed"] & ~C["skip"]).sum() / nE),
             "c_on_at_least_one_stack_pct": r4(100 * (E & on_stack).sum() / nE),
             "c_on_a_stack_and_filled_pct": r4(100 * (E & on_stack & C["filled"] & C["placed"]).sum() / nE),
             "d_no_sign_A_to_G_at_lift_1.5_pct": r4(100 * (E & ~anyhi).sum() / nE),
             "d_rule": f"a bin counts when its whole-window lift is 1.5 or more and it holds at least {MIN_BIN_N_FOR_D} stock-days; {sum(1 for v in liftmap.values() for x in v.values() if x and x >= 1.5)} bins qualify",
             "share_of_all_stock_days_with_a_lift_1.5_bin_pct": r4(100 * anyhi[SIG].mean()),
             "explosions_signs_at_lift_1.5_median": float(np.median(nhi[E])), "all_stock_days_signs_at_lift_1.5_median": float(np.median(nhi[SIG])),
             "larger_tier": {"next_day_explosions": int((E & big).sum()), "a_pct": r4(100 * (gap_or_lock & big).sum() / max(1, (E & big).sum())),
                             "b_pct": r4(100 * (price_fill & big).sum() / max(1, (E & big).sum())), "c_pct": r4(100 * (E & on_stack & big).sum() / max(1, (E & big).sum()))}}
    out["reachable"] = reach
    print("REACH", json.dumps(reach))

    # ================= meta / honesty
    excl_after = [s for s, m in zip(P.syms, A.fund_symbol_mask(P)) if m]
    out["_meta"] = {
        "built_by": "tools/research/explosion_signs.py", "core": "web/tools/explosion_core.py", "built_at": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%MZ"),
        "store": f"{P.dates[0]}..{P.dates[-1]} ({T} sessions)", "signal_window": f"{P.dates[sig_days[0]]}..{P.dates[sig_days[-1]]} ({len(sig_days)} evenings)",
        "event_window": f"{P.dates[sig_days[0] + 1]}..{P.dates[sig_days[-1] + 1]}",
        "split": {"early_days": len(early), "early": f"{P.dates[early[0]]}..{P.dates[early[-1]]}", "late_days": len(late), "late": f"{P.dates[late[0]]}..{P.dates[late[-1]]}"},
        "capture_window_full_horizon": f"signal evenings up to {P.dates[t_full_last]} (entry + 40 sessions inside the store); later fills count for fill statistics only",
        "universe": "score_day liquid mask (Rs 5 crore median turnover, 15 of 20 prints, 63 sessions of history) minus asym_core.universe's fund screens, raw close Rs 20+ on the evening",
        "fund_screen": {"excluded_symbols": len(excl_after), "md5_sorted_tickers_newline": md5_list(excl_after), "asym_core_mtime_utc": datetime.fromtimestamp(ac_path.stat().st_mtime, timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
                        "asym_core_md5": hashlib.md5(ac_path.read_bytes()).hexdigest(), "liquid_stock_days_removed_as_funds_or_price_under_20": n_fundlike, "liquid_stock_days": n_liq},
        "larger_tier": "20-session median turnover Rs 25 crore+",
        "excluded": {"universe_stock_days_without_a_valid_next_session": excl_next_sig,
                     "why": "no print on the next session (suspension, delisting) or a corporate-action day (|return| > 25% against the file's previous close; stalk_core drops its return), so the event cannot be measured"},
        "uc_inference": "INFERRED, not printed: close within one tick (0.05 or 0.05% of price, larger) of the high AND return within 0.15 points of +20/+10/+5%. The daily file has no band column; F&O names (no band) closing at the high at exactly +10/20% are counted; a band changed by the exchange is invisible. See uc_check.",
        "look_ahead": "Every sign uses data at or before the close of the signal evening t; outcomes start on t+1. Bins and stacks were fixed in the brief before results; the learned score's sign subset was written into explosion_core.LEARNED_SIGNS before any late-session result was computed and its weights use only the first 60% of evenings. Soft leaks: theme membership is tonight's map applied to the past; the 'results due' bin uses the ACTUAL filing date as a stand-in for the announced board-meeting date (legally announced at least two working days ahead, so knowable, but the stand-in is not the announcement itself); filings 'by tonight' may land after a trader's evening check.",
        "episodes": {"signal_days_by_state": {s: sum(1 for t in sig_days if st_of[t] == s) for s in X.STATES}, "runs": len(runs),
                     "late_runs": [[s, n] for s, n in runs_of([st_of[t] for t in late])]},
        "limits": ["no news data in the cloud copy beyond the results calendar (announcements, orders, deals are partial or start in 2026)", "theme map is tonight's (setups.json)",
                   "daily bars cannot order intraday events: both entry-day bounds are given", "price-band changes and surveillance (ASM/GSM) are invisible",
                   "one 476-session window (Dec 2024 - Nov 2026), one 60/40 split", "200-session-old character counts use whatever history the store holds before t (125-250 sessions for the first evenings)",
                   "IPOs in their first 62 sessions are outside the universe (score_day needs 63 sessions)", "costs 0.40% round trip; no slippage beyond fills at the trigger or the open",
                   "results sign: some flagged rows come from the earningspulse source (see results_sign.rows_from_earningspulse); it has not been established whether that source chose its rows by their later reaction, so each version's lift is also given with those rows excluded",
                   "the risk-matched control (excess_pess_HALF3_vs_risk_matched_control_*) was added after the first results were seen; it is a diagnostic, not part of the tier rule"],
        "per_trade_vs_per_day": "'per trade' = mean over trades; 'per day' = mean over signal evenings of that evening's mean; bootstrap ranges are 90%, 10-session blocks over days, 2,000 draws",
        "pass_rule": "Tiers (14 Nov, replacing PASS / LEAD / NONE): MAKES MONEY = the list's own net R per day (HALF3_TRAIL, PESSIMISTIC entry-day bound, cost included) has a 90% range above zero on the last 40% of evenings AND on the whole window, AND its excess over the control (the same order on every universe stock that evening) has a 90% range above zero, AND BH q <= 0.10 (across S1-S8 and the learned list, late window, take-the-gap variant), AND 60+ late fills with a full horizon. BEATS RANDOM ONLY = excess over control range above zero and q <= 0.10, but not MAKES MONEY: beats the same order on a random stock; has not been shown to make money. NOTHING = the rest. The learned list has no whole-window test (its weights come from the first 60%), so it cannot reach MAKES MONEY.",
        "superseded_rule": "13 Nov PASS / LEAD / NONE (lift range above 1 AND excess range above 0 AND q <= 0.10 AND 60 late fills); kept per list as old_rule_label_superseded",
        "results_calendar": res_info, "runtime_s": round(time.time() - t0)}
    out["catalyst_inventory"] = catalyst_inventory()
    (DATA / "explosion_signs.json").write_text(json.dumps(out, indent=1, default=lambda o: o.item() if hasattr(o, "item") else str(o)), encoding="utf-8")
    print(f"wrote design/data/explosion_signs.json ({time.time()-t0:.0f}s)")


if __name__ == "__main__":
    main()
