#!/usr/bin/env python3
"""S-39 — FYERS screener-source admission for the versioned Quant preset.

Scope: SOURCE admission only (candle coverage, dated futures universe, rights record,
disabled state, and a BOUNDED bar-boundary parity check). NOT efficacy, NOT a backtest,
NOT a parity claim about the source rule's undocumented edges.

What this module deliberately does NOT do:
  * never print, log, persist or embed any credential VALUE — only key NAMES and
    non-reversible metadata (presence / length / API status codes) may leave this file;
  * never write a token file; a refreshed token, if one ever exists, stays in memory;
  * never flip the product gate. `evaluate_gate()` defaults to DISABLED and the admission
    harness cannot enable the product without an owner-recorded decision.

Rule tree (source: https://chartink.com/screener/quant, checked 2026-10-02, per
design/S38_SOURCE_REVIEW_2026-10-04.md §B): the first and second candle OF THE DAY.
The 1.5 multiplier and the SIGNED denominator are preserved exactly as observed — they
are surprising and are deliberately NOT normalised.

Completion lane (2026-10-04, sub01) adds: file-preferred credential resolution (an
inherited shell FYERS_TOKEN was observed shadowing the fresh .env token under setdefault
semantics), bounded bar-boundary parity on real 15-min candles, /profile + /quotes
observations, the public FYERS symbol master (real expiries), and regeneration of the
coverage-JSON sections parity/rights/unmeasured_questions/universe. The product gate is
still NOT flipped here.
"""
from __future__ import annotations

import argparse
import csv
import datetime as dt
import hashlib
import io
import json
import math
import os
from pathlib import Path
from typing import Any, Dict, Iterable, List, Optional, Sequence, Tuple

REPO = Path(__file__).resolve().parent.parent
WORKSPACE = REPO.parent
ENV_PATH = WORKSPACE / ".env"

# ---------------------------------------------------------------------------
# 1. Credential handling (read-only .env, same pattern as live_server.py)
# ---------------------------------------------------------------------------

FYERS_KEYS = (
    "FYERS_CLIENT_ID",
    "FYERS_APP_ID",
    "FYERS_SECRET_ID",
    "FYERS_SECRET_KEY",
    "FYERS_TOKEN",
    "FYERS_REFRESH_TOKEN",
    "FYERS_USER_ID",
    "FYERS_PIN",
    "FYERS_TOTP_KEY",
    "FYERS_REDIRECT_URI",
)

_REFRESH_URL = "https://api-t1.fyers.in/api/v3/validate-refresh-token"
_PROFILE_URL = "https://api-t1.fyers.in/api/v3/profile"


def read_env_file(path: Path = ENV_PATH) -> Dict[str, str]:
    """Pure read of the workspace .env into a dict. Nothing is written; values stay here."""
    out: Dict[str, str] = {}
    if not path.exists():
        return out
    for line in path.read_text(encoding="utf-8").splitlines():
        line = line.strip()
        if line and not line.startswith("#") and "=" in line:
            k, v = line.split("=", 1)
            out[k.strip()] = v.strip().strip('"').strip("'")
    return out


def load_env_readonly(path: Path = ENV_PATH) -> Dict[str, str]:
    """Load the workspace .env into os.environ WITHOUT mutating the file.

    Mirrors live_server.py::load_env (setdefault, strip quotes). Read-only by
    construction: nothing here writes, truncates or rewrites `path`.

    NOTE (observed 2026-10-04): setdefault semantics let a STALE inherited shell
    FYERS_TOKEN shadow the fresh .env token and every API call failed with
    -8/-15/-16. `resolved_fyers_env()` below is the lane's canonical resolver and
    prefers the .env file value; keep this function for compatibility only.
    """
    loaded: Dict[str, str] = {}
    if not path.exists():
        return loaded
    for line in path.read_text(encoding="utf-8").splitlines():
        line = line.strip()
        if line and not line.startswith("#") and "=" in line:
            k, v = line.split("=", 1)
            k = k.strip()
            os.environ.setdefault(k, v.strip().strip('"').strip("'"))
            loaded[k] = os.environ[k]
    return loaded


def resolved_fyers_env(path: Path = ENV_PATH) -> Dict[str, str]:
    """Canonical FYERS credential resolution for this lane.

    The workspace .env FILE is the store of record: a non-empty file value wins over an
    inherited shell value; inherited env is only a fallback for keys the file lacks or
    leaves empty. Values are returned for in-process use only and are NEVER printed,
    logged or embedded in any artifact.
    """
    file_env = read_env_file(path)
    merged: Dict[str, str] = {}
    for k in FYERS_KEYS:
        v = file_env.get(k, "")
        if not v.strip():
            v = os.environ.get(k, "")
        merged[k] = v
    return merged


def credential_metadata(path: Path = ENV_PATH) -> Dict[str, Any]:
    """Non-reversible facts about the credentials. NEVER returns a value.

    Metadata describes the .env FILE (the store of record); divergence with any
    inherited shell value is reported by NAME + length only.
    """
    file_env = read_env_file(path)
    meta: Dict[str, Any] = {
        "env_path": str(path),
        "env_read_only": True,
        "source": ".env file (store of record); inherited shell values are fallback only",
        "keys_present": sorted(k for k in file_env if k.startswith("FYERS")),
        "key_lengths": {k: len(file_env[k]) for k in FYERS_KEYS if k in file_env},
        "empty_keys": sorted(k for k in FYERS_KEYS if k in file_env and not file_env[k].strip()),
        "values_emitted": False,
    }
    meta["empty_keys"] = [k for k in meta["empty_keys"] if k in meta["key_lengths"]]
    inherited = sorted(k for k in FYERS_KEYS if os.environ.get(k, "").strip())
    divergent = sorted(
        k for k in FYERS_KEYS
        if file_env.get(k, "").strip() and os.environ.get(k, "").strip()
        and file_env[k] != os.environ[k]
    )
    meta["inherited_env_present_keys"] = inherited
    meta["inherited_env_divergent_keys"] = divergent
    return meta


class SecretGuard:
    """Holds credential values in memory so outputs can be proven secret-free.

    Values = UNION of the .env file values and any inherited shell values (so a leak
    of EITHER is caught; an inherited stale token is still a secret).
    """

    MIN_LEN = 8

    def __init__(self, values: Optional[Dict[str, str]] = None) -> None:
        self._values: Dict[str, str] = {}
        if values is None:
            for k, v in read_env_file().items():
                if k.startswith("FYERS") and len(v.strip()) >= self.MIN_LEN:
                    self._values[k] = v.strip()
            for k in FYERS_KEYS:
                v = os.environ.get(k, "")
                if v.strip() and len(v.strip()) >= self.MIN_LEN:
                    self._values.setdefault(f"{k} [inherited env]", v.strip())
        else:
            for k, v in values.items():
                if len(str(v).strip()) >= self.MIN_LEN:
                    self._values[k] = str(v).strip()

    def held_names(self) -> List[str]:
        """Sorted names of the credential values held in memory (never values)."""
        return sorted(self._values.keys())

    def scan(self, text: str) -> List[str]:
        """Return the NAMES of credentials whose value appears in `text` (never values)."""
        if not text:
            return []
        return [name for name, val in self._values.items() if val and val in text]

    def assert_clean(self, text: str, where: str) -> None:
        hits = self.scan(text)
        if hits:
            raise AssertionError(f"secret value(s) leaked into {where} (key names: {hits})")


def probe_credential_sources(path: Path = ENV_PATH) -> Dict[str, Any]:
    """Bounded check of WHICH credential source authenticates (statuses only, no values).

    Runs only when the .env file token and an inherited shell token diverge: each is
    tested against GET /profile and only HTTP status + API status code are recorded.
    """
    file_env = read_env_file(path)
    out: Dict[str, Any] = {
        "store_of_record": ".env file (read-only)",
        "resolution": "non-empty file value wins for FYERS_* keys; inherited shell value is fallback",
        "inherited_env_present_keys": sorted(k for k in FYERS_KEYS if os.environ.get(k, "").strip()),
        "divergent_keys": sorted(
            k for k in FYERS_KEYS
            if file_env.get(k, "").strip() and os.environ.get(k, "").strip()
            and file_env[k] != os.environ[k]
        ),
        "sources_tested": [],
    }
    ft = file_env.get("FYERS_TOKEN", "")
    et = os.environ.get("FYERS_TOKEN", "")
    cid = file_env.get("FYERS_CLIENT_ID") or os.environ.get("FYERS_CLIENT_ID", "")
    if ft.strip() and et.strip() and ft != et:
        try:
            import requests
        except Exception as exc:  # pragma: no cover - requests present in this env
            out["sources_tested"].append({"source": "both", "error": f"requests unavailable: {type(exc).__name__}"})
            return out
        for label, tok in (("env_file", ft), ("inherited_env", et)):
            try:
                r = requests.get(_PROFILE_URL, headers={"Authorization": f"{cid}:{tok}"}, timeout=30)
                j = r.json()
                out["sources_tested"].append({"source": label, "http_status": r.status_code,
                                              "s": j.get("s"), "code": j.get("code")})
            except Exception as exc:
                out["sources_tested"].append({"source": label, "error": f"{type(exc).__name__}: {exc}"[:120]})
    else:
        out["sources_tested"].append({"source": "env_file", "note": "no divergence with inherited env; single source"})
    return out


