"""Locked-year confirmation of the pre-declared ARM3_DEP|E1 pool and ARM1_EP_GAP|E1|1.8adr|hold20 (attr-satmaps-dep-confirm-20261101-001). Runs once.

study_catalyst_w5.py is imported read-only and never edited. Its run() accepts only the discovery window, so the signal,
fill, control and statistics path below calls the study's own helpers on another window with the same steps as run().
--validate-discovery replays the path on the discovery window and checks the 7 cells against results_v2.json; it writes nothing.

Refuses when: confirm_prereg.json is missing; its file sha256 differs from EXPECTED_PREREG_FILE_SHA256; its protocol hash
differs from protocol_sha256; the study hash or the discovery-results hash differs from the pre-registration; the cell or
window lists differ from this runner; or confirm_results.json already exists (written once, exclusively).

Usage:
  python tools/testlab/confirm_dep.py --validate-discovery
  python tools/testlab/confirm_dep.py --confirm
"""
from __future__ import annotations

import argparse
import datetime as dt
import hashlib
import json
import math
import sys
import time
import warnings
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
if str(HERE) not in sys.path:
    sys.path.insert(0, str(HERE))
import study_catalyst_w5 as S  # noqa: E402

OUT_DIR = S.OUT_DIR
CONFIRM_PREREG_PATH = OUT_DIR / "confirm_prereg.json"
CONFIRM_RESULTS_PATH = OUT_DIR / "confirm_results.json"
DISCOVERY_RESULTS_PATH = S.RESULTS_PATH
STUDY_PATH = HERE / "study_catalyst_w5.py"
EXPECTED_PREREG_FILE_SHA256 = "764969b71884d584f66e9db0df433d6b60767c53cd4af963e38917fcf38324c9"
CODE_FILES = {"study_catalyst_w5_sha256": STUDY_PATH}
ATTRIBUTION_ID = "attr-satmaps-dep-confirm-20261101-001"
LOCK_START = "2025-11-01"
LOCK_END = "2026-10-27"
DISC_START = S.WINDOW_START
DISC_END = S.UPTO
ARM3_CELLS = [
    "ARM3_DEP|E1|1.25adr|X5", "ARM3_DEP|E1|1.25adr|hold20",
    "ARM3_DEP|E1|1.5adr|X5", "ARM3_DEP|E1|1.5adr|hold20",
    "ARM3_DEP|E1|1.8adr|X5", "ARM3_DEP|E1|1.8adr|hold20",
]
ARM1_CELL = "ARM1_EP_GAP|E1|1.8adr|hold20"
CELLS = ARM3_CELLS + [ARM1_CELL]
POOL_KEY = "POOL_ARM3_DEP_E1_6CELL"
SPLITS = ("all_rows", "excl_postswitch_fno")
MIN_N = S.MIN_N_STATS
MIN_SESS = S.MIN_SESSIONS_STATS


def _sha_file(p) -> str:
    return hashlib.sha256(Path(p).read_bytes()).hexdigest()


def _protocol_sha(proto: dict) -> str:
    return hashlib.sha256(json.dumps(proto, sort_keys=True, separators=(",", ":"), ensure_ascii=False).encode("utf-8")).hexdigest()


def require_confirm_prereg(path=CONFIRM_PREREG_PATH, code_files: dict | None = None,
                           expected_file_sha: str | None = EXPECTED_PREREG_FILE_SHA256,
                           discovery_results_path=DISCOVERY_RESULTS_PATH) -> dict:
    """Every hash and list check in one place. Raises RuntimeError on any mismatch; reads no locked-year market data."""
    path = Path(path)
    if not path.exists():
        raise RuntimeError(f"no confirmation pre-registration at {path}")
    if expected_file_sha is not None and _sha_file(path) != expected_file_sha:
        raise RuntimeError("confirm_prereg.json sha256 differs from the value declared for this confirmation")
    rec = json.loads(path.read_text(encoding="utf-8"))
    proto = rec["protocol"]
    if _protocol_sha(proto) != rec["protocol_sha256"]:
        raise RuntimeError("confirm_prereg.json protocol was edited after it was written (protocol hash differs)")
    files = CODE_FILES if code_files is None else code_files
    for key, p in files.items():
        if proto["code"].get(key) != _sha_file(Path(p)):
            raise RuntimeError(f"code hash differs: {key} ({p})")
    if proto["source"]["discovery_results_sha256"] != _sha_file(discovery_results_path):
        raise RuntimeError("discovery results_v2.json differs from the file the pre-registration was written against")
    if proto["cells"] != CELLS or proto["pooled"]["cells"] != ARM3_CELLS:
        raise RuntimeError("cells in the pre-registration do not match this runner")
    if (proto["windows"]["locked_start"], proto["windows"]["locked_end"]) != (LOCK_START, LOCK_END):
        raise RuntimeError("locked window in the pre-registration does not match this runner")
    return rec


