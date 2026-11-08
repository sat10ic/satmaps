"""EGE W5a: honest re-test of WASHOUT (design/WASHOUT_W5A_STUDY_2026-11.md). Build-graph node EGE_W5A.

EXPLORATORY and UNPROVEN by construction. Reads bhavcopy + the regime/taxonomy snapshots, writes ONLY design/data/washout_w5a/*.
No registry / snipe / presence file touched. No network. study_candidates.py is imported, never modified.

What changes against Phase 1 (study_candidates.py WASHOUT_RSI2, E3 limit, X4):
  * fills that cannot flatter the setup: a buy limit at close - 0.75 ADR fills only when the next session TRADES THROUGH it (low <= limit - 1 tick), at the
    limit; an open below the limit fills at the open; lower-circuit sessions never fill. Touch-fill (Phase 1 rule) and a deeper trade-through
    (limit - 0.05 ADR) are run side by side.
  * stop and target in one bar -> stop; gap through the stop -> exit at the open; a target needs a trade-through too and is never taken on the fill bar.
  * 1R = planned risk (limit - stop), not the realised entry - stop, so a gap-down fill cannot inflate R by shrinking the denominator.
  * exits up to 10 sessions: X4 (first close > SMA5), X_EMA50 (take profit at the untapped overhead Daily EMA50 when the stock sits under a flat/falling
    EMA50), X10 (X4 capped by that EMA50 ceiling).
  * Model A filters are AXES (cells), never gates. Controls: K random same-date same-liquidity-tier non-washout stocks per event, given the event's own
    stop and target distances in ADR units, run through the same fill and exit rules.
  * absolute net R is the headline; CI = wider of date-clustered and stock-clustered bootstrap; BH-FDR across every cell; partial pooling for n < 100.

The runner refuses to run unless design/data/washout_w5a/prereg.json exists and its sha256 matches the protocol this file builds.
"""
from __future__ import annotations

import argparse
import bisect
import datetime as dt
import hashlib
import json
import sys
import time
import zlib
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "web" / "tools"))
sys.path.insert(0, str(Path(__file__).resolve().parent))

import snipe_ledger as LEDGER  # noqa: E402  tier_costs (the one cost model)
import study_candidates as SC  # noqa: E402  (NOT modified)

OUT_DIR = ROOT / "design" / "data" / "washout_w5a"
PREREG_PATH = OUT_DIR / "prereg.json"
RESULTS_PATH = OUT_DIR / "results.json"
NARRATIVE_PATH = OUT_DIR / "narrative.md"
REPORT_PATH = ROOT / "design" / "WASHOUT_W5A_STUDY_2026-11.md"
PHASE1_RESULTS = ROOT / "design" / "data" / "candidate_setups" / "results.json"
FNO_PATH = ROOT / "fno_symbols.json"

UPTO = "2026-10-27"
EXT_FROM = "2023-11-01"          # extended run starts here (signal sessions)
P1_FROM = "2025-10-21"           # first signal session Phase 1 used
LOCKED = ("2025-11-01", "2026-10-27")
WARMUP = SC.WARMUP               # 140 sessions before the first signal session
MAX_HOLD = 10
P1_HOLD = 5                      # replica of Phase 1 only
TICK = 0.05
TT_ADR = 0.05                    # deeper trade-through variant: low <= limit - max(tick, 0.05 ADR)
LIMIT_ADR = SC.E3_ADR            # 0.75
K_CTRL = 80
MIN_CTRL = 20                    # candidates needed in a (date, tier) group, else same date all tiers
MIN_PAIRED = 3
BOOT = SC.BOOT
SEED = 20261101
FDR = 0.10
MIN_N_VERDICT = 100
MIN_SESSIONS_VERDICT = 30
MIN_N_STATS = 30
AUCTION_SWITCH = "2026-08-03"
REGIME_SESSIONS = 1150
EXTRA_SIDE_COST = 0.001          # cost-stress sensitivity: +0.10 % per side
TIERS = SC.TIERS
FILLS = ("touch", "tt", "tt05")
EXITS = ("X4", "X_EMA50", "X10")
PRIMARY_FILL = "tt"
WINDOWS = ("ALL", "P1", "PRE")
KIND = {0: "none", 1: "stop", 2: "gap_stop", 3: "target", 4: "gap_target", 5: "close_gt_sma5", 6: "time"}
AXES = ("chop", "stretch", "rs", "regime", "liq", "themeft", "auction", "ceiling")
AXIS_LEVELS = {
    "chop": ("CHOP", "MIXED", "TRENDING"),
    "stretch": ("deep", "mid", "shallow"),
    "rs": ("<50", "50-80", ">=80", "NA"),
    "regime": ("FLUSH", "STRIKE", "RECOVERY", "NORMAL"),
    "liq": TIERS,
    "themeft": ("low", "mid", "high", "NA"),
    "auction": ("auction", "regular"),
    "ceiling": ("applicable", "not_applicable"),
}


# ====================================================================== pre-registration
def protocol() -> dict:
    """Everything that decides a number, built from this file's own constants so the hash cannot drift from the code."""
    return {
        "study": "WASHOUT_W5A", "node": "EGE_W5A", "status": "EXPLORATORY - nothing here is PROVEN or a registry input",
        "signal": "Phase 1 WASHOUT_RSI2 unchanged: (close > rising SMA50 or RS63 >= 70) and (RSI2 < 10 or 3 down closes) and |close/EMA21 - 1| <= 1 ADR; "
                  "liquid universe, signal day not circuit-locked; per-stock cooldown 5 sessions; code reused from study_candidates",
        "windows": {
            "PRE": f"signal sessions {EXT_FROM} .. day before {P1_FROM} (not in Phase 1; the only fresh evidence)",
            "P1": f"signal sessions {P1_FROM} .. last resolvable (Phase 1 window, inside the locked year {LOCKED[0]}..{LOCKED[1]}); no new look at the locked year: same "
                  "signals, same bars Phase 1 already used, only the fill/exit/cost rules and the declared axes differ",
            "ALL": "PRE + P1 (headline window for verdicts and the BH family)",
            "upto": UPTO, "warmup_sessions": WARMUP, "hold_max": MAX_HOLD,
            "censoring": "a signal needs MAX_HOLD full sessions after it; later signals are censored",
        },
        "fills": {
            "limit": f"close - {LIMIT_ADR} ADR20, floored to a {TICK} tick (a buy limit rounds DOWN: harder to fill)",
            "touch": "Phase 1 rule: fills when next low <= limit, at min(limit, open)",
            "tt": f"PRIMARY: fills when next open < limit (at the open) or next low <= limit - {TICK} (at the limit)",
            "tt05": f"fills when next open < limit (at the open) or next low <= limit - max({TICK}, {TT_ADR} ADR) (at the limit)",
            "lower_circuit": "no fill on a session that is zero-range or closes on the lower circuit band (5/10/20 %)",
            "stop": "generic Phase 1 stop min(5-session low x 0.998, close - 1.5 ADR), fixed at the signal; same bar stop+target -> stop; open <= stop after the fill bar "
                    "-> exit at that open; gap fill with open <= stop -> exit at the fill-day low (worst case, count reported)",
            "target": f"sell limit fills when high >= target + {TICK}; open >= target -> sell at the open; never on the fill bar; same bar target and close>SMA5 -> the lower price",
            "risk_unit": "1R = limit - stop (planned), identical for event and control",
            "void": "any non-finite bar in the 10-session window, or a corporate-action price break inside it (event and control alike)",
        },
        "exits": {
            "X4": "first close > SMA5 (fill bar included), else the close of session 10",
            "X_EMA50": "take profit at the untapped overhead Daily EMA50 when close < EMA50 and EMA50 flat/falling, else hold to the session-10 close; stop applies",
            "X10": "X4 capped by the EMA50 ceiling (whichever first)",
            "ema50_ceiling": f"applicable at the signal when close < EMA50, (EMA50[t] - EMA50[t-10]) / (10 ADR) < 0.05 (flat or falling, QES 6.6) and max(high, 10 sessions to t) < EMA50[t] "
                             "(untapped); target = EMA50[t], static (a falling EMA only makes the real target easier)",
        },
        "costs": "snipe_ledger.tier_costs per liquidity tier: 0.10 % buy + 0.15 % sell = the ~0.24-0.25 % delivery round trip, +0.10 %/side (10-50 Cr) or +0.25 %/side (<10 Cr) slippage; "
                 f"cost stress reported with +{EXTRA_SIDE_COST * 100:.2f} % per side",
        "axes_not_gates": {
            "chop": "market Kaufman ER15 chop state at the signal (regime.chop_state)",
            "stretch": "stretchEma10Adr = (close - EMA10) / ADR20 in rupees; terciles of the event distribution (cut points recorded, no outcome used)",
            "rs": "RS63 percentile among liquid names: <50, 50-80, >=80 (Model A bar), NA when unranked",
            "regime": "regime.py state at the signal",
            "liq": "20-session median turnover tier ge50cr / 10to50cr / lt10cr",
            "themeft": "industry theme_FT (share of the last <=5 known first-day breakouts that held 3 sessions later, study_payoff_model.theme_arrays), terciles + NA",
            "auction": "F&O name on/after " + AUCTION_SWITCH + " (closing-auction close, fno_symbols.json)",
            "ceiling": "EMA50 ceiling applicable at the signal or not",
        },
        "controls": f"K={K_CTRL} random draws per event from liquid non-washout stock-days of the same session and liquidity tier (same session all tiers when < {MIN_CTRL} candidates); "
                    "each gets limit = own close - 0.75 ADR, stop = limit - (event limit-stop distance in ADR), target = limit + (event target distance in ADR) when the event has one, "
                    "same fill and exit rules; event lift = event net R - mean of the control draws that filled (>= 3 needed)",
        "stats": {
            "ci": f"absolute net R: bootstrap {BOOT} resamples clustered by signal date AND by stock; the wider interval and the larger p are used",
            "halves": "window split at the middle session; both halves must be positive",
            "adr_units": "net P&L per share / ADR20 in rupees, event and control",
            "bh": f"BH-FDR q <= {FDR} across all (fill, exit, axis level) cells of the window, separately for absolute p and lift p (underpowered cells enter with p=1)",
            "partial_pooling": "cells with n < 100: normal-normal shrinkage toward the window's ALL cell of the same (fill, exit); tau^2 = max(0, var(cell - parent) - mean(se^2)) over the axis' levels",
            "min_n_for_stats": MIN_N_STATS, "min_n_for_verdict": MIN_N_VERDICT, "min_sessions_for_verdict": MIN_SESSIONS_VERDICT, "seed": SEED,
        },
        "verdict": {
            "PROFITABLE AFTER COSTS": f"n >= {MIN_N_VERDICT}, sessions >= {MIN_SESSIONS_VERDICT}, absolute net R CI (wider) lower bound > 0, q_abs <= {FDR}, mean > 0 in both halves",
            "LIFT ONLY": f"not the above, n >= {MIN_N_VERDICT}, lift CI (wider) lower bound > 0, q_lift <= {FDR}, lift > 0 in both halves, ADR-unit lift CI lower bound > 0",
            "NO EDGE SEEN": "everything else (cells below the n floor are NO EDGE SEEN with an underpowered flag)",
            "never_used": "PROVEN, SUPPORTED",
        },
        "cells": {"fills": list(FILLS), "exits": list(EXITS), "axes": {k: list(v) for k, v in AXIS_LEVELS.items()}, "primary_fill": PRIMARY_FILL},
        "replica": f"touch fill + 0.01-rounded limit + ledger exits (X4, {P1_HOLD} sessions, stop at the stop price, actual-risk R) on Phase 1's 250-session window, "
                   "compared with candidate_setups/results.json WASHOUT_RSI2 E3|X4 (n 1085, mean +0.018) as a data-pipeline check",
        "best_cells_rule": "the 'best 3 cells' are the primary-fill cells with n >= 100 and the highest absolute mean net R in ALL; reported with their BH q because picking a winner from many cells is a selection",
    }


