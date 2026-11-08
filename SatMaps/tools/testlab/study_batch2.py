"""Batch 2 strategy-queue study (design/BATCH2_STUDY_2026-11.md). Build-graph: new study under the strategy queue's Batch 2.

EXPLORATORY by construction. Verdict labels are ONLY: PROFITABLE AFTER COSTS / LIFT ONLY / NO EDGE SEEN. Never PROVEN.

Families (design/research/strategy_queue.json Batch 2, MASTER_STRATEGY_CATALOGUE_2026-11.md section A):
  F16 RS_DIVERGENCE_LEADERS   discovery window (price only; Nifty 500 index history starts 2023-11-01)
  F10 IPO_LIFECYCLE           discovery window (listing dates from EQUITY_L.csv + first traded bar)
  F22 OVERNIGHT_PREMIUM       discovery window, a FEATURE: chooses E2 vs E3 per name over two host lanes
  F13 CORPORATE_EVENTS        feed exists ONLY inside the locked year -> separate "locked_exploratory" section
  F21 FNO_POSITIONING         feed exists ONLY inside the locked year -> separate "locked_exploratory" section

Mandatory study design (design/EDGE_GENERATION_ENGINE_PLAN_2026-10-31.md section M):
  * train/test only inside each feed's verified coverage window;
  * stops: structural 1.25-1.8 ADR ("SC") plus the family's native stop ("NAT");
  * exits: 10-20 session holds, EMA10 / EMA21 / swing-low trails (no day-2 prior-low choke), X4 and X5;
  * ranking only inside a family; R units AND ADR units reported;
  * F&O closing-auction break 2026-08-03 (web/tools/auction.py): late-session features are NaN, never used here.

Proof protocol: pre-registration (prereg.json + sha256) before any outcome (run refuses otherwise); E1 buy-stop / E2 next open /
E3 limit with 1-tick trade-through; same-bar stop+target -> stop; gap through stop -> open; costs = snipe_ledger.tier_costs (TOTAL
cost); matched random controls (same date, liquidity tier, stop/target ADR distances); date and stock clustered 95% CIs; both
halves; BH-FDR across all cells of a section.

Window: discovery 2023-11-01 -> 2025-10-31. The locked year 2025-11-01 -> 2026-10-27 is never loaded by the discovery run.
"""
from __future__ import annotations

import argparse
import bisect
import csv
import datetime as dt
import hashlib
import json
import re
import sys
import time
import warnings
import zlib
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "web" / "tools"))
sys.path.insert(0, str(Path(__file__).resolve().parent))

import snipe_ledger as LEDGER  # noqa: E402  (read-only: tier_costs)
import study_candidates as SC  # noqa: E402  (read-only: loaders and feature builder)

OUT_DIR = ROOT / "design" / "data" / "batch2"
PREREG_PATH = OUT_DIR / "prereg.json"
RESULTS_PATH = OUT_DIR / "results.json"
REPORT_PATH = ROOT / "design" / "BATCH2_STUDY_2026-11.md"
FEEDS = ROOT / "design" / "data" / "feeds"
EQUITY_L = ROOT.parent / "EQUITY_L.csv"
FNO_PATH = ROOT / "fno_symbols.json"
CACHE_DIR = OUT_DIR / "_cache"

DISC_START = "2023-11-01"
DISC_END = "2025-10-31"
LOCK_START = "2025-11-01"
LOCK_END = "2026-10-27"
AUCTION_SWITCH = "2026-08-03"
WARMUP = 260                     # sessions loaded before the first signal session
MAX_K = 20                       # longest forward window of any discovery exit
TICK = 0.05
BOOT = 2000
SEED = 20261101
FDR = 0.10
MIN_N = 30
MIN_SESS = 15
K_CTRL = 60
TIERS = SC.TIERS
SC_LO, SC_HI = 1.25, 1.8         # structural stop distance clip, in ADR
NAT_CAP = 1.5                    # native-stop cap, in ADR
MIN_NAT_RISK_ADR = 0.5           # a native stop tighter than this is not a stop; the event is skipped for NAT cells
COOLDOWN = {"F16": 10, "F10": 10, "F10_GT": 21, "HOST": 5, "F13": 60, "F21": 5}

DISC_EXITS = ["HOLD5", "HOLD10", "HOLD20", "EMA10", "EMA21", "SWING", "X4", "X5"]
LOCK_EXITS_F13 = ["HOLD1", "HOLD5", "HOLD10", "EMA10@10", "X5"]
LOCK_EXITS_F21 = ["HOLD1", "HOLD3", "HOLD5", "HOLD10", "EMA10@10"]
EXIT_DEFAULT_K = {"EMA10": 20, "EMA21": 20, "SWING": 20, "X4": 10, "X5": 10}

F16_DIALS = [(rs, dd) for rs in (0.5, 0.6, 0.7) for dd in (0.05, 0.07, 0.10)]
F16_PRIMARY = (0.6, 0.07)
F10_ARMS = ["F10_IH", "F10_AV", "F10_GT"]
F10_AVOID_ARMS = ["F10_IH_AVOID", "F10_AV_AVOID"]
F13_TYPES = ["BUYBACK_TENDER", "BUYBACK_OPEN_MARKET", "BUYBACK_UNSPECIFIED", "BONUS", "SPLIT", "OPEN_OFFER", "ORDER_WIN", "MERGER"]
F21_ARMS = ["LONG_BUILD", "SHORT_COVER", "SHORT_BUILD", "LONG_UNWIND", "T5A_SHORT_BUILD_DELIVERY", "PRICE_UP_ONLY", "PRICE_UP1_ONLY",
            "SHORT_COVER_SHORTDEAL", "LONG_BUILD_FII_UP", "LONG_BUILD_FII_DN", "SHORT_COVER_FII_UP", "SHORT_COVER_FII_DN"]
HOSTS = ["H1_PULLBACK", "H2_BREAKOUT20"]
CHOOSERS = ["A_E3_IF_INTRADAY_FADE", "B_E3_IF_INTRADAY_DRIFT_UP"]
F22_EXITS = ["HOLD10", "EMA10", "X5"]


# ====================================================================== exits
def parse_exit(name: str) -> tuple[str, int]:
    """'HOLD10' -> ('HOLD', 10); 'EMA10' -> ('EMA10', 20); 'EMA10@10' -> ('EMA10', 10)."""
    if "@" in name:
        base, k = name.split("@")
        return base, int(k)
    m = re.fullmatch(r"HOLD(\d+)", name)
    if m:
        return "HOLD", int(m.group(1))
    if name in EXIT_DEFAULT_K:
        return name, EXIT_DEFAULT_K[name]
    raise ValueError(f"unknown exit {name}")


# ====================================================================== declared cells (pure; hashed into the pre-registration)
def declared_cells() -> list[dict]:
    cells: list[dict] = []

    def add(section, fam, arm, entries, exits, stops, kind="trade"):
        for e in entries:
            for x in exits:
                for s in stops:
                    cells.append(dict(cell_id=f"{arm}|{e}|{x}|{s}", section=section, family=fam, arm=arm, entry=e, exit=x, stop=s, kind=kind))

    # ---- discovery window
    add("discovery", "F16", "F16_D0.6_0.07", ["E1", "E2"], DISC_EXITS, ["SC", "NAT"])
    for rs, dd in F16_DIALS:
        if (rs, dd) != F16_PRIMARY:
            add("discovery", "F16", f"F16_D{rs}_{dd}", ["E2"], ["HOLD10"], ["SC"])
    add("discovery", "F16", "F16_NODIV", ["E2"], ["HOLD10"], ["SC"])
    for arm in F10_ARMS:
        add("discovery", "F10", arm, ["E1", "E2"], DISC_EXITS, ["SC", "NAT"])
    for arm in F10_AVOID_ARMS:
        add("discovery", "F10", arm, ["E1"], DISC_EXITS, ["SC"])
    for h in HOSTS:
        for ch in CHOOSERS:
            for x in F22_EXITS:
                cells.append(dict(cell_id=f"{h}|{ch}|{x}", section="discovery", family="F22", arm=h, entry=ch, exit=x, stop="SC", kind="chooser"))
    # ---- locked-year exploratory (feeds exist only there)
    for t in F13_TYPES + ["ALL_EVENTS"]:
        add("locked_exploratory", "F13", f"F13_{t}", ["E2"], LOCK_EXITS_F13, ["SC", "NAT"])
    for a in F21_ARMS:
        add("locked_exploratory", "F21", f"F21_{a}", ["E2"], LOCK_EXITS_F21, ["SC", "NAT"])
    ids = [c["cell_id"] for c in cells]
    assert len(ids) == len(set(ids)), "duplicate cell ids"
    return cells


# ====================================================================== pre-registration
def protocol() -> dict:
    cells = declared_cells()
    return {
        "study": "BATCH2_STUDY",
        "status": "EXPLORATORY - verdict labels are PROFITABLE AFTER COSTS / LIFT ONLY / NO EDGE SEEN only; never PROVEN",
        "windows": {
            "discovery": [DISC_START, DISC_END],
            "locked_year": [LOCK_START, LOCK_END],
            "discovery_rule": f"bars loaded only up to {DISC_END}; last signal session leaves {MAX_K} fully observed forward sessions",
            "locked_rule": "the locked year is NEVER read for selection; feeds that exist only there (F13, F21) run as a separate section labelled 'in-locked-year, exploratory, not for selection'",
            "warmup_sessions": WARMUP,
        },
        "universe": "SC.compute_features liq: EQ, no BE/BZ in 20 sessions, close >= Rs 20, not ETF, no corporate-action adjustment in 130 sessions, 20-session median turnover >= Rs 5 Cr; F10 events use the young-listing variant (>= 8 prints); never circuit-locked",
        "coverage": {
            "F16": f"Nifty 500 history from 2023-11-01 (index_history.jsonl); the 63-session high needs 63 sessions so signals start ~2024-02",
            "F10": "listing dates EQUITY_L.csv (current listings only: delisted IPOs are absent = survivorship caveat) with the first traded bar inside 3 sessions of the listing date",
            "F22": "bhavcopy only (open/close/prev close)",
            "F13": "announcements.jsonl ANNOUNCEMENT rows 2026-09-12 -> 2026-10-31 (90-day retention): inside the locked year",
            "F21": "fo_oi.jsonl 2026-08-05 -> 2026-10-30; deals_short.jsonl 2026-01-01 -> 2026-10-29; participant_oi.jsonl 2025-11-03 -> 2026-10-30: all inside the locked year",
        },
        "fills": {
            "E1": f"buy-stop at round(max(h*1.001, h+{TICK}),2) on the next session only; fill price max(stop-price, open)",
            "E2": "next session open",
            "E3": f"limit at floor_tick(close - 0.5*ADR); fills at the open if open < limit, else only if low <= limit - {TICK} (trade-through)",
            "stop": "intrabar stop; same-bar stop+target -> stop; gap through stop -> open (E1 first bar: the stop price)",
            "risk": "1R = planned risk = entry_ref - stop (identical for event and control); ADR unit = ADR in rupees at the signal session",
        },
        "stops": {
            "SC": f"structural low - 0.1 ADR, distance from entry_ref clipped to [{SC_LO}, {SC_HI}] ADR",
            "NAT": f"family native stop: F16 max(10-session low, ref - {NAT_CAP} ADR); F10 max(10-session low, ref - {NAT_CAP} ADR) (base low or {NAT_CAP} ADR, tighter); F13/F21 ref - {NAT_CAP} ADR; skipped when risk < {MIN_NAT_RISK_ADR} ADR",
        },
        "exits": {
            "HOLDn": "time exit at the close of session n",
            "EMA10 / EMA21": "after the close of a session k>=1 below the EMA, exit at the NEXT open (stop active meanwhile); hard close at K",
            "SWING": "stop ratchets to the lowest low of the last 5 completed sessions from the close of session 2 on; never lowered; hard close at K",
            "X4": "ledger connors: exit at the close when close > SMA5, else day-10 close",
            "X5": "ledger half_1r_trail: half at +1R planned, remainder stop to entry then prior-session low trail from the next session; day-10 close",
            "K": {"discovery": EXIT_DEFAULT_K, "HOLDn": "n", "locked": "trails capped at 10 forward sessions (EMA10@10)"},
            "costs": "snipe_ledger.tier_costs(tier) is the TOTAL cost: buy rate * entry + sell rate * exit",
        },
        "controls": f"K<={K_CTRL} matched random draws per (signal session, liquidity tier) from the liquid pool minus the arm's own signal stocks; same entry mode, same stop distance in ADR, same exit; lift = event netR - mean of filled controls (>=3)",
        "stats": {
            "ci": f"date-clustered and stock-clustered bootstrap ({BOOT} resamples), the WIDER interval is reported, the larger p is used",
            "halves": "signal sessions split at the arm's median signal session; both halves must be positive",
            "bh_fdr": f"Benjamini-Hochberg q <= {FDR} separately for p_abs and p_lift across ALL cells of a section",
            "seed": SEED,
            "best_cell": f"per family: highest mean net R among cells with n_filled >= {MIN_N} and >= {MIN_SESS} signal sessions; reported WITH its q-values (winner's-curse flag)",
        },
        "verdicts": {
            "PROFITABLE AFTER COSTS": f"n_filled >= {MIN_N}, sessions >= {MIN_SESS}, absolute net R CI lower bound > 0, q_abs <= {FDR}, mean > 0 in both halves",
            "LIFT ONLY": f"not profitable; lift CI lower bound > 0, q_lift <= {FDR}, lift > 0 in both halves, ADR-unit lift CI lower bound > 0",
            "NO EDGE SEEN": f"everything else, including n_filled < {MIN_N} (flagged power=UNDERPOWERED)",
            "F22": "chooser cells: paired chooser-minus-fixed-E2 per event in ADR units (unfilled E3 counts 0); LIFT ONLY if CI low > 0, q <= FDR, both halves > 0, else NO EDGE SEEN; PROFITABLE AFTER COSTS is not applicable to a feature",
            "never_used": "PROVEN, SUPPORTED, PROMISING",
        },
        "definitions": {
            "F16": {
                "index": "NIFTY 500 close; correction state = max over the last 10 sessions of drawdown from the 63-session close high >= dd; recovery window = <= 4 sessions after the first index close above its EMA10 (close > EMA10 and prior close <= prior EMA10)",
                "stock": "over the last 20 sessions: share of index-down days on which the stock beat the index >= rs_share (>= 5 down days); on index-undercut days (index close < prior 10-session close low) the stock closed above EMA21 on >= 60% (pass if < 2 such days); 10-session low higher than the prior 10-session low; trigger close > prior 10-session high",
                "comparator": "F16_NODIV: same trigger inside the same index state at the primary dd but failing the divergence test",
                "dials": {"rs_share": [0.5, 0.6, 0.7], "dd": [0.05, 0.07, 0.10], "primary": list(F16_PRIMARY)},
            },
            "F10": {
                "IH": "age 6-75 sessions, first close above the high of the first 5 sessions",
                "AV": "age 15-75, close crosses above the listing-day anchored VWAP (cumulative avg*volume from the first bar)",
                "GT": "age 126-252 sessions, close crosses above SMA200 (min 126 observations)",
                "avoid_window": "AVOID arms drop signals with age 25-33 sessions",
                "issue_size": "NOT TESTED: issue size / subscription axes need the W2 feed (queue data_needs)",
                "baseline": "second control: liquid IPOs of the same age bucket without a signal that day (reported, not used for verdicts)",
            },
            "F22": {
                "feature": "ON60 = mean(open/prev_close - 1), ID60 = mean(close/open - 1) over 60 sessions (>= 40 obs), bars <= signal session",
                "choosers": {"A": "E3 when ID60 < 0 (intraday fade names) else E2", "B": "E3 when ID60 >= 0 else E2"},
                "hosts": {"H1_PULLBACK": "RS63>=75, close>rising SMA50, close>SMA200, 2-5 down closes then low<=EMA21 and close>=EMA21-0.5ADR, volume<=0.85*20d median",
                          "H2_BREAKOUT20": "RS63>=80, close>rising SMA50, close>prior 20-session high, close location >= 0.6"},
                "stop": "host SC stop anchored to the signal close and shared by E2 and E3",
                "also_reported": "persistence: cross-sectional rank correlation of ID60 at t with the next 20-session mean open->close return",
            },
            "F13": {
                "feed": "announcements.jsonl, 'ts' is the exchange timestamp; entry = first session open after ts (pre-open ts -> same session)",
                "types": "category/subject parser (see classify_announcement); first message per symbol and type within 60 sessions; order value / revenue sizing NOT tested (no revenue feed)",
                "leakage": "AR(-20,-1): mean stock return over the 20 sessions before the event minus the same-window median stock return",
            },
            "F21": {
                "quadrants": "ret_adr = close-to-close return / ADR%, oi = futures OI change %; LONG_BUILD ret_adr>=0.5 & oi>=+3%; SHORT_COVER ret_adr>=1.0 & oi<=-3%; SHORT_BUILD ret_adr<=-0.5 & oi>=+3% and LONG_UNWIND ret_adr<=-0.5 & oi<=-3% are COMPARATORS tested long-only",
                "T5A": "oi change z (own trailing 20, >=10) >= 1.5, basis_pct below prior session, delivery-value z >= 1",
                "baselines": "PRICE_UP_ONLY (ret_adr>=0.5) and PRICE_UP1_ONLY (ret_adr>=1.0) on the same F&O stocks without the OI condition",
                "context": "SHORTDEAL = stock named in deals_short within the last 5 sessions; FII_UP = FII net index-futures long ratio above its value 5 sessions earlier (participant_oi)",
                "auction": f"F&O closes on/after {AUCTION_SWITCH} are auction prints: ls/dcr/late-session features are not used",
            },
        },
        "cells": [{k: c[k] for k in ("cell_id", "section", "family", "arm", "entry", "exit", "stop", "kind")} for c in cells],
        "n_cells": {"discovery": sum(c["section"] == "discovery" for c in cells), "locked_exploratory": sum(c["section"] == "locked_exploratory" for c in cells)},
    }


