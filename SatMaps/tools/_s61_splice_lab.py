"""S-61 splice: rebuild the IPO Lab block in ui/js/lab.js.

- replaces appendIpoPositionMap (…) with tools/_s61_lab_helpers.js
- replaces renderIpoResearch (…) with tools/_s61_lab_render_template.js, filling
  the four verbatim segments extracted from the CURRENT lab.js (controls card,
  context card, age/supply card, the per-name detail body).
Deterministic string splicing; aborts on any ambiguity.
"""
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
LAB = ROOT / "ui" / "js" / "lab.js"
HELPERS = ROOT / "tools" / "_s61_lab_helpers.js"
TEMPLATE = ROOT / "tools" / "_s61_lab_render_template.js"
BACKUP = ROOT / "ui" / "js" / "lab.js.bak_s61_20261004"

src = LAB.read_text(encoding="utf-8")
if BACKUP.exists() and "function appendIpoPositionMap" not in src:
    # re-splice from the preserved pre-S-61 source
    src = BACKUP.read_text(encoding="utf-8")
helpers = HELPERS.read_text(encoding="utf-8").rstrip() + "\n"
template = TEMPLATE.read_text(encoding="utf-8").rstrip() + "\n"


def find_unique(text, marker, label):
    count = text.count(marker)
    if count != 1:
        sys.exit(f"ABORT: marker for {label} appears {count} times: {marker[:80]!r}")
    return text.index(marker)


def extract(text, start_marker, end_marker, label):
    start = find_unique(text, start_marker, label + " start")
    end = text.index(end_marker, start)
    if end < 0:
        sys.exit(f"ABORT: end marker for {label} not found after start")
    end += len(end_marker)
    segment = text[start:end]
    if "\n" not in segment:
        sys.exit(f"ABORT: {label} segment looks wrong")
    return segment


seg_controls = extract(src, '    const controls = make("div", "lab-card lab-ipo-controls");\n    const makeSelect = (id, label, values) => {',
                       "    controls.appendChild(lifecycle); section.appendChild(controls);", "SEG_CONTROLS")
seg_context = extract(src, '    const contextCard = make("div", "lab-card lab-ipo-context");',
                      "    section.appendChild(contextCard);", "SEG_CONTEXT")
seg_agesupply = extract(src, "    // S-50: age, type and supply evidence",
                        "    section.appendChild(ageSupplyCard);", "SEG_AGESUPPLY")
seg_body = extract(src, '      if (row) {\n        addKv(body, "Listing date", row.listed || "Unavailable");',
                   "        appendIpoCandleChart(body, row);\n      }", "SEG_BODY_IF")

# 1) helpers block replaces appendIpoPositionMap
h_start = find_unique(src, "  function appendIpoPositionMap(parent, rows, onSelect) {", "helper start")
h_end = src.index("  function appendIpoCandleChart(parent, row) {", h_start)
new_src = src[:h_start] + helpers + "\n" + src[h_end:]

# 2) renderIpoResearch replaced by the filled template
r_start = find_unique(new_src, "  function renderIpoResearch(page, radar, identity) {", "render start")
r_end = new_src.index("  // S-53: the IPO casebook, chart atlas and review template on the EXISTING IPO", r_start)
filled = (template
          .replace("/*__SEG_CONTROLS__*/", seg_controls)
          .replace("/*__SEG_BODY_IF__*/", seg_body)
          .replace("/*__SEG_CONTEXT__*/", seg_context)
          .replace("/*__SEG_AGESUPPLY__*/", seg_agesupply))
if "/*__SEG_" in filled:
    sys.exit("ABORT: unfilled placeholder remains")
new_src = new_src[:r_start] + filled + "\n" + new_src[r_end:]

# 3) export the new map helpers for the S-61 fixtures (additive)
OLD_EXPORTS = "window.SATMAPS_LAB = { mount, packedRows, sourceFieldCoverage, buildIpoLabModel, queueStatusLabel, buildEpBoardModel, epBoardMatches, buildEpFollowThroughModel, epFollowThroughMatches, buildIpoCasebookModel };"
NEW_EXPORTS = "window.SATMAPS_LAB = { mount, packedRows, sourceFieldCoverage, buildIpoLabModel, queueStatusLabel, buildEpBoardModel, epBoardMatches, buildEpFollowThroughModel, epFollowThroughMatches, buildIpoCasebookModel, ipoMapPoint, ipoMapModel, ipoMapStates: IPO_MAP_STATES };"
if NEW_EXPORTS not in new_src:
    if new_src.count(OLD_EXPORTS) != 1:
        sys.exit("ABORT: exports line not found exactly once")
    new_src = new_src.replace(OLD_EXPORTS, NEW_EXPORTS)

BACKUP.write_text(src, encoding="utf-8")
LAB.write_text(new_src, encoding="utf-8")
print(f"OK: lab.js {len(src)} -> {len(new_src)} bytes; backup at {BACKUP.name}")
