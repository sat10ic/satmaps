"""Tests for web/tools/archetypes.py: synthetic bars only (no price history is loaded, nothing is read from the bhavcopy store).
Covers every trigger, every invalidation, the day-counter edges (After vs During filing), the IPO window boundaries, the rule-of-thirds mode switch,
state persistence and no-lookahead.  Everything the module emits is UNTESTED; one test pins that no candidate ever carries ACT."""
import copy
import json
import os
import py_compile

import numpy as np
import pandas as pd
import pytest

import archetypes as AR

H = os.path.dirname(os.path.abspath(__file__))
REQUIRED = ('archetype', 'status', 'dayCount', 'anchors', 'trigger', 'stop', 'R', 'firstSupplyR', 'invalidations', 'exitPlan', 'why')
CTX = dict(breadth=30.0, fno=set(), rsq={}, stretch_high=80.0)


# ------------------------------------------------------------------ fixtures
def bdays(n, end='2026-10-23'):
    return pd.bdate_range(end=end, periods=n).strftime('%Y-%m-%d').tolist()


class Raw:
    """Flat market: o = c = price, range = rng * price (so ADR20 = rng * price exactly), constant volume.  bar() edits one session."""
    def __init__(self, n=120, price=100.0, rng=0.02, vol=3_000_000, end='2026-10-23', dates=None):
        self.dates = dates or bdays(n, end); n = len(self.dates)
        self.o, self.c = [price] * n, [price] * n
        self.h, self.l = [price * (1 + rng / 2)] * n, [price * (1 - rng / 2)] * n
        self.v = [float(vol)] * n

    def bar(self, k, o, h, l, c, v=None):
        self.o[k], self.h[k], self.l[k], self.c[k] = o, h, l, c
        if v is not None: self.v[k] = float(v)
        return self

    def make(self, sym='TST', avg=None, n=None):
        n = n or len(self.dates)
        return AR.Bars(sym, self.dates[:n], self.o[:n], self.h[:n], self.l[:n], self.c[:n], self.v[:n], avg=avg)


def day1_raw(e=100, n=120, **kw):
    """Qualifying Day-1 bar at index e: gap +4% over a flat 100 market, DCR 0.92, 5x volume, range 2.4%."""
    r = Raw(n)
    r.bar(e, 104, 106, 103.5, 105.8, 15_000_000)
    return r


def ep_event(r, e=100, kind_expected=None, vwap1=105.0, ctx=None, i=None):
    b = r.make(avg={r.dates[e]: vwap1} if vwap1 is not None else {})
    A, why = AR.day1_anchors(b, e)
    assert A is not None, why
    kind, why = AR.classify_day1(A)
    if kind_expected: assert kind == kind_expected, (kind, why)
    i = e if i is None else i
    S = AR.replay_event(b, e, i, A, kind, ctx or CTX)
    S['key'] = 'EV|TST|x'
    return b, A, kind, S


def cand(r, e=100, i=None, ctx=None, vwap1=105.0):
    b, A, kind, S = ep_event(r, e, vwap1=vwap1, ctx=ctx, i=i)
    return AR.build_event_candidate(b, e, e if i is None else i, A, kind, S, ctx or CTX), S, A


# ------------------------------------------------------------------ EP Day 1
def test_ep_day1_eod_confirm_is_trigger_ready_and_untested():
    c, S, A = cand(day1_raw())
    assert c['archetype'] == 'EP' and c['dayCount'] == 1 and c['status'] == 'TRIGGER_READY'
    assert c['trigger']['type'] == 'EOD_CONFIRM' and c['trigger']['price'] == 105.8
    assert c['stop']['price'] == round(103.5 * (1 - AR.STOP_L1_BUF), 2)           # range 2.4% <= 5.5%: 0.15% under L1
    assert c['R'] == round(105.8 - 103.5 * (1 - AR.STOP_L1_BUF), 2)
    assert c['untested'] is True and c['status'] != 'ACT'
    assert all(k in c for k in REQUIRED)
    assert [x['rule'] for x in c['invalidations']] == ['gap_and_crap', 'day2_dump', 'two_closes_below_vwap1_minus_half_adr', 'l1_kill_switch']


def test_ep_wide_range_uses_vwap1_stop():
    r = day1_raw(); r.bar(100, 104, 110, 103.5, 109.5, 15_000_000)                   # range 6.0% > 5.5%
    c, _, _ = cand(r, vwap1=106.0)
    assert c['archetype'] == 'EP' and c['stop']['price'] == round(106.0 * (1 - AR.STOP_VWAP1_BUF), 2)


def test_ep_eod_confirmation_fails_stays_watch():
    r = day1_raw(); r.bar(100, 104, 106, 103.5, 105.0, 15_000_000)                   # DCR 0.60 < 0.70
    c, _, _ = cand(r); assert c['status'] == 'WATCH' and c['archetype'] == 'EP'
    r = day1_raw(); r.bar(100, 104, 106, 103.5, 105.8, 7_500_000)                    # RVOL 2.5 < 3
    c, _, _ = cand(r); assert c['status'] == 'WATCH'


def test_ep_gates_gap_h10_liquidity_prerun():
    # gap 2.4% < 2.5%: no reaction at all
    r = Raw(); r.bar(100, 102.4, 102.8, 102, 102.3, 15_000_000)
    b = r.make(); A, _ = AR.day1_anchors(b, 100)
    assert AR.classify_day1(A) == (None, 'no_reaction')
    r = Raw(); r.bar(100, 102.4, 104, 102, 103.8, 15_000_000)                         # gap 2.4% fails the gap gate, but the close (+3.8%) is an intraday burst: dEP only
    b = r.make(); A, _ = AR.day1_anchors(b, 100); assert AR.classify_day1(A) == ('DEP_BURST', None)
    # gap +4% but the 10-day high is above the open: not a Day-1 EP; it is an intraday-burst dEP only when the close clears the 10-day high
    r = day1_raw()
    for k in range(95, 100): r.h[k] = 106.0
    b = r.make(); A, _ = AR.day1_anchors(b, 100)
    assert AR.classify_day1(A)[0] != 'EP'
    # DPC 3 (spec s10) visibility floor is Rs 1 Cr median turnover (archetypes.MIN_TURN_CR): below it the name is illiquid
    r = Raw(vol=5_000); r.bar(100, 104, 106, 103.5, 105.8, 25_000)                  # median 100 x 5,000 = Rs 0.05 Cr
    b = r.make(); A, _ = AR.day1_anchors(b, 100)
    assert A['medTurnCr'] == pytest.approx(0.05)
    assert AR.classify_day1(A) == (None, 'illiquid')
    # the floor is inclusive at Rs 1 Cr: Rs 0.99 Cr is illiquid, Rs 1.01 Cr is liquid
    r = Raw(vol=99_000); r.bar(100, 104, 106, 103.5, 105.8, 500_000)                 # median 100 x 99,000 = Rs 0.99 Cr
    b = r.make(); A, _ = AR.day1_anchors(b, 100); assert AR.classify_day1(A) == (None, 'illiquid')
    r = Raw(vol=101_000); r.bar(100, 104, 106, 103.5, 105.8, 500_000)                # median Rs 1.01 Cr
    b = r.make(); A, _ = AR.day1_anchors(b, 100); assert AR.classify_day1(A)[0] == 'EP'
    # ADR gate: a 5% ADR stock needs a 5% gap (1 ADR) not 2.5%
    r = Raw(rng=0.05); r.bar(100, 104, 107, 103.5, 106.5, 15_000_000)
    b = r.make(); A, _ = AR.day1_anchors(b, 100)
    assert A['adrPct'] == pytest.approx(5.0) and AR.classify_day1(A)[0] != 'EP'
    # prior-10-day run: 12.5% -> not EP but still a dEP (12-15%); 16% -> dropped
    for run, want in ((0.125, 'DEP_LEAK'), (0.16, None)):
        r = Raw()
        base = 100.0
        for k in range(89, 100):                                                      # c[89] = 100 -> c[99] = 100*(1+run)
            r.c[k] = base * (1 + run * (k - 89) / 10); r.o[k] = r.c[k]; r.h[k] = r.c[k] * 1.0 + 1; r.l[k] = r.c[k] - 1
        top = r.c[99]; r.bar(100, top * 1.04, top * 1.06, top * 1.035, top * 1.058, 15_000_000)
        b = r.make(); A, _ = AR.day1_anchors(b, 100)
        assert A['preRun10d'] == pytest.approx(run * 100, abs=0.2)
        assert AR.classify_day1(A)[0] == want


