"""RB_AUCTION_FIX: F&O closes are auction prices from 2026-08-03; late-session features (LS) must be None for those rows, never 0, never pooled
with the pre-switch history, and the separate post-switch quantity lives in its own key (ls_auction).  Synthetic bars (deterministic) + a tiny
bhavcopy file written to tmp_path; the 26-Oct replay fixtures for cash names are in test_presence.py (real store).

Run (from SatMaps):  pytest web/tools/test_auction_close.py -q -p no:cacheprovider --basetemp design/agent_briefs/_pyt_auction
"""
import datetime as dt
import math
import os
import sys

import pytest

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import auction as A
import footprint as F
import presence as P
from footprint import Bar

FNO = 'RELIANCE'          # in fno_symbols.json
CASH = 'ZZCASHONLY'       # not in it
PRE, POST = '2026-07-31', '2026-08-03'      # Friday before / Monday of the switch


def weekdays(end, n):
    """n weekday dates ending on `end` (YYYY-MM-DD), oldest first (no holiday calendar: the maths only needs ordered session strings)."""
    d, out = dt.date.fromisoformat(end), []
    while len(out) < n:
        if d.weekday() < 5: out.append(d.isoformat())
        d -= dt.timedelta(days=1)
    return out[::-1]


def quiet(k, sym, d):
    qty = 1000 + (k % 5) * 20
    return Bar(o=100.0, h=101.0, l=99.0, c=100.0 + (k % 2) * 0.1, prev=100.0, avg=100.0, qty=qty, turn=qty * 100.0 / 1e5,
               trades=1000 + (k % 3) * 10, dq=500 + (k % 7) * 10, sym=sym, d=d)


def last_bar(sym, d, **kw):
    """The ACCUMULATION bar of test_footprint.test_accumulation (close above the day VWAP) unless overridden."""
    a = dict(o=100.0, h=103.0, l=99.5, c=102.5, prev=100.0, avg=101.5, qty=2500, turn=2500 * 101.5 / 1e5, trades=1000, dq=1500, sym=sym, d=d)
    a.update(kw)
    return Bar(**a)


def series(sym, end, **kw):
    ds = weekdays(end, 81)
    return [quiet(k, sym, d) for k, d in enumerate(ds[:-1])] + [last_bar(sym, ds[-1], **kw)], ds


def fp_last(bars):
    return F.stock_footprint(bars, len(bars) - 1)


# ---------------------------------------------------------------- the helper
def test_switch_date_is_one_named_constant():
    assert A.AUCTION_SWITCH_DATE == '2026-08-03'
    assert A.AUCTION_NOTE == 'close is an auction price since 3 Aug 2026; late-session read unavailable'


def test_auction_close_boundary_membership_and_inputs():
    assert A.auction_close(FNO, PRE) is False
    assert A.auction_close(FNO, POST) is True
    assert A.auction_close(FNO, '2026-10-27') is True
    assert A.auction_close(CASH, POST) is False and A.auction_close(CASH, '2026-10-27') is False
    assert A.auction_close(FNO.lower(), dt.date(2026, 8, 3)) is True                 # case and date objects
    assert A.auction_close(FNO, '2026-08-03T15:30:00') is True
    assert A.auction_close(None, POST) is False and A.auction_close(FNO, None) is False and A.auction_close('', POST) is False
    assert 'RELIANCE' in A.fno_symbols() and 'ZZCASHONLY' not in A.fno_symbols()


def test_a_bar_without_symbol_or_session_is_never_an_auction_bar():
    assert Bar(c=1.0).auction is False and Bar(c=1.0, sym=FNO).auction is False
    assert Bar(c=1.0, auction=True).auction is True                                   # explicit flag (tests)
    assert Bar.of(dict(c=1.0, sym=FNO, d=POST)).auction is True                       # the dict path used by Prep


# ---------------------------------------------------------------- pre- vs post-switch, F&O vs cash
def test_pre_switch_fno_is_unchanged():
    bars, _ = series(FNO, PRE)
    f = fp_last(bars)
    assert f['auctionClose'] is False and f['ls_auction'] is None
    assert f['LS'] is not None and f['LS'] > 0 and f['VW'] is not None
    assert f['class'] == 'ACCUMULATION'


