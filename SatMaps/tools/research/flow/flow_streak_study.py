"""State-matched event study: session-grid HAC, lag=horizon; global BH-FDR.

No causal claim and no trading permission follows from these historical cohorts.
"""
from __future__ import annotations

import importlib.util
import math
from pathlib import Path

import numpy as np

from tools.feeds import feedlib as fl
from .flow_panel import ROOT, PANEL, parameters

JSON = ROOT / 'design/data/diagnostics/flow_streak_study_2026-11-08.json'
REPORT = ROOT / 'design/research/FLOW_STREAK_STUDY_2026-11-08.md'
COMMAND = "& 'C:/Users/satta/AppData/Local/Programs/Python/Python314/python.exe' tools/research/flow/bounded.py tools.research.flow.flow_streak_study"


def hac_mean(values, lag):
    x = np.asarray(values, dtype=float)
    n = len(x)
    if n < 2 or not np.isfinite(x).all():
        return {'n': n, 'mean': None, 'se': None, 't': None, 'p': None}
    mean = float(x.mean())
    u = x - mean
    omega = float(u @ u)
    for k in range(1, min(lag, n - 1) + 1):
        omega += 2 * (1 - k / (lag + 1)) * float(u[k:] @ u[:-k])
    se = math.sqrt(max(omega, 0)) / n
    t = mean / se if se > 0 else None
    return {'n': n, 'mean': mean, 'se': se, 't': t,
            'p': math.erfc(abs(t) / math.sqrt(2)) if t is not None else None}


def bh_fdr(ps):
    valid = sorted((p, i) for i, p in enumerate(ps) if p is not None)
    out = [None] * len(ps)
    q = 1.0
    for rank in range(len(valid), 0, -1):
        p, i = valid[rank - 1]
        q = min(q, p * len(valid) / rank)
        out[i] = q
    return out


def cohorts(row, cuts):
    z, net = row.get('fii_flow_z60'), row.get('fii_net_cr')
    if z is None or net is None or net <= 0 or z <= cuts['event_z']:
        return set()
    s, b = row.get('fii_prior_sell_streak'), row.get('fii_prior_buy_streak')
    result = set()
    lo, mid, hi = cuts['sell_bucket_edges']
    if s is not None:
        result.add('sell_0' if s == lo else 'sell_1_3' if s <= mid else 'sell_4_6' if s <= hi else 'sell_ge7')
    if b is not None and b >= cuts['extended_prior_buy']:
        result.add('extended_buy_day5_plus')
    return result


def matched_cell(rows, cohort, router, target, horizon, cuts):
    field = f'research_{target}_fwd_{horizon}d_pct'
    known = {'CHOPPY', 'EXPANDING'}
    event, control = {}, {}
    for i, row in enumerate(rows):
        state = row.get('router')
        if state not in known or (router != 'ALL' and state != router):
            continue
        if row.get(field) is None or row.get('fii_flow_z60') is None:
            continue
        bucket = event if cohort in cohorts(row, cuts) else control
        bucket.setdefault(state, []).append((i, row[field]))
    n = sum(map(len, event.values()))
    cell = {'cohort': cohort, 'router': router, 'target': target, 'horizon': horizon,
            'n': n, 'baseline_n': 0, 'mean_return_pct': None, 'baseline_return_pct': None,
            'lift_pp': None, 'hac_t': None, 'p': None, 'q': None, 'verdict': 'INSUFFICIENT-N'}
    if not event:
        cell['reason'] = 'no eligible cash z60 events with known router and completed forward horizon'
        return cell
    if any(len(control.get(s, [])) < 2 for s in event):
        cell['reason'] = 'fewer than two non-event controls in an event router state'
        return cell
    event_mean = sum(y for values in event.values() for _, y in values) / n
    baseline = sum(len(v) / n * np.mean([y for _, y in control[s]]) for s, v in event.items())
    delta = float(event_mean - baseline)
    # Influence function on the ENTIRE session grid (not event-compressed time).
    # This includes uncertainty in the estimated control means and state weights.
    total = len(rows)
    influence = np.zeros(total)
    for state, events in event.items():
        controls = control[state]
        mu = float(np.mean([y for _, y in controls]))
        for i, y in events:
            influence[i] += total / n * (y - mu - delta)
        for i, y in controls:
            influence[i] -= total / n * len(events) / len(controls) * (y - mu)
    variance = hac_mean(influence, horizon)['se']
    t = delta / variance if variance and variance > 0 else None
    cell.update(baseline_n=sum(len(control[s]) for s in event), mean_return_pct=float(event_mean),
                baseline_return_pct=float(baseline), lift_pp=delta, hac_t=t,
                p=math.erfc(abs(t) / math.sqrt(2)) if t is not None else None)
    if n < cuts['study_min_n']:
        cell['reason'] = f'fewer than registered {cuts["study_min_n"]} events; t/p descriptive only'
    return cell


