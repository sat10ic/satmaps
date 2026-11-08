"""S-51 embed verification: the staged artifact must embed the current ui/ sources
verbatim, and the accepted S-50 artifact must NOT embed them (sources changed).

build_theme_matrix.py splices sources verbatim:
  - ui/js/setup_explanations.js and ui/js/app.js: full file text inline in <script>
  - ui/css/app.css: full file text inline in the app <style> bundle
  - ui/html/shell.html: template (not verbatim) — checked via host markers instead

Usage: py -3.14 tools/s51_embed_verify.py <s51_artifact.html> [<s50_reference.html>]
Writes: views/audit/s51/embed_verify.json
Attribution-ID: attr-satmaps-s51-ipo-entry-timeframes-20261004-hermes06
"""
import hashlib
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "views" / "audit" / "s51" / "embed_verify.json"
VERBATIM = ["ui/js/setup_explanations.js", "ui/js/app.js", "ui/css/app.css"]
SHELL_MARKERS = [
    "d-setup-explain-stages", "d-setup-explain-alternatives", "d-setup-explain-timeframes",
    "d-setup-explain-invalidation", "d-setup-explain-conflicts",
]
CSS_MARKERS = ["setup-explain-subhead", "setup-explain-tf-standing", "setup-explain-refusal"]
JS_MARKERS = ["s51-entry-timeframes-v1.0", "Source alternative - not selected here."]


def sha256_file(p: Path) -> str:
    return hashlib.sha256(p.read_bytes()).hexdigest().upper()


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
            # app.js carries the payload marker; the build substitutes it in place,
            # so the embedded copy equals pre + <payload json> + post fragment-wise.
            pre, post = text.split("__PAYLOAD_JSON__", 1)
            pre_ok = pre in src
            post_ok = post in src
            entry["payloadMarkerSplit"] = {
                "prePresent": pre_ok, "postPresent": post_ok,
                "markersLeftInArtifact": src.count("__PAYLOAD_JSON__"),
            }
            entry["ok"] = pre_ok and post_ok and src.count("__PAYLOAD_JSON__") == 0
        report["verbatimEmbed"][rel] = entry
        if not entry["ok"]:
            report["verdict"] = "FAIL"

    for m in SHELL_MARKERS + CSS_MARKERS + JS_MARKERS:
        report.setdefault("markers", {})[m] = src.count(m)
        if src.count(m) == 0:
            report["verdict"] = "FAIL"

    if ref is not None and ref.is_file():
        refsrc = ref.read_text(encoding="utf-8")
        report["reference"] = {"file": ref.name, "sha256": sha256_file(ref)}
        report["reference"]["verbatimEmbed"] = {}
        for rel in VERBATIM:
            text = (ROOT / rel).read_text(encoding="utf-8")
            present = (text in refsrc) or (text.rstrip("\n") in refsrc)
            report["reference"]["verbatimEmbed"][rel] = {"currentSourcePresent": present}
            if present:
                # The reference artifact must NOT already contain the S-51 source.
                report["verdict"] = "FAIL"
        report["reference"]["s51Markers"] = {m: refsrc.count(m) for m in SHELL_MARKERS + CSS_MARKERS + JS_MARKERS}
        for m in SHELL_MARKERS + CSS_MARKERS + JS_MARKERS:
            if refsrc.count(m) != 0:
                report["verdict"] = "FAIL"

    print(json.dumps(report, indent=1))
    OUT.write_text(json.dumps(report, indent=1), encoding="utf-8")
    print("wrote", OUT.relative_to(ROOT).as_posix())
    return 0 if report["verdict"] == "PASS" else 1


if __name__ == "__main__":
    raise SystemExit(main())