def protocol_sha(proto: dict | None = None) -> str:
    blob = json.dumps(proto if proto is not None else protocol(), sort_keys=True, separators=(",", ":"), ensure_ascii=False)
    return hashlib.sha256(blob.encode("utf-8")).hexdigest()


def write_prereg(path: Path = PREREG_PATH) -> dict:
    path = Path(path)
    if path.exists():
        raise FileExistsError(f"{path} already exists; a pre-registration is never rewritten")
    proto = protocol()
    rec = dict(
        protocol_sha256=protocol_sha(proto),
        written_at=dt.datetime.now().astimezone().isoformat(timespec="seconds"),
        script_sha256_at_write=hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),
        note="Written before any Batch 2 outcome was computed; run_study() recomputes the protocol hash and refuses on mismatch.",
        protocol=proto,
    )
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(rec, indent=1, sort_keys=True, ensure_ascii=False) + "\n", encoding="utf-8")
    return rec


def require_prereg(path: Path = PREREG_PATH) -> dict:
    path = Path(path)
    if not path.exists():
        raise RuntimeError(f"no pre-registration at {path}; run --write-prereg first")
    rec = json.loads(path.read_text(encoding="utf-8"))
    if rec.get("protocol_sha256") != protocol_sha(rec.get("protocol", {})):
        raise RuntimeError("prereg.json was edited after it was written (hash differs)")
    if rec["protocol_sha256"] != protocol_sha():
        raise RuntimeError("the protocol built by this script no longer matches prereg.json")
    return rec


# ====================================================================== small helpers
def _f(x, nd=4):
    return SC._f(x, nd)


def floor_tick(x, tick=TICK):
    return np.round(np.floor(np.asarray(x, dtype=float) / tick + 1e-9) * tick, 2)


def tick_up(h, tick=TICK):
    return np.round(np.maximum(np.asarray(h, dtype=float) * 1.001, np.asarray(h, dtype=float) + tick), 2)


def tier_cost_arrays():
    cb = np.array([LEDGER.tier_costs(t)[0] for t in TIERS], dtype=float)
    cs = np.array([LEDGER.tier_costs(t)[1] for t in TIERS], dtype=float)
    return cb, cs


def rsum(x: np.ndarray, w: int) -> np.ndarray:
    return SC._df(np.where(np.isfinite(x), x, 0.0).astype(float)).rolling(w, min_periods=1).sum().to_numpy()


def entry_session(dates: list[str], ts: str) -> int:
    """First session whose open (09:15) is strictly after the timestamp. Pre-open on a session day -> that session; weekend/holiday ->
    the next session. Signal session t = result - 1 (the last close before the news)."""
    d = ts[:10]
    hhmm = ts[11:19] if len(ts) >= 19 else "23:59:59"
    k = bisect.bisect_left(dates, d)
    if k < len(dates) and dates[k] == d:
        return k if hhmm < "09:15:00" else k + 1
    return k


def stop_levels(kind: str, ref: np.ndarray, struct_low: np.ndarray, native_floor: np.ndarray, adr_rs: np.ndarray) -> np.ndarray:
    """SC: structural low - 0.1 ADR, distance from ref clipped to [1.25, 1.8] ADR. NAT: max(native_floor, ref - 1.5 ADR)."""
    ref = np.asarray(ref, dtype=float)
    adr_rs = np.asarray(adr_rs, dtype=float)
    if kind == "SC":
        d = ref - (np.asarray(struct_low, dtype=float) - 0.1 * adr_rs)
        d = np.clip(d, SC_LO * adr_rs, SC_HI * adr_rs)
        return ref - d
    if kind == "NAT":
        floor = np.asarray(native_floor, dtype=float)
        cap = ref - NAT_CAP * adr_rs
        return np.where(np.isfinite(floor), np.maximum(floor, cap), cap)
    raise ValueError(kind)


# ====================================================================== trade simulator (vectorised over M trades)
def simulate(mode: str, ref, stop, adr_rs, tier, B: dict, exit_name: str) -> dict:
    """B: forward bars O,H,L,C,S5,E10,E21,RL5 each (M, >=K). Entry bar is column 0 (the session after the signal).
    Returns netR / grossR / netADR / entry / exit / day / kind (NaN / 0 where not filled)."""
    rule, K = parse_exit(exit_name)
    ref = np.asarray(ref, dtype=float)
    stop = np.asarray(stop, dtype=float)
    adr_rs = np.asarray(adr_rs, dtype=float)
    tier = np.asarray(tier, dtype=int)
    M = ref.shape[0]
    O, H, L, C = (np.asarray(B[k], dtype=float)[:, :K] for k in ("O", "H", "L", "C"))
    S5, E10, E21, RL5 = (np.asarray(B[k], dtype=float)[:, :K] for k in ("S5", "E10", "E21", "RL5"))
    tol = 1e-6
    fin = (np.isfinite(ref) & np.isfinite(stop) & (ref > stop) & np.isfinite(adr_rs) & (adr_rs > 0)
           & np.isfinite(O).all(1) & np.isfinite(H).all(1) & np.isfinite(L).all(1) & np.isfinite(C).all(1))
    o1, h1, l1 = O[:, 0], H[:, 0], L[:, 0]
    if mode == "E2":
        filled = fin & (h1 > l1) & (o1 > 0)
        entry = o1.copy()
    elif mode == "E1":
        filled = fin & (h1 > l1) & (h1 >= ref - tol)
        entry = np.maximum(ref, o1)
    elif mode == "E3":
        gap = o1 < ref - tol
        filled = fin & (h1 > l1) & (gap | (l1 <= ref - TICK + tol))
        entry = np.where(gap, o1, ref)
    else:
        raise ValueError(mode)
    risk = ref - stop
    valid = filled & (risk > 0)
    cb_a, cs_a = tier_cost_arrays()
    cb, cs = cb_a[tier], cs_a[tier]
    xp = np.full(M, np.nan)
    xd = np.zeros(M, dtype=np.int16)
    xk = np.zeros(M, dtype=np.int8)           # 1 stop, 2 gap stop, 3 target/partial, 4 trail/next-open, 5 connors, 6 time
    alive = valid.copy()
    cur = stop.copy()

    def rec(m, px, k, kind):
        m = m & alive
        xp[m] = np.broadcast_to(px, (M,))[m]
        xd[m] = k + 1
        xk[m] = np.broadcast_to(kind, (M,))[m]
        return m

    if rule == "X5":
        t1 = np.zeros(M, dtype=bool)
        t1d = np.zeros(M, dtype=int)
        t1px = np.full(M, np.nan)
        tgt = entry + risk
        for k in range(K):
            o, h, l, c = O[:, k], H[:, k], L[:, k], C[:, k]
            if k >= 1:
                m = alive & t1 & (k > t1d)
                cur = np.where(m, np.maximum(np.maximum(cur, entry), L[:, k - 1]), cur)
            hit = alive & (l <= cur + tol)
            gapped = (o <= cur + tol) if not (k == 0 and mode == "E1") else np.zeros(M, dtype=bool)
            px = np.where(gapped, o, cur)
            kind = np.where(gapped, 2, 1)
            full = hit & ~t1
            part = hit & t1
            rec(full, px, k, kind)
            if part.any():
                blend = 0.5 * t1px + 0.5 * px
                rec(part, blend, k, 3)
            alive = alive & ~hit
            newt1 = alive & ~t1 & (h >= tgt - tol)
            t1 = t1 | newt1
            t1d = np.where(newt1, k, t1d)
            t1px = np.where(newt1, np.maximum(o, tgt), t1px)
            cur = np.where(newt1, np.maximum(cur, entry), cur)
            if k == K - 1:
                rec(alive & ~t1, c, k, 6)
                rec(alive & t1, 0.5 * t1px + 0.5 * c, k, 6)
                alive = np.zeros(M, dtype=bool)
    else:
        pend = np.zeros(M, dtype=bool)
        for k in range(K):
            o, h, l, c = O[:, k], H[:, k], L[:, k], C[:, k]
            if rule in ("EMA10", "EMA21"):
                m = rec(alive & pend, o, k, 4)
                alive = alive & ~m
            hit = alive & (l <= cur + tol)
            gapped = (o <= cur + tol) if not (k == 0 and mode == "E1") else np.zeros(M, dtype=bool)
            px = np.where(gapped, o, cur)
            kind = np.where(gapped, 2, 1)
            rec(hit, px, k, kind)
            alive = alive & ~hit
            if rule == "HOLD":
                if k == K - 1:
                    rec(alive, c, k, 6)
                    alive = np.zeros(M, dtype=bool)
            elif rule == "X4":
                m = rec(alive & (c > S5[:, k]), c, k, 5)
                alive = alive & ~m
                if k == K - 1:
                    rec(alive, c, k, 6)
                    alive = np.zeros(M, dtype=bool)
            elif rule in ("EMA10", "EMA21"):
                if k >= 1:
                    e = E10[:, k] if rule == "EMA10" else E21[:, k]
                    pend = pend | (alive & (c < e))
                if k == K - 1:
                    rec(alive, c, k, 6)
                    alive = np.zeros(M, dtype=bool)
            elif rule == "SWING":
                if k >= 2:
                    cur = np.where(alive, np.maximum(cur, RL5[:, k]), cur)
                if k == K - 1:
                    rec(alive, c, k, 6)
                    alive = np.zeros(M, dtype=bool)
    good = valid & np.isfinite(xp)
    with np.errstate(all="ignore"):
        gross = (xp - entry) / risk
        cost = (cb * entry + cs * xp) / risk
        adru = ((xp - entry) - (cb * entry + cs * xp)) / adr_rs
    nan = np.full(M, np.nan)
    return dict(filled=good, netR=np.where(good, gross - cost, nan), grossR=np.where(good, gross, nan), netADR=np.where(good, adru, nan),
                entry=np.where(good, entry, nan), exitp=np.where(good, xp, nan), risk=np.where(good, risk, nan),
                day=np.where(good, xd, 0), kind=np.where(good, xk, 0))


