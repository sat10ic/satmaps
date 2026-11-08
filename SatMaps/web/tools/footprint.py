"""Per-stock participation footprint from NSE bhavcopy fields. THE one implementation (repo rule: one per metric).

Used by cluster_radar.py now; the position copilot reuses `stock_footprint` / `decline_forensics` next.
Cut-offs come from design/EDGE_ENGINE_DESIGN_2026-10-26.md section 3.1 and are PROVISIONAL - untested (T04 tunes them).

BAR SCHEMA  (one per session, session-aligned list; None = no print that session). A bar is a `Bar` or a dict with:
    o h l c   open / high / low / CLOSE_PRICE (NSE: VWAP of the last 30 minutes)
    prev      PREV_CLOSE
    avg       AVG_PRICE (exact day VWAP)
    qty       TTL_TRD_QNTY          turn  TURNOVER_LACS (Rs lakh)
    trades    NO_OF_TRADES          dq    DELIV_QTY (None when the file carries '-', e.g. BE series)
UNITS: every return-like number here is in PERCENT points (ret 1.2 = +1.2%), like `adr` (adr20_pct); LS, ret_adr, damage
are in ADR units. market_rets passed to decline_forensics is daily PERCENT.

FAIL-CLOSED: a missing field never becomes a default. The value stays None and `class` is None (never QUIET) with
`class_reason` saying why. QUIET is a positive claim ("looked, nothing there"); None means "could not look".
AUCTION CLOSE (RB_AUCTION_FIX): from 2026-08-03 an F&O stock's CLOSE is a closing-auction price, not the last-30-minute VWAP (auction.py). On such a bar
(Bar.auction True) LS and VW are None - never 0 - and the bar carries auctionClose True; the post-switch (CLOSE-AVG_PRICE)/ADR is its own key `ls_auction`.
ACCUMULATION on an auction bar reads ls_auction >= 0 in place of LS >= 0; the DISTRIBUTION wick path (needs LS < 0) is skipped; HEAVY_DELIVERY_UP
never needed LS. A Bar built without a symbol and session (synthetic tests, research harnesses) is never an auction bar.
F&O ARBITRAGE DISCOUNT (wave 4, UNTESTED): in an F&O stock, expiry-week cash-futures arbitrage inflates DELIV_QTY. When the stock is in
the futures feed, the session is T-3..T0 of the near expiry, futures OI rose and the futures basis is above +0.6%, the CLASSIFICATION reads
dvz x 0.5 (arb_discount / load_arb_flags / footprint_at(arb=True)). The raw dvz field is NOT changed; the output carries `arbDiscounted`.
No basis / OI / expiry for that session -> no discount is applied (never invented) and the caller sees None from arb_discount.

PE_FOOTPRINT (2026-11-01, section "PE_FOOTPRINT" at the end of this file; UNTESTED, every cut-off PROVISIONAL). H-based detectors `hv1_at`, `hve_at`,
`hvipo_at`, `volstep50_at`, `accdist_at`, `vdu_red_at`, `absorb_at`, `spike_state_at`, `inside_week_friday_at`, registered in structure.DETECTORS
(family 'micro'); keys in each result:
  pe_hv1          fired: today's split-adjusted volume > max of the prior 250 sessions. volRatio, priorMax.
  pe_hve          fired: today's raw volume > every bhav-store volume before today restated for scale breaks (split / bonus, adr.py band). vol, allTimeMax.
  pe_hvipo        fired: today's raw volume > the listing week's max (first 5 sessions). vol, weekMax, listed. None for non-IPO names.
  pe_volstep50    fired: SMA50(adj volume) / SMA50 60 sessions earlier >= 1.5. ratio.
  pe_accdist      fired: TODAY is an accumulation day. today (ACCUMULATION / DISTRIBUTION / NEUTRAL), acc20, dist20, delta20 (net, 20 sessions), valid20.
  pe_vdu_red      fired: red-day volume (last 10) < 0.75 x prior SMA20, inside a base, ATR10/ATR50 <= 0.65. redVsSma20, redVsGreen, atrRatio, baseRange.
  pe_absorb       fired: Deliv_Z (footprint dvz) >= 2, DELIV_PER >= 50, Ticket_Z (footprint tz) >= 1.5, DCR >= 0.70, close > AVG_PRICE.
                  The price leg is keyed `auction_close` on an F&O auction-close row (post 2026-08-03) and `closeAboveVwap` on a cash row; never both.
                  Small caps (mcap < Rs 10,000 Cr and turnover >= Rs 5 Cr): dealXcheck = SINGLE_PRINT_SUSPECT / DEAL_SEEN / NO_DEAL / DEALS_FEED_ABSENT / MCAP_UNKNOWN /
                  NOT_SMALL_CAP. SINGLE_PRINT_SUSPECT and DEALS_FEED_ABSENT block the fire.
  pe_spike_day    state SPIKE_DAY: Deliv_Z >= 2 and DELIV_PER >= 50 today. Never an entry (entryAllowed False).
  pe_spike_confirm state CONFIRMED: spike was yesterday and today's adjusted close > the spike-day high (FAILED when it is not, NONE otherwise).
  pe_iw_friday    fired: a Friday close that closes an inside week (weekly high < prior week's high and weekly low > prior week's low) on volume < 0.7 x prior 5-session mean.
Assumptions (marked, tell the owner if wrong): Deliv_Z / Ticket_Z are the existing 60-session log z-scores (dvz / tz), not the doc's 20-session quantity z;
"inside a base" = last 20 closes within 20 %; the elevated-delivery threshold for distribution is DELIV_PER >= 50.
"""
from __future__ import annotations

import datetime as _dt
import math
from typing import Optional, Sequence

from adr import adr20_pct
from auction import auction_close

# ---------------------------------------------------------------- PROVISIONAL constants - untested
Z_LOOKBACK = 60            # PROVISIONAL - untested: z-score window (own prior sessions, today excluded)
Z_MIN_PRIOR = 20           # PROVISIONAL - untested: fewest prior observations for a z
ADR_WINDOW_BARS = 45       # raw bars handed to adr20_pct (it uses up to 21 valid ones)
ACC_DVZ, ACC_DCR = 1.0, 0.55                         # ACCUMULATION: ret>0, dvz>=1, LS>=0, DCR>=0.55
HDU_DVZ, HDU_DCR, HDU_RET_ADR = 2.0, 0.55, 0.5                         # PROVISIONAL - untested: HEAVY_DELIVERY_UP: ret>0, ret_adr>=0.5, close>=open, dvz>=2, DCR>=0.55, ANY LS (presence spec 5.1; HILINFRA 2026-10-26 was QUIET at LS -0.24). HDU_RET_ADR keeps a near-flat absorbed gap-down day ABSORPTION; close>=open keeps a gap-up-and-fade red candle out
ABS_Z, ABS_RET_ADR, ABS_DCR = 1.5, 0.5, 0.6          # ABSORPTION: z>=1.5, |ret|<=0.5 ADR, DCR>=0.6, open<prev close
DIS_Z, DIS_DCR, DIS_WICK = 1.5, 0.35, 0.5            # DISTRIBUTION: z>=1.5 and (DCR<=0.35 or upper wick>=50% with LS<0)
CHURN_SVZ, CHURN_DVZ = 1.5, 0.5                      # CHURN: svz>=1.5 and dvz<0.5
# class tie-break order when more than one holds (ACCUMULATION/HEAVY_DELIVERY_UP/ABSORPTION and ABSORPTION/CHURN overlap): doc order
CLASSES = ("ACCUMULATION", "HEAVY_DELIVERY_UP", "ABSORPTION", "DISTRIBUTION", "CHURN", "QUIET")
# group breadth flags used by cluster_radar (per the Cluster Radar brief; deliberately looser than the daily class)
BR_ACC_DVZ = 1.0                                     # PROVISIONAL - untested: dvz>=1, ret>0, LS>=0
BR_DIS_Z, BR_DIS_DCR = 1.5, 0.35                     # PROVISIONAL - untested: (dvz|tz>=1.5) and (DCR<=0.35 or (LS<0 and ret<=0))
# decline_forensics
FX_IDIO_FLUSH_ADR = -1.0   # PROVISIONAL - untested: idio damage above this (in ADR) = the fall is beta
FX_DIST_SHARE = 1 / 3      # PROVISIONAL - untested: share of down days classed DISTRIBUTION
FX_DIST_DVZ = 1.0          # PROVISIONAL - untested: down-day mean dvz that, with LS<0, says institutional selling
FX_SHAKE_TZ = 0.0          # PROVISIONAL - untested: shakeout = down-day mean tz <= this (small tickets)
FX_SHAKE_DVZ = 0.5         # PROVISIONAL - untested: ... and down-day mean dvz < this (low delivery)
FX_BETA_MIN_OBS = 20       # PROVISIONAL - untested: paired obs needed to estimate beta, else beta=1 (flagged)
FX_BETA_LOOKBACK = 60
# F&O expiry-week arbitrage discount (wave 4)
ARB_DVZ_SCALE = 0.5        # PROVISIONAL - untested: classification reads dvz x this when the delivery looks arbitrage-driven
ARB_BASIS_PCT = 0.6        # PROVISIONAL - untested: futures basis above this percent (cash-futures carry trade is on)
ARB_EXPIRY_SESSIONS = 3    # PROVISIONAL - untested: T-3..T0, i.e. at most this many sessions up to and including the near expiry
# SAS10 - 10-session silent accumulation score (wave 4, spec 2.2)
SAS_N = 10                 # PROVISIONAL - untested: sessions t-9..t
SAS_MIN_VALID = 8          # PROVISIONAL - untested: valid daily values needed inside the 10 for a mean / count gate (else the gate is None)
SAS_TZ_MEAN = 0.50         # PROVISIONAL - untested: gate 1, mean ticket z at or above
SAS_BOX_ADR = 2.2          # PROVISIONAL - untested: gate 1, 10-day (max H - min L) / close in ADR units at or below
SAS_SPREAD_MEAN = 0.60     # PROVISIONAL - untested: gate 2, mean(dvz - svz) at or above (and no DISTRIBUTION day)
SAS_LS_MIN = 0.05          # PROVISIONAL - untested: gate 3, a day counts when LS is above this (ADR units)
SAS_LS_DAYS = 6            # PROVISIONAL - untested: gate 3, at least this many such days of 10
SAS_DCR_MEAN = 0.55        # PROVISIONAL - untested: gate 3, mean DCR at or above
SAS_PP20_MIN = 2           # PROVISIONAL - untested: gate 4, pocket pivots in 20 sessions at or above
SAS_VDU_MAX = 0.65         # PROVISIONAL - untested: gate 4, pullback red-day volume / 50d median at or below


