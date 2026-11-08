"""RB_LANES forward paper, per lane: design/data/lane_ledgers/<LANE>.jsonl and web/public/data/lane_ledgers.json.

Every row of a frozen pre-session decisions file (design/data/decisions/decisions_<session>.json) that was written BEFORE that
session's 09:15 IST cut-off becomes one ledger entry. A replay-written file, a late file and an unstamped file are excluded and
counted. Teacher rows (lane = TEACHER:setup_id) are carried the same way; they are attention-only and never ACT, but they still
deserve a forward ledger.

The ledger is append-only. An entry record is written once. Its outcome is a separate resolution record appended later, so a resolved
entry is never rewritten; a correction is another appended record (`type="correction"`). A::<lane> file name replaces the colon in a
teacher lane with `__` because Windows cannot hold `:` in a file name; every record keeps the true lane id.

Outcomes use the snipe ledger's own machinery: snipe_ledger.resolve_trade for the fill/exit rule (E1/E2/E3/E4 x time3/hold5/X5/...),
snipe_ledger.tier_costs through resolve_trade's liquidity_tier argument, and snipe_ledger._boot_ci for the date-bootstrap CI. No
second fill or cost implementation is used for the R numbers.

Matched controls: for every resolved entry, up to 5 non-flagged stocks (not on the ASM / ESM / GSM surveillance lists) with the same
liquidity tier and the same ADR band on the same date are drawn by a seeded shuffle (sha256 of lane|session|symbol|trigger), and
resolved with the same fill mode, exit rule and percentage risk. The summary reports the paired lift (entry net R minus the control
mean net R) and its CI. Control selection uses bars through the session before entry (no same-day outcome is seen).

Nightly entry point: run(asof, frames=...). refresh_all.py calls it after lanes. Stdlib + numpy + pandas-in-frames (read only)."""
from __future__ import annotations

import argparse
import datetime as dt
import glob
import hashlib
import json
import math
import os
import random
import re
import sys
from typing import Any, Dict, List, Optional, Sequence, Set, Tuple

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
WEB = os.path.dirname(HERE)
SAT = os.path.dirname(WEB)
if HERE not in sys.path:
    sys.path.insert(0, HERE)

import adr  # noqa: E402
import atomic_io  # noqa: E402
import lanes as LN  # noqa: E402
import snipe_ledger as SL  # noqa: E402
import stamps  # noqa: E402

LANE_LEDGERS_DIR = os.path.join(SAT, "design", "data", "lane_ledgers")
DECISIONS_DIR = os.path.join(SAT, "design", "data", "decisions")
SUMMARY_PATH = os.path.join(WEB, "public", "data", "lane_ledgers.json")
DECISIONS_JSON = os.path.join(WEB, "public", "data", "decisions.json")
SURVEILLANCE_PATH = os.path.join(SAT, "design", "data", "surveillance_asm_esm.json")

SCHEMA = "satmaps.lane_ledgers.v1"
RECORD_VERSION = 1
CONTROL_N = 5
IST = dt.timezone(dt.timedelta(hours=5, minutes=30))
PRE_OPEN = dt.time(9, 15)
TEACHER_PREFIXES = LN.TEACHER_LANE_PREFIXES
ADR_BAND_EDGES = (2.0, 4.0, 7.0)   # percent; a control must sit in the same band as the entry
FLAG_LISTS = ("ASM", "ESM", "GSM")


# ---------------------------------------------------------------- small helpers
def _num(x) -> bool:
    return isinstance(x, (int, float)) and not isinstance(x, bool) and math.isfinite(x)


def _finite(x) -> bool:
    try:
        return bool(np.isfinite(float(x)))
    except (TypeError, ValueError):
        return False


def _read_json(path: str) -> Optional[dict]:
    try:
        with open(path, encoding="utf-8") as fh:
            doc = json.load(fh)
    except (OSError, ValueError):
        return None
    return doc if isinstance(doc, dict) else None


def _read_jsonl(path: str) -> List[dict]:
    if not os.path.exists(path):
        return []
    out = []
    with open(path, encoding="utf-8") as fh:
        for n, line in enumerate(fh, 1):
            line = line.strip()
            if not line:
                continue
            try:
                out.append(json.loads(line))
            except ValueError as e:
                raise ValueError(f"{path}:{n}: corrupt ledger line ({e})") from e
    return out


def _append_records(path: str, records: List[dict]) -> int:
    """Append records without touching a byte already in the file. The whole file is rewritten atomically only so a crash cannot
    leave a half line; every existing line is copied verbatim."""
    if not records:
        return 0
    old = ""
    if os.path.exists(path):
        with open(path, encoding="utf-8", newline="") as fh:
            old = fh.read()
    if old and not old.endswith("\n"):
        old += "\n"
    add = "".join(json.dumps(r, ensure_ascii=False, separators=(",", ":")) + "\n" for r in records)
    atomic_io.write_text_atomic(path, old + add)
    return len(records)


def _write_summary(path: str, doc: dict) -> None:
    atomic_io.write_text_atomic(path, json.dumps(doc, ensure_ascii=False, indent=1) + "\n")


