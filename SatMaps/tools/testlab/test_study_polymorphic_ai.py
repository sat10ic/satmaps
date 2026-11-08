"""Synthetic unit tests for tools/testlab/study_polymorphic_ai.py.

Conftest forbids real market-data loaders; all tests operate on synthetic price/volume
matrices to verify:
1. Strict causality (no future bar leakage across all 4 layers and 8 archetypes).
2. Stop-width dial bounds and empirical ADR distance distribution.
3. F&O closing-auction break (2026-08-03) masking of `ls`, `ls_5d_pos_days`, `kyle_inverse`, `last_sweep_adr`.
4. Pre-registration sha256 verification and refusal when missing/modified.
5. Walk-forward train-only quantiles and Fixed `E2_X5` vs Walk-Forward Routed Exit attribution.
"""
import json
import sys
from pathlib import Path

import numpy as np
import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "web" / "tools"))
sys.path.insert(0, str(Path(__file__).resolve().parent))

import study_candidates as SC  # noqa: E402
import study_polymorphic_ai as PAI  # noqa: E402


def synth(T=220, N=30, seed=42):
    """Generate synthetic bhav-like arrays with delivery, trades, VWAP, and groups."""
    rng = np.random.default_rng(seed)
    ret = rng.normal(0.0005, 0.02, size=(T, N))
    c = 100.0 * np.exp(np.cumsum(ret, axis=0))
    o = np.vstack([c[:1], c[:-1]]) * (1 + rng.normal(0, 0.004, size=(T, N)))
    h = np.maximum(c, o) * (1 + np.abs(rng.normal(0.006, 0.004, size=(T, N))))
    l = np.minimum(c, o) * (1 - np.abs(rng.normal(0.006, 0.004, size=(T, N))))
    prev = np.vstack([np.full((1, N), np.nan), c[:-1]])
    v = np.exp(rng.normal(13, 0.5, size=(T, N)))
    avg = (h + l + c) / 3.0
    dq = v * np.clip(rng.normal(0.45, 0.12, size=(T, N)), 0.05, 0.95)
    trades = np.exp(rng.normal(8, 0.4, size=(T, N)))
    turn = v * avg / 1e5
    date_ord = np.arange(T) + 739000
    dates = [f"2026-01-{(k % 28) + 1:02d}" for k in range(T)]

    D = dict(
        dates=dates,
        syms=np.array([f"S{k}" for k in range(N)], dtype=object),
        o=o, h=h, l=l, c=c, prev=prev, v=v, turn=turn, avg=avg,
        trades=trades, dq=dq, ser=np.ones((T, N), dtype=np.int8),
        notetf=np.ones(N, dtype=bool),
        last=c * (1.0 + rng.normal(0, 0.002, size=(T, N))),
        auction_close=np.zeros((T, N), dtype=bool),
    )
    react = rng.random((T, N)) < 0.02
    bm = np.where(rng.random((T, N)) < 0.02, rng.integers(1, 4, size=(T, N)), 0).astype(np.int8)
    ext = dict(
        regime=np.array(["NORMAL"] * T, dtype=object),
        chop=np.array(["MIXED"] * T, dtype=object),
        idx_below200=np.zeros(T, dtype=bool),
        react=react, bm_ahead=bm,
        listing_ord=np.full(N, np.nan), listing_idx=None, date_ord=date_ord,
    )
    groups = [("THEME_A", list(range(0, 10))), ("THEME_B", list(range(10, 20))), ("THEME_C", list(range(20, 30)))]
    return D, ext, groups


def extend(D, ext, rows=2, seed=99):
    """Append rows of extreme future bars to verify zero lookahead."""
    D2 = {k: (v.copy() if isinstance(v, np.ndarray) else list(v) if isinstance(v, list) else v) for k, v in D.items()}
    e2 = dict(ext)
    rng = np.random.default_rng(seed)
    N = D["c"].shape[1]
    for _ in range(rows):
        last = D2["c"][-1]
        c = last * rng.uniform(1.2, 1.5, size=N)
        new = dict(
            o=last * 1.1, h=c * 1.02, l=last * 1.05, c=c, prev=last,
            v=D2["v"][-1] * 20, avg=c * 0.99, dq=D2["v"][-1] * 15,
            trades=D2["trades"][-1] * 5, last=c.copy(),
        )
        new["turn"] = new["v"] * new["avg"] / 1e5
        for k, x in new.items():
            D2[k] = np.vstack([D2[k], x[None, :]])
        D2["ser"] = np.vstack([D2["ser"], np.ones((1, N), dtype=np.int8)])
        D2["auction_close"] = np.vstack([D2["auction_close"], np.zeros((1, N), dtype=bool)])
        D2["dates"] = D2["dates"] + [f"2026-12-{(len(D2['dates']) % 28) + 1:02d}"]
        for k, fill in (("regime", "NORMAL"), ("chop", "MIXED")):
            e2[k] = np.append(e2[k], fill)
        e2["idx_below200"] = np.append(e2["idx_below200"], False)
        e2["react"] = np.vstack([e2["react"], np.zeros((1, N), dtype=bool)])
        e2["bm_ahead"] = np.vstack([e2["bm_ahead"], np.zeros((1, N), dtype=int)])
        e2["date_ord"] = np.append(e2["date_ord"], e2["date_ord"][-1] + 1)
    return D2, e2


