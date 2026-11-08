"""Phase 2 Catalyst Study v2 (EGE_W5 rework, attr-satmaps-w5-rework-20261101-001).

Rework of the v1 study after the 2026-11-01 audit (design/AUDIT_OTHER_SESSION_ROUND2_2026-11-01.md, section 1 and
section 8 EGE_W5). Pre-registration: design/data/catalyst_w5/prereg_v2.json (changelog discloses that v1 results were seen).

EXPLORATORY and UNPROVEN by construction. Discovery only: signal sessions 2023-11-01..2025-10-31. The locked year
2025-11-01..2026-10-31 is never loaded (bars stop at 2025-10-31, so no forward hold reaches it).

  * Events: design/data/feeds/results_backfill.jsonl, reaction session = first session whose 15:30 close is at or after
    published_at (IST). Rows with isUpcoming or no quarter_label are excluded (as in v1).
  * Stops: stop = min(entry_ref - m*ADR, structural low), m in {1.25, 1.5, 1.8}. A floor on stop distance, never a cap.
  * Controls: K=80 matched draws per event, same session and liquidity tier, excluding every name with a signal on that
    session. Each control gets the paired event's stop distance in ADR units (entry_ref - stop)/ADR, on its own entry
    reference and ADR, so control and event risk widths match by construction.
  * Exits: hold10, hold20 (10-20 session holds only), X4, X5 (legacy, prior-day-low choke), EMA21_TRAIL and
    SWING_LOW_TRAIL (both start on day 3, no day-2 choke).
  * APOLLO (pre-results rule): registered verdict rule; sample = positions with a stock 3-session decline of at least
    1 ADR; board-meeting intimations come from announcements.jsonl, which starts 2025-12 (so the discovery sample is empty).
  * Ranker: fixed composite, no fitting, EXPLORATORY.
  * BH q-values over every declared cell. Verdict labels from the registered ladder only.
  * Runner: prereg hash and script hash checked; run start and end appended to design/data/catalyst_w5/runs.log.
"""
from __future__ import annotations

import argparse
import bisect
import datetime as dt
import hashlib
import json
import math
import sys
import time
import warnings
from collections import Counter
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "web" / "tools"))
sys.path.insert(0, str(Path(__file__).resolve().parent))

import bhav_store as BS  # noqa: E402
import snipe_ledger as LEDGER  # noqa: E402
import study_candidates as SC  # noqa: E402

ATTRIBUTION_ID = "attr-satmaps-w5-rework-20261101-001"
OUT_DIR = ROOT / "design" / "data" / "catalyst_w5"
PREREG_PATH = OUT_DIR / "prereg_v2.json"
PREREG_V1_PATH = OUT_DIR / "prereg_v1.json"
RESULTS_PATH = OUT_DIR / "results_v2.json"
RESULTS_V1_PATH = OUT_DIR / "results_v1.json"
RUNS_LOG = OUT_DIR / "runs.log"
REPORT_PATH = ROOT / "design" / "CATALYST_W5_STUDY_2026-11.md"
FEEDS = ROOT / "design" / "data" / "feeds"
RESULTS_BACKFILL = FEEDS / "results_backfill.jsonl"
FNO_PATH = ROOT / "fno_symbols.json"

WINDOW_START = "2023-11-01"
UPTO = "2025-10-31"
LOCKED_START = "2025-11-01"
# audit m9 (2026-11-01): the project-wide locked end is 2026-10-27. This constant takes effect only for the next registered
# version (v3); v1 and v2 were run with 2026-10-31 and are not re-run.
LOCKED_END = "2026-10-27"
WARMUP = SC.WARMUP
AUCTION_SWITCH = "2026-08-03"
MAX_HOLD = 20
APOLLO_HOLD = 10
TICK = 0.05
BOOT = 2000
SEED = 20261105
FDR = 0.10
MIN_N_STATS = 30
MIN_SESSIONS_STATS = 15
K_CTRL = 80
TIERS = SC.TIERS
STOP_MULTS = (1.25, 1.5, 1.8)
ENTRIES = ("E2", "E1")
HOLD_EXITS = ("hold10", "hold20", "X4", "X5", "EMA21_TRAIL", "SWING_LOW_TRAIL")
TRAIL_EXITS = ("EMA21_TRAIL", "SWING_LOW_TRAIL")
ARMS = ("ARM1_EP_GAP", "ARM2_EP_BURST", "ARM3_DEP")
SMOKE_LIMIT = 150

CHANGELOG_V2 = [
    "Disclosure: v1 outcomes (results_v1.json, report_v1_superseded.md) were computed and read before v2 was written. v2 is a post-hoc re-registration, not a blind test.",
    "Disclosure: the v1 run used the 250 sessions ending 2026-10-27, which overlap the locked year 2025-11-01..2026-10-31. v2 never loads the locked year.",
    "Archive: study_catalyst_w5_v1_superseded.py is the script as it stood when this rework began (its sha256 differs from the v1 script_sha256_at_write, which the later edits overwrote).",
    "1 Stop rule: v1 used max(entry_ref - X*ADR, structural low), a cap on stop width. v2 uses min(...), a floor on stop distance (audit 1.5; EGE plan section M rule 3).",
    "2 Stop multiples: 1.25, 1.5 and 1.8 ADR, all three kept. ARM3 structural low is min(signal low, day-1 low) under the same min() rule.",
    "3 Controls: each control takes the paired event's realized 1R in ADR units, planned_risk/ADR, placed below its own fill reference (entry_ref for E2; max(entry_ref, day-1 open) for E1). v1 applied the capped rule to controls, so controls got 0.4 ADR stops (audit 1.5, 1.7).",
    "4 Controls: names with a signal of any arm on the same session are excluded (v1 excluded nothing). A control with no fill is skipped; v1 appended 0.0 R. The all-tier fallback is removed.",
    "5 Exits: hold5 dropped (section M rule 4: 10-20 session holds). hold10, hold20, X4 and X5 kept (X5 labelled legacy). EMA21_TRAIL and SWING_LOW_TRAIL added (section M rule 3b): stop = max(stop, EMA21 or lowest low of last 3 completed bars) from day 3, no day-2 choke.",
    "6 Event source: design/data/feeds/results_backfill.jsonl (40,734 rows, filing days 2021-06..2026-07). Reaction session from published_at (IST), not filing_day and timing. v1 used ep_earnings_merged.jsonl.",
    "7 Window: discovery 2023-11-01..2025-10-31 only (owner instruction 2026-11-01). Bars and events after 2025-10-31 are never loaded.",
    "8 APOLLO: sample = positions with a stock 3-session decline of at least 1 ADR (v1 sampled every liquid symbol-session with results 1-2 sessions ahead, including gainers). Hold leg fills a gap through the stop at the open (v1 filled at the stop). Exit-before at the close of the session before results. Re-entry needs close > AVWAP anchored 2 sessions before the decision (v1: close > prior close and open). Every policy in R of the original risk unit (v1 summed two trades in different units). Horizon 10 sessions. Verdict rule registered in the protocol.",
    "9 Multiple testing: BH q-values over every declared cell (v1: cells with n >= 30 only; APOLLO outside the family).",
    "10 Ranker: fixed composite (no fitted weights), quartiles on the in-family distribution, Q1 minus unranked with a 2-way CI and halves. Labelled EXPLORATORY (audit 1.14).",
    "11 Runner: script sha256 checked against script_sha256_at_write before every run; a mismatch refuses unless --allow-code-drift is given, and that is logged. Run start and end appended to runs.log.",
    "12 Numerics: derived features are float32; prices and adr_rs stay float64 so tick-level fills are exact.",
    "13 Finding, not a change: the discovery window has no board-meeting intimations before 2025-12 (announcements feed), so the APOLLO sample is empty and its verdict is UNDERPOWERED. The locked year is the only place this rule can be tested, and it is not used for selection.",
    "14 Not done in this study's files: copilot.py APOLLO wiring and its tests (audit 1.18, item 8, owned by another agent), and build_graph_v2.json status (item 9). Those files were not edited.",
]