class Bar:
    """`sym` + `d` (session YYYY-MM-DD) let the bar know whether its close is an auction price (auction.auction_close); `auction` may be given
    explicitly (tests) and otherwise comes from (sym, d). Without sym / d it is False."""
    __slots__ = ("o", "h", "l", "c", "prev", "avg", "qty", "turn", "trades", "dq", "sym", "d", "auction")

    def __init__(self, o=None, h=None, l=None, c=None, prev=None, avg=None, qty=None, turn=None, trades=None, dq=None, sym=None, d=None, auction=None):
        self.o, self.h, self.l, self.c, self.prev = o, h, l, c, prev
        self.avg, self.qty, self.turn, self.trades, self.dq = avg, qty, turn, trades, dq
        self.sym, self.d = sym, d
        self.auction = bool(auction) if auction is not None else auction_close(sym, d)

    @classmethod
    def of(cls, x):
        if x is None or isinstance(x, cls):
            return x
        return cls(**{k: x.get(k) for k in cls.__slots__})


def _pos(x):
    return x is not None and not (isinstance(x, float) and math.isnan(x)) and x > 0


def _ln(x):
    return math.log(x) if _pos(x) else None


def ret_pct(b: Optional[Bar]) -> Optional[float]:
    """Daily return in percent from the bar's own PREV_CLOSE. None when a field is missing or the ratio is a scale break."""
    if b is None or not _pos(b.c) or not _pos(b.prev):
        return None
    r = b.c / b.prev
    if r <= 0.55 or r >= 1.80:          # same band as adr.py: a corporate-action scale break, not a real move
        return None
    return (r - 1.0) * 100.0


_SPECIAL: dict = {}


def is_special_bar(d) -> bool:
    """True when the bar's session is a special (Muhurat / special Saturday) session whose volume must not enter a normal.
    Calendar-driven (design/data/special_sessions.json through special_sessions.volume_excluded). A bad calendar raises."""
    if not d:
        return False
    key = str(d)[:10]
    if key not in _SPECIAL:
        import special_sessions as SS
        _SPECIAL[key] = bool(SS.volume_excluded(key))
    return _SPECIAL[key]


def masked_zscore(series: Sequence, special: Sequence, i: int, lookback: int = Z_LOOKBACK, min_prior: int = Z_MIN_PRIOR) -> Optional[float]:
    """zscore() as if the special-session bars were not in the series: the window is the prior `lookback` NON-special entries.
    A special bar itself has no volume z. With no special bar in the series this is exactly zscore()."""
    if special[i]:
        return None
    if not any(special):
        return zscore(series, i, lookback, min_prior)
    comp = [v for k, v in enumerate(series) if not special[k]]
    j = sum(1 for k in range(i) if not special[k])
    return zscore(comp, j, lookback, min_prior)


class Prep:
    """ln series for one symbol, computed once. footprint_at(prep, i) is the single metric kernel."""
    __slots__ = ("bars", "lndv", "lnsv", "lnt", "special")

    def __init__(self, bars: Sequence):
        self.bars = [Bar.of(b) for b in bars]
        self.lndv, self.lnsv, self.lnt = [], [], []
        # volume-based normals skip special-session bars (prices keep them); see masked_zscore
        self.special = [is_special_bar(b.d) if b is not None else False for b in self.bars]
        for b in self.bars:
            if b is None:
                self.lndv.append(None); self.lnsv.append(None); self.lnt.append(None); continue
            dv = b.dq * b.avg if (b.dq is not None and _pos(b.avg)) else None
            sv = (b.qty - b.dq) * b.avg if (b.dq is not None and b.qty is not None and _pos(b.avg)) else None
            self.lndv.append(_ln(dv))
            self.lnsv.append(_ln(sv))
            self.lnt.append(_ln(b.turn * 1e5 / b.trades) if (_pos(b.turn) and _pos(b.trades)) else None)

    def vz(self, series: Sequence, i: int, lookback: int = Z_LOOKBACK, min_prior: int = Z_MIN_PRIOR) -> Optional[float]:
        return masked_zscore(series, self.special, i, lookback, min_prior)


def zscore(series: Sequence, i: int, lookback: int = Z_LOOKBACK, min_prior: int = Z_MIN_PRIOR) -> Optional[float]:
    """z of series[i] against the prior `lookback` entries (today excluded; None entries skipped). None if too short / flat."""
    x = series[i]
    if x is None:
        return None
    n = s = ss = 0
    for j in range(max(0, i - lookback), i):
        v = series[j]
        if v is not None:
            n += 1; s += v; ss += v * v
    if n < min_prior:
        return None
    m = s / n
    var = ss / n - m * m
    if var <= 1e-12:
        return None
    return (x - m) / math.sqrt(var)


def adr_at(bars: Sequence, i: int) -> Optional[float]:
    """Canonical ADR20 % at session i (adr.adr20_pct over the raw bars; missing bars become NaN and are skipped)."""
    lo = max(0, i - ADR_WINDOW_BARS)
    nan = float("nan")
    hs, ls, cs, os_ = [], [], [], []
    for j in range(lo, i + 1):
        b = bars[j]
        if b is None or b.h is None or b.l is None or b.c is None:
            hs.append(nan); ls.append(nan); cs.append(nan); os_.append(nan)
        else:
            hs.append(b.h); ls.append(b.l); cs.append(b.c); os_.append(b.o if b.o is not None else nan)
    return adr20_pct(hs, ls, cs, os_)


