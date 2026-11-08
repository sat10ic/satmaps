"""RB_LANES: Versioned shadow trading lanes for surviving / best-evidence families.

Registers surviving or best-evidence families (F17_LEADER_N10, F11_INSIDER, F12_DEALS, WASHOUT, EP)
as versioned shadow lanes (EXPERIMENTAL / HISTORICALLY_STUDIED) with:
1. Frozen pre-session decisions: decisions_<session>.json, written ONCE (an existing file is refused), before 09:15 IST of that session
   (a later write needs replay=True, which is recorded). A sha256 line per file goes to lanes_index.jsonl (append-only).
2. Forward paper ledger (lanes_ledger.jsonl) keyed (session, symbol, lane, version). Outcomes resolve in later sessions with
   snipe_ledger.resolve_trade (the same fill and exit rules as the snipe ledger, from the lane's entry_mode and exit_rule).
3. Registry gate: no lane lights ACT, and no lane sizes above 0, before registry.can_promote passes for that lane x cell.
4. Auto-demotion: rolling 20-trade net R < -0.25R on the forward ledger demotes the lane to DEMOTED / CONTRADICTED.

Nightly entry point: run(session, frames=...). refresh_all.py is not edited here; its owner adds the call.
Stdlib plus numpy (through snipe_ledger).
"""
from __future__ import annotations

import datetime as dt
import hashlib
import json
import math
import os
import sys
from dataclasses import dataclass
from typing import Any, Dict, List, Optional, Tuple

HERE = os.path.dirname(os.path.abspath(__file__))
WEB = os.path.dirname(HERE)
SAT = os.path.dirname(WEB)
if HERE not in sys.path:
    sys.path.insert(0, HERE)

import registry as RG  # noqa: E402
import snipe_ledger as SL  # noqa: E402

DECISIONS_DIR = os.path.join(SAT, "design", "data", "decisions")
LEDGER_PATH = os.path.join(DECISIONS_DIR, "lanes_ledger.jsonl")
INDEX_NAME = "lanes_index.jsonl"
DECISIONS_JSON = os.path.join(WEB, "public", "data", "decisions.json")
IST = dt.timezone(dt.timedelta(hours=5, minutes=30))
PRE_OPEN = dt.time(9, 15)
SCHEMA = "satmaps-lanes-decisions-1"
TIMING = "pre_session_frozen_before_0915_ist"
LEDGER_VERSION = 1
DEMOTION_ROLLING_TRADES = 20
DEMOTION_THRESHOLD_R = -0.25  # rolling 20-trade net R < -0.25R triggers auto-demotion
EXTENDED_RULES = ("half_1r_trail", "X5")   # resolve_trade trails up to 10 sessions for these
# B1: decisions.json names two lanes by their setup names; map them onto the registered lanes before the membership check
DECISION_LANE_ALIAS = {"EARNINGS_REACTION": "EP", "LEADER_PULLBACK": "F17_LEADER_N10"}
# PE_TEACHERS lanes are lane = TEACHER:setup_id. They are attention-only forward paper, never ACT. Kept in step with decisions.TEACHER_NAMES.
TEACHER_LANE_PREFIXES = ("MANAS:", "UMANG:", "SAKATA_DALTON:", "CHHIRAG:", "SHARED:")


class LateWriteError(RuntimeError):
    """The frozen decisions for a session were requested at or after its 09:15 IST cut-off without replay=True."""


@dataclass(frozen=True)
class LaneConfig:
    lane_id: str
    family: str
    version: str
    maturity: str  # EXPERIMENTAL | HISTORICALLY_STUDIED | SUPPORTED | CONTRADICTED
    feature_id: Optional[str]
    entry_mode: str  # E1, E2, E3, E4
    exit_rule: str   # time3, hold5, hold10, X5
    horizon: int
    description: str
    requires_registry_gate: bool = True
    source_cell: str = ""   # M6: the results file and cell the lane's numbers come from (or the nearest studied cell, said so)
    maturity_basis: str = ""  # A2: the reason for the maturity, shown by decisions and LAB next to the maturity label


