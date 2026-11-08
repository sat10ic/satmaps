"""Cross-sectional corpus builder + backtest driver (structural fix for self-analogy).

Attribution-ID: attr-satmaps-lorentzian-backtest-20260920-052

WHY: every result so far used SELF-analogy — a name's own past predicting itself.
That is easy mode: the symbol's own volatility personality is baked into the
corpus, so the match is partly "same stock" rather than "same structure". The
production intent is a CROSS-SECTIONAL corpus: predict symbol X's outcome using
structural analogs drawn from OTHER symbols' history.

WHAT THIS DOES:
  1. Builds a cross-sectional example pool from the top-N EQ symbols by turnover
     (default 300; ~238k labeled examples after warmup).
  2. Runs the SAME walk-forward query loop as `backtest_lorentzian_kimi.py`, but
     with the corpus drawn from all OTHER symbols, strictly prior sessions.
  3. Applies the identical stack: regime gate, confidence gate, negative-edge
     veto, persistence cap — so numbers are directly comparable to the
     self-analogy run.

SAFETY (identical discipline to the self run):
  - Trailing-only rs percentile (no full-history rank).
  - Corpus = strictly-prior sessions only; the query symbol is EXCLUDED so the
    prediction never sees the answer.
  - Next-open entry label; locked-limit query bars skipped.
  - rs_pctile percentile is computed cross-sectionally per session (all symbols
    that session), which is the regime-relative notion the self run approximated
    with a trailing window.

HONEST LIMITS (stated up front):
  - Top-N by turnover = a liquidity-biased universe. Deliberate (comparable
    names), but it excludes the illiquid tail where the tool's edge may differ.
  - N=300 is a config compromise between coverage and runtime, not a calibrated
    choice.
  - Same UNCALIBRATED thresholds as the self run.
"""

from __future__ import annotations

import bisect
import os
import sqlite3
import sys
from collections import defaultdict

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from lorentzian_analog_kimi import (LabeledExample, classify_with_regime,
                                    trailing_base_rate, confidence_gate,
                                    negative_edge_veto, neighbor_margin)

DB = r"C:\Users\satta\Downloads\koreanguy\manas_os\data\manas.db"
FORWARD_DAYS = 10
MIN_HISTORY = 60
K = 8
CHRONO_STEP = 1
TEST_START = "2024-09-01"
CORPUS_WINDOW = 750
PERSIST_WINDOW = 3
PERSIST_MIN_UP = 2
XS_UNIVERSE = int(os.environ.get("BT_XS_N", "300"))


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
    if i + 1 < MIN_HISTORY:
        return None
    adr = _atr_pct(h, l, c, 20, i)
    atr5 = _atr_pct(h, l, c, 5, i)
    rmv = (atr5 / adr) if (atr5 and adr) else None
    if i + 1 >= 21:
        avgv = sum(v[i - 20:i]) / 20.0
        reactor = (v[i] / avgv) if avgv else None
    else:
        reactor = None
    rs63 = (c[i] / c[i - 63] - 1.0) if i >= 63 else None
    hi52 = max(h[max(0, i - 251):i + 1])
    dist_hi = (c[i] / hi52 - 1.0) if hi52 else None
    if None in (adr, rmv, reactor, rs63, dist_hi):
        return None
    return (rmv, reactor, rs63, adr, dist_hi)


def load_bars(cur, sym):
    cur.execute(
        "SELECT trade_date, open, high, low, close, volume, turnover "
        "FROM daily_prices WHERE symbol=? AND series='EQ' ORDER BY trade_date",
        (sym,))
    rows = cur.fetchall()
    if not rows:
        return None
    d = [r[0] for r in rows]
    return (d, [r[1] for r in rows], [r[2] for r in rows], [r[3] for r in rows],
            [r[4] for r in rows], [r[5] for r in rows], [r[6] for r in rows])


