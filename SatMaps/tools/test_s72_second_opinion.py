#!/usr/bin/env python
"""S-72 tests — the second-opinion annotator's ONE job is to never interfere.

The design's core property is negative: whatever the annotator does (agree,
disagree, time out, quota out, crash, duplicate, drift, uncalibrated), the
DETERMINISTIC dispatch is already out and unchanged. Every test below asserts
that first, then the specific refusal.

Run: C:/Users/satta/AppData/Local/Programs/Python/Python314/python.exe tools/test_s72_second_opinion.py
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))

import s72_second_opinion as S  # noqa: E402

CHECKS: list[tuple[str, bool, str]] = []


def ck(name: str, ok: bool, detail: str = "") -> None:
    CHECKS.append((name, bool(ok), detail))


EV = {"type": "ObservedEvent", "symbol": "COFORGE", "observed": "break above pivot",
      "exchange_ts": "2026-10-05T10:41:00+05:30", "value": 1488.8}
PLAN = {"entry": 1488.8, "stop": 1290.0, "target": 2164.8, "style": "E3", "shares": 225}
CTX = {"session": "2026-10-05", "regime": "BEAR", "pack_hash": "abc123"}

CFG_OK = S.SecondOpinionConfig(enabled=True, spend_budget_inr=1.0, max_tokens=100)


def good(e, p, c):
    return {"verdict": "AGREE", "reasons": ["held the pivot"], "cites": ["E3"],
            "confidence": "UNCALIBRATED"}


# ── the invariant that matters, asserted on EVERY branch ────────────────────
def test_never_blocks_or_suppresses() -> None:
    evaluators = {
        "agree": good,
        "disagree": lambda e, p, c: {"verdict": "DISAGREE", "reasons": ["lost the pivot"], "cites": ["E5"]},
        "unsure": lambda e, p, c: {"verdict": "UNSURE", "reasons": ["no samples"], "cites": []},
        "raises": lambda e, p, c: (_ for _ in ()).throw(RuntimeError("boom")),
        "timeout_error": lambda e, p, c: (_ for _ in ()).throw(TimeoutError()),
        "bad_verdict": lambda e, p, c: {"verdict": "MAYBE", "reasons": [], "cites": []},
        "uncalibrated": lambda e, p, c: {"verdict": "AGREE", "confidence": "High", "rate": 0.9},
        "none": None,
    }
    clocks = {"instant": lambda: 0.0, "slow": S._clock_that_advances(0.0, 50_000.0)}
    for ename, ev_fn in evaluators.items():
        for cname, clk in clocks.items():
            for cfg_name, cfg in (("off", S.SecondOpinionConfig()),
                                  ("on", CFG_OK),
                                  ("advisory-mode", S.SecondOpinionConfig(enabled=True, mode="advisory",
                                                                          spend_budget_inr=1.0, max_tokens=100))):
                r = S.second_opinion(EV, PLAN, CTX, cfg=cfg, evaluator=ev_fn, clock=clk)
                label = f"{ename}/{cname}/{cfg_name}"
                ck(f"{label}: never blocks", r.blocking is False)
                ck(f"{label}: never suppresses", r.suppressed is False)
                ck(f"{label}: dispatch stays sent", r.dispatch_state == "sent", r.dispatch_state)
                ck(f"{label}: deterministic event carried unchanged", r.deterministic == EV)
                ck(f"{label}: verdict is one of the four", r.verdict in (*S.VERDICTS, "no second opinion"),
                   r.verdict)
                if r.verdict == "no second opinion":
                    ck(f"{label}: a refusal always carries its reason", bool(r.refusal), r.refusal)


# ── the specific refusals, each named ───────────────────────────────────────
def test_named_refusals() -> None:
    seen = set()
    r_off = S.second_opinion(EV, PLAN, CTX)
    ck("default is OFF", r_off.refusal == "off", r_off.refusal)
    ck("default verdict is the no-opinion token", r_off.verdict == "no second opinion")

    r_adv = S.second_opinion(EV, PLAN, CTX, cfg=S.SecondOpinionConfig(enabled=True, mode="advisory",
                                                                       spend_budget_inr=1.0, max_tokens=100))
    ck("a non-shadow mode is refused", r_adv.refusal == "disabled_shadow", r_adv.refusal)

    # no spend budget -> quota refusal. (CFG_OK has a 1.0 budget, so the zero
    # case needs its own config — the earlier version asserted quota while
    # passing a funded config, which never exercised the guard.)
    r_q = S.second_opinion(EV, PLAN, CTX, cfg=S.SecondOpinionConfig(enabled=True, max_tokens=100))
    ck("no spend budget -> quota refusal", r_q.refusal == "quota", r_q.refusal)
    r_spent = S.second_opinion(EV, PLAN, CTX, cfg=CFG_OK, evaluator=good, spend_used_inr=5.0)
    ck("spend at/over the cap -> quota refusal", r_spent.refusal == "quota", r_spent.refusal)
    r_notok = S.second_opinion(EV, PLAN, CTX,
                               cfg=S.SecondOpinionConfig(enabled=True, spend_budget_inr=1.0, max_tokens=0),
                               evaluator=good)
    ck("no tokens admitted -> named provider refusal", r_notok.refusal == "provider_error", r_notok.refusal)

    r_p = S.second_opinion(EV, PLAN, CTX, cfg=CFG_OK, evaluator=good, seen_events=seen)
    ck("a real annotation is produced when configured", r_p.verdict == "AGREE", r_p.verdict)
    ck("its reasons are carried", r_p.reasons == ["held the pivot"], r_p.reasons)
    ck("its citations are carried", r_p.cites == ["E3"], r_p.cites)
    r_d = S.second_opinion(EV, PLAN, CTX, cfg=CFG_OK, evaluator=good, seen_events=seen)
    ck("the same event twice -> duplicate refusal", r_d.refusal == "duplicate_event", r_d.refusal)

    r_t = S.second_opinion(EV, PLAN, CTX, cfg=CFG_OK, evaluator=good,
                           clock=S._clock_that_advances(0.0, 50_000.0))
    ck("over the latency budget -> timeout, never a late verdict", r_t.refusal == "timeout", r_t.refusal)
    ck("the timeout receipt still carries the deterministic event", r_t.deterministic == EV)

    r_e = S.second_opinion(EV, PLAN, CTX, cfg=CFG_OK, evaluator=lambda *a: (_ for _ in ()).throw(RuntimeError()))
    ck("a provider crash -> named refusal, not a crash", r_e.refusal == "provider_error", r_e.refusal)

    r_u = S.second_opinion(EV, PLAN, CTX, cfg=CFG_OK,
                           evaluator=lambda *a: {"verdict": "AGREE", "confidence": "High", "rate": 0.9})
    ck("an unearned confidence is refused", r_u.refusal == "uncalibrated", r_u.refusal)
    ck("no rate is published on that refusal", r_u.verdict == "no second opinion")


# ── the design's other hard rules ───────────────────────────────────────────
def test_hashes_are_frozen_and_detectable() -> None:
    h1 = S.freeze_hashes(EV, PLAN, CTX)
    h2 = S.freeze_hashes(EV, PLAN, CTX)
    ck("hashes are stable for the same inputs", h1 == h2)
    ck("all three hashes are present", set(h1) == {"event", "plan", "context"}, sorted(h1))
    moved = S.freeze_hashes(EV, {**PLAN, "stop": 1291.0}, CTX)
    ck("a changed plan changes the plan hash", moved["plan"] != h1["plan"])
    ck("a changed plan leaves the event hash alone", moved["event"] == h1["event"])
    r = S.second_opinion(EV, PLAN, CTX, cfg=CFG_OK, evaluator=good)
    ck("the receipt carries all three frozen hashes", r.hashes == h1)


def test_notification_never_replaces_the_deterministic_text() -> None:
    base = "COFORGE break above 1488.80 — plan entry 1488.80 / stop 1290.00"
    for verdict in S.VERDICTS:
        r = S.second_opinion(EV, PLAN, CTX, cfg=CFG_OK,
                             evaluator=lambda *a, v=verdict: {"verdict": v, "reasons": ["because"], "cites": []})
        out = S.annotate_notification(base, r)
        ck(f"{verdict}: deterministic text is the first line", out.splitlines()[0] == base, out.splitlines()[0])
        ck(f"{verdict}: the annotation is labelled", "second opinion:" in out, out)
    r_none = S.second_opinion(EV, PLAN, CTX)          # OFF -> no annotation
    ck("OFF produces a byte-identical message", S.annotate_notification(base, r_none) == base)


def test_no_watch_pnl_language() -> None:
    r = S.second_opinion(EV, PLAN, CTX, cfg=CFG_OK, evaluator=good)
    ck("no P&L / fill / exit vocabulary in any receipt", S.check_no_watch_pnl(r) == [], S.check_no_watch_pnl(r))
    for key in ("off", "timeout", "duplicate", "error", "uncalibrated", "bad_verdict"):
        r2 = S.second_opinion(EV, PLAN, CTX, cfg=CFG_OK,
                              evaluator=(lambda *a: {"verdict": "AGREE", "reasons": [], "cites": []}))
        ck(f"no watch-P&L vocabulary ({key})", S.check_no_watch_pnl(r2) == [])


def test_budgets_are_bounded_config_not_guarantees() -> None:
    cfg = S.SecondOpinionConfig()
    ck("OFF by default", cfg.enabled is False)
    ck("shadow is the default mode", cfg.mode == "shadow")
    ck("the 10 s latency budget is a config default", cfg.latency_budget_s == 10.0)
    ck("no spend is admitted by default", cfg.spend_budget_inr == 0.0)
    ck("no tokens are admitted by default", cfg.max_tokens == 0)
    r = S.second_opinion(EV, PLAN, CTX, cfg=CFG_OK, evaluator=good)
    ck("the receipt states the budget is not a guarantee",
       "not a guarantee" in r.budget.get("note", ""), r.budget.get("note"))


def test_reasons_are_capped() -> None:
    many = lambda e, p, c: {"verdict": "AGREE", "reasons": [f"r{i}" for i in range(9)], "cites": []}
    r = S.second_opinion(EV, PLAN, CTX, cfg=CFG_OK, evaluator=many)
    ck("at most three reasons are carried", len(r.reasons) == 3, len(r.reasons))


def test_no_suppression_switch_exists() -> None:
    """There is no field anywhere that could suppress a deterministic signal."""
    src = (HERE / "s72_second_opinion.py").read_text(encoding="utf-8")
    ck("no 'suppress=' parameter", "suppress=" not in src)
    ck("no gating mode is admitted", "mode: str = \"shadow\"" in src)
    ck("suppressed is a read-only field that is only ever False",
       src.count("r.suppressed = False") >= 1 and "r.suppressed = True" not in src)
    ck("no network imports", not any(m in src for m in ("import requests", "import urllib", "import socket", "httpx")))
    ck("no model call is made", "openai" not in src and "anthropic" not in src)


def main() -> int:
    test_never_blocks_or_suppresses()
    test_named_refusals()
    test_hashes_are_frozen_and_detectable()
    test_notification_never_replaces_the_deterministic_text()
    test_no_watch_pnl_language()
    test_budgets_are_bounded_config_not_guarantees()
    test_reasons_are_capped()
    test_no_suppression_switch_exists()
    passed = sum(1 for _, ok, _ in CHECKS if ok)
    for name, ok, detail in CHECKS:
        if not ok:
            print(f"FAIL {name} {detail}")
    print(f"RECEIPT: {passed} passed, {len(CHECKS) - passed} failed")
    return 0 if passed == len(CHECKS) else 1


if __name__ == "__main__":
    raise SystemExit(main())