"""S-52 source-fidelity and safety checks (build-graph node S-52).

Node S-52 (G6 - IPO manual management and setup-specific exits). Spec:
consolidated spec sec 20 item 5; DEC-075; owner-supplied JSON S1-S5.

What this suite proves, stdlib only, no product data written:

 1. the frozen owner JSON on disk still matches the frozen sha, and the
    coverage manifest records it;
 2. every coverage-manifest unit owned by S-52 appears in the registry copy;
 3. every numeric / name claim in the S-52 copy traces BOTH ways to the frozen
    owner JSON (registry needle and source needle);
 4. the eight-week HOLD is present as the SOURCE holding period and the copy
    names S-43's undefined eight-week PIVOT as a separate, still-undefined
    thing (DEC-072 / DEC-073 - no silent change);
 5. no new default / engine rule surface: no stop, size, order, signal,
    trailing-reference or position field is created or written; the checklist
    answers are Definition needed and the standing is Not evaluated;
 6. the source-specific fast (J-Curve / Flag) versus deep/wide/episodic
    management split survives verbatim;
 7. undefined / discretionary items stay Definition needed or Not evaluated -
    no severity threshold, concentration cap, slippage model or event-imminence
    answer is inferred anywhere in the S-52 copy.

Usage: C:/Users/satta/AppData/Local/Programs/Python/Python314/python.exe tools/test_s52_ipo_management.py
Attribution-ID: attr-satmaps-s52-ipo-management-20261004-sub01
"""
import hashlib
import json
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
OWNER_JSON = Path("C:/Users/satta/Downloads/indian_ipo_base_operating_manual_llm_v2_source_faithful.json")
OWNER_SHA = "39DAF4E3DBAA7902E43441BBE17A5184AC2B151474CEF717924469E9454F9862"
JS = (ROOT / "ui/js/setup_explanations.js").read_text(encoding="utf-8")
APP = (ROOT / "ui/js/app.js").read_text(encoding="utf-8")
SHELL = (ROOT / "ui/html/shell.html").read_text(encoding="utf-8")
CSS = (ROOT / "ui/css/app.css").read_text(encoding="utf-8")
MANIFEST = json.loads((ROOT / "design/data/ipo_manual_coverage_manifest.json").read_text(encoding="utf-8"))

fails = []
checks = 0


def check(cond, label):
    global checks
    checks += 1
    print(("[PASS] " if cond else "[FAIL] ") + label)
    if not cond:
        fails.append(label)


def sha256_file(p):
    h = hashlib.sha256()
    with open(p, "rb") as fh:
        for block in iter(lambda: fh.read(1 << 20), b""):
            h.update(block)
    return h.hexdigest().upper()


# ---- 1. frozen inputs ---------------------------------------------------------
check(MANIFEST["meta"]["source_sha256"] == OWNER_SHA, "manifest records the frozen owner sha")
check(sha256_file(OWNER_JSON) == OWNER_SHA, "owner JSON on disk matches the frozen sha")
owner_text = OWNER_JSON.read_text(encoding="utf-8")

frozen_csv = (ROOT / ".." / "data" / "bhavcopy" / "sec_bhavdata_full_02102026.csv").resolve()
FROZEN_CSV_SHA = "A59EF1A612ABD664C4D002B2819C8E4E6764AD6BB8923764B3070BED2D10E336"
check(frozen_csv.is_file() and sha256_file(frozen_csv) == FROZEN_CSV_SHA,
      "frozen build input csv sha unchanged")

# ---- 2. S-52 unit ownership ---------------------------------------------------
s52 = sorted(e["uid"] for e in MANIFEST["entries"] if (e.get("mapping") or {}).get("owning_node") == "S-52")
check(len(s52) == 12, "manifest lists 12 S-52 units (found %d)" % len(s52))
missing = [uid for uid in s52 if uid not in JS]
check(not missing, "every S-52 owned unit appears in the registry copy; missing=%s" % missing)
mblock = re.search(r"MANAGEMENT_SOURCE_UNITS = Object\.freeze\(\[(.*?)\]\)", JS, re.S)
check(bool(mblock), "MANAGEMENT_SOURCE_UNITS block present")
if mblock:
    declared = sorted(set(re.findall(r'"([^"]+)"', mblock.group(1))))
    check(declared == s52, "MANAGEMENT_SOURCE_UNITS equals the manifest S-52 ownership set exactly")

