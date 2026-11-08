#!/usr/bin/env python3
"""TONIGHT decision strip (UX-P0 #4): one market sentence and one row per evidence cell.

Writes web/public/data/decision_strip.json atomically. Every market input is read as of --session:
the state block, the lane counts and the examples never see a later row. The sentence is built from
fixed rules and a fixed implication table, never from free text.

Evidence verdicts use the effective state for small/mid and mixed lanes: CHOPPY when either the router
or the sentence's small/mid rule says CHOPPY, else the router state. A large-only cell reads the router
state. Every lane row carries `state_used` and its short tag ("chop" / "expansion").

Missing inputs are null with a reason in the "missing" map (lane rows carry their own map). The tool
never substitutes a guessed number.
"""
from __future__ import annotations

import argparse
import datetime as dt
import glob
import json
import math
import re
from pathlib import Path
from typing import Any

import os as _os, sys as _sys; _sys.path.insert(0, _os.path.dirname(_os.path.abspath(__file__))) if _os.path.dirname(_os.path.abspath(__file__)) not in _sys.path else None  # fable: safe_path interpreters skip the script dir
from atomic_io import configure_utf8_stdio, write_json_atomic
import mood_calendar as _MC  # DATA_BY_MOOD 2026-11-08: tonight_mood rule

SCHEMA = "satmaps.decision-strip.v1"
DEFAULT_ROOT = Path(__file__).resolve().parents[2]
OUT_REL = Path("web/public/data/decision_strip.json")
IST = dt.timezone(dt.timedelta(hours=5, minutes=30))

RETURN_SESSIONS = 21          # one month: close today against the close 21 sessions back
FII_MA_SESSIONS = 10          # the FII long-share moving average the direction is read from
FII_MA_LOOKBACK = 5           # compare the 10-session average with where it stood 5 sessions earlier
FII_FLAT_PP = 0.05            # a smaller change than this (percentage points) is flat

# Small/mid EXPANDING needs both: the Smallcap 250 1-month return at or above +3.0% AND at least
# 50% of liquid stocks above their 50-day average. Everything else is CHOPPY. Both are PROVISIONAL.
SMALL_MID_EXPANDING_RETURN_PCT = 3.0
SMALL_MID_EXPANDING_BREADTH_PCT = 50.0

FII_WORD = {"up": "FII covering shorts", "down": "FII adding shorts", "flat": "FII flat"}
FII_ARROW = {"up": "\u2191", "down": "\u2193", "flat": "\u2192"}

# Fixed implication table, keyed by the headline's small/mid state and the sign of the large-vs-small spread
# (the router state names the evidence cell, not the headline).
IMPLICATION = {
    ("CHOPPY", "positive"): "favour liquid pullback reclaims; skip small-cap breakouts",
    ("CHOPPY", "negative"): "favour small/mid leaders; skip large-cap breakouts",
    ("CHOPPY", "flat"): "no size until the spread picks a side",
    ("EXPANDING", "positive"): "press large-cap leaders; small/mid breakouts need breadth confirmation",
    ("EXPANDING", "negative"): "press small/mid breakouts; keep large-cap pullbacks on watch",
    ("EXPANDING", "flat"): "press liquid leaders; no size on a flat spread",
}

ACTION_BY_WORD = {
    "UNTESTED": "WATCH",
    "CONTRADICTED": "STAND ASIDE",
    "ATTENTION-ONLY": "WATCH LIST",
    "PROVEN": "ACT",
}


def _is_num(x: Any) -> bool:
    return isinstance(x, (int, float)) and not isinstance(x, bool) and math.isfinite(float(x))


def _round_half_up(x: float) -> int:
    return int(math.floor(float(x) + 0.5))


def _signed_pct(x: float) -> str:
    return f"{x:+.1f}%".replace("-", "\u2212")


def _load_json(path: Path) -> Any:
    try:
        with open(path, encoding="utf-8") as fh:
            return json.load(fh)
    except (OSError, ValueError):
        return None


