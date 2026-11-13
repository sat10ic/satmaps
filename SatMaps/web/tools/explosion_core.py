#!/usr/bin/env python3
"""Explosion core (14 Nov 2026): the explosive day itself (upper circuits and 10%+ days), the signs the evening before, and the
buy-stop order a trader can place that evening. Pure functions on the stalk_core panel (numpy only). Used by
tools/research/explosion_signs.py (the study) and web/tools/build_explosion_watch.py (tonight's names), so what is shown is what was
tested. Unit tests: web/tools/test_explosion_core.py.

EVENTS on session d (raw prices from the NSE daily file)
  closes at high   raw close within one tick of the raw high: |high - close| <= max(0.05, 0.05% of close)
  UC20/UC10/UC5    closes at high AND the return against the file's previous close is within 0.15 points of +20 / +10 / +5 percent.
                   INFERENCE: the daily file does not print the stock's band; a stock with no band (futures and options) that happens to
                   close at its high at +10.0% is counted too, and a band change is invisible.
  BIG10            return against the file's previous close of +10% or more, locked or not
  EXPLOSION        UC20 or UC10 or BIG10 (UC5 is reported separately)
  shape            gap = open against the previous close: GAP 5%+, RUN under 3%, MIXED between
  locked           high == low (one price all session: nobody could buy)
  Corporate-action days (stalk_core: |return| > 25%) have no return, so they are never events.

BUY-STOP (placed on the evening of t for session d = t+1; adjusted prices, consistent with the raw prices on t)
  trigger = the high of t x 1.001. Fills on d only if d's high reaches it and d is not locked: at the trigger, or at the open when
  the open is above the trigger. Gap-skip variant: no trade when the open is more than 4% above the trigger.
  initial stop = the low of t, floor 0.5 normal days and ceiling 2.5 normal days of risk measured from the TRIGGER (known the evening
  before; asym_core.apply_bounds); an order whose risk would exceed the ceiling is not placed. A fill above the trigger (gap) keeps
  the same stop, so its risk is wider than planned and R is measured against the actual fill.
  Entry day (cannot be ordered from daily bars), both bounds:
    pessimistic  the whole entry bar counts in asym_core order (open under the stop: out at the open; low at or under the stop: -1R,
                 stop assumed first; otherwise targets reached by the day's high count). This is asym_core.simulate with fill="open".
    optimistic   if the entry day's low is at or under the stop but the close is at or above the entry, the low (and an open under the
                 stop) is ignored: the trade lives on; the day's high still counts. Otherwise identical to pessimistic.
  After the entry day: asym_core.simulate (first passage +2/+3/+5/+8R, HALF3_TRAIL, FIX3, TIME10), horizon 40 sessions counted from
  the entry session, cost 0.40% round trip in R.
"""
import warnings
from contextlib import contextmanager
import numpy as np
import asym_core as A

BANDS = (20, 10, 5)
BAND_TOL_PP = 0.15
GAP_PCT, RUN_PCT = 5.0, 3.0
SHAPES = ("RUN", "MIXED", "GAP")
TRIG_X = 1.001
GAP_SKIP = 0.04
LARGE_TO_LAKH = 2500.0          # 20-session median turnover of Rs 25 crore (the file's turnover is in Rs lakh)
MIN_PRICE = 20.0
EXITS = ("HALF3_TRAIL", "FIX3", "TIME10")
STATES = ["rising", "choppy", "falling"]


# ---------------------------------------------------------------- events (pure, raw prices)
def tick_tol(close):
    return np.maximum(0.05, 0.0005 * np.asarray(close, float))


def closes_at_high(close, high):
    close, high = np.asarray(close, float), np.asarray(high, float)
    with np.errstate(invalid="ignore"):
        return np.isfinite(close) & np.isfinite(high) & (np.abs(high - close) <= tick_tol(close) + 1e-9)   # 1e-9: float noise (21.05 - 21)


def infer_uc(close, high, ret_pct):
    """band 20 / 10 / 5 when the close is at the high and the return is within BAND_TOL_PP points of the band; else 0"""
    ah = closes_at_high(close, high); r = np.asarray(ret_pct, float); out = np.zeros(np.shape(r), int)
    with np.errstate(invalid="ignore"):
        for b in BANDS:
            out = np.where((out == 0) & ah & (np.abs(r - b) <= BAND_TOL_PP), b, out)
    return out


