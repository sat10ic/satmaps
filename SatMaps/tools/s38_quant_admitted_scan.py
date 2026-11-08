#!/usr/bin/env python3
"""S-38 admitted-path scan — Quant preset over the ADMITTED FYERS source (DEC-085).

Builds the dated futures universe from the public FYERS symbol master (real expiries),
pulls 15-minute candles for the scan session via the FYERS REST history path, and
evaluates the EXACT source rule tree (1.5 multiplier + SIGNED denominator preserved;
=1/=2 are the day-ordinal first two candles) into ONE result payload that the product's
Quant preset renders (cards / table / detail).

What this tool deliberately does NOT do:
  * never print, log or embed any credential VALUE (SecretGuard scans the payload);
  * never flip any gate — it REFUSES to run unless SATMAPS_S39_ADMITTED == "1"
    (read file-first from ../.env, same resolver convention as the S-39 lane);
  * never claim tested performance — outcomes are rule matches only.

Conventions reused from tools/s39_fyers_admission.py (S-39): file-first credential
resolution, fetch_symbol_master / parse_symbol_master / universe_from_master, the
SOURCE_RULE tree, build_row / evaluate_row / evaluate, bar_bounds / session handling.

CLI:  python tools/s38_quant_admitted_scan.py --session 2026-10-01
        --out design/data/S38_QUANT_SCAN_2026-10-01.json
"""
from __future__ import annotations

import argparse
import csv
import datetime as dt
import io
import json
import sys
import time
from pathlib import Path
from typing import Any, Dict, List, Optional, Sequence, Tuple

HERE = Path(__file__).resolve().parent
REPO = HERE.parent
sys.path.insert(0, str(HERE))

from s39_fyers_admission import (  # noqa: E402  (path set above)
    BARS_PER_FULL_DAY,
    ERROR,
    FALSE,
    IST,
    SOURCE_RULE,
    TRUE,
    UNAVAILABLE,
    FyersRest,
    SecretGuard,
    bar_bounds,
    build_row,
    evaluate,
    eval_node,
    fetch_symbol_master,
    first_two_candles_of_session,
    parse_symbol_master,
    read_env_file,
    sort_candles,
    universe_from_master,
)

#: Observed index underlyings in the NSE_FO master (not stock futures; excluded from the
#: stock-futures universe and recorded, never silently dropped).
INDEX_UNDERLYINGS = ("NIFTY", "BANKNIFTY", "FINNIFTY", "MIDCPNIFTY", "NIFTYNXT50", "NIFTYFPI")

REASON_NO_CANDLES = "no_candles_for_session"
REASON_PROVIDER_ERROR = "provider_error"
REASON_SESSION_MISMATCH = "session_mismatch"

STATE = {TRUE: "matched", FALSE: "not matched", UNAVAILABLE: "unavailable", ERROR: "error"}


# ---------------------------------------------------------------------------
# 1. Gate + credentials (file-first, same convention as the S-39 lane)
# ---------------------------------------------------------------------------

def gate_enabled(env_path: Path) -> bool:
    """SATMAPS_S39_ADMITTED must be "1". .env FILE wins; inherited env is fallback."""
    file_env = read_env_file(env_path)
    v = file_env.get("SATMAPS_S39_ADMITTED", "").strip()
    if not v:
        import os
        v = os.environ.get("SATMAPS_S39_ADMITTED", "").strip()
    return v == "1"


# ---------------------------------------------------------------------------
# 2. Dated universe from the public symbol master
# ---------------------------------------------------------------------------

def stock_underlyings_from_master(text: str, exclusions: Sequence[str] = INDEX_UNDERLYINGS) -> List[str]:
    """All NSE_FO futures underlyings in the master snapshot minus the index set."""
    reader = csv.reader(io.StringIO(text))
    seen = set()
    for row in reader:
        if len(row) >= 17 and row[16] == "XX" and row[8].strip().isdigit():
            seen.add(row[13])
    return sorted(seen - set(exclusions))


