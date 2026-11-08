"""VG-03 contract tests: the soft margin must never launder a hard veto, and a gate that
misses its floor by 0.5% must read NEAR instead of FAIL."""
import shared_selection as SM


def stock(**kw):
    base = dict(s='TEST', adtv=26.0, adr=3.2, adrmax=7.4, rs=96, tp=8, hard=False, hflag=[], why=[],
                plan=dict(room=3.4, stopAdr=1.1, stopPct=3.8, rr=3.4),
                selection=dict(status='READY', quality=dict(metrics=dict(
                    efficiency=dict(status='KNOWN', ratio=0.38, window=40, positive=True),
                    tightness=dict(status='KNOWN', run=5, tolerance=1.5),
                    volumeEvents=[dict(d='2026-08-18', type='HVQ63')] * 2,
                    volumeCoverage=True))))
    base.update(kw)
    return base


def test_layer_a_veto_wins_over_a_perfect_pillar_set():
    sm = SM.score(stock(adtv=1.2))            # illiquid: hard safety veto
    assert sm['layerAVetoes']['allClear'] is False
    assert sm['tier'] == SM.VETOED
    assert sm['nearMiss'] is False
    sm = SM.score(stock(hard=True))           # surveillance: binary veto
    assert sm['tier'] == SM.VETOED


def test_a_supply_wall_under_one_r_demotes_and_never_vetoes():
    sm = SM.score(stock(plan=dict(room=0.6, stopAdr=1.1)))
    assert sm['tier'] == SM.FORMING_WATCH, sm
    assert sm['supplyWall'] is True and 'SUPPLY_WALL' in sm['hazards']
    assert sm['layerAVetoes']['overheadRoomOk'] is True     # the wall is a demotion, not a Layer A veto
    assert sm['layerAVetoes']['allClear'] is True


def test_surveillance_veto_is_binary():
    assert SM.score(stock(hard=True))['tier'] == SM.VETOED


def test_adr_expansion_just_under_the_floor_reads_near_not_fail():
    # the vol gate is relative now: ADRMAX / ADR20 (stock() carries adr=3.2), floor 1.5, soft margin 15% -> NEAR from 1.275
    sm = SM.score(stock(adrmax=4.66, adr=3.2))
    vol = [g for g in sm['gates'] if g['id'] == 'vol'][0]
    assert vol['status'] == 'NEAR', vol
    assert vol['value'] == '1.46x'
    assert 0.96 <= vol['pctOfThreshold'] <= 0.98
    assert sm['tier'] == SM.NEAR_MISS_READY, sm
    assert sm['pillars']['alphaRankScore'] >= SM.NEAR_TIER_MIN


def test_strict_ready_needs_all_five_passes():
    sm = SM.score(stock())
    assert [g['status'] for g in sm['gates']] == ['PASS'] * 5
    assert sm['tier'] == SM.STRICT_READY


def test_two_near_gates_is_forming_not_actionable():
    # two hard gates near: the vol gate (1.46x vs 1.5x) and the room gate (1.1R vs 1.2R)
    sm = SM.score(stock(adrmax=4.66, adr=3.2, plan=dict(room=1.1, stopAdr=1.1), selection=dict(status='READY', quality=dict(metrics=dict(
        efficiency=dict(status='KNOWN', ratio=0.38, window=40, positive=True),
        tightness=dict(status='KNOWN', run=5, tolerance=1.5),
        volumeEvents=[dict(d='2026-08-18', type='HVQ63')] * 2, volumeCoverage=True)))))
    assert sm['tier'] == SM.FORMING_WATCH


def test_geometric_mean_penalises_one_dead_pillar():
    dead = SM.score(stock(selection=dict(status='READY', quality=dict(metrics=dict(
        efficiency=dict(status='KNOWN', ratio=0.38, window=40, positive=True),
        tightness=dict(status='KNOWN', run=0, tolerance=1.5),
        volumeEvents=[], volumeCoverage=False)))))
    assert dead['pillars']['participation'] == 0.0
    assert dead['pillars']['alphaRankScore'] < 40


def test_bottleneck_counts_sum_to_the_cohort():
    cohort = [SM.score(stock()), SM.score(stock(adrmax=5.7)), SM.score(stock(adtv=1.0))]
    bn = SM.gate_bottleneck(cohort)
    assert bn['cohorts'] == 3
    for gid, g in bn['gates'].items():
        assert g['pass'] + g['near'] + g['fail'] == 3, (gid, g)
    assert sum(bn['tiers'].values()) == 3


def test_a_stop_just_over_one_and_a_half_days_reads_near():
    sm = SM.score(stock(plan=dict(room=3.4, stopAdr=1.6, stopPct=4.4, rr=3.2)))
    tight = [g for g in sm['gates'] if g['id'] == 'tight'][0]
    assert tight['parts'] == dict(run='PASS', stop='NEAR'), tight
    assert tight['status'] == 'NEAR'
    assert sm['tier'] == SM.NEAR_MISS_READY


def test_open_sky_counts_as_clear_room_not_unknown():
    sm = SM.score(stock(plan=dict(room=None, stopAdr=1.1), room=dict(openSky=True)))
    assert sm['gates'][4]['status'] == 'PASS' and sm['gates'][4]['value'] == 'clear'
    assert sm['layerAVetoes']['allClear'] is True


def test_every_gate_carries_a_plain_label_and_a_reading():
    for g in SM.score(stock())['gates']:
        assert g['label'] and g['value']
        assert g['status'] in ('PASS', 'NEAR', 'FAIL')


def test_path_gate_is_soft_it_never_decides_the_tier_wave2d():
    choppy = dict(status='KNOWN', ratio=0.05, window=40, positive=True)
    base = stock()
    metrics = dict(base['selection']['quality']['metrics'], efficiency=choppy)
    sm = SM.score(stock(selection=dict(status='READY', quality=dict(metrics=metrics))))
    path = [g for g in sm['gates'] if g['id'] == 'path'][0]
    assert path['status'] == 'FAIL' and path['soft'] is True          # still shown as a pill
    assert sm['tier'] == SM.STRICT_READY                              # but the four hard gates decide the tier
    assert sm['pathEfficiency'] == 'choppy'
    assert SM.score(stock())['pathEfficiency'] == 'smooth'
    # a choppy path still lowers the soft trend pillar, so it feeds the alpha rank without vetoing
    assert sm['pillars']['trendBeta'] < SM.score(stock())['pillars']['trendBeta']
    # a hard-gate failure still blocks STRICT_READY even with a smooth path
    bad = SM.score(stock(plan=dict(room=0.1, stopAdr=1.1)))
    assert bad['tier'] != SM.STRICT_READY
    bn = SM.gate_bottleneck([sm, SM.score(stock())])
    assert bn['gates']['path']['soft'] is True and bn['gates']['room']['soft'] is False


def test_path_word_survives_the_json_float_window_wave2d():
    metrics = dict(stock()['selection']['quality']['metrics'], efficiency=dict(status='KNOWN', ratio=0.05, window=60.0, positive=True))
    sm = SM.score(stock(selection=dict(status='READY', quality=dict(metrics=metrics))))
    assert sm['pathEfficiency'] == 'choppy'
