"""S-53 IPO casebook source-fidelity, coverage and safety checks (build-graph node S-53).

Node S-53 (G6 - IPO manual casebook, chart atlas and review). Spec: consolidated
spec sec 20 item 6; DEC-075; owner-supplied JSON S1-S5. Stdlib only; writes no
product data.

What this suite proves:

 1. the frozen register inputs on disk still match their pinned sha256 values,
    and a FRESH in-process build equals the on-disk casebook (deterministic,
    current - never a stale hand-edit);
 2. coverage: all 103 S-53-owned register units appear exactly once, with the
    declared counts (33 cases / 25 examples / 4 visual notes / 3 sections /
    1 conflict / 14 template fields / 22 cautions / POST_TRADE_REVIEW);
 3. verbatim fidelity: every case fact, example lesson, visual note, section
    claim, conflict text and caution text equals the register's own text;
 4. grouping discipline: every case-group basis is a verbatim substring of that
    case's own facts; the failure / skip / difficulty items are present
    (no survivor-only selection);
 5. chart limits: nothing reproduced, downloaded or reconstructed; no candle,
    OHLC, SVG or image data anywhere in the casebook; every visual note carries
    its chart limit;
 6. source versus engine: every case outcome is SOURCE_REPORTED; corrected
    engine (S-37) evidence is explicitly NOT this casebook;
 7. undefined stays undefined: POST_TRADE_REVIEW is Definition needed; the
    relisted category is a labelled cross-reference (S3-CON-11 -> S-42), never
    a fabricated case; the template is structure only;
 8. safety: no rule / order / signal / size / stop / target field or
    recommendation wording is created anywhere in the casebook;
 9. wiring: lab.js renders the casebook into the existing IPO Lab shell,
    lab.css styles it, and build_theme_matrix.py embeds it as payload.ipoCasebook
    with the missing-file key-absent contract.

Usage: C:/Users/satta/AppData/Local/Programs/Python/Python314/python.exe tools/test_s53_ipo_casebook.py
Attribution-ID: attr-satmaps-s53-ipo-casebook-20261004-sub01
"""
import hashlib
import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))
import build_ipo_casebook as B  # noqa: E402

UNITS_PATH = ROOT / "design/data/ipo_manual_units.json"
MANIFEST_PATH = ROOT / "design/data/ipo_manual_coverage_manifest.json"
CASEBOOK_PATH = ROOT / "design/data/ipo_casebook.json"
GRAPH_PATH = ROOT / "design/build_graph_spec_v1.json"
LAB_JS = (ROOT / "ui/js/lab.js").read_text(encoding="utf-8")
LAB_CSS = (ROOT / "ui/css/lab.css").read_text(encoding="utf-8")
BUILDER = (ROOT / "build_theme_matrix.py").read_text(encoding="utf-8")

UNITS_SHA = "AA7ECA92B72C3F69298B42288159D7935129A4E29B541170F9A8254A1B54CE17"
MANIFEST_SHA = "D5B7B54EBAE2A94B334456548497B10DD8C0F558E7235F3EB777DA31056FB5F3"
OWNER_SHA = "39DAF4E3DBAA7902E43441BBE17A5184AC2B151474CEF717924469E9454F9862"
HOLD_FLAG = "eight-week hold (source) kept distinct from undefined eight-week pivot (S-43; DEC-072/073 preserved)"
ADV_FLAG = "advanced-technique class indicated by source"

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


def walk(node, path, keys_out, strings_out):
    if isinstance(node, dict):
        for k, v in node.items():
            keys_out.append((path + "/" + str(k), str(k)))
            walk(v, path + "/" + str(k), keys_out, strings_out)
    elif isinstance(node, list):
        for i, v in enumerate(node):
            walk(v, path + "/" + str(i), keys_out, strings_out)
    elif isinstance(node, str):
        strings_out.append((path, node))


# ---- load --------------------------------------------------------------------
units_doc = json.loads(UNITS_PATH.read_text(encoding="utf-8"))
manifest_doc = json.loads(MANIFEST_PATH.read_text(encoding="utf-8"))
disk_text = CASEBOOK_PATH.read_text(encoding="utf-8")
doc = json.loads(disk_text)
units = {u["uid"]: u for u in units_doc["units"]}
m53 = {e["uid"]: e for e in manifest_doc["entries"] if e["mapping"]["owning_node"] == "S-53"}