def build_dated_universe(text: str, as_of: str,
                         exclusions: Sequence[str] = INDEX_UNDERLYINGS) -> Dict[str, Any]:
    """Dated stock-futures universe: per underlying the nearest master-listed expiry >= as_of.

    Membership logic is REAL (master rows, real expiry epochs); the excluded index
    underlyings are recorded explicitly. Uses the S-39 parser/conventions unchanged.
    """
    stock = stock_underlyings_from_master(text, exclusions)
    parsed = parse_symbol_master(text, (), stock)
    uni = universe_from_master(parsed, stock, as_of)
    expiry_dist: Dict[str, int] = {}
    for m in uni["members"]:
        expiry_dist[m["master_expiry"]] = expiry_dist.get(m["master_expiry"], 0) + 1
    return {
        "as_of": as_of,
        "members": sorted(uni["members"], key=lambda m: m["symbol"]),
        "underlying_count": len(stock),
        "excluded_index_underlyings": sorted(set(exclusions)),
        "expiry_distribution": {k: expiry_dist[k] for k in sorted(expiry_dist)},
        "method": uni["derivation"],
        "validity_note": uni["validity_note"],
        "parsed_meta": {
            "row_count": parsed["row_count"],
            "malformed_rows": parsed["malformed_rows"],
            "futures_row_count": parsed["futures_row_count"],
            "sha256": parsed["sha256"],
            "col7_observed_values": parsed["col7_observed_values"],
        },
    }


# ---------------------------------------------------------------------------
# 3. Candle fetch (bounded, cached, throttled)
# ---------------------------------------------------------------------------

def _cache_key(symbol: str, session: str) -> str:
    return f"{symbol}|{session}"


def load_cache(path: Path) -> Dict[str, Dict[str, Any]]:
    out: Dict[str, Dict[str, Any]] = {}
    if path.exists():
        for line in path.read_text(encoding="utf-8").splitlines():
            line = line.strip()
            if not line:
                continue
            try:
                rec = json.loads(line)
                out[_cache_key(rec["symbol"], rec["session"])] = rec
            except Exception:
                continue  # a torn last line never kills the scan
    return out