# Surviving / best-evidence families registered as versioned shadow lanes
SURVIVING_LANES: Dict[str, LaneConfig] = {
    "F17_LEADER_N10": LaneConfig(
        lane_id="F17_LEADER_N10",
        family="F17",
        version="v1.1.0",
        maturity="EXPERIMENTAL",
        feature_id="f17_leader_n10",
        entry_mode="E2",
        exit_rule="X5",
        horizon=5,
        description="Theme Leader catch-up (RS63 >= 85, E2 next-open, X5 trailing exit)",
        requires_registry_gate=True,
        source_cell="design/data/batch1_catalogue/results_v2.json::cells/F17_LEADER_N10_E2_X5",
        maturity_basis="batch1 catalogue v2 cell F17_LEADER_N10_E2_X5",
    ),
    "F11_INSIDER": LaneConfig(
        lane_id="F11_INSIDER",
        family="F11",
        version="v1.1.0",
        maturity="EXPERIMENTAL",
        feature_id="f11_insider",
        entry_mode="E2",
        exit_rule="X5",
        horizon=5,
        description="Insider promoter open-market cluster buys (E2 next-open, X5 exit)",
        requires_registry_gate=True,
        source_cell="design/data/batch1_catalogue/results_v2.json::cells/F11_INSIDER_E2_X5",
        maturity_basis="batch1 catalogue v2 cell F11_INSIDER_E2_X5",
    ),
    "F12_DEALS": LaneConfig(
        lane_id="F12_DEALS",
        family="F12",
        version="v1.1.0",
        maturity="EXPERIMENTAL",
        feature_id="f12_deals",
        entry_mode="E2",
        exit_rule="X5",
        horizon=5,
        description="Institutional bulk/block deal follow-through (t+1 next-open, X5 exit)",
        requires_registry_gate=True,
        source_cell="design/data/batch1_catalogue/results_v2.json::cells/F12_DEALS_E2_X5",
        maturity_basis="batch1 catalogue v2 cell F12_DEALS_E2_X5",
    ),
    "WASHOUT": LaneConfig(
        lane_id="WASHOUT",
        family="WASHOUT",
        version="v1.1.0",
        maturity="CONTRADICTED",
        feature_id="washout",
        entry_mode="E2",
        exit_rule="X5",
        horizon=5,
        description="Capitulation washout / snapback from oversold base (E2, X5 exit)",
        requires_registry_gate=True,
        source_cell="design/data/washout_w5a/results.json::windows.ALL.cells['touch|X4|ALL=all'] (nearest studied cell; E2+X5+h5 was never studied)",
        maturity_basis="W5a: lift did not replicate on 2023-25 (PRE +0.024R, CI crosses 0); live paper ledger -0.58R over last 40",
    ),
    "EP": LaneConfig(
        lane_id="EP",
        family="EP",
        version="v1.1.0",
        maturity="EXPERIMENTAL",
        feature_id="ep",
        entry_mode="E2",
        exit_rule="X5",
        horizon=5,
        description="Earnings reaction breakout / gap follow-through (E2, X5 exit)",
        requires_registry_gate=True,
        source_cell="design/data/catalyst_w5/results_v1.json::ARM1_EP_GAP (nearest studied EP cell; E2+X5 was never studied)",
        maturity_basis="catalyst_w5 ARM1_EP_GAP, nearest studied EP cell",
    ),
}


def get_lane_catalog() -> Dict[str, LaneConfig]:
    """Return dictionary of all registered shadow lanes."""
    return dict(SURVIVING_LANES)


# ---------------------------------------------------------------- registry gate
def lane_gate(lane_id: str, cell: Optional[str] = None, ledger_summary: Optional[dict] = None,
              registry_path: Optional[str] = None) -> Tuple[bool, str]:
    """(may_act, reason) for a lane x cell. Fail closed: only registry.can_act (PROVEN + can_promote for this lane and cell) returns True."""
    lane = SURVIVING_LANES.get(lane_id)
    if not lane:
        return False, f"{lane_id}: not a registered lane; no ACT"
    if not lane.requires_registry_gate or not lane.feature_id:
        return False, f"{lane_id}: no registry feature; no ACT"
    where = f"lane {lane_id}" + (f" cell {cell}" if cell else "")
    if RG.can_act(lane.feature_id, path=registry_path, ledger_summary=ledger_summary, cell=cell, lane=lane_id):
        return True, f"registry {lane.feature_id} PROVEN and can_promote passed for {where}"
    st = RG.status(lane.feature_id, registry_path)
    if st != RG.ACT_STATUS:
        return False, f"{lane.feature_id} is {st} in the registry: it does not permit ACT ({where})"
    return False, f"{lane.feature_id} is PROVEN but can_promote failed for {where}"


