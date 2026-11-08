"""RS quality, instead of RS level (W4c; EDGE_ENGINE_DESIGN section 3.2). Is a stock's relative strength earned, steady and fresh, or borrowed and spent?

  web/public/data/rs_quality.json   per liquid stock: RS63 / RS21 / RS5 percentiles, RS_fp, RS_cons, stretch percentile, beta plus / minus, RS state

Everything is imported: the loader, the liquid universe, the market-median daily return, ADR, the daily footprint class and the corporate-action
chain come from cluster_radar.StockData / footprint.py / adr.py through w4c_common; the percentile rank is snipes.rank_pct (the LP ranking).

DEFINITIONS (all PROVISIONAL; nothing here is an edge claim, tests T01-T10 decide what stays):
  RS63 / RS21 / RS5   percentile (0..100, ordinal, snipes.rank_pct) of the compounded n-session return (StockData.retn, corporate-action safe)
                      inside the liquid universe (20d median turnover >= Rs 1 Cr). `rs63L10` ranks RS63 inside the >= Rs 10 Cr names only, the
                      universe the LP snipes rank in, so it is comparable with the `rs63` on a snipe card.
  excess              stock daily return minus the market-median daily return of the liquid universe (cluster_radar.Radar.fill_mkt), percent points
  RS_fp               sum of the excess on ACCUMULATION / HEAVY_DELIVERY_UP / ABSORPTION days / sum of the excess on all days, over 63 sessions. Only sessions with a
                      stock return, a market return and a class count (coverage >= 80%). None when the 63-day excess is under 1 ADR (the ratio is
                      meaningless near zero) or when negative-excess stocks make it undefined: it is reported as a ratio, never clipped.
  RS_cons             share of the last 13 five-session blocks whose compounded stock return beat the compounded market return (k / n shown)
  stretch percentile  (adjusted close - EMA21) / adjusted close / ADR20, today's value ranked inside the stock's own last 250 sessions (>= 200 valid)
  beta plus / minus   upside / downside capture over 120 sessions: mean stock return / mean market return on market-up days, and on market-down days
  RS state            FRESH_EARNED | SPENT | BORROWED | LAGGARD, first match in this order (None when no rule fits or an input is missing; fail closed):
                        SPENT          stretch percentile >= 80 and a DISTRIBUTION day in the last 5 sessions
                        BORROWED       RS63 pct >= 70, beta plus >= 1.3 and RS_fp < 0.3
                        FRESH_EARNED   RS63 pct >= 70, stretch percentile < 80, RS_fp >= 0.5 and a pullback (close >= 1 ADR under its 10-session high)
                        LAGGARD        RS63 pct < 40
  Not built here: RS_id (intraday vs overnight share, T08) and the AVWAP60 overhang.

Run (from SatMaps):  <python> web/tools/rs_quality.py [--upto YYYY-MM-DD] [--no-write]
"""
from __future__ import annotations

import argparse
import os
import sys
import time

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
if HERE not in sys.path: sys.path.insert(0, HERE)
import w4c_common as W  # noqa: E402
from w4c_common import r  # noqa: E402
from snipes import rank_pct  # noqa: E402  one percentile implementation

OUT = os.path.join(W.DATA_DIR, 'rs_quality.json')

# ---------------------------------------------------------------- PROVISIONAL constants - untested
RS_WINDOWS = (63, 21, 5)
RS_HIGH_PCT = 70.0           # PROVISIONAL - untested: "RS63 high" (the LP rule uses the same 70)
RS_LOW_PCT = 40.0            # PROVISIONAL - untested: LAGGARD below this
LIQ10_LACS = 1000.0          # Rs 10 Cr: the universe snipes.py ranks in
RSFP_WINDOW = 63
RSFP_MIN_COVERAGE = 0.8      # PROVISIONAL - untested: share of the 63 sessions that must carry return, market return and class
RSFP_MIN_TOTAL_ADR = 1.0     # PROVISIONAL - untested: 63d excess (pct points) must be at least this many ADR for the ratio to mean anything
RSFP_HIGH, RSFP_LOW = 0.5, 0.3   # PROVISIONAL - untested
EARNED_CLASSES = ('ACCUMULATION', 'HEAVY_DELIVERY_UP', 'ABSORPTION')   # HEAVY_DELIVERY_UP sits before ABSORPTION in footprint._classify, so it must stay earned or ABSORPTION days with dvz>=2 would silently drop out
CONS_BLOCKS, CONS_BLOCK_LEN, CONS_MIN_BLOCKS = 13, 5, 11     # 13 "weeks" = 13 blocks of 5 sessions (holiday-proof)
STRETCH_LOOKBACK, STRETCH_MIN_OBS = 250, 200
STRETCH_HIGH_PCT = 80.0      # PROVISIONAL - untested: top 20% of own history = stretched (matches the registry note)
CAPTURE_WINDOW, CAPTURE_MIN_DAYS = 120, 20      # PROVISIONAL - untested
BETA_UP_HIGH = 1.3           # PROVISIONAL - untested: BORROWED needs this much upside capture
PULLBACK_LOOK, PULLBACK_DD_ADR = 10, 1.0        # PROVISIONAL - untested
SPENT_DIST_DAYS = 5
STATES = ('FRESH_EARNED', 'SPENT', 'BORROWED', 'LAGGARD')


