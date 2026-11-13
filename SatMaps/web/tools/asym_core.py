#!/usr/bin/env python3
"""Asymmetry core (13 Nov 2026): every outcome measured in units of the trade's own risk (R), as a first-passage question.

A long trade in symbol j is entered on session e at `entry` (adjusted price) with an initial stop `stop` below it; risk per share
r = entry - stop. "+kR" is the price entry + k*r. Pure functions on the stalk_core panel (numpy only). Two implementations of the
same rules: plain per-trade loops (first_passage, realized: the reference, unit-tested by hand in test_asym_core.py) and a vectorised
one (simulate: one entry session, many stocks; used by the map for speed). test_asym_core.py asserts the two agree trade by trade.

BAR RULES (both implementations)
  Bars walked: u = e .. e+horizon-1, capped at the last session in the store ("truncated" when capped). For an entry at the open
  the whole entry bar counts; for an entry at the close (fill="close") the entry bar does not count, so the walk starts at e+1.
  A session with no close (NaN) is skipped.
  On each bar, in this order:
    1. open at or below the stop: exit at the open, R = (open - entry) / r (worse than -1 on a gap).
    2. open at or above a target: that target is reached at the open (the open is the first price of the bar, so this is
       unambiguous). For the FIX exits the sale fills at the OPEN, R = (open - entry) / r, above k: a resting limit order above
       the market fills at the open when the stock gaps through it.
    3. low at or below the stop: exit at the stop, -1R (or the trailed stop's R). If the same bar's high also reaches a target
       not yet reached, the STOP is assumed first (conservative) and the bar is counted as "ambiguous".
    4. otherwise each +kR level the high reaches is recorded (first passage) / the target sale fills at the level (FIX, HALF3).
    5. close-based rules last: TRAIL activation (close >= +2R), EMA10 exit at the close.
  Session counts ("t_hit", "t_exit") are u - e: 0 = the entry session itself.
  Not fillable: no open/close on the entry session, or high == low on the entry session (locked at one price).
  Mark at the horizon: the last close printed inside the walk ("stale" when the horizon session itself has no print).

EXIT RULES (all with the initial stop)
  FIX3 / FIX5   sell all at +3R / +5R
  TRAIL_LOW5    the stop never moves to breakeven; once a close is at or above +2R, from the next session the stop is the lowest
                low of the 5 sessions before that session, and it only ratchets up (never below the initial stop)
  TRAIL_EMA10   from the 4th session (u >= e+3), exit at the close on the first close under the 10-day exponential average
  HALF3_TRAIL   sell half at +3R, the rest by TRAIL_LOW5 (trail active from the start of the trade, as in TRAIL_LOW5)
  TIME10        stop, else the close of the 10th session (u = e+9; the old studies' exit)
COST: 0.40% of the entry price for the round trip, in R = 0.004 * entry / r (a tight stop pays more cost in R).
"""
import warnings
import numpy as np

KS = (2, 3, 5, 8)
EXITS = ("FIX3", "FIX5", "TRAIL_LOW5", "TRAIL_EMA10", "HALF3_TRAIL", "TIME10")
COST = 0.004
HORIZON = 40
STOP_KINDS = ("ADR1", "ADR15", "LOW3", "DAYLOW", "MID", "CL15", "LOW5P")
FLOOR_ADR, CEIL_ADR = 0.5, 2.5
TYPES = ["YOUNG", "BOUNCE", "IN_MOTION", "NEAR_HIGH", "PULLBACK", "QUIET"]
STATES = ["rising", "choppy", "falling"]


def cost_r(entry, r):
    return COST * entry / r


def ema10(P):
    """10-day exponential average of the adjusted close, seeded at each stock's first close, carried over missing sessions
    (same recursion as tools/research/asymmetry_engines.py). Cached on the panel."""
    if getattr(P, "_E10", None) is not None: return P._E10
    T, N = P.AC.shape; k = 2 / 11; E = np.full((T, N), np.nan); e = np.full(N, np.nan)
    for t in range(T):
        c = P.AC[t]; e = np.where(np.isfinite(c), np.where(np.isfinite(e), k * c + (1 - k) * e, c), e); E[t] = e
    P._E10 = E
    return E


def _bounds(P, e, horizon):
    T = P.AC.shape[0]; want = e + horizon - 1
    return min(want, T - 1), want > T - 1


def fillable(P, j, e, fill="open"):
    """(ok, reason). Locked entry bar (high == low) or no print = not fillable."""
    T = P.AC.shape[0]
    if e > T - 1: return False, "no data"
    px = P.AO[e, j] if fill == "open" else P.AC[e, j]
    if not (np.isfinite(px) and np.isfinite(P.AC[e, j])): return False, "no data"
    if P.AH[e, j] == P.AL[e, j]: return False, "locked"
    return True, ""