def footprint_at(p: Prep, i: int, adr: Optional[float] = None, arb: bool = False) -> dict:
    """Footprint of session i from a Prep. `adr` may be passed to avoid recomputing it.
    arb=True (see arb_discount): the CLASS is decided with dvz x ARB_DVZ_SCALE; the dvz field itself stays raw; `arbDiscounted` records it."""
    b = p.bars[i] if 0 <= i < len(p.bars) else None
    out = dict(ret=None, DCR=None, LS=None, VW=None, ret_adr=None, upper_wick=None, dvz=None, svz=None, tz=None,
               adr=None, **{"class": None}, class_reason=None, arbDiscounted=bool(arb), auctionClose=False, ls_auction=None)
    if b is None:
        out["class_reason"] = "no_bar"
        return out
    out["ret"] = ret_pct(b)
    out["auctionClose"] = bool(b.auction)
    out["dvz"] = masked_zscore(p.lndv, p.special, i)
    out["svz"] = masked_zscore(p.lnsv, p.special, i)
    out["tz"] = masked_zscore(p.lnt, p.special, i)
    a = adr if adr is not None else adr_at(p.bars, i)
    out["adr"] = a
    rng = (b.h - b.l) if (b.h is not None and b.l is not None) else None
    if rng is not None and rng > 0 and b.c is not None:
        out["DCR"] = (b.c - b.l) / rng
        if _pos(b.avg) and not b.auction:
            out["VW"] = (b.c - b.avg) / rng
        if b.o is not None:
            out["upper_wick"] = (b.h - max(b.o, b.c)) / rng
    if _pos(b.avg) and b.c is not None and a:
        late = ((b.c - b.avg) / b.avg * 100.0) / a
        if b.auction:
            out["ls_auction"] = late             # an auction price vs the day VWAP: its own quantity, never LS
        else:
            out["LS"] = late
    if out["ret"] is not None and a:
        out["ret_adr"] = out["ret"] / a
    cf = out
    if arb and out["dvz"] is not None:
        cf = dict(out); cf["dvz"] = out["dvz"] * ARB_DVZ_SCALE
    out["class"], out["class_reason"] = _classify(cf, b)
    return out


def _classify(f: dict, b: Bar):
    auc = bool(f.get("auctionClose"))
    miss = [k for k in (("ret", "DCR", "dvz", "tz") if auc else ("ret", "DCR", "LS", "dvz", "tz")) if f[k] is None]
    if miss:
        why = "zero_range" if (f["DCR"] is None and b.h is not None and b.l is not None and b.h == b.l) else "missing:" + ",".join(miss)
        return None, why
    ret, dcr, ls, dvz, tz, svz = f["ret"], f["DCR"], f["LS"], f["dvz"], f["tz"], f["svz"]
    zmax = max(dvz, tz)
    if auc:                                      # auction close: LS is None. ACCUMULATION reads the separate ls_auction (None -> not ACCUMULATION); the LS<0 wick path below is skipped
        lsa = f.get("ls_auction")
        if ret > 0 and dvz >= ACC_DVZ and lsa is not None and lsa >= 0 and dcr >= ACC_DCR:
            return "ACCUMULATION", None
    elif ret > 0 and dvz >= ACC_DVZ and ls >= 0 and dcr >= ACC_DCR:
        return "ACCUMULATION", None
    if (ret > 0 and f["ret_adr"] >= HDU_RET_ADR and b.o is not None and b.c >= b.o and dvz >= HDU_DVZ and dcr >= HDU_DCR):                    # accumulation with a sub-VWAP close (LS < 0): a heavy-delivery up day is never QUIET
        return "HEAVY_DELIVERY_UP", None
    if (zmax >= ABS_Z and abs(f["ret_adr"]) <= ABS_RET_ADR and dcr >= ABS_DCR
            and b.o is not None and b.prev is not None and b.o < b.prev):
        return "ABSORPTION", None
    if zmax >= DIS_Z and (dcr <= DIS_DCR or (ls is not None and (f["upper_wick"] or 0.0) >= DIS_WICK and ls < 0)):
        return "DISTRIBUTION", None
    if svz is not None and svz >= CHURN_SVZ and dvz < CHURN_DVZ:
        return "CHURN", None
    return "QUIET", None


def stock_footprint(bars: Sequence, i: int, arb: bool = False) -> dict:
    """Footprint of session i. bars = session-aligned list (see module doc); only bars[:i+1] are read (no look-ahead)."""
    lo = max(0, i - Z_LOOKBACK - ADR_WINDOW_BARS)
    return footprint_at(Prep(bars[lo:i + 1]), i - lo, arb=arb)


def breadth_flags(fp: dict):
    """(accumulating, distributing) flags for GROUP breadth, per the Cluster Radar brief (not the daily class).
    acc: dvz>=1 and ret>0 and LS>=0, OR the daily class is HEAVY_DELIVERY_UP.   dist: (dvz>=1.5 or tz>=1.5) and (DCR<=0.35 or (LS<0 and ret<=0)).
    Any needed input None -> that flag is False (fail-closed: never inferred)."""
    dvz, tz, ret, ls, dcr = fp.get("dvz"), fp.get("tz"), fp.get("ret"), fp.get("LS"), fp.get("DCR")
    if fp.get("auctionClose"):                                              # auction close: LS is None; the accumulation flag reads the separate ls_auction, the LS<0 distribution path stays off
        ls_acc = fp.get("ls_auction")
    else:
        ls_acc = ls
    acc = dvz is not None and ret is not None and ls_acc is not None and dvz >= BR_ACC_DVZ and ret > 0 and ls_acc >= 0
    acc = acc or fp.get("class") == "HEAVY_DELIVERY_UP"                      # ret>0, dvz>=2 by construction; a sub-VWAP close (LS<0) still counts as buying
    zs = [z for z in (dvz, tz) if z is not None]
    dist = False
    if zs and max(zs) >= BR_DIS_Z:
        dist = (dcr is not None and dcr <= BR_DIS_DCR) or (ls is not None and ret is not None and ls < 0 and ret <= 0)
    return bool(acc), bool(dist)


def _beta(bars_rets, mkt, lo, hi):
    xs, ys = [], []
    for j in range(max(0, lo), hi):
        if bars_rets[j] is not None and j < len(mkt) and mkt[j] is not None:
            xs.append(bars_rets[j]); ys.append(mkt[j])
    if len(xs) < FX_BETA_MIN_OBS:
        return None
    mx, my = sum(xs) / len(xs), sum(ys) / len(ys)
    vy = sum((y - my) ** 2 for y in ys)
    if vy <= 1e-12:
        return None
    return sum((x - mx) * (y - my) for x, y in zip(xs, ys)) / vy


def decline_forensics(bars: Sequence, i: int, n: int, market_rets: Sequence, beta: Optional[float] = None) -> dict:
    """Why did the stock fall over the last n sessions (i-n+1..i)?  market_rets: daily market return in percent, aligned to bars.
    Returns stock_ret / market_ret (compounded %, same days), beta (+ beta_source), idio_adr (stock - beta*market, in ADR
    units; negative = idiosyncratic damage), the footprint mix of the stock's down days (mean tz, mean dvz, share of
    DISTRIBUTION days), latest LS, and label in {BETA_FLUSH, RETAIL_SHAKEOUT, DISTRIBUTION, MIXED}.
    Fail-closed: any gap in the window (bar/return/market return missing) -> label None with `reason`."""
    out = dict(n=n, stock_ret=None, market_ret=None, beta=None, beta_source=None, idio_adr=None, down_days=0,
               mean_tz=None, mean_dvz=None, dist_share=None, ls=None, adr=None, label=None, reason=None, auctionClose=False)
    lo = i - n + 1
    if n < 1 or lo < 0 or i >= len(bars):
        out["reason"] = "window_out_of_range"; return out
    p = Prep(bars[max(0, i - Z_LOOKBACK - ADR_WINDOW_BARS):i + 1])
    off = max(0, i - Z_LOOKBACK - ADR_WINDOW_BARS)
    rets = [ret_pct(b) for b in p.bars]
    sc = mc = 1.0
    for j in range(lo, i + 1):
        r = rets[j - off]
        m = market_rets[j] if j < len(market_rets) else None
        if r is None or m is None:
            out["reason"] = "missing_return_or_market_return"; return out
        sc *= 1 + r / 100.0; mc *= 1 + m / 100.0
    out["stock_ret"], out["market_ret"] = (sc - 1) * 100.0, (mc - 1) * 100.0
    last = footprint_at(p, i - off)
    out["adr"], out["ls"] = last["adr"], last["LS"]
    out["auctionClose"] = bool(last["auctionClose"])
    if not last["adr"]:
        out["reason"] = "no_adr"; return out
    if beta is None:
        full = [None] * off + rets
        beta = _beta(full, market_rets, lo - FX_BETA_LOOKBACK, lo)
        out["beta_source"] = "estimated" if beta is not None else "assumed_1"
        if beta is None:
            beta = 1.0
    else:
        out["beta_source"] = "given"
    out["beta"] = beta
    out["idio_adr"] = (out["stock_ret"] - beta * out["market_ret"]) / last["adr"]
    tzs, dvzs, nd, dist = [], [], 0, 0
    for j in range(lo, i + 1):
        if rets[j - off] < 0:
            nd += 1
            f = footprint_at(p, j - off)
            if f["tz"] is not None: tzs.append(f["tz"])
            if f["dvz"] is not None: dvzs.append(f["dvz"])
            if f["class"] == "DISTRIBUTION": dist += 1
    out["down_days"] = nd
    out["mean_tz"] = sum(tzs) / len(tzs) if tzs else None
    out["mean_dvz"] = sum(dvzs) / len(dvzs) if dvzs else None
    out["dist_share"] = dist / nd if nd else None
    if nd == 0 or out["mean_dvz"] is None or out["mean_tz"] is None or (out["ls"] is None and not out["auctionClose"]):
        out["reason"] = "no_down_day_footprint"; return out
    if out["idio_adr"] > FX_IDIO_FLUSH_ADR:
        out["label"] = "BETA_FLUSH"
    elif out["dist_share"] >= FX_DIST_SHARE or (out["mean_dvz"] >= FX_DIST_DVZ and out["ls"] is not None and out["ls"] < 0):
        out["label"] = "DISTRIBUTION"
    elif out["mean_tz"] <= FX_SHAKE_TZ and out["mean_dvz"] < FX_SHAKE_DVZ:
        out["label"] = "RETAIL_SHAKEOUT"
    else:
        out["label"] = "MIXED"
    return out


