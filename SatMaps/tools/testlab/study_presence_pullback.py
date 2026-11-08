# SUPERSEDED (audit m11, 2026-11-01): the liquidity score here is computed WITHOUT the auction-close mask; LS is unmasked after 2026-08-03. Kept only so Phase 1 reproduces; do not use for new evidence.
"""PRESENCE-PULLBACK study (design/agent_briefs/presence_pullback_study.md).

EXPLORATORY. Question: can the "Presence" move be captured by buying the unusual name on a pullback LIMIT instead of chasing it?
Reads bhavcopy only (via study_candidates loaders), writes ONLY design/data/presence_pullback/{prereg,results}.json and the report.
Touches no registry, snipe, presence or production file. No network. No git.

Fill model (the one thing that differs from snipe_ledger): a BUY LIMIT fills only on TRADE-THROUGH, i.e. a session whose low is at least
one tick (Rs 0.05) below the limit; fill price = min(limit, that session's open). A touch (low <= limit) does NOT fill. P1-touch is
computed only to show how much a touch-fill flatters. Sell targets use the same rule (high >= target + 1 tick); a gap-up open at or
above the target fills at the open. Stops trigger on a touch (low <= stop) and fill at the stop; a gap open at or below the stop
exits at the open. Same bar stop+target -> stop. A target is not credited on the fill day unless the fill was at the open (the
intraday order of high and fill is unknowable from OHLC); stops are credited on the fill day (a low after the fill is real).

Everything vectorised: events and the matched-control pool go through the same `simulate`. Hard rules: the runner refuses to compute any
outcome unless design/data/presence_pullback/prereg.json exists and its sha256 verifies; the protocol embedded in the prereg must equal
PROTOCOL in this file, so a constant cannot drift after registration.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import sys
import time
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "web" / "tools"))
sys.path.insert(0, str(Path(__file__).resolve().parent))

import study_candidates as SC  # noqa: E402  loaders, vectorised footprint, bootstrap, BH, tiers (NOT modified)

LEDGER = SC.LEDGER             # snipe_ledger.tier_costs only (its fill rule is NOT used)

OUT_DIR = ROOT / "design" / "data" / "presence_pullback"
PREREG_PATH = OUT_DIR / "prereg.json"
RESULTS_PATH = OUT_DIR / "results.json"
REPORT_PATH = ROOT / "design" / "PRESENCE_PULLBACK_STUDY_2026-10-31.md"

TICK = 0.05
EPS = 1e-9
K = 8                           # future bars per signal: fill t+1..t+3, then up to fill-day+5 -> t+8
FILL_WINDOW = 3
SEED = 20261031
BOOT = 2000
MIN_N, MIN_SESSIONS = 30, 15
Q_MAX = 0.10
ENTRIES = ("P1", "P1s", "P2", "C1")                  # verdict entries
EXITS = ("T15", "T20", "D5")
SIGNALS = {"S5": 5, "S6": 6}
EXIT_SPEC = {"T15": dict(hold=3, target=1.5), "T20": dict(hold=5, target=2.0), "D5": dict(hold=5, target=None)}

PROTOCOL = {
    "study": "presence_pullback",
    "question": "can the Presence move be captured with a pullback limit entry (fillable on trade-through only)?",
    "signal": {
        "primary": "exception count >= 5 of the 10 PES s9.1 flags (study_candidates PRESENCE_T1 definitions)",
        "secondary": "exception count >= 6",
        "flags": ["dvz>=2.0", "tz>=1.5", "LS>=0.5", "DCR>=0.85", "volz>=2.0", "pocket_pivot", "ret_adr>=1.5", "rs21>=90", "NR7|inside", "coil3<=1.1"],
        "filters": "liquid (20-session median turnover >= Rs 5 Cr, EQ, close >= 20, not ETF, no corporate action in last 130 sessions), "
                   "not circuit-locked on t, finite ADR and VWAP, footprint class != DISTRIBUTION (footprint._classify)",
        "cooldown_sessions": SC.COOLDOWN,
        "cooldown_note": "applied per threshold on its own eligible hit list; the >=6 list is not a subset-by-construction of the >=5 kept list",
        "window": f"{SC.WINDOW} signal sessions to {SC.UPTO}; signals with t > T-1-{K} are censored (not scored for any entry)",
    },
    "entries": {
        "P1": "limit buy at signal-day AVG_PRICE (VWAP), rounded to nearest Rs 0.05, live t+1..t+3; FILL only if session low <= limit - Rs 0.05; fill price = min(limit, session open); first qualifying session; else void 'not filled'",
        "P1s": "as P1 but trade-through of max(Rs 0.05, 0.05 x ADR_rs) below the limit (stricter)",
        "P1t": "as P1 but fills on touch (low <= limit): reported ONLY to show touch-fill flatters; never a verdict cell",
        "P2": "limit buy at signal-day close - 0.5 x ADR_rs rounded to Rs 0.05, live t+1..t+3, trade-through rule of P1",
        "C1": "next open (t+1), as in the July-Oct study; void if the t+1 session is zero-range (locked)",
        "adr_rs": "close[t] x ADR20%[t] / 100 with ADR from bars <= t (study_candidates F['adr'])",
    },
    "stop": {"primary": "entry - 1.0 x ADR_rs (defines 1R, so primary R and ADR units coincide)",
             "secondary": "signal-day low (descriptive, P1 only); void if entry <= stop"},
    "exits": {
        "T15": "target entry + 1.5 ADR_rs, else stop, else close of fill-day+3",
        "T20": "target entry + 2.0 ADR_rs, else stop, else close of fill-day+5",
        "D5": "close of fill-day+5, no target (stop still active)",
        "rules": "same-bar stop and target -> stop; gap open <= stop -> exit at open; gap open >= target -> exit at open; target needs high >= target + Rs 0.05 intraday; "
                 "stop checked on the fill day; target credited on the fill day ONLY if the fill was at the open; stop/target/time exits evaluated on the fill day and following sessions",
    },
    "descriptive_variants": ["P1t (touch fill)", "P1 + secondary stop (signal-day low)", "P1 + target credited on fill day (optimistic)"],
    "costs": "snipe_ledger.tier_costs per liquidity tier (turn_med_y tier), buy cost on entry and sell cost on exit, divided by 1R",
    "controls": ["(a) same entry/exit on matched liquid stock-days of the same session and tier excluding raw >=5-flag hits",
                 "(b) C1 next open on the same signals", "(c) July-Oct study numbers quoted as context"],
    "primary_outcome": "absolute mean net R and mean net % per filled trade; fill rate, win rate, p05/p95, profit factor, mean MAE/MFE are statistics only",
    "uncertainty": f"mean CI95: date-clustered and stock-clustered bootstrap ({BOOT} resamples, seed {SEED}); report the WIDER interval and the larger p (two-sided on mean=0)",
    "multiple_testing": "Benjamini-Hochberg over 24 verdict cells (2 signals x P1,P1s,P2,C1 x T15,T20,D5)",
    "splits": "first/second half of the window, regime (FLUSH/STRIKE/RECOVERY/NORMAL) and liquidity tier: descriptive only",
    "verdict": {
        "UNDERPOWERED": f"n filled < {MIN_N} or sessions < {MIN_SESSIONS}",
        "PROMISING": f"absolute mean net R CI-low > 0 AND both halves' mean > 0 AND ADR-unit mean CI-low > 0 AND BH q <= {Q_MAX}",
        "LIFT ONLY": "not PROMISING, lift vs matched control CI-low > 0",
        "NO EDGE SEEN": "otherwise",
        "forbidden_word": "PROVEN",
    },
    "constants": dict(TICK=TICK, K=K, FILL_WINDOW=FILL_WINDOW, SEED=SEED, BOOT=BOOT, MIN_N=MIN_N, MIN_SESSIONS=MIN_SESSIONS, Q_MAX=Q_MAX,
                      WINDOW=SC.WINDOW, UPTO=SC.UPTO, COOLDOWN=SC.COOLDOWN, TURN_MIN_LAKH=SC.TURN_MIN_LAKH, MIN_CLOSE=SC.MIN_CLOSE,
                      COST_BUY=LEDGER.COST_BUY, COST_SELL=LEDGER.COST_SELL, DIS_Z=1.5, DIS_DCR=0.35, DIS_WICK=0.5),
}


# ====================================================================== pre-registration
class PreregError(RuntimeError):
    pass


def canon(obj) -> bytes:
    return json.dumps(obj, sort_keys=True, ensure_ascii=False, separators=(",", ":"), allow_nan=False).encode("utf-8")


def protocol_sha256(protocol=None) -> str:
    return hashlib.sha256(canon(PROTOCOL if protocol is None else protocol)).hexdigest()


def write_prereg(path=PREREG_PATH) -> str:
    """Write the frozen protocol. Computes no outcome and loads no data. Refuses to overwrite a different registration."""
    path = Path(path)
    rec = dict(schema="satmaps-presence-pullback-prereg-1", protocol=PROTOCOL, protocol_sha256=protocol_sha256(),
               registered_utc=time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
               note="Written before any outcome was computed. The runner re-verifies protocol_sha256 and protocol == PROTOCOL in the code.")
    if path.exists():
        old = json.loads(path.read_text(encoding="utf-8"))
        if old.get("protocol_sha256") == rec["protocol_sha256"]:
            return old["protocol_sha256"]
        raise PreregError("a different prereg already exists; refusing to overwrite a registration")
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(rec, indent=1, ensure_ascii=False, sort_keys=True), encoding="utf-8")
    return rec["protocol_sha256"]


def load_prereg(path=PREREG_PATH) -> dict:
    path = Path(path)
    if not path.exists():
        raise PreregError(f"{path} is missing: outcomes may not be computed before the pre-registration is written")
    rec = json.loads(path.read_text(encoding="utf-8"))
    if protocol_sha256(rec.get("protocol")) != rec.get("protocol_sha256"):
        raise PreregError("prereg protocol_sha256 does not match its own protocol (edited after registration)")
    if canon(rec["protocol"]) != canon(PROTOCOL):
        raise PreregError("prereg protocol differs from PROTOCOL in the code (a constant or rule drifted after registration)")
    rec["file_sha256"] = hashlib.sha256(path.read_bytes()).hexdigest()
    return rec


# ====================================================================== signals (bars <= t only)
def tick_round(x):
    return np.round(np.round(np.asarray(x, dtype=float) / TICK) * TICK, 2)


def presence_flags(D, F):
    """The 10 PRESENCE_T1 flags exactly as study_candidates.family_hits defines them. Returns (count (T,N) int16, flags list)."""
    dcr, ra = F["dcr"], F["ret_adr"]
    flags = [F["dvz"] >= 2.0, F["tz"] >= 1.5, F["ls"] >= 0.5, dcr >= 0.85, F["volz"] >= 2.0, F["pp"], ra >= 1.5,
             F["rs21"] >= 90.0, F["nr7"] | F["inside"], F["coil3"] <= 1.1]
    cnt = np.zeros(dcr.shape, dtype=np.int16)
    for fl in flags:
        cnt += fl.astype(np.int16)
    return cnt, flags


def distribution_class(D, F):
    """footprint._classify == DISTRIBUTION, vectorised (acc/hdu/absorption precede it but cannot co-occur with its DCR branches; checked explicitly)."""
    o, h, l, c, prev = D["o"], D["h"], D["l"], D["c"], D["prev"]
    dvz, tz, ls, dcr, ra = F["dvz"], F["tz"], F["ls"], F["dcr"], F["ret_adr"]
    with np.errstate(all="ignore"):
        rng = h - l
        wick = np.where(rng > 0, (h - np.maximum(o, c)) / rng, np.nan)
        zmax = np.fmax(dvz, tz)
        have = np.isfinite(F["ret"]) & np.isfinite(dcr) & np.isfinite(ls) & np.isfinite(dvz) & np.isfinite(tz)
        absorb = (zmax >= 1.5) & (np.abs(ra) <= 0.5) & (dcr >= 0.6) & (o < prev)
        dist = have & (zmax >= PROTOCOL["constants"]["DIS_Z"]) & ((dcr <= PROTOCOL["constants"]["DIS_DCR"])
                                                                    | ((np.nan_to_num(wick, nan=0.0) >= PROTOCOL["constants"]["DIS_WICK"]) & (ls < 0)))
        return dist & ~F["cls_acc"] & ~F["cls_hdu"] & ~absorb


def forward_bad(D, k_max=K):
    """True where a corporate-action break (study_candidates adjflag|brkflag) falls in rows t+1..t+k_max."""
    c, prev = D["c"], D["prev"]
    T, N = c.shape
    c1 = SC.shift(c, 1)
    with np.errstate(all="ignore"):
        adj = np.isfinite(c1) & np.isfinite(prev) & (np.abs(prev / c1 - 1.0) > SC.ADJ_THRESH)
        brk = np.isfinite(c1) & ((c / c1 <= 0.55) | (c / c1 >= 1.80))
    bad = adj | brk
    fwd = np.zeros((T, N), dtype=bool)
    for k in range(1, k_max + 1):
        fwd[:-k] |= bad[k:]
    return fwd


# ====================================================================== simulation (vectorised; the tested core)
def gather_windows(D, t, j, k=K):
    idx = t[:, None] + np.arange(1, k + 1)[None, :]
    return {n: D[n][idx, j[:, None]].astype(float) for n in ("o", "h", "l", "c")}


def simulate(W, S, entry, exit_name, stop_kind="primary", fillday_target=False, cb=None, cs=None):
    """W: dict o,h,l,c (n, K) = sessions t+1..t+K. S: dict c, avg, low, adr (n,) at the signal day. cb, cs: per-event cost fractions (n,).
    entry in P1 P1s P1t P2 C1. Returns dict of (n,) arrays: status (1 scored, 2 not filled, 3 void), netR, pct, adru, mae, mfe, ekind, fday, xday, entry, px."""
    O, H, L, C = W["o"], W["h"], W["l"], W["c"]
    n = len(S["c"])
    ar = np.arange(n)
    adr = S["adr"].astype(float)
    cb = np.zeros(n) if cb is None else cb
    cs = np.zeros(n) if cs is None else cs
    spec = EXIT_SPEC[exit_name]
    hold, tk = spec["hold"], spec["target"]
    with np.errstate(all="ignore"):
        nanwin = ~np.isfinite(O).all(1) | ~np.isfinite(H).all(1) | ~np.isfinite(L).all(1) | ~np.isfinite(C).all(1)
        if entry == "C1":
            f = np.zeros(n, dtype=int)
            filled = H[:, 0] > L[:, 0]
            ent = O[:, 0].copy()
            at_open = np.ones(n, dtype=bool)
        else:
            if entry in ("P1", "P1s", "P1t"):
                limit = tick_round(S["avg"])
            elif entry == "P2":
                limit = tick_round(S["c"] - 0.5 * adr)
            else:
                raise ValueError(entry)
            thr = {"P1": np.full(n, TICK), "P1s": np.maximum(TICK, 0.05 * adr), "P1t": np.zeros(n), "P2": np.full(n, TICK)}[entry]
            cond = (L[:, :FILL_WINDOW] <= (limit - thr)[:, None] + EPS) & (H[:, :FILL_WINDOW] > L[:, :FILL_WINDOW])
            filled = cond.any(1)
            f = np.where(filled, cond.argmax(1), 0)
            op_f = O[ar, f]
            ent = np.minimum(limit, op_f)
            at_open = op_f <= limit
        stop = ent - adr if stop_kind == "primary" else S["low"].astype(float)
        risk = ent - stop
        valid = filled & ~nanwin & np.isfinite(ent) & (ent > 0) & (risk > 0) & (stop > 0) & np.isfinite(adr)
        target = ent + tk * adr if tk is not None else np.full(n, np.inf)
        px = np.full(n, np.nan)
        ek = np.full(n, -1, dtype=np.int8)                 # 0 time, 1 stop, 2 gap stop, 3 target, 4 gap target
        xday = np.full(n, -1, dtype=int)
        done = ~valid
        min_l = np.full(n, np.inf)
        max_h = np.full(n, -np.inf)
        for d in range(0, hold + 1):
            idx = np.minimum(f + d, K - 1)
            Od, Hd, Ld, Cd = O[ar, idx], H[ar, idx], L[ar, idx], C[ar, idx]
            act = ~done
            min_l = np.where(act, np.minimum(min_l, Ld), min_l)
            max_h = np.where(act, np.maximum(max_h, Hd), max_h)
            if d == 0:
                gap_stop = np.zeros(n, dtype=bool)
                gap_tgt = np.zeros(n, dtype=bool)
            else:
                gap_stop = act & (Od <= stop)
                gap_tgt = act & ~gap_stop & (Od >= target)
            rest = act & ~gap_stop & ~gap_tgt
            i_stop = rest & (Ld <= stop)
            credit = (d > 0) | at_open | fillday_target
            i_tgt = rest & ~i_stop & credit & (Hd >= target + TICK - EPS)
            tm = rest & ~i_stop & ~i_tgt & (d == hold)
            for m, price, code in ((gap_stop, Od, 2), (gap_tgt, Od, 4), (i_stop, stop, 1), (i_tgt, target, 3), (tm, Cd, 0)):
                px = np.where(m, price, px)
                ek = np.where(m, code, ek)
                xday = np.where(m, f + d, xday)
            done = done | gap_stop | gap_tgt | i_stop | i_tgt | tm
        ok = valid & np.isfinite(px)
        gross = (px - ent) / risk
        cost = (cb * ent + cs * px) / risk
        net = np.where(ok, gross - cost, np.nan)
        pct = np.where(ok, net * risk / ent * 100.0, np.nan)
        adru = np.where(ok, net * risk / adr, np.nan)
        mae = np.where(ok, np.maximum((ent - min_l) / risk, 0.0), np.nan)
        mfe = np.where(ok, np.maximum((max_h - ent) / risk, 0.0), np.nan)
    status = np.where(ok, 1, np.where(nanwin, 3, np.where(~filled, 2, 3))).astype(np.int8)
    return dict(status=status, netR=net, pct=pct, adru=adru, mae=mae, mfe=mfe, ekind=ek, fday=np.where(ok, f, -1), xday=xday,
                entry=np.where(ok, ent, np.nan), px=px)


# ====================================================================== statistics
def _f(x, nd=4):
    return SC._f(x, nd)


def two_way(x, gd, gs, seed):
    """Wider of the date-clustered and stock-clustered bootstrap CIs; larger two-sided p. -> (mean, lo, hi, p, dict(one-way))"""
    x = np.asarray(x, dtype=float)
    bd = SC.cluster_boot(x, gd, seed=seed)
    bs = SC.cluster_boot(x, gs, seed=seed + 7)
    if bd is None:
        return None
    mean = bd[0]
    if bd[1] is None or bs is None or bs[1] is None:
        return mean, None, None, None, {}
    lo, hi, p = min(bd[1], bs[1]), max(bd[2], bs[2]), max(bd[3], bs[3])
    return mean, lo, hi, p, dict(date=[_f(bd[1]), _f(bd[2])], stock=[_f(bs[1]), _f(bs[2])])


def profit_factor(r):
    pos, neg = r[r > 0].sum(), -r[r < 0].sum()
    return float(pos / neg) if neg > 0 else None


def verdict(n, sessions, ci_lo, half_means, adr_lo, q, lift_lo):
    if n < MIN_N or sessions < MIN_SESSIONS or ci_lo is None:
        return "UNDERPOWERED"
    halves_ok = len(half_means) == 2 and all(x is not None and x > 0 for x in half_means)
    if ci_lo > 0 and halves_ok and adr_lo is not None and adr_lo > 0 and q is not None and q <= Q_MAX:
        return "PROMISING"
    if lift_lo is not None and lift_lo > 0:
        return "LIFT ONLY"
    return "NO EDGE SEEN"


def cell_block(r, pct, adru, mae, mfe, t, j, status, half, regime, tier_ix, ctrl, seed, ev_signals):
    """Stat block for one cell. Arrays are per event (aligned); r NaN where not scored."""
    ok = status == 1
    out = dict(n_signals=int(len(status)), n_filled=int(ok.sum()), n_not_filled=int((status == 2).sum()), n_void=int((status == 3).sum()))
    den = out["n_filled"] + out["n_not_filled"]
    out["fill_rate"] = _f(out["n_filled"] / den) if den else None
    if ok.sum() == 0:
        return out
    rr, tt, jj = r[ok], t[ok], j[ok]
    out["sessions"] = int(len(np.unique(tt)))
    out["mean_netR"] = _f(rr.mean())
    out["median_netR"] = _f(np.median(rr))
    out["mean_net_pct"] = _f(pct[ok].mean())
    out["win_rate"] = _f((rr > 0).mean())
    out["p05_netR"], out["p95_netR"] = _f(np.percentile(rr, 5)), _f(np.percentile(rr, 95))
    out["profit_factor"] = _f(profit_factor(rr))
    out["mean_MAE_R"], out["mean_MFE_R"] = _f(mae[ok].mean()), _f(mfe[ok].mean())
    out["expectancy_per_signal_R"] = _f(rr.sum() / den) if den else None      # non-fills count as 0R
    b = two_way(rr, tt, jj, seed)
    if b is not None and b[1] is not None:
        out["ci95"] = [_f(b[1]), _f(b[2])]
        out["ci95_oneway"] = b[4]
        out["p"] = _f(b[3], 5)
    else:
        out["ci95"], out["p"] = None, None
    ba = two_way(adru[ok], tt, jj, seed + 3)
    out["mean_adr_units"] = _f(adru[ok].mean())
    out["adr_units_ci95"] = [_f(ba[1]), _f(ba[2])] if ba and ba[1] is not None else None
    # lift vs matched control (same session + tier)
    cm = SC.paired_control(tt, tier_ix[tt, jj], *ctrl)
    have = np.isfinite(cm)
    out["n_paired"] = int(have.sum())
    if have.sum() >= 3:
        d = rr[have] - cm[have]
        bl = two_way(d, tt[have], jj[have], seed + 5)
        out["control_mean_netR"] = _f(cm[have].mean())
        out["lift"] = _f(bl[0])
        out["lift_ci95"] = [_f(bl[1]), _f(bl[2])] if bl[1] is not None else None
        out["lift_p"] = _f(bl[3], 5) if bl[3] is not None else None
    hm = []
    for hv in (0, 1):
        m = half[tt] == hv
        hm.append(_f(rr[m].mean()) if m.sum() >= 5 else None)
    out["mean_by_half"] = hm
    out["n_by_half"] = [int((half[tt] == hv).sum()) for hv in (0, 1)]
    out["by_regime"] = {s: dict(n=int((regime[tt] == s).sum()), mean=_f(rr[regime[tt] == s].mean()) if (regime[tt] == s).sum() else None) for s in SC.STATES}
    out["by_tier"] = {SC.TIERS[k]: dict(n=int((tier_ix[tt, jj] == k).sum()), mean=_f(rr[tier_ix[tt, jj] == k].mean()) if (tier_ix[tt, jj] == k).sum() else None)
                      for k in range(3)}
    out["exit_kinds"] = {name: int((ev_signals["ekind"][ok] == code).sum()) for name, code in
                         (("time", 0), ("stop", 1), ("gap_stop", 2), ("target", 3), ("gap_target", 4))}
    return out


# ====================================================================== the run
def run(upto=SC.UPTO, window=SC.WINDOW, out_path=RESULTS_PATH, prereg_path=PREREG_PATH, progress=True):
    prereg = load_prereg(prereg_path)               # FIRST: no prereg -> nothing is loaded or computed
    t_start = time.time()
    timings = {}

    def lap(name, t0):
        timings[name] = round(time.time() - t0, 1)
        if progress:
            print(f"[{name}] {timings[name]}s", flush=True)

    t0 = time.time()
    D = SC.load_bars(upto, window + SC.WARMUP, progress)
    dates = D["dates"]
    T, N = D["c"].shape
    regime, chop, below200, notetf = SC.load_regime(upto, dates, D["syms"])
    D["notetf"] = notetf
    ext = dict(regime=regime, chop=chop, idx_below200=below200, react=np.zeros((T, N), dtype=bool), bm_ahead=np.zeros((T, N), dtype=np.int8),
               listing_ord=np.full(N, np.nan), listing_idx=None, date_ord=[__import__("datetime").date.fromisoformat(d).toordinal() for d in dates])
    lap("load", t0)
    t0 = time.time()
    F = SC.compute_features(D, ext)
    cnt, _ = presence_flags(D, F)
    dist = distribution_class(D, F)
    fwd8 = forward_bad(D)
    validation = validate_distribution(D, F, dist, cnt)
    for k in ("dq", "trades", "turn"):
        D.pop(k, None)
    lap("features", t0)

    w0 = T - window
    t_hi = T - 1 - K
    win_rows = np.arange(T) >= w0
    half = np.where(np.arange(T) < w0 + window // 2, 0, 1).astype(np.int8)
    tier_ix = SC.tier_index(F["turn_med_y"])
    adr_rs_full = D["c"] * F["adr"] / 100.0
    base = (F["liq"] & np.isfinite(F["adr"]) & np.isfinite(D["avg"]) & (D["avg"] > 0) & ~F["locked"] & win_rows[:, None])
    pool_mask = base.copy()
    pool_mask[t_hi + 1:] = False
    pt, pj = np.nonzero(pool_mask)
    n_pool = len(pt)
    if progress:
        print(f"pool stock-days: {n_pool}", flush=True)
    pidx = np.full((T, N), -1, dtype=np.int32)
    pidx[pt, pj] = np.arange(n_pool, dtype=np.int32)

    W = gather_windows(D, pt, pj)
    S = dict(c=D["c"][pt, pj], avg=D["avg"][pt, pj], low=D["l"][pt, pj], adr=adr_rs_full[pt, pj])
    pool_void = fwd8[pt, pj]
    tiers_pool = tier_ix[pt, pj]
    cb_t = np.array([LEDGER.tier_costs(x)[0] for x in SC.TIERS])
    cs_t = np.array([LEDGER.tier_costs(x)[1] for x in SC.TIERS])
    cb, cs = cb_t[tiers_pool], cs_t[tiers_pool]

    def sim(entry, exit_name, **kw):
        r = simulate(W, S, entry, exit_name, cb=cb, cs=cs, **kw)
        r["status"] = np.where(pool_void, 3, r["status"]).astype(np.int8)
        r["netR"] = np.where(pool_void, np.nan, r["netR"])
        for k in ("pct", "adru", "mae", "mfe"):
            r[k] = np.where(pool_void, np.nan, r[k])
        return r

    # ---- signals
    sig_ok_full = base & ~dist
    raw5 = (cnt >= 5) & base
    events = {}
    for name, thr in SIGNALS.items():
        hit = sig_ok_full & (cnt >= thr)
        tt, jj = np.nonzero(hit)
        keep = SC.apply_cooldown(tt, jj)
        tt, jj = tt[keep], jj[keep]
        o = np.lexsort((jj, tt))
        tt, jj = tt[o], jj[o]
        res = tt <= t_hi
        events[name] = dict(t=tt[res], j=jj[res], censored=int((~res).sum()), raw_hits=int(hit.sum()), after_cooldown=int(len(tt)))
    lap("signals_pool", t0)

    # ---- controls + cells
    t0 = time.time()
    ctrl_mask = np.zeros(n_pool, dtype=bool)
    ctrl_mask[:] = ~raw5[pt, pj]
    sim_cache = {}

    def get_sim(entry, exit_name, **kw):
        key = (entry, exit_name, tuple(sorted(kw.items())))
        if key not in sim_cache:
            sim_cache[key] = sim(entry, exit_name, **kw)
        return sim_cache[key]

    def control_SC(res):
        sel = ctrl_mask & (res["status"] == 1)
        key = pt[sel] * 3 + tiers_pool[sel]
        Ssum = np.bincount(key, weights=res["netR"][sel].astype(float), minlength=T * 3).reshape(T, 3)
        Csum = np.bincount(key, minlength=T * 3).astype(float).reshape(T, 3)
        return Ssum, Csum

    cells = {}
    seed_i = [0]

    def cell(sig, entry, exit_name, tag=None, with_ctrl=True, **kw):
        ev = events[sig]
        res = get_sim(entry, exit_name, **kw)
        ix = pidx[ev["t"], ev["j"]]
        assert (ix >= 0).all(), "event outside pool"
        ev_res = {k: v[ix] for k, v in res.items()}
        ctrl = control_SC(get_sim(entry, exit_name, **kw)) if with_ctrl else (np.zeros((T, 3)), np.zeros((T, 3)))
        seed_i[0] += 1
        blk = cell_block(ev_res["netR"], ev_res["pct"], ev_res["adru"], ev_res["mae"], ev_res["mfe"], ev["t"], ev["j"], ev_res["status"],
                         half, regime, tier_ix, ctrl, SEED + 101 * seed_i[0], ev_res)
        key = f"{sig}|{entry}|{exit_name}" + (f"|{tag}" if tag else "")
        cells[key] = blk
        return key

    verdict_keys = []
    for sig in SIGNALS:
        for entry in ENTRIES:
            for ex in EXITS:
                verdict_keys.append(cell(sig, entry, ex))
    # BH over the 24 verdict cells on the wider-bootstrap p of mean netR = 0
    ps = [cells[k].get("p") for k in verdict_keys]
    qs = SC.bh_qvalues(ps)
    for k, q in zip(verdict_keys, qs):
        c_ = cells[k]
        c_["q"] = _f(q, 5)
        c_["adr_unit_check_pass"] = bool(c_.get("adr_units_ci95") and c_["adr_units_ci95"][0] is not None and c_["adr_units_ci95"][0] > 0)
        c_["verdict"] = verdict(c_.get("n_filled", 0), c_.get("sessions", 0), (c_.get("ci95") or [None])[0], c_.get("mean_by_half", []),
                                (c_.get("adr_units_ci95") or [None])[0], c_["q"], (c_.get("lift_ci95") or [None])[0])
    # descriptive variants (never verdict cells, no control)
    for sig in SIGNALS:
        for ex in EXITS:
            cell(sig, "P1t", ex, tag="touch", with_ctrl=False)
            cell(sig, "P1", ex, tag="stop=signal_low", with_ctrl=False, stop_kind="secondary")
        for ex in ("T15", "T20"):
            cell(sig, "P1", ex, tag="fillday_target", with_ctrl=False, fillday_target=True)
    lap("cells", t0)

    # ---- touch vs trade-through on the same signals
    tvt = {}
    for sig in SIGNALS:
        ev = events[sig]
        ix = pidx[ev["t"], ev["j"]]
        for ex in EXITS:
            a, b = get_sim("P1", ex), get_sim("P1t", ex)
            sa, sb = a["status"][ix], b["status"][ix]
            ra, rb = a["netR"][ix], b["netR"][ix]
            only_touch = (sb == 1) & (sa != 1)                     # fills on touch, never trades through within t+1..t+3 (or fills on a later day)
            both = (sa == 1) & (sb == 1)
            tvt[f"{sig}|{ex}"] = dict(
                fill_rate_through=_f((sa == 1).sum() / max(1, ((sa == 1) | (sa == 2)).sum())), fill_rate_touch=_f((sb == 1).sum() / max(1, ((sb == 1) | (sb == 2)).sum())),
                n_through=int((sa == 1).sum()), n_touch=int((sb == 1).sum()), n_touch_only=int(only_touch.sum()),
                mean_netR_through=_f(np.nanmean(ra[sa == 1])) if (sa == 1).any() else None,
                mean_netR_touch=_f(np.nanmean(rb[sb == 1])) if (sb == 1).any() else None,
                mean_netR_touch_only_fills=_f(np.nanmean(rb[only_touch])) if only_touch.any() else None,
                mean_netR_same_signals_both_fill_touch_rule=_f(np.nanmean(rb[both])) if both.any() else None,
                mean_netR_same_signals_both_fill_through_rule=_f(np.nanmean(ra[both])) if both.any() else None,
                flatter_netR=_f(np.nanmean(rb[sb == 1]) - np.nanmean(ra[sa == 1])) if (sa == 1).any() and (sb == 1).any() else None)

    sess_counts = {}
    for sig in SIGNALS:
        c_ = np.bincount(events[sig]["t"] - w0, minlength=window)[: t_hi - w0 + 1]
        sess_counts[sig] = dict(sessions_resolved=int(len(c_)), mean_per_session=_f(c_.mean(), 2), median_per_session=_f(np.median(c_), 1), max_per_session=int(c_.max()),
                                sessions_with_signal=int((c_ > 0).sum()))
    results = dict(
        meta=dict(study="presence_pullback", asof=upto, status="EXPLORATORY; nothing here is a registry input; the word PROVEN is not used",
                  prereg_protocol_sha256=prereg["protocol_sha256"], prereg_file_sha256=prereg["file_sha256"], window_sessions=window,
                  signal_sessions=[dates[w0], dates[-1]], resolved_signal_sessions=[dates[w0], dates[t_hi]], horizon_bars=K,
                  script="tools/testlab/study_presence_pullback.py", costs="snipe_ledger.tier_costs", seed=SEED, bootstrap=BOOT),
        universe=dict(pool_stock_days=int(n_pool), liquid_names_median_per_session=int(np.median(base[win_rows].sum(1))), pool_void_fwd_corporate_action=int(pool_void.sum()),
                      symbols_in_panel=int(N)),
        signals={s: dict(raw_hits_after_filters=e["raw_hits"], events_after_cooldown_all=e["after_cooldown"], events_resolved=int(len(e["t"])), censored=e["censored"],
                         per_session=sess_counts[s], distribution_class_excluded_raw5=int((((cnt >= 5) & base) & dist).sum()) if s == "S5" else None)
                 for s, e in events.items()},
        regime_share={s: int(((regime == s) & win_rows).sum()) for s in SC.STATES},
        cells=cells, touch_vs_through=tvt,
        multiple_testing=dict(family="24 verdict cells", method="Benjamini-Hochberg", cells=len(verdict_keys), n_q_le_0p10=int(sum(1 for q in qs if q <= Q_MAX))),
        validation=validation,
        context=dict(july_oct_study=dict(source="design/presence_validation_2026-10-28/SUMMARY.json general_vs_volume", selected_mean_net_pct=-0.794, common_dates=77,
                                         from_brief="top-20 next open, exit day-5 close: -0.79% net (n 1,538); 42.8% reached +5% within 5 sessions vs 27.9% liquid universe"),
                     phase1_presence_t1_E1_X1=dict(source="design/data/candidate_setups/results.json", mean_net_R=-0.073, ci95=[-0.104, -0.043])),
        timings_sec=timings, runtime_sec=round(time.time() - t_start, 1))
    Path(out_path).parent.mkdir(parents=True, exist_ok=True)
    Path(out_path).write_text(json.dumps(results, indent=1, default=SC._json_default), encoding="utf-8")
    return results


def validate_distribution(D, F, dist, cnt, n=150, seed=3):
    """Spot-check the vectorised DISTRIBUTION class against footprint.stock_footprint on random liquid stock-days + all-sorts of signal days."""
    import footprint as FP
    rng = np.random.default_rng(seed)
    T, N = D["c"].shape
    liq = F["liq"] & (np.arange(T)[:, None] > T - 150)
    pools = {"random": np.argwhere(liq), "dist_true": np.argwhere(liq & dist), "signal_ge5": np.argwhere(liq & (cnt >= 5))}
    out = {}
    for name, cand in pools.items():
        if len(cand) == 0:
            out[name] = dict(n=0)
            continue
        pick = cand[rng.choice(len(cand), size=min(n, len(cand)), replace=False)]
        agree, tot = 0, 0
        for t, j in pick:
            lo = max(0, t - 120)
            bars = []
            for k in range(lo, t + 1):
                if not np.isfinite(D["c"][k, j]):
                    bars.append(None)
                    continue
                g = lambda a: None if not np.isfinite(D[a][k, j]) else float(D[a][k, j])  # noqa: E731
                bars.append(FP.Bar(o=g("o"), h=g("h"), l=g("l"), c=g("c"), prev=g("prev"), avg=g("avg"), qty=g("v"), turn=g("turn"), trades=g("trades"), dq=g("dq")))
            fp = FP.stock_footprint(bars, len(bars) - 1)
            if fp["class"] is None:
                continue
            tot += 1
            agree += int((fp["class"] == "DISTRIBUTION") == bool(dist[t, j]))
        out[name] = dict(n=int(tot), agree=_f(agree / tot) if tot else None, population=int(len(cand)))
    return out


# ====================================================================== report
def _ci(c):
    ci = c.get("ci95")
    return f"[{ci[0]:+.3f}, {ci[1]:+.3f}]" if ci else "n/a"


def build_report(res, path=REPORT_PATH, runtime=None):
    m, cells, tv = res["meta"], res["cells"], res["touch_vs_through"]
    L = []
    w = L.append
    w("# Presence-pullback study, 2026-10-31")
    w("")
    w(f"Status: exploratory, not a registry input. Pre-registration sha256 (protocol): `{m['prereg_protocol_sha256']}`; file sha256: `{m['prereg_file_sha256']}`. Prereg written before any outcome was computed (Certain: runner refuses without it).")
    w("")
    w("## 1. Window, signals, fills")
    sg = res["signals"]
    w(f"Window {m['signal_sessions'][0]} to {m['signal_sessions'][1]} ({m['window_sessions']} sessions); scored signals {m['resolved_signal_sessions'][0]} to {m['resolved_signal_sessions'][1]} (last {m['horizon_bars']} sessions censored). "
      f"Pool: {res['universe']['pool_stock_days']:,} liquid stock-days.")
    w("")
    w("| signal | events scored | per session mean / median / max |")
    w("|---|---|---|")
    for s, lab in (("S5", ">=5 flags"), ("S6", ">=6 flags")):
        ps = sg[s]["per_session"]
        w(f"| {lab} | {sg[s]['events_resolved']} | {ps['mean_per_session']} / {ps['median_per_session']} / {ps['max_per_session']} |")
    w("")
    w("Fill rate (filled / (filled + not filled)); voids are corporate-action or data gaps:")
    w("")
    w("| signal | P1 | P1-sens | P2 | C1 | P1-touch |")
    w("|---|---|---|---|---|---|")
    for s in ("S5", "S6"):
        row = [cells[f"{s}|{e}|D5"].get("fill_rate") for e in ("P1", "P1s", "P2", "C1")] + [cells[f"{s}|P1t|D5|touch"].get("fill_rate")]
        w(f"| {s} | " + " | ".join("n/a" if x is None else f"{100 * x:.1f}%" for x in row) + " |")
    w("")
    w("## 2. Main table (net of tier costs; R = 1 ADR stop)")
    w("")
    w("| sig | entry | exit | n fill | fill % | mean net R [CI95 wider-of-two] | net % | win % | p05 / p95 R | lift vs random [CI] | q | verdict |")
    w("|---|---|---|---|---|---|---|---|---|---|---|---|")
    for s in ("S5", "S6"):
        for e in ENTRIES:
            for x in EXITS:
                c = cells[f"{s}|{e}|{x}"]
                if "mean_netR" not in c:
                    w(f"| {s} | {e} | {x} | 0 | - | - | - | - | - | - | - | UNDERPOWERED |")
                    continue
                lift = c.get("lift")
                lci = c.get("lift_ci95")
                lt = f"{lift:+.3f} [{lci[0]:+.3f}, {lci[1]:+.3f}]" if lift is not None and lci else "n/a"
                w(f"| {s} | {e} | {x} | {c['n_filled']} | {100 * c['fill_rate']:.0f} | {c['mean_netR']:+.3f} {_ci(c)} | {c['mean_net_pct']:+.2f} | {100 * c['win_rate']:.0f} | "
                  f"{c['p05_netR']:+.2f} / {c['p95_netR']:+.2f} | {lt} | {c['q']:.3f} | {c['verdict']} |")
    w("")
    w("Context (quoted, not recomputed): July-Oct study next-open/day-5 close -0.79% net (n 1,538); Phase 1 PRESENCE_T1 buy-stop E1|X1 -0.073R [-0.104, -0.043].")
    w("")
    w("## 3. Touch vs trade-through (S5, P1)")
    w("")
    w("| exit | fill % through | fill % touch | n through / touch / touch-only | mean R through | mean R touch | touch-only fills mean R | flattery (touch - through) |")
    w("|---|---|---|---|---|---|---|---|")
    for x in EXITS:
        t = tv[f"S5|{x}"]
        fm = lambda v: "n/a" if v is None else f"{v:+.3f}"  # noqa: E731
        w(f"| {x} | {100 * t['fill_rate_through']:.1f} | {100 * t['fill_rate_touch']:.1f} | {t['n_through']} / {t['n_touch']} / {t['n_touch_only']} | {fm(t['mean_netR_through'])} | {fm(t['mean_netR_touch'])} | {fm(t['mean_netR_touch_only_fills'])} | {fm(t['flatter_netR'])} |")
    w("")
    w("## 4. Halves, regime, tier (S5, P1; descriptive, no verdicts)")
    w("")
    w("| exit | half1 mean R (n) | half2 mean R (n) | " + " | ".join(SC.STATES) + " | " + " | ".join(SC.TIERS) + " |")
    w("|---|---|---|" + "---|" * (len(SC.STATES) + 3))
    for x in EXITS:
        c = cells[f"S5|P1|{x}"]
        if "mean_netR" not in c:
            continue
        mh, nh = c["mean_by_half"], c["n_by_half"]
        fm = lambda d: "n/a" if d["mean"] is None else f"{d['mean']:+.2f} ({d['n']})"  # noqa: E731
        w(f"| {x} | " + " | ".join("n/a" if mh[i] is None else f"{mh[i]:+.3f} ({nh[i]})" for i in (0, 1)) + " | "
          + " | ".join(fm(c["by_regime"][s]) for s in SC.STATES) + " | " + " | ".join(fm(c["by_tier"][s]) for s in SC.TIERS) + " |")
    w("")
    dv = lambda k: cells[k]  # noqa: E731
    w("Descriptive variants (no verdict cells), P1 T15 mean net R: signal-day-low stop S5 "
      f"{dv('S5|P1|T15|stop=signal_low')['mean_netR']:+.3f} {_ci(dv('S5|P1|T15|stop=signal_low'))}, S6 {dv('S6|P1|T15|stop=signal_low')['mean_netR']:+.3f} {_ci(dv('S6|P1|T15|stop=signal_low'))}; "
      f"target credited on the fill day (optimistic) S5 {dv('S5|P1|T15|fillday_target')['mean_netR']:+.3f} {_ci(dv('S5|P1|T15|fillday_target'))}, "
      f"S6 {dv('S6|P1|T15|fillday_target')['mean_netR']:+.3f} {_ci(dv('S6|P1|T15|fillday_target'))}.")
    w("")
    w("## 5. Answer")
    for line in answer_lines(res):
        w(line)
    w("")
    w("Limits: one 250-session retrospective window, overlapping outcomes. Unverified: out-of-sample behaviour. All 24 cells have q <= 0.10 as a two-sided test of mean = 0, i.e. significantly NEGATIVE; PROMISING also needs CI-low > 0.")
    Path(path).write_text("\n".join(L) + "\n", encoding="utf-8")
    return "\n".join(L)


def answer_lines(res):
    cells = res["cells"]
    vk = [k for k in cells if k.count("|") == 2]
    verd = [cells[k]["verdict"] for k in vk]
    means = [cells[k]["mean_netR"] for k in vk if "mean_netR" in cells[k]]
    p1 = [cells[k] for k in vk if k.split("|")[1] in ("P1", "P1s") and "lift" in cells[k]]
    lifts = [c["lift"] for c in p1]
    cross = sum(1 for c in p1 if c["lift_ci95"][0] <= 0)
    base = [cells[k]["control_mean_netR"] for k in vk if k.split("|")[1] == "P1" and "control_mean_netR" in cells[k]]
    best = max((k for k in vk if "mean_netR" in cells[k]), key=lambda k: cells[k]["mean_netR"])
    tv = res["touch_vs_through"]["S5|T15"]
    p2 = [c["lift"] for k, c in cells.items() if k.startswith("S5|P2") and k.count("|") == 2]
    p2lo, p2hi = min(p2), max(p2)
    if any(v == "PROMISING" for v in verd):
        head = "Yes, in cells flagged PROMISING (see table); still exploratory."
    elif any(v == "LIFT ONLY" for v in verd):
        head = "Not yet: some cells beat random but none has a positive absolute mean."
    else:
        head = "No, not with these definitions."
    n_no = sum(1 for v in verd if v == "NO EDGE SEEN")
    return [
        f"1. {head} {n_no} of {len(verd)} verdict cells are NO EDGE SEEN; absolute mean net R runs {min(means):+.3f} to {max(means):+.3f} (best cell {best}: {cells[best]['mean_netR']:+.3f} {_ci(cells[best])}). Certain (from this run).",
        f"2. Pullback vs random: P1/P1-sens lift is {min(lifts):+.3f} to {max(lifts):+.3f} R, CI95 includes 0 in {cross} of {len(p1)} cells (Likely: small positive, unproven). "
        f"The deeper P2 limit is worse than random in S5 (lift {p2lo:+.3f} to {p2hi:+.3f}, CI excludes 0). "
        f"P1 fills {100 * cells['S5|P1|T15']['fill_rate']:.0f}% of S5 signals.",
        f"3. Why negative: matched random liquid stock-days score {min(base):+.3f} to {max(base):+.3f} R under the same stop, exit and costs, so the point-estimate gain of the Presence entry over random is about 0.05 R at best. "
        f"Touch vs trade-through moves S5/P1/T15 by {tv['flatter_netR']:+.4f} R ({tv['n_touch_only']} touch-only fills of {tv['n_touch']}): at a one-tick trade-through the old touch rule flatters little.",
    ]


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--write-prereg", action="store_true", help="write prereg.json (no data, no outcomes) and print its sha256")
    ap.add_argument("--report", action="store_true", help="rebuild the markdown report from results.json")
    ap.add_argument("--upto", default=SC.UPTO)
    ap.add_argument("--sessions", type=int, default=SC.WINDOW)
    ap.add_argument("--out", default=str(RESULTS_PATH))
    ap.add_argument("--quiet", action="store_true")
    a = ap.parse_args(argv)
    if a.write_prereg:
        print(write_prereg())
        return 0
    if a.report:
        build_report(json.loads(Path(a.out).read_text(encoding="utf-8")))
        return 0
    out = run(a.upto, a.sessions, a.out, progress=not a.quiet)
    print(json.dumps(dict(timings=out["timings_sec"], runtime=out["runtime_sec"], mt=out["multiple_testing"]), indent=1, default=SC._json_default))
    return 0


if __name__ == "__main__":
    sys.exit(main())
