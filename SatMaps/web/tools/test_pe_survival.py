"""PE_SURVIVAL tests (web/tools/pe_survival.py). Every file the tests write lives under tmp_path. The ULTRA_HIGH profile is read from the real
config/risk.json (read only) by name, so the owner's 2% / 12% / 8 numbers are asserted, not assumed."""
import datetime as dt
import json

import pytest

import pe_survival as S
import risk_profile as RP


@pytest.fixture
def ultra():
    prof = RP.load(RP.RISK_CONFIG, name='ULTRA_HIGH')
    assert (prof.risk_pct, prof.heat_pct, prof.max_positions) == (2.0, 12.0, 8), 'owner profile numbers must not change'
    return prof


def _write(path, rows):
    with open(path, 'w', encoding='utf-8') as fh:
        for r in rows:
            fh.write(json.dumps(r) + '\n')
    return str(path)


def _pair(sym, d_buy, d_sell, qty, buy, sell, pnl=None):
    """A BUY and a full SELL of one name. realised_pnl is written when given, else the guardrails replay computes (sell - avg) x qty."""
    sell_row = dict(date=d_sell, symbol=sym, side='SELL', qty=qty, price=sell)
    if pnl is not None:
        sell_row['realised_pnl'] = pnl
    return [dict(date=d_buy, symbol=sym, side='BUY', qty=qty, price=buy), sell_row]


# ---- rule 1: adjusted risk capital
def test_rc_state_without_trade_log_is_rc0(tmp_path, ultra):
    missing = tmp_path / 'trades.jsonl'
    rows = S.read_trades(str(missing))
    assert rows is None
    rc = S.rc_state(rows, capital=150000, asof='2026-11-02')
    assert rc['rc0'] == 30000 and rc['rc_t'] == 30000 and rc['ytd_pnl'] is None
    assert rc['source'] == 'none' and 'RC_t = RC_0' in rc['note']


def test_rc_state_adds_ytd_realised_pnl_only_for_this_year(tmp_path, ultra):
    rows = _pair('AAA', '2026-02-02', '2026-02-10', 100, 100, 130, pnl=3000)  # 2026 win
    rows += _pair('BBB', '2025-12-01', '2025-12-20', 100, 100, 50, pnl=-5000)  # 2025, must not count
    rows += _pair('CCC', '2026-03-02', '2026-03-05', 100, 100, 85, pnl=-1500)  # 2026 loss
    path = _write(tmp_path / 'trades.jsonl', rows)
    rc = S.rc_state(S.read_trades(path), capital=150000, asof='2026-11-02')
    assert rc['ytd_pnl'] == 1500.0
    assert rc['rc_t'] == 31500.0 and rc['source'] == 'trades.jsonl'


def test_rc_state_floors_at_zero_when_ytd_losses_exceed_rc0(tmp_path, ultra):
    rows = _pair('AAA', '2026-02-02', '2026-02-10', 100, 100, 50, pnl=-35000)
    rc = S.rc_state(S.read_trades(_write(tmp_path / 't.jsonl', rows)), capital=150000, asof='2026-11-02')
    assert rc['rc_t'] == 0.0 and 'FLOORED' in rc['note']


# ---- rule 2: losses and conviction
def test_loss_rule_halves_after_three_losses_and_restores_after_two_wins():
    assert S.loss_state([-1, -1])['mult'] == 1.0
    st = S.loss_state([-1, -1, -1])
    assert st['mult'] == 0.5 and st['halved']
    assert S.loss_state([-1, -1, -1, 4])['mult'] == 0.5          # one win is not enough
    st = S.loss_state([-1, -1, -1, 4, 2])
    assert st['mult'] == 1.0 and not st['halved']                 # two wins restore
    assert S.loss_state([-1, -1, -1, 4, -2, 3])['mult'] == 0.5    # a loss resets the win count