# ---------------------------------------------------------------- reference implementation (one trade, plain loops)
def first_passage(P, j, e, entry, stop, ks=KS, horizon=HORIZON, fill="open"):
    r = entry - stop
    if not r > 0: raise ValueError("stop must be below entry")
    ok, why = fillable(P, j, e, fill)
    if not ok: return {"fillable": False, "reason": why}
    last, trunc = _bounds(P, e, horizon); start = e if fill == "open" else e + 1
    lv = {k: entry + k * r for k in ks}; hit = {k: False for k in ks}; t_hit = {k: None for k in ks}
    mfe = 0.0; stopped = False; exit_r = None; t_exit = None; amb = False; lastc = entry
    for u in range(start, last + 1):
        o, h, l, c = P.AO[u, j], P.AH[u, j], P.AL[u, j], P.AC[u, j]
        if not np.isfinite(c): continue
        if np.isfinite(o):
            if o <= stop:
                stopped, exit_r, t_exit = True, (o - entry) / r, u - e; break
            mfe = max(mfe, (o - entry) / r)
            for k in ks:
                if not hit[k] and o >= lv[k]: hit[k], t_hit[k] = True, u - e
        if l <= stop:
            if any((not hit[k]) and h >= lv[k] for k in ks): amb = True
            stopped, exit_r, t_exit = True, -1.0, u - e; break
        mfe = max(mfe, (h - entry) / r)
        for k in ks:
            if not hit[k] and h >= lv[k]: hit[k], t_hit[k] = True, u - e
        lastc = c
    out = {"fillable": True, "hit": hit, "t_hit": t_hit, "mfe": mfe, "stopped": stopped, "exit_r": exit_r, "t_exit": t_exit,
           "ambiguous": amb, "truncated": trunc, "stale": False, "mark_r": None}
    if not stopped:
        out["mark_r"] = (lastc - entry) / r; out["stale"] = not np.isfinite(P.AC[last, j])
    return out


def realized(P, j, e, entry, stop, exit_rule, horizon=HORIZON, fill="open"):
    """realized R (gross) for one exit rule; None when not fillable. Net = gross - cost_r(entry, r)."""
    r = entry - stop
    if not r > 0: raise ValueError("stop must be below entry")
    if not fillable(P, j, e, fill)[0]: return None
    E10 = ema10(P) if exit_rule == "TRAIL_EMA10" else None
    last, _ = _bounds(P, e, 10 if exit_rule == "TIME10" else horizon); start = e if fill == "open" else e + 1
    k = 3 if exit_rule in ("FIX3", "HALF3_TRAIL") else 5; tgt = entry + k * r
    trail_rule = exit_rule in ("TRAIL_LOW5", "HALF3_TRAIL")
    cur = stop; trail_on = False; half = False; got = 0.0; lastc = entry
    def done(px):
        x = (px - entry) / r
        return 0.5 * got + 0.5 * x if half else x
    for u in range(start, last + 1):
        o, h, l, c = P.AO[u, j], P.AH[u, j], P.AL[u, j], P.AC[u, j]
        if not np.isfinite(c): continue
        if trail_rule and trail_on:
            lo5 = P.AL[max(0, u - 5):u, j]
            if np.isfinite(lo5).any(): cur = max(cur, float(np.nanmin(lo5)))
        if np.isfinite(o):
            if o <= cur: return done(o)
            if exit_rule in ("FIX3", "FIX5") and o >= tgt: return done(o)
            if exit_rule == "HALF3_TRAIL" and not half and o >= tgt: half, got = True, (o - entry) / r
        if l <= cur: return done(cur)
        if exit_rule in ("FIX3", "FIX5") and h >= tgt: return done(tgt)
        if exit_rule == "HALF3_TRAIL" and not half and h >= tgt: half, got = True, (tgt - entry) / r
        if trail_rule and c >= entry + 2 * r: trail_on = True
        if exit_rule == "TRAIL_EMA10" and u >= e + 3 and c < E10[u, j]: return done(c)
        lastc = c
    return done(lastc)


