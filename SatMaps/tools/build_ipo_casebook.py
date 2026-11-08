#!/usr/bin/env python3
"""S-53 IPO casebook builder: turns the S-48 frozen register (units + coverage
manifest) into the casebook / chart-atlas / review-template dataset that the
IPO Lab shell renders (payload.ipoCasebook).

Reads (sha-pinned, hard fail on mismatch - no silent re-extraction):
  design/data/ipo_manual_units.json              sha256 AA7ECA92...
  design/data/ipo_manual_coverage_manifest.json  sha256 D5B7B54E...

Writes (deterministic; no timestamps, stable order):
  design/data/ipo_casebook.json

Contracts enforced HERE and by tools/test_s53_ipo_casebook.py:
  * every one of the 103 S-53-owned register units appears exactly once;
  * case facts are the register's own text, verbatim (never re-written);
  * every case-group assignment carries a basis that is a VERBATIM substring
    of that case's own facts (asserted - the grouping can never drift from the
    source text it was reviewed against);
  * failures / skips / difficulty examples are included (no survivor-only
    selection);
  * outcomes are marked SOURCE_REPORTED and kept distinct from corrected-engine
    evidence;
  * chart limits are preserved as limits: nothing is reproduced, downloaded or
    reconstructed, and no illustration is presented as actual candles;
  * undefined items stay Definition needed / Not evaluated.

Run: py -3.14 tools/build_ipo_casebook.py
Attribution-ID: attr-satmaps-s53-ipo-casebook-20261004-sub01
"""
import hashlib
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.dirname(HERE)
UNITS_PATH = os.path.join(REPO, "design", "data", "ipo_manual_units.json")
MANIFEST_PATH = os.path.join(REPO, "design", "data", "ipo_manual_coverage_manifest.json")
OUT_PATH = os.path.join(REPO, "design", "data", "ipo_casebook.json")

UNITS_SHA = "AA7ECA92B72C3F69298B42288159D7935129A4E29B541170F9A8254A1B54CE17"
MANIFEST_SHA = "D5B7B54EBAE2A94B334456548497B10DD8C0F558E7235F3EB777DA31056FB5F3"
OWNER_SHA = "39DAF4E3DBAA7902E43441BBE17A5184AC2B151474CEF717924469E9454F9862"

NODE = "S-53"
ATTRIBUTION = "attr-satmaps-s53-ipo-casebook-20261004-sub01"

# ---------------------------------------------------------------------------
# Editorial register grouping, reviewed case by case against the case's OWN
# facts. Every basis string below MUST be a verbatim substring of that case's
# facts (asserted below and re-asserted by the fixture suite); a group is never
# assigned without the source sentence it was read from.
#
# Groups (fixed set; the UI filter labels are the acceptance's case families):
#   advance_reported - the source itself cites a positive advance / gain / return
#   failed_base      - the source itself calls it a failure / no longer qualified
#   reset            - the source treats a failed or broken base as a reset
#   demerged         - the source treats a demerged listing as IPO-like
#   relisted         - BSE-to-NSE behavior: NO S-53-owned case exists; the
#                      concept unit S3-CON-11 is anchored to S-42 (cross-ref)
# ---------------------------------------------------------------------------
CASE_GROUPS = {
    "S1-CASE-01": [("advance_reported", "major advance in a bearish environment")],
    "S1-CASE-02": [("advance_reported", "roughly 286% post-listing in 11 weeks")],
    "S1-CASE-05": [("advance_reported", "roughly 40% in five days after breakout")],
    "S1-CASE-06": [("advance_reported", "roughly 50% over the next five days")],
    "S1-CASE-07": [("advance_reported", "roughly 88% in five days after breakout")],
    "S1-CASE-08": [("advance_reported", "roughly 200% from breakout area")],
    "S1-CASE-09": [("advance_reported", "roughly 73% from breakout level")],
    "S1-CASE-11": [("failed_base", "Used as time-compression failure")],
    "S1-CASE-12": [("failed_base", "Used as failure example")],
    "S1-CASE-13": [("failed_base", "Used as failure example")],
    "S1-CASE-14": [("advance_reported", "roughly 250% from breakout area")],
    "S1-CASE-15": [("advance_reported", "roughly 120% after breakout")],
    "S1-CASE-16": [("failed_base", "no longer qualified as an IPO base")],
    "S1-CASE-18": [("advance_reported", "roughly 140% over six months"),
                   ("demerged", "Demerged entity treated as behaving like an IPO")],
    "S1-CASE-19": [("advance_reported", "roughly 100% after IPO-base breakout")],
    "S1-CASE-20": [("advance_reported", "roughly 340% over five months")],
    "S1-CASE-21": [("advance_reported", "roughly 200% over five months")],
    "S1-CASE-22": [("advance_reported", "roughly 450% over six months")],
    "S1-CASE-23": [("advance_reported", "roughly 250% over one year")],
    "S1-CASE-24": [("failed_base", "used to show excessive demand can fail")],
    "S1-CASE-25": [("failed_base", "used as excessive-demand failure example")],
    "S2-CASE-01": [("advance_reported", "reports total return around 109.52%"),
                   ("failed_base", "it failed quickly and was stopped"),
                   ("reset", "a base reset rather than adverse weakness")],
    "S2-CASE-02": [("advance_reported", "reports aggregate returns in both percent and R"),
                   ("reset", "A later reset formed another flat base")],
    "S2-CASE-03": [("advance_reported", "advanced about 67% from listing price in four weeks")],
    "S2-CASE-04": [("advance_reported", "reached roughly 50% gain on average cost")],
    "S2-CASE-05": [("advance_reported", "roughly 62% gain in about 25 trading days")],
    "S2-CASE-06": [("advance_reported", "reported net gain of about 51%")],
    "S2-CASE-07": [("advance_reported", "reached roughly 100% in 23 trading days")],
    "S2-CASE-08": [("advance_reported", "more than 18% portfolio return in about seven days")],
}

