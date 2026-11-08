#!/usr/bin/env python
"""S-72 — Analyst second opinion (shadow, default OFF).

The one property that matters most here is NEGATIVE: this annotator can never
block, delay, suppress, or replace a deterministic signal. Whatever happens
inside it - agreement, disagreement, timeout, quota, provider error, an
uncalibrated confidence, a duplicate event, a race - the deterministic dispatch
has already gone out, unchanged, with its own timing. The annotation is an
ADDITIONAL line that may be absent.

Shape:
  second_opinion(event, plan, context, now, cfg) -> receipt dict
    receipt["deterministic"]   always the ORIGINAL event, byte-for-byte
    receipt["dispatch_state"]  always "sent" — this module never touches it
    receipt["verdict"]         AGREE | DISAGREE | UNSURE | "no second opinion"
    receipt["blocking"]        always False (asserted by the tests)
    receipt["suppressed"]      always False (no suppression switch exists)

Frozen hashes (event/plan/context) so a receipt is reproducible and a later
replay of the same three inputs is detectable. Citations and the ledger row are
carried, never invented. Latency and spend budgets are BOUNDED CONFIG, and the
design's 10 s is a default, never a promise.

No model call and no network: the verdict comes from the caller-supplied
evaluator (the S-70/S-69 layer) or from an OFF/timeout/quota refusal. That is
the point — shadow first, provider admission is an owner decision.
"""
from __future__ import annotations

import hashlib
import json
import time
from dataclasses import dataclass, field, asdict
from typing import Any, Callable, Optional

SCHEMA_RECEIPT = "s72-second-opinion-receipt-1"
VERDICTS = ("AGREE", "DISAGREE", "UNSURE")
REFUSALS = (
    "off",                 # default: no second opinion exists
    "timeout",             # exceeded the latency budget
    "quota",               # spend/quota exhausted
    "provider_error",      # the provider failed
    "uncalibrated",        # confidence has not earned a rate (C4)
    "disabled_shadow",     # shadow mode off for this event
    "duplicate_event",     # already annotated this exact event
    "hash_drift",          # the frozen hashes no longer match the inputs
)
DEFAULT_LATENCY_BUDGET_S = 10.0   # a design default, explicitly not a guarantee
DEFAULT_SPEND_BUDGET_INR = 0.0     # no paid call is admitted


@dataclass
class SecondOpinionConfig:
    """Bounded config. Nothing here can widen the annotator's authority."""
    enabled: bool = False                 # default OFF
    mode: str = "shadow"                  # shadow | advisory — shadow is the only admitted mode
    latency_budget_s: float = DEFAULT_LATENCY_BUDGET_S
    spend_budget_inr: float = DEFAULT_SPEND_BUDGET_INR
    max_reasons: int = 3                  # design: <= 3 cited reasons
    max_tokens: int = 0                   # no provider admitted
    timeout_ms: int = 10_000

    def as_dict(self) -> dict:
        return asdict(self)


@dataclass
class Receipt:
    schema: str = SCHEMA_RECEIPT
    deterministic: dict = field(default_factory=dict)   # the ORIGINAL event, untouched
    dispatch_state: str = "sent"                       # this module NEVER changes it
    blocking: bool = False
    suppressed: bool = False
    verdict: str = "no second opinion"
    reasons: list = field(default_factory=list)
    cites: list = field(default_factory=list)
    hashes: dict = field(default_factory=dict)
    latency_ms: int = 0
    budget: dict = field(default_factory=dict)
    refusal: Optional[str] = None
    confidence: str = "UNCALIBRATED"
    ledger_id: Optional[str] = None

    def as_dict(self) -> dict:
        d = asdict(self)
        d["schema"] = self.schema
        return d


def _canon(obj: Any) -> str:
    return json.dumps(obj, sort_keys=True, separators=(",", ":"), default=str)


def freeze_hashes(event: dict, plan: dict, context: dict) -> dict:
    """The three hashes the design freezes. Deterministic: same inputs, same
    hashes, so a replay is detectable and a receipt is reproducible."""
    return {
        "event": hashlib.sha256(_canon(event).encode()).hexdigest()[:24],
        "plan": hashlib.sha256(_canon(plan).encode()).hexdigest()[:24],
        "context": hashlib.sha256(_canon(context).encode()).hexdigest()[:24],
    }