# ---------------------------------------------------------------- vectorised implementation (one entry session, many stocks)
def simulate(P, js, e, entry, stop, fill="open", horizon=HORIZON, ks=KS, exits=EXITS):
    """js: stock indices; entry, stop: arrays (adjusted). Caller guarantees fillable and stop < entry.
    Returns arrays: hit (K x n bool), t_hit (K x n, -1 = not reached), mfe, stopped, exit_r, t_exit, ambiguous, mark_r, stale,
    truncated (scalar), and gross[exit] for each exit rule."""
    js = np.asarray(js, int); entry = np.asarray(entry, float); stop0 = np.asarray(stop, float); r = entry - stop0; n = js.size
    T = P.AC.shape[0]; ksa = np.array(ks, float)
    last, trunc = _bounds(P, e, horizon); start = e if fill == "open" else e + 1
    lv = entry[None, :] + ksa[:, None] * r[None, :]
    hit = np.zeros((len(ks), n), bool); thit = np.full((len(ks), n), -1); mfe = np.zeros(n); alive = np.ones(n, bool)
    stopped = np.zeros(n, bool); exit_r = np.full(n, np.nan); t_exit = np.full(n, -1); amb = np.zeros(n, bool); lastc = entry.copy()
    with np.errstate(invalid="ignore"):
        for u in range(start, last + 1):
            o, h, l, c = P.AO[u, js], P.AH[u, js], P.AL[u, js], P.AC[u, js]
            ok = alive & np.isfinite(c); of = ok & np.isfinite(o)
            gap = of & (o <= stop0)
            exit_r = np.where(gap, (o - entry) / r, exit_r)
            oo = of & ~gap
            mfe = np.where(oo, np.maximum(mfe, (o - entry) / r), mfe)
            nh = oo[None, :] & ~hit & (o[None, :] >= lv); hit |= nh; thit = np.where(nh, u - e, thit)
            st = ok & ~gap & (l <= stop0)
            amb |= st & (~hit & (h[None, :] >= lv)).any(axis=0)
            exit_r = np.where(st, -1.0, exit_r)
            out_now = gap | st; stopped |= out_now; t_exit = np.where(out_now, u - e, t_exit)
            go = ok & ~out_now
            mfe = np.where(go, np.maximum(mfe, (h - entry) / r), mfe)
            nh = go[None, :] & ~hit & (h[None, :] >= lv); hit |= nh; thit = np.where(nh, u - e, thit)
            lastc = np.where(go, c, lastc); alive &= ~out_now
    mark_r = np.where(alive, (lastc - entry) / r, np.nan); stale = alive & ~np.isfinite(P.AC[last, js])
    res = {"hit": hit, "t_hit": thit, "mfe": mfe, "stopped": stopped, "exit_r": exit_r, "t_exit": t_exit, "ambiguous": amb, "mark_r": mark_r,
           "stale": stale, "truncated": trunc, "gross": {}}
    for ex in exits: res["gross"][ex] = _exit_vec(P, js, e, entry, stop0, fill, horizon, ex)
    return res


def _exit_vec(P, js, e, entry, stop0, fill, horizon, rule):
    r = entry - stop0; n = js.size
    last, _ = _bounds(P, e, 10 if rule == "TIME10" else horizon); start = e if fill == "open" else e + 1
    k = 3 if rule in ("FIX3", "HALF3_TRAIL") else 5; tgt = entry + k * r
    fix = rule in ("FIX3", "FIX5"); halfr = rule == "HALF3_TRAIL"; trail_rule = rule in ("TRAIL_LOW5", "HALF3_TRAIL"); emar = rule == "TRAIL_EMA10"
    E10 = ema10(P) if emar else None
    cur = stop0.copy(); alive = np.ones(n, bool); out = np.full(n, np.nan); half = np.zeros(n, bool); got = np.zeros(n); trail = np.zeros(n, bool); lastc = entry.copy()
    with np.errstate(invalid="ignore"), warnings.catch_warnings():
        warnings.simplefilter("ignore", RuntimeWarning)
        for u in range(start, last + 1):
            o, h, l, c = P.AO[u, js], P.AH[u, js], P.AL[u, js], P.AC[u, js]
            ok = alive & np.isfinite(c)
            if trail_rule:
                lo5 = np.nanmin(P.AL[max(0, u - 5):u, js], axis=0)
                cur = np.where(trail & ok & np.isfinite(lo5), np.maximum(cur, lo5), cur)
            of = ok & np.isfinite(o); px = np.full(n, np.nan)
            gap = of & (o <= cur); px = np.where(gap, o, px)
            if fix:
                tg = of & ~gap & (o >= tgt); px = np.where(tg, o, px)
            if halfr:
                hs = of & ~gap & ~half & (o >= tgt); got = np.where(hs, (o - entry) / r, got); half |= hs
            rem = ok & ~np.isfinite(px)
            sl = rem & (l <= cur); px = np.where(sl, cur, px); rem &= ~sl
            if fix:
                th = rem & (h >= tgt); px = np.where(th, tgt, px); rem &= ~th
            if halfr:
                hs = rem & ~half & (h >= tgt); got = np.where(hs, (tgt - entry) / r, got); half |= hs
            if trail_rule: trail |= rem & (c >= entry + 2 * r)
            if emar and u >= e + 3:
                ex = rem & (c < E10[u, js]); px = np.where(ex, c, px); rem &= ~ex
            lastc = np.where(rem, c, lastc)
            dn = ok & np.isfinite(px); x = (px - entry) / r
            out = np.where(dn, np.where(half, 0.5 * got + 0.5 * x, x), out); alive &= ~dn
    x = (lastc - entry) / r
    return np.where(alive, np.where(half, 0.5 * got + 0.5 * x, x), out)


# ---------------------------------------------------------------- stops (signal day t, all in adjusted prices)
def stop_raw(P, kind, t, js, entry, adr):
    """stop before the floor / ceiling. ADR kinds are measured from the entry; structure kinds from day t's bars.
    CL15 = 1.5 normal days under the signal close (ENGINE_B's own stop); LOW5P = lowest low of t-5..t-1 (AVWAP's own stop)."""
    js = np.asarray(js, int)
    with np.errstate(invalid="ignore"), warnings.catch_warnings():
        warnings.simplefilter("ignore", RuntimeWarning)
        if kind == "ADR1": return entry * (1 - adr / 100)
        if kind == "ADR15": return entry * (1 - 1.5 * adr / 100)
        if kind == "LOW3": return np.nanmin(P.AL[t - 2:t + 1, js], axis=0)
        if kind == "DAYLOW": return P.AL[t, js].astype(float)
        if kind == "MID": return (P.AH[t, js] + P.AL[t, js]) / 2
        if kind == "CL15": return P.AC[t, js] * (1 - 1.5 * adr / 100)
        if kind == "LOW5P": return np.nanmin(P.AL[t - 5:t, js], axis=0)
    raise ValueError(kind)


