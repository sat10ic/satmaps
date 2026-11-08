"""S-40 source-fidelity and axis-math checks (build-graph node S-40).

Node S-40 (G6 - existing TODAY-to-Plans comparison lanes). Spec: consolidated
spec sec 18.1 Image3; handoff S40 items 1-4. Presentation-only.

What this suite proves, stdlib only, no product data written:

  1. the frozen build input csv still matches its sha, and the S-40 staging
     artifact exists under its unique name;
  2. the artifact-embedded ui/js/today.js and ui/css/hero.css are the working
     tree's files: after CRLF normalisation the ONLY difference against the
     accepted S-53 artifact's embedded copies is ONE inserted block per file
     (no delete, no replace) - the S-40 addition - which proves the tabs, the
     five Moves renderer and every other line of today.js are byte-identical
     to their accepted states;
  3. the inserted today.js block wires renderPlanComparison into renderP,
     reads the same plans array (p.lv from planFor), normalises with the
     documented formula, and contains NO sizing / ranking / 2R arithmetic;
  4. the artifact payload carries the frozen session, the FZ names, and each
     plan symbol's raw plan fields; the expected ADR distances are recomputed
     from those fields (E3 retest entry = pivot under the BEAR default) and
     written to views/audit/s40/axis_expectations.json for the DOM suite to
     compare against the rendered marks;
  5. the artifact's inlined CSS carries the S-40 p-compare rules;
  6. the Moves cap (TOP = 5) and the two-tab wiring are present in source.

Usage: C:/Users/satta/AppData/Local/Programs/Python/Python314/python.exe tools/test_s40_plans_compare.py
Attribution-ID: attr-satmaps-s40-plans-compare-20261004-sub01
"""
import difflib
import hashlib
import json
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
ARTIFACT = ROOT / "views" / "staging" / "s40_plans_compare_20261004_hermes_sub01.html"
BASELINE_ARTIFACT = ROOT / "views" / "staging" / "s53_ipo_casebook_20261004_hermes_sub01.html"
AUDIT = ROOT / "views" / "audit" / "s40"
FROZEN_CSV = ROOT / ".." / "data" / "bhavcopy" / "sec_bhavdata_full_02102026.csv"
FROZEN_CSV_SHA = "A59EF1A612ABD664C4D002B2819C8E4E6764AD6BB8923764B3070BED2D10E336"
SESSION = "2026-10-01"
FZ_EXPECTED = ["UNIPARTS", "MRPL", "OMAXE"]

TODAY_JS = (ROOT / "ui/js/today.js").read_text(encoding="utf-8")
HERO_CSS = (ROOT / "ui/css/hero.css").read_text(encoding="utf-8")
APP_JS = (ROOT / "ui/js/app.js").read_text(encoding="utf-8")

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


def norm(s):
    return s.replace("\r\n", "\n").rstrip("\n")


def extract_between(text, start_marker, end_marker, include_start=False):
    i = text.find(start_marker)
    if i < 0:
        return None
    i2 = i if include_start else i + len(start_marker)
    j = text.find(end_marker, i2)
    if j < 0:
        return None
    return text[i2:j]


def extract_payload(html):
    prefix = "window.DATA = "
    start = html.find(prefix)
    if start < 0:
        return None
    start += len(prefix)
    depth = 0
    quoted = False
    escaped = False
    end = start
    n = len(html)
    while end < n:
        c = html[end]
        if quoted:
            if escaped:
                escaped = False
            elif c == "\\":
                escaped = True
            elif c == '"':
                quoted = False
        elif c == '"':
            quoted = True
        elif c == "{":
            depth += 1
        elif c == "}":
            depth -= 1
            if depth == 0:
                end += 1
                break
        end += 1
    return json.loads(html[start:end])


def single_insert_only(old_text, new_text):
    """True + inserted lines when new_text differs from old_text by exactly one
    inserted block and nothing else (no deletes, no replaces)."""
    a = old_text.split("\n")
    b = new_text.split("\n")
    sm = difflib.SequenceMatcher(a=a, b=b, autojunk=False)
    inserted = []
    for tag, i1, i2, j1, j2 in sm.get_opcodes():
        if tag == "equal":
            continue
        if tag == "insert":
            inserted.extend(b[j1:j2])
            continue
        return False, None
    return (len(inserted) > 0), inserted