def test_conviction_states_are_computed_and_multipliers_locked_at_one():
    cold = S.conviction_multipliers([-1000, -1000, -1000], capital=150000)
    assert cold['performance']['state'] == 'COLD' and cold['applied_mult'] == 1.0 and cold['locked']
    hot = S.conviction_multipliers([500, 500, 500], capital=150000)
    assert hot['performance']['state'] == 'HOT' and hot['applied_mult'] == 1.0
    neutral = S.conviction_multipliers([500, -200], capital=150000)
    assert neutral['performance']['state'] == 'NEUTRAL'
    assert neutral['fusion']['applied_mult'] == 1.0 and neutral['fusion']['locked'] and neutral['fusion']['tier'] is None
    t2 = S.conviction_multipliers([500] * 3, capital=150000, fusion_tier='II')
    assert t2['fusion']['tier'] == 'II' and t2['fusion']['applied_mult'] == 1.0


def test_conviction_stays_locked_below_100_and_still_one_above(tmp_path):
    under = S.conviction_multipliers([100] * 99, capital=150000)
    assert under['locked'] and under['journaled_trades'] == 99 and 'locked at 1.0' in under['reason']
    over = S.conviction_multipliers([100] * 100, capital=150000)
    assert not over['locked'] and over['applied_mult'] == 1.0 and 'no multiplier table' in over['reason']


# ---- rule 3: liquidity cap
def test_liquidity_cap_is_five_percent_of_volume_over_exit_days():
    assert S.liquidity_cap_shares(1_000_000) == 25_000          # 5% x 1,000,000 / 2
    assert S.liquidity_cap_shares(1_000_000, exit_days=4) == 12_500
    assert S.liquidity_cap_shares(None) is None and S.liquidity_cap_shares(0) is None


# ---- rule 4: cap-tier turnover gates
@pytest.mark.parametrize('mcap,turn,passes,tier', [
    (5000, 4.9, False, 'SMALL'), (5000, 5.0, True, 'SMALL'),
    (20000, 14.9, False, 'MID'), (20000, 15.0, True, 'MID'),
    (150000, 29.9, False, 'LARGE'), (150000, 30.0, True, 'LARGE'),
])
def test_turnover_gate_by_mcap_tier(mcap, turn, passes, tier):
    g = S.turnover_gate(turn, mcap)
    assert g['passes'] is passes and g['tier'] == tier and g['tier_source'].startswith('mcap')


def test_turnover_gate_unknown_mcap_uses_turnover_tier_and_says_so():
    g = S.turnover_gate(18.0, None)
    assert g['passes'] and g['tier'] == 'MID' and 'mcap unknown' in g['tier_source']
    assert g['gate_cr'] == 5.0 and g['buffer'] == 0.10
    assert S.turnover_gate(3.0, None)['passes'] is False
    assert S.turnover_gate(None, 5000)['passes'] is False


# ---- rule 5: stop adjustments
def test_gap_buffer_is_fifteen_for_small_and_ten_otherwise():
    assert S.turnover_gate(10, 5000)['buffer'] == 0.15
    assert S.turnover_gate(20, 20000)['buffer'] == 0.10
    assert S.gap_adjusted_risk_per_share(10.0, 0.15) == pytest.approx(11.5)


def test_round_number_shading_moves_stop_just_above_round_number():
    # price 600 -> step 25; stop 500.5 sits 0.5 above 500 (0.1% of 500): shade to 0.25 below 500
    new, info = S.shade_round_stop(500.5, 600)
    assert new == 499.75 and info['moved'] and info['round'] == 500
    assert 0.15 <= 500 - new <= 0.50
    # stop 490.0 is 10 above 475 (far outside 0.5%): unchanged
    new2, info2 = S.shade_round_stop(490.0, 600)
    assert new2 == 490.0 and not info2['moved']


def test_round_step_by_price_band():
    assert S.round_step(6000) == 100 and S.round_step(2000) == 50 and S.round_step(500) == 25 and S.round_step(100) == 10


