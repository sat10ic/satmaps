"""Catalogue Batch 1 Study, version 2 (design/BATCH1_CATALOGUE_STUDY_2026-11.md). Build-graph node RB_BATCH1_STUDY.

v2 is a post-hoc re-registration: v1 outcomes (results_v1.json) were computed and read before v2 was written.
The full list of changes from v1 is in prereg_v2.json ("changelog").

EXPLORATORY and UNPROVEN by construction. Evaluates 5 Batch 1 Catalogue families on NSE liquid equity data:
  1. F17: Theme Laggard vs Leader Catch-Up (theme_n >= 10 liquid members primary; leader = #1 RS63 of the theme)
  2. F11: Insider Open-Market Cluster Buys (from 2026-01-01 non-NaN feed)
  3. F12: Institutional Bulk/Block Deals follow (from 2026-01-01 non-NaN feed)
  4. F04: Trend Pullback to EMA21 (E2 next open vs E3 limit with trade-through fill)
  5. F18: In-family smooth momentum ranker (sub-split only, no verdict label)

Methodology:
  * Protocol hash AND script hash are checked before every run; every run start is appended to runs.log.
  * Stop distance is at least 1.25 ADR for every family (EGE plan section M rule 3). Structural families are also capped at 1.5 ADR.
  * Invalid setups (stop >= entry) are counted separately and excluded from the fill-rate denominator.
  * F&O closing-auction break (2026-08-03) masks ls and LS-derived features for post-switch F&O rows.
  * E3 limit fills only on trade-through; planned risk denominator (entry_ref - stop) for event and control.
  * Costs from snipe_ledger.tier_costs per liquidity tier.
  * True two-way cluster bootstrap (independent resampling of signal dates and stocks, product weights).
  * Matched random controls (same session and liquidity tier, excluding any signal name of that session).
  * Benjamini-Hochberg FDR (q <= 0.10) across the declared verdict cells.
  * Verdicts follow prereg_v2.json "verdicts" exactly (first matching rule wins). Never PROVEN.
"""
from __future__ import annotations

import argparse
import bisect
import datetime as dt
import hashlib
import json
import os
import sys
import time
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "web" / "tools"))
sys.path.insert(0, str(Path(__file__).resolve().parent))

import snipe_ledger as LEDGER  # noqa: E402
import study_candidates as SC  # noqa: E402

OUT_DIR = ROOT / "design" / "data" / "batch1_catalogue"
PREREG_PATH = OUT_DIR / "prereg_v2.json"
PREREG_V1_PATH = OUT_DIR / "prereg_v1.json"       # record only: v2 code cannot reproduce the v1 protocol hash
RESULTS_PATH = OUT_DIR / "results_v2.json"
RESULTS_V1_PATH = OUT_DIR / "results_v1.json"     # record only (v1 script, sha e065388d...)
RUNS_LOG = OUT_DIR / "runs.log"                   # append-only
REPORT_PATH = ROOT / "design" / "BATCH1_CATALOGUE_STUDY_2026-11.md"
FEEDS = ROOT / "design" / "data" / "feeds"
FNO_PATH = ROOT / "fno_symbols.json"

PREREG_VERSION = 2
ATTRIBUTION_ID = "attr-satmaps-batch1-rework-20261101-001"
V1_PROTOCOL_SHA = "a709384873fba7dd59943e21ba29e261847af5012838c0b23a0cc1b83e2c59ee"
V1_SCRIPT_SHA = "e065388d8a31167a2d1e27bd9179eb55115b1250bd6d222990ce1abaf541143c"

UPTO = "2026-10-27"
WINDOW = 250                      # signal sessions
WARMUP = SC.WARMUP                # 140 sessions
FEED_START = "2026-01-01"         # non-NaN window for insider & deals feeds
AUCTION_SWITCH = "2026-08-03"     # F&O closing-auction regime break
MAX_HOLD = 20                     # forward sessions loaded per signal (v1: 10)
STOP_FLOOR_ADR = 1.25             # EGE plan section M rule 3: stops are never <= 1.0 ADR
STOP_CAP_ADR = 1.5                # structural families F11, F12, F17: cap per prereg text
TICK = 0.05
BOOT = 2000
SEED = 20261102
FDR = 0.10
MIN_N_STATS = 30                  # UNDERPOWERED below this many filled trades
MIN_SESSIONS_STATS = 15
MIN_N_PROMISING_CI = 100
K_CTRL = 80
MIN_CTRL_TIER = 3                 # fewer eligible controls in the tier gives no control for that event
TIERS = SC.TIERS                  # ("ge50cr", "10to50cr", "lt10cr")


# ====================================================================== pre-registration protocol
CHANGELOG_V2 = [
    "Disclosure: v1 outcomes (results_v1.json, report_v1_superseded.md) were computed and read before v2 was written. v2 is a post-hoc re-registration, not a blind test.",
    "1 Stop direction: v1 used max(), which caps the stop width and produced tight stops (F04 E2 median 0.48 ADR). v2 uses min() for F04 as its formula is written.",
    "2 Stop floor: every family's stop distance is at least 1.25 ADR (EGE plan section M rule 3). v1 had no floor.",
    "3 Structural stops (F11, F12, F17): stop = entry - clamp(entry - S0, 1.25 ADR, 1.5 ADR). The 1.5 ADR cap is kept from the v1 text. F17's v1 0.5 ADR floor is superseded by the section M floor of 1.25 ADR.",
    "4 F11 structural low: S0 = min(signal low, 0.998 x 5-session low). v1 used a 3-session low minus 0.1 ADR, which the v1 text does not say.",
    "5 F12 structural low: S0 = min(signal low, deal-day low). v1 used a 3-session low.",
    "6 Invalid setups (stop >= entry) are counted separately and excluded from the fill-rate denominator. v1 counted them as unfilled (v1 F04 E3 fill rate 16.9% is the wrong basis).",
    "7 Verdicts: the v1 unregistered slack (lift CI low > -0.05 for PROMISING) is removed. LIFT ONLY uses the ADR-lift point estimate > 0, as written; v1 used its CI low. Precedence is explicit (first match wins). NO EDGE SEEN is the residual rule; the v1 text 'mean <= 0 or ...' overlapped with LIFT ONLY.",
    "8 n is the filled-trade count. UNDERPOWERED is n < 30. v1 also used sessions < 15 for UNDERPOWERED; v2 applies the sessions test only inside PROFITABLE AFTER COSTS, as the text says.",
    "9 CI: v1 took the wider of two one-way bootstraps. v2 uses a true two-way cluster bootstrap (independent resampling of signal dates and of stocks).",
    "10 Controls: the pool excludes every stock that is a signal of any family on the same session (v1 excluded nothing). The fallback to all tiers is removed. A tier with fewer than 3 eligible stocks gives no control for that event.",
    "11 Theme trigger: top tercile of the cross-sectional 5-day theme median return (v1: median >= 3%).",
    "12 Theme size: theme_n counts liquid members on the trigger session (v1 counted all members).",
    "13 Leader control: the #1 RS63 member of the triggered theme with RS63 >= 85, one per theme-session (v1: every RS63 >= 85 member).",
    "14 Exits: hold15 and hold20 added; X6 (EMA21 trail, no prior-low choke, 20-session horizon) added. hold5, hold10, X4 and X5 are kept with their v1 rules; X4 and X5 keep the 10-session horizon. Forward bars 10 -> 20, so signal sessions in the last 20 sessions are not resolvable.",
    "15 One stop function serves the LAGGARD and LEADER arms (rule 'F17' in build_cell_specs), so the two arms use the same stop rule.",
    "16 F18 ranker is reported as a sub-split with its n (the v1 +0.333R figure is n=16 and is not a verdict cell). Added a paired leader-minus-laggard test on the same theme-session, with no verdict label.",
    "17 Runner: the script SHA-256 is checked against script_sha256_at_write before each run; each run start is appended to runs.log.",
    "18 Not done (audit items still open): payoff-model ranker (audit 1.13); swing-low trail (audit 1.11); the section M 1.8 ADR upper bound (prereg text says 1.5 for F11, F12, F17 and gives no upper bound for F04); the lower-circuit fill exclusion stated in the v1 fills text.",
]