# ---------------------------------------------------------------- F&O expiry-week arbitrage discount (wave 4, spec 2.3 row 2)
def arb_discount(basis_pct, oi_chg, sessions_to_expiry) -> Optional[bool]:
    """True when the cash-futures arbitrage discount applies: expiry week (0 <= sessions_to_expiry <= ARB_EXPIRY_SESSIONS), futures OI up
    (oi_chg > 0) and futures basis above ARB_BASIS_PCT percent. None when any input is missing (could not look - no discount, never a guess)."""
    if basis_pct is None or oi_chg is None or sessions_to_expiry is None:
        return None
    return bool(0 <= sessions_to_expiry <= ARB_EXPIRY_SESSIONS and oi_chg > 0 and basis_pct > ARB_BASIS_PCT)


def load_arb_flags(rows) -> tuple:
    """({(symbol, date): bool|None}, set of symbols present in the futures feed). `rows` = fo_oi.jsonl dicts (design/data/feeds/fo_oi.jsonl:
    date, symbol, near_expiry, basis_pct, oi_chg). Sessions to expiry = trading sessions from the row's date up to the near expiry
    (stamps.sessions_between: weekday rule + web/tools/nse_holidays.json). A row that lacks a field, or a date the calendar cannot count, is None."""
    import stamps
    flags, syms, cache = {}, set(), {}
    for r in rows:
        sym, d = r.get("symbol"), r.get("date")
        if not sym or not d:
            continue
        syms.add(sym)
        ne = r.get("near_expiry")
        k = None
        if ne:
            key = (d, ne)
            if key not in cache:
                try:
                    cache[key] = stamps.sessions_between(d, ne)
                except (RuntimeError, ValueError):
                    cache[key] = None
            k = cache[key]
        flags[(sym, d)] = arb_discount(r.get("basis_pct"), r.get("oi_chg"), k)
    return flags, syms


# ---------------------------------------------------------------- SAS10 (wave 4, spec 2.2): 10-session Silent Accumulation Score
def sas10_gates(fps: Sequence, hs: Sequence, ls: Sequence, close, adr, pocket20, vdu) -> dict:
    """Four gates over sessions t-9..t. `fps` = 10 footprint dicts (oldest first; None allowed), `hs`/`ls` = the 10 highs / lows (None allowed),
    `close` today's raw close, `adr` today's ADR20 percent, `pocket20` pocket pivots in 20 sessions, `vdu` pullback red-day volume ratio.
      G1 tickets in a tight coil : mean(tz) >= SAS_TZ_MEAN and (max H - min L) / close x 100 / adr <= SAS_BOX_ADR
      G2 delivery over churn     : mean(dvz - svz) >= SAS_SPREAD_MEAN and no DISTRIBUTION day
      G3 closing lift            : count(LS > SAS_LS_MIN) >= SAS_LS_DAYS and mean(DCR) >= SAS_DCR_MEAN
      G4 up/down volume          : pocket20 >= SAS_PP20_MIN and vdu <= SAS_VDU_MAX
    Each gate is True / False / None (None = an input could not be computed: a mean or count needs SAS_MIN_VALID of 10 valid days, the box needs
    all 10 bars; a gate that is already False on a known half stays False). count = gates that are True (a None never counts, so the count is a floor);
    evaluable = gates that are not None. count is None when no gate could be evaluated. Reads only the 10 sessions handed in (no look-ahead)."""
    n = SAS_N
    fps = list(fps)[-n:]
    fps = [None] * (n - len(fps)) + fps
    hs, ls = list(hs)[-n:], list(ls)[-n:]

    def vals(key):
        return [f.get(key) for f in fps if f is not None and f.get(key) is not None]

    def mean(xs):
        return sum(xs) / len(xs) if len(xs) >= SAS_MIN_VALID else None

    def both(a, b):          # a, b in {True, False, None}: False wins, then None
        if a is False or b is False: return False
        if a is None or b is None: return None
        return True

    tz = mean(vals("tz"))
    box = None
    if len(hs) == n and len(ls) == n and all(x is not None for x in hs) and all(x is not None for x in ls) and _pos(close) and _pos(adr):
        box = (max(hs) - min(ls)) / close * 100.0 / adr
    g1 = both(None if tz is None else tz >= SAS_TZ_MEAN, None if box is None else box <= SAS_BOX_ADR)

    spreads = [f["dvz"] - f["svz"] for f in fps if f is not None and f.get("dvz") is not None and f.get("svz") is not None]
    sp = mean(spreads)
    classes = [f.get("class") for f in fps if f is not None and f.get("class") is not None]
    nodis = None
    if "DISTRIBUTION" in classes: nodis = False
    elif len(classes) >= SAS_MIN_VALID: nodis = True
    g2 = both(None if sp is None else sp >= SAS_SPREAD_MEAN, nodis)

    lsv = vals("LS")
    lsok = None
    auc_days = sum(1 for f in fps if f is not None and f.get("auctionClose"))
    if auc_days:                                  # a window that touches an auction close never counts LS days: the two closes are not pooled (gate None, not False)
        lsv = []
    elif sum(1 for x in lsv if x > SAS_LS_MIN) >= SAS_LS_DAYS: lsok = True
    elif len(lsv) >= SAS_MIN_VALID: lsok = False
    dcr = mean(vals("DCR"))
    g3 = both(lsok, None if dcr is None else dcr >= SAS_DCR_MEAN)

    g4 = both(None if pocket20 is None else pocket20 >= SAS_PP20_MIN, None if vdu is None else vdu <= SAS_VDU_MAX)

    gates = [g1, g2, g3, g4]
    ev = sum(1 for g in gates if g is not None)
    return dict(gates=gates, count=(sum(1 for g in gates if g is True) if ev else None), evaluable=ev,
                tzMean=tz, boxAdr=box, spreadMean=sp, lsDays=sum(1 for x in lsv if x > SAS_LS_MIN) if lsv else None, dcrMean=dcr, auctionDays=auc_days)