# =============================== 1. frozen inputs + determinism ================
check(sha256_file(UNITS_PATH) == UNITS_SHA, "units json sha256 still matches the S-48 pin")
check(sha256_file(MANIFEST_PATH) == MANIFEST_SHA, "coverage manifest sha256 still matches the S-48 pin")
meta = doc.get("meta", {})
src = meta.get("sourceRegister", {})
check(src.get("ownerJsonSha256") == OWNER_SHA, "casebook records the frozen owner JSON sha")
check(src.get("unitsSha256") == UNITS_SHA and src.get("manifestSha256") == MANIFEST_SHA,
      "casebook records the frozen units/manifest shas")
check(src.get("unitCount") == 253 and src.get("s53UnitCount") == 103,
      "casebook records 253 register units, 103 owned by S-53")
fresh = B.build_casebook(units_doc, manifest_doc)
check(json.dumps(fresh, sort_keys=True) == json.dumps(doc, sort_keys=True),
      "on-disk casebook equals a fresh in-process build (deterministic, current)")
check("T00:00" not in disk_text and not re.search(r"\d{4}-\d{2}-\d{2}T\d{2}:", disk_text),
      "casebook carries no generated-at / clock timestamps")
check(meta.get("schemaVersion") == "ipo-casebook-v1.0" and meta.get("node") == "S-53",
      "casebook schema/version and node stamp")

# =============================== 2. coverage ==================================
unit_index = doc.get("unitIndex", [])
idx_uids = [u["uid"] for u in unit_index]
check(len(idx_uids) == 103 and len(set(idx_uids)) == 103, "unitIndex holds 103 unique units")
check(set(idx_uids) == set(m53), "unitIndex uids equal the S-53 manifest ownership set")
check(len(unit_index) == len(m53), "no unit is missing and none is duplicated")

counts = meta.get("counts", {})
cases = doc.get("cases", [])
examples = doc.get("examples", [])
visuals = doc.get("visualNotes", [])
sections = doc.get("sections", [])
conflicts = doc.get("conflicts", [])
template = doc.get("template", {})
fields = template.get("fields", [])
cautions = template.get("cautions", [])
ptr = template.get("postTradeReview", {})
check(len(cases) == 33 and counts.get("cases") == 33, "33 cases (declared == actual)")
check(len(examples) == 25 and counts.get("examples") == 25, "25 examples (declared == actual)")
check(len(visuals) == 4 and counts.get("visualNotes") == 4, "4 visual notes (declared == actual)")
check(len(sections) == 3 and len(conflicts) == 1, "3 sections and 1 conflict register entry")
check(len(fields) == 14 and counts.get("templateFields") == 14, "14 template fields")
check(sum(len(g.get("items", [])) for g in cautions) == 22 and counts.get("cautions") == 22,
      "22 caution items across the four caution groups")

covered = set()
for c in cases:
    covered.add(c["uid"])
for e in examples:
    covered.add(e["uid"])
for v in visuals:
    covered.add(v["uid"])
for s in sections:
    covered.add(s["uid"])
for c in conflicts:
    covered.add(c["uid"])
for f in fields:
    covered.add(f["uid"])
for g in cautions:
    for item in g.get("items", []):
        covered.add(item["uid"])
covered.add(ptr.get("uid"))
check(covered == set(m53), "every S-53-owned unit appears exactly once across the casebook sections")
check(counts.get("units") == 103, "meta counts.units == 103")

