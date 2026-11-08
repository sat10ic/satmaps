"""Fair, pre-registered replication of two results from Gemini's polymorphic study (build-graph node RB_ROUTER_REPL).

Claim 1 (action router): ROUTED_ALL4 beat FIXED_E2_X5 by +0.1002R [+0.0394, +0.1593] on the full OOS pool, with 96.3% of events switched.
  The router scores a non-fill as 0R, and E1 buy-stops / E3 limits often do not fill, so part of the lift can be abstention. This script
  re-uses Gemini's own event builder and walk-forward (study_polymorphic_ai.py is imported, never edited) and decomposes the lift:
    (a) abstention          events routed to an action that did not fill (the R they avoided)
    (b) fill selection      E1 (buy-stop) / E3 (limit) trades: they exist only when price breaks out / dips
    (c) per-trade           E2_X6 vs E2_X5: same entry, stop and fill, only the exit differs
  and separates each part into what a random router with the SAME action mix would earn (mechanical) and the router's skill beyond that.

Claim 2 (breadth): Gemini's split-count importance ranks breadth first; the payoff-model study found breadth <= 0 by permutation.
  One harness (walk-forward by date blocks, purge >= 10 sessions, LightGBM binary win + regression on net R) is run on BOTH feature sets and
  reports (i) split-count and gain importance, (ii) permutation importance of the breadth group (OOS), (iii) a drop-group ablation (OOS log-loss
  and top-K net R) with random same-size groups as a null, (iv) placebo date-level columns, and (v) breadth_sma50 terciles as a cell axis.

Rules: prereg.json + sha256 is verified before anything is loaded (the runner refuses otherwise); costs are the studies' own (snipe_ledger.tier_costs,
inside every net R); the word PROVEN is never written.
"""
from __future__ import annotations

import argparse
import contextlib
import datetime as dt
import gc
import hashlib
import json
import sys
import time
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple

import numpy as np

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "web" / "tools"))
sys.path.insert(0, str(Path(__file__).resolve().parent))

import study_candidates as SC  # noqa: E402  (NOT modified)
import study_polymorphic_ai as SPA  # noqa: E402  (NOT modified; Gemini's code)
import study_payoff_model as SPM  # noqa: E402  (NOT modified; our model study)

OUT_DIR = ROOT / "design" / "data" / "router_repl"
PREREG_PATH = OUT_DIR / "prereg.json"
RESULTS_PATH = OUT_DIR / "results.json"
CACHE_DIR = OUT_DIR / "_cache"
REPORT_PATH = ROOT / "design" / "ROUTER_BREADTH_REPLICATION_2026-11.md"

SEED = 20261101
BOOT = 2000
PURGE = 10                         # sessions; the rule is >= 10 (Gemini's own PURGE_GAP is 10)
MIN_PURGE = 10
PERM_REPEATS = 3
NULL_GROUPS_PERM = 30
NULL_GROUPS_ABL_G = 6
NULL_GROUPS_ABL_P = 4
NULL_GROUP_SIZE = 4
KS = (5, 10)
BLOCK_LEN = 10                     # moving-block bootstrap length (sessions) for tercile spreads
G_BLOCK_STEP = 20                  # Gemini's REFIT_STEP
GEMINI_REF = dict(delta=0.1002, ci95=[0.0394, 0.1593], pct_switched=96.3, tolerance=0.005)
ACTIONS = list(SPA.ACTIONS)        # E1_X5, E2_X5, E2_X6, E3_X4
FIXED_ACTION = "E2_X5"
I_E1, I_E2X5, I_E2X6, I_E3 = (ACTIONS.index(a) for a in ("E1_X5", "E2_X5", "E2_X6", "E3_X4"))
OUT_KEYS = ACTIONS + ["E2_X5_WIDE", "E2_X6_WIDE"]

# ---- Claim 2 feature groups -------------------------------------------------------------------------------------------------------------
G_BREADTH_PRIMARY = ["breadth_ema21", "breadth_sma50", "breadth_thrust_5d", "mkt_dispersion"]       # Gemini's four named features
G_BREADTH_STRICT = ["breadth_ema21", "breadth_sma50", "breadth_thrust_5d", "nh_nl_20d"]              # breadth proper (no dispersion)
G_LAYER1 = ["mkt_ret_1d", "mkt_ret_5d", "mkt_er15", "breadth_ema21", "breadth_sma50", "breadth_thrust_5d", "nh_nl_20d", "mkt_dispersion"]
G_MARKET_OTHER = [c for c in G_LAYER1 if c not in G_BREADTH_PRIMARY]
G_NULL_POOL_EXCLUDE = set(G_LAYER1) | {"auction_close"}
P_BREADTH = [k for k, g in SPM.GROUP_OF.items() if g == "breadth"]
P_THEME = [k for k, g in SPM.GROUP_OF.items() if g in ("theme", "sub_theme")]
P_REGIME = [k for k, g in SPM.GROUP_OF.items() if g == "regime"]
P_NULL_POOL_EXCLUDE = set(P_BREADTH) | set(P_REGIME) | {"auction_close", "tier_code", "fno_flag"}

G_LGB = dict(max_depth=3, num_leaves=7, min_child_samples=20, learning_rate=0.05, n_estimators=80, subsample=0.8, colsample_bytree=0.8)
P_LGB = dict(max_depth=4, num_leaves=15, min_child_samples=200, learning_rate=0.05, n_estimators=80, subsample=0.8, subsample_freq=1,
             colsample_bytree=0.7, reg_lambda=10.0)


def _sha_file(path: Path) -> str:
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def build_protocol(with_hashes: bool = True) -> dict:
    here = Path(__file__).resolve().parent
    frozen = {}
    if with_hashes:
        frozen = {
            "study_polymorphic_ai.py": _sha_file(here / "study_polymorphic_ai.py"),
            "study_payoff_model.py": _sha_file(here / "study_payoff_model.py"),
        }
    return {
        "study": "router_breadth_replication",
        "node": "RB_ROUTER_REPL",
        "owner_stance": "Gemini's work is taken seriously: find what is real in it, do not dismiss it.",
        "frozen_inputs": frozen,
        "gemini_reference": GEMINI_REF,
        "claim1": {
            "statement": "ROUTED_ALL4 (walk-forward choice per event among E1_X5, E2_X5, E2_X6, E3_X4; non-fill = 0R) beats FIXED_E2_X5 on the full OOS pool.",
            "reproduce": "Gemini's pipeline is re-run as-is (SPA.run_study) and compared with its stored number; this script rebuilds the same events and calls SPA.run_walk_forward_study with its evaluator replaced by a recorder (no model or event logic is edited).",
            "scoring": "signal-level: a non-fill scores 0R / 0 ADR; the fixed baseline E2_X5 always fills. R and ADR units; ADR units are the cross-action comparable unit because R denominators differ (E3 risk = 1.0 ADR, E1/E2 risk = tight stop).",
            "decomposition": {
                "identity": "delta_i = S_i(router action) - S_i(E2_X5) = a_i + b_i + c_i exactly",
                "a_abstention": "routed action did not fill: contribution = -S_i(E2_X5), i.e. the E2_X5 R avoided",
                "b_fill_selection": "routed to E1_X5 or E3_X4 and filled: contribution = r_i(action) - r_i(E2_X5) (paired on the same event)",
                "c_per_trade": "routed to E2_X6: contribution = r_i(E2_X6) - r_i(E2_X5) (same entry, stop, fill; only the exit differs)",
                "mechanical_benchmark": "a router that picks each action with the router's own overall action frequencies independently of the features; its expected per-event contribution is computed for each part. skill = actual - mechanical.",
            },
            "baselines": ["always E1_X5", "always E2_X5", "always E2_X6", "always E3_X4", "skip all (0R)"],
            "also_reported": "lift per signal and per FILLED trade, both OOS halves, ADR units, wider of date- and stock-clustered 95% bootstrap CIs",
            "verdict_rules": {
                "NOT REPRODUCED": f"|re-run delta - {GEMINI_REF['delta']}| > {GEMINI_REF['tolerance']} OR the re-run delta CI-low <= 0",
                "REAL EDGE": "reproduced AND total skill (beyond the mechanical mix) has CI-low > 0 in R units AND ADR units AND is > 0 in both halves AND the router beats every simple fixed baseline (paired difference CI-low > 0 in R units)",
                "ABSTENTION ONLY": "reproduced but the REAL EDGE bar is not met",
            },
        },
        "claim2": {
            "statement": "Breadth (breadth_sma50, breadth_ema21, breadth_thrust_5d, mkt_dispersion) is the top ranker input and matters for ranking.",
            "feature_sets": {"G": "Gemini's 36 features + 8 archetype one-hots on its 9,257 candidate events; target = E2_X5 net R (fixed mode)",
                            "P": "the payoff-model study's 92 features on its 204k liquid stock-day pool; target = T15 net R"},
            "harness": {
                "folds": "G: blocks of 20 sessions from window-session 80; P: calendar months (make_folds, first 4 months train-only); train rows t <= first_test - 1 - PURGE; PURGE = 10 sessions",
                "models": "LightGBM classifier for win = (net R > 0) -> OOS log-loss; LightGBM regressor on net R -> top-K per date; fixed 80 trees; each study's own tree-shape parameters",
                "importance_split": "split counts and gain of the regressor (what Gemini reported), summed over folds",
                "importance_permutation": f"OOS permutation of the group inside each test block, {PERM_REPEATS} repeats; date-level groups are permuted by whole dates (all rows of a date take another date's vector), row-level otherwise; metric = increase in OOS log-loss and fall in top-K net R; date-block bootstrap CI",
                "null": f"{NULL_GROUPS_PERM} random same-size ({NULL_GROUP_SIZE}) feature groups for permutation; {NULL_GROUPS_ABL_G} (G) / {NULL_GROUPS_ABL_P} (P) for ablation",
                "ablation": "refit without the group; paired OOS log-loss and top-K (K in %s) net R with vs without" % (list(KS),),
                "placebo": "three date-level columns unrelated to outcomes (breadth_sma50 circularly lagged 97 sessions, breadth_ema21 lagged 53, an AR(1) series phi=0.97) are added in one extra fit to show what split counts do to a market-wide series",
                "axis": "FIXED_E2_X5 OOS events by tercile of breadth_sma50 (expanding cut points from sessions strictly before the event session): mean net R and ADR per tercile, two-way clustered; High minus Low spread with a 10-session moving-block bootstrap",
                "ci": f"{BOOT} resamples, seed {SEED}",
            },
            "verdict_rules": {
                "RF_set": "permutation (date-level) delta log-loss CI-low > 0 AND ablation (without - with) log-loss CI-low > 0 AND top-K=5 net R with minus without >= 0",
                "RF": "RF_set on both G and P",
                "AX": "High-minus-Low tercile spread CI (block bootstrap) excludes 0 in R and in ADR units AND the spread has the same sign in both OOS halves",
                "BREADTH MATTERS (as axis / as ranker feature)": "AX and RF; '(as axis)' if only AX; '(as ranker feature)' if only RF",
                "ARTIFACT OF IMPORTANCE METHOD": "neither AX nor RF_set(G) AND at least 3 of the 4 G_BREADTH_PRIMARY columns are inside the top 8 split counts of the G regressor (Gemini's observation replicates under split counts)",
                "INCONCLUSIVE": "otherwise",
            },
        },
        "constants": dict(SEED=SEED, BOOT=BOOT, PURGE=PURGE, PERM_REPEATS=PERM_REPEATS, NULL_GROUPS_PERM=NULL_GROUPS_PERM,
                          NULL_GROUPS_ABL_G=NULL_GROUPS_ABL_G, NULL_GROUPS_ABL_P=NULL_GROUPS_ABL_P, NULL_GROUP_SIZE=NULL_GROUP_SIZE, KS=list(KS),
                          BLOCK_LEN=BLOCK_LEN, G_BLOCK_STEP=G_BLOCK_STEP, G_LGB=G_LGB, P_LGB=P_LGB,
                          G_BREADTH_PRIMARY=G_BREADTH_PRIMARY, G_BREADTH_STRICT=G_BREADTH_STRICT, P_BREADTH=P_BREADTH,
                          UPTO=SPA.UPTO, WINDOW=SPA.WINDOW, WARMUP=SPA.WARMUP),
        "forbidden_word": "PROVEN",
    }