def protocol_sha(proto: dict | None = None) -> str:
    blob = json.dumps(proto if proto is not None else protocol(), sort_keys=True, separators=(",", ":"), ensure_ascii=False)
    return hashlib.sha256(blob.encode("utf-8")).hexdigest()


def write_prereg(path: Path = PREREG_PATH) -> dict:
    """Written once, before any outcome exists. Refuses to overwrite an existing file (the hash would no longer be a promise)."""
    path = Path(path)
    if path.exists():
        raise FileExistsError(f"{path} already exists; a pre-registration is never rewritten")
    proto = protocol()
    rec = dict(protocol_sha256=protocol_sha(proto),
               written_at=dt.datetime.now().astimezone().isoformat(timespec="seconds"),
               script_sha256_at_write=hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),
               note="Written before any WASHOUT_W5A outcome was computed; run() recomputes the protocol hash and refuses on mismatch.",
               protocol=proto)
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(rec, indent=1, sort_keys=True, ensure_ascii=False) + "\n", encoding="utf-8")
    return rec


def require_prereg(path: Path = PREREG_PATH) -> dict:
    path = Path(path)
    if not path.exists():
        raise RuntimeError(f"no pre-registration at {path}; run --write-prereg first (the runner never computes an outcome without one)")
    rec = json.loads(path.read_text(encoding="utf-8"))
    if rec.get("protocol_sha256") != protocol_sha(rec.get("protocol", {})):
        raise RuntimeError("prereg.json was edited after it was written (hash of its protocol block differs from protocol_sha256)")
    if rec["protocol_sha256"] != protocol_sha():
        raise RuntimeError("the protocol built by this script no longer matches prereg.json; a registered rule changed after registration")
    return rec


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


# ====================================================================== vectorised fill + exit engine
def floor_tick(x, tick=TICK):
    return np.round(np.floor(np.asarray(x, dtype=float) / tick + 1e-9) * tick, 2)


def gather(arr, t, j, K):
    """Bars t+1 .. t+K of column j for every (t, j): (M, K)."""
    idx = np.asarray(t)[:, None] + 1 + np.arange(K)[None, :]
    return arr[idx, np.asarray(j)[:, None]]


def tier_cost_arrays():
    cb = np.array([LEDGER.tier_costs(t)[0] for t in TIERS], dtype=float)
    cs = np.array([LEDGER.tier_costs(t)[1] for t in TIERS], dtype=float)
    return cb, cs


def simulate(L, stop, tgt, adr_rs, tier, O, H, Lo, C, S5, lc1, fill="tt", exit_rule="X4", conservative=True, max_hold=MAX_HOLD,
             risk_basis="planned", extra_side=0.0):
    """One (fill, exit) outcome for M buy limits. Arrays (M,) except bars (M, >= max_hold): O H Lo C bars after the signal (index 0 = fill session), S5 SMA5 on those sessions.
    tgt NaN = no overhead EMA50 target. lc1 (M,) bool: fill session is a lower-circuit session. tier (M,) int index into TIERS.
    conservative=False reproduces snipe_ledger.resolve_trade limit/connors with fill='tt' (the ledger's E3 trade-through rule; stop filled at the stop price, or at the open when it gaps through (B2); R unit = planned risk L - stop (m3); no target).
    Returns dict of (M,) arrays: filled, netR, adrU, grossR, entry, exitp, risk, day, kind, gap_fill."""
    K = int(max_hold)
    L, stop, tgt, adr_rs = (np.asarray(a, dtype=float) for a in (L, stop, tgt, adr_rs))
    O, H, Lo, C, S5 = (np.asarray(a, dtype=float)[:, :K] for a in (O, H, Lo, C, S5))
    tier = np.asarray(tier)
    M = L.shape[0]
    tol = 1e-6
    o1, l1 = O[:, 0], Lo[:, 0]
    fin = (np.isfinite(L) & np.isfinite(stop) & (L > stop) & np.isfinite(adr_rs) & (adr_rs > 0)
           & np.isfinite(O).all(1) & np.isfinite(H).all(1) & np.isfinite(Lo).all(1) & np.isfinite(C).all(1))
    gap = o1 < L - tol
    if fill == "touch":
        ok = l1 <= L + tol
    elif fill == "tt":
        ok = gap | (l1 <= L - TICK + tol)
    elif fill == "tt05":
        ok = gap | (l1 <= L - np.maximum(TICK, TT_ADR * adr_rs) + tol)
    else:
        raise ValueError(f"unknown fill {fill}")
    entry = np.where(gap, o1, L)
    # ledger parity (E3 / E2, RB_LANES 2.5, m3): a fill-day open at or through the stop is filled at the open and stopped there.
    # Ledger mode always uses planned risk L - stop as the R unit (m3); risk_basis only applies to the conservative arm.
    gap_through = gap & (o1 <= stop + tol)
    if conservative:
        risk = np.where(gap_through, L - stop, (L - stop) if risk_basis == "planned" else (entry - stop))
    else:
        risk = L - stop
    filled = fin & ok & ~np.asarray(lc1, dtype=bool) & (risk > 0)
    cb_a, cs_a = tier_cost_arrays()
    cb, cs = cb_a[tier], cs_a[tier]
    xp = np.full(M, np.nan)
    xd = np.zeros(M, dtype=np.int16)
    xk = np.zeros(M, dtype=np.int8)
    alive = filled.copy()
    use_c = exit_rule in ("X4", "X10")
    use_t = conservative and exit_rule in ("X_EMA50", "X10")

    def rec(m, px, k, kind):
        m = m & alive
        xp[m] = np.broadcast_to(px, (M,))[m]
        xd[m] = k + 1
        xk[m] = np.broadcast_to(kind, (M,))[m]
        return m

    for k in range(K):
        o, h, l, c, s5 = O[:, k], H[:, k], Lo[:, k], C[:, k], S5[:, k]
        if conservative:
            hit = alive & (l <= stop + tol)
            if k == 0:
                gs = hit & gap & (o <= stop + tol)
                px = np.where(gs, l, stop)
            else:
                gs = hit & (o <= stop + tol)
                px = np.where(gs, o, stop)
            kind = np.where(gs, 2, 1)
        else:
            # B2 / snipe_ledger._stop_fill: a stop hit on any day fills at min(stop, open), so a gap through the stop fills at that day's open
            hit = alive & (np.minimum(l, c) <= stop + tol)
            gs = hit & (o <= stop + tol)
            px = np.where(gs, o, stop)
            kind = np.where(gs, 2, 1)
        m = rec(hit, px, k, kind)
        alive = alive & ~m
        gt = it = np.zeros(M, dtype=bool)
        if use_t and k >= 1:
            has = alive & np.isfinite(tgt)
            gt = has & (o >= tgt - tol)
            it = has & ~gt & (h >= tgt + TICK - tol)
        cx = (alive & (c > s5)) if use_c else np.zeros(M, dtype=bool)
        hx = gt | it | cx
        if hx.any():
            price = np.where(gt, o, np.where(it, np.where(cx, np.minimum(tgt, c), tgt), c))
            kind = np.where(gt, 4, np.where(it, 3, 5))
            m = rec(hx, price, k, kind)
            alive = alive & ~m
        if k == K - 1:
            rec(alive, c, k, 6)
            alive = np.zeros(M, dtype=bool)
    good = filled & np.isfinite(xp)
    with np.errstate(all="ignore"):
        gross = (xp - entry) / risk
        cost = (cb * entry + cs * xp) / risk
        net = gross - cost - extra_side * (entry + xp) / risk
        adru = ((xp - entry) - (cb * entry + cs * xp) - extra_side * (entry + xp)) / adr_rs
    nan = np.full(M, np.nan)
    return dict(filled=good, netR=np.where(good, net, nan), grossR=np.where(good, gross, nan), adrU=np.where(good, adru, nan),
                entry=np.where(good, entry, nan), exitp=np.where(good, xp, nan), risk=np.where(good, risk, nan),
                day=np.where(good, xd, 0), kind=np.where(good, xk, 0), gap_fill=good & gap)