def _load_jsonl(path: Path) -> list:
    out = []
    try:
        with open(path, encoding="utf-8") as fh:
            for line in fh:
                line = line.strip()
                if not line:
                    continue
                try:
                    row = json.loads(line)
                except ValueError:
                    continue
                if isinstance(row, dict):
                    out.append(row)
    except OSError:
        return []
    return out


def _date(x: Any) -> str | None:
    if isinstance(x, str) and re.match(r"20\d\d-\d\d-\d\d", x):
        return x[:10]
    return None


def _value(doc: Any, *keys: str) -> Any:
    cur = doc
    for key in keys:
        if not isinstance(cur, dict) or key not in cur:
            return None
        cur = cur[key]
    return cur.get("value") if isinstance(cur, dict) else cur


def _parse_ts(x: Any) -> dt.datetime | None:
    if not isinstance(x, str):
        return None
    try:
        ts = dt.datetime.fromisoformat(x.replace("Z", "+00:00"))
    except ValueError:
        return None
    return ts if ts.tzinfo else ts.replace(tzinfo=IST)


# ------------------------------------------------------------------ index history
def _index_closes(root: Path) -> dict[str, dict[str, float]]:
    out: dict[str, dict[str, float]] = {}
    for row in _load_jsonl(root / "design/data/feeds/index_history.jsonl"):
        index, day, close = row.get("index"), _date(row.get("date")), row.get("close")
        if not isinstance(index, str) or day is None or not _is_num(close):
            continue
        out.setdefault(index, {})[day] = float(close)
    return out


def _index_return(closes: dict[str, dict[str, float]], index: str, session: str, missing: dict) -> float | None:
    series = closes.get(index) or {}
    days = sorted(d for d in series if d <= session)
    key = f"state.{'nifty' if index == 'NIFTY 50' else 'smallcap'}_1m_pct"
    if len(days) <= RETURN_SESSIONS:
        missing[key] = f"index_history.jsonl has {len(days)} {index} sessions up to {session}; {RETURN_SESSIONS + 1} are needed"
        return None
    if days[-1] != session:
        missing[key] = f"index_history.jsonl has no {index} close for {session} (last {days[-1]})"
        return None
    start = series[days[-1 - RETURN_SESSIONS]]
    if start <= 0:
        missing[key] = f"index_history.jsonl has a non-positive {index} close at {days[-1 - RETURN_SESSIONS]}"
        return None
    return round((series[days[-1]] / start - 1.0) * 100.0, 2)


# ------------------------------------------------------------------ FII futures positioning
def _fii_share(root: Path, session: str, missing: dict) -> tuple[float | None, str | None, str | None]:
    by_day: dict[str, dict] = {}
    for row in _load_jsonl(root / "design/data/feeds/participant_oi.jsonl"):
        day = _date(row.get("date"))
        if row.get("participant") != "fii" or day is None or day > session:
            continue
        long_, short_ = row.get("future_index_long"), row.get("future_index_short")
        if _is_num(long_) and _is_num(short_) and long_ + short_ > 0:
            by_day[day] = row
    days = sorted(by_day)
    if not days:
        missing["state.fii_long_share_pct"] = f"participant_oi.jsonl has no FII future-index row up to {session}"
        missing["state.fii_long_share_dir"] = missing["state.fii_long_share_pct"]
        return None, None, None
    shares = [by_day[d]["future_index_long"] / (by_day[d]["future_index_long"] + by_day[d]["future_index_short"]) * 100.0 for d in days]
    latest = round(shares[-1], 2)
    if len(shares) < FII_MA_SESSIONS + FII_MA_LOOKBACK:
        missing["state.fii_long_share_dir"] = (
            f"participant_oi.jsonl has {len(shares)} FII sessions; {FII_MA_SESSIONS + FII_MA_LOOKBACK} are needed "
            f"for the 10-session average direction"
        )
        return latest, None, days[-1]
    now = sum(shares[-FII_MA_SESSIONS:]) / FII_MA_SESSIONS
    earlier = sum(shares[-FII_MA_SESSIONS - FII_MA_LOOKBACK:-FII_MA_LOOKBACK]) / FII_MA_SESSIONS
    diff = now - earlier
    direction = "up" if diff >= FII_FLAT_PP else "down" if diff <= -FII_FLAT_PP else "flat"
    return latest, direction, days[-1]


