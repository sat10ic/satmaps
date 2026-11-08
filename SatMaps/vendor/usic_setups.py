"""USIC playbook setups (modern_market_wizards_swing_playbook_spec.md §3)
— RESEARCH detectors, ILLUSTRATIVE until validated. Pure functions over
daily OHLCV+volume series; thresholds frozen a-priori from the spec, each
citing its section. No ranking, no gates: evidence tags only.

Conventions: series are chronological (oldest first), current bar LAST.
Every function returns a dict with at least {present: bool, reason: str}
— present is the deterministic condition, never a quality score.
"""
from __future__ import annotations

from dataclasses import dataclass, field


def _sma(values: list[float], span: int) -> float | None:
    if len(values) < span:
        return None
    return sum(values[-span:]) / span


def _ema_series(values: list[float], span: int) -> list[float] | None:
    if len(values) < span:
        return None
    k = 2 / (span + 1)
    out = [sum(values[:span]) / span]
    for v in values[span:]:
        out.append(v * k + out[-1] * (1 - k))
    return out


@dataclass(frozen=True)
class SetupResult:
    setup_id: str
    present: bool
    reason: str
    spec_ref: str
    levels: dict = field(default_factory=dict)


def hvc_reclaim(highs, lows, closes, volumes, *, vol_mult=2.5, window=15) -> SetupResult:
    """§3.1 HVC Reclaim — institutional cost-basis trap (spec §3.1)."""
    n = len(closes)
    if n < 35:
        return SetupResult("HVC_RECLAIM", False, f"needs 35 bars, has {n}", "§3.1")
    vma20 = [_sma(volumes[: i + 1], 20) for i in range(n)]
    anchor = None
    for i in range(n - 2, max(n - 1 - window, 0), -1):
        if vma20[i] and volumes[i] >= vol_mult * vma20[i]:
            anchor = i
            break
    if anchor is None:
        return SetupResult("HVC_RECLAIM", False, "no HVC anchor in window", "§3.1")
    level = closes[anchor]
    undercut = any(lows[k] < level for k in range(anchor + 1, n))
    reclaim = closes[-1] >= level and (closes[-2] < level or lows[-1] < level)
    present = undercut and reclaim
    # G-009: the anchor bar is cited structurally (index + level + undercut
    # extent) so the surface/export can show WHICH bar is the institutional
    # cost-basis anchor — not just a level in prose.
    undercut_depth = min(
        (level - lows[k]) / level * 100.0
        for k in range(anchor + 1, n) if lows[k] < level
    ) if undercut else 0.0
    return SetupResult(
        "HVC_RECLAIM", present,
        f"anchor {level:.2f} @{anchor}; undercut {undercut}; reclaim {reclaim}",
        "§3.1",
        levels={
            "hvc_level": level,
            "anchor_index": anchor,
            "anchor_volume": volumes[anchor],
            "anchor_vol_multiple": round(volumes[anchor] / vma20[anchor], 2) if vma20[anchor] else None,
            "undercut": undercut,
            "undercut_depth_pct": round(undercut_depth, 2) if undercut else 0.0,
            "reclaim": reclaim,
        })