# ================================================================= PE_FOOTPRINT (2026-11-01): institutional presence and day-2 kernels
# Source: design/research/POLYMORPHIC_ENGINE_ARCHITECTURE_SOURCE_2026-11-01.md s3, s6 Phase 2, s8.3 rows 4 and 6, s8.5 Sprint 4.
# Every cut-off is PROVISIONAL - untested. All reads are as-of t (bars <= t only; H.dates / H.ext carry no future rows).
PE_HV_LOOK, PE_HV_MIN = 250, 200          # HV1: prior sessions; fewest valid prior volumes (else None)
PE_HV_WEEK = 5                            # HVIPO: the listing week = the first 5 sessions from listing
PE_STEP_SMA, PE_STEP_LAG, PE_STEP_MIN = 50, 60, 1.5      # volume step-up (TraderLion R14)
PE_ACC_SMA = 30                           # accumulation / distribution: volume above its prior 30-session SMA
PE_DELIV_HI = 50.0                        # DELIV_PER % at or above = elevated delivery
PE_DELIV_LO = 30.0                        # up close on DELIV_PER below this = speculative churn (distribution)
PE_ACC_DCR = 0.50                         # accumulation day: DCR above this
PE_DIST_DROP = -2.0                       # distribution day: return below this percent (on elevated delivery)
PE_VDU_SMA, PE_VDU_WIN, PE_VDU_RATIO = 20, 10, 0.75      # red-day volume over the last 10 sessions < 0.75 x prior SMA20
PE_ATR_SHORT, PE_ATR_LONG, PE_ATR_RATIO = 10, 50, 0.65   # ATR10 / ATR50 at or below (doc range 0.60-0.70)
PE_BASE_WIN, PE_BASE_RANGE = 20, 0.20     # ASSUMPTION: "inside a base" = the last 20 closes within 20 % (max / min - 1)
PE_ABS_DVZ, PE_ABS_TZ, PE_ABS_DCR = 2.0, 1.5, 0.70       # absorption (doc s3)
PE_SPIKE_DVZ = 2.0                        # delivery spike day: Deliv_Z >= 2 and DELIV_PER >= 50
PE_SMALL_MCAP_CR, PE_SMALL_TURN_CR = 10000.0, 5.0        # small cap for the bulk / block cross-check (doc s3)
PE_DEAL_COVER = 0.5                       # bulk + block BUY value / that day's delivery value at or above this = SINGLE_PRINT_SUSPECT
PE_CA_TOL = 1e-3                          # adjustment-factor spread inside the window above this = a corporate action in the window


def _pe(fired, **kw):
    d = dict(fired=bool(fired))
    d.update(kw)
    return d


def _fin(x) -> bool:
    return x is not None and isinstance(x, (int, float)) and math.isfinite(x)


def _r4(x):
    return None if x is None else round(x, 4)


def deliv_per(dq, qty):
    """DELIV_PER in percent (DELIV_QTY / TTL_TRD_QNTY x 100). None when either is missing or the volume is not positive."""
    if dq is None or not _pos(qty) or dq < 0:
        return None
    return dq / qty * 100.0


def adj_volume(H, j):
    """Split-adjusted share volume at session j: raw TTL_TRD_QNTY / f, f = adjusted / raw close. None when the bar or f is missing."""
    if j < 0 or j >= H.n or not _pos(H.v[j]):
        return None
    f = H.adj().f[j]
    return H.v[j] / f if (math.isfinite(f) and f > 0) else None


def _mean_all(xs, n):
    return sum(xs) / n if (len(xs) == n and all(x is not None for x in xs)) else None


def _sma_vol(H, j, n):
    """Mean adjusted volume over the n sessions ending at j (j included); None unless all n are valid."""
    if j - n + 1 < 0:
        return None
    return _mean_all([adj_volume(H, k) for k in range(j - n + 1, j + 1)], n)


def _sma_vol_prior(H, j, n):
    """Mean adjusted volume over the n sessions before j (j excluded); None unless all n are valid."""
    if j - n < 0:
        return None
    return _mean_all([adj_volume(H, k) for k in range(j - n, j)], n)


def _ca_in_window(H, t) -> bool:
    """True when the adjustment factor moves between the first loaded session and t (a split / bonus / large adjustment), or no factor is known. Bars after t are never read.
    Raw store volume is not split-adjusted, so HVE / HVIPO fail closed on these names."""
    fs = [x for x in H.adj().f[:t + 1] if math.isfinite(x) and x > 0]
    if len(fs) < 2:
        return True
    return max(fs) / min(fs) - 1.0 > PE_CA_TOL


def _ok_bar(H, j) -> bool:
    if not H.ok(j) or not H.present(j):
        return False
    A = H.adj()
    return math.isfinite(A.h[j]) and math.isfinite(A.l[j])


# ---------------------------------------------------------------- HV1 / HVE / HVIPO (doc s3, R23)
def hv1_at(H, t):
    """HV1: today's split-adjusted volume is above the highest adjusted volume of the prior 250 sessions. None without 200 valid prior volumes."""
    v = adj_volume(H, t)
    if v is None:
        return None
    prior = [x for x in (adj_volume(H, k) for k in range(max(0, t - PE_HV_LOOK), t)) if x is not None]
    if len(prior) < PE_HV_MIN:
        return None
    m = max(prior)
    return _pe(v > m, volRatio=round(v / m, 3), priorMax=round(m, 1))


def hve_at(H, t):
    """HVE: today's RAW volume is above every split / bonus-restated bhav-store volume before today (all-time max, H.ext['vol_prefix_before']).
    H.ext['vol_prefix_before'] is the store prefix restated by scale breaks (footprint.adjusted_prefix_max) for today's session only; None otherwise."""
    pref = H.ext.get('vol_prefix_before')
    if not pref or pref[t] is None or not _pos(H.v[t]):
        return None
    return _pe(H.v[t] > pref[t], vol=H.v[t], allTimeMax=round(pref[t], 1))


def hvipo_at(H, t):
    """HVIPO: today's RAW volume is above the highest raw volume of the listing week (H.ext['ipo_week'] = {listed, end, max}), once that week has closed
    by today. None for names that are not IPOs (no listing week) and when a corporate action sits in the window."""
    wk = H.ext.get('ipo_week')
    if not wk or _ca_in_window(H, t) or H.dates[t] <= wk['end'] or not _pos(H.v[t]):
        return None
    return _pe(H.v[t] > wk['max'], vol=H.v[t], weekMax=round(wk['max'], 1), listed=wk['listed'])


# ---------------------------------------------------------------- 50-day volume step-up (TraderLion R14)
def volstep50_at(H, t):
    """SMA50(adjusted volume) at t over SMA50 at t-60; fired at 1.5 or more. None without 50 valid volumes at both ends."""
    a = _sma_vol(H, t, PE_STEP_SMA)
    b = _sma_vol(H, t - PE_STEP_LAG, PE_STEP_SMA)
    if a is None or b is None or b <= 0:
        return None
    r = a / b
    return _pe(r >= PE_STEP_MIN, ratio=round(r, 3))


# ---------------------------------------------------------------- accumulation / distribution days and the 20-session delta (doc s3)
def day_class(H, j):
    """'ACCUMULATION' | 'DISTRIBUTION' | 'NEUTRAL' for session j, or None when a field is missing. Volume must beat its prior 30-session SMA first.
    ACCUMULATION: up close, DELIV_PER >= 50, DCR > 0.50.   DISTRIBUTION: close below -2 % on DELIV_PER >= 50, or up on DELIV_PER < 30."""
    if not H.ok(j) or not H.present(j):
        return None
    v = adj_volume(H, j)
    base = _sma_vol_prior(H, j, PE_ACC_SMA)
    ret = H.ret[j]
    f = H.fp(j)
    dp = deliv_per(H.dq[j] if H.dq is not None else None, H.v[j])
    if v is None or base is None or ret is None or f is None or dp is None or f.get('DCR') is None:
        return None
    if v <= base:
        return 'NEUTRAL'
    if ret > 0 and dp >= PE_DELIV_HI and f['DCR'] > PE_ACC_DCR:
        return 'ACCUMULATION'
    if (ret < PE_DIST_DROP and dp >= PE_DELIV_HI) or (ret > 0 and dp < PE_DELIV_LO):
        return 'DISTRIBUTION'
    return 'NEUTRAL'


def accdist_at(H, t):
    """Today's accumulation / distribution class and the net delta over the last 20 sessions (accumulation days minus distribution days).
    fired = today is an ACCUMULATION day. None unless at least 15 of the 20 sessions can be classified."""
    if not H.ok(t):
        return None
    cls = [day_class(H, j) for j in range(max(0, t - 19), t + 1)]
    valid = [c for c in cls if c is not None]
    if len(valid) < 15:
        return None
    acc = sum(1 for c in valid if c == 'ACCUMULATION')
    dist = sum(1 for c in valid if c == 'DISTRIBUTION')
    today = cls[-1]
    return _pe(today == 'ACCUMULATION', today=today, acc20=acc, dist20=dist, delta20=acc - dist, valid20=len(valid))


# ---------------------------------------------------------------- red-vs-green VDU and ATR compression (doc s3)
def _atr(H, t, n):
    """Simple mean true range over the n sessions ending at t, on the adjusted chain. None when any bar in the span is missing."""
    if t - n + 1 < 1:
        return None
    A = H.adj()
    trs = []
    for j in range(t - n + 1, t + 1):
        if not (_ok_bar(H, j) and H.ok(j - 1)):
            return None
        h, l, pc = A.h[j], A.l[j], A.c[j - 1]
        trs.append(max(h - l, abs(h - pc), abs(l - pc)))
    return sum(trs) / n


