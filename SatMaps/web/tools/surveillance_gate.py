# -*- coding: utf-8 -*-
"""Surveillance gate & safety sizing (EGE_W2, Fable §2.1 / §6 #9).

Enforces:
1. Staleness age check on surveillance.json (age < 5 calendar days vs session, enforced in replays too).
2. ASM Stage 1 size cap: 0.5x position sizing for ASM-1 names when NOT in F&O (cash only).
3. Hard veto: GSM (any stage) and ASM Stage >= 2 remain hard blocks (size 0.0).
"""
from __future__ import annotations

import datetime as dt
import json
import os
import re
from pathlib import Path
from typing import Any, Optional, Sequence, Union

DEFAULT_MAX_AGE_DAYS = 5
BLOCK_TOKENS = frozenset({'T2T', 'BE', 'BZ', 'CIRCUIT_2PCT', 'GSM', 'ASM2', 'ASM3', 'ASM4'})

_MONTHS = {m: i + 1 for i, m in enumerate("JAN FEB MAR APR MAY JUN JUL AUG SEP OCT NOV DEC".split())}


def parse_surveillance_date(val: Any) -> Optional[dt.date]:
    """Parse date from surveillance artifact ('21-Sep-2026', '2026-09-21', or ISO datetime)."""
    if not val:
        return None
    if isinstance(val, dt.datetime):
        return val.date()
    if isinstance(val, dt.date):
        return val
    s = str(val).strip()
    if not s or s in ('None', 'null', 'NA'):
        return None
    # ISO YYYY-MM-DD
    m_iso = re.match(r'^(\d{4})-(\d{2})-(\d{2})', s)
    if m_iso:
        try:
            return dt.date(int(m_iso.group(1)), int(m_iso.group(2)), int(m_iso.group(3)))
        except ValueError:
            return None
    # Verbatim NSE '21-Sep-2026' or '21-Sep-2026 08:04:02'
    m_nse = re.match(r'^(\d{1,2})[-/ ]([A-Za-z]{3})[-/ ](\d{4})', s)
    if m_nse and m_nse.group(2).upper() in _MONTHS:
        try:
            return dt.date(int(m_nse.group(3)), _MONTHS[m_nse.group(2).upper()], int(m_nse.group(1)))
        except ValueError:
            return None
    return None


def check_surveillance_staleness(
    doc: Optional[dict],
    as_of: Optional[Union[dt.date, str]] = None,
    max_age_days: int = DEFAULT_MAX_AGE_DAYS
) -> dict:
    """Check whether surveillance artifact is stale relative to as_of date.
    
    Returns:
      dict(stale=bool, age_days=int, asof=str|None, reason=str|None)
    """
    if as_of is None:
        as_of_date = dt.date.today()
    elif isinstance(as_of, str):
        as_of_date = parse_surveillance_date(as_of) or dt.date.today()
    else:
        as_of_date = as_of

    if not isinstance(doc, dict) or not doc:
        return {
            "stale": True,
            "age_days": 999,
            "asof": None,
            "reason": "surveillance artifact is missing or empty"
        }

    raw_date = doc.get("asof") or doc.get("fetched_at")
    parsed_asof = parse_surveillance_date(raw_date)
    if parsed_asof is None:
        return {
            "stale": True,
            "age_days": 999,
            "asof": str(raw_date) if raw_date else None,
            "reason": f"surveillance date {raw_date!r} could not be parsed"
        }

    age_days = (as_of_date - parsed_asof).days
    if age_days > max_age_days:
        return {
            "stale": True,
            "age_days": age_days,
            "asof": parsed_asof.isoformat(),
            "reason": f"surveillance asof {parsed_asof.isoformat()} is {age_days} days old (max {max_age_days}d)"
        }
    return {
        "stale": False,
        "age_days": max(0, age_days),
        "asof": parsed_asof.isoformat(),
        "reason": None
    }


def load_fno_symbols(path: Optional[str] = None) -> frozenset[str]:
    """Load F&O symbol set from fno_symbols.json."""
    if not path:
        # Default root path relative to this file
        here = Path(__file__).resolve().parent
        root = here.parents[1]  # SatMaps/
        cand = root / "fno_symbols.json"
        if not cand.exists():
            cand = here / "fno_symbols.json"
        path = str(cand)
    try:
        data = json.loads(Path(path).read_text(encoding="utf-8"))
        if isinstance(data, list):
            return frozenset(str(x).strip().upper() for x in data if x)
    except (OSError, ValueError):
        pass
    return frozenset()


def surveillance_size_cap(
    sym: str,
    hazards: Sequence[str] = (),
    fno_symbols: Optional[Union[set, frozenset]] = None,
    stage_num: Optional[int] = None
) -> float:
    """Calculate sizing multiplier (0.0 to 1.0) under surveillance rules:
    - 0.0: GSM or ASM stage >= 2 (hard blocked)
    - 0.5: ASM stage 1 on non-F&O names (cash-only names receive 0.5x size cap)
    - 1.0: Clean or ASM stage 1 on F&O names (covered by exchange derivative margin)
    """
    sym = str(sym).strip().upper()
    hz_set = {str(h).strip().upper() for h in hazards or []}
    fno = fno_symbols if fno_symbols is not None else load_fno_symbols()

    # 1. Hard vetoes: GSM or ASM2+
    if any(h in BLOCK_TOKENS for h in hz_set):
        return 0.0
    if stage_num is not None and stage_num >= 2:
        return 0.0

    # 2. ASM stage 1
    is_asm1 = ("ASM1" in hz_set) or (stage_num == 1) or any("ASM STAGE 1" in h for h in hz_set)
    if is_asm1:
        # If in F&O: 1.0; if cash-only: 0.5x cap
        return 1.0 if sym in fno else 0.5

    return 1.0