def ma_reclaim(highs, lows, closes, volumes, *, ema_fast=10, ema_slow=20, sma_long=50) -> SetupResult:
    """§3.2 MAR — 10/20 EMA flush-and-reclaim in an uptrend (spec §3.2)."""
    e10 = _ema_series(closes, ema_fast)
    e20 = _ema_series(closes, ema_slow)
    n = len(closes)
    if n < sma_long + 1 or e10 is None or e20 is None:
        return SetupResult("MA_RECLAIM", False, f"needs {sma_long + 1} bars", "§3.2")
    sma50 = sum(closes[-sma_long - 1:-1]) / sma_long
    trend_ok = e10[-1] > e20[-1] > sma50
    # FIX 2026-10-11: the flush must be on a PRIOR bar (yesterday's low or close under its own 20 EMA) and the reclaim is
    # today's close back above today's 20 EMA - a single dip-and-close today no longer satisfies both tests.
    flushed = lows[-2] < e20[-2] or closes[-2] < e20[-2]
    reclaimed = closes[-1] > e20[-1] and closes[-2] <= max(e20[-2], closes[-1])
    vol_ok = n >= 2 and volumes[-1] > volumes[-2]
    present = trend_ok and flushed and reclaimed and vol_ok
    why = f"trend {trend_ok} · flush {flushed} · reclaim {reclaimed} · vol {vol_ok}"
    # G-010: cite the flush anchor bar structurally — the bar that broke the
    # 20EMA (the deepest flush session) is the reference for the reclaim.
    flush_idx = None
    flush_depth = None
    # e20 is tail-aligned but SHORTER than closes (n - span + 1 entries):
    # align by offset so absolute bar indices stay citable.
    offset = n - len(e20)
    for k in range(n - 2, max(n - 6, 0), -1):
        j = k - offset
        if j < 0 or e20[j] is None:
            continue
        if lows[k] < e20[j]:
            depth = (e20[j] - lows[k]) / e20[j] * 100.0
            if flush_depth is None or depth > flush_depth:
                flush_idx, flush_depth = k, depth
    return SetupResult("MA_RECLAIM", present, why, "§3.2", levels={
        "ema20": round(e20[-1], 2),
        "flush_index": flush_idx,
        "flush_depth_pct": round(flush_depth, 2) if flush_depth is not None else None,
        "flushed": flushed,
        "reclaimed": reclaimed,
        "volume_confirm": vol_ok,
        "trend_ok": trend_ok,
    })


def flat_base_cheat(highs, lows, closes, volumes, *, lookback=20, prox=0.97,
                    atr_mult=0.65, dry=0.70) -> SetupResult:
    """§3.3 Flat Base Cheat — compression at the ceiling (spec §3.3)."""
    n = len(closes)
    if n < lookback + 15:
        return SetupResult("FLAT_BASE_CHEAT", False, "insufficient bars", "§3.3")
    ceiling = max(highs[-lookback:-1])
    close = closes[-1]
    near = prox * ceiling <= close <= ceiling
    trs = [max(h - l, abs(h - c2), abs(l - c2)) for h, l, c2 in
           zip(highs[-15:], lows[-15:], closes[-16:-1])]
    atr14 = sum(trs) / len(trs)
    tight = (highs[-1] - lows[-1]) <= atr_mult * atr14
    vma = _sma(volumes[-21:-1], 20)
    dry_up = vma is not None and volumes[-1] < dry * vma
    present = near and tight and dry_up
    # G-011: cite the ceiling bar structurally — which session set the
    # flat-base ceiling and how close today sits to it.
    ceiling_idx = (len(highs) - lookback) + max(
        range(len(highs[-lookback:-1])),
        key=lambda k: highs[-lookback:-1][k])
    return SetupResult("FLAT_BASE_CHEAT", present,
                       f"near-ceiling {near} · tight {tight} · dry-up {dry_up}",
                       "§3.3", levels={
                           "ceiling": ceiling,
                           "ceiling_index": ceiling_idx,
                           "ceiling_bar": len(highs) - lookback + max(
                               range(len(highs[-lookback:-1])),
                               key=lambda k: highs[-lookback:-1][k]),
                           "distance_to_ceiling_pct": round(
                               (ceiling - closes[-1]) / ceiling * 100.0, 2),
                           "near": near, "tight": tight, "dry_up": dry_up,
                       })