# ------------------------------------------------------------------ rule words
def small_mid_state(smallcap_1m_pct: float | None, breadth_pct: float | None) -> str | None:
    if smallcap_1m_pct is None or breadth_pct is None:
        return None
    if smallcap_1m_pct >= SMALL_MID_EXPANDING_RETURN_PCT and breadth_pct >= SMALL_MID_EXPANDING_BREADTH_PCT:
        return "EXPANDING"
    return "CHOPPY"


def large_word(nifty_1m_pct: float | None) -> str | None:
    if nifty_1m_pct is None:
        return None
    return "lifting" if nifty_1m_pct > 0 else "lagging"


def header_line(small_mid: str | None, large: str | None, fii_dir: str | None) -> str | None:
    if small_mid is None or large is None or fii_dir not in FII_WORD:
        return None
    return f"MARKET: {small_mid} for small/mid \u00b7 large caps {large} ({FII_WORD[fii_dir]})"


def numbers_line(nifty_1m_pct: float | None, smallcap_1m_pct: float | None, breadth_pct: float | None,
                 fii_share_pct: float | None, fii_dir: str | None,
                 fii_asof: str | None = None, session: str | None = None) -> str | None:
    if None in (nifty_1m_pct, smallcap_1m_pct, breadth_pct, fii_share_pct) or fii_dir not in FII_ARROW:
        return None
    asof = _date(fii_asof)
    stale = asof is not None and _date(session) is not None and asof < _date(session)
    return (
        f"Nifty50 {_signed_pct(nifty_1m_pct)} vs Smallcap250 {_signed_pct(smallcap_1m_pct)} (1M) \u00b7 "
        f"{_round_half_up(breadth_pct)}/100 in uptrend \u00b7 "
        f"FII futures long {_round_half_up(fii_share_pct)}% {FII_ARROW[fii_dir]}"
        + (f" (as of {asof})" if stale else "")
    )


def spread_sign(spread_pct: float | None) -> str | None:
    if spread_pct is None:
        return None
    return "positive" if spread_pct > 0 else "negative" if spread_pct < 0 else "flat"


def implication_line(small_mid: str | None, spread: float | None) -> str | None:
    sign = spread_sign(spread)
    if small_mid is None or sign is None:
        return None
    return IMPLICATION.get((small_mid, sign))


def action_for(word: str | None, cell_action: str | None, risk_profile: str | None) -> str | None:
    if word is None:
        return None
    if word == "PROMISING-IN-STATE":
        return "PILOT 0.25\u00d7" if cell_action == "PILOT" and risk_profile == "ULTRA_HIGH" else "WATCH"
    return ACTION_BY_WORD.get(word)


# ------------------------------------------------------------------ evidence state
SMALL_MID_UNIVERSES = ("small_mid", "small/mid", "mixed")


def effective_state(router: str | None, small_mid: str | None) -> str | None:
    """The state the small/mid evidence was measured in: CHOPPY when the router or the small/mid sentence
    rule says CHOPPY (the sentence is the honest read for that universe), otherwise the router state."""
    if router == "CHOPPY" or small_mid == "CHOPPY":
        return "CHOPPY"
    return router


def lane_state(cell: dict, router: str | None, small_mid: str | None) -> str | None:
    """The verdict state for one evidence cell. A small/mid or mixed cell (evidence_cells.json `universe`)
    reads the effective state; a large-only or unclassified cell reads the router state."""
    universe = str(cell.get("universe") or "").strip().lower()
    if universe in SMALL_MID_UNIVERSES:
        return effective_state(router, small_mid)
    return router


def state_tag(state: str | None) -> str | None:
    return "chop" if state == "CHOPPY" else "expansion" if state == "EXPANDING" else None


