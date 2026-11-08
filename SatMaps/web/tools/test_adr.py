"""adr.py contract tests: parity with the frozen unidesk adr(), today excluded, corporate-action guard (synthetic +
real CCAVENUE / BUILDPRO bars read through bhav_store), short history, IPO min_bars=5, no magic defaults.

Run: python -m pytest web/tools/test_adr.py -q   (from SatMaps, with the Python314 interpreter)"""
import ast, math, os, random, sys
from functools import lru_cache
import pytest

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.abspath(os.path.join(HERE, '..', '..', '..')))   # koreanguy/ so `unidesk` imports
import adr as A
from unidesk.momentum.features.adr_atr import adr as unidesk_adr

PIN = '2026-10-23'   # newest stored session when this test was written; pinned so the real-bar tests stay deterministic


def walk(n, seed=1, start=100.0, rng_pct=3.0):
    """Synthetic daily bars (o, h, l, c) as a bounded random walk. Moves stay inside +-6%: no scale break."""
    r = random.Random(seed); c = start; o_, h_, l_, c_ = [], [], [], []
    for _ in range(n):
        o = c * (1 + r.uniform(-0.01, 0.01)); c = o * (1 + r.uniform(-0.04, 0.04))
        span = o * rng_pct / 100 * r.uniform(0.5, 1.5)
        h = max(o, c) + span * r.random(); l = min(o, c) - span * r.random()
        o_.append(o); h_.append(h); l_.append(l); c_.append(c)
    return o_, h_, l_, c_


def unidesk_pct(h, l, c):
    a = unidesk_adr(h, l, span=20)[-1]
    return None if a is None else a / c[-1] * 100.0


# ---------------------------------------------------------------- parity with the frozen unidesk definition
def test_parity_unidesk_every_prefix_of_a_synthetic_series():
    o, h, l, c = walk(160, seed=7)
    checked = 0
    for i in range(20, len(c)):
        want = unidesk_pct(h[:i + 1], l[:i + 1], c[:i + 1])
        got = A.adr20_pct(h[:i + 1], l[:i + 1], c[:i + 1], o[:i + 1])
        assert got == pytest.approx(want, abs=1e-9), i
        checked += 1
    assert checked == 140


def test_parity_with_and_without_opens():
    o, h, l, c = walk(60, seed=3)
    assert A.adr20_pct(h, l, c) == pytest.approx(A.adr20_pct(h, l, c, o), abs=1e-12)


def test_parity_numpy_input():
    np = pytest.importorskip('numpy')
    o, h, l, c = walk(50, seed=11)
    got = A.adr20_pct(np.array(h), np.array(l), np.array(c), np.array(o))
    assert got == pytest.approx(unidesk_pct(h, l, c), abs=1e-9)


# ---------------------------------------------------------------- real bars through bhav_store
@lru_cache(maxsize=1)
def real_bars():
    bs = pytest.importorskip('bhav_store')
    if not os.path.isdir(bs.BHAV):
        pytest.skip('bhavcopy store not present')
    want = {'RELIANCE', 'TCS', 'INFY', 'HDFCBANK', 'ITC', 'SBIN', 'CCAVENUE', 'BUILDPRO', 'BLSE'}
    out = {s: [] for s in want}
    for d, p in bs.sessions(upto=PIN, since='2026-08-20'):
        best = {}
        for x in bs.rows(p):
            if x['sym'] in want and x['ser'] in ('EQ', 'BE') and None not in (x['o'], x['h'], x['l'], x['c']):
                if x['sym'] not in best or x['ser'] == 'EQ': best[x['sym']] = x
        for s, x in best.items(): out[s].append((d, x['o'], x['h'], x['l'], x['c']))
    if not out['RELIANCE']:
        pytest.skip('no bhav sessions up to the pinned date')
    return out


def cols(rows):
    return ([r[1] for r in rows], [r[2] for r in rows], [r[3] for r in rows], [r[4] for r in rows])


def test_parity_unidesk_on_real_bars_without_corporate_actions():
    rb = real_bars(); n = 0
    for s in ('RELIANCE', 'TCS', 'INFY', 'HDFCBANK', 'ITC', 'SBIN'):
        o, h, l, c = cols(rb[s])
        for i in range(20, len(c)):
            want = unidesk_pct(h[:i + 1], l[:i + 1], c[:i + 1])
            assert A.adr20_pct(h[:i + 1], l[:i + 1], c[:i + 1], o[:i + 1]) == pytest.approx(want, abs=1e-9), (s, i)
            n += 1
    assert n >= 100


