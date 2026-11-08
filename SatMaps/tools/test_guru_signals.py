#!/usr/bin/env python3
"""Tests for the GURU SIGNALS S1 compile (V31). Deterministic, offline, parent-run.

Run: C:/Users/satta/Downloads/koreanguy/.venv-orderflow/Scripts/python.exe tools/test_guru_signals.py
"""
import io, json, os, re, subprocess, sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PY = sys.executable
PASS = []
FAIL = []


def ok(cond, name, detail=""):
    (PASS if cond else FAIL).append(name + (" :: " + str(detail)[:160] if detail else ""))


def main():
    # 1. deterministic recompute
    r = subprocess.run([PY, os.path.join(ROOT, "tools/build_guru_signals.py"), "--check"],
                       capture_output=True, text=True, cwd=ROOT)
    ok(r.returncode == 0 and "check OK" in r.stdout, "signals: frozen artifact recomputes byte-identical", r.stdout.strip() or r.stderr[-200:])

    art = json.load(io.open(os.path.join(ROOT, "design/data/guru_signals.json"), encoding="utf-8"))
    tips = {t["id"]: t for t in json.load(io.open(os.path.join(ROOT, "design/data/guru_tips.json"), encoding="utf-8"))["tips"]}

    # 2. every signal cites a real tip, verbatim quote + raw path
    cited = 0
    for s in art["signals"]:
        t = tips.get(s["tip_id"])
        ok(t is not None, "citation: tip exists " + s["id"], s["tip_id"])
        if t:
            ok(s["quote"] == t.get("text"), "citation: quote is verbatim for " + s["id"])
            ok(s["citation"] == t.get("raw_path"), "citation: raw path matches for " + s["id"])
            cited += 1
    ok(cited == len(art["signals"]) and cited >= 6, "citation: all signals cited", cited)

    # 3. thresholds are traceable to the quoted text
    thr = {"SIG-EXT-15-EMA10": "15% from 10 EMA", "SIG-EXT-30-50": "~50% from the move",
           "SIG-BRD-RECLAIM": "roughly 20 days earlier", "SIG-TRAIL-20DMA": "20-DMA crosses above the stop"}
    by_id = {s["id"]: s for s in art["signals"]}
    for sid, phrase in thr.items():
        q = (by_id[sid]["quote"] or "")
        ok(phrase in q, "threshold: literal text present for " + sid, phrase)

    # 4. symbols carry every signal with word states (rule-level signals may live in global_rules)
    ids = [s["id"] for s in art["signals"]]
    rule_ids = {"SIG-BUSTED-ORDER"}
    syms = art["symbols"]
    ok(len(syms) == 32, "symbols: 32 names compiled", len(syms))
    missing = [sym for sym, d in syms.items() if any(i not in d for i in ids if i not in rule_ids)]
    ok(not missing, "symbols: every name carries every per-name signal", missing[:4])
    wordy = all(isinstance(d[i].get("state"), str) and d[i].get("words") for d in syms.values()
                for i in ids if i not in rule_ids)
    ok(wordy, "states: every state is a WORD and carries its number words")
    ok(syms.get("BAFNAPH", {}).get("SIG-BUSTED-ORDER", {}).get("state") == "RULE",
       "rules: the ordering rule is present (it renders from global_rules at rule level)")

    # 5. honesty vocabulary: no scoring/urgency words in the artifact
    blob = io.open(os.path.join(ROOT, "design/data/guru_signals.json"), encoding="utf-8").read()
    bad = re.findall(r"\b(score|ranking|ranked|confidence|conviction|urgent|buy now)\b", blob, re.I)
    ok(not bad, "vocabulary: no score/urgency language in the artifact", bad[:6])

    # 6. doctrine + absences present
    ok("reading layer AND a signal layer" in art["doctrine"], "doctrine: nuance + signal layer stated")
    ok(len(art["named_absences"]) >= 3, "absences: named absences recorded", len(art["named_absences"]))

    # 7. spot check for the record
    baf = syms.get("BAFNAPH", {})
    print("BAFNAPH states:", json.dumps({k: v.get("state") for k, v in baf.items()}, ensure_ascii=False))
    print("SIG-EXT-15-EMA10 words:", baf.get("SIG-EXT-15-EMA10", {}).get("words"))

    print()
    print("=== GURU SIGNALS S1: %d PASSED, %d FAILED ===" % (len(PASS), len(FAIL)))
    for f in FAIL:
        print("  [FAIL]", f)


if __name__ == "__main__":
    main()