# ====================================================================== statistics
def cluster_boot(x, g, B: int = BOOT, seed: int = SEED):
    x = np.asarray(x, dtype=float)
    g = np.asarray(g)
    if x.size == 0:
        return None
    u, gi = np.unique(g, return_inverse=True)
    nd = len(u)
    S = np.bincount(gi, weights=x, minlength=nd)
    C = np.bincount(gi, minlength=nd).astype(float)
    mean = float(x.mean())
    if nd < 3:
        return mean, None, None, None
    rng = np.random.default_rng(seed)
    pick = rng.integers(0, nd, size=(B, nd))
    m = S[pick].sum(axis=1) / C[pick].sum(axis=1)
    lo, hi = np.percentile(m, [2.5, 97.5])
    le, ge = int((m <= 0).sum()), int((m >= 0).sum())
    p = min(1.0, 2.0 * (min(le, ge) + 1) / (B + 1))
    return mean, float(lo), float(hi), float(p)


def two_way_ci(x, g_date, g_stock, seed: int = SEED):
    """Wider of the date-clustered and the stock-clustered bootstrap CI, larger p. (mean, lo, hi, p); lo/hi/p None when < 3 clusters."""
    x = np.asarray(x, dtype=float)
    bd = cluster_boot(x, g_date, seed=seed)
    bs = cluster_boot(x, g_stock, seed=seed + 7)
    if bd is None or bd[1] is None or bs is None or bs[1] is None:
        return (float(x.mean()) if x.size else 0.0), None, None, None
    return bd[0], min(bd[1], bs[1]), max(bd[2], bs[2]), max(bd[3], bs[3])


def bh_q(p) -> list[float]:
    return SC.bh_qvalues(list(p))


def verdict_trade(n, sessions, abs_lo, q_abs, half_abs, lift_lo, q_lift, half_lift, lift_adr_lo) -> tuple[str, str]:
    """(label, power). Labels: PROFITABLE AFTER COSTS / LIFT ONLY / NO EDGE SEEN."""
    power = "OK" if (n >= MIN_N and sessions >= MIN_SESS) else "UNDERPOWERED"
    if power != "OK" or abs_lo is None:
        return "NO EDGE SEEN", power
    h_abs = len(half_abs) == 2 and all(x is not None and x > 0 for x in half_abs)
    if abs_lo > 0 and q_abs is not None and q_abs <= FDR and h_abs:
        return "PROFITABLE AFTER COSTS", power
    h_lift = len(half_lift) == 2 and all(x is not None and x > 0 for x in half_lift)
    if lift_lo is not None and lift_lo > 0 and q_lift is not None and q_lift <= FDR and h_lift and lift_adr_lo is not None and lift_adr_lo > 0:
        return "LIFT ONLY", power
    return "NO EDGE SEEN", power


# ====================================================================== data loading
def load_panel(upto: str, n_sessions: int, cache: Path | None = None) -> dict:
    """Bhavcopy panel up to `upto`. A cache is keyed by (upto, n_sessions) and never mixes ranges."""
    if cache is not None and Path(cache).exists():
        z = np.load(cache, allow_pickle=False)
        dates = [str(x) for x in z["dates"]]
        if len(dates) < n_sessions or dates[-1] > upto:
            raise RuntimeError(f"cache {cache} does not match the requested range")
        if z["c"].dtype != np.float64:
            raise RuntimeError("panel cache must be float64: float32 prices break the 0.05 tick comparisons")
        D = {k: z[k][-n_sessions:] for k in ("o", "h", "l", "c", "prev", "v", "turn", "avg", "trades", "dq")}
        D.update(dates=dates[-n_sessions:], syms=np.array([str(x) for x in z["syms"]], dtype=object), ser=z["ser"][-n_sessions:])
        return D
    D = SC.load_bars(upto, n_sessions, progress=False)
    if cache is not None:
        Path(cache).parent.mkdir(parents=True, exist_ok=True)
        np.savez_compressed(cache, **{k: np.asarray(D[k], dtype=np.float64) for k in ("o", "h", "l", "c", "prev", "v", "turn", "avg", "trades", "dq")},
                            ser=D["ser"], syms=D["syms"].astype(str), dates=np.array(D["dates"]))
    return D


def prefilter_columns(D: dict, min_turn_lakh: float = 400.0) -> dict:
    """Drop stocks that never reach ~Rs 4 Cr median turnover in the panel (rank bases use the liquid set only, so ranks are unchanged)."""
    tm = SC.rmed(D["turn"], 20, 8)
    keep = np.nanmax(np.where(np.isfinite(tm), tm, -1.0), axis=0) >= min_turn_lakh
    out = dict(D)
    for k in ("o", "h", "l", "c", "prev", "v", "turn", "avg", "trades", "dq", "ser"):
        out[k] = D[k][:, keep]
    out["syms"] = D["syms"][keep]
    return out


def etf_flags(syms) -> np.ndarray:
    try:
        import regime as RGM
        etf = RGM.etf_symbols()
    except Exception:  # noqa: BLE001
        etf = None
    if not etf:
        return np.ones(len(syms), dtype=bool)
    return np.array([str(s).upper() not in etf for s in syms], dtype=bool)


def load_listing_index(dates: list[str], syms, c: np.ndarray, path: Path | None = None):
    """(listing_ord, listing_idx): only IPOs whose first traded bar sits within 3 sessions of the listed date and which did not trade before."""
    N = len(syms)
    lord = np.full(N, np.nan)
    lidx = np.full(N, -1, dtype=int)
    sx = {str(s): k for k, s in enumerate(syms)}
    p = Path(path) if path else EQUITY_L
    if not p.exists():
        return lord, lidx
    fin = np.isfinite(c)
    first = np.where(fin.any(axis=0), fin.argmax(axis=0), -1)
    with open(p, encoding="utf-8-sig", newline="") as fh:
        rd = csv.DictReader(fh)
        for r in rd:
            r = {str(k).strip(): v for k, v in r.items()}
            s = str(r.get("SYMBOL", "")).strip().upper()
            raw = str(r.get("DATE OF LISTING", "")).strip()
            d = None
            for fmt in ("%d-%b-%Y", "%d-%b-%y"):
                try:
                    d = dt.datetime.strptime(raw, fmt).date()
                    break
                except ValueError:
                    continue
            j = sx.get(s)
            if d is None or j is None or d.isoformat() < dates[0] or d.isoformat() > dates[-1]:
                continue
            f = int(first[j])
            k = bisect.bisect_left(dates, d.isoformat())
            if f <= 0 or not (k <= f <= k + 3):
                continue
            lord[j] = d.toordinal()
            lidx[j] = f
    return lord, lidx


def load_index_close(dates: list[str], name: str = "NIFTY 500", path: Path | None = None) -> np.ndarray:
    out = np.full(len(dates), np.nan)
    ix = {d: i for i, d in enumerate(dates)}
    p = Path(path) if path else FEEDS / "index_history.jsonl"
    with open(p, encoding="utf-8") as fh:
        for line in fh:
            r = json.loads(line)
            if r.get("index") == name and r.get("date") in ix and r.get("close") is not None:
                out[ix[r["date"]]] = float(r["close"])
    return out


def build_context(D: dict, listing: tuple | None = None) -> dict:
    """Features for one panel. D arrays are float64; every value at row t uses rows <= t only."""
    dates = list(D["dates"])
    syms = [str(s) for s in D["syms"]]
    T, N = D["c"].shape
    D = dict(D)
    D["notetf"] = etf_flags(syms)
    lord, lidx = listing if listing is not None else (np.full(N, np.nan), np.full(N, -1, dtype=int))
    ext = dict(listing_ord=lord, listing_idx=lidx, date_ord=[dt.date.fromisoformat(d).toordinal() for d in dates])
    F = SC.compute_features(D, ext)
    c, h, l = D["c"], D["h"], D["l"]
    F["ema10"] = SC.ema_cols(c, 10)
    F["rl5"] = SC.rmin(l, 5, 3)
    F["l10"] = SC.rmin(l, 10, 5)
    F["h10prior"] = SC.shift(SC.rmax(h, 10, 8), 1)
    F["sma_g"] = SC.rmean(c, 200, 126)
    F["sma200"] = SC.rmean(c, 200, 180)
    F["tier_ix"] = SC.tier_index(F["turn_med_y"])
    F["pool"] = F["liq"] & ~F["locked"] & np.isfinite(F["adr"]) & np.isfinite(c)
    F["liq_y"] = F["base_ok"] & (F["turn_med_y"] >= SC.TURN_MIN_LAKH) & ~F["locked"] & np.isfinite(F["adr"]) & np.isfinite(c)
    # F&O closing-auction break: late-session features are NaN for F&O stocks on/after the switch (never used by this study; masked for safety)
    fno = set()
    if FNO_PATH.exists():
        fno = {str(s).strip().upper() for s in json.loads(FNO_PATH.read_text(encoding="utf-8"))}
    is_fno = np.array([s.upper() in fno for s in syms], dtype=bool)
    post = np.array([d >= AUCTION_SWITCH for d in dates], dtype=bool)
    mask = post[:, None] & is_fno[None, :]
    F["ls"] = np.where(mask, np.nan, F["ls"])
    F["dcr_safe"] = np.where(mask, np.nan, F["dcr"])
    F["auction_rows_masked"] = int(mask.sum())
    F["is_fno"] = is_fno
    return dict(D=D, F=F, dates=dates, syms=syms, T=T, N=N, listing_idx=lidx, listing_ord=lord)


# ====================================================================== signal extractors
def _events_from_mask(mask: np.ndarray, w0: int, t_hi: int, cooldown: int) -> tuple[np.ndarray, np.ndarray]:
    m = np.zeros_like(mask, dtype=bool)
    m[w0:t_hi + 1] = mask[w0:t_hi + 1]
    t, j = np.nonzero(m)
    if len(t) == 0:
        return t.astype(int), j.astype(int)
    keep = SC.apply_cooldown(t, j, cooldown=cooldown)
    return t[keep].astype(int), j[keep].astype(int)


def f16_base(ctx: dict, idx_close: np.ndarray) -> dict:
    """Index state arrays (T,) and stock arrays (T, N) shared by every F16 dial combination."""
    D, F = ctx["D"], ctx["F"]
    c, l = D["c"], D["l"]
    T, N = c.shape
    idx = np.asarray(idx_close, dtype=float)
    ok = np.isfinite(idx)
    ema = np.full(T, np.nan)
    k = 2.0 / 11.0
    for t in range(T):
        if not ok[t]:
            ema[t] = ema[t - 1] if t else np.nan
        elif t == 0 or not np.isfinite(ema[t - 1]):
            ema[t] = idx[t]
        else:
            ema[t] = ema[t - 1] + k * (idx[t] - ema[t - 1])
    hi63 = SC.rmax(idx[:, None], 63, 63)[:, 0]
    with np.errstate(all="ignore"):
        dd = 1.0 - idx / hi63
    maxdd10 = SC.rmax(dd[:, None], 10, 1)[:, 0]
    below = ok & (idx <= ema)
    prev_below = np.concatenate([[False], below[:-1]])
    cross = ok & ~below & prev_below
    age = np.full(T, 99, dtype=int)
    last = -999
    for t in range(T):
        if cross[t]:
            last = t
        age[t] = t - last if last >= 0 else 99
    idx_ret = idx / np.concatenate([[np.nan], idx[:-1]]) - 1.0
    down = np.isfinite(idx_ret) & (idx_ret < 0)
    min10_prior = np.concatenate([[np.nan], SC.rmin(idx[:, None], 10, 8)[:-1, 0]])
    under = ok & (idx < min10_prior)
    sret = F["ret"] / 100.0
    beat = np.isfinite(sret) & down[:, None] & (sret > idx_ret[:, None])
    beats20 = rsum(beat.astype(float), 20)
    nd20 = rsum(down.astype(float)[:, None], 20)[:, 0]
    with np.errstate(all="ignore"):
        share = np.where(nd20[:, None] >= 5, beats20 / np.maximum(nd20[:, None], 1.0), np.nan)
    above21 = c > F["ema21"]
    ucn = rsum((under[:, None] & np.isfinite(c)).astype(float), 20)
    ucp = rsum((under[:, None] & above21 & np.isfinite(c)).astype(float), 20)
    with np.errstate(all="ignore"):
        uc_ok = (ucn < 2) | (ucp / np.maximum(ucn, 1.0) >= 0.6)
    l10 = F["l10"]
    hl = l10 > SC.shift(l10, 10)
    trig = c > F["h10prior"]
    return dict(maxdd10=maxdd10, cross_age=age, share=share, uc_ok=uc_ok, hl=hl, trig=trig)