# ---- rule 6: order validators
def test_add_below_initial_entry_is_refused_and_equal_or_above_allowed():
    ok, why = S.add_guard(100.0, 98.0)
    assert not ok and 'no averaging down' in why
    assert S.add_guard(100.0, 100.0)[0] and S.add_guard(100.0, 105.0)[0]
    assert S.add_guard(None, 100.0)[0] is False


def test_market_validator_refuses_non_eq_circuit_locked_and_two_to_five_percent_bands():
    assert S.market_guard('EQ', False, 20)['allowed']
    assert not S.market_guard('BE', False, 20)['allowed']
    assert not S.market_guard('EQ', True, 20)['allowed']
    assert not S.market_guard('EQ', False, 5)['allowed'] and not S.market_guard('EQ', False, 2)['allowed']
    unknown = S.market_guard(None, False, 10)
    assert unknown['allowed'] and 'EQ not verified' in unknown['notes'][0]


# ---- rule 7: caps and veto
def test_pre_earnings_trim_is_25_at_two_sessions_and_50_at_zero_or_one():
    # 2026-11-02 is a Monday
    assert S.pre_earnings_trim('2026-11-02', ['2026-11-04'])['trim_pct'] == 25.0   # Wed = 2 sessions
    assert S.pre_earnings_trim('2026-11-02', ['2026-11-03'])['trim_pct'] == 50.0   # Tue = 1
    assert S.pre_earnings_trim('2026-11-02', ['2026-11-02'])['trim_pct'] == 50.0   # today
    far = S.pre_earnings_trim('2026-11-02', ['2026-11-10'])
    assert far['flag'] is False and far['trim_pct'] == 0.0
    assert S.pre_earnings_trim('2026-11-02', ['2026-10-30'])['flag'] is False      # already past


def test_theme_cap_groups_by_theme_and_results_date():
    book = [dict(theme='PAINT', results_date='2026-11-05', risk_rs=1500), dict(theme='PAINT', results_date='2026-11-12', risk_rs=1000),
            dict(theme='BANK', results_date='2026-11-05', risk_rs=2000)]
    t = S.theme_cap('PAINT', '2026-11-05', book, rc_t=30000)
    assert t['cap_rs'] == 3000 and t['used_rs'] == 1500 and t['headroom_rs'] == 1500
    unknown_date = S.theme_cap('PAINT', None, book, rc_t=30000)
    assert unknown_date['used_rs'] == 2500 and unknown_date['headroom_rs'] == 500
    assert S.theme_cap(None, None, book, rc_t=30000)['headroom_rs'] is None
    book.append(dict(theme='PAINT', results_date=None, risk_rs=500))
    assert S.theme_cap('PAINT', '2026-11-05', book, rc_t=30000)['headroom_rs'] == 1000


def test_pending_allocation_normalizes_symbol_before_replacing():
    book = []
    S.book_allocate(book, 'abc', 'PAINT', None, 300)
    S.book_allocate(book, 'abc', 'PAINT', None, 400)
    assert len(book) == 1 and book[0]['risk_rs'] == 400


def test_historical_open_book_replays_instead_of_refusing(monkeypatch, ultra):
    import stamps
    monkeypatch.setattr(stamps, '_bhav_max', lambda: '2026-10-30')
    monkeypatch.setattr(S, '_open_positions', lambda: (_ for _ in ()).throw(AssertionError('current book read')))
    book = S.open_book('2026-10-29', lambda _: 'PAINT', positions=[
        _pos('ASIANPAINT', 100, 510.0, 485.0, '2026-10-20'),
        _pos('LATER', 10, 100.0, 90.0, '2026-10-30'),          # entered after the session: not in an as-of book
    ])
    assert [r['symbol'] for r in book] == ['ASIANPAINT'] and not any(r.get('kind') == 'unavailable' for r in book)
    assert 'historical replay: positions closed since are not reconstructed' in book.note
    info = S.theme_check('X', 'PAINT', None, book, 30000)
    assert info['headroom_rs'] == 500.0 and 'historical replay' in info['note']
    result = _size(ultra, rc_t=30000.0, mcap_cr_val=20000.0, theme_info=info)
    assert result['shares'] == 45 and 'historical replay: positions closed since are not reconstructed' in result['reason']


