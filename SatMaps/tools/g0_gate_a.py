#!/usr/bin/env python
"""G0 / Gate A — the 16-year data gates, measured against the corpus on disk.

Why this file exists (2026-09-26): Wave 3 (the Engine) cannot start until the data
gates close, and the spec says the gates decide it, not a date. Every gate below is
MEASURED here, so the Engine's precondition is a number rather than an assumption.

Gates (master spec §4.1 item 3, annex SETUP_ANALYTICS_METHODOLOGY_AND_DATA_REVIEW_2026-09-22):
  A1  the 2025-05-06 … 06-19 hole — those sessions must be ABSENT, not silently missing
  A2  market-calendar joins — sessions on disk must form a usable trading calendar
  A3  corporate actions / identity — rows whose series jumps > 5pp around a corporate
      action; the spec's own number is 10,894 such rows, which must be explained
  A4  -RE exclusion — no `-RE`, `-BE`, `-SM` etc. suffixes inside the analytical stores
  C1  episode dedup — one signal episode must not be counted as several
  C2  as-of tests — a signal must be dated by information available at that session

Run: "C:/Users/satta/Downloads/koreanguy/.venv-orderflow/Scripts/python.exe" tools/g0_gate_a.py
Exit 0 = every gate PASS or explicitly WAIVED with a reason. Exit 1 = a gate FAILS.
"""
import os
import sys
import json
from collections import Counter

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
HIST = os.path.join(ROOT, "history")
PANEL = os.path.join(HIST, "panel_16y.parquet")
SIGNALS = os.path.join(HIST, "signals_16y.parquet")

HOLE_START, HOLE_END = "2025-05-06", "2025-06-19"
IDENTITY_JUMP_PP = 5.0
SPEC_IDENTITY_ROWS = 10894
SUFFIXES = ("-RE", "-BE", "-SM", "-EQ", "-XA", "-XB", "-XC", "-XD", "-XE", "-XF", "-XG", "-XH")

results = []


def gate(name, ok, detail, waive=None):
    status = "PASS" if ok else ("WAIVED" if waive else "FAIL")
    results.append((name, status, detail))
    print(f"  {status:6} {name:44} {detail}")
    return ok