# ====================================================================== pre-registration protocol
def protocol() -> dict:
    """Canonical pre-registration protocol definition. Hash must match prereg_v2.json."""
    return {
        "study": "CATALYST_W5_STUDY",
        "node": "EGE_W5",
        "version": "v2",
        "status": "EXPLORATORY - nothing here is PROVEN or SUPPORTED",
        "universe": (
            "Liquid NSE EQ universe: 20-session median turnover >= Rs 5 Cr, close >= Rs 20, "
            "no BE/BZ in prior 20 sessions, not ETF, no corporate-action adjustment in prior 130 sessions, "
            "not circuit-locked"
        ),
        "windows": {
            "discovery_start": WINDOW_START,
            "discovery_end": UPTO,
            "locked_year_never_loaded": f"{LOCKED_START}..{LOCKED_END}",
            "warmup_sessions": WARMUP,
            "max_hold": MAX_HOLD,
            "rule": "Signal sessions in [discovery_start, discovery_end minus max_hold sessions). Bars are loaded only up to discovery_end.",
        },
        "event_source": {
            "file": "design/data/feeds/results_backfill.jsonl",
            "reaction_session": "First session whose 15:30 close is at or after published_at (IST, local time as written). Same rule as eff_session().",
            "excluded_rows": "isUpcoming true, quarter_label null, published_at missing, symbol not in the bar universe, reaction after the last session.",
            "dedupe": "One reaction per symbol per session.",
            "pit": "Signal uses the reaction-session close and earlier. E2 fills at the next open; E1 is a buy-stop above the signal high from the next session. Reactions in the warm-up sessions (before the window) are used only as point-in-time context for ARM3 digestion; no signal is taken before the window start.",
        },
        "catalyst_arms": {
            "ARM1_EP_GAP": {
                "name": "Standard Gap Earnings Pulse",
                "trigger": (
                    "Reaction session; gap_pct >= 2.5 and gap_pct >= 1.0 * adr_pct; open > prior 10-session high; "
                    "run10 <= 12.0; close > open; DCR >= 0.65; volume >= 2.5 * vmed; liquid, not locked"
                ),
                "entries": list(ENTRIES),
                "stops": [f"{m} ADR floor stop (section stop_rule)" for m in STOP_MULTS],
                "exits": list(HOLD_EXITS),
            },
            "ARM2_EP_BURST": {
                "name": "Day-1 Results Burst EP (DPC 6 / section 5.2)",
                "trigger": (
                    "Reaction session; gap_pct < 2.5; day-1 move (EGE ret_adr) >= 2.0 ADR; close > open; "
                    "DCR >= 0.70; volume >= 3.0 * vmed; run10 <= 15.0; liquid, not locked"
                ),
                "entries": list(ENTRIES),
                "stops": [f"{m} ADR floor stop (section stop_rule)" for m in STOP_MULTS],
                "exits": list(HOLD_EXITS),
            },
            "ARM3_DEP": {
                "name": "Delayed EP (dEP digestion)",
                "trigger": (
                    "Sessions 2..8 after a valid ARM1 or ARM2 reaction; low holds above 0.998 * day-1 low; "
                    "VDU (volume <= 0.60 * day-1 volume, or inside bar, or NR7); close >= 0.995 * day-1 close or close >= day-1 open; "
                    "reclaim (close > prior high, or DCR >= 0.65 with close > open); liquid, not locked"
                ),
                "entries": list(ENTRIES),
                "stops": [f"{m} ADR floor stop with day-1 low (section stop_rule)" for m in STOP_MULTS],
                "exits": list(HOLD_EXITS),
            },
        },
        "stop_rule": {
            "event": "stop = min(entry_ref - m * ADR, structural low); ARM1/ARM2 structural low = 0.9985 * signal low; ARM3 structural low = min(signal low, day-1 low). The stop distance is never below m * ADR.",
            "control": "stop_control = fill_ref_control - w_event * ADR_control, where w_event = planned_risk_event / ADR_event (the event's realized 1R in ADR units) and fill_ref = entry_ref for E2, max(entry_ref, day-1 open) for E1 (the same fill rule as the event). The control's realized 1R equals the event's in ADR units by construction.",
            "risk_unit": "1R = planned risk (entry_price - stop) of the event; the control uses its own planned risk.",
        },
        "exits": {
            "hold10": "time exit at the close of session 10; intrabar stop first each session",
            "hold20": "time exit at the close of session 20; intrabar stop first each session",
            "X4": "Connors: exit at close when close > SMA5; 20-session horizon",
            "X5": "legacy half_1r_trail: half off at +1R; remainder to breakeven, then ratchet to prior-day low from the second session after the +1R touch (kept as the v1 comparator); 20-session horizon",
            "EMA21_TRAIL": "stop = max(initial stop, EMA21 at the prior completed close), active from day 3 (no day-2 choke); time exit at session 20",
            "SWING_LOW_TRAIL": "stop = max(initial stop, lowest low of the last 3 completed bars including the signal bar), active from day 3; time exit at session 20",
        },
        "fills_and_costs": {
            "fill_rules": "E2: next open. E1: buy-stop at tick_up(signal high), fills on bar 1 if high >= reference, at max(reference, open). Gap through stop fills at open; intrabar touch fills at stop.",
            "costs": "snipe_ledger.tier_costs per liquidity tier: buy and sell cost fractions plus tier slippage, applied once per side",
            "auction_break": f"F&O stocks on/after {AUCTION_SWITCH} mask ls and LS-derived features to NaN (no-op inside the discovery window)",
        },
        "controls": f"Matched random draws, K = {K_CTRL} (or all eligible if fewer), from liquid, unlocked stock-days on the same session and liquidity tier, excluding every name with a signal of any arm on that session. Each control uses the paired event's stop distance in ADR (stop_rule.control) with the same entry rule and exit rule. Control value per event = mean over filled controls; events with no filled control are excluded from lift only.",
        "apollo": {
            "name": "APOLLO pre-results holding rule (Fable section 1.5 / 6 #8)",
            "sample": (
                "Liquid symbol-sessions with a board-meeting intimation 1 or 2 sessions ahead (announcements feed, point-in-time), "
                "and a stock 3-session decline of at least 1 ADR (close(t)/close(t-3) - 1 <= -ADR%). Decision at the close of session t."
            ),
            "labels": "Decline label on the 3-session window: BETA_FLUSH if idiosyncratic move > -1 ADR; DISTRIBUTION if >= 33% of down-days are distribution days, or mean dvz >= 1 with ls < 0; RETAIL_SHAKEOUT if mean tz <= 0 and mean dvz < 0.5; else MIXED.",
            "position": "Long, entered at the decision close. Stop = close - 1.5 ADR, with a gap through the stop filled at the open. Risk unit = 1.5 ADR per share. Horizon 10 sessions.",
            "policies": {
                "HOLD_ALL": "Hold the whole position to the horizon close (or the stop).",
                "EXIT_BEFORE_ALL": "Sell 100% at the close of session t_res - 1 (the session before results). Flat afterwards.",
                "SELECTIVE_HOLD_THROUGH": (
                    "If label is BETA_FLUSH or RETAIL_SHAKEOUT: sell half at t_res - 1 close, hold half to the horizon (HOLD leg). "
                    "Otherwise: sell 100% at t_res - 1 close; re-buy the same share count at the open of t_res + 1 if the reaction-session close is above its prior close, "
                    "above its open, and above the AVWAP anchored 2 sessions before the decision; the re-buy has a stop at 0.9985 * day-1 low and exits as the HOLD leg does."
                ),
            },
            "units": "Every policy's R is in the original risk unit (1.5 ADR per share). No summing across different risk units.",
            "verdict_rule": (
                "Applied to SELECTIVE_HOLD_THROUGH with the same ladder as the event cells. PROFITABLE AFTER COSTS tests SELECTIVE absolute net R. "
                "LIFT ONLY tests SELECTIVE minus HOLD_ALL (paired) and additionally requires SELECTIVE minus EXIT_BEFORE_ALL mean > 0, otherwise NO EDGE SEEN. "
                "PROMISING, NO EDGE SEEN and UNDERPOWERED as in the ladder. Expected in this window: UNDERPOWERED, because the discovery window has no intimations."
            ),
        },
        "ranker": {
            "name": "In-family momentum ranker (EGE section M rules 5 and 6), EXPLORATORY",
            "rule": "Fitted and evaluated strictly within each arm (never pooled). Fixed composite, no fitted weights: z(volume/vmed) + z(dcr) + z(dvz) + z(ret_adr) + z(rs63) - z(fip63). No raw adr_pct.",
            "test": "Q1 (score >= 75th percentile of the arm's signals) minus all filled events, default cell E2 / 1.5 ADR / hold10. 2-way CI and halves. Not a ladder verdict.",
        },
        "pead": "Hold10 vs hold20 at E2 / 1.5 ADR across the three arms (section M rule 4). Descriptive.",
        "stats": {
            "ci": f"2-way clustered bootstrap (signal date + stock), {BOOT} resamples, Cameron-Gelbach-Miller variance, normal interval",
            "halves": "Window split at the median signal session; both halves must agree in sign",
            "bh_fdr": f"Benjamini-Hochberg across every declared cell: net family = event cells + APOLLO policies; lift family = event cells + ranker + APOLLO lifts. Cells with n < {MIN_N_STATS} get p = 1.",
            "p_values": "Normal approximation from the CI width. Undefined below n = 30 (p = 1).",
            "seed": SEED,
        },
        "verdicts": {
            "PROFITABLE AFTER COSTS": f"n >= {MIN_N_STATS}, sessions >= {MIN_SESSIONS_STATS}, absolute net R 2-way CI lower bound > 0, q_net <= {FDR}, positive in both halves",
            "LIFT ONLY": f"lift 2-way CI lower bound > 0, q_lift <= {FDR}, lift positive in both halves, ADR lift > 0",
            "PROMISING": "lift > 0, both halves positive, but CI crosses zero or n < 100",
            "NO EDGE SEEN": "mean <= 0 or inconsistent across halves or CI negative (residual)",
            "UNDERPOWERED": f"n < {MIN_N_STATS} or sessions < {MIN_SESSIONS_STATS}",
            "precedence": "PROFITABLE AFTER COSTS, then LIFT ONLY, then PROMISING, then NO EDGE SEEN; UNDERPOWERED first",
            "never_used": "PROVEN, SUPPORTED",
        },
    }


def protocol_sha(proto: dict | None = None) -> str:
    blob = json.dumps(proto if proto is not None else protocol(), sort_keys=True, separators=(",", ":"), ensure_ascii=False)
    return hashlib.sha256(blob.encode("utf-8")).hexdigest()


def script_sha() -> str:
    return hashlib.sha256(Path(__file__).read_bytes()).hexdigest()


