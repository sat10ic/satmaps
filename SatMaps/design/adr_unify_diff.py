"""ADR unification diff (Phase A). READ-ONLY: reads the bhav wide store memmaps + raw bhav files, writes only the two report files.

    python design/adr_unify_diff.py            -> design/data/adr_unify_diff_2026-10-26.json (the .md is a rendering of that JSON)

For every symbol with turnover >= Rs 10 Cr on the as-of session it computes the canonical ADR (web/tools/adr.py) and each
current definition exactly as coded, then the gate impact. Two as-of sessions: the newest session on disk (2026-10-23,
wide store extended IN MEMORY from the raw bhav files; the store itself is not touched) and 2026-10-16 (the session of the
shipped today_slice.json plans, so stopPct and ADR are from the same day)."""
import os, sys, json, math, statistics as st
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__)); SAT = os.path.abspath(os.path.join(HERE, '..'))
TOOLS = os.path.join(SAT, 'web', 'tools'); sys.path.insert(0, TOOLS)
import bhav_store as BS, adr as A

OUT_JSON = os.path.join(HERE, 'data', 'adr_unify_diff_2026-10-26.json')
OUT_MD = os.path.join(HERE, 'data', 'adr_unify_diff_2026-10-26.md')
EDGE_JSON = os.path.join(SAT, 'web', 'public', 'data', 'edge.json')
SLICE = os.path.join(SAT, 'web', 'public', 'data', 'today_slice.json')
TAIL = 70
MIN_TURN_CR = 10.0
STOP_CAP_ADR = 1.5          # focus_rank.py:166  (0 < stopAdr <= 1.5)
ADRMAX_FLOOR = 6.0          # focus_rank.py:7
DEFS = ('edge', 'ep_prior', 'ep_now', 'ipo', 'readings', 'leaders_rng5')
CODE = dict(edge='web/tools/build_edge.py:40-42 adr20(): mean(H-L) of 20 bars before today / today close, needs 21 bars',
            ep_prior='web/tools/build_ep.py:94-95: per-bar (H-L)/Low, rolling(20).mean().shift(1) (prior 20, need all 20)',
            ep_now='web/tools/build_ep.py:147 adrNow: nanmean of last 20 per-bar (H-L)/Low INCLUDING today',
            ipo='web/tools/build_ipo.py:280: mean of per-bar (H-L)/close over last 20 bars incl today, shrinking window, "or 0"',
            readings='web/tools/readings.py:52: (H/L-1)*100 rolling(20, min_periods=15) over the last 20 DATE rows incl today',
            leaders_rng5='web/tools/build_leaders.py:108 rng5: mean per-bar (H-L)/close over the 5 bars before today (a 5-bar range, not an ADR)')


def load_world():
    meta = BS._read_meta(); dates = list(meta['dates']); syms = meta['symbols']; n, m = len(dates), len(syms)
    mats = {}
    for k in ('open', 'high', 'low', 'close', 'turnover_lacs'):
        mm = np.memmap(os.path.join(BS.WIDE_DIR, k + '.dat'), dtype='float64', mode='r', shape=(n, m))
        mats[k] = np.array(mm[n - TAIL:]); del mm
    tail_dates = dates[n - TAIL:]
    bars = {}   # sym -> {date: (o,h,l,c,turnover_cr)}
    ok = np.isfinite(mats['close'])
    for i, d in enumerate(tail_dates):
        for j in np.nonzero(ok[i])[0]:
            bars.setdefault(syms[j], {})[d] = (mats['open'][i, j], mats['high'][i, j], mats['low'][i, j], mats['close'][i, j], mats['turnover_lacs'][i, j] / 100.0)
    new = [(d, p) for d, p in BS.sessions() if d > dates[-1]]
    extra_dates = [d for d, _ in new]
    if new:
        rec, _ = BS._session_rows(new, ('EQ', 'BE'))
        for d, s, o, h, l, c, v, t in rec:
            if None in (o, h, l, c): continue
            bars.setdefault(s, {})[d] = (o, h, l, c, (t or 0.0) / 100.0)
    return tail_dates + extra_dates, bars, dict(store_last=dates[-1], extended_with=extra_dates)