def _now_ist(now: Optional[dt.datetime] = None) -> dt.datetime:
    if now is None:
        return dt.datetime.now(IST)
    return now.replace(tzinfo=IST) if now.tzinfo is None else now.astimezone(IST)


def _parse_ts(value) -> Optional[dt.datetime]:
    if not isinstance(value, str) or not value.strip():
        return None
    try:
        d = dt.datetime.fromisoformat(value.strip().replace("Z", "+00:00"))
    except ValueError:
        return None
    return d.replace(tzinfo=IST) if d.tzinfo is None else d.astimezone(IST)


def safe_lane(lane: str) -> str:
    """A lane id as a file name. Teacher lanes carry ':' (TEACHER:setup), which Windows forbids, so it becomes '__'."""
    out = str(lane)
    for ch in ':\\/*?"<>|':
        out = out.replace(ch, "_")
    return out


def ledger_path(lane: str, directory: Optional[str] = None) -> str:
    return os.path.join(directory or LANE_LEDGERS_DIR, safe_lane(lane) + ".jsonl")


# ---------------------------------------------------------------- frozen decisions -> entries
def _decisions_files(directory: str) -> List[str]:
    return sorted(glob.glob(os.path.join(directory, "decisions_20[0-9][0-9]-[0-9][0-9]-[0-9][0-9].json")))


def _index_by_file(directory: str) -> Dict[str, dict]:
    out = {}
    for rec in _read_jsonl(os.path.join(directory, LN.INDEX_NAME)):
        if isinstance(rec, dict) and rec.get("file"):
            out[str(rec["file"])] = rec
    return out


def _next_trading_day(day: dt.date) -> dt.date:
    day += dt.timedelta(days=1)
    while not stamps.is_trading_day(day):
        day += dt.timedelta(days=1)
    return day


def _missing_decision_sessions(present: Set[str], asof: Optional[str]) -> List[str]:
    """Trading sessions with no frozen decisions file, from the first frozen session through the next session the nightly should
    have frozen (the session after `asof`). A day lost to a failed nightly is listed instead of disappearing (UX-P0, 2026-11-05)."""
    if not present:
        return []
    start = dt.date.fromisoformat(min(present))
    end = dt.date.fromisoformat(max(present))
    if asof:
        nxt = _next_trading_day(dt.date.fromisoformat(str(asof)[:10]))
        if nxt > end:
            end = nxt
    missing = []
    day = start
    while day <= end:
        iso = day.isoformat()
        if stamps.is_trading_day(day) and iso not in present:
            missing.append(iso)
        day += dt.timedelta(days=1)
    return missing


def classify_frozen(doc: dict, filename: str, index: Optional[dict] = None) -> Tuple[Optional[str], str]:
    """(session, reason). reason is 'ok', 'replay', 'late', 'unverified' or 'bad_session'. Only 'ok' qualifies."""
    if not isinstance(doc, dict):
        return None, "unverified"
    session = doc.get("session")
    if not isinstance(session, str) or not re.match(r"20\d\d-\d\d-\d\d$", session[:10]):
        m = re.match(r"decisions_(20\d\d-\d\d-\d\d)\.json$", os.path.basename(filename))
        session = m.group(1) if m else None
    if not session:
        return None, "bad_session"
    session = session[:10]
    if doc.get("replay") is True or (index or {}).get("replay") is True:
        return session, "replay"
    written = (_parse_ts(doc.get("generated_at")) or _parse_ts(doc.get("generated"))
               or _parse_ts((index or {}).get("written_at")))
    if written is None:
        return session, "unverified"
    cutoff = dt.datetime.combine(dt.date.fromisoformat(session), PRE_OPEN, tzinfo=IST)
    if written >= cutoff:
        return session, "late"
    return session, "ok"


def _entry_from_row(session: str, row: dict, source_file: str, frozen_at: Optional[str],
                    doc_regime: Any) -> Tuple[Optional[dict], Optional[str]]:
    lane = row.get("lane")
    symbol = row.get("symbol")
    if not lane or not symbol:
        return None, "no lane or symbol"
    entry, stop = row.get("entry"), row.get("stop")
    resolvable = bool(_num(entry) and _num(stop) and stop < entry)
    invalid_reason = None if resolvable else "entry/stop missing or the stop is not under the entry"
    kind = row.get("kind") or ("teacher" if str(lane).startswith(TEACHER_PREFIXES) else "setup")
    cfg = LN.SURVIVING_LANES.get(lane)
    entry_mode = row.get("entry_mode") or ("E1" if kind == "teacher" else (cfg.entry_mode if cfg else "E2"))
    exit_rule = row.get("exit_rule") or ("X5" if kind == "teacher" else (cfg.exit_rule if cfg else "time3"))
    exit_policy = row.get("exit_policy") or exit_rule
    size_mult = row.get("size_mult")
    row_id = row.get("row_id") or f"{session}|security:{symbol}|{lane}"
    return dict(
        v=RECORD_VERSION, type="entry", state="OPEN", entry_id=f"{session}|{symbol}|{lane}",
        lane=lane, kind=kind, row_id=row_id, session=session, symbol=str(symbol),
        version=row.get("version") or (cfg.version if cfg else lane),
        setup=row.get("setup") or (str(lane).split(":", 1)[1] if kind == "teacher" and ":" in str(lane) else lane),
        teacher=row.get("teacher") or (str(lane).split(":", 1)[0] if kind == "teacher" and ":" in str(lane) else None),
        entry_rule=entry_mode, trigger=float(entry) if _num(entry) else None, stop=float(stop) if _num(stop) else None,
        resolvable=resolvable, invalid_reason=invalid_reason,
        exit_rule=exit_rule, exit_policy=exit_policy,
        sizing="PILOT" if (_num(size_mult) and size_mult > 0) else "attention-only",
        size_mult=size_mult if _num(size_mult) else 0.0,
        status=row.get("status"), liquidity_tier=row.get("liquidity_tier") or SL.liquidity_tier_cr(None),
        horizon=row.get("horizon"), router_state=row.get("router_state") if row.get("router_state") is not None else doc_regime,
        frozen_at=frozen_at, source_file=os.path.basename(source_file),
    ), None


