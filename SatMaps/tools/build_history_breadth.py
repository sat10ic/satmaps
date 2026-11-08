#!/usr/bin/env python3
"""tools/build_history_breadth.py — L2 (DATA-16Y): session-level breadth + regime over the full corpus.

WHAT THIS IS
    history/breadth_16y.parquet  — one row per session: the tool's own breadth series,
                                   replayed causally over the whole bhavcopy corpus.
    history/regime_16y.parquet   — the tool's own regime row per session (the as-built
                                   series for the snapshot era + the causal full-corpus
                                   replay), plus the pure causal replay in `*_fc`.

PROVENANCE — every definition is the tool's, ported (never invented):
    breadth series   build_theme_matrix.py:1216-1345   compute_breadth_and_regime
                     (adv/dec 1247-1248, up4/down4 1249-1250, netBreadth 1257,
                      ratio5/ratio10 1258-1259, above{10,20,50,200}dma 1262-1265,
                      newHighs/newLows 1267-1272, netNhNl 1273-1275,
                      up15in5/up25in20 1277-1282, medianReturn 1361)
    regime rule      build_theme_matrix.py:1351-1431   (raw threshold rule 1389,
                     flip-session search 1392-1403, substate call 1405-1412,
                     emitted fields 1414-1431)
    substate         unidesk/momentum/regime_v2.py:76  classify_substate (frozen thresholds,
                     imported from build_theme_matrix, never re-implemented)
    xp               manas_os/regime/xp.py:48          compute_xp (imported, never re-implemented)
    session list     build_theme_matrix.py:138         session_files / :103 content_date
                     (content-date census, `cm` preferred on collision)
    loader semantics build_theme_matrix.py:282-348     load_canonical_data (SERIES_KEEP +
                     PREV_CLOSE finite&>0 + CLOSE_PRICE finite; chg = round(100*(c/p-1), 2);
                     duplicate symbol in one file -> date_to_idx keeps the LAST row)
    vol_ratio        build_theme_matrix.py:1373-1387   constant-symbol-set turnover ratio
    adtv_total_inr   build_theme_matrix.py:3276-3286   the tool's per-symbol ADTV field
                     (median of the symbol's PREVIOUS 20 appearances, gated on >=21
                     appearances) summed over the session's symbols — the session total is
                     OURS (the tool has no session-level ADTV; the JS shows adtvCr only
                     per row, ui/js/heatmap.js:183, ui/js/breadth_flow.js:169) — units
                     normalized lacs->absolute INR here.
    breadth screen   ui/js/breadth_command.js:80-115  (RIDGE_KEYS / RATIO_KEYS / FMT_DP:
                     every published series is a 2-dp number; no extra arithmetic in the JS
                     beyond the display keys — the JS reads the builder's series verbatim)

UNITS (normalized per file, not per format — the plan's format assumption is WRONG):
    TURNOVER_LACS holds lacs in the `cm*` files and in the `sec_bhavdata_full_*` files
    from the 2021 switch on, but ABSOLUTE INR in the `sec_bhavdata_full_*` files before
    that (verified by the median ratio TURNOVER_LACS/(TTL_TRD_QNTY*CLOSE_PRICE): 1e-05
    vs 1.0). detect_unit() decides per file; `turnover_inr` is normalized, while
    vol_ratio — like the producer — sums the raw as-read values.

WINDOW LAW (why the era slice of regime_16y reproduces history/regime.parquet)
    The producer computes every series over the window it loaded: the last `needed`
    sessions of the corpus *as it existed at build time* (needed=253; the map build calls
    load_canonical_data(253) at :3041). All breadth series are causal, so a full-corpus
    replay reproduces the producer for any session whose loaded window was the corpus.
    The snapshot era's own rows were NOT built that way: the 16y backfill landed
    2026-08-31 (file mtimes), so the era rows written before it carry the era-only window
    (1..N sessions) and the rows written after it carry the full 253-session window.
    Measured, not assumed: 2026-03-09's stored row is exactly the producer's output for a
    1-session window (above50 None -> the 0.50 fallback -> 50.0, net_nhnl 0.0,
    vol_ratio 1.00, flip 2026-03-09), and 2026-09-15..09-18's stored vol_ratio
    (1.01/0.95/0.80/1.26) is the 253-session window's, not the era window's
    (1.02/0.96/0.81/1.27). era_replay() therefore computes BOTH candidate windows for
    every era session and keeps the one whose values equal the store's; `window_law`
    records the choice per row ("asbuilt_era" / "asbuilt_full253"). Pre-era sessions have
    no as-built row at all, so their primary columns carry the causal full-corpus replay
    ("causal_min253") — the same values as the `*_fc` block.

AS-OF LAW
    Every value at session t uses only sessions <= t (no forward look). Warm-up NaNs
    stay NaN. `xp` is a recursion over the assembled series, seeded 15.0/20.0 at the
    corpus start (the producer seeds at the window start; the corpus-start seeding is the
    16y store's law and is what the `[xp]` verify check re-derives).

CORPUS LAW
    Rows are the corpus's own sessions, in content-date order, never invented: the real
    46-day hole 2025-05-06..2025-06-19 (history/CENSUS_16Y.md §4) is two adjacent rows
    (2025-05-05 -> 2025-06-20) and every rolling window counts SESSIONS PRESENT, exactly
    as the producer's own session-indexed window does. A symbol that stopped trading
    drops out of the series (its presence counters decay) and re-enters on its next
    session; a symbol appearing twice in one file keeps its LAST row (date->idx law).

USAGE
    python3 -u tools/build_history_breadth.py --years 2010-2014
    python3 -u tools/build_history_breadth.py --assemble
    python3 -u tools/build_history_breadth.py --verify
"""
from __future__ import annotations

import argparse
import contextlib
import datetime as dt
import hashlib
import io
import json
import math
import re
import sys
import time
from collections import deque
from pathlib import Path

import numpy as np
import pandas as pd

HERE = Path(__file__).resolve().parent          # SatMaps/tools
SAT = HERE.parent                               # SatMaps
REPO = SAT.parent                               # koreanguy
BHAV = REPO / "data" / "bhavcopy"
HISTORY = SAT / "history"
SNAPSHOTS = HISTORY / "snapshots"
STORE_REGIME = HISTORY / "regime.parquet"
OUT_BREADTH = HISTORY / "breadth_16y.parquet"
OUT_REGIME = HISTORY / "regime_16y.parquet"
DEFAULT_PARTS = Path("C:/Users/satta/AppData/Local/Temp/satm16y/parts")
ERA_ACCEPT_FROM = "2026-03-09"
ERA_ACCEPT_TO = "2026-09-21"