def vdu_red_at(H, t):
    """DOC VARIANT (doc l.101 / l.757). The Chhirag manual contradicts the red-candle trigger (DC-10, DC-24: colour is a weak comparison); kept for comparison.
    Red-vs-green VDU inside a base. fired = mean volume of the down days in the last 10 sessions < 0.75 x the prior 20-session SMA, AND the last 20
    closes sit within 20 % (ASSUMPTION), AND ATR10 / ATR50 <= 0.65. Also reports the red / green volume ratio over the same 10 sessions."""
    if not H.ok(t):
        return None
    win = range(max(0, t - PE_VDU_WIN + 1), t + 1)
    red = [adj_volume(H, j) for j in win if H.ret[j] is not None and H.ret[j] < 0]
    grn = [adj_volume(H, j) for j in win if H.ret[j] is not None and H.ret[j] > 0]
    red_ok = len(red) >= 2 and all(x is not None for x in red)
    grn_ok = len(grn) >= 2 and all(x is not None for x in grn)
    sma = _sma_vol_prior(H, t, PE_VDU_SMA)
    A = H.adj()
    if t - PE_BASE_WIN + 1 < 0:
        return None
    closes = [A.c[j] for j in range(t - PE_BASE_WIN + 1, t + 1)]
    if not all(math.isfinite(x) for x in closes):
        return None
    base_rng = max(closes) / min(closes) - 1.0
    red_mean = sum(red) / len(red) if red_ok else None
    red_vs_sma = (red_mean / sma) if (red_mean is not None and sma) else None
    red_vs_grn = (red_mean / (sum(grn) / len(grn))) if (red_mean is not None and grn_ok) else None
    s, l = _atr(H, t, PE_ATR_SHORT), _atr(H, t, PE_ATR_LONG)
    atr_ratio = s / l if (s and l) else None
    in_base = base_rng <= PE_BASE_RANGE
    fired = red_vs_sma is not None and red_vs_sma < PE_VDU_RATIO and in_base and atr_ratio is not None and atr_ratio <= PE_ATR_RATIO
    return _pe(fired, redVsSma20=_r4(red_vs_sma), redVsGreen=_r4(red_vs_grn), atrRatio=_r4(atr_ratio), baseRange=round(base_rng, 3), inBase=in_base)


# ---------------------------------------------------------------- institutional absorption, small-cap deal cross-check (doc s3)
def deal_check_at(H, t, close, dq, avg):
    """Small-cap cross-check against the bulk / block feed (H.deals = this symbol's rows public at t, None when the feed is absent).
    Returns one label. Small cap = market cap (shares x close) below Rs 10,000 Cr and turnover >= Rs 5 Cr on the session."""
    shares = H.ext.get('shares_cr')
    turn = H.turn[t] if H.turn is not None else None
    if not _fin(shares) or not _fin(close):
        return 'MCAP_UNKNOWN'
    if not (shares * close < PE_SMALL_MCAP_CR and _fin(turn) and turn / 100.0 >= PE_SMALL_TURN_CR):
        return 'NOT_SMALL_CAP'
    if H.deals is None:
        return 'DEALS_FEED_ABSENT'
    day = H.dates[t]
    buy = sum(float(d.get('value_cr') or 0.0) for d in H.deals
              if d.get('date') == day and d.get('side') == 'BUY' and d.get('kind') in ('BULK', 'BLOCK'))
    dval = (dq * avg / 1e7) if (dq and avg) else None           # delivery value in Rs crore
    if buy > 0 and dval and buy / dval >= PE_DEAL_COVER:
        return 'SINGLE_PRINT_SUSPECT'
    return 'DEAL_SEEN' if buy > 0 else 'NO_DEAL'


def _absorb(H, t, zdv, ztk, basis):
    """Shared absorption kernel. zdv / ztk = the Deliv_Z and Ticket_Z in use (footprint's 60-session log z, or the doc's 20-session z)."""
    if not H.ok(t) or not H.present(t):
        return None
    f = H.fp(t)
    dp = deliv_per(H.dq[t] if H.dq is not None else None, H.v[t])
    avg = H.avg[t] if H.avg is not None else None
    if f is None or dp is None or not _fin(avg) or avg <= 0 or f.get('DCR') is None or not _fin(zdv) or not _fin(ztk):
        return None
    auc = bool(f.get('auctionClose'))
    above = H.c[t] > avg
    base = zdv >= PE_ABS_DVZ and dp >= PE_DELIV_HI and ztk >= PE_ABS_TZ and f['DCR'] >= PE_ABS_DCR
    deal = deal_check_at(H, t, H.c[t], H.dq[t] if H.dq is not None else None, avg)
    blocked = deal in ('SINGLE_PRINT_SUSPECT', 'DEALS_FEED_ABSENT')
    return _pe(base and above and not blocked, zBasis=basis, deliveryZ=_r4(zdv), ticketZ=_r4(ztk),
               deliv_z20=_r4(doc_z20(H, t, 'dq')), ticket_z20=_r4(doc_z20(H, t, 'tkt')),
               delivPer=round(dp, 2), dcr=_r4(f['DCR']),
               auction_close=above if auc else None, closeAboveVwap=None if auc else above, auctionClose=auc, dealXcheck=deal)


def absorb_at(H, t):
    """pe_absorb (current): Deliv_Z = footprint dvz (60-session log z), Ticket_Z = footprint tz; DELIV_PER >= 50, DCR >= 0.70, close above AVG_PRICE.
    On an F&O auction-close row the price leg is `auction_close` and `closeAboveVwap` is None; a small cap whose deal check is SINGLE_PRINT_SUSPECT or
    DEALS_FEED_ABSENT does not fire."""
    if not (H.ok(t) and H.present(t)):
        return None
    f = H.fp(t)
    if f is None:
        return None
    return _absorb(H, t, f.get('dvz'), f.get('tz'), 'log_z60')


def absorb_doc_at(H, t):
    """pe_absorb_doc: the same test on the doc's 20-session quantity z-scores (DELIV_QTY vs its 20 prior sessions; TTL_TRD_QNTY / NO_OF_TRADES vs its
    20 prior sessions), with the doc thresholds: Deliv_Z >= 2, DELIV_PER >= 50, Ticket_Z >= 1.5, DCR >= 0.70, close above AVG_PRICE."""
    if not (H.ok(t) and H.present(t)):
        return None
    return _absorb(H, t, doc_z20(H, t, 'dq'), doc_z20(H, t, 'tkt'), 'doc_z20')


# ---------------------------------------------------------------- delivery spike: day-2 confirmation state machine (doc s8.3 row 4)
def _spike(H, j):
    f = H.fp(j)
    dp = deliv_per(H.dq[j] if H.dq is not None else None, H.v[j])
    if f is None or f.get('dvz') is None or dp is None:
        return None
    return f['dvz'] >= PE_SPIKE_DVZ and dp >= PE_DELIV_HI


def spike_state_at(H, t):
    """SPIKE_DAY on a spike session (never an entry). CONFIRMED on the next session when its adjusted close is above the spike-day high;
    FAILED when it is not; NONE otherwise. The 15-minute abort rule needs intraday bars and is not built."""
    if t < 1 or not H.ok(t) or not H.ok(t - 1):
        return None
    st, sp = _spike(H, t), _spike(H, t - 1)
    if st is None or sp is None:
        return None
    A = H.adj()
    if st:
        state = 'SPIKE_DAY'
    elif sp:
        state = 'CONFIRMED' if A.c[t] > A.h[t - 1] else 'FAILED'
    else:
        state = 'NONE'
    return dict(fired=state == 'CONFIRMED', state=state, entryAllowed=state == 'CONFIRMED', spikeHigh=round(A.h[t - 1], 2))


# ---------------------------------------------------------------- inside-week Friday (doc s8.3 row 6)
def _iso_week(H, j):
    y, w, _ = _dt.date.fromisoformat(H.dates[j]).isocalendar()
    return (y, w)