# =============================== 3. verbatim fidelity =========================
case_verbatim = all(c.get("facts") == units[c["uid"]]["payload"].get("facts") for c in cases)
check(case_verbatim, "every case fact list equals the register text, verbatim")
ex_verbatim = all(e.get("lesson") == units[e["uid"]]["payload"].get("lesson") for e in examples)
check(ex_verbatim, "every example lesson equals the register text, verbatim")
vis_verbatim = all(v.get("visualNotes") == units[v["uid"]]["payload"].get("visual_notes") for v in visuals)
check(vis_verbatim, "every visual note list equals the register text, verbatim")
sec_verbatim = all(s.get("claims") == units[s["uid"]]["payload"].get("claims") for s in sections)
check(sec_verbatim, "every section claim list equals the register text, verbatim")
conf_verbatim = all(c.get("text") == units[c["uid"]]["payload"].get("text") for c in conflicts)
check(conf_verbatim, "the conflict text equals the register text, verbatim")
cautions_ok = all(item.get("text") == units[item["uid"]]["payload"].get("text")
                  for g in cautions for item in g.get("items", []))
check(cautions_ok, "every caution text equals the register instruction text, verbatim")
check(all(f.get("name") == units[f["uid"]]["title"] for f in fields),
      "every template field name equals its register unit title")
check(all(u["kind"] == units[u["uid"]]["kind"] for u in unit_index), "unitIndex kinds match the register")
check(all(c.get("provenance") == units[c["uid"]]["provenance"] for c in cases),
      "every case keeps its register provenance (pages/source)")
check(all(c.get("fidelityClass") == units[c["uid"]]["fidelity_class"] for c in cases),
      "every case keeps its register fidelity class")

# =============================== 4. grouping discipline =======================
basis_ok = True
bad_basis = []
for c in cases:
    for g in c.get("groups", []):
        if g["basis"] not in " ".join(c["facts"]):
            basis_ok = False
            bad_basis.append((c["uid"], g["basis"]))
check(basis_ok, "every group basis is a verbatim substring of the case's own facts" + (
    "" if basis_ok else " :: %r" % bad_basis))

def members(group_id):
    return {c["uid"] for c in cases if any(g["group"] == group_id for g in c.get("groups", []))}

failed = members("failed_base")
check({"S1-CASE-11", "S1-CASE-12", "S1-CASE-13", "S1-CASE-16", "S1-CASE-24", "S1-CASE-25",
       "S2-CASE-01"} <= failed, "all seven source-called failures sit in the failed_base group")
check("Used as failure example" in " ".join(units["S1-CASE-12"]["payload"]["facts"]) and
      "S1-CASE-12" in failed, "keyword cross-check: UNIECOM's own failure text is grouped")
check(members("reset") == {"S2-CASE-01", "S2-CASE-02"}, "both source-called resets are grouped")
check(members("demerged") == {"S1-CASE-18"}, "the demerged entity case is grouped")
check(members("relisted") == set(), "relisted group is empty (no fabricated member)")
check(len(members("advance_reported")) == 23, "23 cases carry a source-reported advance")
multi = [c["uid"] for c in cases if len(c.get("groups", [])) > 1]
check(set(multi) == {"S2-CASE-01", "S2-CASE-02", "S1-CASE-18"},
      "multi-group cases are exactly the DMART / SHANKARA / JUBLINGREA records")
check(meta.get("selectionRule", "").count("NOT a survivor-only") == 1,
      "selection rule states the no-survivor-only standing")
check("not a survivor list" in [c for c in doc.get("caseCategories", []) if c["id"] == "failed_base"][0]["definition"],
      "failed-base category definition states it is not a survivor list")
diff_examples = [e["uid"] for e in examples if e.get("difficulty")]
check(set(diff_examples) == {"S3-EX-08", "S3-EX-12", "S3-EX-13", "S3-EX-17", "S3-EX-19", "S3-EX-20", "S3-EX-25"},
      "the seven speaker-flagged skip/failed/harder/missed examples are tagged")
diff_basis_ok = all(e["difficulty"]["basis"] in e["lesson"] for e in examples if e.get("difficulty"))
check(diff_basis_ok, "every difficulty tag basis is a verbatim substring of the lesson")

# =============================== 5. chart limits ==============================
atlas = doc.get("chartAtlas", {})
limits = atlas.get("limits", [])
check(len(limits) >= 4 and all(l.get("id") and l.get("scope") and l.get("limit") for l in limits),
      "chart atlas carries the blank/unrecoverable chart limits")