sys.path.insert(0, str(SAT))
sys.path.insert(0, str(REPO))

import build_theme_matrix as BTM                                        # noqa: E402
from build_theme_matrix import classify_substate, compute_breadth_and_regime  # noqa: E402
from manas_os.regime.xp import compute_xp                                # noqa: E402

RING = 200              # per-symbol close history kept (>= the 200dma window)
ADTV_APPEAR = 20        # the tool's ADTV window: the symbol's previous 20 appearances
ADTV_MIN_APPEAR = 21    # build_theme_matrix.py:3276 gate (len(volumes) >= 21)
WIN253 = 253            # the producer's needed_sessions default (load_canonical_data)
WIN_NHNL = 126          # build_theme_matrix.py:1267 high/low window
NHNL_MINP = 60          # build_theme_matrix.py:1267 min_periods
SERIES_KEEP = {"EQ", "BE", "BZ"}
KEEP_COLS = ("SYMBOL", "SERIES", "CLOSE_PRICE", "PREV_CLOSE", "TTL_TRD_QNTY", "TURNOVER_LACS")
BREADTH_COLS = ["session", "universe", "adv", "dec", "unch", "up4", "down4", "net_breadth",
                "ratio5", "ratio10", "above10dma", "above20dma", "above50dma", "above200dma",
                "new_highs", "new_lows", "net_nhnl", "up15in5", "down15in5", "up25in20",
                "down25in20", "xp", "median_ret", "adtv_total_inr"]
INT_COLS = ["universe", "adv", "dec", "unch", "up4", "down4", "new_highs", "new_lows",
            "up15in5", "down15in5", "up25in20", "down25in20"]
FLOAT_COLS = ["net_breadth", "ratio5", "ratio10", "above10dma", "above20dma", "above50dma",
              "above200dma", "net_nhnl", "xp", "median_ret", "adtv_total_inr"]
PRIMARY_COLS = ["regime", "substate", "breadth_above50", "breadth_slope5", "net_nhnl",
                "vol_ratio", "flip_session", "sessions_since_flip"]
FC_COLS = ["regime_fc", "substate_fc", "breadth_above50_fc", "breadth_slope5_fc",
           "net_nhnl_fc", "vol_ratio_fc", "flip_session_fc", "sessions_since_flip_fc"]
REGIME_COLS = ["session"] + PRIMARY_COLS + ["window_sessions", "window_law"] + FC_COLS
ACCEPT_COLS = ["regime", "substate", "breadth_above50", "net_nhnl", "vol_ratio"]
ACCEPT_COLS_ALL = ACCEPT_COLS + ["breadth_slope5", "flip_session"]
STR_COLS = ("regime", "substate", "flip_session", "regime_fc", "substate_fc", "flip_session_fc")


def sha256_file(path: Path) -> str:
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def session_list() -> tuple[list, list[str]]:
    """BTM.session_files over the whole corpus, with its collision log captured.

    session_files (build_theme_matrix.py:138) is the tool's own session census: it reads
    DATE1 (content date) from every file, dedupes same-content-date generations preferring
    the official `cm*` bhavcopy, and cross-checks OHLCV before preferring. The warnings it
    prints are recorded (not hidden) and returned."""
    buf = io.StringIO()
    with contextlib.redirect_stderr(buf):
        sessions = BTM.session_files(99999)
    log = [ln for ln in buf.getvalue().splitlines() if "content-date collision" in ln]
    return sessions, log


# ── corpus read (load_canonical_data semantics, build_theme_matrix.py:297-348) ──
def detect_unit(df: pd.DataFrame, name: str) -> float:
    """1e5 when TURNOVER_LACS is in lacs, else 1.0 (absolute INR). Per-file, measured."""
    v = df["TTL_TRD_QNTY"].to_numpy(dtype=float) if "TTL_TRD_QNTY" in df else np.zeros(len(df))
    t = df["TURNOVER_LACS"].to_numpy(dtype=float) if "TURNOVER_LACS" in df else np.zeros(len(df))
    p = df["CLOSE_PRICE"].to_numpy(dtype=float)
    ok = np.isfinite(v) & np.isfinite(t) & np.isfinite(p) & (v > 0) & (p > 0) & (t > 0)
    if int(ok.sum()) >= 20:
        ratio = float(np.median(t[ok] / (v[ok] * p[ok])))
        return 1e5 if ratio < 0.01 else 1.0
    if name.startswith("cm"):
        return 1e5                                    # classic bhavcopy: lacs
    m = re.search(r"(\d{4})", name)
    year = int(m.group(1)) if m else 9999
    return 1e5 if year >= 2021 else 1.0               # sec format: INR until the 2021 switch


def read_session(path: Path):
    """(syms, close, chg, turn_raw, turn_inr) for one session file, or None when the
    producer's loader would skip it. Same filters, same rounding as load_canonical_data."""
    try:
        df = pd.read_csv(path, encoding="utf-8-sig", usecols=lambda c: str(c).strip() in KEEP_COLS)
    except Exception as exc:                                   # pragma: no cover
        print(f"[warn] read {path.name}: {exc}", file=sys.stderr)
        return None
    df.columns = [str(c).strip() for c in df.columns]
    if not {"SYMBOL", "SERIES", "CLOSE_PRICE", "PREV_CLOSE"} <= set(df.columns):
        return None                                            # :304 refuses the file
    for c in ("TTL_TRD_QNTY", "TURNOVER_LACS"):
        if c not in df.columns:
            df[c] = np.nan
    df = df[df["SERIES"].astype(str).str.strip().isin(SERIES_KEEP)]           # :306
    for c in ("PREV_CLOSE", "CLOSE_PRICE", "TTL_TRD_QNTY", "TURNOVER_LACS"):
        df[c] = pd.to_numeric(df[c], errors="coerce")                          # :307-309
    df = df[df["PREV_CLOSE"].notna() & (df["PREV_CLOSE"] > 0) & df["CLOSE_PRICE"].notna()]  # :311
    if df.empty:
        return None
    unit = detect_unit(df, path.name)
    syms = df["SYMBOL"].astype(str).str.strip().str.upper().to_numpy()
    close = df["CLOSE_PRICE"].to_numpy(dtype=float)
    prev = df["PREV_CLOSE"].to_numpy(dtype=float)
    raw = np.nan_to_num(df["TURNOVER_LACS"].to_numpy(dtype=float), nan=0.0)     # :320
    # duplicate symbol in one session: the producer's date->idx map keeps the LAST row
    last = {}
    for i, s in enumerate(syms):
        last[s] = i
    keep = sorted(last.values())
    syms = syms[keep]
    close = close[keep]
    prev = prev[keep]
    raw = raw[keep]
    chg = np.array([round(100.0 * (c / p - 1.0), 2) for c, p in zip(close, prev)], dtype=float)  # :324
    return syms, close, chg, raw, raw * unit


