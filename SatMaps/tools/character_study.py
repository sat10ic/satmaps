#!/usr/bin/env python
"""tools/character_study.py — Gate G5a, stock fit by CHARACTER.

Character is defined in design/SELF_LEARNING_GATES_AND_GROKBOT_V1_2026-09-24.md §"Character"
(lines 55-64), and the master spec §4.6 makes it half of G5 (the other half is Stock DNA).
That doc gives the fields AND the bucket cut points, so nothing here is invented:

    adrBand         ADR20 < 3 · 3-5 · 5-8 · 8+                     (signals_16y.adr_band)
    adrmaxRatio     range vs ADRMax
    eff20           net 20-day move / sum of |daily moves|  (1 = straight line, 0 = chop)
    chopPersistence share of sessions t-63..t-4 where tight20 or squeeze_ttm was on AND
                    the next 3 sessions' |return| stayed < 0.5 ADR
                    ("compresses and goes nowhere")
    gapFadeRate     share of the stock's past gap-ups >= 3% (last 250 sessions) that
                    closed below their open
    delivPct20      20-day mean delivery %

    BUCKETS: clean = eff20 >= 0.35 AND chopPersistence <= 0.30
             choppy = eff20 < 0.20 OR chopPersistence >= 0.50
             mixed  = otherwise
    The doc marks those cut points `Assumption:` — starting values, movable ONCE in
    discovery with the move logged in the configuration counter. This study does NOT
    move them. It reports the split at the stated cuts and reports the cut points it
    used, so a later single move is auditable.

POINT-IN-TIME. Every field is computed from the panel using only data strictly before the
signal date t. eff20, delivPct20, gapFadeRate and chopPersistence all use trailing
windows closed at t; the chopPersistence definition explicitly looks at t-63..t-4 and
the FOLLOWING 3 sessions of that window (i.e. t-3..t-1), never at or after t. That is
the spec's own definition, adopted as written.

WHAT THIS DOES NOT DO. It does not fit a model, does not weight the fields, and does not
promote a bucket to a gate. It measures whether outcome DIFFERS by bucket, on the
G1-admitted cells only, with a 90% calendar-month block bootstrap on the difference -
the same statistic G1 admits on, so a "character works" claim here means the same thing
it means there. Any bucket whose CI straddles zero is reported as NO SEPARATION and is
NOT recommended as a filter.
"""
from __future__ import annotations

import argparse
import gc
import hashlib
import json
import os
import sys
from collections import defaultdict

import numpy as np
import pyarrow.parquet as pq

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PANEL = os.path.join(ROOT, "history", "panel_16y.parquet")
TRADES = os.path.join(ROOT, "history", "trades_16y.parquet")
GATES = os.path.join(ROOT, "config", "gates.json")
OUT_MD = os.path.join(ROOT, "design", "REPORT_CHARACTER_2026-09-26.md")
OUT_JSON = os.path.join(ROOT, "design", "data", "CHARACTER_STUDY.json")
VAL_START = "2020-01-01"
MIN_EPISODES = 250
CONF = 0.90
N_BOOT = 2000
SEED = 42

# the cut points AS SPECIFIED. Not tuned here; see the module docstring.
CUT = {"eff20_clean": 0.35, "eff20_choppy": 0.20, "chop_pers_clean": 0.30, "chop_pers_choppy": 0.50}


def character_bucket(eff20: float, chop: float) -> str:
    """Apply the exact character bucket boundaries from the spec."""
    if eff20 >= CUT["eff20_clean"] and chop <= CUT["chop_pers_clean"]:
        return "clean"
    if eff20 < CUT["eff20_choppy"] or chop >= CUT["chop_pers_choppy"]:
        return "choppy"
    return "mixed"


def rolling_mean_prior(x, window: int, min_count: int):
    """Trailing mean at t over [t-window, t), excluding the signal row."""
    x = np.asarray(x, dtype=float)
    out = np.full(len(x), np.nan)
    finite = np.isfinite(x)
    csum = np.concatenate([[0.0], np.cumsum(np.where(finite, x, 0.0))])
    count = np.concatenate([[0], np.cumsum(finite.astype(np.int64))])
    for i in range(window, len(x)):
        seen = count[i] - count[i - window]
        if seen >= min_count:
            out[i] = (csum[i] - csum[i - window]) / seen
    return out