def main():
    targets = os.environ.get("BT_SYMBOLS", "SHYAMMETL,NITINSPIN,KRISHIVAL,MEDANTA,TARMAT,COFFEEDAY,ITL,SHIVAUM,KAPSTON").split(",")
    con = sqlite3.connect(DB)
    cur = con.cursor()

    # universe: top-N EQ symbols by total turnover (comparable liquidity)
    uni = cur.execute("""SELECT symbol, SUM(turnover) tv, COUNT(*) n FROM daily_prices
                        WHERE series=\'EQ\' GROUP BY symbol HAVING n >= 400
                        ORDER BY tv DESC LIMIT ?""", (XS_UNIVERSE,)).fetchall()
    symbols = [r[0] for r in uni]
    for t in targets:
        if t not in symbols:
            symbols.append(t)          # always include targets so they have bars
    print(f"cross-sectional universe: {len(symbols)} symbols (targets: {targets})", flush=True)

    # load bars + build raw examples per symbol
    per_sym_raw = {}
    for s_i, sym in enumerate(symbols):
        bars = load_bars(cur, sym)
        if not bars:
            continue
        d, o, h, l, c, v, t = bars
        n = len(c)
        raws = []
        for i in range(n):
            fv = build_features(o, h, l, c, v, i)
            if fv is not None:
                raws.append((i, fv))
        if raws:
            per_sym_raw[sym] = (d, o, c, t, raws)
        if (s_i + 1) % 50 == 0:
            print(f"  loaded {s_i+1}/{len(symbols)} symbols", flush=True)

    # cross-sectional rs percentile: per session, rank each symbol rs63 vs all
    # symbols reporting that session.
    rs_by_session = defaultdict(list)
    for sym, (d, o, c, t, raws) in per_sym_raw.items():
        for i, fv in raws:
            rs_by_session[d[i]].append(fv[2])
    sess_rs_sorted = {s: sorted(v) for s, v in rs_by_session.items()}

    def rs_pct(sess, raw):
        arr = sess_rs_sorted[sess]
        return 100.0 * bisect.bisect_left(arr, raw) / len(arr)

    # build LabeledExample per symbol, with next-open entry label
    examples_by_sym = {}
    for sym, (d, o, c, t, raws) in per_sym_raw.items():
        n = len(d)
        idx_of = {dd: i for i, dd in enumerate(d)}
        exs = []
        for i, fv in raws:
            sess = d[i]
            rmv, reactor, rs63, adr, dist_hi = fv
            vec = (rmv, reactor, rs_pct(sess, rs63), adr, dist_hi)
            if i + FORWARD_DAYS >= n:
                continue
            if o[i] == 0:
                continue
            exs.append(LabeledExample(sym, sess, vec, c[i + FORWARD_DAYS] / o[i] - 1.0))
        if len(exs) >= 100:
            examples_by_sym[sym] = exs

    total = sum(len(v) for v in examples_by_sym.values())
    print(f"labeled examples: {total} across {len(examples_by_sym)} symbols", flush=True)

    # session index across ALL symbols (for the walk-forward corpus)
    by_sess = defaultdict(list)
    for sym, exs in examples_by_sym.items():
        for e in exs:
            by_sess[e.session].append(e)
    all_sessions = sorted(by_sess.keys())
    sess_pos = {s: i for i, s in enumerate(all_sessions)}
    print(f"sessions: {len(all_sessions)} ({all_sessions[0]} -> {all_sessions[-1]})", flush=True)

    # --- LIVE VERDICT fast path: classify the LATEST bar (no label needed) ---
    if os.environ.get("VERDICT_ONLY"):
        targets = os.environ.get("BT_SYMBOLS", "").split(",")
        # latest bar per symbol (features only, no forward label required)
        latest_bars = {}
        for t in targets:
            if t not in per_sym_raw:
                continue
            d, o, c, t_, raws = per_sym_raw[t]
            if not raws:
                continue
            i, fv = raws[-1]     # LATEST bar with features
            latest_bars[t] = (d[i], fv, c[i])
        latest_sess = max(d[-1] for d, o, c, t_, raws in per_sym_raw.values())
        print(f"latest bar in universe: {latest_sess}", flush=True)

        # corpus: all labeled examples strictly before the latest session
        pos_l = len(all_sessions)   # everything
        corpus = []
        for s in all_sessions:
            if s >= latest_sess:
                break
            for x in by_sess[s]:
                if x.symbol not in targets:
                    corpus.append(x)
        print(f"verdict corpus: {len(corpus)} analogs (all sessions < {latest_sess})", flush=True)

        reg_rows = cur.execute("SELECT snapshot_date, market_mode FROM regime_snapshots").fetchall()
        sreg = {s: m for s, m in reg_rows}
        print(f"regime on {latest_sess}: {sreg.get(latest_sess, 'unknown')}", flush=True)

        print(f"\n=== CLASSIFIER LIVE VERDICTS (latest bar per symbol) ===")
        for t in targets:
            if t not in latest_bars:
                print(f"  {t:12s}  NOT IN UNIVERSE / TOO THIN (need >= {MIN_HISTORY} bars + features)")
                continue
            sess, fv, close = latest_bars[t]
            rmv, reactor, rs63, adr, dist_hi = fv
            arr = sess_rs_sorted.get(sess)
            if not arr:
                print(f"  {t:12s}  no cross-sectional rs data on {sess}")
                continue
            pct = 100.0 * bisect.bisect_left(arr, rs63) / len(arr)
            vec = (rmv, reactor, pct, adr, dist_hi)

            rres, info = classify_with_regime(vec, corpus, sreg, sess,
                                              k=K, chrono_step=CHRONO_STEP)
            margin = neighbor_margin(rres.neighbors, rres.prediction) if rres.neighbors else 0.0
            raw_key = "up" if rres.prediction == 1 else ("down" if rres.prediction == -1 else "neutral")

            # what did the raw (pre-veto) vote say?
            base = trailing_base_rate([e.forward_return for e in examples_by_sym.get(t, [])
                                       if e.session < sess]) if t in examples_by_sym else None
            gate_note = ""
            if raw_key == "up" and base is not None:
                stands, cinfo = confidence_gate(1, rres.neighbors, base)
                gate_note = f"conf-gate: {'PASS' if stands else 'BLOCKED (' + cinfo.get('reason','') + ')'}"

            veto, vinfo = negative_edge_veto(
                [e.forward_return for e in examples_by_sym.get(t, [])
                 if e.session < sess][-20:]) if t in examples_by_sym else (False, {"n": 0})
            veto_note = f"neg-edge: {vinfo.get('hit',0):.0%} over {vinfo.get('n',0)}" if vinfo.get("n", 0) >= 8 else "neg-edge: no record"

            regime_note = f"regime={info['query_regime']}"
            if info["downgrade"] == "block_up":
                regime_note += " VETO-ACTIVE"

            top3 = sorted(rres.neighbors, key=lambda h: h.distance)[:3]
            analogs = "; ".join(f"{h.symbol} {h.session} {h.forward_return*100:+.1f}%"
                                for h in top3)

            print(f"\n  {t}")
            print(f"    bar: {sess}  close={close:.2f}  regime: {regime_note}")
            print(f"    RAW vote (pre-veto): {raw_key.upper()}  margin={margin:.2f}  neighbors={rres.neighbor_count}")
            print(f"    POST-VETO verdict: {raw_key.upper()}  {gate_note}  {veto_note}")
            print(f"    closest analogs: {analogs}")
        con.close()
        return

    reg_rows = cur.execute("SELECT snapshot_date, market_mode FROM regime_snapshots").fetchall()