def test_dpc3_rs1_to_20cr_names_are_discovered_and_labelled_thin_liq():
    """DPC 3 (spec s10, s9.2b): a Rs 1-20 Cr median-turnover name is NOT hidden; it is an EP with capacityTag THIN_LIQ and a capacity note."""
    r = Raw(vol=1_000_000); r.bar(100, 104, 106, 103.5, 105.8, 5_000_000)            # median Rs 10 Cr
    c, _, A = cand(r)
    assert A['medTurnCr'] == pytest.approx(10.0)
    assert c['archetype'] == 'EP' and c['capacityTag'] == 'THIN_LIQ' and c['capacityTier'] == 'SMALL_CAP_TIER'
    assert c['capacityNote'] and 'Rs 10.0 Cr' in c['capacityNote']
    assert any(w.startswith('THIN_LIQ') for w in (c['warnings'] or []))
    # the Rs 20 Cr institutional tier stays INSTITUTIONAL with no thin label
    r = Raw(vol=3_000_000); r.bar(100, 104, 106, 103.5, 105.8, 15_000_000)
    c, _, _ = cand(r); assert c['capacityTag'] == 'INSTITUTIONAL' and c['capacityNote'] is None


def test_ep_gap_cap_routes_to_dep():
    r = Raw(); r.bar(100, 112, 114, 111.5, 113.8, 15_000_000)                         # +12% gap
    c, S, A = cand(r)
    assert c['archetype'] == 'dEP' and c['dayCount'] == 1 and c['status'] == 'WATCH' and c['anchors']['kind'] == 'DEP_CAP'
    r = Raw(rng=0.02); r.bar(100, 108.0, 110, 107.5, 109.8, 15_000_000)               # +8% gap but 4 ADR: > 3.5 ADR also routes
    b = r.make(); A, _ = AR.day1_anchors(b, 100); assert AR.classify_day1(A)[0] == 'DEP_CAP'


def test_ep_circuit_locked_non_fno_is_unbuyable_with_day2_note():
    r = Raw(); r.bar(100, 105, 105, 105, 105, 15_000_000)                              # locked at +5% (a 5% band)
    c, S, A = cand(r, ctx=dict(CTX, fno=set()))
    assert c['status'] == 'UNBUYABLE' and 'Day-2 note' in c['why']
    c, _, _ = cand(r, ctx=dict(CTX, fno={'TST'}))                                      # F&O has no bands: buyable path
    assert c['status'] != 'UNBUYABLE'


def test_ep_gap_and_crap_veto_dcr_035():
    r = day1_raw(); r.bar(100, 104, 106, 103.5, 104.4, 15_000_000)                    # DCR 0.36 -> fine ... then 0.35
    c, S, _ = cand(r); assert c['status'] != 'INVALIDATED'
    r.bar(100, 104, 106, 103.5, 104.375, 15_000_000)                                   # DCR 0.35 exactly
    c, S, _ = cand(r); assert c['status'] == 'INVALIDATED' and c['invalidations'][0] == dict(rule='gap_and_crap', hit=True)
    AR.close_out(c); assert c['trigger']['price'] is None and c['R'] is None                    # closed: nothing to act on


# ------------------------------------------------------------------ dEP
def dep_raw(e=100, n=130):
    """Day 1: O 104 H 106 L 103.5 C 105.8, V 8M (RVOL 2.67: no EOD confirmation, so the event stays STALKING), VWAP1 105.0, ADR 2.0, V1 8M."""
    r = Raw(n); r.bar(e, 104, 106, 103.5, 105.8, 8_000_000); return r


def test_dep_a_flag_high_trigger_and_fire():
    r = dep_raw()
    r.bar(101, 105.6, 105.9, 105.2, 105.5, 3_000_000)                                  # day 2: inside day (H<106, L>103.5), 0.2 V1, above VWAP1
    c, S, A = cand(r, i=101)
    assert c['archetype'] == 'dEP' and c['dayCount'] == 2 and c['status'] == 'TRIGGER_READY'
    assert c['trigger']['type'] == 'dEP-A' and c['trigger']['price'] == round(105.9 + AR.TICK, 2)
    assert c['stop']['price'] == round(105.2 * (1 - AR.DEP_A_STOP_BUF), 2)             # flag = day 2 only here
    r.bar(102, 105.7, 106.6, 105.4, 106.3, 6_000_000)                                  # day 3 breaks the flag high
    c, S, A = cand(r, i=102)
    assert S['state'] == 'TRIGGERED' and S['trigType'] == 'dEP-A' and c['status'] == 'WATCH' and c['dayCount'] == 3
    assert S['entry'] == pytest.approx(105.95) and S['stop'] == pytest.approx(105.2 * (1 - AR.DEP_A_STOP_BUF))


def test_dep_a_needs_healthy_digestion():
    for bad in ('vwap', 'depth', 'volume', 'contraction'):
        r = dep_raw()
        if bad == 'vwap': r.bar(101, 105.6, 105.9, 104.8, 104.9, 3_000_000)           # close under VWAP1 105.0 (inside day kept)
        elif bad == 'depth': r.bar(101, 105.6, 105.9, 105.2, 105.5, 3_000_000); r.h[100] = 110.0; r.l[101] = 105.2; r.bar(101, 105.0, 105.9, 100.0, 105.1, 3_000_000)
        elif bad == 'volume': r.bar(101, 105.6, 105.9, 105.2, 105.5, 12_000_000)       # 1.5 V1 and RVOL > 0.85
        else: r.bar(101, 105.6, 107.5, 105.1, 105.5, 3_000_000)                        # range 2.4: not inside, not NR4 (day 1 was 2.5, the others 2.0); no VWAP1 touch either
        c, S, A = cand(r, i=101)
        a = AR.arm_dep(r.make(avg={r.dates[100]: 105.0}), 100, 101, A)['A']
        assert a is not None and a['ready'] is False, bad
        assert c['status'] != 'TRIGGER_READY', bad


def test_dep_b_undercut_reclaim_of_vwap1():
    r = dep_raw()
    r.bar(101, 105.3, 105.7, 104.6, 105.1, 3_000_000)                                  # day 2: drifts down
    r.bar(102, 105.0, 105.2, 104.4, 104.9, 3_000_000)                                  # day 3: undercuts VWAP1 (low 104.4 < 105), closes just under
    r.bar(103, 104.8, 105.9, 104.5, 105.6, 3_000_000)                                  # day 4: reclaims VWAP1, DCR (105.6-104.5)/1.4 = 0.79
    c, S, A = cand(r, i=103)
    b = r.make(avg={r.dates[100]: 105.0})
    arm = AR.arm_dep(b, 100, 103, A)
    assert arm['B'] is not None and arm['B']['ref'] == 'VWAP1' and arm['B']['ready'] is True
    assert arm['B']['price'] == pytest.approx(105.9 + AR.TICK) and arm['B']['stop'] == pytest.approx(104.4 * (1 - AR.DEP_B_STOP_BUF))   # 0.2% under the pullback low
    r.bar(104, 105.7, 106.5, 105.5, 106.3, 4_000_000)                                  # day 5: fires dEP-B with DCR 0.8
    c, S, A = cand(r, i=104)
    assert S['state'] == 'TRIGGERED' and S['trigType'] in ('dEP-B', 'dEP-A')
    r2 = dep_raw()
    r2.bar(101, 105.3, 105.7, 104.6, 105.1, 3_000_000); r2.bar(102, 105.0, 105.2, 104.4, 104.9, 3_000_000); r2.bar(103, 104.8, 105.9, 104.5, 105.6, 3_000_000)
    r2.bar(104, 105.7, 106.5, 105.5, 105.7, 4_000_000)                                 # breaks the level but DCR (105.7-105.5)/1 = 0.2 < 0.6: dEP-B does not fire
    b2 = r2.make(avg={r2.dates[100]: 105.0}); A2, _ = AR.day1_anchors(b2, 100)
    S2 = AR.replay_event(b2, 100, 104, A2, 'EP', CTX)
    assert S2['trigType'] != 'dEP-B'


def inv_state(r, i):
    b = r.make(avg={r.dates[100]: 105.0}); A, _ = AR.day1_anchors(b, 100); kind, _ = AR.classify_day1(A)
    return AR.replay_event(b, 100, i, A, kind, CTX)