def inside_week_friday_at(H, t):
    """A Friday close that closes an inside week (this week's high below and low above the prior week's) on volume below 0.7 x the prior 5-session mean.
    Not a Friday -> fired False with notFriday True."""
    if not H.ok(t) or not H.present(t):
        return None
    if _dt.date.fromisoformat(H.dates[t]).weekday() != 4:
        return _pe(False, notFriday=True)
    wk = _iso_week(H, t)
    this = [j for j in range(t, max(-1, t - 8), -1) if _ok_bar(H, j) and _iso_week(H, j) == wk]
    if not this:
        return None
    first = min(this)
    back = [j for j in range(first - 1, max(-1, first - 12), -1) if _ok_bar(H, j)]
    if not back:
        return None
    pwk = _iso_week(H, back[0])
    prev = [j for j in back if _iso_week(H, j) == pwk]
    A = H.adj()
    inside = max(A.h[j] for j in this) < max(A.h[j] for j in prev) and min(A.l[j] for j in this) > min(A.l[j] for j in prev)
    fv = adj_volume(H, t)
    base = _sma_vol_prior(H, t, 5)
    if fv is None or base is None or base <= 0:
        return None
    ratio = fv / base
    return _pe(inside and ratio < 0.7, notFriday=False, insideWeek=inside, fridayVolRatio=round(ratio, 3))


# ================================================================= PE_FOOTPRINT r2 (2026-11-01 coordinator follow-ups)
PE_BREAK_LO, PE_BREAK_HI = 0.55, 1.80     # the adr.py band: a raw close ratio outside it is a scale break (split / bonus / consolidation)
PE_REL_MIN = 1.5                          # pe_volstep50_rel: the stock's step-up over the universe median step-up that session
PE_CH_TIGHT_N, PE_CH_TIGHT_ATR = 5, 0.65  # Chhirag CK-085: at least 5 sessions of tightness; tight = mean true range <= 0.65 x ATR50 (PROVISIONAL)
PE_CH_DRY = 0.75                          # CK-055 Q1 (unusual vs own normal): tight-session mean volume <= 0.75 x the prior 50-session median (PROVISIONAL)
PE_CH_CLOSE = 0.50                        # CK-055 Q3 (where it closed): tight-session mean DCR >= 0.5 (PROVISIONAL)
PE_CH_SUPPLY_N, PE_CH_SUPPLY_VOL, PE_CH_SUPPLY_DCR = 10, 2.0, 0.33     # CK-055 Q4 / CK-087: a bar >= 2x the median volume closing in the bottom third = supply (PROVISIONAL)


def scale_breaks(close):
    """{store index k: s_k} for every scale break in a raw close series (NaN = no print). s_k = close[k-1] / close[k] is the share multiplier that
    applies to volume BEFORE k. Only the adr.py band decides a break; the ratio is used as printed (no snapping to a clean split ratio)."""
    import numpy as np
    c = np.asarray(close, dtype='float64')
    out = {}
    if c.size < 2:
        return out
    with np.errstate(divide='ignore', invalid='ignore'):
        r = c[1:] / c[:-1]
    for i in np.nonzero(np.isfinite(r) & ((r < PE_BREAK_LO) | (r > PE_BREAK_HI)))[0]:
        k = int(i) + 1
        out[k] = float(c[k - 1] / c[k])
    return out


def adjusted_prefix_max(raw, breaks, t):
    """Max over sessions d < t of raw[d] x (the product of s_k for breaks with d < k <= t): the raw volume history restated in session t's share
    count (a bonus or split after d multiplies the old volume). Missing raw values are skipped. None when no valid d."""
    import numpy as np
    best, P = None, 1.0
    for d in range(t - 1, -1, -1):
        if (d + 1) in breaks:
            P *= breaks[d + 1]
        v = raw[d]
        if v is None or not np.isfinite(v):
            continue
        x = float(v) * P
        if best is None or x > best:
            best = x
    return best


def volstep_pct(ratios, min_ratio=PE_STEP_MIN, min_pct=90.0):
    """pe_volstep50_pct for one session. ratios = {sym: raw step-up ratio}. pct = 100 x (stocks with a strictly lower ratio) / (valid ratios): the
    cross-sectional percentile. fired = raw ratio >= min_ratio AND pct >= min_pct (the top 10 % of the liquid universe). Ties do not promote a stock:
    a market-wide step-up gives every stock pct 0. Returns ({sym: pct}, fired set)."""
    import bisect
    vals = sorted(v for v in ratios.values() if v is not None and v > 0)
    n = len(vals)
    if n == 0:
        return {}, set()
    pct = {s: 100.0 * bisect.bisect_left(vals, v) / n for s, v in ratios.items() if v is not None and v > 0}
    fired = {s for s, p in pct.items() if p >= min_pct and ratios[s] >= min_ratio}
    return pct, fired


def doc_z20(H, t, kind):
    """The doc's 20-session z: kind 'dq' = DELIV_QTY, kind 'tkt' = TTL_TRD_QNTY / NO_OF_TRADES (Ticket_Size). Today against the 20 prior sessions
    (today excluded, all 20 needed). None when the history is short or the input is missing."""
    key = ('pe_z20', kind)
    if key not in H._cache:
        if kind == 'dq':
            vals = list(H.dq) if H.dq is not None else [None] * H.n
        else:
            vals = [(H.v[j] / H.trades[j]) if (H.trades is not None and _pos(H.v[j]) and _pos(H.trades[j])) else None for j in range(H.n)]
        H._cache[key] = vals
    # special-session sessions carry no volume normal (see masked_zscore); the mask is cached on the H object once
    mkey = ('pe_special_mask',)
    if mkey not in H._cache:
        H._cache[mkey] = [is_special_bar(d) for d in (getattr(H, 'dates', None) or [])]
    smask = H._cache[mkey]
    if not smask or len(smask) != len(H._cache[key]):
        return zscore(H._cache[key], t, 20, 20)
    return masked_zscore(H._cache[key], smask, t, 20, 20)


def _tr(H, j):
    """True range of session j on the adjusted chain. None when the bar or the prior close is missing."""
    if not (_ok_bar(H, j) and H.ok(j - 1)):
        return None
    A = H.adj()
    h, l, pc = A.h[j], A.l[j], A.c[j - 1]
    return max(h - l, abs(h - pc), abs(l - pc))


def _normal_back(sp, t, n):
    """Indices of the n most recent NON-special sessions strictly before t, oldest first; None when fewer than n exist."""
    out = []
    j = t - 1
    while j >= 0 and len(out) < n:
        if not sp[j]:
            out.append(j)
        j -= 1
    return out[::-1] if len(out) == n else None


def vdu_chhirag_at(H, t):
    """Chhirag VDU, as the manual defines it (CK-055 volume is context, not a red/green vote; CK-083 / CK-085 tightness plus dry-up;
    CK-087 suspect = heavy volume with a poor close). Colour is NOT an input. fired = the last 5 sessions are tight (mean TR <= 0.65 x ATR50),
    their mean volume is at most 0.75 x the prior 50-session median, their mean DCR is at least 0.5, and no bar in the last 10 sessions has volume
    at least 2 x that median while closing in the bottom third of its range. All cut-offs PROVISIONAL, untested."""
    import statistics
    if not H.ok(t) or t < 50:
        return None
    sp = H._special() if hasattr(H, '_special') else [False] * H.n  # special-session bars carry no volume normal
    if sp[t]:
        return None  # special today: volume not comparable
    prior_idx = _normal_back(sp, t, 50)
    if prior_idx is None:
        return None
    prior = [adj_volume(H, j) for j in prior_idx]
    if any(x is None for x in prior):
        return None
    med = statistics.median(prior)
    atr50 = _atr(H, t, 50)
    tight_js = range(t - PE_CH_TIGHT_N + 1, t + 1)
    trs = [_tr(H, j) for j in tight_js]
    vols = [adj_volume(H, j) for j in tight_js if not sp[j]]
    dcrs = [H.dcr(j) for j in tight_js]
    if atr50 is None or med <= 0 or any(x is None for x in trs + vols + dcrs):
        return None
    tight_ratio = (sum(trs) / len(trs)) / atr50
    if not vols:
        return None
    dry = (sum(vols) / len(vols)) / med
    close5 = sum(dcrs) / len(dcrs)
    supply = 0
    for j in range(max(0, t - PE_CH_SUPPLY_N + 1), t + 1):
        v, d = adj_volume(H, j), H.dcr(j)
        if not sp[j] and v is not None and d is not None and v >= PE_CH_SUPPLY_VOL * med and d <= PE_CH_SUPPLY_DCR:
            supply += 1
    fired = tight_ratio <= PE_CH_TIGHT_ATR and dry <= PE_CH_DRY and close5 >= PE_CH_CLOSE and supply == 0
    return _pe(fired, tightAtr=_r4(tight_ratio), dryVsMedian50=_r4(dry), closeDcr5=_r4(close5), supplyBars10=supply, colourUsed=False)


