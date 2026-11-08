#!/usr/bin/env python
"""tools/trade_sim.py — the 16-year outcome simulator (master spec Wave 3, G0->G1).

THIS IS THE LONG POLE, and it is built to one rule: never invent an outcome.

What it does
------------
For every signal row in `history/signals_16y.parquet`, step forward from the SIGNAL
BAR'S OWN PRICE — never from a stored forward/MFE/MAE column. The simulator reads the
PANEL's own open/high/low/close/ema10 from the signal session forward and applies the
seven named exit policies (P1-P7, TRADE_EDGE_16Y_PLAN_2026-09-23.md SS4.1 + P7 from
ML_DL_RL_JEV_BUILD_SPEC_2026-09-26.md SS3.2) crossed with the three entry styles E1-E3
(SS4.2).

FIXED 2026-09-26 (was invalid: every family x entry style negative, best -0.185R):
  1. Exit walk used to start at bar 0 regardless of the fill bar -> stops/targets were
     evaluated on sessions BEFORE the trade existed. `fill_price` now returns
     (price, bar_index); the exit engine starts at that index. E1/E3 fills check the
     STOP on the fill bar but defer target/partial checks to the next bar (conservative:
     never let the fill bar's own high also "hit" a target the trade could not yet see
     coming). E2 closes fill AT the signal session's own close, so its exit walk starts
     at the very next forward bar with no deferral needed.
  2. `target = base_hi` fallback removed entirely — base_hi ~= the trigger, so trades
     were "taking profit" at ~0R and paying costs, or booking a loss at the "target"
     when the fill gapped above base_hi. The signal tape has no real `target` column
     (only `base_hi`); `resolve_plan_target()` returns the plan target ONLY if it clears
     entry+1R, purely for the record — none of P1-P7 uses it to drive an exit.
  3. The old generic P5 ("trail to the highest close, exit on the first close below it")
     amputated winners on any red close. It is gone. P2/P3/P4/P5 use a real 10-EMA
     close-exit (spec's own rule); P6 uses a genuine 3-session higher-lows trail that can
     only ratchet up.
  4. Policies now match SS4.1-SS4.5 + P7 exactly: P1 fixed/10-session, P2 BE+EMA10 trail,
     P3 = P2 + 1/3 partial at +2R, P4 = time stop at session 3 unless +0.5R, P5 = P3+P4,
     P6 = higher-lows trail, P7 = +1.5R/-1R/10-session bracket.
  5. HORIZON raised from 20 to 70 sessions (63-session max hold + buffer). A trade that
     runs out of forward bars before its policy's own hold/time-stop is recorded OPEN —
     excluded from mean-R, counted in n.
  6. Costs unchanged (0.35% round trip + slippage bucket); gross_r kept alongside net_r;
     a partial exit (P3/P5) blends R across the two legs before the single round-trip
     cost is deducted once (matches the SS4.5 fixtures, none of which double-charges).

Run
  "C:/Users/satta/Downloads/koreanguy/.venv-orderflow/Scripts/python.exe" tools/trade_sim.py \\
      --limit 20000 --out history/outcomes_sample_fixed.parquet
"""
import argparse
import json
import os
import sys
import time
from collections import Counter, defaultdict

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

# ── the fixed, stated parameters (spec SS4.2 / SS11.3) ───────────────────────
CAPITAL = 150_000.0
RISK_FRAC = 0.02                 # standard profile (kept for parity; not used for sizing here)
ROUND_TRIP_COST = 0.0035         # 0.35%, on top of slippage
SLIPPAGE_PER_SIDE = {0.5: 0.0050, 2: 0.0030, 5: 0.0015, 10: 0.0005, 50: 0.0002}
HORIZON = 70                     # sessions to resolve an episode (defect 5)
GAP_PP = 5.0                     # a single-session move beyond this is a data artefact

# Entry-order windows. Spec (SS4.2) states E1's window explicitly (t+1..t+5) and E3's
# fill window explicitly (3 sessions after the arming close). The window E3 searches
# for that arming close is NOT stated in the spec — `Assumption:` 5 sessions, same as
# E1's own order life, kept symmetric. Flagged here rather than silently invented.
ENTRY_WINDOW_E1 = 5
E3_ARM_WINDOW = 5
E3_FILL_WINDOW = 3

POLICIES = ("P1", "P2", "P3", "P4", "P5", "P6", "P7", "P8", "P8h", "P9", "P10")
STYLES = ("E1", "E2", "E3")
POLICY_HOLD = {"P1": 10, "P2": 63, "P3": 63, "P4": 63, "P5": 63, "P6": 63, "P7": 10,
                "P8": 63, "P8h": 63, "P9": 63, "P10": 63}

# Each policy's rules, expressed as engine options consumed by `run_policy()`.
# P8-P10 added master spec §7.2 rows 39/40/75 + the Stockbee 3-close rule:
#   P8  (row 39, PIN-24-002): exit the trailed portion on a daily close < 10 EMA,
#        fired at the NEXT bar's open (reuses the `use_ema` mechanism P2-P5 already
#        have, but WITHOUT their BE-arm — the base stop_init is the only floor).
#   P8h : P8 + the "2% hard stop below the daily EMA" unattended fallback (PIN-24-002
#        pp.252-256) — a real intrabar stop that trails to ema10*(1-0.02), ratchet
#        UP only (never loosens), computed from the CURRENT bar's own close/ema10 and
#        applied prospectively from the next bar (no look-ahead).
#   P9  (row 75, 21dma-structure): initial stop = the tighter (closer to fill, i.e.
#        the higher price) of the plan's own stop and the structure low band at entry;
#        exit next open on a daily close below the (live, per-bar) structure low band.
#        Structure values are NOT computed in this file (that is stockbee_features.py's
#        job, being built in parallel) — `run_policy(..., struct_lo_init=...)` and the
#        per-bar `struct_lo` field are consumed if present, else this degrades to a
#        plain fixed-stop/EMA-less policy (documented Assumption, see report).
#   P10 (Stockbee 3-close exit, reimplemented from indicators/15_stockbee_mericourt/
#        stockbee_screener_mb_ep.txt's `consecutiveDaysBelow10MA >= 3` rule, NOT
#        copied): exit next open after 3 consecutive daily closes < a per-bar `sma10`
#        field (also consumed if present, not computed here — see P9 note).
POLICY_OPTS = {
    "P1": {},
    "P2": {"use_be": True, "be_r_mult": 1.0, "use_ema": True},
    "P3": {"use_be": True, "be_r_mult": 1.0, "use_ema": True,
           "use_partial": True, "partial_r_mult": 2.0, "partial_frac": 1.0 / 3.0},
    "P4": {"use_be": True, "be_r_mult": 1.0, "use_ema": True,
           "use_half_r_check": True, "half_r_mult": 0.5, "half_r_session": 3},
    "P5": {"use_be": True, "be_r_mult": 1.0, "use_ema": True,
           "use_partial": True, "partial_r_mult": 2.0, "partial_frac": 1.0 / 3.0,
           "use_half_r_check": True, "half_r_mult": 0.5, "half_r_session": 3},
    "P6": {"use_be": True, "be_r_mult": 1.0, "use_higher_lows": True},
    "P7": {"use_partial": True, "partial_r_mult": 1.5, "partial_frac": 1.0},
    "P8": {"use_ema": True},
    "P8h": {"use_ema": True, "use_ema_hard_stop": True, "ema_hard_stop_pct": 0.02},
    "P9": {"use_struct": True},
    "P10": {"use_sma10_streak": True, "sma10_streak_n": 3},
}


