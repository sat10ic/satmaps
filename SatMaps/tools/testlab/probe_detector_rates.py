"""Probe: fire rate of every structure.py detector, as of each of the last N sessions, on the liquid universe; plus sequential funnels for the
five detectors that fired on 0 of 1,531 stocks on 2026-10-30 (cup_handle, ma50_pullback, ma_reclaim_after_failed_bo, ema50_break_retest,
t3_coil_tickets).

Read-only: writes nothing under web/public/data and does not call structure.build(). Uses structure.detect_all for the rates. The funnel
functions below mirror each detector's own gate order stage by stage; the probe checks that a funnel's full pass equals the detector's
`fired` on every stock-day (`consistency mismatches` must be 0, otherwise the funnel is not a faithful copy and must not be trusted).

RS63 is not rebuilt per historical session, so the ma50_pullback RS leg is not checked here (Inputs(ctx, rs={})); it is listed as a stage
that passes when the value is not supplied. The nightly build does check it on the last session.

Run (from SatMaps):
  <python> tools/testlab/probe_detector_rates.py --session 2026-10-30 --n 120 [--limit K] [--json OUT]
"""
import argparse
import json
import math
import os
import statistics
import sys
import time

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, '..', '..'))
sys.path.insert(0, os.path.join(ROOT, 'web', 'tools'))

import structure as S  # noqa: E402
import features as FT  # noqa: E402
import w4c_common as W  # noqa: E402

FIVE = ('cup_handle', 'ma50_pullback', 'ma_reclaim_after_failed_bo', 'ema50_break_retest', 't3_coil_tickets')

STAGES = {
    # v2 stage lists (the funnel mirrors the v2 detector gate for gate; the non-spec U-shape / rim-80 / handle-high reads are flags, not stages)
    'cup_handle': [
        'evaluable (t >= 35, bar present)',
        'peak early enough (cup start <= t-34)',
        'cup low is not the last bar (rim exists after it)',
        'handle 5-15 sessions since the rim',
        'cup 30-150 sessions',
        'cup depth 12-35% of peak',
        'handle low in upper third of cup',
        'handle volume dry-up (VDU <= 1.00 (v2; v1 0.65), or fallback)',
    ],
    'ma50_pullback': [
        'zone evaluable (t >= 30, ADR, EMA50)',
        'zone TREND (slope >= 0.08 ADR/day and <= 1 cross in 20)',
        '0 <= close - EMA50 <= 2.0 ADR (v2; v1 0.5)',
        'drawdown from 20d high >= 3 ADR',
        'pullback VDU <= 0.90 (v2; v1 0.65)',
        'reclaim DCR >= 0.40 (v2; v1 0.60)',
        'weekly close > rising 20-week EMA',
        'RS63 >= 70 (passes when not supplied: not checked in probe)',
        'close > EMA50',
    ],
    'ma_reclaim_after_failed_bo': [
        'evaluable (t >= 24, bar present)',
        'Bar0 (k=2..3 back): close > prior 20d high',
        'Bar0: DCR >= 0.70',
        'Bar0: volume z >= 1.5',
        'Bar0: impulse >= 3 ADR within 63 sessions',
        'failure: a close back under level or EMA20 before today',
        'today: close above level AND EMA20',
        'first reclaim (no earlier close above both)',
    ],
    'ema50_break_retest': [
        'evaluable (t >= 60, ADR, EMA50 finite)',
        'EMA50 bends flat/up: (EMA50[t]-EMA50[t-3]) / (3 ADR) >= -0.05 (v2; v1 >= 0)',
        'retest DCR >= 0.50 (v2; v1 0.60)',
        'retest close > EMA50',
        'retest low within 0.8 ADR of EMA50 (v2; v1 0.4)',
        'pullback VDU <= 0.80 (v2; v1 0.65)',
        'displacement bar 2..8 back (cross up, body >= 50%, dvz >= 0.5; v1 75% / 1.0), held above EMA50',
        'first touch (exactly one visit to the zone; depleted >= 3 visits stops)',
    ],
    't3_coil_tickets': [
        'evaluable (bar present, not an auction-close row)',
        'inputs present (coil, NR7, dvz, tz, ret_adr)',
        'NR7 or inside day',
        '3-day span <= 2.0 ADR (v2; v1 1.1)',
        'ticket z >= 1.2 (v2; v1 1.5)',
        'delivery z >= 1.5',
        '|return| < 0.5 ADR',
    ],
}