class BreadthState:
    """Causal rolling state over sessions, indexed by symbol column.

    sum_w holds the exact sum of the last w sessions' closes (0 where the symbol did
    not trade) — updated for every symbol every session so a gap can never leave a
    stale term behind (the mean is only consumed when streak >= w, i.e. when the last
    w sessions are all present, so it equals the producer's rolling(w).mean()).
    turn_app is an appearance-axis register of normalized turnover (slot 0 = the current
    appearance, 1..20 = the previous twenty) — the tool's ADTV axis (:3284-3286)."""

    def __init__(self, cap: int = 8192):
        self.cap = cap
        self.n = 0
        self.col: dict[str, int] = {}
        self.names: list[str] = []
        self.close_ring = np.full((RING, cap), np.nan)
        self.turn_app = np.zeros((ADTV_MIN_APPEAR, cap))
        self.pres253 = np.zeros((WIN253, cap), dtype=bool)
        self.pres126 = np.zeros((WIN_NHNL, cap), dtype=bool)
        self.cnt253 = np.zeros(cap, dtype=np.int64)
        self.cnt126 = np.zeros(cap, dtype=np.int64)
        self.n_app = np.zeros(cap, dtype=np.int64)
        self.streak = np.zeros(cap, dtype=np.int64)
        self.last25 = np.zeros((cap, 25))
        self.sum_w = {w: np.zeros(cap) for w in (10, 20, 50, 200)}
        self.cur = np.zeros(cap)
        self.order = np.empty(0, dtype=np.int64)
        self.order_dirty = True
        self.ud_hist: deque = deque(maxlen=10)

    def _grow(self, need: int) -> None:
        if need <= self.cap:
            return
        cap = self.cap
        while cap < need:
            cap *= 2
        pad = cap - self.cap
        self.close_ring = np.pad(self.close_ring, ((0, 0), (0, pad)), constant_values=np.nan)
        self.turn_app = np.pad(self.turn_app, ((0, 0), (0, pad)), constant_values=0.0)
        self.pres253 = np.pad(self.pres253, ((0, 0), (0, pad)), constant_values=False)
        self.pres126 = np.pad(self.pres126, ((0, 0), (0, pad)), constant_values=False)
        for name in ("cnt253", "cnt126", "n_app", "streak", "cur"):
            setattr(self, name, np.pad(getattr(self, name), (0, pad), constant_values=0))
        self.last25 = np.pad(self.last25, ((0, pad), (0, 0)), constant_values=0.0)
        for w in self.sum_w:
            self.sum_w[w] = np.pad(self.sum_w[w], (0, pad), constant_values=0.0)
        self.cap = cap

    def _col(self, sym: str) -> int:
        c = self.col.get(sym)
        if c is None:
            self._grow(self.n + 1)
            c = self.n
            self.col[sym] = c
            self.names.append(sym)
            self.n += 1
            self.order_dirty = True
        return c

    def _sorted_cols(self) -> np.ndarray:
        if self.order_dirty:
            self.order = np.array(sorted(range(self.n), key=lambda i: self.names[i]), dtype=np.int64)
            self.order_dirty = False
        return self.order

    def _exact_mean(self, w: int, r: int, col: int) -> float:
        """Correctly-rounded mean of the last w sessions (streak >= w is caller-checked)."""
        rows = (r - np.arange(w)) % RING                # sessions k, k-1, ... k-w+1
        return math.fsum(self.close_ring[rows, col].tolist()) / float(w)

    def process(self, k: int, day: dt.date, rec) -> dict:
        """One session. `rec` is read_session()'s tuple or None (no data)."""
        if rec is None:
            syms = np.empty(0, dtype=object)
            close = np.empty(0)
            chg = np.empty(0)
            raw = np.empty(0)
            inr = np.empty(0)
        else:
            syms, close, chg, raw, inr = rec
        n = len(syms)
        cols = np.empty(n, dtype=np.int64)
        for i, s in enumerate(syms):
            cols[i] = self._col(s)
        r = k % RING
        # leaving values for the rolling sums, read BEFORE the ring row is rewritten
        leaving = {w: np.nan_to_num(self.close_ring[(r - w) % RING, :]) for w in self.sum_w}
        self.close_ring[r, :] = np.nan
        self.close_ring[r, cols] = close
        # presence rings + counts (the producer's window membership)
        stale = self.pres253[k % WIN253, :].copy()
        self.pres253[k % WIN253, :] = False
        self.pres253[k % WIN253, cols] = True
        self.cnt253[stale] -= 1
        self.cnt253[cols] += 1
        stale = self.pres126[k % WIN_NHNL, :].copy()
        self.pres126[k % WIN_NHNL, :] = False
        self.pres126[k % WIN_NHNL, cols] = True
        self.cnt126[stale] -= 1
        self.cnt126[cols] += 1
        present = np.zeros(self.cap, dtype=bool)
        present[cols] = True
        self.streak = np.where(present, self.streak + 1, 0)
        # rolling sums (exact: sum of the last w sessions, 0 where absent)
        self.cur[:] = 0.0
        self.cur[cols] = close
        for w, sw in self.sum_w.items():
            sw += self.cur - leaving[w]
        # appearance-axis registers: 25-session turnover (vol_ratio) + 21-appearance ADTV
        self.last25[cols, 1:] = self.last25[cols, :-1]
        self.last25[cols, 0] = raw
        self.turn_app[:, cols] = np.roll(self.turn_app[:, cols], 1, axis=0)
        self.turn_app[0, cols] = inr
        self.n_app[cols] += 1
        return self.aggregate(k, day, cols, close, chg, n, r)

    def aggregate(self, k: int, day: dt.date, cols, close, chg, n, r) -> dict:
        universe = n
        adv = int(np.count_nonzero(chg > 0.0))
        dec = int(np.count_nonzero(chg < 0.0))
        unch = universe - adv - dec
        up4 = int(np.count_nonzero(chg >= 4.0))
        down4 = int(np.count_nonzero(chg <= -4.0))
        net_breadth = round(100.0 * (adv - dec) / universe, 2) if universe else None
        median_ret = round(float(np.median(chg)), 2) if universe else None

        streak_c = self.streak[cols]
        above: dict[int, float | None] = {}
        for w in (10, 20, 50, 200):
            ok = streak_c >= w
            cnt_ok = int(np.count_nonzero(ok))
            if cnt_ok == 0:
                above[w] = None
                continue
            mean = self.sum_w[w][cols] / float(w)
            flag = ok & (close > mean)
            # float-order guard: the producer's rolling(w).mean() is a compensated
            # (Kahan) rolling sum, so a symbol whose close sits within ~1 ulp of the
            # mean can land on the other side of `>` with an incremental sum. Re-decide
            # exactly those symbols on the correctly-rounded sum (math.fsum), which is
            # what the compensated rolling mean reproduces.
            delta = np.abs(close - mean)
            borderline = np.flatnonzero(ok & (delta <= 1e-9 * (np.abs(close) + np.abs(mean) + 1.0)))
            for c in borderline:
                flag[c] = close[c] > self._exact_mean(w, r, int(cols[c]))
            above[w] = round(100.0 * int(np.count_nonzero(flag)) / cnt_ok, 2)

        # new highs / lows: rolling(min(126, n_days), min_periods=min(60, n_days)) (:1267)
        span = min(WIN_NHNL, k + 1)
        minp = min(NHNL_MINP, k + 1)
        if universe:
            rows = (r - np.arange(WIN_NHNL)) % RING                       # sessions k, k-1, ... k-125
            blk = self.close_ring[rows][:, cols]                          # (126, T)
            m = np.minimum(self.cnt126[cols], span)
            ok = m >= minp
            finite = np.isfinite(blk)
            # the entries inside the window are the m most recent ones (newest first)
            inside = finite & (finite.cumsum(axis=0) <= m[None, :])
            hi = np.where(inside, blk, -np.inf).max(axis=0)
            lo = np.where(inside, blk, np.inf).min(axis=0)
            hi = np.where(ok, hi, np.nan)
            lo = np.where(ok, lo, np.nan)
            nh = int(np.count_nonzero((close >= hi) & ok))
            nl = int(np.count_nonzero((close <= lo) & ok))
        else:
            nh = nl = 0
        nh_pct = 100.0 * nh / universe if universe else None
        nl_pct = 100.0 * nl / universe if universe else None
        net_nhnl = round(nh_pct - nl_pct, 2) if universe else None

        # 5/20-session returns (:1277-1282) — the close exactly w sessions back. The
        # producer needs only that the symbol traded at BOTH t and t-w (shift(w) notna),
        # not a run of w consecutive sessions.
        def ret(w: int) -> np.ndarray:
            if universe == 0:
                return np.empty(0)
            base = self.close_ring[(r - w) % RING, cols]
            out = (close / base - 1.0) * 100.0
            return np.where(np.isfinite(base) & (base > 0), out, np.nan)

        ret5, ret20 = ret(5), ret(20)
        up15in5 = int(np.count_nonzero(ret5 >= 15.0))
        down15in5 = int(np.count_nonzero(ret5 <= -15.0))
        up25in20 = int(np.count_nonzero(ret20 >= 25.0))
        down25in20 = int(np.count_nonzero(ret20 <= -25.0))

        # ratio5 / ratio10 — rolling sums of the 4%+ up / 4%+ down counts (:1258-1259)
        self.ud_hist.append((up4, down4))
        ratio5 = ratio10 = None
        if len(self.ud_hist) >= 5:
            w5 = list(self.ud_hist)[-5:]
            up5 = float(sum(x for x, _ in w5))
            dn5 = float(sum(y for _, y in w5))
            ratio5 = round(up5 / dn5, 2) if dn5 != 0.0 else None
        if len(self.ud_hist) >= 10:
            w10 = list(self.ud_hist)[-10:]
            up10 = float(sum(x for x, _ in w10))
            dn10 = float(sum(y for _, y in w10))
            ratio10 = round(up10 / dn10, 2) if dn10 != 0.0 else None

        # ADTV total: the tool's per-symbol ADTV field (:3276-3286) summed over the
        # session's symbols — median of the symbol's previous 20 appearances, gated on
        # >= 21 appearances, in absolute INR (the tool publishes the same number in
        # crores per row). The session total is ours (documented in the header).
        adtv_total = None
        if universe:
            elig = self.n_app[cols] >= ADTV_MIN_APPEAR
            if bool(np.any(elig)):
                med = np.median(self.turn_app[1:, cols[elig]], axis=0)
                adtv_total = float(np.sum(med))

        row = {
            "session": day.isoformat(), "universe": universe,
            "adv": adv, "dec": dec, "unch": unch, "up4": up4, "down4": down4,
            "net_breadth": net_breadth,
            "ratio5": ratio5, "ratio10": ratio10,
            "above10dma": above[10], "above20dma": above[20],
            "above50dma": above[50], "above200dma": above[200],
            "new_highs": nh, "new_lows": nl, "net_nhnl": net_nhnl,
            "up15in5": up15in5, "down15in5": down15in5,
            "up25in20": up25in20, "down25in20": down25in20,
            "xp": None, "median_ret": median_ret,
            "adtv_total_inr": None if adtv_total is None else round(adtv_total, 2),
        }
        return row

    def vol_ratio(self, k: int) -> float:
        """build_theme_matrix.py:1373-1387 — the last-25-session constant-symbol set.

        The producer takes every symbol whose turnover list in the loaded window has at
        least w_vol entries and reads each one's own appearance-axis tail
        (`turnovers[-w_vol + k]`); the presence count over the last 253 sessions is the
        same set (a symbol's ring holds exactly its appearances in that window), and
        `last25` is that same appearance axis."""
        n_days = min(WIN253, k + 1)
        w_vol = min(25, n_days)
        if w_vol <= 1:
            return 1.0
        order = self._sorted_cols()
        const = order[self.cnt253[order] >= w_vol]
        if len(const) == 0:
            return 1.0
        blk = self.last25[const][:, ::-1]                                 # [25th-newest ... newest]
        daily = blk[:, 25 - w_vol:].sum(axis=0)                           # producer's turnovers_daily[k]
        baseline = float(daily[:-1].sum()) / (len(daily) - 1)
        return float(daily[-1]) / baseline if baseline > 0 else 1.0