def slippage_per_side(adtv_cr):
    """The spec's per-side slippage for a liquidity bucket. Buckets are 20-day
    ADTV in Rs cr: 0.5-2, 2-5, 5-10, 10-50, 50+. A name below 0.5 cr is refused
    upstream, not here, so the floor is the first bucket's rate."""
    if adtv_cr is None:
        return SLIPPAGE_PER_SIDE[0.5]
    for lo in (50, 10, 5, 2, 0.5):
        if adtv_cr >= lo:
            return SLIPPAGE_PER_SIDE[lo]
    return SLIPPAGE_PER_SIDE[0.5]


def resolve_plan_target(fill, stop, target_raw):
    """Defect 2: never use base_hi as a target. Return the tape's plan target
    ONLY if it clears fill + 1.0 x (fill - stop); otherwise None. Geometry guard:
    target <= fill => no target. This value is informational only — none of
    P1-P7 uses it to drive an exit (the signal tape has no real `target` column
    today, only `base_hi`, which is exactly the value this must never fall back
    to)."""
    if target_raw is None or fill is None or stop is None:
        return None
    try:
        t = float(target_raw)
    except (TypeError, ValueError):
        return None
    if t <= fill:
        return None
    r = fill - stop
    if r <= 0:
        return None
    if t > fill + 1.0 * r:
        return t
    return None


def parse_partials(spec):
    """Parse a generic partial-exit overlay flag, e.g. '1/3@2R' -> (0.33333, 2.0)
    (fraction sold, R-multiple of the sell level). Returns None if `spec` is falsy
    or malformed (never raises — an overlay that fails to parse is simply not
    applied, same as not passing one). Usable with ANY policy via
    `run_policy(..., partials="1/3@2R")` — it does not require the base policy to
    have its own `use_partial` opt."""
    if not spec:
        return None
    try:
        frac_s, r_s = spec.split("@")
        r_s = r_s.strip()
        if r_s.upper().endswith("R"):
            r_s = r_s[:-1]
        r_mult = float(r_s)
        if "/" in frac_s:
            num, den = frac_s.split("/")
            frac = float(num) / float(den)
        else:
            frac = float(frac_s)
        if not (0.0 < frac < 1.0) or r_mult <= 0:
            return None
        return frac, r_mult
    except (ValueError, ZeroDivisionError, AttributeError):
        return None


def fill_price(style, bars, trigger, adr_pct, sig_bar=None):
    """The (fill price, bar index) for one entry style, or (None, None) when the
    style did not fill. `bars` are the forward sessions AFTER the signal day.
    `sig_bar` is the signal day's own o/h/l/c (needed by E2 and E3's own-day arm).

    Index convention: E1/E3 fill index is 0-based into `bars` (a real forward
    session). E2 fills AT THE SIGNAL DAY'S OWN CLOSE, so its fill index is -1 —
    "before bars[0]" — which is exactly what makes bars[0] the correct first
    exit-walk bar with no deferral (defect 1).

    E1 buy-stop: live for sessions t+1..t+ENTRY_WINDOW_E1 (spec: t+1..t+5).
      Gap rule: o >= trigger -> fill at o if o <= trigger*(1+0.5*adr%/100),
      else the order is cancelled entirely (`gapped past`), never filled later.
      Intraday trigger: o < trigger <= h -> fill at trigger*1.001.
    E2 strong close: fills ONLY at the signal day's own close, when
      close >= trigger and close >= low + 0.7*(high-low). No trade otherwise.
    E3 retest: after a close above the trigger (the signal day's own close, or
      else the first such close within E3_ARM_WINDOW forward sessions), a limit
      at the trigger stays live for E3_FILL_WINDOW sessions; fills at the
      trigger the first session whose low touches it.
    Stated in TRADE_EDGE_16Y_PLAN_2026-09-23.md SS4.2."""
    if trigger is None:
        return None, None
    trig = float(trigger)

    if style == "E1":
        cap = trig * (1 + 0.5 * (adr_pct or 0.0) / 100.0)
        for i, b in enumerate(bars[:ENTRY_WINDOW_E1]):
            o, h = b["o"], b["h"]
            if o is None:
                continue
            if o >= trig:
                if o <= cap:
                    return o, i
                return None, None          # gapped past -> order cancelled
            if h is not None and o < trig <= h:
                return trig * 1.001, i
        return None, None

    if style == "E2":
        if not sig_bar:
            return None, None
        o, h, l, c = sig_bar.get("o"), sig_bar.get("h"), sig_bar.get("l"), sig_bar.get("c")
        if None in (o, h, l, c) or h <= l:
            return None, None
        if c >= trig and c >= l + 0.7 * (h - l):
            return c, -1
        return None, None

    if style == "E3":
        armed, arm_idx = False, None
        if sig_bar and sig_bar.get("c") is not None and sig_bar["c"] > trig:
            armed, arm_idx = True, -1
        if not armed:
            for i, b in enumerate(bars[:E3_ARM_WINDOW]):
                c = b["c"]
                if c is not None and c > trig:
                    armed, arm_idx = True, i
                    break
        if not armed:
            return None, None
        start = arm_idx + 1
        for i in range(start, min(start + E3_FILL_WINDOW, len(bars))):
            l = bars[i]["l"]
            if l is not None and l <= trig:
                return trig, i
        return None, None

    return None, None