def f16_events(ctx: dict, base: dict, rs_min: float, dd_min: float, w0: int, t_hi: int, nodiv: bool = False) -> dict:
    F = ctx["F"]
    state = (base["maxdd10"] >= dd_min) & (base["cross_age"] <= 4)
    div = np.isfinite(base["share"]) & (base["share"] >= rs_min) & base["hl"] & base["uc_ok"]
    m = base["trig"] & F["pool"] & state[:, None]
    m = m & (~div if nodiv else div)
    t, j = _events_from_mask(m, w0, t_hi, COOLDOWN["F16"])
    return dict(t=t, j=j, struct_low=F["l10"][t, j], native_floor=F["l10"][t, j])


def f10_events(ctx: dict, w0: int, t_hi: int) -> dict:
    """Returns {arm: events} for IH, AV, GT and the AVOID variants. Each IPO contributes at most one IH event."""
    D, F = ctx["D"], ctx["F"]
    c, h = D["c"], D["h"]
    T, N = c.shape
    k0 = ctx["listing_idx"]
    age = np.where(k0[None, :] >= 0, np.arange(T)[:, None] - k0[None, :] + 1, np.nan)
    ih5 = np.full(N, np.nan)
    for j in range(N):
        k = int(k0[j])
        if k >= 0 and k + 4 < T:
            ih5[j] = np.nanmax(h[k:k + 5, j])
    liq = F["liq_y"]
    prev_c = SC.shift(c, 1)
    out = {}
    raw = (age >= 6) & (age <= 75) & np.isfinite(ih5)[None, :] & (c > ih5[None, :]) & liq
    seen = np.maximum.accumulate(raw.astype(np.int8), axis=0)
    first = raw & (SC.shift(seen.astype(float), 1) == 0)
    first[0] = raw[0]
    m_ih = first
    av = F["avwap"]
    m_av = (age >= 15) & (age <= 75) & np.isfinite(av) & (c > av) & (prev_c <= SC.shift(av, 1)) & liq
    m_gt = (age >= 126) & (age <= 252) & np.isfinite(F["sma_g"]) & (c > F["sma_g"]) & (prev_c <= SC.shift(F["sma_g"], 1)) & liq
    avoid = (age >= 25) & (age <= 33)
    for arm, m, cd in (("F10_IH", m_ih, COOLDOWN["F10"]), ("F10_AV", m_av, COOLDOWN["F10"]), ("F10_GT", m_gt, COOLDOWN["F10_GT"]),
                       ("F10_IH_AVOID", m_ih & ~avoid, COOLDOWN["F10"]), ("F10_AV_AVOID", m_av & ~avoid, COOLDOWN["F10"])):
        t, j = _events_from_mask(m, w0, t_hi, cd)
        out[arm] = dict(t=t, j=j, struct_low=F["l10"][t, j], native_floor=F["l10"][t, j], age=age[t, j])
    return out


def host_events(ctx: dict, w0: int, t_hi: int) -> dict:
    D, F = ctx["D"], ctx["F"]
    c, l, v = D["c"], D["l"], D["v"]
    T, N = c.shape
    down = F["down1"]
    cnt = np.zeros((T, N), dtype=int)
    for t in range(1, T):
        cnt[t] = np.where(down[t], cnt[t - 1] + 1, 0)
    cnt_prev = SC.shift(cnt.astype(float), 1)
    adr_rs = F["adr"] * c / 100.0
    up = (F["rs63"] >= 75.0) & F["up50"] & (c > F["sma200"])
    pull = (cnt_prev >= 2) & (cnt_prev <= 5) & (l <= F["ema21"]) & (c >= F["ema21"] - 0.5 * adr_rs)
    m1 = up & pull & (v <= 0.85 * F["vmed"]) & F["pool"]
    m2 = (F["rs63"] >= 80.0) & F["up50"] & (c > F["prev20h"]) & (F["dcr"] >= 0.6) & F["pool"]
    out = {}
    for arm, m in (("H1_PULLBACK", m1), ("H2_BREAKOUT20", m2)):
        t, j = _events_from_mask(m, w0, t_hi, COOLDOWN["HOST"])
        out[arm] = dict(t=t, j=j, struct_low=l[t, j], native_floor=np.full(len(t), np.nan))
    return out


def overnight_features(ctx: dict) -> tuple[np.ndarray, np.ndarray]:
    """ON60 / ID60: 60-session means (>= 40 obs) of open/prev_close - 1 and close/open - 1, bars <= t."""
    D = ctx["D"]
    o, c, prev = D["o"], D["c"], D["prev"]
    with np.errstate(all="ignore"):
        on = np.where((prev > 0) & (o > 0), o / prev - 1.0, np.nan)
        idr = np.where((o > 0) & np.isfinite(c), c / o - 1.0, np.nan)
    on = np.where(np.abs(on) < 0.3, on, np.nan)
    idr = np.where(np.abs(idr) < 0.3, idr, np.nan)
    return SC.rmean(on, 60, 40), SC.rmean(idr, 60, 40)


# ---- F13 announcements
_ORDER_CATS = {"Bagging/Receiving of orders/contracts", "Awarding of order(s)/contract(s)"}
_MERGER_CATS = {"Amalgamation/Merger", "Scheme of Arrangement"}
_POST_FACT_CATS = {"Allotment of Securities", "Record Date", "Copy of Newspaper Publication", "Trading Window", "Dividend"}


def classify_announcement(row: dict) -> str | None:
    """Event type for a NSE announcement row, or None. First-message logic is applied by the caller."""
    cat = str(row.get("category") or "")
    subj = str(row.get("subject") or "")
    s = (cat + " " + subj).lower()
    if cat in _ORDER_CATS:
        return "ORDER_WIN"
    if re.search(r"buy[- ]?back", s):
        if re.search(r"closure of buy|extinguish|record date|results of the buy", s) or cat in _POST_FACT_CATS:
            return None
        if "tender" in s:
            return "BUYBACK_TENDER"
        if "open market" in s:
            return "BUYBACK_OPEN_MARKET"
        return "BUYBACK_UNSPECIFIED"
    if cat not in _POST_FACT_CATS and re.search(r"\bbonus\b", s):
        return "BONUS"
    if cat not in _POST_FACT_CATS and re.search(r"sub-?division|stock split|split of (the )?(equity|face)|splitting", s):
        return "SPLIT"
    if re.search(r"open offer", s):
        return "OPEN_OFFER"
    if cat in _MERGER_CATS or (cat == "Outcome of Board Meeting" and re.search(r"amalgamation|merger", s)):
        return "MERGER"
    return None


def load_announcement_events(dates: list[str], syms, path: Path | None = None) -> list[dict]:
    """First message per (symbol, type) within 60 sessions. Each event: type, j, entry (session index), t (= entry-1), intraday flag."""
    sx = {str(s): k for k, s in enumerate(syms)}
    p = Path(path) if path else FEEDS / "announcements.jsonl"
    rows = []
    with open(p, encoding="utf-8") as fh:
        for line in fh:
            try:
                r = json.loads(line)
            except ValueError:
                continue
            if r.get("kind") != "ANNOUNCEMENT" or not r.get("ts"):
                continue
            ty = classify_announcement(r)
            j = sx.get(str(r.get("symbol")))
            if ty is None or j is None:
                continue
            rows.append((r["ts"], ty, j))
    rows.sort()
    last: dict = {}
    out = []
    for ts, ty, j in rows:
        e = entry_session(dates, ts)
        if e <= 0 or e >= len(dates):
            continue
        key = (j, ty)
        if key in last and e - last[key] < COOLDOWN["F13"]:
            continue
        last[key] = e
        d = ts[:10]
        sess = e - 1 >= 0 and dates[e - 1] == d
        intraday = bool(sess and "09:15:00" <= ts[11:19] <= "15:30:00")
        out.append(dict(type=ty, j=j, entry=e, t=e - 1, intraday=intraday, ts=ts))
    return out


# ---- F21 F&O positioning
def load_fo_arrays(dates: list[str], syms, path: Path | None = None) -> dict:
    T, N = len(dates), len(syms)
    ix = {d: i for i, d in enumerate(dates)}
    sx = {str(s): k for k, s in enumerate(syms)}
    oi = np.full((T, N), np.nan)
    basis = np.full((T, N), np.nan)
    p = Path(path) if path else FEEDS / "fo_oi.jsonl"
    with open(p, encoding="utf-8") as fh:
        for line in fh:
            r = json.loads(line)
            t = ix.get(r.get("date"))
            j = sx.get(str(r.get("symbol")))
            if t is None or j is None:
                continue
            if r.get("fut_oi") is not None:
                oi[t, j] = float(r["fut_oi"])
            if r.get("basis_pct") is not None:
                basis[t, j] = float(r["basis_pct"])
    return dict(oi=oi, basis=basis)


def load_short_deals(dates: list[str], syms, path: Path | None = None) -> np.ndarray:
    T, N = len(dates), len(syms)
    ix = {d: i for i, d in enumerate(dates)}
    sx = {str(s): k for k, s in enumerate(syms)}
    m = np.zeros((T, N), dtype=bool)
    p = Path(path) if path else FEEDS / "deals_short.jsonl"
    with open(p, encoding="utf-8") as fh:
        for line in fh:
            r = json.loads(line)
            t = ix.get(r.get("date"))
            j = sx.get(str(r.get("symbol")))
            if t is not None and j is not None:
                m[t, j] = True
    return m


def load_fii_up(dates: list[str], path: Path | None = None) -> tuple[np.ndarray, np.ndarray]:
    """((T,) up, (T,) known): FII net index-futures long ratio above its value 5 sessions earlier; known=False when either value is missing."""
    ix = {d: i for i, d in enumerate(dates)}
    ratio = np.full(len(dates), np.nan)
    p = Path(path) if path else FEEDS / "participant_oi.jsonl"
    with open(p, encoding="utf-8") as fh:
        for line in fh:
            r = json.loads(line)
            if r.get("participant") != "fii":
                continue
            t = ix.get(r.get("date"))
            lo, sh = r.get("future_index_long"), r.get("future_index_short")
            if t is None or lo is None or sh is None or (lo + sh) <= 0:
                continue
            ratio[t] = (lo - sh) / (lo + sh)
    prev = np.concatenate([np.full(5, np.nan), ratio[:-5]])
    known = np.isfinite(ratio) & np.isfinite(prev)
    return known & (ratio > prev), known


def f21_events(ctx: dict, fo: dict, short_deals: np.ndarray, fii: tuple, w0: int, t_hi: int) -> dict:
    F = ctx["F"]
    T, N = ctx["T"], ctx["N"]
    oi, basis = fo["oi"], fo["basis"]
    with np.errstate(all="ignore"):
        oi_chg = (oi / SC.shift(oi, 1) - 1.0) * 100.0
    oi_chg = np.where(np.isfinite(oi_chg), oi_chg, np.nan)
    oi_dz = SC.zprior(oi_chg, lb=20, minp=10)
    have = np.isfinite(oi) & np.isfinite(oi_chg)
    radr = F["ret_adr"]
    pool = F["pool"] & have
    dvz = F["dvz"]
    shift_basis = SC.shift(basis, 1)
    sd5 = rsum(short_deals.astype(float), 5) > 0
    fu = fii[0][:, None]
    known_fii = fii[1][:, None]
    arms = {
        "LONG_BUILD": pool & (radr >= 0.5) & (oi_chg >= 3.0),
        "SHORT_COVER": pool & (radr >= 1.0) & (oi_chg <= -3.0),
        "SHORT_BUILD": pool & (radr <= -0.5) & (oi_chg >= 3.0),
        "LONG_UNWIND": pool & (radr <= -0.5) & (oi_chg <= -3.0),
        "T5A_SHORT_BUILD_DELIVERY": pool & (oi_dz >= 1.5) & np.isfinite(basis) & (basis < shift_basis) & (dvz >= 1.0),
        "PRICE_UP_ONLY": pool & (radr >= 0.5),
        "PRICE_UP1_ONLY": pool & (radr >= 1.0),
    }
    arms["SHORT_COVER_SHORTDEAL"] = arms["SHORT_COVER"] & sd5
    arms["LONG_BUILD_FII_UP"] = arms["LONG_BUILD"] & fu
    arms["LONG_BUILD_FII_DN"] = arms["LONG_BUILD"] & ~fu & known_fii
    arms["SHORT_COVER_FII_UP"] = arms["SHORT_COVER"] & fu
    arms["SHORT_COVER_FII_DN"] = arms["SHORT_COVER"] & ~fu & known_fii
    out = {}
    for name, m in arms.items():
        t, j = _events_from_mask(m, w0, t_hi, COOLDOWN["F21"])
        out["F21_" + name] = dict(t=t, j=j, struct_low=SC.rmin(ctx["D"]["l"], 3, 3)[t, j], native_floor=np.full(len(t), np.nan))
    return out


# ====================================================================== forward bars, trades and controls
FWD_ARRAYS = ("O", "H", "L", "C", "S5", "E10", "E21", "RL5")


def _fwd_sources(ctx: dict) -> dict:
    D, F = ctx["D"], ctx["F"]
    return dict(O=D["o"], H=D["h"], L=D["l"], C=D["c"], S5=F["sma5"], E10=F["ema10"], E21=F["ema21"], RL5=F["rl5"])


