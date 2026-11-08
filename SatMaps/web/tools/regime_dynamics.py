# -*- coding: utf-8 -*-
"""PE_REGIME_DYNAMICS: observable Markov transition table + PCA absorption ratio (analysis-only, never a gate).

Two outputs, both as-of (every value at session t uses rows dated <= t only):

design/data/regime_transitions.json
  States are router x phase: EXPANDING/CHOPPY x FLUSH/BOUNCE/FAILED_RALLY/ROTATION/TREND from
  design/data/market_state_history_asof.jsonl. A warm-up/unknown row has no state and a transition that touches
  one is dropped (never bridged across the gap).
  - full:        T_ij = N(i->j) / sum_k N(i->k), counts and probabilities over the whole history;
  - by_year:     the same, transitions whose START session lies in that calendar year (a New-Year transition is
                 counted once, in the year it started);
  - by_episode:  the same for the five chop episodes (2011, 2015-16, 2018-19, 2022, 2025-26), by START session;
  - rolling:     the 500-session matrix ending at each session (probabilities), as-of;
  - runs_full:   completed run-length distribution per state (histogram + quantiles); the open run at the end of
                 the history is censored, counted in n_censored, and not measured;
  - asof:        for every state at each session, the completed run distribution and uninterrupted persistence
                 after 5/10/20 sessions, estimated from observable starts u with u + k <= t. Unknown rows
                 invalidate the entire horizon; departure and re-entry do not count as persistence.
  Run length is measured in observed sessions of the history file (one row per bhav session; unknown rows break
  a run because no transition crosses them).

design/data/pca_absorption_history.jsonl (one row per session, first known router row onward, 2011-07)
  pc1_share, pc2_share, pc3_share = lambda_k / sum(lambda) of the 20-session log-return correlation matrix of
  the 200 most liquid liquid-universe names. The matrix construction is the one in market_state._correlation
  (median turnover over the same 20 sessions, top-200 order, 20-session log returns, all-finite column filter,
  np.corrcoef); only the eigen-decomposition and the mean upper-triangle value are added. mean_pairwise_20d is
  the same mean pairwise correlation market_state stores (finite pairs only). top_pc2 lists the 10 names with
  the largest |PC2 loading| with the signed loading (the sign of an eigenvector is arbitrary): a theme-rotation
  hint, not an expected-return ranking. n_names is the number of names in the eigen-decomposition after
  dropping zero-variance columns whose correlation row is not finite; n_corr_names is the count
  market_state._correlation would report.

PROVISIONAL analysis inputs. Nothing here gates a call, size, screen, lane or exposure, and no product module
imports it. The nightly and web/public/data are never touched.
"""
from __future__ import annotations

import bisect
import datetime as dt
import gc
import json
import math
import os
import sys
import time
import warnings
from pathlib import Path
from typing import Optional

import numpy as np

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
if str(HERE) not in sys.path:
    sys.path.insert(0, str(HERE))

import atomic_io  # noqa: E402  (shared replace-with-retry: Windows readers must not fail the write)
import breadth_regime as BR  # noqa: E402  (window_frames: wide memmap or bhav CSVs)
import market_state as M  # noqa: E402  (read-only: the correlation definition)
import market_state_history as H  # noqa: E402  (history reader and bhav session calendar)
import regime as RG  # noqa: E402  (panel, liquid_row, etf_symbols)

TRANS_PATH = ROOT / "design" / "data" / "regime_transitions.json"
PCA_PATH = ROOT / "design" / "data" / "pca_absorption_history.jsonl"
METHOD_VERSION = "regime_dynamics.markov_pca.v2"
ROUTERS = ("EXPANDING", "CHOPPY")
PHASES = ("FLUSH", "BOUNCE", "FAILED_RALLY", "ROTATION", "TREND")
STATES = tuple(f"{r}|{p}" for r in ROUTERS for p in PHASES)
ROLL_WINDOW = 500
HORIZONS = (5, 10, 20)
EPISODES = {
    "2011": ("2011-01-01", "2011-12-31"),
    "2015-16": ("2015-01-01", "2016-12-31"),
    "2018-19": ("2018-01-01", "2019-12-31"),
    "2022": ("2022-01-01", "2022-12-31"),
    "2025-26": ("2025-01-01", "2026-12-31"),
}
PCA_CHUNK = 300
PCA_LOOKBACK = RG.RANGE_WINDOW + M.CORR_WINDOW + 20   # as-of notetf window + return window + margin
TOP_PC2 = 10
IST = dt.timezone(dt.timedelta(hours=5, minutes=30))