def collect_entries(directory: Optional[str] = None, asof: Optional[str] = None) -> Tuple[List[dict], dict]:
    """(unique entries, backfill report) from every frozen decisions file that qualifies. No files are written.
    `missing_sessions` lists trading sessions with no decisions file at all, so a lost nightly is visible in lane_ledgers.json."""
    directory = directory or DECISIONS_DIR
    idx = _index_by_file(directory)
    report = dict(files_total=0, files_qualified=0, files_late=0, files_replay=0, files_unverified=0,
                  files_bad_session=0, sessions=[], missing_sessions=[], entries=0, rows_seen=0, skipped_invalid=0, unresolvable=0,
                  per_lane={}, excluded=[])
    seen: Dict[str, dict] = {}
    sessions: Set[str] = set()
    present: Set[str] = set()
    per_lane: Dict[str, dict] = {}
    for path in _decisions_files(directory):
        report["files_total"] += 1
        fname = os.path.basename(path)
        m = re.match(r"decisions_(20\d\d-\d\d-\d\d)\.json$", fname)
        if m:
            present.add(m.group(1))
        doc = _read_json(path)
        session, why = classify_frozen(doc or {}, fname, idx.get(fname))
        if why != "ok":
            report["files_replay" if why == "replay" else "files_late" if why == "late" else
                   "files_bad_session" if why == "bad_session" else "files_unverified"] += 1
            report["excluded"].append(dict(file=fname, session=session, reason=why))
            continue
        report["files_qualified"] += 1
        sessions.add(session)
        frozen_at = (doc.get("generated_at") or doc.get("generated") or (idx.get(fname) or {}).get("written_at"))
        for row in doc.get("rows") or []:
            if not isinstance(row, dict):
                continue
            report["rows_seen"] += 1
            entry, err = _entry_from_row(session, row, fname, frozen_at, doc.get("regime"))
            if entry is None:
                report["skipped_invalid"] += 1
                continue
            if entry["entry_id"] in seen:
                continue
            if not entry.get("resolvable", True):
                report["unresolvable"] += 1
            seen[entry["entry_id"]] = entry
            blk = per_lane.setdefault(entry["lane"], dict(kind=entry["kind"], sessions=set(), entries=0))
            blk["sessions"].add(session)
            blk["entries"] += 1
    report["sessions"] = sorted(sessions)
    report["missing_sessions"] = _missing_decision_sessions(present, asof)
    report["entries"] = len(seen)
    for lane, blk in per_lane.items():
        blk["sessions"] = len(blk["sessions"])
    report["per_lane"] = dict(sorted(per_lane.items()))
    return list(seen.values()), report


def ingest(entries: List[dict], lane_dir: Optional[str] = None) -> int:
    """Append entries whose entry_id is not in their lane file yet. Idempotent; never rewrites an existing line."""
    by_lane: Dict[str, List[dict]] = {}
    for e in entries:
        by_lane.setdefault(e["lane"], []).append(e)
    added = 0
    for lane, rows in sorted(by_lane.items()):
        path = ledger_path(lane, lane_dir)
        have = {r.get("entry_id") for r in _read_jsonl(path) if r.get("type") == "entry"}
        new = [r for r in rows if r["entry_id"] not in have]
        added += _append_records(path, new)
    return added


# ---------------------------------------------------------------- controls
def _adr_band(pct: Optional[float]) -> Optional[str]:
    if pct is None or not _finite(pct):
        return None
    lo, mid, hi = ADR_BAND_EDGES
    if pct < lo:
        return f"lt{lo:g}"
    if pct < mid:
        return f"{lo:g}to{mid:g}"
    if pct < hi:
        return f"{mid:g}to{hi:g}"
    return f"ge{hi:g}"


def _adr_at(ctx: dict, j: Optional[int], prev: int) -> Optional[float]:
    if j is None or prev < 0:
        return None
    key = (prev, j)
    if key in ctx["adr_cache"]:
        return ctx["adr_cache"][key]
    A = ctx["A"]
    try:
        val = adr.adr20_pct(A["high"][: prev + 1, j], A["low"][: prev + 1, j], A["close"][: prev + 1, j],
                            A["open"][: prev + 1, j] if "open" in A else None)
    except Exception:  # noqa: BLE001  an ADR band is a matching filter, never a reason to fail a trade
        val = None
    ctx["adr_cache"][key] = val
    return val