def can_act_for_lane(lane_id: str, registry_path: Optional[str] = None, cell: Optional[str] = None,
                     ledger_summary: Optional[dict] = None) -> bool:
    """Check if registry permits ACT for this lane (and cell). Fail closed."""
    return lane_gate(lane_id, cell=cell, ledger_summary=ledger_summary, registry_path=registry_path)[0]


def check_auto_demotion(trades_for_lane: List[dict], threshold_r: float = DEMOTION_THRESHOLD_R) -> Tuple[bool, Optional[float]]:
    """Check if rolling 20-trade net R < -0.25R.
    Returns (is_demoted, rolling_net_r).
    """
    if not trades_for_lane or len(trades_for_lane) < DEMOTION_ROLLING_TRADES:
        # Not enough trades to evaluate rolling 20-trade demotion
        net_r_vals = [t.get("netR", t.get("net_r", 0.0)) for t in trades_for_lane]
        mean_r = sum(net_r_vals) / len(net_r_vals) if net_r_vals else None
        return False, mean_r

    # Use the last 20 trades
    recent_20 = trades_for_lane[-DEMOTION_ROLLING_TRADES:]
    r_vals = [float(t.get("netR", t.get("net_r", 0.0))) for t in recent_20]
    rolling_r = sum(r_vals) / float(DEMOTION_ROLLING_TRADES)
    is_demoted = rolling_r < threshold_r
    return is_demoted, round(rolling_r, 4)


def format_ledger_key(session: str, symbol: str, lane_id: str, version: str) -> str:
    """Key format: (session, symbol, lane, version)."""
    return f"{session}|{symbol}|{lane_id}|{version}"


# ---------------------------------------------------------------- time and file helpers
def _now_ist(now: Optional[dt.datetime]) -> dt.datetime:
    if now is None:
        return dt.datetime.now(IST)
    if now.tzinfo is None:
        return now.replace(tzinfo=IST)
    return now.astimezone(IST)


def _check_timing(session: str, now_ist: dt.datetime, replay: bool) -> None:
    cutoff = dt.datetime.combine(dt.date.fromisoformat(session), PRE_OPEN, tzinfo=IST)
    if now_ist >= cutoff and not replay:
        raise LateWriteError(f"{session}: written at {now_ist:%Y-%m-%d %H:%M} IST, at or after the 09:15 IST cut-off. Frozen pre-session "
                             "decisions must be written before it; a late write needs replay=True, which is recorded.")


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


def _write_jsonl(path: str, records: List[dict]) -> None:
    os.makedirs(os.path.dirname(os.path.abspath(path)), exist_ok=True)
    tmp = path + ".tmp"
    with open(tmp, "w", encoding="utf-8", newline="\n") as fh:
        for r in records:
            fh.write(json.dumps(r, ensure_ascii=False, separators=(",", ":")) + "\n")
    os.replace(tmp, path)


def _append_jsonl(path: str, rec: dict) -> None:
    os.makedirs(os.path.dirname(os.path.abspath(path)), exist_ok=True)
    with open(path, "a", encoding="utf-8", newline="\n") as fh:
        fh.write(json.dumps(rec, ensure_ascii=False, separators=(",", ":")) + "\n")


def _finite_pos(x) -> bool:
    return isinstance(x, (int, float)) and not isinstance(x, bool) and math.isfinite(x) and x > 0


def plan_exclusion_reason(entry, stop, lifecycle: Optional[str] = None, stale_sources=None) -> Optional[str]:
    """Why a candidate row cannot be frozen, or None when entry > stop > 0. The frozen file may only carry resolvable rows:
    a missing plan field or a stop at/above the entry made 83 ledger rows UNRESOLVABLE (UX-P0, 2026-11-05)."""
    bits = []
    if stale_sources:
        bits.append("stale source(s): " + ", ".join(str(s) for s in stale_sources))
    if _finite_pos(entry) and _finite_pos(stop) and stop < entry:
        return "; ".join(bits) or None
    if not _finite_pos(entry) or not _finite_pos(stop):
        bits.append("no entry/stop pair")
    else:
        bits.append(f"stop {stop:g} is not under the entry {entry:g}")
    if lifecycle:
        bits.append(f"lifecycle {lifecycle}")
    return "; ".join(bits)