CASE_CATEGORIES = [
    {"id": "advance_reported", "label": "Winners - source-reported advance",
     "definition": "The source itself cites a positive advance, gain or return for the case. "
                   "The label restates the source's report; it is not an independent certification, "
                   "a win rate or an edge claim."},
    {"id": "failed_base", "label": "Failed bases / failed breakouts",
     "definition": "The source itself calls the case a failure, a time-compression failure or an "
                   "excessive-demand failure, or says it no longer qualified. Failures are included "
                   "deliberately: this casebook is not a survivor list."},
    {"id": "reset", "label": "Base resets",
     "definition": "The source treats a failed or broken base as a reset that re-times a later "
                   "entry (the S2 evolution note on DMART)."},
    {"id": "demerged", "label": "Demerged entities",
     "definition": "The source treats a demerged listing as behaving like a newly listed IPO."},
    {"id": "relisted", "label": "Relisted (BSE-to-NSE)", "status": "cross_reference_only",
     "definition": "The source's relisted-behavior note (S3-CON-11) is anchored to the S-42 "
                   "explanation registry, not to this casebook; no relisted case with a reported "
                   "outcome exists in the S1-S5 index owned by S-53. The category stays empty and "
                   "is labelled - it is not filled with a fabricated case."},
]

# S3 examples the speaker himself flagged as skipped / failed / harder / missed.
# Same discipline as CASE_GROUPS: the basis must be a verbatim substring.
EXAMPLE_DIFFICULTY = {
    "S3-EX-08": "skipped because of entry location / opportunity cost",
    "S3-EX-12": "Repeated failed/tight entries",
    "S3-EX-13": "possible repeated stop-outs",
    "S3-EX-17": "Harder larger-base setup",
    "S3-EX-19": "avoid low entries with overhead supply",
    "S3-EX-20": "missed higher-time-frame entry because of gap-up",
    "S3-EX-25": "Lower structures are harder",
}

HOLD_FLAG = "eight-week hold (source) kept distinct from undefined eight-week pivot (S-43; DEC-072/073 preserved)"
ADV_FLAG = "advanced-technique class indicated by source"
HOLD_NOTE = ("The eight-week HOLD mentioned in this case is the source's holding period. S-43's "
             "eight-week PIVOT stays an undefined hypothesis (Definition needed / Not tested); "
             "DEC-072/073 preserved. This casebook neither tests nor changes it.")
ADV_NOTE = ("The register marks an advanced-technique class for this case; advanced techniques stay "
            "discretionary and are not evaluated here.")

CHART_LIMITS = [
    {"id": "s1-traderlion-blank", "scope": "S1 TraderLion PDF charts",
     "limit": "The S1 PDF chart images are web-embed placeholders that render blank in the supplied "
              "source. The register carries the textual case facts only; those charts are "
              "unrecoverable from the register and are NOT reconstructed, downloaded or redrawn."},
    {"id": "s5-slide-notes-only", "scope": "S5 chart slides",
     "limit": "Only the source's own chart notes for each slide are in the register; the slide "
              "images are not. No image is reproduced and no candles are drawn from the notes."},
    {"id": "s3-phonetic-spoken", "scope": "S3 transcript chart references",
     "limit": "Stock names are transcribed phonetically and chart references are spoken "
              "descriptions, not data. No chart is reconstructed; the speaker's skip/difficulty "
              "comments are preserved (NOL-AH-03)."},
    {"id": "no-candles-anywhere", "scope": "This casebook, all cases",
     "limit": "The casebook draws no candles at all. The Lab's own dated candle chart (from "
              "admitted payload bars) is the only candle display in this build and is unrelated "
              "to these historical cases."},
]