def gather_fwd(ctx: dict, t_arr, j_arr, K: int = MAX_K) -> dict:
    T = ctx["T"]
    src = _fwd_sources(ctx)
    t_arr = np.asarray(t_arr, dtype=int)
    j_arr = np.asarray(j_arr, dtype=int)
    pos = t_arr[:, None] + 1 + np.arange(K)[None, :]
    beyond = pos > T - 1
    pos = np.minimum(pos, T - 1)
    out = {}
    for name, arr in src.items():
        a = arr[pos, j_arr[:, None]].astype(np.float64)
        a[beyond] = np.nan
        out[name] = a
    return out


def entry_refs(ctx: dict, mode: str, t_arr, j_arr, adr_rs):
    D = ctx["D"]
    c = D["c"][t_arr, j_arr]
    if mode == "E2":
        return c.copy()
    if mode == "E1":
        return tick_up(D["h"][t_arr, j_arr])
    if mode == "E3":
        return floor_tick(c - 0.5 * adr_rs)
    raise ValueError(mode)


def build_event_block(ctx: dict, ev: dict) -> dict:
    """Per-arm precomputation reused by every cell: signal-day ADR in rupees, tier, forward bars."""
    D, F = ctx["D"], ctx["F"]
    t, j = ev["t"], ev["j"]
    adr_rs = F["adr"][t, j] * D["c"][t, j] / 100.0
    return dict(t=t, j=j, adr_rs=adr_rs, tier=F["tier_ix"][t, j].astype(int), fwd=gather_fwd(ctx, t, j),
                struct_low=np.asarray(ev["struct_low"], dtype=float), native_floor=np.asarray(ev["native_floor"], dtype=float))