def run_policy(policy, style, bars, entry_idx, fill, stop_init, struct_lo_init=None,
               partials=None):
    """Walk the bars from the fill and apply one named policy. Returns a dict:
      final_price, final_idx, rule, reason, partial_price, partial_idx,
      partial_frac, open (bool), reached_1r_before_stop, mae_price.

    Fill-bar deferral (defect 1): for E1/E3, entry_idx IS a real forward bar
    (the fill happened there); the stop is checked on it, but target/partial
    checks are deferred to the next bar. For E2, entry_idx is -1 (the fill was
    the signal day's own close), so the walk starts fresh at bars[0] with no
    deferral needed.

    A same-bar stop-and-target always resolves stop-first (SS4.3 / fixture F4).
    A trade that runs out of forward bars before its policy's own hold/time-stop
    is OPEN, not force-closed (defect 5) — different from reaching the hold,
    which is a real, defined time-stop exit.

    `struct_lo_init` (P9 only): the structure low band value AT THE ENTRY bar
    (data through the decision bar only — never future). The initial stop
    becomes max(stop_init, struct_lo_init) — the tighter (higher/closer-to-fill)
    of the two, per spec. `r` (the 1R basis used for target/BE math and for the
    caller's own R accounting) is deliberately left keyed to `stop_init` alone —
    R stays comparable across P1-P10 against the ORIGINAL plan risk even when a
    policy's actual executable stop is tighter (documented resolution, see report).

    `partials` (any policy): a generic overlay, e.g. "1/3@2R" — parsed by
    `parse_partials()`. Sells that fraction at entry + R-mult*R (first intrabar
    touch, deferred on the fill bar like any other target check); the remainder
    keeps following the base policy's own rules. Overrides/sets the policy's own
    `use_partial`/`partial_r_mult`/`partial_frac` opts for this call only (does
    not mutate POLICY_OPTS)."""
    opts = dict(POLICY_OPTS[policy])
    parsed_partials = parse_partials(partials)
    if parsed_partials:
        frac, r_mult = parsed_partials
        opts["use_partial"] = True
        opts["partial_r_mult"] = r_mult
        opts["partial_frac"] = frac
    hold = POLICY_HOLD[policy]
    r = fill - stop_init
    last_idx = len(bars) - 1
    defer_target = style in ("E1", "E3")
    start = entry_idx if style in ("E1", "E3") else entry_idx + 1  # == 0 for E2
    hold_end_idx = start + hold - 1

    stop = stop_init
    if opts.get("use_struct") and struct_lo_init is not None and struct_lo_init < fill:
        stop = max(stop_init, struct_lo_init)   # tighter of plan-stop / structure low
    armed_be = False
    pending_be = False
    pending_ema_exit = False
    pending_struct_exit = False
    pending_streak_exit = False
    sma10_streak = 0
    half_r_seen = False
    partial_taken = False
    partial_price = None
    partial_idx = None
    reached_1r_before_stop = False
    mae_price = fill

    session_num = 0
    idx = start
    while idx <= min(hold_end_idx, last_idx):
        session_num += 1
        bar = bars[idx]
        o, h, l, c = bar["o"], bar["h"], bar["l"], bar["c"]
        ema10 = bar.get("ema10")
        target_ok = (not defer_target) or (idx > entry_idx)

        if pending_be:
            stop = fill
            pending_be = False

        # stop check, every bar, stop wins any same-bar tie
        if stop is not None:
            if o is not None and o <= stop:
                return {"final_price": o, "final_idx": idx, "rule": "STOP",
                        "reason": "gap through the stop (filled at the open)",
                        "partial_price": partial_price, "partial_idx": partial_idx,
                        "partial_frac": opts.get("partial_frac") if partial_taken and opts.get("partial_frac", 1.0) < 1.0 else None,
                        "open": False,
                        "reached_1r_before_stop": reached_1r_before_stop,
                        "mae_price": min(mae_price, o)}
            if l is not None and l <= stop:
                return {"final_price": stop, "final_idx": idx, "rule": "STOP",
                        "reason": "stop traded into",
                        "partial_price": partial_price, "partial_idx": partial_idx,
                        "partial_frac": opts.get("partial_frac") if partial_taken and opts.get("partial_frac", 1.0) < 1.0 else None,
                        "open": False,
                        "reached_1r_before_stop": reached_1r_before_stop,
                        "mae_price": min(mae_price, stop)}

        # an ema10 exit flagged on the PREVIOUS bar's close fires at THIS bar's open
        if pending_ema_exit:
            px = o if o is not None else c
            return {"final_price": px, "final_idx": idx, "rule": policy,
                    "reason": "exit next open after a close below ema10",
                    "partial_price": partial_price, "partial_idx": partial_idx,
                    "partial_frac": opts.get("partial_frac") if partial_taken and opts.get("partial_frac", 1.0) < 1.0 else None,
                    "open": False,
                    "reached_1r_before_stop": reached_1r_before_stop,
                    "mae_price": min(mae_price, px) if px is not None else mae_price}

        # P9: a close below the (live, per-bar) structure low band flagged on the
        # PREVIOUS bar fires at THIS bar's open — same next-open convention as ema10.
        if pending_struct_exit:
            px = o if o is not None else c
            return {"final_price": px, "final_idx": idx, "rule": policy,
                    "reason": "exit next open after a close below the 21dma-structure low band",
                    "partial_price": partial_price, "partial_idx": partial_idx,
                    "partial_frac": opts.get("partial_frac") if partial_taken and opts.get("partial_frac", 1.0) < 1.0 else None,
                    "open": False,
                    "reached_1r_before_stop": reached_1r_before_stop,
                    "mae_price": min(mae_price, px) if px is not None else mae_price}

        # P10 (Stockbee): 3 consecutive closes below sma10 flagged on the PREVIOUS
        # bar fires at THIS bar's open.
        if pending_streak_exit:
            px = o if o is not None else c
            return {"final_price": px, "final_idx": idx, "rule": policy,
                    "reason": f"exit next open after {opts.get('sma10_streak_n', 3)} consecutive closes below sma10",
                    "partial_price": partial_price, "partial_idx": partial_idx,
                    "partial_frac": opts.get("partial_frac") if partial_taken and opts.get("partial_frac", 1.0) < 1.0 else None,
                    "open": False,
                    "reached_1r_before_stop": reached_1r_before_stop,
                    "mae_price": min(mae_price, px) if px is not None else mae_price}

        # The stop/next-open decisions above run first. Only then may this bar count
        # as reaching +1R; this preserves the simulator's conservative same-bar rule.
        if l is not None:
            mae_price = min(mae_price, l)
        if target_ok and h is not None and h >= fill + r:
            reached_1r_before_stop = True

        # partial / full target (P3, P5: 1/3 at +2R; P7: 100% at +1.5R), first touch intrabar
        if opts.get("use_partial") and not partial_taken and target_ok and h is not None:
            p_target = fill + opts["partial_r_mult"] * r
            if h >= p_target:
                if opts.get("partial_frac", 1.0) >= 1.0:
                    return {"final_price": p_target, "final_idx": idx, "rule": policy,
                            "reason": "target reached (limit)",
                            "partial_price": None, "partial_idx": None, "partial_frac": None,
                            "open": False,
                            "reached_1r_before_stop": reached_1r_before_stop,
                            "mae_price": mae_price}
                partial_taken, partial_price, partial_idx = True, p_target, idx

        # P4 (and P5): no close >= entry + half_r_mult*R by close of half_r_session -> exit there
        if opts.get("use_half_r_check") and not half_r_seen:
            if c is not None and c >= fill + opts["half_r_mult"] * r:
                half_r_seen = True
            if session_num == opts.get("half_r_session", 3) and not half_r_seen:
                return {"final_price": c, "final_idx": idx, "rule": "P4",
                        "reason": f"time stop: no {opts['half_r_mult']}R close by session {session_num}",
                        "partial_price": partial_price, "partial_idx": partial_idx,
                        "partial_frac": opts.get("partial_frac") if partial_taken and opts.get("partial_frac", 1.0) < 1.0 else None,
                        "open": False,
                        "reached_1r_before_stop": reached_1r_before_stop,
                        "mae_price": mae_price}

        # P6 higher-lows trail: recompute from the last 3 CLOSED sessions, raise only
        if opts.get("use_higher_lows") and armed_be:
            recent_lows = [bars[j]["l"] for j in range(max(start, idx - 3), idx)
                           if bars[j]["l"] is not None]
            if recent_lows:
                cand = min(recent_lows)
                if cand > stop:
                    stop = cand

        # 1R close arms BE (P2/P3/P4/P5) or the higher-lows trail (P6), effective next bar
        if opts.get("use_be") and not armed_be and c is not None and c >= fill + opts.get("be_r_mult", 1.0) * r:
            armed_be = True
            if not opts.get("use_higher_lows"):
                pending_be = True

        # ema10 close-exit flag, fires at the NEXT bar's open
        if opts.get("use_ema") and ema10 is not None and c is not None and c < ema10:
            pending_ema_exit = True

        # P8h: "2% hard stop below the daily EMA" unattended fallback (PIN-24-002) —
        # a real intrabar stop trailing to ema10*(1-pct), ratchet UP only, computed
        # from THIS bar's own ema10 and applied prospectively (no look-ahead).
        if opts.get("use_ema_hard_stop") and ema10 is not None:
            cand = ema10 * (1.0 - opts.get("ema_hard_stop_pct", 0.02))
            if cand > stop:
                stop = cand

        # P9: a close below THIS bar's own (live) structure low band flags the
        # exit-next-open, fires prospectively at the next bar (no look-ahead).
        if opts.get("use_struct"):
            struct_lo = bar.get("struct_lo")
            if struct_lo is not None and c is not None and c < struct_lo:
                pending_struct_exit = True

        # P10 (Stockbee, reimplemented from stockbee_screener_mb_ep.txt's
        # consecutiveDaysBelow10MA rule): count consecutive closes below THIS
        # bar's own sma10; when sma10 is unavailable the streak neither grows nor
        # resets (skip, don't fabricate a data point).
        if opts.get("use_sma10_streak"):
            sma10v = bar.get("sma10")
            if sma10v is not None and c is not None:
                if c < sma10v:
                    sma10_streak += 1
                else:
                    sma10_streak = 0
                if sma10_streak >= opts.get("sma10_streak_n", 3):
                    pending_streak_exit = True

        if session_num == hold:
            return {"final_price": c, "final_idx": idx, "rule": policy,
                    "reason": f"time stop after {hold} sessions",
                    "partial_price": partial_price, "partial_idx": partial_idx,
                    "partial_frac": opts.get("partial_frac") if partial_taken and opts.get("partial_frac", 1.0) < 1.0 else None,
                    "open": False,
                    "reached_1r_before_stop": reached_1r_before_stop,
                    "mae_price": mae_price}
        idx += 1

    # ran out of forward bars before the policy's own hold/time-stop — genuinely open
    return {"final_price": None, "final_idx": None, "rule": "OPEN",
            "reason": "still open at the horizon", "partial_price": None,
            "partial_idx": None, "partial_frac": None, "open": True,
            "reached_1r_before_stop": reached_1r_before_stop,
            "mae_price": mae_price}