def test_invalidation_1_gap_and_crap():
    r = day1_raw(); r.bar(100, 104, 106, 103.5, 103.6, 15_000_000)                    # DCR 0.04
    S = inv_state(r, 100); assert S['state'] == 'INVALIDATED' and S['inv']['crap'] and S['transitions'][-1]['why'].startswith('gap and crap')
    r = day1_raw(); r.bar(100, 108.5, 109, 104.5, 106.0, 15_000_000)                  # DCR 0.33, also closed 2.5 under the open (> 1 ADR) on 5x volume
    assert inv_state(r, 100)['state'] == 'INVALIDATED'


def test_invalidation_2_day2_dump():
    r = dep_raw(); r.bar(100, 104, 106, 100.5, 105.8, 8_000_000)
    r.bar(101, 105.0, 105.2, 102.9, 103.0, 7_000_000)                                  # V2 0.875 V1, DCR 0.04, drop 2.8 > 2.4 (1.2 ADR)
    S = inv_state(r, 101); assert S['state'] == 'INVALIDATED' and S['inv']['dump'] and S['transitions'][-1]['why'] == 'day2_dump'
    r.bar(101, 105.0, 105.2, 102.9, 103.0, 6_300_000)                                  # V2 0.79 V1: not a dump (and 1 close under VWAP1 - 0.5 ADR is not enough)
    S = inv_state(r, 101); assert S['state'] != 'INVALIDATED'


def test_invalidation_3_two_closes_below_vwap1_minus_half_adr():
    r = dep_raw(); r.bar(100, 104, 106, 100.5, 105.8, 8_000_000)                      # VWAP1 105 - 0.5 x 2 = 104
    r.bar(101, 105.0, 105.1, 103.2, 103.5, 3_000_000)
    assert inv_state(r, 101)['state'] != 'INVALIDATED'                                 # one close
    r.bar(102, 103.6, 103.8, 103.0, 103.4, 3_000_000)
    S = inv_state(r, 102); assert S['state'] == 'INVALIDATED' and S['transitions'][-1]['why'] == 'two_closes_below_vwap1_minus_half_adr'
    r.bar(102, 103.6, 105.6, 103.0, 105.2, 3_000_000)                                  # a recovery in between resets the count
    r.bar(103, 105.0, 105.1, 103.2, 103.5, 3_000_000)
    assert inv_state(r, 103)['state'] != 'INVALIDATED'


def test_invalidation_4_l1_kill_switch():
    r = dep_raw(); r.bar(101, 105.6, 105.9, 103.4, 105.5, 3_000_000)                  # low 103.4 > 103.5 x 0.9985 = 103.34: still alive
    assert inv_state(r, 101)['state'] != 'INVALIDATED'
    r.bar(101, 105.6, 105.9, 103.3, 105.5, 3_000_000)                                  # trades under L1 - 0.15%
    S = inv_state(r, 101); assert S['state'] == 'INVALIDATED' and S['transitions'][-1]['why'] == 'l1_kill_switch'
    c, _, _ = cand(r, i=101); assert c['status'] == 'INVALIDATED' and any(x['rule'] == 'l1_kill_switch' and x['hit'] for x in c['invalidations'])


def test_dep_expires_on_day_9_and_stays_visible_then_hides():
    r = dep_raw()
    for k in range(101, 130): r.bar(k, 105.6, 105.9, 105.2, 105.5, 3_000_000)
    S = inv_state(r, 107)                                                                # day 8
    assert S['state'] == 'STALKING'
    S = inv_state(r, 108)                                                                # day 9
    assert S['state'] == 'EXPIRED' and S['transitions'][-1]['why'].startswith('day 9')
    c, _, _ = cand(r, i=108); assert c['status'] == 'EXPIRED' and c['dayCount'] == 9
    c, _, _ = cand(r, i=113); assert c is None                                           # day 14 > EVENT_VISIBLE_DAYS (12)


def test_trigger_cannot_fire_on_day_9_even_if_armed_on_day_8():
    r = dep_raw()
    for k in range(101, 108): r.bar(k, 105.6, 105.9, 105.2, 105.5, 3_000_000)         # days 2-8 quiet, no break
    r.bar(108, 105.7, 107.0, 105.4, 106.9, 6_000_000)                                  # day 9 break
    S = inv_state(r, 108); assert S['state'] == 'EXPIRED' and S['trigType'] is None


# ------------------------------------------------------------------ day counters: After vs During, weekends, holidays
CAL = ['2026-10-12', '2026-10-13', '2026-10-14', '2026-10-15', '2026-10-16', '2026-10-19', '2026-10-21', '2026-10-22', '2026-10-23']   # 10-20 is an NSE holiday


def test_day_counter_after_vs_during_filing():
    last = len(CAL) - 1
    day = lambda f, t: AR.event_anchor(CAL, f, t)
    assert day('2026-10-13', 'During') == 1 and day('2026-10-13', 'After') == 2     # During: same session; After: next session
    assert day('2026-10-16', 'After') == 5 and day('2026-10-16', 'During') == 4     # Friday filing: After -> Monday
    assert day('2026-10-19', 'After') == 6                                          # Monday After -> Wednesday (Tuesday is a holiday)
    assert day('2026-10-20', 'Holiday') == 6 and day('2026-10-20', 'During') == 6   # a filing on the holiday itself reacts at the next session
    assert day('2026-10-23', 'After') is None                                       # Day 1 has not happened yet
    assert day('2026-10-13', 'Whenever') is None and day(None, 'After') is None
    # day count at the last session = idx - day1 + 1 (Day 1 is day 1)
    assert last - day('2026-10-13', 'During') + 1 == 8 and last - day('2026-10-13', 'After') + 1 == 7
    # the local copy and the footprint_build function agree on every case
    for f in CAL + ['2026-10-17', '2026-10-20', '2026-10-24']:
        for t in ('After', 'During', 'Holiday', 'Pre', None):
            assert AR._event_anchor_local(CAL, f, t) == AR.event_anchor(CAL, f, t)


# ------------------------------------------------------------------ EP_SPRING
def spring_raw():
    r = Raw(); r.bar(100, 96.0, 97.0, 95.0, 96.5 + 0.0, 12_000_000)                    # gap -4%, DCR 0.75, green (close > open), RVOL 4
    return r


def test_ep_spring_trigger_and_gates():
    r = Raw(); r.bar(100, 96.0, 97.0, 95.0, 96.6, 12_000_000)                          # DCR 0.8
    c, S, A = cand(r)
    assert c['archetype'] == 'EP_SPRING' and c['status'] == 'TRIGGER_READY' and c['trigger']['type'] == 'SPRING_BREAK' and c['trigger']['price'] == 97.05
    assert c['stop']['price'] == round(95.0 * (1 - AR.SPRING_STOP_BUF), 2)
    for bad in (dict(o=94.0, h=95.0, l=93.0, c=94.6),                                    # gap -6%: outside -3..-5
                dict(o=96.0, h=97.0, l=95.0, c=96.0 - 0.1),                              # red close
                dict(o=96.0, h=97.0, l=95.0, c=96.4)):                                   # DCR 0.70 < 0.75
        r = Raw(); r.bar(100, bad['o'], bad['h'], bad['l'], bad['c'], 12_000_000)
        b = r.make(); A, _ = AR.day1_anchors(b, 100); assert AR.classify_day1(A)[0] != 'SPRING'
    r = Raw(); r.bar(100, 96.0, 97.0, 95.0, 96.6, 7_500_000)                           # RVOL exactly 2.5: must be strictly greater
    b = r.make(); A, _ = AR.day1_anchors(b, 100); assert AR.classify_day1(A)[0] != 'SPRING'


def test_ep_spring_fires_expires_and_invalidates():
    base = lambda: Raw().bar(100, 96.0, 97.0, 95.0, 96.6, 12_000_000)
    r = base(); r.bar(101, 96.8, 97.6, 96.5, 97.4, 5_000_000)                          # breaks 97.05
    S = ep_event(r, i=101)[3]; assert S['state'] == 'TRIGGERED' and S['trigType'] == 'SPRING_BREAK'
    r = base(); r.bar(101, 96.4, 96.8, 94.7, 95.0, 5_000_000)                          # undercuts the spring low first
    S = ep_event(r, i=101)[3]; assert S['state'] == 'INVALIDATED' and S['inv']['springLow']
    r = base()
    for k in range(101, 107): r.bar(k, 96.4, 96.8, 95.6, 96.2, 3_000_000)
    S = ep_event(r, i=106)[3]; assert S['state'] == 'EXPIRED'