# ---------------------------------------------------------------- metrics (pure; lists are session-aligned, None = no value)
def rs_fp(rets, mkt, classes, i, adr_pct, n=RSFP_WINDOW):
    """Footprint-earned share of the 63-session excess. Returns dict(rsFp, earned, total, coverage, earnedDays, days). rsFp is None when the
    coverage is under RSFP_MIN_COVERAGE or the total excess is under RSFP_MIN_TOTAL_ADR x ADR (percent points, ADR in percent)."""
    total = earned = 0.0
    used = e_days = 0
    for j in range(i - n + 1, i + 1):
        if j < 0: continue
        x, m, c = rets[j], mkt[j], classes[j]
        if x is None or m is None or c is None: continue
        ex = x - m
        total += ex; used += 1
        if c in EARNED_CLASSES: earned += ex; e_days += 1
    cov = used / n
    ok = cov >= RSFP_MIN_COVERAGE and adr_pct is not None and adr_pct > 0 and total >= RSFP_MIN_TOTAL_ADR * adr_pct
    return dict(rsFp=(earned / total) if ok else None, earned=earned, total=total, coverage=cov, earnedDays=e_days, days=used)


def rs_cons(rets, mkt, i, blocks=CONS_BLOCKS, length=CONS_BLOCK_LEN, min_blocks=CONS_MIN_BLOCKS):
    """(k, n): of the last `blocks` blocks of `length` sessions, n have complete data and k of them beat the market (compounded). None if n < min_blocks."""
    k = n = 0
    for b in range(blocks):
        hi = i - b * length; lo = hi - length + 1
        if lo < 0: break
        xs, ms = rets[lo:hi + 1], mkt[lo:hi + 1]
        if None in xs or None in ms: continue
        sc = mc = 1.0
        for x, m in zip(xs, ms): sc *= 1 + x / 100.0; mc *= 1 + m / 100.0
        n += 1; k += sc > mc
    return (k, n) if n >= min_blocks else None


def capture(rets, mkt, i, window=CAPTURE_WINDOW, min_days=CAPTURE_MIN_DAYS):
    """(beta_up, beta_down): mean stock return / mean market return over the market-up days, and over the market-down days. None if either side has < min_days."""
    up, dn = [], []
    for j in range(max(0, i - window + 1), i + 1):
        x, m = rets[j], mkt[j]
        if x is None or m is None: continue
        if m > 0: up.append((x, m))
        elif m < 0: dn.append((x, m))
    if len(up) < min_days or len(dn) < min_days: return None, None
    bu = (sum(a for a, _ in up) / len(up)) / (sum(b for _, b in up) / len(up))
    bd = (sum(a for a, _ in dn) / len(dn)) / (sum(b for _, b in dn) / len(dn))
    return bu, bd


def stretch_percentile(sd, i, lookback=STRETCH_LOOKBACK, min_obs=STRETCH_MIN_OBS):
    """(percentile 0..100, today's stretch in ADR, n): (A - EMA21) / A / ADR20 for every valid session of the last `lookback`, today's rank inside them
    (share of values <= today). A = the corporate-action chain (StockData.chain). (None, None, n) with fewer than `min_obs` values or no value today."""
    A, E = sd.chain()
    vals = []
    for j in range(max(0, i - lookback + 1), i + 1):
        if sd.bars[j] is None or not A[j] or not E[j]: continue
        a = sd.adr(j)
        if not a: continue
        vals.append((j, (A[j] - E[j]) / A[j] * 100.0 / a))
    if len(vals) < min_obs or vals[-1][0] != i: return None, None, len(vals)
    today = vals[-1][1]
    return 100.0 * sum(1 for _, v in vals if v <= today) / len(vals), today, len(vals)