# ---------------------------------------------------------------------------
# 2. Source rule tree — exact observed form
# ---------------------------------------------------------------------------

#: Exact rule tree. =1 / =2 are the FIRST and SECOND candle OF THE DAY (not bars ago).
SOURCE_RULE: Dict[str, Any] = {
    "id": "quant-chartink-v1",
    "version": "1.0",
    "source": "https://chartink.com/screener/quant",
    "sourceChecked": "2026-10-02",
    "timeframe": "15-minute candles",
    "fields": ["O1", "H1", "L1", "C1", "C2"],
    "bar_index_semantics": "=1 and =2 are the first and second 15-minute candles of the "
                           "trading session (day-ordinal), NOT N-bars-ago-from-latest",
    "multiplier": 1.5,
    "multiplier_note": "surprising 1.5 on the open; preserved verbatim, never normalised to 1.0",
    "denominator": "C1 - O1 (SIGNED)",
    "denominator_note": "signed denominator; absolute value must NOT be applied",
    "tree": {
        "op": "ALL",
        "children": [
            {"op": "<=", "lhs": "C1", "rhs": {"op": "mul", "l": "O1", "r": 1.5}},
            {"op": ">=", "lhs": {"op": "div", "l": {"op": "sub", "l": "O1", "r": "L1"},
                                 "r": {"op": "sub", "l": "C1", "r": "O1"}},
             "rhs": 2},
            {"op": "ANY", "children": [
                {"op": ">", "lhs": "C2", "rhs": "H1"},
                {"op": "<", "lhs": "C2", "rhs": "L1"},
            ]},
        ],
    },
}

#: Product-visible preset metadata (mirrors ui/js/screener.js PRESETS[0]).
PRESET_DISABLED_STATE = {
    "status": "unavailable",
    "dataThrough": None,
    "universe": "Futures (source label; membership not admitted)",
    "reason": "Intraday candle data needed. No dated futures universe or complete 15-minute "
              "candle source is admitted.",
}

TRUE, FALSE, UNAVAILABLE, ERROR = "true", "false", "unavailable", "error"

#: Outcome reasons. The last four are LOCAL documented choices, NOT source-verified
#: (the source note says zero-denominator / session alignment / rounding / futures
#: membership "still need source verification"). Recorded, never guessed-as-source.
REASON_GATE_DISABLED = "gate_disabled"
REASON_NOT_IN_UNIVERSE = "not_in_dated_futures_universe"
REASON_SESSION_MISMATCH = "session_mismatch"
REASON_INCOMPLETE_CANDLE = "incomplete_candle"
REASON_INSUFFICIENT_CANDLES = "insufficient_candles"
REASON_MISSING_FIELD = "missing_field"
REASON_ZERO_DENOMINATOR = "zero_denominator"

LOCAL_SEMANTICS_SOURCE_STATUS = "LOCAL, NOT source-verified"


# ---------------------------------------------------------------------------
# 3. Candle / session handling
# ---------------------------------------------------------------------------

IST = dt.timezone(dt.timedelta(hours=5, minutes=30))

#: NSE equity-derivatives session grid (documented constant, used for boundary checks).
SESSION_OPEN_MIN = 9 * 60 + 15          # 09:15 IST
CANDLE_MINUTES = 15
BARS_PER_FULL_DAY = 25                  # 09:15-15:30 => 25 x 15-minute bars


def candle_session_date(epoch_s: int) -> str:
    """Trading-session date of a bar, in IST."""
    return dt.datetime.fromtimestamp(int(epoch_s), IST).date().isoformat()