def _control_seed(entry: dict) -> int:
    raw = f"{entry['lane']}|{entry['session']}|{entry['symbol']}|{entry.get('trigger')}"
    return int.from_bytes(hashlib.sha256(raw.encode("utf-8")).digest()[:8], "big")


def _select_controls(entry: dict, ctx: dict, i: int, tier: str, band: str, flags: Set[str]) -> List[str]:
    """Up to CONTROL_N non-flagged symbols with the same liquidity tier and ADR band, chosen by the entry's seeded shuffle.
    All inputs are bars through i-1 (the session before entry); the entry session's own move is never used."""
    prev = i - 1
    if prev < 0 or ctx.get("turnover") is None:
        return []
    A, T = ctx["A"], ctx["turnover"]
    med = np.nanmedian(T[max(0, prev - 19): prev + 1, :], axis=0)
    candidates = []
    for sym, j in ctx["cols"].items():
        if sym == str(entry["symbol"]) or sym.upper() in flags:
            continue
        if not _finite(A["close"][prev, j]) or A["close"][prev, j] <= 0:
            continue
        if "open" not in A or not _finite(A["open"][i, j]):
            continue
        t = SL.liquidity_tier_cr(float(med[j]) / 100.0) if _finite(med[j]) else SL.liquidity_tier_cr(None)
        if t != tier:
            continue
        if _adr_band(_adr_at(ctx, j, prev)) != band:
            continue
        candidates.append(sym)
    candidates.sort()
    random.Random(_control_seed(entry)).shuffle(candidates)
    return candidates[:CONTROL_N]


def load_flags(path: Optional[str] = None) -> Set[str]:
    """Every symbol on any surveillance list (ASM / ESM / GSM). A missing or unreadable file is an empty set; the summary says so."""
    doc = _read_json(path or SURVEILLANCE_PATH)
    if not doc:
        return set()
    lists = doc.get("lists") if isinstance(doc.get("lists"), dict) else {}
    out: Set[str] = set()
    for name in FLAG_LISTS:
        for sym in lists.get(name) or []:
            out.add(str(sym).strip().upper())
    return out


# ---------------------------------------------------------------- resolution
def _fill_details(entry: float, stop: float, hi, lo, cl, op, mode: str):
    """(filled, fill_price, risk) mirroring snipe_ledger.resolve_trade's fill block, or (False, None, None)."""
    if mode in ("buy_stop", "E1"):
        if len(hi) < 1 or not _finite(hi[0]) or float(hi[0]) < entry:
            return False, None, None
        o1 = float(op[0]) if (op is not None and len(op) > 0 and _finite(op[0])) else entry
        fill = max(entry, o1)
        risk = fill - stop
        return (True, fill, risk) if risk > 0 else (False, None, None)
    if mode in ("next_open", "E2"):
        if op is None or len(op) < 1 or not _finite(op[0]):
            return False, None, None
        o1 = float(op[0])
        orig = entry - stop
        if orig <= 0:
            return False, None, None
        if o1 <= stop:
            return True, o1, orig
        risk = max(o1 - stop, orig)
        return (True, o1, risk) if risk > 0 else (False, None, None)
    if mode in ("limit", "E3"):
        if len(lo) < 1 or not _finite(lo[0]):
            return False, None, None
        l1 = float(lo[0])
        h1 = float(hi[0]) if (hi is not None and len(hi) > 0 and _finite(hi[0])) else l1
        if h1 == l1:
            return False, None, None
        o1 = float(op[0]) if (op is not None and len(op) > 0 and _finite(op[0])) else entry
        if not ((o1 < entry) or (l1 <= entry - 0.05 + 1e-9)):
            return False, None, None
        orig = entry - stop
        if orig <= 0:
            return False, None, None
        if o1 <= stop:
            return True, o1, orig
        return True, min(entry, o1), orig
    risk = entry - stop
    return (True, entry, risk) if risk > 0 else (False, None, None)


def _mae_mfe(hi, lo, day: int, fill: float, risk: float) -> Tuple[Optional[float], Optional[float]]:
    if not (risk and risk > 0 and day >= 1):
        return None, None
    h = np.asarray(hi[:day], dtype="float64")
    l = np.asarray(lo[:day], dtype="float64")
    mfe = np.nanmax((h - fill) / risk) if np.isfinite(h).any() else None
    mae = np.nanmin((l - fill) / risk) if np.isfinite(l).any() else None
    return (round(float(mae), 4) if mae is not None and np.isfinite(mae) else None,
            round(float(mfe), 4) if mfe is not None and np.isfinite(mfe) else None)


def _resolution(entry: dict, asof: str, now: str, **out) -> dict:
    rec = dict(v=RECORD_VERSION, type="resolution", entry_id=entry["entry_id"], lane=entry["lane"], kind=entry["kind"],
               row_id=entry.get("row_id"), session=entry["session"], symbol=entry["symbol"], resolved_asof=asof,
               resolver="snipe_ledger.resolve_trade", created_at=now, controls=[], liftR=None, control_mean_netR=None)
    rec.update(out)
    return rec