def test_missing_positions_file_is_an_empty_book_and_sizing_proceeds(monkeypatch, tmp_path, ultra):
    import positions as POS
    import stamps
    monkeypatch.setattr(POS.C, 'POSITIONS_JSON', str(tmp_path / 'positions.json'))
    monkeypatch.setattr(S, '_POS_CACHE', {})
    monkeypatch.setattr(stamps, '_bhav_max', lambda: '2026-11-02')
    book = S.open_book('2026-11-02', lambda _: 'PAINT')
    note = 'no positions file: open book empty (theme cap sees 0 open risk)'
    assert book == [] and book.note == note
    info = S.theme_check('X', 'PAINT', None, book, 30000)
    assert info['used_rs'] == 0.0 and info['headroom_rs'] == 3000.0 and info['note'] == note     # theme arithmetic unchanged
    result = _size(ultra, theme_info=info)
    assert result['shares'] == 260 and note in result['reason']


def test_invalid_positions_file_still_refuses_with_the_file_and_the_fix(monkeypatch, tmp_path, ultra):
    import positions as POS
    import stamps
    bad = tmp_path / 'positions.json'
    bad.write_text('{not json', encoding='utf-8')
    monkeypatch.setattr(POS.C, 'POSITIONS_JSON', str(bad))
    monkeypatch.setattr(S, '_POS_CACHE', {})
    monkeypatch.setattr(stamps, '_bhav_max', lambda: '2026-11-02')
    book = S.open_book('2026-11-02', lambda _: 'PAINT')
    assert book[0]['kind'] == 'unavailable'
    reason = book[0]['reason']
    assert 'positions file invalid' in reason and 'fix design/data/positions/positions.json' in reason and 'sizing refused' in reason
    info = S.theme_check('X', 'PAINT', None, book, 30000)
    result = _size(ultra, theme_info=info)
    assert result['shares'] == 0 and result['bindingCap'] == 'theme' and reason in result['reason']


def test_historical_open_book_uses_trades_jsonl_when_it_can_rebuild_the_quantity(monkeypatch, tmp_path):
    import positions as POS
    import stamps
    trades = _write(tmp_path / 'trades.jsonl', _pair('CLOSED', '2026-10-01', '2026-10-28', 10, 100, 110) +
                    [dict(date='2026-10-05', symbol='OPEN', side='BUY', qty=5, price=50)])
    monkeypatch.setattr(POS.C, 'TRADES_JSONL', trades)
    monkeypatch.setattr(S, '_POS_CACHE', {})
    monkeypatch.setattr(stamps, '_bhav_max', lambda: '2026-10-30')
    monkeypatch.setattr(S, '_open_positions', lambda: ('OK', 'test', []))
    book = S.open_book('2026-10-29', lambda _: 'PAINT')
    assert [r['symbol'] for r in book] == ['OPEN'] and book[0]['risk_rs'] == 250.0     # no stop in the log: full cost counted
    assert 'historical replay: book rebuilt from trades.jsonl' in book.note


def _idx(tmp_path, shp=None, ann=None, sast=None):
    p = {}
    if shp is not None:
        p['shp'] = _write(tmp_path / 'shp.jsonl', shp)
    if ann is not None:
        p['ann'] = _write(tmp_path / 'ann.jsonl', ann)
    if sast is not None:
        p['sast'] = _write(tmp_path / 'sast.jsonl', sast)
    return S.feed_index(ann_path=p.get('ann', str(tmp_path / 'none1')), shp_path=p.get('shp', str(tmp_path / 'none2')),
                        sast_path=p.get('sast', str(tmp_path / 'none3')))


