#!/usr/bin/env python3
"""G65 rme250 warm-load proof — in-process, no full build.

What it proves, on the SAME symbols and the same session window:
  1. rme250: null under the 253-session main load, non-null under the production path
     (main load + the wider closes-only warm store). The warm value is cross-checked
     against the G65 engine itself (`compute_stage_series`) run on the FULL wider load,
     so the targeted rank path is the engine's own rule, not an approximation.
  2. rme100 and every other G65 field: byte-identical before/after. The ONLY permitted
     diffs are rme250 (null -> value) and rmeNote (warmup note -> null) on the rows where
     rme250 becomes computable; where rme250 stays null rmeNote is byte-identical too.
  3. Non-G65 row metrics (adr20, burstPower, rmv/rmvTight): identical between the two
     FULL loads (253 vs the wider width) and identical before/after, and the wider load's
     per-symbol series is the 253-load series with older bars prepended (byte-identical
     overlap — no data revision).
  4. Blast radius: the warm store is referenced only by build_stage_row (source-level
     check over every function in build_theme_matrix).

Usage:
  python tools/rme250_check.py          # the before/after proof
  python tools/rme250_check.py --mem    # peak memory of the loads (own process, clean)
"""
from __future__ import annotations

import gc
import inspect
import sys
import time
import tracemalloc
from pathlib import Path

HERE = Path(__file__).resolve().parent
REPO = HERE.parent
if str(REPO) not in sys.path:
    sys.path.insert(0, str(REPO))

import build_theme_matrix as b  # noqa: E402

try:
    from unidesk.momentum.features.adr_atr import adr  # noqa: E402
except ImportError:  # degraded environment: adr20 becomes "n/a", never a false pass
    adr = None

N_C = 40
MAIN_WIDTH = 253
WARM_WIDTH = b.RME250_LOAD_SESSIONS                    # 340 requested -> 327 sessions
WARM_MIN = b.WST_RME_L250 + b.WST_MA50_LEN             # 300 bars the rme250 rank needs
SAMPLES = ("RELIANCE", "TCS", "HDFCBANK", "SBIN", "INFY", "ITC", "TATAMOTORS", "IDEA",
           "BHARTIARTL", "LT")

failures: list[str] = []


def check(ok: bool, label: str) -> bool:
    print(f"  {'PASS' if ok else 'FAIL'}  {label}")
    if not ok:
        failures.append(label)
    return bool(ok)


def metrics(s_data: dict) -> dict:
    """Cheap non-G65 row metrics, straight from the production functions."""
    h, l, c = s_data["highs"], s_data["lows"], s_data["closes"]
    rmv, tight = b.compute_rmv(h, l, c)
    return {
        "adr20": (round(float(adr(h, l, 20)[-1]), 4) if (adr and len(h) >= 20) else None),
        "burstPower": b.compute_burst_power(s_data["changes"], 126),
        "rmv": None if rmv is None else round(float(rmv), 4),
        "rmvTight": bool(tight),
    }


def mem_mode() -> int:
    """Peak Python memory of: main 253 load · full loader widened · closes-only warm."""
    for label, fn in (
        (f"load_canonical_data({MAIN_WIDTH})   [production main load]",
         lambda: b.load_canonical_data(MAIN_WIDTH)),
        (f"load_canonical_data({WARM_WIDTH})   [what widening the single load would cost]",
         lambda: b.load_canonical_data(WARM_WIDTH)),
        (f"load_rme_warm_closes({WARM_WIDTH})  [closes-only warm store = production]",
         lambda: b.load_rme_warm_closes()),
    ):
        gc.collect()
        tracemalloc.start()
        t0 = time.time()
        obj = fn()
        dt_s = time.time() - t0
        _cur, peak = tracemalloc.get_traced_memory()
        tracemalloc.stop()
        n_sym = len(obj[1]) if isinstance(obj, tuple) else len(obj)
        print(f"{label}: {n_sym} symbols, {dt_s:.1f}s, tracemalloc peak +{peak / 1e6:.1f} MB")
        del obj
        gc.collect()
    return 0