def test_post_switch_fno_ls_is_none_and_lift_has_its_own_key():
    bars, _ = series(FNO, POST)
    cash, _ = series(CASH, POST)
    f, c = fp_last(bars), fp_last(cash)
    assert f['auctionClose'] is True
    assert f['LS'] is None and f['VW'] is None                                        # None, never 0
    assert f['ls_auction'] is not None and f['ls_auction'] > 0
    assert c['auctionClose'] is False and c['ls_auction'] is None and c['LS'] is not None     # a cash name is untouched on the same date
    assert f['ls_auction'] == pytest.approx(c['LS'])                                  # same arithmetic, different key and meaning
    assert f['class'] == 'ACCUMULATION' == c['class'] and f['class_reason'] is None   # ACCUMULATION via ls_auction >= 0
    assert f['dvz'] == pytest.approx(c['dvz']) and f['tz'] == pytest.approx(c['tz'])  # delivery / ticket z are not touched by the break


def test_accumulation_needs_ls_auction_non_negative_on_an_auction_bar():
    kw = dict(c=102.5, avg=103.5, dq=1200)                                           # closes below the day VWAP, dvz between 1 and 2
    bars, _ = series(FNO, POST, **kw)
    cash, _ = series(CASH, POST, **kw)
    f, c = fp_last(bars), fp_last(cash)
    assert f['ls_auction'] < 0 and f['LS'] is None
    assert c['class'] != 'ACCUMULATION'                                              # cash: LS < 0 fails the old rule
    assert f['class'] != 'ACCUMULATION' and f['class'] is not None                   # F&O: still classified (not "missing:LS"), just not ACCUMULATION


def test_heavy_delivery_up_stays_usable_on_an_auction_bar():
    kw = dict(o=100.88, h=119.18, l=100.51, c=112.86, avg=113.34, qty=1108, turn=1108 * 113.34 / 1e5, trades=1153, dq=538)   # HILINFRA 26-Oct shape, LS < 0
    bars, _ = series(FNO, POST, **kw)
    cash, _ = series(CASH, POST, **kw)
    f, c = fp_last(bars), fp_last(cash)
    assert c['class'] == 'HEAVY_DELIVERY_UP' and c['LS'] < 0
    assert f['class'] == 'HEAVY_DELIVERY_UP' and f['LS'] is None and f['class_reason'] is None
    assert f['ls_auction'] < 0


def test_missing_vwap_on_an_auction_bar_gives_none_for_both_keys_not_zero():
    bars, _ = series(FNO, POST, avg=None)
    f = fp_last(bars)
    assert f['LS'] is None and f['ls_auction'] is None and f['VW'] is None
    assert f['class'] != 'ACCUMULATION'


def test_distribution_wick_path_needs_a_real_ls():
    # upper wick >= 50% of range, DCR above 0.35 (so the DCR path is off), z large: on a cash bar LS < 0 fires DISTRIBUTION; on an auction bar LS is None -> it does not
    kw = dict(o=100.0, h=106.0, l=99.8, c=102.0, avg=102.8, qty=4000, turn=4000 * 102.8 / 1e5, trades=2000, dq=2600)
    bars, _ = series(FNO, POST, **kw)
    cash, _ = series(CASH, POST, **kw)
    f, c = fp_last(bars), fp_last(cash)
    assert c['class'] == 'DISTRIBUTION' and c['LS'] < 0
    assert f['class'] != 'DISTRIBUTION' and f['LS'] is None and f['class'] is not None


# ---------------------------------------------------------------- no LS window spans the switch
def test_ls_exists_only_before_the_switch_and_ls_auction_only_after_for_fno():
    bars, ds = series(FNO, '2026-08-14')                                             # 81 sessions, the switch is inside the run
    p = F.Prep(bars)
    assert any(d < A.AUCTION_SWITCH_DATE for d in ds) and any(d >= A.AUCTION_SWITCH_DATE for d in ds)
    for k in range(30, len(bars)):                                                   # past the ADR warm-up (LS needs an ADR)
        f = F.footprint_at(p, k)
        if ds[k] < A.AUCTION_SWITCH_DATE:
            assert f['LS'] is not None and f['ls_auction'] is None and f['auctionClose'] is False, ds[k]
        else:
            assert f['LS'] is None and f['ls_auction'] is not None and f['auctionClose'] is True, ds[k]