def defs_for(dseq, bymap, asof, g20):
    """All definitions for one symbol as of `asof`. dseq = sorted valid dates <= asof (compacted)."""
    b = [bymap[d] for d in dseq]
    o = [x[0] for x in b]; h = [x[1] for x in b]; l = [x[2] for x in b]; c = [x[3] for x in b]
    out = {}
    # edge (build_edge.adr20) -- 21 bars needed, rounded to 2
    out['edge'] = round(st.mean(h[i] - l[i] for i in range(len(c) - 21, len(c) - 1)) / c[-1] * 100, 2) if len(c) >= 21 else None
    # ep_prior / ep_now -- per-bar range over LOW
    rngp = [((h[i] - l[i]) / l[i] * 100 if l[i] > 0 else math.nan) for i in range(len(c))]
    w = rngp[-21:-1]
    out['ep_prior'] = round(float(np.mean(w)), 2) if len(w) == 20 and not any(math.isnan(x) for x in w) else None
    w = [x for x in rngp[-20:] if not math.isnan(x)]
    out['ep_now'] = round(float(np.mean(w)), 2) if w else None
    # ipo -- per-bar over close, incl today, shrinking window; empty -> 0 ("or 0")
    k = len(c) - 1
    w = [(h[i] - l[i]) / c[i] * 100 for i in range(max(0, k - 19), k + 1) if c[i]]
    out['ipo'] = (sum(w) / len(w) if w else None) or 0
    # readings -- (H/L-1)*100 over the last 20 DATE rows, min_periods 15
    vals = []
    for d in g20:
        x = bymap.get(d)
        vals.append((x[1] / x[2] - 1) * 100 if x and x[2] > 0 else None)
    vv = [x for x in vals if x is not None]
    out['readings'] = sum(vv) / len(vv) if len(vv) >= 15 else None
    # leaders rng5 -- needs i >= 25
    out['leaders_rng5'] = sum((h[i] - l[i]) / c[i] * 100 for i in range(k - 5, k)) / 5 if k >= 25 and all(c[i] for i in range(k - 5, k)) else None
    det = A.adr20_detail(h, l, c, o)
    return out, det, c[-1]


def pct(a, q): return float(np.percentile(a, q)) if len(a) else None


