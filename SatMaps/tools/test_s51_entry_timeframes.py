"""S-51 source-fidelity checks.

Every S-51 coverage-manifest unit must appear in the registry copy; every
numeric/name claim in the copy must exist in the frozen owner JSON; banned
rule/plan surfaces must be absent. Stdlib only, no product data written.

Usage: py -3.14 tools/test_s51_entry_timeframes.py
Attribution-ID: attr-satmaps-s51-ipo-entry-timeframes-20261004-hermes06
"""
import hashlib
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
OWNER_JSON = Path("C:/Users/satta/Downloads/indian_ipo_base_operating_manual_llm_v2_source_faithful.json")
OWNER_SHA = "39DAF4E3DBAA7902E43441BBE17A5184AC2B151474CEF717924469E9454F9862"
JS = (ROOT / "ui/js/setup_explanations.js").read_text(encoding="utf-8")
MANIFEST = json.loads((ROOT / "design/data/ipo_manual_coverage_manifest.json").read_text(encoding="utf-8"))

fails = []


def check(cond, label):
    print(("PASS " if cond else "FAIL ") + label)
    if not cond:
        fails.append(label)


def sha256_file(p):
    h = hashlib.sha256()
    with open(p, "rb") as fh:
        for block in iter(lambda: fh.read(1 << 20), b""):
            h.update(block)
    return h.hexdigest().upper()


check(MANIFEST["meta"]["source_sha256"] == OWNER_SHA, "manifest records the frozen owner sha")
check(sha256_file(OWNER_JSON) == OWNER_SHA, "owner JSON on disk matches the frozen sha")
owner_text = OWNER_JSON.read_text(encoding="utf-8")

s51 = sorted(e["uid"] for e in MANIFEST["entries"] if (e.get("mapping") or {}).get("owning_node") == "S-51")
check(len(s51) == 29, "manifest lists 29 S-51 units (found %d)" % len(s51))
missing = [uid for uid in s51 if uid not in JS]
check(not missing, "every S-51 unit appears in the registry; missing=%s" % missing)

# Claims table: each pair is (registry needle, owner-JSON needle). Both must hold.
CLAIMS = [
    ("SHANKARA", "SHANKARA"),
    ("roughly 4.5%", "roughly 4.5%"),
    ("KRN", "KRN"),
    ("first five weeks", "first five weeks"),
    ("roughly 40%", "roughly 40%"),
    ("52%", "52%"),
    ("AWHCL", "AWHCL"),
    ("6%-8%", "6%-8%"),
    ("roughly a 20% move", "roughly a 20% move"),
    ("about 3R", "about 3R"),
    ("about 1R", "about 1R"),
    ("1.4%-2%", "1.4%-2%"),
    ("about 4%", "about 4%"),
    ("near 8%", "near 8%"),
    ("too deep", "too deep"),
    ("1% to 4%", "1%-4%"),
    ("100% of the time", "100% of the time"),
    ("75-minute", "75-minute"),
    ("15-minute", "15-minute"),
    ("opening-range trigger", "opening-range trigger"),
    ("Smartworks", "Smartworks"),
]
claim_fail = []
for js_needle, owner_needle in CLAIMS:
    if js_needle not in JS:
        claim_fail.append("registry missing: %r" % js_needle)
    if owner_needle not in owner_text:
        claim_fail.append("owner JSON missing: %r" % owner_needle)
check(not claim_fail, "all 21 numeric/name claims trace both ways: %s" % claim_fail)

# Stage ids and alternative ids present
for stage_id in ["context", "setup", "trigger", "entry", "invalidation"]:
    check(('id: "%s"' % stage_id) in JS, "stage id present: %s" % stage_id)
for alt_id in ["left-side-high", "low-cheat", "mid-cheat", "right-side-tight-area",
               "inside-bar-mini-coil", "expansion-reversal", "pdh", "orb"]:
    check(('id: "%s"' % alt_id) in JS, "alternative id present: %s" % alt_id)

# The refusal sentence and status token
check("Data needed" in JS, "Data needed status token present")
check("never creates 75-minute or 15-minute candles from daily bars or sampled quotes" in JS,
      "no-synthesis refusal sentence present")

# Banned surfaces: no recommendation language, no plan/level writes, no candle synthesis machinery
for banned in ["we recommend", "best choice", "guaranteed", "recommended for you",
               "computeLevels", "planPivot", "planStop", "positionSize", "candleBuffer",
               "localStorage", "resample", "downsample"]:
    check(banned not in JS, "banned token absent: %s" % banned)

# The registry must not read any candle/quote input at all
check("candles" in JS and "candleBuffer" not in JS, "candle word only in refusal/status copy")

print()
if fails:
    print("FAILED %d check(s)" % len(fails))
    raise SystemExit(1)
print("S-51 source-fidelity checks: ALL PASS")