def undercut_and_rally(highs, lows, closes, delivery_pct=None, *, swing_lookback=20) -> SetupResult:
    """§3.4 U&R — swing-low undercut + fast reclaim (spec §3.4). Delivery
    participation strengthens it when provided (advisory only)."""
    n = len(closes)
    if n < swing_lookback + 2:
        return SetupResult("UNDERCUT_RALLY", False, "insufficient bars", "§3.4")
    swing_low = min(lows[-swing_lookback:-2])
    undercut = lows[-2] < swing_low or lows[-1] < swing_low
    reclaimed = closes[-1] > swing_low
    present = undercut and reclaimed
    deliv = ""
    if delivery_pct is not None:
        deliv = f" · delivery {delivery_pct:.0f}%"
    # G-012: cite the undercut bar structurally — which session undercut the
    # swing low and how deep, plus the reclaim bar's position.
    undercut_idx = None
    undercut_depth = None
    if undercut:
        bars = [(len(lows) - 2, lows[-2]), (len(lows) - 1, lows[-1])]
        undercuts = [(idx, low) for idx, low in bars if low < swing_low]
        undercut_idx, worst = min(undercuts, key=lambda t: t[1])
        undercut_depth = (swing_low - worst) / swing_low * 100.0
    return SetupResult("UNDERCUT_RALLY", present,
                       f"swing {swing_low:.2f} undercut+reclaimed{deliv}", "§3.4",
                       levels={
                           "swing_low": swing_low,
                           "undercut_index": undercut_idx,
                           "undercut_depth_pct": (
                               round(undercut_depth, 2)
                               if undercut_depth is not None else None),
                           "reclaimed": reclaimed,
                       })


def three_bar_reset(highs, closes, volumes, *, expansion_pct=0.07, vol_mult=2.0, adr=None) -> SetupResult:
    """§3.6 3-Bar Reset — post-breakout pullback re-entry (spec §3.6)."""
    n = len(closes)
    if n < 6:
        return SetupResult("THREE_BAR_RESET", False, "insufficient bars", "§3.6")
    if adr: expansion_pct = 1.75 * adr / 100   # NSE calibration 2026-10-11: expansion bar >= 1.75x ADR20 (adr in %)
    expansion = (closes[-4] - closes[-5]) / closes[-5] if closes[-5] else 0
    # Decay is on the three PULLBACK bars (-3,-2,-1); the trigger bar's
    # volume legitimately spikes on the break. Lower highs likewise on the
    # pullback highs only.
    lower_highs = highs[-2] < highs[-3] < highs[-4]
    vol_decay = volumes[-2] < volumes[-3] < volumes[-4]
    trigger = closes[-1] > highs[-2]
    present = expansion >= expansion_pct and lower_highs and vol_decay and trigger
    # G-014: cite the structure bars structurally — the expansion bar that
    # launched the move and the pullback's fading volume sequence.
    return SetupResult("THREE_BAR_RESET", present,
                       f"expansion {expansion * 100:.1f}% · reset · trigger {'hit' if trigger else 'pending'}",
                       "§3.6", levels={
                           "expansion_bar_index": n - 5,
                           "expansion_pct": round(expansion * 100, 2),
                           "pullback_bars": [n - 3, n - 2, n - 1],
                           "vol_decay": vol_decay,
                           "lower_highs": lower_highs,
                           "trigger": trigger,
                           "trigger_level": highs[-2],
                       })


