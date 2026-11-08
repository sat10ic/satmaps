# -*- coding: utf-8 -*-
"""Promote the refreshed IPO identity candidate into the live path the builders read (W4a follow-up).

Live path (read by build_theme_matrix.IPO_IDENTITY_REL and web/tools/build_ipo.NSE_CSV):
  design/data/ipo_in_year_2026-09-23.csv
Candidate (tools/feeds/ipo_identity.py): design/data/feeds/ipo_in_year_candidate.csv

Validation, all of which must pass before anything is written:
  * ipo_identity.meta.json says OK or PARTIAL (a FAILED / missing meta never promotes)
  * the candidate header is byte-identical to the live header, every row has the same column count, symbols are
    non-empty and unique, every `Listed On` parses as DD-MM-YYYY and none is in the future
  * no live symbol is missing from the candidate and the candidate has at least as many rows
  * the candidate's newest listing date is not older than the live file's
Then: the live file is copied to ipo_in_year_2026-09-23.csv.bak_<YYYYMMDD> (an existing backup of the same day is
kept), the candidate is copied over it with the metadata preserved, and design/data/feeds/ipo_identity_promoted.json
records what happened (the freshness strip reads its `asof`).
Exit 0 promoted (or already identical), 1 refused (reason printed and written), 2 nothing to promote.
"""
from __future__ import annotations

import csv
import hashlib
import io
import shutil
import sys
from pathlib import Path

if __package__ in (None, ""):
    sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
    __package__ = "tools.feeds"

from . import feedlib as fl
from .ipo_identity import DATA_FILE, HDR, LIVE_REL

MARKER = "ipo_identity_promoted.json"


def _rows(text: str):
    lines = text.lstrip("﻿").split("\n")
    header = lines[0].rstrip("\r")
    out = []
    for l in lines[1:]:
        if l.strip():
            out.append(next(csv.reader([l.rstrip("\r")])))
    return header, out


def validate(candidate_text: str, live_text: str, today=None) -> list:
    """List of refusal reasons; empty = safe to promote."""
    today = today or fl.today_ist()
    ch, cr = _rows(candidate_text)
    lh, lr = _rows(live_text)
    why = []
    if ch != lh:
        why.append("candidate header differs from the live header")
    if ch != HDR:
        why.append("candidate header differs from the builder's expected header")
    ncol = len(next(csv.reader([ch]))) if ch else 0
    if any(len(r) != ncol for r in cr):
        why.append(f"{sum(1 for r in cr if len(r) != ncol)} candidate rows do not have {ncol} columns")
    syms = [r[1].strip() for r in cr if len(r) > 1]
    if any(not s for s in syms):
        why.append("candidate has an empty symbol")
    if len(set(syms)) != len(syms):
        why.append("candidate has duplicate symbols")
    dates = [fl.parse_date(r[2]) for r in cr if len(r) > 2]
    if any(d is None for d in dates):
        why.append(f"{sum(1 for d in dates if d is None)} candidate listing dates do not parse")
    elif any(d > today for d in dates):
        why.append("candidate has future listing dates")
    live_syms = {r[1].strip() for r in lr if len(r) > 1}
    missing = sorted(live_syms - set(syms))
    if missing:
        why.append(f"{len(missing)} live symbols missing from the candidate: {missing[:5]}")
    if len(cr) < len(lr):
        why.append(f"candidate has fewer rows ({len(cr)}) than the live file ({len(lr)})")
    ld = [fl.parse_date(r[2]) for r in lr if len(r) > 2]
    if dates and ld and None not in dates and None not in ld and max(dates) < max(ld):
        why.append("candidate newest listing date is older than the live file's")
    return why


def promote(*, out_dir=fl.OUT_DIR, live_path=None, today=None) -> dict:
    out_dir = Path(out_dir)
    live_path = Path(live_path) if live_path else fl.ROOT / LIVE_REL
    today = today or fl.today_ist()
    cand = out_dir / DATA_FILE
    meta = fl.read_json(out_dir / "ipo_identity.meta.json") or {}
    res = {"at": fl.now_ist().isoformat(), "live_path": str(LIVE_REL).replace("\\", "/"), "promoted": False}
    if not cand.exists() or meta.get("status") not in fl.GOOD:
        res.update(result="nothing to promote", reason=f"candidate present={cand.exists()}, ipo_identity status={meta.get('status')}")
        return res
    ct = cand.read_text(encoding="utf-8-sig")
    lt = live_path.read_text(encoding="utf-8-sig") if live_path.exists() else None
    sha = hashlib.sha256(cand.read_bytes()).hexdigest()
    if lt is not None:
        if live_path.read_bytes() == cand.read_bytes():
            res.update(result="already identical", promoted=True, candidate_sha256=sha, asof=meta.get("asof"))
            fl.write_json_atomic(out_dir / MARKER, res)
            return res
        why = validate(ct, lt, today)
        if why:
            res.update(result="REFUSED", reasons=why, candidate_sha256=sha)
            fl.write_json_atomic(out_dir / (MARKER.replace(".json", "_refused.json")), res)
            return res
        bak = live_path.with_name(live_path.name + f".bak_{today.strftime('%Y%m%d')}")
        if not bak.exists():
            shutil.copy2(live_path, bak)
        try:
            res["backup"] = str(bak.relative_to(fl.ROOT)).replace("\\", "/")
        except ValueError:                                   # live path outside the repo (tests)
            res["backup"] = str(bak)
    live_path.parent.mkdir(parents=True, exist_ok=True)
    tmp = live_path.with_name(live_path.name + ".part")
    shutil.copy2(cand, tmp)
    tmp.replace(live_path)
    res.update(result="promoted", promoted=True, candidate_sha256=sha, asof=meta.get("asof"),
               rows=len(_rows(ct)[1]), max_listing_date=(meta.get("validation") or {}).get("max_listing_date"))
    fl.write_json_atomic(out_dir / MARKER, res)
    return res


def main(argv=None) -> int:
    ap = fl.base_parser("Validate and promote the IPO identity candidate into the live path.")
    ap.add_argument("--live-file", help="override the live identity CSV path (tests)")
    a = ap.parse_args(argv)
    res = promote(out_dir=Path(a.out_dir), live_path=a.live_file)
    print(f"[ipo_identity promote] {res['result']}" + (f" - {'; '.join(res.get('reasons', []))}" if res.get("reasons") else "")
          + (f" ({res.get('reason')})" if res.get("reason") else "") + (f" backup={res.get('backup')}" if res.get("backup") else ""))
    return 0 if res["promoted"] else (2 if res["result"] == "nothing to promote" else 1)


if __name__ == "__main__":
    sys.exit(main())