def _control_outcomes(entry: dict, ctx: dict, i: int, window: int, tier: str, band: str) -> List[dict]:
    if i < 1 or ctx.get("turnover") is None:
        return []
    A = ctx["A"]
    j0 = ctx["cols"].get(str(entry["symbol"]))
    ref0 = A["close"][i - 1, j0] if j0 is not None else None
    if ref0 is None or not _finite(ref0) or ref0 <= 0:
        return []
    trigger = entry.get("trigger") if _finite(entry.get("trigger")) else entry.get("entry")
    if not _finite(trigger) or not _finite(entry.get("stop")) or trigger <= entry["stop"]:
        return []
    ref_pct = float(trigger) / float(ref0) - 1.0
    risk_pct = (float(trigger) - float(entry["stop"])) / float(trigger)
    if risk_pct <= 0:
        return []
    picked = _select_controls(entry, ctx, i, tier, band, ctx["flags"])
    out = []
    for sym in picked:
        j = ctx["cols"][sym]
        ref = A["close"][i - 1, j]
        if not _finite(ref) or ref <= 0:
            continue
        c_entry = float(ref) * (1.0 + ref_pct)
        c_stop = c_entry * (1.0 - risk_pct)
        if not (c_entry > c_stop > 0):
            continue
        sl = slice(i, i + window)
        hi, lo, cl = A["high"][sl, j], A["low"][sl, j], A["close"][sl, j]
        op = A["open"][sl, j] if "open" in A else None
        res = SL.resolve_trade(c_entry, c_stop, hi, lo, cl, rule=entry["exit_rule"], fill_mode=entry["entry_rule"],
                               op=op, liquidity_tier=tier)
        base = dict(symbol=sym, liquidity_tier=tier, adr_band=band, entry=round(c_entry, 4), stop=round(c_stop, 4))
        if res is None:
            continue
        if "void" in res:
            base.update(filled=False, state=("NOT_FILLED" if res["void"] == "not filled" else "VOID"), reason=res["void"], netR=None)
            out.append(base)
            continue
        filled, fill, risk = _fill_details(c_entry, c_stop, hi, lo, cl, op, entry["entry_rule"])
        if not filled:
            continue
        day = int(res["day"])
        mae, mfe = _mae_mfe(hi, lo, day, fill, risk)
        base.update(filled=True, state="RESOLVED", fill_price=round(float(fill), 4), exit=res["exit"],
                    exit_session=ctx["ix"][i + day - 1], day=day, days_held=day, price=res["price"],
                    grossR=res["grossR"], costR=res["costR"], netR=res["netR"], maeR=mae, mfeR=mfe, reason=None)
        out.append(base)
    return out


def resolve_entry(entry: dict, ctx: dict, now: str) -> Optional[dict]:
    if not entry.get("resolvable", True):
        return _resolution(entry, ctx["asof"], now, state="UNRESOLVABLE", filled=False,
                           reason=entry.get("invalid_reason") or "no usable entry/stop", controls=[],
                           liftR=None, control_mean_netR=None)
    i = ctx["pos"].get(entry["session"])
    if i is None:
        return None
    window = 10 if entry["exit_rule"] in LN.EXTENDED_RULES else SL.MAX_HOLD
    if len(ctx["ix"]) - i < window:
        return None
    j = ctx["cols"].get(str(entry["symbol"]))
    if j is None:
        if len(ctx["ix"]) - i >= window + SL.VOID_AFTER:
            return _resolution(entry, ctx["asof"], now, state="VOID", filled=False, reason="symbol not in the price data",
                               controls=[], liftR=None, control_mean_netR=None)
        return None
    sl = slice(i, i + window)
    A = ctx["A"]
    hi, lo, cl = A["high"][sl, j], A["low"][sl, j], A["close"][sl, j]
    op = A["open"][sl, j] if "open" in A else None
    res = SL.resolve_trade(float(entry["trigger"]), float(entry["stop"]), hi, lo, cl, rule=entry["exit_rule"],
                           fill_mode=entry["entry_rule"], op=op, liquidity_tier=entry.get("liquidity_tier"))
    if res is None:
        return None
    if "void" in res:
        state = "NOT_FILLED" if res["void"] == "not filled" else "VOID"
        return _resolution(entry, ctx["asof"], now, state=state, filled=False, reason=res["void"], day=res.get("day"),
                           controls=[], liftR=None, control_mean_netR=None)
    filled, fill, risk = _fill_details(float(entry["trigger"]), float(entry["stop"]), hi, lo, cl, op, entry["entry_rule"])
    if not filled or not risk or risk <= 0:
        return _resolution(entry, ctx["asof"], now, state="VOID", filled=False, reason="fill could not be priced",
                           day=res.get("day"), controls=[], liftR=None, control_mean_netR=None)
    day = int(res["day"])
    mae, mfe = _mae_mfe(hi, lo, day, fill, risk)
    tier = entry.get("liquidity_tier") or SL.liquidity_tier_cr(None)
    band = _adr_band(_adr_at(ctx, j, i - 1))
    controls = _control_outcomes(entry, ctx, i, window, tier, band) if band is not None else []
    control_net = [c["netR"] for c in controls if c.get("filled") and _num(c.get("netR"))]
    control_mean = round(float(np.mean(control_net)), 4) if control_net else None
    lift = round(float(res["netR"]) - control_mean, 4) if control_mean is not None else None
    return _resolution(entry, ctx["asof"], now, state="RESOLVED", filled=True, fill_price=round(float(fill), 4),
                       fill_session=ctx["ix"][i], exit=res["exit"], exit_session=ctx["ix"][i + day - 1], day=day,
                       days_held=day, price=res["price"], grossR=res["grossR"], costR=res["costR"], netR=res["netR"],
                       maeR=mae, mfeR=mfe, controls=controls, control_mean_netR=control_mean, liftR=lift, reason=None)