def apply_bounds(entry, stop, adr):
    """floor: risk under 0.5 normal days is widened to 0.5 normal days (this includes an open at or under a structure stop);
    ceiling: risk above 2.5 normal days is 'too wide' and excluded. Returns (stop, widened, too_wide, open_under_stop)."""
    with np.errstate(invalid="ignore"):
        risk = (entry - stop) / entry * 100
        under = stop >= entry
        widened = np.isfinite(risk) & (risk < FLOOR_ADR * adr)
        st = np.where(widened, entry * (1 - FLOOR_ADR * adr / 100), stop)
        too_wide = np.isfinite(risk) & (risk > CEIL_ADR * adr)
    return st, widened, too_wide, under


# ---------------------------------------------------------------- universe
def fund_like(P, t, lookback=250, min_med_range=0.004):
    """True for cash-like funds / ETFs: median daily (high - low) / close over the trailing `lookback` sessions up to t under 0.4%
    (web/tools/regime.py's fund-like rule, as-of t). In R units such an instrument is meaningless: 0.40% cost on a 0.01% risk is 40R.
    regime.py also removes names on NSE_ETF_list.csv; that list is not in the cloud copy, so index ETFs (range ~1%+) stay in."""
    with np.errstate(invalid="ignore", divide="ignore"), warnings.catch_warnings():
        warnings.simplefilter("ignore", RuntimeWarning)
        w = slice(max(0, t - lookback + 1), t + 1)
        med = np.nanmedian((P.AH[w] - P.AL[w]) / P.AC[w], axis=0)
    return np.isfinite(med) & (med < min_med_range)