# ====================================================================== pre-registration
class PreregError(RuntimeError):
    pass


def canon(obj: Any) -> bytes:
    return json.dumps(obj, sort_keys=True, ensure_ascii=False, separators=(",", ":"), allow_nan=False).encode("utf-8")


def protocol_sha256(protocol: Optional[dict] = None) -> str:
    return hashlib.sha256(canon(build_protocol() if protocol is None else protocol)).hexdigest()


def write_prereg(path: Path = PREREG_PATH) -> str:
    path = Path(path)
    proto = build_protocol()
    rec = dict(schema="satmaps-router-repl-prereg-1", protocol=proto, protocol_sha256=protocol_sha256(proto),
               registered_utc=time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
               note="Written before any router or breadth outcome of this replication was computed. The runner verifies protocol_sha256 and protocol == build_protocol().")
    if path.exists():
        old = json.loads(path.read_text(encoding="utf-8"))
        if old.get("protocol_sha256") == rec["protocol_sha256"]:
            return old["protocol_sha256"]
        raise PreregError("a different prereg.json already exists; refusing to overwrite it")
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(rec, indent=2, ensure_ascii=False, sort_keys=True) + "\n", encoding="utf-8")
    return rec["protocol_sha256"]


def load_prereg(path: Path = PREREG_PATH) -> dict:
    path = Path(path)
    if not path.exists():
        raise PreregError(f"{path} is missing: write the pre-registration (--write-prereg) before running")
    rec = json.loads(path.read_text(encoding="utf-8"))
    if protocol_sha256(rec.get("protocol")) != rec.get("protocol_sha256"):
        raise PreregError("prereg protocol_sha256 does not match its embedded protocol")
    if canon(rec["protocol"]) != canon(build_protocol()):
        raise PreregError("prereg protocol differs from build_protocol() (code or frozen inputs changed)")
    rec["file_sha256"] = hashlib.sha256(path.read_bytes()).hexdigest()
    return rec


# ====================================================================== statistics: ratio-of-sums with cluster bootstrap
def _r(x, nd=4):
    return None if x is None or not np.isfinite(x) else float(np.round(x, nd))


