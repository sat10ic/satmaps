"""Paired paper ledger for the intraday gate: Arms A, B and C, costs, hold settlement, the registered read.

Arm A  GATED_LIVE          the triggered stock, filled at the open of the bar after the closed trigger bar
Arm B  BLIND_OPEN_CONTROL  the same stock on the same day, bought at that morning's 09:15 open (exists only on trigger days: timing)
Arm C  ALL_CANDIDATES_OPEN every admitted gate-lane candidate bought at the 09:15 open each day (selection v timing)

Rules: append-only. A row id is "<ARM>|<trade_date>|<SYMBOL>" and is written once. An open row may receive later
fields (fill, Day-1 close, hold outcomes); once a row is finished it is never altered, and save() refuses to
write a file in which a finished row differs from what was finished. Writes are atomic (temp file, fsync, os.replace).
Paper only. No order is placed by anything in this module. Stdlib only.
"""
from __future__ import annotations

import json
import math
import os
import random
import sys
from pathlib import Path

_HERE = Path(__file__).resolve().parent
if str(_HERE.parent) not in sys.path:
    sys.path.insert(0, str(_HERE.parent))
from intraday import gate_config as G  # noqa: E402

ARM_A, ARM_B, ARM_C = "GATED_LIVE", "BLIND_OPEN_CONTROL", "ALL_CANDIDATES_OPEN"
ARMS = (ARM_A, ARM_B, ARM_C)
OPEN, FINISHED = "open", "finished"


class DuplicateRow(ValueError):
    pass


class FinishedRowError(ValueError):
    pass


def atomic_write_json(path, obj) -> None:
    """Write obj as JSON so a reader sees either the old file or the new one, never a half file."""
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_name(path.name + ".tmp")
    with open(tmp, "w", encoding="utf-8") as fh:
        json.dump(obj, fh, indent=1, sort_keys=True, default=str)
        fh.flush()
        os.fsync(fh.fileno())
    os.replace(tmp, path)


# ---- costs ----------------------------------------------------------------------

