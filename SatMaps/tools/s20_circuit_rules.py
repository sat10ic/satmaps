#!/usr/bin/env python
"""tools/s20_circuit_rules.py - build-graph node S-20, step E6.

E6  Locked-circuit fill rule + BZ exclusion, implemented and tested.

SPEC BASIS (read, quoted, not invented)
---------------------------------------
design/ENGINE_CORE_AUDIT_2026-09-27.md sec.9 minimal fix list item 6:
  "Circuit rule: when the exit bar has h==l and is at or below the stop,
   roll the exit to the next tradable open. Exclude the BZ series."

Audit F8 (sec.0/5): "Circuits are not modelled. 8.27% of E2 stop exits
  (9,181 / 111,074) land on a locked bar (h==l). The sim books the stop or
  open price where no sell could fill."

Audit F11 (sec.5): "Series: EQ 5.58M, BE 419,664 and BZ 38,367 filled trades.
  BZ should be excluded. BE (T2T) is fine for delivery swing trades."

Contradiction recorded, not smoothed: master spec sec.11.3 claims "the
existing conservative gap and circuit fills", while audit F8 finds no circuit
logic in tools/trade_sim.py. This tool implements the audit's rule; it does
NOT modify trade_sim.py (engine-lane, canonical read-only).

THE RULE, EXACTLY AS IMPLEMENTED
--------------------------------
locked(h, l)            := h and l finite and h == l
rule applies            := exit bar is locked. For a STOP exit the locked
                           bar's price is at or below the executed stop by
                           construction: 'gap through' fills at the open with
                           o <= stop (l == o when locked), 'stop traded into'
                           fires only when l <= the live stop. The recorded
                           exit price IS the executed level (live stop, or the
                           gap open), so the engine passes exit as the stop
                           and the audit's 'at or below the stop' condition
                           holds for every locked stop-exit bar. The narrower
                           plan-stop subset is reported as a diagnostic only
                           (moved-stop policies put the live stop above the
                           plan stop).
roll                    := scan forward from the exit bar; skip bars that are
                           themselves locked at/below the executed stop (not
                           tradable for an exit); fill at the first subsequent
                           bar's open. Bounded by ROLL_HORIZON sessions; if no
                           tradable bar is found, the trade is CENSORED
                           (no fill), not force-filled.
bz_excluded(series)     := series == 'BZ' (case-insensitive); EQ/BE/others kept.

IMPACT SAMPLE (audit-comparable)
--------------------------------
Population: E2 filled trades with exit_rule == 'STOP' (the audit's 111,074
population). For E2 the exit bar is derivable: exit bar = signal session +
hold_days in the symbol's own session sequence (trade_sim.py:657
hold_days = final_idx - entry_idx, entry_idx = -1 for E2). The recorded exit
is verified against that bar before any rule is applied. E1/E3 exit bars are
NOT derivable from the trade record (barwalk receipt, verbatim), so the
impact sample is E2-only, exactly like the audit's figure.

BZ: every filled trade's series is joined from the panel by (sym, session);
counts are compared with the audit's series distribution. The exclusion is
reported as counts (the canonical artifacts are not rewritten here).

Output: design/data/S20_CIRCUIT_BZ_2026-10-04.json
No promotion. Read-only on every canonical artifact.
"""
from __future__ import annotations

import datetime as dt
import json
import math
import os
import sys
import time

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PANEL = os.path.join(ROOT, "history", "panel_16y.parquet")
TRADES = os.path.join(ROOT, "history", "trades_16y_r_clean.parquet")
OUT = os.path.join(ROOT, "design", "data", "S20_CIRCUIT_BZ_2026-10-04.json")
ATTRIBUTION_ID = "attr-satmaps-s20-ca-circuits-20261004-sub01"

ROLL_HORIZON = 70          # same horizon as trade_sim.HORIZON (70 sessions)