CHART_STANDING = ("Charts are not reproduced, downloaded or reconstructed in this casebook. "
                  "The atlas shows the source's own chart notes only. No illustration is presented "
                  "as actual candles.")

EVIDENCE_RULE = ("Case outcomes in this casebook are SOURCE-REPORTED: every figure is quoted from "
                 "the S1-S5 sources and attributed to its register unit. They are NOT "
                 "corrected-engine evidence. The S-37 corrected-engine outcome research is a "
                 "separate lane; nothing in this casebook certifies an edge, a win rate or a "
                 "tested result.")

SELECTION_RULE = ("All 33 cases, all 25 examples and all 4 visual notes owned by S-53 in the S-48 "
                  "coverage manifest are included - including every case the source itself calls a "
                  "failure, a skip or a difficulty. This is deliberately NOT a survivor-only "
                  "selection: the failed-base group is a first-class part of the index.")

CHART_RULE = ("Blank / unrecoverable chart limits are preserved: the TraderLion PDF charts are "
              "web-embed placeholders that render blank. No chart is fabricated, downloaded or "
              "reconstructed, and no illustration is presented as actual candles.")

GROUPING_RULE = ("Case groups are an editorial register grouping reviewed case by case against the "
                 "case's own facts; every assignment carries a basis that is a verbatim substring "
                 "of that case's facts (asserted). A case can sit in more than one group - e.g. the "
                 "DMART winner also carries a failed base and a reset.")


def sha256_file(path):
    h = hashlib.sha256()
    with open(path, "rb") as fh:
        for chunk in iter(lambda: fh.read(65536), b""):
            h.update(chunk)
    return h.hexdigest().upper()


def find_substring_fact(facts, basis):
    for fact in facts:
        if basis in fact:
            return fact
    return None