def test_cascade_veto_is_unknown_when_feeds_missing_and_vetoes_on_pledge_rise(tmp_path):
    empty = _idx(tmp_path)
    cv = S.cascade_veto(True, 'ABC', '2026-11-02', empty)
    assert cv['applies'] and not cv['veto'] and cv['unknown']           # unknown with reasons, not a veto
    assert S.cascade_veto(False, 'ABC', '2026-11-02', empty)['applies'] is False
    shp = [dict(symbol='ABC', quarter_end='2026-06-30', published_at='2026-07-15T10:00:00+05:30', promoter_pledge_pct=10.0, total_shares=1000000),
           dict(symbol='ABC', quarter_end='2026-09-30', published_at='2026-10-15T10:00:00+05:30', promoter_pledge_pct=18.0, total_shares=1000000)]
    cv2 = S.cascade_veto(True, 'ABC', '2026-11-02', _idx(tmp_path, shp=shp))
    assert cv2['veto'] and 'pledge up 8.0 pp' in cv2['flags'][0]


def test_cascade_veto_on_promoter_sale_and_governance_shock(tmp_path):
    ann = [dict(symbol='ABC', category='Corporate Insolvency Resolution Process', published_at='2026-10-20T09:00:00+05:30', ts='2026-10-20T09:00:00')]
    sast = [dict(symbol='ABC', is_promoter=True, direction='SALE', filed_date='2026-09-01', published_at='2026-09-01T18:00:00+05:30')]
    cv = S.cascade_veto(True, 'ABC', '2026-11-02', _idx(tmp_path, ann=ann, sast=sast))
    assert cv['veto'] and len(cv['flags']) == 2


def test_mcap_from_latest_filed_total_shares(tmp_path):
    shp = [dict(symbol='ABC', quarter_end='2026-09-30', published_at='2026-10-15T10:00:00+05:30', promoter_pledge_pct=0.0, total_shares=20_000_000)]
    idx = _idx(tmp_path, shp=shp)
    assert S.mcap_cr('ABC', 500.0, '2026-11-02', idx) == pytest.approx(1000.0)     # 2e7 x 500 / 1e7
    assert S.mcap_cr('ABC', 500.0, '2026-10-01', idx) is None                        # not yet filed on that date


# ---- rule 8: the sizing output, under ULTRA_HIGH
def _size(prof, **kw):
    base = dict(symbol='ABC', cell_evidence='SUPPORTED', regime='STRIKE', brake=1.0, entry=500.0, stop=490.0, rc_t=30000.0,
                turnover_cr=40.0, mcap_cr_val=5000.0, adv_shares=1_000_000, series='EQ', circuit_locked=False, band_pct=20)
    base.update(kw)
    return S.size_entry(prof, **base)


def test_size_shows_profile_and_rc_adjusted_risk_and_a_binding_list(ultra):
    out = _size(ultra)
    assert out['profileRiskRs'] == 3000.0          # 2% of 150,000
    assert out['rcAdjustedRiskRs'] == 3000.0       # RC scale 1.00 at the start: the owner's number is unchanged
    assert out['rcScale'] == 1.0
    # small cap -> 15% buffer: stop distance 10 -> 11.5; budget 3000 -> 260 shares
    assert out['shares'] == 260 and out['gapBuffer']['pct'] == 15.0
    assert isinstance(out['binding'], list) and out['binding']
    assert 'profile risk ₹3,000 · RC scale 1.00×' in out['binding']
    assert any('gap buffer' in b for b in out['binding'])


def test_size_follows_rc_t_when_ytd_pnl_moves_it(ultra):
    out = _size(ultra, rc_t=20000.0)               # scale 20,000 / 30,000 = 0.6667
    assert out['rcScale'] == 0.6667 and out['rcAdjustedRiskRs'] == 2000.0 and out['shares'] == 173   # 2000 / 11.5 = 173.9


def test_size_liquidity_cap_binds_when_volume_is_thin(ultra):
    out = _size(ultra, adv_shares=2000)                 # 5% x 2000 / 2 = 50 shares (below the 260 risk-based)
    assert out['shares'] == 50
    assert any('liquidity cap' in b for b in out['binding'])