s1_limit = [l for l in limits if l["id"] == "s1-traderlion-blank"]
check(bool(s1_limit) and "blank" in s1_limit[0]["limit"] and "NOT reconstructed" in s1_limit[0]["limit"],
      "the TraderLion blank-chart limitation is preserved and marked NOT reconstructed")
check(all(v.get("chartLimit") for v in visuals), "every visual note carries its chart limit")
check("fabricated" in meta.get("chartRule", "") and "blank" in meta.get("chartRule", ""),
      "chart rule: never fabricated / downloaded / reconstructed")
check("not reproduced" in atlas.get("standing", ""), "atlas standing says charts are not reproduced")

keys_out, strings_out = [], []
walk(doc, "", keys_out, strings_out)
forbidden_keys = {"o", "h", "l", "c", "open", "high", "low", "close", "ohlc", "candles", "candle",
                  "svg", "png", "jpg", "image", "img", "base64", "candleBuffer"}
bad_keys = [p for p, k in keys_out if k in forbidden_keys]
check(not bad_keys, "no candle / OHLC / image / SVG key exists anywhere in the casebook" + (
    "" if not bad_keys else " :: %r" % bad_keys[:5]))
bad_strings = [p for p, s in strings_out if "<svg" in s or "data:image" in s]
check(not bad_strings, "no embedded SVG or image data string anywhere in the casebook")

# =============================== 6. source versus engine ======================
check(all(c.get("evidenceClass") == "SOURCE_REPORTED" for c in cases),
      "every case outcome is marked SOURCE_REPORTED")
check(all(c.get("evidenceClass") == "SOURCE_REPORTED" for c in examples),
      "every example is marked SOURCE_REPORTED")
check("S-37" in meta.get("evidenceRule", "") and "corrected-engine" in meta.get("evidenceRule", "")
      and "NOT" in meta.get("evidenceRule", ""),
      "evidence rule names S-37 corrected-engine evidence as a separate lane, explicitly NOT this")
bad_engine_keys = [p for p, k in keys_out if k.lower() in
                   {"engineresult", "backtest", "expectancy", "netr", "winrate", "engineEvidence".lower()}]
check(not bad_engine_keys, "no engine-result / backtest / expectancy / win-rate key exists")

# =============================== 7. undefined stays undefined =================
check(ptr.get("status") == "Definition needed", "POST_TRADE_REVIEW stays Definition needed")
check("NOL-AH-01" in ptr.get("note", "") and "NOL-OUT-14" in ptr.get("note", ""),
      "post-trade review note names the hindsight cautions and the unknowns field")
relisted = [c for c in doc.get("caseCategories", []) if c["id"] == "relisted"][0]
check(relisted.get("status") == "cross_reference_only" and "S3-CON-11" in relisted.get("definition", "")
      and "S-42" in relisted.get("definition", ""),
      "relisted category is a labelled cross-reference to S3-CON-11 (S-42), not a case")
check("not an evaluation" in template.get("standing", ""), "template standing: structure only")
chain = template.get("chain", [])
check(len(chain) == 10 and chain[-1]["name"] == "POST_TRADE_REVIEW" and chain[-1]["ownerNode"] == "S-53",
      "the manual's 10-step chain is listed and POST_TRADE_REVIEW is this node's step")
graph = json.loads(GRAPH_PATH.read_text(encoding="utf-8"))
graph_ids = {n["id"] for n in graph["nodes"]}
check(all(step["ownerNode"] in graph_ids for step in chain),
      "every chain step owner is a real build-graph node id (read from the graph)")
check(all("unknown" in f.get("standing", "") for f in fields),
      "every template field states that unadmitted facts stay unknown")

# =============================== 8. safety ====================================
meta_strings = [meta.get(k, "") for k in ("evidenceRule", "selectionRule", "chartRule", "groupingRule")]
meta_strings += [c.get("definition", "") for c in doc.get("caseCategories", [])]
meta_strings += [ptr.get("note", ""), template.get("standing", ""), atlas.get("standing", "")]
meta_strings += [l.get("limit", "") for l in limits]
meta_strings += [f.get("standing", "") for f in fields]
joined = " \n ".join(meta_strings)
check(not re.search(r"we recommend|recommended for you|guaranteed|risk[- ]free|buy now|sell now|place order|should buy|should sell",
                    joined, re.I), "no recommendation / certainty / imperative wording in casebook prose")