# Fund screen (round 3, 13 Nov 2026), replacing the round-2 substring heuristic (whose "ETF" pattern also matched JETFREIGHT, a company).
# DATA-DRIVEN and auditable. A symbol is a fund if
#   (a) its 250-session median daily (high - low) / close is under 0.4%, as-of each evening (fund_like above; a per-day rule), OR
#   (b) it is on FUND_SEED below: exact tickers only, no substring matching anywhere, OR
#   (c) it is NOT on the seed list, AND its median 20-session turnover over the store is under Rs 100 crore a day, AND its median daily
#       range over the store is under 3.0%, AND EITHER its same-day close-to-close return correlation with any seed fund is 0.93 or more
#       (at least 120 shared sessions) OR its one-session-lagged correlation (either direction) with any seed fund is 0.80 or more.
#       History: (c) was first set at 0.90 with no turnover guard; that wrongly caught INFY (0.9076 with AXISTECETF, range 1.96%), so the
#       orchestrator changed it to 0.93 plus the turnover guard on that evidence, before any result on the new screen was seen.
# (c) is computed ONCE over the whole store: it is a property of the instrument (does it track an index or a metal?), not a trading
# signal. It uses data after any given signal date; that is accepted for an instrument-type label and listed under the map's limits.
# Seed additions in round 3 by name (accepted by the orchestrator): see SEED_ADDED_R3.
#   (d) basket test (added after the second audit found MODEFENCE, a defence fund with no partner in the seed): a symbol not caught by
#       (b) or (c), with 120+ sessions of returns, whose daily return correlates 0.90 or more with the equal-weight average return of the
#       15 non-excluded liquid stocks most correlated with it (liquid = ever in score_day's liquid mask in the store; the 15 chosen by
#       pairwise return correlation over 120+ shared sessions), with median 20-session turnover under Rs 100 crore and median range
#       under 3.0%. A fund tracks a basket almost exactly; the second audit measured operating companies topping out near 0.86.
# ASK LOCAL: replace all of this with the real NSE ETF list (NSE_ETF_list.csv, read by web/tools/regime.py on the local machine).
FUND_SEED = (
    # 72 confirmed in round 2
    "ALPHA", "AUTOBEES", "AXISGOLD", "AXISILVER", "BANKBEES", "BANKIETF", "BANKNIFTY1", "BSLGOLDETF", "CPSEETF", "EGOLD", "ESILVER", "FMCGIETF", "GOLD1", "GOLDADD",
    "GOLDBEES", "GOLDBETA", "GOLDCASE", "GOLDETF", "GOLDETFADD", "GOLDIETF", "GOLDSHARE", "GROWWGOLD", "HDFCGOLD", "HDFCNIFBAN", "HDFCNIFTY", "HDFCSILVER", "HDFCSML250",
    "HNGSNGBEES", "ITBEES", "ITIETF", "JUNIORBEES", "LICMFGOLD", "LIQUIDCASE", "LOWVOLIETF", "MAFANG", "METAL", "METALIETF", "MID150BEES", "MIDCAPETF", "MIDCAPIETF",
    "MOGOLD", "MOM30IETF", "MOMENTUM50", "MON100", "NEXT50IETF", "NIFTY1", "NIFTYBEES", "NIFTYBETA", "NIFTYETF", "NIFTYIETF", "OILIETF", "PHARMABEES", "PSUBNKBEES",
    "PVTBANIETF", "SBISILVER", "SETFGOLD", "SETFNIF50", "SETFNIFBK", "SETFNN50", "SILVER", "SILVER1", "SILVERADD", "SILVERAG", "SILVERBEES", "SILVERBETA", "SILVERCASE",
    "SILVERETF", "SILVERIETF", "TATAGOLD", "TATSILV", "TOP10ADD", "UTINIFTETF",
    # other exchange-traded funds in the store, written out one by one (round 2's pattern hits minus JETFREIGHT, a logistics company)
    "ABSLBANETF", "ALPHAETF", "ALPL30IETF", "AUTOIETF", "AXISBNKETF", "AXISBPSETF", "AXISCETF", "AXISHCETF", "AXISTECETF", "BANK10BETF", "BANKBETF", "BANKETF",
    "BANKETFADD", "BBETF0432", "BBNPNBETF", "BNKETFAXIS", "BSE500IETF", "BSLSENETFG", "CASHIETF", "COMMOIETF", "CONSUMBEES", "CONSUMIETF", "DIVOPPBEES", "EBBETF0425",
    "EBBETF0430", "EBBETF0431", "EBBETF0433", "EVIETF", "FARBEES", "FINIETF", "GILT5YBEES", "GSEC10IETF", "GSEC5IETF", "HEALTHIETF", "HYBRIDETF", "INFRABEES",
    "INFRAIETF", "INSUREIETF", "ITETF", "ITETFADD", "LICNETFGSC", "LICNETFN50", "LICNETFSEN", "LIQGRWBEES", "LIQUIDBEES", "LIQUIDBETF", "LIQUIDETF", "LIQUIDIETF",
    "LTGILTBEES", "MANUFGBEES", "MIDSELIETF", "NETF", "NEXT50ETF", "NIF100BEES", "NIF100IETF", "NIF10GETF", "NIF5GETF", "NIFITETF", "NIFTYBETF", "NV20BEES", "NV20IETF",
    "PHARMAIETF", "POWERIETF", "PSUBNKIETF", "QUAL30IETF", "SBIDEFETF", "SBIETFCON", "SBIETFIT", "SBIETFPB", "SBIETFQLTY", "SBILIQETF", "SBINEQWETF", "SBISMLETF",
    "SBIVALETF", "SDL26BEES", "SENSEXETF", "SENSEXIETF", "SETF10GILT", "SHARIABEES", "SILVRETF", "SMALLIETF", "SNXT30BEES", "TNIDETF", "TOP15IETF", "TWCGOLDETF",
    "UTIBANKETF", "UTISENSETF", "VAL30IETF",
    # liquid / gold / index funds from round 2's rule list
    "AONELIQUID", "GOLDAXIS", "LIQUID", "LIQUID1", "LIQUIDADD", "LIQUIDPLUS", "MASPTOP50", "HDFCLIQUID", "GROWWLIQID", "SBIGOLD",
    # added in round 3 by name: SILVERAXIS (round-2 hand list, never liquid in the window), MOMMIDCAP (auditor-identified; under 120
    # shared sessions so (c) cannot see it), ICICIB22 (Bharat 22 fund, correlation 0.869), MOREALTY, MOCAPITAL, ENERGY (sector funds,
    # correlation 0.80-0.83 with sector funds); review these six against the NSE list
    "SILVERAXIS", "MOMMIDCAP", "ICICIB22", "MOREALTY", "MOCAPITAL", "ENERGY",
    # restored: on round 2's hand list but not among the 72 liquid in the window; a Nasdaq fund that clause (c) cannot see (0.66 / lagged 0.29)
    "MONQ50",
    # added after the second audit (sector funds with no partner in the seed): see SEED_ADDED_R3
    "MODEFENCE", "GROWWDEFNC", "GROWWPOWER")
CORR_MIN, CORR_LAG_MIN, CORR_RANGE_MAX, CORR_MIN_OVERLAP, TURNOVER_MAX_LAKH = 0.93, 0.80, 3.0, 120, 10000.0   # 10,000 lakh = Rs 100 crore
BASKET_N, BASKET_MIN = 15, 0.90
SEED_ADDED_R3 = {"ICICIB22": "Bharat 22 fund; correlation 0.869, under the line", "SILVERAXIS": "silver fund on the round-2 hand list; never liquid in the window",
                 "MOMMIDCAP": "auditor-identified fund; under 120 shared sessions, so (c) cannot see it", "MOREALTY": "realty sector fund; correlation 0.80-0.83 with sector funds",
                 "MOCAPITAL": "capital-market sector fund; correlation 0.80-0.83", "ENERGY": "energy sector fund; correlation 0.80-0.83",
                 "MONQ50": "Nasdaq Q50 fund on round 2's hand list, omitted from the first round-3 seed; clause (c) cannot see it (0.66, lagged 0.29)",
                 "MODEFENCE": "Nifty India Defence fund (unit price about Rs 98, 309 liquid stock-days); no defence fund in the seed, so (c) could not see it (second audit)",
                 "GROWWDEFNC": "defence index fund (second audit; basket correlation 0.954)",
                 "GROWWPOWER": "power-sector fund by its ticker, unit price near issue price, 0.863 with ENERGY; basket correlation 0.833 is under the (d) line (second audit)"}