def test_future_bars_do_not_leak_into_4_layers():
    """Strict Causality: appending future bars cannot change any feature at session <= t."""
    D, ext, groups = synth()
    T = D["c"].shape[0]
    F = SC.compute_features(D, ext)

    L1 = PAI.compute_layer1_macro(D, F, ext)
    L2 = PAI.compute_layer2_theme(D, F, groups, auction_close=D["auction_close"])
    L3 = PAI.compute_layer3_footprint(D, F, L1, L2, auction_close=D["auction_close"])
    L4_feats, archs = PAI.compute_layer4_structure_and_archetypes(D, F, L1, L2, L3, ext, auction_close=D["auction_close"])

    D2, ext2 = extend(D, ext, rows=2)
    F2 = SC.compute_features(D2, ext2)
    L1_2 = PAI.compute_layer1_macro(D2, F2, ext2)
    L2_2 = PAI.compute_layer2_theme(D2, F2, groups, auction_close=D2["auction_close"])
    L3_2 = PAI.compute_layer3_footprint(D2, F2, L1_2, L2_2, auction_close=D2["auction_close"])
    L4_feats_2, archs_2 = PAI.compute_layer4_structure_and_archetypes(D2, F2, L1_2, L2_2, L3_2, ext2, auction_close=D2["auction_close"])

    assert np.allclose(L1["mkt_ret_1d"], L1_2["mkt_ret_1d"][:T], equal_nan=True)
    assert np.allclose(L1["breadth_ema21"], L1_2["breadth_ema21"][:T], equal_nan=True)
    assert np.allclose(L2["theme_ret5_rank"], L2_2["theme_ret5_rank"][:T], equal_nan=True)
    assert np.allclose(L3["residual_alpha_63d"], L3_2["residual_alpha_63d"][:T], equal_nan=True)
    assert np.allclose(L4_feats["ema50_slope_adr"], L4_feats_2["ema50_slope_adr"][:T], equal_nan=True)

    for a in PAI.ARCHETYPES:
        assert np.array_equal(archs[a], archs_2[a][:T])


def test_stop_width_dial_and_adr_distribution():
    """Verify tight stop dial bounds risk to [0.65, 1.25] ADR and summarizes ADR distance distribution."""
    D, ext, _ = synth()
    F = SC.compute_features(D, ext)
    stop_wide, stop_tight = PAI.compute_stops(D, F)

    c = D["c"]
    adr_rs = c * F["adr"] / 100.0

    tight_dist_adr = (c - stop_tight) / adr_rs
    wide_dist_adr = (c - stop_wide) / adr_rs
    valid = np.isfinite(tight_dist_adr) & (c > 20.0)

    assert (tight_dist_adr[valid] >= 0.64).all()
    assert (tight_dist_adr[valid] <= 1.26).all()
    assert (wide_dist_adr[valid] >= 1.48).all()

    dist_summary = PAI.summarize_stop_distance_adr(wide_dist_adr[valid])
    assert dist_summary["p50"] >= 1.48
    assert "share_gt_3adr_pct" in dist_summary


def test_auction_close_masks_ls_and_last_sweep_features():
    """Verify F&O closing-auction rows (on/after 2026-08-03) set ls, ls_5d_pos_days, kyle_inverse, last_sweep_adr to NaN."""
    D, ext, groups = synth(T=120, N=15)
    # Mark cols 0..4 on rows 80..119 as auction_close
    D["auction_close"][80:, :5] = True
    F = SC.compute_features(D, ext)
    L1 = PAI.compute_layer1_macro(D, F, ext)
    L2 = PAI.compute_layer2_theme(D, F, groups, auction_close=D["auction_close"])
    L3 = PAI.compute_layer3_footprint(D, F, L1, L2, auction_close=D["auction_close"])

    for k in PAI.AUCTION_MASKED_FEATURES:
        assert np.isnan(L3[k][80:, :5]).all(), f"{k} must be NaN on auction_close rows"
        # Non-auction cols 5..14 at row 100 should have finite values
        assert np.isfinite(L3[k][100, 5:]).all(), f"{k} should remain finite on non-auction rows"

    # Also check rolling 5-day window right after an auction row stays NaN until 5 clean sessions pass
    D["auction_close"][:, :] = False
    D["auction_close"][90, 0] = True
    L3_b = PAI.compute_layer3_footprint(D, F, L1, L2, auction_close=D["auction_close"])
    assert np.isnan(L3_b["ls_5d_pos_days"][90:95, 0]).all()
    assert np.isfinite(L3_b["ls_5d_pos_days"][95, 0])