def pullback_adr(sd, i, look=PULLBACK_LOOK):
    """Close's distance under its `look`-session high in ADR (adjusted closes), >= 0; None when ADR or a close is missing."""
    A, _ = sd.chain(); a = sd.adr(i)
    w = [A[j] for j in range(max(0, i - look + 1), i + 1) if sd.bars[j] is not None and A[j]]
    if not a or not w or not A[i]: return None
    return (max(w) - A[i]) / A[i] * 100.0 / a


def classify(rs63, fp_v, stretch_pct, beta_up, dist5, pullback):
    """(state, why). First match of SPENT, BORROWED, FRESH_EARNED, LAGGARD. A rule whose inputs are missing cannot match; if RS63 is
    high and a needed input is missing the answer is (None, 'missing: ...') rather than a guess."""
    if rs63 is None: return None, 'missing: rs63'
    if stretch_pct is not None and stretch_pct >= STRETCH_HIGH_PCT and dist5:
        return 'SPENT', f'stretched (top {100 - stretch_pct:.0f}% of its own 250 days) with distribution in the last {SPENT_DIST_DAYS} sessions'
    hi = rs63 >= RS_HIGH_PCT
    if hi and beta_up is not None and beta_up >= BETA_UP_HIGH and fp_v is not None and fp_v < RSFP_LOW:
        return 'BORROWED', f'RS63 {rs63:.0f} pct but upside capture {beta_up:.2f} and only {fp_v * 100:.0f}% of the excess earned on buying days'
    if hi and stretch_pct is not None and stretch_pct < STRETCH_HIGH_PCT and fp_v is not None and fp_v >= RSFP_HIGH and pullback is not None and pullback >= PULLBACK_DD_ADR:
        return 'FRESH_EARNED', f'RS63 {rs63:.0f} pct, {fp_v * 100:.0f}% of the excess earned on buying days, not stretched, {pullback:.1f} ADR under its 10-day high'
    if rs63 < RS_LOW_PCT:
        return 'LAGGARD', f'RS63 {rs63:.0f} pct (below {RS_LOW_PCT:.0f})'
    miss = [n for n, v in (('stretch', stretch_pct), ('rs_fp', fp_v), ('capture', beta_up), ('pullback', pullback)) if v is None]
    if hi and miss: return None, 'missing: ' + ', '.join(miss)
    return None, 'no rule fits'