def test_size_refused_by_each_validator(ultra):
    assert _size(ultra, is_add=True, initial_entry=500.0, entry=495.0)['shares'] == 0
    assert _size(ultra, series='BE')['shares'] == 0
    assert _size(ultra, band_pct=5)['shares'] == 0
    assert _size(ultra, turnover_cr=3.0)['shares'] == 0
    assert _size(ultra, adv_shares=None)['shares'] == 0
    assert _size(ultra, rc_t=0.0)['shares'] == 0
    cascade = dict(veto=True, flags=['promoter SALE filed 2026-09-01'], unknown=[])
    v = _size(ultra, washout=True, cascade=cascade)
    assert v['shares'] == 0 and 'cascade' in v['binding'][0]


def test_size_pre_earnings_trim_and_round_shading_are_reported(ultra):
    full = _size(ultra, mcap_cr_val=20000.0, turnover_cr=40.0)               # mid, 10% buffer
    trimmed = _size(ultra, mcap_cr_val=20000.0, turnover_cr=40.0,
                    pre_trim=dict(flag=True, trim_pct=50.0, reason='results 1 session away'))
    assert full['shares'] == 272 and trimmed['shares'] == 136   # 3000 / 11 = 272 (mid, 10% buffer); 50% trim -> 136
    assert any('pre-earnings trim 50%' in b for b in trimmed['binding'])
    shaded = _size(ultra, entry=600.0, stop=500.5, mcap_cr_val=20000.0)
    assert shaded['stop'] == 499.75 and any('round-number stop shading' in b for b in shaded['binding'])


def test_size_output_has_binding_list_even_when_only_risk_binds(ultra):
    out = _size(ultra, adv_shares=10_000_000, mcap_cr_val=20000.0)
    assert isinstance(out['binding'], list) and out['binding']
    assert out['shares'] > 0


# ---- RC scaler: clamp(RC_t / RC_0, 0.5, 1.5); 1.00 at the start; the 3-loss halving multiplies on top
@pytest.mark.parametrize('rc_t,expected', [
    (30000.0, 1.0),      # start: YTD = 0, RC_t = RC_0 -> the owner's number exactly
    (0.0, 0.0),
    (-5000.0, 0.0),
    (20000.0, 20000.0 / 30000.0),
    (45000.0, 1.5),      # house money: cap at 1.5x
    (60000.0, 1.5),
])
def test_rc_scale_is_clamped_between_half_and_one_and_a_half(rc_t, expected):
    assert S.rc_scale(rc_t, 30000.0) == pytest.approx(expected)


def test_rc_scale_fails_closed_without_rc0():
    assert S.rc_scale(30000.0, None) == 0.5 and S.rc_scale(30000.0, 0) == 0.5


def test_exhausted_risk_capital_cannot_size(ultra):
    for rc in (0, -100):
        result = _size(ultra, rc_t=rc)
        assert result['shares'] == 0
        assert result['binding_rule'] == 'RC_EXHAUSTED'
    assert S.rc_scale(1, 30000) == 0.5


def test_profile_risk_is_exactly_three_thousand_at_the_start(ultra):
    out = _size(ultra)
    assert out['profileRiskRs'] == 3000.0 and out['rcAdjustedRiskRs'] == 3000.0 and out['rcScale'] == 1.0


def test_rc_scale_floor_applies_only_between_zero_and_half_rc0():
    assert S.rc_scale(10000.0, 30000.0) == 0.5      # 0 < RC_t < 0.5 RC_0: floor
    assert S.rc_scale(15000.0, 30000.0) == 0.5      # exactly 0.5 RC_0
    assert S.rc_scale(1.0, 30000.0) == 0.5


# ---- rule 7 book: the theme cap reads the real open book and this build's earlier allocations (one helper for snipes and build_setups)
def _pos(sym, qty, avg, stop, entry_date=None):
    import types
    return types.SimpleNamespace(symbol=sym, qty=qty, avg_price=avg, planned_stop=stop, entry_date=entry_date)