def shape_code(open_, prev):
    """0 RUN (open < 3% above the previous close), 1 MIXED (3-5%), 2 GAP (5%+), -1 unknown"""
    with np.errstate(invalid="ignore", divide="ignore"):
        g = (np.asarray(open_, float) / np.asarray(prev, float) - 1) * 100
        return np.where(~np.isfinite(g), -1, np.where(g >= GAP_PCT, 2, np.where(g < RUN_PCT, 0, 1))), g


def is_explosion(uc, ret_pct):
    with np.errstate(invalid="ignore"):
        return (uc == 20) | (uc == 10) | (np.asarray(ret_pct, float) >= 10)


def events(P):
    """T x N arrays for every print in the panel."""
    with np.errstate(invalid="ignore", divide="ignore"):
        ret = P.RET * 100
        prev = P.C / (1 + P.RET)
        uc = infer_uc(P.C, P.Hh, ret)
        shp, gap = shape_code(P.O, prev)
        locked = np.isfinite(P.Hh) & (P.Hh == P.L)
        expl = is_explosion(uc, ret)
        return {"ret": ret, "uc": uc, "big10": ret >= 10, "expl": expl, "shape": shp, "gap": gap, "locked": locked,
                "at_high": closes_at_high(P.C, P.Hh), "valid": np.isfinite(ret) & np.isfinite(P.C)}


# ---------------------------------------------------------------- precomputed history (data at or before each session only)
class Ctx: pass


def precompute(P, ev):
    T, N = P.T, P.N; X = Ctx()
    is10 = ev["big10"] & ev["valid"]; isuc = ev["uc"] > 0
    X.c10 = np.vstack([np.zeros((1, N)), np.cumsum(is10, axis=0)])           # count over u in [a, b] = c[b+1] - c[a]
    X.cuc = np.vstack([np.zeros((1, N)), np.cumsum(isuc, axis=0)])
    last = np.full((T, N), -1); cur = np.full(N, -1)
    for t in range(T): cur = np.where(is10[t], t, cur); last[t] = cur
    X.last10 = last
    fin = np.isfinite(P.C); X.first = np.where(fin.any(axis=0), np.argmax(fin, axis=0), T)
    with np.errstate(all="ignore"), warnings.catch_warnings():
        warnings.simplefilter("ignore", RuntimeWarning)
        lDQ = np.log(np.where(P.DQ > 0, P.DQ, np.nan)); Z = np.full((T, N), np.nan)
        for u in range(20, T): Z[u] = (lDQ[u] - np.nanmean(lDQ[u - 20:u], axis=0)) / np.nanstd(lDQ[u - 20:u], axis=0)
        X.Z = Z
        X.cacc = np.vstack([np.zeros((1, N)), np.cumsum((Z > 1) & (P.RET > 0), axis=0)])
        X.TK = P.TO * 1e5 / P.NT
    st = np.zeros((T, N)); s = np.zeros(N)
    with np.errstate(invalid="ignore"):
        for t in range(T): s = np.where(P.RET[t] > 0, s + 1, 0); st[t] = s
    X.streak = st
    return X


def universe_mask(P, t, S):
    """score_day's liquid mask minus the asym_core fund screens, raw close at least Rs 20"""
    with np.errstate(invalid="ignore"):
        return A.universe(P, t, S) & (P.C[t] >= MIN_PRICE)