def main() -> int:
    print("=" * 78)
    print("G65 rme250 warm-load proof")
    print("=" * 78)

    # ── the wider FULL load, sampled and released early (proof input only) ──────────
    t0 = time.time()
    dates_wide, wide = b.load_canonical_data(WARM_WIDTH)
    t_wide = time.time() - t0
    qualified = sorted(s for s, v in wide.items() if len(v["closes"]) >= WARM_MIN)
    picks = [s for s in SAMPLES if s in wide and len(wide[s]["closes"]) >= WARM_MIN]
    for s in qualified:
        if len(picks) >= 8:
            break
        if s not in picks:
            picks.append(s)
    shorts = [s for s in sorted(wide)
              if len(wide[s]["closes"]) < WARM_MIN and wide[s]["dates"]
              and wide[s]["dates"][-1] == dates_wide[-1]][:2]   # traded on the newest session
    picks = picks + shorts
    wide_sample = {s: {k: list(v) for k, v in wide[s].items()} for s in picks}
    del wide
    gc.collect()

    # ── the production pair: 253-session main load + closes-only warm store ─────────
    t0 = time.time()
    dates_main, main = b.load_canonical_data(MAIN_WIDTH)
    t_main = time.time() - t0
    t0 = time.time()
    warm = b.load_rme_warm_closes()
    t_warm = time.time() - t0
    print(f"main load : {len(dates_main)} sessions {dates_main[0]} -> {dates_main[-1]}  "
          f"({len(main)} symbols, {t_main:.1f}s)   [production]")
    print(f"wide load : {len(dates_wide)} sessions {dates_wide[0]} -> {dates_wide[-1]}  "
          f"(full loader at width {WARM_WIDTH}, {t_wide:.1f}s)   [proof input]")
    print(f"warm store: {len(warm)} symbols, {t_warm:.1f}s   [production rme250 input]")
    print(f"rme250 warmup needs {WARM_MIN} bars; the main load carries {len(dates_main)} sessions")
    print()

    # ── cross-section impact ────────────────────────────────────────────────────────
    before_nonnull = sum(1 for s in main if len(main[s]["closes"]) >= WARM_MIN)
    after_vals = {s: b.rme250_last_from_closes(warm.get(s) or []) for s in main}
    after_nonnull = sum(1 for v in after_vals.values() if v is not None)
    short_warm = sum(1 for s in main if len(warm.get(s) or []) < WARM_MIN)
    print(f"rme250 over the main-load cross-section ({len(main)} rows): "
          f"BEFORE non-null {before_nonnull}  ->  AFTER non-null {after_nonnull}")
    print(f"  rows still null: {len(main) - after_nonnull} "
          f"({short_warm} have a warm series shorter than {WARM_MIN} bars)")

    # global (not sampled) check: the warm store is the main closes with older bars
    # prepended for EVERY row the build will publish — otherwise the rank input would be
    # a different series than the row's own.
    bad_tail = [s for s in main
                if (warm.get(s) or [])[-len(main[s]["closes"]):] != list(main[s]["closes"])]
    print(f"  warm-store tail == main closes on {len(main) - len(bad_tail)}/{len(main)} rows"
          + (f"  MISMATCHES: {bad_tail[:10]}" if bad_tail else ""))
    if bad_tail:
        check(False, f"warm-store tail mismatch on {len(bad_tail)} rows: {bad_tail[:10]}")
    misaligned = [s for s in main if b.rme_warm_last_date(s) != main[s]["dates"][-1]]
    print(f"  warm-store last session == row's last session on "
          f"{len(main) - len(misaligned)}/{len(main)} rows"
          + (f"  MISALIGNED: {misaligned[:10]}" if misaligned else ""))
    if misaligned:
        check(False, f"warm-store last-session mismatch on {len(misaligned)} rows: {misaligned[:10]}")
    print()

    # ── sample table: before/after on the same symbols ──────────────────────────────
    header = (f"{'symbol':<12}{'main':>5}{'warm':>5}{'wide':>5}{'rme250 before':>14}"
              f"{'rme250 after':>13}{'rme100 before':>14}{'rme100 after':>13}")
    print(header)
    print("-" * len(header))
    rows = []
    for sym in picks:
        s_data = main[sym]
        w = warm.get(sym) or []
        before = b.build_stage_row(s_data, N_C, None)             # 253-only path (pre-change)
        after = b.build_stage_row(s_data, N_C, None, sym)         # production path (post-change)
        eng_wide = b.compute_stage_series(wide_sample[sym]["highs"], wide_sample[sym]["lows"],
                                          wide_sample[sym]["closes"], wide_sample[sym]["volumes"],
                                          wide_sample[sym]["dates"])["rme250"][-1]
        rows.append({"sym": sym, "s": s_data, "w": w, "before": before, "after": after,
                     "eng_wide": eng_wide, "wide": wide_sample[sym]})
        print(f"{sym:<12}{len(s_data['closes']):>5}{len(w):>5}{len(wide_sample[sym]['closes']):>5}"
              f"{str(before['rme250']):>14}{str(after['rme250']):>13}"
              f"{str(before['rme100']):>14}{str(after['rme100']):>13}")
    print()

    # ── (a) rme250 non-null after, null before, engine agrees ───────────────────────
    print("(a) rme250 under the new load")
    for r in rows:
        sym, w, before, after = r["sym"], r["w"], r["before"], r["after"]
        check(before["rme250"] is None,
              f"{sym}: rme250 null under the 253-session main load (before={before['rme250']!r})")
        if len(w) >= WARM_MIN:
            check(isinstance(after["rme250"], int),
                  f"{sym}: rme250 non-null after ({after['rme250']!r}, {len(w)} warm bars)")
            check(after["rme250"] == b.rme250_last_from_closes(w),
                  f"{sym}: == rme250_last_from_closes on the warm store ({after['rme250']!r})")
            check(after["rme250"] == r["eng_wide"],
                  f"{sym}: == the G65 engine on the FULL wider load ({r['eng_wide']!r})")
        else:
            check(after["rme250"] is None,
                  f"{sym}: short warm series ({len(w)} bars) -> rme250 stays null")

    # ── (b) every other G65 field byte-identical ────────────────────────────────────
    print("\n(b) G65 fields before vs after (same symbols, same n_c window)")
    for r in rows:
        sym, before, after = r["sym"], r["before"], r["after"]
        diffs = {k: (before[k], after[k]) for k in b.G65_FIELDS if before[k] != after[k]}
        unexpected = {k: v for k, v in diffs.items() if k not in ("rme250", "rmeNote")}
        check(not unexpected,
              f"{sym}: G65 fields identical except {sorted(diffs)}"
              + (f"  UNEXPECTED {unexpected}" if unexpected else ""))
        if after["rme250"] is not None:
            check(after["rmeNote"] is None and diffs.get("rmeNote", (None, None))[1] is None,
                  f"{sym}: rmeNote cleared only because rme250 now computes "
                  f"({before['rmeNote']!r} -> {after['rmeNote']!r})")
        else:
            check(before["rmeNote"] == after["rmeNote"],
                  f"{sym}: rme250 still null -> rmeNote byte-identical ({after['rmeNote']!r})")
    print("  (rme100 + the 15 non-RME G65 fields: compared field-by-field above)")

    # ── (c) other row metrics across the two full loads ─────────────────────────────
    print("\n(c) non-G65 row metrics: 253 load vs wider load vs before/after")
    for r in rows:
        sym, s_data, wide_s = r["sym"], r["s"], r["wide"]
        m_main, m_wide = metrics(s_data), metrics(wide_s)
        check(m_main == m_wide,
              f"{sym}: adr20/burstPower/rmv identical across the two loads {m_main}")
        wide_tail = {k: (list(v)[-len(s_data["closes"]):] if isinstance(v, list) else v)
                     for k, v in wide_s.items()}
        check(m_main == metrics(wide_tail),
              f"{sym}: metrics from the 253 window == metrics from the wider window's tail "
              f"{metrics(wide_tail)}")
        tail = list(wide_s["closes"][-len(s_data["closes"]):])
        check(tail == list(s_data["closes"]),
              f"{sym}: wider load series = 253 series + older bars (overlap byte-identical, "
              f"{len(tail)} bars, last close {tail[-1] if tail else None})")

    # ── (d) blast radius: the warm store is only read by build_stage_row ────────────
    print("\n(d) blast radius of the warm store")
    readers = []
    for name, obj in vars(b).items():
        if inspect.isfunction(obj) and getattr(obj, "__module__", None) == b.__name__:
            src = inspect.getsource(obj)
            if "rme_warm_closes" in src or "RME250_LOAD_SESSIONS" in src:
                readers.append(name)
    allowed = {"load_rme_warm_closes", "rme_warm_closes", "rme250_last_from_closes",
               "rme_warm_last_date", "build_stage_row"}
    check(set(readers) <= allowed,
          f"warm-store references confined to {sorted(readers)} (allowed {sorted(allowed)})")
    check(set(b.G65_FIELDS) == set(b.build_stage_row(main[picks[0]], N_C, None).keys()),
          "build_stage_row returns exactly the G65 field set (nothing else can reach a row)")
    print(f"  RME250_LOAD_SESSIONS = {b.RME250_LOAD_SESSIONS} "
          f"(resolves to {len([d for d, _ in b.session_files(b.RME250_LOAD_SESSIONS)])} sessions)")

    # ── (e) as-of (rebuild) rows must not be ranked with future bars ────────────────
    print("\n(e) as-of (rebuild) rows: no look-ahead from the warm store")
    for r in rows[:3]:
        sym, s_data = r["sym"], r["s"]
        if len(s_data["closes"]) < N_C + 45:
            continue
        cut = len(s_data["closes"]) - 40
        sliced = {k: (list(v)[:cut] if isinstance(v, list) else v) for k, v in s_data.items()}
        asof = b.build_stage_row(sliced, N_C, None, sym)
        check(asof["rme250"] is None,
              f"{sym}: row sliced to {sliced['dates'][-1]} keeps rme250 null "
              f"(warm store reaches {b.rme_warm_last_date(sym)})")
        check("rme warmup" in (asof["rmeNote"] or ""),
              f"{sym}: as-of row keeps the named warmup note ({asof['rmeNote']!r})")
        check(r["after"]["rme250"] is not None,
              f"{sym}: the same row at the newest session ({s_data['dates'][-1]}) still "
              f"computes ({r['after']['rme250']!r})")

    print("\n" + "=" * 78)
    print(f"RESULT: {'PASS' if not failures else 'FAIL'} — {len(failures)} failing check(s)")
    for f in failures:
        print(f"  - {f}")
    print("=" * 78)
    return 0 if not failures else 1


if __name__ == "__main__":
    sys.exit(mem_mode() if "--mem" in sys.argv else main())