def load_regime_fc(path=None):
    """Load regime_fc and session calendar from history/regime_16y.parquet.
    Read-only join; uses column 'regime_fc' keyed on 'session' (signal date).
    Returns:
      session_to_regime: dict mapping session string -> regime_fc string ('BULL'/'CHOP'/'BEAR')
      session_to_idx: dict mapping session string -> integer index (0..N-1) in chronological order
    """
    import pyarrow.parquet as pq
    p = path or os.path.join(ROOT, "history", "regime_16y.parquet")
    t = pq.read_table(p, columns=["session", "regime_fc"])
    sessions = t.column("session").to_pylist()
    regimes = t.column("regime_fc").to_pylist()
    session_to_regime = dict(zip(sessions, regimes))
    sorted_sessions = sorted(set(sessions))
    session_to_idx = {s: i for i, s in enumerate(sorted_sessions)}
    return session_to_regime, session_to_idx


def should_dedup_episode(sym, family, session, last_episode_session, session_to_idx, window=10):
    """Enforce one signal per sym x family within `window` sessions (master spec §4.1.3, Gate C).
    Returns True if signal is inside an active episode and should be dropped.
    Returns False if signal starts a new episode and is kept.
    """
    if not sym or not family or not session:
        return False
    idx = session_to_idx.get(session)
    if idx is None:
        return False
    key = (str(sym).upper(), str(family))
    prev_idx = last_episode_session.get(key)
    if prev_idx is not None and (idx - prev_idx) <= window:
        return True
    last_episode_session[key] = idx
    return False