# ---------------------------------------------------------------- signs on the evening of t
def day_features(P, t, S, U, X, ev, hot_tape=np.nan):
    """every sign, as arrays over all N stocks, from data at or before the close of t. U = the evening's universe (theme counts use it)."""
    AC, AH, AL, V, RET, C, TO = P.AC, P.AH, P.AL, P.V, P.RET, P.C, P.TO; N = P.N; adr = S["adr"]
    a = max(0, t - 249)
    with np.errstate(all="ignore"), warnings.catch_warnings():
        warnings.simplefilter("ignore", RuntimeWarning)
        f = {}
        f["n10_250"] = X.c10[t + 1] - X.c10[a]
        f["n10_60"] = X.c10[t + 1] - X.c10[max(0, t - 59)]
        f["nuc_250"] = X.cuc[t + 1] - X.cuc[a]
        l10 = X.last10[t]; f["since10"] = np.where((l10 >= 0) & (l10 >= a), t + 1 - l10, 9999.0)   # sessions from the 10%+ day to session d=t+1
        f["since10_split"] = f["since10"]
        f["adr"] = adr
        f["price"] = C[t].astype(float)
        f["turnover"] = np.nanmedian(TO[t - 19:t + 1], axis=0) / 100
        f["young"] = ((t - X.first) <= 120).astype(float)
        f["below20"] = S["below"]
        f["from_hi250"] = (1 - AC[t] / np.nanmax(AH[a:t + 1], axis=0)) * 100
        f["above50"] = (AC[t] > np.nanmean(AC[t - 49:t + 1], axis=0)).astype(float)
        f["above20"] = (AC[t] > np.nanmean(AC[t - 19:t + 1], axis=0)).astype(float)
        f["rs63"] = S["rs"]
        ret5 = (AC[t] / AC[t - 5] - 1) * 100
        f["ret5"] = ret5; f["ret20"] = (AC[t] / AC[t - 20] - 1) * 100
        f["coil3"] = S["coil"]; f["nr7"] = S["nr7"].astype(float); f["inside"] = S["inside"].astype(float)
        med50 = np.nanmedian(V[t - 49:t + 1], axis=0)
        f["vol_x"] = V[t] / med50; f["vol3_x"] = np.nanmean(V[t - 2:t + 1], axis=0) / med50
        sp = (np.nanmax(AC[t - 4:t + 1], axis=0) - np.nanmin(AC[t - 4:t + 1], axis=0)) / AC[t] * 100 / adr
        f["spread5_raw"] = sp
        ok = U & np.isfinite(sp); terc = np.full(N, np.nan)
        if ok.sum() >= 3:
            q1, q2 = np.quantile(sp[ok], [1 / 3, 2 / 3]); terc = np.where(np.isfinite(sp), np.where(sp <= q1, 0, np.where(sp <= q2, 1, 2)), np.nan)
        f["spread5"] = terc
        f["deliv_z"] = X.Z[t]
        f["accum10"] = X.cacc[t + 1] - X.cacc[t - 9]
        f["ticket_x"] = np.nanmedian(X.TK[t - 4:t + 1], axis=0) / np.nanmedian(X.TK[t - 59:t - 4], axis=0)
        f["cir"] = P.cir[t]
        f["today_adr"] = RET[t] * 100 / adr
        dv = np.where(RET[t - 10:t] < 0, V[t - 10:t], np.nan); mx = np.nanmax(np.where(np.isfinite(dv), dv, -1), axis=0)
        f["pocket"] = ((RET[t] > 0) & (V[t] > mx) & (mx > 0)).astype(float)
        f["upstreak"] = X.streak[t]
        f["ret_today"] = RET[t] * 100
        f["uc_today"] = (ev["uc"][t] > 0).astype(float)
        f["top5_2x"] = ((P.cir[t] >= 0.95) & (f["vol_x"] >= 2)).astype(float)
        f["locked_today"] = (np.isfinite(AH[t]) & (AH[t] == AL[t])).astype(float)
        up5 = np.full(N, np.nan); exn = np.full(N, np.nan); th5 = np.full(N, np.nan)
        mk5 = np.nanmedian(ret5[U]) if U.any() else np.nan
        isup5 = (RET[t] >= 0.05); isex = ev["expl"][t]
        for g in np.unique(P.th[U]):
            if g == P.q_id: continue
            m = U & (P.th == g)
            if m.sum() < 4: continue
            up5[m] = isup5[m].sum(); exn[m] = isex[m].sum(); th5[m] = np.nanmedian(ret5[m]) - mk5
        f["theme_up5_other"] = up5 - isup5            # NaN outside a theme of 4+ universe members
        f["theme_expl_other"] = exn - isex
        f["theme5d"] = th5
        f["state"] = np.full(N, float(STATES.index(S["state"])))
        f["hot_tape"] = np.full(N, float(hot_tape))
    return f


