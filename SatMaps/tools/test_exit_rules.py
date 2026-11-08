#!/usr/bin/env python
"""RED-first: the exit rules P5 and P7 must be REAL switches, not labels.

Why (measured 2026-09-26): EXIT_RULES declared ("P2","P5","P7") but resolve_exit
could only ever return P2 / STOP / P7 — P5 was never implemented, so any "exit-rule
sweep" would have been theatre: three configurations producing identical numbers.
These tests pin the rule SET semantics before the sweep is trusted with them.

Run: "C:/Users/satta/Downloads/koreanguy/.venv-orderflow/Scripts/python.exe" tools/test_exit_rules.py
"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import trade_sim as T  # noqa: E402

FAILED = []


def check(name, cond, detail=""):
    if cond:
        print(f"  PASS  {name}")
    else:
        FAILED.append(name)
        print(f"  FAIL  {name}   {detail}")


def bar(o, h, l, c):
    return {"d": "d", "o": o, "h": h, "l": l, "c": c, "gap": None}


print("# test_exit_rules — the rule SET is honoured")

# ── P5 exists at all: a rising then falling close must exit on the trail ─────
bars = [bar(100, 101, 99, 100), bar(100, 106, 100, 105), bar(105, 106, 99, 100)]
T.EXIT_SET = {"P2", "P5", "P7"}
px, off, rule, why = T.resolve_exit("E1", bars, 100.0, 95.0, 120.0, 10.0)
check("P5 fires when a close falls back below the ratchet", rule == "P5", f"{rule} / {why}")
check("P5 exits at the close, not at the trail level", px == 100.0, px)
check("P5's ratchet only ever moves up", T.resolve_exit("E1", bars, 100.0, 95.0, 120.0, 10.0)[0] >= 95.0)

# ── P5 alone must NOT also take the target ────────────────────────────────
up = [bar(100, 101, 99, 100), bar(100, 112, 100, 111), bar(111, 112, 110, 111)]
T.EXIT_SET = {"P5", "P7"}
px, off, rule, why = T.resolve_exit("E1", up, 100.0, 95.0, 110.0, 10.0)
check("with P5 alone the target is NOT taken", rule != "P2", f"{rule} / {why}")
check("with P5 alone it exits on the trail or the time stop", rule in ("P5", "P7"), rule)

# ── P2 alone must work and must not emit P5 ───────────────────────────────
T.EXIT_SET = {"P2", "P7"}
px, off, rule, why = T.resolve_exit("E1", up, 100.0, 95.0, 110.0, 10.0)
check("with P2+P7 the target IS taken", rule == "P2", f"{rule} / {why}")
check("the target price is the target", px == 110.0, px)

# ── P7 alone: no target, no trail, only the clock ─────────────────────────
T.EXIT_SET = {"P7"}
flat = [bar(100, 100, 100, 100) for _ in range(12)]
px, off, rule, why = T.resolve_exit("E1", flat, 100.0, 95.0, 120.0, 10.0)
check("with P7 alone it exits on the time stop", rule == "P7", f"{rule} / {why}")
check("the time stop fires at the stated hold", off == 9, off)
check("the time stop exits at the close", px == 100.0, px)

# ── the time stop is the sweet-spot knob ──────────────────────────────────
T.EXIT_SET = {"P7"}
px3, off3, rule3, _ = T.resolve_exit("E1", flat, 100.0, 95.0, 120.0, 10.0, 3)
check("a shorter hold exits sooner", off3 == 2 and rule3 == "P7", f"off={off3} rule={rule3}")
# The horizon has 12 bars, so a hold of 20 cannot wait 20: it fires on the LAST bar
# (i=11) rather than reporting "still open". That is the honest answer for a short
# horizon, and it is what the fix for the silent-hole bug produces.
px20, off20, rule20, why20 = T.resolve_exit("E1", flat, 100.0, 95.0, 120.0, 10.0, 20)
check("a hold longer than the horizon fires on the LAST bar, not 'open'",
      rule20 == "P7" and off20 == 11, f"rule={rule20} off={off20} why={why20}")

# ── the stop ALWAYS applies, whatever the rule set ────────────────────────
# FIXTURE NOTE (2026-09-26): these use o=90, l=80 with stop=95, so the session is
# genuinely ALREADY THROUGH the stop at the open. An earlier version used o=100 with
# stop=95, which is not a gap at all - the open is ABOVE the stop, so filling at the
# stop price is correct and the assertion was wrong, not the code.
for rules in ({"P2", "P5", "P7"}, {"P5"}, {"P7"}, {"P2"}):
    T.EXIT_SET = rules
    gap = [bar(90, 92, 80, 85)]
    px, off, rule, why = T.resolve_exit("E1", gap, 100.0, 95.0, 120.0, 10.0)
    check(f"the plan stop still applies with rules={sorted(rules)}", rule == "STOP", f"{rule} / {why}")
    check(f"a gap through the stop exits at the OPEN with rules={sorted(rules)}", px == 90.0, px)
    # and a session that merely TRADES INTO the stop fills at the stop price
    touch = [bar(100, 101, 94, 96)]
    px2, _, rule2, _ = T.resolve_exit("E1", touch, 100.0, 95.0, 120.0, 10.0)
    check(f"a session that trades into the stop fills AT the stop with rules={sorted(rules)}",
          rule2 == "STOP" and abs(px2 - 95.0) < 1e-9, f"{rule2} @ {px2}")

# ── a stop above the target is not a plan ─────────────────────────────────
T.EXIT_SET = {"P2", "P5", "P7"}
# NOTE: resolve_exit returns (exit_price, offset, rule, reason) - the RULE is slot 3
# (index 2) and the REASON is slot 4. An earlier version of this file read slot 3 as
# the rule and so reported None for every one of these; the code was right.
px, off, rule, why = T.resolve_exit("E1", bars, 100.0, 130.0, 120.0, 10.0)
check("stop above target is rejected, not silently traded",
      why == "BAD_GEOMETRY" and px is None, f"rule={rule} reason={why} px={px}")
# and a stop ABOVE THE FILL is equally not a plan (E1 gaps up into a bad level)
px, off, rule, why = T.resolve_exit("E1", bars, 100.0, 105.0, 120.0, 10.0)
check("a stop above the fill is rejected", why == "BAD_GEOMETRY" and px is None,
      f"rule={rule} reason={why} px={px}")

# ── no fill, no bars, nothing invented ───────────────────────────────────
check("no fill returns NO_FILL", T.resolve_exit("E1", bars, None, 95.0, 120.0, 10.0)[3] == "NO_FILL")
check("no bars returns NO_FILL", T.resolve_exit("E1", [], 100.0, 95.0, 120.0, 10.0)[3] == "NO_FILL")

print(f"RECEIPT: {22 - len(FAILED)} passed, {len(FAILED)} failed")
if FAILED:
    print("FAILED: " + ", ".join(FAILED))
    sys.exit(1)
print("test_exit_rules: PASS")