# ---- 1. frozen input + artifact presence -------------------------------------
check(FROZEN_CSV.is_file() and sha256_file(FROZEN_CSV) == FROZEN_CSV_SHA,
      "frozen build input csv sha unchanged")
check(ARTIFACT.is_file() and ARTIFACT.stat().st_size > 30_000_000,
      "S-40 staging artifact exists under its unique name (%s)" % ARTIFACT.name)
check(BASELINE_ARTIFACT.is_file(), "accepted S-53 baseline artifact present")

artifact_html = None
if ARTIFACT.is_file():
    artifact_html = ARTIFACT.read_bytes().decode("utf-8", errors="replace")

baseline_html = BASELINE_ARTIFACT.read_bytes().decode("utf-8", errors="replace") if BASELINE_ARTIFACT.is_file() else ""

# ---- 2. embedded source == working tree (single insertion each) ---------------
def script_block(text, header):
    """Slice the <script> block whose content starts with `header`."""
    marker = "<script>\r\n" + header
    i = text.find(marker)
    if i < 0:
        return None
    j = text.find("</script>", i)
    if j < 0:
        return None
    return text[i + len("<script>\r\n"):j]


if artifact_html:
    emb_today = script_block(artifact_html, "/* ui/js/today.js")
    emb_css = extract_between(artifact_html, "/* ---- hero.css ---- */\r\n", "/* ---- lab.css ---- */")
    check(emb_today is not None and emb_css is not None,
          "artifact carries the inlined today.js and hero.css blocks")
    if emb_today and emb_css:
        check(norm(emb_today) == norm(TODAY_JS),
              "artifact-embedded today.js is byte-equal to the working tree (CRLF-normalised)")
        check(norm(emb_css) == norm(HERO_CSS),
              "artifact-embedded hero.css is byte-equal to the working tree (CRLF-normalised)")
    if baseline_html:
        base_today = script_block(baseline_html, "/* ui/js/today.js")
        base_css = extract_between(baseline_html, "/* ---- hero.css ---- */\r\n", "/* ---- lab.css ---- */")
        check(base_today is not None and "renderPlanComparison" not in base_today,
              "the accepted S-53 artifact does not carry the S-40 block (delta is genuinely new)")
        if base_today and emb_today:
            ok_t, ins_t = single_insert_only(norm(base_today), norm(emb_today))
            check(ok_t, "today.js delta vs the accepted S-53 artifact is exactly ONE inserted block")
            if ins_t:
                ins_join = "\n".join(ins_t)
                check("S-40" in ins_join and "function renderPlanComparison(host, plans)" in ins_join
                      and "renderPlanComparison(host, plans);" in ins_join,
                      "the today.js insertion is the S-40 comparison block (wired into renderP)")
        if base_css and emb_css:
            ok_c, ins_c = single_insert_only(norm(base_css), norm(emb_css))
            check(ok_c, "hero.css delta vs the accepted S-53 artifact is exactly ONE inserted block")
            if ins_c:
                ins_join_c = "\n".join(ins_c)
                check("S-40" in ins_join_c and ".p-compare" in ins_join_c and ".p-lane-mark" in ins_join_c,
                      "the hero.css insertion is the S-40 p-compare style block")

# ---- 3. source checks on the inserted block ----------------------------------
m = re.search(r"function renderPlanComparison\(host, plans\) \{(.*?)\n  \}\n", TODAY_JS, re.S)
check(m is not None, "renderPlanComparison function present in today.js source")
if m:
    block = m.group(1)
    check("const lv = (p && p.lv) || null;" in block,
          "lanes read the SAME planFor result the plan rows printed (p.lv), never a second reader")
    check("const dist = (v) => (((v - px) / px) * 100) / adr;" in block,
          "ONE normalization formula: (level - close) / close * 100 / adr20")
    check("const adr = isNum(r.adr20) ? r.adr20 : (isNum(r.atrp20) ? r.atrp20 : null);" in block,
          "denominator is the row's own ADR20 (atrp20 fallback), null when absent")
    check('"reference: tonight\'s close = 0 · denominator: the row\'s own ADR20' in block,
          "axis caption NAMES its reference and denominator")
    check("one axis, in ADR" in block, "axis caption names the unit (ADR)")
    check("ADR below close" in block and "ADR above close" in block,
          "distances print as words (below/above close), never signed numbers")
    check("p-lane-mark-close" in block and "p-lane-mark-stop" in block
          and "p-lane-mark-entry" in block and "p-lane-mark-target" in block,
          "raw levels get close/stop/entry/target marks on the shared axis")
    check("rupee(px)" in block and "rupee(lv.stop)" in block and "rupee(lv.entryPrice)" in block,
          "raw rupee levels stay visible on every lane")
    check("withheld" in block and "no-plan" in block and "no-adr" in block and "no-close" in block,
          "missing / withheld / no-plan states are classified, not dropped")
    # no invented sizing / ranking / 2R arithmetic inside the block
    banned = ["lv.shares", "riskRupees", "lv.capital", "STATE.capital", ".sort(", "qScore",
              "confidence", "2R", "entryBand", "trailing", "history"]
    hit = [b for b in banned if b in block]
    check(not hit, "no sizing/ranking/2R/history arithmetic in the comparison block (banned hits: %s)" % hit)
    check("* 2" not in block.replace("* 100", "").replace("* 2.5", ""),
          "no doubling arithmetic (no fabricated 2R target)")