def load_window(sessions: list[tuple[dt.date, Path]]):
    """load_canonical_data over an explicit session slice (for spot checks / era replay)."""
    dates = [d for d, _ in sessions]
    data: dict[str, dict] = {}
    for day, path in sessions:
        rec = read_session(path)
        if rec is None:
            continue
        syms, close, chg, raw, inr = rec
        for i, sym in enumerate(syms):
            s = data.get(sym)
            if s is None:
                s = data[sym] = {"closes": [], "changes": [], "turnovers": [],
                                 "turnovers_inr": [], "dates": []}
            s["closes"].append(float(close[i]))
            s["changes"].append(float(chg[i]))
            s["turnovers"].append(float(raw[i]))
            s["turnovers_inr"].append(float(inr[i]))
            s["dates"].append(day)
    return dates, data


def regime_from_series(a50_hist, net_nhnl, vol_ratio):
    """build_theme_matrix.py:1351-1431, verbatim rule (a50_hist = [(date, above50%), ...])."""
    curr = a50_hist[-1][1]
    curr_val = curr / 100.0 if curr is not None else 0.50
    past = a50_hist[-6][1] if len(a50_hist) >= 6 else curr
    slope_5d = (curr - past) / 100.0 if (curr is not None and past is not None) else 0.0
    slope_pp = round(slope_5d * 100.0, 1)
    nhnl_ratio = net_nhnl / 100.0 if net_nhnl is not None else 0.0
    top = "BULL" if curr_val >= 0.60 else ("BEAR" if curr_val <= 0.40 else "CHOP")
    regs = ["BULL" if (v is not None and v >= 60.0) else ("BEAR" if (v is not None and v <= 40.0) else "CHOP")
            for _, v in a50_hist]
    flip_idx = 0
    for k in range(len(regs) - 2, -1, -1):
        if regs[k] != top:
            flip_idx = k + 1
            break
    sessions_since_flip = len(regs) - 1 - flip_idx
    sub, _ = classify_substate(regime=top, slope=slope_5d, nhnl=nhnl_ratio,
                               volume_ratio=vol_ratio, sessions_since_flip=sessions_since_flip,
                               last_flip_to=top)
    return {
        "regime": top, "substate": sub,
        "breadth_above50": round(curr_val * 100, 1),
        "breadth_slope5": slope_pp,
        "net_nhnl": round(nhnl_ratio * 100, 1),
        "vol_ratio": round(vol_ratio, 2),
        "flip_session": a50_hist[flip_idx][0].isoformat(),
        "sessions_since_flip": sessions_since_flip,
    }


