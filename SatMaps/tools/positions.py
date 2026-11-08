"""tools/positions.py — Nightly position engine (Desk V2 §5.3, Step 6).

Deterministic evaluation of open positions against nightly market data and exit policies.
Implements the 7 next-action rules from SATMAPS_MASTER_SPEC_2026-09-26.md §5.3.
"""
from __future__ import annotations

import json
from pathlib import Path
from typing import Any, Dict, List, Optional


def evaluate_position(
    pos: Dict[str, Any],
    bar: Dict[str, Any],
    profile: str = "normal",
) -> Dict[str, Any]:
    """Evaluate next-action for an open position against the day's bar.

    Next action (first match wins):
    1. today's low <= stop -> Stop hit at ₹X — exit if not already done
    2. policy has time stop & daysHeld >= 3 & max close < entry + 0.5R -> Time stop — exit (not +0.5R by day 3)
    3. policy has partial & high >= partial level & not logged -> Sell ⅓ at ₹X (+nR)
    4. close >= entry + 1R & stop < entry -> Move stop to breakeven ₹entry
    5. trail rule met (close < ema10 for EMA trails; higher low for P6) -> Trail: exit next open / Raise stop to ₹X
    6. add-on allowed (aggressive profile & close >= entry + 1R & no add yet) -> Add-on allowed: +n sh at ₹X, stop ₹entry
    7. otherwise -> Hold — nothing to do (openR +nR, day N)
    """
    sym = pos.get("sym", "—")
    entry = float(pos.get("entry", 0.0))
    initial_stop = float(pos.get("initialStop", pos.get("stop", 0.0)))
    stop = float(pos.get("stop", initial_stop))
    qty = int(pos.get("shares", pos.get("qty", 0)))
    days_held = int(pos.get("daysHeld", 1))
    policy = str(pos.get("planPolicy", pos.get("policy", "P1"))).upper()
    partial_logged = bool(pos.get("partialLogged", False))
    add_logged = bool(pos.get("addLogged", False))
    higher_low = pos.get("higherLow")
    if higher_low is not None:
        higher_low = float(higher_low)

    o = bar.get("o")
    h = bar.get("h")
    l = bar.get("l")
    c = bar.get("c")
    ema10 = bar.get("ema10")

    r = entry - initial_stop
    has_valid_r = r > 0

    max_close = float(pos.get("maxClose", c if c is not None else entry))
    if c is not None and c > max_close:
        max_close = c

    open_r = ((c - entry) / r) if (has_valid_r and c is not None) else 0.0
    risk_now = (qty * max(0.0, c - stop)) if c is not None else 0.0

    rule_num = 7
    action_text = ""
    urgency = "hold"

    # Rule 1: today's low <= stop
    if l is not None and stop is not None and l <= stop:
        rule_num = 1
        action_text = f"Stop hit at ₹{stop:.2f} — exit if not already done"
        urgency = "exit"

    # Rule 2: policy has a time stop and daysHeld >= 3 and max close < entry + 0.5R
    elif (
        policy in ("P4", "P5", "P1")
        and days_held >= 3
        and has_valid_r
        and max_close < (entry + 0.5 * r)
    ):
        rule_num = 2
        action_text = "Time stop — exit (not +0.5R by day 3)"
        urgency = "exit"

    # Rule 3: policy has a partial and high >= partial level and partial isn't logged
    elif (
        policy in ("P3", "P5")
        and not partial_logged
        and has_valid_r
        and h is not None
        and h >= (entry + 2.0 * r)
    ):
        rule_num = 3
        partial_level = entry + 2.0 * r
        action_text = f"Sell ⅓ at ₹{partial_level:.2f} (+2.0R)"
        urgency = "partial"

    # Rule 4: close >= entry + 1R and stop < entry
    elif (
        has_valid_r
        and c is not None
        and c >= (entry + 1.0 * r)
        and stop < entry
    ):
        rule_num = 4
        action_text = f"Move stop to breakeven ₹{entry:.2f}"
        urgency = "adjust"

    # Rule 5: trail rule met
    # - 10-EMA trail (P2, P5)
    elif policy in ("P2", "P5") and ema10 is not None and c is not None and c < ema10:
        rule_num = 5
        action_text = "Trail: exit next open"
        urgency = "trail"
    # - Higher low trail (P6)
    elif policy == "P6" and higher_low is not None and higher_low > stop:
        rule_num = 5
        action_text = f"Raise stop to ₹{higher_low:.2f}"
        urgency = "trail"

    # Rule 6: add-on allowed (aggressive profile and close >= entry + 1R and no add yet)
    elif (
        profile == "aggressive"
        and has_valid_r
        and c is not None
        and c >= (entry + 1.0 * r)
        and not add_logged
    ):
        rule_num = 6
        add_qty = max(1, qty // 2)
        action_text = f"Add-on allowed: +{add_qty} sh at ₹{c:.2f}, stop ₹{entry:.2f}"
        urgency = "add"

    # Rule 7: otherwise
    else:
        rule_num = 7
        action_text = f"Hold — nothing to do (openR {open_r:+.1f}R, day {days_held})"
        urgency = "hold"

    return {
        "sym": sym,
        "entry": entry,
        "initialStop": initial_stop,
        "stop": stop,
        "qty": qty,
        "daysHeld": days_held,
        "policy": policy,
        "rPerShare": round(r, 2) if has_valid_r else None,
        "close": c,
        "openR": round(open_r, 2),
        "maxClose": round(max_close, 2),
        "riskNow": round(risk_now, 2),
        "ruleNum": rule_num,
        "nextAction": action_text,
        "urgency": urgency,
    }


def load_journal(path: Path) -> Dict[str, List[Dict[str, Any]]]:
    """Load journal from jsonl file."""
    open_pos: List[Dict[str, Any]] = []
    closed_pos: List[Dict[str, Any]] = []

    if not path.exists():
        return {"open": open_pos, "closed": closed_pos}

    for line in path.read_text(encoding="utf-8").splitlines():
        line = line.strip()
        if not line:
            continue
        try:
            rec = json.loads(line)
            action = rec.get("action", "").lower()
            if action in ("sell", "close", "closed"):
                closed_pos.append(rec)
            elif action in ("buy", "open", "log", "add"):
                # update or append
                sym = rec.get("sym")
                existing = next((p for p in open_pos if p.get("sym") == sym), None)
                if existing:
                    existing.update(rec)
                else:
                    open_pos.append(rec)
        except Exception:
            continue

    return {"open": open_pos, "closed": closed_pos}


def evaluate_journal(
    journal_path: Path,
    rows_by_sym: Dict[str, Dict[str, Any]],
    profile: str = "normal",
) -> Dict[str, List[Dict[str, Any]]]:
    """Evaluate journal positions against current session bars."""
    j = load_journal(journal_path)
    evaluated_open = []
    for pos in j.get("open", []):
        sym = pos.get("sym")
        bar = rows_by_sym.get(sym, {})
        ev = evaluate_position(pos, bar, profile=profile)
        # merge original metadata (entryStyle, houseFamily, etc.)
        merged = {**pos, **ev}
        evaluated_open.append(merged)

    return {
        "open": evaluated_open,
        "closed": j.get("closed", []),
    }