# ------------------------------------------------------------------ lane matches
def _near_buy_point(item: dict, near_pct: float) -> bool:
    """Mirror web/src/views/ipo/ipoPlain.tsx nearBuy(): liquid IPO, not below its issue price,
    and either breaking out or within nearPct of its buy point."""
    ret_i = item.get("retI")
    dist = item.get("dist")
    return (
        item.get("kind") == "ipo"
        and bool(item.get("liq"))
        and not (_is_num(ret_i) and ret_i < 0)
        and (bool(item.get("bo")) or (_is_num(dist) and 0 <= dist <= near_pct))
    )


def _ipo_rows(doc: dict | None, match: dict, session: str) -> tuple[list[dict], str | None]:
    if not isinstance(doc, dict):
        return [], "ipo.json missing or unreadable"
    if _date(doc.get("session")) != session:
        return [], f"ipo.json is for {doc.get('session')}, not {session}"
    rules = doc.get("rules") if isinstance(doc.get("rules"), dict) else {}
    near_pct = rules.get("nearPct") if _is_num(rules.get("nearPct")) else 5.0
    cls = match.get("class")
    rows = []
    for item in doc.get("items") or []:
        if not isinstance(item, dict):
            continue
        if cls and item.get("baseClass") != cls:
            continue
        if match.get("near_buy_point") and not _near_buy_point(item, float(near_pct)):
            continue
        rows.append(item)
    rows.sort(key=lambda x: (x.get("dist") if _is_num(x.get("dist")) else 9e9, str(x.get("s"))))
    return rows, None


def _ep_rows(doc: dict | None, match: dict, session: str) -> tuple[list[dict], str | None]:
    if not isinstance(doc, dict):
        return [], "ep.json missing or unreadable"
    if _date(doc.get("session")) != session:
        return [], f"ep.json is for {doc.get('session')}, not {session}"
    lo = match.get("gap_pct_min")
    hi = match.get("gap_pct_max")
    rows = []
    for item in doc.get("recent") or []:
        if not isinstance(item, dict):
            continue
        day = _date(item.get("d"))
        if day is not None and day > session:
            continue
        gap = item.get("gap")
        if not _is_num(gap):
            continue
        if _is_num(lo) and gap < lo:
            continue
        if _is_num(hi) and gap > hi:
            continue
        if match.get("still_holding") and str(item.get("state") or "").lower() != "holding":
            continue
        rows.append(item)
    rows.sort(key=lambda x: (str(x.get("d") or ""), str(x.get("s"))), reverse=True)
    return rows, None


def _decision_lane_rows(doc: dict | None, lane_ids: list, session: str) -> tuple[list[dict], str | None]:
    if not isinstance(doc, dict):
        return [], "no decisions_<session>.json for this session"
    wanted = {str(x) for x in lane_ids if x}
    rows = [r for r in doc.get("rows") or [] if isinstance(r, dict) and str(r.get("lane")) in wanted]
    return rows, None


def _presence_rows(doc: dict | None, session: str) -> tuple[list[dict], str | None]:
    if not isinstance(doc, dict):
        return [], "presence.json missing or unreadable"
    if _date(doc.get("session")) != session:
        return [], f"presence.json is for {doc.get('session')}, not {session}"
    rows = [r for r in doc.get("rows") or [] if isinstance(r, dict) and r.get("tier") in ("PRESENT", "IGNITED")]

    def rank_key(row: dict):
        rank = row.get("rank")
        score = row.get("score")
        return (rank if _is_num(rank) else 9e9, -(score if _is_num(score) else 0.0))

    rows.sort(key=rank_key)
    return rows, None


# ------------------------------------------------------------------ decisions and forward paper
def _effective_day(doc: dict) -> str | None:
    session = _date(doc.get("session"))
    source = _date(doc.get("source_session"))
    return source if source and session and source <= session else session


def _decisions_files(root: Path) -> list[tuple[str, dict]]:
    out = []
    for path in sorted(glob.glob(str(root / "design/data/decisions/decisions_20[0-9][0-9]-[0-9][0-9]-[0-9][0-9].json"))):
        doc = _load_json(Path(path))
        if isinstance(doc, dict):
            out.append((Path(path).name, doc))
    return out