def base_on_base(highs, lows, closes, *, base1_breakage=15, base2_ratio=0.50, adr=None, small=False) -> SetupResult:
    """§3.11 Base-on-Base shelf reset (spec §3.11) — shallow Base 2 above a
    rising 50-day after a Base 1 breakout. Simplified: Base 1 = the deepest
    drawdown in bars [n-40, n-15]; Base 2 = drawdown since that trough."""
    if adr and small: base1_breakage = 4 * adr   # NSE calibration 2026-10-11: small caps break base 1 by <= 4x ADR20 (large caps keep 15%)
    n = len(closes)
    if n < 40:
        return SetupResult("BASE_ON_BASE", False, "insufficient bars", "§3.11")
    window = closes[-40:]
    trough1_i = window.index(min(window[:25]))
    trough1 = min(window[:25])
    leg_max_i = trough1_i + window[trough1_i:].index(max(window[trough1_i:]))
    leg_max = window[leg_max_i]
    depth1 = (leg_max - trough1) / trough1 * 100 if trough1 else 0
    # Base 2 = the shelf AFTER the leg high (drawdown from the leg max) —
    # measuring from the trough would fold Base 1 into Base 2.
    shelf = window[leg_max_i:]
    depth2 = (leg_max - min(shelf)) / leg_max * 100 if leg_max else 0
    shallow = depth2 <= base2_ratio * depth1
    holding = closes[-1] >= min(shelf)
    # A base requires an actual decline: on a flat series depth1 == 0 makes
    # "shallow" trivially true and every flat symbol fires. Require the leg
    # to have risen off the trough (the degenerate 0/0 case is not a base).
    # Calibration 2026-09-14 (619/1282 firings = no discrimination): add the
    # two §3.11 conditions the simplified version omitted, both deterministic:
    #   rising 50-day — the S2 shelf forms ABOVE a rising long average
    #   shelf above the leg midpoint — Base 2 holds the upper half of the
    #     Base-1 breakout leg, not merely above the trough
    n50 = min(50, n - 1)
    sma50_now = sum(closes[-n50:]) / n50
    sma50_prev = sum(closes[-(n50 + 10):-10]) / n50
    ma_rising = sma50_now > sma50_prev and closes[-1] > sma50_now
    leg_mid = trough1 + 0.5 * (leg_max - trough1)
    shelf_above_mid = min(shelf) >= leg_mid
    # NSE calibration 2026-10-11: base1_breakage was a dead parameter; it now caps the base-2 shelf depth (15% large caps, 4x ADR small caps)
    within_break = depth2 <= base1_breakage
    present = shallow and holding and leg_max > trough1 and ma_rising and shelf_above_mid and within_break
    # G-017: cite the structure bars — where Base 1's trough and the leg
    # high sit, and the Base-2 shelf floor.
    return SetupResult("BASE_ON_BASE", present,
                       (f"base1 {depth1:.0f}% deep · shelf {depth2:.0f}% · holding {holding}"
                        f" · ma50 rising {ma_rising} · shelf above leg mid {shelf_above_mid}"),
                       "§3.11", levels={
                           "base1_trough": round(trough1, 2),
                           "base1_depth_pct": round(depth1, 1),
                           "leg_high_index": leg_max_i,
                           "leg_high": round(leg_max, 2),
                           "base2_shelf_low": round(min(shelf), 2),
                           "base2_depth_pct": round(depth2, 1),
                           "ma50": round(sma50_now, 2),
                           "shallow": shallow,
                           "holding": holding,
                           "ma_rising": ma_rising,
                           "shelf_above_mid": shelf_above_mid,
                       })


def d2_inside_day_continuation(opens, highs, lows, closes, volumes,
                               *, day1_min=0.07, day1_max=0.15,
                               vol_mult=2.0, day2_vol_ratio=0.6, adr=None) -> SetupResult:
    """§3.8 D2 inside-day continuation — the SPEC's three-day sequence, which
    the generic inside_bar detector does NOT satisfy (it checks one bar, not
    the Day1 volume-explosion + Day2 enclosure + Day3 break triple).

    Day1: close-to-prior-close move between +7% and +15% on volume >= 2x SMA20.
    Day2: fully enclosed by Day1's range on volume < 0.6x of Day1.
    Day3: breaks Day1's high (the continuation trigger).
    """
    n = len(closes)
    if n < 3:
        return SetupResult("D2_CONTINUATION", False, f"needs 3 bars, has {n}", "§3.8")
    d1, d2, d3 = n - 3, n - 2, n - 1   # the LAST three bars are the sequence
    vma20 = _sma(volumes[:n - 2], 20)
    day1_move = (closes[d1] - (closes[d1 - 1] if d1 > 0 else opens[d1])) / (
        closes[d1 - 1] if d1 > 0 else opens[d1])
    day1_volume_ok = vma20 is not None and volumes[d1] >= vol_mult * vma20
    if adr: day1_min, day1_max = 2 * adr / 100, 4 * adr / 100   # NSE calibration 2026-10-11: day 1 = 2x-4x ADR20
    day1_locked = highs[d1] == lows[d1]   # a band-locked day 1 (high = low) is not a tradeable range
    day1_ok = day1_min <= day1_move <= day1_max and day1_volume_ok and not day1_locked
    enclosed = (highs[d2] <= highs[d1] and lows[d2] >= lows[d1]
                and opens[d2] >= lows[d1])
    day2_vol_ok = volumes[d2] < day2_vol_ratio * volumes[d1]
    day3_break = closes[d3] > highs[d1]

    checks = {
        "day1_move_pct": round(day1_move * 100, 2),
        "day1_volume_ok": day1_volume_ok,
        "day1_move_ok": day1_min <= day1_move <= day1_max,
        "day2_enclosed": enclosed,
        "day2_volume_ok": day2_vol_ok,
        "day3_break": day3_break,
    }
    failures = [k for k, v in checks.items() if v is False]
    present = day1_ok and enclosed and day2_vol_ok and day3_break
    reason = "all three days conform" if present else "failed: " + ", ".join(failures)
    return SetupResult("D2_CONTINUATION", present, reason, "§3.8", levels={
        "day1_close": closes[d1],
        "day1_high": highs[d1],
        "day1_volume": volumes[d1],
        "day2_high": highs[d2],
        "day2_low": lows[d2],
        "day2_volume": volumes[d2],
        "day3_close": closes[d3],
        **checks,
    })