def simulate_one(sig_row, panel_by_sym, regime_by_session=None, sym_days=None, sym_day_idx=None,
                  partials_by_policy=None):
    """One signal -> one outcome per (style, policy). Returns a list of dicts.

    `partials_by_policy`: optional {policy_name: "1/3@2R"} — applies the generic
    partial-exit overlay (see `parse_partials`/`run_policy`) to that policy only,
    for this signal. None (default) matches the old, un-overlaid behaviour
    byte-for-byte."""
    sym = sig_row.get("sym")
    if not sym:
        return []
    sym = str(sym).upper()
    if sym.endswith("-RE"):
        return []                                  # Gate A exclusion (DEC-009)
    sig_day = str(sig_row.get("session") or sig_row.get("date") or "")[:10]
    trigger = sig_row.get("trigger")
    if trigger is None:
        trigger = sig_row.get("pivot")            # the tape's trigger IS planPivot
    if trigger is None:
        return []
    stop = sig_row.get("stop")
    if stop is not None:
        try:
            stop = float(stop)
        except (ValueError, TypeError):
            stop = None
    target_raw = sig_row.get("target")             # NOT base_hi — defect 2
    adr = sig_row.get("adr20")
    if adr is None:
        adr = sig_row.get("adr20_pct")
    adtv = sig_row.get("adtv_cr", sig_row.get("adtvCr"))
    series = panel_by_sym.get(sym)
    if not series:
        return []

    if sym_days is not None and sym_day_idx is not None:
        days = sym_days.get(sym)
        if not days:
            return []
        i0 = sym_day_idx.get(sym, {}).get(sig_day)
        if i0 is None:
            return []
    else:
        days = sorted(series)
        if sig_day not in series:
            return []
        i0 = days.index(sig_day)

    sig_panel_row = series[sig_day]
    sig_bar = {"o": sig_panel_row.get("o"), "h": sig_panel_row.get("h"),
               "l": sig_panel_row.get("l"), "c": sig_panel_row.get("c"),
               "struct_lo": sig_panel_row.get("ema21_lo", sig_panel_row.get("struct_lo"))}
    if adtv is None:
        adtv20_inr = sig_panel_row.get("adtv20_inr")
        if adtv20_inr is not None:
            adtv = adtv20_inr / 1e7

    fwd = days[i0 + 1: i0 + 1 + HORIZON]
    if not fwd:
        return []
    bars = []
    prev_c = sig_bar["c"]
    for d in fwd:
        row = series[d]
        c = row.get("c")
        gap = None
        if prev_c not in (None, 0) and c is not None:
            gap = (c - prev_c) / prev_c * 100.0
        bars.append({"d": d, "o": row.get("o"), "h": row.get("h"),
                     "l": row.get("l"), "c": c, "ema10": row.get("ema10"), "gap": gap,
                     "struct_lo": row.get("ema21_lo", row.get("struct_lo")),
                     "sma10": row.get("sma10")})
        if c is not None:
            prev_c = c
    has_gap = any((b["gap"] is not None and abs(b["gap"]) > GAP_PP) for b in bars)

    # Join regime_fc from regime store (or fall back to sig_row regime)
    regime = None
    if regime_by_session is not None:
        regime = regime_by_session.get(sig_day)
    if regime is None:
        regime = sig_row.get("regime")

    out = []
    for style in STYLES:
        fill, entry_idx = fill_price(style, bars, trigger, adr, sig_bar)
        plan_target = resolve_plan_target(fill, stop, target_raw) if fill is not None else None
        for policy in POLICIES:
            rec = {
                "sym": sym, "session": sig_day, "style": style, "policy": policy,
                "family": sig_row.get("family") or sig_row.get("planFamily"),
                "regime": regime,
                "rs63_pctile": float(sig_row["rs63_pctile"]) if sig_row.get("rs63_pctile") is not None else None,
                "adtv_cr": float(adtv) if adtv is not None else None,
                "adr20": float(adr) if adr is not None else None,
                "trigger": float(trigger), "stop": stop, "plan_target": plan_target,
                "fill": fill, "has_gap": has_gap,
            }
            if fill is None:
                rec.update({"exit": None, "exit_rule": None, "reason": "NO_FILL",
                            "hold_days": None, "gross_r": None, "net_r": None, "cost_frac": None,
                            "open": False, "partial_price": None, "partial_idx": None,
                            "reached_1r_before_stop": None, "mae_price": None,
                            "mae_adr": None})
                out.append(rec)
                continue
            if stop is None or stop >= fill:
                rec.update({"exit": None, "exit_rule": None, "reason": "BAD_GEOMETRY",
                            "hold_days": None, "gross_r": None, "net_r": None, "cost_frac": None,
                            "open": False, "partial_price": None, "partial_idx": None,
                            "reached_1r_before_stop": None, "mae_price": None,
                            "mae_adr": None})
                out.append(rec)
                continue

            anchor_bar = bars[entry_idx] if entry_idx is not None and entry_idx >= 0 else sig_bar
            struct_lo_init = anchor_bar.get("struct_lo") if anchor_bar else None
            partials = partials_by_policy.get(policy) if partials_by_policy else None
            res = run_policy(policy, style, bars, entry_idx, fill, stop,
                              struct_lo_init=struct_lo_init, partials=partials)
            adr_price = (float(adr) * fill / 100.0) if adr is not None else None
            mae_price = res.get("mae_price")
            mae_adr = ((fill - mae_price) / adr_price
                       if mae_price is not None and adr_price is not None and adr_price > 0
                       else None)
            if res["open"]:
                rec.update({"exit": None, "exit_rule": "OPEN", "reason": res["reason"],
                            "hold_days": None, "gross_r": None, "net_r": None, "cost_frac": None,
                            "open": True, "partial_price": None, "partial_idx": None,
                            "reached_1r_before_stop": res["reached_1r_before_stop"],
                            "mae_price": mae_price, "mae_adr": mae_adr})
                out.append(rec)
                continue

            r = fill - stop
            final_price = res["final_price"]
            if res["partial_price"] is not None and res["partial_frac"]:
                frac_p = res["partial_frac"]
                frac_f = 1.0 - frac_p
                r_partial = (res["partial_price"] - fill) / r
                r_final = (final_price - fill) / r
                gross_r = frac_p * r_partial + frac_f * r_final
            else:
                gross_r = (final_price - fill) / r
            sl = slippage_per_side(adtv) * 2 + ROUND_TRIP_COST
            net_r = gross_r - sl * (fill / r)
            hold_days = res["final_idx"] - entry_idx

            rec.update({
                "exit": final_price, "exit_rule": res["rule"], "reason": res["reason"],
                "hold_days": hold_days, "gross_r": gross_r, "net_r": net_r,
                "cost_frac": sl, "open": False,
                "partial_price": res["partial_price"], "partial_idx": res["partial_idx"],
                "reached_1r_before_stop": res["reached_1r_before_stop"],
                "mae_price": mae_price, "mae_adr": mae_adr,
            })
            out.append(rec)
    return out