def run_pass(years: set[int], parts_dir: Path, limit: int | None = None,
             dump_day: str | None = None, dump_dir: str | None = None) -> dict:
    t0 = time.time()
    sessions, collisions = session_list()
    if limit:
        sessions = sessions[:limit]
    sel = [i for i, (d, _) in enumerate(sessions) if d.year in years]
    if not sel:
        raise SystemExit(f"no sessions for years {sorted(years)}")
    first, last = sel[0], sel[-1]
    warm = max(0, first - WIN253)
    print(f"[pass] corpus {len(sessions)} sessions {sessions[0][0]}..{sessions[-1][0]} "
          f"({len(collisions)} content-date collisions resolved by the tool's own rule)")
    print(f"[pass] emit {len(sel)} sessions {sessions[first][0]}..{sessions[last][0]} "
          f"(warm-up from index {warm}, {first - warm} sessions)")
    state = BreadthState()
    a50_hist: deque = deque(maxlen=WIN253)
    b_rows, r_rows = [], []
    for k in range(warm, last + 1):
        day, path = sessions[k]
        rec = read_session(path)
        row = state.process(k, day, rec)
        vol_raw = state.vol_ratio(k)
        a50_hist.append((day, row["above50dma"]))
        if dump_day and day.isoformat() == dump_day:
            Path(dump_dir).mkdir(parents=True, exist_ok=True)
            cols = np.array([state.col[s] for s in rec[0]], dtype=np.int64)
            pd.DataFrame({
                "sym": rec[0], "close": rec[1], "streak": state.streak[cols],
                "cnt126": state.cnt126[cols], "cnt253": state.cnt253[cols],
                "mean10": state.sum_w[10][cols] / 10.0, "mean20": state.sum_w[20][cols] / 20.0,
                "mean50": state.sum_w[50][cols] / 50.0, "mean200": state.sum_w[200][cols] / 200.0,
            }).to_parquet(Path(dump_dir) / f"state_{day.isoformat()}.parquet", engine="pyarrow", index=False)
            print(f"  [dump] state_{day.isoformat()}.parquet ({len(rec[0])} symbols)")
        if k < first:
            continue
        reg = regime_from_series(a50_hist, row["net_nhnl"], vol_raw)
        b_rows.append(row)
        r_rows.append({"session": row["session"], **reg,
                       "window_sessions": min(WIN253, k + 1), "window_law": "causal_min253"})
        if (k - first) % 250 == 0:
            print(f"  [{time.time() - t0:6.1f}s] {day} universe={row['universe']} "
                  f"above50={row['above50dma']} regime={reg['regime']}", flush=True)
    b_df = pd.DataFrame(b_rows)
    r_df = pd.DataFrame(r_rows)
    tag = f"{min(years)}-{max(years)}"
    parts_dir.mkdir(parents=True, exist_ok=True)
    bp = parts_dir / f"breadth_{tag}.parquet"
    rp = parts_dir / f"regime_{tag}.parquet"
    b_df.to_parquet(bp, engine="pyarrow", index=False)
    r_df.to_parquet(rp, engine="pyarrow", index=False)
    meta = {"tag": tag, "years": sorted(years), "sessions": len(b_rows),
            "first": b_rows[0]["session"], "last": b_rows[-1]["session"],
            "breadth_sha256": sha256_file(bp), "regime_sha256": sha256_file(rp),
            "elapsed_s": round(time.time() - t0, 1), "collisions": collisions}
    (parts_dir / f"meta_{tag}.json").write_text(json.dumps(meta, indent=1), encoding="utf-8")
    print(f"[pass] {len(b_rows)} rows -> {bp.name} sha256={meta['breadth_sha256'][:16]}  "
          f"regime sha256={meta['regime_sha256'][:16]}  ({meta['elapsed_s']}s)")
    return meta