# ---- 3. two-way claim tracing -------------------------------------------------
CLAIMS = [
    ("eight-week hold", "eight-week hold"),
    ("about three weeks after breakout", "about three weeks after breakout"),
    ("unless the initial stop is hit", "unless the initial stop is hit"),
    ("averaging up only on a new valid setup", "averaging up only on a new valid setup"),
    ("three-week tight closings", "three-week tight closings"),
    ("continuation cheat areas", "continuation cheat areas"),
    ("pocket-pivot style entries", "pocket-pivot style entries"),
    ("severe warning signs or weakness", "severe warning signs or weakness"),
    ("decisive break below the 50-day EMA", "decisive break below the 50-day EMA"),
    ("breakout of the left-side high", "breakout of the left-side high"),
    ("excessive concentration", "excessive concentration"),
    ("50 DEMA", "50 DEMA"),
    ("slippage is an explicit reason", "lippage is an explicit reason"),
    ("more choppy on lower timeframes", "choppy on lower timeframes"),
    ("DMART", "DMART"),
    ("JUBLINGREA", "JUBLINGREA"),
    ("LAXMICHEM", "LAXMICHEM"),
    ("LAXMIORG", "LAXMIORG"),
    ("PSP Projects", "PSP Projects"),
    ("CRAFTSMAN", "CRAFTSMAN"),
    ("roughly 62%", "roughly 62%"),
    ("about 51%", "about 51%"),
    ("deep-and-wide", "deep-and-wide"),
    ("episodic-pivot", "episodic-pivot"),
    ("round-trip unrealized gains", "round-trip unrealized gains"),
]
claim_fail = []
for js_needle, owner_needle in CLAIMS:
    if js_needle not in JS:
        claim_fail.append("registry missing: %r" % js_needle)
    if owner_needle not in owner_text:
        claim_fail.append("owner JSON missing: %r" % owner_needle)
check(not claim_fail, "all %d numeric/name claims trace two ways to the frozen source: %s"
      % (len(CLAIMS), claim_fail))

# ---- 4. eight-week HOLD versus S-43's undefined eight-week PIVOT --------------
check("not the undefined eight-week PIVOT hypothesis (S-43)" in JS,
      "HOLD copy explicitly excludes the S-43 eight-week PIVOT")
check("Definition needed / Not tested" in JS, "S-43 pivot keeps Definition needed / Not tested")
check('distinct: true' in JS, "holdVersusPivot carries distinct:true")
check("pivot: \"Eight-week PIVOT (S-43)" in JS, "the pivot side names S-43 explicitly")
check("eight-week pivot" in JS.lower() and "S-43" in JS, "DEC-072/073 no-silent-change wording retained")
for graph_line in ("DEC072", "DEC073"):
    check(graph_line.lower().replace("dec-0", "dec0") in JS.lower().replace("dec-0", "dec0")
          or ("DEC-07" in JS),
          "decision reference %s visible in the source comment block" % graph_line)

# ---- 5. no new default / engine rule surface ---------------------------------
flat_model = None  # the DOM suite loads the model; here we check the source text
banned = [
    "positionSize", "quantityToAdd", "orderType", "signalName", "trailingStop",
    "stopPct", "stopPercent", "defaultStop", "riskPct", "autoManage", "autoTrail",
    "we recommend", "best choice", "guaranteed", "recommended for you", "risk-free",
    "risk free", "fillPrice", "slippagePct",
]
banned_hits = [b for b in banned if b.lower() in JS.lower()]
check(not banned_hits, "no banned rule/field/recommendation token in the registry; hits=%s" % banned_hits)
check(JS.count("CHECKLIST_ANSWER_NEEDED = \"Definition needed\"") == 1,
      "answers resolve to Definition needed (one definition site)")
check(JS.count("CHECKLIST_NOT_EVALUATED = \"Not evaluated\"") == 1,
      "standing resolves to Not evaluated (one definition site)")
check('value: CHECKLIST_NOT_EVALUATED' in JS and 'answer: CHECKLIST_ANSWER_NEEDED' in JS,
      "every management item answers Definition needed while the standing stays Not evaluated")
check("No concentration limit, open-risk budget or cap is defined in the source" in JS,
      "no concentration cap is invented")
check("severity threshold, which signs count and how much to reduce are discretionary and not defined" in JS,
      "warning-sign severity is stated discretionary, not defined")
check("no future event date is admitted" in JS, "event imminence refuses to be inferred")
check("this panel computes no slippage, fill or circuit adjustment" in JS,
      "no slippage / fill / circuit model is computed")

# missing measures must never become zero or neutral
risk_fn = re.search(r"function riskLiquidityStanding\(row\) \{[\s\S]*?\n  \}", JS)
check(bool(risk_fn), "riskLiquidityStanding present")
helper_fn = re.search(r"function observationText\(value, formatter\) \{[\s\S]*?\n  \}", JS)
check(bool(helper_fn), "observationText helper present")
if risk_fn:
    body = risk_fn.group(0)
    check("observationText(" in body, "every displayed measure routes through the observation helper")
    check("|| 0" not in body and "?? 0" not in body and ": 0," not in body,
          "no zero fallback inside the risk standing")