def _frame_context(frames, asof: str, flags: Set[str], asof_cutoff: bool = True) -> dict:
    C = frames["close"]
    ix = [str(d)[:10] for d in C.index]
    if asof_cutoff:
        ix = [d for d in ix if d <= asof]
    cols = {str(s): j for j, s in enumerate(C.columns)}
    A = {k: frames[k].to_numpy(dtype="float64")[: len(ix)] for k in ("open", "high", "low", "close") if k in frames}
    T = frames.get("turnover_lacs", frames.get("turn"))
    T = T.to_numpy(dtype="float64")[: len(ix)] if T is not None else None
    return dict(asof=asof, ix=ix, pos={d: i for i, d in enumerate(ix)}, cols=cols, A=A, turnover=T,
                flags={str(x).upper() for x in flags}, adr_cache={})


def resolve_all(asof: str, frames, lane_dir: Optional[str] = None, flags: Optional[Set[str]] = None,
                now: Optional[str] = None) -> dict:
    """Append a resolution to every entry whose bar window is complete at `asof`. Resolved entries are never re-resolved."""
    if frames is None:
        entries, _ = collect_entries()
        return dict(resolved=0, voided=0, not_filled=0, unresolvable=0, open=len(entries), skipped="no price frames supplied")
    ctx = _frame_context(frames, asof, flags if flags is not None else load_flags())
    now = now or _now_ist().isoformat(timespec="seconds")
    resolved = voided = not_filled = unresolvable = 0
    open_count = 0
    for path in sorted(glob.glob(os.path.join(lane_dir or LANE_LEDGERS_DIR, "*.jsonl"))):
        recs = _read_jsonl(path)
        entries = {r["entry_id"]: r for r in recs if r.get("type") == "entry"}
        done = {r.get("entry_id") for r in recs if r.get("type") in ("resolution", "correction")}
        new = []
        for eid, entry in entries.items():
            if eid in done:
                continue
            rec = resolve_entry(entry, ctx, now)
            if rec is None:
                open_count += 1
                continue
            new.append(rec)
            if rec.get("state") == "VOID":
                voided += 1
            elif rec.get("state") == "NOT_FILLED":
                not_filled += 1
            elif rec.get("state") == "UNRESOLVABLE":
                unresolvable += 1
            elif rec.get("filled"):
                resolved += 1
        _append_records(path, new)
    return dict(resolved=resolved, voided=voided, not_filled=not_filled, unresolvable=unresolvable, open=open_count)


def append_note(lane: str, asof: str, reason: str, lane_dir: Optional[str] = None,
                now: Optional[str] = None, **fields) -> str:
    """Append one lane-level correction note without touching a single existing byte. Use for a documented data repair that
    applies to a whole lane (e.g. rows frozen without a plan); it is never an outcome overwrite and never matches an entry_id."""
    entry_id = f"NOTE|{lane}|{asof}"
    rec = dict(v=RECORD_VERSION, type="correction", entry_id=entry_id, lane=lane,
               kind="setup" if lane in LN.SURVIVING_LANES else "teacher", row_id=None, session=None, symbol=None,
               resolved_asof=asof, resolver="manual correction", state="NOTE", correction_reason=reason,
               created_at=now or _now_ist().isoformat(timespec="seconds"))
    rec.update(fields)
    path = ledger_path(lane, lane_dir)
    _append_records(path, [rec])
    return path


def append_correction(entry_id: str, lane: str, asof: str, outcome: dict, reason: str,
                      lane_dir: Optional[str] = None, now: Optional[str] = None) -> str:
    """Append a correction row for a resolved entry. The original entry and resolution stay byte-identical; the summary uses the
    latest correction. Use only when the first outcome was wrong (a data repair), never to overwrite a loss."""
    path = ledger_path(lane, lane_dir)
    recs = _read_jsonl(path)
    entry = next((r for r in recs if r.get("type") == "entry" and r.get("entry_id") == entry_id), None)
    if entry is None:
        raise KeyError(f"{entry_id}: no such entry in {path}")
    rec = dict(v=RECORD_VERSION, type="correction", entry_id=entry_id, lane=lane, kind=entry.get("kind"),
               row_id=entry.get("row_id"), session=entry.get("session"), symbol=entry.get("symbol"),
               resolved_asof=asof, resolver="manual correction", correction_reason=reason,
               created_at=now or _now_ist().isoformat(timespec="seconds"))
    rec.update(outcome)
    _append_records(path, [rec])
    return path