# ---------------------------------------------------------------- run
def build(ctx) -> dict:
    S, i, N = ctx.S, ctx.i, ctx.N
    syms = ctx.liquid
    rs = {n: np.array([S[s].retn(i, n) if S[s].retn(i, n) is not None else np.nan for s in syms], dtype=float) for n in RS_WINDOWS}
    allm = np.ones(len(syms), dtype=bool)
    pct = {n: rank_pct(rs[n], allm) for n in RS_WINDOWS}
    liq10 = np.array([(S[s].liq(i)[2] or 0.0) >= LIQ10_LACS for s in syms], dtype=bool)
    p63_l10 = rank_pct(rs[63], liq10)
    mkt = ctx.mkt
    mk63 = 1.0
    for j in range(i - 62, i + 1): mk63 = mk63 * (1 + mkt[j] / 100.0) if (mk63 is not None and mkt[j] is not None) else None
    stocks, counts, miss = {}, {s: 0 for s in STATES}, {}
    for k, s in enumerate(syms):
        sd = S[s]
        classes = [sd.fp(j)['class'] if (j >= i - RSFP_WINDOW + 1 and sd.bars[j] is not None) else None for j in range(N)]
        adr = sd.adr(i)
        fp_ = rs_fp(sd.ret, mkt, classes, i, adr)
        cons = rs_cons(sd.ret, mkt, i)
        bu, bd = capture(sd.ret, mkt, i)
        sp, sadr, sn = stretch_percentile(sd, i)
        pb = pullback_adr(sd, i)
        recent = [classes[j] for j in range(i - SPENT_DIST_DAYS + 1, i + 1)]
        dist5 = None if all(c is None for c in recent) else any(c == 'DISTRIBUTION' for c in recent)
        p63 = float(pct[63][k]) if np.isfinite(pct[63][k]) else None
        state, why = classify(p63, fp_['rsFp'], sp, bu, dist5, pb)
        ret63 = rs[63][k] if np.isfinite(rs[63][k]) else None
        exc63 = (ret63 - (mk63 - 1) * 100.0) if (ret63 is not None and mk63 is not None) else None
        row = dict(rs63=r(p63, 1), rs21=r(float(pct[21][k]) if np.isfinite(pct[21][k]) else None, 1), rs5=r(float(pct[5][k]) if np.isfinite(pct[5][k]) else None, 1),
                   rs63L10=r(float(p63_l10[k]) if np.isfinite(p63_l10[k]) else None, 1), ret63=r(ret63, 1), exc63=r(exc63, 1),
                   rsFp=r(fp_['rsFp']), rsFpExcess=r(fp_['total'], 1), rsFpEarned=r(fp_['earned'], 1), rsFpCov=r(fp_['coverage']), rsFpDays=fp_['earnedDays'],
                   rsCons=r(cons[0] / cons[1]) if cons else None, rsConsK=cons[0] if cons else None, rsConsN=cons[1] if cons else None,
                   stretchPct=r(sp, 1), stretchAdr=r(sadr), betaUp=r(bu), betaDown=r(bd), pullbackAdr=r(pb), dist5=dist5,
                   adrPct=r(adr), state=state, why=why)
        stocks[s] = row
        if state: counts[state] += 1
        for key, v in (('rs63', p63), ('rsFp', fp_['rsFp']), ('rsCons', cons), ('stretchPct', sp), ('betaUp', bu), ('state', state)):
            if v is None: miss[key] = miss.get(key, 0) + 1
    meta = dict(session=ctx.session, generated=W.now_iso(), schema=1, n=len(stocks),
                status='PROVISIONAL - untested; every cut-off is a constant in web/tools/rs_quality.py',
                universe='20d median turnover >= Rs 1 Cr, EQ/BE, not an ETF, not fund-like, bar on the as-of session',
                stateCounts=counts, unclassified=len(stocks) - sum(counts.values()), missingCounts=miss, loadedSessions=N,
                constants=dict(rsHighPct=RS_HIGH_PCT, rsLowPct=RS_LOW_PCT, rsFpHigh=RSFP_HIGH, rsFpLow=RSFP_LOW, rsFpMinCoverage=RSFP_MIN_COVERAGE,
                               rsFpMinTotalAdr=RSFP_MIN_TOTAL_ADR, stretchHighPct=STRETCH_HIGH_PCT, betaUpHigh=BETA_UP_HIGH, pullbackAdr=PULLBACK_DD_ADR,
                               captureWindow=CAPTURE_WINDOW, consBlocks=CONS_BLOCKS, spentDistDays=SPENT_DIST_DAYS),
                definition=('RS percentiles = ordinal rank of compounded 63/21/5-session returns in the liquid universe (rs63L10: among >= Rs 10 Cr names); '
                            'excess = stock daily return minus the liquid-universe median daily return; RS_fp = excess on ACCUMULATION/HEAVY_DELIVERY_UP/ABSORPTION days / total excess over 63 sessions; '
                            'RS_cons = share of the last 13 five-session blocks ahead of the market; stretch percentile vs own 250 days; beta plus/minus = up/down capture over 120 sessions.'),
                notBuilt='RS_id (intraday vs overnight share) and the AVWAP60 overhang are not built here')
    return dict(meta=meta, stocks=stocks)


def run(upto=None, write=True, out=OUT, ctx=None) -> dict:
    t0 = time.time()
    ctx = ctx or W.load_ctx(upto)
    doc = build(ctx)
    size = W.write_json(out, doc) if write else 0
    return dict(session=ctx.session, stocks=len(doc['stocks']), bytes=size, seconds=round(time.time() - t0, 1), loadSeconds=ctx.load_seconds,
                stateCounts=doc['meta']['stateCounts'], unclassified=doc['meta']['unclassified'], missing=doc['meta']['missingCounts'], doc=doc)


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description='RS quality (W4c)')
    ap.add_argument('--upto'); ap.add_argument('--no-write', action='store_true'); ap.add_argument('--out', default=OUT)
    a = ap.parse_args(argv)
    try:
        res = run(a.upto, write=not a.no_write, out=a.out)
    except RuntimeError as e:
        print(f'rs_quality: {e}', file=sys.stderr); return 1
    print(f"session {res['session']}: {res['stocks']} stocks, {res['bytes'] / 1e3:.0f} KB, {res['seconds']}s (load {res['loadSeconds']}s), states {res['stateCounts']}, "
          f"unclassified {res['unclassified']}, missing {res['missing']}")
    return 0


if __name__ == '__main__':
    sys.exit(main())