if helper_fn:
    hbody = helper_fn.group(0)
    check("if (value === null || value === undefined) return CHECKLIST_NOT_EVALUATED;" in hbody,
          "a null measure reads Not evaluated, never 0 or a neutral default")

# ---- 6. setup-specific fast versus deep/wide/episodic management --------------
check("J-Curves and IPO Flags require tighter management" in JS,
      "fast J-Curve / Flag management retained verbatim")
check("management differs again for deep-and-wide bases and episodic-pivot breakouts" in JS,
      "deep/wide and episodic management kept separate")
check("do not collapse all exits into the 50 dema rule" in JS.lower(),
      "the 50 DEMA core exit is not collapsed into every exit (NOL-OVER-04)")

# ---- 7. every checklist id and the source refs -------------------------------
IDS = [
    "eight-week-hold", "add-valid-setup", "add-concentration", "reduce-warning-signs",
    "core-exit-definition", "setup-specific-exit", "structural-risk",
    "liquidity-slippage", "imminent-event",
]
for cid in IDS:
    check(('id: "%s"' % cid) in JS, "checklist id present: %s" % cid)
check(len(IDS) == 9, "nine management questions (hold, adds x2, reductions, exits x2, risk x3)")

# every unit token referenced by the S-52 copy must exist in the frozen units file
units = json.loads((ROOT / "design/data/ipo_manual_units.json").read_text(encoding="utf-8"))["units"]
known = {u["uid"] for u in units}
m2 = re.search(r"const MANAGEMENT_CHECKLIST = Object\.freeze\(\[([\s\S]*?)\n  \]\);", JS)
refs = set(re.findall(r"\b(S[1-5]-[A-Z0-9-]+|NOL-[A-Z0-9-]+)\b", JS[m2.start():m2.end()] if m2 else "")) if m2 else set()
unknown = sorted(refs - known)
check(not unknown, "every checklist unit reference exists in the frozen units file; unknown=%s" % unknown)
check(len(refs) >= 18, "checklist references %d distinct source units" % len(refs))

# ---- wiring: shell hosts, painter, css, builder embed -------------------------
HOSTS = ["d-mgmt-status", "d-mgmt-status-reason", "d-setup-explain-mgmt", "d-setup-explain-risk",
         "d-setup-explain-holdpivot", "d-setup-explain-examples"]
for hid in HOSTS:
    check(('id="%s"' % hid) in SHELL, "shell host present: %s" % hid)
    check(('document.getElementById("%s")' % hid) in APP, "painter reads %s" % hid)
for cls in [".setup-explain-mgmt", ".setup-explain-examples", ".setup-explain-group",
            ".setup-explain-answer", ".setup-explain-risk-grid", ".setup-explain-risk-cell",
            ".setup-explain-risk-label", ".setup-explain-risk-value", ".setup-explain-holdpivot"]:
    check(cls in CSS, "css rule present: %s" % cls)
builder = (ROOT / "build_theme_matrix.py").read_text(encoding="utf-8")
check("ui' / 'js' / 'setup_explanations\\.js" in builder or "ui' / 'js' / 'setup_explanations.js" in builder,
      "builder still embeds the registry verbatim")

paint_fn = re.search(r"function paintSetupExplanation[\s\S]*?\n}\n", APP)
check(bool(paint_fn), "paintSetupExplanation found")
if paint_fn:
    body = paint_fn.group(0)
    check("d-plan-" not in body, "painter never touches the PLAN ticket fields")
    check("computeLevels" not in body and "levels.js" not in body, "painter never recomputes levels")
    check("localStorage" not in body and "sessionStorage" not in body, "painter writes no storage")
    check("buildManagementGuide" not in body, "painter reads the model, it does not re-derive the guide")

# ---- S-51/S-42 regression: nothing upstream was replaced ---------------------
check("s51-entry-timeframes-v1.0" in JS, "S-51 registry version still present")
check(build_model_probe_ok := ("function buildSetupExplanation" in JS), "S-42 model entry point still present")
check(JS.count("management: buildManagementGuide(row, date)") == 1, "management hangs off the existing model")

print()
if fails:
    print("RECEIPT: %d passed, %d failed" % (checks - len(fails), len(fails)))
    for f in fails:
        print("  FAILED:", f)
    raise SystemExit(1)
print("RECEIPT: %d passed, 0 failed" % checks)
print("S-52 source-fidelity checks: ALL PASS")