def protocol() -> dict:
    """Canonical pre-registration protocol definition. Hash must match prereg_v2.json."""
    return {
        "study": "BATCH1_CATALOGUE",
        "version": PREREG_VERSION,
        "node": "RB_BATCH1_STUDY",
        "status": "EXPLORATORY - nothing here is PROVEN or SUPPORTED",
        "universe": "Liquid NSE EQ universe: 20-session median turnover >= Rs 5 Cr, close >= Rs 20, no BE/BZ in prior 20 sessions, not ETF, no corporate-action adjustment in prior 130 sessions, not circuit-locked",
        "windows": {
            "headline": f"250 signal sessions ending {UPTO} (warmup {WARMUP} sessions)",
            "feeds_window": f"Verified non-NaN feed window from {FEED_START} onward for F11 (insider) and F12 (deals)",
            "upto": UPTO,
            "max_forward_sessions": MAX_HOLD,
        },
        "families": {
            "F17_THEME_TRANSMISSION": {
                "name": "THEME_TRANSMISSION (Laggard vs Leader Catch-Up)",
                "theme_trigger": "Sub-industry theme 5-day median return in the top tercile of all themes that session (66.7th percentile of theme medians, themes with >= 3 liquid members) OR >= 2 liquid members with a 20-day breakout on volume (close >= 0.999 x 20-day high and (volz >= 1.0 or volume >= 1.5 x 20-day median))",
                "strata": ["theme_n >= 10 liquid members on the trigger session (primary)", "all themes"],
                "laggard_signal": "Stock in triggered theme, liquid, unlocked, 55 <= RS63 <= 80, close > rising SMA50, coiled near EMA21 (|close/EMA21 - 1| <= 1.5 ADR%)",
                "leader_control": "The #1 RS63 member of the triggered theme (argmax RS63 among liquid, unlocked members), requiring RS63 >= 85; at most one leader per theme-session",
                "entries": ["E2 next open (laggard and leader)", "E1 buy-stop above signal high (laggard only)"],
                "stop": "rule F17 (see stops). Identical for the LAGGARD and LEADER arms.",
                "exits": "see exits",
            },
            "F11_INSIDER_PROMOTER_BUYS": {
                "name": "INSIDER_PROMOTER_BUYS (Cluster Purchases)",
                "window": f"{FEED_START} onward (strictly non-NaN)",
                "signal": "SEBI PIT disclosure of open-market acquisition (mode == 'Market Purchase', acq_disp == 'ACQ', non-revision) by promoter group or director; trailing 20 sessions purchase sum >= Rs 0.5 Cr (50 lakh); constructive price structure: close > EMA50 and close > EMA21; liquid, not circuit-locked",
                "entry": "E2 next open after filing PIT effective session",
                "stop": "rule F11 (see stops)",
                "exits": "see exits",
            },
            "F12_DEAL_EVENTS": {
                "name": "DEAL_EVENTS (Institutional Bulk/Block Follow)",
                "window": f"{FEED_START} onward (strictly non-NaN)",
                "signal": "NSE bulk/block buy row on date d by client_class in {MF, FPI, INSURANCE} with net buy value >= Rs 5 Cr; at t+1 (session after deal) stock closes >= deal-day VWAP or deal-day low and 3-day prior runup <= 8%",
                "entry": "E2 next open (open at t+2)",
                "stop": "rule F12 (see stops)",
                "exits": "see exits",
            },
            "F04_TREND_PULLBACK": {
                "name": "TREND_PULLBACK (EMA21 Pullback with ADR Stop Floor)",
                "signal": "Strong trend (RS63 >= 75, close > rising SMA50, close > SMA200); 3-5 day low-volume pullback into EMA21 (low <= EMA21 and close >= EMA21 - 0.5 ADR; volume <= 0.85 x 20-day median)",
                "entries": ["E2 next open", "E3 limit at close - 0.5 ADR (rounded down to tick) with trade-through fill"],
                "stop": "rule F04 (see stops)",
                "exits": "see exits",
            },
            "F18_MOMENTUM_RANK_RANKER": {
                "name": "MOMENTUM_RANK (In-Family Smooth Momentum Ranker)",
                "rule": "Evaluated strictly WITHIN each family separately (never pooling across opposing families). Sub-split only.",
                "score": "Composite smooth momentum: z(RS63) - z(FIP63) + z(DVZ). No raw adr_pct as positive ranker",
                "quartiles": "Q1 (top 25% smooth momentum) vs Q4 (bottom 25%) and Q1 vs unranked family mean",
            },
        },
        "stops": {
            "units": "ADR = signal-session ADR in rupees; distance = entry_ref - stop",
            "F04": "stop = min(S0, entry_ref - 1.25 ADR) with S0 = signal low - 0.1 ADR. Distance >= 1.25 ADR. The text gives no upper bound, so none is applied.",
            "F11": "S0 = min(signal low, 0.998 x min(lows of the last 5 sessions incl. signal)); stop = entry_ref - clamp(entry_ref - S0, 1.25 ADR, 1.5 ADR)",
            "F12": "S0 = min(signal low, deal-day low); stop = entry_ref - clamp(entry_ref - S0, 1.25 ADR, 1.5 ADR)",
            "F17": "S0 = min(lows of the last 3 sessions incl. signal) - 0.1 ADR; stop = entry_ref - clamp(entry_ref - S0, 1.25 ADR, 1.5 ADR). The v1 0.5 ADR floor is superseded by the 1.25 ADR floor.",
            "invalid_setup": "stop >= entry_ref. Counted as INVALID SETUP, excluded from the fill-rate denominator, never counted as unfilled.",
        },
        "exits": {
            "holdN (N = 5, 10, 15, 20)": "time exit at the close of session N; intrabar stop first each session",
            "X4": "Connors: exit at close when close > SMA5; 10-session horizon (v1 rule)",
            "X5": "half_1r_trail (v1 rule): half off at +1R; remainder stop to breakeven, then ratchets to the prior-day low from the 2nd session after the +1R touch; 10-session horizon",
            "X6": "ema21_trail_1r: as X5, but the remainder ratchets to the prior session's EMA21 (no prior-low choke); 20-session horizon",
        },
        "fills_and_costs": {
            "fill_trade_through": "E3 limit fills only on trade-through: next open < limit (fill at open) or next low <= limit - 0.05 (fill at limit)",
            "risk_unit": "1R = planned risk (entry_ref - stop), identical for event and control",
            "costs": "snipe_ledger.tier_costs per liquidity tier: 0.10% buy + 0.15% sell + tier slippage",
            "auction_break": f"F&O stocks on/after {AUCTION_SWITCH} mask ls and LS-derived features to NaN",
        },
        "controls": f"Matched random draws (K={K_CTRL}) from liquid, unlocked stock-days on the same session and the same liquidity tier that are not a signal of any family on that session. Each control uses the paired event's stop distance in ADR and the same entry and exit. A tier with fewer than {MIN_CTRL_TIER} eligible stocks gives no control for that event (no cross-tier fallback).",
        "stats": {
            "n": "n = filled trades in the cell",
            "ci": f"2-way cluster bootstrap over signal dates and stocks (independent resampling of each, observation weight = product of draw counts) with {BOOT} resamples",
            "halves": "Window split at the median session; both halves must be positive where the verdict text says so",
            "bh_fdr": f"Benjamini-Hochberg FDR across the declared verdict cells with q <= {FDR}",
            "seed": SEED,
        },
        "verdicts": {
            "precedence": "First matching rule wins, in this order: UNDERPOWERED, PROFITABLE AFTER COSTS, LIFT ONLY, PROMISING, NO EDGE SEEN",
            "UNDERPOWERED": f"n < {MIN_N_STATS}",
            "PROFITABLE AFTER COSTS": f"n >= {MIN_N_STATS}, sessions >= {MIN_SESSIONS_STATS}, absolute net R 2-way CI lower bound > 0, q_abs <= {FDR}, absolute net R positive in both halves",
            "LIFT ONLY": f"paired lift 2-way CI lower bound > 0, q_lift <= {FDR}, lift positive in both halves, ADR-unit lift point estimate > 0",
            "PROMISING": f"paired lift point estimate > 0 and lift positive in both halves, and (lift 2-way CI lower bound <= 0 OR n < {MIN_N_PROMISING_CI})",
            "NO EDGE SEEN": "every declared cell not matched by a rule above",
            "never_used": "PROVEN, SUPPORTED",
        },
        "declared_cells": "see build_cell_specs(): 39 verdict cells (F17 14, F11 6, F12 7, F04 12)",
        "sub_analyses": {
            "F18_RANKER": "Q1 vs unranked family mean and Q1 vs Q4, within each family. Sub-split with n. No verdict label.",
            "PAIRED_LEADER_MINUS_LAGGARD": "On each theme-session where both LAGGARD_N10 and LEADER_N10 have a filled trade under the same entry and exit, the difference in mean net R (laggard minus leader). 2-way CI over dates and laggard stocks. No verdict label.",
        },
    }


def protocol_sha(proto: dict | None = None) -> str:
    blob = json.dumps(proto if proto is not None else protocol(), sort_keys=True, separators=(",", ":"), ensure_ascii=False)
    return hashlib.sha256(blob.encode("utf-8")).hexdigest()


def script_sha() -> str:
    return hashlib.sha256(Path(__file__).read_bytes()).hexdigest()