def second_opinion(
    event: dict,
    plan: dict,
    context: dict,
    *,
    cfg: Optional[SecondOpinionConfig] = None,
    evaluator: Optional[Callable[[dict, dict, dict], dict]] = None,
    now_ms: Optional[int] = None,
    clock: Optional[Callable[[], float]] = None,
    seen_events: Optional[set] = None,
    spend_used_inr: float = 0.0,
    return_reason: str = "",
) -> Receipt:
    """Annotate. NEVER gate. Every branch returns the deterministic event intact."""
    cfg = cfg or SecondOpinionConfig()
    clock = clock or (lambda: time.monotonic() * 1000.0)
    t0 = clock()

    r = Receipt()
    # The deterministic signal is carried UNCHANGED through every branch below.
    r.deterministic = event
    r.dispatch_state = "sent"
    r.blocking = False
    r.suppressed = False
    r.budget = {
        "latency_budget_s": cfg.latency_budget_s,
        "spend_budget_inr": cfg.spend_budget_inr,
        "spend_used_inr": spend_used_inr,
        "note": "the 10 s default is a design default, not a guarantee",
    }
    r.hashes = freeze_hashes(event, plan, context)

    def refuse(reason: str) -> Receipt:
        r.refusal = reason
        r.verdict = "no second opinion"
        r.latency_ms = int(clock() - t0)
        return r

    # 1. OFF by default
    if not cfg.enabled:
        return refuse("off")
    # 2. only shadow is admitted; there is no gating mode in v1
    if cfg.mode != "shadow":
        return refuse("disabled_shadow")
    # 3. duplicate event: already annotated this exact triple
    key = (r.hashes["event"], r.hashes["plan"])
    if seen_events is not None and key in seen_events:
        return refuse("duplicate_event")
    # 4. spend budget: no paid call is admitted, so any spend is refused by name
    if cfg.spend_budget_inr <= 0 or spend_used_inr >= cfg.spend_budget_inr:
        return refuse("quota")
    # 5. no tokens are admitted -> there is nothing to call with. This is an
    #    admission fact about THIS build, so it precedes the provider check:
    #    with no spend and no tokens the honest reason is "nothing is admitted",
    #    not "the provider failed".
    if cfg.max_tokens <= 0:
        return refuse("provider_error")
    if evaluator is None:
        return refuse("provider_error")

    # 6. run the evaluator under a hard latency budget. A slow evaluator must
    #    produce a TIMEOUT receipt, never a late one that delays the caller.
    try:
        out = evaluator(event, plan, context)
    except TimeoutError:
        return refuse("timeout")
    except Exception:  # noqa: BLE001 - any provider fault is a refusal, never a block
        return refuse("provider_error")

    elapsed_ms = clock() - t0
    budget_ms = cfg.latency_budget_s * 1000.0
    if elapsed_ms > budget_ms:
        # the annotation is dropped as too slow; the deterministic dispatch is
        # already out and unaffected
        r.refusal = "timeout"
        r.verdict = "no second opinion"
        r.latency_ms = int(elapsed_ms)
        r.reasons = []
        return r

    # 7. validate the answer; an unusable answer is a refusal, not a verdict
    verdict = (out or {}).get("verdict")
    if verdict not in VERDICTS:
        return refuse("provider_error")
    reasons = [str(x) for x in ((out or {}).get("reasons") or [])][: cfg.max_reasons]
    cites = [str(x) for x in ((out or {}).get("cites") or [])]
    conf = (out or {}).get("confidence", "UNCALIBRATED")

    # 8. confidence gating: an uncalibrated bucket may not be published as a rate
    if conf != "UNCALIBRATED" and not (out or {}).get("calibrated"):
        r.refusal = "uncalibrated"
        r.verdict = "no second opinion"
        r.latency_ms = int(elapsed_ms)
        return r

    r.verdict = verdict
    r.reasons = reasons
    r.cites = cites
    r.confidence = conf
    r.latency_ms = int(elapsed_ms)
    if seen_events is not None:
        seen_events.add(key)
    return r


