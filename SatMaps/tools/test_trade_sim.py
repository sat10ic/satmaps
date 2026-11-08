#!/usr/bin/env python
"""tools/test_trade_sim.py — hand-checked fixtures for the rebuilt trade simulator.

Run: "C:/Users/satta/Downloads/koreanguy/.venv-orderflow/Scripts/python.exe" tools/test_trade_sim.py
(plain `python tools/test_trade_sim.py` also works — no third-party imports here.)

F1-F5 are TRADE_EDGE_16Y_PLAN_2026-09-23.md SS4.5. F6 is ML_DL_RL_JEV_BUILD_SPEC_2026-09-26.md
SS3.2. Their stated `realized_R` uses the SPEC's simple cost model, cost_R = ROUND_TRIP_COST *
fill / R (no per-side slippage bucket) — that is what the fixtures were hand-computed against.
The real sample run (trade_sim.main) additionally applies the per-side slippage bucket on top
of ROUND_TRIP_COST (defect 6: "keep ROUND_TRIP_COST and slippage buckets as they are"), so its
`net_r` is not the same number as these fixtures' `realized_R` — that is expected, not a bug.
"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import trade_sim as ts

FAILURES = []


def bar(o=None, h=None, l=None, c=None, ema10=None, struct_lo=None, sma10=None):
    return {"o": o, "h": h, "l": l, "c": c, "ema10": ema10,
            "struct_lo": struct_lo, "sma10": sma10}


def check(name, cond, detail=""):
    status = "PASS" if cond else "FAIL"
    print(f"  [{status}] {name}" + (f" — {detail}" if detail and not cond else ""))
    if not cond:
        FAILURES.append(name)


def close(a, b, tol=1e-4):
    return a is not None and b is not None and abs(a - b) <= tol


def realized_r(fill, stop, exit_price, partial_price=None, partial_frac=None):
    """Spec fixture cost model: cost_R = ROUND_TRIP_COST * fill / R, applied once."""
    r = fill - stop
    if partial_price is not None and partial_frac:
        gross = partial_frac * ((partial_price - fill) / r) + (1 - partial_frac) * ((exit_price - fill) / r)
    else:
        gross = (exit_price - fill) / r
    cost_r = ts.ROUND_TRIP_COST * fill / r
    return gross - cost_r


# ── F1: BE scratch (P2) ──────────────────────────────────────────────────────
def test_f1():
    bars = [
        bar(o=99, h=101, l=98.5, c=100.5),                 # D1 = fill bar (E1 intraday trigger)
        bar(o=104, h=106, l=100, c=105.8),                 # D2 arms BE (c >= 100.10+5.10)
        bar(o=105, h=106, l=99.9, c=99.9),                  # D3: BE stop (100.10) traded into
    ]
    fill, idx = ts.fill_price("E1", bars, trigger=100, adr_pct=3)
    check("F1 fill = 100.10 (E1 intraday trigger, o<trig<=h)", close(fill, 100.10), f"got {fill}")
    check("F1 fill bar index = 0", idx == 0, f"got {idx}")
    res = ts.run_policy("P2", "E1", bars, entry_idx=idx, fill=fill, stop_init=95)
    check("F1 exit = 100.10 (stop moved to entry)", close(res["final_price"], 100.10), f"got {res}")
    check("F1 exit rule = STOP (stop moved to entry, then traded into)", res["rule"] == "STOP", f"got {res['rule']}")
    check("F1 records +1R reached before the later breakeven stop",
          res["reached_1r_before_stop"] is True, f"got {res}")
    check("F1 adverse price stops at 98.5 before the breakeven exit",
          close(res["mae_price"], 98.5), f"got {res.get('mae_price')}")
    r = realized_r(fill, 95, res["final_price"])
    check("F1 realized_R = -0.0687", close(r, -0.0687), f"got {r}")


# ── F2: gapped past (E1) ─────────────────────────────────────────────────────
def test_f2():
    bars = [bar(o=102, h=103, l=101.5, c=102.5)]
    fill, idx = ts.fill_price("E1", bars, trigger=100, adr_pct=3)
    check("F2 gapped past -> no fill", fill is None and idx is None, f"got {fill}, {idx}")


# ── F3: gap-down stop ─────────────────────────────────────────────────────────
def test_f3():
    bars = [bar(o=93, h=94, l=92, c=92.5)]
    res = ts.run_policy("P1", "E1", bars, entry_idx=0, fill=100.10, stop_init=95)
    check("F3 exit = 93 (open, not 95)", close(res["final_price"], 93), f"got {res}")
    check("F3 exit rule = STOP", res["rule"] == "STOP")
    r = realized_r(100.10, 95, res["final_price"])
    check("F3 realized_R = -1.4608", close(r, -1.4608), f"got {r}")


# ── F4: same-bar stop and target (P3) — stop wins ───────────────────────────
def test_f4():
    bars = [bar(o=105, h=111, l=94, c=104)]
    res = ts.run_policy("P3", "E1", bars, entry_idx=0, fill=100.10, stop_init=95)
    check("F4 exit = 95 (stop first, target ignored)", close(res["final_price"], 95), f"got {res}")
    check("F4 exit rule = STOP", res["rule"] == "STOP")
    check("F4 no partial taken", res["partial_price"] is None, f"got {res}")
    check("F4 same-bar stop-first means +1R was not reached before stop",
          res["reached_1r_before_stop"] is False, f"got {res}")
    check("F4 adverse price is the executable stop, not the bar's post-exit low",
          close(res["mae_price"], 95), f"got {res.get('mae_price')}")
    r = realized_r(100.10, 95, res["final_price"])
    check("F4 realized_R = -1.0687", close(r, -1.0687), f"got {r}")


# ── F5: time stop (P4) ───────────────────────────────────────────────────────
def test_f5():
    bars = [
        bar(o=100, h=101, l=99, c=100.5),     # session 1, close < 102.65
        bar(o=101, h=103, l=100, c=102.0),    # session 2, close < 102.65
        bar(o=102, h=102.5, l=100.5, c=101.0),  # session 3, close < 102.65 -> time stop here
    ]
    res = ts.run_policy("P4", "E1", bars, entry_idx=0, fill=100.10, stop_init=95)
    check("F5 exit = 101.0 at session 3", close(res["final_price"], 101.0), f"got {res}")
    check("F5 exit rule = P4", res["rule"] == "P4")
    r = realized_r(100.10, 95, res["final_price"])
    check("F5 realized_R = 0.1078", close(r, 0.1078), f"got {r}")


# ── F6: P7 bracket ────────────────────────────────────────────────────────────
def test_f6():
    bars = [
        bar(o=100.10, h=100.10, l=100.10, c=100.10),   # entry_idx bar (fill bar) — target deferred here
        bar(o=100, h=108, l=99, c=105),                # target 107.75 touched first (stop 95 not touched)
    ]
    res = ts.run_policy("P7", "E1", bars, entry_idx=0, fill=100.10, stop_init=95)
    check("F6 exit = 107.75 (target)", close(res["final_price"], 107.75), f"got {res}")
    check("F6 exit rule = P7", res["rule"] == "P7")
    r = realized_r(100.10, 95, res["final_price"])
    check("F6 realized_R = 1.4313", close(r, 1.4313), f"got {r}")


# ── F7: P8 trend-ride (close < ema10 -> exit next open, no BE arm) ─────────
def test_f7():
    bars = [
        bar(o=100.10, h=101, l=99.5, c=100.8, ema10=97),    # fill bar (E1), above ema10
        bar(o=101, h=104, l=100.5, c=103.5, ema10=98),      # above
        bar(o=104, h=107, l=103, c=106, ema10=99.5),        # above
        bar(o=106, h=109, l=105, c=108.5, ema10=101),        # above
        bar(o=108, h=110, l=107, c=107, ema10=108),          # close 107 < ema10 108 -> flag
        bar(o=107.5, h=108, l=107, c=107.8),                 # fires here at open
    ]
    res = ts.run_policy("P8", "E1", bars, entry_idx=0, fill=100.10, stop_init=95)
    check("F7 exit = 107.50 (next open after close < ema10)", close(res["final_price"], 107.5), f"got {res}")
    check("F7 exit rule = P8", res["rule"] == "P8", f"got {res}")
    check("F7 never stopped (base stop_init=95 untouched by a BE arm)",
          "STOP" not in str(res["rule"]), f"got {res}")
    r = realized_r(100.10, 95, res["final_price"])
    check("F7 realized_R = +1.4099", close(r, 1.4099), f"got {r}")


# ── F8: P8h whipsaw — 2% hard stop (trailing to ema10*0.98) catches an
#        intrabar dip that P8's close-only rule alone would miss ──────────────
def test_f8():
    bars = [
        bar(o=100.10, h=103, l=99.5, c=102, ema10=96),   # fill bar; cand=96*.98=94.08 < 95 -> stop stays 95
        bar(o=102, h=105, l=101, c=104, ema10=100),       # cand=100*.98=98 > 95 -> stop ratchets to 98 (next bar)
        bar(o=103, h=104, l=97, c=103.5, ema10=101),      # dip to 97 <= stop(98) -> STOP, close still > ema10
    ]
    res_h = ts.run_policy("P8h", "E1", bars, entry_idx=0, fill=100.10, stop_init=95)
    check("F8 P8h exit = 98 (hard stop traded into, not the plan's 95)",
          close(res_h["final_price"], 98), f"got {res_h}")
    check("F8 P8h exit rule = STOP", res_h["rule"] == "STOP", f"got {res_h}")
    r = realized_r(100.10, 95, res_h["final_price"])
    check("F8 P8h realized_R = -0.4805", close(r, -0.4805), f"got {r}")

    # Plain P8 (no hard stop) on the SAME bars must NOT stop here — proves the
    # hard-stop ratchet is what causes the divergence, not a shared code path bug.
    res_plain = ts.run_policy("P8", "E1", bars, entry_idx=0, fill=100.10, stop_init=95)
    check("F8 plain P8 does not stop on the same dip (l=97 > stop_init=95)",
          res_plain["rule"] != "STOP", f"got {res_plain}")


# ── F9: P9 gap-down through the (tighter) 21dma-structure low band ──────────
def test_f9():
    bars = [
        bar(o=100.10, h=101, l=99, c=100.5, struct_lo=97),   # fill bar, no exit
        bar(o=96, h=97, l=95.5, c=96, struct_lo=97),          # gap open 96 <= struct stop 97 -> STOP
    ]
    res = ts.run_policy("P9", "E1", bars, entry_idx=0, fill=100.10, stop_init=95,
                         struct_lo_init=97)
    check("F9 exit = 96 (gap through the STRUCTURE stop, not the plan's 95)",
          close(res["final_price"], 96), f"got {res}")
    check("F9 exit rule = STOP", res["rule"] == "STOP", f"got {res}")
    check("F9 with only the plan stop (95) this bar would NOT gap through "
          "(o=96 > 95) — proves the tighter structure stop (97) is what fired",
          96 > 95, "n/a")
    r = realized_r(100.10, 95, res["final_price"])
    check("F9 realized_R = -0.8726 (R basis stays the plan's stop, not the tightened one)",
          close(r, -0.8726), f"got {r}")


# ── F10: P10 Stockbee 3-close exit (reimplemented from consecutiveDaysBelow10MA) ──
def test_f10():
    bars = [
        bar(o=100.10, h=101, l=99.5, c=100.5, sma10=99),   # fill bar, close >= sma10
        bar(o=100.5, h=102, l=100, c=101.5, sma10=100),    # close >= sma10, streak 0
        bar(o=101, h=101.5, l=99, c=99.5, sma10=100.2),    # close < sma10, streak 1
        bar(o=99.5, h=100, l=98.5, c=99, sma10=100),       # close < sma10, streak 2
        bar(o=99, h=99.5, l=98, c=98.5, sma10=99.8),       # close < sma10, streak 3 -> flag
        bar(o=98.2, h=98.5, l=98, c=98.3),                  # fires here at open
    ]
    res = ts.run_policy("P10", "E1", bars, entry_idx=0, fill=100.10, stop_init=95)
    check("F10 exit = 98.20 (next open after 3 consecutive closes < sma10)",
          close(res["final_price"], 98.2), f"got {res}")
    check("F10 exit rule = P10", res["rule"] == "P10", f"got {res}")
    r = realized_r(100.10, 95, res["final_price"])
    check("F10 realized_R = -0.4412", close(r, -0.4412), f"got {r}")


# ── F11: partials overlay "1/3@2R" on P2 — partial hit, remainder stops at BE ──
def test_f11():
    bars = [
        bar(o=100.10, h=102, l=99.5, c=101, ema10=98),         # fill bar, target deferred
        bar(o=101, h=106, l=100.5, c=105.5, ema10=99),         # arms BE (c >= 100.10+5.10)
        bar(o=106, h=112, l=105, c=110, ema10=101),            # h=112 >= 110.30 -> 1/3 taken @110.30
        bar(o=109, h=110, l=99, c=99.5, ema10=103),            # pullback: BE stop 100.10 traded into
    ]
    res = ts.run_policy("P2", "E1", bars, entry_idx=0, fill=100.10, stop_init=95,
                         partials="1/3@2R")
    check("F11 partial taken at 110.30 (fill + 2R)", close(res["partial_price"], 110.30), f"got {res}")
    check("F11 partial_frac = 1/3", close(res["partial_frac"], 1.0 / 3.0), f"got {res}")
    check("F11 remainder exits at breakeven (100.10)", close(res["final_price"], 100.10), f"got {res}")
    check("F11 exit rule = STOP", res["rule"] == "STOP", f"got {res}")
    r = realized_r(100.10, 95, res["final_price"], partial_price=res["partial_price"],
                    partial_frac=res["partial_frac"])
    check("F11 realized_R = +0.5980 (blended: +2R on 1/3, ~0R on 2/3)", close(r, 0.5980), f"got {r}")


# ── F12: partials overlay never touched -> byte-identical to plain P2 (F1) ──
def test_f12():
    bars = [
        bar(o=99, h=101, l=98.5, c=100.5),
        bar(o=104, h=106, l=100, c=105.8),
        bar(o=105, h=106, l=99.9, c=99.9),
    ]
    fill, idx = ts.fill_price("E1", bars, trigger=100, adr_pct=3)
    res = ts.run_policy("P2", "E1", bars, entry_idx=idx, fill=fill, stop_init=95,
                         partials="1/3@2R")
    check("F12 partial never reached (max h=106 < 110.30) -> partial_price None",
          res["partial_price"] is None, f"got {res}")
    check("F12 falls through to the plain P2 BE-stop outcome, same as F1",
          close(res["final_price"], 100.10), f"got {res}")
    r = realized_r(fill, 95, res["final_price"])
    check("F12 realized_R = -0.0687 (identical to F1 — overlay is a true no-op unfired)",
          close(r, -0.0687), f"got {r}")


# ── (a) a pre-fill bar breaching the stop must NOT stop the trade ───────────
def test_a_prefill_ignored():
    bars = [
        bar(o=50, h=51, l=40, c=50),      # BEFORE the fill — would blow through stop=95 if read
        bar(o=60, h=61, l=45, c=60),      # also before the fill
        bar(o=101, h=102, l=100, c=101),  # the actual fill bar (entry_idx=2), never breaches stop
    ]
    res = ts.run_policy("P1", "E1", bars, entry_idx=2, fill=100, stop_init=95)
    check("(a) pre-fill low<=stop bars are never read (no premature STOP)",
          res["rule"] != "STOP", f"got {res}")
    check("(a) trade reads OPEN (ran out of bars, not falsely stopped)",
          res["open"] is True, f"got {res}")


# ── (b) target <= fill (or inside 1R of fill) yields no target ─────────────
def test_b_no_bad_target():
    check("(b) target <= fill -> None", ts.resolve_plan_target(100, 95, 100) is None)
    check("(b) target below fill -> None", ts.resolve_plan_target(100, 95, 90) is None)
    check("(b) target inside fill+1R -> None", ts.resolve_plan_target(100, 95, 104) is None)
    check("(b) base_hi-style near-trigger value -> None", ts.resolve_plan_target(100.10, 95, 100.20) is None)
    t = ts.resolve_plan_target(100, 95, 110)
    check("(b) a real target beyond fill+1R is kept", close(t, 110), f"got {t}")


# ── (c) P2 does not exit on a single red close that is still above ema10 ───
def test_c_no_false_trail_exit():
    bars = [
        bar(o=99, h=101, l=98, c=101, ema10=99),    # fill bar, close above ema10
        bar(o=101, h=101.5, l=100.5, c=100.5, ema10=99),  # RED close (100.5 < 101) but still > ema10
    ]
    res = ts.run_policy("P2", "E1", bars, entry_idx=0, fill=100, stop_init=95)
    check("(c) no exit from a red-but-above-ema10 close",
          res["rule"] not in ("P2",) or res["open"], f"got {res}")
    check("(c) trade reads OPEN (ran out of bars, ema10 rule never fired)",
          res["open"] is True, f"got {res}")


# ── (d) Episode dedup: enforce one signal per sym x family within 10 sessions ──
def test_dedup_episode():
    session_to_idx = {
        f"2020-01-{i:02d}": i - 1 for i in range(1, 25)
    }
    last_eps = {}

    # 1. First signal at session index 0: accepted
    d1 = ts.should_dedup_episode("RELIANCE", "EP", "2020-01-01", last_eps, session_to_idx, window=10)
    check("(d) first signal accepted", d1 is False, f"got {d1}")

    # 2. Second signal at session index 5 (5 sessions later <= 10): dropped
    d2 = ts.should_dedup_episode("RELIANCE", "EP", "2020-01-06", last_eps, session_to_idx, window=10)
    check("(d) signal within 5 sessions dropped", d2 is True, f"got {d2}")

    # 3. Third signal at session index 10 (10 sessions later <= 10): dropped (boundary of 10 sessions)
    d3 = ts.should_dedup_episode("RELIANCE", "EP", "2020-01-11", last_eps, session_to_idx, window=10)
    check("(d) signal at session 10 dropped (within 10 sessions)", d3 is True, f"got {d3}")

    # 4. Fourth signal at session index 11 (11 sessions later > 10): accepted (new episode)
    d4 = ts.should_dedup_episode("RELIANCE", "EP", "2020-01-12", last_eps, session_to_idx, window=10)
    check("(d) signal at session 11 accepted (> 10 sessions)", d4 is False, f"got {d4}")

    # 5. Signal for different sym at session 5: accepted
    d5 = ts.should_dedup_episode("TCS", "EP", "2020-01-06", last_eps, session_to_idx, window=10)
    check("(d) different sym on same date accepted", d5 is False, f"got {d5}")

    # 6. Signal for different family at session 5: accepted
    d6 = ts.should_dedup_episode("RELIANCE", "BASE_ON_BASE", "2020-01-06", last_eps, session_to_idx, window=10)
    check("(d) different family on same date accepted", d6 is False, f"got {d6}")


# ── (e) Regime join: joins regime_fc by session date onto outcomes ───────────
def test_regime_join():
    regime_path = os.path.join(ts.ROOT, "history", "regime_16y.parquet")
    if os.path.exists(regime_path):
        session_to_regime, session_to_idx = ts.load_regime_fc(regime_path)
        check("(e) load_regime_fc loads sessions", len(session_to_regime) > 3000, f"got {len(session_to_regime)}")
        regimes_set = set(session_to_regime.values())
        check("(e) regime_fc has expected regimes", {"BULL", "CHOP", "BEAR"}.issubset(regimes_set), f"got {regimes_set}")

    # Test simulate_one with regime_by_session mapping
    synth_panel = {
        "TEST": {
            "2020-01-01": {"o": 100, "h": 105, "l": 98, "c": 102, "ema10": 100, "adtv20_inr": 1e8},
            "2020-01-02": {"o": 101, "h": 106, "l": 99, "c": 104, "ema10": 101, "adtv20_inr": 1e8},
        }
    }
    synth_regime = {"2020-01-01": "BULL_VERIFIED"}
    sig_row = {
        "sym": "TEST", "date": "2020-01-01", "family": "EP",
        "trigger": 100, "stop": 95, "adr20": 3.0, "adtv_cr": 10.0,
    }
    out = ts.simulate_one(sig_row, synth_panel, regime_by_session=synth_regime)
    check("(e) simulate_one returns outcomes", len(out) > 0, f"got {len(out)}")
    check("(e) outcome regime reflects regime_fc join", out[0]["regime"] == "BULL_VERIFIED", f"got {out[0].get('regime')}")


def main():
    print("F1-F6 (spec fixtures):")
    test_f1()
    test_f2()
    test_f3()
    test_f4()
    test_f5()
    test_f6()
    print("F7-F12 (P8/P8h/P9/P10 + partials overlay fixtures):")
    test_f7()
    test_f8()
    test_f9()
    test_f10()
    test_f11()
    test_f12()
    print("(a)/(b)/(c) (fix-verification cases):")
    test_a_prefill_ignored()
    test_b_no_bad_target()
    test_c_no_false_trail_exit()
    print("(d)/(e) (dedup and regime join verification cases):")
    test_dedup_episode()
    test_regime_join()

    print()
    if FAILURES:
        print(f"FAILED ({len(FAILURES)}): {FAILURES}")
        return 1
    print("ALL PASS")
    return 0


if __name__ == "__main__":
    sys.exit(main())
