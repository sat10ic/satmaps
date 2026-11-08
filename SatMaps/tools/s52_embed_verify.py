"""S-52 embed verification: the staged artifact must embed the CURRENT ui/ sources
verbatim, and the accepted S-51 artifact must NOT embed the S-52 sources.

build_theme_matrix.py splices sources verbatim:
  - ui/js/setup_explanations.js and ui/js/app.js: full file text inline in <script>
  - ui/css/app.css: full file text inline in the app <style> bundle
  - ui/html/shell.html: template (not verbatim) - checked via host markers instead

Two marker classes, checked separately:
  REGRESSION markers (the S-51 surface this node EXTENDS) must be present in
  BOTH artifacts - if the S-52 build dropped one, the S-51 feature regressed.
  S-52 markers (the new hosts, css classes, registry version, attribution and
  the hold-versus-pivot wording) must be PRESENT in the S-52 artifact and
  ABSENT from the accepted S-51 reference - that is the proof the source delta
  actually reached the staged artifact.

Usage:
  C:/Users/satta/AppData/Local/Programs/Python/Python314/python.exe \
      tools/s52_embed_verify.py <s52_artifact.html> [<s51_reference.html>]
Writes: views/audit/s52/embed_verify.json
Attribution-ID: attr-satmaps-s52-ipo-management-20261004-sub01
"""
import hashlib
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "views" / "audit" / "s52" / "embed_verify.json"
VERBATIM = ["ui/js/setup_explanations.js", "ui/js/app.js", "ui/css/app.css"]

# S-51 surface that must survive in both artifacts.
REGRESSION_MARKERS = [
    "d-setup-explain-stages", "d-setup-explain-alternatives", "d-setup-explain-timeframes",
    "d-setup-explain-invalidation", "d-setup-explain-conflicts",
    "setup-explain-subhead", "setup-explain-tf-standing", "setup-explain-refusal",
    "s51-entry-timeframes-v1.0", "Source alternative - not selected here.",
]
# The S-52 surface: new in this node. Markers must be S-52-SPECIFIC: the phrase
# "Definition needed / Not tested" is pre-existing S-43 lab copy and legitimately
# appears in both artifacts, so it is not a delta marker here.
S52_MARKERS = [
    "d-mgmt-status", "d-mgmt-status-reason", "d-setup-explain-mgmt", "d-setup-explain-risk",
    "d-setup-explain-holdpivot", "d-setup-explain-examples",
    "setup-explain-mgmt", "setup-explain-group", "setup-explain-answer",
    "setup-explain-risk-grid", "setup-explain-risk-cell", "setup-explain-holdpivot",
    "s52-management-exits-v1.0", "attr-satmaps-s52-ipo-management-20261004-sub01",
    "Eight-week HOLD (source)", "Eight-week PIVOT (S-43)",
    "Management and setup-specific exits - open questions",
    "Eight-week hold versus the undefined eight-week pivot",
    "Source management examples - attributed, not certified",
    "not the undefined eight-week PIVOT hypothesis (S-43)",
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
        if not entry["ok"] and "__PAYLOAD_JSON__" in text:
            # app.js carries the payload marker; the build substitutes it in
            # place, so the embedded copy equals pre + <payload json> + post.
            pre, post = text.split("__PAYLOAD_JSON__", 1)
            entry["payloadMarkerSplit"] = {
                "prePresent": pre in src,
                "postPresent": post in src,
                "markersLeftInArtifact": src.count("__PAYLOAD_JSON__"),
            }
            entry["ok"] = (entry["payloadMarkerSplit"]["prePresent"]
                           and entry["payloadMarkerSplit"]["postPresent"]
                           and entry["payloadMarkerSplit"]["markersLeftInArtifact"] == 0)
        report["verbatimEmbed"][rel] = entry
        if not entry["ok"]:
            report["verdict"] = "FAIL"
            report["failures"].append("verbatim embed: " + rel)

    report["regressionMarkers"] = {m: src.count(m) for m in REGRESSION_MARKERS}
    for marker, count in report["regressionMarkers"].items():
        if count == 0:
            report["verdict"] = "FAIL"
            report["failures"].append("S-51 regression marker missing from the S-52 artifact: " + marker)

    report["s52Markers"] = {m: src.count(m) for m in S52_MARKERS}
    for marker, count in report["s52Markers"].items():
        if count == 0:
            report["verdict"] = "FAIL"
            report["failures"].append("S-52 marker missing from the S-52 artifact: " + marker)

    if ref is not None and ref.is_file():
        refsrc = ref.read_text(encoding="utf-8")
        report["reference"] = {
            "file": ref.name,
            "sha256": sha256_file(ref),
            "verbatimEmbed": {},
            "s51Markers": {m: refsrc.count(m) for m in REGRESSION_MARKERS},
            "s52Markers": {m: refsrc.count(m) for m in S52_MARKERS},
        }
        for rel in VERBATIM:
            text = (ROOT / rel).read_text(encoding="utf-8")
            present = (text in refsrc) or (text.rstrip("\n") in refsrc)
            report["reference"]["verbatimEmbed"][rel] = {"currentSourcePresent": present}
            if present:
                report["verdict"] = "FAIL"
                report["failures"].append("reference artifact already embeds the S-52 source: " + rel)
        # the accepted S-51 artifact must still carry its own surface ...
        for marker, count in report["reference"]["s51Markers"].items():
            if count == 0:
                report["verdict"] = "FAIL"
                report["failures"].append("S-51 marker missing from the S-51 reference: " + marker)
        # ... and must NOT carry any S-52 surface.
        for marker, count in report["reference"]["s52Markers"].items():
            if count != 0:
                report["verdict"] = "FAIL"
                report["failures"].append("S-52 marker unexpectedly present in the S-51 reference: " + marker)

    print(json.dumps({k: report[k] for k in
                      ("artifact", "artifactSha256", "regressionMarkers", "s52Markers", "failures", "verdict")},
                     indent=1))
    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text(json.dumps(report, indent=1), encoding="utf-8")
    print("wrote", OUT.relative_to(ROOT).as_posix())
    return 0 if report["verdict"] == "PASS" else 1


if __name__ == "__main__":
    raise SystemExit(main())