def test_cash_name_keeps_ls_through_the_switch():
    bars, ds = series(CASH, '2026-08-14')
    p = F.Prep(bars)
    assert all(F.footprint_at(p, k)['LS'] is not None and F.footprint_at(p, k)['auctionClose'] is False for k in range(30, len(bars)))


def test_sas10_closing_lift_gate_is_none_when_the_window_touches_the_switch():
    # 10-session window with LS > 0.05 on every day: a cash name passes gate 3's LS half; an F&O name whose window includes post-switch days must not
    ds = weekdays('2026-08-06', 81)                                                  # 4 post-switch sessions (3,4,5,6 Aug) inside the last 10
    def mk(sym):
        out = []
        for k, d in enumerate(ds):
            q = quiet(k, sym, d)
            if k >= len(ds) - 12:
                q.c, q.h, q.avg = 100.9, 101.2, 100.2                                # a steady lift above the day VWAP
            out.append(q)
        return out
    def gate3(sym):
        bars = mk(sym); p = F.Prep(bars); i = len(bars) - 1
        fps = [F.footprint_at(p, t) for t in range(i - 9, i + 1)]
        return F.sas10_gates(fps, [b.h for b in bars[-10:]], [b.l for b in bars[-10:]], bars[-1].c, 2.0, 2, 0.5), fps
    rc, fc = gate3(CASH)
    rf, ff = gate3(FNO)
    assert all(f['LS'] is not None and f['LS'] > F.SAS_LS_MIN for f in fc) and rc['lsDays'] == 10 and rc['auctionDays'] == 0
    assert rf['auctionDays'] == 4 and rf['lsDays'] is None                           # no LS day is counted from a window that touches an auction close
    assert rc['gates'][2] is True
    assert rf['gates'][2] is None                                                    # unevaluated: neither pass nor fail


def test_sas10_window_wholly_before_the_switch_is_unchanged_for_fno():
    ds = weekdays(PRE, 81)
    bars = [quiet(k, FNO, d) for k, d in enumerate(ds)]
    for b in bars[-12:]: b.c, b.h, b.avg = 100.9, 101.2, 100.2
    p = F.Prep(bars); i = len(bars) - 1
    fps = [F.footprint_at(p, t) for t in range(i - 9, i + 1)]
    r = F.sas10_gates(fps, [b.h for b in bars[-10:]], [b.l for b in bars[-10:]], bars[-1].c, 2.0, 2, 0.5)
    assert r['auctionDays'] == 0 and r['lsDays'] == 10 and r['gates'][2] is True


# ---------------------------------------------------------------- breadth flags, forensics
def test_breadth_flags_read_ls_auction_for_accumulation_and_skip_the_ls_distribution_path():
    acc = dict(dvz=1.5, tz=0.0, ret=1.0, LS=None, DCR=0.5, auctionClose=True, ls_auction=0.3)
    assert F.breadth_flags(acc) == (True, False)
    assert F.breadth_flags(dict(acc, ls_auction=-0.3)) == (False, False)
    assert F.breadth_flags(dict(acc, ls_auction=None)) == (False, False)             # fail closed
    dist = dict(dvz=2.0, tz=0.0, ret=-1.0, LS=None, DCR=0.6, auctionClose=True, ls_auction=-0.4)
    assert F.breadth_flags(dist) == (False, False)                                   # the "LS < 0 and ret <= 0" path needs a real LS
    assert F.breadth_flags(dict(dist, DCR=0.3)) == (False, True)                     # the DCR path is unchanged
    assert F.breadth_flags(dict(dist, auctionClose=False, LS=-0.4)) == (False, True) # the cash rule is untouched


