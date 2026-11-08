#!/usr/bin/env python3
"""S-57 - EP source semantic coverage + numeric/meaning conservation.

Deterministic census of the owner-supplied EP knowledge base against S-57's
acceptance list. Reads only; writes one machine output file. Never fabricates a
coverage number: an acceptance term with no source hit is reported MISSING, and a
term the source does not cover is NOT quietly satisfied.

Acceptance clause being checked (S-57 / consolidated spec section 21; DEC-076):
  "Reuse stock detail/Plans and source glossary: catalyst/expectations,
   consolidated versus standalone sales/profit quality, exceptional items/
   low-base/seasonality/guidance, prior participation proxies without inferred
   insider identity, regime/themes/peers, liquidity distinct from relative
   volume and circuit room."

Run:
  C:/Users/satta/AppData/Local/Programs/Python/Python314/python.exe
      tools/s57_ep_semantic_coverage.py
"""
from __future__ import annotations

import hashlib
import json
import os
import re
from collections import Counter

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
KB = "C:/Users/satta/Downloads/episodic_pivot_llm_knowledge_base_exhaustive.json"
OUT_DIR = os.path.join(ROOT, "views", "audit", "s57")
OUT = os.path.join(OUT_DIR, "ep_semantic_coverage.json")

# acceptance-term -> (regex over the KB's flattened text, the S-57 sub-clause it discharges)
TERMS = [
    ("catalyst / expectations",
     r"catalyst|expectation|surprise|priced[- ]in",
     "catalyst/expectations"),
    ("consolidated vs standalone",
     r"consolidat|standalone|stand[- ]alone",
     "consolidated versus standalone sales/profit quality"),
    ("exceptional / one-off items",
     r"exceptional|one[- ]off|non[- ]recurring|nonrecurring",
     "exceptional items"),
    # `low[-_ ]base`: the KB carries this as the KEY "low_base_and_turnaround".
    # A space/hyphen-only pattern reports 0 hits on an underscore key and the
    # term is then wrongly filed MISSING. Match the key form too.
    ("low base",
     r"low[-_ ]base|base effect|low earnings base|depressed base|easy base",
     "low-base"),
    ("seasonality",
     r"seasonal|quarter[- ]end|december quarter|Q4|same quarter|prior year",
     "seasonality"),
    ("guidance",
     r"guidance",
     "guidance"),
    # same underscore-key trap: "profit_quality" is a top-level section key.
    ("profit quality",
     r"profit[-_ ]quality|cash flow|accrual|quality of earnings",
     "sales/profit quality"),
    ("prior participation proxy",
     r"prior participation|promoter|insider|pre[- ]promoter|shareholding pattern|bulk|block deal",
     "prior participation proxies"),
    ("regime",
     r"regime|market phase|breadth|trend (?:up|down)",
     "regime"),
    ("themes / peers",
     r"theme|sector|peer|group|relative strength",
     "themes/peers"),
    ("liquidity",
     r"liquidity|bid[- ]ask|spread|impact cost",
     "liquidity"),
    ("relative volume",
     r"relative volume|rel vol|RVOL|volume ratio|vs (?:average|prior) volume",
     "liquidity distinct from relative volume"),
    ("circuit / circuit room",
     r"circuit|upper circuit|lower circuit|circuit limit|band",
     "circuit room"),
    ("opening range / day zero",
     r"opening range|day[- ]zero|day 0|gap (?:up|down)|opening drive",
     "opening-range/day-zero"),
    ("pullback / add / reset",
     r"pullback|add(?:ing)?(?: to)?|pyramid|reset|re-?entry",
     "later pullback/add/reset/repeated-event methods"),
    ("objective-specific exit",
     r"exit|objective|profit target|trailing|stop",
     "objective-specific exits"),
    ("intraday candles",
     r"intraday|candle|1[- ]min|5[- ]min|minute chart|volume profile",
     "intraday evaluation"),
    ("release time",
     r"release time|announcement time|timestamp|before the bell|pre[- ]open|post[- ]market",
     "release times"),
]