def shares_for(price: float, ticket_rs: float = G.TICKET_RS) -> int:
    """Whole shares for one paper ticket; at least one share."""
    return max(1, int(ticket_rs // price)) if price > 0 else 0


def cost_itemised(entry_px: float, exit_px: float, shares: int, c: dict = G.COST_ITEMISED) -> dict:
    """Primary model (edge hunt F3 item B2): slippage moves both fills; STT on both sides; levies by side;
    the depository charge once per sale; zero brokerage."""
    buy_fill = entry_px * (1 + c["slippage_each_side"])
    sell_fill = exit_px * (1 - c["slippage_each_side"])
    buy_v, sell_v = buy_fill * shares, sell_fill * shares
    charges = (c["stt_each_side"] * (buy_v + sell_v) + c["levies_buy"] * buy_v + c["levies_sell"] * sell_v
               + c["dp_per_sale_rs"])
    net = sell_v - buy_v - charges
    return {"buy_fill": buy_fill, "sell_fill": sell_fill, "charges_rs": charges, "net_rs": net,
            "post_tax_rs": net - G.STCG_RATE * max(net, 0.0)}


def cost_flat(entry_px: float, exit_px: float, shares: int, each_side: float = G.COST_FLAT_EACH_SIDE) -> dict:
    """The supplied spec's flat 0.50% round trip (0.25% a side on traded value; slippage included)."""
    charges = each_side * (entry_px + exit_px) * shares
    net = (exit_px - entry_px) * shares - charges
    return {"charges_rs": charges, "net_rs": net, "post_tax_rs": net - G.STCG_RATE * max(net, 0.0)}


# ---- rows -----------------------------------------------------------------------

def row_id(arm: str, trade_date: str, symbol: str) -> str:
    return f"{arm}|{trade_date}|{symbol}"


def make_row(arm: str, trade_date: str, symbol: str, lane: str, entry_price: float, entry_at: str,
             adr20_pct: float, **extra) -> dict:
    risk_ps = G.STOP_ADR_MULT * adr20_pct * entry_price
    row = {"id": row_id(arm, trade_date, symbol), "arm": arm, "trade_date": trade_date, "symbol": symbol,
           "lane": lane, "entry_price": entry_price, "entry_at": entry_at, "adr20_pct": adr20_pct,
           "shares": shares_for(entry_price), "risk_per_share": risk_ps, "stop": entry_price - risk_ps,
           "status": OPEN, "day1": None, "holds": {}, "day1_abort_warning": False}
    row.update(extra)
    return row


def day1_close_metrics(high: float, low: float, close: float) -> dict:
    rng = high - low
    strength = (close - low) / rng if rng > 0 else None
    return {"high": high, "low": low, "close": close, "close_strength": strength,
            "top30": None if strength is None else strength >= G.CLOSE_STRENGTH_TOP}


def settle_hold(row: dict, day1_low_after_fill: float, day1_close: float, later_days: list, hold: int):
    """Outcome of one hold, or None while fewer than `hold` sessions are known.
    Session 1 is the entry day. Stop = entry - 2.5 x ADR20 x entry. Day 1: the stop is hit if any low after the fill
    reaches it (fill at the stop). Later days: an open at or under the stop fills at the open, else a low at or
    under it fills at the stop. Otherwise exit at the close of session `hold`."""
    entry, stop, shares = row["entry_price"], row["stop"], row["shares"]
    exit_px = reason = exit_day = None
    if day1_low_after_fill <= stop:
        exit_px, reason, exit_day = stop, "STOP", row["trade_date"]
    else:
        if len(later_days) < hold - 1:
            return None
        for k, d in enumerate(later_days[:hold - 1]):
            if d["open"] <= stop:
                exit_px, reason, exit_day = d["open"], "STOP_GAP", str(d["day"])
                break
            if d["low"] <= stop:
                exit_px, reason, exit_day = stop, "STOP", str(d["day"])
                break
        if exit_px is None:
            last = later_days[hold - 2] if hold > 1 else None
            exit_px = last["close"] if last else day1_close
            exit_day = str(last["day"]) if last else row["trade_date"]
            reason = "TIME"
    risk_rs = shares * row["risk_per_share"]
    it, fl = cost_itemised(entry, exit_px, shares), cost_flat(entry, exit_px, shares)
    gross = (exit_px - entry) * shares
    return {"exit_day": exit_day, "exit_price": exit_px, "reason": reason, "gross_rs": gross,
            "gross_r": gross / risk_rs if risk_rs else None,
            "net_rs_itemised": it["net_rs"], "net_r_itemised": it["net_rs"] / risk_rs if risk_rs else None,
            "net_rs_flat": fl["net_rs"], "net_r_flat": fl["net_rs"] / risk_rs if risk_rs else None,
            "post_tax_rs_itemised": it["post_tax_rs"], "post_tax_rs_flat": fl["post_tax_rs"]}


# ---- the ledger -----------------------------------------------------------------

class IntradayLedger:
    def __init__(self, path, kind: str = "live"):
        self.path = Path(path)
        if self.path.exists():
            with open(self.path, encoding="utf-8") as fh:
                self.data = json.load(fh)
        else:
            self.data = {"_meta": {"kind": kind, "paper_only": True, "arms": list(ARMS),
                                   "rules": "append-only; finished rows never altered; atomic writes",
                                   "config": G.snapshot()},
                         "rows": [], "audit": []}
        self._index = {r["id"]: r for r in self.data["rows"]}
        self._audit_ids = {a["id"] for a in self.data["audit"]}
        self._finished = {r["id"]: json.dumps(r, sort_keys=True, default=str)
                          for r in self.data["rows"] if r["status"] == FINISHED}

    @property
    def rows(self):
        return self.data["rows"]

    def get(self, rid: str):
        return self._index.get(rid)

    def add_row(self, row: dict) -> dict:
        if row["id"] in self._index:
            raise DuplicateRow(row["id"])
        self.data["rows"].append(row)
        self._index[row["id"]] = row
        return row

    def update(self, rid: str, **fields) -> dict:
        row = self._index[rid]
        if row["status"] == FINISHED:
            raise FinishedRowError(rid)
        for k, v in fields.items():
            if k == "holds":
                row["holds"].update(v)
            else:
                row[k] = v
        return row

    def finish(self, rid: str, **fields) -> dict:
        row = self.update(rid, **fields)
        row["status"] = FINISHED
        self._finished[rid] = json.dumps(row, sort_keys=True, default=str)
        return row

    def add_audit(self, cohort: str, trade_date: str, symbol: str, **fields) -> bool:
        """SUPPRESSED_VETO / EXTENDED_SKIP cohort rows: one per cohort, symbol and day. False if already there."""
        aid = f"{cohort}|{trade_date}|{symbol}"
        if aid in self._audit_ids:
            return False
        self.data["audit"].append({"id": aid, "cohort": cohort, "trade_date": trade_date, "symbol": symbol, **fields})
        self._audit_ids.add(aid)
        return True

    def set_audit_day1(self, trade_date: str, metrics_by_symbol: dict) -> None:
        for a in self.data["audit"]:
            if a["trade_date"] == trade_date and a.get("day1") is None and a["symbol"] in metrics_by_symbol:
                a["day1"] = metrics_by_symbol[a["symbol"]]

    def settle(self, rid: str, day1_low_after_fill: float, day1: dict, later_days: list) -> dict:
        """Write Day-1 close metrics and any hold that is now complete; finish the row when every hold is known."""
        row = self._index[rid]
        if row["status"] == FINISHED:
            return row
        holds = dict(row["holds"])
        for h in G.HOLD_SESSIONS:
            if str(h) not in holds:
                out = settle_hold(row, day1_low_after_fill, day1["close"], later_days, h)
                if out is not None:
                    holds[str(h)] = out
        self.update(rid, day1=day1, holds=holds, day1_low_after_fill=day1_low_after_fill)
        if all(str(h) in holds for h in G.HOLD_SESSIONS):
            self.finish(rid)
        return row

    def save(self) -> None:
        for rid, frozen in self._finished.items():
            if json.dumps(self._index[rid], sort_keys=True, default=str) != frozen:
                raise FinishedRowError(f"finished row {rid} was altered in memory; refusing to write")
        atomic_write_json(self.path, self.data)


# ---- the read -------------------------------------------------------------------

def counted_a_rows(rows: list, hold: int = G.HOLD_SESSIONS[0]) -> list:
    """Non-overlapping Arm A trades (defined in the adaptation): in entry order, a symbol's trade counts only when
    its previous counted trade's `hold`-session outcome ended before this entry date."""
    out, last_exit = [], {}
    for r in sorted((r for r in rows if r["arm"] == ARM_A and str(hold) in r["holds"]),
                    key=lambda r: (r["trade_date"], r["entry_at"], r["symbol"])):
        prev = last_exit.get(r["symbol"])
        if prev is None or r["trade_date"] > prev:
            out.append(r)
            last_exit[r["symbol"]] = r["holds"][str(hold)]["exit_day"]
    return out


def block_bootstrap(values: list, block: int = G.BOOT_BLOCK_DAYS, draws: int = G.BOOT_DRAWS,
                    seed: int = G.BOOT_SEED, ci: float = G.BOOT_CI):
    """Moving-block bootstrap of the mean over values in date order (one value per trading day).
    Blocks of `block` consecutive days, starts uniform, joined and cut to len(values). Returns (mean, lo, hi)."""
    n = len(values)
    if n == 0:
        return None
    mean = sum(values) / n
    b = min(block, n)
    rng = random.Random(seed)
    starts = n - b + 1
    means = []
    for _ in range(draws):
        sample = []
        while len(sample) < n:
            s = rng.randrange(starts)
            sample.extend(values[s:s + b])
        means.append(sum(sample[:n]) / n)
    means.sort()
    lo = means[int(math.floor((1 - ci) / 2 * (draws - 1)))]
    hi = means[int(math.ceil((1 + ci) / 2 * (draws - 1)))]
    return mean, lo, hi


def _by_day(pairs):
    days = {}
    for d, v in pairs:
        days.setdefault(d, []).append(v)
    return [sum(v) / len(v) for _, v in sorted(days.items())]


def read(rows: list, hold: int, metric: str = "net_r_itemised") -> dict:
    """Paired differences on one hold. A - B (timing), B - C (selection), A - C (both), each a per-day mean,
    with the 20-day block bootstrap. Also the read trigger and the pass bar as written in the adaptation."""
    h = str(hold)
    a_rows = counted_a_rows(rows, hold=G.HOLD_SESSIONS[0])
    b = {(r["trade_date"], r["symbol"]): r for r in rows if r["arm"] == ARM_B and h in r["holds"]}
    c_by_day = {}
    for r in rows:
        if r["arm"] == ARM_C and h in r["holds"]:
            c_by_day.setdefault(r["trade_date"], []).append(r["holds"][h][metric])
    ab, a_own, bc, ac = [], [], [], []
    for r in a_rows:
        if h not in r["holds"]:
            continue
        key = (r["trade_date"], r["symbol"])
        a_v = r["holds"][h][metric]
        a_own.append((r["trade_date"], a_v))
        c_mean = sum(c_by_day[key[0]]) / len(c_by_day[key[0]]) if c_by_day.get(key[0]) else None
        if key in b:
            b_v = b[key]["holds"][h][metric]
            ab.append((key[0], a_v - b_v))
            if c_mean is not None:
                bc.append((key[0], b_v - c_mean))
        if c_mean is not None:
            ac.append((key[0], a_v - c_mean))
    n_pairs, n_days = len(ab), len({d for d, _ in ab})
    ready = n_pairs >= G.READ_MIN_TRADES and n_days >= G.READ_MIN_DISTINCT_DAYS
    ab_ci, a_ci = block_bootstrap(_by_day(ab)), block_bootstrap(_by_day(a_own))
    passed = None
    if ready and ab_ci and a_ci:
        passed = ab_ci[1] > 0 and a_ci[0] > 0
    return {"hold_sessions": hold, "metric": metric, "pairs": n_pairs, "distinct_days": n_days, "ready": ready,
            "a_minus_b": ab_ci, "b_minus_c": block_bootstrap(_by_day(bc)), "a_minus_c": block_bootstrap(_by_day(ac)),
            "a_own": a_ci, "passed": passed,
            "note": "per-day means; 20-trading-day moving blocks; 90% range; pass needs A-B range above 0 and A's own mean above 0"}


def close_strength_rates(rows: list, audit: list) -> dict:
    """Secondary metric: share of Day-1 closes in the top 30% of the day's range, by cohort."""
    def rate(items):
        vals = [x["day1"]["top30"] for x in items if x.get("day1") and x["day1"].get("top30") is not None]
        return {"n": len(vals), "top30_per_100": round(100.0 * sum(vals) / len(vals), 1) if vals else None}
    return {"ACTIONABLE_ENTRY": rate([r for r in rows if r["arm"] == ARM_A]),
            "SUPPRESSED_VETO": rate([a for a in audit if a["cohort"] == "SUPPRESSED_VETO"]),
            "EXTENDED_SKIP": rate([a for a in audit if a["cohort"] == "EXTENDED_SKIP"])}


def ml_unlocked(rows: list, primary_passed: bool) -> bool:
    """Weights stay 1/1/1/1 until 200 non-overlapping trades AND the fixed gate passed its primary read."""
    return bool(primary_passed) and len(counted_a_rows(rows)) >= G.ML_UNLOCK_TRADES