# ---------------------------------------------------------------- summary
def _stats(rows: List[dict], value_key: str = "netR") -> dict:
    vals = [float(r[value_key]) for r in rows if _num(r.get(value_key))]
    sessions = [r.get("session") for r in rows if _num(r.get(value_key))]
    if not vals:
        return dict(n=0, meanR=None, medianR=None, winPct=None, ci95=None)
    try:
        ci = SL._boot_ci(vals, sessions) if len(vals) >= 5 and len(set(sessions)) >= 3 else None
    except Exception:  # noqa: BLE001  the CI is a reporting aid, never a reason to fail the ledger step
        ci = None
    return dict(n=len(vals), meanR=round(float(np.mean(vals)), 4), medianR=round(float(np.median(vals)), 4),
                winPct=round(100.0 * float(np.mean([v > 0 for v in vals])), 1), ci95=ci)


def _blocks(lane_dir: Optional[str] = None) -> Tuple[Dict[str, dict], Dict[str, dict], Dict[str, str]]:
    entries: Dict[str, Dict[str, dict]] = {}
    resolutions: Dict[str, Dict[str, dict]] = {}
    files: Dict[str, str] = {}
    for path in sorted(glob.glob(os.path.join(lane_dir or LANE_LEDGERS_DIR, "*.jsonl"))):
        for rec in _read_jsonl(path):
            lane = rec.get("lane")
            if not lane:
                continue
            if rec.get("type") == "entry":
                entries.setdefault(lane, {})[rec["entry_id"]] = rec
                files.setdefault(lane, path)
            elif rec.get("type") in ("resolution", "correction"):
                resolutions.setdefault(lane, {})[rec["entry_id"]] = rec
                files.setdefault(lane, path)
    return entries, resolutions, files


def _teacher_lanes_from_decisions(path: Optional[str] = None) -> Set[str]:
    doc = _read_json(path or DECISIONS_JSON) or {}
    return {str(r.get("lane")) for r in (doc.get("rows") or [])
            if isinstance(r, dict) and str(r.get("lane") or "").startswith(TEACHER_PREFIXES)}


def _mood_by_lane(entries: Dict[str, dict], res: Dict[str, dict], cal: Optional[dict]) -> dict:
    """byMood for one lane (DATA_BY_MOOD 2026-11-08). A fill counts in the mood of its ENTRY session. Each cell: n, mean_r, ci95,
    last40, insufficient (n < 20). UNASSIGNED = entry session with no mood. Fills only (filled and netR numeric)."""
    import mood_calendar as MC
    fills = []
    for eid, r in res.items():
        e = entries.get(eid)
        if e is None or not (r.get("filled") and _num(r.get("netR"))): continue
        fills.append(dict(session=e["session"], netR=float(r["netR"])))
    fills.sort(key=lambda x: (x["session"], x["netR"]))
    out = {}
    for m in MC.MOODS + ("ALL", "UNASSIGNED"):
        rows = [f for f in fills if m == "ALL" or (MC.mood_for(cal, f["session"]) is None if m == "UNASSIGNED"
                                                   else MC.mood_for(cal, f["session"]) == m)]
        st = _stats(rows)
        out[m] = dict(n=st["n"], mean_r=st["meanR"], ci95=st["ci95"], winPct=st["winPct"],
                      last40=_stats(rows[-40:]), insufficient=st["n"] < MC.MIN_N)
    return out