# ---------------------------------------------------------------- today is not in its own baseline
def test_excludes_todays_bar():
    o, h, l, c = walk(40, seed=5)
    base = A.adr20_pct(h, l, c, o)
    h2, l2 = list(h), list(l)
    h2[-1] = c[-1] * 1.04; l2[-1] = c[-1] * 0.96            # blow today's range up; close unchanged
    assert A.adr20_pct(h2, l2, c, o) == pytest.approx(base, abs=1e-12)


def test_uses_exactly_the_prior_twenty_bars():
    o, h, l, c = walk(60, seed=9)
    want = sum(h[i] - l[i] for i in range(len(c) - 21, len(c) - 1)) / 20 / c[-1] * 100
    assert A.adr20_pct(h, l, c, o) == pytest.approx(want, abs=1e-12)
    h2, l2 = list(h), list(l); h2[-22] += 50; l2[-22] -= 50   # the 22nd-from-last bar is outside the window
    assert A.adr20_pct(h2, l2, c, o) == pytest.approx(want, abs=1e-12)


def test_scales_inversely_with_todays_close():
    o, h, l, c = walk(40, seed=2)
    c2 = list(c); c2[-1] = c[-1] * 1.05; h2 = list(h); h2[-1] = max(h[-1], c2[-1])
    assert A.adr20_pct(h2, l, c2, o) == pytest.approx(A.adr20_pct(h, l, c, o) / 1.05, rel=1e-9)


# ---------------------------------------------------------------- corporate-action guard: synthetic
def rescale_tail(series, start, factor):
    """Divide every price from index `start` on by `factor` (1:5 split -> factor 5; 1:10 consolidation -> factor 0.1)."""
    o, h, l, c = (list(x) for x in series)
    for i in range(start, len(c)):
        o[i] /= factor; h[i] /= factor; l[i] /= factor; c[i] /= factor
    return o, h, l, c


def split_series(n_total, split_at, factor, seed=4):
    base = walk(n_total, seed=seed, start=1000.0)
    return base, rescale_tail(base, split_at, factor)


def test_split_1_to_5_is_rescaled_to_the_unsplit_adr():
    (bo, bh, bl, bc), (o, h, l, c) = split_series(60, 40, 5)
    d = A.adr20_detail(h, l, c, o)
    assert d.reason == A.OK_RESCALED and d.n_bars == 20 and d.break_back == 19 and d.snapped_ratio == pytest.approx(0.2)
    assert d.value == pytest.approx(unidesk_pct(bh, bl, bc), abs=1e-9)           # exact: the snapped ratio removes the day-move noise
    assert unidesk_pct(h, l, c) != pytest.approx(d.value, rel=0.05)              # the unguarded value is wrong


def test_split_snap_covers_bonus_split_and_consolidation_ratios():
    for factor, ratio in ((2.0, 0.5), (3.0, 1 / 3), (4.0, 0.25), (10.0, 0.1), (0.1, 10.0), (0.5, 2.0), (0.25, 4.0)):
        (bo, bh, bl, bc), (o, h, l, c) = split_series(60, 45, factor)
        d = A.adr20_detail(h, l, c, o)
        assert d.reason == A.OK_RESCALED and d.snapped_ratio == pytest.approx(1 / factor), factor
        assert d.value == pytest.approx(unidesk_pct(bh, bl, bc), abs=1e-9), factor


def test_in_band_standard_ratios_are_not_breaks():
    for factor in (1.5, 4 / 3, 1.25):                                           # 3:2, 4:3, 5:4 sit inside [0.55, 1.80]
        (_, _, _, _), (o, h, l, c) = split_series(60, 45, factor)
        d = A.adr20_detail(h, l, c, o)
        assert d.reason == A.OK and d.break_back is None


def test_unsnappable_break_truncates_and_short_leftover_is_none():
    (_, _, _, _), (o, h, l, c) = split_series(60, 40, 7)                        # 1:7 is not a standard ratio (1/5 is 29% off)
    d = A.adr20_detail(h, l, c, o)
    assert d.reason == A.OK_TRUNCATED and d.n_bars == 19 and d.snapped_ratio is None
    assert d.value == pytest.approx(sum(h[i] - l[i] for i in range(40, 59)) / 19 / c[-1] * 100, abs=1e-12)
    (_, _, _, _), (o, h, l, c) = split_series(40, 28, 7)                        # 11 prior bars on the new scale
    assert A.adr20_pct(h, l, c, o) is None and A.adr20_detail(h, l, c, o).reason == A.SPLIT_SHORT
    assert A.adr20_pct(h, l, c, o, min_bars=5) == pytest.approx(sum(h[i] - l[i] for i in range(28, 39)) / 11 / c[-1] * 100, abs=1e-12)


