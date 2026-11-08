"""Umang MBI-EM breadth model, computed from the liquid universe's closes, plus the router / phase read.

Seven colour-zoned candidates (umang_rules.json field_manual_pass_2026_11_01: "seven colour-zoned fields (R20, R50, 4.5R, four MA oversold
zones); the six are a subset of these seven, which one is excluded is unknown (Assumption)"):
  R20   UM-072  green > 75, white 50-75, red < 50        (manual)
  R50   UM-073  green > 85, white 60-85, red < 60        (manual)
  4.5R  UM-075  red < 50, white 50-200, green 200-400, orange > 400 (manual)
  pct above 10 / 20 / 50 / 200 EMA   UM-069 / UM-071 oversold zones (manual):
        10 EMA: orange < 10, green < 15;  20 EMA: orange < 15, green < 20;  50 and 200 EMA: orange < 20, green < 25; otherwise white.
        The manual gives these zones for oversold bottom-fishing. Scored literally (green / orange +1), as UM-079 says; this makes an
        oversold reading score favourably, which is the manual's rule and is flagged here, not changed.
Score (UM-079): green or orange +1, red -1, white 0; >= +3 GREEN, <= -3 RED, else NEUTRAL. The carry state is unknown in the manual, so NEUTRAL
is returned as NEUTRAL (no carry). Warning day (UM-080): at least three red components while not RED.
The 52-week high / low count (UM-070) is contextual only in the manual and is not scored. The ROC of ratios (UM-074) needs a lookback the
manual does not give, so it is not scored. Both are reported as not scored, with the reason.
"""
import numpy as np

NOT_SCORED = {
    'new_52w_highs_lows': 'UM-070: contextual only in the manual, no colour zone',
    'roc_of_ratios': 'UM-074: lookback unspecified in the manual',
}


def _colour_r20(v):
    return 'green' if v > 75 else 'red' if v < 50 else 'white'


def _colour_r50(v):
    return 'green' if v > 85 else 'red' if v < 60 else 'white'


def _colour_45(v):
    if v < 50:
        return 'red'
    if v > 400:
        return 'orange'
    return 'green' if v >= 200 else 'white'


def _colour_oversold(p, span):
    """Manual oversold zones (UM-069 / UM-071). Returns green, orange or white."""
    orange, green = {10: (10, 15), 20: (15, 20), 50: (20, 25), 200: (20, 25)}[span]
    if p < orange:
        return 'orange'
    if p < green:
        return 'green'
    return 'white'


def mbi_em(close, universe=None, asof_index: int = -1) -> dict:
    """close: pandas DataFrame (dates x symbols) of closes. universe: symbols to count (None = all columns).
    Returns the MBI-EM read as of row asof_index. Missing data gives state None (never a guessed state)."""
    cols = list(close.columns) if universe is None else [c for c in universe if c in close.columns]
    px = close[cols]
    row, prev = px.iloc[asof_index], px.iloc[asof_index - 1]
    valid = row.notna() & prev.notna()
    if valid.sum() < 50:
        return dict(state=None, reason=f'only {int(valid.sum())} stocks with a close today and yesterday')
    px = px.loc[:, valid[valid].index]
    n = int(valid.sum())
    ret = px.iloc[asof_index] / px.iloc[asof_index - 1] - 1
    up45, dn45 = int((ret >= 0.045).sum()), int((ret <= -0.045).sum())
    pct = {}
    for span in (10, 20, 50, 200):
        ema = px.ewm(span=span, adjust=False).mean()
        above = px.iloc[asof_index] > ema.iloc[asof_index]
        ok = ema.iloc[asof_index].notna()
        pct[span] = float(above[ok].mean() * 100) if ok.sum() else None
    below20, below50 = 100 - pct[20], 100 - pct[50]
    r20 = 100 * pct[20] / below20 if below20 > 0 else None
    r50 = 100 * pct[50] / below50 if below50 > 0 else None
    r45 = 100 * up45 / dn45 if dn45 > 0 else None
    comps = {}
    if r20 is not None:
        comps['R20'] = dict(value=round(r20, 2), colour=_colour_r20(r20), basis='UM-072 (manual)')
    if r50 is not None:
        comps['R50'] = dict(value=round(r50, 2), colour=_colour_r50(r50), basis='UM-073 (manual)')
    if r45 is not None:
        comps['4.5R'] = dict(value=round(r45, 2), colour=_colour_45(r45), basis='UM-075 (manual)')
    for span in (10, 20, 50, 200):
        if pct[span] is not None:
            comps[f'pct_above_{span}ema'] = dict(value=round(pct[span], 2), colour=_colour_oversold(pct[span], span),
                                                 basis=f'UM-069/071 oversold zone for the {span} EMA (manual; direction flagged in market.py)')
    if len(comps) < 7:
        return dict(state=None, reason=f'{len(comps)} of 7 components computable', components=comps, universe_n=n, not_scored=NOT_SCORED)
    score = sum(1 if c['colour'] in ('green', 'orange') else -1 if c['colour'] == 'red' else 0 for c in comps.values())
    state = 'GREEN' if score >= 3 else 'RED' if score <= -3 else 'NEUTRAL'
    reds = sum(1 for c in comps.values() if c['colour'] == 'red')
    warning = bool(reds >= 3 and state != 'RED')
    return dict(state=state, score=score, warning_day=warning, components=comps, universe_n=n, up45=up45, down45=dn45,
                not_scored=NOT_SCORED, excluded_candidate='unknown (manual: which of the seven is excluded is not given)',
                note='UM-080 warning day: stop initiating, become cautious' if warning else None)