# ---------------------------------------------------------------------------
# pure rule functions (stdlib only; unit-tested by
# tools/test_s20_corporate_actions_circuits.py)
# ---------------------------------------------------------------------------
def is_locked(h, l):
    """A locked (circuit) bar: high == low, both finite."""
    return (h is not None and l is not None
            and math.isfinite(h) and math.isfinite(l) and h == l)


def bz_excluded(series):
    """BZ-series names are excluded (audit F11); EQ/BE/other stay."""
    return series is not None and str(series).strip().upper() == "BZ"


def roll_locked_exit(bars, exit_idx, stop, horizon=ROLL_HORIZON):
    """Apply the audit sec.9 #6 rule to one exit.

    bars      : indexable sequence of dicts with 'o'/'h'/'l' (float or None).
    exit_idx  : index (in `bars`) of the recorded exit bar.
    stop      : the trade's plan stop.
    Returns a dict:
      rule_applied     - exit bar locked AND low <= stop
      rolled           - a tradable bar was found and the exit moves to its open
      new_exit         - the rolled fill price (or None)
      new_idx          - index of the rolled fill bar (or None)
      sessions_delayed - new_idx - exit_idx (or None)
      censored         - rule applied but no tradable bar within horizon
    """
    bar = bars[exit_idx]
    h, l = bar.get("h"), bar.get("l")
    if not is_locked(h, l) or not (l <= stop):
        return {"rule_applied": False, "rolled": False, "new_exit": None,
                "new_idx": None, "sessions_delayed": None, "censored": False}
    j = exit_idx + 1
    end = min(exit_idx + 1 + horizon, len(bars))
    while j < end:
        b = bars[j]
        hj, lj = b.get("h"), b.get("l")
        if not is_locked(hj, lj) or (lj is not None and lj > stop):
            o = b.get("o")
            if o is None or not math.isfinite(o):
                j += 1
                continue
            return {"rule_applied": True, "rolled": True, "new_exit": float(o),
                    "new_idx": j, "sessions_delayed": j - exit_idx, "censored": False}
        j += 1
    return {"rule_applied": True, "rolled": False, "new_exit": None,
            "new_idx": None, "sessions_delayed": None, "censored": True}