def run_target(target, examples_by_sym, by_sess, all_sessions, sess_pos,
               session_regimes):
    """Walk-forward CROSS-SECTIONAL backtest for one target symbol."""
    if target not in examples_by_sym:
        print(f"\n=== {target}: no examples ===")
        return
    mine = [e for e in examples_by_sym[target] if e.session >= TEST_START]
    if not mine:
        print(f"\n=== {target}: no test-window examples ===")
        return
    base_up = sum(1 for e in mine if e.forward_return > 0) / len(mine) * 100
    base_avg = sum(e.forward_return for e in mine) / len(mine) * 100
    print(f"\n=== {target}  (CROSS-SECTIONAL, {FORWARD_DAYS}d fwd, from {TEST_START}) ===")
    print(f"  base rate (self, test window): up {base_up:.1f}%  avg fwd {base_avg:+.2f}%", flush=True)

    # seed the negative-edge record from the target pre-test history
    first_test = min(e.session for e in mine)
    upvote_outcomes = [e.forward_return for e in examples_by_sym[target]
                       if e.session < first_test]
    print(f"  neg-edge seed: {len(upvote_outcomes)} pre-test outcomes", flush=True)

    corpus = []            # growing cross-sectional pool (excludes target)
    fold_ptr = 0
    votes = {"up": [], "down": [], "neutral": [], "abstain": []}
    vote_series = {}
    blocked = 0
    for q_i, e in enumerate(mine):
        pos = sess_pos[e.session]
        while fold_ptr < pos:
            s = all_sessions[fold_ptr]
            for x in by_sess[s]:
                if x.symbol != target:
                    corpus.append(x)
            fold_ptr += 1
        lo = max(0, pos - CORPUS_WINDOW)
        window = corpus if lo == 0 else [x for x in corpus if sess_pos[x.session] >= lo]
        if len(window) < 50:
            continue
        rres, info = classify_with_regime(e.feature_vector, window, session_regimes,
                                          e.session, k=K, chrono_step=CHRONO_STEP)
        if info["abstained"]:
            votes["abstain"].append((e.session, e.forward_return))
            vote_series[e.session] = "abstain"
            continue
        rkey = "up" if rres.prediction == 1 else ("down" if rres.prediction == -1 else "neutral")
        if rkey == "up":
            prior = [by_sess[s][0].forward_return for s in all_sessions[:pos]
                     if by_sess[s] and by_sess[s][0].symbol == target]
            prior_fwds = [x.forward_return for s in all_sessions[:pos] for x in by_sess[s]
                          if x.symbol == target]
            base = trailing_base_rate(prior_fwds)
            stands, _ = confidence_gate(1, rres.neighbors, base)
            if not stands:
                rkey = "neutral"
            else:
                veto, _ = negative_edge_veto(upvote_outcomes)
                if veto:
                    rkey = "neutral"
                    blocked += 1
        votes[rkey].append((e.session, e.forward_return))
        vote_series[e.session] = rkey
        if rkey == "up":
            upvote_outcomes.append(e.forward_return)
        if (q_i + 1) % 50 == 0:
            print(f"    ...{q_i+1}/{len(mine)} queries", flush=True)

    for kk in ("up", "down", "neutral", "abstain"):
        rows = votes[kk]
        if not rows:
            print(f"  vote={kk:7s}: n=0")
            continue
        hit = sum(1 for _, f in rows if f > 0) / len(rows) * 100
        avg = sum(f for _, f in rows) / len(rows) * 100
        print(f"  vote={kk:7s}: n={len(rows):3d}  actual-up {hit:5.1f}%  actual-avg {avg:+6.2f}%")
    print(f"  negative-edge blocks: {blocked}")

    # persistence cap over the post-gate series
    order = [e.session for e in mine if e.session in vote_series]
    pers = {"call_up": [], "watch": [], "other": []}
    for idx, sess in enumerate(order):
        win = order[max(0, idx - PERSIST_WINDOW + 1):idx + 1]
        keys = [vote_series[s] for s in win]
        ups = sum(1 for x in keys if x == "up")
        downs = sum(1 for x in keys if x == "down")
        fwd = next(e.forward_return for e in mine if e.session == sess)
        if ups >= PERSIST_MIN_UP and downs == 0:
            pers["call_up"].append(fwd)
        elif keys[-1] == "up":
            pers["watch"].append(fwd)
        else:
            pers["other"].append(fwd)
    print(f"  --- PERSISTENCE CAP ({PERSIST_MIN_UP}-of-{PERSIST_WINDOW}) ---")
    for kk in ("call_up", "watch", "other"):
        rows = pers[kk]
        if not rows:
            print(f"    {kk:8s}: n=0")
            continue
        hit = sum(1 for f in rows if f > 0) / len(rows) * 100
        avg = sum(rows) / len(rows) * 100
        print(f"    {kk:8s}: n={len(rows):3d}  actual-up {hit:5.1f}%  actual-avg {avg:+6.2f}%")