def build_casebook(units_doc, manifest_doc):
    units = units_doc["units"]
    entries = manifest_doc["entries"]
    m53 = {e["uid"]: e for e in entries if e["mapping"]["owning_node"] == NODE}
    s53_units = [u for u in units if u["uid"] in m53]
    assert len(s53_units) == 103, "S-53 unit count drifted: %d" % len(s53_units)

    by_kind = {}
    for u in s53_units:
        by_kind.setdefault(u["kind"], []).append(u)

    # ---- cases -------------------------------------------------------------
    cases = []
    for u in by_kind.get("case", []):
        facts = list(u["payload"].get("facts", []))
        groups = []
        for group, basis in CASE_GROUPS.get(u["uid"], []):
            fact = find_substring_fact(facts, basis)
            assert fact is not None, "group basis not verbatim in %s: %r" % (u["uid"], basis)
            groups.append({"group": group, "basis": basis})
        flags = list(m53[u["uid"]].get("flags", []))
        flag_notes = []
        if HOLD_FLAG in flags:
            flag_notes.append({"flag": HOLD_FLAG, "note": HOLD_NOTE})
        if ADV_FLAG in flags:
            flag_notes.append({"flag": ADV_FLAG, "note": ADV_NOTE})
        cross_refs = []
        if u["uid"] == "S2-CASE-05":
            cross_refs.append({
                "ref": "S1-SEC-15 / S1-CASE-18",
                "note": "The S1 demerged-entities section uses the same company (JUBLINGREA) as "
                        "its example; this S2 case's own facts describe the second-base entry "
                        "sequence, not the demerger.",
            })
        cases.append({
            "uid": u["uid"],
            "layer": u["layer"],
            "title": u["title"],
            "provenance": u["provenance"],
            "fidelityClass": u["fidelity_class"],
            "evidenceClass": "SOURCE_REPORTED",
            "facts": facts,
            "groups": groups,
            "flags": flags,
            "flagNotes": flag_notes,
            "crossRefs": cross_refs,
        })
    assert len(cases) == 33, "case count drifted: %d" % len(cases)
    assigned = {c["uid"] for c in cases}
    assert assigned == set(CASE_GROUPS) | {"S1-CASE-03", "S1-CASE-04", "S1-CASE-10", "S1-CASE-17"}, \
        "CASE_GROUPS coverage drifted"

    # ---- examples ----------------------------------------------------------
    examples = []
    for u in by_kind.get("example", []):
        lesson = u["payload"].get("lesson", "")
        entry = {
            "uid": u["uid"],
            "layer": u["layer"],
            "title": u["title"],
            "provenance": u["provenance"],
            "fidelityClass": u["fidelity_class"],
            "evidenceClass": "SOURCE_REPORTED",
            "lesson": lesson,
            "difficulty": None,
            "sourceNote": "Name transcribed phonetically from the S3 transcript; kept as transcribed "
                          "(extraction limit), never normalised to a guessed ticker.",
        }
        basis = EXAMPLE_DIFFICULTY.get(u["uid"])
        if basis:
            assert basis in lesson, "difficulty basis not verbatim in %s: %r" % (u["uid"], basis)
            entry["difficulty"] = {"basis": basis}
        examples.append(entry)
    assert len(examples) == 25, "example count drifted: %d" % len(examples)

    # ---- visual notes (chart atlas entries) --------------------------------
    visual_notes = []
    for u in by_kind.get("visual", []):
        layer_limit = "s5-slide-notes-only" if u["layer"] == "S5" else "s1-traderlion-blank"
        visual_notes.append({
            "uid": u["uid"],
            "layer": u["layer"],
            "title": u["title"],
            "provenance": u["provenance"],
            "fidelityClass": u["fidelity_class"],
            "evidenceClass": "SOURCE_REPORTED",
            "visualNotes": list(u["payload"].get("visual_notes", [])),
            "chartLimit": "Source chart not reproduced - see chartAtlas.limits (%s)." % layer_limit,
        })
    assert len(visual_notes) == 4, "visual count drifted: %d" % len(visual_notes)

    # ---- sections ----------------------------------------------------------
    sections = [{
        "uid": u["uid"], "layer": u["layer"], "title": u["title"],
        "provenance": u["provenance"], "fidelityClass": u["fidelity_class"],
        "claims": list(u["payload"].get("claims", [])),
    } for u in by_kind.get("section", [])]
    assert len(sections) == 3, "section count drifted: %d" % len(sections)

    # ---- conflicts ---------------------------------------------------------
    conflicts = [{
        "uid": u["uid"], "layer": u["layer"], "title": u["title"],
        "fidelityClass": u["fidelity_class"],
        "text": u["payload"].get("text", ""),
        "note": m53[u["uid"]].get("note", ""),
    } for u in by_kind.get("conflict", [])]
    assert len(conflicts) == 1, "conflict count drifted: %d" % len(conflicts)

    # ---- review template ---------------------------------------------------
    instructions = {u["uid"]: u for u in by_kind.get("instruction", [])}
    caution_groups = [
        {"id": "anti_hindsight", "label": "Hindsight cautions",
         "items": [{"uid": uid, "text": instructions[uid]["payload"]["text"]}
                   for uid in sorted(k for k in instructions if k.startswith("NOL-AH-"))]},
        {"id": "no_overcompression", "label": "Do-not-collapse cautions",
         "items": [{"uid": uid, "text": instructions[uid]["payload"]["text"]}
                   for uid in sorted(k for k in instructions if k.startswith("NOL-OVER-"))]},
        {"id": "controlled_language", "label": "Language rules",
         "items": [{"uid": uid, "text": instructions[uid]["payload"]["text"]}
                   for uid in sorted(k for k in instructions if k.startswith("NOL-LANG-"))]},
        {"id": "source_priority", "label": "Source priority rules",
         "items": [{"uid": uid, "text": instructions[uid]["payload"]["text"]}
                   for uid in sorted(k for k in instructions if k.startswith("NOL-PRIO-"))]},
    ]
    assert sum(len(g["items"]) for g in caution_groups) == 22, "instruction count drifted"

    # chain: the manual's own operating chain; per-step owner read from the
    # manifest (mechanical), never guessed.
    chain_units = {e["uid"]: e for e in entries if e["uid"].startswith("NOL-CHAIN-")}
    chain = []
    for uid in sorted(chain_units):
        e = chain_units[uid]
        chain.append({
            "step": int(uid.rsplit("-", 1)[1]),
            "name": e["title"],
            "uid": uid,
            "ownerNode": e["mapping"]["owning_node"],
        })
    assert len(chain) == 10, "chain length drifted: %d" % len(chain)
    assert chain[-1]["name"] == "POST_TRADE_REVIEW" and chain[-1]["ownerNode"] == NODE, \
        "POST_TRADE_REVIEW must be this node's chain step"

    templates = [u for u in by_kind.get("template", [])]
    fields = [{
        "uid": u["uid"], "name": u["title"],
        "standing": "The register supplies the field name only; the field's content comes from the "
                    "analysis being written. A fact that is not admitted stays unknown (NOL-STEP-01).",
    } for u in templates]
    assert len(fields) == 14, "template field count drifted: %d" % len(fields)

    post_trade_review = {
        "uid": "NOL-CHAIN-10", "name": "POST_TRADE_REVIEW",
        "status": "Definition needed",
        "note": "The register supplies the step name only. No review procedure, threshold or "
                "outcome certification is defined in the S1-S5 register, so this step stays "
                "Definition needed / Not evaluated. The anti-hindsight cautions (NOL-AH-01..04) "
                "and the unknowns field (NOL-OUT-14) apply to any review written with this "
                "template.",
    }

    # ---- category counts (recomputed from the cases; partition asserted) ---
    counts = {}
    for cat in CASE_CATEGORIES:
        counts[cat["id"]] = sum(1 for c in cases if any(g["group"] == cat["id"] for g in c["groups"]))
    multi = sum(1 for c in cases if len(c["groups"]) > 1)
    ungrouped = sum(1 for c in cases if not c["groups"])

    unit_index = [{"uid": u["uid"], "kind": u["kind"], "title": u["title"]}
                  for u in sorted(s53_units, key=lambda x: x["uid"])]

    doc = {
        "meta": {
            "schemaVersion": "ipo-casebook-v1.0",
            "node": NODE,
            "attribution": ATTRIBUTION,
            "sourceRegister": {
                "ownerJsonSha256": OWNER_SHA,
                "unitsSha256": UNITS_SHA,
                "manifestSha256": MANIFEST_SHA,
                "unitCount": units_doc["meta"]["unit_count"],
                "s53UnitCount": len(s53_units),
            },
            "counts": {
                "cases": len(cases),
                "examples": len(examples),
                "visualNotes": len(visual_notes),
                "sections": len(sections),
                "conflicts": len(conflicts),
                "templateFields": len(fields),
                "cautions": sum(len(g["items"]) for g in caution_groups),
                "units": len(unit_index),
                "casesWithGroups": len(cases) - ungrouped,
                "casesInMultipleGroups": multi,
                "casesUngrouped": ungrouped,
            },
            "categoryCounts": counts,
            "evidenceRule": EVIDENCE_RULE,
            "selectionRule": SELECTION_RULE,
            "chartRule": CHART_RULE,
            "groupingRule": GROUPING_RULE,
        },
        "caseCategories": CASE_CATEGORIES,
        "cases": cases,
        "examples": examples,
        "visualNotes": visual_notes,
        "sections": sections,
        "conflicts": conflicts,
        "chartAtlas": {"standing": CHART_STANDING, "limits": CHART_LIMITS},
        "template": {
            "version": "s53-casebook-review-template-v1.0",
            "standing": "Structure only - not an evaluation. No stock is evaluated by this "
                        "template, and no rule, order or signal is created by it.",
            "chain": chain,
            "fields": fields,
            "postTradeReview": post_trade_review,
            "cautions": caution_groups,
        },
        "unitIndex": unit_index,
    }
    return doc


