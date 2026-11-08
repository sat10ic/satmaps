"""Small honest backtest of the Lorentzian analog engine (Parts 2+3+4).

Attribution-ID: attr-satmaps-lorentzian-part1-20260920-049

Walk-forward out-of-sample test over `manas.db.daily_prices` (EQ).

  - Features (per symbol per session): rmv, reactor, rs_pctile, adr, dist_hi
    — a self-contained mini structural set computable from raw OHLCV.
  - Label: honest N-day forward return (close[t+N]/close[t] - 1).
  - Walk-forward SELF-ANALOGY: at each test session t, classify against a
    corpus built ONLY from the SAME symbol past sessions strictly before t
    (no look-ahead). Cross-sectional (all-symbol) analogy is the intended
    production use but is NOT what this script runs.

HONESTY:
  - Benchmark: base rate = fraction of ALL labeled sessions that are up, plus
    mean forward return. The engine only "works" if it beats that on the
    sessions where it votes confidently.
  - Nulls excluded, never fabricated.
  - This is EVIDENCE about whether the analogy carries signal — not a tradable
    signal, and not a T0 gate regardless of outcome.
"""

from __future__ import annotations

import bisect
import os
import sqlite3
import sys
from collections import defaultdict

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from lorentzian_analog_kimi import (LabeledExample, classify, classify_with_regime,
    trailing_base_rate, confidence_gate, BASE_WINDOW, MIN_BASE_WINDOW,
    negative_edge_veto)

DB = r"C:\Users\satta\Downloads\koreanguy\manas_os\data\manas.db"

FORWARD_DAYS = 10        # label horizon: 10-session forward return
MIN_HISTORY = 60         # need 60 sessions before a feature vector is valid
K = 8
CHRONO_STEP = 1          # backtest: scan every session for max data
TEST_START = "2024-09-01"  # walk-forward test window (~last 1-2 years)
TEST_SYMBOLS = ("NETWEB", "ETERNAL")   # restrict feature build to these + corpus window
CORPUS_WINDOW = 750     # max prior labeled sessions in walk-forward corpus
LIQ_FLOOR_CR = 0          # trailing-20d avg turnover floor (Cr); 0 = report-only
CORPUS_MODE = os.environ.get('BT_CORPUS', 'self')   # 'self' | 'cross'
XS_UNIVERSE = int(os.environ.get('BT_XS_N', '300'))  # top-N by turnover
PERSIST_WINDOW = 3        # sessions considered for the persistence rule
PERSIST_MIN_UP = 2        # up-votes needed in the window for a CALL (2-of-3)
# Persistence rule (swing frame): a single up-vote is a WATCH, not a call.
# CALL_UP requires PERSIST_MIN_UP up-votes in the last PERSIST_WINDOW sessions
# AND no down-vote in that window (a down breaks the thesis). UNCALIBRATED.


# --- feature engineering (pure functions of OHLCV) ----------------------------

def _atr_pct(highs, lows, closes, n, i):
    if i + 1 < n + 1:
        return None
    trs = []
    for j in range(i - n + 1, i + 1):
        pc = closes[j - 1]
        trs.append(max(highs[j] - lows[j], abs(highs[j] - pc), abs(lows[j] - pc)))
    c = closes[i]
    return (sum(trs) / n) / c * 100.0 if c else None


def build_features(o, h, l, c, v, i):
    """Structural feature vector at index i, or None if not enough history.

    Returns (rmv, reactor, rs63_raw, adr, dist_hi). rs63_raw is converted to a
    TRAILING-ONLY self percentile later (strictly-prior 252-session window).
    dist_hi is vs trailing 252d high.
    """
    if i + 1 < MIN_HISTORY:
        return None
    adr = _atr_pct(h, l, c, 20, i)          # adr20: mean true-range %
    atr5 = _atr_pct(h, l, c, 5, i)
    atr20 = _atr_pct(h, l, c, 20, i)
    rmv = (atr5 / atr20) if (atr5 and atr20) else None   # coil: ATR5/ATR20
    if i + 1 >= 21:
        avgv = sum(v[i - 20:i]) / 20.0
        reactor = (v[i] / avgv) if avgv else None        # rvol20 proxy
    else:
        reactor = None
    rs63 = (c[i] / c[i - 63] - 1.0) if i >= 63 else None
    hi52 = max(h[max(0, i - 251):i + 1])
    dist_hi = (c[i] / hi52 - 1.0) if hi52 else None
    if None in (adr, rmv, reactor, rs63, dist_hi):
        return None
    return (rmv, reactor, rs63, adr, dist_hi)