FUND_PATTERN = ()                    # kept for importers; round 3 uses no substring matching
FUND_RULE_LIST = FUND_SEED           # alias kept for importers
FUND_HAND_LIST = ()                  # alias kept for importers
_SCREEN = {}                         # sym -> {"clause", "corr", "partner", "lag", "median_range_pct"} once fund_screen(P) has run


def _corr_cols(x, Y):
    """Pearson correlation of vector x with each column of Y over rows where both are finite; (corr, overlap count)"""
    m = np.isfinite(x)[:, None] & np.isfinite(Y); n = m.sum(axis=0)
    xx = np.where(m, x[:, None], 0.0); yy = np.where(m, Y, 0.0)
    with np.errstate(invalid="ignore", divide="ignore"):
        mx = xx.sum(0) / n; my = yy.sum(0) / n
        cov = (np.where(m, (xx - mx) * (yy - my), 0.0)).sum(0)
        vx = (np.where(m, (xx - mx) ** 2, 0.0)).sum(0); vy = (np.where(m, (yy - my) ** 2, 0.0)).sum(0)
        return cov / np.sqrt(vx * vy), n


def ever_liquid(P):
    """True for symbols in score_day's liquid mask on at least one scorable session of the store (cached)"""
    if getattr(P, "_EVERLIQ", None) is None:
        from stalk_core import score_day
        ev = np.zeros(P.AC.shape[1], bool)
        for t in range(62, P.AC.shape[0]):
            S = score_day(P, t)
            if S is not None: ev |= S["liq"]
        P._EVERLIQ = ev
    return P._EVERLIQ


def fund_screen(P, liquid=None):
    """clauses (b) and (c) over the whole store; cached on the panel and in _SCREEN. Returns {sym: info} for every symbol (fund or not)
    with its best same-session correlation to a seed fund and partner, the best lagged one, and the clause that caught it ('' = not a fund)."""
    if getattr(P, "_FUNDSCREEN", None) is not None: return P._FUNDSCREEN
    R = P.RET; T, N = R.shape
    with np.errstate(invalid="ignore", divide="ignore"), warnings.catch_warnings():
        warnings.simplefilter("ignore", RuntimeWarning)
        mrange = np.nanmedian((P.AH - P.AL) / P.AC, axis=0) * 100
        to20 = np.full((T, N), np.nan)
        for t in range(19, T): to20[t] = np.nanmedian(P.TO[t - 19:t + 1], axis=0)
        mto = np.nanmedian(to20, axis=0)            # median over the store of the 20-session median turnover, Rs lakh
    seed_idx = [i for i, s in enumerate(P.syms) if s in set(FUND_SEED)]
    best = np.full(N, -np.inf); bestp = np.full(N, -1); bestl = np.full(N, -np.inf); bestlp = np.full(N, -1); bestll = np.zeros(N, int)
    for k in seed_idx:
        x = R[:, k]
        for lag in (0, 1, -1):
            if lag == 0: c, n = _corr_cols(x, R)
            elif lag == 1: c, n = _corr_cols(x[:-1], R[1:])      # the symbol moves one session after the seed fund
            else: c, n = _corr_cols(x[1:], R[:-1])               # the symbol moves one session before
            c = np.where((n >= CORR_MIN_OVERLAP) & np.isfinite(c), c, -np.inf); c[k] = -np.inf
            if lag == 0: upd = c > best; best = np.where(upd, c, best); bestp = np.where(upd, k, bestp)
            else: upd = c > bestl; bestl = np.where(upd, c, bestl); bestlp = np.where(upd, k, bestlp); bestll = np.where(upd, lag, bestll)
    out = {}
    seed = set(FUND_SEED)
    cl_bc = np.array([(s in seed) or (np.isfinite(mrange[j]) and mrange[j] < CORR_RANGE_MAX and np.isfinite(mto[j]) and mto[j] < TURNOVER_MAX_LAKH and (best[j] >= CORR_MIN or bestl[j] >= CORR_LAG_MIN))
                      for j, s in enumerate(P.syms)])
    # (d) basket test
    liq = ever_liquid(P) if liquid is None else liquid
    pool = np.where(liq & ~cl_bc)[0]; Rp = R[:, pool]; nret = np.isfinite(R).sum(axis=0); bcorr = np.full(N, np.nan)
    for j in np.where(~cl_bc & (nret >= CORR_MIN_OVERLAP))[0]:
        c, n = _corr_cols(R[:, j], Rp); c = np.where((n >= CORR_MIN_OVERLAP) & np.isfinite(c) & (pool != j), c, -np.inf)
        top = np.argsort(-c)[:BASKET_N]; top = top[np.isfinite(c[top])]
        if top.size < BASKET_N: continue
        with warnings.catch_warnings():
            warnings.simplefilter("ignore", RuntimeWarning)
            bk = np.nanmean(Rp[:, top], axis=1)
        cc, nn = _corr_cols(R[:, j], bk[:, None])
        if nn[0] >= CORR_MIN_OVERLAP and np.isfinite(cc[0]): bcorr[j] = cc[0]
    for j, s in enumerate(P.syms):
        rg = mrange[j]; okr = np.isfinite(rg) and rg < CORR_RANGE_MAX and np.isfinite(mto[j]) and mto[j] < TURNOVER_MAX_LAKH
        if s in seed: cl = "b seed"
        elif okr and best[j] >= CORR_MIN: cl = "c corr"
        elif okr and bestl[j] >= CORR_LAG_MIN: cl = "c lagged corr"
        elif okr and np.isfinite(bcorr[j]) and bcorr[j] >= BASKET_MIN: cl = "d basket"
        else: cl = ""
        out[s] = {"clause": cl, "corr": round(float(best[j]), 4) if np.isfinite(best[j]) else None, "partner": P.syms[bestp[j]] if bestp[j] >= 0 else None,
                  "lag_corr": round(float(bestl[j]), 4) if np.isfinite(bestl[j]) else None, "lag_partner": P.syms[bestlp[j]] if bestlp[j] >= 0 else None, "lag": int(bestll[j]),
                  "median_range_pct": round(float(rg), 3) if np.isfinite(rg) else None, "median_turnover_cr": round(float(mto[j]) / 100, 1) if np.isfinite(mto[j]) else None,
                  "basket_corr": round(float(bcorr[j]), 4) if np.isfinite(bcorr[j]) else None, "ever_liquid": bool(liq[j]),
                  "unit_price": round(float(P.C[np.where(np.isfinite(P.C[:, j]))[0][-1], j]), 2) if hasattr(P, "C") and np.isfinite(P.C[:, j]).any() else None}
    P._FUNDSCREEN = out; _SCREEN.clear(); _SCREEN.update(out)
    return out