def test_decline_forensics_does_not_need_ls_on_an_auction_bar():
    ds = weekdays(POST, 81)
    bars = [quiet(k, FNO, d) for k, d in enumerate(ds)]
    for j, b in enumerate(bars[-5:]):                                                # five red days, heavy delivery
        b.prev = 100.0 - j; b.c = 99.0 - j; b.o = 99.5 - j; b.h = 100.0 - j; b.l = 98.0 - j; b.avg = 99.2 - j; b.dq = 900
    mk = [0.0] * len(bars)
    d = F.decline_forensics(bars, len(bars) - 1, 5, mk)
    assert d['auctionClose'] is True and d['ls'] is None
    assert d['reason'] != 'no_down_day_footprint' and d['label'] is not None


# ---------------------------------------------------------------- loaders carry the flag
def _csv(path, rows):
    hdr = 'SYMBOL, SERIES, DATE1, PREV_CLOSE, OPEN_PRICE, HIGH_PRICE, LOW_PRICE, LAST_PRICE, CLOSE_PRICE, AVG_PRICE, TTL_TRD_QNTY, TURNOVER_LACS, NO_OF_TRADES, DELIV_QTY, DELIV_PER\n'
    with open(path, 'w', encoding='utf-8', newline='') as fh:
        fh.write(hdr)
        for r in rows: fh.write(', '.join(str(x) for x in r) + '\n')


def test_bhav_store_rows_and_cluster_radar_parse_session_carry_the_flag(tmp_path):
    import bhav_store as BS
    import cluster_radar as CR
    for d, label in ((POST, '03-Aug-2026'), (PRE, '31-Jul-2026')):
        p = tmp_path / f'sec_bhavdata_full_{d}.csv'
        _csv(p, [(FNO, 'EQ', label, 100, 100, 103, 99, 102.5, 102.5, 101.5, 2500, 25.4, 1000, 1500, 60),
                 (CASH, 'EQ', label, 100, 100, 103, 99, 102.5, 102.5, 101.5, 2500, 25.4, 1000, 1500, 60)])
        rows = {x['sym']: x for x in BS.rows(str(p))}
        assert rows[FNO]['auction'] is (d == POST) and rows[CASH]['auction'] is False
        day = CR.parse_session(str(p), d)
        assert day[FNO].auction is (d == POST) and day[CASH].auction is False
    assert CR.parse_session(str(p)) [FNO].auction is False                           # no session given = no claim


# ---------------------------------------------------------------- presence output
def _srow(auction):
    r = dict(d=POST, cls='HEAVY_DELIVERY_UP', dvz=3.0, tz=1.0, ls=None if auction else 0.4, svz=0.0, dcr=0.8, ret=4.0)
    if auction: r.update(auctionClose=True, ls_auction=0.4)
    return r


def _stock(auction):
    return dict(strip=[_srow(auction)], feat=dict(adrPct=2.0, volumeZ=0.0, pocketPivot=False, rs21=50.0, nr7=False, insideDay=False, coil3Adr=2.0),
                px=dict(h=104.0, l=100.0, c=103.0), gates=dict(mdvtCr=30.0), sub=None)


def test_presence_row_carries_auction_flag_and_note_and_no_late_lift():
    st = _stock(True)
    rec = P.score_stock(FNO, st, None, [], 0)
    assert 'ls' not in rec['exceptions'] and rec['auctionClose'] is True
    row = P._row(POST, rec, 1, 'PRESENT', st, 'FLUSH', None, 0)
    assert row['auctionClose'] is True and row['auctionNote'] == 'close is an auction price since 3 Aug 2026; late-session read unavailable'
    assert row['parts']['ls'] is None and row['parts']['ls_auction'] == 0.4
    assert not any(c.startswith('late lift') for c in row['chips']) and 'lifted into the close' not in row['plain']
    assert row['footprintClass'] == 'HEAVY_DELIVERY_UP'


def test_presence_row_for_a_cash_name_has_no_auction_keys():
    st = _stock(False)
    rec = P.score_stock(CASH, st, None, [], 0)
    row = P._row(POST, rec, 1, 'PRESENT', st, 'FLUSH', None, 0)
    assert 'auctionClose' not in row and 'auctionNote' not in row and 'ls_auction' not in row['parts']
    assert row['parts']['ls'] == 0.4