# ------------------------------------------------------------------ UR_PULLBACK (Model 3)
def ur_raw(n=150, vdu_vol=1_000_000, reclaim=(135.5, 137.4, 134.4, 137.2), room_shrink=False):
    """Uptrend (+0.3%/day, rising SMA50, EMA21 under price), a sharp 5-day extension, then a 3-session pullback to the EMA21 with a dry-up day and a reclaim bar."""
    r = Raw(n, price=100.0, rng=0.02, vol=3_000_000)
    c = 100.0
    for k in range(n):
        c = c * (1.003 if k < 110 else 1.012 if k < 116 else 1.0)
        r.o[k] = r.c[k] = c; r.h[k] = c * 1.01; r.l[k] = c * 0.99
    return r


def ur_prepare():
    r = ur_raw(); k = 116
    peak = r.c[115]
    # pullback sessions 116..118 (the last two undercut the EMA21), reclaim bar 119
    levels = [peak * 0.965, peak * 0.935, peak * 0.92]
    for j, lv in enumerate(levels):
        prev = r.c[k + j - 1]
        r.bar(k + j, prev, prev * 1.002, lv * 0.995, lv, 3_000_000 if j != 1 else 1_000_000)   # day 2 of the pullback dries up
    return r, k + 3


def test_ur_model3_signal_and_each_condition():
    r, kr = ur_prepare()
    b0 = r.make()
    # reclaim bar: closes back above EMA21, strong close, up-bar
    ema = b0.ema21[kr - 1]
    prev = r.c[kr - 1]
    close = ema * 1.015; low = min(prev, close) * 0.995; high = close * 1.003
    r.bar(kr, prev, high, low, close, 3_000_000)
    b = r.make(); s = AR.ur_signal(b, kr)
    assert s is not None
    if not s['ok']: pytest.fail(f'fixture does not produce a signal: {s["fails"]} {s}')
    assert s['run'] >= 2 and s['vdu'] and s['dcr'] >= AR.UR_RECLAIM_DCR and s['roomR'] >= AR.UR_MIN_ROOM_R and s['entry'] == pytest.approx(close)
    assert s['stop'] == pytest.approx(min(r.l[kr - 3:kr + 1]) * (1 - AR.UR_STOP_BUF))
    # remove the VDU day
    r2 = copy.deepcopy(r); r2.v[kr - 2] = 3_000_000; s2 = AR.ur_signal(r2.make(), kr); assert not s2['ok'] and any('dry-up' in f for f in s2['fails'])
    # weak close (DCR < 0.58)
    r3 = copy.deepcopy(r); r3.bar(kr, prev, close * 1.02, low, close * 0.999 - 0.0, 3_000_000); r3.c[kr] = low + 0.40 * (r3.h[kr] - low)
    s3 = AR.ur_signal(r3.make(), kr); assert not s3['ok'] and s3['dcr'] < AR.UR_RECLAIM_DCR
    # no 2-session touch: lift the lows of the two sessions before the reclaim bar above both averages
    r4 = copy.deepcopy(r)
    for j in (kr - 2, kr - 1): r4.l[j] = r4.c[j] = r4.o[j] = r4.h[j] = r4.c[j] * 1.08
    s4 = AR.ur_signal(r4.make(), kr); assert s4 is None or not s4['ok']
    # a down-bar
    r5 = copy.deepcopy(r); r5.bar(kr, prev * 1.01, prev * 1.012, prev * 0.98, prev * 0.99, 3_000_000); s5 = AR.ur_signal(r5.make(), kr); assert not s5['ok'] and 'not an up-bar' in s5['fails']
    # room under 1.2R: the prior 20-day high is only just above the entry
    r6 = copy.deepcopy(r)
    for j in range(kr - 20, kr): r6.h[j] = min(r6.h[j], close * 1.01)
    s6 = AR.ur_signal(r6.make(), kr); assert not s6['ok'] and any('room' in f or '20-day high' in f for f in s6['fails'])
    # trend filter: close under a falling SMA50 gives no signal at all
    r7 = copy.deepcopy(r)
    for j in range(40, kr - 1): r7.o[j] = r7.c[j] = r7.c[j] * 2.0; r7.h[j] *= 2.0; r7.l[j] *= 2.0
    assert AR.ur_signal(r7.make(), kr) is None


def ur_with_signal():
    r, kr = ur_prepare(); b0 = r.make(); ema = b0.ema21[kr - 1]; prev = r.c[kr - 1]
    close = ema * 1.015; r.bar(kr, prev, close * 1.003, min(prev, close) * 0.995, close, 3_000_000)
    return r, kr


def test_ur_state_machine_triggered_stop_shakeout_and_reentry():
    r, kr = ur_with_signal()
    r.v[kr] = 1_000_000.0                                                              # the dry-up day sits on the reclaim bar, not inside a later pullback
    s = AR.ur_signal(r.make(), kr); assert s['ok']
    for k in range(kr + 1, kr + 4):                                                    # quiet drift up
        r.bar(k, r.c[kr] * 1.001, r.c[kr] * 1.006, r.c[kr] * 0.998, r.c[kr] * 1.002, 3_000_000)
    b = r.make(); c = AR.ur_candidates(b, kr, CTX)
    assert c['status'] == 'TRIGGER_READY' and c['state'] == 'STALKING' and c['trigger']['type'] == 'RECLAIM_CLOSE' and c['dayCount'] == 1
    c = AR.ur_candidates(b, kr + 1, CTX); assert c['state'] == 'TRIGGERED' and c['status'] == 'WATCH'
    # stop hit before +1R -> SHAKEOUT_WATCH
    stop = s['stop']
    r.bar(kr + 1, r.c[kr], r.c[kr] * 1.002, stop * 0.99, stop * 1.002, 3_000_000)
    b = r.make(); c = AR.ur_candidates(b, kr + 1, CTX)
    assert c['state'] == 'SHAKEOUT_WATCH' and c['status'] == 'WATCH' and c['transitions'][-1]['to'] == 'SHAKEOUT_WATCH'
    # re-entry: a dry-up day then a reclaim bar back above EMA21 with DCR >= 0.58 -> TRIGGER_READY, one re-entry only
    ema = b.ema21[kr + 3]
    r.bar(kr + 2, stop * 1.002, stop * 1.01, stop * 0.998, stop * 1.006, 1_000_000)
    prevc = r.c[kr + 2]; ec = max(ema, prevc) * 1.01
    r.bar(kr + 3, prevc, ec * 1.002, prevc * 0.999, ec, 3_000_000)
    b = r.make(); c = AR.ur_candidates(b, kr + 3, CTX)
    assert c['state'] == 'SHAKEOUT_WATCH' and c['status'] == 'TRIGGER_READY' and c['trigger']['type'] == 'SHAKEOUT_REENTRY'
    S = AR.new_track('UR_PULLBACK', 'TST', 'x', 'x'); AR.ur_replay(b, kr, kr + 3, S, s)
    r.bar(kr + 4, ec, ec * 1.003, ec * 0.999, ec * 1.001, 3_000_000)
    b = r.make(); S = AR.new_track('UR_PULLBACK', 'TST', 'x', 'x'); AR.ur_replay(b, kr, kr + 4, S, s)
    assert S['state'] == 'TRIGGERED' and S['reentries'] == 1
    r.bar(kr + 5, ec, ec * 1.001, S['stop'] * 0.99, S['stop'] * 0.995, 3_000_000)
    b = r.make(); S = AR.new_track('UR_PULLBACK', 'TST', 'x', 'x'); AR.ur_replay(b, kr, kr + 5, S, s)
    assert S['state'] == 'INVALIDATED' and S['transitions'][-1]['why'].startswith('second stop-out')