def study(rows, cuts=None):
    cuts = cuts or parameters()
    cells = [matched_cell(rows, cohort, router, target, h, cuts)
             for cohort in ('sell_0', 'sell_1_3', 'sell_4_6', 'sell_ge7', 'extended_buy_day5_plus')
             for router in ('ALL', 'CHOPPY', 'EXPANDING')
             for target in ('nifty50', 'smallcap250') for h in cuts['horizons']]
    # One multiplicity family across every finite cohort/state/target/horizon test.
    # Thin cells retain descriptive q but can never acquire a significant verdict.
    qs = bh_fdr([c['p'] for c in cells])
    for c, q in zip(cells, qs):
        c['q'] = q
        if c['n'] >= cuts['study_min_n'] and c['hac_t'] is not None:
            c['verdict'] = ('PROMISING-IN-STATE' if c['lift_pp'] > 0 else 'WEAK-IN-STATE') if q is not None and q <= cuts['fdr_alpha'] else 'UNPROVEN'
    return {'schema': 'flow_streak_study.v1', 'asof': max((r['date'] for r in rows), default=None),
            'generating_command': COMMAND, 'dependencies': {name: importlib.util.find_spec(name) is not None
             for name in ('numpy', 'scipy', 'statsmodels')}, 'method': 'numpy Newey-West Bartlett, lag=horizon on full session-grid influence; normal asymptotic p; global BH across cohort/state/target/horizon eligible cells',
            'baseline': 'non-event sessions with observed cash z60, same router; weighted to event-state composition; UNKNOWN excluded',
            'limitations': ['Small samples get INSUFFICIENT-N; no fabricated t/q.',
                            'NSE cash only; NSDL/SEBI FPI investment never substituted.',
                            'Historical event association, no causal alpha or forward-paper permission.',
                            'Source first_seen_at is ingestion time; historical as_of uses exchange session date, not historical availability proof.'],
            'cells': cells}


def render(doc):
    def f(v):
        return '—' if v is None else f'{v:.4f}'
    lines = ['# Flow streak study — 2026-11-08', '',
             'Attribution-ID: attr-satmaps-flow-backfill-p1-20261108-001', '',
             f'Certain: Generate: `{doc["generating_command"]}`. Latest session: {doc["asof"]}.', '',
             f'Certain: Dependencies detected: {doc["dependencies"]}. Estimator: {doc["method"]}.', '',
             'Certain: Positive NSE FII cash days with turnover-normalised z60 > 1; prior streaks at t−1.',
             'Extended buy arm is day 5 onward, based on the author’s Day 5 example. The brief’s',
             'Nifty 50 / Smallcap 250 targets take precedence over the older reply’s MidSmall 400.',
             'Certain: Baseline: ' + doc['baseline'] + '.', '',
             'Certain: All numbers below are copied programmatically from the diagnostic JSON. Mean is the arithmetic mean forward index return (%); ADR-normalised returns are NOT-COVERED because this study has no index ADR denominator.', '',
             '| Marker | Cohort | Router | Target | Horizon | N | Mean forward return % | HAC t (lift) | BH q | Verdict | Coverage reason |',
             '|---|---|---|---|---:|---:|---:|---:|---:|---|---|']
    for c in doc['cells']:
        reason = c.get('reason', '')
        if c['verdict'] == 'INSUFFICIENT-N' and not c['n']:
            reason += '; cash history lacks the observed z60 window required for events'
        lines.append(f'| Certain | {c["cohort"]} | {c["router"]} | {c["target"]} | {c["horizon"]} | {c["n"]} | {f(c["mean_return_pct"])} | {f(c["hac_t"])} | {f(c["q"])} | {c["verdict"]} | {reason} |')
    lines += ['', 'Risks: ' + ' '.join(doc['limitations'])]
    return '\n'.join(lines) + '\n'


if __name__ == '__main__':
    doc = study(fl.read_jsonl(PANEL))
    fl.write_json_atomic(JSON, doc)
    fl.write_text_atomic(REPORT, render(doc))
    print(f'{len(doc["cells"])} cohort/state/target/horizon cells; {doc["dependencies"]}')