def efficiency_ratio_prior(close, window: int = 20):
    """|net move| / sum(|daily moves|), using only closes before t.

    Twenty moves require 21 prior closes. The result is in [0,1]: one for a
    monotone path and zero when the path returns to its start.
    """
    close = np.asarray(close, dtype=float)
    out = np.full(len(close), np.nan)
    if len(close) < window + 2:
        return out
    move = np.abs(np.diff(close))
    valid = np.isfinite(close[:-1]) & np.isfinite(close[1:])
    sums = np.concatenate([[0.0], np.cumsum(np.where(valid, move, 0.0))])
    counts = np.concatenate([[0], np.cumsum(valid.astype(np.int64))])
    for i in range(window + 1, len(close)):
        lo, hi = i - window - 1, i - 1
        if counts[hi] - counts[lo] != window:
            continue
        path = sums[hi] - sums[lo]
        if path > 0:
            out[i] = abs(close[i - 1] - close[i - window - 1]) / path
    return out


def gap_fade_rate_prior(gap_pct, open_, close, window: int = 250, min_gaps: int = 10):
    """Share of prior >=3% gap-ups closing below their own open."""
    gap_pct = np.asarray(gap_pct, dtype=float)
    open_ = np.asarray(open_, dtype=float)
    close = np.asarray(close, dtype=float)
    out = np.full(len(close), np.nan)
    qualifies = (np.isfinite(gap_pct) & (gap_pct >= 3.0) & np.isfinite(open_) &
                 (open_ > 0) & np.isfinite(close))
    faded = qualifies & (close < open_)
    qsum = np.concatenate([[0], np.cumsum(qualifies.astype(np.int64))])
    fsum = np.concatenate([[0], np.cumsum(faded.astype(np.int64))])
    for i in range(1, len(close)):
        lo = max(0, i - window)
        den = qsum[i] - qsum[lo]
        if den >= min_gaps:
            out[i] = (fsum[i] - fsum[lo]) / den
    return out


def chop_persistence(tight_on, returns, adr_pct):
    """Share of flags in t-63..t-4 whose own next three sessions stayed quiet."""
    on = np.asarray(tight_on, dtype=bool)
    ret = np.asarray(returns, dtype=float)
    adr = np.asarray(adr_pct, dtype=float)
    out = np.full(len(ret), np.nan)
    valid_event = np.zeros(len(ret), dtype=bool)
    quiet_event = np.zeros(len(ret), dtype=bool)
    for s in range(max(0, len(ret) - 3)):
        nxt = ret[s + 1:s + 4]
        threshold = 0.5 * adr[s] / 100.0
        if (on[s] and np.isfinite(threshold) and threshold > 0 and
                nxt.size == 3 and np.isfinite(nxt).all()):
            valid_event[s] = True
            quiet_event[s] = bool(np.all(np.abs(nxt) < threshold))
    den_cs = np.concatenate([[0], np.cumsum(valid_event.astype(np.int64))])
    num_cs = np.concatenate([[0], np.cumsum(quiet_event.astype(np.int64))])
    for i in range(63, len(ret)):
        lo, hi = i - 63, i - 4
        den = den_cs[hi + 1] - den_cs[lo]
        if den:
            out[i] = (num_cs[hi + 1] - num_cs[lo]) / den
    return out