def test_split_day_move_that_blurs_the_ratio_falls_back_to_truncation():
    (_, _, _, _), (o, h, l, c) = split_series(60, 45, 5)
    c[45] *= 1.17; o[45] *= 1.17; h[45] = max(h[45], c[45], o[45])                                    # +17% split-day print: ratio ~0.23, 15% off 1/5
    assert A.adr20_pct(h, l, c, o) is None                                      # 14 bars left < 15
    d = A.adr20_detail(h, l, c, o, min_bars=5)
    assert d.snapped_ratio is None and d.reason == A.OK_TRUNCATED and d.n_bars == 14


def test_split_on_the_day_itself():
    (bo, bh, bl, bc), (o, h, l, c) = split_series(40, 39, 5)
    d = A.adr20_detail(h, l, c, o)
    assert d.reason == A.OK_RESCALED and d.break_back == 0
    assert d.value == pytest.approx(unidesk_pct(bh, bl, bc), abs=1e-9)
    (_, _, _, _), (o, h, l, c) = split_series(40, 39, 7)
    assert A.adr20_pct(h, l, c, o, min_bars=1) is None


def test_latest_snappable_break_rescales_and_an_unsnappable_older_one_truncates():
    base = walk(60, seed=6, start=1000.0)
    o, h, l, c = rescale_tail(rescale_tail(base, 30, 5), 45, 2)                 # 1:5 at 30 is outside the 21-bar window; 1:2 at 45 is inside
    ref = base                                                                  # both breaks snap, so the series is the unsplit one again
    d = A.adr20_detail(h, l, c, o)
    assert d.break_back == 14 and d.reason == A.OK_RESCALED
    assert d.value == pytest.approx(unidesk_pct(ref[1], ref[2], ref[3]), abs=1e-9)
    o, h, l, c = rescale_tail(rescale_tail(base, 40, 7), 50, 2)                 # 1:7 at 40 (no snap), 1:2 at 50; window is bars 39..59
    d = A.adr20_detail(h, l, c, o)
    assert d.reason == A.OK_TRUNCATED and d.n_bars == 19 and d.break_back == 9


def test_circuit_sized_moves_do_not_trip_the_guard():
    o, h, l, c = walk(40, seed=8)
    for k, mult in ((-5, 1.20), (-12, 0.80), (-20, 1.18)):  # 20% circuit-band extremes stay inside [0.55, 1.80]
        c[k] = c[k - 1] * mult; o[k] = c[k - 1]; h[k] = max(o[k], c[k]); l[k] = min(o[k], c[k])
    d = A.adr20_detail(h, l, c, o)
    assert d.reason == A.OK and d.break_back is None


def test_open_gap_outside_band_is_a_break_even_if_close_recovers():
    o, h, l, c = walk(40, seed=10)
    o[-6] = c[-7] * 0.5; c[-6] = c[-7] * 0.97; h[-6] = max(h[-6], o[-6], c[-6]); l[-6] = min(l[-6], o[-6], c[-6])
    assert A.adr20_detail(h, l, c, o, min_bars=1).break_back == 5
    assert A.adr20_detail(h, l, c).break_back is None     # without opens only closes are checked


def per_bar_mean(h, l, c, n=20):
    return sum((hh - ll) / cc * 100 for hh, ll, cc in zip(h[-n:], l[-n:], c[-n:])) / n


def back_adjusted(rows, break_back, ratio):
    """Reference: multiply every bar before the break by the exact ratio, then apply the plain unidesk formula."""
    o, h, l, c = cols(rows); k = len(c) - 1 - break_back
    for i in range(k):
        h[i] *= ratio; l[i] *= ratio; c[i] *= ratio
    return h, l, c


@pytest.mark.parametrize('sym,back,ratio,tol', [('BUILDPRO', 10, 0.2, 0.05), ('BLSE', 12, 0.5, 0.05), ('CCAVENUE', 3, 10.0, 0.40)])
def test_real_corporate_actions_are_rescaled_in_line_with_the_per_bar_definitions(sym, back, ratio, tol):
    rows = real_bars()[sym]
    o, h, l, c = cols(rows)
    d = A.adr20_detail(h, l, c, o)
    assert d.reason == A.OK_RESCALED and d.break_back == back and d.snapped_ratio == pytest.approx(ratio) and d.n_bars == 20
    hh, ll, cc = back_adjusted(rows, back, ratio)
    assert d.value == pytest.approx(unidesk_pct(hh, ll, cc), abs=1e-9)           # exactly the Edge formula on back-adjusted bars
    # The per-bar-ratio definitions (EP / IPO style, scale-free) land in the same place. CCAVENUE's close fell ~22% over the
    # window and the divide-by-today's-close definition inflates that by design, hence its wider band.
    assert d.value == pytest.approx(per_bar_mean(hh, ll, cc), rel=tol)
    ung = unidesk_pct(h, l, c)
    assert ung > 1.2 * d.value or ung < 0.5 * d.value                            # the unguarded Edge value was badly off