def test_ur_stalker_and_expiry():
    r, kr = ur_prepare()
    b = r.make(); c = AR.ur_candidates(b, kr - 1, CTX)
    assert c is not None and c['status'] in ('STALK', 'WATCH') and c['state'] == 'STALKING' and c['trigger']['type'] == 'RECLAIM_CLOSE'
    s_r, kr2 = ur_with_signal(); s = AR.ur_signal(s_r.make(), kr2)
    for k in range(kr2 + 1, kr2 + 1 + AR.MAX_TRADE_SESSIONS + 3):
        if k < s_r.make().n: s_r.bar(k, s_r.c[kr2], s_r.c[kr2] * 1.004, s_r.c[kr2] * 0.999, s_r.c[kr2] * 1.002, 3_000_000)
    b = s_r.make(); S = AR.new_track('UR_PULLBACK', 'TST', 'x', 'x'); AR.ur_replay(b, kr2, min(b.n - 1, kr2 + AR.MAX_TRADE_SESSIONS + 2), S, s)
    assert S['state'] == 'EXPIRED' and S['transitions'][-1]['why'] == 'hypothetical trade window over' and [t['to'] for t in S['transitions']] == ['TRIGGERED', 'EXPIRED']


# ------------------------------------------------------------------ STRETCH_SNAPBACK
def snap_raw(n=270):
    r = Raw(n, price=100.0, rng=0.02, vol=3_000_000); c = 100.0
    for k in range(n):
        c = c * (1.003 if k < n - 5 else 1.0)
        r.o[k] = r.c[k] = c; r.h[k] = c * 1.01; r.l[k] = c * 0.99
    return r


def snap_drop(r, drop=0.14, n=270):
    """Five straight down sessions ending at index n-1, `drop` in total, then (from the caller) whatever follows."""
    k = n - 1; top = r.c[k - 5]
    for j in range(5):
        kk = n - 5 + j; c = top * (1 - drop * (j + 1) / 5); prev = r.c[kk - 1]
        r.bar(kk, prev, max(prev, c) * 1.002, min(prev, c) * 0.995, c, 4_000_000)
    return r


def test_snapback_signal_flush_block_and_lifecycle():
    r = snap_drop(snap_raw()); k = 269; b = r.make()
    s = AR.snap_signal(b, k)
    assert s['hit'] and s['stretchAdr'] >= AR.SNAP_STRETCH_ADR and s['target'] == pytest.approx(b.ema21[k])
    rb = {b.dates[k]: 'NORMAL'}
    c = AR.snap_candidate(b, k, CTX, rb)
    assert c['status'] == 'TRIGGER_READY' and c['trigger']['type'] == 'SNAPBACK_CLOSE' and c['exitPlan']['tranches'][0]['level'] == pytest.approx(round(s['target'], 2), abs=0.01)
    c = AR.snap_candidate(b, k, CTX, {d: 'FLUSH' for d in b.dates[255:]})
    assert c['status'] == 'WATCH' and c['blocked'] and 'FLUSH' in c['why']
    # not stretched enough: a shallow dip is no signal
    r2 = snap_drop(snap_raw(), drop=0.04); assert not AR.snap_signal(r2.make(), k)['hit']
    # trend filter: below both rising averages gives no hit
    r3 = snap_raw()
    for j in range(100, 265): r3.o[j] = r3.c[j] = r3.h[j] = r3.l[j] = 400.0 if j < 200 else 40.0
    snap_drop(r3); assert not (AR.snap_signal(r3.make(), k) or {}).get('hit')
    # lifecycle: later the target is touched -> EXPIRED; or the stop -> INVALIDATED
    r4 = snap_drop(snap_raw(n=275), n=270)
    for kk in range(270, 275): r4.bar(kk, r4.c[269], r4.c[269] * 1.002, r4.c[269] * 0.999, r4.c[269] * 1.001, 3_000_000)
    b4 = r4.make(); sig = AR.snap_signal(b4, 269); S = AR.new_track('STRETCH_SNAPBACK', 'TST', 'x', 'x'); AR.snap_replay(b4, 269, 274, S, sig)
    assert S['state'] == 'TRIGGERED'
    r4.bar(272, r4.c[269], sig['target'] * 1.001, r4.c[269] * 0.999, r4.c[269] * 1.002, 3_000_000)
    S = AR.new_track('STRETCH_SNAPBACK', 'TST', 'x', 'x'); AR.snap_replay(r4.make(), 269, 274, S, sig); assert S['state'] == 'EXPIRED' and 'target' in S['transitions'][-1]['why']
    r5 = snap_drop(snap_raw(n=275), n=270)
    for kk in range(270, 275): r5.bar(kk, r5.c[269], r5.c[269] * 1.002, r5.c[269] * 0.999, r5.c[269] * 1.001, 3_000_000)
    r5.bar(271, r5.c[269], r5.c[269], sig['stop'] * 0.99, sig['stop'] * 0.995, 3_000_000)
    S = AR.new_track('STRETCH_SNAPBACK', 'TST', 'x', 'x'); AR.snap_replay(r5.make(), 269, 274, S, sig); assert S['state'] == 'INVALIDATED'


# ------------------------------------------------------------------ IPO lifecycle
def test_ipo_window_boundaries():
    W = lambda d: AR.ipo_windows(d)
    assert W(14) == [] and W(15) == ['CLEAN'] and AR.ipo_window(14) == 'PRE_WINDOW'
    assert W(24) == ['CLEAN'] and W(25) == ['ANCHOR_UNLOCK_WATCH', 'CLEAN'] and W(35) == ['ANCHOR_UNLOCK_WATCH', 'CLEAN'] and W(36) == ['CLEAN']
    assert W(75) == ['CLEAN'] and W(76) == [] and AR.ipo_window(76) == 'BETWEEN_WINDOWS' and AR.ipo_window(84) == 'BETWEEN_WINDOWS'
    assert W(85) == ['ANCHOR_UNLOCK_WATCH'] and W(94) == ['ANCHOR_UNLOCK_WATCH']
    assert W(95) == ['ANCHOR_UNLOCK_WATCH', 'CLEAN'] and AR.ipo_window(95) == 'ANCHOR_UNLOCK_WATCH' and W(96) == ['CLEAN']
    assert W(150) == ['CLEAN'] and W(151) == [] and AR.ipo_window(159) == 'BETWEEN_WINDOWS'
    assert W(159) == [] and W(160) == ['PRE_IPO_CLIFF_BLACKOUT'] and W(195) == ['PRE_IPO_CLIFF_BLACKOUT'] and W(196) == []
    assert AR.ipo_window(196) == 'PAST_LIFECYCLE' and AR.ipo_window(160) == 'PRE_IPO_CLIFF_BLACKOUT'


def test_lockin_state_carries_provenance():
    ls = AR.lockin_state(40)
    assert ls['provenance'] == 'SEBI lock-in summary UNVERIFIED pending owner check, not legal advice'
    assert [e['state'] for e in ls['events']] == ['passed', 'upcoming', 'upcoming'] and ls['next'] == 'anchor_90d' and ls['events'][1]['daysTo'] == 50


def ipo_raw(listed='2026-05-04', n=45, vol=2_000_000):
    """Business-day bars from the listing day (index 0)."""
    dates = pd.bdate_range(start=listed, periods=n).strftime('%Y-%m-%d').tolist()
    r = Raw(dates=dates, price=100.0, rng=0.03, vol=vol)
    return r


def ipo_bars(r, avg_px=None):
    avg = {d: (avg_px if avg_px is not None else r.c[i]) for i, d in enumerate(r.dates)}
    return r.make(avg=avg)


def test_ipo_listing_avwap_exact_and_above_below():
    r = ipo_raw(n=20); b = ipo_bars(r)
    for k in range(20):
        b.avg[b.dates[k]] = 100.0 + k; b.v[k] = 1_000_000.0 * (1 + (k % 3))
    av = AR.avwap_series(b, 0, 19)
    num = sum((100.0 + k) * b.v[k] for k in range(20)); den = sum(b.v[:20])
    assert av[19] == pytest.approx(num / den)
    assert AR.avwap_series(Raw(n=5).make(), 0, 4) is None                                   # no AVG_PRICE: fail closed
    i = 19
    c = AR.ipo_candidate(b, '2026-05-04', i, CTX)
    assert c['anchors']['listingAvwap'] == round(num / den, 2) and c['anchors']['aboveListingAvwap'] == bool(b.c[i] > av[i])
    assert c['lockinState']['provenance'].startswith('SEBI lock-in summary UNVERIFIED')