# ---------------------------------------------------------------------------
# real-data pass (numpy + pyarrow; imported lazily)
# ---------------------------------------------------------------------------
def main() -> int:
    import numpy as np
    import pyarrow.parquet as pq

    t_all = time.time()
    print("S-20 E6 locked-circuit fill rule + BZ exclusion")
    print("=" * 70)

    # ---- panel ------------------------------------------------------------
    codes = {}
    syms, parts, series_chunks = [], {k: [] for k in ("date", "o", "h", "l", "c")}, []
    pf = pq.ParquetFile(PANEL)
    for b in pf.iter_batches(batch_size=500_000,
                             columns=["sym", "date", "series", "o", "h", "l", "c"]):
        sy = b.column(0).to_pylist()
        syms.append(np.array([codes.setdefault(s, len(codes)) for s in sy], dtype=np.int32))
        parts["date"].append(np.asarray(b.column(1).to_numpy(zero_copy_only=False))
                             .astype("datetime64[D]").astype(np.int32))
        series_chunks.append(np.asarray(b.column(2).to_numpy(zero_copy_only=False), dtype=object))
        for i, k in enumerate(("o", "h", "l", "c")):
            parts[k].append(np.asarray(b.column(3 + i).to_numpy(zero_copy_only=False), dtype=np.float64))
    p = {k: np.concatenate(v) for k, v in parts.items()}
    p["sym"] = np.concatenate(syms)
    p["series"] = np.concatenate(series_chunks)
    order = np.lexsort((p["date"], p["sym"]))
    for k in p:
        p[k] = p[k][order]
    names = [None] * len(codes)
    for s, c in codes.items():
        names[c] = s
    starts = np.searchsorted(p["sym"], np.arange(len(codes)), side="left")
    ends = np.searchsorted(p["sym"], np.arange(len(codes)), side="right")
    pname_to_code = {name: code for code, name in enumerate(names)}
    print(f"  panel: {len(p['sym']):,} rows / {len(codes)} syms in {time.time()-t_all:.1f}s")

    def iso(v):
        return str(np.datetime64(int(v), "D"))

    # ---- trades pass ------------------------------------------------------
    tr_cols = ["style", "row_status", "exit_rule", "reason", "hold_days",
               "fill", "stop", "exit", "net_r", "gross_r", "cost_frac"]
    tr_codes = {}
    t_sym, t_date = [], []
    ex = {c: [] for c in tr_cols}
    pf = pq.ParquetFile(TRADES)
    t0 = time.time()
    for b in pf.iter_batches(batch_size=500_000, columns=["sym", "session"] + tr_cols):
        sy = b.column(0).to_pylist()
        t_sym.append(np.array([tr_codes.setdefault(s, len(tr_codes)) for s in sy], dtype=np.int32))
        t_date.append(np.asarray(b.column(1).to_numpy(zero_copy_only=False), dtype="U10")
                      .astype("datetime64[D]").astype(np.int32))
        for i, c in enumerate(tr_cols):
            col = b.column(2 + i)
            if str(col.type) in ("string", "large_string"):
                ex[c].append(np.asarray(col.to_numpy(zero_copy_only=False), dtype=object))
            else:
                a = np.asarray(col.to_numpy(zero_copy_only=False))
                if a.dtype == object:      # int/float column carrying nulls
                    a = np.array([np.nan if v is None else float(v) for v in a], dtype=np.float64)
                ex[c].append(a)
    tr = {"sym": np.concatenate(t_sym), "date": np.concatenate(t_date)}
    for c in tr_cols:
        tr[c] = np.concatenate(ex[c])
    order = np.lexsort((tr["date"], tr["sym"]))      # REQUIRED for searchsorted joins
    for k in tr:
        tr[k] = tr[k][order]
    print(f"  trades: {len(tr['sym']):,} rows in {time.time()-t0:.1f}s")

    filled = tr["row_status"] == ""
    n_filled = int(filled.sum())
    print(f"  filled trades: {n_filled:,}")

    # ---- BZ / series join for every filled trade --------------------------
    # NOTE: trades and panel carry INDEPENDENT symbol-code mappings; join by
    # NAME. (First run conflated the two code spaces and produced nonsense:
    # BE 90,195 / BZ 14 against the panel's real BZ population; fixed here,
    # prior console kept beside the artifact.)
    tr_names = {c: n for n, c in tr_codes.items()}
    t0 = time.time()
    filled_idx = np.flatnonzero(filled)
    fsym = tr["sym"][filled_idx]
    fdate = tr["date"][filled_idx]
    series_counts = {}
    join_misses = 0
    join_pos_misses = 0
    for code in np.unique(fsym):
        pcode = pname_to_code.get(tr_names.get(int(code)))
        if pcode is None:
            join_misses += int((fsym == code).sum())
            continue
        lo = int(np.searchsorted(fsym, code, side="left"))
        hi = int(np.searchsorted(fsym, code, side="right"))
        pdates = p["date"][starts[pcode]:ends[pcode]]
        pser = p["series"][starts[pcode]:ends[pcode]]
        pos = np.searchsorted(pdates, fdate[lo:hi])
        ok = (pos < len(pdates)) & (pdates[np.clip(pos, 0, len(pdates) - 1)] == fdate[lo:hi])
        join_pos_misses += int((~ok).sum())
        vals = pser[np.clip(pos, 0, len(pdates) - 1)][ok]
        u, cnt = np.unique(vals, return_counts=True)
        for v, c in zip(u, cnt):
            series_counts[str(v)] = series_counts.get(str(v), 0) + int(c)
    print(f"  series counts (filled): {series_counts} in {time.time()-t0:.1f}s "
          f"(join misses {join_misses}, pos misses {join_pos_misses})")
    bz_filled = series_counts.get("BZ", 0)

    # ---- E2 STOP population ----------------------------------------------
    e2_stop = filled & (tr["style"] == "E2") & (tr["exit_rule"] == "STOP")
    e2_idx = np.flatnonzero(e2_stop)
    n_e2_stop = len(e2_idx)
    print(f"  E2 filled STOP exits: {n_e2_stop:,}  (audit 111,074)")

    # locate exit bar and check locked
    n_locked = 0
    n_locked_at_below = 0
    n_locked_above = 0
    checked = 0
    mismatch = 0
    skip_hd = skip_nomap = skip_pos = skip_range = 0
    mismatch_examples = []
    rolled_rows = []
    t0 = time.time()
    for i in e2_idx:
        code = int(tr["sym"][i])
        pcode = pname_to_code.get(tr_names.get(code))
        if pcode is None:
            skip_nomap += 1
            continue
        sig_i = int(tr["date"][i])
        hd = tr["hold_days"][i]
        if hd is None or not np.isfinite(hd) or hd < 1:
            skip_hd += 1
            continue
        # exit bar = signal session + hold_days in the symbol's session sequence
        pdates = p["date"][starts[pcode]:ends[pcode]]
        pos = int(np.searchsorted(pdates, sig_i))
        if pos >= len(pdates) or pdates[pos] != sig_i:
            skip_pos += 1
            continue
        exi = pos + int(hd)
        if exi >= len(pdates):
            skip_range += 1
            continue
        h = float(p["h"][starts[pcode] + exi])
        l = float(p["l"][starts[pcode] + exi])
        o = float(p["o"][starts[pcode] + exi])
        stop = tr["stop"][i]
        exv = tr["exit"][i]
        # verify the recorded exit against the located bar.
        # NOTE: policies move the stop (BE at +1R for P2-P5, the higher-lows
        # trail for P6, the ema hard stop for P8h), so for 'stop traded into'
        # the invariant is containment: bar.low <= exit <= bar.high (the exit
        # is the LIVE stop, not necessarily the plan stop).
        checked += 1
        reason = str(tr["reason"][i])
        ok_here = False
        if "gap through" in reason:
            ok_here = abs(exv - o) < 1e-6
        elif "stop traded into" in reason:
            ok_here = (l - 1e-6) <= exv <= (h + 1e-6)
        else:
            ok_here = True   # other stop reasons not expected in this subset
        if not ok_here:
            mismatch += 1
            if len(mismatch_examples) < 5:
                mismatch_examples.append({"sym": names[code], "session": iso(sig_i),
                                          "reason": reason, "exit": exv, "bar_o": o, "stop": stop})
        if not is_locked(h, l):
            continue
        n_locked += 1
        if l <= stop:
            n_locked_at_below += 1
        else:
            n_locked_above += 1
        # The rule applies to every locked stop-exit bar: for 'stop traded into'
        # the recorded exit IS the live stop (bar.low <= exit by construction),
        # and for 'gap through' the exit is the bar's own open (l == o == exit).
        # A locked bar's price is therefore always at or below the executed
        # stop. The plan-stop test above is kept as a diagnostic only: moved-
        # stop policies (BE for P2-P5, the higher-lows trail for P6) put the
        # live stop above the plan stop, so the plan-stop subset undercounts.
        exv = tr["exit"][i]
        # build the bars list from the exit bar onward and apply the rule
        sl = slice(starts[pcode], ends[pcode])
        bars = [{"o": float(x), "h": float(y), "l": float(z)}
                for x, y, z in zip(p["o"][sl][exi:exi + ROLL_HORIZON + 2],
                                   p["h"][sl][exi:exi + ROLL_HORIZON + 2],
                                   p["l"][sl][exi:exi + ROLL_HORIZON + 2])]
        res = roll_locked_exit(bars, 0, float(exv), horizon=ROLL_HORIZON)
        rec_net = tr["net_r"][i]
        rec_gross = tr["gross_r"][i]
        cf = tr["cost_frac"][i]
        new_net = new_gross = None
        if res["rolled"]:
            r = float(tr["fill"][i]) - float(stop)
            new_gross = (res["new_exit"] - float(tr["fill"][i])) / r
            new_net = new_gross - float(cf) * (float(tr["fill"][i]) / r)
        rolled_rows.append({
            "sym": names[pcode], "session": iso(sig_i), "exit_date": iso(int(pdates[exi])),
            "recorded_net_r": float(rec_net) if np.isfinite(rec_net) else None,
            "recorded_gross_r": float(rec_gross) if np.isfinite(rec_gross) else None,
            "rolled": bool(res["rolled"]),
            "sessions_delayed": res["sessions_delayed"],
            "new_net_r": new_net,
            "new_gross_r": new_gross,
        })
    print(f"  exit-bar check: {checked:,} checked ({skip_nomap} no-map, {skip_hd} hd, "
          f"{skip_pos} pos, {skip_range} range skipped), {mismatch} mismatches; "
          f"locked: {n_locked:,} (plan-stop subset {n_locked_at_below:,}, "
          f"above plan stop {n_locked_above:,}) "
          f"in {time.time()-t0:.1f}s")

    rolled = [r for r in rolled_rows if r["rolled"]]
    censored = [r for r in rolled_rows if not r["rolled"]]
    def mean(xs):
        xs = [x for x in xs if x is not None]
        return sum(xs) / len(xs) if xs else None
    rec_nets = [r["recorded_net_r"] for r in rolled]
    new_nets = [r["new_net_r"] for r in rolled]
    delays = sorted(r["sessions_delayed"] for r in rolled if r["sessions_delayed"] is not None)

    result = {
        "attribution_id": ATTRIBUTION_ID,
        "node": "S-20",
        "step": "E6",
        "generated": dt.datetime.now().isoformat(timespec="seconds"),
        "lane": "engine only; no product build; no promotion; canonical artifacts read-only",
        "spec_refs": [
            "design/ENGINE_CORE_AUDIT_2026-09-27.md sec.9 fix list #6 (rule, verbatim)",
            "design/ENGINE_CORE_AUDIT_2026-09-27.md F8 (sec.0/5), F11 (sec.5)",
            "design/SATMAPS_V1_CONSOLIDATED_SPEC_2026-09-28.md sec.5 (E6)",
        ],
        "rule": {
            "quote": ("Circuit rule: when the exit bar has h==l and is at or below the stop, "
                      "roll the exit to the next tradable open. Exclude the BZ series."),
            "locked_bar": "h == l, both finite",
            "applies_when": ("exit bar locked; for a STOP exit the locked price is at or below the "
                             "executed stop by construction (gap-through: l == o == exit; "
                             "stop-traded-into: l <= live stop == exit), so the rule applies to "
                             "every locked stop-exit bar; the plan-stop subset is a diagnostic "
                             "only (moved stops: BE P2-P5, higher-lows trail P6)"),
            "roll": ("skip subsequent bars that are themselves locked at/below the executed stop "
                     "(not tradable for an exit); fill at the first subsequent bar's open; "
                     f"bounded by ROLL_HORIZON = {ROLL_HORIZON} sessions, else censored (no fill)"),
            "bz_exclusion": "series == 'BZ' excluded (case-insensitive); EQ/BE/other kept",
            "trade_sim_touched": False,
            "contradiction_recorded": ("master spec sec.11.3 claims 'the existing conservative gap and "
                                       "circuit fills'; audit F8 finds no circuit logic in "
                                       "tools/trade_sim.py - recorded, not smoothed; this tool does not "
                                       "modify trade_sim.py"),
        },
        "impact_sample": {
            "population": "E2 filled trades with exit_rule == 'STOP' (audit's 111,074 population)",
            "exit_bar_derivation": ("exit bar = signal session + hold_days in the symbol's own session "
                                    "sequence (trade_sim.py:657 hold_days = final_idx - entry_idx; "
                                    "entry_idx = -1 for E2)"),
            "n_e2_stop_exits": n_e2_stop,
            "n_exit_bars_checked": checked,
            "exit_check_mismatches": mismatch,
            "exit_check_skips": {"no_panel_map": skip_nomap, "hold_days_missing": skip_hd,
                                 "signal_session_not_in_panel": skip_pos,
                                 "exit_bar_past_data_end": skip_range},
            "exit_check_mismatch_examples": mismatch_examples,
            "n_locked": n_locked,
            "locked_pct": (n_locked / n_e2_stop) if n_e2_stop else None,
            "n_locked_plan_stop_subset": n_locked_at_below,
            "n_locked_above_plan_stop": n_locked_above,
            "rule_applied_to_all_locked": True,
            "audit_crosscheck": {"audit_n_total": 111074, "audit_n_locked": 9181,
                                 "audit_locked_pct": 0.0827},
            "rolled": {
                "n_rolled": len(rolled),
                "n_censored": len(censored),
                "mean_recorded_net_r": mean(rec_nets),
                "mean_rolled_net_r": mean(new_nets),
                "delta_net_r": (mean(new_nets) - mean(rec_nets)) if rec_nets and new_nets else None,
                "sessions_delayed_min": delays[0] if delays else None,
                "sessions_delayed_median": delays[len(delays)//2] if delays else None,
                "sessions_delayed_max": delays[-1] if delays else None,
            },
            "sample_rows": rolled_rows[:25],
        },
        "bz_exclusion": {
            "series_counts_filled_trades": series_counts,
            "n_filled_trades": n_filled,
            "bz_excluded_filled_trades": bz_filled,
            "audit_crosscheck": {"audit_EQ": "5.58M", "audit_BE": 419664, "audit_BZ": 38367},
            "note": ("exclusion reported as counts; canonical artifacts not rewritten; "
                     "BE (T2T) stays, per audit sec.5"),
        },
        "unit_tests": ("pure rule functions are unit-tested with synthetic bars in "
                       "tools/test_s20_corporate_actions_circuits.py (locked-at-stop roll, "
                       "upper-lock no-roll, consecutive locks, horizon censoring, BZ case rules)"),
        "no_promotion": ("No promotion: not referenced by config/gates.json; canonical cells, "
                         "net-R sidecars and ui/ untouched."),
        "limitations": [
            "E1/E3 exit bars are not derivable from the trade record (barwalk receipt: 'The "
            "artifact carries no exit-session column, so hold_days is the only record of where a "
            "trade ended'); the impact sample is E2-only, exactly like the audit's figure.",
            "The roll fills at the next tradable open regardless of its level; a fill below the "
            "stop is a real (worse) fill, not an error.",
            "Censored trades (no tradable bar within 70 sessions) carry no R; counted, not "
            "force-filled.",
            "Slippage/cost term unchanged from the recorded cost_frac; rolling only moves the exit.",
            "Disclosed fix: the first run conflated the trades and panel symbol-code mappings "
            "(independent dicts) in the exit-bar lookup and the series join, producing nonsense "
            "(BE 90,195 / BZ 14, 82% exit mismatches). Fixed by name-keyed mapping; the prior "
            "console is kept beside this artifact and the corrected numbers are the ones recorded "
            "here.",
        ],
    }
    with open(OUT, "w", encoding="utf-8") as fh:
        json.dump(result, fh, indent=1)
    print(f"  wrote {OUT} ({os.path.getsize(OUT):,} bytes)")
    print(f"  rolled: {len(rolled)}, censored: {len(censored)}, "
          f"mean recorded net R {mean(rec_nets)}, mean rolled net R {mean(new_nets)}")
    print(f"  BZ filled trades: {bz_filled:,} (audit 38,367)")
    print(f"total {time.time()-t_all:.1f}s")
    return 0


if __name__ == "__main__":
    sys.exit(main())