def test_real_buildpro_before_the_split_is_identical_to_unidesk():
    pre = [r for r in real_bars()['BUILDPRO'] if r[0] <= '2026-10-07']
    po, ph, pl, pc = cols(pre)
    assert A.adr20_detail(ph, pl, pc, po).reason == A.OK
    assert A.adr20_pct(ph, pl, pc, po) == pytest.approx(unidesk_pct(ph, pl, pc), abs=1e-9)


# ---------------------------------------------------------------- short history, IPO path, no magic defaults
def test_short_history_is_none():
    o, h, l, c = walk(16, seed=1)
    assert A.adr20_pct(h[:15], l[:15], c[:15], o[:15]) is None      # 14 prior bars < 15
    assert A.adr20_detail(h[:15], l[:15], c[:15]).reason == A.SHORT_HISTORY
    assert A.adr20_pct(h, l, c, o) is not None                      # 15 prior bars
    assert A.adr20_pct([], [], []) is None
    assert A.adr20_pct([5.0], [4.0], [4.5]) is None


def test_ipo_min_bars_5_path_uses_fewer_bars_only_when_history_is_short():
    o, h, l, c = walk(8, seed=12)                                   # 7 prior bars
    assert A.adr20_pct(h, l, c, o) is None
    got = A.adr20_pct(h, l, c, o, min_bars=5)
    assert got == pytest.approx(sum(h[i] - l[i] for i in range(0, 7)) / 7 / c[-1] * 100, abs=1e-12)
    assert A.adr20_pct(h[:5], l[:5], c[:5], min_bars=5) is None     # 4 prior bars
    assert A.adr20_pct(h[:6], l[:6], c[:6], min_bars=5) is not None
    o, h, l, c = walk(40, seed=13)                                  # long history: min_bars does not shrink the window
    assert A.adr20_pct(h, l, c, o, min_bars=5) == pytest.approx(A.adr20_pct(h, l, c, o, min_bars=15), abs=1e-12)


def test_bad_inputs_are_none_or_errors_never_numbers():
    o, h, l, c = walk(40, seed=14)
    nan = math.nan
    cn = list(c); cn[-1] = nan
    assert A.adr20_pct(h, l, cn) is None
    cz = list(c); cz[-1] = 0.0
    assert A.adr20_pct(h, l, cz) is None
    hn, ln = [nan] * 40, [nan] * 40
    assert A.adr20_pct(hn, ln, c) is None
    hs = list(h); ls = list(l)
    for i in range(10, 25): hs[i] = nan                             # suspended days are skipped, not zero-range days
    d = A.adr20_detail(hs, ls, c)
    valid = [hs[i] - ls[i] for i in range(39) if hs[i] == hs[i]][-20:]
    assert d.n_bars == 20 and d.value == pytest.approx(sum(valid) / 20 / c[-1] * 100, abs=1e-12)
    assert A.adr20_pct([None] * 30, [None] * 30, [None] * 30) is None
    with pytest.raises(ValueError):
        A.adr20_pct(h, l[:-1], c)
    with pytest.raises(ValueError):
        A.adr20_pct(h, l, c, min_bars=0)


def test_no_magic_default_constants_in_the_module():
    tree = ast.parse(open(os.path.join(HERE, 'adr.py'), encoding='utf-8').read())
    banned = {99, 99.0, 2.5, 0, 0.0}
    returns = [n for n in ast.walk(tree) if isinstance(n, ast.Return) and isinstance(n.value, ast.Constant)]
    assert all(r.value.value not in banned for r in returns)         # no `return 0` / `return 99` / `return 2.5`
    consts = {n.value for n in ast.walk(tree) if isinstance(n, ast.Constant) and isinstance(n.value, (int, float)) and not isinstance(n.value, bool)}
    assert not ({99, 99.0, 2.5} & consts)