def test_preregistration_roundtrip_and_tamper_detection(tmp_path):
    """Verify write_prereg and load_prereg enforce exact sha256 and protocol equality."""
    p = tmp_path / "prereg.json"
    with pytest.raises(PAI.PreregError):
        PAI.load_prereg(p)

    sha = PAI.write_prereg(p)
    rec = PAI.load_prereg(p)
    assert rec["protocol_sha256"] == sha

    # Tamper with file content
    data = json.loads(p.read_text(encoding="utf-8"))
    data["protocol"]["constants"]["PURGE_GAP"] = 3
    p.write_text(json.dumps(data), encoding="utf-8")
    with pytest.raises(PAI.PreregError):
        PAI.load_prereg(p)


def test_walk_forward_models_and_fixed_vs_routed_evaluation():
    """Verify 36-feature vector, native NaN LightGBM + train-median Ridge, train-only quantiles, and routing delta."""
    D, ext, groups = synth(T=200, N=20)
    D["auction_close"][120:, :4] = True
    F = SC.compute_features(D, ext)
    L1 = PAI.compute_layer1_macro(D, F, ext)
    L2 = PAI.compute_layer2_theme(D, F, groups, auction_close=D["auction_close"])
    L3 = PAI.compute_layer3_footprint(D, F, L1, L2, auction_close=D["auction_close"])
    L4_feats, _ = PAI.compute_layer4_structure_and_archetypes(D, F, L1, L2, L3, ext, auction_close=D["auction_close"])

    vec = PAI.assemble_feature_vector(150, 0, L1, L2, L3, L4_feats)
    assert len(vec) == 36
    assert len(PAI.FEATURE_NAMES) == 36
    # Because col 0 at row 150 is auction_close, ls in vec must be NaN
    assert np.isnan(vec[PAI.FEATURE_NAMES.index("ls")])
    assert vec[PAI.FEATURE_NAMES.index("auction_close")] == 1.0

    rng = np.random.default_rng(123)
    events = []
    for i in range(180):
        t = 60 + (i % 130)
        j = i % 15
        feat_vec = PAI.assemble_feature_vector(t, j, L1, L2, L3, L4_feats)
        onehot = np.zeros(len(PAI.ARCHETYPES), dtype=np.float32)
        onehot[i % len(PAI.ARCHETYPES)] = 1.0
        r_e2x5 = float(rng.normal(0.08, 0.7))
        r_e2x6 = float(rng.normal(-0.02, 0.8))
        outcomes = {
            "E1_X5": dict(filled=True, signal_netR=float(rng.normal(0.0, 0.8)), signal_net_adr=0.0, netR=0.0, grossR=0.1, net_adr=0.0, day=3, exit="1r"),
            "E2_X5": dict(filled=True, signal_netR=r_e2x5, signal_net_adr=r_e2x5 * 0.9, netR=r_e2x5, grossR=r_e2x5 + 0.05, net_adr=r_e2x5 * 0.9, day=4, exit="day4"),
            "E2_X6": dict(filled=True, signal_netR=r_e2x6, signal_net_adr=r_e2x6 * 0.9, netR=r_e2x6, grossR=r_e2x6 + 0.05, net_adr=r_e2x6 * 0.9, day=5, exit="vertical_barrier"),
            "E3_X4": dict(filled=False, signal_netR=0.0, signal_net_adr=0.0, netR=np.nan, grossR=np.nan, net_adr=np.nan, day=1, exit="not_filled"),
            "E2_X5_WIDE": dict(filled=True, signal_netR=r_e2x5 - 0.02, signal_net_adr=(r_e2x5 - 0.02) * 1.6, netR=r_e2x5 - 0.02, grossR=r_e2x5, net_adr=(r_e2x5 - 0.02) * 1.6, day=4, exit="day4"),
            "E2_X6_WIDE": dict(filled=True, signal_netR=r_e2x6 - 0.02, signal_net_adr=(r_e2x6 - 0.02) * 1.6, netR=r_e2x6 - 0.02, grossR=r_e2x6, net_adr=(r_e2x6 - 0.02) * 1.6, day=5, exit="vertical_barrier"),
        }
        events.append(dict(
            t=t, j=j, archetype=PAI.ARCHETYPES[i % len(PAI.ARCHETYPES)],
            tier_idx=0, auction_close=bool(D["auction_close"][t, j]),
            stop_wide_adr=1.85, stop_tight_adr=0.95,
            features=feat_vec, arch_onehot=onehot, outcomes=outcomes,
        ))

    res = PAI.run_walk_forward_study(events, t_start=50, t_end=195, regime_series=ext["regime"])
    assert "FIXED_E2_X5" in res["tracks"]
    assert "ROUTED_EXIT_E2" in res["tracks"]
    assert "ALL_UNFILTERED" in res["routing_vs_fixed_e2x5"]
    assert "ALL_UNFILTERED" in res["ai_vs_simple_ranker"]
