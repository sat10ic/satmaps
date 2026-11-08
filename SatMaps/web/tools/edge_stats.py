"""Edge statistics from the snipe ledger (W3.6; EDGE_ENGINE_DESIGN section 15: "know its drawdowns before you trade it").

  web/public/data/edge_stats.json   per regime state, per year and per state x year: n, win %, average win R, average loss R, expectancy (mean net R),
                                    max drawdown in R, longest losing streak, worst 20-trade window, plus an equity curve in R per state

Imports the ledger (snipe_ledger.read / _order / _boot_ci); nothing is re-scored here. Same population as the ledger summary: FRESH records with a resolved
net R (the rule: stop = 5-session low, day-3 close < +0.5R exits, else day-5 close; 0.10% buy + 0.15% sell costs), ordered by entry session, then rank, then symbol.

DEFINITIONS
  win              net R > 0. Loss = anything else (a flat trade is not a win). avgWinR / avgLossR are the means of the two groups (loss is negative).
  expectancyR      mean net R per trade.
  equity curve     running sum of net R in entry order, one point per entry session (the last trade of the session). One R = one trade's initial risk;
                   concurrent trades are NOT netted and no position size is applied, so it is a per-trade-risk curve, not a portfolio curve.
  maxDrawdownR     the largest fall of that running sum from its previous peak (the start, 0 R, counts as a peak), in R; from / to = peak session and trough session.
  longest losing streak   the longest run of consecutive non-winning trades in entry order, with its first and last entry session.
  worst20          the lowest sum of net R over any 20 consecutive trades (None under 20 trades).
  nFlag            ok >= 100 trades, thin 30-99, tiny < 30 (the section 16.2 minimum-N bar; PROVISIONAL). Small cells are shown, never hidden, but are not evidence.
All numbers are descriptive history; none is a promotion of any setup (registry feature edge_stats, UNTESTED).

CLI (refresh_all):  python edge_stats.py [--ledger PATH] [--out PATH] [--upto YYYY-MM-DD]
"""
from __future__ import annotations

import argparse
import datetime as dt
import json
import os
import sys
from typing import Optional

import numpy as np

H_ = os.path.dirname(os.path.abspath(__file__)); WEB = os.path.dirname(H_); SAT = os.path.dirname(WEB)
if H_ not in sys.path: sys.path.insert(0, H_)
import snipe_ledger as SL  # noqa: E402
from atomic_io import write_json_atomic  # noqa: E402

OUT = os.path.join(WEB, 'public', 'data', 'edge_stats.json')
STATES = SL.STATES                       # ('STRIKE', 'RECOVERY', 'NORMAL', 'FLUSH')
WINDOW = 20                              # worst-window length, trades
N_OK, N_THIN = 100, 30                   # PROVISIONAL (section 16.2)


def n_flag(n: int) -> str:
    return 'ok' if n >= N_OK else ('thin' if n >= N_THIN else 'tiny')


def max_drawdown(rs, dates) -> dict:
    """Largest peak-to-trough fall of the running sum of `rs` (the start at 0 is a peak). dates[k] = entry session of trade k.
    Returns dict(r, from, to, trades); r = 0 and from / to None when the sum never falls below a prior peak."""
    cum = peak = 0.0; peak_k = -1; best = 0.0; b_from = b_to = None; b_trades = 0
    for k, x in enumerate(rs):
        cum += x
        if cum > peak: peak, peak_k = cum, k
        dd = peak - cum
        if dd > best:
            best, b_from, b_to, b_trades = dd, (dates[peak_k] if peak_k >= 0 else dates[0]), dates[k], k - peak_k
    return dict(r=round(float(best), 3), **{'from': b_from, 'to': b_to}, trades=b_trades)


def longest_losing_streak(rs, dates) -> dict:
    """Longest run of consecutive trades with net R <= 0, as dict(n, from, to) (n = 0 when there is none)."""
    best = (0, None, None); run = 0; start = None
    for k, x in enumerate(rs):
        if x > 0: run = 0; continue
        if run == 0: start = k
        run += 1
        if run > best[0]: best = (run, dates[start], dates[k])
    return dict(n=best[0], **{'from': best[1], 'to': best[2]})


def worst_window(rs, dates, k: int = WINDOW) -> Optional[dict]:
    """Lowest sum of net R over any k consecutive trades: dict(sumR, meanR, from, to); None when there are fewer than k trades."""
    if len(rs) < k: return None
    c = np.concatenate([[0.0], np.cumsum(np.asarray(rs, dtype=float))])
    sums = c[k:] - c[:-k]
    j = int(np.argmin(sums))
    return dict(sumR=round(float(sums[j]), 3), meanR=round(float(sums[j]) / k, 3), **{'from': dates[j], 'to': dates[j + k - 1]})


def equity_curve(rs, dates) -> list:
    """[[session, running sum of net R]] one point per entry session (after that session's last trade)."""
    out = []; cum = 0.0
    for k, x in enumerate(rs):
        cum += x
        if k + 1 == len(rs) or dates[k + 1] != dates[k]: out.append([dates[k], round(cum, 3)])
    return out