# ---------------------------------------------------------------- frozen pre-session decisions (write once)
def write_frozen_pre_session_decisions(
    session: str,
    candidates: List[dict],
    trade_history: Optional[List[dict]] = None,
    out_dir: Optional[str] = None,
    registry_path: Optional[str] = None,
    now: Optional[dt.datetime] = None,
    replay: bool = False,
    source_session: Optional[str] = None,
) -> str:
    """Write decisions_<session>.json ONCE. Refuses (FileExistsError) if the file exists; refuses (LateWriteError) at or after 09:15 IST
    on the session unless replay=True (recorded in the file and in lanes_index.jsonl). Each row carries size_mult (> 0 only when ACT is allowed).
    source_session is the closed session whose decisions.json built the candidates (stamped in the file so a re-run can tell its own file apart).
    Returns the written file path."""
    out_directory = out_dir or DECISIONS_DIR
    out_path = os.path.join(out_directory, f"decisions_{session}.json")
    now_ist = _now_ist(now)
    _check_timing(session, now_ist, replay)
    os.makedirs(out_directory, exist_ok=True)

    # Group trade history by (lane, version) for rolling demotion check
    history_by_lane: Dict[str, List[dict]] = {}
    for t in trade_history or []:
        history_by_lane.setdefault(f"{t.get('lane', '')}:{t.get('version', '')}", []).append(t)

    generated_at = now_ist.isoformat(timespec="seconds")
    rows = []
    excluded = []
    for cand in candidates:
        lane_id = cand.get("lane")
        is_teacher = cand.get("kind") == "teacher" or (isinstance(lane_id, str) and lane_id.startswith(TEACHER_LANE_PREFIXES))
        lane = SURVIVING_LANES.get(lane_id)
        if not lane and not is_teacher:
            continue
        symbol = cand.get("symbol")
        invalid = plan_exclusion_reason(cand.get("entry"), cand.get("stop"), cand.get("lifecycle_state"),
                                        cand.get("stale_sources") if cand.get("stale") is True else None)
        if invalid:
            excluded.append(dict(lane=lane_id, symbol=symbol, reason=invalid, lifecycle_state=cand.get("lifecycle_state"),
                                 entry=cand.get("entry"), stop=cand.get("stop"), row_id=cand.get("row_id")))
            continue

        if is_teacher:
            ver = cand.get("version") or lane_id
            row_id = cand.get("row_id") or f"{session}|security:{symbol}|{lane_id}"
            rows.append(dict(
                session=session,
                symbol=symbol,
                lane=lane_id,
                version=ver,
                cell=cand.get("cell"),
                ledger_key=format_ledger_key(session, symbol, lane_id, ver),
                maturity="EXPERIMENTAL",
                status="STALK",
                reason="attention-only teacher lane: no ACT, forward paper only",
                size_mult=0.0,
                entry=cand.get("entry"),
                stop=cand.get("stop"),
                entry_mode=cand.get("entry_mode") or "E1",
                exit_rule=cand.get("exit_rule") or "X5",
                exit_policy=cand.get("exit_policy") or "X5",
                liquidity_tier=cand.get("liquidity_tier") or SL.liquidity_tier_cr(None),
                horizon=cand.get("horizon") or 5,
                rank=cand.get("rank", 999),
                demoted=False,
                rolling_20_r=None,
                act_ok=False,
                kind="teacher",
                setup=cand.get("setup") or (lane_id.split(":", 1)[1] if ":" in lane_id else lane_id),
                teacher=cand.get("teacher") or (lane_id.split(":", 1)[0] if ":" in lane_id else None),
                row_id=row_id,
                router_state=cand.get("router_state"),
                created_at=generated_at,
            ))
            continue

        ver = cand.get("version") or lane.version
        cell = cand.get("cell")
        row_id = cand.get("row_id") or f"{session}|security:{symbol}|{lane_id}"

        # 1. Auto-demotion from the forward paper ledger
        demoted, rolling_r = check_auto_demotion(history_by_lane.get(f"{lane_id}:{ver}", []))

        # 2. Registry gate for this lane x cell
        act_ok, gate_reason = lane_gate(lane_id, cell=cell, registry_path=registry_path)

        # 3. Status, maturity and size
        maturity = "CONTRADICTED" if demoted else lane.maturity
        if demoted:
            status = "DEMOTED"
            reason = f"auto-demoted: rolling 20-trade net R ({rolling_r:+.2f}R) < {DEMOTION_THRESHOLD_R:g}R"
        elif not act_ok:
            status = "STALK"
            reason = f"gated: {gate_reason}"
        else:
            status = cand.get("status", "ACT")
            reason = f"registry gate passed: {gate_reason}"
        size_mult = 1.0 if (status == "ACT" and act_ok and not demoted) else 0.0

        rows.append(dict(
            session=session,
            symbol=symbol,
            lane=lane_id,
            version=ver,
            cell=cell,
            ledger_key=format_ledger_key(session, symbol, lane_id, ver),
            maturity=maturity,
            status=status,
            reason=reason,
            size_mult=size_mult,
            entry=cand.get("entry"),
            stop=cand.get("stop"),
            entry_mode=cand.get("entry_mode", lane.entry_mode),
            exit_rule=cand.get("exit_rule", lane.exit_rule),
            exit_policy=cand.get("exit_policy") or cand.get("exit_rule") or lane.exit_rule,
            liquidity_tier=cand.get("liquidity_tier") or SL.liquidity_tier_cr(None),
            horizon=cand.get("horizon", lane.horizon),
            rank=cand.get("rank", 999),
            demoted=demoted,
            rolling_20_r=rolling_r,
            act_ok=act_ok,
            kind="setup",
            setup=lane_id,
            teacher=None,
            row_id=row_id,
            router_state=cand.get("router_state"),
            created_at=generated_at,
        ))

    router_state = next((c.get("router_state") for c in candidates if c.get("router_state")), None)
    doc = dict(
        schema=SCHEMA,
        session=session,
        source_session=source_session,
        generated_at=generated_at,
        generated=generated_at,
        timing=TIMING,
        replay=bool(replay),
        lanes_count=len(SURVIVING_LANES),
        router_state=router_state,
        candidates_count=len(rows),
        rows_seen=len(candidates),
        excluded_count=len(excluded),
        excluded_rows=excluded,
        rows=rows,
    )
    data = (json.dumps(doc, indent=2, ensure_ascii=False) + "\n").encode("utf-8")
    try:
        fh = open(out_path, "xb")          # exclusive create: never overwrites
    except FileExistsError:
        raise FileExistsError(f"{out_path} exists: frozen pre-session decisions are written once and never overwritten")
    with fh:
        fh.write(data)
    digest = hashlib.sha256(data).hexdigest()
    _append_jsonl(os.path.join(out_directory, INDEX_NAME), dict(session=session, source_session=source_session, file=os.path.basename(out_path),
                                                                  sha256=digest, written_at=generated_at, replay=bool(replay), rows=len(rows),
                                                                  excluded=len(excluded)))
    return out_path