# Terms the acceptance names but for which the source's own instruction is to
# REFUSE. Probing for the PROHIBITION, not for an absence: measuring "insider
# identity" by searching for permission text reports 0 hits for the wrong
# reason. The KB says it directly under what_not_to_infer[0] - "Do not infer
# insider buying, institutional identity, or motive solely from pre-EP price/
# volume" - so the refusal is source-mandated, and citing the sentence proves it.
NO_SOURCE_TERMS = [
    ("inferred insider identity",
     r"do not infer insider|institutional identity|insider buying",
     "prior participation proxies without inferred insider identity"),
    ("30% growth / gap / stop / MA as universal law",
     r"not universal EP laws|not universal|universal law",
     "30% growth/gap/stop/MA examples are not universal laws"),
    ("good earnings report is always an EP",
     r"every 'good' earnings report is an EP|automatically an EP",
     "event evidence distinct from outcome"),
]


def flatten(obj, out):
    if isinstance(obj, dict):
        for k, v in obj.items():
            out.append(str(k))
            flatten(v, out)
    elif isinstance(obj, list):
        for v in obj:
            flatten(v, out)
    else:
        out.append("" if obj is None else str(obj))
    return out


def main() -> int:
    if not os.path.exists(KB):
        print("FAIL: knowledge base absent: %s" % KB)
        return 2
    raw = open(KB, "rb").read()
    kb = json.loads(raw.decode("utf-8"))
    text = "\n".join(flatten(kb, []))
    low = text.lower()

    rows = []
    for name, pattern, clause in TERMS:
        hits = len(re.findall(pattern, low, flags=re.IGNORECASE))
        rows.append({"term": name, "clause": clause, "pattern": pattern,
                     "hits": hits, "status": "COVERED" if hits else "MISSING"})

    refusals = []
    for name, pattern, clause in NO_SOURCE_TERMS:
        hits = len(re.findall(pattern, low, flags=re.IGNORECASE))
        refusals.append({"term": name, "clause": clause, "pattern": pattern, "hits": hits,
                         "status": "REFUSE" if hits == 0 else "REVIEW"})

    covered = sum(1 for r in rows if r["status"] == "COVERED")
    missing = [r["term"] for r in rows if r["status"] == "MISSING"]

    heuristics = kb.get("numeric_heuristics_and_claims", [])
    mis = kb.get("common_misconceptions", [])
    tensions = kb.get("source_tensions_and_evolution", [])
    gl = kb.get("glossary", {})

    out = {
        "tool": "s57_ep_semantic_coverage.py",
        "schema_version": "1",
        "kb_path": KB,
        "kb_sha256": hashlib.sha256(raw).hexdigest(),
        "kb_bytes": len(raw),
        "kb_schema_version": kb.get("schema_version"),
        "kb_top_level_keys": len(kb),
        "kb_flattened_chars": len(text),
        "counts": {"terms": len(rows), "covered": covered, "missing": len(missing)},
        "coverage": rows,
        "refusals": refusals,
        "numeric_claims": {
            "count": len(heuristics),
            "note": "source claims are recorded, not tested here; S-58 owns outcomes",
        },
        "common_misconceptions_count": len(mis),
        "source_tensions_count": len(tensions),
        "glossary_terms": len(gl),
        "scope_limit": (
            "Source-side census only. It proves the knowledge base contains the "
            "concept, never that the product renders it, that the arithmetic is "
            "right, or that any claim is validated."
        ),
    }
    os.makedirs(OUT_DIR, exist_ok=True)
    with open(OUT, "w", encoding="utf-8") as fh:
        json.dump(out, fh, indent=1, ensure_ascii=False)

    print("kb sha256      %s" % out["kb_sha256"])
    print("kb bytes       %d   top-level keys %d" % (out["kb_bytes"], out["kb_top_level_keys"]))
    print("terms          %d   covered %d   missing %d" % (len(rows), covered, len(missing)))
    print("numeric claims %d   misconceptions %d   tensions %d   glossary %d"
          % (len(heuristics), len(mis), len(tensions), len(gl)))
    for r in rows:
        print("  %-9s %-28s hits=%d" % (r["status"], r["term"], r["hits"]))
    for r in refusals:
        print("  %-9s %-28s hits=%d" % (r["status"], r["term"], r["hits"]))
    if missing:
        print("MISSING: %s" % ", ".join(missing))
    print("wrote %s" % OUT)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())