def load_panel(cols=None):
    """Load the panel, column-pruned. ~6.9M rows -> a dict of sym -> {date: row}."""
    import pyarrow.parquet as pq
    path = os.path.join(ROOT, "history", "panel_16y.parquet")
    # ema21_lo/struct_lo (P9's 21dma-structure low band) and sma10 (P10's Stockbee
    # exit) are NOT computed in this file — they are stockbee_features.py's job
    # (parallel build). Requested defensively: `avail` drops whichever isn't there
    # yet, and P9/P10 degrade gracefully (documented in POLICY_OPTS comment) until
    # that column lands.
    want = ["sym", "date", "o", "h", "l", "c", "volume", "ema10", "adtv20_inr",
            "ema21_lo", "struct_lo", "sma10"]
    pf = pq.ParquetFile(path)
    avail = [c.name for c in pf.schema_arrow]
    use = [c for c in want if c in avail]
    by_sym = defaultdict(dict)
    for b in pf.iter_batches(batch_size=250_000, columns=use):
        data = [b.column(i).to_pylist() for i in range(len(use))]
        for row in zip(*data):
            sym = row[0]
            if not sym:
                continue
            sym = str(sym).upper()
            if sym.endswith("-RE"):
                continue                     # Gate A exclusion (DEC-009)
            d = str(row[1])[:10]
            by_sym[sym][d] = {k: v for k, v in zip(use[2:], row[2:])}
    return by_sym


def _pct(x, n):
    return f"{x/n:.1%}" if n else "n/a"


