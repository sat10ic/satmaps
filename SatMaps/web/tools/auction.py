"""THE one place that knows which NSE closes are auction prices (build-graph node RB_AUCTION_FIX).

Two different things have been called "the close" in the bhavcopy:
  before 2026-08-03   CLOSE_PRICE = the VWAP of the last 30 minutes of the session, so (CLOSE - AVG_PRICE) says whether the late session lifted price.
  from 2026-08-03     F&O stocks close through a closing auction: CLOSE == LAST_PRICE in 98-99% of F&O rows (1-3% in July). The close is one
                      auction print, so (CLOSE - AVG_PRICE) no longer reads late-session flow. Cash-only stocks are unchanged.
Certain: verified on the bhavcopy twice (see design/agent_briefs/NOTE_TO_POLYMORPHIC_AI_STUDY_2026-10-31.md item 2 and design/POLYMORPHIC_AI_STUDY_2026-10-31.md).

RULE: for an auction-close row, late-session features (LS / late lift, the VW close-vs-VWAP-in-range, any LAST-vs-CLOSE sweep, any kyle / close-based
late-flow feature) are None - never 0 - and never pooled with the pre-switch history. The post-switch quantity (CLOSE - AVG_PRICE)/ADR is its own
feature, key `ls_auction`; it is not LS and no baseline, z-score or count may mix the two.

Assumption: the F&O list is today's fno_symbols.json for every date (no historical membership); a stock that joined F&O after 2026-08-03 is treated as
auction-closed from the switch date. - tell me if wrong.
"""
from __future__ import annotations

import datetime as _dt
import json
import os
import re

AUCTION_SWITCH_DATE = "2026-08-03"       # RB_AUCTION_FIX: first session on which F&O stocks close via the closing auction (bhavcopy CLOSE == LAST_PRICE in 98-99% of F&O rows)
FNO_PATH = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "fno_symbols.json")
AUCTION_NOTE = "close is an auction price since 3 Aug 2026; late-session read unavailable"
# audit m1: each feed refresh writes design/data/feeds/fno_symbols_<asof>.json (membership as of that refresh).
FNO_SNAPSHOT_DIR = os.path.normpath(os.path.join(os.path.dirname(os.path.abspath(FNO_PATH)), "design", "data", "feeds"))
_SNAP_RX = re.compile(r"^fno_symbols_(\d{4}-\d{2}-\d{2})\.json$")

_FNO = None                              # frozenset of upper-case symbols, loaded once; tests may assign a frozenset


def _read_symbols(path: str) -> frozenset:
    with open(path, encoding="utf-8") as fh:
        raw = json.load(fh)
    return frozenset(str(s).strip().upper() for s in (raw if isinstance(raw, list) else raw.get("symbols", [])))


def fno_snapshots(snapshot_dir: str = None) -> dict:
    """{asof: frozenset} for every per-refresh membership snapshot dated on or after AUCTION_SWITCH_DATE."""
    d = snapshot_dir or FNO_SNAPSHOT_DIR
    out = {}
    if not os.path.isdir(d):
        return out
    for name in sorted(os.listdir(d)):
        m = _SNAP_RX.match(name)
        if m and m.group(1) >= AUCTION_SWITCH_DATE:
            out[m.group(1)] = _read_symbols(os.path.join(d, name))
    return out


def fno_symbols(path: str = None) -> frozenset:
    """The F&O symbol set (upper case). With no path: the UNION of the per-refresh snapshots dated on or after 2026-08-03 (audit m1: a
    stock that left F&O after the switch stays auction-closed). With no snapshot yet, falls back to today's fno_symbols.json. Raises when the
    file is missing or the set is empty: a silent empty set would pool two different closes, so this fails loudly instead."""
    global _FNO
    if path is not None:
        return _read_symbols(path)
    if _FNO is None:
        snaps = fno_snapshots()
        union = frozenset().union(*snaps.values()) if snaps else _read_symbols(FNO_PATH)
        if not union:
            raise RuntimeError("no F&O membership snapshot or fno_symbols.json entries: cannot tell which closes are auction prices")
        _FNO = union
    return _FNO


def _session_str(session) -> str:
    if isinstance(session, (_dt.date, _dt.datetime)):
        return session.strftime("%Y-%m-%d")
    return str(session)[:10]


def auction_close(symbol, session) -> bool:
    """True when `symbol` is an F&O stock and `session` (YYYY-MM-DD or a date) is on or after AUCTION_SWITCH_DATE. A missing symbol or session is False
    (nothing to classify)."""
    if not symbol or not session:
        return False
    if _session_str(session) < AUCTION_SWITCH_DATE:
        return False
    return str(symbol).strip().upper() in fno_symbols()