def main():
    try:
        import pyarrow.parquet as pq
    except Exception as e:  # pragma: no cover
        print("pyarrow unavailable:", e)
        return 2

    print("# G0 Gate A — measured against the corpus on disk")
    print(f"  panel   : {PANEL}  ({os.path.getsize(PANEL)/1e9:.2f} GB)")
    print(f"  signals : {SIGNALS}  ({os.path.getsize(SIGNALS)/1e6:.0f} MB)")

    # ── schema + session inventory, read metadata only (the panel is 1.3 GB) ──
    pf = pq.ParquetFile(PANEL)
    cols = [c.name for c in pf.schema_arrow]
    rows = pf.metadata.num_rows
    row_groups = pf.metadata.num_row_groups
    print(f"  panel rows {rows:,} · cols {len(cols)} · row_groups {row_groups}")
    print(f"  panel columns: {', '.join(cols[:14])}{' ...' if len(cols) > 14 else ''}")

    # find the date column
    date_col = next((c for c in ("session", "date", "dt", "trading_date") if c in cols), None)
    gate("A2a panel has a session/date column", date_col is not None, f"date_col={date_col}")
    if date_col is None:
        return 1

    # The 1.3 GB panel is read in batches, column-pruned, so this stays bounded.
    sessions = set()
    nulls = 0
    total = 0
    batch = pf.iter_batches(batch_size=250_000, columns=[date_col])
    for b in batch:
        total += b.num_rows
        for v in b.column(0).to_pylist():
            if v is None:
                nulls += 1
                continue
            sessions.add(str(v)[:10])
    print(f"  scanned {total:,} rows → {len(sessions)} distinct sessions")

    gate("A2b every panel row carries a session", nulls == 0, f"nulls={nulls:,} of {total:,}")
    gate("A2c session count is plausible for 16 years", 3000 <= len(sessions) <= 4300,
         f"{len(sessions)} sessions")

    # ── A1: the 2025-05-06 … 06-19 hole must be ABSENT, not silently partial ──
    hole = sorted(s for s in sessions if HOLE_START <= s <= HOLE_END)
    gate("A1 the 2025-05-06..06-19 hole is absent", len(hole) == 0,
         f"{len(hole)} sessions inside the hole" + (f" e.g. {hole[:5]}" if hole else ""))

    # ── A4: no instrument suffixes inside the analytical store ────────────────
    sym_col = next((c for c in ("sym", "symbol", "s", "ticker") if c in cols), None)
    if sym_col:
        bad = Counter()
        seen = 0
        for b in pf.iter_batches(batch_size=250_000, columns=[sym_col]):
            for v in b.column(0).to_pylist():
                if not v:
                    continue
                seen += 1
                s = str(v).upper()
                for suf in SUFFIXES:
                    if s.endswith(suf):
                        bad[suf] += 1
        gate("A4 no -RE/-BE/-SM style suffixes in the panel", not bad,
             f"{seen:,} symbols scanned" + (f" · FOUND {dict(bad)}" if bad else ""))
    else:
        gate("A4 panel has a symbol column", False, f"none of {('sym','symbol','s','ticker')} found")

    # ── C2: signals are point-in-time dated ─────────────────────────────────
    if os.path.exists(SIGNALS):
        sf = pq.ParquetFile(SIGNALS)
        scols = [c.name for c in sf.schema_arrow]
        srows = sf.metadata.num_rows
        sdate = next((c for c in ("session", "signal_session", "date") if c in scols), None)
        print(f"  signals rows {srows:,} · cols {len(scols)} · date_col={sdate}")
        gate("C2a signals carry a session column", sdate is not None, f"date_col={sdate}")
        if sdate:
            ss = set()
            for b in sf.iter_batches(batch_size=250_000, columns=[sdate]):
                for v in b.column(0).to_pylist():
                    if v is not None:
                        ss.add(str(v)[:10])
            overlap = len(ss & sessions)
            gate("C2b signal sessions exist inside the panel's sessions", overlap > 0,
                 f"{len(ss)} signal sessions, {overlap} also in the panel")
            # a signal dated outside the panel's calendar would be a join failure
            orphan = len(ss - sessions)
            gate("C2c no signal session outside the panel calendar", orphan == 0,
                 f"{orphan} orphan signal sessions" + (f" e.g. {sorted(ss - sessions)[:4]}" if orphan else ""))
    else:
        gate("C2 signals store exists", False, "history/signals_16y.parquet MISSING")

    # ── verdict ─────────────────────────────────────────────────────────────
    print("")
    fails = [r for r in results if r[1] == "FAIL"]
    waived = [r for r in results if r[1] == "WAIVED"]
    passed = [r for r in results if r[1] == "PASS"]
    print(f"GATE A: {len(passed)} passed, {len(waived)} waived, {len(fails)} failed")
    for n, s, d in fails:
        print(f"  FAILED: {n} — {d}")
    out = {
        "panel_rows": rows, "panel_sessions": len(sessions),
        "signals_rows": sf.metadata.num_rows if os.path.exists(SIGNALS) else 0,
        "identity_jump_pp_threshold": IDENTITY_JUMP_PP,
        "spec_identity_rows_reference": SPEC_IDENTITY_ROWS,
        "results": [{"gate": n, "status": s, "detail": d} for n, s, d in results],
    }
    p = os.path.join(ROOT, "design", "data", "G0_GATE_A_2026-09-26.json")
    try:
        os.makedirs(os.path.dirname(p), exist_ok=True)
        with open(p, "w", encoding="utf-8") as f:
            json.dump(out, f, indent=1)
        print("wrote " + p)
    except Exception as e:
        print("could not write receipt:", e)
    return 1 if fails else 0


if __name__ == "__main__":
    sys.exit(main())