# ---------------------------------------------------------------- forward paper ledger
def ledger_records(doc: dict) -> List[dict]:
    """Paper-ledger records for every row of a frozen decisions doc that has a usable entry and stop (STALK rows included: paper only)."""
    out = []
    for r in doc.get("rows") or []:
        if not (_finite_pos(r.get("entry")) and _finite_pos(r.get("stop")) and r["stop"] < r["entry"]):
            continue
        out.append(dict(v=LEDGER_VERSION, key=r["ledger_key"], session=r["session"], symbol=r["symbol"], lane=r["lane"], version=r["version"],
                        status=r["status"], act_ok=bool(r.get("act_ok")), size_mult=r.get("size_mult", 0.0), entry=float(r["entry"]),
                        stop=float(r["stop"]), entry_mode=r["entry_mode"], exit_rule=r["exit_rule"], liquidity_tier=r.get("liquidity_tier"), outcome=None))
    return out


def append_lane_ledger(records: List[dict], path: Optional[str] = None) -> dict:
    """Append records whose key is not in the ledger yet (idempotent)."""
    p = path or LEDGER_PATH
    have = {r.get("key") for r in _read_jsonl(p)}
    new = [r for r in records if r["key"] not in have]
    for r in new:
        _append_jsonl(p, r)
    return dict(added=len(new), existing=len(records) - len(new))


def _window(exit_rule: str) -> int:
    return 10 if exit_rule in EXTENDED_RULES else SL.MAX_HOLD