def avwap_pocket_pivot(opens, highs, lows, closes, volumes, *,
                       anchor_high=None, anchor_low=None, anchor_index=None,
                       vol_mult=1.5, prox_pct=2.0) -> SetupResult:
    """G-013 — AVWAP Pocket Pivot (USIC playbook): a pocket-pivot volume
    signature (up-day volume >= vol_mult x the max DOWN-day volume in the
    last 10 sessions) occurring AT the anchored VWAP (price within prox_pct
    of the AVWAP, closing above it). Both conditions asserted independently —
    each must be capable of failing alone."""
    n = len(closes)
    if n < 11:
        return SetupResult("AVWAP_PP", False, f"needs 11 bars, has {n}", "§3.12",
                           levels={"avwap": None, "pocket_pivot": False})
    if anchor_high is None or anchor_low is None:
        return SetupResult("AVWAP_PP", False,
                           "AVWAP anchor (high/low at the anchor bar) required",
                           "§3.12", levels={"avwap": None, "pocket_pivot": False})

    # pocket-pivot volume signature: today's volume >= vol_mult x the max
    # DOWN-day volume in the last 10 sessions
    down_vols = [volumes[k] for k in range(n - 11, n - 1) if closes[k] < opens[k]]  # bars -11..-2
    max_down_vol = max(down_vols) if down_vols else 0.0
    pocket_pivot = volumes[-1] >= vol_mult * max_down_vol and closes[-1] > opens[-1]

    # anchored VWAP from the anchor bar's typical price
    cum_pv = cum_v = 0.0
    avwap_val = None
    ah = anchor_high
    al = anchor_low
    # FIX 2026-10-11: a TRUE anchored VWAP - the sum starts AT the anchor bar (the 20-session swing low), not at bar 0 of the
    # whole history. Without anchor_index the old whole-series behaviour is kept for callers that pass none.
    a0 = 0 if anchor_index is None else max(0, min(int(anchor_index), n - 1))
    for k in range(a0, n):
        typical = (ah + al + closes[k]) / 3.0 if k == a0 else (
            (highs[k] + lows[k] + closes[k]) / 3.0)
        v = volumes[k]
        cum_pv += typical * v
        cum_v += v
        avwap_val = cum_pv / cum_v
    at_avwap = abs(closes[-1] - avwap_val) / avwap_val * 100.0 <= prox_pct         and closes[-1] >= avwap_val

    present = pocket_pivot and at_avwap
    failures = []
    if not pocket_pivot:
        failures.append("RULE_POCKET_PIVOT_VOLUME")
    if not at_avwap:
        failures.append("RULE_AT_AVWAP")
    return SetupResult("AVWAP_PP", present,
                       "pocket pivot at AVWAP" if present else "; ".join(failures),
                       "§3.12", levels={
                           "avwap": round(avwap_val, 2), "anchor_index": a0,
                           "pocket_pivot": pocket_pivot,
                           "at_avwap": at_avwap,
                           # the pocket-pivot volume signature itself: today's
                           # volume vs the max DOWN-day volume of the last 10
                           # sessions (None when there was no down day)
                           "vol_vs_down_max": (
                               round(volumes[-1] / max_down_vol, 2)
                               if max_down_vol > 0 else None),
                       })