check("const TOP = 5, PER_THEME = 2;" in APP_JS, "discoveryModel still caps the Moves strip at five entries")
check(TODAY_JS.count('el("button", "today-rail-tab"') == 2, "exactly two rail tabs are created")
check(TODAY_JS.index('"today-rail-tab", "Moves"') < TODAY_JS.index('"today-rail-tab", "Plans"'),
      "the two tabs are created in Moves-then-Plans order")
check("renderDiscovery(movesPanel);" in TODAY_JS and "renderP(plansPanel);" in TODAY_JS,
      "both existing panels still render into their own panels")

# ---- 4. payload checks + axis expectations -----------------------------------
if artifact_html:
    payload = extract_payload(artifact_html)
    check(payload is not None and payload.get("session") == SESSION,
          "artifact payload parses and carries session %s" % SESSION)
    if payload:
        fz = (payload.get("fzZone") or {}).get("names") or []
        check(fz == FZ_EXPECTED, "FZ names unchanged: %s" % fz)
        rows = payload.get("rows") or {}
        cols = rows.get("cols") or []
        data = rows.get("data") or []
        idx = {c: i for i, c in enumerate(cols)}
        by_sym = {r[idx["s"]]: r for r in data} if "s" in idx else {}

        expectations = {
            "session": SESSION,
            "artifact": ARTIFACT.name,
            "unit": "ADR",
            "formula": "(level - close) / close * 100 / adr20",
            "reference": "tonight's close = 0",
            "denominator": "row.adr20 (20-session average daily range, a percent of price)",
            "entry_basis": "E3 retest (BEAR default) -> entry = planPivot",
            "note": "withheld/refusal states are resolved at runtime by the DOM suite; "
                    "these are the per-symbol ADR values for every symbol that plots",
            "symbols": {},
        }
        all_ok = True
        for sym in FZ_EXPECTED:
            r = by_sym.get(sym)
            if r is None:
                all_ok = False
                continue
            px = r[idx["px"]]
            adr = r[idx["adr20"]]
            pivot = r[idx["planPivot"]]
            stop = r[idx["planStop"]]
            target = r[idx["planTarget"]]
            entry = pivot  # E3 retest default under BEAR
            d = lambda v: ((v - px) / px * 100.0) / adr
            rr = (target - entry) / (entry - stop)
            expectations["symbols"][sym] = {
                "px": px, "adr20": adr, "stop": stop, "entry": entry, "target": target,
                "adr_stop": round(d(stop), 3), "adr_entry": round(d(entry), 3),
                "adr_target": round(d(target), 3), "rr": round(rr, 3),
                "stop_lt_pivot": stop < pivot,
            }
        check(all_ok and len(expectations["symbols"]) == 3,
              "all three FZ symbols carry px/adr20/planPivot/planStop/planTarget")
        AUDIT.mkdir(parents=True, exist_ok=True)
        (AUDIT / "axis_expectations.json").write_text(
            json.dumps(expectations, indent=1), encoding="utf-8")
        print("[info] wrote views/audit/s40/axis_expectations.json")

# ---- 5. the artifact's inlined CSS carries the S-40 rules --------------------
if artifact_html:
    check("/* ── S-40 · \"Plan comparison\"" in artifact_html and ".p-compare-axis-note" in artifact_html,
          "artifact inlined CSS carries the S-40 p-compare rules")

print("")
print("RECEIPT: %d passed, %d failed" % (checks - len(fails), len(fails)))
raise SystemExit(1 if fails else 0)