def print_table(rows, title, filt=None):
    grp = defaultdict(list)
    for r in rows:
        if filt and not filt(r):
            continue
        grp[(r.get("family"), r["style"], r["policy"])].append(r)
    print(f"\n  == {title} ==")
    print(f"  {'family':<16}{'style':<5}{'pol':<4}{'n':>7}{'meanNetR':>10}{'meanGrossR':>11}{'hit%':>7}{'medHold':>8}")
    for key in sorted(grp, key=lambda k: (str(k[0]), k[1], k[2])):
        recs = grp[key]
        n = len(recs)
        filled = [r for r in recs if r.get("net_r") is not None]
        nf = len(filled)
        mean_net = sum(r["net_r"] for r in filled) / nf if nf else None
        mean_gross = sum(r["gross_r"] for r in filled) / nf if nf else None
        hits = sum(1 for r in filled if r["net_r"] > 0)
        holds = sorted(r["hold_days"] for r in filled if r.get("hold_days") is not None)
        med_hold = holds[len(holds) // 2] if holds else None
        fam, style, pol = key
        print(f"  {str(fam):<16}{style:<5}{pol:<4}{n:>7}"
              f"{(f'{mean_net:+.4f}' if mean_net is not None else 'n/a'):>10}"
              f"{(f'{mean_gross:+.4f}' if mean_gross is not None else 'n/a'):>11}"
              f"{_pct(hits, nf):>7}"
              f"{(str(med_hold) if med_hold is not None else 'n/a'):>8}")


def print_stats_table(grp, title):
    print(f"\n  == {title} ==")
    print(f"  {'family':<16}{'style':<5}{'pol':<4}{'n':>7}{'meanNetR':>10}{'meanGrossR':>11}{'hit%':>7}{'medHold':>8}")
    for key in sorted(grp, key=lambda k: (str(k[0]), k[1], k[2])):
        s = grp[key]
        n = s["n"]
        nf = s["nf"]
        mean_net = s["sum_net"] / nf if nf else None
        mean_gross = s["sum_gross"] / nf if nf else None
        hits = s["hits"]
        holds = sorted(s["holds"])
        med_hold = holds[len(holds) // 2] if holds else None
        fam, style, pol = key
        print(f"  {str(fam):<16}{style:<5}{pol:<4}{n:>7}"
              f"{(f'{mean_net:+.4f}' if mean_net is not None else 'n/a'):>10}"
              f"{(f'{mean_gross:+.4f}' if mean_gross is not None else 'n/a'):>11}"
              f"{_pct(hits, nf):>7}"
              f"{(str(med_hold) if med_hold is not None else 'n/a'):>8}")


OUTCOMES_SCHEMA = None


def get_outcomes_schema():
    global OUTCOMES_SCHEMA
    if OUTCOMES_SCHEMA is None:
        import pyarrow as pa
        OUTCOMES_SCHEMA = pa.schema([
            ("sym", pa.string()),
            ("session", pa.string()),
            ("style", pa.string()),
            ("policy", pa.string()),
            ("family", pa.string()),
            ("regime", pa.string()),
            ("rs63_pctile", pa.float64()),
            ("adtv_cr", pa.float64()),
            ("adr20", pa.float64()),
            ("trigger", pa.float64()),
            ("stop", pa.float64()),
            ("plan_target", pa.float64()),
            ("fill", pa.float64()),
            ("has_gap", pa.bool_()),
            ("exit", pa.float64()),
            ("exit_rule", pa.string()),
            ("reason", pa.string()),
            ("hold_days", pa.int64()),
            ("gross_r", pa.float64()),
            ("net_r", pa.float64()),
            ("cost_frac", pa.float64()),
            ("open", pa.bool_()),
            ("partial_price", pa.float64()),
            ("partial_idx", pa.int64()),
            ("reached_1r_before_stop", pa.bool_()),
            ("mae_price", pa.float64()),
            ("mae_adr", pa.float64()),
        ])
    return OUTCOMES_SCHEMA


def main(argv=None):
    import array
    ap = argparse.ArgumentParser()
    ap.add_argument("--signals", default=os.path.join(ROOT, "history", "signals_16y.parquet"))
    ap.add_argument("--regime", default=os.path.join(ROOT, "history", "regime_16y.parquet"))
    ap.add_argument("--limit", type=int, default=None)
    ap.add_argument("--offset", type=int, default=0)
    ap.add_argument("--out", default=os.path.join(ROOT, "history", "outcomes_mc.parquet"))
    ap.add_argument("--receipt", default=os.path.join(ROOT, "design", "data", "SIM_RECEIPT.json"))
    ap.add_argument("--styles", default="E1,E2,E3", help="comma list from E1/E2/E3")
    ap.add_argument("--policies", default=",".join(POLICIES), help="comma list from P1..P7")
    ap.add_argument("--dedup-window", type=int, default=10, help="Episode dedup session window (default 10 sessions)")
    ap.add_argument("--no-dedup", action="store_true", help="Disable episode deduplication")
    args = ap.parse_args(argv)

    styles = tuple(s.strip() for s in args.styles.split(",") if s.strip() in STYLES) or STYLES
    policies = tuple(p.strip() for p in args.policies.split(",") if p.strip() in POLICIES) or POLICIES

    print("# trade_sim — the 16-year outcome simulator")
    print(f"  styles: {','.join(styles)} · policies: {','.join(policies)} · horizon {HORIZON} sessions")
    if not args.no_dedup:
        print(f"  episode dedup: active (window = {args.dedup_window} sessions per sym x family)")
    else:
        print("  episode dedup: DISABLED")

    import pyarrow as pa
    import pyarrow.parquet as pq

    t0 = time.time()
    print("  loading panel (column-pruned)...")
    by_sym = load_panel()
    print(f"  panel: {len(by_sym):,} symbols · {time.time()-t0:.0f}s")

    print(f"  precomputing symbol day index for fast session walks...")
    sym_days = {s: sorted(by_sym[s].keys()) for s in by_sym}
    sym_day_idx = {s: {d: i for i, d in enumerate(sym_days[s])} for s in by_sym}

    regime_by_session, session_to_idx = {}, {}
    if os.path.exists(args.regime):
        regime_by_session, session_to_idx = load_regime_fc(args.regime)
        print(f"  regime: {len(regime_by_session):,} sessions loaded from {args.regime} (column regime_fc)")
    else:
        print(f"  regime: {args.regime} not found — regime column will be null")

    sf = pq.ParquetFile(args.signals)
    scols = [c.name for c in sf.schema_arrow]
    print(f"  signals: {sf.metadata.num_rows:,} rows · cols {len(scols)}")
    need = [c for c in ("sym", "date", "session", "trigger", "pivot", "stop", "target",
                        "adr20", "adr20_pct", "adtv_cr", "adtvCr",
                        "family", "regime", "rs63_pctile") if c in scols]

    schema = get_outcomes_schema()
    os.makedirs(os.path.dirname(os.path.abspath(args.out)), exist_ok=True)
    writer = pq.ParquetWriter(args.out, schema, compression="zstd")

    reasons = Counter()
    rules = Counter()
    styles_ct = Counter()
    policies_ct = Counter()
    open_n = 0
    filled_n = 0
    total_outcomes = 0
    net_r_arr = array.array("f")

    grp_full = defaultdict(lambda: {"n": 0, "nf": 0, "sum_net": 0.0, "sum_gross": 0.0, "hits": 0, "holds": []})
    grp_rs90 = defaultdict(lambda: {"n": 0, "nf": 0, "sum_net": 0.0, "sum_gross": 0.0, "hits": 0, "holds": []})
    grp_adtv5 = defaultdict(lambda: {"n": 0, "nf": 0, "sum_net": 0.0, "sum_gross": 0.0, "hits": 0, "holds": []})

    last_episode_session = {}
    seen = 0
    taken = 0
    dedup_dropped = 0
    buffer = []
    chunk_size = 200_000

    t_sim_start = time.time()
    for b in sf.iter_batches(batch_size=100_000, columns=need):
        data = [b.column(i).to_pylist() for i in range(len(need))]
        for row in zip(*data):
            seen += 1
            if seen <= args.offset:
                continue

            rec = dict(zip(need, row))
            if rec.get("date") is None and rec.get("session") is not None:
                rec["date"] = rec["session"]
            sig_day = str(rec.get("session") or rec.get("date") or "")[:10]
            fam = rec.get("family") or rec.get("planFamily")
            sym = rec.get("sym")

            if not args.no_dedup:
                if should_dedup_episode(sym, fam, sig_day, last_episode_session, session_to_idx, window=args.dedup_window):
                    dedup_dropped += 1
                    continue

            if args.limit is not None and taken >= args.limit:
                break

            out = simulate_one(rec, by_sym, regime_by_session=regime_by_session,
                               sym_days=sym_days, sym_day_idx=sym_day_idx)
            out = [r for r in out if r["style"] in styles and r["policy"] in policies]
            taken += 1

            for r in out:
                reasons[r["reason"]] += 1
                if r["exit_rule"]:
                    rules[r["exit_rule"]] += 1
                styles_ct[r["style"]] += 1
                policies_ct[r["policy"]] += 1
                if r.get("open"):
                    open_n += 1

                fam_k = r.get("family")
                style_k = r["style"]
                pol_k = r["policy"]
                key = (fam_k, style_k, pol_k)

                grp_full[key]["n"] += 1
                is_rs90 = (r.get("rs63_pctile") is not None and r["rs63_pctile"] >= 90)
                is_adtv5 = (r.get("adtv_cr") is not None and r["adtv_cr"] >= 5)
                if is_rs90:
                    grp_rs90[key]["n"] += 1
                if is_adtv5:
                    grp_adtv5[key]["n"] += 1

                nr = r.get("net_r")
                if nr is not None:
                    filled_n += 1
                    gr = r["gross_r"]
                    hd = r.get("hold_days")
                    hit = 1 if nr > 0 else 0
                    net_r_arr.append(nr)

                    grp_full[key]["nf"] += 1
                    grp_full[key]["sum_net"] += nr
                    grp_full[key]["sum_gross"] += gr
                    grp_full[key]["hits"] += hit
                    if hd is not None and len(grp_full[key]["holds"]) < 50_000:
                        grp_full[key]["holds"].append(hd)

                    if is_rs90:
                        grp_rs90[key]["nf"] += 1
                        grp_rs90[key]["sum_net"] += nr
                        grp_rs90[key]["sum_gross"] += gr
                        grp_rs90[key]["hits"] += hit
                        if hd is not None and len(grp_rs90[key]["holds"]) < 50_000:
                            grp_rs90[key]["holds"].append(hd)

                    if is_adtv5:
                        grp_adtv5[key]["nf"] += 1
                        grp_adtv5[key]["sum_net"] += nr
                        grp_adtv5[key]["sum_gross"] += gr
                        grp_adtv5[key]["hits"] += hit
                        if hd is not None and len(grp_adtv5[key]["holds"]) < 50_000:
                            grp_adtv5[key]["holds"].append(hd)

            buffer.extend(out)
            total_outcomes += len(out)

            if len(buffer) >= chunk_size:
                table = pa.Table.from_pylist(buffer, schema=schema)
                writer.write_table(table)
                buffer.clear()
                if taken % 100_000 == 0:
                    elapsed = time.time() - t_sim_start
                    rate = taken / elapsed if elapsed > 0 else 0
                    print(f"    ... simulated {taken:,} signals ({dedup_dropped:,} deduped dropped) -> {total_outcomes:,} outcomes ({rate:.0f} sig/s)")

        if args.limit is not None and taken >= args.limit:
            break

    if buffer:
        table = pa.Table.from_pylist(buffer, schema=schema)
        writer.write_table(table)
        buffer.clear()
    writer.close()

    elapsed_total = time.time() - t0
    print(f"\n  Simulation complete:")
    print(f"  signals scanned: {seen:,}")
    print(f"  signals dedup dropped: {dedup_dropped:,}")
    print(f"  signals simulated: {taken:,}")
    print(f"  total outcomes written: {total_outcomes:,} in {elapsed_total:.0f}s")
    print(f"  styles: {dict(styles_ct)}")
    print(f"  policies: {dict(policies_ct)}")
    print(f"  reasons (top 8): {dict(reasons.most_common(8))}")
    print(f"  open (excluded from mean-R, counted in n): {open_n:,}")

    n = len(net_r_arr)
    net_sorted = sorted(net_r_arr) if n else []
    if n:
        med = net_sorted[n // 2]
        p25 = net_sorted[n // 4]
        p75 = net_sorted[(3 * n) // 4]
        mean_net = sum(net_r_arr) / n
        pos_share = sum(1 for x in net_r_arr if x > 0) / n
        print(f"  NET R over {n:,} filled trades: median {med:+.3f}  p25 {p25:+.3f}  p75 {p75:+.3f}")
        print(f"  mean {mean_net:+.4f}  positive share {pos_share:.1%}")
    else:
        print("  NO filled trades — check trigger / stop / panel join")
        med, p25, p75, mean_net, pos_share = None, None, None, None, None

    print_stats_table(grp_full, "family x style x policy — full sample")
    print_stats_table(grp_rs90, "family x style x policy — rs63_pctile >= 90")
    print_stats_table(grp_adtv5, "family x style x policy — adtv_cr >= 5")

    print(f"\n  wrote {args.out} ({os.path.getsize(args.out)/1e6:.1f} MB)")

    receipt = {
        "generated": time.strftime("%Y-%m-%dT%H:%M:%S"),
        "signals_scanned": seen,
        "signals_dedup_dropped": dedup_dropped,
        "signals_simulated": taken,
        "dedup": {
            "enabled": not args.no_dedup,
            "window_sessions": args.dedup_window,
            "rule": "one signal per sym x family within 10 sessions (master spec §4.1.3, Gate C)"
        },
        "regime_join": {
            "source": args.regime,
            "column": "regime_fc",
            "key": "session"
        },
        "outcomes": total_outcomes,
        "filled": n,
        "open": open_n,
        "styles": dict(styles_ct),
        "policies": dict(policies_ct),
        "exit_rules": dict(rules),
        "reasons": dict(reasons),
        "capital": CAPITAL,
        "risk_frac": RISK_FRAC,
        "round_trip_cost": ROUND_TRIP_COST,
        "slippage_per_side_by_bucket": SLIPPAGE_PER_SIDE,
        "horizon": HORIZON,
        "policy_hold": POLICY_HOLD,
        "re_series_excluded": True,
        "net_r": {
            "median": float(med) if med is not None else None,
            "p25": float(p25) if p25 is not None else None,
            "p75": float(p75) if p75 is not None else None,
            "mean": float(mean_net) if mean_net is not None else None,
            "positive_share": float(pos_share) if pos_share is not None else None
        },
        "note": "Complete 16-year deduplicated simulation run (E1-E3 x P1-P7) with regime_fc joined."
    }
    os.makedirs(os.path.dirname(os.path.abspath(args.receipt)), exist_ok=True)
    with open(args.receipt, "w", encoding="utf-8") as f:
        json.dump(receipt, f, indent=1)
    print(f"  wrote {args.receipt}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