# ====================================================================== panel + features
def load_panel(upto=UPTO, first_signal=EXT_FROM, warmup=WARMUP, progress=True):
    """Lean streaming loader (the one session dict at a time): EQ preferred over BE/BZ per symbol/day, same row filter as study_candidates.load_bars."""
    import bhav_store as BS
    ss = BS.sessions(upto=upto)
    alld = [d for d, _ in ss]
    i0 = bisect.bisect_left(alld, first_signal)
    ss = ss[max(0, i0 - warmup):]
    dates = [d for d, _ in ss]
    sx, per = {}, []
    t0 = time.time()
    for i, (d, p) in enumerate(ss):
        best = {}
        for r in BS.rows(p):
            k = SC.SER_RANK.get(r["ser"])
            if k is None or r["c"] is None or r["h"] is None or r["l"] is None:
                continue
            b = best.get(r["sym"])
            if b is None or k < SC.SER_RANK[b["ser"]]:
                best[r["sym"]] = r
        n = len(best)
        J = np.empty(n, dtype=np.int32)
        V = np.full((n, 4), np.nan)
        W = np.full((n, 2), np.nan, dtype=np.float32)
        S = np.empty(n, dtype=np.int8)
        for m, (s, r) in enumerate(best.items()):
            J[m] = sx.setdefault(s, len(sx))
            for q, key in enumerate(("o", "h", "l", "c")):
                if r.get(key) is not None:
                    V[m, q] = r[key]
            if r.get("prev") is not None:
                W[m, 0] = r["prev"]
            if r.get("turn") is not None:
                W[m, 1] = r["turn"]
            S[m] = 1 if r["ser"] == "EQ" else 2
        per.append((J, V, W, S))
        if progress and (i + 1) % 100 == 0:
            print(f"  bhav {i + 1}/{len(ss)}  {time.time() - t0:.0f}s", flush=True)
    eqever = np.zeros(len(sx), dtype=bool)
    for J, V, W, S in per:
        eqever[J[S == 1]] = True
    newix = np.cumsum(eqever) - 1
    syms_all = np.array(sorted(sx, key=sx.get), dtype=object)
    syms = syms_all[eqever]
    T, N = len(dates), int(eqever.sum())
    D = dict(o=np.full((T, N), np.nan), h=np.full((T, N), np.nan), l=np.full((T, N), np.nan), c=np.full((T, N), np.nan),
             prev=np.full((T, N), np.nan, dtype=np.float32), turn=np.full((T, N), np.nan, dtype=np.float32), ser=np.zeros((T, N), dtype=np.int8))
    for t, (J, V, W, S) in enumerate(per):
        keep = eqever[J]
        jn = newix[J[keep]]
        for q, key in enumerate(("o", "h", "l", "c")):
            D[key][t, jn] = V[keep, q]
        D["prev"][t, jn] = W[keep, 0]
        D["turn"][t, jn] = W[keep, 1]
        D["ser"][t, jn] = S[keep]
    D.update(dates=dates, syms=syms)
    return D


def _round2(x):
    return np.round(x, 2)


def block_features(c, h, l, prev, ser, turn, notetf):
    """Phase 1 feature definitions (study_candidates.compute_features) for the WASHOUT signal plus the new axes, on one block of stocks. All inputs (T, nb) float64
    except ser int8 / notetf (nb,) bool. Every value at row t uses rows <= t only (except the fwd* void flags, which look ahead on purpose)."""
    T, nb = c.shape
    out = {}
    with np.errstate(all="ignore"):
        c1, c2, c3 = SC.shift(c, 1), SC.shift(c, 2), SC.shift(c, 3)
        ratio = c / prev
        ret = np.where((prev > 0) & (ratio > 0.55) & (ratio < 1.80), (ratio - 1.0) * 100.0, np.nan)
        adjflag = np.isfinite(c1) & np.isfinite(prev) & (np.abs(prev / c1 - 1.0) > SC.ADJ_THRESH)
        brkflag = np.isfinite(c1) & ((c / c1 <= 0.55) | (c / c1 >= 1.80))
        bad = (adjflag | brkflag).astype(float)
        adj_recent = SC.rmax(bad, SC.ADJ_GUARD + 1, 1) > 0
        fwd10 = np.zeros((T, nb), dtype=bool)
        fwd5 = np.zeros((T, nb), dtype=bool)
        for k in range(1, MAX_HOLD + 1):
            if k < T:
                fwd10[:-k] |= bad[k:] > 0
                if k <= P1_HOLD:
                    fwd5[:-k] |= bad[k:] > 0
        rng_ = h - l
        adr = SC.shift(SC.rmean(rng_, 20, 5), 1) / c * 100.0
        adr[~(c > 0)] = np.nan
        sma5 = SC.rmean(c, 5, 5)
        sma50 = SC.rmean(c, 50, 45)
        ema21 = SC.ema_cols(c, 21)
        rsi2 = SC.rsi2_cols(c)
        eq = ser == 1
        bad20 = SC.rmax((ser == 2).astype(float), 20, 1) > 0
        turn_med = SC.rmed(turn.astype(float), 20, 20)
        turn_med_y = SC.rmed(turn.astype(float), 20, 8)
        base_ok = eq & ~bad20 & (c >= SC.MIN_CLOSE) & notetf[None, :] & ~adj_recent
        liq = base_ok & (turn_med >= SC.TURN_MIN_LAKH)
        lock0 = np.isfinite(h) & (h == l)
        near = (np.abs(np.abs(ret) - 5) <= 0.15) | (np.abs(np.abs(ret) - 10) <= 0.15) | (np.abs(np.abs(ret) - 20) <= 0.15)
        locked = lock0 | (near & (((ret > 0) & (c == h)) | ((ret < 0) & (c == l))))
        lc = lock0 | (near & (ret < 0) & (c == l))
        up50 = (c > sma50) & (sma50 > SC.shift(sma50, 5))
        wash = (rsi2 < 10) | ((c < c1) & (c1 < c2) & (c2 < c3))
        near21 = np.abs(c / ema21 - 1.0) * 100.0 <= adr
        L5 = SC.rmin(l, 5, 5)
        stop = _round2(np.minimum(L5 * SC.STOP_L5, c * (1.0 - SC.STOP_ADR * adr / 100.0)))
        out.update(adr=adr, stop=stop, liq=liq, locked=locked, lock0=lock0, lc=lc, up50=up50, wash=wash, near21=near21,
                   fwd10=fwd10, fwd5=fwd5, adj_recent=adj_recent)
        out.update(
            sma5=sma5.astype(np.float32), rsi2=rsi2.astype(np.float32), ema10=SC.ema_cols(c, 10).astype(np.float32),
            ema20=SC.ema_cols(c, 20).astype(np.float32), ema50=SC.ema_cols(c, 50).astype(np.float32),
            ret21=(c / SC.shift(c, 21) - 1.0).astype(np.float32), ret63=(c / SC.shift(c, 63) - 1.0).astype(np.float32),
            turn_med_y=turn_med_y.astype(np.float32), h20prev=SC.shift(SC.rmax(h, 20, 20), 1).astype(np.float32))
    return out