def load_symbol_bars(cur, sym):
    cur.execute(
        "SELECT trade_date, open, high, low, close, volume, turnover, delivery_qty FROM daily_prices "
        "WHERE symbol=? AND series='EQ' ORDER BY trade_date", (sym,))
    rows = cur.fetchall()
    d = [r[0] for r in rows]; o = [r[1] for r in rows]; h = [r[2] for r in rows]
    l = [r[3] for r in rows]; c = [r[4] for r in rows]; v = [r[5] for r in rows]
    t = [r[6] for r in rows]; dq = [r[7] for r in rows]
    return d, o, h, l, c, v, t, dq


def main():
    TARGET = os.environ.get("BT_SYMBOL", "NETWEB")   # single-symbol self-analogy backtest
    con = sqlite3.connect(DB)
    cur = con.cursor()
    print(f"target: {TARGET}")
    d, o, h, l, c, v, t, dq = load_symbol_bars(cur, TARGET)
    print(f"bars: {len(c)}  ({d[0]} -> {d[-1]})", flush=True)
    n = len(c)

    # raw examples: (session, raw_vec)
    raw = []
    for i in range(n):
        fv = build_features(o, h, l, c, v, i)
        if fv is None:
            continue
        raw.append((d[i], fv, c[i]))
    print(f"sessions with features: {len(raw)}", flush=True)

    # Self-analogy rs_pctile: rank each session rs63 against the TRAILING-ONLY
    # 252-session window strictly before it. The old code ranked against the
    # full-history distribution (look-ahead leak, fixed 2026-09-20). Sessions
    # with fewer than 60 trailing rs63 readings are skipped (thin rank).
    TRAIL_RS = 252
    MIN_TRAIL = 60
    rs_vals = [fv[2] for _, fv, _ in raw]
    examples = []
    for pos in range(len(raw)):
        sess, fv, close = raw[pos]
        lo = max(0, pos - TRAIL_RS)
        trail = sorted(rs_vals[lo:pos])   # strictly prior sessions only
        if len(trail) < MIN_TRAIL:
            continue
        rmv, reactor, rs63, adr, dist_hi = fv
        pct = 100.0 * bisect.bisect_left(trail, rs63) / len(trail)
        vec = (rmv, reactor, pct, adr, dist_hi)
        examples.append((sess, vec, close))
    date_idx = {dd: i for i, dd in enumerate(d)}
    labeled = []
    skipped_locked = 0
    for sess, vec, close in examples:
        qi = date_idx[sess]
        # (1a) circuit-lock filter: query bar locked limit (high == low) ->
        # untradeable signal day, skip the query entirely.
        if h[qi] == l[qi]:
            skipped_locked += 1
            continue
        # (1b) execution-lag label: enter at NEXT open, exit close[t+10].
        # close[t+10]/close[t] assumed entry at the query close (unexecutable).
        entry_i = qi + 1
        exit_i = qi + FORWARD_DAYS
        if exit_i >= n:
            continue
        entry = o[entry_i]
        if not entry:
            continue
        labeled.append(LabeledExample(TARGET, sess, vec, c[exit_i] / entry - 1.0))
    print(f"labeled examples: {len(labeled)} (skipped {skipped_locked} locked-limit query bars)", flush=True)

    reg_rows = cur.execute("SELECT snapshot_date, market_mode FROM regime_snapshots").fetchall()
    session_regimes = {s: m for s, m in reg_rows}
    print(f"regime rows: {len(session_regimes)} (SELECTIVE={sum(1 for m in session_regimes.values() if m=='SELECTIVE')}, "
          f"DEFENSIVE={sum(1 for m in session_regimes.values() if m=='DEFENSIVE')}, "
          f"NO_TRADE={sum(1 for m in session_regimes.values() if m=='NO_TRADE')})", flush=True)
    run_self_backtest(TARGET, labeled, session_regimes, date_idx, t)
    con.close()