def _G(f, cond):
    """Sequential gate: counts a pass in f[0] and returns True; a failed gate leaves the count where it is."""
    if cond:
        f[0] += 1
        return True
    return False


def cup_progress(H, t, ver='v2'):
    P = S.CUP_PARAMS[ver]
    f = [0]
    A = H.adj()
    if not _G(f, t >= P['len'][0] + P['handle'][0] and H.ok(t)): return 0
    wlo = max(0, t - (P['len'][1] + P['handle'][1]) + 1)
    cand = [(A.h[j], -j) for j in range(wlo, t + 1) if math.isfinite(A.h[j])]
    if not cand: return 0
    peak = max(cand)[0]
    p = -max(cand)[1]
    if not _G(f, p <= t - P['len'][0] - P['handle'][0] + 1): return f[0]
    mid = [(A.l[j], j) for j in range(p + 1, t + 1) if math.isfinite(A.l[j])]
    if not mid: return f[0]
    cup_low, m = min(mid)
    if not _G(f, m < t): return f[0]
    rims = [(A.h[j], -j) for j in range(m + 1, t + 1) if math.isfinite(A.h[j])]
    if not rims: return f[0]
    rim, nr = max(rims)
    r = -nr
    hl = t - r
    cup_len = r - p + 1
    depth = (peak - cup_low) / peak
    if not _G(f, P['handle'][0] <= hl <= P['handle'][1]): return f[0]
    if not _G(f, P['len'][0] <= cup_len <= P['len'][1]): return f[0]
    if not _G(f, P['depth'][0] <= depth <= P['depth'][1]): return f[0]
    rng = peak - cup_low
    hl_vals = [A.l[j] for j in range(r + 1, t + 1) if math.isfinite(A.l[j])]
    if not hl_vals: return f[0]
    handle_low = min(hl_vals)
    if not _G(f, handle_low >= cup_low + P['handle_upper'] * rng): return f[0]
    vr, vok, _, _ = FT.pullback_vdu(H, t, ok=P['vdu'])
    if vok is None:
        hv = [H.v[j] for j in range(r + 1, t + 1) if H.v[j]]
        base = [H.v[j] for j in range(t - 49, t + 1) if j >= 0 and H.v[j]]
        vok = bool(hv and len(base) >= FT.VDU_MIN_VOL_OBS and (sum(hv) / len(hv)) <= P['vdu'] * statistics.median(base))
    _G(f, bool(vok))
    return f[0]


def ma50_progress(H, t, strict_rs=False, ver='v2'):
    P = S.MA50_PARAMS[ver]
    f = [0]
    A = H.adj()
    z = S.ema50_zone(H, t)
    if not _G(f, z is not None): return 0
    e = H.ema(50)
    adr = H.adr_rs(t)
    dist = (A.c[t] - e[t]) / adr
    hi20 = max(A.h[j] for j in range(t - 19, t + 1) if math.isfinite(A.h[j]))
    dd = (hi20 - A.c[t]) / adr
    dcr = S._dcr(A, t)
    _, vok, _, _ = FT.pullback_vdu(H, t, ok=P['vdu'])
    wb, _ = S._weekly(H, t)
    w_ok = None
    if len(wb) >= 22:
        k, we, seq = 2.0 / 21.0, None, []
        for b in wb:
            we = b['close'] if we is None else we + k * (b['close'] - we)
            seq.append(we)
        w_ok = bool(wb[-1]['close'] > seq[-1] and seq[-1] > seq[-2])
    rs = H.ext.get('rs63')
    if not _G(f, z['state'] == 'TREND'): return f[0]
    if not _G(f, 0 <= dist <= P['near_adr']): return f[0]
    if not _G(f, dd >= P['dd_adr']): return f[0]
    if not _G(f, bool(vok)): return f[0]
    if not _G(f, dcr is not None and dcr >= P['dcr']): return f[0]
    if not _G(f, bool(w_ok)): return f[0]
    if not _G(f, (rs is not None and rs >= P['rs63']) if strict_rs else (rs is None or rs >= P['rs63'])): return f[0]
    _G(f, A.c[t] > e[t])
    return f[0]