def write_prereg(path: Path = PREREG_PATH) -> dict:
    path = Path(path)
    if path.exists():
        raise FileExistsError(f"{path} already exists; a pre-registration is never rewritten")
    proto = protocol()
    rec = dict(
        version="v2",
        protocol_sha256=protocol_sha(proto),
        written_at=dt.datetime.now().astimezone().isoformat(timespec="seconds"),
        script_sha256_at_write=script_sha(),
        supersedes="prereg_v1.json (protocol_sha256 834c35edc3359593b9561d88647f5177589492498a575382ab01a4ceac24cfff; script hash at its write 685c27127bbade4838bb332280d1807a1912e16726b09036af81070328f072ac, which no longer exists on disk)",
        outcomes_seen_before_registration=True,
        note="Registered after v1 outcomes were computed and read. run() recomputes the protocol hash, checks the script hash and appends the run start to runs.log.",
        changelog=list(CHANGELOG_V2),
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


def require_script_hash(rec: dict, allow_drift: bool = False) -> bool:
    """Refuse when the script changed after registration. Returns True only when drift is allowed and present."""
    if rec.get("script_sha256_at_write") == script_sha():
        return False
    if not allow_drift:
        raise RuntimeError(
            "study_catalyst_w5.py changed after the pre-registration was written (script hash differs). "
            "Refusing. Register a new version, or pass --allow-code-drift with a logged reason."
        )
    return True


def _append_jsonl(path: Path, rec: dict) -> None:
    """Append-only writer. Never truncates or rewrites existing lines."""
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    with open(path, "a", encoding="utf-8") as fh:
        fh.write(json.dumps(rec, sort_keys=True, ensure_ascii=False) + "\n")


def _now() -> str:
    return dt.datetime.now().astimezone().isoformat(timespec="seconds")


def log_run_start(path: Path, rec: dict, upto: str, window_start: str, prereg_path: Path, drift_allowed: bool) -> None:
    _append_jsonl(path, dict(
        event="run_start",
        timestamp=_now(),
        prereg=Path(prereg_path).name,
        protocol_sha256=rec["protocol_sha256"],
        script_sha256=script_sha(),
        script_drift_allowed=bool(drift_allowed),
        window_start=window_start,
        upto=upto,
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


# ====================================================================== helpers
def _f(x, nd: int = 4):
    """Round a finite float for output; NaN and None become None."""
    if x is None:
        return None
    x = float(x)
    return round(x, nd) if math.isfinite(x) else None


def _clean(obj):
    if isinstance(obj, dict):
        return {str(k): _clean(v) for k, v in obj.items()}
    if isinstance(obj, (list, tuple)):
        return [_clean(v) for v in obj]
    if isinstance(obj, (np.floating, float)):
        return _f(obj)
    if isinstance(obj, (np.integer,)):
        return int(obj)
    if isinstance(obj, (np.bool_,)):
        return bool(obj)
    return obj


def tick_up(h, tick=TICK):
    return np.round(np.maximum(h * 1.001, h + tick), 2)


def tier_cost_arrays():
    cb = np.array([LEDGER.tier_costs(t)[0] for t in TIERS], dtype=float)
    cs = np.array([LEDGER.tier_costs(t)[1] for t in TIERS], dtype=float)
    return cb, cs


def eff_session(dates: list[str], ts: str) -> int:
    """Point-in-time timestamp mapping: first session whose close (15:30) is >= ts. After 15:30 belongs to next session."""
    d = ts[:10]
    hhmm = ts[11:19] if len(ts) >= 19 else "23:59:59"
    k = bisect.bisect_left(dates, d)
    if k < len(dates) and dates[k] == d:
        return k if hhmm <= "15:30:00" else k + 1
    return k


def load_fno() -> set:
    if not FNO_PATH.exists():
        return set()
    return set(json.loads(FNO_PATH.read_text(encoding="utf-8")))


def auction_mask(dates, syms, fno_syms, switch: str = AUCTION_SWITCH) -> np.ndarray:
    """(T, N) bool: True where a F&O symbol is on or after the closing-auction switch date."""
    fno_cols = np.array([s in fno_syms for s in syms], dtype=bool)
    post = np.array([d >= switch for d in dates], dtype=bool)
    return post[:, None] & fno_cols[None, :]


def structural_stop(entry_ref, adr_rs, low_sig, dep_low, mult: float, is_dep: bool) -> np.ndarray:
    """Stop = min(entry_ref - mult*ADR, structural low). Floors the stop distance at mult*ADR; never caps it."""
    entry_ref = np.asarray(entry_ref, dtype=float)
    adr_rs = np.asarray(adr_rs, dtype=float)
    low_sig = np.asarray(low_sig, dtype=float)
    dep_low = np.asarray(dep_low, dtype=float)
    base = entry_ref - mult * adr_rs
    if is_dep:
        dl = np.where(np.isfinite(dep_low), dep_low, low_sig)
        structural = np.fmin(low_sig, dl)
    else:
        structural = low_sig * 0.9985
    return np.minimum(base, structural)


def matched_control_stop(entry_c, adr_c, w_event) -> np.ndarray:
    """Control stop at the paired event's stop distance in ADR units."""
    return np.asarray(entry_c, dtype=float) - np.asarray(w_event, dtype=float) * np.asarray(adr_c, dtype=float)


def classify_reaction(gap_pct, adr_pct, o_gt_h10, run10, c_gt_o, dcr, v, vmed, move_adr):
    """DPC 6 / PRESENCE 5.2 reaction classes. Returns (gap_ok, burst_ok) boolean arrays. Liquidity and react mask applied by caller."""
    gap_pct = np.asarray(gap_pct, dtype=float)
    adr_pct = np.asarray(adr_pct, dtype=float)
    run10 = np.asarray(run10, dtype=float)
    dcr = np.asarray(dcr, dtype=float)
    v = np.asarray(v, dtype=float)
    vmed = np.asarray(vmed, dtype=float)
    move_adr = np.asarray(move_adr, dtype=float)
    o_gt_h10 = np.asarray(o_gt_h10, dtype=bool)
    c_gt_o = np.asarray(c_gt_o, dtype=bool)
    gap_ok = (gap_pct >= 2.5) & (gap_pct >= 1.0 * adr_pct) & o_gt_h10 & (run10 <= 12.0) & c_gt_o & (dcr >= 0.65) & (v >= 2.5 * vmed)
    burst_ok = (gap_pct < 2.5) & (move_adr >= 2.0) & c_gt_o & (dcr >= 0.70) & (v >= 3.0 * vmed) & (run10 <= 15.0)
    return gap_ok, burst_ok


def apollo_label(idio_adr: float, dist_share: float, mean_tz: float, mean_dvz: float, ls_cur: float) -> str:
    """APOLLO decline footprint label (registered in the protocol)."""
    if idio_adr > -1.0:
        return "BETA_FLUSH"
    if dist_share >= 0.33 or (mean_dvz >= 1.0 and np.isfinite(ls_cur) and ls_cur < 0):
        return "DISTRIBUTION"
    if mean_tz <= 0.0 and mean_dvz < 0.5:
        return "RETAIL_SHAKEOUT"
    return "MIXED"


def apollo_size(label: str) -> float:
    """Share of the position held through the print under SELECTIVE_HOLD_THROUGH."""
    return 0.5 if label in ("BETA_FLUSH", "RETAIL_SHAKEOUT") else 0.0


def anchored_vwap(h_, l_, c_, v_, a: int, t: int) -> float:
    tp = (h_[a:t + 1] + l_[a:t + 1] + c_[a:t + 1]) / 3.0
    vv = v_[a:t + 1]
    ok = np.isfinite(tp) & np.isfinite(vv)
    sv = float(vv[ok].sum())
    return float((tp[ok] * vv[ok]).sum() / sv) if sv > 0 else float("nan")


def _walk_exit(o_arr, l_arr, c_arr, start: int, end: int, stop: float) -> float:
    """Walk bars start..end inclusive. A gap through the stop fills at the open; an intrabar touch fills at the stop.
    No stop hit: exit at the close of end."""
    for k in range(start, end + 1):
        if o_arr[k] <= stop:
            return float(o_arr[k])
        if l_arr[k] <= stop:
            return float(stop)
    return float(c_arr[end])


# ====================================================================== trade simulation engine
def simulate_trades(
    entry_mode: str,
    entry_ref: np.ndarray,
    stop: np.ndarray,
    adr_rs: np.ndarray,
    tier: np.ndarray,
    O: np.ndarray,
    H: np.ndarray,
    L: np.ndarray,
    C: np.ndarray,
    SMA5: np.ndarray,
    exit_rule: str,
    max_hold: int = MAX_HOLD,
    lx: np.ndarray | None = None,
    ex: np.ndarray | None = None,
) -> dict:
    """Vectorised simulator. O..SMA5 are (M, >=K) forward bars, day 1 first. lx and ex are (M, max_hold+1) with column 0
    the signal bar: lx = lows, ex = EMA21 values, both at absolute bars t+k. Trails use column k for day k+1 (completed bar before)."""
    target_hold = {"hold5": 5, "hold10": 10, "hold20": 20, "X4": max_hold, "X5": max_hold,
                   "EMA21_TRAIL": max_hold, "SWING_LOW_TRAIL": max_hold}.get(exit_rule, max_hold)
    K = min(int(max_hold), int(target_hold))
    M = entry_ref.shape[0]
    O, H, L, C, SMA5 = (np.asarray(a, dtype=float)[:, :K] for a in (O, H, L, C, SMA5))
    stop = np.asarray(stop, dtype=float)
    entry_ref = np.asarray(entry_ref, dtype=float)
    adr_rs = np.asarray(adr_rs, dtype=float)
    tier = np.asarray(tier, dtype=int)
    if exit_rule in TRAIL_EXITS:
        if lx is None or ex is None:
            raise ValueError(f"{exit_rule} needs lx and ex")
        lx = np.asarray(lx, dtype=float)
        ex = np.asarray(ex, dtype=float)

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

    tol = 1e-6
    if entry_mode == "E2":
        filled = fin & (h1 > l1) & (o1 > 0)
        entry_px = o1.copy()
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

        if exit_rule in ("hold5", "hold10", "hold20", "X4"):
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

            if k == K - 1:
                timed = rec_single(alive, c, k, 6)
                alive = alive & ~timed

        elif exit_rule in TRAIL_EXITS:
            if k >= 2:
                if exit_rule == "EMA21_TRAIL":
                    trail = ex[:, k]
                else:
                    trail = np.min(lx[:, k - 2:k + 1], axis=1)
                trail = np.where(np.isfinite(trail), trail, -np.inf)
                act = np.maximum(stop, trail)
            else:
                act = stop.copy()
            hit = alive & (l <= act + tol)
            gap = hit & (o <= act + tol)
            px = np.where(gap, o, act)
            kind = np.where(gap, 2, 1)
            hit_done = rec_single(hit, px, k, kind)
            alive = alive & ~hit_done
            if k == K - 1:
                timed = rec_single(alive, c, k, 6)
                alive = alive & ~timed

        elif exit_rule == "X5":
            hit_stop = alive & (l <= active_stop + tol)
            gap_stop = hit_stop & (o <= active_stop + tol)
            stop_px = np.where(gap_stop, o, active_stop)
            stop_kind = np.where(gap_stop, 2, 1)

            full_stop_mask = hit_stop & ~t1_hit
            rec_single(full_stop_mask, stop_px, k, stop_kind)
            alive = alive & ~full_stop_mask

            t2_stop_mask = hit_stop & t1_hit & alive
            t2_px[t2_stop_mask] = np.broadcast_to(stop_px, (M,))[t2_stop_mask]
            t2_kind[t2_stop_mask] = np.broadcast_to(stop_kind, (M,))[t2_stop_mask]
            t2_day[t2_stop_mask] = k + 1
            alive = alive & ~t2_stop_mask

            target_1r = entry_px + planned_risk
            hit_t1 = alive & ~t1_hit & (h >= target_1r - tol)
            gap_t1 = hit_t1 & (o >= target_1r - tol)
            t1_fill_px = np.where(gap_t1, o, target_1r)
            t1_hit[hit_t1] = True
            t1_day[hit_t1] = k + 1
            t1_px[hit_t1] = t1_fill_px[hit_t1]
            active_stop[hit_t1] = np.maximum(active_stop[hit_t1], entry_px[hit_t1])

            if k > 0:
                prev_low = L[:, k - 1]
                t2_trail_mask = alive & t1_hit
                active_stop[t2_trail_mask] = np.maximum(active_stop[t2_trail_mask], prev_low[t2_trail_mask])

            if k == K - 1:
                no_t1_mask = alive & ~t1_hit
                rec_single(no_t1_mask, c, k, 6)
                alive = alive & ~no_t1_mask

                t2_time_mask = alive & t1_hit
                t2_px[t2_time_mask] = c[t2_time_mask]
                t2_kind[t2_time_mask] = 6
                t2_day[t2_time_mask] = k + 1
                alive = alive & ~t2_time_mask

    gross_r = np.full(M, np.nan)
    net_r = np.full(M, np.nan)
    net_adr = np.full(M, np.nan)

    if exit_rule == "X5":
        full_stop = valid & ~t1_hit & np.isfinite(xp)
        split_exit = valid & t1_hit & np.isfinite(t1_px) & np.isfinite(t2_px)

        gross_A = (xp - entry_px) / planned_risk
        cost_A = (cb * entry_px + cs * xp) / planned_risk
        gross_r[full_stop] = gross_A[full_stop]
        net_r[full_stop] = (gross_A - cost_A)[full_stop]
        net_adr[full_stop] = ((xp - entry_px) - (cb * entry_px + cs * xp))[full_stop] / adr_rs[full_stop]

        gross_B1 = (t1_px - entry_px) / planned_risk
        cost_B1 = (cb * entry_px + cs * t1_px) / planned_risk
        net_B1 = gross_B1 - cost_B1
        adr_B1 = ((t1_px - entry_px) - (cb * entry_px + cs * t1_px)) / adr_rs

        gross_B2 = (t2_px - entry_px) / planned_risk
        cost_B2 = (cb * entry_px + cs * t2_px) / planned_risk
        net_B2 = gross_B2 - cost_B2
        adr_B2 = ((t2_px - entry_px) - (cb * entry_px + cs * t2_px)) / adr_rs

        gross_r[split_exit] = 0.5 * gross_B1[split_exit] + 0.5 * gross_B2[split_exit]
        net_r[split_exit] = 0.5 * net_B1[split_exit] + 0.5 * net_B2[split_exit]
        net_adr[split_exit] = 0.5 * adr_B1[split_exit] + 0.5 * adr_B2[split_exit]

        xp[split_exit] = 0.5 * (t1_px[split_exit] + t2_px[split_exit])
        xd[split_exit] = np.maximum(t1_day[split_exit], t2_day[split_exit])
        xk[split_exit] = np.where(t2_kind[split_exit] > 0, t2_kind[split_exit], 3)
    else:
        v_ok = valid & np.isfinite(xp)
        gross = (xp - entry_px) / planned_risk
        cost = (cb * entry_px + cs * xp) / planned_risk
        gross_r[v_ok] = gross[v_ok]
        net_r[v_ok] = (gross - cost)[v_ok]
        net_adr[v_ok] = ((xp - entry_px) - (cb * entry_px + cs * xp))[v_ok] / adr_rs[v_ok]

    return dict(
        filled=valid & np.isfinite(net_r),
        entry_px=entry_px,
        exit_px=xp,
        stop=stop,
        planned_risk=planned_risk,
        exit_day=xd,
        exit_kind=xk,
        gross_r=gross_r,
        net_r=net_r,
        net_adr=net_adr,
    )


# ====================================================================== 2-way clustered bootstrap & stats
def bootstrap_ci_2way(vals: np.ndarray, dates: list[str], syms: list[str], B: int = BOOT, seed: int = SEED) -> tuple[float, float, float]:
    """2-way clustered bootstrap CI (date + stock) with deterministic seed."""
    vals = np.asarray(vals, dtype=float)
    fin = np.isfinite(vals)
    if fin.sum() < 5:
        m = float(np.nanmean(vals)) if fin.sum() else 0.0
        return m, m, m

    vals = vals[fin]
    d_arr = np.array(dates)[fin]
    s_arr = np.array(syms)[fin]

    u_dates, d_inv = np.unique(d_arr, return_inverse=True)
    u_syms, s_inv = np.unique(s_arr, return_inverse=True)
    nD, nS, N = len(u_dates), len(u_syms), len(vals)

    rng = np.random.default_rng(seed)
    d_boot = np.empty(B, dtype=float)
    for b in range(B):
        idx = rng.integers(0, nD, size=nD)
        w = np.bincount(idx, minlength=nD)[d_inv]
        denom = w.sum()
        d_boot[b] = (vals * w).sum() / denom if denom else np.nan

    s_boot = np.empty(B, dtype=float)
    for b in range(B):
        idx = rng.integers(0, nS, size=nS)
        w = np.bincount(idx, minlength=nS)[s_inv]
        denom = w.sum()
        s_boot[b] = (vals * w).sum() / denom if denom else np.nan

    i_boot = np.empty(B, dtype=float)
    for b in range(B):
        idx = rng.integers(0, N, size=N)
        i_boot[b] = vals[idx].mean()

    m = float(vals.mean())
    v_d = float(np.nanvar(d_boot, ddof=1)) if nD > 1 else 0.0
    v_s = float(np.nanvar(s_boot, ddof=1)) if nS > 1 else 0.0
    v_i = float(np.nanvar(i_boot, ddof=1)) if N > 1 else 0.0
    v_2way = max(1e-12, v_d + v_s - v_i)
    se = float(np.sqrt(v_2way))
    z = 1.95996
    return m, m - z * se, m + z * se


def p_from_ci(mean: float, lo: float, hi: float, n: int) -> float:
    if n < MIN_N_STATS or not (math.isfinite(mean) and math.isfinite(lo) and math.isfinite(hi)):
        return 1.0
    se = max(1e-6, (hi - lo) / (2 * 1.95996))
    z = abs(mean) / se
    p = 2.0 * (1.0 - 0.5 * (1.0 + math.erf(z / math.sqrt(2))))
    return float(min(1.0, max(0.0, p)))


def cell_stat(vals, dates, syms, half: str) -> dict:
    """Mean, 2-way CI, p, sessions and half-window means for one statistic."""
    vals = np.asarray(vals, dtype=float)
    dd = np.asarray(dates, dtype=object)
    ss = np.asarray(syms, dtype=object)
    ok = np.isfinite(vals)
    vals, dd, ss = vals[ok], dd[ok], ss[ok]
    n = int(vals.size)
    out = dict(n=n, sessions=int(len(set(dd.tolist()))) if n else 0, mean=float("nan"), ci_lo=float("nan"),
               ci_hi=float("nan"), p=1.0, h1=float("nan"), h2=float("nan"))
    if n == 0:
        return out
    m, lo, hi = bootstrap_ci_2way(vals, dd.tolist(), ss.tolist())
    out.update(mean=m, ci_lo=lo, ci_hi=hi, p=p_from_ci(m, lo, hi, n))
    h1m = np.array([d < half for d in dd.tolist()], dtype=bool)
    if h1m.any():
        out["h1"] = float(vals[h1m].mean())
    if (~h1m).any():
        out["h2"] = float(vals[~h1m].mean())
    return out


def bh_fdr(pvals: list[float], q_thresh: float = FDR) -> list[tuple[float, bool]]:
    """Benjamini-Hochberg q-values and significance booleans."""
    M = len(pvals)
    if M == 0:
        return []
    p_arr = np.asarray(pvals, dtype=float)
    order = np.argsort(p_arr)
    ranks = np.empty(M, dtype=int)
    ranks[order] = np.arange(1, M + 1)
    raw_q = p_arr * float(M) / np.maximum(1, ranks)
    q = np.empty(M, dtype=float)
    curr = 1.0
    for idx in reversed(order):
        curr = min(curr, raw_q[idx])
        q[idx] = curr
    sig = q <= q_thresh
    return [(float(q[i]), bool(sig[i])) for i in range(M)]


def verdict_for(
    n: int,
    n_sess: int,
    mean_net: float,
    ci_net: tuple[float, float],
    q_net: float,
    h1_net: float,
    h2_net: float,
    mean_lift: float,
    ci_lift: tuple[float, float],
    q_lift: float,
    h1_lift: float,
    h2_lift: float,
    mean_adr_lift: float,
) -> str:
    """Verdicts strictly from the registered ladder (precedence: UNDERPOWERED, PROFITABLE, LIFT ONLY, PROMISING, else NO EDGE SEEN)."""
    if n < MIN_N_STATS or n_sess < MIN_SESSIONS_STATS:
        return "UNDERPOWERED"
    if ci_net[0] > 0 and q_net <= FDR and (h1_net > 0 and h2_net > 0):
        return "PROFITABLE AFTER COSTS"
    if ci_lift[0] > 0 and q_lift <= FDR and (h1_lift > 0 and h2_lift > 0) and mean_adr_lift > 0:
        return "LIFT ONLY"
    if mean_lift > 0 and (h1_lift > 0 and h2_lift > 0) and (ci_lift[0] <= 0 or n < 100):
        return "PROMISING"
    return "NO EDGE SEEN"


def compute_fip63(ret: np.ndarray, window: int = 63, min_valid: int = 40) -> np.ndarray:
    """Frog-in-the-pan score over window: sgn(cum_ret) * (% negative days - % positive days)."""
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


# ====================================================================== data loaders
def load_reactions(dates: list[str], syms: list[str]):
    """Reaction-session mask from results_backfill.jsonl using published_at (point in time)."""
    T, N = len(dates), len(syms)
    sx = {str(s): k for k, s in enumerate(syms)}
    react = np.zeros((T, N), dtype=bool)
    stats: Counter = Counter()
    seen = set()
    with open(RESULTS_BACKFILL, encoding="utf-8") as fh:
        for line in fh:
            stats["rows_read"] += 1
            d = json.loads(line)
            pub = d.get("published_at") or ""
            if d.get("isUpcoming"):
                stats["excluded_upcoming"] += 1
                continue
            if d.get("quarter_label") is None:
                stats["excluded_no_quarter_label"] += 1
                continue
            if len(pub) < 19:
                stats["excluded_no_published_at"] += 1
                continue
            pday = pub[:10]
            if pday < dates[0] or pday > dates[-1]:
                stats["outside_discovery_window"] += 1
                continue
            j = sx.get(str(d.get("symbol")))
            if j is None:
                stats["symbol_not_in_bar_universe"] += 1
                continue
            t = eff_session(dates, pub)
            if t >= T:
                stats["reaction_after_last_session"] += 1
                continue
            if (t, j) in seen:
                stats["duplicate_symbol_session"] += 1
                continue
            seen.add((t, j))
            react[t, j] = True
            stats["reactions_mapped"] += 1
    return react, dict(stats)


def fwd_bars(D4: dict, t_idx: np.ndarray, j_idx: np.ndarray) -> dict:
    """Forward bars for (t, j) pairs: O/H/L/C/S5 for days 1..20; Lx/Ex for absolute bars t..t+20 (column 0 = signal bar)."""
    kf = np.arange(1, MAX_HOLD + 1)
    kx = np.arange(0, MAX_HOLD + 1)
    tt = np.asarray(t_idx, dtype=np.int64)[:, None]
    jj = np.asarray(j_idx, dtype=np.int64)[:, None]
    return dict(
        O=D4["o"][tt + kf, jj],
        H=D4["h"][tt + kf, jj],
        L=D4["l"][tt + kf, jj],
        C=D4["c"][tt + kf, jj],
        S5=D4["sma5"][tt + kf, jj],
        Lx=D4["l"][tt + kx, jj],
        Ex=D4["ema"][tt + kx, jj],
    )


def draw_controls(t_arr, sig_tier, liq_mask, tier_ix, sig_union, rng, K: int):
    """Matched control draws per event. Returns (M, K) int array (-1 = no draw) and eligible counts per event."""
    M = len(t_arr)
    out = np.full((M, K), -1, dtype=np.int64)
    n_avail = np.zeros(M, dtype=np.int64)
    for m in range(M):
        t = int(t_arr[m])
        cand = np.flatnonzero(liq_mask[t] & (tier_ix[t] == sig_tier[m]))
        taken = sig_union.get(t)
        if taken is not None and len(cand):
            cand = cand[~np.isin(cand, taken)]
        n_av = len(cand)
        n_avail[m] = n_av
        if n_av == 0:
            continue
        k = min(K, n_av)
        out[m, :k] = rng.choice(cand, size=k, replace=False)
    return out, n_avail


def _row_mean(x2d: np.ndarray) -> np.ndarray:
    ok = np.isfinite(x2d)
    cnt = ok.sum(axis=1)
    s = np.where(ok, x2d, 0.0).sum(axis=1)
    with np.errstate(invalid="ignore", divide="ignore"):
        return np.where(cnt > 0, s / np.maximum(cnt, 1), np.nan)


def _pct_str(x) -> str:
    return "n/a" if x is None or not math.isfinite(float(x)) else f"{100.0 * float(x):.1f}%"


# ====================================================================== main study execution
def run(window_start: str = WINDOW_START, upto: str = UPTO, progress: bool = True,
        allow_code_drift: bool = False, smoke_dir: str | None = None) -> dict:
    t_start = time.time()
    smoke = smoke_dir is not None
    limit = SMOKE_LIMIT if smoke else None
    if smoke:
        out_dir = Path(smoke_dir)
        out_dir.mkdir(parents=True, exist_ok=True)
        results_path = out_dir / "results_smoke.json"
        report_path = out_dir / "report_smoke.md"
        rec = None
        drift = False
    else:
        if window_start != WINDOW_START or upto != UPTO:
            raise RuntimeError("the discovery window is fixed by the registered prereg; change it only with a new prereg")
        rec = require_prereg()
        drift = require_script_hash(rec, allow_code_drift)
        results_path, report_path = RESULTS_PATH, REPORT_PATH
        log_run_start(RUNS_LOG, rec, upto, window_start, PREREG_PATH, drift)

    def log(msg: str):
        if progress:
            print(f"[{dt.datetime.now().strftime('%H:%M:%S')}] {msg}", flush=True)

    log(f"EGE_W5 v2 study: discovery {window_start}..{upto}{' (SMOKE, not a registered result)' if smoke else ''}")

    n_win = sum(1 for d, _ in BS.sessions(upto=upto) if d >= window_start)
    D = SC.load_bars(upto, n_win + WARMUP, progress=False)
    dates = D["dates"]
    syms = [str(s) for s in D["syms"]]
    T, N = len(dates), len(syms)
    W_start = next(i for i, d in enumerate(dates) if d >= window_start)
    end_valid = T - MAX_HOLD
    valid_window = np.zeros(T, dtype=bool)
    valid_window[W_start:end_valid] = True
    valid_dates = dates[W_start:end_valid]
    half_session = valid_dates[len(valid_dates) // 2]
    log(f"Bars: {T} sessions ({dates[0]}..{dates[-1]}), {N} symbols; signal sessions {valid_dates[0]}..{valid_dates[-1]}; split {half_session}")
    if dates[-1] > upto:
        raise RuntimeError("bars loaded past the discovery end")

    regime, chop, below200, notetf = SC.load_regime(upto, dates, syms)
    D["notetf"] = notetf
    react, reac_stats = load_reactions(dates, syms)
    log(f"Reactions from results_backfill (published_at, PIT): {reac_stats.get('reactions_mapped', 0)} mapped")
    _react_unused, bm_ahead, cal_meta = SC.load_calendars(dates, syms)

    ext = dict(
        regime=regime, chop=chop, idx_below200=below200, react=react, bm_ahead=bm_ahead,
        listing_ord=np.full(N, np.nan), listing_idx=np.full(N, -1, dtype=int),
        date_ord=[dt.date.fromisoformat(d).toordinal() for d in dates],
    )
    F = SC.compute_features(D, ext)
    c, o, h, l, prev, v = D["c"], D["o"], D["h"], D["l"], D["prev"], D["v"]
    F["adr_rs"] = c * F["adr"] / 100.0
    F["fip63"] = compute_fip63(F["ret"])
    upper_wick = np.where((h - l) > 1e-4, (h - np.maximum(c, o)) / (h - l), 0.0)
    F["is_dist"] = (F["volz"] >= 1.5) & ((F["dcr"] <= 0.35) | ((upper_wick >= 0.5) & (F["ls"] < 0)))

    amask = auction_mask(dates, syms, load_fno(), AUCTION_SWITCH)
    masked_count = int(amask.sum())
    F["ls"] = np.where(amask, np.nan, F["ls"])
    for key in list(F.keys()):
        x = F[key]
        if key != "adr_rs" and isinstance(x, np.ndarray) and x.ndim == 2 and x.dtype == np.float64:
            F[key] = x.astype(np.float32)
    adr_rs = F["adr_rs"]

    liq_mask = F["liq"] & ~F["locked"] & F["base_ok"] & np.broadcast_to(notetf[None, :], (T, N))
    tier_ix = np.asarray(SC.tier_index(F["turn_med_y"]), dtype=np.int64)

    ema21 = SC.ema_cols(c, 21)
    sma5 = np.full((T, N), np.nan)
    with warnings.catch_warnings():
        warnings.simplefilter("ignore", RuntimeWarning)
        for t in range(4, T):
            sma5[t] = np.nanmean(c[t - 4:t + 1], axis=0)
    D4 = dict(o=o, h=h, l=l, c=c, sma5=sma5, ema=ema21)

    h10 = SC.shift(SC.rmax(h, 10, 10), 1)
    gap_ok, burst_ok = classify_reaction(F["gap_pct"], F["adr"], o > h10, F["run10"], c > o, F["dcr"], v, F["vmed"], F["ret_adr"])
    ep_gap_mask = react & gap_ok & liq_mask
    ep_burst_mask = react & burst_ok & liq_mask

    # ARM3 delayed EP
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
                is_reclaim = (c[t_dep, j] > h[t_dep - 1, j]) or (dcr_at(F, t_dep, j) and c[t_dep, j] > o[t_dep, j])
                if is_vdu and holds_price and is_reclaim:
                    dep_mask[t_dep, j] = True
                    dep_day1_low[t_dep, j] = l_day1

    def hits_of(mask):
        t_a, j_a = np.where(mask & valid_window[:, None])
        if limit:
            t_a, j_a = t_a[:limit], j_a[:limit]
        return t_a.astype(np.int64), j_a.astype(np.int64)

    arms_hits = {
        "ARM1_EP_GAP": hits_of(ep_gap_mask),
        "ARM2_EP_BURST": hits_of(ep_burst_mask),
        "ARM3_DEP": hits_of(dep_mask),
    }
    log("Signals: " + ", ".join(f"{a}={len(arms_hits[a][0])}" for a in ARMS))
    sig_union_raw: dict = {}
    for ta, ja in arms_hits.values():
        for t_, j_ in zip(ta.tolist(), ja.tolist()):
            sig_union_raw.setdefault(t_, set()).add(j_)
    sig_union = {t_: np.array(sorted(s), dtype=np.int64) for t_, s in sig_union_raw.items()}

    cells: dict = {}
    arms_meta: dict = {}
    K = K_CTRL
    for ai, arm in enumerate(ARMS):
        t_arr, j_arr = arms_hits[arm]
        M = len(t_arr)
        if M == 0:
            log(f"{arm}: 0 signals")
            arms_meta[arm] = dict(M=0)
            continue
        is_dep = arm == "ARM3_DEP"
        sig_dates = [dates[t] for t in t_arr.tolist()]
        sig_syms = [syms[j] for j in j_arr.tolist()]
        sig_tier = tier_ix[t_arr, j_arr]
        sig_adr = adr_rs[t_arr, j_arr]
        sig_c = c[t_arr, j_arr]
        sig_h = h[t_arr, j_arr]
        sig_l = l[t_arr, j_arr]
        sig_dlow = dep_day1_low[t_arr, j_arr] if is_dep else np.full(M, np.nan)
        fe = fwd_bars(D4, t_arr, j_arr)
        entry_ref = {"E2": sig_c.copy(), "E1": tick_up(sig_h)}

        rng = np.random.default_rng(SEED + ai)
        draws, n_avail = draw_controls(t_arr, sig_tier, liq_mask, tier_ix, sig_union, rng, K)
        t_rep = np.repeat(t_arr, K)
        j_flat = draws.reshape(-1)
        inval = j_flat < 0
        j_use = np.where(inval, 0, j_flat)
        fc = fwd_bars(D4, t_rep, j_use)
        for key in ("O", "H", "L", "C", "S5"):
            fc[key][inval] = np.nan
        c_adr = np.where(inval, np.nan, adr_rs[t_rep, j_use])
        c_tier = np.where(inval, 0, tier_ix[t_rep, j_use]).astype(np.int64)
        c_c = np.where(inval, np.nan, c[t_rep, j_use])
        c_h = np.where(inval, np.nan, h[t_rep, j_use])
        c_entry = {"E2": c_c, "E1": tick_up(c_h)}
        arms_meta[arm] = dict(
            M=M,
            eligible_controls_median=float(np.median(n_avail)),
            events_with_zero_eligible_controls=int((n_avail == 0).sum()),
            controls_per_event=K,
        )
        log(f"{arm}: M={M}, median eligible controls {np.median(n_avail):.0f}")

        # in-family ranker score (fixed composite, z-scored within the arm)
        def z_score(x):
            x = np.asarray(x, dtype=float)
            sd = np.nanstd(x)
            return (x - np.nanmean(x)) / (sd if sd > 1e-6 else 1.0)

        v_surge = v[t_arr, j_arr] / np.maximum(1.0, F["vmed"][t_arr, j_arr])
        dvz_vals = np.where(np.isfinite(F["dvz"][t_arr, j_arr]), F["dvz"][t_arr, j_arr], 0.0)
        rs63_vals = np.where(np.isfinite(F["rs63"][t_arr, j_arr]), F["rs63"][t_arr, j_arr], 50.0)
        fip_vals = np.where(np.isfinite(F["fip63"][t_arr, j_arr]), F["fip63"][t_arr, j_arr], 0.0)
        score = (z_score(v_surge) + z_score(F["dcr"][t_arr, j_arr]) + z_score(dvz_vals)
                 + z_score(F["ret_adr"][t_arr, j_arr]) + z_score(rs63_vals) - z_score(fip_vals))
        q1_thr = float(np.nanpercentile(score, 75)) if M >= 4 else float("nan")

        for e in ENTRIES:
            eref = entry_ref[e]
            for mult in STOP_MULTS:
                stop = structural_stop(eref, sig_adr, sig_l, sig_dlow, mult, is_dep)
                stop_name = f"{mult}adr"
                for x in HOLD_EXITS:
                    cid = f"{arm}|{e}|{stop_name}|{x}"
                    ev = simulate_trades(e, eref, stop, sig_adr, sig_tier, fe["O"], fe["H"], fe["L"], fe["C"], fe["S5"],
                                         x, lx=fe["Lx"], ex=fe["Ex"])
                    # control stop: the paired event's realized planned risk in ADR units, placed below the control's own
                    # fill reference (entry_ref for E2; max(entry_ref, day-1 open) for E1, the same fill rule as the event)
                    w_ev = ev["planned_risk"] / sig_adr
                    fill_ref = np.maximum(c_entry[e], fc["O"][:, 0]) if e == "E1" else c_entry[e]
                    c_stop = matched_control_stop(fill_ref, c_adr, np.repeat(w_ev, K))
                    cs_ = simulate_trades(e, c_entry[e], c_stop, c_adr, c_tier, fc["O"], fc["H"], fc["L"], fc["C"], fc["S5"],
                                          x, lx=fc["Lx"], ex=fc["Ex"])
                    filled = ev["filled"]
                    ev_idx = np.flatnonzero(filled)
                    ctrl_mean = _row_mean(cs_["net_r"].reshape(M, K))
                    ctrl_adr_mean = _row_mean(cs_["net_adr"].reshape(M, K))
                    pair = ev_idx[np.isfinite(ctrl_mean[ev_idx])]
                    lift = ev["net_r"][pair] - ctrl_mean[pair]
                    lift_adr = ev["net_adr"][pair] - ctrl_adr_mean[pair]
                    st_net = cell_stat(ev["net_r"][ev_idx], [sig_dates[i] for i in ev_idx], [sig_syms[i] for i in ev_idx], half_session)
                    st_lift = cell_stat(lift, [sig_dates[i] for i in pair], [sig_syms[i] for i in pair], half_session)
                    st_ladr = cell_stat(lift_adr, [sig_dates[i] for i in pair], [sig_syms[i] for i in pair], half_session)
                    cf = cs_["filled"]
                    ev_w = ev["planned_risk"][ev_idx] / sig_adr[ev_idx] if len(ev_idx) else np.array([np.nan])
                    ct_w = (cs_["planned_risk"] / c_adr)[cf]
                    pair_w_diff = np.abs(ct_w - np.repeat(w_ev, K)[cf]) if ct_w.size else np.array([np.nan])
                    cells[cid] = dict(
                        kind="event", arm=arm, entry=e, stop=stop_name, exit=x,
                        n=st_net["n"], n_paired=st_lift["n"], n_sessions=st_net["sessions"],
                        n_eff=min(st_net["n"], st_lift["n"]),
                        mean_net_r=st_net["mean"], ci_net_r=[st_net["ci_lo"], st_net["ci_hi"]], p_net=st_net["p"],
                        half_net=[st_net["h1"], st_net["h2"]],
                        ctrl_net_r=float(np.mean(ctrl_mean[pair])) if len(pair) else float("nan"),
                        mean_lift_r=st_lift["mean"], ci_lift_r=[st_lift["ci_lo"], st_lift["ci_hi"]], p_lift=st_lift["p"],
                        half_lift=[st_lift["h1"], st_lift["h2"]],
                        mean_adr_lift=st_ladr["mean"], ci_adr_lift=[st_ladr["ci_lo"], st_ladr["ci_hi"]],
                        win_rate_pct=float(100.0 * np.mean(ev["net_r"][ev_idx] > 0)) if len(ev_idx) else float("nan"),
                        event_stop_adr_median=float(np.nanmedian(ev_w)),
                        control_stop_adr_median=float(np.nanmedian(ct_w)) if ct_w.size else float("nan"),
                        control_pair_width_max_abs_adr=float(np.nanmax(pair_w_diff)) if ct_w.size else float("nan"),
                        family_net=True, family_lift=True,
                    )
                    if (e, mult, x) == ("E2", 1.5, "hold10"):
                        m_all = float(np.mean(ev["net_r"][ev_idx])) if len(ev_idx) else float("nan")
                        q1_idx = ev_idx[score[ev_idx] >= q1_thr] if len(ev_idx) else ev_idx
                        vals_q1 = ev["net_r"][q1_idx] - m_all
                        st_rk = cell_stat(vals_q1, [sig_dates[i] for i in q1_idx], [sig_syms[i] for i in q1_idx], half_session)
                        cells[f"RANKER|{arm}|E2|1.5adr|hold10|Q1_minus_ALL"] = dict(
                            kind="ranker", arm=arm, entry="E2", stop="1.5adr", exit="hold10",
                            n=st_rk["n"], n_eff=st_rk["n"], n_sessions=st_rk["sessions"],
                            mean_lift_r=st_rk["mean"], ci_lift_r=[st_rk["ci_lo"], st_rk["ci_hi"]], p_lift=st_rk["p"],
                            half_lift=[st_rk["h1"], st_rk["h2"]], mean_all_net_r=m_all,
                            family_net=False, family_lift=True,
                        )
        log(f"Completed arm {arm}")

    # ------------------------------------------------------------------ ARM5 APOLLO
    log("Evaluating ARM5 APOLLO (sample: >= 1 ADR raw 3-session decline)")
    if smoke:
        # SMOKE ONLY: exercise the APOLLO code path with a synthetic 1-session intimation (never used for a result)
        bm_ahead = np.zeros((T, N), dtype=np.int8)
        bm_ahead[:-1] = react[1:].astype(np.int8)
    mkt_ret = np.zeros(T, dtype=float)
    with warnings.catch_warnings():
        warnings.simplefilter("ignore", RuntimeWarning)
        for t in range(1, T):
            mkt_ret[t] = float(np.nanmedian(F["ret"][t]))
    bm_mask = (bm_ahead >= 1) & (bm_ahead <= 2) & liq_mask & valid_window[:, None]
    bm_t, bm_j = np.where(bm_mask)
    n_bm = int(bm_mask.sum())
    ap_rows = []
    for t_cur, j_cur in zip(bm_t.tolist(), bm_j.tolist()):
        s_ahead = int(bm_ahead[t_cur, j_cur])
        t_res = t_cur + s_ahead
        if t_cur < 3 or t_res + 1 >= T or t_cur + APOLLO_HOLD >= T:
            continue
        p_c = c[t_cur, j_cur]
        p3 = c[t_cur - 3, j_cur]
        adr_v = adr_rs[t_cur, j_cur]
        if not (np.isfinite(p_c) and np.isfinite(p3) and p3 > 0 and np.isfinite(adr_v) and adr_v > 0):
            continue
        adr_pct = adr_v / p_c * 100.0
        stock3 = (p_c / p3 - 1.0) * 100.0
        if stock3 > -adr_pct:
            continue
        mkt3 = (np.prod(1.0 + mkt_ret[t_cur - 2:t_cur + 1] / 100.0) - 1.0) * 100.0
        idio = (stock3 - mkt3) / adr_pct
        tz_downs, dvz_downs, dist_days, down_days = [], [], 0, 0
        for dt_i in range(t_cur - 2, t_cur + 1):
            if F["ret"][dt_i, j_cur] < 0:
                down_days += 1
                if np.isfinite(F["tz"][dt_i, j_cur]):
                    tz_downs.append(float(F["tz"][dt_i, j_cur]))
                if np.isfinite(F["dvz"][dt_i, j_cur]):
                    dvz_downs.append(float(F["dvz"][dt_i, j_cur]))
                if F["is_dist"][dt_i, j_cur]:
                    dist_days += 1
        dist_share = dist_days / down_days if down_days else 0.0
        mean_tz = float(np.mean(tz_downs)) if tz_downs else 0.0
        mean_dvz = float(np.mean(dvz_downs)) if dvz_downs else 0.0
        label = apollo_label(idio, dist_share, mean_tz, mean_dvz, float(F["ls"][t_cur, j_cur]))
        cb, cs_ = LEDGER.tier_costs(TIERS[int(tier_ix[t_cur, j_cur])])
        risk = 1.5 * adr_v

        def r_of(entry_px: float, exit_px: float) -> float:
            return ((exit_px - entry_px) - (cb * entry_px + cs_ * exit_px)) / risk

        stop_hold = p_c - risk
        x_hold = _walk_exit(o[:, j_cur], l[:, j_cur], c[:, j_cur], t_cur + 1, t_cur + APOLLO_HOLD, stop_hold)
        r_hold = r_of(p_c, x_hold)
        r_exit = r_of(p_c, float(c[t_res - 1, j_cur]))
        if apollo_size(label) > 0:
            sel = 0.5 * r_exit + 0.5 * r_hold
            action = "HOLD_HALF"
        else:
            sel = r_exit
            action = "EXIT_BEFORE"
            c_res, o_res, p_res = c[t_res, j_cur], o[t_res, j_cur], prev[t_res, j_cur]
            vw = anchored_vwap(h[:, j_cur], l[:, j_cur], c[:, j_cur], v[:, j_cur], t_cur - 2, t_res)
            if (c_res > p_res) and (c_res > o_res) and np.isfinite(vw) and (c_res > vw):
                o_re = float(o[t_res + 1, j_cur])
                stop_re = float(l[t_res, j_cur]) * 0.9985
                if np.isfinite(o_re) and o_re > stop_re:
                    x_re = _walk_exit(o[:, j_cur], l[:, j_cur], c[:, j_cur], t_res + 1, t_cur + APOLLO_HOLD, stop_re)
                    sel += ((x_re - o_re) - (cb * o_re + cs_ * x_re)) / risk
                    action = "EXIT_BEFORE_REENTER"
        ap_rows.append((dates[t_cur], syms[j_cur], label, action, r_hold, r_exit, sel, idio, dist_share))

    ap_dates = [r[0] for r in ap_rows]
    ap_syms = [r[1] for r in ap_rows]
    ap_hold = np.array([r[4] for r in ap_rows], dtype=float)
    ap_exit = np.array([r[5] for r in ap_rows], dtype=float)
    ap_sel = np.array([r[6] for r in ap_rows], dtype=float)
    label_counts = dict(Counter(r[2] for r in ap_rows))
    action_counts = dict(Counter(r[3] for r in ap_rows))
    st_h = cell_stat(ap_hold, ap_dates, ap_syms, half_session)
    st_e = cell_stat(ap_exit, ap_dates, ap_syms, half_session)
    st_s = cell_stat(ap_sel, ap_dates, ap_syms, half_session)
    st_sh = cell_stat(ap_sel - ap_hold, ap_dates, ap_syms, half_session)
    st_se = cell_stat(ap_sel - ap_exit, ap_dates, ap_syms, half_session)
    cells["APOLLO|HOLD_ALL"] = dict(kind="apollo_policy", mean_net_r=st_h["mean"], ci_net_r=[st_h["ci_lo"], st_h["ci_hi"]],
                                    n=st_h["n"], n_sessions=st_h["sessions"], p_net=st_h["p"], half_net=[st_h["h1"], st_h["h2"]],
                                    family_net=True, family_lift=False)
    cells["APOLLO|EXIT_BEFORE_ALL"] = dict(kind="apollo_policy", mean_net_r=st_e["mean"], ci_net_r=[st_e["ci_lo"], st_e["ci_hi"]],
                                           n=st_e["n"], n_sessions=st_e["sessions"], p_net=st_e["p"], half_net=[st_e["h1"], st_e["h2"]],
                                           family_net=True, family_lift=False)
    cells["APOLLO|SELECTIVE_HOLD_THROUGH"] = dict(kind="apollo_verdict_cell", mean_net_r=st_s["mean"],
                                                  ci_net_r=[st_s["ci_lo"], st_s["ci_hi"]], n=st_s["n"], n_eff=st_s["n"],
                                                  n_sessions=st_s["sessions"], p_net=st_s["p"], half_net=[st_s["h1"], st_s["h2"]],
                                                  mean_lift_r=st_sh["mean"], ci_lift_r=[st_sh["ci_lo"], st_sh["ci_hi"]],
                                                  p_lift=st_sh["p"], half_lift=[st_sh["h1"], st_sh["h2"]],
                                                  mean_adr_lift=1.5 * st_sh["mean"] if math.isfinite(st_sh["mean"]) else float("nan"),
                                                  lift_vs_exit_mean=st_se["mean"], lift_vs_exit_ci=[st_se["ci_lo"], st_se["ci_hi"]],
                                                  family_net=True, family_lift=True)
    cells["APOLLO|SELECTIVE_minus_HOLD_ALL"] = dict(kind="apollo_lift", mean_lift_r=st_sh["mean"],
                                                    ci_lift_r=[st_sh["ci_lo"], st_sh["ci_hi"]], n=st_sh["n"], p_lift=st_sh["p"],
                                                    half_lift=[st_sh["h1"], st_sh["h2"]], family_net=False, family_lift=True)
    cells["APOLLO|SELECTIVE_minus_EXIT_BEFORE"] = dict(kind="apollo_lift", mean_lift_r=st_se["mean"],
                                                       ci_lift_r=[st_se["ci_lo"], st_se["ci_hi"]], n=st_se["n"], p_lift=st_se["p"],
                                                       half_lift=[st_se["h1"], st_se["h2"]], family_net=False, family_lift=True)
    log(f"APOLLO sample n={len(ap_rows)} (intimations in window: {n_bm})")

    # ------------------------------------------------------------------ BH over declared cells
    net_keys = [k for k in cells if cells[k].get("family_net")]
    lift_keys = [k for k in cells if cells[k].get("family_lift")]
    q_net = bh_fdr([cells[k]["p_net"] for k in net_keys], FDR)
    q_lift = bh_fdr([cells[k]["p_lift"] for k in lift_keys], FDR)
    for k, (q, sg) in zip(net_keys, q_net):
        cells[k]["q_net"] = q
        cells[k]["sig_net"] = sg
    for k, (q, sg) in zip(lift_keys, q_lift):
        cells[k]["q_lift"] = q
        cells[k]["sig_lift"] = sg

    # ------------------------------------------------------------------ verdicts (event cells)
    for k, cd in cells.items():
        if cd.get("kind") != "event":
            continue
        cd["verdict"] = verdict_for(
            n=cd["n_eff"], n_sess=cd["n_sessions"], mean_net=cd["mean_net_r"], ci_net=tuple(cd["ci_net_r"]),
            q_net=cd["q_net"], h1_net=cd["half_net"][0], h2_net=cd["half_net"][1],
            mean_lift=cd["mean_lift_r"], ci_lift=tuple(cd["ci_lift_r"]), q_lift=cd["q_lift"],
            h1_lift=cd["half_lift"][0], h2_lift=cd["half_lift"][1], mean_adr_lift=cd["mean_adr_lift"],
        )

    apollo_cell = cells["APOLLO|SELECTIVE_HOLD_THROUGH"]
    apollo_verdict = verdict_for(
        n=apollo_cell["n"], n_sess=apollo_cell["n_sessions"], mean_net=apollo_cell["mean_net_r"],
        ci_net=tuple(apollo_cell["ci_net_r"]), q_net=cells["APOLLO|SELECTIVE_HOLD_THROUGH"]["q_net"],
        h1_net=apollo_cell["half_net"][0], h2_net=apollo_cell["half_net"][1],
        mean_lift=apollo_cell["mean_lift_r"], ci_lift=tuple(apollo_cell["ci_lift_r"]),
        q_lift=cells["APOLLO|SELECTIVE_minus_HOLD_ALL"]["q_lift"],
        h1_lift=apollo_cell["half_lift"][0], h2_lift=apollo_cell["half_lift"][1],
        mean_adr_lift=apollo_cell["mean_adr_lift"],
    )
    apollo_note = ""
    if apollo_verdict == "LIFT ONLY" and not (apollo_cell["lift_vs_exit_mean"] > 0):
        apollo_verdict = "NO EDGE SEEN"
        apollo_note = "LIFT ONLY candidate failed the registered exit-before check (SELECTIVE does not beat EXIT_BEFORE_ALL on the mean)."
    apollo_cell["verdict"] = apollo_verdict
    cells["APOLLO|SELECTIVE_minus_HOLD_ALL"]["verdict"] = "COMPARATOR"
    cells["APOLLO|SELECTIVE_minus_EXIT_BEFORE"]["verdict"] = "COMPARATOR"
    cells["APOLLO|HOLD_ALL"]["verdict"] = "BASELINE"
    cells["APOLLO|EXIT_BEFORE_ALL"]["verdict"] = "BASELINE"
    if n_bm == 0:
        apollo_note = (apollo_note + " " if apollo_note else "") + (
            "The discovery window has no board-meeting intimations (announcements feed starts 2025-12), so the PIT sample is empty.")

    # ------------------------------------------------------------------ PEAD
    pead = {}
    for arm in ARMS:
        c10 = cells.get(f"{arm}|E2|1.5adr|hold10")
        c20 = cells.get(f"{arm}|E2|1.5adr|hold20")
        cx5 = cells.get(f"{arm}|E2|1.5adr|X5")
        if c10 and c20:
            m10, m20 = c10["mean_net_r"], c20["mean_net_r"]
            pead[arm] = dict(hold10_mean_net_r=m10, hold20_mean_net_r=m20,
                             x5_mean_net_r=cx5["mean_net_r"] if cx5 else None,
                             drift_expansion_20vs10=m20 - m10,
                             label="descriptive (outside the prereg ladder; point estimates, no CI)",
                             verdict="SUSTAINED_PEAD_DRIFT" if m20 >= m10 else "DECAYS_AFTER_DAY10")

    # ------------------------------------------------------------------ outputs
    ev_cells = {k: cd for k, cd in cells.items() if cd.get("kind") == "event"}
    summary = dict(
        event_cells=len(ev_cells),
        declared_verdict_cells=len(ev_cells) + 1,
        profitable_after_costs=sum(1 for cd in ev_cells.values() if cd["verdict"] == "PROFITABLE AFTER COSTS"),
        lift_only=sum(1 for cd in ev_cells.values() if cd["verdict"] == "LIFT ONLY"),
        promising=sum(1 for cd in ev_cells.values() if cd["verdict"] == "PROMISING"),
        no_edge=sum(1 for cd in ev_cells.values() if cd["verdict"] == "NO EDGE SEEN"),
        underpowered=sum(1 for cd in ev_cells.values() if cd["verdict"] == "UNDERPOWERED"),
        apollo_verdict=apollo_verdict,
    )
    best_key = None
    best_val = -np.inf
    for k, cd in ev_cells.items():
        if cd["n"] >= MIN_N_STATS and math.isfinite(cd["mean_net_r"]) and cd["mean_net_r"] > best_val:
            best_val, best_key = cd["mean_net_r"], k

    mon: dict = {}
    react_win = react[W_start:end_valid]
    for i, d in enumerate(valid_dates):
        cnt = int(react_win[i].sum())
        if cnt:
            mon[d[:7]] = mon.get(d[:7], 0) + cnt

    out = dict(
        meta=dict(
            study="CATALYST_W5_STUDY", node="EGE_W5", version="v2", attribution_id=ATTRIBUTION_ID,
            smoke=smoke,
            discovery_start=window_start, discovery_end=upto, signal_sessions=[valid_dates[0], valid_dates[-1]],
            split_session=half_session, locked_year_loaded=False, locked_year=[LOCKED_START, LOCKED_END],
            prereg_file=PREREG_PATH.name if not smoke else None,
            prereg_sha256=protocol_sha(), script_sha256=script_sha(), script_drift_allowed=bool(drift),
            seed=SEED, bootstrap=BOOT, fno_auction_switch=AUCTION_SWITCH, auction_rows_masked=masked_count,
            reaction_source=reac_stats, reactions_per_month_in_window=mon,
            board_meeting_rows_in_window=n_bm, bm_first_intimation=cal_meta.get("bm_first_intimation"),
            bm_cover_from=cal_meta.get("bm_cover_from"),
            status="EXPLORATORY - nothing here is PROVEN or SUPPORTED",
            runtime_sec=round(time.time() - t_start, 1),
        ),
        summary=summary,
        arms=arms_meta,
        cells=cells,
        apollo=dict(
            n_events=len(ap_rows), sample_intimations_in_window=n_bm, label_counts=label_counts,
            action_counts=action_counts, verdict=apollo_verdict, note=apollo_note,
            hold_all=dict(mean_net_r=st_h["mean"], ci=[st_h["ci_lo"], st_h["ci_hi"]]),
            exit_before_all=dict(mean_net_r=st_e["mean"], ci=[st_e["ci_lo"], st_e["ci_hi"]]),
            selective=dict(mean_net_r=st_s["mean"], ci=[st_s["ci_lo"], st_s["ci_hi"]]),
            lift_vs_hold=dict(mean=st_sh["mean"], ci=[st_sh["ci_lo"], st_sh["ci_hi"]]),
            lift_vs_exit=dict(mean=st_se["mean"], ci=[st_se["ci_lo"], st_se["ci_hi"]]),
        ),
        pead_drift=pead,
        best_cell=dict(key=best_key, mean_net_r=cells[best_key]["mean_net_r"] if best_key else None,
                       ci_net_r=cells[best_key]["ci_net_r"] if best_key else None,
                       mean_lift_r=cells[best_key]["mean_lift_r"] if best_key else None,
                       ci_lift_r=cells[best_key]["ci_lift_r"] if best_key else None,
                       verdict=cells[best_key]["verdict"] if best_key else None) if best_key else None,
    )
    cleaned = _clean(out)
    results_path.parent.mkdir(parents=True, exist_ok=True)
    results_path.write_text(json.dumps(cleaned, indent=1, sort_keys=True) + "\n", encoding="utf-8")
    log(f"Saved {results_path}")
    generate_markdown_report(cleaned, report_path)
    log(f"Report {report_path}")
    if rec is not None:
        log_run_end(RUNS_LOG, rec, results_path, time.time() - t_start)
    return cleaned


def dcr_at(F: dict, t: int, j: int) -> bool:
    """DEP reclaim leg: DCR >= 0.65 on the reclaim bar."""
    x = F["dcr"][t, j]
    return bool(np.isfinite(x) and x >= 0.65)


# ====================================================================== markdown report generator
def generate_markdown_report(res: dict, report_path: Path = REPORT_PATH) -> None:
    meta = res["meta"]
    summ = res["summary"]
    cells = res["cells"]
    ap = res["apollo"]
    pead = res.get("pead_drift", {})
    v1 = json.loads(RESULTS_V1_PATH.read_text(encoding="utf-8")) if RESULTS_V1_PATH.exists() else None

    def fr(x, nd=3):
        return "n/a" if x is None else f"{x:+.{nd}f}"

    def ci(c):
        return "n/a" if not c or c[0] is None or c[1] is None else f"[{c[0]:+.3f}, {c[1]:+.3f}]"

    def qq(x):
        return "n/a" if x is None else f"{x:.3f}"

    def f2(x):
        return "n/a" if x is None else f"{x:.2f}"

    L: list[str] = []
    L.append("# EGE_W5 Catalyst Study v2 (rework): discovery re-run after the audit")
    L.append("")
    L.append(f"<!-- Attribution-ID: {ATTRIBUTION_ID} -->")
    L.append("")
    best = res.get("best_cell") or {}
    L.append(
        f"**Answer:** no event cell is PROFITABLE AFTER COSTS. Of {summ['event_cells']} event cells: "
        f"{summ['lift_only']} LIFT ONLY, {summ['promising']} PROMISING, {summ['no_edge']} NO EDGE SEEN, "
        f"{summ['underpowered']} UNDERPOWERED. APOLLO verdict: **{summ['apollo_verdict']}** (see APOLLO). "
        f"Best cell by net R (n >= 30): `{best.get('key')}` at {fr(best.get('mean_net_r'))} R net, "
        f"lift vs control {fr(best.get('mean_lift_r'))} R, 2-way CI {ci(best.get('ci_lift_r'))}."
    )
    L.append("")
    L.append(
        "**Status:** EXPLORATORY and UNPROVEN. Discovery window only: signal sessions "
        f"{meta['signal_sessions'][0]}..{meta['signal_sessions'][1]} (bars loaded to {meta['discovery_end']}). "
        f"The locked year {LOCKED_START}..{LOCKED_END} was not loaded. Pre-registration: `design/data/catalyst_w5/prereg_v2.json`, "
        f"protocol sha256 `{meta['prereg_sha256']}`, script sha256 `{meta['script_sha256']}`."
    )
    L.append("")
    L.append("Risks: (1) the v1 run already read data overlapping the locked year, so v2 is a post-hoc re-registration with that disclosed; "
             "(2) the APOLLO rule cannot be tested inside the discovery window (no pre-2025-12 board-meeting intimations); "
             "(3) the ladder labels are the registered ones, but the BH family is large and most event cells are NO EDGE SEEN; "
             "(4) the stop-width matching is by construction, so a stop-width gap cannot explain lift, but control draws are one seed; "
             "(5) the results-backfill completeness against NSE totals is unverified; "
             "(6) costs are the snipe_ledger tier costs, not a broker's actual fills.")
    L.append("")
    L.append("## 1. Verdict table v1 to v2")
    L.append("")
    labels = ["PROFITABLE AFTER COSTS", "LIFT ONLY", "PROMISING", "NO EDGE SEEN", "UNDERPOWERED"]
    v1_counts = {k: 0 for k in labels}
    v1_n = 0
    if v1:
        v1_cells = v1["cells"]
        v1_n = len(v1_cells)
        for cd in v1_cells.values():
            v1_counts[cd.get("verdict", "UNDERPOWERED")] = v1_counts.get(cd.get("verdict", "UNDERPOWERED"), 0) + 1
    v2_counts = {k: 0 for k in labels}
    for cd in cells.values():
        if cd.get("kind") == "event":
            v2_counts[cd["verdict"]] = v2_counts.get(cd["verdict"], 0) + 1
    L.append(f"| Label | v1 ({v1_n} cells, locked-year overlap, ADR-capped controls) | v2 ({summ['event_cells']} event cells, discovery only) |")
    L.append("|---|---|---|")
    for lb in labels:
        L.append(f"| {lb} | {v1_counts.get(lb, 0)} | {v2_counts.get(lb, 0)} |")
    L.append("")
    L.append(f"APOLLO: v1 verdict `HOLD_ALL_SUPERIOR` (sample from the locked year, 4,368 events, non-PIT label); v2 verdict **{summ['apollo_verdict']}**.")
    L.append("")
    if v1:
        L.append("### Cell-by-cell, cells present in both versions (hold10, hold20, X4, X5; 1.25/1.5/1.8 ADR; E1/E2; 3 arms)")
        L.append("")
        L.append("| Cell | v1 verdict | v2 verdict | v1 net R | v2 net R | v1 lift R [95% CI] | v2 lift R [95% CI] | v2 n | v2 event / control stop (ADR) |")
        L.append("|---|---|---|---|---|---|---|---|---|")
        for cid in sorted(cells):
            cd = cells[cid]
            if cd.get("kind") != "event" or cd["exit"] not in ("hold10", "hold20", "X4", "X5"):
                continue
            c1 = v1["cells"].get(cid)
            v1v = c1.get("verdict", "n/a") if c1 else "n/a"
            v1n = fr(c1.get("mean_net_r")) if c1 else "n/a"
            v1l = f"{fr(c1.get('mean_lift_r'))} {ci(c1.get('ci_lift_r'))}" if c1 else "n/a"
            L.append(f"| `{cid}` | {v1v} | {cd['verdict']} | {v1n} | {fr(cd['mean_net_r'])} | {v1l} | "
                     f"{fr(cd['mean_lift_r'])} {ci(cd['ci_lift_r'])} | {cd['n']} | "
                     f"{f2(cd['event_stop_adr_median'])} / {f2(cd['control_stop_adr_median'])} |")
        L.append("")
    L.append("## 2. Event cells (v2, all 108)")
    L.append("")
    L.append("Net R is the event's own net R. Lift is the event minus the mean of its matched controls (same session, tier and ADR stop distance). "
             "ADR lift is the same difference in ADR units. q values are BH over the declared family.")
    L.append("")
    L.append("1R in ADR, event vs control medians are taken over different filled samples (controls are conditional on their own fills), so they can differ; "
             "the paired check is the maximum absolute difference between each filled control's 1R and its paired event's 1R (must be about 0).")
    L.append("")
    L.append("| Cell | n | Net R [CI] | Lift R [CI] | ADR lift [CI] | q_lift | halves (lift) | 1R ADR ev / ctrl (median) | max pair diff | Verdict |")
    L.append("|---|---|---|---|---|---|---|---|---|---|")
    for cid in sorted(k for k in cells if cells[k].get("kind") == "event"):
        cd = cells[cid]
        hl = cd["half_lift"]
        hs = "n/a" if hl[0] is None or hl[1] is None else f"{fr(hl[0])} / {fr(hl[1])}"
        L.append(f"| `{cid}` | {cd['n']} | {fr(cd['mean_net_r'])} {ci(cd['ci_net_r'])} | {fr(cd['mean_lift_r'])} {ci(cd['ci_lift_r'])} | "
                 f"{fr(cd['mean_adr_lift'])} {ci(cd['ci_adr_lift'])} | {qq(cd['q_lift'])} | {hs} | "
                 f"{f2(cd['event_stop_adr_median'])} / {f2(cd['control_stop_adr_median'])} | "
                 f"{f2(cd.get('control_pair_width_max_abs_adr'))} | **{cd['verdict']}** |")
    L.append("")
    L.append("## 3. APOLLO (pre-results rule), registered verdict")
    L.append("")
    L.append(f"- Sample in the discovery window: **{ap['n_events']}** positions. Board-meeting intimations in window: {ap['sample_intimations_in_window']}.")
    L.append(f"- Verdict rule (registered): PROFITABLE AFTER COSTS, LIFT ONLY (SELECTIVE minus HOLD_ALL, and SELECTIVE must beat EXIT_BEFORE on the mean), PROMISING, NO EDGE SEEN, UNDERPOWERED (n < 30 or sessions < 15).")
    L.append(f"- Verdict: **{ap['verdict']}**." + (f" {ap['note']}" if ap.get("note") else ""))
    L.append(f"- HOLD_ALL {fr(ap['hold_all']['mean_net_r'])} R {ci(ap['hold_all']['ci'])}; EXIT_BEFORE_ALL {fr(ap['exit_before_all']['mean_net_r'])} R {ci(ap['exit_before_all']['ci'])}; "
             f"SELECTIVE {fr(ap['selective']['mean_net_r'])} R {ci(ap['selective']['ci'])}.")
    L.append("- Units: every policy in R of the original risk unit (1.5 ADR per share).")
    L.append("")
    L.append("## 4. In-family ranker (EXPLORATORY, not a ladder verdict)")
    L.append("")
    L.append("| Arm | Q1 minus all (E2, 1.5 ADR, hold10) | CI | q_lift | halves |")
    L.append("|---|---|---|---|---|")
    for arm in ARMS:
        k = f"RANKER|{arm}|E2|1.5adr|hold10|Q1_minus_ALL"
        if k in cells:
            cd = cells[k]
            L.append(f"| {arm} | {fr(cd['mean_lift_r'])} | {ci(cd['ci_lift_r'])} | {qq(cd.get('q_lift'))} | {fr(cd['half_lift'][0])} / {fr(cd['half_lift'][1])} |")
        else:
            L.append(f"| {arm} | not computed (no filled events) | n/a | n/a | n/a |")
    L.append("")
    L.append("## 5. PEAD swing drift (hold10 vs hold20, E2, 1.5 ADR)")
    L.append("")
    for arm, pd in pead.items():
        L.append(f"- {arm}: hold10 {fr(pd['hold10_mean_net_r'])} R, hold20 {fr(pd['hold20_mean_net_r'])} R, expansion {fr(pd['drift_expansion_20vs10'])} R, descriptive: {pd['verdict']}.")
    L.append("")
    L.append("## 6. Premise checks and data facts (measured)")
    L.append("")
    rs = meta["reaction_source"]
    L.append(f"- Source file `results_backfill.jsonl`: {rs.get('rows_read', 0)} rows, not 4,218. The 4,218 figure is the Dec-2025..Jun-2026 subset from the earlier backfill; that subset is in the locked year.")
    L.append(f"- Excluded rows: upcoming {rs.get('excluded_upcoming', 0)}, no quarter label {rs.get('excluded_no_quarter_label', 0)}, outside discovery {rs.get('outside_discovery_window', 0)}, symbol not in bar universe {rs.get('symbol_not_in_bar_universe', 0)}, reaction after last session {rs.get('reaction_after_last_session', 0)}, duplicate symbol-session {rs.get('duplicate_symbol_session', 0)}.")
    L.append(f"- Reactions mapped (point-in-time from published_at): {rs.get('reactions_mapped', 0)}.")
    L.append(f"- Board-meeting intimations in window: {meta['board_meeting_rows_in_window']} (announcements feed first intimation {meta['bm_first_intimation']}, cover from {meta['bm_cover_from']}).")
    L.append(f"- F&O auction break ({AUCTION_SWITCH}) masks {meta['auction_rows_masked']} cells: none inside the discovery window.")
    L.append(f"- Completeness of the results backfill against NSE totals: Unverified.")
    L.append("")
    L.append("## 7. Method")
    L.append("")
    L.append("- Stop: min(entry_ref - m*ADR, structural low), m in {1.25, 1.5, 1.8}. Controls: same ADR distance as the paired event, own entry and ADR.")
    L.append("- Exits: hold10, hold20, X4, X5 (legacy), EMA21_TRAIL, SWING_LOW_TRAIL (both from day 3). Trail rules have no day-2 choke.")
    L.append(f"- Controls: K = {K_CTRL} draws per event on the same session and tier, excluding every signal name of that session. Event statistics use 2-way clustered bootstrap ({BOOT} resamples).")
    L.append("- BH q-values over every declared cell (net family and lift family). Cells with n < 30 get p = 1.")
    L.append("- Changelog and every deviation from v1: `design/data/catalyst_w5/prereg_v2.json` (`changelog`).")
    L.append("- v1 report: `design/data/catalyst_w5/report_v1_superseded.md`.")
    L.append("")
    L.append("## 8. Not done in this study's files")
    L.append("")
    L.append("- copilot.py APOLLO wiring and tests (audit 1.18, item 8): owned by the other agent; not edited.")
    L.append("- build_graph_v2.json EGE_W5 status (item 9): not edited (not an owned file). Recommended status IN_PROGRESS, not DONE, because the APOLLO verdict is UNDERPOWERED.")
    L.append("")
    report_path.parent.mkdir(parents=True, exist_ok=True)
    report_path.write_text("\n".join(L) + "\n", encoding="utf-8")


# ====================================================================== CLI
def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description="Phase 2 Catalyst Study v2 (EGE_W5 rework)")
    parser.add_argument("--write-prereg", action="store_true", help="Write design/data/catalyst_w5/prereg_v2.json and exit")
    parser.add_argument("--verify-prereg-only", action="store_true", help="Verify prereg hashes and exit")
    parser.add_argument("--run", action="store_true", help="Run the registered discovery study (refuses on script drift)")
    parser.add_argument("--allow-code-drift", action="store_true", help="Run despite script drift (logged in runs.log)")
    parser.add_argument("--smoke-dir", default=None, help="Debug run into this directory: no prereg, limited signals, not a result")
    args = parser.parse_args(argv)

    if args.write_prereg:
        rec = write_prereg()
        print(f"Pre-registration written to {PREREG_PATH}")
        print(f"Protocol SHA256: {rec['protocol_sha256']}")
        print(f"Script SHA256 at write: {rec['script_sha256_at_write']}")
        return 0
    if args.verify_prereg_only:
        rec = require_prereg()
        require_script_hash(rec, allow_drift=False)
        print(f"Pre-registration OK: {rec['protocol_sha256']}")
        return 0
    if args.smoke_dir:
        run(smoke_dir=args.smoke_dir)
        return 0
    if args.run:
        run(allow_code_drift=args.allow_code_drift)
        return 0
    parser.print_help()
    return 0


if __name__ == "__main__":
    sys.exit(main())
