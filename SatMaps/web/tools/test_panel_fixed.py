#!/usr/bin/env python3
"""Checks for web/tools/panel_fixed.py (15 Nov 2026, LOAD_PANEL_CHAIN_FIX). Script-style; exit code 1 on any failure.
  1. Minimal reproduction from the audit (git 9f40358): synthetic 5-file store, stock XXX has no print on day 3 and a 1:2 split on
     day 5. The adjusted move day 2 -> day 4 (across the gap) must read +1.98% (raw, no split between them), on the full store AND on
     the store cut after day 4; stalk_core.load_panel reads -49.01% on the full store (control).
  2. Real store: every stock with no gap (no missing session between its first and last print) has AC, AO, AH, AL and lnc exactly
     equal (bit for bit, NaNs in the same places) to stalk_core.load_panel; every other field of the panel is stalk_core's own.
  3. No look-ahead, real store: the store cut at 5 sessions (one is 30 Jan 2026, where stalk_core's loader looks ahead for all 7 stocks
     the audit named) vs the full store. Adjusted prices are compared as ratios to the stock's last print on or before the cut (a later
     split rescales every earlier price by one constant, which is not look-ahead); a difference = relative gap above 1e-9. Expected 0
     for every stock, the 7 included. stalk_core's loader on 30 Jan 2026 is run as the control (it must show the 7).
  4. CCAVENUE's 50-session average adjusted close on 13 Nov 2026 = 142.68 (audited); stalk_core's loader gives 60.65.
Usage: BHAV=<folder of NSE daily files> python3 web/tools/test_panel_fixed.py
"""
import os, sys, tempfile, time, warnings
from pathlib import Path
import numpy as np
H = Path(__file__).resolve().parent; sys.path.insert(0, str(H))
warnings.simplefilter("ignore", RuntimeWarning)
import bhav_store as B
import stalk_core
import panel_fixed as PF

FAILS, PASSES = [], 0
KNOWN7 = ["CASHIETF", "COFFEEDAY", "MAHSCOOTER", "MOSILVER", "SBILIQETF", "TAKE", "TVSHLTD"]
CUTS = ["2025-03-28", "2025-10-30", "2026-01-30", "2026-10-15", "2026-11-12"]
ADJ = ("AC", "AO", "AH", "AL", "lnc")


def check(ok, msg):
    global PASSES
    if ok: PASSES += 1
    else: FAILS.append(msg); print("FAIL", msg, flush=True)


# ---------------------------------------------------------------- 1. minimal reproduction (synthetic store)
def synthetic():
    tmp = Path(tempfile.mkdtemp(prefix="panelfixed_"))
    hdr = "SYMBOL, SERIES, DATE1, PREV_CLOSE, OPEN_PRICE, HIGH_PRICE, LOW_PRICE, LAST_PRICE, CLOSE_PRICE, AVG_PRICE, TTL_TRD_QNTY, TURNOVER_LACS, NO_OF_TRADES, DELIV_QTY, DELIV_PER"
    days = ["02-Jan-2001", "03-Jan-2001", "04-Jan-2001", "05-Jan-2001", "08-Jan-2001"]
    X = {0: (99, 100), 1: (100, 101), 3: (101, 103), 4: (103, 51.5)}          # (NSE previous close, close); day 3 missing; day 5 = 1:2 split
    for k, dd in enumerate(days):
        lines = [hdr, f"YYY, EQ, {dd}, 50, 50, 50.5, 49.5, 50, 50, 50, 1000, 5, 10, 500, 50"]
        if k in X:
            p, c = X[k]; lines.append(f"XXX, EQ, {dd}, {p}, {c}, {c}, {c}, {c}, {c}, {c}, 1000, 5, 10, 500, 50")
        dt = time.strptime(dd, "%d-%b-%Y"); (tmp / f"sec_bhavdata_full_{dt.tm_mday:02d}{dt.tm_mon:02d}{dt.tm_year}.csv").write_text("\n".join(lines) + "\n")
    oldB, oldI = B.BHAV, B._IDX; B.BHAV = str(tmp); B._IDX = str(tmp / "idx.json")
    try:
        for tag, until in (("full", None), ("cut after day 4", "2001-01-05")):
            if until: os.environ["STALK_UNTIL"] = until
            Po, Pf = stalk_core.load_panel(), PF.load_panel(); os.environ.pop("STALK_UNTIL", None); j = Pf.syms.index("XXX")
            mv = round(float(Pf.AC[3, j] / Pf.AC[1, j] - 1) * 100, 2); mo = round(float(Po.AC[3, j] / Po.AC[1, j] - 1) * 100, 2)
            print(f"synthetic {tag}: panel_fixed {mv:+.2f}%, stalk_core {mo:+.2f}%")
            check(mv == 1.98, f"synthetic {tag}: panel_fixed move day 2 -> day 4 = {mv} (want +1.98)")
            check(bool(np.isnan(Pf.AC[2, j])), f"synthetic {tag}: no adjusted price on the missing day")
            if tag == "full":
                check(mo == -49.01, f"synthetic control: stalk_core reads {mo} (audit: -49.01)")
                check(abs(float(Pf.AC[4, j]) - 51.5) < 1e-12 and abs(float(Pf.AC[3, j]) - 51.5) < 1e-12, "synthetic: day 4 adjusted to the post-split share count (51.50)")
    finally:
        B.BHAV, B._IDX = oldB, oldI; os.environ.pop("STALK_UNTIL", None)