def _reclaim_k(H, A, e, t, k):
    """Gates passed (0..7) for one confirmation offset k: 1 breakout, 2 DCR, 3 volume z, 4 impulse, 5 failure, 6 today back above, 7 first reclaim."""
    b = t - k
    if not (b >= S.BO_LEVEL_N + 2 and H.ok(b)): return 0
    win = [A.h[j] for j in range(b - S.BO_LEVEL_N, b) if math.isfinite(A.h[j])]
    if len(win) < int(0.8 * S.BO_LEVEL_N): return 0
    level = max(win)
    if not (A.c[b] > level): return 0
    n = 1
    d = S._dcr(A, b)
    if not (d is not None and d >= S.BO_DCR): return n
    n = 2
    z = H.volz(b)
    if not (z is not None and z >= S.BO_VOLZ): return n
    n = 3
    adr = H.adr_rs(b)
    if adr is None or adr <= 0: return n
    lo = max(0, b - S.BO_IMPULSE_N)
    cand = [(A.h[j], -j) for j in range(lo, b) if math.isfinite(A.h[j])]
    if not cand: return n
    top, nk = max(cand)
    kt = -nk
    base_vals = [A.l[j] for j in range(lo, kt + 1) if math.isfinite(A.l[j])]
    if not base_vals: return n
    if (top - min(base_vals)) / adr < S.BO_IMPULSE_ADR: return n
    n = 4

    def back(j):
        return A.c[j] > level and A.c[j] > e[j]
    fails = [j for j in range(b + 1, t) if math.isfinite(A.c[j]) and not back(j)]
    if not fails: return n
    n = 5
    if not back(t): return n
    n = 6
    if any(back(j) for j in range(fails[0] + 1, t) if math.isfinite(A.c[j])): return n
    return 7


def reclaim_progress(H, t):
    f = [0]
    A = H.adj()
    if not _G(f, t >= S.BO_LEVEL_N + 4 and H.ok(t)): return 0
    e = H.ema(20)
    best = max(_reclaim_k(H, A, e, t, k) for k in range(2, S.BO_CONFIRM[1] + 1))
    return 1 + best  # the evaluable gate plus the best offset's gates (total 8 = fire)


def br_progress(H, t, ver='v2'):
    P = S.BR_PARAMS[ver]
    f = [0]
    A = H.adj()
    e = H.ema(50)
    adr = H.adr_rs(t)
    if not _G(f, t >= 60 and H.ok(t) and adr is not None and adr > 0 and math.isfinite(e[t])): return 0
    if not _G(f, (e[t] - e[t - 3]) / (3.0 * adr) >= P['bend_min']): return f[0]
    dcr = S._dcr(A, t)
    vr, _, _, _ = FT.pullback_vdu(H, t, ok=P['vdu'])
    if not _G(f, dcr is not None and dcr >= P['dcr']): return f[0]
    if not _G(f, A.c[t] > e[t]): return f[0]
    if not _G(f, A.l[t] <= e[t] + P['near_adr'] * adr): return f[0]
    if not _G(f, vr is not None and vr <= P['vdu']): return f[0]
    disp_hold_any = False
    fresh = False
    for k in range(P['window'][0], P['window'][1] + 1):
        b = t - k
        if b < 2 or not (H.ok(b) and H.ok(b - 1) and math.isfinite(A.o[b])): continue
        body = abs(A.c[b] - A.o[b])
        above = max(0.0, A.c[b] - max(A.o[b], e[b])) if A.c[b] > A.o[b] else 0.0
        z = H.dvz(b)
        if not (A.c[b - 1] <= e[b - 1] and A.c[b] > e[b] and body > 0 and above / body >= P['body_frac'] and z is not None and z >= P['dvz']): continue
        if any(A.c[j] <= e[j] for j in range(b + 1, t + 1) if math.isfinite(A.c[j])): continue
        disp_hold_any = True
        inside = [math.isfinite(A.l[j]) and A.l[j] <= e[j] + P['near_adr'] * (H.adr_rs(j) or 0.0) for j in range(b + 1, t + 1)]
        ztc = S.count_zone_touches(inside, min_gap=S.OB_TOUCH_MIN_GAP)
        if ztc >= S.OB_DEPLETED: break
        if ztc == 1:
            fresh = True
            break
    if not _G(f, disp_hold_any): return f[0]
    _G(f, fresh)
    return f[0]


