"""S-53 embed verification: the staged artifact must embed the CURRENT ui/ sources
verbatim, carry the new casebook surface, and the accepted S-52 artifact must NOT
carry any of it.

build_theme_matrix.py splices sources verbatim:
  - ui/js/lab.js: full file text inline in a <script> block
  - ui/css/lab.css: full file text appended into the app <style> bundle
  - design/data/ipo_casebook.json: JSON-embedded as payload.ipoCasebook
    (json.dumps with compact separators, so markers are checked, not bytes)

Marker classes:
  REGRESSION markers (the S-36/S-49/S-50/S-51/S-52/S-55/S-56 surfaces this node
  sits beside) must be present in BOTH artifacts - if the S-53 build dropped
  one, an earlier feature regressed.
  S-53 markers (section id, class prefix, schema versions, attribution, the
  source-vs-engine strip, the blank-chart limit, POST_TRADE_REVIEW, the
  unavailable state) must be PRESENT in the S-53 artifact and ABSENT from the
  accepted S-52 reference - that is the proof the source delta reached the
  staged artifact.

Usage:
  C:/Users/satta/AppData/Local/Programs/Python/Python314/python.exe \
      tools/s53_embed_verify.py <s53_artifact.html> [<s52_reference.html>]
Writes: views/audit/s53/embed_verify.json
Attribution-ID: attr-satmaps-s53-ipo-casebook-20261004-sub01
"""
import hashlib
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "views" / "audit" / "s53" / "embed_verify.json"
VERBATIM = ["ui/js/lab.js", "ui/css/lab.css"]

REGRESSION_MARKERS = [
    "lab-v1-artboard-ipo", "lab-ipo-ctx-list", "lab-ipo-as-list", "lab-ipo-candle-svg",
    "lab-ipo-scatter", "lab-v1-artboard-ep", "lab-ep-board", "lab-ep-ft",
    "s51-entry-timeframes-v1.0", "s52-management-exits-v1.0", "d-setup-explain-mgmt",
]
S53_MARKERS = [
    "lab-v1-artboard-ipo-casebook", "lab-ipo-casebook", "lab-ipo-casebook-category",
    "ipo-casebook-v1.0", "s53-casebook-review-template-v1.0",
    "attr-satmaps-s53-ipo-casebook-20261004-sub01",
    "Source-reported outcomes - not corrected-engine evidence.",
    "web-embed placeholders that render blank",
    "POST_TRADE_REVIEW", "NOL-CHAIN-10", "chartAtlas",
    "The casebook register is not present in this build",
]


def sha256_file(p: Path) -> str:
    digest = hashlib.sha256()
    with p.open("rb") as fh:
        for block in iter(lambda: fh.read(1 << 20), b""):
            digest.update(block)
    return digest.hexdigest().upper()


def main() -> int:
    art = Path(sys.argv[1]).resolve()
    ref = Path(sys.argv[2]).resolve() if len(sys.argv) > 2 else None
    src = art.read_text(encoding="utf-8")
    report = {
        "artifact": art.name,
        "artifactSha256": sha256_file(art),
        "verbatimEmbed": {},
        "reference": None,
        "verdict": "PASS",
        "failures": [],
    }

    for rel in VERBATIM:
        text = (ROOT / rel).read_text(encoding="utf-8")
        exact = text in src
        stripped = text.rstrip("\n") in src
        entry = {
            "worktreeSha256": sha256_file(ROOT / rel),
            "exactSubstring": exact,
            "substringWithoutTrailingNewline": stripped,
            "ok": exact or stripped,
        }
        report["verbatimEmbed"][rel] = entry
        if not entry["ok"]:
            report["verdict"] = "FAIL"
            report["failures"].append("verbatim embed: " + rel)

    # payload.ipoCasebook must actually be embedded (shape check, not bytes)
    payload_ok = '"ipoCasebook":' in src and '"node":"S-53"' in src
    report["payloadIpoCasebookEmbedded"] = payload_ok
    if not payload_ok:
        report["verdict"] = "FAIL"
        report["failures"].append("payload.ipoCasebook not embedded in the artifact")

    report["regressionMarkers"] = {m: src.count(m) for m in REGRESSION_MARKERS}
    for marker, count in report["regressionMarkers"].items():
        if count == 0:
            report["verdict"] = "FAIL"
            report["failures"].append("regression marker missing from the S-53 artifact: " + marker)

    report["s53Markers"] = {m: src.count(m) for m in S53_MARKERS}
    for marker, count in report["s53Markers"].items():
        if count == 0:
            report["verdict"] = "FAIL"
            report["failures"].append("S-53 marker missing from the S-53 artifact: " + marker)

    if ref is not None and ref.is_file():
        refsrc = ref.read_text(encoding="utf-8")
        report["reference"] = {
            "file": ref.name,
            "sha256": sha256_file(ref),
            "verbatimEmbed": {},
            "regressionMarkers": {m: refsrc.count(m) for m in REGRESSION_MARKERS},
            "s53Markers": {m: refsrc.count(m) for m in S53_MARKERS},
        }
        for rel in VERBATIM:
            text = (ROOT / rel).read_text(encoding="utf-8")
            present = (text in refsrc) or (text.rstrip("\n") in refsrc)
            report["reference"]["verbatimEmbed"][rel] = {"currentSourcePresent": present}
            if present:
                report["verdict"] = "FAIL"
                report["failures"].append("reference artifact already embeds the S-53 source: " + rel)
        # the accepted S-52 artifact must still carry its own surface ...
        for marker, count in report["reference"]["regressionMarkers"].items():
            if count == 0:
                report["verdict"] = "FAIL"
                report["failures"].append("regression marker missing from the S-52 reference: " + marker)
        # ... and must NOT carry any S-53 surface.
        for marker, count in report["reference"]["s53Markers"].items():
            if count != 0:
                report["verdict"] = "FAIL"
                report["failures"].append("S-53 marker unexpectedly present in the S-52 reference: " + marker)

    print(json.dumps({k: report[k] for k in
                      ("artifact", "artifactSha256", "payloadIpoCasebookEmbedded",
                       "regressionMarkers", "s53Markers", "failures", "verdict")},
                     indent=1))
    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text(json.dumps(report, indent=1), encoding="utf-8")
    print("wrote", OUT.relative_to(ROOT).as_posix())
    return 0 if report["verdict"] == "PASS" else 1


if __name__ == "__main__":
    raise SystemExit(main())