check(not re.search(r"\bwin rate\b", meta.get("evidenceRule", ""), re.I) or
      "certifies an edge, a win rate or a tested result" in meta.get("evidenceRule", ""),
      "win-rate phrase appears only as an explicit denial (no win-rate claim)")
top_keys = {k for p, k in keys_out if p == "/" + k}
check(not ({"rule", "order", "signal", "stop", "target", "size", "position", "trade"} & top_keys),
      "no rule / order / signal / stop / target / size field at casebook top level")
case_keys = {k for p, k in keys_out if p.count("/") == 2 and p.startswith("/cases/")}
check(not ({"entry", "stop", "target", "size", "order", "signal"} & case_keys),
      "no entry/stop/target/size/order/signal field on any case record")

# =============================== 9. flags + wiring ============================
flagged = {uid for uid, e in m53.items() if HOLD_FLAG in e.get("flags", []) and e["kind"] == "case"}
hold_cases = {c["uid"] for c in cases if HOLD_FLAG in c.get("flags", [])}
check(hold_cases == flagged and len(flagged) == 7,
      "the seven eight-week-hold-flagged cases carry the flag verbatim")
hold_notes_ok = all(any(n["flag"] == HOLD_FLAG and "S-43" in n["note"] and "Definition needed / Not tested" in n["note"]
                        for n in c.get("flagNotes", [])) for c in cases if HOLD_FLAG in c.get("flags", []))
check(hold_notes_ok, "every hold-flagged case explains the HOLD vs S-43 PIVOT separation")
adv_cases = {c["uid"] for c in cases if ADV_FLAG in c.get("flags", [])}
check(adv_cases == {"S2-CASE-02", "S2-CASE-03"}, "the two advanced-technique-flagged cases carry the flag")
check(all(any(n["flag"] == ADV_FLAG for n in c.get("flagNotes", [])) for c in cases if ADV_FLAG in c.get("flags", [])),
      "advanced-technique flag carries its note")
jub = [c for c in cases if c["uid"] == "S2-CASE-05"][0]
check(any("S1-SEC-15" in r.get("ref", "") for r in jub.get("crossRefs", [])),
      "JUBLINGREA S2 case cross-references the S1 demerged-entity section")
check(all("phonetically" in e.get("sourceNote", "") for e in examples),
      "every S3 example states the phonetic-transcription limit")

check("function buildIpoCasebookModel" in LAB_JS and "function renderIpoCasebook" in LAB_JS,
      "lab.js defines the casebook model + renderer")
check("lab-v1-artboard-ipo-casebook" in LAB_JS, "lab.js stamps the casebook section id")
check(LAB_JS.count("renderIpoCasebook(page, payload.ipoCasebook)") == 2,
      "mount() calls renderIpoCasebook on both lab paths")
check("buildIpoCasebookModel" in LAB_JS.split("window.SATMAPS_LAB = {")[1],
      "the casebook model is exported for the fixture suite")
renderer_match = re.search(r"function renderIpoCasebook\([\s\S]*?\n  function ", LAB_JS)
renderer_body = renderer_match.group(0) if renderer_match else ""
check(bool(renderer_body) and "appendIpoCandleChart" not in renderer_body
      and "createElementNS" not in renderer_body,
      "the casebook renderer draws no candles (no candle-chart call in its body)")
check(".lab-ipo-casebook" in LAB_CSS, "lab.css styles the casebook in the newsprint Lab language")
check("def load_ipo_casebook" in BUILDER and '"ipoCasebook"' in BUILDER,
      "build_theme_matrix.py loads and embeds payload.ipoCasebook")
check("ipo_casebook.json" in BUILDER, "the builder reads design/data/ipo_casebook.json")

print()
if fails:
    print("RECEIPT: %d passed, %d failed" % (checks - len(fails), len(fails)))
    for f in fails:
        print("  FAILED:", f)
    raise SystemExit(1)
print("RECEIPT: %d passed, 0 failed" % checks)
print("S-53 casebook source-fidelity checks: ALL PASS")
