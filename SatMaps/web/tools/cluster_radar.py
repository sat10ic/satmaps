"""Cluster Radar: groups of stocks moving together with institutional-style participation; alerts on emergence and exit.

Why: sugar / dairy / tea rallied together for days and SatMaps neither pointed at them nor said when to leave. Causes: 1-2 stock
"themes" crowded the ranking; ranking was by return level, not anomaly vs the group's own history; the owner's clusters cross
taxonomy buckets; bhavcopy participation fields (AVG_PRICE, NO_OF_TRADES, DELIV_QTY) were unused; no alerts or exit states.

Four lenses, scored identically: sub (sub-industry), industry, super (config/super_themes.json, owner-editable), emergent
(data-driven, cross-taxonomy). Per-stock footprint maths lives in footprint.py (one implementation); ADR is adr.adr20_pct.

Run (from SatMaps):  <python> web/tools/cluster_radar.py                    -> web/public/data/cluster_radar.json + alerts.json
                     <python> web/tools/cluster_radar.py --notify --dry-run  -> also print what notify.py would send
                     <python> web/tools/cluster_radar.py --replay 90 --to 2026-10-23   -> state timelines, writes nothing
Taxonomy: sector/ind/sub come from web/public/data/today_slice.json rows. TODO: switch to the canonical taxonomy later.

EVERY threshold below is PROVISIONAL - untested. Nothing here is an edge claim (T36-T38 in the edge design test that).
"""
from __future__ import annotations

import argparse, csv, datetime as dt, hashlib, json, math, os, statistics as st, sys, collections
import os as _o, sys as _s; _s.path.insert(0, _o.path.dirname(_o.path.abspath(__file__))); import special_sessions as SS  # folder on sys.path first (nightly)

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
ROOT = os.path.abspath(os.path.join(HERE, "..", ".."))                    # SatMaps/
import footprint as F                                                      # noqa: E402
from footprint import Bar                                                  # noqa: E402
from atomic_io import write_json_atomic                                    # noqa: E402

DATA_DIR = os.path.join(ROOT, "web", "public", "data")
OUT_RADAR = os.path.join(DATA_DIR, "cluster_radar.json")
OUT_ALERTS = os.path.join(DATA_DIR, "alerts.json")
SLICE = os.path.join(DATA_DIR, "today_slice.json")
THEMES = os.path.join(ROOT, "config", "super_themes.json")
ETF_CSV = os.path.abspath(os.path.join(ROOT, "..", "NSE_ETF_list.csv"))

# =========================================================== constants - ALL PROVISIONAL - untested
# --- universe / liquidity
LIQ_MIN_LACS = 100.0        # PROVISIONAL - untested: 20d median turnover >= Rs 1 Cr (100 lakh) to be scored
LIQ_WINDOW = 20             # prior sessions for the median
LIQ_MIN_OBS = 15            # PROVISIONAL - untested: fewest prints in that window
FUND_MAX_MEDIAN_RANGE = 0.4  # PROVISIONAL - untested: median daily range % below this = fund-like, excluded
MIN_LIQUID_RANKED = 5       # >= 5 liquid members to be ranked
MIN_LIQUID_MICRO = 2        # 2-4 liquid members -> microClusters (never ranked)
# --- anomaly score  PROVISIONAL - untested.  score = W_COORD*clip(coord,3) + W_TSZ*clip(tsz,3) + W_ACC*acc + W_LS*clip(ls,2)
W_COORD, W_TSZ, W_ACC, W_LS = 1.0, 0.6, 3.0, 1.0   # the prototype's weights
W_DVZ, W_TZ = 0.0, 0.0      # group delivery-value z / ticket z: reported, weight 0 until a T-test promotes them
CLIP_COORD, CLIP_TSZ, CLIP_LS = 3.0, 3.0, 2.0
Z_LOOKBACK_G = 60           # group z-scores vs the group's own prior sessions (fixed member set as of the scoring day)
Z_MIN_PRIOR_G = 20
# --- state machine
EM_TOP, EM_WINDOW, EM_MIN_TOP_DAYS, EM_ACC_BREADTH = 10, 5, 2, 0.25
COOL_TOP, COOL_OUT_DAYS = 30, 3
RANK_BASE_N = 88            # 'top 10 / top 30' were set for ~88 ranked groups; smaller lenses scale proportionally (11 super-themes: top 2 / top 4)
EXIT_DIST_BREADTH, EXIT_DIST_DAYS = 0.30, 3     # mean daily distribution breadth over the last 3 sessions
EXIT_EXC3_ADR_MULT = 1.5                        # 3d excess <= -1.5 x group median ADR
EXIT_LEADER_DD_ADR = 1.5                        # leaders' mean drawdown from 10d high >= 1.5 ADR
N_LEADERS = 3
CHASING_ADR = 2.0                               # stretch above EMA21 > 2 ADR = chasing
EMA_SPAN = 21
ALERT_COOLDOWN = 5                              # same group+state not re-alerted within 5 sessions
# --- emergent clusters
EMG_TOP_FRAC, EMG_RET_N, EMG_MIN_MEMBERS = 0.30, 10, 4   # candidates = top 30% by 10d excess
EMG_CORR_N = 20             # PROVISIONAL - untested: sessions of daily returns correlated (brief said 10; 10 is pure noise, see detect_clusters)
EMG_RHO_GRID = (0.60, 0.65, 0.70, 0.75, 0.80, 0.85, 0.90)   # rho* = first grid value whose noise null is <= EMG_NULL_MAX clusters/day
EMG_NULL_MAX, EMG_NULL_DRAWS = 0.5, 4
EMG_BETA_RESID = True       # correlate daily returns minus beta x market-median return (else high-beta names glue into one blob)
EMG_BETA_LOOKBACK = 60      # sessions before the window used to estimate each stock's beta
EMG_MATCH_JACCARD = 0.35    # day-to-day identity: member-set overlap
EMG_TTL = 10                # sessions a cluster is still tracked after its last detection
# --- run shape
HISTORY_SESSIONS, WARMUP_SESSIONS = 60, 15
PRE_SESSIONS = 85           # sessions loaded before the first scored one (60 z + 20 liquidity + margin)
LOOKS = (1, 3, 5, 10, 20)
STATES = ("DORMANT", "EMERGING", "ACTIVE", "COOLING", "EXIT_WATCH")
CODE = {"DORMANT": "D", "EMERGING": "E", "ACTIVE": "A", "COOLING": "C", "EXIT_WATCH": "X", None: "."}
LIVE = ("EMERGING", "ACTIVE", "COOLING", "EXIT_WATCH")
ALERT_STATES = ("EMERGING", "COOLING", "EXIT_WATCH")
REQ_COLS = ("SYMBOL", "SERIES", "PREV_CLOSE", "OPEN_PRICE", "HIGH_PRICE", "LOW_PRICE", "CLOSE_PRICE", "AVG_PRICE",
            "TTL_TRD_QNTY", "TURNOVER_LACS", "NO_OF_TRADES", "DELIV_QTY")


# =========================================================== data layer
def _f(x):
    x = x.strip()
    if x in ("", "-"):
        return None
    try:
        return float(x)
    except ValueError:
        return None