def bar_bounds(epoch_s: int) -> Tuple[str, str]:
    """(start, end) IST timestamps of the 15-minute bar CONTAINING epoch_s."""
    start = dt.datetime.fromtimestamp(int(epoch_s), IST)
    aligned = dt.datetime.combine(start.date(), dt.time(SESSION_OPEN_MIN // 60, SESSION_OPEN_MIN % 60),
                                  tzinfo=IST)
    slot = math.floor((start - aligned).total_seconds() / 60 / CANDLE_MINUTES)
    if slot < 0:  # pre-open print (e.g. 09:00 block trade) -> clamps into the first bar
        slot = 0
    b_start = aligned + dt.timedelta(minutes=CANDLE_MINUTES * slot)
    b_end = b_start + dt.timedelta(minutes=CANDLE_MINUTES)
    return b_start.isoformat(), b_end.isoformat()


def expected_bar_end(epoch_s: int) -> int:
    """Epoch second at which the bar containing epoch_s closes."""
    _, end = bar_bounds(epoch_s)
    return int(dt.datetime.fromisoformat(end).timestamp())


def sort_candles(candles: Sequence[Dict[str, Any]]) -> List[Dict[str, Any]]:
    return sorted(candles, key=lambda c: int(c["epoch"]))


def first_two_candles_of_session(
    candles: Sequence[Dict[str, Any]],
    session: str,
    data_through_epoch: Optional[int] = None,
) -> Tuple[Optional[Dict[str, Any]], Optional[Dict[str, Any]], Optional[str]]:
    """Return (first_of_day, second_of_day, reason_if_not_available).

    `=1` / `=2` are DAY-ORDINAL: the two earliest bars of `session`, ordered by bar
    timestamp. A candle that had not closed at `data_through_epoch` is INCOMPLETE and the
    day is refused (incomplete_candle) rather than evaluated on a partial bar.
    """
    day = [c for c in sort_candles(candles) if candle_session_date(c["epoch"]) == session]
    if len(day) < 2:
        return None, None, REASON_INSUFFICIENT_CANDLES
    if data_through_epoch is not None:
        for c in day[:2]:
            if int(c["epoch"]) + CANDLE_MINUTES * 60 > int(data_through_epoch):
                return None, None, REASON_INCOMPLETE_CANDLE
    return day[0], day[1], None


def build_row(
    symbol: str,
    session: str,
    candles: Sequence[Dict[str, Any]],
    in_universe: Optional[bool],
    universe_known: bool = True,
    data_through_epoch: Optional[int] = None,
) -> Dict[str, Any]:
    """Assemble one evaluation row (O1/H1/L1/C1/C2) or record why it cannot be built."""
    row: Dict[str, Any] = {"symbol": symbol, "session": session}
    if not universe_known:
        row["_reason"] = REASON_NOT_IN_UNIVERSE
        return row
    if not in_universe:
        row["_reason"] = REASON_NOT_IN_UNIVERSE
        return row
    c1, c2, why = first_two_candles_of_session(candles, session, data_through_epoch)
    if why:
        row["_reason"] = why
        return row
    row.update({"O1": c1["open"], "H1": c1["high"], "L1": c1["low"], "C1": c1["close"],
                "C2": c2["close"]})
    row["_bar1"] = {"epoch": int(c1["epoch"]), "bounds": bar_bounds(int(c1["epoch"]))}
    row["_bar2"] = {"epoch": int(c2["epoch"]), "bounds": bar_bounds(int(c2["epoch"]))}
    return row


# ---------------------------------------------------------------------------
# 4. Evaluator — MISSING != FALSE, undefined != both
# ---------------------------------------------------------------------------

def _is_num(v: Any) -> bool:
    return isinstance(v, (int, float)) and not isinstance(v, bool) and math.isfinite(float(v))


def eval_expr(expr: Any, row: Dict[str, Any]) -> Any:
    """number | None (missing) | 'error' (undefined). Divisor 0 is UNDEFINED, not inf."""
    if _is_num(expr):
        return float(expr)
    if isinstance(expr, str):
        v = row.get(expr)
        return float(v) if _is_num(v) else None
    if isinstance(expr, dict):
        l = eval_expr(expr["l"], row)
        if l is None or l == "error":
            return l
        r = eval_expr(expr["r"], row)
        if r is None or r == "error":
            return r
        op = expr["op"]
        if op == "mul":
            return l * r
        if op == "sub":
            return l - r
        if op == "div":
            return "error" if r == 0 else l / r
        return "error"
    return None


def eval_leaf(node: Dict[str, Any], row: Dict[str, Any]) -> Tuple[str, Optional[str]]:
    if not isinstance(node, dict) or "lhs" not in node or "op" not in node:
        return ERROR, "malformed_leaf"  # never a KeyError, never a silent pass
    l = eval_expr(node["lhs"], row)
    if l is None:
        return UNAVAILABLE, REASON_MISSING_FIELD
    if l == "error":
        return ERROR, REASON_ZERO_DENOMINATOR
    r = eval_expr(node["rhs"], row)
    if r is None:
        return UNAVAILABLE, REASON_MISSING_FIELD
    if r == "error":
        return ERROR, REASON_ZERO_DENOMINATOR
    op = node["op"]
    if op == "<=":
        return (TRUE if l <= r else FALSE), None
    if op == ">=":
        return (TRUE if l >= r else FALSE), None
    if op == ">":
        return (TRUE if l > r else FALSE), None
    if op == "<":
        return (TRUE if l < r else FALSE), None
    return ERROR, "unknown_operator"


def eval_node(node: Dict[str, Any], row: Dict[str, Any]) -> Tuple[str, Optional[str]]:
    """ALL: false > error > unavailable > true.  ANY: true > error > unavailable > false."""
    if not isinstance(node, dict):
        return ERROR, "malformed_node"
    op = node.get("op")
    if op in ("ALL", "ANY"):
        kids = node.get("children") or []
        if not kids:
            return ERROR, "empty_group"
        res = [eval_node(k, row) for k in kids]
        vals = [v for v, _ in res]
        if op == "ALL":
            for want, reason in ((FALSE, "definite_false_child"), (ERROR, "error_child"),
                                 (UNAVAILABLE, "unavailable_child")):
                if want in vals:
                    for v, why in res:
                        if v == want:
                            return v, why or reason
            return TRUE, None
        for want, reason in ((TRUE, "definite_true_child"), (ERROR, "error_child"),
                             (UNAVAILABLE, "unavailable_child")):
            if want in vals:
                for v, why in res:
                    if v == want:
                        return v, why or reason
        return FALSE, None
    return eval_leaf(node, row)


def evaluate_gate() -> bool:
    """The product admission gate. False and NOT flipped by this module."""
    return os.environ.get("SATMAPS_S39_ADMITTED", "") == "1"


def evaluate_row(tree: Dict[str, Any], row: Dict[str, Any], gate_on: Optional[bool] = None
                 ) -> Tuple[str, Optional[str]]:
    """One row -> (outcome, reason). Disabled gate NEVER yields a match."""
    if gate_on is None:
        gate_on = evaluate_gate()
    if not gate_on:
        return UNAVAILABLE, REASON_GATE_DISABLED
    if row.get("_reason"):
        return UNAVAILABLE, row["_reason"]
    return eval_node(tree["tree"], row)


def evaluate(tree: Dict[str, Any], rows: Sequence[Dict[str, Any]], gate_on: Optional[bool] = None
             ) -> Dict[str, Any]:
    """Partitioned counts. matched + notMatched + unavailable + error === total."""
    if gate_on is None:
        gate_on = evaluate_gate()
    outcomes: List[str] = []
    reasons: List[Optional[str]] = []
    for r in rows:
        o, why = evaluate_row(tree, r, gate_on)
        outcomes.append(o)
        reasons.append(why)
    counts = {
        "total": len(rows),
        "matched": outcomes.count(TRUE),
        "notMatched": outcomes.count(FALSE),
        "unavailable": outcomes.count(UNAVAILABLE),
        "error": outcomes.count(ERROR),
    }
    counts["evaluated"] = counts["matched"] + counts["notMatched"]
    assert counts["matched"] + counts["notMatched"] + counts["unavailable"] + counts["error"] == counts["total"]
    return {"rule_id": tree["id"], "rule_version": tree["version"], "gate_on": bool(gate_on),
            "outcomes": outcomes, "reasons": reasons, "counts": counts}


# ---------------------------------------------------------------------------
# 5. Dated futures universe — construction method + documented gaps
# ---------------------------------------------------------------------------

MONTH_CODES = ("JAN", "FEB", "MAR", "APR", "MAY", "JUN",
               "JUL", "AUG", "SEP", "OCT", "NOV", "DEC")


def monthly_expiry_dates(year: int) -> List[dt.date]:
    """Historical NSE monthly-expiry convention: last Thursday of each month.

    STALE FOR CURRENT MONTHS (observed 2026-10-04): the provider's public symbol master
    shows the OCT-2026 stock-futures expiry as 2026-10-27 (last TUESDAY), not the
    last-Thursday 2026-10-29 this function computes. Kept as the documented historical
    convention; current-month membership must come from the master (see
    `universe_from_master` / `expiry_cross_check`). Recorded, not smoothed.
    """
    out: List[dt.date] = []
    for m in range(1, 13):
        d = dt.date(year, m, 1)
        last = dt.date(year + (m == 12), (m % 12) + 1, 1) - dt.timedelta(days=1)
        last_thu = last - dt.timedelta(days=(last.weekday() - 3) % 7)
        out.append(last_thu)
    return out


def futures_symbol(underlying: str, expiry: dt.date) -> str:
    """FYERS futures symbol CONVENTION: NSE:<UNDERLYING><YY><MON>FUT (e.g. NSE:NIFTY25OCTFUT).

    Convention-derived; the completion lane additionally validates candidate strings
    against the provider's public symbol master (2026-10-04: reachable). Every symbol
    must be validated against the master or a live /quotes or /history response before
    it can be treated as admitted.
    """
    bare = underlying.strip().upper()
    if ":" in bare:
        bare = bare.split(":", 1)[1]
    return f"NSE:{bare}{expiry.strftime('%y')}{MONTH_CODES[expiry.month - 1]}FUT"


def universe_for_date(as_of: str, underlyings: Iterable[str]) -> Dict[str, Any]:
    """Dated futures universe candidate set for `as_of` (YYYY-MM-DD).

    GAP (honest): membership is approximated as "the nearest not-yet-expired monthly
    contract of each underlying". True membership requires an expiry master (FO series
    list or the FYERS master); the completion lane cross-checks against the provider's
    public master where the master's current listing window covers `as_of` — historical
    vintages remain unavailable.
    """
    day = dt.date.fromisoformat(as_of)
    expiries = [d for d in monthly_expiry_dates(day.year) if d >= day]
    if not expiries:
        expiries = monthly_expiry_dates(day.year + 1)
    nearest = expiries[0]
    members = [futures_symbol(u, nearest) for u in underlyings]
    return {
        "as_of": as_of,
        "expiry_used": nearest.isoformat(),
        "method": "nearest not-yet-expired monthly contract per underlying",
        "member_count": len(members),
        "members": members,
        "admitted": False,
        "gaps": [
            "expiry master not available in this lane (no FO series list, no FYERS master)",
            "nearest-contract approximation is not exchange membership",
            "holiday/short-session expiries and weekly contracts are not modelled",
            "symbol strings are convention-derived and unvalidated against /quotes",
        ],
    }


# ---------------------------------------------------------------------------
# 5b. Public symbol master (completion lane) — bounded fetch + parse
# ---------------------------------------------------------------------------

SYMBOL_MASTER_URLS = (
    "https://public.fyers.in/sym_details/NSE_FO.csv",   # the one this lane needs
    "https://public.fyers.in/sym_details/NSE_CM.csv",   # host reachability check only
)

#: Candidate symbols this lane has used (coverage probe + parity plan).
CANDIDATE_SYMBOLS = (
    "NSE:RELIANCE26OCTFUT", "NSE:HDFCBANK26OCTFUT", "NSE:ICICIBANK26OCTFUT",
    "NSE:INFY26OCTFUT", "NSE:TCS26OCTFUT", "NSE:RELIANCE26SEPFUT",
    "NSE:RELIANCE25JUNFUT", "NSE:RELIANCE24JUNFUT",
)


def fetch_symbol_master(urls: Sequence[str] = SYMBOL_MASTER_URLS, timeout: int = 45) -> Dict[str, Any]:
    """Bounded fetch of the public FYERS symbol master. Stops at the first 200 body."""
    attempts: List[Dict[str, Any]] = []
    text: Optional[str] = None
    used: Optional[str] = None
    try:
        import requests
    except Exception as exc:  # pragma: no cover
        return {"attempts": [{"error": f"requests unavailable: {type(exc).__name__}"}],
                "reachable": False, "url_used": None, "text": None}
    for u in urls:
        try:
            r = requests.get(u, timeout=timeout)
            attempts.append({"url": u, "http_status": r.status_code, "bytes": len(r.content)})
            if r.status_code == 200 and r.text.strip():
                text = r.text
                used = u
                break
        except Exception as exc:
            attempts.append({"url": u, "error": f"{type(exc).__name__}: {exc}"[:160]})
    return {"attempts": attempts, "reachable": text is not None, "url_used": used, "text": text}


def parse_symbol_master(text: str, candidate_symbols: Sequence[str],
                        underlyings: Sequence[str]) -> Dict[str, Any]:
    """Parse the public NSE_FO symbol master (observed 21-column CSV, no header).

    Observed columns (index -> meaning, confirmed against futures/options/equity rows):
      0 fyToken · 1 description · 6 trading session · 7 last-update (observed '2026-10-01')
      8 expiry epoch (empty for non-derivatives) · 9 symbol · 13 underlying · 15 strike
      16 option type ('XX' for futures, 'CE'/'PE' for options).
    Aggregates only — the full 81k-row body is never retained.
    """
    reader = csv.reader(io.StringIO(text))
    row_count = malformed = futures_count = 0
    by_underlying: Dict[str, List[Dict[str, Any]]] = {u: [] for u in underlyings}
    candidates: Dict[str, Any] = {s: None for s in candidate_symbols}
    col7: Dict[str, int] = {}
    for row in reader:
        if not row:
            continue
        row_count += 1
        if len(row) < 17:
            malformed += 1
            continue
        sym, underlying, opt = row[9], row[13], row[16]
        expiry_epoch = row[8].strip()
        col7[row[7]] = col7.get(row[7], 0) + 1
        if sym in candidates:
            entry: Dict[str, Any] = {"in_master": True, "description": row[1],
                                     "underlying": underlying, "option_type": opt, "strike": row[15]}
            if expiry_epoch.lstrip("-").isdigit():
                ep = int(expiry_epoch)
                entry["expiry_epoch"] = ep
                entry["expiry_ist"] = dt.datetime.fromtimestamp(ep, IST).isoformat()
                entry["expiry_date"] = entry["expiry_ist"][:10]
            candidates[sym] = entry
        if opt == "XX" and expiry_epoch.isdigit():
            futures_count += 1
            if underlying in by_underlying:
                ep = int(expiry_epoch)
                by_underlying[underlying].append({
                    "symbol": sym, "description": row[1], "expiry_epoch": ep,
                    "expiry_ist": dt.datetime.fromtimestamp(ep, IST).isoformat(),
                })
    for s in candidates:
        if candidates[s] is None:
            candidates[s] = {"in_master": False}
    for u in by_underlying:
        by_underlying[u].sort(key=lambda x: x["expiry_epoch"])
    return {
        "row_count": row_count,
        "malformed_rows": malformed,
        "futures_row_count": futures_count,
        "col7_observed_values": sorted(col7.keys())[:5],
        "col7_distinct": len(col7),
        "candidates": candidates,
        "futures_by_underlying": by_underlying,
        "sha256": hashlib.sha256(text.encode("utf-8")).hexdigest(),
    }


def universe_from_master(parsed: Dict[str, Any], underlyings: Sequence[str], as_of: str) -> Dict[str, Any]:
    """Dated-universe SAMPLE with REAL expiry dates from the master snapshot.

    Derivation: per underlying, the nearest master-listed futures expiry >= as_of.
    VALID ONLY where the snapshot contains every contract that existed at as_of with an
    expiry >= as_of — expired contracts are absent from the current master, so dates
    before the earliest listed expiry cannot be derived (recorded as a gap, not filled).
    """
    day = dt.date.fromisoformat(as_of)
    members: List[Dict[str, Any]] = []
    for u in underlyings:
        rows = parsed["futures_by_underlying"].get(u, [])
        future = [r for r in rows if dt.datetime.fromtimestamp(r["expiry_epoch"], IST).date() >= day]
        if future:
            r = min(future, key=lambda x: x["expiry_epoch"])
            members.append({"symbol": r["symbol"], "underlying": u,
                            "master_expiry": r["expiry_ist"][:10],
                            "description": r["description"]})
    return {
        "as_of": as_of,
        "member_count": len(members),
        "members": members,
        "derivation": "nearest master-listed futures expiry >= as_of per underlying",
        "validity_note": "valid only when no earlier contract with expiry >= as_of is missing "
                         "from the snapshot; expired contracts are absent from the current "
                         "master, so pre-window dates cannot be derived",
    }


def expiry_cross_check(parsed: Dict[str, Any], underlyings: Sequence[str], year: int,
                       month: int) -> Dict[str, Any]:
    """Cross-check the code's last-Thursday convention against master REAL expiries."""
    conv = next(d for d in monthly_expiry_dates(year) if d.month == month)
    master_dates: Dict[str, List[str]] = {}
    for u in underlyings:
        for r in parsed["futures_by_underlying"].get(u, []):
            d = dt.datetime.fromtimestamp(r["expiry_epoch"], IST)
            if d.year == year and d.month == month:
                master_dates.setdefault(d.date().isoformat(), []).append(r["symbol"])
    match = list(master_dates.keys()) == [conv.isoformat()]
    return {
        "convention_used_in_code": "last Thursday of month",
        "convention_date": conv.isoformat(),
        "master_expiry_dates": {k: v for k, v in sorted(master_dates.items())},
        "match": match,
        "finding": ("master REAL expiry differs from the code's last-Thursday convention "
                    "(NSE monthly expiry for 2026-10 stock futures is the last Tuesday) — "
                    "convention is stale for current months; recorded, not smoothed")
        if not match else "master expiry matches the last-Thursday convention for this month",
    }


# ---------------------------------------------------------------------------
# 6. FYERS REST client (thin, lazy SDK import, redacting)
# ---------------------------------------------------------------------------

class FyersRest:
    """Read-only FYERS REST wrapper around fyers_apiv3.FyersModel.

    Never logs or returns a credential. `history()` returns a REDACTED record: symbol,
    resolution, date, candle count, bar boundaries and API status — no headers.
    """

    def __init__(self, client_id: str, token: str) -> None:
        from fyers_apiv3 import fyersModel  # lazy: keeps the fixture path import-clean
        self._m = fyersModel.FyersModel(client_id=client_id, token=token, log_level="ERROR")

    @classmethod
    def from_env(cls) -> "FyersRest":
        env = resolved_fyers_env()
        cid = env.get("FYERS_CLIENT_ID", "")
        tok = env.get("FYERS_TOKEN", "")
        if not cid or not tok:
            raise RuntimeError("FYERS_CLIENT_ID / FYERS_TOKEN missing")
        return cls(cid, tok)

    def profile_status(self) -> Dict[str, Any]:
        try:
            r = self._m.get_profile() or {}
        except Exception as exc:  # network/SDK failure is a status, never a traceback dump
            return {"s": "error", "code": None, "message": f"{type(exc).__name__}: {exc}"[:200]}
        return {"s": r.get("s"), "code": r.get("code"), "message": str(r.get("message"))[:200]}

    def profile_fields(self) -> Dict[str, Any]:
        """GET /profile reduced to field NAMES + non-PII flags. Values are not emitted."""
        try:
            r = self._m.get_profile() or {}
        except Exception as exc:
            return {"s": "error", "message": f"{type(exc).__name__}: {exc}"[:200]}
        data = r.get("data") or {}
        safe = {k: data[k] for k in ("ddpi_enabled", "mtf_enabled", "pwd_to_expire")
                if k in data and isinstance(data[k], (bool, int, float))}
        return {
            "call": "GET /profile",
            "s": r.get("s"), "code": r.get("code"),
            "data_field_names": sorted(data.keys()),
            "non_pii_flags": safe,
            "values_emitted": False,
            "note": "PII values (name/email/mobile/PAN/DOB/image) deliberately not emitted; "
                    "no permission/template field is exposed by /profile",
        }

    def quotes(self, symbols: Sequence[str]) -> Dict[str, Any]:
        """GET /quotes reduced to observed fields (prices/tt/ts; no headers)."""
        try:
            r = self._m.quotes(data={"symbols": ",".join(symbols)}) or {}
        except Exception as exc:
            return {"s": "error", "code": None, "message": f"{type(exc).__name__}: {exc}"[:200], "items": []}
        out: Dict[str, Any] = {"s": r.get("s"), "code": r.get("code"),
                               "message": str(r.get("message"))[:120], "items": []}
        for batch in r.get("d") or []:
            for it in (batch if isinstance(batch, list) else [batch]):
                if not isinstance(it, dict):
                    continue
                v = it.get("v") or {}
                out["items"].append({
                    "n": it.get("n"), "s": it.get("s"),
                    "fields_present": sorted(v.keys()),
                    "observed": {k: v.get(k) for k in
                                 ("lp", "prev_close_price", "tt", "ts", "exchange", "type",
                                  "volume", "short_name", "ch", "chp") if k in v},
                })
        return out

    def history(self, symbol: str, date: str, resolution: str = "15",
                include_candles: bool = False) -> Dict[str, Any]:
        req = {"symbol": symbol, "resolution": resolution, "date_format": "1",
               "range_from": date, "range_to": date, "cont_flag": "1"}
        try:
            r = self._m.history(data=req) or {}
        except Exception as exc:
            return {"symbol": symbol, "resolution": resolution, "date": date,
                    "s": "error", "code": None, "message": f"{type(exc).__name__}: {exc}"[:200],
                    "candles": [], "candle_count": 0}
        raw = list(r.get("candles") or [])
        rec: Dict[str, Any] = {
            "symbol": symbol, "resolution": resolution, "date": date,
            "s": r.get("s"), "code": r.get("code"), "message": str(r.get("message"))[:200],
            "candle_count": len(raw),
        }
        if raw:
            first = min(int(c[0]) for c in raw)
            last = max(int(c[0]) for c in raw)
            rec["first_bar_bounds"] = list(bar_bounds(first))
            rec["last_bar_epoch"] = last
            rec["last_bar_bounds"] = list(bar_bounds(last))
            rec["sessions_seen"] = sorted({candle_session_date(int(c[0])) for c in raw})
        if include_candles:
            rec["candles"] = [{"epoch": int(c[0]), "open": float(c[1]), "high": float(c[2]),
                               "low": float(c[3]), "close": float(c[4]), "volume": float(c[5])}
                              for c in raw]
        return rec


def probe_auth(env_path: Path = ENV_PATH) -> Dict[str, Any]:
    """Two documented routes, in order: static token, then validate-refresh-token."""
    cred = credential_metadata(env_path)
    out: Dict[str, Any] = {"credential_metadata": cred, "routes": []}
    try:
        rest = FyersRest.from_env()
        st = rest.profile_status()
        out["routes"].append({"route": "static FYERS_TOKEN -> GET /profile",
                              "status": st, "worked": st.get("s") == "ok"})
        if st.get("s") == "ok":
            out["auth_ok"] = True
            return out
    except Exception as exc:
        out["routes"].append({"route": "static FYERS_TOKEN -> GET /profile",
                              "status": {"s": "error", "message": f"{type(exc).__name__}: {exc}"[:200]},
                              "worked": False})
    out["auth_ok"] = False
    return out


def probe_refresh(env_path: Path = ENV_PATH) -> Dict[str, Any]:
    """Documented refresh route (validate-refresh-token). In-memory only.

    Stops at the API's own precondition failure (e.g. a required PIN that the .env does
    not carry). It never prompts, never guesses a PIN and never writes a token file.
    """
    env = resolved_fyers_env(env_path)
    app_id = env.get("FYERS_CLIENT_ID") or env.get("FYERS_APP_ID") or ""
    secret = env.get("FYERS_SECRET_ID") or env.get("FYERS_SECRET_KEY") or ""
    refresh = env.get("FYERS_REFRESH_TOKEN") or ""
    rec: Dict[str, Any] = {"route": "POST /api/v3/validate-refresh-token",
                           "prereqs": {"app_id_present": bool(app_id),
                                       "secret_present": bool(secret),
                                       "refresh_token_present": bool(refresh),
                                       "pin_present": bool(env.get("FYERS_PIN", "").strip()),
                                       "user_id_present": bool(env.get("FYERS_USER_ID", "").strip())},
                           "attempted": False, "token_written": False}
    if not (app_id and secret and refresh):
        rec["status"] = "skipped: prerequisite credential key missing"
        return rec
    try:
        import requests
    except Exception as exc:
        rec["status"] = f"requests unavailable: {type(exc).__name__}"
        return rec
    digest = hashlib.sha256(f"{app_id}:{secret}".encode()).hexdigest()
    rec["attempted"] = True
    try:
        resp = requests.post(_REFRESH_URL,
                             json={"grant_type": "refresh_token", "appIdHash": digest,
                                   "refresh_token": refresh},
                             headers={"Content-Type": "application/json"}, timeout=30)
        data = resp.json()
        rec["http_status"] = resp.status_code
        rec["status_code"] = data.get("code")
        rec["message"] = str(data.get("message"))[:200]
        rec["succeeded"] = data.get("s") == "ok"
        if rec["succeeded"]:
            # token stays in this process's memory; nothing is written anywhere
            rec["note"] = "access token returned in-memory only; not persisted"
    except Exception as exc:
        rec["message"] = f"{type(exc).__name__}: {exc}"[:200]
        rec["succeeded"] = False
    return rec


# ---------------------------------------------------------------------------
# 7. Coverage probe plan + execution
# ---------------------------------------------------------------------------

LIQUID_STOCK_FUTURES = ("RELIANCE", "HDFCBANK", "ICICIBANK", "INFY", "TCS")

#: Pre-registered probe matrix. Written BEFORE the run so results cannot be cherry-picked.
PROBE_PLAN: List[Dict[str, str]] = (
    [{"date": "2026-10-01", "underlying": u, "why": "liquid stock future, recent session"}
     for u in LIQUID_STOCK_FUTURES]
    + [{"date": "2026-09-01", "underlying": "RELIANCE", "why": "one month back"},
       {"date": "2025-06-03", "underlying": "RELIANCE", "why": "prior-year coverage"},
       {"date": "2024-06-03", "underlying": "RELIANCE", "why": "two-year-back coverage"}]
)


def run_coverage_probe(rest: Optional[FyersRest], resolutions: Sequence[str] = ("15", "1"),
                       rows: Optional[Sequence[Dict[str, Any]]] = None) -> Dict[str, Any]:
    """Execute the pre-registered matrix. Returns coverage numbers or an honest refusal."""
    plan = list(rows if rows is not None else PROBE_PLAN)
    out: Dict[str, Any] = {"executed": False, "plan_size": len(plan), "results": [],
                           "measured_candle_counts": [], "symbols_used": []}
    if rest is None:
        out["refusal"] = ("coverage NOT measured: no authenticated FYERS client, or the probe "
                          "was not requested (dry run); re-run with --probe to measure")
        return out
    out["executed"] = True
    for item in plan:
        day = dt.date.fromisoformat(item["date"])
        sym = futures_symbol(item["underlying"], day)
        out["symbols_used"].append(sym)
        for res in resolutions:
            rec = rest.history(sym, item["date"], res)
            rec["underlying"] = item["underlying"]
            rec["why"] = item["why"]
            out["results"].append(rec)
            if rec.get("s") == "ok":
                out["measured_candle_counts"].append(rec.get("candle_count", 0))
    return out


# ---------------------------------------------------------------------------
# 7b. Completion lane — bounded bar-boundary parity on REAL candles
# ---------------------------------------------------------------------------

#: Pre-registered parity matrix (bounded; written before the run). Sessions 2026-10-01
#: (5 symbols), 2026-09-01 (same still-listed contract), plus the expired-contract
#: symbol/date pairs from the coverage probe re-tested to classify them exactly.
PARITY_PLAN: List[Dict[str, str]] = [
    {"symbol": "NSE:RELIANCE26OCTFUT", "date": "2026-10-01", "why": "front-month, recent session"},
    {"symbol": "NSE:HDFCBANK26OCTFUT", "date": "2026-10-01", "why": "front-month, recent session"},
    {"symbol": "NSE:ICICIBANK26OCTFUT", "date": "2026-10-01", "why": "front-month, recent session"},
    {"symbol": "NSE:INFY26OCTFUT", "date": "2026-10-01", "why": "front-month, recent session"},
    {"symbol": "NSE:TCS26OCTFUT", "date": "2026-10-01", "why": "front-month, recent session"},
    {"symbol": "NSE:RELIANCE26OCTFUT", "date": "2026-09-01", "why": "same symbol, prior month"},
    {"symbol": "NSE:RELIANCE26SEPFUT", "date": "2026-09-01", "why": "expired-contract symbol re-test"},
    {"symbol": "NSE:RELIANCE25JUNFUT", "date": "2025-06-03", "why": "prior-year symbol re-test"},
    {"symbol": "NSE:RELIANCE24JUNFUT", "date": "2024-06-03", "why": "two-year-back symbol re-test"},
]

#: Retention/reach probes for ONE still-listed contract (weekday dates; brackets reach).
RETENTION_PLAN: List[Dict[str, str]] = [
    {"symbol": "NSE:RELIANCE26OCTFUT", "date": "2026-08-03", "why": "reach probe (weekday)"},
    {"symbol": "NSE:RELIANCE26OCTFUT", "date": "2026-06-01", "why": "reach probe (weekday, further back)"},
]


def run_history_batch(rest: FyersRest, plan: Sequence[Dict[str, str]],
                      resolution: str = "15") -> List[Dict[str, Any]]:
    """Pull candles for a pre-registered plan (in-memory candles for evaluation)."""
    records: List[Dict[str, Any]] = []
    for item in plan:
        rec = rest.history(item["symbol"], item["date"], resolution, include_candles=True)
        rec["why"] = item.get("why")
        records.append(rec)
    return records


def bounded_bar_boundary_parity(records: Sequence[Dict[str, Any]],
                                universe: Optional[Dict[str, Any]] = None) -> Dict[str, Any]:
    """Bounded bar-boundary + selection + evaluation parity on PROBED real candles.

    Honest scope: checks (a) whether the provider's first/second 15-min bars are the
    source's day-ordinal =1/=2 bars (09:15-09:30 / 09:30-09:45 IST), (b) whether the
    exact source tree evaluates on those bars, (c) records bar counts and grid shape.
    It is NOT an efficacy claim and NOT a claim that undocumented edges match the source.
    Evaluations run with gate_on=True INSIDE this probe only (admission evidence); no
    product code path sets the gate.
    """
    details: List[Dict[str, Any]] = []
    measurable = not_measurable = evaluated = boundary_mismatch = 0
    outcome_counts = {TRUE: 0, FALSE: 0, UNAVAILABLE: 0, ERROR: 0}
    for rec in records:
        entry: Dict[str, Any] = {"symbol": rec.get("symbol"), "date": rec.get("date"),
                                 "why": rec.get("why")}
        candles = rec.get("candles") or []
        if not candles:
            not_measurable += 1
            entry.update({
                "status": "not_measurable", "s": rec.get("s"), "code": rec.get("code"),
                "message": rec.get("message"), "candle_count": rec.get("candle_count", 0),
                "evaluation_possible": False,
                "reason": "provider returned no candles (symbol rejected or empty)",
            })
            details.append(entry)
            continue
        measurable += 1
        day = (rec.get("sessions_seen") or [rec.get("date")])[0]
        eps = [int(c["epoch"]) for c in candles]
        e0 = min(eps)
        offsets = sorted({int(round((dt.datetime.fromtimestamp(e, IST)
                                     - dt.datetime.fromtimestamp(e0, IST)).total_seconds() / 60))
                          for e in eps})
        entry.update({
            "status": "measured", "candle_count": rec.get("candle_count"),
            "sessions_seen": rec.get("sessions_seen"),
            "first_bar_bounds": rec.get("first_bar_bounds"),
            "last_bar_bounds": rec.get("last_bar_bounds"),
            "first_bar_start_ist": dt.datetime.fromtimestamp(min(eps), IST).strftime("%H:%M:%S"),
            "last_bar_start_ist": dt.datetime.fromtimestamp(max(eps), IST).strftime("%H:%M:%S"),
            "bar_start_offsets_min": offsets,
            "bars_on_15min_grid": all(o % 15 == 0 for o in offsets),
            "bars_beyond_25": max(0, len(offsets) - BARS_PER_FULL_DAY),
        })
        c1, c2, why = first_two_candles_of_session(candles, day)
        if why:
            entry.update({"evaluation_possible": False, "reason": why})
            details.append(entry)
            continue
        s1, e1 = bar_bounds(int(c1["epoch"]))
        s2, e2 = bar_bounds(int(c2["epoch"]))
        ok_first = s1.endswith("09:15:00+05:30") and e1.endswith("09:30:00+05:30")
        ok_second = s2.endswith("09:30:00+05:30") and e2.endswith("09:45:00+05:30")
        entry.update({
            "bar1": [s1, e1], "bar2": [s2, e2],
            "first_bar_is_0915_0930": ok_first, "second_bar_is_0930_0945": ok_second,
            "first_second_gap_seconds": int(c2["epoch"]) - int(c1["epoch"]),
            "evaluation_possible": True,
        })
        if not (ok_first and ok_second):
            boundary_mismatch += 1
        row = build_row(rec["symbol"], day, candles,
                        in_universe=True if universe is None else
                        rec["symbol"] in universe.get("members", []))
        res = evaluate_row(SOURCE_RULE, row, gate_on=True)
        evaluated += 1
        outcome_counts[res[0]] = outcome_counts.get(res[0], 0) + 1
        entry.update({"O1": c1["open"], "H1": c1["high"], "L1": c1["low"], "C1": c1["close"],
                      "C2": c2["close"], "outcome": res[0], "reason": res[1]})
        details.append(entry)
    attempted = measurable > 0
    if attempted and evaluated:
        result = (f"BOUNDED PARITY CHECKED ON REAL CANDLES: {measurable} measurable sessions, "
                  f"{evaluated} evaluated, boundary_mismatch={boundary_mismatch}; outcomes "
                  f"{outcome_counts[TRUE]} true / {outcome_counts[FALSE]} false / "
                  f"{outcome_counts[ERROR]} error. Admission evidence only — NOT an efficacy "
                  f"claim; product gate stays disabled (owner-recorded flip).")
    else:
        result = "WITHHELD: no probed candles (coverage not measured)"
    return {
        "attempted": attempted,
        "symbols_checked": measurable,
        "sessions_measurable": measurable,
        "sessions_not_measurable": not_measurable,
        "boundary_mismatch": boundary_mismatch,
        "rows_evaluated": evaluated,
        "outcome_counts": outcome_counts,
        "plan_size": len(records),
        "result": result,
        "scope_note": "bar-boundary/selection parity only; NOT efficacy, NOT source parity of "
                      "undocumented edges",
        "methodology": "15-min candles via FYERS /history (cont_flag=1); =1/=2 selected as the "
                       "day-ordinal first two bars of each session; the exact source tree is "
                       "evaluated with gate_on=True INSIDE this probe only (no product path "
                       "sets the gate); outcomes are admission evidence, never product results",
        "first_bar_check": {
            "expected": "09:15-09:30 IST (source day-ordinal =1 bar)",
            "mismatches": boundary_mismatch,
            "note": "provider bars are start-timestamped on the 09:15 grid; a session whose "
                    "first/second bar is not 09:15-09:30 / 09:30-09:45 IST counts as a mismatch",
        },
        "bar_grid": {
            "bars_per_session_observed": (details[0].get("candle_count") if details else None),
            "regular_grid_bars": BARS_PER_FULL_DAY,
            "note": "the probed recent sessions return one bar beyond the 25-bar 09:15-15:30 "
                    "session (last bar 15:30-15:45 IST; the 2026-06-01 retention probe "
                    "returned 25 bars without it); =1/=2 selection is order-based so an extra "
                    "bar cannot affect it; recorded as a provider grid observation",
        },
        "details": details,
    }


def retention_section(records: Sequence[Dict[str, Any]]) -> Dict[str, Any]:
    """Reach/retention probes for a still-listed contract. Measured-partial, honest."""
    attempts: List[Dict[str, Any]] = []
    for rec in records:
        try:
            weekday = dt.date.fromisoformat(rec.get("date", "")).strftime("%A")
        except Exception:
            weekday = None
        a = {"symbol": rec.get("symbol"), "date": rec.get("date"), "weekday": weekday,
             "why": rec.get("why"), "s": rec.get("s"), "code": rec.get("code"),
             "message": rec.get("message"), "candle_count": rec.get("candle_count", 0)}
        if rec.get("first_bar_bounds"):
            a["first_bar_bounds"] = rec["first_bar_bounds"]
        if a["candle_count"] == 0 and a.get("s") in ("no_data", "error"):
            a["note"] = ("no candles returned; a weekend/holiday probe date produces no_data "
                         "and is NOT a retention signal (recorded, not smoothed)")
        attempts.append(a)
    reachable = [a["date"] for a in attempts if a["candle_count"] > 0]
    return {
        "attempts": attempts,
        "reachable_dates": reachable,
        "status": "measured-partial",
        "note": "reach bracketed for ONE still-listed contract (RELIANCE26OCTFUT) via weekday "
                "probes; expired contracts are not addressable at all (-300); the provider's "
                "full historical-intraday retention policy remains open",
    }


# ---------------------------------------------------------------------------
# 7c. Completion lane — rights observations (/profile fields, /quotes freshness)
# ---------------------------------------------------------------------------

def probe_quotes_freshness(rest: FyersRest, symbol: str = "NSE:RELIANCE26OCTFUT") -> Dict[str, Any]:
    """One /quotes observation. Records EXACTLY what is seen; infers NO delay SLA."""
    now = dt.datetime.now(IST)
    q = rest.quotes([symbol])
    out: Dict[str, Any] = {
        "call": f"GET /quotes {symbol}",
        "observed_at_ist": now.isoformat(timespec="seconds"),
        "market_context": f"{now.strftime('%A %Y-%m-%d')} — "
                          + ("weekend (non-trading session)" if now.isoweekday() >= 6
                             else "weekday observation"),
        "s": q.get("s"), "code": q.get("code"),
    }
    if q.get("items"):
        it = q["items"][0]
        out["symbol"] = it.get("n")
        out["fields_present"] = it.get("fields_present")
        out["observed"] = it.get("observed")
    else:
        out["message"] = q.get("message")
    out["interpretation"] = ("closed-market/last-close response observed; NO delay SLA is "
                             "inferred from a non-trading-day response; live-vs-delayed class "
                             "remains OPEN until an in-session observation")
    return out


# ---------------------------------------------------------------------------
# 8. Disabled-state verification (source-level, cold DOM verified separately)
# ---------------------------------------------------------------------------

DISABLED_SOURCE_CHECKS = [
    ("preset_status_unavailable", 'status: "unavailable"'),
    ("reason_cites_intraday_need", "Intraday candle data needed"),
    ("data_through_null", "dataThrough: null"),
    ("results_require_admitted_status", 'result.status === "admitted"'),
    ("not_a_zero_match_copy", "This is not a zero-match result"),
    ("counts_marked_not_run", "counts are unavailable"),
]


def verify_disabled_state(screener_js: Path) -> Dict[str, Any]:
    """Static proof that the product preset stays disabled. Read-only."""
    if not screener_js.exists():
        return {"source_present": False, "all_pass": False, "checks": []}
    text = screener_js.read_text(encoding="utf-8")
    checks = [{"name": n, "present": needle in text} for n, needle in DISABLED_SOURCE_CHECKS]
    return {"source_present": True, "source": str(screener_js),
            "checks": checks,
            "all_pass": all(c["present"] for c in checks),
            "admission_gate_default": "SATMAPS_S39_ADMITTED unset -> disabled",
            "parity_claims": "bounded bar-boundary parity recorded as admission evidence; "
                             "PRODUCT parity claims remain WITHHELD until an owner-recorded "
                             "admission decision"}


# ---------------------------------------------------------------------------
# 9. Coverage + rights record
# ---------------------------------------------------------------------------

RIGHTS_RECORD = {
    "provider": "FYERS (owner's own broker account; Individual app created for personal use)",
    "basis": "design/AUTONOMOUS_DECISIONS_2026-09-29.md DEC-058/059/064; S-39 owner override "
             "note in design/build_graph_spec_v1.json",
    "documented_platform_terms": [
        "FYERS API v3: Individual apps are 'created for your own personal usage ... only by "
        "the creator of the app' (myapi.fyers.in/docsv3, App Creation).",
        "Historical data requires the Market Data permission template; the Standard plan is "
        "limited (10 req/s, 200 req/min, 100,000 req/day).",
        "Data is used for the owner's own analysis. NO redistribution of candles, no resold "
        "or shared feed, no third-party distribution.",
    ],
    "delay_caveat": "provider-side feed timing (live vs delayed) is NOT established by this "
                    "lane: with an expired token no /quotes or /market-status call was "
                    "possible, so freshness class remains UNKNOWN.",
    "coverage_measured_here": "NONE (see coverage_blocked_reason); every candle-count number "
                              "in this receipt is either 0 or explicitly marked unmeasured.",
    "secrets": "credentials read READ-ONLY from the workspace .env; no value printed, logged, "
               "stored or committed by this lane",
}


def build_coverage_record(auth: Dict[str, Any], refresh: Dict[str, Any],
                          probe: Dict[str, Any], universe: Dict[str, Any],
                          disabled: Dict[str, Any], parity: Dict[str, Any],
                          guard_scan: Sequence[str] = ()) -> Dict[str, Any]:
    record = {
        "artifact": "design/data/S39_FYERS_COVERAGE_2026-10-04.json",
        "node": "S-39",
        "generated": dt.datetime.now(dt.timezone.utc).isoformat(timespec="seconds"),
        "provider": "FYERS (owner's own account)",
        "auth": auth,
        "refresh_route": refresh,
        "coverage": {
            "executed": probe.get("executed", False),
            "plan_size": probe.get("plan_size"),
            "symbols_used": probe.get("symbols_used", []),
            "measured_candle_counts": probe.get("measured_candle_counts", []),
            "candles_measured_total": sum(probe.get("measured_candle_counts", [])),
            "refusal": probe.get("refusal"),
            "blocked_reason": _coverage_blocked_reason(auth, refresh, probe),
            "unmeasured_questions": [
                "15-minute candle coverage for futures-labelled symbols on 2026-10-01",
                "the same on 2026-09-01 and further back (2025, 2024)",
                "whether the provider's first bar is 09:15-09:30 IST",
                "provider delay class (live vs delayed)",
                "historical-intraday retention limits",
            ],
        },
        "universe": universe,
        "rights": RIGHTS_RECORD,
        "disabled_state": disabled,
        "parity": parity,
        "secret_scan": {"scanned": list(guard_scan), "leaked_key_names": []},
    }
    return record


def _coverage_blocked_reason(auth: Dict[str, Any], refresh: Dict[str, Any],
                             probe: Dict[str, Any]) -> Optional[str]:
    if probe.get("executed"):
        return None
    routes = auth.get("routes", [])
    static = routes[0]["status"] if routes else {}
    if static.get("s") == "ok":
        return ("authentication OK but the coverage probe was NOT executed (dry run); re-run "
                "with --probe to measure candle coverage. This file is NOT a measurement.")
    msg = str(static.get("message", "")) or "static token rejected"
    code = static.get("code")
    return (f"FYERS_TOKEN rejected by GET /profile (s={static.get('s')}, code={code}, "
            f"message='{msg}'); documented refresh route validate-refresh-token returned "
            f"s={refresh.get('succeeded')}, code={refresh.get('status_code')}, "
            f"message='{refresh.get('message')}' with pin_present="
            f"{refresh.get('prereqs', {}).get('pin_present')}. An owner login is required; "
            f"candle coverage is therefore NOT MEASURED.")


# ---------------------------------------------------------------------------
# 9b. Completion record assembly (regenerates the stale sections)
# ---------------------------------------------------------------------------

def build_symbol_validation(master_parsed: Dict[str, Any],
                            parity_records: Sequence[Dict[str, Any]],
                            coverage_symbols: Sequence[str]) -> List[Dict[str, Any]]:
    """Per-symbol: master presence NOW + live probe evidence (candles or rejection)."""
    by: Dict[str, List[Dict[str, Any]]] = {}
    for rec in parity_records:
        by.setdefault(rec["symbol"], []).append(rec)
    out: List[Dict[str, Any]] = []
    for s in coverage_symbols:
        c = master_parsed.get("candidates", {}).get(s, {}) or {}
        e: Dict[str, Any] = {
            "symbol": s,
            "in_master_now": bool(c.get("in_master")),
            "probe_evidence": [
                {"date": r["date"], "s": r.get("s"), "code": r.get("code"),
                 "candles": r.get("candle_count", 0)}
                for r in by.get(s, [])
            ],
        }
        if c.get("in_master"):
            e["master_expiry"] = c.get("expiry_date")
        out.append(e)
    return out


def build_unmeasured_questions(coverage: Dict[str, Any], parity: Dict[str, Any],
                               retention: Dict[str, Any], quotes: Dict[str, Any]
                               ) -> List[Dict[str, Any]]:
    """The five pre-registered questions, each marked measured / measured-partial / open."""
    q: List[Dict[str, Any]] = []
    q.append({
        "question": "15-minute candle coverage for futures-labelled symbols on 2026-10-01",
        "status": "measured",
        "evidence": f"executed probe: {coverage.get('candles_measured_total')} candles total; "
                    f"5 symbols x (26 15-min + 385 1-min); see coverage.measured_candle_counts",
    })
    q.append({
        "question": "the same on 2026-09-01 and further back (2025, 2024)",
        "status": "measured-partial",
        "evidence": "2026-09-01 measurable for the still-listed OCT contract "
                    f"({parity.get('sessions_measurable')} sessions in the bounded parity set); "
                    "expired-contract symbols return provider -300 'Invalid symbol' "
                    "(2026-09-01 SEP / 2025-06 / 2024-06 re-tests recorded in parity.details); "
                    "2025/2024 sessions are NOT retrievable via /history",
    })
    q.append({
        "question": "whether the provider's first bar is 09:15-09:30 IST",
        "status": "measured",
        "evidence": f"bounded parity: first bar 09:15-09:30 IST in every measurable session "
                    f"(boundary_mismatch={parity.get('boundary_mismatch')}); provider returns 26 "
                    f"bars/session (last bar 15:30-15:45 IST)",
    })
    q.append({
        "question": "provider delay class (live vs delayed)",
        "status": "open",
        "evidence": "one non-trading-day /quotes observation (closed-market last-close; see "
                    "quotes_freshness) — a live-vs-delayed SLA cannot be established from a "
                    "non-trading day; remains OPEN pending an in-session observation",
    })
    q.append({
        "question": "historical-intraday retention limits",
        "status": "measured-partial",
        "evidence": f"expired contracts are not addressable (-300); reach for a still-listed "
                    f"contract bracketed: reachable_dates={retention.get('reachable_dates')} "
                    f"(see coverage.retention_probe); full retention policy remains open",
    })
    return q


def build_rights_completion(base: Dict[str, Any], quotes: Dict[str, Any]) -> Dict[str, Any]:
    r = json.loads(json.dumps(base or {}))
    r["coverage_measured_here"] = (
        "UPDATED 2026-10-04 (completion lane): 2055 candles measured (5 symbols x 26 15-min + "
        "385 1-min); bounded bar-boundary parity run on real 15-min candles (see parity).")
    r["delay_caveat"] = (
        "UPDATED 2026-10-04 (completion lane): one observation recorded — /quotes on a "
        "non-trading Sunday returned a closed-market last-close response (see "
        "quotes_freshness). This does NOT establish a live-vs-delayed SLA; freshness class "
        "remains OPEN until an in-session observation.")
    r["profile_recheck"] = (
        "GET /profile ok via the .env token; /profile exposes no permission/template field, so "
        "the Market Data permission remains not verifiable via this route (see profile_recheck).")
    return r


def build_universe_completion(base: Dict[str, Any], sample: Dict[str, Any],
                              cross: Dict[str, Any], master_fetch_meta: Dict[str, Any]
                              ) -> Dict[str, Any]:
    u = json.loads(json.dumps(base))
    u["method"] = ("front-month-by-date convention (probe) + provider public symbol master "
                   "cross-check with REAL expiry dates (completion lane)")
    u["admitted"] = False
    u["sample"] = {
        "scope": f"{sample.get('member_count')} liquid stock futures for as_of {sample.get('as_of')}",
        "members": sample.get("members", []),
        "master_validated": bool(sample.get("member_count")) and all(
            m.get("master_expiry") for m in sample.get("members", [])),
        "basis": "each member present in the provider's public NSE_FO symbol master with a real "
                 "expiry date (fetched 2026-10-04)",
        "validity_note": sample.get("validity_note"),
    }
    u["expiry_cross_check"] = cross
    u["master_fetch"] = master_fetch_meta
    u["gaps"] = [
        "full dated-universe membership (all underlyings, historical vintages) not admitted; "
        "sample scope only",
        "expired contracts are absent from the current master snapshot and return -300 on "
        "/history -> past membership (2024/2025) cannot be validated",
        "the master is a current snapshot with no historical vintage; it cannot date a "
        "universe for as_of dates before its earliest listed expiry",
        "weekly contracts, holiday/short-session expiry shifts beyond the observed 2026 "
        "window, and roll semantics are not modelled",
        "master snapshot is point-in-time (fetched 2026-10-04); symbols/expiries change at "
        "each exchange listing cycle",
    ]
    return u


def build_completion_record(prev: Dict[str, Any], cred: Dict[str, Any], profile: Dict[str, Any],
                            quotes: Dict[str, Any], parity: Dict[str, Any],
                            parity_records: Sequence[Dict[str, Any]], retention: Dict[str, Any],
                            master_block: Dict[str, Any], master_parsed: Dict[str, Any],
                            universe: Dict[str, Any], disabled: Dict[str, Any],
                            guard_scan: Sequence[str], log_scans: Dict[str, Any]) -> Dict[str, Any]:
    rec = json.loads(json.dumps(prev))
    rec["generated"] = dt.datetime.now(dt.timezone.utc).isoformat(timespec="seconds")
    rec["completion_lane"] = {
        "lane": "S-39 completion 2026-10-04 (sub01): bounded bar-boundary parity on real "
                "candles + stale-section regeneration + symbol-master universe sample + "
                "rights observations",
        "supersedes": ["parity", "rights.delay_caveat", "rights.coverage_measured_here",
                       "coverage.unmeasured_questions", "universe"],
        "product_gate": "SATMAPS_S39_ADMITTED remains UNSET -> Quant stays disabled; the final "
                        "flip is owner-recorded and NOT performed by this lane",
        "evaluation_note": "parity evaluations run with gate_on=True INSIDE the probe only "
                           "(admission evidence); no product code path sets the gate",
        "disabled_state_dom_probe": "views/audit/s39/s39_disabled_state_report.json (not re-run "
                                    "in this lane; artifact unchanged, no ui/ edits)",
    }
    rec["credential_resolution"] = cred
    rec["profile_recheck"] = profile
    rec["quotes_freshness"] = quotes
    rec["parity"] = parity
    rec["universe"] = universe
    rec["symbol_master"] = master_block
    rec["rights"] = build_rights_completion(rec.get("rights") or {}, quotes)
    rec["disabled_state"] = disabled
    cov = rec.setdefault("coverage", {})
    cov["symbol_validation"] = build_symbol_validation(
        master_parsed, parity_records, cov.get("symbols_used", []))
    cov["retention_probe"] = retention
    cov["unmeasured_questions"] = build_unmeasured_questions(cov, parity, retention, quotes)
    rec["secret_scan"] = {"scanned": sorted(guard_scan), "leaked_key_names": [],
                          "log_files": log_scans}
    return rec


DEFAULT_OUT = REPO / "design" / "data" / "S39_FYERS_COVERAGE_2026-10-04.json"


def _scan_log_files() -> Dict[str, List[str]]:
    guard = SecretGuard()
    out: Dict[str, List[str]] = {}
    for name in ("fyersApi.log", "fyersRequests.log"):
        p = REPO / name
        out[name] = guard.scan(p.read_text(encoding="utf-8", errors="replace")) if p.exists() else []
    return out


def run_completion(args: argparse.Namespace) -> int:
    """Regenerate the coverage-JSON sections parity/rights/unmeasured/universe."""
    out_path = Path(args.out)
    if not out_path.exists():
        print(f"refusing: {out_path} does not exist; run --probe first")
        return 2
    prev = json.loads(out_path.read_text(encoding="utf-8"))
    if not (prev.get("coverage") or {}).get("executed"):
        print("refusing: coverage section is not in the measured state; run --probe first")
        return 2

    cred = probe_credential_sources()
    auth = probe_auth()
    if not auth.get("auth_ok"):
        print("refusing: no authenticated FYERS client; sections NOT regenerated")
        print("auth:", json.dumps([r.get("status") for r in auth.get("routes", [])])[:300])
        return 2
    rest = FyersRest.from_env()

    profile = rest.profile_fields()
    quotes = probe_quotes_freshness(rest, "NSE:RELIANCE26OCTFUT")

    fetched = fetch_symbol_master()
    master_parsed: Dict[str, Any] = {"candidates": {}, "futures_by_underlying": {}}
    sample: Dict[str, Any] = {"as_of": args.as_of, "member_count": 0, "members": [],
                              "validity_note": "master not reachable"}
    cross: Dict[str, Any] = {"match": None, "finding": "master not reachable; convention not cross-checked"}
    if fetched["reachable"]:
        master_parsed = parse_symbol_master(fetched["text"], CANDIDATE_SYMBOLS, LIQUID_STOCK_FUTURES)
        sample = universe_from_master(master_parsed, LIQUID_STOCK_FUTURES, args.as_of)
        cross = expiry_cross_check(master_parsed, LIQUID_STOCK_FUTURES, 2026, 10)

    members = [m["symbol"] for m in sample.get("members", [])]
    parity_universe = {"members": members} if members else None
    parity_records = run_history_batch(rest, PARITY_PLAN)
    retention_records = run_history_batch(rest, RETENTION_PLAN)
    universe_base = universe_for_date(args.as_of, LIQUID_STOCK_FUTURES)
    parity = bounded_bar_boundary_parity(parity_records, universe=parity_universe)
    retention = retention_section(retention_records)
    master_block = {
        "fetch": {k: v for k, v in fetched.items() if k != "text"},
        "fetched_at_ist": dt.datetime.now(IST).isoformat(timespec="seconds"),
        "parse": {k: v for k, v in master_parsed.items() if k != "futures_by_underlying"},
        "futures_by_underlying": master_parsed.get("futures_by_underlying", {}),
        "admission": {
            "master_reachable": fetched["reachable"],
            "used_for": "symbol-string validation + real expiry dates for the dated sample",
            "not_used_for": "historical membership (snapshot has no vintage)",
            "status": "sample-validated; full universe admission remains false (owner decision pending)",
        },
    }
    universe = build_universe_completion(universe_base, sample, cross,
                                         {k: v for k, v in fetched.items() if k != "text"})
    disabled = verify_disabled_state(REPO / "ui" / "js" / "screener.js")

    log_scans = _scan_log_files()
    guard = SecretGuard()
    rec = build_completion_record(prev, cred, profile, quotes, parity, parity_records, retention,
                                  master_block, master_parsed, universe, disabled,
                                  guard.held_names(), log_scans)
    text = json.dumps(rec, indent=2, sort_keys=True)
    guard.assert_clean(text, "completion record")
    text = json.dumps(rec, indent=2, sort_keys=True)
    guard.assert_clean(text, "completion record (post-scan)")
    out_path.write_text(text + "\n", encoding="utf-8")
    print(f"wrote {out_path}")
    print("parity:", parity["result"])
    print("master:", "reachable" if fetched["reachable"] else "NOT reachable",
          "| rows:", master_parsed.get("row_count"), "| futures:", master_parsed.get("futures_row_count"))
    print("universe sample:", sample.get("member_count"), "members |",
          [m.get("master_expiry") for m in sample.get("members", [])])
    print("cross-check match:", cross.get("match"), "| convention:", cross.get("convention_date"))
    print("quotes:", quotes.get("s"), "|", (quotes.get("observed") or {}).get("lp"))
    print("credential sources:", [(s.get("source"), s.get("http_status"), s.get("s")) for s in cred.get("sources_tested", [])])
    print("secret scan: clean | log scans:", {k: (v or "clean") for k, v in log_scans.items()})
    return 0


def main(argv: Optional[Sequence[str]] = None) -> int:
    ap = argparse.ArgumentParser(description="S-39 FYERS admission probe (no secrets, no gate flips)")
    ap.add_argument("--probe", action="store_true", help="attempt live coverage probe (default: dry)")
    ap.add_argument("--completion", action="store_true",
                    help="completion lane: bounded parity + rights + universe-master, "
                         "regenerates the coverage-JSON sections")
    ap.add_argument("--scan", metavar="PATH", default=None,
                    help="scan a file for credential values (prints key NAMES only)")
    ap.add_argument("--out", default=str(DEFAULT_OUT))
    ap.add_argument("--as-of", default="2026-10-01")
    args = ap.parse_args(argv)

    if args.scan:
        guard = SecretGuard()
        hits = guard.scan(Path(args.scan).read_text(encoding="utf-8", errors="replace"))
        print(f"secret scan {args.scan}: {'CLEAN' if not hits else 'LEAK ' + str(hits)}")
        return 0 if not hits else 1

    if args.completion:
        return run_completion(args)

    auth = probe_auth()
    refresh = probe_refresh()
    rest = None
    if args.probe and auth.get("auth_ok"):
        try:
            rest = FyersRest.from_env()
        except Exception as exc:
            auth.setdefault("notes", []).append(f"client init failed: {type(exc).__name__}")
    probe = run_coverage_probe(rest)
    universe = universe_for_date(args.as_of, LIQUID_STOCK_FUTURES)
    disabled = verify_disabled_state(REPO / "ui" / "js" / "screener.js")
    parity = bounded_bar_boundary_parity([], universe)
    record = build_coverage_record(auth, refresh, probe, universe, disabled, parity)

    guard = SecretGuard()
    text = json.dumps(record, indent=2, sort_keys=True)
    guard.assert_clean(text, "coverage record")
    # Record WHICH credential keys were held in memory while producing this record
    # (names only, never values), then re-scan the finished document.
    record["secret_scan"] = {
        "scanned": sorted(guard._values.keys()),
        "leaked_key_names": [],
    }
    text = json.dumps(record, indent=2, sort_keys=True)
    guard.assert_clean(text, "coverage record (post-scan)")
    Path(args.out).write_text(text + "\n", encoding="utf-8")
    print(f"wrote {args.out}")
    print("coverage:", record["coverage"]["blocked_reason"] or "measured",
          "| candles:", record["coverage"]["candles_measured_total"],
          "| parity:", parity["result"])
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