def _r(x, nd=6):
    return None if x is None or not math.isfinite(float(x)) else round(float(x), nd)


def _now() -> str:
    return dt.datetime.now(IST).isoformat(timespec="seconds")


# ---------------------------------------------------------------- transition table
def state_of(row: dict) -> Optional[str]:
    """Router x phase label for one history row, or None when the row has no measurable state."""
    router, phase = row.get("router"), row.get("phase")
    if router in ROUTERS and phase in PHASES:
        return f"{router}|{phase}"
    return None


def load_state_series(path: Path | str = H.HISTORY_PATH) -> tuple:
    """(sessions, states) sorted by session; states[i] is None for a warm-up/unknown row."""
    hist = H.load_history(path)
    if not hist:
        raise FileNotFoundError(f"router history not found: {path}")
    sessions = sorted(hist)
    return sessions, [state_of(hist[s]) for s in sessions]


def transition_counts(states: list) -> dict:
    """Counts over consecutive valid pairs: {counts, row_totals, n_transitions, ...}. No bridge across None."""
    counts: dict = {}
    row_totals: dict = {}
    n = 0
    for a, b in zip(states, states[1:]):
        if a is None or b is None:
            continue
        counts.setdefault(a, {})
        counts[a][b] = counts[a].get(b, 0) + 1
        row_totals[a] = row_totals.get(a, 0) + 1
        n += 1
    probs = {a: {b: round(c / row_totals[a], 6) for b, c in sorted(row.items())} for a, row in sorted(counts.items())}
    return {"counts": {a: dict(sorted(row.items())) for a, row in sorted(counts.items())},
            "probs": probs, "row_totals": dict(sorted(row_totals.items())), "n_transitions": n}


def _block(states: list, start: int, end: int) -> dict:
    """Transition block over start sessions in [start, end) (both endpoints must be valid)."""
    counts: dict = {}
    row_totals: dict = {}
    n = 0
    for i in range(max(0, start), min(len(states) - 1, end)):
        a, b = states[i], states[i + 1]
        if a is None or b is None:
            continue
        counts.setdefault(a, {})
        counts[a][b] = counts[a].get(b, 0) + 1
        row_totals[a] = row_totals.get(a, 0) + 1
        n += 1
    probs = {a: {b: round(c / row_totals[a], 6) for b, c in sorted(row.items())} for a, row in sorted(counts.items())}
    return {"counts": {a: dict(sorted(row.items())) for a, row in sorted(counts.items())},
            "probs": probs, "row_totals": dict(sorted(row_totals.items())), "n_transitions": n}


def run_stats(states: list) -> dict:
    """Completed run lengths per state. A run ends when the state changes or an unknown row appears.

    The run open at the end of the history is censored (n_censored) and excluded from the distribution, because
    its true length is not observed.
    """
    runs: dict = {}
    cur, length = None, 0
    censored = {}
    for s in states:
        if s == cur and s is not None:
            length += 1
            continue
        if cur is not None and length:
            runs.setdefault(cur, []).append(length)
        cur, length = s, (1 if s is not None else 0)
    if cur is not None and length:
        censored[cur] = censored.get(cur, 0) + 1
    out = {}
    for s in sorted(set(runs) | set(censored)):
        vals = sorted(runs.get(s, []))
        hist: dict = {}
        for v in vals:
            hist[str(v)] = hist.get(str(v), 0) + 1
        out[s] = {
            "n_runs": len(vals),
            "n_censored": int(censored.get(s, 0)),
            "lengths": hist,
            "median": _r(np.median(vals), 2) if vals else None,
            "mean": _r(np.mean(vals), 2) if vals else None,
            "p25": _r(np.percentile(vals, 25), 2) if vals else None,
            "p75": _r(np.percentile(vals, 75), 2) if vals else None,
            "max": int(vals[-1]) if vals else None,
        }
    return out