# ---------------------------------------------------------------- 2-4. real store
def no_gap_mask(C):
    f = np.isfinite(C); T = len(C); idx = np.arange(T)[:, None]
    first = np.where(f.any(0), np.argmax(f, 0), T); last = np.where(f.any(0), T - 1 - np.argmax(f[::-1], 0), -1)
    inside = (idx >= first) & (idx <= last)
    return ~(inside & ~f).any(0), first, last


def ratios(P, A, cut_t):
    """A[:cut_t+1] / AC at each stock's last print on or before cut_t"""
    C = P.C[:cut_t + 1]; f = np.isfinite(C); has = f.any(0)
    u = np.where(has, cut_t - np.argmax(f[::-1], 0), 0)
    return A[:cut_t + 1] / P.AC[u, np.arange(P.N)][None, :], has


def lookahead_diffs(Pfull, Pcut):
    """per stock of the cut panel: number of (session, field) where the cut's adjusted ratio differs from the full store's"""
    t = Pcut.T - 1; jf = np.array([Pfull.syms.index(s) for s in Pcut.syms]); assert list(Pfull.dates[:t + 1]) == list(Pcut.dates)
    n = np.zeros(Pcut.N, int); worst = 0.0
    for k in ("AC", "AO", "AH", "AL"):
        rc, _ = ratios(Pcut, getattr(Pcut, k), t)
        sub = type("S", (), {})(); sub.C, sub.AC, sub.N = Pfull.C[:, jf], Pfull.AC[:, jf], len(jf)
        rf, _ = ratios(sub, getattr(Pfull, k)[:, jf], t)
        both = np.isfinite(rc) & np.isfinite(rf)
        rel = np.where(both, np.abs(rc / np.where(both, rf, 1) - 1), 0.0)
        bad = (rel > 1e-9) | (np.isfinite(rc) != np.isfinite(rf)); n += bad.sum(0); worst = max(worst, float(rel.max()))
    return n, worst


def real_store():
    os.environ.pop("STALK_UNTIL", None)
    Po = stalk_core.load_panel(); Pf = PF.load_panel(); T = Pf.T
    check(Pf.chain_fixed is True and PF.PRICE_LOADER == "panel_fixed", "panel flag and loader name")
    # 2. equality where no gap exists, other fields untouched
    ok, first, last = no_gap_mask(Pf.C)
    print(f"real store {Pf.dates[0]}..{Pf.dates[-1]}: {T} sessions x {Pf.N} stocks; {int(ok.sum())} without a gap, {int((~ok).sum())} with one")
    for k in ADJ:
        a, b = getattr(Pf, k)[:, ok], getattr(Po, k)[:, ok]
        check(np.array_equal(a, b, equal_nan=True), f"no-gap stocks: {k} bit-identical to stalk_core")
    for k in ("O", "Hh", "L", "C", "V", "TO", "RET", "rng", "cir", "mkt", "DQ", "NT", "AV", "CA"):
        check(np.array_equal(getattr(Pf, k), getattr(Po, k), equal_nan=True), f"field {k} is stalk_core's own")
    check(Pf.syms == Po.syms and list(Pf.dates) == list(Po.dates) and Pf.th_map == Po.th_map, "symbols, dates and theme map are stalk_core's own")
    check(all(np.array_equal(getattr(Pf, k + "_orig"), getattr(Po, k), equal_nan=True) for k in ("AC", "AO", "AH", "AL")), "originals kept as *_orig")
    nd = int((~np.isclose(Pf.AC, Po.AC, rtol=0, atol=0, equal_nan=True)).any(0).sum())
    print(f"  stocks whose adjusted close differs from stalk_core's anywhere: {nd} (all have a gap)")
    check(nd <= int((~ok).sum()), "only gapped stocks differ")
    # 4. CCAVENUE
    j = Pf.syms.index("CCAVENUE"); t = T - 1; ma = float(np.nanmean(Pf.AC[t - 49:t + 1, j])); mo = float(np.nanmean(Po.AC[t - 49:t + 1, j]))
    print(f"  CCAVENUE 50-session average on {Pf.dates[t]}: panel_fixed {ma:.2f}, stalk_core {mo:.2f}")
    check(str(Pf.dates[t]) == "2026-11-13" and round(ma, 2) == 142.68, f"CCAVENUE 50-session average = {ma:.4f} (want 142.68)")
    # 3. no look-ahead
    for d in CUTS:
        os.environ["STALK_UNTIL"] = d; Pc = PF.load_panel(); Pco = stalk_core.load_panel() if d == "2026-01-30" else None; os.environ.pop("STALK_UNTIL", None)
        n, worst = lookahead_diffs(Pf, Pc); k7 = {s: int(n[Pc.syms.index(s)]) for s in KNOWN7 if s in Pc.syms}
        print(f"  cut {d} ({Pc.T} sessions): panel_fixed stocks with a difference {int((n > 0).sum())} of {Pc.N}, largest relative gap {worst:.1e}; known 7 {k7}")
        check(int((n > 0).sum()) == 0, f"cut {d}: panel_fixed has no look-ahead (stocks differing: {[Pc.syms[i] for i in np.where(n > 0)[0]][:10]})")
        if Pco is not None:
            no, _ = lookahead_diffs(Po, Pco); bad = sorted(Pco.syms[i] for i in np.where(no > 0)[0])
            print(f"  control cut {d}, stalk_core: {len(bad)} stocks differ: {bad}")
            check(set(KNOWN7) <= set(bad), f"control: stalk_core's loader looks ahead for the known 7 on {d} (got {bad})")


if __name__ == "__main__":
    t0 = time.time(); synthetic(); real_store()
    print(f"{PASSES} pass, {len(FAILS)} fail ({time.time() - t0:.0f}s)")
    sys.exit(1 if FAILS else 0)