def era_start() -> dt.date:
    """First session of the snapshot store — the corpus epoch the era rows were built on."""
    files = sorted(SNAPSHOTS.glob("*.parquet"))
    if not files:
        return dt.date(2026, 3, 9)
    return dt.date.fromisoformat(files[0].stem[:10])


def _reg_row(day: dt.date, reg: dict, n_window: int, law: str) -> dict:
    return {"session": day.isoformat(), "regime": reg["regime"], "substate": reg["substate"],
            "breadth_above50": reg["breadthAbove50dma"], "breadth_slope5": reg["breadthSlope5d"],
            "net_nhnl": reg["netNhnlRatio"], "vol_ratio": reg["volumeRatio"],
            "flip_session": reg["flipSession"], "sessions_since_flip": reg["sessionsSinceFlip"],
            "window_sessions": n_window, "window_law": law}


def _same_str(a, b) -> bool:
    a = None if (a is None or (isinstance(a, float) and np.isnan(a))) else str(a)
    b = None if (b is None or (isinstance(b, float) and np.isnan(b))) else str(b)
    return a == b


def _store_mismatches(row: dict, srow) -> int:
    n = 0
    for c in ACCEPT_COLS_ALL:
        if c in STR_COLS:
            if not _same_str(row[c], srow[c]):
                n += 1
        else:
            a, b = row[c], srow[c]
            if (a is None) != (b is None) or (a is not None and abs(float(a) - float(b)) > 1e-9):
                n += 1
    return n


def _prefix(data: dict, day: dt.date) -> dict:
    out = {}
    for sym, s in data.items():
        keep = [j for j in range(len(s["dates"])) if s["dates"][j] <= day]
        if not keep:
            continue
        out[sym] = {k: [s[k][j] for j in keep] for k in ("closes", "changes", "turnovers", "dates")}
    return out


def era_replay(store: pd.DataFrame | None = None) -> pd.DataFrame:
    """The store's own producer re-run per era session: compute_breadth_and_regime over
    the window the daily build actually had.

    Window law (reconstructed from the store's own rows — see the module header): through
    2026-09-14 the build's corpus began at the era start (2026-03-09), so the era-window
    replay reproduces those rows; the rows written after the 2026-08-31 backfill carry the
    full 253-session window. Both candidate windows are computed for every era session and
    the one that equals the store is kept; window_law records which."""
    sessions, _ = session_list()
    e0 = era_start()
    era = [(d, p) for d, p in sessions if d >= e0]
    dates, data = load_window(era)
    out = []
    for i, day in enumerate(dates):
        sub_dates = dates[: i + 1]
        _, reg = compute_breadth_and_regime(sub_dates, _prefix(data, day))
        out.append(_reg_row(day, reg, len(sub_dates), "asbuilt_era"))
    df = pd.DataFrame(out)
    if store is None:
        return df
    s = store.set_index("session")
    switched, unmatched = [], []
    for r in range(len(df)):
        sess = df.at[r, "session"]
        if sess not in s.index:
            continue
        m_era = _store_mismatches(df.loc[r].to_dict(), s.loc[sess])
        if m_era == 0:
            continue
        k = next(j for j, (d, _) in enumerate(sessions) if d.isoformat() == sess)
        win = sessions[max(0, k - (WIN253 - 1)): k + 1]
        wdates, wdata = load_window(win)
        _, reg = compute_breadth_and_regime(wdates, wdata)
        alt = _reg_row(dt.date.fromisoformat(sess), reg, len(wdates), "asbuilt_full253")
        m_full = _store_mismatches(alt, s.loc[sess])
        if m_full < m_era:
            for c in PRIMARY_COLS + ["window_sessions", "window_law"]:
                df.at[r, c] = alt[c]
            switched.append((sess, m_era, m_full))
        elif m_era:
            unmatched.append((sess, m_era, m_full))
    print(f"[era] replay {len(df)} era rows; {len(switched)} switched to the 253-session window "
          f"(era-window mismatches -> full-window): "
          + (", ".join(f"{s}({a}->{b})" for s, a, b in switched) if switched else "none"))
    if unmatched:
        print(f"[era] WARNING {len(unmatched)} row(s) matched by NEITHER window: {unmatched}")
    return df


def _load_parts(parts_dir: Path) -> tuple[pd.DataFrame, pd.DataFrame]:
    metas = sorted(parts_dir.glob("meta_*.json"))
    if not metas:
        raise SystemExit(f"no parts in {parts_dir}")
    bs, rs = [], []
    for m in metas:
        meta = json.loads(m.read_text(encoding="utf-8"))
        tag = meta["tag"]
        bs.append(pd.read_parquet(parts_dir / f"breadth_{tag}.parquet"))
        rs.append(pd.read_parquet(parts_dir / f"regime_{tag}.parquet"))
    b = pd.concat(bs, ignore_index=True).drop_duplicates("session", keep="last")
    r = pd.concat(rs, ignore_index=True).drop_duplicates("session", keep="last")
    b = b.sort_values("session").reset_index(drop=True)
    r = r.sort_values("session").reset_index(drop=True)
    return b, r


def assemble(parts_dir: Path, do_era: bool = True) -> tuple[pd.DataFrame, pd.DataFrame]:
    b, r = _load_parts(parts_dir)
    # xp: the producer's recursion over the assembled series (build_theme_matrix.py:1289-1303)
    xp_prev, z_prev = 15.0, 20.0
    xps = []
    for row in b.itertuples(index=False):
        if row.up4 is None or row.down4 is None or row.above10dma is None or row.above20dma is None:
            xps.append(None)
            continue
        xp_prev, z_prev = compute_xp(float(row.up4), float(row.down4), float(row.above10dma),
                                     float(row.above20dma), xp_prev, z_prev)
        xps.append(round(float(xp_prev), 2))
    b["xp"] = xps
    b = b[BREADTH_COLS]
    # regime: the causal full-corpus replay in *_fc; the as-built series in the primary block
    r = r.rename(columns={c: c + "_fc" for c in PRIMARY_COLS})
    if do_era:
        era = era_replay(store=pd.read_parquet(STORE_REGIME) if STORE_REGIME.exists() else None)
        r = r.drop(columns=PRIMARY_COLS + ["window_sessions", "window_law"], errors="ignore")
        r = r.merge(era, on="session", how="left")
        # pre-era sessions have no as-built row: the primary block carries the causal replay
        for c in PRIMARY_COLS:
            r[c] = r[c].where(r[c].notna(), r[c + "_fc"])
        pos = {s: i for i, s in enumerate(b["session"])}
        r["window_sessions"] = r["window_sessions"].where(
            r["window_sessions"].notna(),
            r["session"].map(lambda s: min(WIN253, pos[s] + 1)).astype(float))
        r["window_law"] = r["window_law"].where(r["window_law"].notna(), "causal_min253")
    else:
        r = r.rename(columns={c: c[:-3] for c in r.columns if c.endswith("_fc")})
    for c in STR_COLS:
        if c in r.columns:
            r[c] = r[c].where(r[c].notna(), None)
    r = r[REGIME_COLS].sort_values("session").reset_index(drop=True)
    return b, r