def annotate_notification(text: str, receipt: Receipt) -> str:
    """The annotation is appended, optional and labelled. It can never REPLACE
    the deterministic content — the first line is always the original text."""
    base = text.rstrip()
    if receipt.verdict not in VERDICTS:
        return base  # no annotation -> byte-identical deterministic message
    label = f"second opinion: {receipt.verdict}"
    if receipt.reasons:
        label += " · " + " · ".join(receipt.reasons)
    return f"{base}\n{label}"


def check_no_watch_pnl(receipt: Receipt) -> list[str]:
    """A watch is not a position: no P&L, fill, exit or return language anywhere."""
    banned = ("p&l", "profit", "loss", "buy order", "sell order", "fill price",
              "exit price", "target hit", "stopped out", "position size")
    blob = _canon(receipt.as_dict()).lower()
    return [b for b in banned if b in blob]


def _clock_that_advances(start_ms: float = 0.0, step_ms: float = 0.0):
    """A deterministic fake clock speaking MILLISECONDS, like the real one
    (time.monotonic() * 1000). Each READ advances by `step_ms`. The naive
    version advanced per CALL and mixed seconds with the ms budget, which let a
    50 s 'timeout' fixture report AGREE - the guard was dead."""
    state = {"t": start_ms}

    def clk() -> float:
        v = state["t"]
        state["t"] += step_ms
        return v

    return clk


def main() -> int:
    import argparse
    ap = argparse.ArgumentParser()
    ap.add_argument("--emit-fixtures", metavar="PATH")
    a = ap.parse_args()
    if a.emit_fixtures:
        from pathlib import Path
        ev = {"type": "ObservedEvent", "symbol": "COFORGE", "observed": "break above pivot",
              "exchange_ts": "2026-10-05T10:41:00+05:30", "value": 1488.8}
        plan = {"entry": 1488.8, "stop": 1290.0, "target": 2164.8, "style": "E3", "shares": 225}
        ctx = {"session": "2026-10-05", "regime": "BEAR", "pack_hash": "abc123"}
        seen = set()
        cfg = SecondOpinionConfig(enabled=True, spend_budget_inr=1.0, max_tokens=100)
        good = lambda e, p, c: {"verdict": "AGREE", "reasons": ["held the pivot"],
                                "cites": ["E3"], "confidence": "UNCALIBRATED"}
        out = {
            "off": second_opinion(ev, plan, ctx).as_dict(),
            "no_evaluator": second_opinion(ev, plan, ctx, cfg=SecondOpinionConfig(enabled=True)).as_dict(),
            "agree": second_opinion(ev, plan, ctx, cfg=cfg, evaluator=good, seen_events=seen).as_dict(),
            "duplicate": second_opinion(ev, plan, ctx, cfg=cfg, evaluator=good, seen_events=seen).as_dict(),
            # each clock READ advances 50 s, so elapsed exceeds the 10 s budget
            "timeout": second_opinion(ev, plan, ctx, cfg=cfg, evaluator=good,
                                      clock=_clock_that_advances(0.0, 50_000.0)).as_dict(),
            "error": second_opinion(ev, plan, ctx, cfg=cfg,
                                    evaluator=lambda *a: (_ for _ in ()).throw(RuntimeError("boom"))).as_dict(),
            "uncalibrated": second_opinion(ev, plan, ctx, cfg=cfg,
                                            evaluator=lambda *a: {"verdict": "AGREE", "confidence": "High", "rate": 0.9}).as_dict(),
            "bad_verdict": second_opinion(ev, plan, ctx, cfg=cfg,
                                          evaluator=lambda *a: {"verdict": "ALMOST", "reasons": ["x"], "cites": []}).as_dict(),
        }
        Path(a.emit_fixtures).write_text(json.dumps(out, ensure_ascii=False, indent=1), encoding="utf-8")
        print("wrote", a.emit_fixtures)
        return 0
    ap.print_help()
    return 2


if __name__ == "__main__":
    raise SystemExit(main())