def test_open_position_risk_counts_against_the_theme_cap(ultra):
    # 2,500 Rs open stop-risk in PAINT: 100 sh x (Rs 510 - Rs 485) = 2,500. RC_t 30,000 -> 10% cap 3,000 -> next PAINT candidate headroom 500
    book = S.open_book('2026-11-02', lambda s: 'PAINT' if s == 'ASIANPAINT' else None, None,
                       positions=[_pos('ASIANPAINT', 100, 510.0, 485.0, '2026-10-20')])
    assert book[0]['risk_rs'] == 2500.0 and book[0]['theme'] == 'PAINT'
    t = S.theme_check('BERGEPAINT', 'PAINT', None, book, rc_t=30000.0)
    assert t['used_rs'] == 2500.0 and t['headroom_rs'] == 500.0
    out = _size(ultra, rc_t=30000.0, mcap_cr_val=20000.0, theme_info=t)           # mid tier: 10% buffer, rps 11
    assert out['shares'] == 45 and any('correlated-theme cap' in b for b in out['binding'])   # 500 / 11 = 45 sh, under the 260 risk-based size


def test_open_book_skips_later_entries_and_prices_stop_risk_honestly():
    rows = S.open_book('2026-11-02', lambda s: 'T', None, positions=[
        _pos('AAA', 10, 100.0, 95.0, '2026-11-05'),        # entered after the session: not in an as-of book
        _pos('BBB', 10, 100.0, 105.0, '2026-10-01'),       # stop above cost locks a gain: 0 stop-risk
        _pos('CCC', 10, 100.0, None, '2026-10-01'),        # no stop: full cost counted, and the row says so
    ])
    by = {r['symbol']: r for r in rows}
    assert 'AAA' not in by
    assert by['BBB']['risk_rs'] == 0.0
    assert by['CCC']['risk_rs'] == 1000.0 and by['CCC']['note']


def test_pending_allocations_accumulate_across_candidates_and_do_not_double_count_on_resize():
    book = S.open_book('2026-11-02', lambda s: 'PAINT', None, positions=[_pos('ASIANPAINT', 100, 510.0, 485.0, '2026-10-20')])
    assert S.theme_check('A1', 'PAINT', None, book, 30000.0)['headroom_rs'] == 500.0
    S.book_allocate(book, 'A1', 'PAINT', None, 300.0)                 # candidate A sized 300 Rs of stop-risk in this loop
    assert S.theme_check('B1', 'PAINT', None, book, 30000.0)['headroom_rs'] == 200.0
    assert S.theme_check('A1', 'PAINT', None, book, 30000.0)['headroom_rs'] == 500.0   # A's own pending row is not counted against A
    S.book_allocate(book, 'A1', 'PAINT', None, 400.0)                 # a re-size replaces A's row, it does not add
    assert S.theme_check('B1', 'PAINT', None, book, 30000.0)['headroom_rs'] == 100.0
    S.book_reset(book)                                                 # a new sizing pass starts from the open book only
    assert S.theme_check('B1', 'PAINT', None, book, 30000.0)['headroom_rs'] == 500.0
    S.book_allocate(book, 'A1', 'PAINT', None, 0)                     # a zero size removes the row
    assert len(book) == 1 and book[0]['kind'] == 'open'


def test_scale_is_a_multiplier_and_the_loss_halving_stacks_on_top(ultra):
    out = _size(ultra, loss_mult=0.5)                                   # 3 straight losses
    assert out['rcScale'] == 1.0 and out['rcAdjustedRiskRs'] == 1500.0  # 3000 x 1.0 x 0.5
    assert any('loss rule' in b for b in out['binding'])
    assert out['shares'] == 130                                         # 1500 / 11.5


def test_upper_bound_grows_risk_to_one_and_a_half_on_house_money(ultra):
    out = _size(ultra, rc_t=45000.0, entry=100.0, stop=98.0, adv_shares=10_000_000, mcap_cr_val=5000.0, turnover_cr=40.0)
    assert out['rcScale'] == 1.5 and out['rcAdjustedRiskRs'] == 4500.0
    assert out['shares'] > 0 and any('profile risk ₹3,000 · RC scale 1.50×' == b for b in out['binding'])