def build_features(D, notetf, block=400, progress=False):
    T, N = D["c"].shape
    F = {}
    for b0 in range(0, N, block):
        sl = slice(b0, min(N, b0 + block))
        o = block_features(D["c"][:, sl], D["h"][:, sl], D["l"][:, sl], D["prev"][:, sl].astype(float), D["ser"][:, sl], D["turn"][:, sl], np.asarray(notetf)[sl])
        if not F:
            for k, v in o.items():
                F[k] = np.full((T, N), np.nan if v.dtype.kind == "f" else 0, dtype=v.dtype)
        for k, v in o.items():
            F[k][:, sl] = v
        if progress:
            print(f"  features {sl.stop}/{N}", flush=True)
    liq = F["liq"]
    for nm, src in (("rs63", "ret63"), ("rs21", "ret21")):
        F[nm] = SC.pct_rank_rows(F[src].astype(float), liq).astype(np.float32)
    F["tier"] = SC.tier_index(F["turn_med_y"].astype(float))
    trend = F["up50"] | (F["rs63"] >= 70)
    F["mask"] = trend & F["wash"] & F["near21"]
    return F


def add_theme_ft(F, D, lab):
    """Industry theme_FT from study_payoff_model.theme_arrays (imported, not edited). lab (N,) object, None = unmapped."""
    import study_payoff_model as SPM
    ta = SPM.theme_arrays(np.asarray(lab, dtype=object), F["liq"], D["c"], F["rs21"], F["ema20"], F["h20prev"])
    F["theme_ft"] = ta["ft"].astype(np.float32)
    return F


def load_regime_ext(upto, dates, syms, sessions=REGIME_SESSIONS):
    """study_payoff_model.load_regime_full with a longer frame (the extended window needs regime history before 2023-11)."""
    import regime as RGM
    frames = RGM.load_frames(upto=upto, sessions=sessions, refresh=False)
    p = RGM.panel(frames, upto=upto, etf=RGM.etf_symbols(), max_rows=None)
    rows = {r["date"]: r["state"] for r in RGM.series_from_panel(p)}
    core = RGM._core(p)
    idx = np.where(np.isnan(core["idx"]), 0.0, core["idx"])
    lvl = np.cumprod(1.0 + idx)
    n = len(p.dates)
    chop = {}
    for t in range(n):
        chop[p.dates[t]] = RGM.chop_state(RGM.market_er15(core["idx"], lvl, t)) or "MIXED"
    reg = np.array([rows.get(d, "UNKNOWN") for d in dates], dtype=object)
    chp = np.array([chop.get(d, "MIXED") for d in dates], dtype=object)
    nt = {str(s): bool(x) for s, x in zip(p.syms, p.notetf)}
    notetf = np.array([nt.get(str(s), False) for s in syms], dtype=bool)
    return reg, chp, notetf


# ====================================================================== events
def liq_ok_mask(F):
    """Phase 1 eligibility: finite ADR and stop, stop > 0, signal day not circuit-locked, liquid."""
    return np.isfinite(F["adr"]) & np.isfinite(F["stop"]) & (F["stop"] > 0) & ~F["locked"] & F["liq"]


def signal_events(F, row_lo, cooldown_rows_from=None):
    """(t, j) of WASHOUT signals from row_lo, per-stock cooldown applied among them, chronological."""
    T = F["adr"].shape[0]
    rows = np.arange(T) >= row_lo
    tt, jj = np.nonzero(F["mask"] & liq_ok_mask(F) & rows[:, None])
    k = SC.apply_cooldown(tt, jj)
    tt, jj = tt[k], jj[k]
    o = np.lexsort((jj, tt))
    return tt[o].astype(np.int64), jj[o].astype(np.int64)


def event_geometry(D, F, tt, jj, limit_round="tick"):
    """Per-event limit, stop, ADR in rupees (all from bars <= t)."""
    c = D["c"][tt, jj]
    adr = F["adr"][tt, jj]
    raw = c * (1.0 - LIMIT_ADR * adr / 100.0)
    L = floor_tick(raw) if limit_round == "tick" else np.round(raw, 2)
    stop = F["stop"][tt, jj]
    adr_rs = c * adr / 100.0
    return dict(c=c, adr=adr, L=L, stop=stop, adr_rs=adr_rs)


def ema50_ceiling(D, F, tt, jj):
    """(target price or NaN) per event: untapped overhead Daily EMA50 below a flat/falling EMA50 (QES 6.6(3))."""
    e = F["ema50"].astype(float)
    c = D["c"][tt, jj]
    t10 = np.maximum(tt - 10, 0)
    adr_rs = c * F["adr"][tt, jj] / 100.0
    e_t = e[tt, jj]
    slope = (e_t - e[t10, jj]) / (10.0 * adr_rs)
    hmax = np.full(len(tt), np.nan)
    for q in range(len(tt)):
        t = int(tt[q])
        hmax[q] = np.nanmax(D["h"][max(0, t - 9):t + 1, jj[q]]) if t >= 9 else np.nan
    ok = (c < e_t) & (slope < 0.05) & (hmax < e_t) & (tt >= 60)
    return np.where(ok, e_t, np.nan), slope


def gather_bars(D, F, tt, jj, K, lc_key="lc"):
    """The K sessions after each signal (bars, SMA5, fill-session lower-circuit flag, tier) gathered once and reused by every (fill, exit)."""
    O, H, Lo, C = (gather(D[k], tt, jj, K) for k in ("o", "h", "l", "c"))
    S5 = gather(F["sma5"], tt, jj, K).astype(float)
    lc1 = F[lc_key][np.minimum(tt + 1, F[lc_key].shape[0] - 1), jj]
    return dict(O=O, H=H, Lo=Lo, C=C, S5=S5, lc1=lc1, tier=F["tier"][tt, jj])


def run_sim_set(D, F, tt, jj, L, stop, tgt, adr_rs, fill, exit_rule, hold=MAX_HOLD, conservative=True, lc_key="lc", extra_side=0.0, risk_basis="planned",
                bars=None):
    b = bars if bars is not None else gather_bars(D, F, tt, jj, hold, lc_key)
    return simulate(L, stop, tgt, adr_rs, b["tier"], b["O"], b["H"], b["Lo"], b["C"], b["S5"], b["lc1"], fill=fill, exit_rule=exit_rule,
                    conservative=conservative, max_hold=hold, risk_basis=risk_basis, extra_side=extra_side)


# ====================================================================== controls
def sample_controls(ev_t, ev_tier, pool_t, pool_tier, pool_j, K, rng, min_c=MIN_CTRL):
    """(M_events, K) control stock indices and a validity mask: same session and tier, else same session all tiers, else invalid."""
    key = pool_t.astype(np.int64) * 3 + pool_tier.astype(np.int64)
    o = np.argsort(key, kind="stable")
    kp, pj = key[o], pool_j[o]
    ek = ev_t.astype(np.int64) * 3 + ev_tier.astype(np.int64)
    lo, hi = np.searchsorted(kp, ek, side="left"), np.searchsorted(kp, ek, side="right")
    fb = (hi - lo) < min_c
    dlo, dhi = np.searchsorted(kp, ev_t.astype(np.int64) * 3, side="left"), np.searchsorted(kp, ev_t.astype(np.int64) * 3 + 3, side="left")
    lo, hi = np.where(fb, dlo, lo), np.where(fb, dhi, hi)
    valid = (hi - lo) >= min_c
    span = np.maximum(hi - lo, 1)
    pick = lo[:, None] + np.floor(rng.random((len(ev_t), K)) * span[:, None]).astype(np.int64)
    pick = np.clip(pick, 0, max(len(pj) - 1, 0))
    return pj[pick], valid, fb