def _median_sorted(vals: list):
    n = len(vals)
    if n == 0:
        return None
    return float(vals[n // 2]) if n % 2 else 0.5 * (vals[n // 2 - 1] + vals[n // 2])


def hold_series(states: list, horizons=HORIZONS) -> dict:
    """Per-state as-of persistence: P(S_u = ... = S_{u+k} = s | S_u=s), u <= t-k.

    Returns {'hold': {s: {k: [p or None per session]}}, 'n_starts': {s: {k: [int per session]}}}.
    Only fully observable horizons enter the denominator. A return to s after a departure is not a hold.
    """
    n = len(states)
    present = sorted({s for s in states if s is not None})
    hold = {s: {} for s in present}
    n_starts = {s: {} for s in present}
    for k in horizons:
        for s in present:
            starts = [0] * (n + 1)
            holds = [0] * (n + 1)
            for i in range(n):
                span = states[i:i + k + 1]
                eligible = states[i] == s and len(span) == k + 1 and all(x is not None for x in span)
                starts[i + 1] = starts[i] + int(eligible)
                hit = eligible and all(x == s for x in span)
                holds[i + 1] = holds[i] + (1 if hit else 0)
            hp, np_ = [], []
            for t in range(n):
                idx = t - k + 1
                if idx <= 0:
                    hp.append(None)
                    np_.append(0)
                else:
                    den = starts[idx]
                    hp.append(round(holds[idx] / den, 6) if den else None)
                    np_.append(int(den))
            hold[s][k] = hp
            n_starts[s][k] = np_
    return {"hold": hold, "n_starts": n_starts}


def compute_transitions(path: Path | str = H.HISTORY_PATH) -> dict:
    """The full transition payload (without the rolling series; see compute_transitions_full)."""
    sessions, states = load_state_series(path)
    years = sorted({s[:4] for s in sessions})
    by_year = {}
    for y in years:
        lo = bisect.bisect_left(sessions, f"{y}-01-01")
        hi = bisect.bisect_left(sessions, f"{int(y) + 1}-01-01")
        by_year[y] = _block(states, lo, hi)
    by_episode = {}
    for name, (d0, d1) in EPISODES.items():
        lo = bisect.bisect_left(sessions, d0)
        hi = bisect.bisect_right(sessions, d1)
        by_episode[name] = {"start": d0, "end": d1, **_block(states, lo, hi)}
    first = next(i for i, s in enumerate(states) if s is not None)
    last = len(states) - 1 - next(i for i, s in enumerate(reversed(states)) if s is not None)
    return {
        "schema": "regime_transitions.v1",
        "method_version": METHOD_VERSION,
        "source": str(path).replace("\\", "/"),
        "state_definition": "router x phase; a row is valid only when router in {EXPANDING, CHOPPY} and "
                            "phase in {FLUSH, BOUNCE, FAILED_RALLY, ROTATION, TREND}",
        "transitions_across_unknown": "dropped (a pair with either endpoint invalid is never counted)",
        "first_session": sessions[first],
        "last_session": sessions[last],
        "n_sessions": len(sessions),
        "n_valid_sessions": sum(1 for s in states if s is not None),
        "states": [s for s in STATES if s in set(states)],
        "full": _block(states, 0, len(states) - 1),
        "by_year": by_year,
        "by_episode": by_episode,
        "runs_full": run_stats(states),
    }


def rolling_series(states: list, sessions: list, window: int = ROLL_WINDOW) -> dict:
    """{session: {n, probs}} for the `window`-session matrix ending at that session (as-of)."""
    out = {}
    vals = [None if s is None else s for s in states]
    for t, session in enumerate(sessions):
        lo = max(0, t - window + 1)
        counts: dict = {}
        row_totals: dict = {}
        n = 0
        for i in range(lo, t):
            a, b = vals[i], vals[i + 1]
            if a is None or b is None:
                continue
            counts.setdefault(a, {})
            counts[a][b] = counts[a].get(b, 0) + 1
            row_totals[a] = row_totals.get(a, 0) + 1
            n += 1
        out[session] = {
            "n": n,
            "probs": {a: {b: round(c / row_totals[a], 6) for b, c in sorted(row.items())}
                      for a, row in sorted(counts.items())},
        }
    return out


def asof_series(states: list, sessions: list, horizons=HORIZONS) -> dict:
    """Current-state convenience fields plus by_state run distributions and holds, all as-of."""
    series = hold_series(states, horizons)
    completed: dict = {}
    sorted_runs: dict = {}
    out = {}
    cur = None
    for t, s in enumerate(states):
        if s != cur:
            if cur is not None and t > 0 and (states[t - 1] == cur):
                run_len = 0
                j = t - 1
                while j >= 0 and states[j] == cur:
                    run_len += 1
                    j -= 1
                completed.setdefault(cur, []).append(run_len)
                bisect.insort(sorted_runs.setdefault(cur, []), run_len)
            cur = s
        row = {"state": s}
        if s is None:
            row.update({"hold": {}, "n_starts": {}, "run_median": None, "run_n": 0, "run_censored": 0})
        else:
            row["hold"] = {str(k): (series["hold"].get(s, {}).get(k, [None] * len(states))[t]) for k in horizons}
            row["n_starts"] = {str(k): (series["n_starts"].get(s, {}).get(k, [0] * len(states))[t]) for k in horizons}
            runs = sorted_runs.get(s, [])
            row["run_median"] = _r(_median_sorted(runs), 2)
            row["run_n"] = len(runs)
            row["run_censored"] = 1
        stats = run_stats(states[:t + 1])
        row["by_state"] = {
            label: {
                "runs": stats.get(label, {"n_runs": 0, "n_censored": 0, "lengths": {},
                                          "median": None, "mean": None, "p25": None, "p75": None, "max": None}),
                "hold": {str(k): series["hold"][label][k][t] if label in series["hold"] else None
                         for k in horizons},
                "n_starts": {str(k): series["n_starts"][label][k][t] if label in series["n_starts"] else 0
                             for k in horizons},
            } for label in STATES
        }
        out[sessions[t]] = row
    return out


def build_transitions(path: Path | str = H.HISTORY_PATH, *, with_rolling: bool = True) -> dict:
    sessions, states = load_state_series(path)
    obj = compute_transitions(path)
    if with_rolling:
        obj["rolling"] = {"window": ROLL_WINDOW, "by_session": rolling_series(states, sessions)}
        obj["asof"] = {"horizons": list(HORIZONS), "by_session": asof_series(states, sessions)}
    obj["generated_at"] = _now()
    return obj


def write_transitions(obj: dict, path: Path | str = TRANS_PATH) -> str:
    p = Path(path)
    p.parent.mkdir(parents=True, exist_ok=True)
    atomic_io.write_json_atomic(str(p), obj, ensure_ascii=False,
                                separators=(",", ":"), newline="\n")
    return str(p)


def read_transitions(path: Path | str = TRANS_PATH) -> dict:
    p = Path(path)
    if not p.exists():
        return {}
    with p.open(encoding="utf-8") as fh:
        return json.load(fh)


# ---------------------------------------------------------------- PCA absorption
def correlation_inputs(p: RG.Panel, t: int):
    """The exact inputs of market_state._correlation: (corr matrix, names) or None."""
    if t < M.CORR_WINDOW:
        return None
    liq = RG.liquid_row(p, t)
    cand = np.nonzero(liq)[0]
    if cand.size < 30:
        return None
    with np.errstate(all="ignore"), warnings.catch_warnings():
        warnings.simplefilter("ignore")
        med = np.nanmedian(p.turn[t - M.CORR_WINDOW + 1: t + 1][:, cand], axis=0)
        order = cand[np.argsort(-med, kind="stable")][:M.TOP_N_CORR]
        seg = p.close[t - M.CORR_WINDOW: t + 1][:, order]
        lr = np.diff(np.log(seg), axis=0)
        keep = np.all(np.isfinite(lr), axis=0)
        lr = lr[:, keep]
        if lr.shape[1] < 30:
            return None
        corr = np.corrcoef(lr.T)
    names = np.array([str(s) for s in p.syms[order]], dtype=object)[keep]
    return corr, names


def pca_from_corr(corr: np.ndarray, names: np.ndarray, session: str) -> dict:
    """Eigen-decomposition row. mean_pairwise_20d is the mean finite upper-triangle value (market_state's value);
    zero-variance columns (non-finite correlation row) are dropped before eigh."""
    names = np.asarray(names, dtype=object)
    n_corr = int(corr.shape[0])
    iu = np.triu_indices(n_corr, 1)
    vals = corr[iu]
    vals = vals[np.isfinite(vals)]
    mean_corr = round(float(vals.mean()), 6) if vals.size else None
    # One constant-return name gives every column a NaN at that name's row. Use the diagonal to
    # identify the unusable name; testing every column would incorrectly discard the entire universe.
    ok = np.isfinite(np.diag(corr))
    if not ok.all():
        corr = corr[np.ix_(ok, ok)]
        names = names[ok]
    n = int(corr.shape[0])
    if n < 3:
        return {"session": session, "pc1_share": None, "pc2_share": None, "pc3_share": None,
                "n_names": n, "n_corr_names": n_corr, "eig_sum": None,
                "mean_pairwise_20d": mean_corr, "top_pc2": [],
                "reason": "fewer than 3 names after dropping non-finite correlation rows"}
    w, v = np.linalg.eigh(corr)
    total = float(w.sum())
    if not math.isfinite(total) or total <= 0:
        return {"session": session, "pc1_share": None, "pc2_share": None, "pc3_share": None,
                "n_names": n, "n_corr_names": n_corr, "eig_sum": _r(total),
                "mean_pairwise_20d": mean_corr, "top_pc2": [],
                "reason": "eigenvalue sum is not positive"}
    order = np.argsort(-np.abs(v[:, -2]), kind="stable")[:TOP_PC2]
    top = [{"symbol": str(names[j]), "loading": round(float(v[j, -2]), 6)} for j in order]
    return {
        "session": session,
        "pc1_share": round(float(w[-1]) / total, 6),
        "pc2_share": round(float(w[-2]) / total, 6),
        "pc3_share": round(float(w[-3]) / total, 6),
        "n_names": n,
        "n_corr_names": n_corr,
        "eig_sum": round(total, 6),
        "mean_pairwise_20d": mean_corr,
        "top_pc2": top,
    }


def pca_row(p: RG.Panel, t: int, session: str) -> dict:
    inp = correlation_inputs(p, t)
    if inp is None:
        return {"session": session, "pc1_share": None, "pc2_share": None, "pc3_share": None,
                "n_names": 0, "n_corr_names": 0, "eig_sum": None, "mean_pairwise_20d": None,
                "top_pc2": [], "reason": "fewer than 30 liquid names with complete 20-session returns"}
    return pca_from_corr(inp[0], inp[1], session)


def _panel_for(chunk_end: str, sessions: int) -> RG.Panel:
    frames = BR.window_frames(chunk_end, sessions=sessions)
    frames.pop("open", None)
    frames.pop("volume", None)
    etf = RG.etf_symbols()
    if etf is None:
        raise RG.RegimeInputError("NSE_ETF_list.csv missing or empty")
    panel = RG.panel(frames, upto=chunk_end, etf=etf, max_rows=None)
    del frames
    gc.collect()
    return panel


def compute_pca(start: Optional[str] = None, end: Optional[str] = None, chunk: int = PCA_CHUNK,
                history_path: Path | str = H.HISTORY_PATH) -> list:
    """One PCA row per bhav session in [start, end]; default start = first known router session."""
    sessions_h, states = load_state_series(history_path)
    if start is None:
        start = next(sessions_h[i] for i, s in enumerate(states) if s is not None)
    end = end or sessions_h[-1]
    sessions = H.bhav_sessions(start, end)
    if not sessions:
        raise RG.RegimeInputError(f"no bhav sessions in [{start}, {end}]")
    rows = []
    t0 = time.time()
    for a in range(0, len(sessions), chunk):
        part = sessions[a:a + chunk]
        panel = _panel_for(part[-1], sessions=chunk + PCA_LOOKBACK)
        pos = {d: i for i, d in enumerate(panel.dates)}
        for session in part:
            t = pos.get(session)
            if t is None:
                raise RG.RegimeInputError(f"session {session} is not in the loaded panel (ends {panel.dates[-1]})")
            rows.append(pca_row(panel, t, session))
        print(f"[regime_dynamics] pca chunk {part[0]}..{part[-1]} rows {len(rows)} "
              f"({time.time() - t0:.0f}s)", flush=True)
        del panel
        gc.collect()
    return rows


def write_pca(rows: list, path: Path | str = PCA_PATH) -> str:
    p = Path(path)
    p.parent.mkdir(parents=True, exist_ok=True)
    tmp = Path(f"{p}.{os.getpid()}.tmp")
    with tmp.open("w", encoding="utf-8", newline="\n") as fh:
        for row in sorted(rows, key=lambda r: r["session"]):
            fh.write(json.dumps(row, ensure_ascii=False, separators=(",", ":")) + "\n")
    atomic_io.replace_with_retry(str(tmp), str(p))
    return str(p)


def read_pca(path: Path | str = PCA_PATH) -> dict:
    p = Path(path)
    if not p.exists():
        return {}
    out = {}
    with p.open(encoding="utf-8") as fh:
        for line in fh:
            line = line.strip()
            if line:
                row = json.loads(line)
                out[str(row["session"])[:10]] = row
    return out


# ---------------------------------------------------------------- DATA_POLY_LAYER_2 (2026-11-08): as-of payload blocks for market_state.json
# Every block is as-of the session: it reads history rows dated <= session only. Constants below are registered UNTESTED
# (sync_registry_p2). Nothing here gates, sizes or ranks a call.
SNAPSHOT_DIR = ROOT / "design" / "data" / "market_state"   # per-session market_state payloads (router + phase), one file per session
MOOD_MIN_RUNS = 10                  # fewer completed runs of the current state -> duration is not_covered
ABS_FIXED_SYSTEMIC_PCT = 55.0       # author's fixed cut on pc1 share (percent): above = SYSTEMIC_LOCK (UNTESTED)
ABS_FIXED_MODERATE_PCT = 35.0       # 35..55 = MODERATE, below = DISPERSION (UNTESTED)
P2_REGISTRY = [
    ("mood_min_runs", "Mood duration: fewest completed runs of the current state before a duration is shown", MOOD_MIN_RUNS,
     "design/ux_overhaul/briefs/DATA_POLY_LAYER_2_2026-11-08.md deliverable 1"),
    ("mood_horizons", "Mood duration: persistence horizons (sessions)", list(HORIZONS),
     "design/research/REGIME_TRANSITION_TABLE / regime_dynamics.HORIZONS"),
    ("absorption_fixed_systemic_pct", "Absorption: fixed SYSTEMIC_LOCK cut on pc1 share (percent)", ABS_FIXED_SYSTEMIC_PCT,
     "design/research/POLYDOC_V2_AUTHOR_CODE2_RECONCILED_2026-11-08.md section 3.6"),
    ("absorption_fixed_moderate_pct", "Absorption: fixed MODERATE floor on pc1 share (percent)", ABS_FIXED_MODERATE_PCT,
     "design/research/POLYDOC_V2_AUTHOR_CODE2_RECONCILED_2026-11-08.md section 3.6"),
    ("absorption_tercile_rule", "Absorption: house terciles of the as-of pc1 history (1/3, 2/3 percentiles)", [100 / 3, 200 / 3],
     "regime_dynamics.transitions / PCA_ABSORPTION house rule (ledger 3.6)"),
]


def sync_registry_p2(path: Optional[str] = None) -> list:
    import registry as REG
    entries = [dict(id=fid, name=name, status="UNTESTED", role="display", fit_hook=None, source=src,
                    parameters=dict(value=val), evidence="Built, not tested; provisional constant. Display and context only; never a gate.",
                    notes_limitations="Shadow context. Fit from the teacher ledger before any use.")
               for fid, name, val, src in P2_REGISTRY]
    return REG.register(entries, path)


def _snapshot_states_after(last_hist: str, session: str, snap_dir=None) -> list:
    """(session, state) from per-session market_state payloads dated after the history's last row and <= session."""
    out = []
    d = Path(snap_dir) if snap_dir is not None else SNAPSHOT_DIR
    if not d.is_dir():
        return out
    for f in sorted(os.listdir(d)):
        if not f.endswith(".json"):
            continue
        s = f[:-5]
        if not (last_hist < s <= session):
            continue
        try:
            with (d / f).open(encoding="utf-8") as fh:
                doc = json.load(fh)
        except (OSError, ValueError):
            continue
        router = ((doc.get("router") or {}).get("state") or {}).get("value")
        phase = (doc.get("phase") or {}).get("value")
        out.append((s, state_of({"router": router, "phase": phase})))
    return out


def transitions_at(session: str, history_path=None, snap_dir=None) -> dict:
    """Mood duration as of `session`: the current router x phase state, its uninterrupted persistence after 5/10/20 sessions
    and its median completed run, from history rows dated <= session. A history gap is filled only from payloads dated after
    the history's last row, so a missing bhav session is never bridged silently."""
    hp = history_path or H.HISTORY_PATH
    try:
        sessions, states = load_state_series(hp)
    except FileNotFoundError as e:
        return dict(state=None, n_runs=None, p_holds=None, median_run_sessions=None, asof=session, not_covered=f"router history missing: {e}")
    pairs = [(s, st) for s, st in zip(sessions, states) if s <= session]
    last = sessions[-1]
    if session > last:
        pairs += _snapshot_states_after(last, session, snap_dir)
    if not pairs or pairs[-1][0] != session:
        return dict(state=None, n_runs=None, p_holds=None, median_run_sessions=None, asof=session,
                    not_covered="no router state recorded for this session")
    seq = [st for _, st in pairs]
    cur = seq[-1]
    if cur is None:
        return dict(state=None, n_runs=None, p_holds=None, median_run_sessions=None, asof=session,
                    not_covered="router state unmeasurable this session (warm-up or unknown input)")
    stats = run_stats(seq)
    n = int(stats.get(cur, {}).get("n_runs", 0))
    if n < MOOD_MIN_RUNS:
        return dict(state=cur, n_runs=n, p_holds=None, median_run_sessions=None, asof=session,
                    not_covered=f"fewer than {MOOD_MIN_RUNS} past runs of this state")
    series = hold_series(seq)
    p = {str(k): series["hold"][cur][k][-1] for k in HORIZONS}
    return dict(state=cur, n_runs=n, p_holds=p, median_run_sessions=stats[cur]["median"], asof=session)


def _pca_rows_upto(path, session: str) -> dict:
    rows = {}
    try:
        with Path(path).open(encoding="utf-8") as fh:
            for line in fh:
                line = line.strip()
                if line:
                    r = json.loads(line)
                    rows[str(r["session"])[:10]] = r
    except OSError:
        pass
    return rows


def _pca_single_live(session: str) -> dict:
    """One PCA row for `session` from a panel of PCA_LOOKBACK sessions (not the 300-session chunk). Never written to the history file."""
    panel = _panel_for(session, sessions=PCA_LOOKBACK)
    pos = {d: i for i, d in enumerate(panel.dates)}
    t = pos.get(session)
    if t is None:
        return dict(session=session, pc1_share=None, reason=f"session {session} not in the loaded panel")
    return pca_row(panel, t, session)


def absorption_at(session: str, pca_path=None) -> dict:
    """Herd behaviour as of `session`: pc1 share and mean pairwise correlation (20-session window), house tercile label of the
    as-of pc1 history, and the author's fixed bucket. History rows dated after `session` are never read."""
    rows = _pca_rows_upto(pca_path or PCA_PATH, session)
    live = False
    if session not in rows:
        try:
            rows[session] = _pca_single_live(session)
            live = True
        except Exception as e:  # noqa: BLE001 - the block goes null with the reason, never a default
            return dict(pc1_share_20d=None, mean_pairwise_corr_20d=None, tercile_label=None, fixed_bucket_label=None,
                        asof=session, not_covered=f"PCA row unavailable: {type(e).__name__}: {e}")
    cur = rows[session]
    if cur.get("pc1_share") is None:
        return dict(pc1_share_20d=None, mean_pairwise_corr_20d=None, tercile_label=None, fixed_bucket_label=None,
                    asof=session, not_covered=cur.get("reason") or "pc1 share unavailable")
    hist = sorted((s, r["pc1_share"] * 100.0) for s, r in rows.items() if s <= session and r.get("pc1_share") is not None)
    vals = [v for _, v in hist]
    q1, q2 = np.percentile(vals, [100 / 3, 200 / 3])
    x = cur["pc1_share"] * 100.0
    tercile = "low" if x <= q1 else ("high" if x > q2 else "mid")
    fixed = ("SYSTEMIC_LOCK" if x > ABS_FIXED_SYSTEMIC_PCT else
             "MODERATE" if x >= ABS_FIXED_MODERATE_PCT else "DISPERSION")
    return dict(pc1_share_20d=_r(cur["pc1_share"], 6), mean_pairwise_corr_20d=_r(cur.get("mean_pairwise_20d"), 6),
                tercile_label=tercile, fixed_bucket_label=fixed, tercile_cuts_pct=[_r(q1, 2), _r(q2, 2)],
                n_history=len(vals), live_row=live, asof=session)


# ---------------------------------------------------------------- entry point
def main(argv=None) -> int:
    import argparse
    atomic_io.configure_utf8_stdio()
    ap = argparse.ArgumentParser(description="Build the observable state transition table and PCA absorption history.")
    ap.add_argument("--transitions", action="store_true", help="build regime_transitions.json only")
    ap.add_argument("--pca", action="store_true", help="build pca_absorption_history.jsonl only")
    ap.add_argument("--start", default=None, help="PCA start session (default: first known router row)")
    ap.add_argument("--end", default=None, help="PCA end session (default: last history session)")
    ap.add_argument("--chunk", type=int, default=PCA_CHUNK)
    a = ap.parse_args(argv)
    do_all = not (a.transitions or a.pca)
    out = {}
    t0 = time.time()
    if do_all or a.transitions:
        t1 = time.time()
        obj = build_transitions()
        out["transitions"] = {"path": write_transitions(obj), "sessions": obj["n_sessions"],
                              "valid_sessions": obj["n_valid_sessions"],
                              "n_transitions": obj["full"]["n_transitions"],
                              "states": obj["states"], "seconds": round(time.time() - t1, 1)}
    if do_all or a.pca:
        t1 = time.time()
        rows = compute_pca(a.start, a.end, a.chunk)
        out["pca"] = {"path": write_pca(rows), "rows": len(rows),
                      "first": rows[0]["session"] if rows else None,
                      "last": rows[-1]["session"] if rows else None,
                      "seconds": round(time.time() - t1, 1)}
    out["seconds"] = round(time.time() - t0, 1)
    print(json.dumps(out, indent=1))
    return 0


if __name__ == "__main__":
    sys.exit(main())