def append_cache(path: Path, rec: Dict[str, Any]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("a", encoding="utf-8") as fh:
        fh.write(json.dumps(rec, separators=(",", ":"), sort_keys=True) + "\n")


def fetch_candles(rest: FyersRest, members: Sequence[Dict[str, Any]], session: str,
                  cache_path: Path, sleep_s: float, refresh: bool = False,
                  max_symbols: int = 0) -> Tuple[Dict[str, Dict[str, Any]], Dict[str, Any]]:
    """Fetch 15-min candles per member with a JSONL resume cache + throttle."""
    cache = {} if refresh else load_cache(cache_path)
    todo_all = [m for m in members if _cache_key(m["symbol"], session) not in cache]
    reused = len(members) - len(todo_all)
    todo = todo_all[:max_symbols] if max_symbols else todo_all
    fetched = 0
    errors = 0
    started = dt.datetime.now(IST)
    for i, m in enumerate(todo, 1):
        sym = m["symbol"]
        rec = rest.history(sym, session, "15", include_candles=True)
        rec["session"] = session
        rec["fetchedAt"] = dt.datetime.now(IST).isoformat(timespec="seconds")
        append_cache(cache_path, rec)
        cache[_cache_key(sym, session)] = rec
        fetched += 1
        if rec.get("s") != "ok":
            errors += 1
        if i % 25 == 0 or i == len(todo):
            print(f"  [{i}/{len(todo)}] fetched={fetched} reused={reused} "
                  f"provider_errors={errors} last={sym} s={rec.get('s')} candles={rec.get('candle_count')}",
                  flush=True)
        if sleep_s > 0 and i < len(todo):
            time.sleep(sleep_s)
    return cache, {
        "requested": len(members),
        "fetched": fetched,
        "reused_from_cache": reused,
        "provider_errors": errors,
        "startedAt": started.isoformat(timespec="seconds"),
        "finishedAt": dt.datetime.now(IST).isoformat(timespec="seconds"),
    }


# ---------------------------------------------------------------------------
# 4. Evaluation row assembly (exact source tree via the S-39 evaluator)
# ---------------------------------------------------------------------------

def session_end_epoch(session: str) -> int:
    """Epoch at 00:00 IST of the day AFTER the session (all session bars are closed)."""
    day = dt.date.fromisoformat(session)
    return int(dt.datetime.combine(day + dt.timedelta(days=1), dt.time(0, 0), tzinfo=IST).timestamp())


def eval_row_for(member: Dict[str, Any], rec: Optional[Dict[str, Any]], session: str) -> Dict[str, Any]:
    """One evaluation row for the S-39 evaluator; _reason carries the missing-data state."""
    row: Dict[str, Any] = {"symbol": member["symbol"], "session": session}
    if rec is None:
        row["_reason"] = REASON_NO_CANDLES
        return row
    candles = rec.get("candles") or []
    sessions_seen = sorted({dt.datetime.fromtimestamp(int(c["epoch"]), IST).date().isoformat()
                            for c in candles})
    if rec.get("s") == "error":
        row["_reason"] = REASON_PROVIDER_ERROR
        return row
    if not candles:
        row["_reason"] = REASON_NO_CANDLES
        return row
    if sessions_seen and sessions_seen != [session]:
        row["_reason"] = REASON_SESSION_MISMATCH
        return row
    built = build_row(member["symbol"], session, candles, in_universe=True,
                      universe_known=True, data_through_epoch=session_end_epoch(session))
    if built.get("_reason"):
        row["_reason"] = built["_reason"]
        return row
    row.update({k: built[k] for k in ("O1", "H1", "L1", "C1", "C2")})
    row["_bar1"] = built.get("_bar1")
    row["_bar2"] = built.get("_bar2")
    return row


def legs_for(row: Dict[str, Any]) -> Optional[Dict[str, Any]]:
    """Leg-by-leg results using the EXACT source sub-trees (never re-derived by hand)."""
    if not all(k in row for k in ("O1", "H1", "L1", "C1", "C2")):
        return None
    tree = SOURCE_RULE["tree"]
    leg1_node, leg2_node, any_node = tree["children"]
    O1, H1, L1, C1, C2 = (row["O1"], row["H1"], row["L1"], row["C1"], row["C2"])
    den = C1 - O1
    r6 = lambda v: round(v, 6) if isinstance(v, float) else v  # display rounding only
    return {
        "leg1": {
            "expr": "C1 <= O1 * 1.5",
            "lhs": C1, "rhs": r6(O1 * 1.5),
            "result": eval_node(leg1_node, row)[0],
        },
        "leg2": {
            "expr": "(O1 - L1) / (C1 - O1) >= 2 (signed denominator)",
            "numerator": r6(O1 - L1), "denominator": r6(den),
            "ratio": r6((O1 - L1) / den) if den != 0 else None,
            "result": eval_node(leg2_node, row)[0],
        },
        "leg3": {
            "expr": "ANY: C2 > H1 or C2 < L1",
            "above": {"expr": "C2 > H1", "lhs": C2, "rhs": H1, "result": eval_node(any_node["children"][0], row)[0]},
            "below": {"expr": "C2 < L1", "lhs": C2, "rhs": L1, "result": eval_node(any_node["children"][1], row)[0]},
            "result": eval_node(any_node, row)[0],
        },
    }


def shape_description(row: Dict[str, Any]) -> Optional[str]:
    """Plain-language description of the two candles. A description, never a score."""
    if not all(k in row for k in ("O1", "H1", "L1", "C1", "C2")):
        return None
    O1, H1, L1, C1, C2 = (row["O1"], row["H1"], row["L1"], row["C1"], row["C2"])
    b1 = row.get("_bar1", {})
    b2 = row.get("_bar2", {})
    where = "above" if C1 > O1 else ("below" if C1 < O1 else "at")
    pct = ((C1 - O1) / O1 * 100.0) if O1 else 0.0
    parts = [
        f"First candle {b1.get('bounds', ['', ''])[0][11:16]}-{b1.get('bounds', ['', ''])[1][11:16]} IST: "
        f"open {O1:g}, close {C1:g} ({where} open, {pct:+.2f}%), high {H1:g}, low {L1:g}."
    ]
    den = C1 - O1
    if den != 0:
        parts.append(f"Signed low-to-close ratio (open - low) / (close - open) = "
                     f"{(O1 - L1) / den:.2f} (rule needs >= 2).")
    else:
        parts.append("Signed low-to-close ratio undefined (close equals open).")
    if C2 > H1:
        parts.append(f"Second candle {b2.get('bounds', ['', ''])[0][11:16]}-{b2.get('bounds', ['', ''])[1][11:16]} IST "
                     f"closed {C2:g}, ABOVE the first candle high {H1:g}.")
    elif C2 < L1:
        parts.append(f"Second candle {b2.get('bounds', ['', ''])[0][11:16]}-{b2.get('bounds', ['', ''])[1][11:16]} IST "
                     f"closed {C2:g}, BELOW the first candle low {L1:g}.")
    else:
        parts.append(f"Second candle {b2.get('bounds', ['', ''])[0][11:16]}-{b2.get('bounds', ['', ''])[1][11:16]} IST "
                     f"closed {C2:g}, inside the first candle range {L1:g}-{H1:g}.")
    return " ".join(parts)


def payload_row(member: Dict[str, Any], rec: Optional[Dict[str, Any]], row: Dict[str, Any],
                outcome: str, reason: Optional[str]) -> Dict[str, Any]:
    """Assemble one product result row (the detail's actual dated candles live here)."""
    out: Dict[str, Any] = {
        "symbol": member["symbol"],
        "underlying": member["underlying"],
        "expiry": member["master_expiry"],
        "session": row.get("session"),
        "outcome": outcome,
        "state": STATE[outcome],
        "reason": reason,
        "O1": row.get("O1"), "H1": row.get("H1"), "L1": row.get("L1"),
        "C1": row.get("C1"), "C2": row.get("C2"),
    }
    if rec is not None:
        out["provider"] = {"s": rec.get("s"), "code": rec.get("code"),
                           "message": (rec.get("message") or "")[:160]}
    if rec is not None and rec.get("candles"):
        candles = sort_candles(rec["candles"])
        out["candles"] = [[int(c["epoch"]), c["open"], c["high"], c["low"], c["close"], c["volume"]]
                          for c in candles]
        out["barCount"] = len(candles)
        out["firstBarStart"] = bar_bounds(int(candles[0]["epoch"]))[0]
        out["lastBarStart"] = bar_bounds(int(candles[-1]["epoch"]))[0]
    if row.get("_bar1"):
        b1, b2 = row["_bar1"], row["_bar2"]
        out["bar1"] = {"epoch": b1["epoch"], "bounds": list(b1["bounds"]),
                       "open": row["O1"], "high": row["H1"], "low": row["L1"], "close": row["C1"],
                       "volume": (candles[0]["volume"] if rec is not None and rec.get("candles") else None)}
        out["bar2"] = {"epoch": b2["epoch"], "bounds": list(b2["bounds"]),
                       "open": (candles[1]["open"] if rec is not None and rec.get("candles") else None),
                       "high": (candles[1]["high"] if rec is not None and rec.get("candles") else None),
                       "low": (candles[1]["low"] if rec is not None and rec.get("candles") else None),
                       "close": row["C2"],
                       "volume": (candles[1]["volume"] if rec is not None and rec.get("candles") else None)}
    out["legs"] = legs_for(row)
    out["shape"] = shape_description(row)
    return out


# ---------------------------------------------------------------------------
# 5. Payload assembly
# ---------------------------------------------------------------------------

def assemble_payload(universe: Dict[str, Any], members: Sequence[Dict[str, Any]],
                     cache: Dict[str, Dict[str, Any]], session: str,
                     master_meta: Dict[str, Any], scan_meta: Dict[str, Any]) -> Dict[str, Any]:
    eval_rows: List[Dict[str, Any]] = []
    recs: List[Optional[Dict[str, Any]]] = []
    for m in members:
        rec = cache.get(_cache_key(m["symbol"], session))
        recs.append(rec)
        eval_rows.append(eval_row_for(m, rec, session))
    evaluated = evaluate(SOURCE_RULE, eval_rows, gate_on=True)  # partition asserted inside
    rows = [payload_row(m, rec, row, evaluated["outcomes"][i], evaluated["reasons"][i])
            for i, (m, rec, row) in enumerate(zip(members, recs, eval_rows))]
    counts = dict(evaluated["counts"])
    assert (counts["matched"] + counts["notMatched"] + counts["unavailable"] + counts["error"]
            == counts["total"] == len(rows)), "count partition violated"
    with_candles = sum(1 for r in rows if r.get("candles"))
    return {
        "payloadVersion": "screener-result/1.0",
        "status": "admitted",
        "preset": {
            "id": SOURCE_RULE["id"],
            "version": SOURCE_RULE["version"],
            "name": "Quant",
            "source": SOURCE_RULE["source"],
            "sourceChecked": SOURCE_RULE["sourceChecked"],
            "timeframe": SOURCE_RULE["timeframe"],
            "fields": list(SOURCE_RULE["fields"]),
            "ruleSummary": ("All of: first 15-minute close <= open x 1.5; (open - low) / (close - open) >= 2 "
                            "with the signed denominator. Then either: second 15-minute close > first high, "
                            "or second close < first low."),
        },
        "universe": {
            "kind": "NSE stock futures - master-built dated universe",
            "method": universe["method"],
            "asOf": universe["as_of"],
            "memberCount": len(members),
            "underlyingCount": universe["underlying_count"],
            "expiries": universe["expiry_distribution"],
            "excludedIndexUnderlyings": universe["excluded_index_underlyings"],
            "master": {
                "url": master_meta.get("url_used"),
                "sha256": universe["parsed_meta"]["sha256"],
                "fetchedAt": master_meta.get("fetchedAt"),
                "rowCount": universe["parsed_meta"]["row_count"],
                "futuresRowCount": universe["parsed_meta"]["futures_row_count"],
                "col7ObservedValues": universe["parsed_meta"]["col7_observed_values"],
            },
            "validityNote": universe["validity_note"],
            "gaps": [
                "membership = nearest master-listed expiry >= asOf per stock underlying; a current master "
                "snapshot has no historical vintage, so it cannot date a universe before its earliest listed expiry",
                "index futures excluded by an explicit observed set; weekly contracts and holiday expiry "
                "shifts are not modelled",
            ],
        },
        "session": session,
        "sessionSelection": scan_meta.get("sessionSelection"),
        "dataThrough": session,
        "freshness": {
            "class": "unverified",
            "note": ("Provider feed timing class not established (no in-session observation yet). "
                     "No SLA is implied by this scan."),
        },
        "scan": {
            "provider": "FYERS REST /history (resolution 15, cont_flag=1)",
            "gate": "SATMAPS_S39_ADMITTED=1 (DEC-085, 2026-10-04)",
            "tool": "tools/s38_quant_admitted_scan.py",
            "requested": len(members),
            "withCandles": with_candles,
            "withoutCandles": len(members) - with_candles,
            "candlesFetched": sum(len(r.get("candles") or []) for r in rows),
            **{k: v for k, v in scan_meta.items() if k != "sessionSelection"},
        },
        "columns": [
            {"key": "symbol", "label": "Symbol"},
            {"key": "state", "label": "Rule state"},
            {"key": "O1", "label": "O1"},
            {"key": "H1", "label": "H1"},
            {"key": "L1", "label": "L1"},
            {"key": "C1", "label": "C1"},
            {"key": "C2", "label": "C2"},
        ],
        "rows": rows,
        "counts": counts,
        "notes": [
            "One result population: the compact cards, the table and the detail panel all read these rows.",
            "Outcomes are RULE MATCHES only; tested performance is NOT EVALUATED anywhere in this scan.",
            "Unavailable/error rows are missing-data states, never zero-match rows.",
        ],
    }


# ---------------------------------------------------------------------------
# 6. CLI
# ---------------------------------------------------------------------------

def main(argv: Optional[Sequence[str]] = None) -> int:
    ap = argparse.ArgumentParser(description="S-38 admitted-path Quant scan (no secrets, no gate flips)")
    ap.add_argument("--session", default="2026-10-01",
                    help="trading session to scan (YYYY-MM-DD); default = 2026-10-01")
    ap.add_argument("--as-of", default=None, help="universe as-of date (default: session)")
    ap.add_argument("--out", default=None, help="payload path (default: design/data/S38_QUANT_SCAN_<session>.json)")
    ap.add_argument("--cache", default=None, help="resume cache JSONL (default: tmp/s38_quant_scan_cache_<session>.jsonl)")
    ap.add_argument("--sleep", type=float, default=0.32, help="throttle seconds between provider calls")
    ap.add_argument("--max-symbols", type=int, default=0, help="bounded run (0 = all members)")
    ap.add_argument("--refresh", action="store_true", help="ignore the cache and refetch every member")
    args = ap.parse_args(argv)

    env_path = REPO.parent / ".env"
    if not gate_enabled(env_path):
        print("refusing: SATMAPS_S39_ADMITTED != 1 (file-first). The admitted scan cannot run.")
        return 2

    session = args.session
    as_of = args.as_of or session
    out_path = Path(args.out) if args.out else REPO / "design" / "data" / f"S38_QUANT_SCAN_{session}.json"
    cache_path = Path(args.cache) if args.cache else REPO / "tmp" / f"s38_quant_scan_cache_{session}.jsonl"

    print(f"gate: SATMAPS_S39_ADMITTED=1 (file-first) | session {session} | as-of {as_of}")
    fetched = fetch_symbol_master()
    if not fetched["reachable"]:
        print("refusing: symbol master unreachable:", fetched["attempts"])
        return 2
    universe = build_dated_universe(fetched["text"], as_of)
    members = universe["members"]
    print(f"master: {universe['parsed_meta']['row_count']} rows | "
          f"futures {universe['parsed_meta']['futures_row_count']} | "
          f"stock underlyings {universe['underlying_count']} | "
          f"dated members {len(members)} | expiries {universe['expiry_distribution']}")
    print(f"excluded index underlyings: {universe['excluded_index_underlyings']}")

    rest = FyersRest.from_env()
    print(f"fetching 15-min candles for {len(members)} members (throttle {args.sleep}s)...")
    cache, scan_fetch = fetch_candles(rest, members, session, cache_path, args.sleep,
                                      refresh=args.refresh, max_symbols=args.max_symbols)

    scan_meta = {
        "sessionSelection": (
            f"Scan ran {dt.datetime.now(IST).strftime('%A %Y-%m-%d %H:%M IST')}; session {session} is the "
            "most recent trading session (2026-10-02 returned provider no_data - exchange holiday)."),
        **scan_fetch,
        "cache": str(cache_path),
    }
    master_meta = {k: v for k, v in fetched.items() if k != "text"}
    master_meta["fetchedAt"] = dt.datetime.now(IST).isoformat(timespec="seconds")
    payload = assemble_payload(universe, members, cache, session, master_meta, scan_meta)

    guard = SecretGuard()
    text = json.dumps(payload, indent=1, sort_keys=False)
    guard.assert_clean(text, "S-38 scan payload")
    guard.assert_clean(json.dumps(payload, sort_keys=True), "S-38 scan payload (sorted)")
    out_path.parent.mkdir(parents=True, exist_ok=True)
    out_path.write_text(text + "\n", encoding="utf-8")
    c = payload["counts"]
    print(f"wrote {out_path}")
    print(f"counts: matched={c['matched']} notMatched={c['notMatched']} unavailable={c['unavailable']} "
          f"error={c['error']} evaluated={c['evaluated']} of {c['total']} | "
          f"withCandles={payload['scan']['withCandles']} candles={payload['scan']['candlesFetched']}")
    print("secret scan: clean")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
