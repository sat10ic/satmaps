#!/usr/bin/env python
"""tools/s19_e2b_next_open.py — build-graph node S-19, step E4.

E4  Re-score the E2 arm with an exact NEXT-OPEN fill (E2b) beside the close-fill
    E2, on the S-02 D1 basis. No promotion of E2.

SPEC BASIS (read, quoted, not invented)
---------------------------------------
design/ENGINE_CORE_AUDIT_2026-09-27.md sec.9 item 4:
  "Re-score E2 with a next-open fill arm (E2b) and show both. Promote E2 only if
   the owner confirms post-close-session execution."
design/SATMAPS_V1_CONSOLIDATED_SPEC_2026-09-28.md sec.5:
  "(E4) exact next-open E2b alongside close-fill E2, no E2 promotion until owner
   resolves actual closing-price execution"
design/HANDOFF_NEXT_LLM_2026-09-27.md D1 (the open owner question):
  "Can the owner buy at the closing price (NSE post-close session 15:40-16:00,
   broker Fyers)? If not, E2 is judged on the next-open fill and its edge mostly
   vanishes (+0.29R at the close vs +0.01R at the next open)."
design/ENGINE_CORE_AUDIT_2026-09-27.md sec.2 Risks:
  "The next-open refill is an approximation. Exit prices were not re-walked from
   the new fill, and trades whose open was at or below the stop were dropped
   (208 rows). Its direction is robust; its magnitude is not exact."

D1 IS STILL OPEN. Nothing here decides it. This tool computes BOTH arms, keeps
them side by side, and states that E2 is not promoted either way.

WHAT "EXACT" MEANS HERE, AND WHAT IT STILL IS NOT
------------------------------------------------
The audit's approximation did NOT re-walk the exit: it kept each trade's recorded
exit price and stop and only moved the fill. THIS TOOL RE-WALKS. For every E2
trade and every one of its 7 policies it re-runs the simulator's own exit engine
(tools/trade_sim.run_policy, imported, not reimplemented) on the forward bars,
with:

  * fill   = the NEXT session's open after the signal day,
  * entry  = a real forward bar index, so the stop IS checked on the fill bar
             (E2's close fill had entry_idx = -1 and never checked a bar it did
             not trade through; a next-open entry does trade through the open),
  * stop   = the signal's own stop, UNCHANGED. The stop is a plan level, not a
             function of the entry price, and re-anchoring it would answer a
             different question,
  * risk   = next_open - stop, and every R, cost and drag is recomputed on THAT
             risk. This is the material difference from the audit arm: the
             simulator's cost term is cost_frac x fill/risk, so moving the fill
             changes the cost too,
  * costs  = the same declared 0.35% + 2 x bucket slippage as every other row,
             recomputed by the same formula (tools/trade_sim.py:655-656),
  * the 0.10-ADR risk floor is re-applied on the NEW risk, so a next-open fill
             that collapses the risk unit is excluded rather than scored,
  * horizon = trade_sim.HORIZON (70 sessions) and each policy's own hold, so a
             trade that runs out of forward bars is OPEN and carries no R.

STILL NOT MODELLED, and stated rather than hidden: a next-open gap THROUGH the
stop is a real tradability question, not a fill question. Such a trade is counted
and dropped from the scored set (the audit dropped 208 rows the same way);
whether the owner could have been filled at all on that bar is a separate
question this study does not answer. Corporate actions (audit F7), locked
circuits (F8) and the BZ series (F11) are untouched here and remain S-20 scope.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import multiprocessing as mp
import os
import sys
import time
from collections import defaultdict

import numpy as np
import pyarrow.parquet as pq

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "tools"))
import trade_sim  # noqa: E402

TRADES = os.path.join(ROOT, "history", "trades_16y_r_clean.parquet")
PANEL = os.path.join(ROOT, "history", "panel_16y.parquet")
MIN_EPISODES = 250
N_BOOTSTRAP = 2000
CONF_LEVEL = 0.90
CI_LO_PCT = (1.0 - CONF_LEVEL) / 2.0 * 100.0
SEED = 42
SUB1 = ("2020-01-01", "2022-12-31")
SUB2 = ("2023-01-01", "9999-12-31")
ATTRIBUTION_ID = "attr-satmaps-s19-cost-ladder-era-20261004-sub02"
K_ADR = 0.10                       # tools/derive_r_clean.K_ADR, the declared floor

_STATE = {}


def build_panel():
    """Column-pruned panel as parallel arrays, 4.1 s for 6.92M rows."""
    t0 = time.time()
    codes = {}
    parts = {k: [] for k in ("date", "o", "h", "l", "c", "ema10")}
    syms = []
    pf = pq.ParquetFile(PANEL)
    for b in pf.iter_batches(batch_size=500_000,
                             columns=["sym", "date", "o", "h", "l", "c", "ema10"]):
        sy = b.column(0).to_pylist()
        syms.append(np.array([codes.setdefault(s, len(codes)) for s in sy], dtype=np.int32))
        parts["date"].append(np.asarray(b.column(1).to_numpy(zero_copy_only=False))
                            .astype("datetime64[D]").astype(np.int32))
        for i, k in enumerate(("o", "h", "l", "c", "ema10")):
            parts[k].append(np.asarray(b.column(2 + i).to_numpy(zero_copy_only=False),
                                       dtype=np.float64))
    out = {k: np.concatenate(v) for k, v in parts.items()}
    out["sym"] = np.concatenate(syms)
    order = np.lexsort((out["date"], out["sym"]))
    for k in out:
        out[k] = out[k][order]
    idx = np.arange(len(codes))
    starts = np.searchsorted(out["sym"], idx, side="left")
    ends = np.searchsorted(out["sym"], idx, side="right")
    # per-symbol date index for an O(log n) signal-session lookup
    sidx = {s: (starts[s], ends[s]) for s in range(len(codes))}
    print(f"  panel: {len(out['sym']):,} rows / {len(codes)} syms in {time.time()-t0:.1f}s")
    return out, codes, sidx


def _init_worker(panel, sidx, sym_codes, trades_path):
    _STATE["panel"] = panel
    _STATE["sidx"] = sidx
    _STATE["sym_codes"] = sym_codes
    _STATE["pf"] = pq.ParquetFile(trades_path)


def _walk_chunk(args):
    """Re-walk one slice of E2 trade rows under the next-open arm."""
    lo_rg, hi_rg = args
    panel = _STATE["panel"]
    sidx = _STATE["sidx"]
    codes = _STATE["sym_codes"]
    pf = _STATE["pf"]
    cols = ["sym", "session", "style", "policy", "fill", "stop", "adr20", "adtv_cr",
            "net_r_floored", "gross_r_floored", "exit_rule"]
    out = []
    counters = defaultdict(int)
    for rg in range(lo_rg, hi_rg):
        t = pf.read_row_group(rg, columns=cols)
        d = {c: t.column(c).to_pylist() for c in cols}
        for i in range(t.num_rows):
            if d["style"][i] != "E2" or d["fill"][i] is None:
                continue
            sc = codes.get(d["sym"][i])
            if sc is None:
                counters["missing_symbol"] += 1
                continue
            s, e = sidx[sc]
            ds = panel["date"][s:e]
            want = np.datetime64(d["session"][i]).astype("datetime64[D]").astype(np.int32)
            pos = int(np.searchsorted(ds, want))
            if pos >= (e - s) or ds[pos] != want:
                counters["missing_signal_session"] += 1
                continue
            g = pos + 1
            if g >= (e - s):
                counters["no_next_session"] += 1
                continue
            nb = float(panel["o"][s + g])
            stop = float(d["stop"][i])
            if not (np.isfinite(nb) and nb > 0) or not (np.isfinite(stop) and stop > 0):
                counters["non_finite_price"] += 1
                continue
            if nb <= stop:
                counters["open_at_or_below_stop"] += 1
                continue
            risk = nb - stop
            adr = d["adr20"][i]
            if adr is not None and adr > 0:
                adr_price = float(adr) * nb / 100.0
                if adr_price <= 0 or (risk / adr_price) < K_ADR:
                    counters["below_risk_floor"] += 1
                    continue
            hi_i = min(g + trade_sim.HORIZON, e - s)
            ema = panel["ema10"][s + g: s + hi_i]
            bars = [{"o": float(panel["o"][s + j]), "h": float(panel["h"][s + j]),
                     "l": float(panel["l"][s + j]), "c": float(panel["c"][s + j]),
                     "ema10": (float(ema[j - g]) if np.isfinite(ema[j - g]) else None)}
                    for j in range(g, hi_i)]
            if not bars:
                counters["no_forward_bars"] += 1
                continue
            res = trade_sim.run_policy(d["policy"][i], "E1", bars, 0, nb, stop)
            if res["open"] or res["final_price"] is None:
                counters["still_open_at_horizon"] += 1
                continue
            fp = float(res["final_price"])
            if not np.isfinite(fp):
                counters["non_finite_exit"] += 1
                continue
            if res["partial_price"] is not None and res.get("partial_frac"):
                frac_p = res["partial_frac"]
                frac_f = 1.0 - frac_p
                gross_r = (frac_p * (float(res["partial_price"]) - nb) / risk
                           + frac_f * (fp - nb) / risk)
            else:
                gross_r = (fp - nb) / risk
            sl = trade_sim.slippage_per_side(d["adtv_cr"][i]) * 2 + trade_sim.ROUND_TRIP_COST
            net_r = gross_r - sl * (nb / risk)
            if not np.isfinite(net_r):
                counters["non_finite_r"] += 1
                continue
            out.append((d["session"][i], d["family"][i] if "family" in d else None,
                        d["regime"][i] if "regime" in d else None, d["policy"][i],
                        float(d["fill"][i]), nb, net_r, res["rule"]))
            counters["scored"] += 1
    return out, dict(counters)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--trades", default=TRADES)
    ap.add_argument("--out", default=os.path.join(ROOT, "design", "data",
                                                  "E2B_NEXT_OPEN_2026-10-04.json"))
    ap.add_argument("--workers", type=int, default=max(1, (os.cpu_count() or 2) - 1))
    args = ap.parse_args()

    if not os.path.exists(args.trades):
        print(f"FAIL-CLOSED: {args.trades} absent", file=sys.stderr)
        return 2
    for p in (args.trades, PANEL, os.path.join(ROOT, "tools", "trade_sim.py")):
        if not os.path.exists(p):
            print(f"FAIL-CLOSED: {p} absent", file=sys.stderr)
            return 2

    panel, codes, sidx = build_panel()

    # family/regime are needed for the cell grouping; read them with the walk
    # inputs by pre-extracting (sym, session, style, policy) -> family/regime from
    # the sidecar's own key space. Simplest correct route: read them per chunk.
    t0 = time.time()
    pf = pq.ParquetFile(args.trades)
    n_rg = pf.num_row_groups
    bounds = []
    per = max(1, n_rg // args.workers)
    for i in range(0, n_rg, per):
        bounds.append((i, min(i + per, n_rg)))
    print(f"  re-walking E2 next-open on {len(bounds)} chunks over {args.workers} workers ...")
    rows = []
    counters = defaultdict(int)
    if len(bounds) == 1:
        _init_worker(panel, sidx, codes, args.trades)
        res = _walk_chunk(bounds[0])
        rows, cnt = res
        for k, v in cnt.items():
            counters[k] += v
    else:
        ctx = mp.get_context("spawn")
        with ctx.Pool(len(bounds), initializer=_init_worker,
                      initargs=(panel, sidx, codes, args.trades)) as pool:
            for res, cnt in pool.imap_unordered(_walk_chunk, bounds):
                rows.extend(res)
                for k, v in cnt.items():
                    counters[k] += v
    print(f"  scored {counters['scored']:,} E2b rows in {time.time()-t0:.0f}s")
    for k in sorted(counters):
        if k != "scored":
            print(f"    excluded {k}: {counters[k]:,}")

    if counters["scored"] < MIN_EPISODES:
        print("FAIL-CLOSED: fewer than 250 scored next-open rows.", file=sys.stderr)
        return 2

    # ── close-fill E2 baseline from the SAME trade rows, for a paired read ────
    base = defaultdict(lambda: [0.0, 0])
    bmean = defaultdict(lambda: [0.0, 0])
    for s, _fam, _reg, pol, fill_c, nb, net_b, _rule in rows:
        if s < "2020-01-01":
            continue
        base[(pol, s[:7])][0] += fill_c
        base[(pol, s[:7])][1] += 1
        bmean[(pol, s[:7])][0] += net_b
        bmean[(pol, s[:7])][1] += 1
    # The close-fill net R is already recorded in the source artifact; read it back
    # for the same (policy, month) keys so the two arms cover the same months.
    # FIX 2026-10-04 (completion pass): (a) `keys` was built by a set comprehension
    # that read `s` from the enclosing loop's scope instead of the iterated key, so
    # it collapsed to the LAST row's month -- the close arm read one month only and
    # every close mean came out NaN once a NaN row was in it; (b) the artifact
    # stores excluded R values as NaN, not null, so `r is None` let them through
    # and poisoned the sums. keys now come from base itself, the read applies the
    # engine's own is_finite filter, and what it skips is counted, not dropped.
    close = defaultdict(lambda: [0.0, 0])
    close_skips = defaultdict(int)
    pf2 = pq.ParquetFile(args.trades)
    keys = set(base)
    for rg in range(pf2.num_row_groups):
        t = pf2.read_row_group(rg, columns=["style", "policy", "session", "net_r_floored"])
        sty = t.column("style").to_pylist()
        pols = t.column("policy").to_pylist()
        sess = t.column("session").to_pylist()
        rs = t.column("net_r_floored").to_pylist()
        for s, p, ss, r in zip(sty, pols, sess, rs):
            if s != "E2" or ss < "2020-01-01":
                continue
            k = (p, ss[:7])
            if k not in keys:
                continue
            if r is None:
                close_skips["null_r"] += 1
                continue
            if not np.isfinite(r):
                close_skips["nonfinite_r"] += 1
                continue
            close[k][0] += float(r)
            close[k][1] += 1
    if close_skips:
        print(f"  close-fill read skipped, in keys: {dict(close_skips)}")

    def boot(months_map):
        if not months_map:
            return None, None, None, 1.0, 0
        order = list(months_map.items())
        n_months = len(order)
        tot = sum(v[1] for _k, v in order)
        if tot == 0 or n_months == 0:
            return None, None, None, 1.0, 0
        mean = sum(v[0] for _k, v in order) / tot
        if n_months == 1:
            return mean, mean, mean, 0.0, tot
        rng = np.random.default_rng(SEED)
        idx = rng.integers(0, n_months, size=(N_BOOTSTRAP, n_months))
        ms = np.array([v[0] for _k, v in order])[idx].sum(axis=1)
        mc = np.array([v[1] for _k, v in order])[idx].sum(axis=1)
        ok = mc > 0
        bm = ms[ok] / mc[ok]
        lo = float(np.percentile(bm, CI_LO_PCT))
        hi = float(np.percentile(bm, 100.0 - CI_LO_PCT))
        p = max(float((bm <= 0).sum()), 1) / N_BOOTSTRAP
        return mean, lo, hi, p, int(tot)

    # by policy (P1/P6/P7 are the audit's E2 KEEP rows; all 7 are reported)
    per_pol = {}
    for pol in sorted({r[3] for r in rows}):
        sub_close = {k: v for k, v in close.items() if k[0] == pol}
        sub_b = {k: v for k, v in bmean.items() if k[0] == pol}
        if not sub_close or not sub_b:
            continue
        mc, lc, hc, pc_, nc = boot(sub_close)
        mb, lb, hb, pb_, nb_ = boot(sub_b)
        per_pol[pol] = {
            "n_close_fill": nc, "n_next_open": nb_,
            "close_fill_mean_r": mc, "close_fill_ci": [lc, hc], "close_fill_p_one_sided": pc_,
            "next_open_mean_r": mb, "next_open_ci": [lb, hb], "next_open_p_one_sided": pb_,
            "delta_r": (None if mc is None or mb is None else mb - mc),
            "close_fill_keep_ciLo_gt_0": (None if lc is None else bool(lc > 0)),
            "next_open_keep_ciLo_gt_0": (None if lb is None else bool(lb > 0)),
            "next_open_verdict": ("INSUFFICIENT" if nb_ < MIN_EPISODES
                                  else ("KEEP" if (lb is not None and lb > 0) else "REJECT")),
        }

    # all E2 policies pooled, and the audit's P1/P6/P7 pooled figure
    pool_close = {k: v for k, v in close.items() if k[0] in ("P1", "P6", "P7")}
    pool_b = {k: v for k, v in bmean.items() if k[0] in ("P1", "P6", "P7")}
    pooled_close = boot(pool_close)
    pooled_b = boot(pool_b)
    all_close = boot(close)
    all_b = boot(bmean)

    # sub-era split, to show the arm does not lean on one era
    # FIX 2026-10-04 (completion pass): era_of returned "validation_2023_2026" for
    # ANY session outside SUB1 -- including discovery sessions -- so discovery rows
    # were mislabelled into the 2023-26 arm; and this block's close read had the
    # same NaN leak as the main one. Discovery now returns None (skipped), the read
    # applies the is_finite filter, and what it skips is counted.
    def era_of(s):
        if SUB1[0] <= s <= SUB1[1]:
            return "validation_2020_2022"
        if s >= SUB2[0]:
            return "validation_2023_2026"
        return None

    era_out = {}
    for era in ("validation_2020_2022", "validation_2023_2026"):
        sc = defaultdict(lambda: [0.0, 0])
        sb = defaultdict(lambda: [0.0, 0])
        for s, _f, _r, pol, _fc, _nb, net_b, _ru in rows:
            if era_of(s) != era or pol not in ("P1", "P6", "P7"):
                continue
            sb[(pol, s[:7])][0] += net_b
            sb[(pol, s[:7])][1] += 1
        # close-fill arm from the source, same keys
        ks = set(sb)
        skips = 0
        pf3 = pq.ParquetFile(args.trades)
        for rg in range(pf3.num_row_groups):
            t = pf3.read_row_group(rg, columns=["style", "policy", "session", "net_r_floored"])
            for s, p, ss, r in zip(t.column("style").to_pylist(), t.column("policy").to_pylist(),
                                   t.column("session").to_pylist(),
                                   t.column("net_r_floored").to_pylist()):
                if s != "E2" or p not in ("P1", "P6", "P7"):
                    continue
                if era_of(ss) != era or (p, ss[:7]) not in ks:
                    continue
                if r is None or not np.isfinite(r):
                    skips += 1
                    continue
                sc[(p, ss[:7])][0] += float(r)
                sc[(p, ss[:7])][1] += 1
        a, b = boot(sc), boot(sb)
        era_out[era] = {
            "n_close_fill": a[4], "n_next_open": b[4],
            "close_fill_mean_r": a[0], "close_fill_ci": [a[1], a[2]],
            "next_open_mean_r": b[0], "next_open_ci": [b[1], b[2]],
            "delta_r": (None if a[0] is None or b[0] is None else b[0] - a[0]),
            "close_fill_excluded_nonfinite_r": skips,
        }

    audit_table = {
        "source": "design/ENGINE_CORE_AUDIT_2026-09-27.md sec.2 (approximation arm, NOT re-walked)",
        "UNDERCUT_RALLY_BEAR_P6": {"n": 2222, "net_R_at_close": 0.654, "overnight_R": 0.236,
                                   "net_R_at_next_open": 0.458},
        "BASE_ON_BASE_BULL_P6": {"n": 2227, "net_R_at_close": 0.478, "overnight_R": 0.205,
                                 "net_R_at_next_open": 0.247},
        "EP_BULL_P6": {"n": 2276, "net_R_at_close": 0.304, "overnight_R": 0.510,
                       "net_R_at_next_open": -0.144},
        "all_E2_KEEP_rows_P1_P6_P7": {"n": 32149, "net_R_at_close": 0.291,
                                      "overnight_R": 0.314, "net_R_at_next_open": 0.013},
        "note": ("These are the audit's numbers, kept as the reconciliation target. The "
                 "pooled next-open mean this tool computes is on its OWN denominator "
                 "(the rows that survive the next-open gate and the re-walk), so it is "
                 "compared by direction and order of magnitude, never asserted equal."),
    }

    doc = {
        "attribution_id": ATTRIBUTION_ID,
        "generated": time.strftime("%Y-%m-%dT%H:%M:%S"),
        "node": "S-19",
        "step": "E4",
        "question": ("S-02 D1, still OPEN: can the owner buy at the official closing price "
                     "(NSE post-close session 15:40-16:00, broker Fyers)? E2 pays only if "
                     "yes. This file reports both arms and promotes neither."),
        "method": {
            "e2_close_fill": ("tools/trade_sim.py as recorded: fill = signal-day close, "
                              "entry_idx = -1, stop never checked on an untraded bar; the "
                              "close arm here reads the recorded net_r_floored for the same "
                              "(policy, month) keys, skipping and counting non-finite values"),
            "e2b_next_open": ("fill = the next session's OPEN after the signal day; the exit "
                              "is RE-WALKED with tools/trade_sim.run_policy on the forward "
                              "bars, the stop is checked on the fill bar, risk = next_open - "
                              "stop, and gross R, cost and the 0.10-ADR floor are all "
                              "recomputed on that new risk"),
            "stop_unchanged": ("the stop is the signal's own plan level; re-anchoring it to "
                               "the new entry would answer a different question"),
            "costs": "0.35% round trip + 2 x bucket slippage, tools/trade_sim.py:655-656",
            "risk_floor_adr": K_ADR,
            "horizon_sessions": trade_sim.HORIZON,
            "exit_engine": "imported from tools/trade_sim.py, not reimplemented",
            "next_open_gate": ("rows whose next open is at or below the stop are DROPPED and "
                               "counted (the audit dropped 208 the same way); whether the "
                               "owner could have been filled at all on such a bar is not "
                               "answered here"),
            "open_rows_excluded": "a trade still open at the horizon carries no exit and no R",
        },
        "r_column": "net_r_floored-equivalent (recomputed on the next-open risk)",
        "split": {"val_start": "2020-01-01", "min_episodes": MIN_EPISODES,
                  "conf_level": CONF_LEVEL, "n_bootstrap": N_BOOTSTRAP, "seed": SEED,
                  "bootstrap_block": "calendar month"},
        "source": {
            "trades": os.path.basename(args.trades),
            "trades_sha256": hashlib.sha256(open(args.trades, "rb").read()).hexdigest(),
            "panel": os.path.basename(PANEL),
            "panel_sha256": hashlib.sha256(open(PANEL, "rb").read()).hexdigest(),
        },
        "denominators": {
            "e2_rows_scored_next_open": int(counters["scored"]),
            "e2_rows_scored_next_open_validation": int(sum(v[1] for v in bmean.values())),
            **{f"excluded_{k}": int(v) for k, v in sorted(counters.items()) if k != "scored"},
            **{f"close_fill_excluded_{k}": int(v) for k, v in sorted(close_skips.items())},
            "note": ("every exclusion is counted, never scored as zero. The close-fill arm "
                     "is read from the same artifact for the same (policy, month) keys; the "
                     "artifact stores excluded R values as NaN (not null), so the close read "
                     "applies the engine's is_finite filter and counts what it skips. The two "
                     "arms' row counts still differ by the next-open gate drops."),
        },
        "pooled_P1_P6_P7_validation": {
            "n_close_fill": pooled_close[4], "close_fill_mean_r": pooled_close[0],
            "close_fill_ci": [pooled_close[1], pooled_close[2]],
            "n_next_open": pooled_b[4], "next_open_mean_r": pooled_b[0],
            "next_open_ci": [pooled_b[1], pooled_b[2]],
            "delta_r": (None if pooled_close[0] is None or pooled_b[0] is None
                        else pooled_b[0] - pooled_close[0]),
        },
        "pooled_all_policies_validation": {
            "n_close_fill": all_close[4], "close_fill_mean_r": all_close[0],
            "close_fill_ci": [all_close[1], all_close[2]],
            "n_next_open": all_b[4], "next_open_mean_r": all_b[0],
            "next_open_ci": [all_b[1], all_b[2]],
            "delta_r": (None if all_close[0] is None or all_b[0] is None else all_b[0] - all_close[0]),
        },
        "by_policy": per_pol,
        "by_sub_era_P1_P6_P7": era_out,
        "audit_reconciliation_target": audit_table,
        "no_promotion": ("E2 is NOT promoted. D1 remains an owner question. No gate, ranking, "
                         "plan, signal or product surface is touched by this file."),
        "limitations": [
            "A next-open gap THROUGH the stop is a tradability question, not a fill question; "
            "such rows are dropped and counted, not modelled as filled.",
            "Corporate actions (audit F7), locked-circuit exits (F8) and BZ inclusion (F11) "
            "are NOT modelled here; they remain S-20 scope and would move both arms.",
            "The re-walk uses the same panel prices as every other row, so an unadjusted "
            "corporate action contaminates the next-open arm exactly as it does E2.",
            "The next-open arm's denominator is smaller than E2's by the dropped rows, so the "
            "two means are not a like-for-like paired test; the direction is the finding.",
        ],
    }
    os.makedirs(os.path.dirname(args.out), exist_ok=True)
    with open(args.out, "w", encoding="utf-8") as f:
        json.dump(doc, f, indent=1)
    print(f"  wrote {os.path.relpath(args.out, ROOT)}")
    print()
    print("  E4 E2 close-fill vs E2b next-open (validation, month-block CI):")
    pc_ = doc["pooled_P1_P6_P7_validation"]
    print(f"    P1/P6/P7 close-fill : n {pc_['n_close_fill']:,} mean {pc_['close_fill_mean_r']:+.4f} "
          f"CI [{pc_['close_fill_ci'][0]:+.4f}, {pc_['close_fill_ci'][1]:+.4f}]")
    print(f"    P1/P6/P7 next-open  : n {pc_['n_next_open']:,} mean {pc_['next_open_mean_r']:+.4f} "
          f"CI [{pc_['next_open_ci'][0]:+.4f}, {pc_['next_open_ci'][1]:+.4f}]  "
          f"delta {pc_['delta_r']:+.4f}R")
    for pol, d in per_pol.items():
        print(f"    {pol}: close {d['close_fill_mean_r']:+.4f} -> next-open "
              f"{d['next_open_mean_r']:+.4f} (n {d['n_next_open']:,}, {d['next_open_verdict']})")
    return 0


if __name__ == "__main__":
    sys.exit(main())