def summarize(asof: Optional[str] = None, lane_dir: Optional[str] = None, decisions_json: Optional[str] = None,
              backfill: Optional[dict] = None, calendar: Optional[dict] = None) -> dict:
    """The per-lane summary LAB reads. A lane with no ledger yet is present with n_frozen=0 and note "no lane ledger yet"."""
    import mood_calendar as MC
    cal = MC.load() if calendar is None else calendar
    entries_by_lane, res_by_lane, files = _blocks(lane_dir)
    report = backfill if backfill is not None else collect_entries(asof=asof)[1]
    lanes: Dict[str, dict] = {}
    order = list(LN.SURVIVING_LANES) + sorted(_teacher_lanes_from_decisions(decisions_json))
    order += sorted(set(entries_by_lane) - set(order))
    seen = set()
    for lane in order:
        if lane in seen:
            continue
        seen.add(lane)
        entries = entries_by_lane.get(lane, {})
        res = {eid: r for eid, r in res_by_lane.get(lane, {}).items() if eid in entries}
        final = list(res.values())
        filled = [r for r in final if r.get("filled") and _num(r.get("netR"))]
        lifts = [r for r in final if _num(r.get("liftR"))]
        n_open = sum(1 for eid in entries if eid not in res)
        n_unresolvable = sum(1 for r in final if r.get("state") == "UNRESOLVABLE")
        sessions = sorted({e["session"] for e in entries.values()}) if entries else []
        kind = (next(iter(entries.values()))["kind"] if entries else
                ("teacher" if str(lane).startswith(TEACHER_PREFIXES) else "setup"))
        if not entries:
            note = "no lane ledger yet"
        elif not filled:
            note = f"{len(entries)} frozen, {n_open} open, {n_unresolvable} unresolvable; no resolved fills yet"
        else:
            note = f"{len(entries)} frozen, {len(filled)} filled, {n_open} open; lift vs matched controls"
        blk = dict(lane=lane, kind=kind, n_frozen=len(entries), n_filled=len(filled), n_resolved=len(final),
                   n_open=n_open, n_void=sum(1 for r in final if r.get("state") == "VOID"),
                   n_unresolvable=n_unresolvable,
                   n_not_filled=sum(1 for r in final if r.get("state") == "NOT_FILLED"),
                   net_r=_stats(filled), lift=dict(_stats(lifts, "liftR"), control_n=CONTROL_N),
                   first_session=sessions[0] if sessions else None, last_session=sessions[-1] if sessions else None,
                   sizing=dict(pilot=sum(1 for e in entries.values() if e.get("sizing") == "PILOT"),
                               attention_only=sum(1 for e in entries.values() if e.get("sizing") != "PILOT")),
                   router_states={str(e.get("router_state")): sum(1 for x in entries.values() if str(x.get("router_state")) == str(e.get("router_state")))
                                  for e in entries.values() if e.get("router_state") is not None},
                   source_file=(os.path.relpath(files[lane], SAT).replace("\\", "/") if lane in files else None),
                   note=note)
        # DATA_BY_MOOD 2026-11-08: the lane's resolved fills by the mood of each entry's session (mood_calendar.json).
        blk["byMood"] = _mood_by_lane(entries, res_by_lane.get(lane, {}), cal)
        lanes[lane] = blk
    return dict(
        schema=SCHEMA, asof=asof, generated=_now_ist().isoformat(timespec="seconds"),
        definition=("Forward paper per lane. One entry per frozen pre-session decision row written before that session's 09:15 IST "
                    "cut-off; outcomes resolved with snipe_ledger.resolve_trade (E1/E2/E3/E4 fill, the lane's exit rule, tier costs). "
                    "Open entries stay OPEN until their full bar window exists. A resolved entry is never rewritten; a correction is "
                    "an appended row. Lift is the paired entry net R minus the mean net R of up to 5 same-date, same-liquidity-tier, "
                    "same-ADR-band, non-flagged, seeded-random controls resolved with the same mechanics."),
        controls=dict(n=CONTROL_N, seed="sha256(lane|session|symbol|trigger)", flags="ASM / ESM / GSM lists",
                      adr_bands=list(ADR_BAND_EDGES), note="Control flags are the current surveillance file; no point-in-time flag history exists."),
        missing_decision_sessions=report.get("missing_sessions", []),
        backfill=report, lanes=lanes)


def run(asof: str, frames=None, lane_dir: Optional[str] = None, decisions_dir: Optional[str] = None,
        summary_path: Optional[str] = None, decisions_json: Optional[str] = None, flags: Optional[Set[str]] = None,
        surveillance_path: Optional[str] = None, now: Optional[dt.datetime] = None) -> dict:
    """Nightly: collect every qualifying frozen decisions file, append new entries, resolve what the bars can resolve, write the
    summary atomically. Idempotent. `asof` is the last session whose bars may be used (the nightly's E, not the frozen next session)."""
    entries, report = collect_entries(decisions_dir, asof=asof)
    added = ingest(entries, lane_dir)
    res = resolve_all(asof, frames, lane_dir, flags=flags if flags is not None else load_flags(surveillance_path))
    summary = summarize(asof, lane_dir, decisions_json, backfill=report)
    _write_summary(summary_path or SUMMARY_PATH, summary)
    return dict(asof=asof, entries=len(entries), entries_added=added, resolved=res.get("resolved", 0),
                voided=res.get("voided", 0), not_filled=res.get("not_filled", 0),
                unresolvable=res.get("unresolvable", 0), open=res.get("open", 0),
                sessions=report.get("sessions", []), per_lane=report.get("per_lane", {}),
                excluded=report.get("excluded", []), summary=summary_path or SUMMARY_PATH)


# ---------------------------------------------------------------- CLI
def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description="Per-lane forward paper ledger (RB_LANES)")
    ap.add_argument("--asof", help="last session whose bars may be used (default: the last bar in the price store)")
    ap.add_argument("--no-resolve", action="store_true", help="collect and summarise only")
    ap.add_argument("--lane-dir", default=None)
    ap.add_argument("--summary", default=None)
    a = ap.parse_args(argv)
    import regime as RGM
    frames = RGM.load_frames(a.asof, sessions=60, refresh=False)
    asof = a.asof or str(frames["close"].index[-1])[:10]
    res = run(asof, frames=None if a.no_resolve else frames, lane_dir=a.lane_dir, summary_path=a.summary)
    print(json.dumps({k: v for k, v in res.items() if k not in ("per_lane", "excluded")}, ensure_ascii=False))
    print(json.dumps(dict(per_lane=res["per_lane"], excluded=res["excluded"]), ensure_ascii=False))
    return 0


if __name__ == "__main__":
    sys.exit(main())