def control_means(D, F, ev, tgt_ev, pool_mask, row_lo, t_hi, fills, exits, rng, K=K_CTRL, chunk=100000, progress=True):
    """Per event and (fill, exit): mean net R and ADR-unit P&L of the control draws that filled, plus the count that filled."""
    tt, jj = ev["t"], ev["j"]
    n = len(tt)
    ptt, pjj = np.nonzero(pool_mask)
    keep = (ptt >= row_lo) & (ptt <= t_hi)
    ptt, pjj = ptt[keep], pjj[keep]
    ctrl_j, valid, fb = sample_controls(tt, F["tier"][tt, jj], ptt, F["tier"][ptt, pjj], pjj, K, rng)
    sd = (ev["L"] - ev["stop"]) / ev["adr_rs"]
    td = np.where(np.isfinite(tgt_ev), (tgt_ev - ev["L"]) / ev["adr_rs"], np.nan)
    S = {(f, x): np.zeros(n) for f in fills for x in exits}
    SA = {k: np.zeros(n) for k in S}
    CN = {k: np.zeros(n) for k in S}
    ev_per = max(1, chunk // K)
    t0 = time.time()
    for a in range(0, n, ev_per):
        b = min(n, a + ev_per)
        ei = np.repeat(np.arange(a, b), K)
        ct = np.repeat(tt[a:b], K)
        cj = ctrl_j[a:b].reshape(-1)
        v = np.repeat(valid[a:b], K)
        c = D["c"][ct, cj]
        adr = F["adr"][ct, cj]
        adr_rs = c * adr / 100.0
        L = floor_tick(c * (1.0 - LIMIT_ADR * adr / 100.0))
        stop = L - sd[ei] * adr_rs
        tgt = np.where(np.isfinite(td[ei]), L + td[ei] * adr_rs, np.nan)
        bars = gather_bars(D, F, ct, cj, MAX_HOLD)
        for f in fills:
            for x in exits:
                res = run_sim_set(D, F, ct, cj, L, stop, tgt, adr_rs, f, x, bars=bars)
                ok = res["filled"] & v
                np.add.at(S[(f, x)], ei[ok], res["netR"][ok])
                np.add.at(SA[(f, x)], ei[ok], res["adrU"][ok])
                np.add.at(CN[(f, x)], ei[ok], 1.0)
        if progress:
            print(f"  controls {b}/{n}  {time.time() - t0:.0f}s", flush=True)
    out = {}
    with np.errstate(all="ignore"):
        for k in S:
            good = CN[k] >= MIN_PAIRED
            out[k] = dict(mean=np.where(good, S[k] / CN[k], np.nan), adr=np.where(good, SA[k] / CN[k], np.nan), n=CN[k])
    return out, dict(events_without_controls=int((~valid).sum()), events_same_date_fallback=int((fb & valid).sum()), controls_per_event=K)


# ====================================================================== statistics
def _f(x, nd=4):
    return SC._f(x, nd)


def boot2(x, gd, gs, seed):
    """(mean, lo, hi, p) with the wider of the date-clustered and stock-clustered intervals and the larger p."""
    a = SC.cluster_boot(x, gd, seed=seed)
    b = SC.cluster_boot(x, gs, seed=seed + 1)
    if a is None or a[1] is None or b is None or b[1] is None:
        return float(np.mean(x)), None, None, None, None, None
    lo, hi = min(a[1], b[1]), max(a[2], b[2])
    return float(np.mean(x)), float(lo), float(hi), float(max(a[3], b[3])), (float(a[1]), float(a[2])), (float(b[1]), float(b[2]))


def tail_stats(r):
    pos, neg = r[r > 0].sum(), -r[r < 0].sum()
    return dict(p05=_f(np.percentile(r, 5)), p95=_f(np.percentile(r, 95)), profit_factor=_f(pos / neg) if neg > 0 else None)


def cell_stats(r, adru, ctrl_r, ctrl_a, t, j, half, extra_r, seed):
    """Stat block of one cell. r/adru event net R / ADR-unit P&L (filled events only), ctrl_* their paired control means (NaN = none)."""
    n = len(r)
    out = dict(n=int(n), sessions=int(len(np.unique(t))), stocks=int(len(np.unique(j))))
    if n == 0:
        return out
    out.update(mean=_f(r.mean()), median=_f(np.median(r)), p_win=_f((r > 0).mean()), p_ge1r=_f((r >= 1.0).mean()), mean_adr_units=_f(adru.mean()),
               mean_net_r_cost_stress=_f(extra_r.mean()), mean_by_half=[_f(r[half == h].mean()) if (half == h).any() else None for h in (0, 1)],
               n_by_half=[int((half == h).sum()) for h in (0, 1)])
    out.update(tail_stats(r))
    if n >= MIN_N_STATS:
        m, lo, hi, p, cd, cs = boot2(r, t, j, seed)
        out.update(ci95=[_f(lo), _f(hi)] if lo is not None else None, p_abs=_f(p, 5) if p is not None else None,
                   ci95_date=[_f(cd[0]), _f(cd[1])] if cd else None, ci95_stock=[_f(cs[0]), _f(cs[1])] if cs else None)
        stock_wider = bool(cs and cd and (cs[1] - cs[0]) > (cd[1] - cd[0]))
        out["wider_is"] = "stock" if stock_wider else "date"
        have = np.isfinite(ctrl_r)
        out["n_paired"] = int(have.sum())
        if have.sum() >= MIN_N_STATS:
            d = r[have] - ctrl_r[have]
            m, lo, hi, p, cd, cs = boot2(d, t[have], j[have], seed + 7)
            out.update(control_mean=_f(ctrl_r[have].mean()), lift=_f(d.mean()), lift_ci95=[_f(lo), _f(hi)] if lo is not None else None,
                       p_lift=_f(p, 5) if p is not None else None,
                       lift_by_half=[_f(d[half[have] == h].mean()) if (half[have] == h).sum() >= 5 else None for h in (0, 1)])
            ha = have & np.isfinite(ctrl_a)
            if ha.sum() >= MIN_N_STATS:
                da = adru[ha] - ctrl_a[ha]
                b = SC.cluster_boot(da, t[ha], seed=seed + 11)
                out.update(lift_adr_units=_f(da.mean()), lift_adr_units_ci95=[_f(b[1]), _f(b[2])] if b and b[1] is not None else None)
    return out


def verdict(c):
    """Pre-registered per-cell verdict. Only PROFITABLE AFTER COSTS / LIFT ONLY / NO EDGE SEEN."""
    n, ses = c.get("n", 0), c.get("sessions", 0)
    if n < MIN_N_VERDICT or ses < MIN_SESSIONS_VERDICT or not c.get("ci95"):
        return "NO EDGE SEEN"
    mh = c.get("mean_by_half") or [None, None]
    if (c["ci95"][0] is not None and c["ci95"][0] > 0 and (c.get("q_abs") is not None and c["q_abs"] <= FDR)
            and all(x is not None and x > 0 for x in mh)):
        return "PROFITABLE AFTER COSTS"
    li = c.get("lift_ci95")
    lh = c.get("lift_by_half") or [None, None]
    la = c.get("lift_adr_units_ci95")
    if (li and li[0] is not None and li[0] > 0 and c.get("q_lift") is not None and c["q_lift"] <= FDR and all(x is not None and x > 0 for x in lh)
            and la and la[0] is not None and la[0] > 0):
        return "LIFT ONLY"
    return "NO EDGE SEEN"


def partial_pool(cells, axis_levels):
    """Shrink each n<100 cell toward its (fill, exit, window) ALL cell. cells: dict key -> stat block, keys 'fill|exit|axis=level'. Adds shrunk_mean / shrunk_lift (+ se)."""
    groups = {}
    for key, c in cells.items():
        f, x, al = key.split("|")
        groups.setdefault((f, x), {})[al] = c
    for (f, x), g in groups.items():
        parent = g.get("ALL=all")
        if parent is None:
            continue
        for fld, lo_key in (("mean", "ci95"), ("lift", "lift_ci95")):
            mu = parent.get(fld)
            if mu is None:
                continue
            for ax in AXES:
                members = [(lv, g.get(f"{ax}={lv}")) for lv in axis_levels[ax]]
                rows = []
                for lv, c in members:
                    if c is None or c.get(fld) is None or not c.get(lo_key) or c[lo_key][0] is None:
                        continue
                    se = (c[lo_key][1] - c[lo_key][0]) / (2 * 1.96)
                    if se > 0:
                        rows.append((c, c[fld], se))
                if not rows:
                    continue
                dv = np.array([m - mu for _, m, _ in rows])
                se2 = np.array([s * s for _, _, s in rows])
                tau2 = max(0.0, float(dv.var(ddof=0)) - float(se2.mean())) if len(rows) > 1 else 0.0
                for c, m, s in rows:
                    w = tau2 / (tau2 + s * s) if (tau2 + s * s) > 0 else 0.0
                    c[f"shrunk_{fld}"] = _f(mu + w * (m - mu))
                    c[f"shrunk_{fld}_se"] = _f(np.sqrt(tau2 * s * s / (tau2 + s * s)) if (tau2 + s * s) > 0 else 0.0)
                    c["pool_tau2_" + fld] = _f(tau2, 6)
    return cells


# ====================================================================== axes
def axis_labels(ev, cuts):
    """(8 axes) -> (n_events,) object arrays of level names."""
    n = len(ev["t"])
    lab = {}
    lab["chop"] = np.asarray(ev["chop"], dtype=object)
    s = ev["stretch"]
    lab["stretch"] = np.where(s <= cuts["stretch"][0], "deep", np.where(s <= cuts["stretch"][1], "mid", "shallow")).astype(object)
    rs = ev["rs63"]
    lab["rs"] = np.where(~np.isfinite(rs), "NA", np.where(rs < 50, "<50", np.where(rs < 80, "50-80", ">=80"))).astype(object)
    lab["regime"] = np.asarray(ev["regime"], dtype=object)
    lab["liq"] = np.array([TIERS[i] for i in ev["tier"]], dtype=object)
    f = ev["theme_ft"]
    lab["themeft"] = np.where(~np.isfinite(f), "NA", np.where(f <= cuts["themeft"][0], "low", np.where(f <= cuts["themeft"][1], "mid", "high"))).astype(object)
    lab["auction"] = np.where(ev["auction"], "auction", "regular").astype(object)
    lab["ceiling"] = np.where(np.isfinite(ev["tgt"]), "applicable", "not_applicable").astype(object)
    return lab


def tercile_cuts(ev):
    s = ev["stretch"][np.isfinite(ev["stretch"])]
    f = ev["theme_ft"][np.isfinite(ev["theme_ft"])]
    return dict(stretch=[float(np.percentile(s, 100 / 3)), float(np.percentile(s, 200 / 3))] if len(s) else [0.0, 0.0],
                themeft=[float(np.percentile(f, 100 / 3)), float(np.percentile(f, 200 / 3))] if len(f) else [0.0, 0.0])


# ====================================================================== the run
def _seed_for(key):
    return SEED + zlib.crc32(key.encode()) % 1000003


def phase1_replica(D, F, row_p1, progress=True):
    """Phase 1 rules through the new engine: touch fill, 0.01-rounded limit, ledger exits, 5 sessions, planned-risk R (m3; ledger mode ignores risk_basis), lock0 only; Phase 1's own window and cooldown."""
    T = D["c"].shape[0]
    t_hi = T - 1 - P1_HOLD
    tt, jj = signal_events(F, row_p1)
    keep = (tt <= t_hi) & ~F["fwd5"][tt, jj]
    tt, jj = tt[keep], jj[keep]
    g = event_geometry(D, F, tt, jj, limit_round="round2")
    res = run_sim_set(D, F, tt, jj, g["L"], g["stop"], np.full(len(tt), np.nan), g["adr_rs"], "touch", "X4", hold=P1_HOLD, conservative=False, lc_key="lock0",
                      risk_basis="planned")
    out = dict(events_resolved=int(len(tt)), n_filled=int(res["filled"].sum()), fill_rate=_f(res["filled"].mean()), mean_net_r=_f(np.nanmean(res["netR"])) if res["filled"].any() else None)
    try:
        p1 = json.loads(PHASE1_RESULTS.read_text(encoding="utf-8"))["families"]["WASHOUT_RSI2"]
        cell = p1["cells"]["E3|X4"]
        out["phase1_reported"] = dict(events_resolved=p1["events_resolved_window"], n_filled=cell["n_filled"], fill_rate=cell["fill_rate"], mean_net_r=cell["mean"])
    except (OSError, KeyError, ValueError):
        out["phase1_reported"] = None
    return out


def run(upto=UPTO, out_path=RESULTS_PATH, progress=True, cache=None, max_events=None):
    prereg = require_prereg()
    require_script_hash(prereg)                 # audit M3: refuse if the script changed after registration
    log_run_start(RUNS_LOG, prereg, PREREG_PATH, upto=upto, max_events=max_events)
    t_start = time.time()
    timings = {}

    def lap(name, t0):
        timings[name] = round(time.time() - t0, 1)
        if progress:
            print(f"[{name}] {timings[name]}s", flush=True)

    t0 = time.time()
    D = load_panel(upto, EXT_FROM, WARMUP, progress)
    dates = D["dates"]
    T, N = D["c"].shape
    lap("load_panel", t0)
    t0 = time.time()
    regime, chop, notetf = load_regime_ext(upto, dates, D["syms"])
    F = build_features(D, notetf, progress=False)
    fno = {str(s).strip().upper() for s in json.loads(FNO_PATH.read_text(encoding="utf-8"))}
    fno_flag = np.array([str(s).upper() in fno for s in D["syms"]])
    import study_payoff_model as SPM
    tax, tax_file = SPM.load_taxonomy(D["syms"])
    add_theme_ft(F, D, tax["industry"])
    lap("features", t0)

    row_ext = bisect.bisect_left(dates, EXT_FROM)
    row_p1 = bisect.bisect_left(dates, P1_FROM)
    t_hi = T - 1 - MAX_HOLD
    replica = phase1_replica(D, F, row_p1, progress)

    # ---- events
    tt, jj = signal_events(F, row_ext)
    res_ok = (tt <= t_hi) & ~F["fwd10"][tt, jj]
    n_signals, n_censored, n_void_adj = int(len(tt)), int((tt > t_hi).sum()), int(((tt <= t_hi) & F["fwd10"][tt, jj]).sum())
    tt, jj = tt[res_ok], jj[res_ok]
    if max_events:
        tt, jj = tt[:max_events], jj[:max_events]
    g = event_geometry(D, F, tt, jj)
    tgt, slope = ema50_ceiling(D, F, tt, jj)
    ev = dict(t=tt, j=jj, **g, tgt=tgt, slope=slope, chop=chop[tt], regime=regime[tt], tier=F["tier"][tt, jj].astype(int), rs63=F["rs63"][tt, jj],
              theme_ft=F["theme_ft"][tt, jj], auction=(np.array([dates[t] >= AUCTION_SWITCH for t in tt]) & fno_flag[jj]),
              stretch=(g["c"] - F["ema10"][tt, jj]) / g["adr_rs"])
    cuts = tercile_cuts(ev)
    lab = axis_labels(ev, cuts)
    # ---- event sims
    t0 = time.time()
    sims, sims_x = {}, {}
    ev_bars = gather_bars(D, F, tt, jj, MAX_HOLD)
    for f in FILLS:
        for x in EXITS:
            sims[(f, x)] = run_sim_set(D, F, tt, jj, ev["L"], ev["stop"], tgt, ev["adr_rs"], f, x, bars=ev_bars)
            sims_x[(f, x)] = run_sim_set(D, F, tt, jj, ev["L"], ev["stop"], tgt, ev["adr_rs"], f, x, extra_side=EXTRA_SIDE_COST, bars=ev_bars)["netR"]
    lap("event_sims", t0)
    # ---- controls
    t0 = time.time()
    liq_ok = liq_ok_mask(F)
    pool_mask = liq_ok & ~F["mask"] & ~F["fwd10"]
    rng = np.random.default_rng(SEED)
    ctrl, ctrl_meta = control_means(D, F, ev, tgt, pool_mask, row_ext, t_hi, FILLS, EXITS, rng, progress=progress)
    lap("controls", t0)

    # ---- windows, halves, cells
    t0 = time.time()
    win_rows = {"ALL": (row_ext, t_hi), "P1": (row_p1, t_hi), "PRE": (row_ext, row_p1 - 1)}
    results_windows = {}
    for w, (lo_r, hi_r) in win_rows.items():
        in_w = (tt >= lo_r) & (tt <= hi_r)
        half = (tt > (lo_r + hi_r) // 2).astype(int)
        cells = {}
        for f in FILLS:
            for x in EXITS:
                R = sims[(f, x)]
                base = in_w & R["filled"]
                for ax, lv in [("ALL", "all")] + [(a, l) for a in AXES for l in AXIS_LEVELS[a]]:
                    sel = base if ax == "ALL" else base & (lab[ax] == lv)
                    key = f"{f}|{x}|{ax}={lv}"
                    cells[key] = cell_stats(R["netR"][sel], R["adrU"][sel], ctrl[(f, x)]["mean"][sel], ctrl[(f, x)]["adr"][sel], tt[sel], jj[sel], half[sel],
                                            sims_x[(f, x)][sel], _seed_for(w + key))
                    in_cell = in_w if ax == "ALL" else (in_w & (lab[ax] == lv))
                    cells[key].update(events_in_cell=int(in_cell.sum()), fill_rate=_f(R["filled"][in_cell].mean()) if in_cell.any() else None)
        # BH across all cells of the window, abs and lift separately
        keys = list(cells)
        for fld, qk in (("p_abs", "q_abs"), ("p_lift", "q_lift")):
            ps = [cells[k].get(fld) if cells[k].get("n", 0) >= MIN_N_VERDICT else None for k in keys]
            qs = SC.bh_qvalues(ps)
            for k, q in zip(keys, qs):
                cells[k][qk] = _f(q, 4)
        partial_pool(cells, AXIS_LEVELS)
        for k in keys:
            cells[k]["verdict"] = verdict(cells[k])
            cells[k]["underpowered"] = bool(cells[k].get("n", 0) < MIN_N_VERDICT)
        results_windows[w] = dict(rows=[dates[lo_r], dates[min(hi_r, T - 1)]], events=int(in_w.sum()), cells=cells,
                                  bh=dict(cells=len(keys), tested=int(sum(1 for k in keys if cells[k].get("n", 0) >= MIN_N_VERDICT)), fdr=FDR,
                                          abs_survivors=[k for k in keys if (cells[k].get("q_abs") or 1) <= FDR],
                                          lift_survivors=[k for k in keys if (cells[k].get("q_lift") or 1) <= FDR]))
    lap("stats", t0)

    # ---- diagnostics
    diag = {}
    in_all = (tt >= row_ext) & (tt <= t_hi)
    for f in FILLS:
        R = sims[(f, "X4")]
        diag[f] = dict(fill_rate=_f(R["filled"][in_all].mean()), gap_fills=int(R["gap_fill"][in_all].sum()),
                       exit_kinds={KIND[k]: int(((R["kind"] == k) & R["filled"] & in_all).sum()) for k in range(1, 7)})
    touch_only = sims[("touch", "X4")]["filled"] & ~sims[("tt", "X4")]["filled"] & in_all
    tt_fill = sims[("tt", "X4")]["filled"] & in_all
    diag["touch_only_fills_X4"] = dict(n=int(touch_only.sum()), mean_net_r=_f(np.nanmean(sims[("touch", "X4")]["netR"][touch_only])) if touch_only.any() else None,
                                       tt_filled_n=int(tt_fill.sum()), tt_filled_mean_net_r=_f(np.nanmean(sims[("tt", "X4")]["netR"][tt_fill])) if tt_fill.any() else None)
    diag["ceiling"] = dict(applicable_events=int(np.isfinite(tgt)[in_all].sum()), events=int(in_all.sum()),
                           target_dist_adr_median=_f(np.nanmedian(((tgt - ev["L"]) / ev["adr_rs"])[in_all])) if np.isfinite(tgt[in_all]).any() else None)
    diag["lower_circuit_fill_sessions"] = int(F["lc"][np.minimum(tt + 1, T - 1), jj][in_all].sum())

    out = dict(
        meta=dict(study="WASHOUT_W5A", node="EGE_W5A", asof=upto, status="EXPLORATORY - nothing here is PROVEN", prereg_sha256=prereg["protocol_sha256"],
                  script="tools/testlab/study_washout_w5a.py", seed=SEED, bootstrap=BOOT, windows={w: v["rows"] for w, v in results_windows.items()},
                  locked_year=list(LOCKED), phase1_first_signal=P1_FROM, sessions_loaded=T, symbols=N, first_session=dates[0], last_session=dates[-1],
                  signals_after_cooldown=n_signals, censored_last_sessions=n_censored, voided_corporate_action=n_void_adj, events_resolved=int(len(tt)),
                  taxonomy=tax_file, tercile_cuts=cuts, controls=ctrl_meta, timings_sec=timings),
        replica=replica, diagnostics=diag, windows=results_windows,
        axis_levels={k: list(v) for k, v in AXIS_LEVELS.items()},
    )
    timings["total"] = round(time.time() - t_start, 1)
    Path(out_path).parent.mkdir(parents=True, exist_ok=True)
    Path(out_path).write_text(json.dumps(out, indent=1, ensure_ascii=False, default=SC._json_default) + "\n", encoding="utf-8")
    log_run_end(RUNS_LOG, prereg, out_path, timings["total"])
    return out


# ====================================================================== report
def _fmt(x, nd=3, plus=True):
    if x is None:
        return "-"
    return f"{x:+.{nd}f}" if plus else f"{x:.{nd}f}"


def _ci(c, key="ci95", nd=3):
    v = c.get(key)
    return "-" if not v or v[0] is None else f"[{v[0]:+.{nd}f}, {v[1]:+.{nd}f}]"


def best_cells(res, k=3):
    cells = res["windows"]["ALL"]["cells"]
    rows = [(key, c) for key, c in cells.items() if key.startswith(PRIMARY_FILL + "|") and c.get("n", 0) >= MIN_N_VERDICT and c.get("mean") is not None]
    rows.sort(key=lambda kc: -kc[1]["mean"])
    return rows[:k]


def render_report(res: dict, narrative: str = "") -> str:
    m, A, P1, PRE = res["meta"], res["windows"]["ALL"], res["windows"]["P1"], res["windows"]["PRE"]
    L = []
    w = L.append
    w("# WASHOUT honest re-test (EGE W5a), 2026-11")
    w("")
    w(f"Status: EXPLORATORY. Nothing here is a registry input and no cell is called proven. Node EGE_W5A. Script `tools/testlab/study_washout_w5a.py`, numbers `design/data/washout_w5a/results.json`, "
      f"tests `tools/testlab/test_study_washout_w5a.py`. Pre-registration `design/data/washout_w5a/prereg.json`, protocol sha256 `{m['prereg_sha256']}` (written before any outcome; the runner refuses without it).")
    w(drift_disclosure())
    w("")
    w("## 1. What was run")
    w(f"- Signal: Phase 1 WASHOUT_RSI2 unchanged (same code path), liquid universe, per-stock cooldown 5. Signals {m['signals_after_cooldown']}; resolved {m['events_resolved']} "
      f"(censored last sessions {m['censored_last_sessions']}, corporate-action voids {m['voided_corporate_action']}).")
    w(f"- Windows (signal sessions): ALL {A['rows'][0]} to {A['rows'][1]}; PRE {PRE['rows'][0]} to {PRE['rows'][1]} (not in Phase 1, the only fresh evidence); P1 {P1['rows'][0]} to {P1['rows'][1]} (Phase 1 window).")
    w(f"- **Locked year ({m['locked_year'][0]} to {m['locked_year'][1]}):** P1 sits inside it. It was not used for anything new beyond what Phase 1 already used: the same signals and the same bars, only the fill, exit and cost rules and the declared axes differ. "
      f"No new signal family, universe or parameter was tuned on it; every number there is a re-scoring of Phase 1 events. The extended run adds {PRE['rows'][0]} to {PRE['rows'][1]}, which is outside the lock.")
    w("- Fills: limit = close - 0.75 ADR floored to a 0.05 tick. `tt` (primary): fills when the next open is below the limit (at the open) or the next low is at least one tick through it (at the limit). "
      "`touch` (Phase 1 rule): low <= limit. `tt05`: trade-through of max(tick, 0.05 ADR). Lower-circuit sessions never fill. Same-bar stop and target is a stop; open through the stop exits at the open; a gap fill with the open already through the stop exits at the fill-day low; a target needs a trade-through and is never taken on the fill bar. 1R = limit - stop (planned), so a gap-down fill cannot shrink the denominator.")
    w("- Exits (max 10 sessions): X4 first close > SMA5; X_EMA50 take profit at the untapped overhead Daily EMA50 when the stock is below a flat/falling EMA50, else hold to session 10; X10 = X4 capped by that ceiling. Stop = Phase 1 generic stop.")
    w("- Costs: `snipe_ledger.tier_costs` (0.10 % buy + 0.15 % sell = the ~0.24-0.25 % delivery round trip, plus tiered slippage). A +0.10 %/side stress is reported.")
    w(f"- Controls: {m['controls']['controls_per_event']} random same-session same-tier non-washout stocks per event, each given the event's own stop and target distance in ADR units and the same fill and exit rules. "
      f"Events without controls {m['controls']['events_without_controls']}, same-session fallback {m['controls']['events_same_date_fallback']}.")
    w("- CI = the wider of the date-clustered and stock-clustered bootstrap (2000 resamples). BH q across all cells of the window, absolute and lift separately. Partial pooling (in JSON as `shrunk_*`) for n < 100.")
    w("")
    w("## 2. Headline: all signals, no axis filter (window ALL)")
    w("")
    w("| Fill | Exit | n filled | Fill rate | Mean net R [CI95 wider] | Median | P(win) | Cost-stress mean | Lift vs control [CI95] | ADR-unit mean | Halves (mean) | q_abs | q_lift | Verdict ALL | Verdict P1 | Verdict PRE |")
    w("|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|")
    for f in FILLS:
        for x in EXITS:
            k = f"{f}|{x}|ALL=all"
            c, c1, c0 = A["cells"][k], P1["cells"][k], PRE["cells"][k]
            hb = c.get("mean_by_half") or [None, None]
            w(f"| {f} | {x} | {c['n']} | {_fmt(c.get('fill_rate'), 2, False)} | {_fmt(c.get('mean'))} {_ci(c)} | {_fmt(c.get('median'))} | {_fmt(c.get('p_win'), 2, False)} | {_fmt(c.get('mean_net_r_cost_stress'))} | "
              f"{_fmt(c.get('lift'))} {_ci(c, 'lift_ci95')} | {_fmt(c.get('mean_adr_units'))} | {_fmt(hb[0])} / {_fmt(hb[1])} | "
              f"{_fmt(c.get('q_abs'), 3, False)} | {_fmt(c.get('q_lift'), 3, False)} | **{c['verdict']}** | {c1['verdict']} | {c0['verdict']} |")
    w("")
    w("Window split of the primary fill (`tt`):")
    w("")
    w("| Exit | Window | n | Mean net R [CI95] | Lift [CI95] | Halves |")
    w("|---|---|---|---|---|---|")
    for x in EXITS:
        for nm, W_ in (("PRE", PRE), ("P1", P1), ("ALL", A)):
            c = W_["cells"][f"{PRIMARY_FILL}|{x}|ALL=all"]
            hb = c.get("mean_by_half") or [None, None]
            w(f"| {x} | {nm} | {c['n']} | {_fmt(c.get('mean'))} {_ci(c)} | {_fmt(c.get('lift'))} {_ci(c, 'lift_ci95')} | {_fmt(hb[0])} / {_fmt(hb[1])} |")
    w("")
    w("## 3. Touch-fill versus trade-through (window ALL, X4)")
    d = res["diagnostics"]
    w("")
    w("| Fill | Fill rate | Gap fills | Exit mix (stop / gap stop / target / close>SMA5 / time) |")
    w("|---|---|---|---|")
    for f in FILLS:
        e = d[f]["exit_kinds"]
        w(f"| {f} | {_fmt(d[f]['fill_rate'], 3, False)} | {d[f]['gap_fills']} | {e['stop']} / {e['gap_stop']} / {e['target']} / {e['close_gt_sma5']} / {e['time']} |")
    t = d["touch_only_fills_X4"]
    w("")
    w(f"Touch-only fills (touch filled, trade-through did not; these are the flattering fills): n {t['n']}, mean net R {_fmt(t['mean_net_r'])}. Trade-through fills: n {t['tt_filled_n']}, mean net R {_fmt(t['tt_filled_mean_net_r'])}.")
    w(f"Lower-circuit fill sessions among events: {d['lower_circuit_fill_sessions']}. EMA50 ceiling applicable: {d['ceiling']['applicable_events']} of {d['ceiling']['events']} events, median target distance {_fmt(d['ceiling']['target_dist_adr_median'], 2)} ADR above the limit.")
    r = res["replica"]
    w("")
    w(f"Pipeline check, Phase 1 rules through this engine (touch, 0.01 limit, ledger X4, 5 sessions, actual-risk R): events {r['events_resolved']}, filled {r['n_filled']}, fill {_fmt(r['fill_rate'], 3, False)}, mean {_fmt(r['mean_net_r'])}. "
      f"Phase 1 reported: {r['phase1_reported']}.")
    w("")
    w("## 4. Axes (primary fill `tt`, window ALL): Model A filters as cells, not gates")
    w("")
    for x in EXITS:
        w(f"**Exit {x}**")
        w("")
        w("| Axis = level | n | Mean net R [CI95] | Shrunk mean | Lift [CI95] | q_abs | q_lift | Verdict |")
        w("|---|---|---|---|---|---|---|---|")
        for ax in AXES:
            for lv in AXIS_LEVELS[ax]:
                c = A["cells"][f"{PRIMARY_FILL}|{x}|{ax}={lv}"]
                if c.get("n", 0) == 0:
                    continue
                flag = " (n<100)" if c["underpowered"] else ""
                w(f"| {ax} = {lv} | {c['n']} | {_fmt(c.get('mean'))} {_ci(c)} | {_fmt(c.get('shrunk_mean'))} | {_fmt(c.get('lift'))} {_ci(c, 'lift_ci95')} | "
                  f"{_fmt(c.get('q_abs'), 3, False)} | {_fmt(c.get('q_lift'), 3, False)} | {c['verdict']}{flag} |")
        w("")
    w("## 5. Best three cells (primary fill, n >= 100, by absolute mean net R; picked from many cells, read with the q)")
    w("")
    w("| Cell | n | Mean net R [CI95 wider] | Lift [CI95] | q_abs | PRE mean | P1 mean | Verdict |")
    w("|---|---|---|---|---|---|---|---|")
    for key, c in best_cells(res):
        c1, c0 = P1["cells"][key], PRE["cells"][key]
        w(f"| {key} | {c['n']} | {_fmt(c.get('mean'))} {_ci(c)} | {_fmt(c.get('lift'))} {_ci(c, 'lift_ci95')} | {_fmt(c.get('q_abs'), 3, False)} | {_fmt(c0.get('mean'))} | {_fmt(c1.get('mean'))} | {c['verdict']} |")
    w("")
    w(f"BH family: {A['bh']['cells']} cells, {A['bh']['tested']} with n >= 100. Survivors (q <= {FDR}): absolute {len(A['bh']['abs_survivors'])} (two-sided: a survivor can be significantly NEGATIVE), lift {len(A['bh']['lift_survivors'])}.")
    pos = [k for k in A["bh"]["abs_survivors"] if (A["cells"][k].get("ci95") or [0])[0] > 0]
    neg = [k for k in A["bh"]["abs_survivors"] if (A["cells"][k].get("ci95") or [0, 0])[1] < 0]
    w(f"- absolute survivors with CI wholly above zero: {len(pos)}" + (": " + "; ".join(pos) if pos else "") + f"; wholly below zero: {len(neg)}")
    w(f"- lift survivors: {len(A['bh']['lift_survivors'])} cells (first 12: " + "; ".join(A["bh"]["lift_survivors"][:12]) + ")")
    w("")
    w("Verdict counts over all cells (fill x exit x axis level):")
    w("")
    w("| Window | PROFITABLE AFTER COSTS | LIFT ONLY | NO EDGE SEEN |")
    w("|---|---|---|---|")
    for nm, W_ in (("ALL", A), ("P1", P1), ("PRE", PRE)):
        vs = [c["verdict"] for c in W_["cells"].values()]
        w(f"| {nm} | {vs.count('PROFITABLE AFTER COSTS')} | {vs.count('LIFT ONLY')} | {vs.count('NO EDGE SEEN')} |")
    w("")
    if narrative:
        w(narrative.strip())
        w("")
    return "\n".join(L) + "\n"


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--write-prereg", action="store_true")
    ap.add_argument("--run", action="store_true")
    ap.add_argument("--report", action="store_true", help="render the markdown report from results.json (+ narrative.md)")
    ap.add_argument("--out", default=str(RESULTS_PATH))
    ap.add_argument("--quiet", action="store_true")
    ap.add_argument("--max-events", type=int, default=None, help="smoke test only: first N events (the results file is then NOT a study result)")
    a = ap.parse_args(argv)
    if a.write_prereg:
        rec = write_prereg()
        print(rec["protocol_sha256"])
        return 0
    if a.run:
        out = run(out_path=a.out, progress=not a.quiet, max_events=a.max_events)
        print(json.dumps(dict(timings=out["meta"]["timings_sec"], replica=out["replica"]), indent=1, default=SC._json_default))
        return 0
    if a.report:
        res = json.loads(Path(a.out).read_text(encoding="utf-8"))
        nar = NARRATIVE_PATH.read_text(encoding="utf-8") if NARRATIVE_PATH.exists() else ""
        REPORT_PATH.write_text(render_report(res, nar), encoding="utf-8")
        print(REPORT_PATH)
        return 0
    ap.print_help()
    return 2


if __name__ == "__main__":
    sys.exit(main())