# Sign bins (fixed in the brief). (edges, labels, right-closed?). Values are binned with np.digitize on the inner edges; NaN -> "n/a".
INF = 1e18
SIGNS = {
    # A. character
    "n10_250": ([0, 1, 2, 3, 6, INF], ["0", "1", "2", "3-5", "6+"], False),
    "n10_60": ([0, 1, 2, 3, INF], ["0", "1", "2", "3+"], False),
    "nuc_250": ([0, 1, 3, INF], ["0", "1-2", "3+"], False),
    "since10": ([1, 6, 21, 61, 251, INF], ["1-5", "6-20", "21-60", "61-250", "none"], False),
    # display split (added 14 Nov after the audit): "1" = the 10%+ day was today (covered by today's-return sign). Not used by the learned score
    # (which uses neither since10 nor this) and not counted in the reachable-share test (d), so no earlier number moves.
    "since10_split": ([1, 2, 6, 21, 61, 251, INF], ["today", "2-5 sessions ago", "6-20", "21-60", "61-250", "none"], False),
    "adr": ([0, 2, 3, 4, 5, 6.5, 9, INF], ["0-2", "2-3", "3-4", "4-5", "5-6.5", "6.5-9", "9+"], False),
    "price": ([0, 50, 100, 250, 500, 1000, INF], ["<50", "50-100", "100-250", "250-500", "500-1000", "1000+"], False),
    "turnover": ([0, 10, 25, 50, 100, 300, INF], ["5-10", "10-25", "25-50", "50-100", "100-300", "300+"], False),
    "young": ([0, 0.5, INF], ["no", "yes"], False),
    # B. position
    "below20": ([-INF, 0, 0.5, 1, 2, 3, INF], ["above it", "0-0.5", "0.5-1", "1-2", "2-3", "3+"], True),
    "from_hi250": ([-INF, 3, 10, 25, 40, INF], ["within 3", "3-10", "10-25", "25-40", "40+"], True),
    "above50": ([0, 0.5, INF], ["below", "above"], False),
    "rs63": ([0, 30, 50, 70, 90, 95, INF], ["0-30", "30-50", "50-70", "70-90", "90-95", "95+"], False),
    "ret5": ([-INF, -5, 0, 5, 10, 20, INF], ["<-5", "-5-0", "0-5", "5-10", "10-20", "20+"], False),
    "ret20": ([-INF, -10, 0, 10, 20, 40, INF], ["<-10", "-10-0", "0-10", "10-20", "20-40", "40+"], False),
    # C. compression and dry-up
    "coil3": ([0, 0.6, 0.8, 1.0, 1.3, 1.8, INF], ["<0.6", "0.6-0.8", "0.8-1", "1-1.3", "1.3-1.8", "1.8+"], False),
    "nr7": ([0, 0.5, INF], ["no", "yes"], False),
    "inside": ([0, 0.5, INF], ["no", "yes"], False),
    "vol_x": ([0, 0.5, 0.8, 1.2, 2, 4, INF], ["<0.5", "0.5-0.8", "0.8-1.2", "1.2-2", "2-4", "4+"], False),
    "vol3_x": ([0, 0.5, 0.8, 1.2, 2, 4, INF], ["<0.5", "0.5-0.8", "0.8-1.2", "1.2-2", "2-4", "4+"], False),
    "spread5": ([0, 0.5, 1.5, INF], ["tightest third", "middle third", "widest third"], False),
    # D. demand footprints
    "deliv_z": ([-INF, -1, 0, 1, 2, INF], ["<-1", "-1-0", "0-1", "1-2", "2+"], False),
    "accum10": ([0, 1, 2, 3, 4, INF], ["0", "1", "2", "3", "4+"], False),
    "ticket_x": ([0, 0.8, 1, 1.25, 1.6, INF], ["<0.8", "0.8-1", "1-1.25", "1.25-1.6", "1.6+"], False),
    "cir": ([0, 0.3, 0.5, 0.7, 0.9, INF], ["0-0.3", "0.3-0.5", "0.5-0.7", "0.7-0.9", "0.9-1"], False),
    "today_adr": ([-INF, -1, -0.3, 0.3, 1, 2, INF], ["<-1", "-1--0.3", "-0.3-0.3", "0.3-1", "1-2", "2+"], False),
    "pocket": ([0, 0.5, INF], ["no", "yes"], False),
    "upstreak": ([0, 1, 2, 3, 4, INF], ["0", "1", "2", "3", "4+"], False),
    # E. the day before was itself an event
    "ret_today": ([-INF, -3, 0, 3, 5, 7, 10, INF], ["<-3", "-3-0", "0-3", "3-5", "5-7", "7-10", "10+"], False),
    "uc_today": ([0, 0.5, INF], ["no", "yes"], False),
    "top5_2x": ([0, 0.5, INF], ["no", "yes"], False),
    # F. group
    "theme_up5_other": ([0, 1, 2, 3, 5, INF], ["0", "1", "2", "3-4", "5+"], False),
    "theme_expl_other": ([0, 1, 2, INF], ["0", "1", "2+"], False),
    "theme5d": ([-INF, -3, -1, 1, 3, INF], ["<-3", "-3--1", "-1-1", "1-3", "3+"], False),
    # G. market
    "state": ([0, 1, 2, INF], STATES, False),
    "hot_tape": ([0, 0.5, INF], ["no", "yes"], False),
}
FAMILY = {"A": ["n10_250", "n10_60", "nuc_250", "since10", "adr", "price", "turnover", "young"],
          "B": ["below20", "from_hi250", "above50", "rs63", "ret5", "ret20"],
          "C": ["coil3", "nr7", "inside", "vol_x", "vol3_x", "spread5"],
          "D": ["deliv_z", "accum10", "ticket_x", "cir", "today_adr", "pocket", "upstreak"],
          "E": ["ret_today", "uc_today", "top5_2x"],
          "F": ["theme_up5_other", "theme_expl_other", "theme5d"],
          "G": ["state", "hot_tape"]}