def test_random_garbage_never_yields_a_default():
    r = random.Random(99); seen_none = seen_val = 0
    for _ in range(400):
        n = r.randint(0, 30)
        h = [r.choice([math.nan, 0.0, -1.0, 10 + r.random() * 5, 10 + r.random() * 5]) for _ in range(n)]
        l = [r.choice([math.nan, 0.0, 9 + r.random(), 9 + r.random()]) for _ in range(n)]
        c = [r.choice([math.nan, 0.0, 9.5 + r.random(), 9.5 + r.random()]) for _ in range(n)]
        v = A.adr20_pct(h, l, c, min_bars=r.choice([1, 5, 15]))
        if v is None: seen_none += 1
        else:
            seen_val += 1
            assert math.isfinite(v) and v > 0 and v not in (99.0, 2.5)
    assert seen_none > 0 and seen_val > 0


def test_definition_stamp():
    assert A.ADR_DEFINITION == "edge_v1: mean(H-L, prior 20 bars) / close_today * 100; split-guarded; None if < min_bars"


# ---------------------------------------------------------------- build_leaders.py F1: the VCP "ready" dry-up term must run
def _leaders_vcp():
    """build_leaders.py runs a whole build at import, so lift just R, swings() and vcp() out of the source."""
    src = open(os.path.join(HERE, 'build_leaders.py'), encoding='utf-8').read(); tree = ast.parse(src)
    keep = [n for n in tree.body if (isinstance(n, ast.Assign) and any(getattr(t, 'id', None) == 'R' for t in n.targets))
            or (isinstance(n, ast.FunctionDef) and n.name in ('swings', 'vcp'))]
    assert len(keep) == 3
    from tt_rules import TT
    ns = {'TT': TT}
    exec(compile(ast.Module(body=keep, type_ignores=[]), 'build_leaders_lifted', 'exec'), ns)
    return ns['vcp'], ns['R']


def _flat_tail_base(vol_last10):
    """70 bars: climb to a peak, pull back ~10%, recover to just under the peak and sit tight; adr 2."""
    pts = [(0, 100.0), (30, 120.0), (40, 108.0), (55, 118.9), (69, 118.7)]
    c = []
    for (i0, p0), (i1, p1) in zip(pts, pts[1:]):
        for i in range(i0, i1): c.append(p0 + (p1 - p0) * (i - i0) / (i1 - i0))
    c.append(pts[-1][1]); n = len(c)
    h = [x * 1.003 for x in c]; l = [x * 0.997 for x in c]; o = list(c)
    v = [1000.0] * (n - 10) + [vol_last10] * 10                    # v10 / prior-50 average = vol_last10 / 1000
    return o, h, l, c, v


def test_leaders_vcp_ready_needs_volume_dry_up():
    vcp, R = _leaders_vcp()
    dry_ok = vcp(*_flat_tail_base(700.0), 2.0)
    assert dry_ok['dry'] == pytest.approx(0.7) and dry_ok['tight'] and dry_ok['ready'] is True
    wet = vcp(*_flat_tail_base(1490.0), 2.0)                          # same price base, volume 1.49x its prior average
    assert wet['dry'] == pytest.approx(1.49) and wet['tight'] and wet['dist'] == dry_ok['dist']
    assert wet['ready'] is False                                      # before the F1 fix this read True
    assert vcp(*_flat_tail_base(1490.0), None) is None                # no ADR: no read at all, no fallback band


def test_leaders_burst_with_unknown_adr_does_not_fire():
    vcp, R = _leaders_vcp()
    src = open(os.path.join(HERE, 'build_leaders.py'), encoding='utf-8').read(); tree = ast.parse(src)
    keep = [n for n in tree.body if isinstance(n, ast.FunctionDef) and n.name == 'burst']
    import statistics
    ns = {'R': R, 'st': statistics}; exec(compile(ast.Module(body=keep, type_ignores=[]), 'lifted_burst', 'exec'), ns)
    n = 40; c = [100.0] * (n - 1) + [106.0]; o = [100.0] * (n - 1) + [100.5]
    h = [x * 1.002 for x in c]; l = [x * 0.998 for x in c]; h[-1], l[-1] = 106.1, 100.2
    v = [1000.0] * (n - 1) + [3000.0]; ds = [f'd{i}' for i in range(n)]
    b = ns['burst'](o, h, l, c, v, 2.0, ds)
    assert b is not None and b['kind'] == '4%' and b['ago'] == 0       # fires with a known ADR
    assert ns['burst'](o, h, l, c, v, None, ds) is None               # unknown ADR: fail closed, no 99 / 0 fallback
    assert ns['burst'](o, h, l, c, v, 0.0, ds) is None