def test_presence_strip_row_helper_marks_auction_days():
    p = F.Prep(series(FNO, POST)[0])
    k = len(p.bars) - 1
    dates = [b.d for b in p.bars]
    row = P._strip_row(dates, k, F.footprint_at(p, k))
    assert row['ls'] is None and row['auctionClose'] is True and row['ls_auction'] is not None
    cp = F.Prep(series(CASH, POST)[0])
    assert 'auctionClose' not in P._strip_row(dates, k, F.footprint_at(cp, k))


def test_snipes_footprint_block_marks_auction_rows(monkeypatch):
    import snipes as SN
    bars, ds = series(FNO, '2026-08-14')                                             # the last 5 sessions (10-14 Aug) are all post-switch
    p = F.Prep(bars)
    blk = SN.footprint_dict(p, ds, 5)
    assert blk['auctionClose'] is True and blk['ls'] is None and blk['ls_auction'] is not None and blk['auctionNote'] == A.AUCTION_NOTE
    assert all(e['auctionClose'] is True and e['ls'] is None for e in blk['strip'])
    cb = SN.footprint_dict(F.Prep(series(CASH, '2026-08-14')[0]), ds, 5)
    assert 'auctionClose' not in cb and all('auctionClose' not in e for e in cb['strip'])


def test_on_disk_footprint_strips_carry_no_ls_on_any_fno_row_after_the_switch():
    """RB_PRESENCE_V2 item (d): every F&O footprint strip row dated on or after 2026-08-03 has ls None (the auction close has no LS). The builder
    (footprint_build -> snipes.footprint_dict) already does this; this test reads the files on disk, so it fails until they are rebuilt
    (`python web/tools/footprint_build.py`)."""
    import json
    d = os.path.join(os.path.dirname(os.path.dirname(HERE)), 'web', 'public', 'data', 'footprint')
    bad, checked = [], 0
    for fn in sorted(os.listdir(d)):
        if not fn.endswith('.json') or fn == '_index.json': continue
        sym = fn[:-5]
        if sym not in A.fno_symbols(): continue
        doc = json.load(open(os.path.join(d, fn), encoding='utf-8'))
        for row in doc.get('strip') or []:
            if row.get('d', '') >= A.AUCTION_SWITCH_DATE:
                checked += 1
                if row.get('ls') is not None: bad.append((sym, row['d'], row['ls']))
    assert checked > 0, 'no F&O strip rows after the switch on disk: the footprint files are missing'
    assert not bad, f'{len(bad)} post-switch F&O rows still carry LS, e.g. {bad[:3]}'


# ---------------------------------------------------------------- audit m1: membership snapshots
def test_fno_symbols_is_the_union_of_snapshots_dated_on_or_after_the_switch(tmp_path, monkeypatch):
    import json
    (tmp_path / 'fno_symbols_2026-07-31.json').write_text(json.dumps(['OLDONLY']))            # before the switch: ignored
    (tmp_path / 'fno_symbols_2026-08-03.json').write_text(json.dumps(['RELIANCE', 'LEFTFO']))
    (tmp_path / 'fno_symbols_2026-10-27.json').write_text(json.dumps(['RELIANCE', 'NEWFO']))
    monkeypatch.setattr(A, 'FNO_SNAPSHOT_DIR', str(tmp_path))
    monkeypatch.setattr(A, '_FNO', None)
    assert A.fno_symbols() == frozenset({'RELIANCE', 'LEFTFO', 'NEWFO'})
    assert A.auction_close('LEFTFO', POST) is True                                              # left F&O later: still auction-closed
    assert A.auction_close('OLDONLY', POST) is False


def test_fno_symbols_falls_back_to_fno_symbols_json_when_no_snapshot_exists(tmp_path, monkeypatch):
    monkeypatch.setattr(A, 'FNO_SNAPSHOT_DIR', str(tmp_path))                                  # empty directory
    monkeypatch.setattr(A, '_FNO', None)
    assert FNO in A.fno_symbols()