def block_bootstrap_diff(a_by_month, b_by_month, n_boot=N_BOOT, seed=SEED):
    """90% block-bootstrap CI on (mean_a - mean_b), resampling calendar months.

    Months are the block unit, matching the edge table, so a difference that is only
    driven by one busy month cannot masquerade as a stable effect.
    """
    # The bucket dictionaries also carry summary vectors under keys such as `all`,
    # `eff20` and `chop`. Only actual calendar-month keys are resampling blocks.
    months = sorted(m for m in (set(a_by_month) | set(b_by_month))
                    if len(m) == 7 and m[4] == "-" and m[:4].isdigit() and m[5:].isdigit())
    a_m = [a_by_month.get(m, []) for m in months]
    b_m = [b_by_month.get(m, []) for m in months]
    a_all = [x for lst in a_m for x in lst]
    b_all = [x for lst in b_m for x in lst]
    if len(a_all) < MIN_EPISODES or len(b_all) < MIN_EPISODES:
        return None, None, None, len(a_all), len(b_all)
    obs = float(np.mean(a_all) - np.mean(b_all))
    rng = np.random.default_rng(seed)
    nA = np.array([len(x) for x in a_m], dtype=float)
    nB = np.array([len(x) for x in b_m], dtype=float)
    a_sum = np.array([sum(x) for x in a_m], dtype=float)
    b_sum = np.array([sum(x) for x in b_m], dtype=float)
    k = len(months)
    if k == 0:
        return None, None, None, len(a_all), len(b_all)
    draws = np.empty(n_boot, dtype=float)
    for t in range(n_boot):
        pick = rng.integers(0, k, size=k)
        na, nb = nA[pick].sum(), nB[pick].sum()
        if na == 0 or nb == 0:
            draws[t] = np.nan
            continue
        draws[t] = a_sum[pick].sum() / na - b_sum[pick].sum() / nb
    draws = draws[np.isfinite(draws)]
    if draws.size < 50:
        return obs, None, None, len(a_all), len(b_all)
    lo = float(np.percentile(draws, 100 * (1 - CONF) / 2))
    hi = float(np.percentile(draws, 100 * (1 + CONF) / 2))
    return obs, lo, hi, len(a_all), len(b_all)


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--panel", default=PANEL)
    ap.add_argument("--trades", default=TRADES)
    # WHICH R COLUMN. Raw net_r exactly matches the declared after-cost formula, but
    # collapsed risk units remain non-tradeable. Score on the same 0.10-ADR-floored,
    # after-cost outcome used by G1 (DEC-034).
    ap.add_argument("--r-col", default="net_r_floored",
                    choices=["net_r_floored", "gross_r_floored", "r_geo_floored",
                             "r_geo", "gross_r", "net_r"])
    ap.add_argument("--trades-default-note", default="", help=argparse.SUPPRESS)
    ap.add_argument("--gates", default=GATES)
    ap.add_argument("--out-md", default=OUT_MD)
    ap.add_argument("--out-json", default=OUT_JSON)
    args = ap.parse_args()

    for p, what in ((args.gates, "config/gates.json"), (args.panel, "history/panel_16y.parquet")):
        if not os.path.exists(p):
            print(f"FAIL-CLOSED: {what} is absent; G5a cannot run.", file=sys.stderr)
            return 2
    with open(args.gates, "r", encoding="utf-8") as f:
        gates = json.load(f)
    admitted_all = {(c["family"], c["regime"], c["style"], c["policy"])
                    for c in (gates.get("admitted_cells") or [])}
    matrix = gates.get("policy_matrix") or {}
    admit = set()
    for key, cell in matrix.items():
        try:
            family, regime = key.rsplit("|", 1)
            admit.add((family, regime, cell["style"], cell["policy"]))
        except (AttributeError, KeyError, ValueError):
            print(f"FAIL-CLOSED: malformed G1 policy_matrix entry {key!r}; G5a cannot run.",
                  file=sys.stderr)
            return 2
    if not admit:
        print("FAIL-CLOSED: gates.json has no G1 best-policy matrix; character must be "
              "studied on the deployed parent policy, not pooled alternative policies.",
              file=sys.stderr)
        return 2
    outside = admit - admitted_all
    if outside:
        print(f"FAIL-CLOSED: {len(outside)} G1 policy-matrix cells are not admitted; "
              "G5a cannot promote a failed parent.", file=sys.stderr)
        return 2
    print(f"  G1 best-policy cells: {len(admit)} (from {len(admitted_all)} admitted cells)")

    print("G5a character: reading the trade outcomes ...")
    # Read with NUMPY throughout. The first version used `to_pydict()`, which
    # materialises every one of 22,119,111 rows x 9 columns as Python objects -
    # roughly 200M of them - and the run spent over 12 minutes on the first print
    # line without reaching the second (measured 2026-09-26, twice). pyarrow's
    # to_numpy(zero_copy_only=False) keeps it in the Arrow buffer.
    _avail = set(pq.ParquetFile(args.trades).schema_arrow.names)
    if args.r_col not in _avail:
        print(f"FAIL-CLOSED: --r-col {args.r_col!r} is not in {os.path.basename(args.trades)}.",
              file=sys.stderr)
        return 2
    print(f"  scoring buckets on: {args.r_col}")
    t = pq.read_table(args.trades, columns=["session", "style", "policy", "family", "regime",
                                            args.r_col, "open", "sym"])
    n_all = t.num_rows
    fam = t.column("family").to_numpy(zero_copy_only=False)
    reg = t.column("regime").to_numpy(zero_copy_only=False)
    sty = t.column("style").to_numpy(zero_copy_only=False)
    pol = t.column("policy").to_numpy(zero_copy_only=False)
    # COMPOSITE KEY, fully vectorised. Each of the four key columns is factorised to
    # integer codes, then packed into ONE int64. A row is admitted iff its packed key
    # is in the admitted set, which is an np.isin over 22M ints - microseconds.
    # (The first attempt here was a Python generator over all 22M rows, which is no
    # faster than the to_pydict loop it replaced; the packing is what makes it fast.)
    def _codes(col):
        u, inv = np.unique(col.astype(str), return_inverse=True)
        return inv.astype(np.int64), len(u)

    f_code, n_f = _codes(fam)
    r_code, n_r = _codes(reg)
    s_code, n_s = _codes(sty)
    p_code, n_p = _codes(pol)
    row_key = ((f_code * n_r + r_code) * n_s + s_code) * n_p + p_code
    # the admitted set, packed the same way
    def _pack(tup):
        a, b, c, d = tup
        return ((int(a) * n_r + int(b)) * n_s + int(c)) * n_p + int(d)
    f_u_unique = np.unique(fam.astype(str))
    fam_l = {x: i for i, x in enumerate(f_u_unique)}
    reg_l = {x: i for i, x in enumerate(np.unique(reg.astype(str)))}
    sty_l = {x: i for i, x in enumerate(np.unique(sty.astype(str)))}
    pol_l = {x: i for i, x in enumerate(np.unique(pol.astype(str)))}
    admit_packed = np.array(sorted(_pack((fam_l[a], reg_l[b], sty_l[c], pol_l[d]))
                                  for a, b, c, d in admit), dtype=np.int64)
    key_ok = np.isin(row_key, admit_packed)
    print(f"  rows {n_all}")

    open_col = t.column("open").to_numpy(zero_copy_only=False)
    # The outcome column is whichever --r-col names. A hard-coded "net_r" here raised
    # KeyError against the corrected artifact, which has no such column read at this
    # point (measured 2026-09-26).
    r_col = np.asarray(t.column(args.r_col).to_numpy(zero_copy_only=False), dtype=float)
    closed = ~np.asarray(open_col, dtype=bool)
    # session is a string column; the comparison is vectorised on the numpy view
    sess_col = t.column("session").to_numpy(zero_copy_only=False).astype(str)
    val = sess_col >= VAL_START
    sel = key_ok & closed & np.isfinite(r_col) & val
    n_selected = int(sel.sum())
    print(f"  G1-best-policy & validation & filled/closed: {n_selected} of {n_all:,}")
    if n_selected == 0:
        print("FAIL-CLOSED: no filled, closed validation outcomes from the G1 "
              "best-policy matrix.", file=sys.stderr)
        return 2

    # per-episode identity for the join back to the panel
    _sel_idx = np.flatnonzero(sel)
    ep_sym = t.column("sym").to_numpy(zero_copy_only=False)[_sel_idx]
    ep_sess = sess_col[_sel_idx]
    ep_r = r_col[_sel_idx]
    # Release the 22M-row table before loading the 6.9M-row panel. Retaining both was
    # unnecessary and made the study vulnerable to memory exhaustion.
    del t, fam, reg, sty, pol, f_code, r_code, s_code, p_code, row_key
    del open_col, r_col, closed, sess_col, val, sel, key_ok, _sel_idx
    gc.collect()

    print("  computing the character fields from the panel (strictly pre-signal) ...")
    # `tight20` in the panel is a continuous range percentage, so it cannot be "on".
    # Use the panel's canonical point-in-time tight boolean (`is_tight`, the same field
    # signals_16y publishes as `tight`) rather than inventing a new threshold.
    cols = ["date", "sym", "o", "c", "prev_close", "adr20_pct", "gap_open_pct",
            "is_tight", "squeeze_ttm", "deliv_pct"]
    pf = pq.ParquetFile(args.panel)
    batches = pf.read(columns=cols, use_threads=True)

    date = batches.column("date").to_numpy(zero_copy_only=False)
    sym = batches.column("sym").to_numpy(zero_copy_only=False)
    open_ = batches.column("o").to_numpy(zero_copy_only=False)
    close = batches.column("c").to_numpy(zero_copy_only=False)
    prevc = batches.column("prev_close").to_numpy(zero_copy_only=False)
    adrp = batches.column("adr20_pct").to_numpy(zero_copy_only=False)
    gapo = batches.column("gap_open_pct").to_numpy(zero_copy_only=False)
    tight = batches.column("is_tight").to_numpy(zero_copy_only=False)
    sqz = batches.column("squeeze_ttm").to_numpy(zero_copy_only=False)
    deliv = batches.column("deliv_pct").to_numpy(zero_copy_only=False)
    print(f"  panel rows read: {len(date):,}")

    # Stable symbol sort preserves each symbol's chronological order. Validate both
    # group cardinality and monotonic dates before calculating a trailing window.
    srt = np.argsort(sym.astype(str), kind="stable")
    date_s = date[srt]
    sym_s = sym[srt]
    open_s = open_[srt]
    close_s = close[srt]
    prevc_s = prevc[srt]
    adrp_s = adrp[srt]
    gap_s = gapo[srt]
    tight_s = tight[srt]
    sqz_s = sqz[srt]
    deliv_s = deliv[srt]

    bounds = np.flatnonzero(np.r_[True, sym_s[1:] != sym_s[:-1], True])
    with np.errstate(divide="ignore", invalid="ignore"):
        ret = np.where(prevc_s > 0, close_s / prevc_s - 1.0, np.nan)
    n_groups = len(bounds) - 1
    n_uniq = len(np.unique(sym_s))
    sizes = np.diff(bounds)
    backwards = 0
    for gi in range(n_groups):
        a, b = bounds[gi], bounds[gi + 1]
        if b - a > 1:
            backwards += int(np.sum(date_s[a + 1:b] < date_s[a:b - 1]))
    print(f"  grouping: {n_groups:,} groups for {n_uniq:,} symbols "
          f"(median {int(np.median(sizes))} rows; date backsteps {backwards})")
    if n_groups != n_uniq or backwards:
        print("FAIL-CLOSED: panel rows are not one chronological group per symbol; "
              "trailing character windows would be invalid. G5a stays NOT RUN.",
              file=sys.stderr)
        return 2

    eff20 = np.full(len(date_s), np.nan)
    deliv20 = np.full(len(date_s), np.nan)
    gapfade = np.full(len(date_s), np.nan)
    chop_pers = np.full(len(date_s), np.nan)

    for gi in range(len(bounds) - 1):
        a, b = bounds[gi], bounds[gi + 1]
        if b - a < 64:
            continue
        c = close_s[a:b]
        op = open_s[a:b]
        dl = deliv_s[a:b]
        gp = gap_s[a:b]
        tq = tight_s[a:b]
        sq = sqz_s[a:b]
        ad = adrp_s[a:b]
        tight_on = ((np.isfinite(tq) & (tq > 0)) |
                    (np.isfinite(sq) & (sq > 0)))
        eff20[a:b] = efficiency_ratio_prior(c, 20)
        deliv20[a:b] = rolling_mean_prior(dl, 20, 10)
        gapfade[a:b] = gap_fade_rate_prior(gp, op, c, 250, 10)
        chop_pers[a:b] = chop_persistence(tight_on, ret[a:b], ad)

    # Join only the keys the selected episodes need. Building a 6.9M-entry dict for
    # every panel row exhausted memory in the first version; repeated policy outcomes
    # reuse the same (symbol, session) character row.
    panel_date_s = np.array([str(x) for x in date_s], dtype=object)
    needed = {(str(ep_sym[k]), str(ep_sess[k])) for k in range(len(ep_sym))}
    field_by_key = {}
    for i in range(len(date_s)):
        key = (str(sym_s[i]), panel_date_s[i])
        if key in needed:
            field_by_key[key] = (eff20[i], chop_pers[i], gapfade[i], deliv20[i])
    print(f"  panel keys retained for join: {len(field_by_key):,} of {len(needed):,} needed")

    n_key = 0
    rows = []
    for k in range(len(ep_sym)):
        fields = field_by_key.get((str(ep_sym[k]), str(ep_sess[k])))
        if fields is None:
            continue
        n_key += 1
        e, cp, gf, dp = fields
        if not (np.isfinite(e) and np.isfinite(cp) and np.isfinite(ep_r[k])):
            continue
        bucket = character_bucket(float(e), float(cp))
        rows.append((bucket, float(ep_r[k]), str(ep_sess[k])[:7],
                     float(e), float(cp),
                     float(gf) if np.isfinite(gf) else None,
                     float(dp) if np.isfinite(dp) else None))

    # DIAGNOSTIC FIRST, so the next failure names the empty field instead of
    # reporting "no episode" and leaving the cause to be guessed (measured 2026-09-26:
    # three consecutive runs all said exactly this and none said WHY).
    n_eff = int(np.isfinite(eff20).sum())
    n_cp = int(np.isfinite(chop_pers).sum())
    n_both = int((np.isfinite(eff20) & np.isfinite(chop_pers)).sum())
    print(f"  field coverage over {len(date_s):,} panel rows: "
          f"eff20 {n_eff:,} · chopPersistence {n_cp:,} · both {n_both:,}")
    if n_both == 0:
        why = []
        if n_eff == 0:
            why.append("eff20 is empty - the trailing-window loop produced nothing")
        if n_cp == 0:
            why.append("chopPersistence is empty - no symbol accumulated a canonical tight/squeeze flag with three countable future sessions inside t-63..t-4")
        print("FAIL-CLOSED: " + "; ".join(why) +
              ". The gate stays NOT RUN.", file=sys.stderr)
        return 2

    match_frac = n_key / max(1, len(ep_sym))
    print(f"  join keys matched: {n_key:,} of {len(ep_sym):,} ({match_frac*100:.1f}%)")
    if match_frac < 0.50:
        print("FAIL-CLOSED: fewer than half the episodes found a panel row. The two "
              "stores are not the same population, so a character verdict computed on "
              "the overlap would describe the overlap, not the strategy. The gate stays "
              "NOT RUN.", file=sys.stderr)
        return 2
    if not rows:
        print("FAIL-CLOSED: no episode could be joined to a panel row with both "
              "eff20 and chopPersistence. The gate stays NOT RUN.", file=sys.stderr)
        return 2
    print(f"  joined episodes with both fields: {len(rows):,} "
          f"({len(rows)/max(1,n_key)*100:.1f}% of matched keys)")

    by_bucket = defaultdict(lambda: defaultdict(list))
    stats = {}
    for bucket, r, month, e, cp, gf, dp in rows:
        by_bucket[bucket]["all"].append(r)
        by_bucket[bucket][month].append(r)
        by_bucket[bucket]["eff20"].append(e)
        by_bucket[bucket]["chop"].append(cp)
        if gf is not None:
            by_bucket[bucket]["gap_fade"].append(gf)
        if dp is not None:
            by_bucket[bucket]["delivery"].append(dp)

    for b in ("clean", "mixed", "choppy"):
        v = by_bucket[b]["all"]
        if not v:
            stats[b] = {"n": 0, "verdict": "NO DATA"}
            continue
        arr = np.array(v, dtype=float)
        stats[b] = {
            "n": len(v),
            "mean_r": float(arr.mean()),
            "median_r": float(np.median(arr)),
            "win_rate": float((arr > 0).mean()),
            "mean_eff20": float(np.mean(by_bucket[b]["eff20"])),
            "mean_chop_persistence": float(np.mean(by_bucket[b]["chop"])),
            "mean_gap_fade_rate": (float(np.mean(by_bucket[b]["gap_fade"]))
                                   if by_bucket[b]["gap_fade"] else None),
            "mean_delivery_pct20": (float(np.mean(by_bucket[b]["delivery"]))
                                    if by_bucket[b]["delivery"] else None),
            "verdict": "REPORTED" if len(v) >= MIN_EPISODES else "INSUFFICIENT",
        }

    # the separation that matters: clean vs choppy
    diff = lo = hi = None
    n_c = len(by_bucket["clean"]["all"])
    n_h = len(by_bucket["choppy"]["all"])
    if n_c and n_h:
        diff, lo, hi, n_c, n_h = block_bootstrap_diff(
            by_bucket["clean"], by_bucket["choppy"])
    if lo is None:
        sep = {"verdict": "INSUFFICIENT",
               "why": f"clean n={n_c}, choppy n={n_h}; a difference needs >= {MIN_EPISODES} each"}
    else:
        sep = {
            "clean_n": n_c, "choppy_n": n_h,
            "mean_r_difference": diff, "ci_lo": lo, "ci_hi": hi,
            "ci_excludes_zero": bool(lo > 0 or hi < 0),
            "verdict": ("SEPARATION" if (lo > 0 or hi < 0) else "NO SEPARATION"),
        }

    out = {
        "attribution_id": "attr-satmaps-g5a-character-20260926-001",
        "val_start": VAL_START, "min_episodes": MIN_EPISODES,
        "conf_level": CONF, "n_bootstrap": N_BOOT, "seed": SEED,
        "cut_points": CUT,
        "tight_flag": {
            "field": "history/panel_16y.parquet:is_tight",
            "definition": "canonical point-in-time RMV tight flag (signals_16y publishes it as tight)",
            "why": ("the spec says tight20 was 'on', but panel.tight20 is a continuous "
                    "20-session range percentage. Using >0 marks every finite row; choosing "
                    "a new percentile would invent a threshold. is_tight is the existing "
                    "boolean carried by both the panel and signal tape."),
            "invented_threshold": False,
        },
        "strictly_pre_signal": True,
        "cut_points_moved_by_this_study": False,
        "cut_points_note": ("The spec marks these an Assumption and allows ONE move in "
                            "discovery, logged in the configuration counter. This study "
                            "moves nothing; it reports the split at the stated cuts."),
        "g1_policy_cells": {"best_policy": len(admit), "all_admitted": len(admitted_all)},
        "episodes": {"total": n_all, "best_policy_filled_closed_validation": n_selected,
                     "join_keys_matched": n_key, "join_match_fraction": match_frac,
                     "joined_with_both_fields_and_finite_net_r": len(rows)},
        "field_coverage_panel_rows": {
            "eff20": n_eff,
            "chop_persistence": n_cp,
            "both_bucket_fields": n_both,
            "gap_fade_rate": int(np.isfinite(gapfade).sum()),
            "delivery_pct20": int(np.isfinite(deliv20).sum()),
        },
        "buckets": stats,
        "separation_clean_vs_choppy": sep,
        "conclusive": sep.get("verdict") in ("SEPARATION", "NO SEPARATION"),
    }
    os.makedirs(os.path.dirname(args.out_json), exist_ok=True)
    with open(args.out_json, "w", encoding="utf-8") as f:
        json.dump(out, f, indent=1)

    lines = [
        "# Stock Character — Gate G5a", "",
        "Attribution-ID: attr-satmaps-g5a-character-20260926-001", "",
        f"**Episodes:** {len(rows):,} of {n_selected:,} filled, closed validation outcomes "
        "from the G1 best-policy matrix carried both `eff20` and `chopPersistence`.",
        "",
        f"**Cut points used (not moved by this study):** eff20 clean >= {CUT['eff20_clean']}, "
        f"choppy < {CUT['eff20_choppy']}; chopPersistence clean <= {CUT['chop_pers_clean']}, "
        f"choppy >= {CUT['chop_pers_choppy']}. The spec marks these an `Assumption` and allows "
        "one discovery move, logged in the configuration counter. **This study moves nothing.**",
        "", "## The split", "",
        "| bucket | n | mean R | median R | win | mean eff20 | mean chopPersistence | mean gapFadeRate | mean delivery % |",
        "|---|---:|---:|---:|---:|---:|---:|---:|---:|",
    ]
    for b in ("clean", "mixed", "choppy"):
        s = stats[b]
        if not s["n"]:
            lines.append(f"| {b} | 0 | — | — | — | — | — | — | — |")
        else:
            gf = "—" if s["mean_gap_fade_rate"] is None else f"{s['mean_gap_fade_rate']:.3f}"
            dp = "—" if s["mean_delivery_pct20"] is None else f"{s['mean_delivery_pct20']:.1f}"
            lines.append(f"| {b} | {s['n']:,} | {s['mean_r']:+.3f} | {s['median_r']:+.3f} | "
                         f"{s['win_rate']*100:.1f}% | {s['mean_eff20']:.3f} | "
                         f"{s['mean_chop_persistence']:.3f} | {gf} | {dp} |")
    lines += ["", "## Does character separate outcomes? (clean − choppy, 90% block bootstrap by calendar month)", ""]
    if sep.get("verdict") == "INSUFFICIENT":
        lines.append(f"**{sep['verdict']}** — {sep['why']}")
    else:
        lines += [
            f"- clean n={sep['clean_n']:,} · choppy n={sep['choppy_n']:,}",
            f"- mean R difference **{sep['mean_r_difference']:+.3f}R**, "
            f"90% CI [{sep['ci_lo']:+.3f}, {sep['ci_hi']:+.3f}]",
            f"- verdict: **{sep['verdict']}**"
            + ("" if sep["ci_excludes_zero"] else
               " — the interval straddles zero, so character does NOT separate outcomes on "
               "this evidence and is NOT recommended as a filter."),
        ]
    if out["conclusive"]:
        lines += ["", "G5_CHARACTER_COMPLETE", "",
                  "The study answered the filter question. `SEPARATION` supports a character "
                  "filter; `NO SEPARATION` conclusively leaves character filtering off and "
                  "falls back to the G1 parent. The marker means answered, not positive."]
    lines += ["", "## Field resolution", "",
              "- `eff20` is the literal bounded path-efficiency ratio: absolute net move / "
              "sum of absolute moves. Dividing by the mean move was rejected because it makes "
              "a straight line about 20, contradicting the specified 1.",
              "- The spec says `tight20` was on, but panel `tight20` is continuous. The study "
              "uses the existing point-in-time `is_tight` boolean (also `signals_16y.tight`) "
              "rather than inventing a percentile threshold.",
              "", "## Limits", "",
              "- Point-in-time by construction: eff20, gapFadeRate and delivery use only rows "
              "strictly before the signal; chopPersistence uses flags t-63..t-4 and outcomes "
              "through t-1.",
              "- Studied on G1-admitted cells only, so it cannot promote a failed policy.",
              "- `gapFadeRate` is computed but NOT used for bucketing, because the spec's "
              "bucket rule names only eff20 and chopPersistence. It is reported here as a "
              "counted field, not a criterion.",
              "- `gapFadeRate` uses close below the session open; the panel carries both.",
              ""]
    with open(args.out_md, "w", encoding="utf-8") as f:
        f.write("\n".join(lines))

    print(f"wrote {os.path.relpath(args.out_json, ROOT)} and {os.path.relpath(args.out_md, ROOT)}")
    for b in ("clean", "mixed", "choppy"):
        s = stats[b]
        if s["n"]:
            print(f"  {b:8s} n={s['n']:>9,}  mean {s['mean_r']:+.3f}R  win {s['win_rate']*100:5.1f}%")
    print(f"  separation: {sep.get('verdict')}"
          + (f"  diff {sep['mean_r_difference']:+.3f}R CI [{sep['ci_lo']:+.3f}, {sep['ci_hi']:+.3f}]"
             if sep.get("mean_r_difference") is not None else ""))
    return 0


if __name__ == "__main__":
    sys.exit(main())