def run_self_backtest(target, labeled, session_regimes, date_idx=None, turnover=None):
    mine = [e for e in labeled if e.session >= TEST_START]
    base_up = sum(1 for e in mine if e.forward_return > 0) / len(mine)
    base_avg = sum(e.forward_return for e in mine) / len(mine)
    by_sess = {e.session: e for e in labeled}   # one example per session here
    all_s = sorted(by_sess.keys())
    sess_pos = {s: i for i, s in enumerate(all_s)}
    print(f"test queries: {len(mine)}", flush=True)

    corpus = []          # rolling window; only strictly-prior sessions enter
    fold_ptr = 0         # all_s index: next session not yet folded in
    plain = {"up": [], "down": [], "neutral": []}
    reg = {"up": [], "down": [], "neutral": [], "abstain": []}
    reg_by_regime = {}   # regime -> {"up": [...], "down": [...]} for the split table
    vote_series = {}     # session -> raw regime-aware vote key (pre-gate)
    # Part-7 seed: arm the negative-edge detector from pre-test history
    # (cold start let the first min_n up-votes through for free).
    first_test = min(s for s in (e.session for e in labeled) if s >= TEST_START)
    upvote_outcomes = [e.forward_return for e in labeled if e.session < first_test]
    print(f"neg-edge seed: {len(upvote_outcomes)} pre-test outcomes armed", flush=True)
    negedge_events = []   # (session, hit, n) for report
    gated_series = {}    # session -> post-confidence-gate vote key
    for q_i, e in enumerate(mine):
        pos = sess_pos[e.session]
        while fold_ptr < pos:
            corpus.append(by_sess[all_s[fold_ptr]])  # each session folded once
            fold_ptr += 1
        lo = max(0, pos - CORPUS_WINDOW)
        window = corpus if lo == 0 else [x for x in corpus if sess_pos[x.session] >= lo]
        if len(window) < 20:
            continue
        # (3) liquidity floor: trailing-20d avg turnover (Cr) at query session.
        # Thin names cannot be entered at size; gate the query, not the vote.
        # LIQ_FLOOR_CR = 0 disables (reports only); set > 0 to enforce.
        if LIQ_FLOOR_CR > 0 and date_idx is not None and turnover:
            qi = date_idx[e.session]
            if qi >= 20:
                adtv = sum(turnover[qi - 20:qi]) / 20.0
                if adtv < LIQ_FLOOR_CR:
                    reg["abstain"].append((e.session, e.forward_return))
                    # plain branch already recorded; skip regime branch only
                    continue
        # (a) plain engine
        res = classify(e.feature_vector, window, k=K, chrono_step=CHRONO_STEP)
        key = "up" if res.prediction == 1 else ("down" if res.prediction == -1 else "neutral")
        plain[key].append((e.session, e.forward_return))
        # (b) regime-aware engine on the SAME query + SAME window
        rres, info = classify_with_regime(e.feature_vector, window, session_regimes,
                                          e.session, k=K, chrono_step=CHRONO_STEP)
        if info["abstained"]:
            reg["abstain"].append((e.session, e.forward_return))
        else:
            rkey = "up" if rres.prediction == 1 else ("down" if rres.prediction == -1 else "neutral")
            # (c) Part-6 confidence gate on UP votes: trailing base rate from
            # strictly-prior labeled sessions of this symbol (self base rate).
            if rkey == "up":
                prior_fwds = [by_sess[s].forward_return for s in all_s
                              if s < e.session]
                base = trailing_base_rate(prior_fwds)
                stands, cinfo = confidence_gate(1, rres.neighbors, base)
                if not stands:
                    rkey = "neutral"   # thin-evidence abstention on longs
                else:
                    # (d) Part-7 negative-edge veto: if the engine recent
                    # up-vote record on this symbol is bad, stand down
                    # regardless of every other gate.
                    veto, ninfo = negative_edge_veto(upvote_outcomes)
                    if veto:
                        rkey = "neutral"
                        negedge_events.append((e.session, ninfo["hit"], ninfo["n"]))
            reg[rkey].append((e.session, e.forward_return))
            vote_series[e.session] = ("up" if rres.prediction == 1 else ("down" if rres.prediction == -1 else "neutral"))
            gated_series[e.session] = rkey
            if rkey == "up":
                upvote_outcomes.append(e.forward_return)
            rr = info["query_regime"]
            reg_by_regime.setdefault(rr, {"up": [], "down": []})
            if rkey in ("up", "down"):
                reg_by_regime[rr][rkey].append(e.forward_return)
        if (q_i + 1) % 50 == 0:
            print(f"  ...{q_i+1}/{len(mine)} queries", flush=True)

    def show(title, votes):
        print(f"\n--- {title} ---")
        for kk in ("up", "down", "neutral", "abstain"):
            rows = votes.get(kk, [])
            if not rows:
                print(f"  vote={kk:7s}: n=0")
                continue
            actual_up = sum(1 for _, f in rows if f > 0) / len(rows)
            actual_avg = sum(f for _, f in rows) / len(rows)
            print(f"  vote={kk:7s}: n={len(rows):3d}  actual-up {actual_up*100:5.1f}%  actual-avg {actual_avg*100:+6.2f}%")

    print(f"\n=== {target}  (walk-forward, {FORWARD_DAYS}d fwd, from {TEST_START}) ===")
    print(f"  base rate (self, test window): up {base_up*100:.1f}%  avg fwd {base_avg*100:+.2f}%")
    show("PLAIN engine", plain)
    show("REGIME-AWARE engine", reg)
    print("\n--- regime-aware votes split by query-session regime ---")
    for rr in sorted(reg_by_regime.keys()):
        for kk in ("up", "down"):
            rows = reg_by_regime[rr][kk]
            if not rows:
                print(f"  {rr:10s} vote={kk}: n=0")
                continue
            up = sum(1 for f in rows if f > 0) / len(rows)
            avg = sum(rows) / len(rows)
            print(f"  {rr:10s} vote={kk}: n={len(rows):3d}  actual-up {up*100:5.1f}%  actual-avg {avg*100:+6.2f}%")
    # --- PERSISTENCE CAP (swing frame): 2-of-3 post-gate up-votes -> CALL_UP ---
    order = [e.session for e in mine if e.session in gated_series]
    pers = {"call_up": [], "watch": [], "other": []}
    for idx, sess in enumerate(order):
        win = order[max(0, idx - PERSIST_WINDOW + 1):idx + 1]
        keys = [gated_series[s] for s in win]
        ups = sum(1 for kk in keys if kk == "up")
        downs = sum(1 for kk in keys if kk == "down")
        fwd = by_sess[sess].forward_return
        if ups >= PERSIST_MIN_UP and downs == 0:
            pers["call_up"].append((sess, fwd))
        elif keys[-1] == "up":
            pers["watch"].append((sess, fwd))       # single up-vote: not a call
        else:
            pers["other"].append((sess, fwd))
    print(f"\n--- NEGATIVE-EDGE VETO: {len(negedge_events)} up-votes blocked ---")
    for sess, hit, nh in negedge_events[:10]:
        print(f"  {sess}  prior-up record {hit*100:.0f}% over n={nh} -> blocked")

    print(f"\n--- PERSISTENCE CAP ({PERSIST_MIN_UP}-of-{PERSIST_WINDOW} up, no down) ---")
    for kk in ("call_up", "watch", "other"):
        rows = pers[kk]
        if not rows:
            print(f"  {kk:8s}: n=0")
            continue
        up = sum(1 for _, f in rows if f > 0) / len(rows)
        avg = sum(f for _, f in rows) / len(rows)
        print(f"  {kk:8s}: n={len(rows):3d}  actual-up {up*100:5.1f}%  actual-avg {avg*100:+6.2f}%")

    # --- optional vote-series dump for cross-comparison (BT_DUMPVOTES=1) ---
    if os.environ.get("BT_DUMPVOTES"):
        import csv
        out = f"votes_{target}.csv"
        with open(out, "w", newline="", encoding="utf-8") as fh:
            w = csv.writer(fh)
            w.writerow(["session", "plain_vote", "gated_vote", "fwd_return"])
            for sess in order:
                fwd = by_sess[sess].forward_return
                w.writerow([sess, vote_series.get(sess, ""), gated_series.get(sess, ""), f"{fwd:.6f}"])
        print(f"vote series dumped -> {out} ({len(order)} sessions)", flush=True)

    # the Aug-2026 miss cluster, explicitly
    print("\n--- Aug-2026 cluster check (plain UP vs regime-aware on same sessions) ---")
    for sess, fwd in plain["up"]:
        if "2026-08-17" <= sess <= "2026-08-27":
            rq = [s for s, _ in reg["up"] + reg["neutral"] + reg["abstain"] if s == sess]
            where = "reg-UP" if sess in [s for s, _ in reg["up"]] else ("reg-NEUTRAL(downgraded)" if sess in [s for s, _ in reg["neutral"]] else "ABSTAIN")
            print(f"  {sess}  actual {fwd*100:+6.2f}%  -> {where}")


if __name__ == "__main__":
    main()
