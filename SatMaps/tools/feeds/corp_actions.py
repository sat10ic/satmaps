# -*- coding: utf-8 -*-
"""Corporate-action ex-date feed (EGE_W2, Fable §2.1 / §6 #9).

Tracks ex-dates for splits, bonuses, rights issues, and special dividends so
unadjusted corporate-action price drops are quarantined and do not trigger
false washout, false breakdown, or stop-loss hits in the trading engine.

Endpoints:
  NSE live: https://www.nseindia.com/api/corporates-corporateActions?index=equities
"""
from __future__ import annotations

import csv
import datetime as dt
import io
import json
import re
import sys
from pathlib import Path
from typing import Any, Optional, Sequence, Union

if __package__ in (None, ""):
    sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
    __package__ = "tools.feeds"

from . import feedlib as fl
from .nse_http import OUT_DIR, FeedFetchError, default_client

NAME = "corp_actions"
DATA_FILE = f"{NAME}.jsonl"
META_FILE = f"{NAME}.meta.json"
MAX_LAG_DAYS = 7
URL = "https://www.nseindia.com/api/corporates-corporateActions?index=equities"

SYM_RX = re.compile(r"^[A-Z0-9][A-Z0-9&\-\.]*$")

SPLIT_RX = re.compile(r"\b(SPLIT|SUB-?DIVISION|SUB DIVISION)\b", re.I)
BONUS_RX = re.compile(r"\bBONUS\b", re.I)
RIGHTS_RX = re.compile(r"\bRIGHTS\b", re.I)
SPECIAL_DIV_RX = re.compile(r"\bSPECIAL\s+DIVIDEND\b", re.I)
DIV_RX = re.compile(r"\bDIVIDEND\b", re.I)

# Ratio regex like "1:1", "1:2", "2:1", "5:10"
RATIO_RX = re.compile(r"\b(\d+)\s*[:/]\s*(\d+)\b")
# Face value split like "from Rs 10 to Rs 2"
FV_RX = re.compile(r"FROM\s+RS\.?\s*(\d+(?:\.\d+)?)\s+TO\s+RS\.?\s*(\d+(?:\.\d+)?)", re.I)


def classify_action(subject: str) -> tuple[str, Optional[float]]:
    """Determine action_type and estimated price adjustment factor from announcement subject."""
    subj = str(subject or "").upper()

    # 1. Split
    if SPLIT_RX.search(subj):
        m_fv = FV_RX.search(subj)
        if m_fv:
            try:
                old_fv = float(m_fv.group(1))
                new_fv = float(m_fv.group(2))
                if old_fv > 0:
                    return "SPLIT", round(new_fv / old_fv, 6)
            except ValueError:
                pass
        m_r = RATIO_RX.search(subj)
        if m_r:
            try:
                num = float(m_r.group(1))
                den = float(m_r.group(2))
                if num > 0 and den > 0:
                    return "SPLIT", round(num / den, 6)
            except ValueError:
                pass
        return "SPLIT", None

    # 2. Bonus
    if BONUS_RX.search(subj):
        m_r = RATIO_RX.search(subj)
        if m_r:
            try:
                bonus_qty = float(m_r.group(1))
                existing_qty = float(m_r.group(2))
                if (bonus_qty + existing_qty) > 0:
                    return "BONUS", round(existing_qty / (bonus_qty + existing_qty), 6)
            except ValueError:
                pass
        return "BONUS", None

    # 3. Rights
    if RIGHTS_RX.search(subj):
        return "RIGHTS", None

    # 4. Dividends
    if SPECIAL_DIV_RX.search(subj):
        return "SPECIAL_DIVIDEND", None
    if DIV_RX.search(subj):
        return "DIVIDEND", None

    return "OTHER", None


def parse_corp_actions(payload: Union[str, bytes, dict, list], as_of: Optional[dt.date] = None, source_url: str = URL) -> tuple[list[dict], int]:
    """Parse corporate actions into canonical records."""
    rows = []
    dropped = 0
    asof_date = as_of or fl.today_ist()
    asof_str = asof_date.isoformat()

    if isinstance(payload, bytes):
        payload = payload.decode("utf-8", errors="replace")

    if isinstance(payload, str):
        text = payload.lstrip("\ufeff").strip()
        if text.startswith("[") or text.startswith("{"):
            try:
                payload = json.loads(text)
            except ValueError:
                pass

    if isinstance(payload, list):
        for item in payload:
            if not isinstance(item, dict):
                dropped += 1
                continue
            sym = str(item.get("symbol") or item.get("SYMBOL") or "").strip().upper()
            if not SYM_RX.match(sym):
                dropped += 1
                continue
            subj = str(item.get("subject") or item.get("purpose") or item.get("SUBJECT") or "").strip()
            raw_ex = item.get("exDate") or item.get("ex_date") or item.get("EX_DATE")
            ex_date = fl.parse_date(raw_ex)
            if ex_date is None:
                dropped += 1
                continue
            act_type, factor = classify_action(subj)
            rows.append({
                "symbol": sym,
                "ex_date": ex_date.isoformat(),
                "action_type": act_type,
                "subject": subj,
                "factor": factor,
                "record_date": str(item.get("recDate") or item.get("record_date") or "") or None,
                "as_of": asof_str,
                "source_url": source_url,
            })
    elif isinstance(payload, (str, io.StringIO)):
        reader = csv.reader(io.StringIO(payload) if isinstance(payload, str) else payload)
        lines = [r for r in reader if any(str(c).strip() for c in r)]
        if not lines:
            return [], 0
        header = [str(c).strip().upper() for c in lines[0]]
        sym_col = next((i for i, h in enumerate(header) if "SYMBOL" in h), None)
        ex_col = next((i for i, h in enumerate(header) if "EX" in h and "DATE" in h), None)
        subj_col = next((i for i, h in enumerate(header) if "SUBJ" in h or "PURPOSE" in h), None)

        if sym_col is None or ex_col is None:
            raise FeedFetchError(f"corp actions CSV missing Symbol or Ex-Date column: {header[:6]}", url=source_url)

        for line in lines[1:]:
            if len(line) <= max(sym_col, ex_col):
                dropped += 1
                continue
            sym = str(line[sym_col]).strip().upper()
            if not SYM_RX.match(sym):
                dropped += 1
                continue
            ex_date = fl.parse_date(line[ex_col])
            if ex_date is None:
                dropped += 1
                continue
            subj = str(line[subj_col]).strip() if (subj_col is not None and subj_col < len(line)) else ""
            act_type, factor = classify_action(subj)
            rows.append({
                "symbol": sym,
                "ex_date": ex_date.isoformat(),
                "action_type": act_type,
                "subject": subj,
                "factor": factor,
                "record_date": None,
                "as_of": asof_str,
                "source_url": source_url,
            })
    else:
        raise FeedFetchError(f"unsupported payload type: {type(payload)}", url=source_url)

    # Sort rows by ex_date descending, then symbol
    rows.sort(key=lambda x: (x["ex_date"], x["symbol"]), reverse=True)
    return rows, dropped