def draw_controls(ctx: dict, blk: dict, arm: str, k_ctrl: int = K_CTRL) -> dict:
    """K matched random controls per (signal session, tier) from the liquid pool minus the arm's own signal stocks."""
    F = ctx["F"]
    t, j, tier = blk["t"], blk["j"], blk["tier"]
    k_ctrl = int(min(k_ctrl, max(10, 150000 // max(len(t), 1))))
    pool = F["pool"]
    tier_ix = F["tier_ix"]
    sig = {}
    for ti, ji in zip(t.tolist(), j.tolist()):
        sig.setdefault(ti, set()).add(ji)
    rng = np.random.default_rng(SEED + (zlib.crc32(arm.encode()) & 0xFFFF))
    groups: dict = {}
    for i in range(len(t)):
        groups.setdefault((int(t[i]), int(tier[i])), []).append(i)
    ev_idx, ct, cj = [], [], []
    for (ti, tr), members in sorted(groups.items()):
        cand = np.nonzero(pool[ti] & (tier_ix[ti] == tr))[0]
        cand = np.array([x for x in cand if x not in sig.get(ti, ())], dtype=int)
        if len(cand) < 5:
            cand = np.array([x for x in np.nonzero(pool[ti])[0] if x not in sig.get(ti, ())], dtype=int)
        if len(cand) < 3:
            continue
        pick = rng.choice(cand, size=min(k_ctrl, len(cand)), replace=False)
        for i in members:
            ev_idx.extend([i] * len(pick))
            ct.extend([ti] * len(pick))
            cj.extend(pick.tolist())
    ev_idx = np.array(ev_idx, dtype=int)
    ct = np.array(ct, dtype=int)
    cj = np.array(cj, dtype=int)
    D, F = ctx["D"], ctx["F"]
    adr_c = F["adr"][ct, cj] * D["c"][ct, cj] / 100.0 if len(ct) else np.array([])
    return dict(ev_idx=ev_idx, t=ct, j=cj, adr_rs=adr_c, tier=F["tier_ix"][ct, cj].astype(int) if len(ct) else np.array([], dtype=int))


IPO_AGE_EDGES = [5, 15, 76, 126, 253]


def ipo_bucket(age) -> np.ndarray:
    """Age bucket of an IPO in sessions since listing: 5-14, 15-75, 76-125, 126-252."""
    return np.searchsorted(IPO_AGE_EDGES, np.asarray(age, dtype=float), side="right")


def draw_ipo_controls(ctx: dict, blk: dict, ev: dict, arm: str, k_ctrl: int = 30) -> dict:
    """Second baseline for F10: liquid IPOs of the same age bucket on the same session that carry no signal (fewer than 3 -> no control)."""
    F = ctx["F"]
    k0 = ctx["listing_idx"]
    t, j = blk["t"], blk["j"]
    bucket_ev = ipo_bucket(ev["age"])
    sig: dict = {}
    for ti, ji in zip(t.tolist(), j.tolist()):
        sig.setdefault(ti, set()).add(ji)
    rng = np.random.default_rng(SEED + 4242 + (zlib.crc32(arm.encode()) & 0xFFFF))
    groups: dict = {}
    for i in range(len(t)):
        groups.setdefault((int(t[i]), int(bucket_ev[i])), []).append(i)
    ev_idx, ct, cj = [], [], []
    for (ti, b), members in sorted(groups.items()):
        age_t = np.where(k0 >= 0, ti - k0 + 1, -1)
        cand = np.nonzero(F["liq_y"][ti] & (k0 >= 0) & (ipo_bucket(age_t) == b) & (age_t >= IPO_AGE_EDGES[0]))[0]
        cand = np.array([x for x in cand if x not in sig.get(ti, ())], dtype=int)
        if len(cand) < 3:
            continue
        pick = rng.choice(cand, size=min(k_ctrl, len(cand)), replace=False)
        for i in members:
            ev_idx.extend([i] * len(pick))
            ct.extend([ti] * len(pick))
            cj.extend(pick.tolist())
    ev_idx = np.array(ev_idx, dtype=int)
    ct = np.array(ct, dtype=int)
    cj = np.array(cj, dtype=int)
    D = ctx["D"]
    adr_c = F["adr"][ct, cj] * D["c"][ct, cj] / 100.0 if len(ct) else np.array([])
    return dict(ev_idx=ev_idx, t=ct, j=cj, adr_rs=adr_c, tier=F["tier_ix"][ct, cj].astype(int) if len(ct) else np.array([], dtype=int))


def _gather_ctrl_fwd(ctx: dict, ctrl: dict) -> dict:
    return gather_fwd(ctx, ctrl["t"], ctrl["j"]) if len(ctrl["t"]) else {k: np.zeros((0, MAX_K)) for k in FWD_ARRAYS}


def event_trades(ctx: dict, blk: dict, entry: str, stop_kind: str, exit_name: str) -> dict:
    ref = entry_refs(ctx, entry, blk["t"], blk["j"], blk["adr_rs"])
    stop_entry_ref = ref
    stop = stop_levels(stop_kind, stop_entry_ref, blk["struct_low"], blk["native_floor"], blk["adr_rs"])
    with np.errstate(all="ignore"):
        sd_adr = (ref - stop) / blk["adr_rs"]
    skip = (sd_adr < MIN_NAT_RISK_ADR) if stop_kind == "NAT" else np.zeros(len(ref), dtype=bool)
    stop = np.where(skip, np.nan, stop)
    sim = simulate(entry, ref, stop, blk["adr_rs"], blk["tier"], blk["fwd"], exit_name)
    return dict(sim=sim, ref=ref, stop=stop, sd_adr=sd_adr)


def control_means(ctx: dict, blk: dict, ctrl: dict, ctrl_fwd: dict, tr: dict, entry: str, exit_name: str):
    """Per-event mean netR / netADR of filled matched controls (NaN when < 3 filled)."""
    M = len(blk["t"])
    outR = np.full(M, np.nan)
    outA = np.full(M, np.nan)
    if len(ctrl["ev_idx"]) == 0:
        return outR, outA
    ev_idx = ctrl["ev_idx"]
    D = ctx["D"]
    sd = tr["sd_adr"][ev_idx]
    chunk = 120000
    sums_r = np.zeros(M)
    sums_a = np.zeros(M)
    cnt = np.zeros(M)
    for a in range(0, len(ev_idx), chunk):
        sl = slice(a, a + chunk)
        ct, cj = ctrl["t"][sl], ctrl["j"][sl]
        adr_c = ctrl["adr_rs"][sl]
        ref = entry_refs(ctx, entry, ct, cj, adr_c)
        stop = ref - sd[sl] * adr_c
        B = {k: v[sl] for k, v in ctrl_fwd.items()}
        sim = simulate(entry, ref, stop, adr_c, ctrl["tier"][sl], B, exit_name)
        f = sim["filled"] & np.isfinite(sd[sl])
        e = ev_idx[sl]
        np.add.at(sums_r, e[f], sim["netR"][f])
        np.add.at(sums_a, e[f], sim["netADR"][f])
        np.add.at(cnt, e[f], 1.0)
    okc = cnt >= 3
    outR[okc] = sums_r[okc] / cnt[okc]
    outA[okc] = sums_a[okc] / cnt[okc]
    return outR, outA


def eval_trade_cell(ctx: dict, cell: dict, blk: dict, ctrl: dict, ctrl_fwd: dict, half: np.ndarray, seed: int, ctrl2: dict | None = None,
                    ctrl2_fwd: dict | None = None) -> dict:
    t0 = time.time()
    entry, exit_name, stop_kind = cell["entry"], cell["exit"], cell["stop"]
    tr = event_trades(ctx, blk, entry, stop_kind, exit_name)
    sim = tr["sim"]
    M = len(blk["t"])
    f = sim["filled"]
    n = int(f.sum())
    res = dict(cell_id=cell["cell_id"], family=cell["family"], arm=cell["arm"], entry=entry, exit=exit_name, stop=stop_kind,
               n_signals=M, n_filled=n, fill_rate=_f(n / M) if M else None)
    if n < 5:
        res.update(sessions=int(len(np.unique(blk["t"][f]))) if n else 0, status="TOO_FEW", p_abs=1.0, p_lift=1.0)
        return res
    r = sim["netR"][f]
    a = sim["netADR"][f]
    g = sim["grossR"][f]
    tt, jj = blk["t"][f], blk["j"][f]
    cR, cA = control_means(ctx, blk, ctrl, ctrl_fwd, tr, entry, exit_name)
    cR, cA = cR[f], cA[f]
    pair = np.isfinite(cR) & np.isfinite(cA)
    mean_r, lo_r, hi_r, p_abs = two_way_ci(r, tt, jj, seed)
    mean_a, lo_a, hi_a, _ = two_way_ci(a, tt, jj, seed + 1)
    h0, h1 = half[tt] == 0, half[tt] == 1
    half_abs = [_f(r[h0].mean()) if h0.sum() >= 5 else None, _f(r[h1].mean()) if h1.sum() >= 5 else None]
    lift = dict(n_paired=int(pair.sum()))
    if pair.sum() >= 5:
        dR, dA = r[pair] - cR[pair], a[pair] - cA[pair]
        m_l, lo_l, hi_l, p_l = two_way_ci(dR, tt[pair], jj[pair], seed + 2)
        m_la, lo_la, hi_la, _ = two_way_ci(dA, tt[pair], jj[pair], seed + 3)
        p0, p1 = h0[pair], h1[pair]
        half_lift = [_f(dR[p0].mean()) if p0.sum() >= 5 else None, _f(dR[p1].mean()) if p1.sum() >= 5 else None]
        lift.update(lift_R=_f(m_l), lift_R_ci95=[_f(lo_l), _f(hi_l)] if lo_l is not None else None, p_lift=p_l if p_l is not None else 1.0,
                    lift_ADR=_f(m_la), lift_ADR_ci95=[_f(lo_la), _f(hi_la)] if lo_la is not None else None,
                    control_mean_R=_f(cR[pair].mean()), control_mean_ADR=_f(cA[pair].mean()), lift_by_half=half_lift)
    else:
        lift.update(lift_R=None, lift_R_ci95=None, p_lift=1.0, lift_ADR=None, lift_ADR_ci95=None, control_mean_R=None, control_mean_ADR=None,
                    lift_by_half=[None, None])
    if ctrl2 is not None and len(ctrl2["ev_idx"]):
        cR2, cA2 = control_means(ctx, blk, ctrl2, ctrl2_fwd, tr, entry, exit_name)
        cR2, cA2 = cR2[f], cA2[f]
        pr2 = np.isfinite(cR2) & np.isfinite(cA2)
        if pr2.sum() >= 10:
            m2, lo2, hi2, _ = two_way_ci(r[pr2] - cR2[pr2], tt[pr2], jj[pr2], seed + 8)
            m2a, lo2a, hi2a, _ = two_way_ci(a[pr2] - cA2[pr2], tt[pr2], jj[pr2], seed + 9)
            lift.update(n_paired_ipo_age=int(pr2.sum()), lift_vs_ipo_age_R=_f(m2), lift_vs_ipo_age_R_ci95=[_f(lo2), _f(hi2)] if lo2 is not None else None,
                        lift_vs_ipo_age_ADR=_f(m2a), lift_vs_ipo_age_ADR_ci95=[_f(lo2a), _f(hi2a)] if lo2a is not None else None)
        else:
            lift.update(n_paired_ipo_age=int(pr2.sum()), lift_vs_ipo_age_R=None, lift_vs_ipo_age_R_ci95=None, lift_vs_ipo_age_ADR=None, lift_vs_ipo_age_ADR_ci95=None)
    sess = int(len(np.unique(tt)))
    res.update(
        sessions=sess, mean_net_R=_f(mean_r), net_R_ci95=[_f(lo_r), _f(hi_r)] if lo_r is not None else None, p_abs=p_abs if p_abs is not None else 1.0,
        mean_gross_R=_f(g.mean()), mean_net_ADR=_f(mean_a), net_ADR_ci95=[_f(lo_a), _f(hi_a)] if lo_a is not None else None,
        win_rate=_f((r > 0).mean()), median_net_R=_f(np.median(r)), p_ge_1R=_f((r >= 1.0).mean()),
        stop_out_rate=_f(np.isin(sim["kind"][f], (1, 2)).mean()), mean_hold_days=_f(sim["day"][f].mean(), 2),
        mean_risk_ADR=_f(np.nanmean(tr["sd_adr"][f]), 3), mean_by_half=half_abs, n_by_half=[int(h0.sum()), int(h1.sum())], **lift,
        runtime_s=_f(time.time() - t0, 2))
    return res


def finalize_section(results: dict, cells: list[dict]) -> None:
    """BH-FDR across ALL cells of the section, then verdicts. Mutates results in place."""
    ids = [c["cell_id"] for c in cells]
    trade_ids = [i for i in ids if results[i].get("kind") != "chooser"]
    qa = dict(zip(trade_ids, bh_q([results[i].get("p_abs", 1.0) for i in trade_ids])))
    ql = dict(zip(ids, bh_q([results[i].get("p_lift", 1.0) for i in ids])))
    for cid in ids:
        r = results[cid]
        r["q_abs"] = _f(qa[cid]) if cid in qa else None
        r["q_lift"] = _f(ql[cid])
        if r.get("kind") == "chooser":
            ok = r.get("n", 0) >= MIN_N and r.get("sessions", 0) >= MIN_SESS and r.get("diff_ci95") is not None
            both = all(x is not None and x > 0 for x in r.get("diff_by_half", [None, None]))
            r["power"] = "OK" if (r.get("n", 0) >= MIN_N and r.get("sessions", 0) >= MIN_SESS) else "UNDERPOWERED"
            r["verdict"] = "LIFT ONLY" if (ok and r["diff_ci95"][0] > 0 and r["q_lift"] <= FDR and both) else "NO EDGE SEEN"
            # stricter reading (added after the first look): the chooser must also beat fixed E3 and a share-matched random mix
            c3, cm = r.get("diff_vs_fixed_E3_ci95"), r.get("diff_vs_share_matched_mix_ci95")
            strict = r["verdict"] == "LIFT ONLY" and c3 is not None and c3[0] > 0 and cm is not None and cm[0] > 0
            r["verdict_strict"] = "LIFT ONLY" if strict else "NO EDGE SEEN"
            continue
        if r.get("status") == "TOO_FEW" or "mean_net_R" not in r:
            r["verdict"], r["power"] = "NO EDGE SEEN", "UNDERPOWERED"
            continue
        abs_lo = r["net_R_ci95"][0] if r.get("net_R_ci95") else None
        lift_lo = r["lift_R_ci95"][0] if r.get("lift_R_ci95") else None
        lift_adr_lo = r["lift_ADR_ci95"][0] if r.get("lift_ADR_ci95") else None
        r["verdict"], r["power"] = verdict_trade(r["n_filled"], r["sessions"], abs_lo, r["q_abs"], r["mean_by_half"], lift_lo, r["q_lift"],
                                                 r["lift_by_half"], lift_adr_lo)


def best_cells(results: dict, cells: list[dict]) -> dict:
    out = {}
    fams = sorted({c["family"] for c in cells})
    for fam in fams:
        cand = [results[c["cell_id"]] for c in cells if c["family"] == fam and results[c["cell_id"]].get("kind") != "chooser"
                and results[c["cell_id"]].get("n_filled", 0) >= MIN_N and results[c["cell_id"]].get("sessions", 0) >= MIN_SESS
                and results[c["cell_id"]].get("mean_net_R") is not None]
        if not cand:
            out[fam] = None
            continue
        b = max(cand, key=lambda r: r["mean_net_R"])
        bl = max([r for r in cand if r.get("lift_R") is not None] or [b], key=lambda r: r.get("lift_R") if r.get("lift_R") is not None else -9)
        keep = ("cell_id", "n_filled", "sessions", "mean_net_R", "net_R_ci95", "mean_net_ADR", "net_ADR_ci95", "lift_R", "lift_R_ci95", "lift_ADR",
                "lift_ADR_ci95", "q_abs", "q_lift", "mean_by_half", "lift_by_half", "verdict", "stop_out_rate", "fill_rate")
        out[fam] = dict(best_by_mean_net_R={k: b.get(k) for k in keep}, best_by_lift_R={k: bl.get(k) for k in keep})
    # chooser cells
    ch = [results[c["cell_id"]] for c in cells if c.get("kind") == "chooser" and results[c["cell_id"]].get("n", 0) > 0]
    if ch:
        b = max(ch, key=lambda r: r["diff_ADR"] if r.get("diff_ADR") is not None else -9)
        out["F22"] = dict(best_chooser={k: b.get(k) for k in ("cell_id", "n", "sessions", "diff_ADR", "diff_ci95", "diff_R", "q_lift", "diff_by_half", "verdict",
                                                              "verdict_strict", "diff_vs_fixed_E3_ADR", "diff_vs_fixed_E3_ci95", "diff_vs_share_matched_mix_ADR",
                                                              "diff_vs_share_matched_mix_ci95", "fixed_E2_mean_ADR", "fixed_E3_mean_ADR", "chosen_mean_ADR")})
    return out


# ====================================================================== F22 chooser cells
def eval_chooser_cell(ctx: dict, cell: dict, blk: dict, on60: np.ndarray, id60: np.ndarray, half: np.ndarray, seed: int) -> dict:
    exit_name = cell["exit"]
    t, j = blk["t"], blk["j"]
    feat_id = id60[t, j]
    feat_on = on60[t, j]
    have = np.isfinite(feat_id) & np.isfinite(feat_on)
    # shared stop anchored to the signal close (E2 reference), identical for E2 and E3
    ref2 = entry_refs(ctx, "E2", t, j, blk["adr_rs"])
    stop = stop_levels("SC", ref2, blk["struct_low"], blk["native_floor"], blk["adr_rs"])
    s2 = simulate("E2", ref2, stop, blk["adr_rs"], blk["tier"], blk["fwd"], exit_name)
    ref3 = entry_refs(ctx, "E3", t, j, blk["adr_rs"])
    s3 = simulate("E3", ref3, stop, blk["adr_rs"], blk["tier"], blk["fwd"], exit_name)
    v2 = np.where(s2["filled"], s2["netADR"], np.nan)
    v3 = np.where(s3["filled"], s3["netADR"], 0.0)          # an unfilled limit earns nothing
    r2 = np.where(s2["filled"], s2["netR"], np.nan)
    r3 = np.where(s3["filled"], s3["netR"], 0.0)
    use3 = (feat_id < 0) if cell["entry"].startswith("A_") else (feat_id >= 0)
    chosen = np.where(use3, v3, v2)
    chosen_r = np.where(use3, r3, r2)
    ok = have & np.isfinite(v2)
    res = dict(cell_id=cell["cell_id"], kind="chooser", family="F22", arm=cell["arm"], chooser=cell["entry"], exit=exit_name,
               n_events=int(len(t)), n=int(ok.sum()), sessions=int(len(np.unique(t[ok]))) if ok.any() else 0)
    if ok.sum() < 5:
        res.update(status="TOO_FEW", p_lift=1.0, diff_by_half=[None, None])
        return res
    d = chosen[ok] - v2[ok]
    dr = chosen_r[ok] - r2[ok]
    dcoin = chosen[ok] - 0.5 * (v2[ok] + v3[ok])
    share = float(use3[ok].mean())
    d_e3 = chosen[ok] - v3[ok]                                           # vs fixed E3 (added after the first look; see LIMITS)
    d_mix = chosen[ok] - (share * v3[ok] + (1.0 - share) * v2[ok])        # vs a random chooser with the same E3 share
    f3 = ok & s3["filled"]
    d_fill = (v3[f3] - v2[f3]) if f3.any() else np.array([])             # E3 minus E2 on the same events, E3 filled only
    tt, jj = t[ok], j[ok]
    m, lo, hi, p = two_way_ci(d, tt, jj, seed)
    mr, lor, hir, _ = two_way_ci(dr, tt, jj, seed + 1)
    mc, loc, hic, _ = two_way_ci(dcoin, tt, jj, seed + 2)
    m3, lo3, hi3, _ = two_way_ci(d_e3, tt, jj, seed + 4)
    mm, lom, him, _ = two_way_ci(d_mix, tt, jj, seed + 5)
    if len(d_fill) >= 5:
        mf, lof, hif, _ = two_way_ci(d_fill, t[f3], j[f3], seed + 6)
    else:
        mf = lof = hif = None
    h0, h1 = half[tt] == 0, half[tt] == 1
    res.update(
        diff_ADR=_f(m), diff_ci95=[_f(lo), _f(hi)] if lo is not None else None, p_lift=p if p is not None else 1.0,
        diff_R=_f(mr), diff_R_ci95=[_f(lor), _f(hir)] if lor is not None else None,
        diff_vs_coin_ADR=_f(mc), diff_vs_coin_ci95=[_f(loc), _f(hic)] if loc is not None else None,
        diff_by_half=[_f(d[h0].mean()) if h0.sum() >= 5 else None, _f(d[h1].mean()) if h1.sum() >= 5 else None],
        diff_vs_fixed_E3_ADR=_f(m3), diff_vs_fixed_E3_ci95=[_f(lo3), _f(hi3)] if lo3 is not None else None,
        diff_vs_share_matched_mix_ADR=_f(mm), diff_vs_share_matched_mix_ci95=[_f(lom), _f(him)] if lom is not None else None,
        e3_filled_only_minus_e2_ADR=_f(mf), e3_filled_only_minus_e2_ci95=[_f(lof), _f(hif)] if lof is not None else None,
        share_E3_chosen=_f(use3[ok].mean()), e3_fill_rate=_f(s3["filled"][ok].mean()),
        fixed_E2_mean_ADR=_f(v2[ok].mean()), fixed_E3_mean_ADR=_f(v3[ok].mean()), chosen_mean_ADR=_f(chosen[ok].mean()),
        fixed_E2_mean_R=_f(r2[ok].mean()), fixed_E3_mean_R=_f(r3[ok].mean()), chosen_mean_R=_f(chosen_r[ok].mean()))
    return res


def overnight_persistence(ctx: dict, id60: np.ndarray, on60: np.ndarray, w0: int, t_hi: int, step: int = 21, fwd: int = 20) -> dict:
    """Cross-sectional Spearman rank correlation of ID60 / ON60 at t with the mean open->close return over the next `fwd` sessions."""
    D, F = ctx["D"], ctx["F"]
    o, c = D["o"], D["c"]
    with np.errstate(all="ignore"):
        idr = np.where((o > 0) & np.isfinite(c), c / o - 1.0, np.nan)
        onr = np.where((D["prev"] > 0) & (o > 0), o / D["prev"] - 1.0, np.nan)
    idr = np.where(np.abs(idr) < 0.3, idr, np.nan)
    onr = np.where(np.abs(onr) < 0.3, onr, np.nan)
    out = {}
    for name, feat, tgt in (("ID60_vs_next_ID", id60, idr), ("ON60_vs_next_ON", on60, onr)):
        rhos = []
        for t in range(w0, t_hi - fwd + 1, step):
            m = F["pool"][t] & np.isfinite(feat[t])
            if not m.any():
                continue
            with warnings.catch_warnings():
                warnings.simplefilter("ignore", RuntimeWarning)
                nxt = np.nanmean(tgt[t + 1:t + 1 + fwd], axis=0)
            m = m & np.isfinite(nxt)
            if m.sum() < 50:
                continue
            a = np.argsort(np.argsort(feat[t][m])).astype(float)
            b = np.argsort(np.argsort(nxt[m])).astype(float)
            rhos.append(float(np.corrcoef(a, b)[0, 1]))
        rhos = np.array(rhos)
        out[name] = dict(snapshots=int(len(rhos)), mean_rho=_f(rhos.mean()) if len(rhos) else None,
                         t_stat=_f(rhos.mean() / (rhos.std(ddof=1) / np.sqrt(len(rhos)))) if len(rhos) > 2 and rhos.std(ddof=1) > 0 else None)
    return out


def f22_descriptive(ctx: dict, on60: np.ndarray, id60: np.ndarray, t: int) -> dict:
    m = ctx["F"]["pool"][t] & np.isfinite(on60[t]) & np.isfinite(id60[t])
    return dict(session=ctx["dates"][t], n_stocks=int(m.sum()), median_ON60_pct=_f(np.median(on60[t][m]) * 100, 4),
                median_ID60_pct=_f(np.median(id60[t][m]) * 100, 4), share_ID60_negative=_f((id60[t][m] < 0).mean()))


# ====================================================================== section runners
def _half_array(t_arr: np.ndarray, T: int) -> np.ndarray:
    if len(t_arr) == 0:
        return np.zeros(T, dtype=np.int8)
    mid = float(np.median(t_arr))
    return (np.arange(T) > mid).astype(np.int8)


def run_arms(ctx: dict, arm_events: dict, cells: list[dict], log, seed_base: int = 0) -> dict:
    """Evaluate every trade cell whose arm has events; blocks and controls are built once per arm."""
    T = ctx["T"]
    results: dict = {}
    by_arm: dict = {}
    for c in cells:
        if c["kind"] == "trade":
            by_arm.setdefault(c["arm"], []).append(c)
    for arm, acells in by_arm.items():
        ev = arm_events.get(arm)
        if ev is None or len(ev["t"]) == 0:
            for c in acells:
                results[c["cell_id"]] = dict(cell_id=c["cell_id"], family=c["family"], arm=arm, entry=c["entry"], exit=c["exit"], stop=c["stop"],
                                             n_signals=0, n_filled=0, sessions=0, status="NO_SIGNALS", p_abs=1.0, p_lift=1.0)
            log(f"  {arm}: 0 signals")
            continue
        t0 = time.time()
        blk = build_event_block(ctx, ev)
        ctrl = draw_controls(ctx, blk, arm)
        cfwd = _gather_ctrl_fwd(ctx, ctrl)
        half = _half_array(ev["t"], T)
        ctrl2 = cfwd2 = None
        if "age" in ev:
            ctrl2 = draw_ipo_controls(ctx, blk, ev, arm)
            cfwd2 = _gather_ctrl_fwd(ctx, ctrl2)
        log(f"  {arm}: {len(ev['t'])} signals, {len(ctrl['t'])} control trades ({time.time() - t0:.1f}s)")
        for k, c in enumerate(acells):
            results[c["cell_id"]] = eval_trade_cell(ctx, c, blk, ctrl, cfwd, half, SEED + seed_base + 31 * (zlib.crc32(c["cell_id"].encode()) % 1000), ctrl2, cfwd2)
        log(f"  {arm}: {len(acells)} cells done ({time.time() - t0:.1f}s)")
        del cfwd
    return results


def event_counts(arm_events: dict) -> dict:
    return {a: int(len(e["t"])) for a, e in arm_events.items()}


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


def run_discovery(cache: Path | None = None, progress: bool = True) -> dict:
    prereg = require_prereg(PREREG_PATH)
    require_script_hash(prereg)                 # audit M3
    log_run_start(RUNS_LOG, prereg, PREREG_PATH, section="discovery")
    t_start = time.time()

    def log(msg):
        if progress:
            print(f"[{time.strftime('%H:%M:%S')}] {msg}", flush=True)

    all_dates_n = _count_sessions(DISC_START, DISC_END)
    D0 = load_panel(DISC_END, all_dates_n + WARMUP, cache)
    if D0["dates"][-1] > DISC_END:
        raise RuntimeError("discovery panel contains locked-year bars")
    D = prefilter_columns(D0)
    del D0
    dates = D["dates"]
    log(f"discovery panel {len(dates)} sessions {dates[0]}..{dates[-1]}, {D['c'].shape[1]} liquid-capable symbols")
    listing = load_listing_index(dates, D["syms"], D["c"])
    ctx = build_context(D, listing)
    T = ctx["T"]
    w0 = bisect.bisect_left(dates, DISC_START)
    t_hi = T - 1 - MAX_K
    log(f"features done; signals {dates[w0]}..{dates[t_hi]} (last signal leaves {MAX_K} observed sessions); IPOs identified: {int((ctx['listing_idx'] >= 0).sum())}")
    cells = [c for c in declared_cells() if c["section"] == "discovery"]
    arm_events: dict = {}
    idx_close = load_index_close(dates)
    base = f16_base(ctx, idx_close)
    for rs, dd in F16_DIALS:
        arm_events[f"F16_D{rs}_{dd}"] = f16_events(ctx, base, rs, dd, w0, t_hi)
    arm_events["F16_NODIV"] = f16_events(ctx, base, F16_PRIMARY[0], F16_PRIMARY[1], w0, t_hi, nodiv=True)
    arm_events.update(f10_events(ctx, w0, t_hi))
    hosts = host_events(ctx, w0, t_hi)
    counts = event_counts(arm_events)
    counts.update({"HOST_" + k: int(len(v["t"])) for k, v in hosts.items()})
    log(f"signal counts: {counts}")
    results = run_arms(ctx, arm_events, cells, log)

    # F22
    on60, id60 = overnight_features(ctx)
    for hname, hev in hosts.items():
        blk = build_event_block(ctx, hev)
        half = _half_array(hev["t"], T)
        for c in [c for c in cells if c["kind"] == "chooser" and c["arm"] == hname]:
            results[c["cell_id"]] = eval_chooser_cell(ctx, c, blk, on60, id60, half, SEED + 977 + zlib.crc32(c["cell_id"].encode()) % 1000)
    log("F22 chooser cells done")
    finalize_section(results, cells)
    persistence = overnight_persistence(ctx, id60, on60, w0, t_hi)
    desc = f22_descriptive(ctx, on60, id60, t_hi)
    ipo_in_window = int(((ctx["listing_idx"] >= w0 - 252) & (ctx["listing_idx"] <= t_hi)).sum())
    out = dict(
        section="discovery", window=[dates[w0], dates[t_hi]], panel=[dates[0], dates[-1]], n_symbols=ctx["N"], n_cells=len(cells),
        signal_counts=counts, cells=results, best=best_cells(results, cells), f22_persistence=persistence, f22_descriptive=desc,
        ipos_identified_listed_in_window_or_prior_year=ipo_in_window, f16_index_first_valid_state=_first_valid_index(base, dates),
        verdict_counts=_verdict_counts(results), runtime_s=_f(time.time() - t_start, 1), prereg_sha256=prereg["protocol_sha256"])
    return out


def _first_valid_index(base: dict, dates: list[str]) -> str | None:
    ok = np.isfinite(base["maxdd10"])
    return dates[int(np.argmax(ok))] if ok.any() else None


def _count_sessions(a: str, b: str) -> int:
    import bhav_store as BS
    ds = [d for d, _ in BS.sessions(upto=b)]
    return bisect.bisect_right(ds, b) - bisect.bisect_left(ds, a)


def _verdict_counts(results: dict) -> dict:
    out: dict = {}
    for r in results.values():
        out[r.get("verdict")] = out.get(r.get("verdict"), 0) + 1
    return out


def leakage_ar(ctx: dict, events: list[dict]) -> dict:
    """AR(-20,-1): mean 20-session return before the signal session minus the same-window median return of the liquid pool."""
    c, pool = ctx["D"]["c"], ctx["F"]["pool"]
    vals = []
    for e in events:
        t, j = e["t"], e["j"]
        if t < 21 or not np.isfinite(c[t - 20, j]) or not np.isfinite(c[t, j]):
            continue
        with np.errstate(all="ignore"):
            rr = c[t] / c[t - 20] - 1.0
        m = pool[t] & np.isfinite(rr)
        if m.sum() < 50:
            continue
        vals.append(rr[j] - np.median(rr[m]))
    return dict(n=len(vals), mean_AR_pre20=_f(np.mean(vals)) if vals else None, median_AR_pre20=_f(np.median(vals)) if vals else None)


def run_locked(progress: bool = True) -> dict:
    """F13 and F21: feeds exist only inside the locked year. Labelled 'in-locked-year, exploratory, not for selection'."""
    prereg = require_prereg(PREREG_PATH)
    require_script_hash(prereg)                 # audit M3
    log_run_start(RUNS_LOG, prereg, PREREG_PATH, section="locked_exploratory")
    t_start = time.time()

    def log(msg):
        if progress:
            print(f"[{time.strftime('%H:%M:%S')}] {msg}", flush=True)

    n_sess = _count_sessions("2026-07-01", LOCK_END) + WARMUP
    D0 = load_panel(LOCK_END, n_sess, None)
    D = prefilter_columns(D0)
    del D0
    dates = D["dates"]
    ctx = build_context(D, None)
    T = ctx["T"]
    log(f"locked-year panel {len(dates)} sessions {dates[0]}..{dates[-1]}; auction rows masked {ctx['F']['auction_rows_masked']}")
    cells = [c for c in declared_cells() if c["section"] == "locked_exploratory"]
    arm_events: dict = {}
    # ---- F13
    ann = load_announcement_events(dates, ctx["syms"])
    pool = ctx["F"]["pool"]
    ann = [e for e in ann if 0 <= e["t"] < T - 1 and pool[e["t"], e["j"]]]
    by_type: dict = {}
    for e in ann:
        by_type.setdefault(e["type"], []).append(e)
    first_ann_session = min((e["entry"] for e in ann), default=None)
    for ty in F13_TYPES + ["ALL_EVENTS"]:
        evs = ann if ty == "ALL_EVENTS" else by_type.get(ty, [])
        t = np.array([e["t"] for e in evs], dtype=int)
        j = np.array([e["j"] for e in evs], dtype=int)
        if len(t):
            keep = SC.apply_cooldown(t, j, cooldown=1)
            t, j = t[keep], j[keep]
        l3 = SC.rmin(ctx["D"]["l"], 3, 3)
        arm_events["F13_" + ty] = dict(t=t, j=j, struct_low=l3[t, j] if len(t) else np.array([]), native_floor=np.full(len(t), np.nan))
    # ---- F21
    fo = load_fo_arrays(dates, ctx["syms"])
    sd = load_short_deals(dates, ctx["syms"])
    fii = load_fii_up(dates)
    first_fo = bisect.bisect_left(dates, "2026-08-05")
    w0 = first_fo + 10                           # oi change z needs >= 10 own observations
    arm_events.update(f21_events(ctx, fo, sd, fii, w0, T - 2))
    counts = event_counts(arm_events)
    log(f"locked signal counts: {counts}")
    results = run_arms(ctx, arm_events, cells, log, seed_base=500)
    finalize_section(results, cells)
    ann_cov = dict(first_entry_session=dates[first_ann_session] if first_ann_session else None, n_events_all_types=len(ann),
                   by_type={k: len(v) for k, v in by_type.items()}, intraday_share=_f(np.mean([e["intraday"] for e in ann])) if ann else None)
    leak = {ty: leakage_ar(ctx, by_type.get(ty, [])) for ty in F13_TYPES if by_type.get(ty)}
    leak["ALL_EVENTS"] = leakage_ar(ctx, ann)
    return dict(
        section="locked_exploratory", label="in-locked-year, exploratory, NOT for selection", panel=[dates[0], dates[-1]], n_symbols=ctx["N"],
        feed_windows=dict(F13_announcements=["2026-09-12", "2026-10-31"], F21_fo_oi=["2026-08-05", "2026-10-30"],
                          F21_deals_short=["2026-01-01", "2026-10-29"], F21_participant_oi=["2025-11-03", "2026-10-30"],
                          bars_end=dates[-1]),
        n_cells=len(cells), signal_counts=counts, f13_coverage=ann_cov, f13_leakage_AR=leak, cells=results, best=best_cells(results, cells),
        verdict_counts=_verdict_counts(results), runtime_s=_f(time.time() - t_start, 1), prereg_sha256=prereg["protocol_sha256"])


# ====================================================================== report
def _cid(c):
    """Display form of a cell id: the pipe would split a markdown table cell."""
    return str(c).replace("|", " ~ ")


def _ci(x):
    return "n/a" if not x or x[0] is None else f"[{x[0]:+.3f}, {x[1]:+.3f}]"


def build_report(res: dict, out_path: Path = REPORT_PATH) -> str:
    d, lk = res["discovery"], res["locked_exploratory"]
    sha = res["prereg_sha256"]
    L = []
    w = L.append
    w("# Batch 2 strategy study - RS divergence, IPO lifecycle, overnight chooser, corporate events, F&O positioning")
    w("")
    w(f"Attribution-ID: attr-satmaps-batch2-study-20261101-001 | prereg sha256 `{sha}` | status EXPLORATORY, nothing here is PROVEN")
    w(drift_disclosure())
    w("")
    w("## Answer")
    w("")
    w(res["answer"])
    w("")
    w("## Verdict table (best cell per family, discovery window unless marked)")
    w("")
    w("| Family | Section | Best cell (by mean net R, n>=30) | n | net R [CI] | net ADR [CI] | lift R [CI] | lift ADR [CI] | q_abs / q_lift | Verdict |")
    w("|---|---|---|---|---|---|---|---|---|---|")
    for sec, name in ((d, "discovery"), (lk, "LOCKED, not for selection")):
        for fam, b in sec["best"].items():
            if fam == "F22" or b is None:
                continue
            x = b["best_by_mean_net_R"]
            w(f"| {fam} | {name} | `{_cid(x['cell_id'])}` | {x['n_filled']} | {x['mean_net_R']:+.3f} {_ci(x['net_R_ci95'])} | {x['mean_net_ADR']:+.3f} {_ci(x['net_ADR_ci95'])} | "
              f"{'n/a' if x['lift_R'] is None else format(x['lift_R'], '+.3f')} {_ci(x['lift_R_ci95'])} | "
              f"{'n/a' if x['lift_ADR'] is None else format(x['lift_ADR'], '+.3f')} {_ci(x['lift_ADR_ci95'])} | {x['q_abs']} / {x['q_lift']} | {x['verdict']} |")
    for sec, name in ((d, "discovery"), (lk, "LOCKED, not for selection")):
        for fam, b in sec["best"].items():
            if b is None:
                w(f"| {fam} | {name} | no cell reached n>=30 and 15 sessions | - | - | - | - | - | - | NO EDGE SEEN (UNDERPOWERED) |")
    if "F22" in d["best"]:
        x = d["best"]["F22"]["best_chooser"]
        w(f"| F22 (feature) | discovery | `{_cid(x['cell_id'])}` chooser minus fixed E2 | {x['n']} | diff {x['diff_ADR']} ADR {_ci(x['diff_ci95'])} | - | - | - | - / {x['q_lift']} | prereg {x['verdict']}; strict {x['verdict_strict']} (vs fixed E3 {x['diff_vs_fixed_E3_ADR']:+.3f} {_ci(x['diff_vs_fixed_E3_ci95'])}) |")
    w("")
    w("Verdict counts, discovery: " + json.dumps(d["verdict_counts"]) + "; locked exploratory: " + json.dumps(lk["verdict_counts"]))
    w("")
    w("## Coverage windows (train and test only inside these)")
    w("")
    w("| Family | Data | Verified window | Section |")
    w("|---|---|---|---|")
    w(f"| F16 | bhavcopy + Nifty 500 index_history | bars to 2025-10-31; first valid index state {d['f16_index_first_valid_state']} (63-session high) | discovery |")
    w(f"| F10 | bhavcopy + EQUITY_L.csv listing dates (current listings only) | signals {d['window'][0]} .. {d['window'][1]}; {d['ipos_identified_listed_in_window_or_prior_year']} IPOs identified | discovery |")
    w("| F22 | bhavcopy open / close / prev close | whole discovery window | discovery |")
    w("| F13 | announcements.jsonl (90-day retention) | 2026-09-12 .. 2026-10-31, bars end 2026-10-27 | inside the locked year |")
    w("| F21 | fo_oi.jsonl / deals_short.jsonl / participant_oi.jsonl | 2026-08-05 .. 2026-10-30 / 2026-01-01 .. 2026-10-29 / 2025-11-03 .. 2026-10-30 | inside the locked year |")
    w("")
    w(f"Discovery window: signals {d['window'][0]} .. {d['window'][1]} (the last signal leaves 20 observed forward sessions, so no locked-year bar is read). "
      "The locked year 2025-11-01 .. 2026-10-27 was not loaded by the discovery run and was not used for selection.")
    w("")
    w("## Signal counts")
    w("")
    w("```")
    w(json.dumps({"discovery": d["signal_counts"], "locked_exploratory": lk["signal_counts"]}, indent=1))
    w("```")
    w("")
    w("## F22 overnight premium (feature only)")
    w("")
    w(f"Persistence of the 60-session split (cross-sectional rank correlation with the next 20 sessions, monthly snapshots): `{json.dumps(d['f22_persistence'])}`")
    w(f"Last-session descriptive: `{json.dumps(d['f22_descriptive'])}`")
    w("")
    w("Prereg verdict rule = chooser minus fixed E2. Stricter reading (added after the first look, see limits) also requires beating fixed E3 and a random chooser with the same E3 share.")
    w("")
    w("| Cell | n | fixed E2 mean ADR | fixed E3 mean ADR | chooser mean ADR | chooser - E2 [CI] | chooser - E3 [CI] | chooser - share-matched mix [CI] | E3 fill | q | prereg label | strict label |")
    w("|---|---|---|---|---|---|---|---|---|---|---|---|")
    for cid, r in d["cells"].items():
        if r.get("kind") != "chooser" or r.get("diff_ADR") is None:
            continue
        w(f"| `{_cid(cid)}` | {r['n']} | {r['fixed_E2_mean_ADR']:+.3f} | {r['fixed_E3_mean_ADR']:+.3f} | {r['chosen_mean_ADR']:+.3f} | {r['diff_ADR']:+.3f} {_ci(r['diff_ci95'])} | "
          f"{r['diff_vs_fixed_E3_ADR']:+.3f} {_ci(r['diff_vs_fixed_E3_ci95'])} | {r['diff_vs_share_matched_mix_ADR']:+.3f} {_ci(r['diff_vs_share_matched_mix_ci95'])} | "
          f"{r['e3_fill_rate']} | {r['q_lift']} | {r['verdict']} | {r['verdict_strict']} |")
    w("")
    w("## F13 coverage and leakage (locked year, exploratory)")
    w("")
    w(f"`{json.dumps(lk['f13_coverage'])}`")
    w(f"AR(-20,-1) by type: `{json.dumps(lk['f13_leakage_AR'])}`")
    w("")
    for title, sec in (("Discovery cells", d), ("Locked-year exploratory cells (NOT for selection)", lk)):
        w(f"## {title}")
        w("")
        w("| cell | n sig | n fill | sess | net R [CI] | net ADR [CI] | lift R [CI] | lift ADR [CI] | lift vs same-age IPOs R [CI] (F10) | stop-out | q_abs | q_lift | halves | verdict |")
        w("|---|---|---|---|---|---|---|---|---|---|---|---|---|---|")
        for cid, r in sec["cells"].items():
            if r.get("kind") == "chooser":
                continue
            if r.get("mean_net_R") is None:
                w(f"| `{_cid(cid)}` | {r.get('n_signals')} | {r.get('n_filled')} | {r.get('sessions')} | - | - | - | - | - | - | - | - | - | {r.get('verdict')} ({r.get('power')}) |")
                continue
            lr = "n/a" if r.get("lift_R") is None else f"{r['lift_R']:+.3f} {_ci(r['lift_R_ci95'])}"
            la = "n/a" if r.get("lift_ADR") is None else f"{r['lift_ADR']:+.3f} {_ci(r['lift_ADR_ci95'])}"
            l2 = "-" if r.get("lift_vs_ipo_age_R") is None else f"{r['lift_vs_ipo_age_R']:+.3f} {_ci(r['lift_vs_ipo_age_R_ci95'])}"
            w(f"| `{_cid(cid)}` | {r['n_signals']} | {r['n_filled']} | {r['sessions']} | {r['mean_net_R']:+.3f} {_ci(r['net_R_ci95'])} | {r['mean_net_ADR']:+.3f} {_ci(r['net_ADR_ci95'])} | "
              f"{lr} | {la} | {l2} | {r['stop_out_rate']} | {r['q_abs']} | {r['q_lift']} | {r['mean_by_half']} | {r['verdict']} ({r['power']}) |")
        w("")
    w("## Method notes and limits")
    w("")
    for line in res["limits"]:
        w(f"- {line}")
    text = "\n".join(L) + "\n"
    Path(out_path).write_text(text, encoding="utf-8")
    return text


LIMITS = [
    "R is planned risk (entry_ref - stop); ADR units are rupees of ADR at the signal session. Both are reported for absolute and lift numbers.",
    "Costs are snipe_ledger.tier_costs (total, per liquidity tier) on both legs; controls pay the same costs.",
    "Date-clustered and stock-clustered bootstrap intervals are computed separately and the wider one is shown; this is a conservative stand-in for a true two-way cluster bootstrap.",
    "Best cells are chosen by outcome inside the section, so their CIs carry winner's-curse bias: read them with the BH q-values, which are across ALL cells of the section.",
    "F16 is dominated by one long correction (Sep 2024 - Mar 2025): signals cluster in few dates, so date-clustered intervals are wide and the halves are not independent regimes.",
    "F10 uses EQUITY_L.csv (current listings only): IPOs that were later delisted are absent, which flatters long-only IPO results (survivorship). Issue-size and subscription axes were not tested (W2 feed absent).",
    "F10 events use the young-listing liquidity test (>= 8 prints); the matched random controls come from the ordinary liquid pool (>= 20 sessions of history), so they are older stocks.",
    "F13 announcements: the feed keeps 90 days (2026-09-12 onward), all of it inside the locked year; order-win sizing (order value / revenue) was not tested because there is no revenue feed; tender vs open-market buyback is read from the subject text only.",
    "F21: every F&O OI row is after the 2026-08-03 closing-auction switch, so F&O closes are auction prints; late-session (LS, DCR) features were not used. Futures OI thresholds (+/-3%, z 1.5) are registered assumptions.",
    "F22 compares entry choices on the same events in ADR units; an unfilled E3 limit counts as 0. It is a feature test, not a tradable cell. Both host lanes lose money at E2, so a limit that fills on only 36-48% of events 'wins' by not trading; the prereg comparator (fixed E2) cannot see that. Diagnostics against fixed E3 and a share-matched random chooser were added after the first look at the outcomes and are labelled 'strict'; the prereg label is reported unchanged.",
    "A first full run used a float32 panel cache (prices off by up to ~1e-3, which can flip the 0.05 tick trade-through test); it was discarded and the whole study re-run on an exact float64 panel. The protocol and the cell list were not changed between the two runs.",
    "Nothing here is PROVEN. A discovery-window result would still have to survive the untouched locked year before it could be relied on.",
]


# ====================================================================== answer text
def compose_answer(d: dict, lk: dict) -> str:
    def fam_line(sec, fam):
        b = sec["best"].get(fam)
        if b is None:
            return f"{fam}: no cell reached n>=30 on 15+ sessions - NO EDGE SEEN (underpowered)."
        x = b["best_by_mean_net_R"]
        return (f"{fam}: best cell `{x['cell_id']}` n={x['n_filled']}, net R {x['mean_net_R']:+.3f} {_ci(x['net_R_ci95'])}, "
                f"lift {('n/a' if x['lift_R'] is None else format(x['lift_R'], '+.3f'))} {_ci(x['lift_R_ci95'])}, q_abs {x['q_abs']}, q_lift {x['q_lift']} -> {x['verdict']}.")
    trade = [r for r in d["cells"].values() if r.get("kind") != "chooser"]
    chooser = [r for r in d["cells"].values() if r.get("kind") == "chooser"]
    head = (f"Discovery trade cells (F16, F10): {sum(r.get('verdict') == 'NO EDGE SEEN' for r in trade)} of {len(trade)} NO EDGE SEEN, "
            f"{sum(r.get('verdict') == 'PROFITABLE AFTER COSTS' for r in trade)} PROFITABLE AFTER COSTS, {sum(r.get('verdict') == 'LIFT ONLY' for r in trade)} LIFT ONLY. "
            f"F22 chooser cells: {sum(r.get('verdict') == 'LIFT ONLY' for r in chooser)} of {len(chooser)} LIFT ONLY on the prereg rule, "
            f"{sum(r.get('verdict_strict') == 'LIFT ONLY' for r in chooser)} on the strict rule. Locked-year exploratory: "
            f"{sum(r.get('verdict') == 'NO EDGE SEEN' for r in lk['cells'].values())} of {len(lk['cells'])} NO EDGE SEEN.")
    base = ""
    dv = d["cells"].get("F16_D0.6_0.07|E2|HOLD10|SC")
    nd = d["cells"].get("F16_NODIV|E2|HOLD10|SC")
    if dv and nd and dv.get("mean_net_R") is not None and nd.get("mean_net_R") is not None:
        base = (f"F16 baseline (same cell, E2 HOLD10 SC): divergence leaders net R {dv['mean_net_R']:+.3f} (n={dv['n_filled']}) versus same-correction stocks "
                f"without divergence {nd['mean_net_R']:+.3f} (n={nd['n_filled']}).")
    lines = [head, fam_line(d, "F16"), base, fam_line(d, "F10")]
    lines = [x for x in lines if x]
    if "F22" in d["best"]:
        x = d["best"]["F22"]["best_chooser"]
        lines.append(f"F22 (feature): best chooser `{x['cell_id']}` n={x['n']}, chooser minus fixed E2 {x['diff_ADR']:+.3f} ADR {_ci(x['diff_ci95'])}, q {x['q_lift']} -> prereg label {x['verdict']}; "
                     f"but versus fixed E3 {x['diff_vs_fixed_E3_ADR']:+.3f} ADR {_ci(x['diff_vs_fixed_E3_ci95'])} and versus a share-matched random mix {x['diff_vs_share_matched_mix_ADR']:+.3f} ADR "
                     f"{_ci(x['diff_vs_share_matched_mix_ci95'])} -> strict label {x['verdict_strict']}.")
    lines.append("LOCKED-YEAR EXPLORATORY, not for selection: " + fam_line(lk, "F13") + " " + fam_line(lk, "F21"))
    return "\n\n".join(lines)


# ====================================================================== CLI
def _json_default(o):
    if isinstance(o, (np.integer,)):
        return int(o)
    if isinstance(o, (np.floating,)):
        return None if not np.isfinite(o) else float(o)
    if isinstance(o, (np.bool_,)):
        return bool(o)
    if isinstance(o, np.ndarray):
        return o.tolist()
    raise TypeError(type(o))


def main(argv=None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--write-prereg", action="store_true")
    ap.add_argument("--run", action="store_true")
    ap.add_argument("--cache", default=None)
    ap.add_argument("--report-only", action="store_true", help="rebuild the markdown from results.json")
    a = ap.parse_args(argv)
    if a.write_prereg:
        rec = write_prereg()
        print(rec["protocol_sha256"])
        return 0
    if a.report_only:
        res = json.loads(RESULTS_PATH.read_text(encoding="utf-8"))
        res["answer"] = compose_answer(res["discovery"], res["locked_exploratory"])
        res["limits"] = LIMITS
        build_report(res)
        print(f"rebuilt {REPORT_PATH}")
        return 0
    if a.run:
        cache = Path(a.cache) if a.cache else None
        t_run = time.time()
        disc = run_discovery(cache=cache)
        lk = run_locked()
        sha = require_prereg()["protocol_sha256"]
        res = dict(prereg_sha256=sha, status="EXPLORATORY - nothing here is PROVEN", discovery=disc, locked_exploratory=lk,
                   answer=compose_answer(disc, lk), limits=LIMITS)
        OUT_DIR.mkdir(parents=True, exist_ok=True)
        RESULTS_PATH.write_text(json.dumps(res, indent=1, ensure_ascii=False, default=_json_default) + "\n", encoding="utf-8")
        log_run_end(RUNS_LOG, require_prereg(PREREG_PATH), RESULTS_PATH, time.time() - t_run)
        build_report(res)
        print(f"wrote {RESULTS_PATH} and {REPORT_PATH}")
        return 0
    ap.print_help()
    return 2


if __name__ == "__main__":
    raise SystemExit(main())