def run(asof, dates, bars):
    ds = [d for d in dates if d <= asof]; assert ds[-1] == asof, (asof, ds[-1])
    g20 = ds[-20:]
    uni, rows = [], {}
    for s, bm in bars.items():
        x = bm.get(asof)
        if x is None or x[4] < MIN_TURN_CR: continue
        dseq = sorted(d for d in bm if d <= asof)
        cur, det, close = defs_for(dseq, bm, asof, g20)
        rows[s] = dict(cur=cur, canon=det.value, reason=det.reason, n_bars=det.n_bars, break_back=det.break_back,
                       break_ratio=None if det.break_ratio is None else round(det.break_ratio, 4), close=close, turn_cr=round(x[4], 2))
    res = dict(asof=asof, universe=len(rows))
    reasons = {}
    for r in rows.values(): reasons[r['reason']] = reasons.get(r['reason'], 0) + 1
    res['canonical_status'] = reasons
    res['canonical_none'] = sum(1 for r in rows.values() if r['canon'] is None)
    res['split_flagged_in_window'] = sum(1 for r in rows.values() if r['break_back'] is not None)
    stats = {}
    for dn in DEFS:
        ab, rel, n_none, n_pair = [], [], 0, 0
        for r in rows.values():
            cu, ca = r['cur'][dn], r['canon']
            if cu is None: n_none += 1
            if cu is None or ca is None or ca <= 0: continue
            ab.append(cu - ca); rel.append((cu - ca) / ca * 100); n_pair += 1
        stats[dn] = dict(code=CODE[dn], n_pairs=n_pair, current_none=n_none,
                         abs_delta_pct_pts=dict(median=pct(ab, 50), p10=pct(ab, 10), p90=pct(ab, 90)),
                         rel_delta_pct=dict(median=pct(rel, 50), p10=pct(rel, 10), p90=pct(rel, 90)),
                         median_abs_abs_delta=pct([abs(x) for x in ab], 50), p90_abs_abs_delta=pct([abs(x) for x in ab], 90),
                         share_within_10pct_rel=(sum(1 for x in rel if abs(x) <= 10) / len(rel)) if rel else None)
    res['per_definition'] = stats
    # top 25 by max |delta| over the five real ADR definitions
    true_defs = [d for d in DEFS if d != 'leaders_rng5']
    ranked = []
    for s, r in rows.items():
        if r['canon'] is None: continue
        ds_ = {dn: (r['cur'][dn] - r['canon']) for dn in true_defs if r['cur'][dn] is not None}
        if not ds_: continue
        worst = max(ds_, key=lambda k: abs(ds_[k]))
        ranked.append((abs(ds_[worst]), s, worst))
    ranked.sort(reverse=True)
    res['top25_abs_delta'] = [dict(symbol=s, worst_def=w, abs_delta=round(v, 2), canonical=round(rows[s]['canon'], 2),
                                   current={k: (None if v2 is None else round(v2, 2)) for k, v2 in rows[s]['cur'].items()},
                                   split_flagged=rows[s]['break_back'] is not None) for v, s, w in ranked[:25]]
    res['split_flagged_symbols'] = sorted(
        [dict(symbol=s, reason=r['reason'], sessions_back=r['break_back'], ratio=r['break_ratio'], canonical=None if r['canon'] is None else round(r['canon'], 2),
              current={k: (None if v2 is None else round(v2, 2)) for k, v2 in r['cur'].items()}) for s, r in rows.items() if r['break_back'] is not None],
        key=lambda x: x['sessions_back'])
    # gates
    gates = {}
    SL = json.load(open(SLICE, encoding='utf-8'))
    plans = {r['s']: r['plan'] for r in SL['rows'] if isinstance(r.get('plan'), dict) and r['plan'].get('stopPct')}
    EDGE = json.load(open(EDGE_JSON, encoding='utf-8'))
    inds = {k: (v.get('ind') or {}) for k, v in EDGE['stocks'].items()}
    gates['slice_session'] = SL['session']
    gA = {}
    univ_plans = [s for s in rows if s in plans]
    gA['symbols_with_plan_in_universe'] = len(univ_plans)
    for dn in DEFS:
        p2f = f2p = lost_none = pairs = 0
        for s in univ_plans:
            sp = plans[s]['stopPct']; cu, ca = rows[s]['cur'][dn], rows[s]['canon']
            if not cu or cu <= 0: continue          # current def has no usable ADR: gate was already closed
            pairs += 1
            was = 0 < sp / cu <= STOP_CAP_ADR
            now = (ca is not None and ca > 0 and 0 < sp / ca <= STOP_CAP_ADR)
            if was and not now:
                p2f += 1
                if ca is None: lost_none += 1
            elif now and not was: f2p += 1
        gA[dn] = dict(compared=pairs, pass_to_fail=p2f, fail_to_pass=f2p, crossing=p2f + f2p, of_which_pass_to_fail_because_canonical_none=lost_none)
    gates['stop_cap_1p5_adr'] = gA
    if asof == SL['session'] == EDGE['session']:   # validate the replication against the shipped payload's own ADR
        diffs = [abs(rows[s]['cur']['edge'] - inds[s]['adr20']) for s in rows if s in inds and inds[s].get('adr20') is not None and rows[s]['cur']['edge'] is not None]
        gates['edge_replication_vs_shipped_ind_adr20'] = dict(n=len(diffs), max_abs_diff=max(diffs) if diffs else None, exact_matches=sum(1 for x in diffs if x < 0.006))
        ca_flag = {r['s'] for r in SL['rows'] if r.get('caSuspect')}
        flagged = {s for s, r in rows.items() if r['break_back'] is not None}
        gates['caSuspect_crosscheck'] = dict(slice_caSuspect_in_universe=len(ca_flag & set(rows)), canonical_flagged=len(flagged),
                                             both=len(ca_flag & flagged), only_canonical=sorted(flagged - ca_flag)[:15], only_slice=sorted((ca_flag & set(rows)) - flagged)[:15])
    # ADRMAX floor: gate input is `adrmax` (v10 top-decile green-day range), not ADR20
    gB = dict(note='focus_rank.ADRMAX_FLOOR gates row[adrmax] = v10_range_eval.adrmax_thrust (mean of the top decile of green-day ranges over <=365 sessions, / PREVIOUS close). '
                   'None of the five ADR producers feeds it, so swapping the ADR20 definition changes this gate by 0 symbols. '
                   'Hypothetical only: if the 6.0 floor were applied to ADR20 itself, symbols that would change side:')
    hyp = {}
    for dn in DEFS:
        n_c = pairs = 0
        for r in rows.values():
            cu, ca = r['cur'][dn], r['canon']
            if cu is None or ca is None: continue
            pairs += 1
            if (cu >= ADRMAX_FLOOR) != (ca >= ADRMAX_FLOOR): n_c += 1
        hyp[dn] = dict(compared=pairs, cross_6p0=n_c)
    gB['hypothetical_adr20_vs_6p0'] = hyp
    gB['actual_crossings_from_adr_unification'] = 0
    gates['adrmax_floor_6p0'] = gB
    res['gates'] = gates
    return res


def main():
    dates, bars, info = load_world()
    out = dict(generated='2026-10-26', canonical=A.ADR_DEFINITION, universe_rule=f'turnover >= Rs {MIN_TURN_CR:g} Cr on the as-of session (EQ/BE)',
               store=info, notes=['wide store is read-only memmap; sessions after its last date are read from the raw bhav files in memory',
                                  'EP len>=70 history filter and per-definition callers\' extra gates are NOT applied: formulas only'])
    out['asof_newest_on_disk'] = run(dates[-1], dates, bars)
    out['asof_slice_session'] = run('2026-10-16', dates, bars)
    json.dump(out, open(OUT_JSON, 'w', encoding='utf-8'), indent=1, default=float)
    print('wrote', OUT_JSON)
    return out


if __name__ == '__main__':
    main()