def test_ipo_status_by_window_and_blackout():
    r = ipo_raw(n=200)
    for k in range(len(r.dates)):                                                           # steady uptrend: always above the listing-day AVWAP
        r.o[k] = r.c[k] = 100.0 + 0.3 * k; r.h[k] = r.c[k] * 1.01; r.l[k] = r.c[k] * 0.99
    b = ipo_bars(r)
    for k in range(len(b.dates)): b.avg[b.dates[k]] = r.c[k]
    by_day = {}
    for i in range(len(b.dates)):
        d = (pd.Timestamp(b.dates[i]) - pd.Timestamp('2026-05-04')).days
        c = AR.ipo_candidate(b, '2026-05-04', i, CTX)
        if c: by_day[d] = c
    assert by_day[10]['status'] == 'WATCH' and by_day[10]['window'] == 'PRE_WINDOW'
    ok_clean = [c for d, c in by_day.items() if 15 <= d <= 75 and not (25 <= d <= 35)]
    assert ok_clean and all(c['status'] == 'STALK' for c in ok_clean)
    anch = [c for d, c in by_day.items() if 25 <= d <= 35 or 85 <= d <= 95]
    assert anch and all(c['status'] in ('WATCH', 'TRIGGER_READY') and c['window'] == 'ANCHOR_UNLOCK_WATCH' for c in anch)
    black = [c for d, c in by_day.items() if 160 <= d <= 195]
    assert black and all(c['status'] == 'UNBUYABLE' and 'blackout' in c['why'] for c in black)
    assert all(c['status'] == 'EXPIRED' for d, c in by_day.items() if d > 195)
    assert [d for d in by_day if d > 195 + AR.IPO_EXPIRED_VISIBLE_DAYS] == []


def test_ipo_day_31_35_absorption_reclaim_trigger():
    r = ipo_raw(n=45)
    for k in range(45):
        r.o[k] = r.c[k] = 100.0 + 0.1 * k; r.h[k] = r.c[k] * 1.01; r.l[k] = r.c[k] * 0.99
    # the session on calendar day 33 (2026-06-06 is a Saturday; use the first session in 31..35) undercuts the prior 3-day low and reclaims
    cal = {d: (pd.Timestamp(d) - pd.Timestamp('2026-05-04')).days for d in r.dates}
    j = next(k for k, d in enumerate(r.dates) if 31 <= cal[d] <= 35)
    pl = min(r.l[j - 3:j])
    r.bar(j, r.c[j - 1], pl * 1.02 + 2, pl * 0.98, pl * 1.015 + 0.0, 3_000_000)
    r.c[j] = r.l[j] + 0.8 * (r.h[j] - r.l[j])
    b = ipo_bars(r)
    for k in range(45): b.avg[b.dates[k]] = 95.0                                          # listing AVWAP 95: well under price
    c = AR.ipo_candidate(b, '2026-05-04', j, CTX)
    assert c['status'] == 'TRIGGER_READY' and c['trigger']['type'] == 'ABSORB_RECLAIM_BREAK' and c['trigger']['price'] == round(r.h[j] + AR.TICK, 2)
    # outside day 31-35 the same bar shape is not the trigger
    r2 = copy.deepcopy(r); r2.dates = list(r.dates)
    jj = next(k for k, d in enumerate(r.dates) if cal[d] > 36)
    pl2 = min(r2.l[jj - 3:jj]); r2.bar(jj, r2.c[jj - 1], pl2 * 1.02 + 2, pl2 * 0.98, pl2 * 1.015)
    r2.c[jj] = r2.l[jj] + 0.8 * (r2.h[jj] - r2.l[jj]); b2 = ipo_bars(r2)
    for k in range(45): b2.avg[b2.dates[k]] = 95.0
    assert AR.ipo_candidate(b2, '2026-05-04', jj, CTX)['trigger']['type'] != 'ABSORB_RECLAIM_BREAK'
    # closing under the listing-day low invalidates for good
    r3 = ipo_raw(n=30)
    for k in range(30): r3.o[k] = r3.c[k] = 100.0; r3.h[k] = 103.0; r3.l[k] = 97.0
    r3.bar(20, 99, 99.5, 90.0, 92.0, 2_000_000)
    c3 = AR.ipo_candidate(ipo_bars(r3), '2026-05-04', 29, CTX)
    assert c3['status'] == 'INVALIDATED' and c3['invalidations'][0] == dict(rule='closed_under_listing_day_low', hit=True) and c3['transitions'][-1]['date'] == r3.dates[20]


# ------------------------------------------------------------------ dual-mode ruler and the regime-adaptive rule of thirds
def test_dual_mode_matches_the_playbook_example():
    n = 60; h = [280.0] * n; l = [279.0] * n
    for k in range(20, 25): h[k] = 290.0
    h[25] = 298.0
    for k in range(26, 31): h[k] = 290.0
    b = AR.Bars('TST', bdays(n), [285.0] * n, h, l, [286.0] * n, [1e6] * n)
    d = AR.dual_mode(b, n - 1, (289.0, 285.5), (294.0, 286.5))
    assert d['reclaimMode']['firstSupplyR'] == 2.57 and d['breakoutMode']['firstSupplyR'] == 0.53
    assert d['verdict'] == 'Reclaim +2.6R vs breakout +0.5R: breakout chases into supply'
    d = AR.dual_mode(b, n - 1, (289.0, 285.5), (289.5, 287.5))
    assert 'both modes have room' in d['verdict'] or 'cramped' in d['verdict'] or 'neither' in d['verdict']
    d = AR.dual_mode(b, n - 1, None, (294.0, 286.5)); assert d['reclaimMode']['risk'] is None and 'not computable' in d['verdict']


def test_exit_mode_switch_at_breadth_line():
    assert AR.exit_mode(49.9)[0] == 'CHOPPY' and AR.exit_mode(50.0)[0] == 'EXPANDING' and AR.exit_mode(50.1)[0] == 'EXPANDING'
    m, basis = AR.exit_mode(None); assert m == 'CHOPPY' and 'unavailable' in basis


def test_rule_of_thirds_choppy_vs_expanding():
    r = Raw(130); b = r.make('TST')
    k = 129; entry, stop, supply = 100.0, 96.0, 103.0                                        # 1R = 4; first supply 3 above entry
    LEG = dict(exit_version='legacy_be1r')                                                  # the default is now the polymorphic plan (owner ruling)
    ch = AR.exit_plan(b, k, entry, stop, supply, dict(CTX, **LEG, breadth=30.0, rsq={'TST': {'stretchPct': 85.0}}))
    assert ch['mode'] == 'CHOPPY' and ch['tested'] is False
    t1, t2, t3 = ch['tranches']
    assert t1['size'] == '1/3' and t1['level'] == 103.0 and 'breakeven' in t1['then']      # first supply is nearer than +1R
    assert t2['level'] == pytest.approx(round(b.ema21[k] + 2 * AR.adr_abs(b, k), 2), abs=0.01) and t2['ownStretchPct'] == 85.0 and t2['ownStretchHit'] is True
    assert t3['at'].startswith('trail under EMA10') and t3['level'] == pytest.approx(round(b.ema10[k], 2), abs=0.01)
    ch2 = AR.exit_plan(b, k, entry, stop, None, dict(CTX, **LEG, breadth=30.0)); assert ch2['tranches'][0]['level'] == 104.0     # no supply: +1R
    ex = AR.exit_plan(b, k, entry, stop, supply, dict(CTX, **LEG, breadth=62.0))
    assert ex['mode'] == 'EXPANDING' and ex['tranches'][0]['level'] == 108.0 and ex['tranches'][1]['at'] == 'trail under EMA21 on closes'
    assert len(ex['tranches']) == 2 and 'T1: 1/3 at +2R' in ex['rule']


# ------------------------------------------------------------------ state machine + persistence
def test_state_merge_terminal_sticks_and_transitions_union(tmp_path):
    c = dict(archetype='dEP', s='X', state='TRIGGERED', dayCount=4, status='WATCH', firstSeen='2026-10-12', anchors=dict(day1='2026-10-12'),
             transitions=[dict(date='2026-10-15', **{'from': 'STALKING'}, to='TRIGGERED', why='dEP-A fired')])
    old = dict(archetype='dEP', s='X', anchor='2026-10-12', state='INVALIDATED', firstSeen='2026-10-12', transitions=[dict(date='2026-10-16', **{'from': 'TRIGGERED'}, to='INVALIDATED', why='stop hit')])
    e = AR.merge_entry(old, c, '2026-10-19')
    assert e['state'] == 'INVALIDATED'                                                       # a dead setup is never resurrected
    assert [t['to'] for t in e['transitions']] == ['TRIGGERED', 'INVALIDATED'] and e['firstSeen'] == '2026-10-12'
    assert AR.merge_entry(None, c, '2026-10-19')['state'] == 'TRIGGERED'
    p = str(tmp_path / 's.json'); AR.save_state(dict(schema=1, session='2026-10-19', updated='x', entries={'k': e}), p)
    assert AR.load_state(p)['entries']['k']['transitions'] == e['transitions'] and AR.load_state(str(tmp_path / 'none.json'))['entries'] == {}


