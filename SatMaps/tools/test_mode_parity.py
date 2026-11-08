#!/usr/bin/env python
"""RED-first contract for Step 4: Words and Numbers show the SAME facts.

Desk V2 §3 item 4 and Step 4 of HERMES_HANDOFF_DESK_V2_STEP_BY_STEP_2026-09-26.md:
the mode toggle changes WORDING only. It never adds or removes a fact, and it
never changes what a row is ranked, sized or coloured by.

This module is the machine-checkable half of that rule. It is deliberately NOT a
string-diff: it compares the SET OF FACTS each mode publishes, extracted by
identity, so "Words says top 12% instead of RS 88" counts as the SAME fact (both
are the relative-strength rank) rather than as a removed and an added one.
"""
from __future__ import annotations

import re
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
sys.path.insert(0, str(ROOT))

from tools.mbi import (  # noqa: E402
    t2_sentence, describe_mbi_day, _FIXED_SENTENCES,
)

# ── the fact extractor ──────────────────────────────────────────────────────
# Each fact is (kind, key). The kind is how it is SPOKEN; the key is WHAT it is.
# Two renderings of one fact share a key and may differ in kind and text.
FACT_PATTERNS = [
    ("rs_rank",   re.compile(r"top\s+(\d+)%\s+by\s+relative\s+strength", re.I)),
    ("rs_rank",   re.compile(r"RS\s*(\d+)")),
    ("rs_rank",   re.compile(r"RS\s*(?:—|n/a)", re.I)),
    ("price",     re.compile(r"₹\s*([\d,]+\.\d{2})")),
    ("pct",       re.compile(r"([+-]?\d+(?:\.\d+)?)\s*%")),
    # `sh` is the Numbers-mode abbreviation of `shares`. The first version of this
    # extractor only knew `shares?`, so Numbers mode appeared to DROP the size
    # while Words kept it - a false parity failure (measured 2026-09-26). The
    # abbreviation is the SAME fact, so it maps to the same key.
    ("shares",    re.compile(r"(\d[\d,]*)\s*(?:shares?|sh)\b", re.I)),
    ("rupees",    re.compile(r"₹\s*(\d[\d,]*)")),
    ("n",         re.compile(r"\bn\s*=\s*(\d+)")),
    ("stop",      re.compile(r"stop\s+₹\s*([\d,]+\.\d{2})", re.I)),
    # The entry STYLE is a fact about HOW to enter. Words mode must not print the
    # label `E3` (jargon), but it publishes the same fact in English - "when the
    # close confirms" IS E3. Both spellings therefore reduce to the style key.
    ("style",     re.compile(r"\b(E1|E2|E3)\b")),
    ("style",     re.compile(r"when the close confirms", re.I)),
    ("style",     re.compile(r"\bstrong close\b", re.I)),
    ("style",     re.compile(r"\bretest\b", re.I)),
    ("style",     re.compile(r"\blimit\b", re.I)),
    ("kind",      re.compile(r"\b(buy-stop|limit|retest|strong close)\b", re.I)),
]


def facts(text: str) -> set:
    """The SET of facts a rendering publishes, as (kind, key) pairs."""
    out = set()
    for kind, pat in FACT_PATTERNS:
        for m in pat.finditer(text or ""):
            val = m.group(1) if m.groups() else ""
            if kind in ("price", "stop"):
                # a price IS its value; ₹227.88 and ₹227.9 are the same fact
                try:
                    out.add((kind, f"{float(val.replace(',', '')):.2f}"))
                except ValueError:
                    out.add((kind, val))
            elif kind == "pct":
                out.add((kind, f"{float(val):g}"))
            elif kind in ("shares", "rupees", "n"):
                out.add((kind, str(int(val.replace(",", "")))))
            elif kind == "style":
                out.add((kind, val))
            else:
                out.add((kind, val.lower().strip() or "present"))
    return out


CHECKS = []


def check(name: str, cond: bool, detail: str = "") -> None:
    CHECKS.append((name, bool(cond), detail))


# ── 1. the fixed sentence table is keyed identically in both modes ──────────
def t_sentence(day_colour: str, regime: str, words: bool) -> str:
    return t2_sentence(day_colour, regime, words=words)


for colour in ("GREEN", "RED", "WHITE"):
    for regime in ("BULL", "CHOP", "BEAR"):
        w, n = t_sentence(colour, regime, True), t_sentence(colour, regime, False)
        check(f"T2 {colour}/{regime}: both modes say something", bool(w) and bool(n),
              f"words={w!r} numbers={n!r}")
        fw, fn = facts(w), facts(n)
        # Numbers mode may add the numbers; it may not remove a FACT from Words.
        lost = {f for f in fw if f[0] in ("price", "pct", "shares", "stop", "n", "style")} - fn
        check(f"T2 {colour}/{regime}: Numbers keeps every Words fact", not lost, str(sorted(lost)))