def resolve_lane_ledger(session: str, frames, path: Optional[str] = None) -> dict:
    """Resolve every pending paper record from price bars strictly BEFORE `session` (no bar of `session` or later is used, so the
    decisions written for `session` cannot see their own outcomes). `frames` is the snipe_ledger.resolve_pending shape: DataFrames
    'open' / 'high' / 'low' / 'close' indexed by date with symbol columns. The entry session is bar 0 (the fill day, as in resolve_trade)."""
    p = path or LEDGER_PATH
    recs = _read_jsonl(p)
    if not recs or frames is None:
        return dict(resolved=0, voided=0, pending=sum(1 for r in recs if r.get("outcome") is None))
    ix = [str(d)[:10] for d in frames["close"].index]
    ix = [d for d in ix if d < session]
    n = len(ix)
    pos = {d: i for i, d in enumerate(ix)}
    cols = {str(s): j for j, s in enumerate(frames["close"].columns)}
    arr = {k: frames[k].to_numpy(dtype="float64")[:n] for k in ("open", "high", "low", "close") if k in frames}
    resolved = voided = 0
    changed = False
    for r in recs:
        if r.get("outcome") is not None:
            continue
        i = pos.get(r["session"])
        if i is None:
            continue
        window = _window(r["exit_rule"])
        if n - i < window:
            continue                      # the full window is not in yet: stop-first outcomes wait for it (a partial window would force an early exit)
        j = cols.get(r["symbol"])
        if j is None:
            if n - i >= window + SL.VOID_AFTER:
                r["outcome"] = dict(void=True, reason="symbol not in the price data")
                voided += 1
                changed = True
            continue
        sl = slice(i, i + window)
        op = arr["open"][sl, j] if "open" in arr else None
        out = SL.resolve_trade(r["entry"], r["stop"], arr["high"][sl, j], arr["low"][sl, j], arr["close"][sl, j],
                               rule=r["exit_rule"], fill_mode=r["entry_mode"], op=op, liquidity_tier=r.get("liquidity_tier"))
        if out is None:
            continue
        if "void" in out:
            r["outcome"] = dict(void=True, reason=out["void"], day=out.get("day"))
            voided += 1
        else:
            r["outcome"] = dict(void=False, exit=out["exit"], day=out["day"], price=out["price"], grossR=out["grossR"], costR=out["costR"],
                                netR=out["netR"], resolved_session=ix[i + out["day"] - 1])
            resolved += 1
        changed = True
    if changed:
        _write_jsonl(p, recs)
    return dict(resolved=resolved, voided=voided, pending=sum(1 for r in recs if r.get("outcome") is None))


def resolved_history(session: str, path: Optional[str] = None) -> List[dict]:
    """Resolved (not void) paper outcomes whose entry session is before `session`, oldest first: the input to the demotion check."""
    rows = [r for r in _read_jsonl(path or LEDGER_PATH) if isinstance(r.get("outcome"), dict) and not r["outcome"].get("void")
            and r["session"] < session]
    rows.sort(key=lambda r: (r["session"], r["symbol"]))
    return [dict(lane=r["lane"], version=r["version"], netR=r["outcome"]["netR"], session=r["session"], symbol=r["symbol"]) for r in rows]