def parse_session(path, session=None):
    """{sym: Bar} for EQ/BE rows. Raises KeyError naming the missing column (fail-closed: such a session is skipped).
    `session` (YYYY-MM-DD) stamps each Bar with (sym, d) so an F&O close on or after the auction switch is marked Bar.auction (RB_AUCTION_FIX)."""
    out = {}
    with open(path, encoding="utf-8", errors="ignore", newline="") as fh:
        r = csv.reader(fh)
        h = [x.strip() for x in next(r)]
        miss = [c for c in REQ_COLS if c not in h]
        if miss:
            raise KeyError("missing columns: " + ",".join(miss))
        ix = {k: h.index(k) for k in REQ_COLS}
        for row in r:
            if len(row) < len(h):
                continue
            ser = row[ix["SERIES"]].strip()
            if ser not in ("EQ", "BE"):
                continue
            sym = row[ix["SYMBOL"]].strip()
            if sym in out and ser != "EQ":
                continue
            out[sym] = Bar(o=_f(row[ix["OPEN_PRICE"]]), h=_f(row[ix["HIGH_PRICE"]]), l=_f(row[ix["LOW_PRICE"]]),
                           c=_f(row[ix["CLOSE_PRICE"]]), prev=_f(row[ix["PREV_CLOSE"]]), avg=_f(row[ix["AVG_PRICE"]]),
                           qty=_f(row[ix["TTL_TRD_QNTY"]]), turn=_f(row[ix["TURNOVER_LACS"]]),
                           trades=_f(row[ix["NO_OF_TRADES"]]), dq=_f(row[ix["DELIV_QTY"]]), sym=sym, d=session)
    return out


def load_sessions(n, upto=None):
    """Last n sessions up to `upto` as [(date, {sym: Bar})] plus a list of skipped-session warnings."""
    import bhav_store as B
    ss = B.sessions(upto=upto)
    sess, warn = [], []
    for d, p in ss[-(n + 10):]:
        try:
            sess.append((d, parse_session(p, d)))
        except (KeyError, OSError, StopIteration) as e:
            warn.append(f"{d}: session skipped ({e})")
    return sess[-n:], warn


def load_taxonomy(path=SLICE):
    sl = json.load(open(path, encoding="utf-8"))
    return {r["s"]: dict(sector=r.get("sector"), ind=r.get("ind"), sub=r.get("sub")) for r in sl["rows"] if r.get("s")}


def load_etfs(path=ETF_CSV):
    try:
        with open(path, encoding="utf-8", newline="") as fh:
            return {r["Symbol"].strip() for r in csv.DictReader(fh) if r.get("Symbol")}
    except OSError:
        return set()


def load_themes(path=THEMES):
    return json.load(open(path, encoding="utf-8")).get("themes", [])


class Universe:
    def __init__(self, dates, bars, tax, etfs, mkt_turn, quality):
        self.dates, self.bars, self.tax, self.etfs, self.mkt_turn, self.quality = dates, bars, tax, etfs, mkt_turn, quality


def build_universe(sessions, tax, etfs, warnings=()):
    """sessions [(date, {sym: Bar})] -> Universe. ETFs (the NSE list) are dropped here; everything else is kept."""
    dates = [d for d, _ in sessions]
    N = len(dates)
    syms = {}
    mkt = [0.0] * N
    for i, (_, day) in enumerate(sessions):
        for s, b in day.items():
            if s in etfs:
                continue
            syms.setdefault(s, [None] * N)[i] = b
            if b.turn:
                mkt[i] += b.turn
    bars = syms          # nothing is pruned: illiquid members must stay visible in each group's illiquid list
    q = dict(sessions=N, first=dates[0] if dates else None, last=dates[-1] if dates else None, warnings=list(warnings),
             etfsInList=len(etfs), symbols=len(bars))
    gaps = []
    for a, b in zip(dates, dates[1:]):
        g = (dt.date.fromisoformat(b) - dt.date.fromisoformat(a)).days
        if g > 4:
            gaps.append(f"{a}->{b} ({g}d)")
    q["calendarGapsOver4d"] = gaps
    return Universe(dates, bars, tax, set(etfs), mkt, q)


# =========================================================== helpers
def clip(x, c):
    return max(-c, min(c, x))


def med(xs):
    return st.median(xs) if xs else None