# The learned score's subset, fixed before any late-session result was computed (one or two signs per family; day-level signs
# such as market state and hot tape are left out because they move every name on a day equally and cannot rank within a day).
LEARNED_SIGNS = ["n10_250", "adr", "price", "turnover", "young", "below20", "rs63", "ret20", "coil3", "vol3_x", "deliv_z", "ticket_x",
                 "ret_today", "theme_expl_other"]
PRIOR_N = 200


def bin_index(name, x):
    """bin number 0..k-1, or k (= "n/a") for a missing value"""
    edges, labels, right = SIGNS[name]; x = np.asarray(x, float)
    with np.errstate(invalid="ignore"):
        b = np.digitize(x, np.asarray(edges[1:-1], float), right=right)
    return np.where(np.isfinite(x), b, len(labels))


# ---------------------------------------------------------------- pre-registered stacks
STACK_WORDS = {
    "S1": "coiled spring: 0-1 normal day under the 20-session high, 3-day span at most 1 normal day, last 3 sessions' volume under 0.8 of the 50-session median, strength 70+",
    "S2": "repeat exploder resting: 2+ days of 10%+ in the prior 60 sessions, 3-day span at most 1.3 normal days, close above the 20-day average",
    "S3": "sympathy: a theme peer was an EXPLOSION today, the stock itself rose less than 3% today (or fell), strength 50+",
    "S4": "footprint near the high: 3+ up-closes on heavy delivery in 10 sessions, rupees per trade 1.25x+, 0-2 normal days under the 20-session high",
    "S5": "day two: today up 7%+ on 3x+ volume, closing in the top 15% of its range, not locked all session",
    "S6": "pocket pivot in a base: pocket pivot today, 0-3 normal days under the 20-session high, 20-session move under 15%",
    "S7": "dry-up at the high: narrowest range of 7 sessions, volume under 0.5 of the median, within 0.5 normal days of the 20-session high (either side)",
    "S8": "character plus trigger distance: 3+ days of 10%+ in the prior 250, 0-0.5 normal days under the 20-session high, today's volume under the median",
}
STACK_NAMES = list(STACK_WORDS)


def stacks(f):
    """bool arrays for S1..S8. 'X normal days under' = 0 < below20 <= X (strictly under, as the stalk gate); S7's 'of' = |below20| <= 0.5."""
    b = f["below20"]
    with np.errstate(invalid="ignore"):
        under = lambda x: (b > 0) & (b <= x)
        return {
            "S1": under(1) & (f["coil3"] <= 1) & (f["vol3_x"] < 0.8) & (f["rs63"] >= 70),
            "S2": (f["n10_60"] >= 2) & (f["coil3"] <= 1.3) & (f["above20"] == 1),
            "S3": (f["theme_expl_other"] >= 1) & (f["ret_today"] < 3) & (f["rs63"] >= 50),
            "S4": (f["accum10"] >= 3) & (f["ticket_x"] >= 1.25) & under(2),
            "S5": (f["ret_today"] >= 7) & (f["vol_x"] >= 3) & (f["cir"] >= 0.85) & (f["locked_today"] == 0),
            "S6": (f["pocket"] == 1) & under(3) & (f["ret20"] < 15),
            "S7": (f["nr7"] == 1) & (f["vol_x"] < 0.5) & (np.abs(b) <= 0.5),
            "S8": (f["n10_250"] >= 3) & under(0.5) & (f["vol_x"] < 1),
        }