def write_stores(b: pd.DataFrame, r: pd.DataFrame) -> None:
    for c in INT_COLS:
        b[c] = pd.array(b[c], dtype="Int32")
    for c in FLOAT_COLS:
        b[c] = pd.to_numeric(b[c], errors="coerce").astype("float64")
    b.to_parquet(OUT_BREADTH, engine="pyarrow", index=False)
    r.to_parquet(OUT_REGIME, engine="pyarrow", index=False)


def report(b: pd.DataFrame, r: pd.DataFrame) -> None:
    print(f"[store] breadth_16y {b.shape}  {b['session'].iloc[0]}..{b['session'].iloc[-1]}")
    yrs = b["session"].str.slice(0, 4)
    counts = yrs.value_counts().sort_index()
    print("[store] per-year sessions: " + " ".join(f"{y}:{n}" for y, n in counts.items()))
    print(f"[store] regime_16y {r.shape}  laws={dict(r['window_law'].value_counts())}")
    print(f"[store] breadth_16y sha256 {sha256_file(OUT_BREADTH)}")
    print(f"[store] regime_16y  sha256 {sha256_file(OUT_REGIME)}")


def _accept(store: pd.DataFrame, r: pd.DataFrame) -> tuple[int, dict]:
    """The hard acceptance: the era slice of regime_16y vs history/regime.parquet.

    HARD window = the task's 2026-03-09..2026-09-21 (every shared column, every session
    the store knows). Rows of the store outside that window are reported separately."""
    st = store.copy()
    st["session"] = st["session"].astype(str).str.slice(0, 10)
    hard = st[(st["session"] >= ERA_ACCEPT_FROM) & (st["session"] <= ERA_ACCEPT_TO)]
    bonus = st[~st["session"].isin(hard["session"])]
    mismatches: dict[str, int] = {}
    rows_bad = 0
    for label, part in (("HARD", hard), ("BONUS", bonus)):
        if part.empty:
            print(f"[accept] {label}: no store rows")
            continue
        merged = part.merge(r, on="session", how="left", suffixes=("_store", ""))
        missing = int(merged["regime"].isna().sum())
        print(f"[accept] {label} window {part['session'].iloc[0]}..{part['session'].iloc[-1]}: "
              f"{len(part)} store rows, {len(merged)} joined, {missing} absent from regime_16y")
        bad_here = 0
        for c in ACCEPT_COLS_ALL:
            sc, mc = c + "_store", c
            if c in STR_COLS:
                diff = merged[sc].astype(str) != merged[mc].astype(str)
            else:
                a = pd.to_numeric(merged[sc], errors="coerce")
                b = pd.to_numeric(merged[mc], errors="coerce")
                diff = ~np.isclose(a, b, rtol=0, atol=1e-9) & ~(a.isna() & b.isna())
            n = int(diff.sum())
            if label == "HARD":
                mismatches[c] = n
            bad_here += n
            for row in merged[diff].itertuples(index=False):
                print(f"  [{label}-MISMATCH] {getattr(row, 'session')} {c}: "
                      f"store={getattr(row, sc)} built={getattr(row, mc)}")
        if label == "HARD":
            rows_bad = bad_here
        else:
            print(f"[accept] BONUS rows (outside the acceptance window) diffs: {bad_here}")
    return rows_bad, mismatches