def cell(rows: list) -> dict:
    """Statistics of one cell. `rows` = ledger records (resolved, fresh) in entry order."""
    rs = [float(r['outcome']['netR']) for r in rows]; ds = [r['session'] for r in rows]
    n = len(rs)
    if n == 0: return dict(n=0, nFlag='tiny')
    wins = [x for x in rs if x > 0]; losses = [x for x in rs if not x > 0]
    return dict(n=n, nFlag=n_flag(n), winPct=round(100.0 * len(wins) / n, 1),
                avgWinR=round(float(np.mean(wins)), 3) if wins else None, avgLossR=round(float(np.mean(losses)), 3) if losses else None,
                expectancyR=round(float(np.mean(rs)), 3), ci95=SL._boot_ci(rs, ds), totalR=round(float(sum(rs)), 2),
                maxDrawdownR=max_drawdown(rs, ds), longestLosingStreak=longest_losing_streak(rs, ds), worst20=worst_window(rs, ds),
                **{'from': ds[0], 'to': ds[-1]})


def build(recs: list, upto: Optional[str] = None) -> dict:
    """The edge_stats document from ledger records (as snipe_ledger.read returns them)."""
    recs = SL.records_asof(recs, upto)
    done = SL._order([r for r in recs if r.get('fresh', True) and isinstance(r.get('outcome'), dict) and r['outcome'].get('netR') is not None])
    years = sorted({r['session'][:4] for r in done})
    states = list(STATES) + ['ALL']
    pick = lambda st, yr: [r for r in done if (st == 'ALL' or r.get('state') == st) and (yr == 'ALL' or r['session'][:4] == yr)]
    by_state = {st: cell(pick(st, 'ALL')) for st in states}
    by_year = {yr: cell(pick('ALL', yr)) for yr in years + ['ALL']}
    by_state_year = {st: {yr: cell(pick(st, yr)) for yr in years} for st in states}
    curves = {st: equity_curve([float(r['outcome']['netR']) for r in pick(st, 'ALL')], [r['session'] for r in pick(st, 'ALL')]) for st in states}

    def head(c):
        return dict(n=c['n'], nFlag=c['nFlag'], expectancyR=c.get('expectancyR'), winPct=c.get('winPct'), maxDrawdownR=(c.get('maxDrawdownR') or {}).get('r'),
                    longestLosingStreak=(c.get('longestLosingStreak') or {}).get('n'), worst20SumR=(c.get('worst20') or {}).get('sumR'))
    last_year = years[-1] if years else None
    headline = dict(STRIKE=head(by_state['STRIKE']), ALL=head(by_state['ALL']),
                    **({f'STRIKE_{last_year}': head(by_state_year['STRIKE'][last_year])} if last_year else {}))
    sessions = sorted({r['session'] for r in recs})
    return dict(asof=sessions[-1] if sessions else None, generated=dt.datetime.now().astimezone().isoformat(timespec='seconds'), schema=1,
                records=len(recs), counted=len(done), firstSession=done[0]['session'] if done else None, lastSession=done[-1]['session'] if done else None,
                years=years, headline=headline, byState=by_state, byYear=by_year, byStateYear=by_state_year, curves=curves,
                status='descriptive history of the snipe ledger; no setup is promoted by this file (registry: edge_stats, UNTESTED)',
                definition=('Net R per trade after 0.10% buy + 0.15% sell; stop = 5-session low, day-3 close < +0.5R exits, else day-5 close; fresh entries only; '
                            'entry order = session, rank, symbol; win = net R > 0; drawdown / streak / 20-trade window are computed on the running sum of net R, '
                            'one R per trade, concurrent trades not netted; year = entry year; nFlag: ok >= 100, thin 30-99, tiny < 30 trades'))


def run(ledger: Optional[str] = None, out: str = OUT, upto: Optional[str] = None, write: bool = True) -> dict:
    doc = build(SL.read(ledger), upto)
    if write:
        os.makedirs(os.path.dirname(os.path.abspath(out)), exist_ok=True)
        write_json_atomic(out, doc, ensure_ascii=False, separators=(',', ':'))
    return doc


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description='Edge statistics from the snipe ledger (W3.6)')
    ap.add_argument('--ledger', default=SL.LEDGER_PATH); ap.add_argument('--out', default=OUT); ap.add_argument('--upto'); ap.add_argument('--no-write', action='store_true')
    a = ap.parse_args(argv)
    doc = run(a.ledger, a.out, a.upto, write=not a.no_write)
    h = doc['headline']['STRIKE']
    print(json.dumps(dict(asof=doc['asof'], records=doc['records'], counted=doc['counted'], years=doc['years'], strike=h,
                          strikeLastYear=next((v for k, v in doc['headline'].items() if k.startswith('STRIKE_')), None), out=None if a.no_write else a.out)))
    return 0


if __name__ == '__main__':
    sys.exit(main())