def main():
    for path, expected, label in ((UNITS_PATH, UNITS_SHA, "ipo_manual_units.json"),
                                  (MANIFEST_PATH, MANIFEST_SHA, "ipo_manual_coverage_manifest.json")):
        actual = sha256_file(path)
        if actual != expected:
            print("SHA MISMATCH on %s - refusing to build the casebook" % label)
            print(" expected:", expected)
            print(" actual  :", actual)
            return 1
    units_doc = json.load(open(UNITS_PATH, encoding="utf-8"))
    manifest_doc = json.load(open(MANIFEST_PATH, encoding="utf-8"))
    doc = build_casebook(units_doc, manifest_doc)
    payload = json.dumps(doc, indent=1, ensure_ascii=False)
    os.makedirs(os.path.dirname(OUT_PATH), exist_ok=True)
    with open(OUT_PATH, "w", encoding="utf-8", newline="") as fh:
        fh.write(payload)
    body_sha = hashlib.sha256(payload.encode("utf-8")).hexdigest().upper()
    print("cases:", doc["meta"]["counts"]["cases"],
          "examples:", doc["meta"]["counts"]["examples"],
          "visuals:", doc["meta"]["counts"]["visualNotes"],
          "fields:", doc["meta"]["counts"]["templateFields"],
          "cautions:", doc["meta"]["counts"]["cautions"],
          "units:", doc["meta"]["counts"]["units"])
    print("category counts:", doc["meta"]["categoryCounts"])
    print("ipo_casebook.json sha256:", body_sha)
    print("written:", OUT_PATH)
    return 0


if __name__ == "__main__":
    sys.exit(main())