def t3_progress(H, t, ver='v2'):
    P = S.T3_PARAMS[ver]
    f = [0]
    fp = S._fp_t(H, t)
    if not _G(f, fp is not None and not fp.get('auctionClose')): return 0
    coil, _, nr7, inside = FT.compression(H, t)
    dvz, tz, ra = fp.get('dvz'), fp.get('tz'), fp.get('ret_adr')
    if not _G(f, None not in (coil, nr7, dvz, tz, ra)): return f[0]
    if not _G(f, bool(nr7 or inside)): return f[0]
    if not _G(f, coil <= P['coil3']): return f[0]
    if not _G(f, tz >= P['tz']): return f[0]
    if not _G(f, dvz >= P['dvz']): return f[0]
    _G(f, abs(ra) < P['ret_adr'])
    return f[0]


def rs63_table(ctx, T):
    """{sym: [RS63 percentile or None per window session]}: ordinal rank 0..100 of retn(t, 63) inside the stocks liquid at t (rs_quality.rank_pct rule)."""
    NQ = len(T)
    table = {}
    for q, t in enumerate(T):
        uni = sorted(s for s, sd in ctx.S.items() if sd.bars[t] is not None and sd.liq(t)[0])
        vals = [(ctx.S[s].retn(t, 63), k) for k, s in enumerate(uni)]
        fin = [(v, k) for v, k in vals if v is not None and math.isfinite(v)]
        if len(fin) < 2: continue
        order = sorted(fin, key=lambda x: (x[0], x[1]))
        rk = {k: r for r, (v, k) in enumerate(order)}
        for k, s in enumerate(uni):
            if s not in table: table[s] = [None] * NQ
            if k in rk: table[s][q] = 100.0 * rk[k] / (len(fin) - 1)
    return table


def ma50_rs_pass(ctx, T, inp, rs_table, syms):
    """ma50_pullback with the RS63 leg applied as of each session. strict: a missing RS63 fails the leg (the detector itself passes it)."""
    NQ = len(T)
    n_gates = len(STAGES['ma50_pullback'])
    fired_det = [0] * NQ
    fired_strict = [0] * NQ
    uni = [0] * NQ
    reached = [0] * (n_gates + 1)
    mism = 0
    rs_missing = [0] * NQ
    rs_below = [0] * NQ
    for s in syms:
        sd = ctx.S[s]
        idx = [q for q, t in enumerate(T) if sd.bars[t] is not None and sd.liq(t)[0]]
        if not idx: continue
        H = inp.hist(s)
        rs_s = rs_table.get(s, [None] * NQ)
        for q in idx:
            t = T[q]
            uni[q] += 1
            H.ext['rs63'] = rs_s[q]
            if rs_s[q] is None: rs_missing[q] += 1
            elif rs_s[q] < S.PB_RS63: rs_below[q] += 1
            try:
                r = S.ma50_pullback_at(H, t)
                p = ma50_progress(H, t, strict_rs=True)
            except Exception:  # noqa: BLE001
                continue
            fd = bool(r and r.get('fired'))
            fs = fd and rs_s[q] is not None and rs_s[q] >= S.PB_RS63
            if fd: fired_det[q] += 1
            if fs: fired_strict[q] += 1
            if (p == n_gates) != fs: mism += 1
            reached[0] += 1
            for j in range(1, p + 1): reached[j] += 1
    return dict(uni=uni, fired_detector=fired_det, fired_strict=fired_strict, reached=reached, mismatches=mism,
                rs_missing=rs_missing, rs_below70=rs_below)