# ---------------------------------------------------------------- PRESENCE_DVWAP120 (2026-11-08; UNTESTED, every constant PROVISIONAL)
# Context chip only: the 120-session delivery-weighted cost of the shares delivered, and where the close sits against it. Never a trigger,
# never a gate; the score is a rank input for the funnel shadow. Constants are registered in design/data/feature_registry.json (ids dvwap120_*).
# Fail closed: a field that cannot be computed is None and is named in `not_covered`; nothing is defaulted.
# Assumption (tell the owner if wrong): ATR10/ATR50 here reads the RAW bars (unadjusted for splits); a split inside the 50 bars inflates it.
DVWAP_WINDOW = 120                 # PROVISIONAL - untested: sessions in the delivery-weighted cost
DVWAP_MIN_OBS = 20                 # PROVISIONAL - untested: fewest sessions with delivery and a price before dvwap120 is given
DVWAP_Z_LOOKBACK = 20              # PROVISIONAL - untested: z window for delivery / ticket (log) z-scores, reusing zscore()
DVWAP_Z_MIN_PRIOR = 10             # PROVISIONAL - untested: fewest prior observations for a z
DVWAP_W_DELIV, DVWAP_W_TICKET, DVWAP_W_CLOSE = 0.45, 0.35, 0.20   # PROVISIONAL - untested: absorption kernel weights (author's guess)
DVWAP_DELIV_RAMP = (0.0, 2.0)      # PROVISIONAL - untested: delivery z ramp up (0 -> 0, 2 -> 1)
DVWAP_TICKET_RAMP = (0.0, 2.0)     # PROVISIONAL - untested: ticket z ramp DOWN (few big tickets absorb)
DVWAP_CLOSE_RAMP_PCT = (-5.0, 5.0) # PROVISIONAL - untested: close vs dvwap120 % ramp up
DVWAP_EXTENDED_PCT = 15.0          # PROVISIONAL - untested: above this % over dvwap120 = EXTENDED
DVWAP_NEAR_PCT = 3.0               # PROVISIONAL - untested: within this % of dvwap120 = AT the cost
DVWAP_ACCUM_RATIO = 1.10           # PROVISIONAL - untested: deliv_accum_ratio_10_50 at or above = accumulating
DVWAP_CONSTRUCTIVE_RATIO = 1.00    # PROVISIONAL - untested: above cost and at or above this ratio = CONSTRUCTIVE
DVWAP_ABSORB_MIN = 0.50            # PROVISIONAL - untested: graded_absorption_score at or above = absorbing
DVWAP_CHIP_STATES = ("STEALTH_ACCUM_AT_DVWAP", "BELOW_COST_ABSORBING", "CONSTRUCTIVE_ABOVE_DVWAP", "EXTENDED_ABOVE_DVWAP", "BELOW_INST_COST_WEAK")


def _ramp_up(x: float, lo: float, hi: float) -> float:
    return max(0.0, min(1.0, (x - lo) / (hi - lo)))


def _ramp_down(x: float, lo: float, hi: float) -> float:
    return max(0.0, min(1.0, (hi - x) / (hi - lo)))


def _bar_vwap(b) -> Optional[float]:
    """AVG_PRICE (exact day VWAP) when positive, else the typical price (H+L+C)/3 (the study's fallback)."""
    if b is None:
        return None
    if _pos(b.avg):
        return float(b.avg)
    if b.h is None or b.l is None or b.c is None:
        return None
    return (b.h + b.l + b.c) / 3.0


def _raw_atr(bars: Sequence, i: int, n: int) -> Optional[float]:
    if i - n + 1 < 1:
        return None
    trs = []
    for j in range(i - n + 1, i + 1):
        bj, bp = bars[j], bars[j - 1]
        if bj is None or bp is None or bj.h is None or bj.l is None or bp.c is None:
            return None
        trs.append(max(bj.h - bj.l, abs(bj.h - bp.c), abs(bj.l - bp.c)))
    return sum(trs) / n


def dvwap120_at(bars: Sequence, i: int) -> dict:
    """PRESENCE_DVWAP120 at session i of a bar list (Bar objects or None). Returns the chip fields; see the block comment above."""
    out = dict(dvwap120=None, close_vs_dvwap120_pct=None, deliv_accum_ratio_10_50=None, atr10_atr50_ratio=None,
               deliv_z_20d=None, ticket_z_20d=None, graded_absorption_score=None, dvwap_chip_state=None, not_covered=[])
    b = bars[i] if 0 <= i < len(bars) else None
    if b is None or b.c is None:
        out["not_covered"].append("no_bar_today")
        return out
    num = den = 0.0
    obs = 0
    for j in range(max(0, i - DVWAP_WINDOW + 1), i + 1):
        bj = bars[j]
        if bj is None or bj.dq is None or bj.dq < 0 or is_special_bar(bj.d):   # special session: volume excluded
            continue
        v = _bar_vwap(bj)
        if v is None or v <= 0:
            continue
        num += bj.dq * v; den += bj.dq; obs += 1
    dv = num / den if (obs >= DVWAP_MIN_OBS and den > 0) else None
    if dv is None:
        out["not_covered"].append("dvwap120_observations")
    else:
        out["dvwap120"] = round(dv, 4)
        out["close_vs_dvwap120_pct"] = round((b.c / dv - 1.0) * 100.0, 3)
    cv = out["close_vs_dvwap120_pct"]

    def mean_dq(k: int) -> Optional[float]:
        xs = [bars[j].dq for j in range(max(0, i - k + 1), i + 1)
              if bars[j] is not None and bars[j].dq is not None and bars[j].dq >= 0 and not is_special_bar(bars[j].d)]
        return sum(xs) / len(xs) if len(xs) >= max(5, k // 2) else None
    m10, m50 = mean_dq(10), mean_dq(50)
    ratio = round(m10 / m50, 4) if (m10 is not None and m50) else None
    out["deliv_accum_ratio_10_50"] = ratio
    if ratio is None:
        out["not_covered"].append("deliv_accum_ratio")
    a10, a50 = _raw_atr(bars, i, 10), _raw_atr(bars, i, 50)
    out["atr10_atr50_ratio"] = round(a10 / a50, 4) if (a10 is not None and a50) else None
    # z-scores on log delivery / log trades, reusing the study's zscore() (today excluded, prior window only)
    lnq = [_ln(bb.dq) if (bb is not None and _pos(bb.dq)) else None for bb in bars]
    lnt = [_ln(bb.trades) if (bb is not None and _pos(bb.trades)) else None for bb in bars]
    special = [is_special_bar(bb.d) if bb is not None else False for bb in bars]
    dz = masked_zscore(lnq, special, i, lookback=DVWAP_Z_LOOKBACK, min_prior=DVWAP_Z_MIN_PRIOR)
    tz = masked_zscore(lnt, special, i, lookback=DVWAP_Z_LOOKBACK, min_prior=DVWAP_Z_MIN_PRIOR)
    out["deliv_z_20d"] = round(dz, 4) if dz is not None else None
    out["ticket_z_20d"] = round(tz, 4) if tz is not None else None
    score = None
    if dz is not None and tz is not None and cv is not None:
        score = (DVWAP_W_DELIV * _ramp_up(dz, *DVWAP_DELIV_RAMP) + DVWAP_W_TICKET * _ramp_down(tz, *DVWAP_TICKET_RAMP)
                 + DVWAP_W_CLOSE * _ramp_up(cv, *DVWAP_CLOSE_RAMP_PCT))
        out["graded_absorption_score"] = round(score, 4)
    else:
        out["not_covered"].append("absorption_inputs")
    state = None
    if cv is not None and ratio is not None:
        if cv > DVWAP_EXTENDED_PCT:
            state = "EXTENDED_ABOVE_DVWAP"
        elif cv >= 0 and ratio >= DVWAP_CONSTRUCTIVE_RATIO:
            state = "CONSTRUCTIVE_ABOVE_DVWAP"
        elif abs(cv) <= DVWAP_NEAR_PCT and ratio >= DVWAP_ACCUM_RATIO:
            state = "STEALTH_ACCUM_AT_DVWAP"
        elif cv < -DVWAP_NEAR_PCT and score is not None and score >= DVWAP_ABSORB_MIN:
            state = "BELOW_COST_ABSORBING"
        elif cv < -DVWAP_NEAR_PCT:
            state = "BELOW_INST_COST_WEAK"
    out["dvwap_chip_state"] = state
    return out