def write_prereg(path: Path = PREREG_PATH, changelog: list[str] | None = None) -> dict:
    path = Path(path)
    if path.exists():
        raise FileExistsError(f"{path} already exists; a pre-registration is never rewritten")
    proto = protocol()
    rec = dict(
        version=PREREG_VERSION,
        protocol_sha256=protocol_sha(proto),
        written_at=dt.datetime.now().astimezone().isoformat(timespec="seconds"),
        script_sha256_at_write=script_sha(),
        supersedes=f"prereg_v1.json (protocol_sha256 {V1_PROTOCOL_SHA}; script_sha256_at_write {V1_SCRIPT_SHA})",
        outcomes_seen_before_registration=True,
        note="Registered after v1 outcomes were computed and read. run() recomputes the protocol hash, checks the script hash and appends the run start to runs.log.",
        changelog=list(changelog if changelog is not None else CHANGELOG_V2),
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
        raise RuntimeError("prereg file was edited after it was written (hash differs)")
    if rec["protocol_sha256"] != protocol_sha():
        raise RuntimeError("the protocol built by this script no longer matches the prereg file")
    return rec


def require_script_hash(rec: dict) -> None:
    """Refuse to run if the study script changed after the pre-registration was written."""
    if rec.get("script_sha256_at_write") != script_sha():
        raise RuntimeError("study_batch1_catalogue.py changed after the pre-registration was written (script hash differs)")


def _append_jsonl(path: Path, rec: dict) -> None:
    """Append-only writer. Never truncates or rewrites existing lines."""
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    with open(path, "a", encoding="utf-8") as fh:
        fh.write(json.dumps(rec, sort_keys=True, ensure_ascii=False) + "\n")


def _now() -> str:
    return dt.datetime.now().astimezone().isoformat(timespec="seconds")


def log_run_start(path: Path, rec: dict, upto: str, window: int, prereg_path: Path) -> None:
    _append_jsonl(path, dict(
        event="run_start",
        timestamp=_now(),
        prereg=Path(prereg_path).name,
        protocol_sha256=rec["protocol_sha256"],
        script_sha256=script_sha(),
        upto=upto,
        window=window,
        attribution_id=ATTRIBUTION_ID,
    ))


def log_run_end(path: Path, rec: dict, results_path: Path, runtime_sec: float) -> None:
    rp = Path(results_path)
    _append_jsonl(path, dict(
        event="run_end",
        timestamp=_now(),
        protocol_sha256=rec["protocol_sha256"],
        results_file=rp.name,
        results_sha256=hashlib.sha256(rp.read_bytes()).hexdigest(),
        runtime_sec=round(runtime_sec, 1),
    ))


# ====================================================================== numeric & data helpers
def _f(x, nd=4):
    return SC._f(x, nd)


def floor_tick(x, tick=TICK):
    return np.round(np.floor(np.asarray(x, dtype=float) / tick + 1e-9) * tick, 2)


def tick_up(h, tick=TICK):
    return np.round(np.maximum(h * 1.001, h + tick), 2)


def tier_cost_arrays():
    cb = np.array([LEDGER.tier_costs(t)[0] for t in TIERS], dtype=float)
    cs = np.array([LEDGER.tier_costs(t)[1] for t in TIERS], dtype=float)
    return cb, cs


def horizon_of(exit_rule: str) -> int:
    """Forward sessions a cell's exit needs."""
    if exit_rule.startswith("hold"):
        return int(exit_rule[4:])
    if exit_rule == "X6":
        return 20
    return 10  # X4, X5: v1 horizon


def eff_session(dates: list[str], ts: str) -> int:
    """Point-in-time timestamp mapping: first session whose close (15:30) is >= ts.
    After 15:30 belongs to next session."""
    d = ts[:10]
    hhmm = ts[11:19] if len(ts) >= 19 else "23:59:59"
    k = bisect.bisect_left(dates, d)
    if k < len(dates) and dates[k] == d:
        return k if hhmm <= "15:30:00" else k + 1
    return k


# ====================================================================== feed loaders
def load_insider_feed(dates: list[str], syms: list[str], path: Path | None = None) -> np.ndarray:
    """Trailing 20-session open-market promoter/director purchases in Rs Cr (T, N).
    Strictly PIT using filed_at / filed_date timestamp."""
    T, N = len(dates), len(syms)
    sx = {str(s): k for k, s in enumerate(syms)}
    arr = np.zeros((T, N), dtype=np.float32)
    p = path or FEEDS / "insider.jsonl"
    if not p.exists():
        return arr
    seen = set()
    with open(p, encoding="utf-8") as fh:
        for line in fh:
            try:
                r = json.loads(line)
            except ValueError:
                continue
            if r.get("revision") or r.get("acq_disp") != "ACQ" or r.get("mode") != "Market Purchase":
                continue
            cat = str(r.get("person_category") or "").lower()
            is_prom = bool(r.get("is_promoter")) or ("promoter" in cat) or ("director" in cat) or ("kmp" in cat)
            if not is_prom:
                continue
            key = (r.get("symbol"), r.get("person_name"), r.get("trade_from"), r.get("trade_to"), r.get("quantity"), r.get("value"))
            if key in seen:
                continue
            seen.add(key)
            j = sx.get(str(r.get("symbol")))
            if j is None or r.get("value") is None:
                continue
            fd = r.get("filed_date") or ""
            fa = r.get("filed_at") or ""
            ts = fd
            for fmt in ("%d-%b-%Y %H:%M:%S", "%d-%b-%Y %H:%M"):
                try:
                    ts = dt.datetime.strptime(fa, fmt).strftime("%Y-%m-%dT%H:%M:%S")
                    break
                except ValueError:
                    continue
            e = eff_session(dates, ts)
            if e < T:
                v_cr = float(r["value"]) / 1e7
                arr[e, j] += v_cr

    # Rolling 20-session sum
    csu = np.cumsum(arr, axis=0)
    w20 = csu.copy()
    w20[20:] = csu[20:] - csu[:-20]
    return w20


def load_deals_feed(dates: list[str], syms: list[str], path: Path | None = None) -> tuple[np.ndarray, np.ndarray]:
    """Net institutional buys on deal day in Rs Cr (T, N) and deal-day price reference (T, N).
    Buyer class in MF, FPI, INSURANCE."""
    T, N = len(dates), len(syms)
    sx = {str(s): k for k, s in enumerate(syms)}
    net_val = np.zeros((T, N), dtype=np.float32)
    deal_px = np.full((T, N), np.nan, dtype=np.float32)
    deal_vol = np.zeros((T, N), dtype=np.float32)
    inst_classes = {"MF", "FPI", "INSURANCE"}
    p = path or FEEDS / "deals.jsonl"
    if not p.exists():
        return net_val, deal_px
    with open(p, encoding="utf-8") as fh:
        for line in fh:
            try:
                r = json.loads(line)
            except ValueError:
                continue
            d = r.get("date")
            if not d:
                continue
            k = bisect.bisect_left(dates, d)
            if k >= T or dates[k] != d:
                continue
            cclass = r.get("client_class")
            if cclass not in inst_classes:
                continue
            j = sx.get(str(r.get("symbol")))
            if j is None or r.get("value_cr") is None:
                continue
            v_cr = float(r["value_cr"])
            side = r.get("side")
            sgn = 1.0 if side == "BUY" else -1.0 if side == "SELL" else 0.0
            net_val[k, j] += sgn * v_cr
            if side == "BUY" and r.get("price") is not None and r.get("quantity") is not None:
                q = float(r["quantity"])
                deal_px[k, j] = (np.nan_to_num(deal_px[k, j]) * deal_vol[k, j] + float(r["price"]) * q) / (deal_vol[k, j] + q)
                deal_vol[k, j] += q
    return net_val, deal_px


# ====================================================================== smooth momentum calculations (F18)
def compute_fip63(ret: np.ndarray, window: int = 63, min_valid: int = 40) -> np.ndarray:
    """Frog-in-the-pan score over window: sgn(cum_ret) * (% negative days - % positive days).
    Negative value indicates smooth upward trend."""
    T, N = ret.shape
    valid = np.isfinite(ret)
    pos = (valid & (ret > 0)).astype(float)
    neg = (valid & (ret < 0)).astype(float)
    v_cnt = valid.astype(float)
    r_val = np.where(valid, ret, 0.0)

    def rsum(A, w):
        c = np.cumsum(A, axis=0)
        res = c.copy()
        res[w:] = c[w:] - c[:-w]
        return res

    n = rsum(v_cnt, window)
    p = rsum(pos, window)
    m = rsum(neg, window)
    log_ret = rsum(np.where(valid, np.log1p(r_val / 100.0), 0.0), window)
    sgn = np.sign(np.expm1(log_ret))
    with np.errstate(all="ignore"):
        fip = sgn * (m - p) / np.maximum(n, 1.0)
        fip[n < min_valid] = np.nan
    return fip


def compute_smooth_momentum(rs63: np.ndarray, fip63: np.ndarray, dvz: np.ndarray, liq: np.ndarray) -> np.ndarray:
    """Cross-sectional smooth momentum composite score:
    z(RS63) - z(FIP63) + z(DVZ) across liquid stocks on session t.
    Higher is smoother, stronger institutional momentum. Strictly NO adr_pct."""
    T, N = rs63.shape
    score = np.full((T, N), np.nan, dtype=np.float32)
    for t in range(T):
        m = liq[t] & np.isfinite(rs63[t]) & np.isfinite(fip63[t]) & np.isfinite(dvz[t])
        if m.sum() < 20:
            continue
        r_t = rs63[t, m]
        f_t = fip63[t, m]
        d_t = dvz[t, m]

        def zscore(arr):
            s = np.std(arr)
            return (arr - np.mean(arr)) / s if s > 1e-6 else np.zeros_like(arr)

        # Note: lower fip is smoother upward drift, so -z(fip) rewards smoothness
        s_t = zscore(r_t) - zscore(f_t) + zscore(np.clip(d_t, -3.0, 3.0))
        score[t, m] = s_t
    return score


# ====================================================================== stops (one rule per family; shared by arms and controls)
def signal_s0(rule: str, ti: int, ji: int, l: np.ndarray, adr_i: float, extra_low: float) -> float:
    """Structural price S0 for a signal, per the family's prereg text."""
    if rule == "F04":
        return float(l[ti, ji] - 0.1 * adr_i)
    if rule == "F11":
        return float(min(l[ti, ji], 0.998 * np.nanmin(l[max(0, ti - 4):ti + 1, ji])))
    if rule == "F12":
        return float(min(l[ti, ji], extra_low))
    if rule == "F17":
        return float(np.nanmin(l[max(0, ti - 2):ti + 1, ji]) - 0.1 * adr_i)
    raise ValueError(f"unknown stop rule {rule}")


def stop_from_s0(rule: str, entry_ref, s0, adr_rs):
    """Stop price. F04: min(S0, entry - 1.25 ADR) (a floor on distance, no cap in the text).
    F11/F12/F17: entry - clamp(entry - S0, 1.25 ADR, 1.5 ADR)."""
    entry_ref = np.asarray(entry_ref, dtype=float)
    s0 = np.asarray(s0, dtype=float)
    adr_rs = np.asarray(adr_rs, dtype=float)
    if rule == "F04":
        return np.minimum(s0, entry_ref - STOP_FLOOR_ADR * adr_rs)
    if rule in ("F11", "F12", "F17"):
        dist = np.clip(entry_ref - s0, STOP_FLOOR_ADR * adr_rs, STOP_CAP_ADR * adr_rs)
        return entry_ref - dist
    raise ValueError(f"unknown stop rule {rule}")


def setup_counts(stop, entry_ref, filled) -> dict:
    """Invalid setups (stop >= entry) are counted apart from unfilled signals."""
    stop = np.asarray(stop, dtype=float)
    entry_ref = np.asarray(entry_ref, dtype=float)
    filled = np.asarray(filled, dtype=bool)
    fin = np.isfinite(stop) & np.isfinite(entry_ref)
    invalid = fin & (stop >= entry_ref)
    valid = fin & (stop < entry_ref)
    n_valid = int(valid.sum())
    n_filled = int(filled.sum())
    return dict(
        n_signals=int(stop.size),
        n_nonfinite_stop=int((~fin).sum()),
        n_invalid_setup=int(invalid.sum()),
        n_valid_setup=n_valid,
        n_filled=n_filled,
        fill_rate_valid=_f(float((filled & valid).sum()) / n_valid, 4) if n_valid else None,
    )


def width_stats(w) -> dict | None:
    """Stop distance distribution in ADR units."""
    w = np.asarray(w, dtype=float)
    w = w[np.isfinite(w)]
    if w.size == 0:
        return None
    return dict(
        n=int(w.size),
        p05=_f(np.percentile(w, 5), 3),
        median=_f(np.median(w), 3),
        p95=_f(np.percentile(w, 95), 3),
        min=_f(w.min(), 3),
        max=_f(w.max(), 3),
        share_below_1p25=_f(float(np.mean(w < STOP_FLOOR_ADR - 1e-9)), 4),
        share_above_1p5=_f(float(np.mean(w > STOP_CAP_ADR + 1e-9)), 4),
    )


# ====================================================================== vectorised trade simulator
def simulate_trades(
    entry_mode: str,          # "E2" (next open), "E3" (limit trade-through), "E1" (buy stop)
    entry_ref: np.ndarray,    # (M,) reference price (E2: close, E3: limit, E1: buy_stop)
    stop: np.ndarray,         # (M,) stop price
    adr_rs: np.ndarray,       # (M,) signal-day ADR in rupees
    tier: np.ndarray,         # (M,) liquidity tier index
    O: np.ndarray,            # (M, >=K) forward open bars
    H: np.ndarray,            # (M, >=K) forward high bars
    L: np.ndarray,            # (M, >=K) forward low bars
    C: np.ndarray,            # (M, >=K) forward close bars
    SMA5: np.ndarray,         # (M, >=K) forward SMA5 bars
    exit_rule: str,           # "holdN", "X4", "X5", "X6"
    max_hold: int | None = None,
    ema21: np.ndarray | None = None,   # (M, >=K) forward EMA21 bars, used by X6 only
) -> dict:
    """Vectorised trade simulator matching snipe_ledger and study_washout_w5a conventions.
    Returns dict of filled, netR, grossR, netADR, entry, exitp, risk, day, kind."""
    K = int(max_hold) if max_hold is not None else horizon_of(exit_rule)
    M = entry_ref.shape[0]
    O, H, L, C, SMA5 = (np.asarray(a, dtype=float)[:, :K] for a in (O, H, L, C, SMA5))
    E21 = np.asarray(ema21, dtype=float)[:, :K] if ema21 is not None else np.full((M, K), np.nan)
    stop = np.asarray(stop, dtype=float)
    entry_ref = np.asarray(entry_ref, dtype=float)
    adr_rs = np.asarray(adr_rs, dtype=float)
    tier = np.asarray(tier, dtype=int)

    o1, h1, l1 = O[:, 0], H[:, 0], L[:, 0]
    fin = (
        np.isfinite(entry_ref)
        & np.isfinite(stop)
        & (entry_ref > stop)
        & np.isfinite(adr_rs)
        & (adr_rs > 0)
        & np.isfinite(O).all(1)
        & np.isfinite(H).all(1)
        & np.isfinite(L).all(1)
        & np.isfinite(C).all(1)
    )

    # Bar 1 fill determination
    tol = 1e-6
    filled = np.zeros(M, dtype=bool)
    entry_px = np.full(M, np.nan)
    planned_risk = np.full(M, np.nan)

    if entry_mode == "E2":
        filled = fin & (h1 > l1) & (o1 > 0)
        entry_px = o1.copy()
        planned_risk = entry_ref - stop
    elif entry_mode == "E3":
        # Limit at entry_ref; trade-through fill: gap fill if o1 < limit, else low <= limit - TICK
        gap = o1 < entry_ref - tol
        tt_ok = gap | (l1 <= entry_ref - TICK + tol)
        filled = fin & (h1 > l1) & tt_ok
        entry_px = np.where(gap, o1, entry_ref)
        planned_risk = entry_ref - stop
    elif entry_mode == "E1":
        hit_stop = h1 >= entry_ref - tol
        filled = fin & (h1 > l1) & hit_stop
        entry_px = np.maximum(entry_ref, o1)
        planned_risk = entry_px - stop
    else:
        raise ValueError(f"Unknown entry mode: {entry_mode}")

    valid = filled & (planned_risk > 0)
    cb_a, cs_a = tier_cost_arrays()
    cb, cs = cb_a[tier], cs_a[tier]

    xp = np.full(M, np.nan)
    xd = np.zeros(M, dtype=np.int16)
    xk = np.zeros(M, dtype=np.int8)  # 1 stop, 2 gap stop, 3 target, 5 connors, 6 time
    alive = valid.copy()

    # Multi-tranche tracking for X5 / X6
    t1_hit = np.zeros(M, dtype=bool)
    t1_day = np.zeros(M, dtype=int)
    t1_px = np.full(M, np.nan)
    t2_px = np.full(M, np.nan)
    t2_kind = np.zeros(M, dtype=np.int8)
    t2_day = np.zeros(M, dtype=int)
    active_stop = stop.copy()

    def rec_single(m, px, k, kind):
        m = m & alive
        xp[m] = np.broadcast_to(px, (M,))[m]
        xd[m] = k + 1
        xk[m] = np.broadcast_to(kind, (M,))[m]
        return m

    for k in range(K):
        o, h, l, c = O[:, k], H[:, k], L[:, k], C[:, k]
        s5 = SMA5[:, k]

        if exit_rule == "X4" or exit_rule.startswith("hold"):
            # Intrabar stop first
            hit_stop = alive & (l <= stop + tol)
            gap_stop = hit_stop & (o <= stop + tol)
            stop_px = np.where(gap_stop, o, stop)
            stop_kind = np.where(gap_stop, 2, 1)
            stopped = rec_single(hit_stop, stop_px, k, stop_kind)
            alive = alive & ~stopped

            if exit_rule == "X4":
                hit_c = alive & (c > s5)
                exited_c = rec_single(hit_c, c, k, 5)
                alive = alive & ~exited_c

            target_hold = int(exit_rule[4:]) if exit_rule.startswith("hold") else K
            if k == target_hold - 1:
                timed = rec_single(alive, c, k, 6)
                alive = alive & ~timed

        elif exit_rule in ("X5", "X6"):
            hit_stop = alive & (l <= active_stop + tol)
            gap_stop = hit_stop & (o <= active_stop + tol)
            stop_px = np.where(gap_stop, o, active_stop)
            stop_kind = np.where(gap_stop, 2, 1)

            # Stopped before the +1R touch: whole position out
            stopped_pre_t1 = hit_stop & ~t1_hit
            rec_single(stopped_pre_t1, stop_px, k, stop_kind)
            alive = alive & ~stopped_pre_t1

            # Stopped after the +1R touch: tranche 2 out
            stopped_post_t1 = hit_stop & t1_hit & alive
            t2_px[stopped_post_t1] = stop_px[stopped_post_t1]
            t2_kind[stopped_post_t1] = stop_kind[stopped_post_t1]
            t2_day[stopped_post_t1] = k + 1
            alive = alive & ~stopped_post_t1

            # Tranche 1 at +1 planned risk
            t1_target = entry_px + planned_risk
            can_hit_t1 = alive & ~t1_hit & (h >= t1_target - tol)
            t1_hit[can_hit_t1] = True
            t1_day[can_hit_t1] = k + 1
            t1_px[can_hit_t1] = np.maximum(o[can_hit_t1], t1_target[can_hit_t1])
            active_stop[can_hit_t1] = np.maximum(active_stop[can_hit_t1], entry_px[can_hit_t1])

            # Trail for tranche 2, strictly after the touch bar
            trail_ok = alive & t1_hit & (k > t1_day - 1)
            if exit_rule == "X5":
                if k >= 2:
                    prior_low = L[:, k - 2]
                    m = trail_ok
                    active_stop[m] = np.maximum(active_stop[m], prior_low[m])
            elif k >= 1:
                ema_prev = E21[:, k - 1]
                m = trail_ok & np.isfinite(ema_prev)
                active_stop[m] = np.maximum(active_stop[m], ema_prev[m])

            if k == K - 1:
                rem_unhit_t1 = alive & ~t1_hit
                rec_single(rem_unhit_t1, c, k, 6)
                rem_hit_t1 = alive & t1_hit
                t2_px[rem_hit_t1] = c[rem_hit_t1]
                t2_kind[rem_hit_t1] = 6
                t2_day[rem_hit_t1] = k + 1
                alive = np.zeros(M, dtype=bool)
        else:
            raise ValueError(f"unknown exit rule {exit_rule}")

    if exit_rule in ("X5", "X6"):
        has_both = valid & t1_hit & np.isfinite(t1_px) & np.isfinite(t2_px)
        xp[has_both] = 0.5 * t1_px[has_both] + 0.5 * t2_px[has_both]
        xd[has_both] = np.maximum(t1_day[has_both], t2_day[has_both])
        xk[has_both] = 3

    good = valid & np.isfinite(xp)
    with np.errstate(all="ignore"):
        gross = (xp - entry_px) / planned_risk
        cost = (cb * entry_px + cs * xp) / planned_risk
        net = gross - cost
        adru = ((xp - entry_px) - (cb * entry_px + cs * xp)) / adr_rs

    nan = np.full(M, np.nan)
    return dict(
        filled=good,
        netR=np.where(good, net, nan),
        grossR=np.where(good, gross, nan),
        netADR=np.where(good, adru, nan),
        entry=np.where(good, entry_px, nan),
        exitp=np.where(good, xp, nan),
        risk=np.where(good, planned_risk, nan),
        day=np.where(good, xd, 0),
        kind=np.where(good, xk, 0),
    )


# ====================================================================== two-way clustered bootstrap & statistics
def two_way_ci(x: np.ndarray, g_date: np.ndarray, g_stock: np.ndarray, seed: int = SEED) -> tuple:
    """Two-way cluster bootstrap of the mean (dates and stocks resampled independently; each observation
    weighted by the product of its date draw count and its stock draw count).
    Returns (mean, ci_lo, ci_hi, p_two_sided), CI at 95%. CI parts are None when too few clusters."""
    x = np.asarray(x, dtype=float)
    if x.size == 0:
        return 0.0, None, None, None
    mean = float(x.mean())
    if x.size < 5:
        return mean, None, None, None
    _, i1 = np.unique(np.asarray(g_date), return_inverse=True)
    _, i2 = np.unique(np.asarray(g_stock), return_inverse=True)
    i1 = i1.reshape(-1)
    i2 = i2.reshape(-1)
    n1, n2 = int(i1.max()) + 1, int(i2.max()) + 1
    if n1 < 3 or n2 < 3:
        return mean, None, None, None
    rng = np.random.default_rng(seed)
    cnt1 = np.empty((BOOT, n1), dtype=np.float64)
    cnt2 = np.empty((BOOT, n2), dtype=np.float64)
    for b in range(BOOT):
        cnt1[b] = np.bincount(rng.integers(0, n1, n1), minlength=n1)
        cnt2[b] = np.bincount(rng.integers(0, n2, n2), minlength=n2)
    W = cnt1[:, i1] * cnt2[:, i2]            # (B, M)
    den = W.sum(axis=1)
    num = W @ x
    with np.errstate(invalid="ignore", divide="ignore"):
        m = num / den
    m = m[np.isfinite(m)]
    if m.size < 100:
        return mean, None, None, None
    lo, hi = np.percentile(m, [2.5, 97.5])
    le, ge = int((m <= 0).sum()), int((m >= 0).sum())
    p = min(1.0, 2.0 * (min(le, ge) + 1) / (m.size + 1))
    return mean, float(lo), float(hi), float(p)


def _both_pos(h) -> bool:
    return h is not None and len(h) == 2 and all(x is not None and x > 0 for x in h)


def cell_verdict(
    n: int,
    sessions: int,
    abs_lo: float | None,
    q_abs: float | None,
    abs_halves: list,
    lift_mean: float | None,
    lift_lo: float | None,
    q_lift: float | None,
    lift_halves: list,
    lift_adr_mean: float | None,
) -> str:
    """Verdict rule exactly as prereg_v2.json "verdicts". First matching rule wins. Never PROVEN."""
    if n < MIN_N_STATS:
        return "UNDERPOWERED"
    if (sessions >= MIN_SESSIONS_STATS and abs_lo is not None and abs_lo > 0
            and q_abs is not None and q_abs <= FDR and _both_pos(abs_halves)):
        return "PROFITABLE AFTER COSTS"
    if (lift_lo is not None and lift_lo > 0 and q_lift is not None and q_lift <= FDR
            and _both_pos(lift_halves) and lift_adr_mean is not None and lift_adr_mean > 0):
        return "LIFT ONLY"
    if (lift_mean is not None and lift_mean > 0 and _both_pos(lift_halves)
            and lift_lo is not None and (lift_lo <= 0 or n < MIN_N_PROMISING_CI)):
        return "PROMISING"
    return "NO EDGE SEEN"


def compute_paired_controls(
    ev_t: np.ndarray,
    ev_tier: np.ndarray,
    ev_adr: np.ndarray,
    ev_stop_dist_adr: np.ndarray,
    entry_mode: str,
    exit_rule: str,
    D: dict,
    F: dict,
    pool_mask: np.ndarray,
    tier_ix: np.ndarray,
    K_draws: int = K_CTRL,
    seed: int = SEED,
) -> tuple[np.ndarray, np.ndarray]:
    """K matched random draws from the eligible pool on the same session and liquidity tier, evaluated under the
    event's entry rule, the event's stop distance in ADR, and the exit rule.
    Returns (mean_ctrl_netR, mean_ctrl_netADR) per event."""
    M = len(ev_t)
    H = horizon_of(exit_rule)
    out_r = np.full(M, np.nan)
    out_adr = np.full(M, np.nan)
    rng = np.random.default_rng(seed)
    c, o, h, l = D["c"], D["o"], D["h"], D["l"]
    sma5, ema21, adr = F["sma5"], F["ema21"], F["adr"]
    T, N = c.shape

    groups = {}
    for i in range(M):
        groups.setdefault((int(ev_t[i]), int(ev_tier[i])), []).append(i)

    for (t, tr), e_idxs in groups.items():
        if t + H >= T:
            continue
        cands = np.nonzero(pool_mask[t] & (tier_ix[t] == tr))[0]
        if len(cands) < MIN_CTRL_TIER:
            continue
        pick = rng.choice(cands, size=min(K_draws, len(cands)), replace=False)
        kp = len(pick)

        O_c = o[t + 1:t + 1 + H, pick].T
        H_c = h[t + 1:t + 1 + H, pick].T
        L_c = l[t + 1:t + 1 + H, pick].T
        C_c = c[t + 1:t + 1 + H, pick].T
        S5_c = sma5[t + 1:t + 1 + H, pick].T
        E21_c = ema21[t + 1:t + 1 + H, pick].T
        adr_c = adr[t, pick] * c[t, pick] / 100.0

        for ei in e_idxs:
            stop_dist = ev_stop_dist_adr[ei] * adr_c
            if entry_mode == "E3":
                eref = floor_tick(c[t, pick] - 0.5 * adr_c)
            elif entry_mode == "E1":
                eref = tick_up(h[t, pick])
            else:
                eref = c[t, pick]
            stop_c = eref - stop_dist
            tr_arr = np.full(kp, tr, dtype=int)

            sim = simulate_trades(entry_mode, eref, stop_c, adr_c, tr_arr, O_c, H_c, L_c, C_c, S5_c,
                                  exit_rule, max_hold=H, ema21=E21_c)
            filled = sim["filled"]
            if filled.sum() >= 3:
                out_r[ei] = np.nanmean(sim["netR"][filled])
                out_adr[ei] = np.nanmean(sim["netADR"][filled])

    return out_r, out_adr


# ====================================================================== signal extraction functions
def extract_f17_theme_signals(
    D: dict,
    F: dict,
    groups: list[tuple[str, list[int]]],
    min_session_idx: int,
    t_hi: int,
) -> dict:
    """F17 Theme Laggard vs Leader Catch-Up. Two passes: (1) per theme and session, liquid count, 5-day median
    return and breakout count; (2) trigger = top tercile of the session's theme medians OR >= 2 breakouts."""
    c, h, l, v = D["c"], D["h"], D["l"], D["v"]
    adr, rs63, ema21, up50, liq = F["adr"], F["rs63"], F["ema21"], F["up50"], F["liq"]
    T, N = c.shape
    c5 = SC.shift(c, 5)
    ret5 = np.where(c5 > 0, (c / c5 - 1.0) * 100.0, np.nan)
    volz, vmed, h20 = F["volz"], F["vmed"], F["H20"]
    locked = F["locked"]
    t_lo = max(min_session_idx, 20)
    sessions = range(t_lo, t_hi + 1)

    G = len(groups)
    nliq_tab = np.zeros((G, T), dtype=np.int32)
    med_tab = np.full((G, T), np.nan)
    bo_tab = np.zeros((G, T), dtype=np.int32)
    gmem = []
    for gi, (gname, mem) in enumerate(groups):
        mem = np.asarray(mem, dtype=int)
        gmem.append(mem)
        if len(mem) < 5:
            continue
        for t in sessions:
            L_mem = liq[t, mem]
            n_liq = int(L_mem.sum())
            if n_liq < 3:
                continue
            nliq_tab[gi, t] = n_liq
            med_tab[gi, t] = np.nanmedian(ret5[t, mem[L_mem]])
            bo_tab[gi, t] = int((
                (c[t, mem] >= h20[t, mem] * 0.999)
                & ((volz[t, mem] >= 1.0) | (v[t, mem] >= 1.5 * vmed[t, mem]))
                & L_mem
            ).sum())

    events = {
        "F17_LAGGARD_N10": {"t": [], "j": [], "theme": []},
        "F17_LEADER_N10": {"t": [], "j": [], "theme": []},
        "F17_LAGGARD_ALL": {"t": [], "j": [], "theme": []},
        "F17_LEADER_ALL": {"t": [], "j": [], "theme": []},
    }
    seen = {k: set() for k in events}

    def add(key, t, j, gname):
        if (t, j) in seen[key]:
            return
        seen[key].add((t, j))
        events[key]["t"].append(t)
        events[key]["j"].append(j)
        events[key]["theme"].append(gname)

    for t in sessions:
        ok = (nliq_tab[:, t] >= 3) & np.isfinite(med_tab[:, t])
        if ok.sum() < 3:
            continue
        q67 = float(np.percentile(med_tab[ok, t], 200.0 / 3.0))
        for gi, (gname, _mem) in enumerate(groups):
            if nliq_tab[gi, t] < 3:
                continue
            triggered = (med_tab[gi, t] >= q67) or (bo_tab[gi, t] >= 2)
            if not triggered:
                continue
            mem = gmem[gi]
            is_n10 = nliq_tab[gi, t] >= 10

            # Leader: #1 RS63 among liquid, unlocked members with finite RS63 and ADR
            L_mem = liq[t, mem]
            cand = mem[L_mem & ~locked[t, mem] & np.isfinite(rs63[t, mem]) & np.isfinite(adr[t, mem])]
            if cand.size:
                j_top = int(cand[np.argmax(rs63[t, cand])])
                if rs63[t, j_top] >= 85:
                    add("F17_LEADER_ALL", t, j_top, gname)
                    if is_n10:
                        add("F17_LEADER_N10", t, j_top, gname)

            # Laggards: RS63 55-80, close > rising SMA50, coiled near EMA21
            for j in mem[L_mem]:
                if not (np.isfinite(c[t, j]) and np.isfinite(adr[t, j]) and not locked[t, j]):
                    continue
                r_val = rs63[t, j]
                if not np.isfinite(r_val):
                    continue
                dist_ema21_pct = abs(c[t, j] / ema21[t, j] - 1.0) * 100.0
                is_coiled = dist_ema21_pct <= 1.5 * adr[t, j]
                if 55 <= r_val <= 80 and up50[t, j] and is_coiled:
                    add("F17_LAGGARD_ALL", t, int(j), gname)
                    if is_n10:
                        add("F17_LAGGARD_N10", t, int(j), gname)

    out = {}
    for k, ev in events.items():
        t_arr = np.array(ev["t"], dtype=int)
        j_arr = np.array(ev["j"], dtype=int)
        if len(t_arr) == 0:
            out[k] = {"t": t_arr, "j": j_arr, "theme": np.array([])}
            continue
        keep = SC.apply_cooldown(t_arr, j_arr, cooldown=5)
        out[k] = {
            "t": t_arr[keep],
            "j": j_arr[keep],
            "theme": np.array(ev["theme"])[keep],
        }
    return out


def extract_f11_insider_signals(
    D: dict,
    F: dict,
    insider_feed_w20: np.ndarray,
    min_session_idx: int,
    t_hi: int,
) -> dict:
    """F11 Insider Cluster Buys (promoter/director purchases >= Rs 0.5 Cr over trailing 20 sessions
    with constructive price structure: close > EMA50 and close > EMA21)."""
    c, adr, liq, up50, ema21 = D["c"], F["adr"], F["liq"], F["up50"], F["ema21"]
    ema50 = SC.ema_cols(c, 50)
    T, N = c.shape

    ts, js = [], []
    for t in range(min_session_idx, t_hi + 1):
        val_cr = insider_feed_w20[t]
        has_cluster = val_cr >= 0.5
        constructive = (c[t] > ema50[t]) & (c[t] > ema21[t]) & up50[t]
        hits = has_cluster & constructive & liq[t] & ~F["locked"][t] & np.isfinite(adr[t])
        idxs = np.nonzero(hits)[0]
        for j in idxs:
            ts.append(t)
            js.append(j)

    t_arr = np.array(ts, dtype=int)
    j_arr = np.array(js, dtype=int)
    if len(t_arr) == 0:
        return {"t": t_arr, "j": j_arr}
    keep = SC.apply_cooldown(t_arr, j_arr, cooldown=5)
    return {"t": t_arr[keep], "j": j_arr[keep]}


def extract_f12_deals_signals(
    D: dict,
    F: dict,
    deals_net_val: np.ndarray,
    deals_ref_px: np.ndarray,
    min_session_idx: int,
    t_hi: int,
) -> dict:
    """F12 Institutional Deals Follow: net institutional buy on deal day d >= Rs 5 Cr. At session t = d+1,
    price holds above deal VWAP / deal-day low and 3-day runup <= 8%. Entry at t+1 open."""
    c, l, adr, liq = D["c"], D["l"], F["adr"], F["liq"]
    c3 = SC.shift(c, 3)
    ret3 = np.where(c3 > 0, (c / c3 - 1.0) * 100.0, np.nan)
    T, N = c.shape

    ts, js, deal_days = [], [], []
    for d in range(min_session_idx, t_hi):
        hit_d = np.nonzero(deals_net_val[d] >= 5.0)[0]
        if len(hit_d) == 0:
            continue
        t = d + 1
        if t > t_hi:
            continue
        for j in hit_d:
            if not (liq[t, j] and not F["locked"][t, j] and np.isfinite(adr[t, j])):
                continue
            ref_px = deals_ref_px[d, j] if np.isfinite(deals_ref_px[d, j]) else l[d, j]
            holds_above = (c[t, j] >= ref_px * 0.995) or (c[t, j] >= l[d, j])
            not_extended = ret3[t, j] <= 8.0
            if holds_above and not_extended:
                ts.append(t)
                js.append(j)
                deal_days.append(d)

    t_arr = np.array(ts, dtype=int)
    j_arr = np.array(js, dtype=int)
    if len(t_arr) == 0:
        return {"t": t_arr, "j": j_arr, "deal_d": np.array([], dtype=int)}
    keep = SC.apply_cooldown(t_arr, j_arr, cooldown=5)
    return {"t": t_arr[keep], "j": j_arr[keep], "deal_d": np.array(deal_days, dtype=int)[keep]}


def extract_f04_pullback_signals(
    D: dict,
    F: dict,
    min_session_idx: int,
    t_hi: int,
) -> dict:
    """F04 Trend Pullback: RS63 >= 75, close > rising SMA50, close > SMA200;
    3-5 day low-volume pullback to EMA21 (low <= EMA21 and close >= EMA21 - 0.5 ADR, v <= 0.85 * vmed)."""
    c, l, v = D["c"], D["l"], D["v"]
    adr, rs63, ema21, up50, vmed, liq = F["adr"], F["rs63"], F["ema21"], F["up50"], F["vmed"], F["liq"]
    sma200 = SC.rmean(c, 200, 180)
    T, N = c.shape

    down = F["down1"]
    pull_cnt = np.zeros((T, N), dtype=int)
    for t in range(1, T):
        pull_cnt[t] = np.where(down[t], pull_cnt[t - 1] + 1, 0)
    pull_prev = SC.shift(pull_cnt, 1)

    ts, js = [], []
    for t in range(min_session_idx, t_hi + 1):
        uptrend = (rs63[t] >= 75.0) & up50[t] & (c[t] > sma200[t])
        pullback = (pull_prev[t] >= 2) & (pull_prev[t] <= 5) & (l[t] <= ema21[t]) & (c[t] >= ema21[t] - 0.5 * adr[t] * c[t] / 100.0)
        vdu = v[t] <= 0.85 * vmed[t]
        hits = uptrend & pullback & vdu & liq[t] & ~F["locked"][t] & np.isfinite(adr[t])
        idxs = np.nonzero(hits)[0]
        for j in idxs:
            ts.append(t)
            js.append(j)

    t_arr = np.array(ts, dtype=int)
    j_arr = np.array(js, dtype=int)
    if len(t_arr) == 0:
        return {"t": t_arr, "j": j_arr}
    keep = SC.apply_cooldown(t_arr, j_arr, cooldown=5)
    return {"t": t_arr[keep], "j": j_arr[keep]}


# ====================================================================== in-family ranker (F18) and paired test
def evaluate_in_family_ranker(
    family_name: str,
    ev: dict,
    sim_results: dict,
    smooth_mom: np.ndarray,
    seed: int = SEED,
) -> dict:
    """F18 smooth momentum ranker WITHIN a single family (sub-split, no verdict).
    Q1 = top 25% of family signals by smooth momentum, Q4 = bottom 25%."""
    t_arr = ev["t"]
    j_arr = ev["j"]
    filled = sim_results["filled"]
    netR = sim_results["netR"]

    valid = filled & np.isfinite(netR)
    if valid.sum() < 20:
        return {"status": "UNDERPOWERED", "n": int(valid.sum())}

    t_v = t_arr[valid]
    j_v = j_arr[valid]
    r_v = netR[valid]
    scores_v = smooth_mom[t_v, j_v]

    finite_s = np.isfinite(scores_v)
    if finite_s.sum() < 20:
        return {"status": "UNDERPOWERED", "n": int(finite_s.sum())}

    pcts = np.full(len(r_v), np.nan)
    pcts[finite_s] = np.argsort(np.argsort(scores_v[finite_s])) / float(finite_s.sum()) * 100.0

    q1_mask = pcts >= 75.0
    q4_mask = pcts <= 25.0

    n_q1 = int(q1_mask.sum())
    n_q4 = int(q4_mask.sum())
    mean_all = float(np.mean(r_v))
    mean_q1 = float(np.mean(r_v[q1_mask])) if n_q1 else None
    mean_q4 = float(np.mean(r_v[q4_mask])) if n_q4 else None

    q1_lift = (mean_q1 - mean_all) if mean_q1 is not None else None
    spread_q1_q4 = (mean_q1 - mean_q4) if (mean_q1 is not None and mean_q4 is not None) else None

    q1_ci = None
    if n_q1 >= 10:
        d = r_v[q1_mask] - mean_all
        _, lo, hi, _ = two_way_ci(d, t_v[q1_mask], j_v[q1_mask], seed=seed + 101)
        if lo is not None:
            q1_ci = [_f(lo), _f(hi)]

    return {
        "status": "COMPUTED",
        "family": family_name,
        "n_total": int(len(r_v)),
        "mean_unranked": _f(mean_all),
        "q1": {"n": n_q1, "mean": _f(mean_q1), "lift_vs_unranked": _f(q1_lift), "lift_ci95": q1_ci},
        "q4": {"n": n_q4, "mean": _f(mean_q4)},
        "spread_q1_q4": _f(spread_q1_q4),
    }


def paired_lag_minus_lead(lag: dict, lead: dict) -> dict:
    """Same theme-session, both arms filled, same entry/exit/stop rule. lag/lead = {'ev':..., 'sim':...}."""
    def agg(d):
        ev, sim = d["ev"], d["sim"]
        out = {}
        for i in np.nonzero(sim["filled"])[0]:
            key = (int(ev["t"][i]), str(ev["theme"][i]))
            slot = out.setdefault(key, dict(r=[], a=[], j=int(ev["j"][i])))
            slot["r"].append(float(sim["netR"][i]))
            slot["a"].append(float(sim["netADR"][i]))
        return out

    A, B = agg(lag), agg(lead)
    keys = sorted(set(A) & set(B))
    if len(keys) < 10:
        return {"status": "UNDERPOWERED", "n_pairs": len(keys)}
    dR = np.array([np.mean(A[k]["r"]) - np.mean(B[k]["r"]) for k in keys])
    dA = np.array([np.mean(A[k]["a"]) - np.mean(B[k]["a"]) for k in keys])
    dates = np.array([k[0] for k in keys], dtype=int)
    stocks = np.array([A[k]["j"] for k in keys], dtype=int)
    mR, loR, hiR, pR = two_way_ci(dR, dates, stocks, seed=SEED + 901)
    mA, loA, hiA, _ = two_way_ci(dA, dates, stocks, seed=SEED + 903)
    return {
        "status": "COMPUTED",
        "n_pairs": len(keys),
        "n_dates": int(len(np.unique(dates))),
        "mean_diff_netR": _f(mR),
        "diff_netR_ci95": [_f(loR), _f(hiR)] if loR is not None else None,
        "p_netR": _f(pR),
        "mean_diff_netADR": _f(mA),
        "diff_netADR_ci95": [_f(loA), _f(hiA)] if loA is not None else None,
    }


# ====================================================================== cell specifications
FAMILY_STOP_RULE = {"F17": "F17", "F11": "F11", "F12": "F12", "F04": "F04"}


def build_cell_specs() -> list[dict]:
    """The 39 declared verdict cells. Arms of one family share a stop rule."""
    specs: list[dict] = []

    def add(prefix, fam, arm, sig, entry, exits):
        for ex in exits:
            specs.append(dict(
                cell_id=f"{prefix}_{entry}_{ex.upper()}",
                fam=fam, arm=arm, sig=sig, rule=FAMILY_STOP_RULE[fam], entry=entry, exit=ex,
            ))

    f17_lag = ["X5", "X4", "hold10", "hold15", "hold20", "X6"]
    add("F17_LAGGARD_N10", "F17", "LAGGARD_N10", "F17_LAGGARD_N10", "E2", f17_lag)
    add("F17_LAGGARD_N10", "F17", "LAGGARD_N10", "F17_LAGGARD_N10", "E1", ["X5"])
    add("F17_LEADER_N10", "F17", "LEADER_N10", "F17_LEADER_N10", "E2", ["X5", "hold10", "hold15", "hold20", "X6"])
    add("F17_LAGGARD_ALL", "F17", "LAGGARD_ALL", "F17_LAGGARD_ALL", "E2", ["X5"])
    add("F17_LEADER_ALL", "F17", "LEADER_ALL", "F17_LEADER_ALL", "E2", ["X5"])
    add("F11_INSIDER", "F11", "CLUSTER_BUY", "F11", "E2", ["hold10", "hold15", "hold20", "X5", "X4", "X6"])
    add("F12_DEALS", "F12", "INST_BUY", "F12", "E2", ["hold5", "hold10", "hold15", "hold20", "X5", "X4", "X6"])
    f04_exits = ["X5", "X4", "hold10", "hold15", "hold20", "X6"]
    add("F04_PULLBACK", "F04", "NEXT_OPEN", "F04", "E2", f04_exits)
    add("F04_PULLBACK", "F04", "LIMIT_TT", "F04", "E3", f04_exits)
    return specs


# ====================================================================== full study runner
def run_study(
    upto: str = UPTO,
    window: int = WINDOW,
    progress: bool = True,
    prereg_path: Path = PREREG_PATH,
    runs_log: Path = RUNS_LOG,
    results_path: Path = RESULTS_PATH,
    report_path: Path = REPORT_PATH,
) -> dict:
    t_start = time.time()
    prereg = require_prereg(Path(prereg_path))
    require_script_hash(prereg)
    log_run_start(Path(runs_log), prereg, upto, window, Path(prereg_path))

    def log(msg):
        if progress:
            print(f"[{time.strftime('%H:%M:%S')}] {msg}", flush=True)

    log(f"Starting Batch 1 Study v2 up to {upto} (window {window} + warmup {WARMUP})")

    # 1. Load bars and regime
    t0 = time.time()
    D = SC.load_bars(upto, window + WARMUP, progress=False)
    dates = D["dates"]
    syms = [str(s) for s in D["syms"]]
    T, N = len(dates), len(syms)
    log(f"Loaded bars: {T} sessions, {N} symbols ({time.time() - t0:.1f}s)")

    regime, chop, below200, notetf = SC.load_regime(upto, dates, syms)
    D["notetf"] = notetf
    ext = dict(
        regime=regime,
        chop=chop,
        idx_below200=below200,
        react=np.zeros((T, N), dtype=bool),
        bm_ahead=np.zeros((T, N), dtype=np.int8),
        listing_ord=np.full(N, np.nan),
        listing_idx=np.full(N, -1, dtype=int),
        date_ord=[dt.date.fromisoformat(d).toordinal() for d in dates],
    )
    t0 = time.time()
    F = SC.compute_features(D, ext)
    log(f"Computed features ({time.time() - t0:.1f}s)")

    # 2. Auction mask on ls (2026-08-03 break for F&O symbols)
    fno_list = json.loads(Path(FNO_PATH).read_text(encoding="utf-8")) if Path(FNO_PATH).exists() else []
    fno_set = set(fno_list)
    is_fno = np.array([s in fno_set for s in syms], dtype=bool)
    is_post_auction = np.array([d >= AUCTION_SWITCH for d in dates], dtype=bool)
    auction_mask = is_post_auction[:, None] & is_fno[None, :]
    F["ls_masked"] = np.where(auction_mask, np.nan, F["ls"])
    n_auction_rows = int(auction_mask.sum())
    log(f"Applied auction mask to ls: {n_auction_rows} rows masked to NaN")

    # 3. Groups for F17
    t0 = time.time()
    groups, grp_status = SC.load_groups(syms)
    log(f"Loaded sub-industry groups: {len(groups)} groups ({grp_status}) ({time.time() - t0:.1f}s)")

    # 4. Feeds for F11 and F12
    t0 = time.time()
    insider_w20 = load_insider_feed(dates, syms)
    deals_net, deals_px = load_deals_feed(dates, syms)
    log(f"Loaded feeds: insider + deals ({time.time() - t0:.1f}s)")

    # 5. F18 smooth momentum components
    t0 = time.time()
    fip63 = compute_fip63(F["ret"], window=63)
    smooth_mom = compute_smooth_momentum(F["rs63"], fip63, F["dvz"], F["liq"])
    log(f"Computed FIP63 and smooth momentum composite ({time.time() - t0:.1f}s)")

    # Windows and bounds
    w0_all = T - window
    w0_feed = bisect.bisect_left(dates, FEED_START)
    t_hi = T - 1 - MAX_HOLD
    half_all = np.where(np.arange(T) < w0_all + window // 2, 0, 1).astype(np.int8)
    half_feed = np.where(np.arange(T) < w0_feed + (T - w0_feed) // 2, 0, 1).astype(np.int8)

    tier_ix = SC.tier_index(F["turn_med_y"])
    pool_mask = F["liq"] & ~F["locked"] & np.isfinite(F["adr"])
    log(f"Resolvable window: {dates[w0_all]} to {dates[t_hi]} (feed window: {dates[w0_feed]} to {dates[t_hi]})")

    # 6. Family signals
    log("Extracting signals across the 5 catalogue families...")
    signals = {}
    signals["F17"] = extract_f17_theme_signals(D, F, groups, w0_all, t_hi)
    signals["F11"] = extract_f11_insider_signals(D, F, insider_w20, w0_feed, t_hi)
    signals["F12"] = extract_f12_deals_signals(D, F, deals_net, deals_px, w0_feed, t_hi)
    signals["F04"] = extract_f04_pullback_signals(D, F, w0_all, t_hi)

    SIGS = {
        "F17_LAGGARD_N10": signals["F17"]["F17_LAGGARD_N10"],
        "F17_LEADER_N10": signals["F17"]["F17_LEADER_N10"],
        "F17_LAGGARD_ALL": signals["F17"]["F17_LAGGARD_ALL"],
        "F17_LEADER_ALL": signals["F17"]["F17_LEADER_ALL"],
        "F11": signals["F11"],
        "F12": signals["F12"],
        "F04": signals["F04"],
    }

    # Control pool: liquid, unlocked, finite ADR, and not a signal of any family on that session
    sig_mask = np.zeros((T, N), dtype=bool)
    for ev in [signals["F11"], signals["F12"], signals["F04"]] + list(signals["F17"].values()):
        if len(ev["t"]):
            sig_mask[np.asarray(ev["t"], dtype=int), np.asarray(ev["j"], dtype=int)] = True
    pool_ctrl = pool_mask & ~sig_mask

    # 7. Declared cells
    specs = build_cell_specs()
    c, o, h, l = D["c"], D["o"], D["h"], D["l"]
    sma5 = F["sma5"]
    adr = F["adr"]
    ema21 = F["ema21"]

    cell_results: dict[str, dict] = {}
    raw: dict[str, dict] = {}
    sim_store: dict[str, dict] = {}
    p_abs_list: list[float] = []
    p_lift_list: list[float] = []

    log(f"Simulating {len(specs)} declared verdict cells with controls and 2-way clustered CI...")
    for idx_cell, spec in enumerate(specs):
        cid = spec["cell_id"]
        ev = SIGS[spec["sig"]]
        emode = spec["entry"]
        erule = spec["exit"]
        rule = spec["rule"]
        fam = spec["fam"]
        half_mask = half_feed if fam in ("F11", "F12") else half_all
        H_ex = horizon_of(erule)

        t_arr = ev["t"]
        j_arr = ev["j"]
        M = len(t_arr)
        base = dict(cell_id=cid, family=fam, arm=spec["arm"], entry=emode, exit=erule, horizon=H_ex, stop_rule=rule)

        if M == 0:
            cell_results[cid] = dict(base, status="NO_SIGNALS", n_signals=0, verdict="UNDERPOWERED")
            p_abs_list.append(1.0)
            p_lift_list.append(1.0)
            continue

        O_f = np.zeros((M, MAX_HOLD))
        H_f = np.zeros((M, MAX_HOLD))
        L_f = np.zeros((M, MAX_HOLD))
        C_f = np.zeros((M, MAX_HOLD))
        S5_f = np.zeros((M, MAX_HOLD))
        E21_f = np.zeros((M, MAX_HOLD))
        adr_rs = np.zeros(M)
        s0 = np.zeros(M)
        entry_ref = np.zeros(M)
        tier_ev = np.zeros(M, dtype=int)

        for i in range(M):
            ti, ji = int(t_arr[i]), int(j_arr[i])
            adr_rs[i] = adr[ti, ji] * c[ti, ji] / 100.0
            tier_ev[i] = tier_ix[ti, ji]
            O_f[i] = o[ti + 1:ti + 1 + MAX_HOLD, ji]
            H_f[i] = h[ti + 1:ti + 1 + MAX_HOLD, ji]
            L_f[i] = l[ti + 1:ti + 1 + MAX_HOLD, ji]
            C_f[i] = c[ti + 1:ti + 1 + MAX_HOLD, ji]
            S5_f[i] = sma5[ti + 1:ti + 1 + MAX_HOLD, ji]
            E21_f[i] = ema21[ti + 1:ti + 1 + MAX_HOLD, ji]

            if emode == "E3":
                entry_ref[i] = floor_tick(c[ti, ji] - 0.5 * adr_rs[i])
            elif emode == "E1":
                entry_ref[i] = tick_up(h[ti, ji])
            else:
                entry_ref[i] = c[ti, ji]

            extra = float(l[int(ev["deal_d"][i]), ji]) if rule == "F12" else np.nan
            s0[i] = signal_s0(rule, ti, ji, l, adr_rs[i], extra)

        stop_px = stop_from_s0(rule, entry_ref, s0, adr_rs)
        with np.errstate(all="ignore"):
            widths = (entry_ref - stop_px) / np.where(adr_rs > 0, adr_rs, np.nan)
        valid_sig = np.isfinite(stop_px) & (stop_px < entry_ref)

        sim = simulate_trades(emode, entry_ref, stop_px, adr_rs, tier_ev, O_f, H_f, L_f, C_f, S5_f, erule,
                              max_hold=H_ex, ema21=E21_f)
        filled = sim["filled"]
        counts = setup_counts(stop_px, entry_ref, filled)
        wstats = width_stats(widths[valid_sig])
        n_filled = counts["n_filled"]
        cell_base = dict(base, **counts, stop_width_adr=wstats)

        if n_filled < 5:
            cell_results[cid] = dict(cell_base, status="UNDERPOWERED")
            p_abs_list.append(1.0)
            p_lift_list.append(1.0)
            continue

        f = filled
        r_f = sim["netR"][f]
        adr_f = sim["netADR"][f]
        t_f = t_arr[f]
        j_f = j_arr[f]
        tr_f = tier_ev[f]
        stop_dist_adr = (entry_ref[f] - stop_px[f]) / adr_rs[f]

        c_r, c_adr = compute_paired_controls(
            t_f, tr_f, adr_rs[f], stop_dist_adr, emode, erule, D, F, pool_ctrl, tier_ix,
            seed=SEED + idx_cell * 17,
        )
        has_p = np.isfinite(c_r) & np.isfinite(r_f)
        n_paired = int(has_p.sum())

        mean_abs, abs_lo, abs_hi, p_abs = two_way_ci(r_f, t_f, j_f, seed=SEED + idx_cell * 3)

        if n_paired >= 5:
            lift_arr = r_f[has_p] - c_r[has_p]
            lift_adr_arr = adr_f[has_p] - c_adr[has_p]
            mean_lift, lift_lo, lift_hi, p_lift = two_way_ci(lift_arr, t_f[has_p], j_f[has_p], seed=SEED + idx_cell * 5)
            mean_adr_lift, lift_adr_lo, lift_adr_hi, _ = two_way_ci(lift_adr_arr, t_f[has_p], j_f[has_p], seed=SEED + idx_cell * 7)
            h0_p = half_mask[t_f[has_p]] == 0
            h1_p = half_mask[t_f[has_p]] == 1
            half_lift_raw = [
                float(np.mean(lift_arr[h0_p])) if h0_p.sum() >= 5 else None,
                float(np.mean(lift_arr[h1_p])) if h1_p.sum() >= 5 else None,
            ]
        else:
            mean_lift = lift_lo = lift_hi = p_lift = None
            mean_adr_lift = lift_adr_lo = lift_adr_hi = None
            half_lift_raw = [None, None]

        h0_m = half_mask[t_f] == 0
        h1_m = half_mask[t_f] == 1
        half_abs_raw = [
            float(np.mean(r_f[h0_m])) if h0_m.sum() >= 5 else None,
            float(np.mean(r_f[h1_m])) if h1_m.sum() >= 5 else None,
        ]
        n_sessions = int(len(np.unique(t_f)))

        p_abs_list.append(p_abs if p_abs is not None else 1.0)
        p_lift_list.append(p_lift if p_lift is not None else 1.0)

        raw[cid] = dict(
            n_filled=n_filled, n_sessions=n_sessions, abs_lo=abs_lo, abs_halves=half_abs_raw,
            lift_mean=mean_lift, lift_lo=lift_lo, lift_halves=half_lift_raw, lift_adr_mean=mean_adr_lift,
        )
        sim_store[cid] = dict(ev=ev, sim=sim)
        cell_results[cid] = dict(
            cell_base,
            n_sessions=n_sessions,
            fill_rate_all=_f(n_filled / M),
            mean_net_r=_f(mean_abs),
            abs_ci95=[_f(abs_lo), _f(abs_hi)] if abs_lo is not None else None,
            p_abs=_f(p_abs),
            win_rate=_f(np.mean(r_f > 0)),
            mean_net_adr=_f(np.mean(adr_f)),
            mean_by_half=[_f(x) for x in half_abs_raw],
            n_paired=n_paired,
            lift_vs_control=_f(mean_lift),
            lift_ci95=[_f(lift_lo), _f(lift_hi)] if lift_lo is not None else None,
            p_lift=_f(p_lift),
            lift_by_half=[_f(x) for x in half_lift_raw],
            lift_adr_units=_f(mean_adr_lift),
            lift_adr_ci95=[_f(lift_adr_lo), _f(lift_adr_hi)] if lift_adr_lo is not None else None,
            status="COMPUTED",
        )

    # 8. BH-FDR over the declared verdict cells, then the verdict rule
    q_abs_list = SC.bh_qvalues(p_abs_list)
    q_lift_list = SC.bh_qvalues(p_lift_list)
    for i, spec in enumerate(specs):
        cid = spec["cell_id"]
        res = cell_results[cid]
        if cid not in raw:
            res["verdict"] = "UNDERPOWERED"
            continue
        rw = raw[cid]
        res["q_abs"] = _f(q_abs_list[i])
        res["q_lift"] = _f(q_lift_list[i])
        res["verdict"] = cell_verdict(
            rw["n_filled"], rw["n_sessions"], rw["abs_lo"], q_abs_list[i], rw["abs_halves"],
            rw["lift_mean"], rw["lift_lo"], q_lift_list[i], rw["lift_halves"], rw["lift_adr_mean"],
        )

    # 9. Sub-analyses (no verdict labels)
    log("Evaluating F18 in-family ranker and the paired leader-minus-laggard test (sub-analyses)...")
    ranker_targets = [
        ("F17_LAGGARD_N10", "F17_LAGGARD_N10_E2_X5"),
        ("F17_LEADER_N10", "F17_LEADER_N10_E2_X5"),
        ("F11_INSIDER", "F11_INSIDER_E2_X5"),
        ("F12_DEALS", "F12_DEALS_E2_X5"),
        ("F04_PULLBACK_E2", "F04_PULLBACK_E2_X5"),
        ("F04_PULLBACK_E3", "F04_PULLBACK_E3_X5"),
    ]
    ranker_evals = {}
    for fam_key, target_cid in ranker_targets:
        sd = sim_store.get(target_cid)
        if sd:
            ranker_evals[fam_key] = evaluate_in_family_ranker(fam_key, sd["ev"], sd["sim"], smooth_mom)

    paired = {}
    for label, lag_id, lead_id in [
        ("X5", "F17_LAGGARD_N10_E2_X5", "F17_LEADER_N10_E2_X5"),
        ("HOLD10", "F17_LAGGARD_N10_E2_HOLD10", "F17_LEADER_N10_E2_HOLD10"),
    ]:
        if lag_id in sim_store and lead_id in sim_store:
            paired[label] = dict(lag=lag_id, lead=lead_id, **paired_lag_minus_lead(sim_store[lag_id], sim_store[lead_id]))

    # Stop-width summary per (family, arm, entry)
    stop_summary = {}
    for spec in specs:
        key = f"{spec['fam']}|{spec['arm']}|{spec['entry']}"
        if key not in stop_summary:
            stop_summary[key] = cell_results[spec["cell_id"]].get("stop_width_adr")

    verdict_counts = {
        v: sum(1 for cr in cell_results.values() if cr.get("verdict") == v)
        for v in ("PROFITABLE AFTER COSTS", "LIFT ONLY", "PROMISING", "NO EDGE SEEN", "UNDERPOWERED")
    }

    final_results = {
        "meta": dict(
            study="BATCH1_CATALOGUE",
            node="RB_BATCH1_STUDY",
            version=PREREG_VERSION,
            attribution_id=ATTRIBUTION_ID,
            asof=upto,
            window_sessions=window,
            headline_dates=[dates[w0_all], dates[-1]],
            feed_dates=[dates[w0_feed], dates[-1]],
            fno_auction_switch=AUCTION_SWITCH,
            auction_rows_masked=n_auction_rows,
            control_pool_excludes_signals=True,
            prereg_sha256=prereg["protocol_sha256"],
            script_sha256=script_sha(),
            seed=SEED,
            bootstrap=BOOT,
            status="EXPLORATORY - nothing here is PROVEN or SUPPORTED",
            runtime_sec=_f(time.time() - t_start, 1),
        ),
        "summary": {
            "total_declared_cells": len(specs),
            "verdict_counts": verdict_counts,
            "stop_width_adr_by_family_arm_entry": stop_summary,
        },
        "cells": cell_results,
        "f18_in_family_ranker_subsplit": ranker_evals,
        "paired_leader_minus_laggard_subsplit": paired,
    }

    Path(results_path).parent.mkdir(parents=True, exist_ok=True)
    Path(results_path).write_text(json.dumps(final_results, indent=1, ensure_ascii=False) + "\n", encoding="utf-8")
    log(f"Wrote results to {results_path}")

    v1_loaded = json.loads(RESULTS_V1_PATH.read_text(encoding="utf-8")) if RESULTS_V1_PATH.exists() else None
    build_markdown_report(final_results, Path(report_path), v1=v1_loaded)
    log(f"Wrote study report to {report_path}")

    log_run_end(Path(runs_log), prereg, Path(results_path), time.time() - t_start)
    return final_results


# ====================================================================== report builder
def _fmt_ci(v) -> str:
    if not v or v[0] is None or v[1] is None:
        return "N/A"
    return f"[{v[0]:+.3f}, {v[1]:+.3f}]"


def _fmt_halves(v) -> str:
    if not v:
        return "N/A"
    out = []
    for x in v:
        out.append("N/A" if x is None else f"{x:+.3f}")
    return " / ".join(out)


def build_markdown_report(res: dict, out_path: Path = REPORT_PATH, v1: dict | None = None) -> None:
    m = res["meta"]
    cells = res["cells"]
    sm = res["summary"]
    vc = sm["verdict_counts"]
    L: list[str] = []
    w = L.append

    w("# Batch 1 Catalogue study, v2 (RB_BATCH1_STUDY): report")
    w("")
    w(f"Attribution-ID: `{ATTRIBUTION_ID}`")
    w("")
    w(f"Pre-registration: `design/data/batch1_catalogue/prereg_v2.json`, protocol SHA-256 `{m['prereg_sha256']}`, script SHA-256 `{m['script_sha256']}`. Supersedes v1 (`prereg_v1.json`, protocol SHA-256 `{V1_PROTOCOL_SHA[:16]}...`).")
    w("")
    w("Status: EXPLORATORY. Nothing here is PROVEN or SUPPORTED. v2 was registered after the v1 outcomes had been computed and read, so it is a corrected post-hoc study, not a blind test.")
    w("")
    w("## Answer")
    w("")
    w(f"Auto count over {sm['total_declared_cells']} declared cells: PROFITABLE AFTER COSTS {vc['PROFITABLE AFTER COSTS']}, LIFT ONLY {vc['LIFT ONLY']}, PROMISING {vc['PROMISING']}, NO EDGE SEEN {vc['NO EDGE SEEN']}, UNDERPOWERED {vc['UNDERPOWERED']}.")
    w("")
    w("## 1. v2 verdict cells")
    w("")
    w("Fill (valid) = filled / signals with stop < entry. Invalid = stop >= entry (counted separately, not unfilled). Net R and lift are in R units; lift is the paired difference to matched random controls.")
    w("")
    w("| Cell | Stop rule | Signals | Invalid | Valid | Filled | Fill (valid) | Sessions | Net R [95% CI] | Win% | Net ADR | Lift [95% CI] | q_lift | Halves net R | Halves lift | Verdict |")
    w("|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|")
    for cid, c in cells.items():
        if c.get("status") in ("NO_SIGNALS",):
            w(f"| `{cid}` | {c.get('stop_rule')} | 0 | 0 | 0 | 0 | N/A | 0 | N/A | N/A | N/A | N/A | N/A | N/A | N/A | `UNDERPOWERED` |")
            continue
        fr = c.get("fill_rate_valid")
        fr_s = f"{fr * 100:.1f}%" if fr is not None else "N/A"
        if c.get("status") == "UNDERPOWERED":
            w(f"| `{cid}` | {c['stop_rule']} | {c['n_signals']} | {c['n_invalid_setup']} | {c['n_valid_setup']} | {c['n_filled']} | {fr_s} | N/A | N/A | N/A | N/A | N/A | N/A | N/A | N/A | `UNDERPOWERED` |")
            continue
        net_s = f"{c['mean_net_r']:+.3f} {_fmt_ci(c.get('abs_ci95'))}" if c.get("mean_net_r") is not None else "N/A"
        lift_s = f"{c['lift_vs_control']:+.3f} {_fmt_ci(c.get('lift_ci95'))}" if c.get("lift_vs_control") is not None else "N/A"
        q_l = f"{c['q_lift']:.3f}" if c.get("q_lift") is not None else "N/A"
        w(
            f"| `{cid}` | {c['stop_rule']} | {c['n_signals']} | {c['n_invalid_setup']} | {c['n_valid_setup']} | {c['n_filled']} | {fr_s} | "
            f"{c['n_sessions']} | {net_s} | {c['win_rate'] * 100:.1f}% | {c['mean_net_adr']:+.2f} | {lift_s} | {q_l} | "
            f"{_fmt_halves(c.get('mean_by_half'))} | {_fmt_halves(c.get('lift_by_half'))} | **{c['verdict']}** |"
        )
    w("")

    w("## 2. Stop-width distribution after the fix (ADR units, valid signals)")
    w("")
    w("| Family | Arm | Entry | Signals (valid) | p05 | Median | p95 | Min | Max | Share < 1.25 ADR | Share > 1.5 ADR |")
    w("|---|---|---|---|---|---|---|---|---|---|---|")
    for key, sw in sm["stop_width_adr_by_family_arm_entry"].items():
        fam, arm, entry = key.split("|")
        if not sw:
            w(f"| {fam} | {arm} | {entry} | 0 | N/A | N/A | N/A | N/A | N/A | N/A | N/A |")
            continue
        w(
            f"| {fam} | {arm} | {entry} | {sw['n']} | {sw['p05']:.2f} | {sw['median']:.2f} | {sw['p95']:.2f} | "
            f"{sw['min']:.2f} | {sw['max']:.2f} | {sw['share_below_1p25'] * 100:.1f}% | {sw['share_above_1p5'] * 100:.1f}% |"
        )
    w("")
    w("F04 has no upper bound in its text, so its share above 1.5 ADR is a result of its formula, not a cap.")
    w("")

    w("## 3. Invalid setups and true fill rates (E3 and E2)")
    w("")
    w("| Cell | Signals | Invalid (stop >= entry) | Valid | Filled | Fill rate on valid setups |")
    w("|---|---|---|---|---|---|")
    for cid, c in cells.items():
        if c.get("entry") not in ("E3",) and not cid.startswith("F04"):
            continue
        if c.get("n_signals") is None:
            continue
        fr = c.get("fill_rate_valid")
        fr_s = f"{fr * 100:.1f}%" if fr is not None else "N/A"
        w(f"| `{cid}` | {c['n_signals']} | {c['n_invalid_setup']} | {c['n_valid_setup']} | {c['n_filled']} | {fr_s} |")
    w("")

    w("## 4. v1 vs v2 verdicts")
    w("")
    w("Same cell ID is not the same test in every case: stops changed in all four families, and F17 leader and laggard definitions changed. Compare the labels as a record of what changed, not as a like-for-like replication.")
    w("")
    w("| Cell | v1 verdict (as published) | v2 verdict | v1 net R | v2 net R | v1 lift [CI] | v2 lift [CI] | Status |")
    w("|---|---|---|---|---|---|---|---|")
    if v1 is not None:
        v1c = v1.get("cells", {})
        for cid, c in cells.items():
            o = v1c.get(cid)
            if o is None:
                w(f"| `{cid}` | not declared in v1 | `{c.get('verdict')}` | N/A | {c.get('mean_net_r', 'N/A')} | N/A | {_fmt_ci(c.get('lift_ci95'))} | new cell |")
                continue
            o_net = f"{o['mean_net_r']:+.3f}" if o.get("mean_net_r") is not None else "N/A"
            n_net = f"{c['mean_net_r']:+.3f}" if c.get("mean_net_r") is not None else "N/A"
            o_lift = f"{o['lift_vs_control']:+.3f} {_fmt_ci(o.get('lift_ci95'))}" if o.get("lift_vs_control") is not None else "N/A"
            n_lift = f"{c['lift_vs_control']:+.3f} {_fmt_ci(c.get('lift_ci95'))}" if c.get("lift_vs_control") is not None else "N/A"
            changed = "label changed" if o.get("verdict") != c.get("verdict") else "label unchanged"
            w(f"| `{cid}` | `{o.get('verdict')}` | `{c.get('verdict')}` | {o_net} | {n_net} | {o_lift} | {n_lift} | {changed} |")
        w("")
        w("v1 counts (as published, with the unregistered slack): " + ", ".join(f"{k} {v}" for k, v in v1["summary"]["verdict_counts"].items()) + ".")
    else:
        w("v1 results file not supplied.")
    w("")

    w("## 5. Sub-splits (no verdict labels)")
    w("")
    w("### F18 in-family smooth momentum ranker (Q1 = top 25% of the family's filled trades)")
    w("")
    w("| Family target | N total | Unranked mean net R | Q1 mean (n) | Q1 lift vs unranked [95% CI] | Q4 mean (n) | Q1 - Q4 |")
    w("|---|---|---|---|---|---|---|")
    for fk, rr in res.get("f18_in_family_ranker_subsplit", {}).items():
        if rr.get("status") != "COMPUTED":
            w(f"| `{fk}` | {rr.get('n', 0)} | N/A | N/A | N/A | N/A | N/A |")
            continue
        q1, q4 = rr["q1"], rr["q4"]
        q1m = "N/A" if q1["mean"] is None else f"{q1['mean']:+.3f}"
        q4m = "N/A" if q4["mean"] is None else f"{q4['mean']:+.3f}"
        lift_s = "N/A" if q1["lift_vs_unranked"] is None else f"{q1['lift_vs_unranked']:+.3f}"
        spread_s = "N/A" if rr["spread_q1_q4"] is None else f"{rr['spread_q1_q4']:+.3f}"
        w(f"| `{fk}` | {rr['n_total']} | {rr['mean_unranked']:+.3f} | {q1m} (n={q1['n']}) | "
          f"{lift_s} {_fmt_ci(q1.get('lift_ci95'))} | {q4m} (n={q4['n']}) | {spread_s} |")
    w("")
    w("### Paired leader minus laggard (same theme-session, same entry, exit and stop rule)")
    w("")
    w("| Exit | Pairs (dates) | Mean diff net R [95% CI] | p | Mean diff net ADR [95% CI] |")
    w("|---|---|---|---|---|")
    for label, pr in res.get("paired_leader_minus_laggard_subsplit", {}).items():
        if pr.get("status") != "COMPUTED":
            w(f"| {label} | {pr.get('n_pairs', 0)} (UNDERPOWERED) | N/A | N/A | N/A |")
            continue
        ci_r = pr.get("diff_netR_ci95")
        ci_a = pr.get("diff_netADR_ci95")
        cr = "N/A" if not ci_r else f"[{ci_r[0]:+.3f}, {ci_r[1]:+.3f}]"
        ca = "N/A" if not ci_a else f"[{ci_a[0]:+.3f}, {ci_a[1]:+.3f}]"
        w(f"| {label} | {pr['n_pairs']} ({pr['n_dates']}) | {pr['mean_diff_netR']:+.3f} {cr} | {pr['p_netR'] if pr['p_netR'] is not None else 'N/A'} | {pr['mean_diff_netADR']:+.3f} {ca} |")
    w("")

    w("## 6. Method (v2)")
    w("")
    w("- Protocol hash and script hash are checked before the run; each run start and end is appended to `runs.log`.")
    w("- Stops: F04 `min(S0, entry - 1.25 ADR)`; F11, F12, F17 `entry - clamp(entry - S0, 1.25, 1.5 ADR)`. Same function for the LAGGARD and LEADER arms.")
    w("- Invalid setups (stop >= entry) are counted apart and excluded from fill-rate denominators.")
    w("- Controls: same session and liquidity tier, excluding every signal of any family on that session; the event's ADR stop distance is reused.")
    w("- Two-way cluster bootstrap over signal dates and stocks, 2000 resamples, seed 20261102. BH-FDR q <= 0.10 over the 39 verdict cells.")
    w("- Verdict rule as in `prereg_v2.json`, first match wins: UNDERPOWERED (n < 30), PROFITABLE AFTER COSTS, LIFT ONLY, PROMISING, NO EDGE SEEN.")
    w("- The full list of v1 to v2 changes is `prereg_v2.json` field `changelog`.")
    w("")

    w("## 7. Not done (audit items still open)")
    w("")
    w("- Payoff-model ranker (audit 1.13). The F18 ranker remains the smooth-momentum sub-split.")
    w("- Swing-low trail (audit 1.11). Only the EMA21 trail X6 was added.")
    w("- Section M 1.8 ADR upper bound. The prereg text caps F11, F12, F17 at 1.5 ADR and gives F04 no upper bound.")
    w("- Lower-circuit fill exclusion stated in the v1 fills text. The data has no band field, so it is not implemented.")
    w("")

    w("## Risks")
    w("")
    w("- v2 is post-hoc. v1 outcomes were read before v2 was registered, so every v2 verdict carries that selection.")
    w("- Changing the stop rule changes the trade set. v1 and v2 cells with the same ID are different tests.")
    w("- The 1.5 ADR cap on F11, F12, F17 and the unbounded F04 stop are taken from the prereg text. If the owner intends 1.8 ADR as the upper bound, these cells need a v3.")
    w("- Multiple comparisons: 39 verdict cells with BH-FDR, plus sub-splits that carry no verdict.")
    w("- Sample sizes: F12 has 64 filled trades and F17 N10 has about 1,000. Most cells are not large.")
    w("")

    out_path.parent.mkdir(parents=True, exist_ok=True)
    out_path.write_text("\n".join(L) + "\n", encoding="utf-8")


# ====================================================================== CLI
def main():
    parser = argparse.ArgumentParser(description="Catalogue Batch 1 Study v2 Runner (RB_BATCH1_STUDY)")
    parser.add_argument("--write-prereg", action="store_true", help="Write the v2 pre-registration and exit")
    parser.add_argument("--verify-prereg-only", action="store_true", help="Verify the prereg protocol hash and script hash, then exit")
    parser.add_argument("--run", action="store_true", help="Run the full study (requires valid prereg_v2.json)")
    parser.add_argument("--upto", default=UPTO, help="Last session date")
    parser.add_argument("--window", type=int, default=WINDOW, help="Number of signal sessions")
    args = parser.parse_args()

    if args.write_prereg:
        rec = write_prereg(PREREG_PATH, CHANGELOG_V2)
        print(f"Pre-registration written to {PREREG_PATH}")
        print(f"Protocol SHA256: {rec['protocol_sha256']}")
        print(f"Script SHA256 at write: {rec['script_sha256_at_write']}")
        return

    if args.verify_prereg_only:
        rec = require_prereg(PREREG_PATH)
        require_script_hash(rec)
        print(f"Pre-registration verified: {PREREG_PATH}")
        print(f"Protocol SHA256: {rec['protocol_sha256']}")
        return

    if args.run:
        run_study(upto=args.upto, window=args.window)
        return

    parser.print_help()


if __name__ == "__main__":
    main()