PROG = {'cup_handle': cup_progress, 'ma50_pullback': ma50_progress, 'ma_reclaim_after_failed_bo': reclaim_progress,
        'ema50_break_retest': br_progress, 't3_coil_tickets': t3_progress}


def main(argv=None):
    ap = argparse.ArgumentParser(description='Detector fire-rate probe + funnels (read-only)')
    ap.add_argument('--session', default='2026-10-30')
    ap.add_argument('--n', type=int, default=120)
    ap.add_argument('--limit', type=int, default=0, help='first K stocks with a liquid day in the window (smoke test)')
    ap.add_argument('--json', default='', help='write the aggregate to this path')
    ap.add_argument('--ma50-rs63', action='store_true', help='run only ma50_pullback with the RS63 leg applied as of each session')
    a = ap.parse_args(argv)

    t0 = time.time()
    ctx = W.load_ctx(a.session, sessions=S.LOAD_SESSIONS)
    inp = S.Inputs(ctx, rs={})
    T = list(range(ctx.i - a.n + 1, ctx.i + 1))
    NQ = len(T)
    names = list(S.DETECTOR_NAMES)
    if a.ma50_rs63:
        rs_table = rs63_table(ctx, T)
        res = ma50_rs_pass(ctx, T, inp, rs_table, sorted(ctx.S))
        print(f"ma50 RS63-correct: detector-as-coded fires={sum(res['fired_detector'])}, strict fires (RS63 missing = fail)={sum(res['fired_strict'])}, mismatches={res['mismatches']}")
        print(f"stock-days={sum(res['uni'])}; RS63 missing={sum(res['rs_missing'])}; RS63<70={sum(res['rs_below70'])}")
        print('strict funnel (passed per gate, index 0 = evaluated):', res['reached'])
        print('strict fires per session:', res['fired_strict'])
        if a.json:
            with open(a.json, 'w', encoding='utf-8') as fh: json.dump(dict(session=a.session, window=[ctx.dates[T[0]], ctx.dates[T[-1]]], **res), fh)
        return 0
    print(f'loaded {a.session}: {len(ctx.S)} stocks, window {ctx.dates[T[0]]}..{ctx.dates[T[-1]]} ({NQ} sessions), load {time.time() - t0:.0f}s', flush=True)

    fired = {k: [0] * NQ for k in names}
    evald = {k: [0] * NQ for k in names}
    uni = [0] * NQ
    miss = {'dvz': [0] * NQ, 'tz': [0] * NQ, 'adr': [0] * NQ, 'auction': [0] * NQ}
    reached = {k: [0] * (len(STAGES[k]) + 1) for k in FIVE}
    hist = {k: [0] * (len(STAGES[k]) + 1) for k in FIVE}
    mismatch = {k: 0 for k in FIVE}
    prog_err = {k: 0 for k in FIVE}
    det_errs = {}
    syms = sorted(ctx.S)
    stocks_done = 0
    for s in syms:
        if a.limit and stocks_done >= a.limit: break
        sd = ctx.S[s]
        idx = [q for q, t in enumerate(T) if sd.bars[t] is not None and sd.liq(t)[0]]
        if not idx: continue
        stocks_done += 1
        H = inp.hist(s)
        for q in idx:
            t = T[q]
            uni[q] += 1
            if H.dvz(t) is None: miss['dvz'][q] += 1
            if H.tz(t) is None: miss['tz'][q] += 1
            if H.adr_rs(t) is None: miss['adr'][q] += 1
            if H.is_auction(t): miss['auction'][q] += 1
            before = len(H._cache.get('errors', []))
            res = S.detect_all(H, t)
            for msg in H._cache.get('errors', [])[before:]:
                key = msg.split(':')[0]
                det_errs.setdefault(key, {})
                det_errs[key][msg] = det_errs[key].get(msg, 0) + 1
            for name in names:
                r = res.get(name)
                if r is None: continue
                evald[name][q] += 1
                if r.get('fired'): fired[name][q] += 1
            for name in FIVE:
                reached[name][0] += 1
                try:
                    p = PROG[name](H, t)
                except Exception:  # noqa: BLE001 - counted, never silently dropped
                    prog_err[name] += 1
                    continue
                for j in range(1, p + 1): reached[name][j] += 1
                hist[name][p] += 1
                r = res.get(name)
                fire = bool(r and r.get('fired'))
                if (p == len(STAGES[name])) != fire: mismatch[name] += 1
        if stocks_done % 200 == 0:
            print(f'  {stocks_done} stocks, {time.time() - t0:.0f}s', file=sys.stderr, flush=True)

    total_uni = sum(uni)
    rows = []
    for name in names:
        fq = fired[name]
        pct = [100.0 * fq[q] / uni[q] for q in range(NQ) if uni[q]]
        rows.append(dict(name=name, family=S.FAMILY[name], evaluated=sum(evald[name]), fired=sum(fq),
                         stockDayRatePct=round(100.0 * sum(fq) / total_uni, 4) if total_uni else None,
                         meanFiresPerSession=round(sum(fq) / NQ, 2), maxFiresPerSession=max(fq), sessionsWithZero=sum(1 for x in fq if x == 0),
                         meanPctOfUniverse=round(sum(pct) / len(pct), 4) if pct else None))

    print(f'\nliquid stock-days in window: {total_uni}; mean liquid universe per session {total_uni / NQ:.0f}')
    print('input availability (stock-days missing, all sessions): ' + ', '.join(f"{k}={sum(v)}" for k, v in miss.items()))
    print(f"\n{'detector':30s} {'fam':8s} {'eval':>8s} {'fired':>6s} {'rate%':>8s} {'mean/s':>7s} {'max/s':>6s} {'zeroS':>6s}")
    for r in rows:
        print(f"{r['name']:30s} {r['family']:8s} {r['evaluated']:8d} {r['fired']:6d} {str(r['stockDayRatePct']):>8s} "
              f"{r['meanFiresPerSession']:7.2f} {r['maxFiresPerSession']:6d} {r['sessionsWithZero']:6d}")

    funnels = {}
    print('\nFUNNELS (stock-days passing each gate in sequence; cumulative)')
    for name in FIVE:
        print(f'\n{name}: stock-days evaluated in window = {reached[name][0]}; consistency mismatches = {mismatch[name]}; funnel errors = {prog_err[name]}')
        steps = []
        prev = reached[name][0]
        for j, label in enumerate(STAGES[name], start=1):
            drop = prev - reached[name][j]
            steps.append(dict(stage=label, passed=reached[name][j], dropAtStage=drop))
            print(f'  {j:2d}. {label:70s} passed={reached[name][j]:8d}  dropped here={drop:8d}')
            prev = reached[name][j]
        funnels[name] = dict(stock_days=reached[name][0], mismatches=mismatch[name], errors=prog_err[name], gates=steps)

    print('\ndetector exceptions (caught by detect_all, reported as None):')
    for k, v in det_errs.items():
        print(f'  {k}: ' + '; '.join(f'{m} x{c}' for m, c in list(v.items())[:2]))
    if not det_errs: print('  none')
    print(f'\ndone in {time.time() - t0:.0f}s')

    if a.json:
        doc = dict(session=a.session, window=[ctx.dates[T[0]], ctx.dates[T[-1]]], sessions=NQ, stocksProcessed=stocks_done, liqStockDays=total_uni,
                   detectors=rows, funnels=funnels, detectorErrors={k: v for k, v in det_errs.items()}, missing=miss,
                   perSession=dict(dates=[ctx.dates[t] for t in T], universe=uni, fired={k: fired[k] for k in FIVE}))
        with open(a.json, 'w', encoding='utf-8') as fh:
            json.dump(doc, fh, indent=1)
    return 0


if __name__ == '__main__':
    sys.exit(main())