def _boot_ratio_diff(num_a, den_a, num_b, den_b, cl, B, seed):
    """Cluster bootstrap of  sum(num_a)/sum(den_a) - sum(num_b)/sum(den_b). -> (point, lo, hi, p) ; lo/hi None when < 3 clusters."""
    cl = np.asarray(cl)
    u, gi = np.unique(cl, return_inverse=True)
    nc = len(u)

    def agg(x):
        return np.bincount(gi, weights=np.asarray(x, dtype=float), minlength=nc)

    sa, da = agg(num_a), agg(den_a)
    sb = agg(num_b) if num_b is not None else np.zeros(nc)
    db = agg(den_b) if den_b is not None else np.ones(nc)
    with np.errstate(all="ignore"):
        pa = sa.sum() / da.sum()
        pb = (sb.sum() / db.sum()) if num_b is not None else 0.0
    point = float(pa - pb)
    if nc < 3:
        return point, None, None, None
    rng = np.random.default_rng(seed)
    out = np.empty(B)
    step = max(1, int(4_000_000 // max(nc, 1)))
    k = 0
    while k < B:
        m = min(step, B - k)
        pick = rng.integers(0, nc, size=(m, nc))
        with np.errstate(all="ignore"):
            va = sa[pick].sum(1) / da[pick].sum(1)
            vb = (sb[pick].sum(1) / db[pick].sum(1)) if num_b is not None else 0.0
        out[k:k + m] = va - vb
        k += m
    out = out[np.isfinite(out)]
    if out.size < 100:
        return point, None, None, None
    lo, hi = np.percentile(out, [2.5, 97.5])
    le, ge = int((out <= 0).sum()), int((out >= 0).sum())
    p = min(1.0, 2.0 * (min(le, ge) + 1) / (out.size + 1))
    return point, float(lo), float(hi), float(p)


def two_way_ratio(num_a, den_a, t, j, num_b=None, den_b=None, seed=SEED, B=BOOT):
    """Wider of the date-clustered and stock-clustered CI of a ratio-of-sums (difference) statistic."""
    d = _boot_ratio_diff(num_a, den_a, num_b, den_b, t, B, seed)
    s = _boot_ratio_diff(num_a, den_a, num_b, den_b, j, B, seed + 7)
    if d[1] is None or s[1] is None:
        return dict(mean=_r(d[0]), ci95=None, p=None)
    return dict(mean=_r(d[0]), ci95=[_r(min(d[1], s[1])), _r(max(d[2], s[2]))], p=_r(max(d[3], s[3]), 5))


def two_way_mean(x, t, j, seed=SEED, B=BOOT):
    x = np.asarray(x, dtype=float)
    ok = np.isfinite(x)
    return two_way_ratio(x[ok], np.ones(int(ok.sum())), np.asarray(t)[ok], np.asarray(j)[ok], seed=seed, B=B)


def half_masks(t):
    t = np.asarray(t)
    mid = (t.min() + t.max()) / 2.0
    return t <= mid, t > mid


def half_means(x, t):
    h1, h2 = half_masks(t)
    x = np.asarray(x, dtype=float)
    return [_r(x[h1].mean()) if h1.any() else None, _r(x[h2].mean()) if h2.any() else None]


def ci_lo(block):
    return None if not block or block.get("ci95") is None else block["ci95"][0]


# ====================================================================== Claim 1: events from Gemini's pipeline (cached to disk as arrays)
def build_gemini_events(upto: str, window: int, warmup: int, progress: bool = True) -> dict:
    """Mirror of SPA.run_study up to (and including) the event list; returns plain arrays so the heavy panels can be freed."""
    D = SPA.load_bars_with_last(upto, window + warmup, progress=progress)
    dates, syms = D["dates"], D["syms"]
    T, N = D["c"].shape
    auction_close = SPA.compute_auction_close_mask(dates, syms, D)
    D["auction_close"] = auction_close
    regime, chop, idx_below200, notetf = SC.load_regime(upto, dates, syms)
    D["notetf"] = notetf
    react, bm, _ = SC.load_calendars(dates, syms)
    lord, lidx, _ = SC.load_ipo(dates, syms)
    date_ord = np.array([dt.date.fromisoformat(d).toordinal() for d in dates])
    groups, _ = SC.load_groups(syms)
    ext = dict(regime=regime, chop=chop, idx_below200=idx_below200, react=react, bm_ahead=bm, listing_ord=lord, listing_idx=lidx, date_ord=date_ord)
    F = SC.compute_features(D, ext)
    L1 = SPA.compute_layer1_macro(D, F, ext)
    L2 = SPA.compute_layer2_theme(D, F, groups, auction_close=auction_close)
    L3 = SPA.compute_layer3_footprint(D, F, L1, L2, auction_close=auction_close)
    L4_feats, archetypes = SPA.compute_layer4_structure_and_archetypes(D, F, L1, L2, L3, ext, auction_close=auction_close)
    stop_wide, stop_tight = SPA.compute_stops(D, F)
    adr_rs_mat = D["c"] * F["adr"] / 100.0
    with np.errstate(all="ignore"):
        wide_dist_adr_mat = (D["c"] - stop_wide) / adr_rs_mat
        tight_dist_adr_mat = (D["c"] - stop_tight) / adr_rs_mat
    t_start = warmup
    t_end = T - SPA.HOLD
    tier_arr = SC.tier_index(F["turn_med"])
    events = []
    for arch_idx, arch_name in enumerate(SPA.ARCHETYPES):
        mask = archetypes[arch_name]
        t_hits, j_hits = np.nonzero(mask)
        keep_idx = SC.apply_cooldown(t_hits, j_hits, cooldown=SPA.COOLDOWN)
        for t, j in zip(t_hits[keep_idx], j_hits[keep_idx]):
            if t < t_start or t >= t_end:
                continue
            tier_i = int(tier_arr[t, j])
            outcomes = SPA.resolve_all_actions_for_event(t, j, D, F, stop_tight, stop_wide, tier_i)
            if not outcomes or "E2_X5" not in outcomes:
                continue
            feat_vec = SPA.assemble_feature_vector(t, j, L1, L2, L3, L4_feats)
            events.append(dict(t=int(t), j=int(j), arch_idx=arch_idx, tier_idx=tier_i, auction_close=bool(auction_close[t, j]),
                               stop_wide_adr=float(wide_dist_adr_mat[t, j]), stop_tight_adr=float(tight_dist_adr_mat[t, j]),
                               features=feat_vec, outcomes=outcomes))
    n = len(events)
    arr = dict(t=np.array([e["t"] for e in events], dtype=np.int32), j=np.array([e["j"] for e in events], dtype=np.int32),
               arch_idx=np.array([e["arch_idx"] for e in events], dtype=np.int8), tier=np.array([e["tier_idx"] for e in events], dtype=np.int8),
               auction=np.array([e["auction_close"] for e in events], dtype=bool),
               stop_wide_adr=np.array([e["stop_wide_adr"] for e in events], dtype=np.float32),
               stop_tight_adr=np.array([e["stop_tight_adr"] for e in events], dtype=np.float32),
               features=np.vstack([e["features"] for e in events]).astype(np.float32) if n else np.zeros((0, len(SPA.FEATURE_NAMES)), dtype=np.float32),
               dates=np.array(dates, dtype=object), regime=np.array([str(x) for x in regime], dtype=object),
               breadth_sma50_series=np.asarray(L1["breadth_sma50"], dtype=np.float32), breadth_ema21_series=np.asarray(L1["breadth_ema21"], dtype=np.float32),
               meta=np.array(json.dumps(dict(t_start=int(t_start), t_end=int(t_end), T=int(T), N=int(N), n_events=n, upto=upto, window=window, warmup=warmup,
                                              n_auction_events=int(sum(e["auction_close"] for e in events)),
                                              signal_window_dates=[dates[t_start], dates[t_end - 1]]))))
    for key in OUT_KEYS:
        pres = np.array([key in e["outcomes"] for e in events], dtype=bool)
        arr[f"o_{key}_present"] = pres
        for fld, dtp in (("filled", bool), ("signal_netR", np.float64), ("signal_net_adr", np.float64), ("netR", np.float64), ("grossR", np.float64),
                         ("net_adr", np.float64)):
            default = False if dtp is bool else (0.0 if fld.startswith("signal") else np.nan)
            arr[f"o_{key}_{fld}"] = np.array([e["outcomes"][key].get(fld, default) if key in e["outcomes"] else default for e in events], dtype=dtp)
    del D, F, L1, L2, L3, L4_feats, archetypes
    gc.collect()
    return arr


def save_arrays(arr: dict, path: Path) -> None:
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    np.savez(path, **arr)


def load_arrays(path: Path) -> dict:
    z = np.load(path, allow_pickle=True)
    arr = {k: z[k] for k in z.files}
    arr["meta"] = json.loads(str(arr["meta"]))
    return arr


def events_from_arrays(arr: dict) -> List[dict]:
    n = len(arr["t"])
    onehot_eye = np.eye(len(SPA.ARCHETYPES), dtype=np.float32)
    events = []
    for i in range(n):
        out = {}
        for key in OUT_KEYS:
            if not arr[f"o_{key}_present"][i]:
                continue
            out[key] = dict(filled=bool(arr[f"o_{key}_filled"][i]), signal_netR=float(arr[f"o_{key}_signal_netR"][i]),
                            signal_net_adr=float(arr[f"o_{key}_signal_net_adr"][i]), netR=float(arr[f"o_{key}_netR"][i]),
                            grossR=float(arr[f"o_{key}_grossR"][i]), net_adr=float(arr[f"o_{key}_net_adr"][i]))
        events.append(dict(t=int(arr["t"][i]), j=int(arr["j"][i]), archetype=SPA.ARCHETYPES[int(arr["arch_idx"][i])], tier_idx=int(arr["tier"][i]),
                           auction_close=bool(arr["auction"][i]), stop_wide_adr=float(arr["stop_wide_adr"][i]), stop_tight_adr=float(arr["stop_tight_adr"][i]),
                           features=arr["features"][i], arch_onehot=onehot_eye[int(arr["arch_idx"][i])], outcomes=out))
    return events


@contextlib.contextmanager
def _record_scored(sink: dict):
    """Replace SPA.evaluate_sniper_tiers by a recorder for the duration of one walk-forward (restores it afterwards)."""
    orig = SPA.evaluate_sniper_tiers

    def rec(scored_records, top_importances, ctrl_pool=None):
        sink["records"] = scored_records
        sink["top_importances"] = top_importances
        return {}

    SPA.evaluate_sniper_tiers = rec
    try:
        yield
    finally:
        SPA.evaluate_sniper_tiers = orig


@contextlib.contextmanager
def _single_thread_lgb():
    """Gemini's walk-forward makes ~10^5 single-row LightGBM predictions; with the default OpenMP thread pool that is 100x slower on a busy machine.
    Fit and predictions are deterministic (deterministic=True, force_row_wise=True), so only the thread count changes, not a number."""
    import functools
    import lightgbm as lgb
    orig = lgb.LGBMRegressor
    lgb.LGBMRegressor = functools.partial(orig, n_jobs=1)
    try:
        yield
    finally:
        lgb.LGBMRegressor = orig


def rerun_gemini_as_is(path: Path) -> dict:
    """Gemini's own run_study (its own prereg, its own evaluator), single-threaded LightGBM only; saved for comparison with its stored results.json."""
    with _single_thread_lgb():
        res = SPA.run_study(progress=True)
    Path(path).parent.mkdir(parents=True, exist_ok=True)
    Path(path).write_text(json.dumps(res, indent=1, default=SC._json_default), encoding="utf-8")
    return res


def run_gemini_walk_forward(arr: dict, exclude_auction: bool = False) -> List[dict]:
    meta = arr["meta"]
    events = events_from_arrays(arr)
    sink: dict = {}
    with _record_scored(sink), _single_thread_lgb():
        SPA.run_walk_forward_study(events, meta["t_start"], meta["t_end"], np.asarray(arr["regime"], dtype=object), ctrl_pool=None, exclude_auction=exclude_auction)
    return sink.get("records", [])


def claim1_matrices(arr: dict, records: List[dict]) -> dict:
    """Join the walk-forward records to the per-action outcomes. Matrices are (n, 4) in ACTIONS order; an action that produced no trade scores 0."""
    index = {}
    for i in range(len(arr["t"])):
        index.setdefault((int(arr["t"][i]), int(arr["j"][i]), SPA.ARCHETYPES[int(arr["arch_idx"][i])]), i)
    rows = []
    for r in records:
        rows.append(index[(r["t"], r["j"], r["archetype"])])
    rows = np.array(rows, dtype=int)
    n = len(rows)
    filled = np.zeros((n, 4), dtype=bool)
    SR = np.zeros((n, 4))
    SA = np.zeros((n, 4))
    for a, key in enumerate(ACTIONS):
        pres = arr[f"o_{key}_present"][rows]
        filled[:, a] = pres & arr[f"o_{key}_filled"][rows]
        SR[:, a] = np.where(filled[:, a], arr[f"o_{key}_signal_netR"][rows], 0.0)
        SA[:, a] = np.where(filled[:, a], arr[f"o_{key}_signal_net_adr"][rows], 0.0)
    chosen = np.array([ACTIONS.index(r["routed_all4_action"]) for r in records], dtype=int)
    return dict(rows=rows, t=np.array([r["t"] for r in records], dtype=int), j=np.array([r["j"] for r in records], dtype=int),
                chosen=chosen, filled=filled, SR=SR, SA=SA, arch=np.array([r["archetype"] for r in records]),
                rec_routed_filled=np.array([r["routed_all4_filled"] for r in records], dtype=bool),
                rec_routed_signal_R=np.array([r["routed_all4_signal_netR"] for r in records]),
                rec_e2x5_R=np.array([r["e2x5_netR"] for r in records]))


# ====================================================================== Claim 1: decomposition
def decomposition_series(S: np.ndarray, filled: np.ndarray, chosen: np.ndarray, fixed: int = I_E2X5) -> dict:
    """Per-event series (R or ADR units) for the router, the fixed action, the exact a/b/c contributions and their mechanical (same action mix,
    random assignment) expectations. S: (n,4) signal scores (non-fill = 0); filled: (n,4) bool; chosen: (n,) action index."""
    n = S.shape[0]
    idx = np.arange(n)
    f = S[:, fixed]
    Sa = S[idx, chosen]
    g = filled[idx, chosen]
    delta = Sa - f
    cond = np.isin(chosen, [I_E1, I_E3])
    swap = chosen == I_E2X6
    c_abst = np.where(~g, -f, 0.0)
    c_cond = np.where(g & cond, delta, 0.0)
    c_swap = np.where(g & swap, delta, 0.0)
    assert np.allclose(delta, c_abst + c_cond + c_swap), "decomposition identity broken"
    w = np.bincount(chosen, minlength=4) / float(n)
    m_abst = np.zeros(n)
    m_cond = np.zeros(n)
    m_swap = np.zeros(n)
    for a in range(4):
        if w[a] == 0.0 or a == fixed:
            continue
        m_abst += w[a] * np.where(~filled[:, a], -f, 0.0)
        if a in (I_E1, I_E3):
            m_cond += w[a] * np.where(filled[:, a], S[:, a] - f, 0.0)
        if a == I_E2X6:
            m_swap += w[a] * np.where(filled[:, a], S[:, a] - f, 0.0)
    return dict(router=Sa, fixed=f, filled_flag=g, delta=delta, cat=dict(abstention=c_abst, fill_selection=c_cond, per_trade_exit=c_swap),
                mech=dict(abstention=m_abst, fill_selection=m_cond, per_trade_exit=m_swap), mix=w)


def decompose_router(S: np.ndarray, filled: np.ndarray, chosen: np.ndarray, t: np.ndarray, j: np.ndarray, unit: str, seed0: int = 100) -> dict:
    ser = decomposition_series(S, filled, chosen)
    n = len(t)
    out: Dict[str, Any] = dict(unit=unit, n=int(n), sessions=int(len(np.unique(t))))
    out["router_signal_mean"] = two_way_mean(ser["router"], t, j, seed=SEED + seed0 + 1)
    out["fixed_signal_mean"] = two_way_mean(ser["fixed"], t, j, seed=SEED + seed0 + 2)
    out["delta_router_minus_fixed"] = dict(two_way_mean(ser["delta"], t, j, seed=SEED + seed0 + 3), halves=half_means(ser["delta"], t))
    mech_total = sum(ser["mech"].values())
    skill_total = ser["delta"] - mech_total
    out["mechanical_mix_delta"] = two_way_mean(mech_total, t, j, seed=SEED + seed0 + 4)
    out["skill_total"] = dict(two_way_mean(skill_total, t, j, seed=SEED + seed0 + 5), halves=half_means(skill_total, t))
    parts = {}
    for k, name in enumerate(("abstention", "fill_selection", "per_trade_exit")):
        c, m = ser["cat"][name], ser["mech"][name]
        parts[name] = dict(actual=dict(two_way_mean(c, t, j, seed=SEED + seed0 + 10 + k), halves=half_means(c, t)),
                           mechanical=two_way_mean(m, t, j, seed=SEED + seed0 + 20 + k),
                           skill=dict(two_way_mean(c - m, t, j, seed=SEED + seed0 + 30 + k), halves=half_means(c - m, t)))
    out["parts"] = parts
    out["identity_check"] = float(np.abs(ser["delta"] - sum(ser["cat"].values())).max())
    g = ser["filled_flag"]
    out["share_routed"] = {ACTIONS[a]: _r(ser["mix"][a], 4) for a in range(4)}
    out["share_unfilled_routed"] = _r(float((~g).mean()), 4)
    # per FILLED trade
    ng = int(g.sum())
    out["n_filled"] = ng
    num_r, den_r = np.where(g, ser["router"], 0.0), g.astype(float)
    out["per_filled_trade"] = dict(
        router_mean_per_filled_trade=two_way_ratio(num_r, den_r, t, j, seed=SEED + seed0 + 40),
        fixed_mean_per_trade_all_signals=two_way_mean(ser["fixed"], t, j, seed=SEED + seed0 + 41),
        router_minus_fixed_expectancy_per_trade=two_way_ratio(num_r, den_r, t, j, num_b=ser["fixed"], den_b=np.ones(n), seed=SEED + seed0 + 42),
        paired_lift_on_filled_events=two_way_ratio(np.where(g, ser["delta"], 0.0), den_r, t, j, seed=SEED + seed0 + 43),
        fixed_E2_X5_mean_on_events_router_filled=two_way_ratio(np.where(g, ser["fixed"], 0.0), den_r, t, j, seed=SEED + seed0 + 44),
    )
    h1, h2 = half_masks(t)
    out["per_filled_trade"]["halves_router_mean_per_filled_trade"] = [
        _r(num_r[h].sum() / den_r[h].sum()) if den_r[h].sum() else None for h in (h1, h2)]
    out["per_filled_trade"]["halves_paired_lift_on_filled"] = [
        _r(np.where(g, ser["delta"], 0.0)[h].sum() / den_r[h].sum()) if den_r[h].sum() else None for h in (h1, h2)]
    # per routed action
    by_action = {}
    for a in range(4):
        m = ser_chosen = (chosen == a)
        if not m.any():
            continue
        fa = filled[m, a]
        row = dict(n_routed=int(m.sum()), share=_r(m.mean()), fill_rate=_r(fa.mean()),
                   router_mean_signal=_r(S[m, a].mean()),
                   router_mean_per_filled_trade=_r(S[m, a][fa].mean()) if fa.any() else None,
                   E2_X5_mean_same_events=_r(ser["fixed"][m].mean()),
                   E2_X5_mean_same_filled_events=_r(ser["fixed"][m][fa].mean()) if fa.any() else None,
                   paired_lift_vs_E2_X5_filled=_r((S[m, a][fa] - ser["fixed"][m][fa]).mean()) if fa.any() else None,
                   R_avoided_by_unfilled=_r(-ser["fixed"][m][~fa].sum() / n) if (~fa).any() else 0.0)
        # unconditional property of the action on ALL events where it fills (is the router adding selection skill?)
        allf = filled[:, a]
        row["unconditional_fill_rate"] = _r(allf.mean())
        row["unconditional_paired_lift_vs_E2_X5_filled"] = _r((S[allf, a] - ser["fixed"][allf]).mean()) if allf.any() and a != I_E2X5 else None
        by_action[ACTIONS[a]] = row
    out["by_action"] = by_action
    # selective abstention: avoided R vs what random abstention at the same rate would avoid
    u = float((~g).mean())
    out["abstention_detail"] = dict(unfilled_share=_r(u), avoided_R_per_signal=_r(float(np.where(~g, -ser["fixed"], 0.0).mean())),
                                    random_abstention_same_rate_per_signal=_r(float(-u * ser["fixed"].mean())),
                                    E2_X5_mean_on_abstained_events=_r(float(ser["fixed"][~g].mean())) if (~g).any() else None,
                                    E2_X5_mean_on_traded_events=_r(float(ser["fixed"][g].mean())) if g.any() else None)
    return out


def baseline_table(S: np.ndarray, filled: np.ndarray, chosen: np.ndarray, t: np.ndarray, j: np.ndarray, seed0: int = 300) -> dict:
    n = len(t)
    idx = np.arange(n)
    router = S[idx, chosen]
    f = S[:, I_E2X5]
    rows = {}
    series = {f"always_{a}": S[:, k] for k, a in enumerate(ACTIONS)}
    series["skip_all"] = np.zeros(n)
    for k, (name, x) in enumerate(series.items()):
        rows[name] = dict(
            mean=two_way_mean(x, t, j, seed=SEED + seed0 + k),
            fill_rate=_r(float(filled[:, ACTIONS.index(name[7:])].mean())) if name.startswith("always_") else 0.0,
            router_minus_it=dict(two_way_mean(router - x, t, j, seed=SEED + seed0 + 20 + k), halves=half_means(router - x, t)),
            it_minus_E2_X5=two_way_mean(x - f, t, j, seed=SEED + seed0 + 40 + k))
        if name.startswith("always_"):
            fa = filled[:, ACTIONS.index(name[7:])]
            rows[name]["mean_per_filled_trade"] = two_way_ratio(np.where(fa, x, 0.0), fa.astype(float), t, j, seed=SEED + seed0 + 60 + k) if fa.any() else None
    return rows


def claim1_verdict(c1: dict) -> dict:
    d = c1["rerun_delta"]
    reproduced = (d["mean"] is not None and abs(d["mean"] - GEMINI_REF["delta"]) <= GEMINI_REF["tolerance"] and ci_lo(d) is not None and ci_lo(d) > 0)
    R, A = c1["R"], c1["ADR"]
    skillR, skillA = R["skill_total"], A["skill_total"]
    halves = skillR.get("halves", [None, None])
    skill_ok = (ci_lo(skillR) is not None and ci_lo(skillR) > 0 and ci_lo(skillA) is not None and ci_lo(skillA) > 0
                and all(h is not None and h > 0 for h in halves))
    beats = {k: (ci_lo(v["router_minus_it"]) is not None and ci_lo(v["router_minus_it"]) > 0) for k, v in c1["baselines_R"].items()}
    beats_all = all(beats.values())
    if not reproduced:
        verdict = "NOT REPRODUCED"
    elif skill_ok and beats_all:
        verdict = "REAL EDGE"
    else:
        verdict = "ABSTENTION ONLY"
    return dict(verdict=verdict, reproduced=bool(reproduced), skill_beyond_mechanical_ok=bool(skill_ok), beats_each_baseline_R=beats, beats_all_baselines=bool(beats_all))


def run_claim1(arr: dict, progress: bool = True, records: Optional[List[dict]] = None) -> dict:
    t0 = time.time()
    if records is None:
        records = run_gemini_walk_forward(arr)
    if progress:
        print(f"[claim1] walk-forward recorded {len(records)} OOS events in {time.time() - t0:.0f}s", flush=True)
    M = claim1_matrices(arr, records)
    t, j = M["t"], M["j"]
    # reproduction: exactly Gemini's call on its own series (routed all-4 signal R minus fixed E2_X5 R, seed SEED+719)
    delta_g = M["rec_routed_signal_R"] - M["rec_e2x5_R"]
    gem = SPA._two_way_ci(delta_g, t.astype(int), j.astype(int), seed=SPA.SEED + 719)
    assert np.allclose(M["SR"][np.arange(len(t)), M["chosen"]], M["rec_routed_signal_R"], atol=1e-5), "joined outcomes do not match Gemini's recorded router R"
    assert np.allclose(M["SR"][:, I_E2X5], M["rec_e2x5_R"], atol=1e-5), "joined E2_X5 does not match Gemini's recorded fixed R"
    res: Dict[str, Any] = dict(
        n_oos_events=int(len(t)), sessions=int(len(np.unique(t))), n_auction_events=int(arr["auction"][M["rows"]].sum()),
        pct_switched_from_E2_X5=_r(float((M["chosen"] != I_E2X5).mean() * 100.0), 1),
        gemini_two_way_call_on_rebuilt_events=dict(mean=gem["mean"], ci95=gem["ci95"]),
        rerun_delta=two_way_mean(delta_g, t, j, seed=SEED + 900))
    res["R"] = decompose_router(M["SR"], M["filled"], M["chosen"], t, j, "R", seed0=100)
    res["ADR"] = decompose_router(M["SA"], M["filled"], M["chosen"], t, j, "ADR", seed0=200)
    res["baselines_R"] = baseline_table(M["SR"], M["filled"], M["chosen"], t, j, seed0=300)
    res["baselines_ADR"] = baseline_table(M["SA"], M["filled"], M["chosen"], t, j, seed0=400)
    # by archetype share of lift (descriptive)
    arch_rows = {}
    for a in SPA.ARCHETYPES:
        m = M["arch"] == a
        if m.sum() >= 30:
            arch_rows[a] = dict(n=int(m.sum()), router_signal_R=_r(M["SR"][np.arange(len(t)), M["chosen"]][m].mean()), E2_X5_R=_r(M["SR"][m, I_E2X5].mean()),
                                unfilled_routed_share=_r(float((~M["filled"][np.arange(len(t)), M["chosen"]][m]).mean())))
    res["by_archetype"] = arch_rows
    # exclude-auction sensitivity of the headline delta
    rec_x = run_gemini_walk_forward(arr, exclude_auction=True)
    Mx = claim1_matrices(arr, rec_x)
    dx = Mx["SR"][np.arange(len(Mx["t"])), Mx["chosen"]] - Mx["SR"][:, I_E2X5]
    res["exclude_auction"] = dict(n=int(len(dx)), delta=two_way_mean(dx, Mx["t"], Mx["j"], seed=SEED + 950))
    res["verdict"] = claim1_verdict(res)
    res["runtime_sec"] = round(time.time() - t0, 1)
    return res


# ====================================================================== Claim 2: harness
def make_blocks(t_sessions: np.ndarray, first_test: int, last_test: int, step: int, purge: int = PURGE) -> List[dict]:
    """Walk-forward test blocks over absolute session indices [first_test, last_test]; train rows are t <= s0 - 1 - purge."""
    if purge < MIN_PURGE:
        raise ValueError(f"purge must be >= {MIN_PURGE} sessions")
    blocks = []
    s0 = first_test
    while s0 <= last_test:
        s1 = min(last_test, s0 + step - 1)
        blocks.append(dict(s0=int(s0), s1=int(s1), train_t_max=int(s0 - 1 - purge)))
        s0 += step
    return blocks


def _lgb_models(params: dict, seed: int, n_jobs: int):
    import lightgbm as lgb
    kw = dict(params, random_state=seed, n_jobs=n_jobs, verbose=-1, deterministic=True, force_row_wise=True)
    return lgb.LGBMClassifier(**kw), lgb.LGBMRegressor(**kw)


def fit_models(X, y_win, y_r, params, seed, n_jobs):
    clf, reg = _lgb_models(params, seed, n_jobs)
    clf.fit(X, y_win)
    reg.fit(X, y_r)
    return clf, reg


def row_logloss(p, y):
    p = np.clip(p, 1e-6, 1 - 1e-6)
    return -(y * np.log(p) + (1 - y) * np.log(1 - p))


def topk_by_date(score: np.ndarray, r: np.ndarray, date_ix: np.ndarray, K: int, seed: int, nd: int) -> Tuple[np.ndarray, np.ndarray]:
    """Per-date sum and count of net R over the K highest-score rows of each date (deterministic tie-break). -> (sum_by_date, count_by_date)."""
    rng = np.random.default_rng(seed)
    sel = SPM.topk_mask(score.astype(float), date_ix, K, rng)
    return np.bincount(date_ix[sel], weights=r[sel], minlength=nd), np.bincount(date_ix[sel], minlength=nd).astype(float)


def permute_group(Xte: np.ndarray, cols: List[int], date_ix: np.ndarray, mode: str, rng: np.random.Generator) -> np.ndarray:
    """Copy of Xte with the group's columns permuted. mode 'date': every row of a date takes the group vector of another date (dates permuted); 'row': rows permuted."""
    Xp = Xte.copy()
    if mode == "row":
        perm = rng.permutation(len(Xte))
        Xp[:, cols] = Xte[perm][:, cols]
        return Xp
    nd = int(date_ix.max()) + 1
    first = np.full(nd, -1, dtype=int)
    first[date_ix[::-1]] = np.arange(len(date_ix))[::-1]            # first row index of each date
    vec = Xte[first][:, cols]                                       # (nd, k) one vector per date
    pd_ = rng.permutation(nd)
    Xp[:, cols] = vec[pd_[date_ix]]
    return Xp


def date_boot_ratio(num: np.ndarray, den: np.ndarray, B: int, seed: int, block: int = 1) -> dict:
    """Bootstrap over dates (block=1) or moving blocks of dates of  sum(num)/sum(den)  (num may be a per-date difference series)."""
    nd = len(num)
    point = float(num.sum() / den.sum()) if den.sum() > 0 else float("nan")
    if nd < 5 or den.sum() <= 0:
        return dict(mean=_r(point), ci95=None)
    rng = np.random.default_rng(seed)
    out = np.empty(B)
    if block <= 1:
        pick = rng.integers(0, nd, size=(B, nd))
    else:
        nb = int(np.ceil(nd / block))
        starts = rng.integers(0, max(1, nd - block + 1), size=(B, nb))
        pick = (starts[:, :, None] + np.arange(block)[None, None, :]).reshape(B, -1)[:, :nd]
        pick = np.minimum(pick, nd - 1)
    with np.errstate(all="ignore"):
        out = num[pick].sum(1) / den[pick].sum(1)
    out = out[np.isfinite(out)]
    lo, hi = np.percentile(out, [2.5, 97.5])
    return dict(mean=_r(point, 6), ci95=[_r(lo, 6), _r(hi, 6)])


def make_null_groups(names: List[str], pool_exclude: set, n_groups: int, size: int, seed: int) -> List[List[str]]:
    pool = [n for n in names if n not in pool_exclude and not n.startswith("arch_")]
    rng = np.random.default_rng(seed)
    return [sorted(rng.choice(pool, size=size, replace=False).tolist()) for _ in range(n_groups)]


def lag_placebo(t_rows: np.ndarray, value_by_t: Dict[int, float], lag: int) -> np.ndarray:
    """Column that carries the same marginal and autocorrelation as a date-level series but is circularly shifted by `lag` sessions."""
    ts = np.array(sorted(value_by_t), dtype=int)
    vals = np.array([value_by_t[int(x)] for x in ts], dtype=float)
    shifted = {int(ts[k]): float(vals[(k - lag) % len(ts)]) for k in range(len(ts))}
    return np.array([shifted[int(x)] for x in t_rows], dtype=np.float32)


def ar1_placebo(t_rows: np.ndarray, like: np.ndarray, phi: float, seed: int) -> np.ndarray:
    ts = np.unique(t_rows)
    rng = np.random.default_rng(seed)
    z = np.zeros(len(ts))
    for k in range(1, len(ts)):
        z[k] = phi * z[k - 1] + rng.normal()
    z = (z - z.mean()) / (z.std() + 1e-9)
    like = like[np.isfinite(like)]
    z = z * like.std() + like.mean()
    m = {int(a): float(b) for a, b in zip(ts, z)}
    return np.array([m[int(x)] for x in t_rows], dtype=np.float32)


def run_harness(X: np.ndarray, names: List[str], y_r: np.ndarray, t: np.ndarray, blocks: List[dict], params: dict, perm_groups: Dict[str, dict],
                abl_groups: Dict[str, List[str]], breadth_cols: List[str], placebo_cols: Dict[str, np.ndarray], seed: int = SEED, n_jobs: int = 2,
                progress: bool = True, label: str = "") -> dict:
    """Walk-forward harness on one feature set. perm_groups: name -> dict(cols=[...], modes=['date'|'row'], repeats=int). Returns per-date arrays for bootstrap."""
    n_all = len(t)
    ok_all = np.isfinite(y_r)
    y_win_all = (y_r > 0).astype(int)
    col = {n: i for i, n in enumerate(names)}
    folds_out = []
    # accumulators keyed by (kind, name): lists over blocks of per-row arrays
    acc_ll: Dict[Tuple[str, str], List[np.ndarray]] = {}
    acc_topk: Dict[Tuple[str, str, int], List[Tuple[np.ndarray, np.ndarray]]] = {}
    split_sum = np.zeros(len(names))
    gain_sum = np.zeros(len(names))
    aug_names = names + list(placebo_cols)
    aug_split = np.zeros(len(aug_names))
    aug_gain = np.zeros(len(aug_names))
    aug_perm: Dict[str, List[np.ndarray]] = {}
    aug_base_ll: List[np.ndarray] = []
    base_fold_ll = []
    X_aug = np.hstack([X, np.column_stack([placebo_cols[k] for k in placebo_cols]).astype(np.float32)]) if placebo_cols else X
    for bi, b in enumerate(blocks):
        tr = ok_all & (t <= b["train_t_max"])
        te = ok_all & (t >= b["s0"]) & (t <= b["s1"])
        if tr.sum() < 200 or te.sum() < 10:
            continue
        t0 = time.time()
        Xtr, Xte = X[tr], X[te]
        ytr_w, ytr_r = y_win_all[tr], y_r[tr]
        yte_w, yte_r = y_win_all[te], y_r[te]
        dts = np.unique(t[te])
        date_ix = np.searchsorted(dts, t[te])
        nd = len(dts)
        clf, reg = fit_models(Xtr, ytr_w, ytr_r, params, seed + bi, n_jobs)
        p0 = clf.predict_proba(Xte)[:, 1]
        s0_ = reg.predict(Xte)
        ll0 = row_logloss(p0, yte_w)
        base_fold_ll.append(float(ll0.mean()))
        acc_ll.setdefault(("base", "ll"), []).append(ll0)
        for K in KS:
            acc_topk.setdefault(("base", "base", K), []).append(topk_by_date(s0_, yte_r, date_ix, K, seed + 31 * bi, nd))
        split_sum += reg.feature_importances_.astype(float)
        gain_sum += reg.booster_.feature_importance(importance_type="gain").astype(float)
        # permutation importance of each group (base model)
        rng = np.random.default_rng(seed + 1000 + bi)
        for gname, spec in perm_groups.items():
            cols = [col[c] for c in spec["cols"]]
            for mode in spec["modes"]:
                dll = np.zeros(len(Xte))
                sc_sum = {K: (np.zeros(nd), np.zeros(nd)) for K in KS}
                for _ in range(spec.get("repeats", PERM_REPEATS)):
                    Xp = permute_group(Xte, cols, date_ix, mode, rng)
                    pp = clf.predict_proba(Xp)[:, 1]
                    dll += (row_logloss(pp, yte_w) - ll0) / spec.get("repeats", PERM_REPEATS)
                    sp = reg.predict(Xp)
                    for K in KS:
                        s_, c_ = topk_by_date(sp, yte_r, date_ix, K, seed + 31 * bi, nd)
                        sc_sum[K] = (sc_sum[K][0] + s_ / spec.get("repeats", PERM_REPEATS), c_)
                acc_ll.setdefault(("perm", f"{gname}|{mode}"), []).append(dll)
                for K in KS:
                    acc_topk.setdefault(("perm", f"{gname}|{mode}", K), []).append(sc_sum[K])
        # drop-group ablation
        for gname, cols_n in abl_groups.items():
            keep = [i for i, n_ in enumerate(names) if n_ not in set(cols_n)]
            clf_a, reg_a = fit_models(Xtr[:, keep], ytr_w, ytr_r, params, seed + bi, n_jobs)
            pa = clf_a.predict_proba(Xte[:, keep])[:, 1]
            sa = reg_a.predict(Xte[:, keep])
            acc_ll.setdefault(("abl", gname), []).append(row_logloss(pa, yte_w))
            for K in KS:
                acc_topk.setdefault(("abl", gname, K), []).append(topk_by_date(sa, yte_r, date_ix, K, seed + 31 * bi, nd))
        # augmented model with placebo date-level columns
        if placebo_cols:
            clf_g, reg_g = fit_models(X_aug[tr], ytr_w, ytr_r, params, seed + bi, n_jobs)
            Xte_g = X_aug[te]
            llg = row_logloss(clf_g.predict_proba(Xte_g)[:, 1], yte_w)
            aug_base_ll.append(llg)
            aug_split += reg_g.feature_importances_.astype(float)
            aug_gain += reg_g.booster_.feature_importance(importance_type="gain").astype(float)
            rng2 = np.random.default_rng(seed + 2000 + bi)
            groups_aug = {f"real:{c}": [aug_names.index(c)] for c in breadth_cols}
            groups_aug.update({f"placebo:{c}": [aug_names.index(c)] for c in placebo_cols})
            for gname, cols in groups_aug.items():
                d_ = np.zeros(len(Xte_g))
                for _ in range(PERM_REPEATS):
                    Xp = permute_group(Xte_g, cols, date_ix, "date", rng2)
                    d_ += (row_logloss(clf_g.predict_proba(Xp)[:, 1], yte_w) - llg) / PERM_REPEATS
                aug_perm.setdefault(gname, []).append(d_)
        folds_out.append(dict(block=[b["s0"], b["s1"]], n_train=int(tr.sum()), n_test=int(te.sum()), n_dates=int(nd), base_logloss=_r(float(ll0.mean()), 5),
                              base_win_rate_test=_r(float(yte_w.mean()), 4)))
        if progress:
            print(f"  [{label}] block {b['s0']}-{b['s1']}: train {int(tr.sum())} test {int(te.sum())} ll={ll0.mean():.4f} ({time.time() - t0:.0f}s)", flush=True)
    return dict(folds=folds_out, acc_ll=acc_ll, acc_topk=acc_topk, split=split_sum, gain=gain_sum, names=names,
                aug=dict(names=aug_names, split=aug_split, gain=aug_gain, perm=aug_perm, base_ll=aug_base_ll) if placebo_cols else None)


def _topk_pool(parts: List[Tuple[np.ndarray, np.ndarray]]) -> Tuple[np.ndarray, np.ndarray]:
    return np.concatenate([p[0] for p in parts]), np.concatenate([p[1] for p in parts])


def _ll_pool_by_date(rows_ll: List[np.ndarray], t_blocks: List[np.ndarray]) -> Tuple[np.ndarray, np.ndarray]:
    """per-date sum and count of a per-row series across blocks (dates are unique across blocks because blocks do not overlap)."""
    sums, cnts = [], []
    for v, tt in zip(rows_ll, t_blocks):
        u, ix = np.unique(tt, return_inverse=True)
        sums.append(np.bincount(ix, weights=v, minlength=len(u)))
        cnts.append(np.bincount(ix, minlength=len(u)).astype(float))
    return np.concatenate(sums), np.concatenate(cnts)


def summarize_harness(H: dict, t_blocks: List[np.ndarray], perm_groups: Dict[str, dict], abl_groups: Dict[str, List[str]], seed: int = SEED) -> dict:
    """Turn the accumulators into the headline tables with date-bootstrap CIs."""
    out: Dict[str, Any] = {}
    base_sum, base_cnt = _ll_pool_by_date(H["acc_ll"][("base", "ll")], t_blocks)
    out["base_logloss"] = _r(float(base_sum.sum() / base_cnt.sum()), 5)
    out["n_test_rows"] = int(base_cnt.sum())
    out["n_test_dates"] = int(len(base_cnt))
    base_topk = {K: _topk_pool(H["acc_topk"][("base", "base", K)]) for K in KS}
    out["base_topK_net_R"] = {str(K): date_boot_ratio(base_topk[K][0], base_topk[K][1], BOOT, seed + K) for K in KS}
    # permutation
    perm = {}
    for key, parts in H["acc_ll"].items():
        if key[0] != "perm":
            continue
        s, c = _ll_pool_by_date(parts, t_blocks)
        row = dict(delta_logloss=date_boot_ratio(s, c, BOOT, seed + 3))
        for K in KS:
            ps, pc = _topk_pool(H["acc_topk"][("perm", key[1], K)])
            row[f"topK{K}_R_drop"] = date_boot_ratio(base_topk[K][0] - ps, base_topk[K][1], BOOT, seed + 5 + K)
        perm[key[1]] = row
    out["permutation"] = perm
    # ablation (without - with): positive log-loss means the group helps
    abl = {}
    for key, parts in H["acc_ll"].items():
        if key[0] != "abl":
            continue
        s, c = _ll_pool_by_date(parts, t_blocks)
        row = dict(logloss_without=_r(float(s.sum() / c.sum()), 5),
                   logloss_without_minus_with=date_boot_ratio(s - base_sum, c, BOOT, seed + 9))
        for K in KS:
            ws, wc = _topk_pool(H["acc_topk"][("abl", key[1], K)])
            row[f"topK{K}_R_without"] = date_boot_ratio(ws, wc, BOOT, seed + 11 + K)
            row[f"topK{K}_R_with_minus_without"] = date_boot_ratio(base_topk[K][0] - ws, base_topk[K][1], BOOT, seed + 13 + K)
        abl[key[1]] = row
    out["ablation"] = abl
    # split / gain importance of the base regressor (what Gemini reported)
    names = H["names"]
    sp, gn = H["split"], H["gain"]
    order = np.argsort(-sp)
    rank = {names[i]: int(r + 1) for r, i in enumerate(order)}
    grank = {names[i]: int(r + 1) for r, i in enumerate(np.argsort(-gn))}
    out["split_importance_top15"] = [dict(feature=names[i], splits=_r(float(sp[i]), 1), gain_rank=grank[names[i]]) for i in order[:15]]
    out["split_rank"] = {k: rank[k] for k in rank if k in set(G_BREADTH_PRIMARY + G_BREADTH_STRICT + P_BREADTH)}
    out["gain_rank"] = {k: grank[k] for k in grank if k in set(G_BREADTH_PRIMARY + G_BREADTH_STRICT + P_BREADTH)}
    out["n_features"] = len(names)
    # placebo
    if H.get("aug"):
        A = H["aug"]
        an = A["names"]
        sp2, gn2 = A["split"], A["gain"]
        r2 = {an[i]: int(r + 1) for r, i in enumerate(np.argsort(-sp2))}
        g2 = {an[i]: int(r + 1) for r, i in enumerate(np.argsort(-gn2))}
        pl = {}
        for gname, parts in A["perm"].items():
            s, c = _ll_pool_by_date(parts, t_blocks)
            c0 = gname.split(":", 1)[1]
            pl[gname] = dict(split_count=_r(float(sp2[an.index(c0)]), 1), split_rank=r2[c0], gain_rank=g2[c0], of=len(an),
                             perm_delta_logloss=date_boot_ratio(s, c, BOOT, seed + 17))
        out["placebo_augmented"] = pl
    out["folds"] = H["folds"]
    return out


# ====================================================================== Claim 2: feature sets
def gemini_feature_matrix(arr: dict, rows: np.ndarray) -> Tuple[np.ndarray, List[str]]:
    onehot = np.eye(len(SPA.ARCHETYPES), dtype=np.float32)[arr["arch_idx"][rows].astype(int)]
    X = np.hstack([arr["features"][rows], onehot]).astype(np.float32)
    return X, list(SPA.FEATURE_NAMES) + [f"arch_{a}" for a in SPA.ARCHETYPES]


def build_perm_groups_G(names: List[str]) -> Tuple[Dict[str, dict], Dict[str, List[str]], List[List[str]]]:
    nulls = make_null_groups(names, G_NULL_POOL_EXCLUDE, NULL_GROUPS_PERM, NULL_GROUP_SIZE, SEED + 61)
    perm = {"breadth_primary": dict(cols=G_BREADTH_PRIMARY, modes=["date", "row"]), "breadth_strict": dict(cols=G_BREADTH_STRICT, modes=["date", "row"]),
            "market_other": dict(cols=G_MARKET_OTHER, modes=["date", "row"]), "market_all": dict(cols=G_LAYER1, modes=["date"])}
    for k, g in enumerate(nulls):
        perm[f"null{k:02d}"] = dict(cols=g, modes=["row"])
    abl = {"breadth_primary": G_BREADTH_PRIMARY, "breadth_strict": G_BREADTH_STRICT, "market_all": G_LAYER1}
    for k in range(NULL_GROUPS_ABL_G):
        abl[f"null{k:02d}"] = nulls[k]
    return perm, abl, nulls


def build_perm_groups_P(names: List[str]) -> Tuple[Dict[str, dict], Dict[str, List[str]], List[List[str]]]:
    nulls = make_null_groups(names, P_NULL_POOL_EXCLUDE, NULL_GROUPS_PERM, NULL_GROUP_SIZE, SEED + 62)
    perm = {"breadth_primary": dict(cols=P_BREADTH, modes=["date", "row"]), "regime": dict(cols=P_REGIME, modes=["date", "row"]),
            "theme_subtheme": dict(cols=P_THEME, modes=["row"]), "market_all": dict(cols=P_BREADTH + P_REGIME, modes=["date"])}
    for k, g in enumerate(nulls):
        perm[f"null{k:02d}"] = dict(cols=g, modes=["row"])
    abl = {"breadth_primary": P_BREADTH, "breadth_plus_theme": P_BREADTH + P_THEME, "market_all": P_BREADTH + P_REGIME}
    for k in range(NULL_GROUPS_ABL_P):
        abl[f"null{k:02d}"] = nulls[k]
    return perm, abl, nulls


def null_percentile(perm_summary: dict, group: str, mode: str) -> dict:
    """Where the breadth group's permutation delta log-loss sits among the random same-size groups (row mode)."""
    base = perm_summary.get(f"{group}|{mode}", {}).get("delta_logloss", {}).get("mean")
    nulls = [v["delta_logloss"]["mean"] for k, v in perm_summary.items() if k.startswith("null") and v["delta_logloss"]["mean"] is not None]
    if base is None or not nulls:
        return {}
    nulls = np.array(nulls)
    return dict(group_delta_logloss=base, null_median=_r(float(np.median(nulls)), 6), null_p90=_r(float(np.percentile(nulls, 90)), 6),
                share_of_nulls_below=_r(float((nulls < base).mean()), 3), n_nulls=int(len(nulls)))


def run_claim2_G(arr: dict, records: List[dict], progress: bool = True, n_jobs: int = 2) -> dict:
    meta = arr["meta"]
    t_start = meta["t_start"]
    n_all = len(arr["t"])
    rows = np.arange(n_all)
    X, names = gemini_feature_matrix(arr, rows)
    t = arr["t"].astype(int)
    y_r = np.where(arr["o_E2_X5_present"] & arr["o_E2_X5_filled"], arr["o_E2_X5_netR"], np.nan).astype(np.float32)
    first_test = t_start + SPA.WALK_FORWARD_START
    last_test = meta["t_end"] - 1
    blocks = make_blocks(t, first_test, last_test, G_BLOCK_STEP, PURGE)
    perm, abl, nulls = build_perm_groups_G(names)
    # placebo columns (date-level)
    bs_series = {int(u): float(arr["breadth_sma50_series"][u]) for u in np.unique(t) if np.isfinite(arr["breadth_sma50_series"][u])}
    be_series = {int(u): float(arr["breadth_ema21_series"][u]) for u in np.unique(t) if np.isfinite(arr["breadth_ema21_series"][u])}
    ok_t = np.array([int(x) in bs_series and int(x) in be_series for x in t])
    X = X.copy()
    plc = {"plc_breadth_sma50_lag97": lag_placebo(t, bs_series, 97) if ok_t.all() else np.full(n_all, np.nan, dtype=np.float32),
           "plc_breadth_ema21_lag53": lag_placebo(t, be_series, 53) if ok_t.all() else np.full(n_all, np.nan, dtype=np.float32),
           "plc_ar1_097": ar1_placebo(t, X[:, names.index("breadth_sma50")], 0.97, SEED + 71)}
    H = run_harness(X, names, y_r, t, blocks, G_LGB, perm, abl, G_BREADTH_PRIMARY, plc, seed=SEED, n_jobs=n_jobs, progress=progress, label="G")
    # per-block date lists for pooling: rebuild from the same masks
    t_blocks = []
    ok_all = np.isfinite(y_r)
    for b in blocks:
        tr = ok_all & (t <= b["train_t_max"])
        te = ok_all & (t >= b["s0"]) & (t <= b["s1"])
        if tr.sum() < 200 or te.sum() < 10:
            continue
        t_blocks.append(t[te])
    res = summarize_harness(H, t_blocks, perm, abl)
    res["null_rank"] = {f"{g}|{m}": null_percentile(res["permutation"], g, m) for g, m in (("breadth_primary", "row"), ("breadth_strict", "row"))}
    res["null_groups"] = nulls[:NULL_GROUPS_ABL_G]
    res["axis"] = tercile_axis(arr, records)
    return res


def expanding_tercile_cuts(series: np.ndarray, sessions: np.ndarray, min_hist: int = 60) -> Dict[int, Tuple[float, float]]:
    cuts = {}
    for s in np.unique(sessions):
        hist = series[:s]
        hist = hist[np.isfinite(hist)]
        cuts[int(s)] = tuple(np.percentile(hist, [100 / 3.0, 200 / 3.0])) if hist.size >= min_hist else (np.nan, np.nan)
    return cuts


def tercile_axis(arr: dict, records: List[dict]) -> dict:
    """FIXED_E2_X5 OOS events by tercile of breadth_sma50 (expanding, causal cut points)."""
    M = claim1_matrices(arr, records)
    t, j, rows = M["t"], M["j"], M["rows"]
    r = M["SR"][:, I_E2X5]
    a = M["SA"][:, I_E2X5]
    series = arr["breadth_sma50_series"].astype(float)
    cuts = expanding_tercile_cuts(series, t)
    lvl = series[t]
    lo_c = np.array([cuts[int(x)][0] for x in t])
    hi_c = np.array([cuts[int(x)][1] for x in t])
    ok = np.isfinite(lvl) & np.isfinite(lo_c)
    terc = np.where(lvl <= lo_c, 0, np.where(lvl <= hi_c, 1, 2))
    return axis_stats(r, a, t, j, terc, ok, name="breadth_sma50 (expanding cuts)")


def axis_stats(r, a, t, j, terc, ok, name="") -> dict:
    out: Dict[str, Any] = dict(axis=name, n_total=int(ok.sum()))
    labels = ("LOW", "MID", "HIGH")
    for q in range(3):
        m = ok & (terc == q)
        if m.sum() < 5:
            out[labels[q]] = dict(n=int(m.sum()))
            continue
        out[labels[q]] = dict(n=int(m.sum()), sessions=int(len(np.unique(t[m]))), mean_netR=two_way_mean(r[m], t[m], j[m], seed=SEED + 600 + q),
                              mean_net_adr=two_way_mean(a[m], t[m], j[m], seed=SEED + 610 + q), win_rate_pct=_r(float((r[m] > 0).mean() * 100.0), 1),
                              halves_netR=half_means(r[m], t[m]) if m.sum() > 10 else None)
    # spread High - Low with a moving-block bootstrap over sessions
    sessions = np.unique(t[ok])
    pos = np.searchsorted(sessions, t[ok])
    nS = len(sessions)

    def per_session(x, mask_q):
        return np.bincount(pos[mask_q], weights=x[ok][mask_q], minlength=nS), np.bincount(pos[mask_q], minlength=nS).astype(float)

    qq = terc[ok]
    spread = {}
    for unit, x in (("R", r), ("ADR", a)):
        hs, hc = per_session(x, qq == 2)
        ls, lc = per_session(x, qq == 0)
        point = float(hs.sum() / hc.sum() - ls.sum() / lc.sum()) if hc.sum() and lc.sum() else float("nan")
        rng = np.random.default_rng(SEED + 640 + (unit == "ADR"))
        nb = int(np.ceil(nS / BLOCK_LEN))
        starts = rng.integers(0, max(1, nS - BLOCK_LEN + 1), size=(BOOT, nb))
        pick = np.minimum((starts[:, :, None] + np.arange(BLOCK_LEN)[None, None, :]).reshape(BOOT, -1)[:, :nS], nS - 1)
        with np.errstate(all="ignore"):
            d = hs[pick].sum(1) / hc[pick].sum(1) - ls[pick].sum(1) / lc[pick].sum(1)
        d = d[np.isfinite(d)]
        ci = [_r(v, 4) for v in np.percentile(d, [2.5, 97.5])] if d.size > 100 else None
        # halves
        h1 = sessions <= (sessions.min() + sessions.max()) / 2.0
        hv = []
        for hmask in (h1, ~h1):
            hh, hhc = hs[hmask].sum(), hc[hmask].sum()
            ll_, llc = ls[hmask].sum(), lc[hmask].sum()
            hv.append(_r(hh / hhc - ll_ / llc) if hhc and llc else None)
        spread[unit] = dict(high_minus_low=_r(point), ci95_block_bootstrap=ci, halves=hv)
    out["spread_high_minus_low"] = spread
    mid_vs_rest = {}
    return out


def run_claim2_P(cache_dir: Path, progress: bool = True, n_jobs: int = 2) -> dict:
    cache = Path(cache_dir) / "payoff_ds.npz"
    ds = SPM.build_dataset(SPM.SC.UPTO, SPM.SC.WINDOW, progress=progress, cache=str(cache))
    names = list(ds["feature_names"])
    X = ds["X"].astype(np.float32)
    t = ds["t"].astype(int)
    ok = ds["y_T15"] >= 0
    y_r = np.where(ok, ds["r_T15"], np.nan).astype(np.float32)
    meta = ds["meta"]
    folds = SPM.make_folds(ds["dates"], meta["w0"], meta["t_hi"], purge=PURGE)
    blocks = [dict(s0=f["s0"], s1=f["s1"], train_t_max=f["train_t_max"], month=f["month"]) for f in folds]
    perm, abl, nulls = build_perm_groups_P(names)
    bcol = names.index("breadth50")
    # confirm that the breadth group is constant within a date (so date-level permutation is exact)
    by_t = {}
    for u in np.unique(t):
        v = X[t == u, bcol]
        v = v[np.isfinite(v)]
        if v.size:
            by_t[int(u)] = float(np.median(v))
    ok_t = all(int(u) in by_t for u in np.unique(t))
    bcol2 = names.index("ad_z")
    by_t2 = {}
    for u in np.unique(t):
        v = X[t == u, bcol2]
        v = v[np.isfinite(v)]
        if v.size:
            by_t2[int(u)] = float(np.median(v))
    plc = {"plc_breadth50_lag97": lag_placebo(t, by_t, 97) if ok_t else np.full(len(t), np.nan, dtype=np.float32),
           "plc_adz_lag53": lag_placebo(t, by_t2, 53) if all(int(u) in by_t2 for u in np.unique(t)) else np.full(len(t), np.nan, dtype=np.float32),
           "plc_ar1_097": ar1_placebo(t, X[:, bcol], 0.97, SEED + 72)}
    H = run_harness(X, names, y_r, t, blocks, P_LGB, perm, abl, ["breadth50", "ad_z"], plc, seed=SEED, n_jobs=n_jobs, progress=progress, label="P")
    t_blocks = []
    for b in blocks:
        tr = np.isfinite(y_r) & (t <= b["train_t_max"])
        te = np.isfinite(y_r) & (t >= b["s0"]) & (t <= b["s1"])
        if tr.sum() < 200 or te.sum() < 10:
            continue
        t_blocks.append(t[te])
    res = summarize_harness(H, t_blocks, perm, abl)
    res["null_rank"] = {f"{g}|{m}": null_percentile(res["permutation"], g, m) for g, m in (("breadth_primary", "row"),)}
    res["null_groups"] = nulls[:NULL_GROUPS_ABL_P]
    # supplementary: breadth50 terciles (cuts from the training rows of each fold) on the T15 pool
    j = ds["j"].astype(int)
    terc = np.full(len(t), -1)
    for b in blocks:
        trm = np.isfinite(y_r) & (t <= b["train_t_max"])
        tem = np.isfinite(y_r) & (t >= b["s0"]) & (t <= b["s1"])
        if trm.sum() < 200 or tem.sum() < 10:
            continue
        cuts = np.nanpercentile(X[trm, bcol], [100 / 3.0, 200 / 3.0])
        v = X[tem, bcol]
        terc[tem] = np.where(v <= cuts[0], 0, np.where(v <= cuts[1], 1, 2))
    mm = terc >= 0
    res["axis_T15_pool"] = axis_stats(np.nan_to_num(y_r), np.nan_to_num(y_r), t, j, terc, mm, name="breadth50 terciles (fold-train cuts), T15 pool, R units only")
    res["folds_months"] = [b["month"] for b in blocks]
    return res


def prior_logloss(y_r: np.ndarray, t: np.ndarray, blocks: List[dict]) -> dict:
    """Reference for the harness log-loss: the training-fold win rate used as a constant forecast (pooled over the same test rows)."""
    ok = np.isfinite(y_r)
    win = (y_r > 0).astype(float)
    tot, n = 0.0, 0
    for b in blocks:
        tr = ok & (t <= b["train_t_max"])
        te = ok & (t >= b["s0"]) & (t <= b["s1"])
        if tr.sum() < 200 or te.sum() < 10:
            continue
        p = float(win[tr].mean())
        tot += float(row_logloss(np.full(int(te.sum()), p), win[te]).sum())
        n += int(te.sum())
    return dict(prior_logloss=_r(tot / n, 5), n=n)


def run_prior_stage(out_path: Path, cache_dir: Path) -> dict:
    """Adds the constant-win-rate reference log-loss to results.json (descriptive; same blocks as the harness)."""
    res = json.loads(Path(out_path).read_text(encoding="utf-8"))
    arr = load_arrays(Path(cache_dir) / "gemini_events.npz")
    t = arr["t"].astype(int)
    y = np.where(arr["o_E2_X5_present"] & arr["o_E2_X5_filled"], arr["o_E2_X5_netR"], np.nan)
    meta = arr["meta"]
    gb = make_blocks(t, meta["t_start"] + SPA.WALK_FORWARD_START, meta["t_end"] - 1, G_BLOCK_STEP, PURGE)
    res["claim2"]["G"]["prior_reference"] = prior_logloss(y, t, gb)
    ds = SPM.build_dataset(SPM.SC.UPTO, SPM.SC.WINDOW, progress=False, cache=str(Path(cache_dir) / "payoff_ds.npz"))
    tp = ds["t"].astype(int)
    yp = np.where(ds["y_T15"] >= 0, ds["r_T15"], np.nan)
    folds = SPM.make_folds(ds["dates"], ds["meta"]["w0"], ds["meta"]["t_hi"], purge=PURGE)
    pb = [dict(s0=f["s0"], s1=f["s1"], train_t_max=f["train_t_max"]) for f in folds]
    res["claim2"]["P"]["prior_reference"] = prior_logloss(yp, tp, pb)
    _dump(out_path, res)
    return res


# ====================================================================== Claim 2: verdict
def _perm_ok(sec: dict) -> bool:
    p = sec["permutation"].get("breadth_primary|date", {}).get("delta_logloss", {})
    return ci_lo(p) is not None and ci_lo(p) > 0


def _abl_ok(sec: dict) -> bool:
    a = sec["ablation"].get("breadth_primary", {})
    ll = a.get("logloss_without_minus_with", {})
    k5 = a.get("topK5_R_with_minus_without", {})
    return ci_lo(ll) is not None and ci_lo(ll) > 0 and k5.get("mean") is not None and k5["mean"] >= 0


def claim2_verdict(G: dict, P: dict) -> dict:
    rf_g = _perm_ok(G) and _abl_ok(G)
    rf_p = _perm_ok(P) and _abl_ok(P)
    rf = rf_g and rf_p
    sp = G["axis"]["spread_high_minus_low"]
    ax = True
    for unit in ("R", "ADR"):
        ci = sp[unit]["ci95_block_bootstrap"]
        if ci is None or not (ci[0] > 0 or ci[1] < 0):
            ax = False
    hv = sp["R"]["halves"]
    if not all(h is not None and np.sign(h) == np.sign(sp["R"]["high_minus_low"]) for h in hv):
        ax = False
    top8 = {r["feature"] for r in G["split_importance_top15"][:8]}
    split_replicates = sum(1 for c in G_BREADTH_PRIMARY if c in top8) >= 3
    if ax and rf:
        v = "BREADTH MATTERS (as axis / as ranker feature)"
    elif ax:
        v = "BREADTH MATTERS (as axis)"
    elif rf:
        v = "BREADTH MATTERS (as ranker feature)"
    elif (not _perm_ok(G) or not _abl_ok(G)) and split_replicates:
        v = "ARTIFACT OF IMPORTANCE METHOD"
    else:
        v = "INCONCLUSIVE"
    return dict(verdict=v, RF_G=bool(rf_g), RF_P=bool(rf_p), AX=bool(ax), split_count_replicates_top8=bool(split_replicates),
                perm_ok_G=bool(_perm_ok(G)), abl_ok_G=bool(_abl_ok(G)), perm_ok_P=bool(_perm_ok(P)), abl_ok_P=bool(_abl_ok(P)))


# ====================================================================== orchestration
def _dump(path: Path, obj: dict) -> None:
    Path(path).parent.mkdir(parents=True, exist_ok=True)
    Path(path).write_text(json.dumps(obj, indent=1, default=SC._json_default, allow_nan=True), encoding="utf-8")


# ====================================================================== script-drift guard and runs.log (audit M3, 2026-11-01)
RUNS_LOG = OUT_DIR / "runs.log"                          # append-only; one start and one end line per run


def script_sha() -> str:
    return hashlib.sha256(Path(__file__).read_bytes()).hexdigest()


def require_script_hash(rec: dict) -> None:
    """Refuse to run if this script changed after the pre-registration was written (a prereg with no script hash also refuses)."""
    if rec.get("script_sha256_at_write") != script_sha():
        raise RuntimeError(f"{Path(__file__).name} changed after the pre-registration was written (script hash differs or is not recorded)")


def _append_jsonl(path: Path, rec: dict) -> None:
    """Append-only writer. Never truncates or rewrites existing lines."""
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    with open(path, "a", encoding="utf-8") as fh:
        fh.write(json.dumps(rec, sort_keys=True, ensure_ascii=False) + "\n")


def _now() -> str:
    return dt.datetime.now().astimezone().isoformat(timespec="seconds")


def log_run_start(path: Path, rec: dict, prereg_path: Path, **extra) -> None:
    _append_jsonl(path, dict(event="run_start", timestamp=_now(), prereg=Path(prereg_path).name,
                             protocol_sha256=rec["protocol_sha256"], script_sha256=script_sha(), **extra))


def log_run_end(path: Path, rec: dict, results_path: Path, runtime_sec: float) -> None:
    rp = Path(results_path)
    _append_jsonl(path, dict(event="run_end", timestamp=_now(), protocol_sha256=rec["protocol_sha256"],
                             results_file=rp.name, results_sha256=hashlib.sha256(rp.read_bytes()).hexdigest(),
                             runtime_sec=round(float(runtime_sec), 1)))


def drift_disclosure() -> str:
    """One report line: does this script still match the script hash the pre-registration recorded?"""
    mt = dt.datetime.fromtimestamp(Path(__file__).stat().st_mtime).astimezone().isoformat(timespec="minutes")
    try:
        at_write = json.loads(PREREG_PATH.read_text(encoding="utf-8")).get("script_sha256_at_write")
    except (OSError, ValueError):
        at_write = None
    now = script_sha()
    if at_write is None:
        return f"Script drift after pre-registration: Unverified (the pre-registration records no script hash; script sha256 `{now[:12]}`, file mtime {mt})."
    if at_write == now:
        return f"Script drift after pre-registration: none (script sha256 `{now[:12]}` matches the pre-registration)."
    return (f"Script drift after pre-registration: YES (script sha256 `{now[:12]}` differs from `{at_write[:12]}` recorded at write; "
            f"file mtime {mt}; disclosed here, not re-verified by a rerun).")


def run(stage: str = "all", out_path: Path = RESULTS_PATH, prereg_path: Path = PREREG_PATH, cache_dir: Path = CACHE_DIR,
        progress: bool = True, n_jobs: int = 2) -> dict:
    prereg = load_prereg(prereg_path)                           # FIRST: no prereg -> nothing is loaded or computed
    require_script_hash(prereg)                 # audit M3: refuse if the script changed after registration
    log_run_start(RUNS_LOG, prereg, prereg_path, stage=stage)
    out_path = Path(out_path)
    cache_dir = Path(cache_dir)
    t0 = time.time()
    results: Dict[str, Any] = dict(meta=dict(study="router_breadth_replication", node="RB_ROUTER_REPL",
                                             status="EXPLORATORY; not a registry input; the word PROVEN is not used",
                                             prereg_protocol_sha256=prereg["protocol_sha256"], prereg_file_sha256=prereg["file_sha256"], seed=SEED))
    if out_path.exists():
        old = json.loads(out_path.read_text(encoding="utf-8"))
        if old.get("meta", {}).get("prereg_protocol_sha256") == prereg["protocol_sha256"]:
            results = old
    ev_path = cache_dir / "gemini_events.npz"
    if ev_path.exists():
        arr = load_arrays(ev_path)
        if progress:
            print(f"events loaded from {ev_path}", flush=True)
    else:
        arr = build_gemini_events(SPA.UPTO, SPA.WINDOW, SPA.WARMUP, progress=progress)
        save_arrays(arr, ev_path)
        arr = load_arrays(ev_path)
    results["meta"]["events"] = arr["meta"]
    records = None
    if stage in ("all", "claim1"):
        records = run_gemini_walk_forward(arr)
        results["claim1"] = run_claim1(arr, progress=progress, records=records)
        _dump(out_path, results)
    if stage in ("all", "claim2"):
        records = records if records is not None else run_gemini_walk_forward(arr)
        results.setdefault("claim2", {})
        results["claim2"]["G"] = run_claim2_G(arr, records, progress=progress, n_jobs=n_jobs)
        _dump(out_path, results)
        results["claim2"]["P"] = run_claim2_P(cache_dir, progress=progress, n_jobs=n_jobs)
        results["claim2"]["verdict"] = claim2_verdict(results["claim2"]["G"], results["claim2"]["P"])
        _dump(out_path, results)
    results["meta"]["runtime_sec_last_invocation"] = round(time.time() - t0, 1)
    _dump(out_path, results)
    log_run_end(RUNS_LOG, prereg, out_path, time.time() - t0)
    return results


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description="Router + breadth replication (RB_ROUTER_REPL)")
    ap.add_argument("--write-prereg", action="store_true")
    ap.add_argument("--stage", default="all", choices=["all", "claim1", "claim2", "rerun_gemini", "prior"])
    ap.add_argument("--out", default=str(RESULTS_PATH))
    ap.add_argument("--cache-dir", default=str(CACHE_DIR))
    ap.add_argument("--jobs", type=int, default=2)
    ap.add_argument("--quiet", action="store_true")
    a = ap.parse_args(argv)
    if a.write_prereg:
        print(write_prereg(PREREG_PATH))
        return 0
    if a.stage == "prior":
        run_prior_stage(Path(a.out), Path(a.cache_dir))
        return 0
    if a.stage == "rerun_gemini":
        rerun_gemini_as_is(OUT_DIR / "gemini_rerun_as_is.json")
        return 0
    run(stage=a.stage, out_path=Path(a.out), cache_dir=Path(a.cache_dir), progress=not a.quiet, n_jobs=a.jobs)
    return 0


if __name__ == "__main__":
    sys.exit(main())