def fund_symbol(sym, P=None):
    """the clause that makes `sym` a fund ('b seed', 'c corr', 'c lagged corr'), else ''. Clause (c) needs the store: pass P, or call
    fund_screen(P) once first; without it only the seed list is known. (Clause (a), the per-day range rule, is fund_like(P, t).)"""
    if P is not None: fund_screen(P)
    if sym in _SCREEN: return _SCREEN[sym]["clause"]
    return "b seed" if sym in FUND_SEED else ""


def fund_symbol_mask(P):
    if getattr(P, "_FUNDSYM", None) is None:
        sc = fund_screen(P); P._FUNDSYM = np.array([bool(sc[s]["clause"]) for s in P.syms])
    return P._FUNDSYM


def universe(P, t, S):
    """the map's universe on evening t: score_day's liquid mask minus clause (a) (fund_like, as-of t) minus clauses (b) and (c) (fund_screen)"""
    return S["liq"] & ~fund_like(P, t) & ~fund_symbol_mask(P)


def rank_order(P, t, S, js):
    """the portfolio / paper ranking: 63-session strength high to low, ties by 20-session median turnover high to low"""
    js = np.asarray(js, int)
    with warnings.catch_warnings():
        warnings.simplefilter("ignore", RuntimeWarning)
        to = np.nanmedian(P.TO[t - 19:t + 1, js], axis=0)
    return js[np.lexsort((-np.nan_to_num(to, nan=-1), -np.nan_to_num(S["rs"][js], nan=-1)))]


class HalfTrail:
    """HALF3_TRAIL stepped one session at a time (portfolio and paper ledger). Same bar rules as realized(..., 'HALF3_TRAIL');
    test_asym_core.py asserts equal R. Fractions: 1.0 held at entry, 0.5 after the +3R sale, 0 when out."""
    def __init__(self, P, j, e, entry, stop, fill="open", horizon=HORIZON):
        self.P, self.j, self.e, self.entry, self.stop0, self.cur, self.r = P, j, e, entry, stop, stop, entry - stop
        self.start = e if fill == "open" else e + 1; self.last = e + horizon - 1; self.trail = False; self.half = False; self.got = 0.0
        self.lastc = entry; self.done = False; self.exit_r = None; self.reason = None; self.events = []    # (session, fraction sold, price)
    def step(self, u):
        """process bar u (call in order for u = start .. last). Returns list of (fraction, price) sold on this bar."""
        P, j = self.P, self.j; sold = []
        if self.done or u < self.start: return sold
        o, h, l, c = P.AO[u, j], P.AH[u, j], P.AL[u, j], P.AC[u, j]
        if np.isfinite(c):
            if self.trail:
                lo5 = P.AL[max(0, u - 5):u, j]
                if np.isfinite(lo5).any(): self.cur = max(self.cur, float(np.nanmin(lo5)))
            tgt = self.entry + 3 * self.r; out = None
            if np.isfinite(o):
                if o <= self.cur: out = (o, "gap under stop")
                elif not self.half and o >= tgt: self.half, self.got = True, (o - self.entry) / self.r; sold.append((0.5, o))
            if out is None and l <= self.cur: out = (self.cur, "stop" if self.cur <= self.stop0 else "trail stop")
            if out is None:
                if not self.half and h >= tgt: self.half, self.got = True, 3.0; sold.append((0.5, tgt))
                if c >= self.entry + 2 * self.r: self.trail = True
                self.lastc = c
            else:
                sold.append((0.5 if self.half else 1.0, out[0])); self._finish(out[0], out[1]); return sold
        if u >= self.last: sold.append((0.5 if self.half else 1.0, self.lastc)); self._finish(self.lastc, "horizon")
        return sold
    def _finish(self, px, why):
        x = (px - self.entry) / self.r; self.exit_r = 0.5 * self.got + 0.5 * x if self.half else x; self.done = True; self.reason = why
    def mark_r(self):
        x = (self.lastc - self.entry) / self.r
        return 0.5 * self.got + 0.5 * x if self.half else x