def _panel(window_start: str, upto: str) -> dict:
    """Bars, features, reaction mask and signal hits for one window. Mirrors study_catalyst_w5.run() step by step."""
    n_win = sum(1 for d, _ in S.BS.sessions(upto=upto) if d >= window_start)
    D = S.SC.load_bars(upto, n_win + S.WARMUP, progress=False)
    dates = D["dates"]
    syms = [str(s) for s in D["syms"]]
    T, N = len(dates), len(syms)
    if dates[-1] > upto:
        raise RuntimeError("bars loaded past the window end")
    W_start = next(i for i, d in enumerate(dates) if d >= window_start)
    end_valid = T - S.MAX_HOLD
    valid_window = np.zeros(T, dtype=bool)
    valid_window[W_start:end_valid] = True
    valid_dates = dates[W_start:end_valid]
    half_session = valid_dates[len(valid_dates) // 2]

    regime, chop, below200, notetf = S.SC.load_regime(upto, dates, syms)
    D["notetf"] = notetf
    react, reac_stats = S.load_reactions(dates, syms)
    _react_unused, bm_ahead, cal_meta = S.SC.load_calendars(dates, syms)
    ext = dict(
        regime=regime, chop=chop, idx_below200=below200, react=react, bm_ahead=bm_ahead,
        listing_ord=np.full(N, np.nan), listing_idx=np.full(N, -1, dtype=int),
        date_ord=[dt.date.fromisoformat(d).toordinal() for d in dates],
    )
    F = S.SC.compute_features(D, ext)
    c, o, h, l, v = D["c"], D["o"], D["h"], D["l"], D["v"]
    F["adr_rs"] = c * F["adr"] / 100.0
    F["fip63"] = S.compute_fip63(F["ret"])
    # APOLLO-only fields (is_dist, ls auction masking) are omitted: no ARM1/ARM2/ARM3 rule reads them.
    for key in list(F.keys()):
        x = F[key]
        if key != "adr_rs" and isinstance(x, np.ndarray) and x.ndim == 2 and x.dtype == np.float64:
            F[key] = x.astype(np.float32)
    adr_rs = F["adr_rs"]
    amask = S.auction_mask(dates, syms, S.load_fno(), S.AUCTION_SWITCH)

    liq_mask = F["liq"] & ~F["locked"] & F["base_ok"] & np.broadcast_to(notetf[None, :], (T, N))
    tier_ix = np.asarray(S.SC.tier_index(F["turn_med_y"]), dtype=np.int64)
    ema21 = S.SC.ema_cols(c, 21)
    sma5 = np.full((T, N), np.nan)
    with warnings.catch_warnings():
        warnings.simplefilter("ignore", RuntimeWarning)
        for t in range(4, T):
            sma5[t] = np.nanmean(c[t - 4:t + 1], axis=0)
    D4 = dict(o=o, h=h, l=l, c=c, sma5=sma5, ema=ema21)

    h10 = S.SC.shift(S.SC.rmax(h, 10, 10), 1)
    gap_ok, burst_ok = S.classify_reaction(F["gap_pct"], F["adr"], o > h10, F["run10"], c > o, F["dcr"], v, F["vmed"], F["ret_adr"])
    ep_gap_mask = react & gap_ok & liq_mask
    ep_burst_mask = react & burst_ok & liq_mask

    dep_mask = np.zeros((T, N), dtype=bool)
    dep_day1_low = np.full((T, N), np.nan)
    all_ep_react = ep_gap_mask | ep_burst_mask
    for j in range(N):
        react_ts = np.where(all_ep_react[:, j])[0]
        for r_t in react_ts:
            l_day1 = l[r_t, j]
            c_day1 = c[r_t, j]
            o_day1 = o[r_t, j]
            v_day1 = v[r_t, j]
            for offset in range(2, 9):
                t_dep = r_t + offset
                if t_dep >= T:
                    break
                if not liq_mask[t_dep, j]:
                    continue
                if np.nanmin(l[r_t + 1:t_dep + 1, j]) < l_day1 * 0.998:
                    break
                is_vdu = (v[t_dep, j] <= 0.60 * v_day1) or F["inside"][t_dep, j] or F["nr7"][t_dep, j]
                holds_price = (c[t_dep, j] >= c_day1 * 0.995) or (c[t_dep, j] >= o_day1)
                is_reclaim = (c[t_dep, j] > h[t_dep - 1, j]) or (S.dcr_at(F, t_dep, j) and c[t_dep, j] > o[t_dep, j])
                if is_vdu and holds_price and is_reclaim:
                    dep_mask[t_dep, j] = True
                    dep_day1_low[t_dep, j] = l_day1

    def hits_of(mask):
        t_a, j_a = np.where(mask & valid_window[:, None])
        return t_a.astype(np.int64), j_a.astype(np.int64)

    arms_hits = {
        "ARM1_EP_GAP": hits_of(ep_gap_mask),
        "ARM2_EP_BURST": hits_of(ep_burst_mask),
        "ARM3_DEP": hits_of(dep_mask),
    }
    return dict(
        dates=dates, syms=syms, T=T, N=N, valid_dates=valid_dates, half_session=half_session,
        c=c, o=o, h=h, l=l, v=v, adr_rs=adr_rs, tier_ix=tier_ix, liq_mask=liq_mask, D4=D4,
        arms_hits=arms_hits, dep_day1_low=dep_day1_low, amask=amask, reac_stats=reac_stats,
        bm_first_intimation=cal_meta.get("bm_first_intimation"),
    )


def _arm_block(ctx: dict, arm: str, t_arr, j_arr, liq: np.ndarray, sig_union: dict) -> dict:
    """Signal fields, forward bars and matched control draws for one arm. Draws use the study's per-arm seed, once per arm."""
    K = S.K_CTRL
    M = len(t_arr)
    is_dep = arm == "ARM3_DEP"
    c, h, l, v = ctx["c"], ctx["h"], ctx["l"], ctx["v"]
    adr_rs, tier_ix, D4 = ctx["adr_rs"], ctx["tier_ix"], ctx["D4"]
    blk = dict(arm=arm, M=M, K=K, is_dep=is_dep, t=t_arr, j=j_arr)
    if M == 0:
        return blk
    blk["sig_adr"] = adr_rs[t_arr, j_arr]
    blk["sig_tier"] = tier_ix[t_arr, j_arr]
    sig_l = l[t_arr, j_arr]
    blk["sig_l"] = sig_l
    blk["sig_dlow"] = ctx["dep_day1_low"][t_arr, j_arr] if is_dep else np.full(M, np.nan)
    blk["fe"] = S.fwd_bars(D4, t_arr, j_arr)
    blk["eref"] = S.tick_up(h[t_arr, j_arr])  # E1 buy-stop reference
    rng = np.random.default_rng(S.SEED + S.ARMS.index(arm))
    draws, n_avail = S.draw_controls(t_arr, blk["sig_tier"], liq, tier_ix, sig_union, rng, K)
    t_rep = np.repeat(t_arr, K)
    j_flat = draws.reshape(-1)
    inval = j_flat < 0
    j_use = np.where(inval, 0, j_flat)
    fc = S.fwd_bars(D4, t_rep, j_use)
    for key in ("O", "H", "L", "C", "S5"):
        fc[key][inval] = np.nan
    blk["fc"] = fc
    blk["c_adr"] = np.where(inval, np.nan, adr_rs[t_rep, j_use])
    blk["c_tier"] = np.where(inval, 0, tier_ix[t_rep, j_use]).astype(np.int64)
    blk["c_entry"] = S.tick_up(np.where(inval, np.nan, h[t_rep, j_use]))
    blk["n_avail_median"] = float(np.median(n_avail))
    blk["events_zero_controls"] = int((n_avail == 0).sum())
    return blk


def _cell_eval(ctx: dict, blk: dict, cid: str) -> tuple[dict, np.ndarray, np.ndarray]:
    """One declared cell: event fills, matched-control lift, 2-way CI and halves, all as study_catalyst_w5.run()."""
    arm_, entry, stop_name, exit_name = cid.split("|")
    assert entry == "E1", cid
    mult = float(stop_name.replace("adr", ""))
    M, K = blk["M"], blk["K"]
    t_arr, j_arr = blk["t"], blk["j"]
    dates, syms, hs = ctx["dates"], ctx["syms"], ctx["half_session"]
    dd_all = [dates[t] for t in t_arr.tolist()]
    ss_all = [syms[j] for j in j_arr.tolist()]
    if M == 0:
        empty = dict(cell_id=cid, n=0, n_sessions=0, n_lift=0, underpowered=True, profitable_flag=False, lift_flag=False)
        return empty, np.zeros(0), np.zeros(0)
    fe = blk["fe"]
    stop = S.structural_stop(blk["eref"], blk["sig_adr"], blk["sig_l"], blk["sig_dlow"], mult, blk["is_dep"])
    ev = S.simulate_trades("E1", blk["eref"], stop, blk["sig_adr"], blk["sig_tier"], fe["O"], fe["H"], fe["L"], fe["C"], fe["S5"],
                           exit_name, lx=fe["Lx"], ex=fe["Ex"])
    w_ev = ev["planned_risk"] / blk["sig_adr"]
    fc = blk["fc"]
    fill_ref = np.maximum(blk["c_entry"], fc["O"][:, 0])
    c_stop = S.matched_control_stop(fill_ref, blk["c_adr"], np.repeat(w_ev, K))
    cs_ = S.simulate_trades("E1", blk["c_entry"], c_stop, blk["c_adr"], blk["c_tier"], fc["O"], fc["H"], fc["L"], fc["C"], fc["S5"],
                            exit_name, lx=fc["Lx"], ex=fc["Ex"])
    filled = ev["filled"]
    ev_idx = np.flatnonzero(filled)
    ctrl_mean = S._row_mean(cs_["net_r"].reshape(M, K))
    pair = ev_idx[np.isfinite(ctrl_mean[ev_idx])]
    lift_full = np.full(M, np.nan)
    lift_full[pair] = ev["net_r"][pair] - ctrl_mean[pair]
    net_full = np.where(filled, ev["net_r"], np.nan)
    st_net = S.cell_stat(ev["net_r"][ev_idx], [dd_all[i] for i in ev_idx], [ss_all[i] for i in ev_idx], hs)
    st_lift = S.cell_stat(lift_full[pair], [dd_all[i] for i in pair], [ss_all[i] for i in pair], hs)
    fm = ctx["amask"]
    T = ctx["T"]
    resid = 0
    for i in ev_idx:
        t, j, xd = int(t_arr[i]), int(j_arr[i]), int(ev["exit_day"][i])
        if fm[t + 1:min(T, t + xd + 1), j].any():
            resid += 1
    res = _stat_row(cid, st_net, st_lift, ctrl_mean[pair], filled, ev["net_r"][ev_idx], resid)
    cf = cs_["filled"]
    ct_w = (cs_["planned_risk"] / blk["c_adr"])[cf]
    res["median_event_stop_adr"] = S._f(np.nanmedian(w_ev[ev_idx])) if len(ev_idx) else None
    res["median_control_stop_adr"] = S._f(np.nanmedian(ct_w)) if ct_w.size else None
    return res, net_full, lift_full


def _gt0(x) -> bool:
    return x is not None and math.isfinite(float(x)) and float(x) > 0


def _stat_row(cid, st_net, st_lift, ctrl_pair_mean, filled, net_r_filled, resid) -> dict:
    underpowered = st_net["n"] < MIN_N or st_net["sessions"] < MIN_SESS
    row = dict(
        cell_id=cid,
        n=st_net["n"], n_sessions=st_net["sessions"], n_lift=st_lift["n"],
        filled_trades=int(np.sum(filled)),
        net_R_mean=S._f(st_net["mean"]), net_R_ci95=[S._f(st_net["ci_lo"]), S._f(st_net["ci_hi"])],
        net_R_halves=[S._f(st_net["h1"]), S._f(st_net["h2"])],
        win_rate_pct=S._f(100.0 * np.mean(net_r_filled > 0)) if len(net_r_filled) else None,
        ctrl_net_R_mean=S._f(np.mean(ctrl_pair_mean)) if len(ctrl_pair_mean) else None,
        lift_R_mean=S._f(st_lift["mean"]), lift_R_ci95=[S._f(st_lift["ci_lo"]), S._f(st_lift["ci_hi"])],
        lift_R_halves=[S._f(st_lift["h1"]), S._f(st_lift["h2"])],
        residual_postswitch_fno_trades=int(resid),
        underpowered=bool(underpowered),
    )
    row["profitable_flag"] = bool((not underpowered) and _gt0(st_net["ci_lo"]))
    row["lift_flag"] = bool((not underpowered) and _gt0(st_lift["ci_lo"]))
    return row


def _pool_row(ctx: dict, net_list: list, lift_list: list, dd_all: list, ss_all: list) -> dict:
    """Pooled ARM3 result per signal event: equal-weight mean over the pool cells in which the event fills (net) or has a control mean (lift)."""
    hs = ctx["half_session"]
    if not net_list or len(net_list[0]) == 0:
        return _stat_row(POOL_KEY, S.cell_stat([], [], [], hs), S.cell_stat([], [], [], hs), np.zeros(0), np.zeros(0, bool), np.zeros(0), 0)
    with warnings.catch_warnings():
        warnings.simplefilter("ignore", RuntimeWarning)
        pn = np.nanmean(np.vstack(net_list), axis=0)
        pl = np.nanmean(np.vstack(lift_list), axis=0)
    ok_n = np.flatnonzero(np.isfinite(pn))
    ok_l = np.flatnonzero(np.isfinite(pl))
    st_net = S.cell_stat(pn[ok_n], [dd_all[i] for i in ok_n], [ss_all[i] for i in ok_n], hs)
    st_lift = S.cell_stat(pl[ok_l], [dd_all[i] for i in ok_l], [ss_all[i] for i in ok_l], hs)
    row = _stat_row(POOL_KEY, st_net, st_lift, pl[ok_l], np.isfinite(pn), pn[ok_n], 0)
    row["cells_in_pool"] = len(net_list)
    return row


def _evaluate_split(ctx: dict, drop: np.ndarray) -> dict:
    """drop (T, N) bool: post-switch F&O stock-days removed from signals and from the control pool (all False for all_rows)."""
    hits = {}
    for arm in S.ARMS:
        t_a, j_a = ctx["arms_hits"][arm]
        keep = ~drop[t_a, j_a] if len(t_a) else np.zeros(0, dtype=bool)
        hits[arm] = (t_a[keep], j_a[keep])
    sig_union_raw: dict = {}
    for arm in S.ARMS:
        ta, ja = hits[arm]
        for t_, j_ in zip(ta.tolist(), ja.tolist()):
            sig_union_raw.setdefault(t_, set()).add(j_)
    sig_union = {t_: np.array(sorted(s), dtype=np.int64) for t_, s in sig_union_raw.items()}
    liq = ctx["liq_mask"] & ~drop

    cells: dict = {}
    arm3_net, arm3_lift = [], []
    arm3_blk = None
    arms_meta = {}
    for arm in ("ARM1_EP_GAP", "ARM3_DEP"):
        t_arr, j_arr = hits[arm]
        blk = _arm_block(ctx, arm, t_arr, j_arr, liq, sig_union)
        arms_meta[arm] = dict(M=int(len(t_arr)), median_eligible_controls=blk.get("n_avail_median"),
                              events_zero_eligible_controls=blk.get("events_zero_controls"))
        for cid in CELLS:
            if not cid.startswith(arm + "|"):
                continue
            row, net_full, lift_full = _cell_eval(ctx, blk, cid)
            cells[cid] = row
            if arm == "ARM3_DEP":
                arm3_net.append(net_full)
                arm3_lift.append(lift_full)
        if arm == "ARM3_DEP":
            arm3_blk = (t_arr, j_arr)
    t3, j3 = arm3_blk
    dd3 = [ctx["dates"][t] for t in t3.tolist()]
    ss3 = [ctx["syms"][j] for j in j3.tolist()]
    pool = _pool_row(ctx, arm3_net, arm3_lift, dd3, ss3) if arm3_net else None
    return dict(
        n_signals={arm: arms_meta[arm]["M"] for arm in arms_meta},
        arms_meta=arms_meta,
        cells=cells,
        pool=pool,
        dropped_signal_rows=int(sum(len(ctx["arms_hits"][a][0]) - len(hits[a][0]) for a in S.ARMS)),
    )


def _split_row(split_out: dict, key: str) -> dict:
    """The result row for one declared cell or the pool in one split; a missing row never flags."""
    if key == POOL_KEY:
        row = split_out.get("pool")
    else:
        row = split_out["cells"].get(key)
    if row is None:
        return dict(profitable_flag=False, lift_flag=False)
    return row


def _joint_label(per_split: dict, key: str) -> str:
    prof = all(_split_row(per_split[s], key)["profitable_flag"] for s in SPLITS)
    lift = all(_split_row(per_split[s], key)["lift_flag"] for s in SPLITS)
    if prof and lift:
        return "CONFIRMED PROFITABLE + LIFT CONFIRMED"
    if prof:
        return "CONFIRMED PROFITABLE"
    if lift:
        return "LIFT CONFIRMED"
    return "NOT CONFIRMED"


def _check_against_discovery(ctx: dict) -> bool:
    """Replay on the discovery window must reproduce results_v2.json for the 7 cells (rounded to 4 dp)."""
    drop = np.zeros((ctx["T"], ctx["N"]), dtype=bool)
    got = _evaluate_split(ctx, drop)
    ref_all = json.loads(DISCOVERY_RESULTS_PATH.read_text(encoding="utf-8"))["cells"]
    worst = 0.0
    ok = True
    for cid in CELLS:
        g, r = got["cells"][cid], ref_all[cid]
        pairs = [
            ("n", g["n"], r["n"]),
            ("n_sessions", g["n_sessions"], r["n_sessions"]),
            ("net_mean", g["net_R_mean"], r["mean_net_r"]),
            ("net_lo", g["net_R_ci95"][0], r["ci_net_r"][0]),
            ("net_hi", g["net_R_ci95"][1], r["ci_net_r"][1]),
            ("lift_mean", g["lift_R_mean"], r["mean_lift_r"]),
            ("lift_lo", g["lift_R_ci95"][0], r["ci_lift_r"][0]),
            ("lift_hi", g["lift_R_ci95"][1], r["ci_lift_r"][1]),
            ("ctrl_net", g["ctrl_net_R_mean"], r["ctrl_net_r"]),
        ]
        for name, a, b in pairs:
            if a is None or b is None:
                ok = False
                print(f"  MISSING {cid} {name}: {a} vs {b}")
                continue
            d = abs(float(a) - float(b))
            worst = max(worst, d)
            if d > 1.5e-4:
                ok = False
                print(f"  MISMATCH {cid} {name}: replay {a} vs results_v2 {b}")
    print(f"discovery replay: worst abs diff {worst:.6f} over {len(CELLS)} cells; {'MATCH' if ok else 'NO MATCH'}")
    return ok


def validate_discovery() -> bool:
    print(f"replaying the study path on the discovery window {DISC_START}..{DISC_END} (already seen; no locked-year data)")
    ctx = _panel(DISC_START, DISC_END)
    return _check_against_discovery(ctx)


def run_confirm(prereg_path=CONFIRM_PREREG_PATH, results_path=CONFIRM_RESULTS_PATH, progress: bool = True,
                code_files: dict | None = None, expected_file_sha: str | None = EXPECTED_PREREG_FILE_SHA256,
                discovery_results_path=DISCOVERY_RESULTS_PATH) -> dict:
    if Path(results_path).exists():
        raise FileExistsError(f"{results_path} exists; the locked-year confirmation runs once and is never rerun")

    def log(msg):
        if progress:
            print(f"[{time.strftime('%H:%M:%S')}] {msg}", flush=True)

    rec = require_confirm_prereg(prereg_path, code_files, expected_file_sha, discovery_results_path)
    t_start = time.time()
    S._append_jsonl(S.RUNS_LOG, {"attribution_id": ATTRIBUTION_ID, "event": "confirm_run_start",
                                 "prereg": "confirm_prereg.json", "protocol_sha256": rec["protocol_sha256"],
                                 "script_sha256": _sha_file(STUDY_PATH), "runner_sha256": _sha_file(Path(__file__).resolve()),
                                 "window": [LOCK_START, LOCK_END],
                                 "timestamp": S._now()})
    ctx = _panel(LOCK_START, LOCK_END)
    log(f"locked panel {ctx['dates'][0]}..{ctx['dates'][-1]} ({ctx['T']} sessions); signal sessions "
        f"{ctx['valid_dates'][0]}..{ctx['valid_dates'][-1]}; median split {ctx['half_session']}")
    zeros = np.zeros((ctx["T"], ctx["N"]), dtype=bool)
    per_split = {}
    per_split["all_rows"] = _evaluate_split(ctx, zeros)
    log("all_rows done")
    per_split["excl_postswitch_fno"] = _evaluate_split(ctx, ctx["amask"])
    log("excl_postswitch_fno done")
    labels = {cid: _joint_label(per_split, cid) for cid in CELLS}
    labels[POOL_KEY] = _joint_label(per_split, POOL_KEY)
    out = dict(
        study="CATALYST_W5_DEP_LOCKED_YEAR_CONFIRMATION",
        attribution_id=ATTRIBUTION_ID,
        status="CONFIRMATION - one locked-year run; pre-declared rules; EXPLORATORY-to-CONFIRMED label only, not PROVEN",
        prereg_file_sha256=_sha_file(prereg_path),
        protocol_sha256=rec["protocol_sha256"],
        study_sha256=_sha_file(STUDY_PATH),
        runner_sha256=_sha_file(Path(__file__).resolve()),
        discovery_results_sha256=_sha_file(discovery_results_path),
        window=dict(locked_start=LOCK_START, locked_end=LOCK_END, panel_first=ctx["dates"][0], panel_last=ctx["dates"][-1],
                    signal_first=ctx["valid_dates"][0], signal_last=ctx["valid_dates"][-1],
                    median_split_session=ctx["half_session"]),
        reactions=ctx["reac_stats"],
        first_board_meeting_intimation=ctx["bm_first_intimation"],
        labels=labels,
        cells_declared=CELLS,
        pool_cells=ARM3_CELLS,
        splits=per_split,
        runtime_s=round(time.time() - t_start, 1),
    )
    results_path = Path(results_path)
    results_path.parent.mkdir(parents=True, exist_ok=True)
    text = json.dumps(S._clean(out), indent=1, sort_keys=True, ensure_ascii=False) + "\n"
    with open(results_path, "x", encoding="utf-8") as fh:
        fh.write(text)
    S._append_jsonl(S.RUNS_LOG, {"attribution_id": ATTRIBUTION_ID, "event": "confirm_run_end",
                                 "results_file": results_path.name, "results_sha256": _sha_file(results_path),
                                 "runtime_sec": round(time.time() - t_start, 1), "timestamp": S._now()})
    log(f"wrote {results_path}")
    return out


def main(argv=None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--confirm", action="store_true", help="run the one pre-declared locked-year confirmation")
    ap.add_argument("--validate-discovery", action="store_true", help="replay the study path on the discovery window (writes nothing)")
    a = ap.parse_args(argv)
    if a.validate_discovery:
        return 0 if validate_discovery() else 1
    if a.confirm:
        run_confirm()
        return 0
    ap.print_help()
    return 2


if __name__ == "__main__":
    raise SystemExit(main())