# ---------------------------------------------------------------- nightly entry point
def lane_candidates_from_decisions(session: str, path: Optional[str] = None) -> List[dict]:
    """Lane rows of web/public/data/decisions.json for `session` (empty when that file is for another session or unreadable).
    Registered setup lanes are mapped through DECISION_LANE_ALIAS. TEACHER:* rows are carried too, as attention-only forward paper
    (E1 trigger fill, X5 trail): they never ACT and never size, they only give their lane a ledger. No decision logic changes here."""
    try:
        with open(path or DECISIONS_JSON, encoding="utf-8") as fh:
            doc = json.load(fh)
    except (OSError, ValueError):
        return []
    if not isinstance(doc, dict) or doc.get("session") != session:
        return []
    regime = doc.get("regime")
    out = []
    for r in doc.get("rows") or []:
        lane_raw = r.get("lane")
        lane = DECISION_LANE_ALIAS.get(lane_raw, lane_raw)
        plan = r.get("plan") or {}
        if r.get("subject_kind") != "security":
            continue
        mdvt = (r.get("capacity") or {}).get("mdvt_cr")
        if lane in SURVIVING_LANES:
            cfg = SURVIVING_LANES[lane]
            # version: the registered lane's version (decisions' strategy_version is not a lane version; the demotion history is keyed by it)
            out.append(dict(symbol=r.get("subject"), lane=lane, version=cfg.version,
                            cell=r.get("cell"), entry=plan.get("entry"), stop=plan.get("stop"),
                            status="ACT" if r.get("lifecycle_state") == "ARMED" else "STALK",
                            lifecycle_state=r.get("lifecycle_state"),
                            stale=bool(r.get("stale")), stale_sources=list(r.get("stale_sources") or []),
                            liquidity_tier=SL.liquidity_tier_cr(mdvt),
                            kind="setup", setup=lane, teacher=None,
                            row_id=r.get("row_id"), router_state=regime,
                            entry_mode=cfg.entry_mode, exit_rule=cfg.exit_rule, exit_policy=cfg.exit_rule, horizon=cfg.horizon))
        elif isinstance(lane, str) and lane.startswith(TEACHER_LANE_PREFIXES):
            teacher, _, setup_id = lane.partition(":")
            out.append(dict(symbol=r.get("subject"), lane=lane, version=r.get("strategy_version") or lane,
                            cell=r.get("cell"), entry=plan.get("entry"), stop=plan.get("stop"),
                            status="STALK", lifecycle_state=r.get("lifecycle_state"),
                            stale=bool(r.get("stale")), stale_sources=list(r.get("stale_sources") or []),
                            liquidity_tier=SL.liquidity_tier_cr(mdvt),
                            kind="teacher", setup=setup_id, teacher=teacher,
                            row_id=r.get("row_id"), router_state=regime,
                            entry_mode="E1", exit_rule="X5",
                            exit_policy=(r.get("exit_policy") or {}).get("text") or "X5",
                            horizon=(r.get("horizon") or {}).get("sessions") or 5))
    return out


def _read_frozen(path: str) -> Optional[dict]:
    """The parsed frozen decisions doc at path, or None when it is missing, unreadable or not a JSON object."""
    try:
        with open(path, encoding="utf-8") as fh:
            doc = json.load(fh)
    except (OSError, ValueError):
        return None
    return doc if isinstance(doc, dict) else None


def run(session: str, *, frames=None, candidates: Optional[List[dict]] = None, now: Optional[dt.datetime] = None, replay: bool = False,
        out_dir: Optional[str] = None, registry_path: Optional[str] = None, ledger_path: Optional[str] = None,
        source_session: Optional[str] = None) -> dict:
    """Nightly step for `session`, in this order:
    1. resolve the forward paper ledger from bars before `session` (skipped when frames is None);
    2. write the frozen pre-session decisions for `session` (write once; refused, not raised, when the file exists or the write is late);
    3. append this session's paper rows to the ledger (idempotent by key).
    `candidates` default: the lane rows of web/public/data/decisions.json for `session`.
    Status ALREADY_FROZEN (not REFUSED): the file exists and was frozen from `source_session` (a re-run of the same night). It is kept unchanged.
    Any other existing file, or a file with no recorded source, is REFUSED and names the file."""
    ledger = ledger_path or LEDGER_PATH
    resolved = resolve_lane_ledger(session, frames, ledger) if frames is not None else dict(skipped="no price frames supplied")
    history = resolved_history(session, ledger)
    cands = candidates if candidates is not None else lane_candidates_from_decisions(session)
    try:
        out = write_frozen_pre_session_decisions(session, cands, trade_history=history, out_dir=out_dir, registry_path=registry_path, now=now, replay=replay,
                                                 source_session=source_session)
    except FileExistsError as e:
        path = os.path.join(out_dir or DECISIONS_DIR, f"decisions_{session}.json")
        doc = _read_frozen(path)
        src = doc.get("source_session") if doc else None
        if source_session is not None and src == source_session:
            added = append_lane_ledger(ledger_records(doc), ledger)
            return dict(session=session, status="ALREADY_FROZEN", decisions=path, generated_at=doc.get("generated_at"), rows=len(doc.get("rows") or []),
                        ledger_added=added, ledger=resolved)
        why = "its source session is not recorded or cannot be read" if src is None else f"it was frozen from source session {src}, not {source_session}"
        return dict(session=session, status="REFUSED", reason=f"{path} exists and was kept: {why}; {e}", ledger=resolved)
    except LateWriteError as e:
        return dict(session=session, status="REFUSED", reason=str(e), ledger=resolved)
    with open(out, encoding="utf-8") as fh:
        doc = json.load(fh)
    added = append_lane_ledger(ledger_records(doc), ledger)
    return dict(session=session, status="WRITTEN", decisions=out, rows=len(doc["rows"]), ledger_added=added, ledger=resolved)