# ---------------------------------------------------------------- learned score
def fit_weights(binned, y, signs=LEARNED_SIGNS, prior=PRIOR_N):
    """binned: {sign: int array}, y: bool array (same rows). Weight of a bin = log(shrunk rate / base rate), shrunk rate =
    (hits + prior x base) / (n + prior)."""
    b0 = float(np.mean(y)); w = {}
    for s in signs:
        k = len(SIGNS[s][1]) + 1; bb = binned[s]
        n = np.bincount(bb, minlength=k).astype(float); h = np.bincount(bb, weights=y.astype(float), minlength=k)
        w[s] = np.log(((h + prior * b0) / (n + prior)) / b0)
    return w, b0


def score_rows(binned, w):
    return sum(w[s][binned[s]] for s in w)


# ---------------------------------------------------------------- buy-stop order (pure)
def order(trig_high, low_t, adr):
    """trigger, stop, placed? from the evening's high, low and normal day (adjusted)"""
    trig = np.asarray(trig_high, float) * TRIG_X
    with np.errstate(invalid="ignore"):
        st, widened, too_wide, under = A.apply_bounds(trig, np.asarray(low_t, float), np.asarray(adr, float))
        ok = np.isfinite(trig) & np.isfinite(st) & np.isfinite(adr) & ~too_wide & (st < trig)
    return trig, st, ok


def fill(o, h, l, c, trig):
    """(filled, entry, gap_skipped). Locked day (h == l) or a missing print cannot be bought."""
    o, h, l, c, trig = (np.asarray(x, float) for x in (o, h, l, c, trig))
    with np.errstate(invalid="ignore"):
        filled = np.isfinite(o) & np.isfinite(h) & np.isfinite(c) & (h >= trig) & (h > l)
        entry = np.where(filled, np.maximum(trig, o), np.nan)
        skip = filled & (o > trig * (1 + GAP_SKIP))
    return filled, entry, skip


class OptPanel:
    """the panel seen by the optimistic bound: shares AH / AC, private copies of AO / AL patched one entry session at a time"""
    def __init__(self, P):
        self.AO, self.AL, self.AH, self.AC = P.AO.copy(), P.AL.copy(), P.AH, P.AC; self.T, self.N = P.AC.shape; self._E10 = None


@contextmanager
def optimistic(Po, d, js, entry, stop):
    js = np.asarray(js, int)
    oldO, oldL = Po.AO[d, js].copy(), Po.AL[d, js].copy()
    with np.errstate(invalid="ignore"):
        m = (oldL <= stop) & (Po.AC[d, js] >= entry)
        Po.AL[d, js] = np.where(m, np.nextafter(stop, np.inf), oldL)
        Po.AO[d, js] = np.where(m & (oldO <= stop), entry, oldO)
    try:
        yield m
    finally:
        Po.AO[d, js], Po.AL[d, js] = oldO, oldL


def capture(P, Po, d, js, entry, stop, horizon=A.HORIZON):
    """both bounds for trades entered on session d. Returns {bound: {hit3, hit5, gross{exit}, net{exit}}} plus 'saved' (optimistic
    rescues) and 'truncated'."""
    js = np.asarray(js, int); r = entry - stop; cost = A.cost_r(entry, r); out = {}
    if js.size == 0: return None
    for bound in ("pess", "opt"):
        if bound == "pess":
            res = A.simulate(P, js, d, entry, stop, fill="open", horizon=horizon, exits=EXITS); saved = np.zeros(js.size, bool)
        else:
            with optimistic(Po, d, js, entry, stop) as saved:
                res = A.simulate(Po, js, d, entry, stop, fill="open", horizon=horizon, exits=EXITS)
                saved = saved.copy()
        ks = list(A.KS)
        out[bound] = {"hit3": res["hit"][ks.index(3)], "hit5": res["hit"][ks.index(5)],
                      "net": {ex: res["gross"][ex] - cost for ex in EXITS}, "gross": res["gross"], "saved": saved}
    out["truncated"] = bool(res["truncated"])
    return out