def _latest_decisions_for(root: Path, session: str) -> dict | None:
    best = None
    best_key = None
    for _name, doc in _decisions_files(root):
        day = _effective_day(doc)
        if day != session:
            continue
        key = (_parse_ts(doc.get("generated_at") or doc.get("generated")) or dt.datetime.min.replace(tzinfo=IST), _name)
        if best_key is None or key > best_key:
            best, best_key = doc, key
    return best


def _session_window(root: Path, session: str, n: int) -> list[str]:
    closes = _index_closes(root)
    days = sorted({d for series in closes.values() for d in series if d <= session})
    return days[-n:]


def _forward_paper(root: Path, session: str, missing: dict) -> dict | None:
    summary = _load_json(root / "web/public/data/lane_ledgers.json")
    if not isinstance(summary, dict):
        missing["forward_paper"] = "lane_ledgers.json missing or unreadable"
        return None
    if _date(summary.get("asof")) != session:
        missing["forward_paper"] = f"lane_ledgers.json is for {summary.get('asof')}, not {session}"
        return None
    window = _session_window(root, session, 5)
    if not window:
        missing["forward_paper"] = f"no session calendar up to {session} (index_history.jsonl)"
        return None

    backfill = summary.get("backfill") if isinstance(summary.get("backfill"), dict) else {}
    frozen_sessions = backfill.get("sessions") if isinstance(backfill.get("sessions"), list) else None
    file_by_session = {}
    for _name, doc in _decisions_files(root):
        day = _date(doc.get("session"))
        if day:
            file_by_session[day] = doc
    frozen = None
    if frozen_sessions is not None:
        frozen_days = set()
        for day in frozen_sessions:
            day = _date(day)
            if not day:
                continue
            doc = file_by_session.get(day)
            frozen_days.add(_effective_day(doc) if isinstance(doc, dict) else day)
        frozen = len([d for d in frozen_days if d in set(window)])
    else:
        missing["forward_paper.decision_days_frozen"] = "lane_ledgers.json backfill.sessions is missing"

    unresolvable = []
    for lane, block in (summary.get("lanes") or {}).items():
        if not isinstance(block, dict):
            continue
        n = block.get("n_unresolvable")
        if _is_num(n) and n > 0:
            unresolvable.append({"lane": str(lane), "rows": int(n)})
    unresolvable.sort(key=lambda x: (-x["rows"], x["lane"]))

    parts = ([f"Forward paper: {frozen} of {len(window)} decision days frozen in the last {len(window)} sessions"]
             if frozen is not None else ["Forward paper: decision days not read"])
    if unresolvable:
        parts.append(" \u00b7 ".join(f"{u['lane']} {u['rows']} unresolvable" for u in unresolvable))
    else:
        parts.append("no unresolvable rows")
    return {
        "text": " \u00b7 ".join(parts),
        "decision_days_frozen": frozen,
        "sessions": len(window),
        "window": window,
        "unresolvable": unresolvable,
        "missing": {},
    }