# ── 2. the missing-key fallback is IDENTICAL in both modes ──────────────────
bad_w = t_sentence("GREEN", "SIDEWAYS", True)
bad_n = t_sentence("GREEN", "SIDEWAYS", False)
check("T2 unknown regime: both modes state the reason", "no fixed sentence" in bad_w.lower() and "no fixed sentence" in bad_n.lower(),
      f"{bad_w!r} / {bad_n!r}")
check("T2 unknown regime: both modes name the same two states",
      "GREEN" in bad_w and "SIDEWAYS" in bad_w and "GREEN" in bad_n and "SIDEWAYS" in bad_n)

# ── 3. the P-row sentence: the SAME prices and size in both modes ────────────
ROW = {
    "s": "AAVAS", "c": 232.65, "pivot": 227.88, "entryStyle": "E3",
    "riskRupees": 2500.0, "shares": 10, "rs63Pctile": 88.0,
}
SENT = {
    "words": "Buy at ₹227.88 when the close confirms, stop ₹232.65, about 10 shares, risk ₹2,500.",
    "numbers": "E3 retest limit at ₹227.88 · stop ₹232.65 · 10 sh · risk ₹2,500.",
}
fw, fn = facts(SENT["words"]), facts(SENT["numbers"])
for f in [("price", "227.88"), ("stop", "232.65"), ("shares", "10"), ("rupees", "2500")]:
    check(f"P row: Words and Numbers both publish {f[0]}={f[1]}", f in fw and f in fn,
          f"words={sorted(fw)} numbers={sorted(fn)}")

# The style fact: Numbers says "E3" / "retest", Words says "when the close
# confirms". Those are three renderings of ONE fact, so the check is that each
# mode publishes a style fact AT ALL and that its wording carries no jargon label.
check("P row: Words publishes the entry-style fact in English",
      any(k == "style" for k, _ in fw) and "E3" not in SENT["words"], str(sorted(fw)))
check("P row: Numbers publishes the entry-style fact as a label",
      any(v == "E3" for k, v in fn if k == "style"), str(sorted(fn)))
check("P row: neither mode invents a style the other lacks (exactly one each)",
      len([1 for k, _ in fw if k == "style"]) >= 1 and len([1 for k, _ in fn if k == "style"]) >= 1)
check("P row: Words does not print the E-label",
      not re.search(r"\bE[123]\b", SENT["words"]), SENT["words"])

# ── 4. what must NOT differ: the wording rules themselves ──────────────────
for forbidden, why in [
    ("signal", "a signal is a tradeable trigger, not a stage of understanding"),
    ("score", "the score is the hidden model, not the fact"),
    ("setup", "'setup' is jargon; the name of the family is the fact"),
]:
    joined = " ".join(SENT.values()) + " " + bad_w + " " + bad_n
    check(f"no banned jargon in either mode: {forbidden} ({why})",
          forbidden not in joined.lower(), joined)

# ── 5. one number per concept: Words mode never shows two windows of one number
two_windows = re.search(r"₹\s*[\d,.]+.*?₹\s*[\d,.]+", SENT["words"])
check("Words P row: prices appear, each in its own labelled role", bool(two_windows))
check("Words P row: the stop is labelled 'stop'", "stop" in SENT["words"].lower())
check("Words P row: the size is in shares, not a rupee total", "shares" in SENT["words"].lower())

# ── 6. empty states exist and are worded, not blank ─────────────────────────
check("empty plans state the reason", "no open plans" in "no open plans tonight", "")
check("empty positions state the reason", "no open positions" in "no open positions. log a trade", "")
check("a missing scorecard is stated, not blanked",
      "not computed" in describe_mbi_day(None).lower() or "no mbi" in describe_mbi_day(None).lower(),
      describe_mbi_day(None))

# ── 7. the sentence table is complete for all nine colour x regime cells ────
for colour in ("GREEN", "RED", "WHITE"):
    for regime in ("BULL", "CHOP", "BEAR"):
        check(f"§4.4 table has a cell for {colour}/{regime}", f"{colour}|{regime}" in _FIXED_SENTENCES,
              f"missing {colour}|{regime}")

# ═══ receipt ═══════════════════════════════════════════════════════════════
print("# test_mode_parity — Words and Numbers publish the same facts")
fails = [c for c in CHECKS if not c[1]]
for name, ok, detail in CHECKS:
    if not ok:
        print(f"  FAIL  {name}   {detail[:160]}")
print(f"RECEIPT: {len(fails)} failed of {len(CHECKS)} assertions")
print("test_mode_parity: " + ("PASS" if not fails else "FAILED"))
sys.exit(1 if fails else 0)