def frames_for(n=120, syms=('EVT', 'AAA', 'BBB'), e=110, v1=8_000_000):
    dates = bdays(n); out = {k: {} for k in ('open', 'high', 'low', 'close', 'volume', 'turnover_lacs')}
    for s in syms:
        r = Raw(n, price=100.0 + (3 if s == 'AAA' else 0), vol=3_000_000)
        if s == 'EVT':
            r.bar(e, 104, 106, 103.5, 105.8, v1)
            for k in range(e + 1, n): r.bar(k, 105.6, 105.9, 105.2, 105.5, 3_000_000)
        for key, arr in (('open', r.o), ('high', r.h), ('low', r.l), ('close', r.c), ('volume', r.v)): out[key][s] = arr
        out['turnover_lacs'][s] = [v * c / 1e5 for v, c in zip(r.v, r.c)]
    return {k: pd.DataFrame(v, index=dates) for k, v in out.items()}, dates


class AvgStub:
    def __init__(self, dates, e): self.d = {dates[e]: 105.0}
    def fill(self, b, lo, hi):
        for k in range(max(0, lo), min(hi, b.n - 1) + 1):
            if b.dates[k] in self.d and b.sym == 'EVT': b.avg[b.dates[k]] = self.d[b.dates[k]]


KW = dict(regime=dict(state='NORMAL', daysSinceFlush=None, label='NORMAL', asof=None, context=dict(breadthAbove50Pct=40.0, breadthSlope10d=0.0, idxVs50dma='above')),
          regime_by_date={}, rsq={'meta': {}, 'stocks': {}}, fno=set(), ipo={'items': []})


def test_state_persistence_day_counter_survives_when_feed_row_is_gone(tmp_path):
    fr, dates = frames_for(); e = 110
    row = {'EVT': dict(symbol='EVT', filing_day=dates[e - 1], timing='After')}
    sp, out = str(tmp_path / 'state.json'), str(tmp_path / 'out.json')
    d1 = AR.build(dates[e + 1], out, state_path=sp, frames=fr, results=row, avg_source=AvgStub(dates, e), now='t1', **KW)
    ev = [c for c in d1['candidates'] if c['s'] == 'EVT']
    assert len(ev) == 1 and ev[0]['dayCount'] == 2 and d1['statePersisted'] is True
    st = AR.load_state(sp); assert any(v['s'] == 'EVT' and v['day1'] == dates[e] for v in st['entries'].values())
    # next session, the feed row has rotated away: the persisted anchor keeps the counter alive
    d2 = AR.build(dates[e + 2], out, state_path=sp, frames=fr, results={}, avg_source=AvgStub(dates, e), now='t2', **KW)
    ev2 = [c for c in d2['candidates'] if c['s'] == 'EVT']
    assert len(ev2) == 1 and ev2[0]['dayCount'] == 3
    # control: with no state file the same call finds nothing
    d3 = AR.build(dates[e + 2], out, state_path=str(tmp_path / 'fresh.json'), frames=fr, results={}, avg_source=AvgStub(dates, e), now='t3', **KW)
    assert not [c for c in d3['candidates'] if c['s'] == 'EVT']
    # running an OLDER session never rewinds the state file
    before = AR.load_state(sp)['session']
    d4 = AR.build(dates[e + 1], out, state_path=sp, frames=fr, results=row, avg_source=AvgStub(dates, e), now='t4', **KW)
    assert d4['statePersisted'] is False and AR.load_state(sp)['session'] == before
    # dEP expires on day 9: the entry is still listed (EXPIRED) and the state records the transition date
    d5 = AR.build(dates[e + 8], out, state_path=sp, frames=fr, results={}, avg_source=AvgStub(dates, e), now='t5', **KW)
    ev5 = [c for c in d5['candidates'] if c['s'] == 'EVT'][0]
    assert ev5['dayCount'] == 9 and ev5['status'] == 'EXPIRED'
    assert [t for t in AR.load_state(sp)['entries'][f'EV|EVT|{dates[e]}']['transitions'] if t['to'] == 'EXPIRED'][0]['date'] == dates[e + 8]


def test_output_shape_counts_defs_and_no_act(tmp_path):
    fr, dates = frames_for(v1=15_000_000); e = 110
    row = {'EVT': dict(symbol='EVT', filing_day=dates[e - 1], timing='After')}
    out = str(tmp_path / 'o.json')
    d = AR.build(dates[e], out, state_path=str(tmp_path / 's.json'), frames=fr, results=row, avg_source=AvgStub(dates, e), now='n', **KW)
    on_disk = json.load(open(out, encoding='utf-8'))
    assert on_disk['session'] == dates[e] and set(('schema', 'session', 'generated', 'regime', 'counts', 'defs', 'candidates')) <= set(on_disk)
    assert set(on_disk['defs']) == set(AR.ARCHETYPES) and set(on_disk['counts']) == set(AR.ARCHETYPES)
    assert on_disk['regime']['exitMode'] == 'CHOPPY' and on_disk['regime']['breadthAbove50Pct'] == 40.0
    assert d['counts']['EP']['TRIGGER_READY'] == 1
    for c in on_disk['candidates']:
        assert all(k in c for k in REQUIRED), c
        assert c['status'] in AR.STATUSES and c['status'] != 'ACT' and c['untested'] is True
    assert sum(sum(v.values()) for v in on_disk['counts'].values()) == len(on_disk['candidates'])
    assert not [c for c in on_disk['candidates'] if c['s'] in ('AAA', 'BBB')]                # flat names are no setup


# ------------------------------------------------------------------ no lookahead
def mutate_future(r, k, seed=7):
    rng = np.random.default_rng(seed)
    for j in range(k + 1, len(r.dates)):
        f = float(rng.uniform(0.8, 1.25)); r.o[j] *= f; r.h[j] *= f * 1.2; r.l[j] *= f * 0.8; r.c[j] *= f; r.v[j] *= float(rng.uniform(0.1, 9.0))
    return r


def test_no_lookahead_event_engine():
    r = dep_raw(n=130)
    for k in range(101, 108): r.bar(k, 105.6, 105.9, 105.2, 105.5, 3_000_000)
    r.bar(103, 105.7, 106.6, 105.4, 106.3, 6_000_000)
    for i in (101, 102, 103, 105):
        full = copy.deepcopy(r); trunc = copy.deepcopy(r)
        mutate_future(full, i)
        out = []
        for rr, n in ((full, None), (trunc, i + 1)):
            b = rr.make(avg={rr.dates[100]: 105.0}, n=n); A, _ = AR.day1_anchors(b, 100); kind, _ = AR.classify_day1(A)
            S = AR.replay_event(b, 100, i, A, kind, CTX); S['key'] = 'k'
            c = AR.build_event_candidate(b, 100, i, A, kind, S, CTX)
            out.append(json.dumps(AR.jsonable(c), sort_keys=True, default=str))
        assert out[0] == out[1], i