def verify(parts_dir: Path, n_spot: int = 5, seed: int = 1609) -> int:
    b = pd.read_parquet(OUT_BREADTH)
    r = pd.read_parquet(OUT_REGIME)
    report(b, r)
    ok = True

    # ── 1. ACCEPTANCE: the era slice must equal history/regime.parquet ──
    store = pd.read_parquet(STORE_REGIME)
    bad_rows, bad = _accept(store, r)
    hard = {c: bad[c] for c in ACCEPT_COLS}
    print(f"[accept] HARD columns {hard}  ->  {'PASS' if sum(hard.values()) == 0 else 'FAIL'}")
    print(f"[accept] bonus columns breadth_slope5={bad['breadth_slope5']} flip_session={bad['flip_session']}")
    ok &= sum(hard.values()) == 0

    # ── 2. xp chain: recomputed from the stored rows, independent of the writer ──
    xp_prev, z_prev = 15.0, 20.0
    recomp, bad_xp = [], 0
    for row in b.itertuples(index=False):
        if row.up4 is None or row.down4 is None or row.above10dma is None or row.above20dma is None:
            recomp.append(None)
            continue
        xp_prev, z_prev = compute_xp(float(row.up4), float(row.down4), float(row.above10dma),
                                     float(row.above20dma), xp_prev, z_prev)
        recomp.append(round(float(xp_prev), 2))
    for gv, v in zip(b["xp"].tolist(), recomp):
        if (gv is None) != (v is None) or (gv is not None and float(gv) != float(v)):
            bad_xp += 1
    print(f"[xp] chain recomputed from stored up4/down4/above10/above20: {bad_xp} row diffs")
    ok &= bad_xp == 0

    # ── 3. spot checks: the tool's own compute_breadth_and_regime on 253-session windows ──
    rng = np.random.default_rng(seed)
    sessions, _ = session_list()
    picks = sorted(rng.choice(np.arange(WIN253 + 5, len(sessions) - 1), size=n_spot, replace=False).tolist())
    b_by = b.set_index("session")
    r_by = r.set_index("session")
    spot_bad = 0
    exp_map = [("adv", "advances"), ("dec", "declines"), ("up4", "up4"), ("down4", "down4"),
               ("net_breadth", "netBreadth"), ("ratio5", "ratio5"), ("ratio10", "ratio10"),
               ("above10dma", "above10dma"), ("above20dma", "above20dma"), ("above50dma", "above50dma"),
               ("above200dma", "above200dma"), ("new_highs", "newHighs"), ("new_lows", "newLows"),
               ("net_nhnl", "netNhNl"), ("up15in5", "up15in5"), ("down15in5", "down15in5"),
               ("up25in20", "up25in20"), ("down25in20", "down25in20")]
    for i in picks:
        day = sessions[i][0]
        dates, data = load_window(sessions[i - (WIN253 - 1): i + 1])
        b_out, reg = compute_breadth_and_regime(dates, data)
        s = b_out["series"]
        got = b_by.loc[day.isoformat()]
        exp = {c: s[t][-1] for c, t in exp_map}
        chgs = _last_changes(data, day)
        exp["median_ret"] = round(float(np.nanmedian(chgs)), 2) if chgs else None
        exp["adtv_total_inr"] = _adtv_total(data, day)
        rgot = r_by.loc[day.isoformat()]
        exp_reg = {c + "_fc": reg[k] for c, k in (
            ("regime", "regime"), ("substate", "substate"), ("breadth_above50", "breadthAbove50dma"),
            ("breadth_slope5", "breadthSlope5d"), ("net_nhnl", "netNhnlRatio"),
            ("vol_ratio", "volumeRatio"), ("flip_session", "flipSession"),
            ("sessions_since_flip", "sessionsSinceFlip"))}
        diffs = []
        for c, v in exp.items():
            gv = got[c]
            v_none = v is None or (isinstance(v, float) and np.isnan(v))
            g_none = gv is None or (isinstance(gv, float) and np.isnan(gv)) or gv is pd.NA
            if v_none and g_none:
                continue
            if v_none or g_none or float(gv) != float(v):
                diffs.append(f"{c}: tool={v} built={gv}")
        for c, v in exp_reg.items():
            if str(rgot[c]) != str(v):
                diffs.append(f"{c}: tool={v} built={rgot[c]}")
        spot_bad += len(diffs)
        print(f"[spot] {day} window={len(dates)} universe={b_out['universe'][-1]} diffs={len(diffs)}"
              + ("  " + "; ".join(diffs[:6]) if diffs else "  OK"))
    print(f"[spot] {n_spot} random sessions vs the tool's own compute_breadth_and_regime: "
          f"{spot_bad} field diffs (xp excluded here — see [xp])")
    ok &= spot_bad == 0

    # ── 4. the xp seed law: one window that starts at the corpus start ──
    i = len(sessions) // 2
    day = sessions[i][0]
    dates, data = load_window(sessions[: i + 1])
    b_out, reg = compute_breadth_and_regime(dates, data)
    got = b_by.loc[day.isoformat()]
    xp_tool, xp_mine = b_out["series"]["xp"][-1], got["xp"]
    same = (xp_tool is None and (xp_mine is None or pd.isna(xp_mine))) or \
           (xp_tool is not None and xp_mine is not None and not pd.isna(xp_mine)
            and float(xp_tool) == float(xp_mine))
    print(f"[xp] corpus-seeded window [0..{i}] {day}: tool xp={xp_tool} built xp={xp_mine} "
          f"above50 tool={b_out['series']['above50dma'][-1]} built={got['above50dma']} -> {'OK' if same else 'DIFF'}")
    ok &= bool(same)

    # ── 5. determinism: store hashes + the per-chunk part hashes ──
    metas = sorted(parts_dir.glob("meta_*.json"))
    print(f"[det] parts: " + " ".join(f"{json.loads(m.read_text())['tag']}:"
                                      f"{json.loads(m.read_text())['breadth_sha256'][:12]}"
                                      f"/{json.loads(m.read_text())['regime_sha256'][:12]}" for m in metas))
    print(f"RECEIPT build_history_breadth: breadth={b.shape[0]} rows {b['session'].iloc[0]}..{b['session'].iloc[-1]}, "
          f"regime={r.shape[0]} rows, acceptance_hard={sum(hard.values())} mismatches over {len(store)} store rows, "
          f"spot_diffs={spot_bad}/{n_spot} sessions, xp_diffs={bad_xp}, "
          f"sha256_breadth={sha256_file(OUT_BREADTH)} sha256_regime={sha256_file(OUT_REGIME)} "
          f"-> {'PASS' if ok else 'FAIL'}")
    return 0 if ok else 1


def _last_changes(data: dict, day: dt.date) -> list[float]:
    out = []
    for s in data.values():
        if s["dates"] and s["dates"][-1] == day:
            out.append(s["changes"][-1])
    return out


def _adtv_total(data: dict, day: dt.date) -> float | None:
    """The tool's per-symbol ADTV field summed — an independent re-derivation from the
    loaded window: median of the symbol's previous 20 appearances (build_theme_matrix.py:
    3284-3286), gated on >= 21 appearances, in absolute INR."""
    tot = 0.0
    seen = False
    for s in data.values():
        if not s["dates"] or s["dates"][-1] != day:
            continue
        if len(s["turnovers_inr"]) < ADTV_MIN_APPEAR:
            continue
        tot += float(np.median(s["turnovers_inr"][-ADTV_MIN_APPEAR:-1]))
        seen = True
    return round(tot, 2) if seen else None


def parse_years(text: str) -> set[int]:
    out: set[int] = set()
    for part in text.split(","):
        part = part.strip()
        if "-" in part:
            a, b = part.split("-")
            out.update(range(int(a), int(b) + 1))
        elif part:
            out.add(int(part))
    return out


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--years", help="comma list / ranges, e.g. 2010-2014,2020")
    ap.add_argument("--parts-dir", default=str(DEFAULT_PARTS))
    ap.add_argument("--assemble", action="store_true")
    ap.add_argument("--verify", action="store_true")
    ap.add_argument("--no-era", action="store_true", help="assemble without the era-window override")
    ap.add_argument("--limit", type=int, default=None)
    ap.add_argument("--dump-day", default=None, help="debug: dump the per-symbol rolling state at ISO")
    ap.add_argument("--dump-dir", default=str(DEFAULT_PARTS.parent / "dump"))
    ap.add_argument("--spot", type=int, default=5)
    args = ap.parse_args()
    parts_dir = Path(args.parts_dir)
    if args.verify:
        return verify(parts_dir, n_spot=args.spot)
    if args.assemble:
        b, r = assemble(parts_dir, do_era=not args.no_era)
        write_stores(b, r)
        report(b, r)
        return 0
    if not args.years:
        raise SystemExit("--years or --assemble or --verify required")
    run_pass(parse_years(args.years), parts_dir, limit=args.limit,
             dump_day=args.dump_day, dump_dir=args.dump_dir)
    return 0


if __name__ == "__main__":
    sys.exit(main())