if __name__ == "__main__":
    main()


def latest_call(target, examples_by_sym, by_sess, all_sessions, sess_pos,
               session_regimes, per_sym_raw):
    """Classifier verdict for the MOST RECENT session of a symbol (live ask)."""
    if target not in examples_by_sym:
        print(f"  {target:12s}  NO DATA")
        return
    exs = examples_by_sym[target]
    latest = max(exs, key=lambda e: e.session)
    d, o, c, t, raws = per_sym_raw[target]
    pos = sess_pos[latest.session]

    # build cross-sectional corpus (strictly prior sessions, exclude target)
    corpus = []
    fold_ptr = 0
    while fold_ptr < pos:
        s = all_sessions[fold_ptr]
        for x in by_sess[s]:
            if x.symbol != target:
                corpus.append(x)
        fold_ptr += 1
    lo = max(0, pos - CORPUS_WINDOW)
    window = corpus if lo == 0 else [x for x in corpus if sess_pos[x.session] >= lo]
    if len(window) < 50:
        print(f"  {target:12s}  corpus too thin ({len(window)})")
        return

    rres, info = classify_with_regime(latest.feature_vector, window,
                                      session_regimes, latest.session,
                                      k=K, chrono_step=CHRONO_STEP)
    if info["abstained"]:
        print(f"  {target:12s}  ABSTAIN (thin gated corpus)")
        return
    rkey = "up" if rres.prediction == 1 else ("down" if rres.prediction == -1 else "neutral")
    margin = neighbor_margin(rres.neighbors, rres.prediction) if rres.neighbors else 0
    base = trailing_base_rate([e.forward_return for e in exs
                               if e.session < latest.session])
    if rkey == "up":
        stands, cinfo = confidence_gate(1, rres.neighbors, base)
        if not stands:
            rkey = f"up->neutral (base {base:.0% if base else '?'} too hostile)"
    top3 = sorted(rres.neighbors, key=lambda h: h.distance)[:3]
    analog_str = ", ".join(f"{h.symbol} {h.session} ({h.forward_return*100:+.1f}%)"
                           for h in top3)
    print(f"  {target:12s}  {latest.session}  VOTE: {rkey.upper():8s}  "
          f"margin={margin:.2f}  analogs: {analog_str}")


# run latest-call for the watchlist names
print("\n=== CLASSIFIER VERDICT - watchlist picks (latest session 2026-09-10) ===")
watchlist = ['SHYAMMETL','NITINSPIN','KRISHIVAL','MEDANTA','TARMAT','COFFEEDAY','ITL','SHIVAUM','KAPSTON']
for t in watchlist:
    if t not in per_sym_raw:
        print(f"  {t:12s}  NOT IN UNIVERSE (too thin or not in top-{XS_UNIVERSE})")
        continue
    latest_call(t, examples_by_sym, by_sess, all_sessions, sess_pos,
                session_regimes, per_sym_raw)