def is_quarantined_ex_date(
    sym: str,
    session: Union[dt.date, str],
    actions: Sequence[dict],
    window_days: int = 1
) -> tuple[bool, Optional[str]]:
    """Check whether session is on or adjacent to a major unadjusted corporate action ex-date (SPLIT, BONUS, RIGHTS)."""
    s_date = fl.parse_date(session)
    if s_date is None:
        return False, None
    target_sym = str(sym).strip().upper()

    for act in actions:
        if act.get("symbol") != target_sym:
            continue
        act_type = act.get("action_type")
        if act_type not in ("SPLIT", "BONUS", "RIGHTS"):
            continue
        ex_date = fl.parse_date(act.get("ex_date"))
        if ex_date is None:
            continue
        if abs((s_date - ex_date).days) <= window_days:
            return True, f"Corporate action ({act_type}) on ex-date {ex_date.isoformat()}: unadjusted gap quarantined"

    return False, None


def run(
    as_of: Optional[dt.date] = None,
    client: Any = None,
    out_dir: Path = OUT_DIR,
    payload: Optional[Union[str, bytes, dict, list]] = None,
    dry_run: bool = False
) -> dict:
    """Fetch/parse corporate actions and update feed registry."""
    asof_date = as_of or fl.today_ist()
    c = client or default_client()
    url = URL
    err = None

    if payload is None:
        try:
            payload = c.get_json(url)
        except Exception as e:
            err = str(e)

    if err:
        return fl.finish_feed(
            NAME,
            out_dir=out_dir,
            data_file=DATA_FILE,
            rows=[],
            status=fl.FAILED,
            reason=f"failed fetching corporate actions: {err}",
            asof=asof_date.isoformat(),
            source_urls=[url],
            dry_run=dry_run
        )

    try:
        rows, dropped = parse_corp_actions(payload, as_of=asof_date, source_url=url)
    except Exception as e:
        return fl.finish_feed(
            NAME,
            out_dir=out_dir,
            data_file=DATA_FILE,
            rows=[],
            status=fl.FAILED,
            reason=f"parsing error: {e}",
            asof=asof_date.isoformat(),
            source_urls=[url],
            dry_run=dry_run
        )

    if not rows:
        return fl.finish_feed(
            NAME,
            out_dir=out_dir,
            data_file=DATA_FILE,
            rows=[],
            status=fl.FAILED,
            reason="zero corporate action rows parsed",
            asof=asof_date.isoformat(),
            source_urls=[url],
            dry_run=dry_run
        )

    fl.stamp_pit(rows, key=lambda r: (r["symbol"], r["ex_date"], r["action_type"], r["subject"]),
                 prev_rows=fl.read_jsonl(Path(out_dir) / DATA_FILE))                # audit m2: published_at / first_seen_at
    return fl.finish_feed(
        NAME,
        out_dir=out_dir,
        data_file=DATA_FILE,
        rows=rows,
        status=fl.OK,
        asof=asof_date.isoformat(),
        source_urls=[url],
        extra={"dropped_rows": dropped, "actions_count": len(rows)},
        dry_run=dry_run
    )


def main(argv=None) -> int:
    """CLI (RB_OPS 1): python tools/feeds/<this file> [--dry-run] [--out-dir DIR]. Exit 0 = OK, 2 = PARTIAL, 1 = FAILED, 3 = BLOCKED.
    A run with no rows is FAILED (finish_feed fails closed), so the nightly can no longer report a silent no-op as success."""
    fl.configure_stdio()
    ap = fl.base_parser(__doc__.strip().splitlines()[0] if __doc__ else NAME)
    a = ap.parse_args(argv)
    meta = run(out_dir=Path(a.out_dir), dry_run=a.dry_run)
    fl.print_meta(meta)
    return fl.exit_code(meta)


if __name__ == "__main__":
    sys.exit(main())