def test_no_lookahead_ur_snap_ipo_and_indicators():
    r, kr = ur_with_signal()
    for k in range(kr + 1, kr + 6): r.bar(k, r.c[kr] * 1.001, r.c[kr] * 1.006, r.c[kr] * 0.998, r.c[kr] * 1.002, 3_000_000)
    for i in (kr - 1, kr, kr + 2):
        full = copy.deepcopy(r); mutate_future(full, i)
        bf, bt = full.make(), copy.deepcopy(r).make(n=i + 1)
        assert json.dumps(AR.jsonable(AR.ur_candidates(bf, i, CTX)), sort_keys=True, default=str) == json.dumps(AR.jsonable(AR.ur_candidates(bt, i, CTX)), sort_keys=True, default=str)
        assert np.allclose(bf.ema21[:i + 1], bt.ema21[:i + 1], equal_nan=True) and np.allclose(bf.sma50[:i + 1], bt.sma50[:i + 1], equal_nan=True)
    rs = snap_drop(snap_raw(n=275), n=270)
    for i in (268, 269, 271):
        full = copy.deepcopy(rs); mutate_future(full, i)
        bf, bt = full.make(), copy.deepcopy(rs).make(n=i + 1)
        rb = {d: 'NORMAL' for d in bf.dates}
        assert json.dumps(AR.jsonable(AR.snap_candidate(bf, i, CTX, rb)), sort_keys=True, default=str) == json.dumps(AR.jsonable(AR.snap_candidate(bt, i, CTX, rb)), sort_keys=True, default=str)
    ri = ipo_raw(n=60)
    for k in range(60): ri.o[k] = ri.c[k] = 100.0 + 0.2 * k; ri.h[k] = ri.c[k] * 1.01; ri.l[k] = ri.c[k] * 0.99
    for i in (20, 33, 45):
        full = copy.deepcopy(ri); mutate_future(full, i)
        bf, bt = ipo_bars(full), ipo_bars(copy.deepcopy(ri)); bt = copy.deepcopy(ri).make(n=i + 1, avg={d: ri.c[k] for k, d in enumerate(ri.dates[:i + 1])})
        for k, d in enumerate(bf.dates): bf.avg[d] = ri.c[k]
        a = AR.ipo_candidate(bf, '2026-05-04', i, CTX); c2 = AR.ipo_candidate(bt, '2026-05-04', i, CTX)
        assert json.dumps(AR.jsonable(a), sort_keys=True, default=str) == json.dumps(AR.jsonable(c2), sort_keys=True, default=str)


def test_dep_state_machine_transitions_carry_dates():
    r = dep_raw()
    r.bar(101, 105.6, 105.9, 105.2, 105.5, 3_000_000)
    r.bar(102, 105.7, 106.6, 105.4, 106.3, 6_000_000)                                  # day 3: dEP-A fires
    r.bar(103, 106.0, 106.1, 105.0, 105.1, 4_000_000)                                  # day 4: through the flag-low stop (105.04) but above L1
    S = inv_state(r, 103)
    assert [(t['from'], t['to'], t['date']) for t in S['transitions']] == [('STALKING', 'TRIGGERED', r.dates[102]), ('TRIGGERED', 'INVALIDATED', r.dates[103])]
    assert S['transitions'][-1]['why'] == 'stop hit'
    S2 = inv_state(r, 102); assert [t['to'] for t in S2['transitions']] == ['TRIGGERED']


def test_ur_shakeout_trend_break_invalidates():
    r, kr = ur_with_signal(); s = AR.ur_signal(r.make(), kr); assert s['ok']
    r.bar(kr + 1, r.c[kr], r.c[kr] * 1.002, s['stop'] * 0.99, s['stop'] * 1.002, 3_000_000)           # stop-out
    r.bar(kr + 2, r.c[kr + 1], r.c[kr + 1], 100.0, 105.0, 3_000_000)                                  # then a close far under the SMA50
    b = r.make(); S = AR.new_track('UR_PULLBACK', 'TST', 'x', 'x'); AR.ur_replay(b, kr, kr + 2, S, s)
    assert S['state'] == 'INVALIDATED' and S['transitions'][-1]['why'].startswith('closed under the 50-day average')
    assert [t['to'] for t in S['transitions']] == ['TRIGGERED', 'SHAKEOUT_WATCH', 'INVALIDATED']


def test_ur_run_to_plus_1r_then_stop_is_profit_protection_not_shakeout():
    r, kr = ur_with_signal(); s = AR.ur_signal(r.make(), kr); risk = s['entry'] - s['stop']
    r.bar(kr + 1, r.c[kr], s['entry'] + 1.2 * risk, r.c[kr] * 0.999, r.c[kr] * 1.01, 3_000_000)       # +1R reached
    r.bar(kr + 2, r.c[kr + 1], r.c[kr + 1], s['stop'] * 0.99, s['stop'] * 1.001, 3_000_000)           # then back through the stop
    b = r.make(); S = AR.new_track('UR_PULLBACK', 'TST', 'x', 'x'); AR.ur_replay(b, kr, kr + 2, S, s)
    assert S['state'] == 'EXPIRED' and 'run +1R' in S['transitions'][-1]['why']


def test_ipo_other_triggers_and_absorption_stop():
    r = ipo_raw(n=60)
    for k in range(60): r.o[k] = r.c[k] = 100.0 + 0.2 * k; r.h[k] = r.c[k] * 1.01; r.l[k] = r.c[k] * 0.99
    b = ipo_bars(r)
    cal = {d: (pd.Timestamp(d) - pd.Timestamp('2026-05-04')).days for d in b.dates}
    j = next(k for k, d in enumerate(b.dates) if 40 <= cal[d] <= 50)
    for k in range(60): b.avg[b.dates[k]] = 95.0                                                      # price above the listing AVWAP
    c = AR.ipo_candidate(b, '2026-05-04', j, CTX); assert c['status'] == 'STALK' and c['trigger']['type'] == 'IPO_PIVOT_BREAK'
    for k in range(60): b.avg[b.dates[k]] = 200.0                                                     # price below the listing AVWAP
    c = AR.ipo_candidate(b, '2026-05-04', j, CTX); assert c['status'] == 'WATCH' and c['trigger']['type'] == 'LISTING_AVWAP_RECLAIM' and c['anchors']['aboveListingAvwap'] is False
    # absorption trigger fires then is stopped out
    j = next(k for k, d in enumerate(r.dates) if 31 <= cal[d] <= 35)
    pl = min(r.l[j - 3:j]); r.bar(j, r.c[j - 1], pl * 1.02 + 2, pl * 0.98, pl * 1.015); r.c[j] = r.l[j] + 0.8 * (r.h[j] - r.l[j])
    r.bar(j + 1, r.c[j], r.h[j] + 1.0, r.l[j] * 1.01, r.h[j] + 0.5, 3_000_000)                         # breaks the high: TRIGGERED
    r.bar(j + 2, r.c[j + 1], r.c[j + 1], r.l[j] * 0.99, r.l[j] * 0.995, 3_000_000)                    # back under the absorption bar low: stop hit
    b = ipo_bars(r)
    for k in range(60): b.avg[b.dates[k]] = 95.0
    c1 = AR.ipo_candidate(b, '2026-05-04', j + 1, CTX); assert c1['state'] == 'TRIGGERED' and c1['status'] == 'WATCH'
    c2 = AR.ipo_candidate(b, '2026-05-04', j + 2, CTX)
    assert c2['state'] == 'INVALIDATED' and c2['invalidations'][1] == dict(rule='absorption_trigger_stop_hit', hit=True)


def test_regime_mode_flows_through_build(tmp_path):
    fr, dates = frames_for(v1=15_000_000); e = 110
    row = {'EVT': dict(symbol='EVT', filing_day=dates[e - 1], timing='After')}
    kw = dict(KW); kw['regime'] = dict(KW['regime'], context=dict(breadthAbove50Pct=62.0))
    d = AR.build(dates[e], str(tmp_path / 'o.json'), state_path=str(tmp_path / 's.json'), frames=fr, results=row, avg_source=AvgStub(dates, e), now='n', **kw)
    c = [x for x in d['candidates'] if x['s'] == 'EVT'][0]
    assert d['regime']['exitMode'] == 'EXPANDING'                                   # the breadth read is still reported
    assert c['exitPlan']['version'] == 'poly_default' and c['exitPlan']['mode'] in ('CHOPPY', 'EXPANDING')   # new plans follow the router state
    assert c['exitPlan']['rewardFloor']['floor'] == 1.5 and 'flag' in c['exitPlan']['pivotDistance']          # information flags, live floor unchanged
    assert isinstance(c['dualMode']['verdict'], str) and c['dualMode']['verdict'].startswith('Reclaim ')


def test_close_out_blanks_everything_actionable():
    c, S, A = cand(day1_raw())
    c['status'] = 'EXPIRED'; AR.close_out(c)
    assert c['trigger']['price'] is None and c['stop']['price'] is None and c['R'] is None and c['firstSupplyR'] is None
    assert c['dualMode']['reclaimMode']['entry'] is None and all(t['level'] is None for t in c['exitPlan']['tranches'])


def test_py_compile():
    py_compile.compile(os.path.join(H, 'archetypes.py'), doraise=True)
    py_compile.compile(os.path.join(H, 'test_archetypes.py'), doraise=True)