def _median(xs):
    xs = sorted(xs)
    n = len(xs)
    return xs[n // 2] if n % 2 else (xs[n // 2 - 1] + xs[n // 2]) / 2.0


def r2(x, nd=2):
    return None if x is None or (isinstance(x, float) and (math.isnan(x) or math.isinf(x))) else round(x, nd)


def _nonspecial_lo(u, i, n):
    """First index of the window that holds the last n NON-special prior sessions before i (exact 'as if absent')."""
    if not hasattr(u, "_sp"):
        u._sp = SS.special_flags(u.dates)
    k, cnt = i - 1, 0
    while k >= 0 and cnt < n:
        if not u._sp[k]:
            cnt += 1
        k -= 1
    return max(0, k + 1)


def _zhist_masked(series, sp_w):
    """zhist over the window with special sessions removed from the prior entries; today is None when today is special."""
    prior = [v for v, s_ in zip(series[:-1], sp_w[:-1]) if not s_]
    x = None if sp_w[-1] else series[-1]
    return zhist(prior, x)


def zhist(series, x, lookback=Z_LOOKBACK_G, min_prior=Z_MIN_PRIOR_G):
    prior = [v for v in series if v is not None]
    if x is None or len(prior) < min_prior:
        return None
    m = sum(prior) / len(prior)
    sd = math.sqrt(sum((v - m) ** 2 for v in prior) / len(prior))
    return (x - m) / sd if sd > 1e-12 else None


def avg_link_clusters(X, rho, min_members):
    """Average-linkage clusters of the rows of X (rows = series) whose mean pairwise correlation >= rho. Returns
    ([index lists with >= min_members], correlation matrix). Deterministic (argmax ties -> lowest index)."""
    import numpy as np
    X = X - X.mean(axis=1, keepdims=True)
    nrm = np.sqrt((X * X).sum(axis=1))
    ok = nrm > 1e-9
    Xn = np.where(ok[:, None], X / np.where(ok, nrm, 1)[:, None], 0.0)
    C = Xn @ Xn.T
    n = len(X)
    M = C.copy()
    M[~ok, :] = -np.inf; M[:, ~ok] = -np.inf
    np.fill_diagonal(M, -np.inf)
    size = np.ones(n)
    groups = [[x] for x in range(n)]
    while True:
        a, b = divmod(int(np.argmax(M)), n)
        if not np.isfinite(M[a, b]) or M[a, b] < rho:
            break
        new = (size[a] * M[a] + size[b] * M[b]) / (size[a] + size[b])
        M[a, :] = new; M[:, a] = new; M[a, a] = -np.inf
        M[b, :] = -np.inf; M[:, b] = -np.inf
        size[a] += size[b]; groups[a] += groups[b]; groups[b] = []
    return [g for g in groups if len(g) >= min_members], C


_NULL_CACHE = {}


def null_calibration(n_stocks, n_obs):
    """(rho*, passed, chance_clusters_per_day): rho* = lowest rho in EMG_RHO_GRID where i.i.d. Gaussian series (n_stocks x n_obs) give
    <= EMG_NULL_MAX chance clusters of >= EMG_MIN_MEMBERS. passed=False when even the top of the grid does not (rho* is then the top).
    Seeded, cached per (n_stocks rounded to 25, n_obs)."""
    import numpy as np
    key = (int(round(n_stocks / 25.0)) * 25, n_obs)
    if key not in _NULL_CACHE:
        rng = np.random.default_rng(20261026)
        mats = [rng.standard_normal((max(key[0], 25), n_obs)) for _ in range(EMG_NULL_DRAWS)]
        res = (EMG_RHO_GRID[-1], False, None)
        for rho in EMG_RHO_GRID:
            cnt = sum(len(avg_link_clusters(m, rho, EMG_MIN_MEMBERS)[0]) for m in mats) / len(mats)
            res = (rho, cnt <= EMG_NULL_MAX, cnt)
            if cnt <= EMG_NULL_MAX:
                break
        _NULL_CACHE[key] = res
    return _NULL_CACHE[key]


def null_calibrated_rho(n_stocks, n_obs):
    return null_calibration(n_stocks, n_obs)[0]


class StockData:
    """Per-symbol derived arrays, session-aligned."""
    def __init__(self, sym, bars):
        self.sym, self.bars = sym, bars
        n = len(bars)
        self.prep = F.Prep(bars)
        self.ret = [F.ret_pct(b) for b in bars]
        self.cum, self.bad, self.have = [0.0] * n, [0] * n, [0] * n
        c = bd = hv = 0
        for i, b in enumerate(bars):
            if b is not None:
                hv += 1
                if self.ret[i] is None:
                    bd += 1
                else:
                    c += math.log(1 + self.ret[i] / 100.0)
            self.cum[i], self.bad[i], self.have[i] = c, bd, hv
        self.turn = [b.turn if (b is not None and b.turn is not None) else 0.0 for b in bars]
        self.dvv = [b.dq * b.avg if (b is not None and b.dq is not None and F._pos(b.avg)) else None for b in bars]
        self.trd = [b.trades if (b is not None and F._pos(b.trades)) else None for b in bars]
        self.tv = [b.turn if (b is not None and b.turn is not None) else None for b in bars]
        self.rgp = [(b.h - b.l) / b.c * 100 if (b is not None and b.h is not None and b.l is not None and F._pos(b.c)) else None for b in bars]
        self._fp, self._adr, self._liq, self._chain = {}, {}, {}, None

    def adr(self, i):
        if i not in self._adr:
            self._adr[i] = F.adr_at(self.bars, i)
        return self._adr[i]

    def fp(self, i):
        if i not in self._fp:
            self._fp[i] = F.footprint_at(self.prep, i, self.adr(i))
        return self._fp[i]

    def retn(self, i, n):
        """Compounded return over sessions i-n+1..i in percent, from daily returns. None on any bad bar / too many gaps."""
        if i - n < 0 or self.bars[i] is None or self.ret[i] is None:
            return None
        if self.bad[i] - self.bad[i - n] != 0 or self.have[i] - self.have[i - n] < math.ceil(0.8 * n):
            return None
        return (math.exp(self.cum[i] - self.cum[i - n]) - 1.0) * 100.0

    def liq(self, i):
        """(liquid, fundlike, medTurnLacs). Window = prior LIQ_WINDOW sessions, today excluded."""
        if i not in self._liq:
            lo = max(0, i - LIQ_WINDOW)
            ts = [x for x in self.tv[lo:i] if x is not None]
            rg = [x for x in self.rgp[lo:i] if x is not None]
            mt = _median(ts) if len(ts) >= LIQ_MIN_OBS else None
            mr = _median(rg) if len(rg) >= LIQ_MIN_OBS else None
            fundlike = mr is not None and mr < FUND_MAX_MEDIAN_RANGE
            self._liq[i] = (mt is not None and mt >= LIQ_MIN_LACS and not fundlike, fundlike, mt)
        return self._liq[i]

    def chain(self):
        """Corporate-action-safe adjusted close A (daily returns chained) and its EMA21."""
        if self._chain is None:
            A, ema, a, e, last = [], [], None, None, None
            k = 2.0 / (EMA_SPAN + 1)
            for i, b in enumerate(self.bars):
                if b is not None and F._pos(b.c):
                    r = self.ret[i]
                    if a is None:
                        a = b.c
                    elif r is not None:
                        a *= 1 + r / 100.0
                    elif last:
                        a *= b.c / last
                    last = b.c
                    e = a if e is None else e + k * (a - e)
                A.append(a); ema.append(e)
            self._chain = (A, ema)
        return self._chain


# =========================================================== the engine
class Radar:
    def __init__(self, uni: Universe, themes=None):
        self.u, self.N = uni, len(uni.dates)
        self.S = {s: StockData(s, b) for s, b in uni.bars.items()}
        self.themes = themes or []
        self.warn = []
        self._ul, self._mm = {}, {}
        self.groups = self._static_groups()
        self.mkt_ret = [None] * self.N
        import numpy as np
        self.ix = {s: k for k, s in enumerate(self.S)}
        nan = float("nan")
        self.TURN = np.array([self.S[s].turn for s in self.S], dtype=float).reshape(len(self.S), self.N)
        self.DVV = np.array([[x if x is not None else nan for x in self.S[s].dvv] for s in self.S], dtype=float).reshape(len(self.S), self.N)
        self.TRD = np.array([[x if x is not None else nan for x in self.S[s].trd] for s in self.S], dtype=float).reshape(len(self.S), self.N)

    # ---------- group definitions
    def _static_groups(self):
        tax, S = self.u.tax, self.S
        subs, inds = collections.defaultdict(list), collections.defaultdict(list)
        for s, t in tax.items():
            if s not in S:
                continue
            if t.get("sub") and t["sub"] != "(unmapped)":
                subs[t["sub"]].append(s)
            if t.get("ind") and t["ind"] != "(unmapped)":
                inds[t["ind"]].append(s)
        g = {"sub": {f"sub:{k}": dict(name=k, members=sorted(v)) for k, v in subs.items()},
             "industry": {f"ind:{k}": dict(name=k, members=sorted(v)) for k, v in inds.items()},
             "super": {}, "emergent": {}}
        for th in self.themes:
            for key, pool in (("subs", subs), ("inds", inds)):
                for nm in th.get(key, []):
                    if nm not in pool:
                        self.warn.append(f"theme {th.get('id')}: unknown {key[:-1]}-industry name '{nm}' (no stocks)")
            mem = set()
            for nm in th.get("subs", []):
                mem.update(subs.get(nm, []))
            for nm in th.get("inds", []):
                mem.update(inds.get(nm, []))
            for s in th.get("symbols", []):
                if s in S:
                    mem.add(s)
                elif s not in self.u.etfs:
                    self.warn.append(f"theme {th.get('id')}: symbol {s} not in the liquid-capable universe")
            mem -= set(th.get("exclude_symbols", []))
            g["super"][f"super:{th['id']}"] = dict(name=th["name"], members=sorted(mem), origin=th.get("origin"))
        return g

    # ---------- universe-level helpers
    def eligible(self, s, i):
        sd = self.S[s]
        if sd.bars[i] is None or sd.ret[i] is None:
            return False
        return sd.liq(i)[0]

    def univ_liquid(self, i):
        if i not in self._ul:
            self._ul[i] = [s for s in self.S if self.eligible(s, i)]
        return self._ul[i]

    def fill_mkt(self, lo, hi):
        """Market median daily return (liquid universe that day) for sessions lo..hi, cached in self.mkt_ret."""
        for j in range(max(0, lo), hi + 1):
            if self.mkt_ret[j] is None:
                self.mkt_ret[j] = med([self.S[s].ret[j] for s in self.univ_liquid(j) if self.S[s].ret[j] is not None]) if j >= LIQ_WINDOW else None

    def mkt_median(self, i, n):
        k = (i, n)
        if k not in self._mm:
            self._mm[k] = med([v for v in (self.S[s].retn(i, n) for s in self.univ_liquid(i)) if v is not None])
        return self._mm[k]

    # ---------- per-group metrics
    def metrics(self, members, i):
        """Scoring metrics for `members` at session i, or None when fewer than MIN_LIQUID_MICRO liquid members."""
        S = self.S
        L = [s for s in members if s in S and self.eligible(s, i)]
        ill = []
        for s in members:
            if s in S and s not in L and S[s].bars[i] is not None:
                ok, fund, mt = S[s].liq(i)
                if not fund:
                    ill.append(dict(s=s, medTurnCr=r2(mt / 100.0, 2) if mt is not None else None,
                                    ret10=r2(S[s].retn(i, 10)), why="20d median turnover below Rs 1 Cr" if mt is not None else "too few prints"))
        ill.sort(key=lambda x: -(x["ret10"] if x["ret10"] is not None else -999))
        m = dict(n=len(L), nTotal=len(members), liquid=L, illiquid=ill, score=None)
        if len(L) < MIN_LIQUID_MICRO:
            return None if not ill else dict(m, ok=False)
        rets = [S[s].ret[i] / 100.0 for s in L]
        mu = sum(rets) / len(rets)
        sd = math.sqrt(sum((r - mu) ** 2 for r in rets) / len(rets)) or 1e-9
        m.update(ok=True, mu=mu * 100, sd=sd * 100, coord=mu / sd, up=sum(r > 0 for r in rets) / len(rets))
        # group history z-scores vs the group's own prior sessions, with the member set FIXED as of today (no composition drift)
        import numpy as np
        mt = self.u.mkt_turn
        lo = _nonspecial_lo(self.u, i, Z_LOOKBACK_G)
        ix = self.ix
        num = self.TURN[[ix[s] for s in L], lo:i + 1].sum(axis=0)           # window lo..i, last element = today
        shr = [float(a / mt[lo + k]) if mt[lo + k] > 0 else None for k, a in enumerate(num)]
        m["tshare"] = shr[-1]
        m["tsz"] = _zhist_masked(shr, self.u._sp[lo:i + 1])
        # aggregate delivery value z and ticket-size z (members that carry the field today)
        dm = [s for s in L if S[s].dvv[i] is not None]
        m["dvz"] = None
        if dm:
            v = np.nansum(self.DVV[[ix[s] for s in dm], lo:i + 1], axis=0)
            lv = [math.log(x) if x > 0 else None for x in v]
            m["dvz"] = _zhist_masked(lv, self.u._sp[lo:i + 1])
        tm = [s for s in L if S[s].trd[i] is not None and S[s].turn[i] > 0]
        m["tz"] = None
        if tm:
            tr = self.TRD[[ix[s] for s in tm], lo:i + 1]
            a_ = (self.TURN[[ix[s] for s in tm], lo:i + 1] * ~np.isnan(tr)).sum(axis=0)
            b_ = np.nansum(tr, axis=0)
            lt = [math.log(x * 1e5 / y) if (x > 0 and y > 0) else None for x, y in zip(a_, b_)]
            m["tz"] = _zhist_masked(lt, self.u._sp[lo:i + 1])
        # late strength, breadth
        fps = {s: S[s].fp(i) for s in L}
        lss = [f["LS"] for f in fps.values() if f["LS"] is not None]          # RB_AUCTION_FIX: an auction-close member has LS None, so it is left out here (never counted as 0)
        m["ls"] = sum(lss) / len(lss) if lss else None
        m["ls_n"], m["ls_auction_k"] = len(lss), sum(1 for f in fps.values() if f["auctionClose"])
        flags = {s: F.breadth_flags(fps[s]) for s in L}
        m["acc_k"] = sum(1 for a, _ in flags.values() if a)
        m["dist_k"] = sum(1 for _, d in flags.values() if d)
        daily = [m["dist_k"] / len(L)]
        for back in range(1, EXIT_DIST_DAYS):
            daily.append(sum(1 for s in L if F.breadth_flags(S[s].fp(i - back))[1]) / len(L) if i - back >= 0 else None)
        m["dist3"] = sum(daily) / len(daily) if None not in daily else None     # mean daily distribution breadth over 3 sessions
        m["dist3_k"] = round(m["dist3"] * len(L)) if m["dist3"] is not None else None
        m["acc"], m["dist"] = m["acc_k"] / len(L), m["dist_k"] / len(L)
        # excess returns vs market median
        exc = {}
        for n in LOOKS:
            vals = [v for v in (S[s].retn(i, n) for s in L) if v is not None]
            mk = self.mkt_median(i, n)
            exc[n] = (med(vals) - mk) if (len(vals) >= math.ceil(0.6 * len(L)) and mk is not None) else None
        m["exc"] = exc
        adrs = [S[s].adr(i) for s in L if S[s].adr(i)]
        m["medAdr"] = med(adrs)
        m["leaders"] = self.leaders(L, i)
        dds = [x["dd10Adr"] for x in m["leaders"] if x["dd10Adr"] is not None]
        m["leaderDd"] = sum(dds) / len(dds) if len(dds) == len(m["leaders"]) and dds else None
        if m["tsz"] is not None and m["ls"] is not None:
            m["score"] = (W_COORD * clip(m["coord"], CLIP_COORD) + W_TSZ * clip(m["tsz"], CLIP_TSZ) + W_ACC * m["acc"]
                          + W_LS * clip(m["ls"], CLIP_LS)
                          + W_DVZ * clip(m["dvz"] or 0.0, 3) + W_TZ * clip(m["tz"] or 0.0, 3))
        return m

    def leaders(self, L, i):
        S, out = self.S, []
        cand = [(S[s].retn(i, 10), s) for s in L]
        cand = sorted([(v, s) for v, s in cand if v is not None], key=lambda x: (-x[0], x[1]))[:N_LEADERS]
        mk10 = self.mkt_median(i, 10)
        for v, s in cand:
            sd = S[s]
            b, adr = sd.bars[i], sd.adr(i)
            A, E = sd.chain()
            row = dict(s=s, ret10=r2(v), exc10=r2(v - mk10) if mk10 is not None else None, adr=r2(adr), close=r2(b.c),
                       stretchAdr=None, ema21=None, stop5d=None, stopPct=None, chasing=None, dd10Adr=None, hint=None)
            if adr and A[i] and E[i]:
                k = b.c / A[i]                                   # adjusted -> raw scale today
                stretch = (A[i] - E[i]) / A[i] * 100.0 / adr
                scale = lambda j: (A[i] / A[j]) / (b.c / sd.bars[j].c)      # price at j expressed on today's raw scale = p / scale
                lo5 = [sd.bars[j].l / scale(j) for j in range(max(0, i - 4), i + 1) if sd.bars[j] is not None and sd.bars[j].l is not None and A[j]]
                hi10 = [sd.bars[j].h / scale(j) for j in range(max(0, i - 9), i + 1) if sd.bars[j] is not None and sd.bars[j].h is not None and A[j]]
                row.update(stretchAdr=r2(stretch), ema21=r2(E[i] * k), chasing=bool(stretch > CHASING_ADR))
                if lo5:
                    row["stop5d"] = r2(min(lo5)); row["stopPct"] = r2((b.c - min(lo5)) / b.c * 100.0)
                if hi10:
                    row["dd10Adr"] = r2((max(hi10) - b.c) / b.c * 100.0 / adr, 3)
                if stretch > CHASING_ADR:
                    row["hint"] = f"CHASING: {stretch:.1f} ADR above EMA21 - wait for the first pullback to ~{E[i] * k:.2f}"
                elif stretch >= 0:
                    row["hint"] = f"pullback entry near EMA21 {E[i] * k:.2f} ({stretch:.1f} ADR above); stop 5d low {min(lo5):.2f}" if lo5 else None
                else:
                    row["hint"] = f"below EMA21 by {-stretch:.1f} ADR; not a leader pullback"
            out.append(row)
        return out

    # ---------- emergent clusters
    def detect_clusters(self, i):
        """Data-driven cross-taxonomy clusters at session i.
        Candidates: liquid stocks in the top EMG_TOP_FRAC by EMG_RET_N-day excess return. Features: daily returns of the last
        EMG_CORR_N sessions minus beta x market median. Cluster = average-linkage group with mean pairwise rho >= rho*, >= 4 members.
        PREMISE FIX (verified on real data, see replay report): the brief's "10 sessions, edge if rho>=0.6, connected components"
        returns ~54 clusters/day on real data and ~54 on a permutation null (pure noise) - 10 observations cannot separate
        460 stocks - and the components merge into one 459-node blob. So the window is EMG_CORR_N and rho* is the lowest
        threshold in EMG_RHO_GRID (>= 0.6) at which Gaussian noise of the same shape yields <= EMG_NULL_MAX chance clusters."""
        import numpy as np
        U = self.univ_liquid(i)
        cand = sorted([(v, s) for v, s in ((self.S[s].retn(i, EMG_RET_N), s) for s in U) if v is not None], reverse=True)
        top = [s for _, s in cand[:math.ceil(len(cand) * EMG_TOP_FRAC)]]
        n = EMG_CORR_N
        win = range(i - n + 1, i + 1)
        if i < n + 1 or len(top) < EMG_MIN_MEMBERS:
            return []
        self.fill_mkt(i - EMG_BETA_LOOKBACK - n, i)
        rows, keep = [], []
        for s in top:
            r = [self.S[s].ret[j] for j in win]
            if None in r:
                continue
            if EMG_BETA_RESID:
                beta = F._beta(self.S[s].ret, self.mkt_ret, i - n + 1 - EMG_BETA_LOOKBACK, i - n + 1)
                if beta is None:                 # fail-closed: no beta, no cluster membership
                    continue
                r = [x - beta * self.mkt_ret[j] for x, j in zip(r, win)]
            keep.append(s); rows.append(r)
        if len(keep) < EMG_MIN_MEMBERS:
            return []
        X = np.array(rows, dtype=float)
        rho, passed, null_cnt = null_calibration(len(keep), n)
        groups, C = avg_link_clusters(X, rho, EMG_MIN_MEMBERS)
        out = []
        for g in groups:
            mem = sorted(keep[x] for x in g)
            sub = collections.Counter((self.u.tax.get(s) or {}).get("sub") or "(unmapped)" for s in mem)
            top2 = [k_ for k_, _ in sorted(sub.items(), key=lambda kv: (-kv[1], kv[0]))[:2]]
            mr = float(np.mean([C[x, y] for x in g for y in g if x < y]))
            out.append(dict(members=mem, label=" + ".join(top2), meanRho=round(mr, 3), rhoUsed=rho, nullPassed=bool(passed), nullClusters=null_cnt))
        return out

    # ---------- the day loop
    def run(self, score_days, event_from=None, prior_history=None):
        N = self.N
        first = max(LIQ_WINDOW + 1, N - score_days)
        days = list(range(first, N))
        event_from = first if event_from is None else event_from
        mem = self.mem = {}       # gid -> dict(lens,name,rank[],acc[],score[],state[],lastAlert{},out30)
        events, tracks = [], {}
        # Dated snapshots preserve a cluster's birth/core across rolling windows.
        # Only the snapshot BEFORE the first replayed session may seed this run.
        prior_history = prior_history if prior_history is not None else getattr(self, 'emergent_history', {})
        pos = {d: j for j, d in enumerate(self.u.dates)}
        seed = prior_history.get(self.u.dates[first - 1], {}) if 0 < first < N else {}
        for tid, track in seed.items():
            last = pos.get(track['last'])
            if last is not None and first - last <= EMG_TTL:
                tracks[tid] = dict(track, last=last)
        self.emergent_history = {}
        latest = {}               # gid -> latest metrics dict (for output)
        for i in days:
            per_lens = {}
            for lens in ("sub", "industry", "super"):
                per_lens[lens] = {gid: (g["name"], g["members"], None) for gid, g in self.groups[lens].items()}
            # emergent: detect, match to tracks, keep alive tracks
            det = self.detect_clusters(i)
            used = set()
            pairs = []
            for ci, c in enumerate(det):
                for tid, t in tracks.items():
                    a, b = set(c["members"]), set(t["members"])
                    jac = len(a & b) / len(a | b)
                    if jac >= EMG_MATCH_JACCARD:
                        pairs.append((jac, ci, tid))
            pairs.sort(key=lambda x: (-x[0], x[1], x[2]))
            assigned, taken = {}, set()
            for jac, ci, tid in pairs:
                if ci in assigned or tid in taken:
                    continue
                assigned[ci] = tid; taken.add(tid)
            detected_now = set()
            for ci, c in enumerate(det):
                tid = assigned.get(ci)
                if tid is None:
                    birth = self.u.dates[i]
                    core = sorted(c['members'])
                    key = json.dumps([birth, core], separators=(',', ':')).encode('utf-8')
                    tid = 'emg:' + hashlib.sha256(key).hexdigest()
                    tracks[tid] = dict(birth=birth, core=core)
                tracks[tid].update(members=c["members"], label=c["label"], last=i, meanRho=c["meanRho"], rhoUsed=c["rhoUsed"],
                                   nullPassed=c["nullPassed"], nullClusters=c["nullClusters"])
                detected_now.add(tid)
            for tid in [t for t, v in tracks.items() if i - v["last"] > EMG_TTL]:
                del tracks[tid]
            self.emergent_history[self.u.dates[i]] = {tid: dict(track, last=self.u.dates[track['last']]) for tid, track in tracks.items()}
            per_lens["emergent"] = {tid: (t["label"], t["members"], tid in detected_now) for tid, t in tracks.items()}
            for lens, groups in per_lens.items():
                res = {gid: (name, self.metrics(members, i), det_) for gid, (name, members, det_) in groups.items()}
                minn = EMG_MIN_MEMBERS if lens == "emergent" else MIN_LIQUID_RANKED
                ranked = sorted([(m["score"], gid) for gid, (_, m, det_) in res.items()
                                 if m and m.get("ok") and m["n"] >= minn and m["score"] is not None and det_ is not False],
                                key=lambda x: (-x[0], x[1]))
                rank = {gid: k + 1 for k, (_, gid) in enumerate(ranked)}
                kE = min(EM_TOP, max(1, math.ceil(EM_TOP * len(ranked) / RANK_BASE_N)))
                kC = min(COOL_TOP, max(1, math.ceil(COOL_TOP * len(ranked) / RANK_BASE_N)))
                for gid, (name, m, det_) in res.items():
                    mm = mem.setdefault(gid, dict(lens=lens, name=name, rank=[None] * N, acc=[None] * N, score=[None] * N, topE=[False] * N,
                                                  topC=[False] * N, state=[None] * N, lastAlert={}, members=groups[gid][1]))
                    mm["name"], mm["members"] = name, groups[gid][1]
                    if lens == "emergent":
                        mm["emg"] = {k: tracks[gid].get(k) for k in ("meanRho", "rhoUsed", "nullPassed", "nullClusters")}
                    ok = bool(m and m.get("ok"))
                    r = rank.get(gid)
                    mm["rank"][i] = r
                    mm["topE"][i], mm["topC"][i] = bool(r and r <= kE), bool(r and r <= kC)
                    mm["score"][i] = r2(m["score"]) if (ok and r) else None
                    mm["acc"][i] = m["acc"] if (ok and r) else None
                    prev = mm["state"][i - 1] if i > 0 else None
                    if prev is None and r is None:          # never ranked yet: no state, no history
                        latest[gid] = (lens, name, m, None, None)
                        continue
                    prev = prev or "DORMANT"
                    state, why = self.step(prev, mm, m if ok else None, i)
                    mm["state"][i] = state
                    latest[gid] = (lens, name, m, state, r)
                    if state != prev and state in ALERT_STATES and i >= event_from:
                        la = mm["lastAlert"].get(state)
                        if la is None or i - la >= ALERT_COOLDOWN:
                            mm["lastAlert"][state] = i
                            events.append(self._event(i, lens, gid, name, state, prev, why, m if ok else None))
        self.mem, self.latest, self.days, self.events = mem, latest, days, events
        return events

    def step(self, prev, mm, m, i):
        """One transition. Returns (state, reason-text).
        Only groups that were EMERGING/ACTIVE/COOLING/EXIT_WATCH can be COOLING/EXIT_WATCH (nothing to exit otherwise).
        COOLING never returns straight to ACTIVE: it ends in DORMANT (10d excess <= 0) or re-emerges via EMERGING (flap guard)."""
        rng = range(max(0, i - EM_WINDOW + 1), i + 1)
        accs = [mm["acc"][j] for j in rng]
        top_days = [k for k, j in enumerate(rng) if mm["topE"][j]]
        exc = m["exc"] if m else {}
        e3, e5, e10 = exc.get(3), exc.get(5), exc.get(10)
        out = 0
        for j in range(i, max(-1, i - COOL_OUT_DAYS), -1):
            if mm["topC"][j]:
                break
            out += 1
        emerging = (len(top_days) >= EM_MIN_TOP_DAYS and any((accs[k] or 0) >= EM_ACC_BREADTH for k in top_days)
                    and e5 is not None and e5 > 0)
        cool_why = []
        if out >= COOL_OUT_DAYS:
            cool_why.append(f"out of the top {COOL_TOP}-equivalent for {COOL_OUT_DAYS} straight sessions")
        if e3 is not None and e3 < 0:
            cool_why.append(f"3d excess {e3:+.1f}%")
        exit_why = []
        if m:
            if m["dist3"] is not None and m["dist3"] >= EXIT_DIST_BREADTH:
                exit_why.append(f"distribution breadth averaged {m['dist3'] * 100:.0f}% over {EXIT_DIST_DAYS} sessions")
            if e3 is not None and m["medAdr"] and e3 <= -EXIT_EXC3_ADR_MULT * m["medAdr"]:
                exit_why.append(f"3d excess {e3:+.1f}% <= -1.5x group ADR {m['medAdr']:.1f}%")
            if m["leaderDd"] is not None and m["leaderDd"] >= EXIT_LEADER_DD_ADR:
                exit_why.append(f"leaders {m['leaderDd']:.1f} ADR below their 10d high")
        why_em = ""
        if emerging:
            a = max((accs[k] or 0) for k in top_days)
            why_em = (f"top-{EM_TOP}-equivalent on {len(top_days)} of last {EM_WINDOW} sessions; "
                      f"accumulation breadth {a * 100:.0f}%; 5d excess {e5:+.1f}%")
        if prev == "DORMANT":
            return ("EMERGING", why_em) if emerging else ("DORMANT", "")
        if exit_why:
            return "EXIT_WATCH", "; ".join(exit_why)
        if prev == "EXIT_WATCH":
            return ("COOLING", "exit conditions cleared; still cooling") if (e10 is not None and e10 > 0) else ("DORMANT", "")
        if prev == "COOLING":
            if emerging and not cool_why:              # re-emerge only when the cooling conditions are gone today
                return "EMERGING", "re-emerging: " + why_em
            return ("COOLING", "; ".join(cool_why)) if (e10 is not None and e10 > 0) else ("DORMANT", "")
        if cool_why:                                   # prev EMERGING / ACTIVE
            return "COOLING", "; ".join(cool_why)
        if e10 is not None and e10 > 0:
            return "ACTIVE", f"10d excess {e10:+.1f}%"
        return "DORMANT", ""

    def _event(self, i, lens, gid, name, state, prev, why, m):
        m = m or {}
        lead = m.get("leaders", [])
        pcts = [x["dd10Adr"] * x["adr"] for x in lead if x.get("dd10Adr") is not None and x.get("adr")]   # each leader's own drawdown in %
        exc = m.get("exc") or {}
        return dict(session=self.u.dates[i], lens=lens, group=gid, name=name, state=state, prevState=prev, reason=why,
                    leaders=[dict(s=x["s"], ret10=x["ret10"], chasing=x["chasing"], hint=x["hint"]) for x in lead],
                    n=m.get("n"), score=r2(m.get("score")), rank=self.mem[gid]["rank"][i],
                    nullPassed=(self.mem[gid].get("emg") or {}).get("nullPassed") if lens == "emergent" else None,
                    # facts for plain-language alerts (notify.py) and for merging the same story seen through several lenses
                    members=sorted(m.get("liquid") or []), accK=m.get("acc_k"), upK=round(m["up"] * m["n"]) if m.get("up") is not None else None,
                    medAdr=r2(m.get("medAdr")), leaderDdAdr=r2(m.get("leaderDd")), leaderDdPct=r2(sum(pcts) / len(pcts)) if pcts and len(pcts) == len(lead) else None,
                    exc3=r2(exc.get(3)), dist3=r2(m["dist3"] * 100, 0) if m.get("dist3") is not None else None)


# =========================================================== outputs
def _fmt_group(gid, lens, name, m, state, rank, mem):
    exc = m.get("exc", {}) if m else {}
    return dict(
        id=gid, lens=lens, name=name, rank=rank, score=r2(m.get("score")) if m else None, state=state,
        n=m["n"] if m else 0, nTotal=m["nTotal"] if m else None,
        members=[s for s in (m["liquid"] if m else [])],
        metrics=dict(
            meanRet=r2(m.get("mu")), dispersion=r2(m.get("sd")), coordination=r2(m.get("coord")), pctUp=r2(m["up"] * 100, 0) if m.get("up") is not None else None,
            turnoverShare=r2(m["tshare"] * 100, 3) if m.get("tshare") is not None else None, turnoverShareZ=r2(m.get("tsz")),
            deliveryValueZ=r2(m.get("dvz")), ticketSizeZ=r2(m.get("tz")), lateStrength=r2(m.get("ls")),
            **(dict(lateStrengthN=m["ls_n"], auctionCloseK=m["ls_auction_k"]) if m.get("ls_auction_k") else {}),   # RB_AUCTION_FIX: lateStrength averages only the members with a real LS
            medianAdr=r2(m.get("medAdr")),
            accBreadth=dict(k=m["acc_k"], n=m["n"], pct=r2(m["acc"] * 100, 0)),
            distBreadth=dict(k=m["dist_k"], n=m["n"], pct=r2(m["dist"] * 100, 0)),
            dist3Breadth=dict(k=m["dist3_k"], n=m["n"], pct=r2(m["dist3"] * 100, 0)) if m.get("dist3") is not None else None,
            excess={f"{n}d": r2(exc.get(n)) for n in LOOKS}, leaderDrawdownAdr=r2(m.get("leaderDd"))) if m and m.get("ok") else None,
        emergent=(mem.get("emg") if mem.get("lens") == "emergent" else None),
        smallN=bool(m and m["n"] < 10), leaders=m.get("leaders", []) if m else [],
        illiquid=dict(count=len(m["illiquid"]), top=m["illiquid"][:8],
                      warning="Not scored: 20d median turnover below Rs 1 Cr - a big % move here may not be tradable") if m else None)


def build_output(radar: Radar, mode="daily"):
    i = radar.N - 1
    dates = radar.u.dates
    hist_idx = list(range(max(0, i - HISTORY_SESSIONS + 1), i + 1))
    lenses = {k: dict(label=lab, ranked=0, groups=[]) for k, lab in
              (("sub", "Sub-industry"), ("industry", "Industry"), ("super", "Super-themes (config/super_themes.json)"),
               ("emergent", "Emergent clusters (data-driven, cross-taxonomy)"))}
    micro = []
    for gid, (lens, name, m, state, rank) in radar.latest.items():
        if m is None or not m.get("ok"):
            continue
        minn = EMG_MIN_MEMBERS if lens == "emergent" else MIN_LIQUID_RANKED
        if rank is not None:
            g = _fmt_group(gid, lens, name, m, state, rank, radar.mem[gid])
            g["prevState"] = radar.mem[gid]["state"][i - 1] if i > 0 else None
            if lens == "emergent":
                g["detectedToday"] = True
            if lens == "super":
                g["origin"] = radar.groups["super"][gid].get("origin")
            lenses[lens]["groups"].append(g)
        elif state in LIVE:
            g = _fmt_group(gid, lens, name, m, state, None, radar.mem[gid])
            g["prevState"] = radar.mem[gid]["state"][i - 1] if i > 0 else None
            g["detectedToday"] = False if lens == "emergent" else None
            g["note"] = ("tracked after the cluster stopped co-moving; frozen last membership" if lens == "emergent"
                         else "live state but not ranked today (fewer than 5 liquid members or no score)")
            lenses[lens]["groups"].append(g)
        elif lens == "emergent":
            continue
        elif m["n"] >= MIN_LIQUID_MICRO and m["n"] < minn:
            g = _fmt_group(gid, lens, name, m, None, None, radar.mem[gid])
            g["note"] = f"only {m['n']} liquid members: shown separately, never ranked"
            micro.append(g)
    for k, L in lenses.items():
        L["groups"].sort(key=lambda g: (g["rank"] is None, g["rank"] or 0, g["name"]))
        L["ranked"] = sum(1 for g in L["groups"] if g["rank"] is not None)
    micro.sort(key=lambda g: -(g["score"] if g["score"] is not None else -99))
    hist = {}
    for gid, mm in radar.mem.items():
        if not any(mm["state"][j] is not None or mm["rank"][j] is not None for j in hist_idx):
            continue
        if not any(mm["rank"][j] is not None for j in hist_idx) and not any(mm["state"][j] in LIVE for j in hist_idx):
            continue
        hist[gid] = dict(lens=mm["lens"], name=mm["name"], score=[mm["score"][j] for j in hist_idx],
                         rank=[mm["rank"][j] for j in hist_idx], state="".join(CODE[mm["state"][j]] for j in hist_idx))
    return dict(
        meta=dict(generated=dt.datetime.now().astimezone().isoformat(timespec="seconds"), session=dates[i], sessionsLoaded=radar.N,
                  schema=1, status="PROVISIONAL - untested; thresholds in cluster_radar.py constants block",
                  taxonomyNote="sector/ind/sub taken from web/public/data/today_slice.json rows; switch to the canonical taxonomy later",
                  stateCodes={v: k for k, v in CODE.items() if k}, states=list(STATES), dataQuality=radar.u.quality, warnings=radar.warn,
                  liquidity=f"member 20d median turnover >= Rs {LIQ_MIN_LACS / 100:g} Cr to be scored; ranked groups need >= {MIN_LIQUID_RANKED} liquid members",
                  excess="group median member return minus market median (liquid universe), percent points",
                  scoreFormula=f"{W_COORD}*clip(coord,{CLIP_COORD}) + {W_TSZ}*clip(turnoverShareZ,{CLIP_TSZ}) + {W_ACC}*accBreadth + {W_LS}*clip(lateStrength,{CLIP_LS})  [PROVISIONAL - untested]"),
        lenses=lenses, microClusters=micro,
        emergentClusters=lenses["emergent"]["groups"],
        emergentTrackHistory=radar.emergent_history,
        history=dict(dates=[dates[j] for j in hist_idx], groups=hist),
        rrg=build_rrg(hist, [dates[j] for j in hist_idx]))


RRG_MIN_SESSIONS = 30   # a group needs this many scored sessions before it gets a rotation point
RRG_SMOOTH = 10         # ratio = 10-session mean of the cross-sectional z
RRG_MOM_LAG = 5         # momentum = change of the ratio over 5 sessions
RRG_SCALE = 4.0         # points per z unit (and per ratio point), both centred on 100


def build_rrg(groups, dates, lens="sub", tail=5, max_items=8):
    """Score-based relative rotation graph (PROVISIONAL, untested: no index benchmark, thresholds are the constants above).
    For each date, every group's score in `lens` becomes a cross-sectional z. x (ratio) = 100 + SCALE * mean(z over SMOOTH sessions).
    y (momentum) = 100 + SCALE * (x_t - x_{t-LAG}). Only groups with >= MIN_SESSIONS scored sessions and a score on the last date are
    listed, furthest from the centre first, capped at max_items. Returns [{id, name, ratio, momentum, tail: [[x, y], ...]}]."""
    members = {g: v for g, v in groups.items() if v.get("lens") == lens}
    n = len(dates)
    z = {}
    for j in range(n):
        vals = {g: v["score"][j] for g, v in members.items() if j < len(v.get("score") or []) and v["score"][j] is not None}
        if len(vals) < 5:
            continue
        mu, sd = st.fmean(vals.values()), st.pstdev(vals.values())
        if sd == 0:
            continue
        for g, sc in vals.items():
            z.setdefault(g, {})[j] = (sc - mu) / sd
    out = []
    for g, zs in z.items():
        if len(zs) < RRG_MIN_SESSIONS or (n - 1) not in zs:
            continue
        xs = []
        for j in range(n):
            window = [zs[k] for k in range(max(0, j - RRG_SMOOTH + 1), j + 1) if k in zs]
            xs.append(100 + RRG_SCALE * st.fmean(window) if (j in zs and len(window) >= RRG_SMOOTH // 2) else None)
        ys = [None if (j < RRG_MOM_LAG or xs[j] is None or xs[j - RRG_MOM_LAG] is None)
              else 100 + RRG_SCALE * (xs[j] - xs[j - RRG_MOM_LAG]) for j in range(n)]
        if xs[-1] is None or ys[-1] is None:
            continue
        pts = [[round(xs[j], 2), round(ys[j], 2)] for j in range(max(0, n - tail), n) if xs[j] is not None and ys[j] is not None]
        out.append(dict(id=g, name=members[g]["name"], ratio=round(xs[-1], 2), momentum=round(ys[-1], 2), tail=pts))
    out.sort(key=lambda r: -(abs(r["ratio"] - 100) + abs(r["momentum"] - 100)))
    return out[:max_items]


def merge_alerts(existing, new, rebuild=False):
    """Append-only: keep every existing event; add new ones not already present (session+lens+group+state) and, unless the
    file was empty, only for sessions after the newest stored one."""
    if rebuild or not existing:
        base, newest = [], ""
    else:
        base, newest = list(existing), max(e["session"] for e in existing)
    keys = {(e["session"], e["group"], e["state"]) for e in base}
    for e in new:
        k = (e["session"], e["group"], e["state"])
        if k in keys or (newest and e["session"] <= newest):
            continue
        keys.add(k); base.append(e)
    base.sort(key=lambda e: (e["session"], e["lens"], e["group"], e["state"]))
    return base


def load_track_history(path):
    """Read only dated tracking snapshots; run() selects the past-only seed."""
    try:
        with open(path, encoding='utf-8') as fh:
            history = json.load(fh).get('emergentTrackHistory', {})
        return history if isinstance(history, dict) else {}
    except (OSError, ValueError):
        return {}


def run_daily(upto=None, write=True, rebuild_alerts=False, out_radar=OUT_RADAR, out_alerts=OUT_ALERTS):
    n_score = HISTORY_SESSIONS + WARMUP_SESSIONS
    sess, warn = load_sessions(n_score + PRE_SESSIONS, upto)
    uni = build_universe(sess, load_taxonomy(), load_etfs(), warn)
    radar = Radar(uni, load_themes())
    events = radar.run(n_score, event_from=radar.N - HISTORY_SESSIONS, prior_history=load_track_history(out_radar))
    out = build_output(radar)
    if write:
        os.makedirs(os.path.dirname(out_radar), exist_ok=True)
        write_json_atomic(out_radar, out, ensure_ascii=False, separators=(",", ":"))
        existing = []
        if os.path.exists(out_alerts) and not rebuild_alerts:
            try:
                existing = json.load(open(out_alerts, encoding="utf-8")).get("events", [])
            except (OSError, ValueError):
                existing = []
        merged = merge_alerts(existing, events, rebuild_alerts)
        write_json_atomic(out_alerts, dict(updated=out["meta"]["generated"], latestSession=out["meta"]["session"], events=merged),
                          ensure_ascii=False, indent=1)
    return radar, out, events


def print_replay(radar, names, show=90):
    dates, N = radar.u.dates, radar.N
    print(f"replay {dates[max(radar.days[0], radar.N - show)]} .. {dates[-1]}  ({min(show, len(radar.days))} shown sessions, {radar.u.quality['symbols']} symbols)")
    print("legend D dormant  E EMERGING  A ACTIVE  C COOLING  X EXIT_WATCH  . not ranked/unscored")
    lo = max(radar.days[0], N - show)
    for lens, nm in names:
        gids = [g for g, m in radar.mem.items() if m["lens"] == lens and m["name"] == nm]
        for gid in gids:
            mm = radar.mem[gid]
            codes = "".join(CODE[mm["state"][j]] for j in range(lo, N))
            ranks = [mm["rank"][j] for j in range(lo, N)]
            print(f"\n[{lens}] {nm}")
            print("  states:", codes)
            spans, cur = [], None
            for j in range(lo, N):
                s = mm["state"][j]
                if s != cur:
                    spans.append((dates[j][5:], s)); cur = s
            print("  changes:", " | ".join(f"{d} {s}" for d, s in spans if s))
            print("  rank last 20:", " ".join(f"{r if r else '-'}" for r in ranks[-20:]))
            best = [(r, dates[lo + k][5:]) for k, r in enumerate(ranks) if r]
            if best:
                print("  best rank:", min(best))
        if not gids:
            print(f"\n[{lens}] {nm}: NOT FOUND (group not scored in this window)")


def main(argv=None):
    ap = argparse.ArgumentParser(description="Cluster Radar")
    ap.add_argument("--upto", help="last session date YYYY-MM-DD (default newest)")
    ap.add_argument("--no-write", action="store_true")
    ap.add_argument("--rebuild-alerts", action="store_true", help="discard alerts.json history and rebuild it from this run")
    ap.add_argument("--replay", type=int, metavar="N", help="replay last N sessions, print state timelines, write nothing")
    ap.add_argument("--to", help="replay end date")
    ap.add_argument("--notify", action="store_true", help="after writing, run notify.py for the latest session")
    ap.add_argument("--dry-run", action="store_true", help="with --notify: print, send nothing")
    a = ap.parse_args(argv)
    if a.replay:
        sess, warn = load_sessions(a.replay + WARMUP_SESSIONS + PRE_SESSIONS, a.to or a.upto)
        uni = build_universe(sess, load_taxonomy(), load_etfs(), warn)
        radar = Radar(uni, load_themes())
        radar.run(a.replay + WARMUP_SESSIONS, event_from=radar.N - a.replay, prior_history=load_track_history(OUT_RADAR))
        print_replay(radar, [("sub", "Sugar"), ("sub", "Dairy Products"), ("sub", "Tea & Coffee"), ("super", "Agri & Rural Staples"),
                             ("sub", "Computers - Software & Consulting"), ("sub", "Pharmaceuticals")])
        lo = max(radar.days[0], radar.N - a.replay)
        em = sorted([(max([x for x in mm["score"][radar.N - 30:] if x is not None] or [-99]), gid) for gid, mm in radar.mem.items()
                     if mm["lens"] == "emergent"], reverse=True)[:5]
        print()
        print("TOP 5 EMERGENT CLUSTERS by peak anomaly score in the last 30 sessions")
        for _, gid in em:
            mm = radar.mem[gid]
            print()
            print(f"[emergent] {mm['name']}  ({gid})  members: {', '.join(mm['members'] or [])}")
            print("  states (replay window):", "".join(CODE[mm["state"][j]] for j in range(lo, radar.N)))
            print("  last 30 sessions score:", [mm["score"][j] for j in range(radar.N - 30, radar.N)])
            print("  changes:", " | ".join(f"{radar.u.dates[j][5:]} {mm['state'][j]}" for j in range(lo, radar.N)
                                           if mm["state"][j] and mm["state"][j] != mm["state"][j - 1]))
        print()
        print("alert counts in replay window by state:", dict(collections.Counter(e["state"] for e in radar.events)),
              "| per session mean", round(len(radar.events) / max(1, a.replay), 1))
        import notify
        stat = notify.policy_over_sessions(radar.events, notify.load_config()["policy"])
        tb, ta = sum(v["before"] for v in stat.values()), sum(v["after"] for v in stat.values())
        print(f"alerts per session over {a.replay} sessions: before policy {tb / a.replay:.2f} ({tb} events), after policy {ta / a.replay:.2f} "
              f"({ta} notifications, max {max([v['after'] for v in stat.values()] or [0])} in one session) + 1 digest on each of {len(stat)} sessions")
        return 0
    radar, out, ev = run_daily(a.upto, write=not a.no_write, rebuild_alerts=a.rebuild_alerts)
    print(f"session {out['meta']['session']}: " + ", ".join(f"{k} {v['ranked']} ranked" for k, v in out["lenses"].items())
          + f", micro {len(out['microClusters'])}, events {len(ev)}")
    if a.notify:
        import notify
        notify.run(dry_run=a.dry_run)
    return 0


if __name__ == "__main__":
    sys.exit(main())