# ---------------------------------------------------------------- stock types and traits (signal evening t)
def stock_types(P, t, S, first):
    """The six types of web/tools/winners_polymorphic.py, judged on the evening of t (the evening before the entry). Returns int
    array 0..5 = TYPES. Same definitions, factored here so the map and the board use one copy."""
    with np.errstate(invalid="ignore", divide="ignore"):
        hi120 = (P.AC[t] / np.nanmax(P.AH[t - 119:t + 1], axis=0) - 1) * 100
        r20 = (P.AC[t] / P.AC[t - 20] - 1) * 100
        young = (t - first) <= 120
        rs, below = S["rs"], S["below"]
        return np.where(young, 0, np.where((hi120 <= -30) & (rs < 50), 1, np.where((r20 >= 20) | ((rs >= 90) & (below <= 0)), 2,
                        np.where((rs >= 70) & (below > 0) & (below <= 3), 3, np.where((rs >= 70) & (below > 3), 4, 5)))))


def traits(P, t, S, lDQ):
    """Trait values on the evening of t (data at or before the close of t only). Definitions as winners_polymorphic.py /
    engine_rules.day_signals; risk_low3_pct is the LOW3 stop's distance under the SIGNAL close (not the next open)."""
    AC, AH, AL, V, RET = P.AC, P.AH, P.AL, P.V, P.RET; N = P.N; liq = S["liq"]
    with np.errstate(all="ignore"), warnings.catch_warnings():
        warnings.simplefilter("ignore", RuntimeWarning)
        zs = np.stack([(lDQ[u] - np.nanmean(lDQ[u - 20:u], axis=0)) / np.nanstd(lDQ[u - 20:u], axis=0) for u in range(t - 9, t + 1)])
        acc = ((zs > 1) & (RET[t - 9:t + 1] > 0)).sum(axis=0).astype(float)
        thh = np.zeros(N)
        for g in np.unique(P.th[liq]):
            if g == P.q_id: continue
            m = liq & (P.th == g)
            if m.sum() >= 4: thh[m] = (RET[t][m] >= 0.05).sum()
        thh_other = thh - (RET[t] >= 0.05)
        low3 = np.nanmin(AL[t - 2:t + 1], axis=0)
        return {"coil3": S["coil"], "adr_pct": S["adr"], "ret5_pct": (AC[t] / AC[t - 5] - 1) * 100, "rs63": S["rs"], "below_adr": S["below"],
                "vol_x": V[t] / np.nanmedian(V[t - 49:t + 1], axis=0), "close_in_range": P.cir[t], "accum10": acc, "theme_hot_other": thh_other,
                "risk_low3_pct": (AC[t] - low3) / AC[t] * 100}


# ---------------------------------------------------------------- statistics
def boot(xs, n=2000, block=10, seed=11):
    """10-session block bootstrap over the series of per-day values (days in order), as in the repo's studies. Returns mean,
    90% range, and a one-sided p for 'mean > 0' = share of re-centred bootstrap means at or above the observed mean (shifted null),
    (1 + count) / (n + 1). None when fewer than 2 blocks of days."""
    xs = np.asarray([x for x in xs if np.isfinite(x)], float)
    if xs.size < 2 * block: return None
    rng = np.random.default_rng(seed); nb = int(np.ceil(xs.size / block))
    st = rng.integers(0, xs.size - block + 1, size=(n, nb))
    idx = (st[:, :, None] + np.arange(block)[None, None, :]).reshape(n, -1)[:, :xs.size]
    ms = xs[idx].mean(axis=1); m = float(xs.mean())
    lo, hi = np.percentile(ms, [5, 95]); p = (1 + int(((ms - m) >= m).sum())) / (n + 1)
    return {"mean": round(m, 4), "lo": round(float(lo), 4), "hi": round(float(hi), 4), "p": round(p, 4), "days": int(xs.size)}


def bh(ps):
    """Benjamini-Hochberg q-values (same order as ps)."""
    ps = np.asarray(ps, float); m = ps.size
    if m == 0: return ps
    o = np.argsort(ps); q = ps[o] * m / np.arange(1, m + 1)
    q = np.minimum.accumulate(q[::-1])[::-1]; out = np.empty(m); out[o] = np.minimum(q, 1.0)
    return out