# ------------------------------------------------------------------ build
def build(session: str, root: str | Path = DEFAULT_ROOT, now: dt.datetime | None = None) -> dict:
    root = Path(root)
    if not _date(session):
        raise ValueError(f"session must be YYYY-MM-DD, got {session!r}")
    session = _date(session)
    missing: dict[str, str] = {}

    ms = _load_json(root / "web/public/data/market_state.json")
    if not isinstance(ms, dict):
        for key in ("state.router", "state.phase", "state.pct_above_50d"):
            missing[key] = "market_state.json missing or unreadable"
    elif _date(ms.get("session")) != session:
        for key in ("state.router", "state.phase", "state.pct_above_50d"):
            missing[key] = f"market_state.json is for {ms.get('session')}, not {session}"
        ms = None

    router = _value(ms, "router", "state") if isinstance(ms, dict) else None
    phase = _value(ms, "phase") if isinstance(ms, dict) else None
    breadth = _value(ms, "breadth", "pct_above_50d") if isinstance(ms, dict) else None
    if isinstance(ms, dict):
        if not isinstance(router, str):
            missing["state.router"] = "market_state.json router.state is not read"
            router = None
        if not isinstance(phase, str):
            missing["state.phase"] = "market_state.json phase is not read"
            phase = None
        if not _is_num(breadth):
            missing["state.pct_above_50d"] = "market_state.json breadth.pct_above_50d is not read"
            breadth = None
        else:
            breadth = float(breadth)

    closes = _index_closes(root)
    nifty_1m = _index_return(closes, "NIFTY 50", session, missing)
    smallcap_1m = _index_return(closes, "NIFTY SMALLCAP 250", session, missing)
    fii_share, fii_dir, fii_asof = _fii_share(root, session, missing)

    spread = round(nifty_1m - smallcap_1m, 2) if nifty_1m is not None and smallcap_1m is not None else None
    if spread is None:
        missing["state.spread_pct"] = "one of the two index returns is missing"

    small_mid = small_mid_state(smallcap_1m, breadth)
    if small_mid is None and "state.smallcap_1m_pct" not in missing and "state.pct_above_50d" not in missing:
        missing["state.small_mid_state"] = "Smallcap 250 1-month return or breadth is missing"
    large = large_word(nifty_1m)
    if large is None and "state.nifty_1m_pct" not in missing:
        missing["state.large_caps"] = "Nifty 50 1-month return is missing"

    header = header_line(small_mid, large, fii_dir)
    if header is None:
        missing["sentence.header"] = "router read, both index returns or the FII direction is missing"
    numbers = numbers_line(nifty_1m, smallcap_1m, breadth, fii_share, fii_dir, fii_asof=fii_asof, session=session)
    if numbers is None:
        missing["sentence.numbers"] = "one of the breadth, index return or FII inputs is missing"
    implication = implication_line(small_mid, spread)
    if implication is None:
        missing["sentence.implication"] = "the small/mid state or the large-vs-small spread is missing"

    risk = _load_json(root / "config/risk.json")
    risk_profile = risk.get("risk_profile") if isinstance(risk, dict) else None
    if not isinstance(risk_profile, str):
        missing["risk_profile"] = "config/risk.json risk_profile is not read; PILOT is never granted"

    cells_doc = _load_json(root / "design/data/evidence_cells.json")
    cells = cells_doc.get("cells") if isinstance(cells_doc, dict) and isinstance(cells_doc.get("cells"), list) else None
    lanes = None
    if cells is None:
        missing["lanes"] = "design/data/evidence_cells.json missing or unreadable"
    else:
        ipo_doc = _load_json(root / "web/public/data/ipo.json")
        ep_doc = _load_json(root / "web/public/data/ep.json")
        presence_doc = _load_json(root / "web/public/data/presence.json")
        decisions_doc = _latest_decisions_for(root, session)
        lanes = []
        for cell in cells:
            if not isinstance(cell, dict):
                continue
            lane_missing: dict[str, str] = {}
            match = cell.get("match") if isinstance(cell.get("match"), dict) else {}
            source = match.get("source")
            if source == "ipo.json":
                rows, err = _ipo_rows(ipo_doc, match, session)
            elif source == "ep.json":
                rows, err = _ep_rows(ep_doc, match, session)
            elif source == "decisions":
                rows, err = _decision_lane_rows(decisions_doc, match.get("lane") or [], session)
            elif source == "presence.json":
                rows, err = _presence_rows(presence_doc, session)
            else:
                rows, err = [], f"unknown match source {source!r}"
            if err:
                lane_missing["tonight_count"] = err
                lane_missing["examples"] = err
            examples: list[str] = []
            for row in rows:
                sym = row.get("s") or row.get("symbol")
                if isinstance(sym, str) and sym and sym not in examples:
                    examples.append(sym)
                if len(examples) == 3:
                    break
            state_used = lane_state(cell, router, small_mid)
            verdict = None
            if isinstance(cell.get("verdict_by_state"), dict):
                verdict = cell["verdict_by_state"].get(state_used) if state_used else None
            word = verdict.get("word") if isinstance(verdict, dict) else None
            number = verdict.get("number") if isinstance(verdict, dict) else None
            if not isinstance(word, str):
                lane_missing["evidence_word"] = f"no verdict for state {state_used!r} in evidence_cells.json"
                word = None
            if not isinstance(number, str):
                lane_missing["evidence_number"] = "verdict carries no number"
                number = None
            action = action_for(word, cell.get("action_if_promising"), risk_profile)
            if action is None and word is not None:
                lane_missing["action"] = f"no action rule for evidence word {word!r}"
            lane = {
                "id": cell.get("id"),
                "label": cell.get("label"),
                "tonight_count": len(rows) if not err else None,
                "examples": examples,
                "state_used": state_used,
                "state_tag": state_tag(state_used),
                "evidence_word": word,
                "evidence_number": number,
                "action": action,
                "source": cell.get("source"),
                "missing": lane_missing,
                "by_mood": cell.get("by_mood") if isinstance(cell.get("by_mood"), dict) else None,   # DATA_BY_MOOD: from evidence_cells.json
            }
            lanes.append(lane)
            if lane_missing:
                missing[f"lanes.{lane['id']}"] = "; ".join(sorted(set(lane_missing.values())))

    forward = _forward_paper(root, session, missing)
    # DATA_BY_MOOD round 2: every lane's tonight cell is the EFFECTIVE (small/mid) mood column.
    eff_mood = _MC._state_mood(effective_state(router, small_mid))
    for lane_row in lanes or []:
        lane_row["tonight_cell"] = (lane_row.get("by_mood") or {}).get(eff_mood) if eff_mood else None

    built = now or dt.datetime.now(IST)
    if built.tzinfo is None:
        built = built.replace(tzinfo=IST)
    return {
        "schema": SCHEMA,
        "session": session,
        "asof": session,
        "built_at": built.isoformat(timespec="seconds"),
        "state": {
            "router": router,
            "phase": phase,
            "pct_above_50d": breadth,
            "nifty_1m_pct": nifty_1m,
            "smallcap_1m_pct": smallcap_1m,
            "spread_pct": spread,
            "fii_long_share_pct": fii_share,
            "fii_long_share_dir": fii_dir,
            "fii_asof": fii_asof,
            "small_mid_state": small_mid,
            "effective_state": effective_state(router, small_mid),
            "large_caps": large,
        },
        "sentence": {"header": header, "numbers": numbers, "implication": implication},
        "tonight_mood": _MC.tonight_block(session, router, phase, {"small_mid_state": small_mid,
                                                                  "effective_state": effective_state(router, small_mid)}),
        "lanes": lanes,
        "forward_paper": forward,
        "missing": dict(sorted(missing.items())),
    }


def main(argv: list[str] | None = None) -> int:
    configure_utf8_stdio()
    ap = argparse.ArgumentParser(description="Build the TONIGHT decision strip.")
    ap.add_argument("--session", required=True, help="YYYY-MM-DD; every market input is read as of this session")
    ap.add_argument("--root", default=str(DEFAULT_ROOT), help="repo root (default: auto-detected)")
    ap.add_argument("--out", help="output JSON (default: web/public/data/decision_strip.json)")
    ap.add_argument("--quiet", action="store_true")
    args = ap.parse_args(argv)

    root = Path(args.root)
    out = Path(args.out) if args.out else root / OUT_REL
    doc = build(args.session, root)
    write_json_atomic(str(out), doc, indent=1, ensure_ascii=False, newline="\n")
    if not args.quiet:
        summary = {
            "session": doc["session"],
            "asof": doc["asof"],
            "sentence": doc["sentence"],
            "lanes": doc["lanes"],
            "forward_paper": doc["forward_paper"],
            "missing": doc["missing"],
        }
        print(json.dumps(summary, indent=1, ensure_ascii=False))
        print(f"wrote {out}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
