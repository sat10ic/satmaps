#!/usr/bin/env python3
"""tools/p8_inliner_test.py — unit test for the icon inliner I edited in
build_theme_matrix.py (_icon_root_attrs + _inline_icons_into_shell).

Why extraction instead of import: importing build_theme_matrix executes its whole
module body (data load, ~14 MB artifact). This test pulls the two function sources
out of the file by text and executes them against the real manifest, so the exact
shipped code is what gets tested — no copy that can drift.

  python3 tools/p8_inliner_test.py < /dev/null
"""
import json
import re
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent.parent
BUILD = HERE / "build_theme_matrix.py"
MANIFEST = HERE / "ui" / "icons.manifest.json"
SHELL = HERE / "ui" / "html" / "shell.html"

passed = 0
failed = 0
failures = []


def check(name, ok, detail=""):
    global passed, failed
    if ok:
        passed += 1
    else:
        failed += 1
        failures.append(f"{name}  [{detail}]")


def extract_function(src: str, name: str) -> str:
    m = re.search(rf"^def {re.escape(name)}\(", src, re.M)
    if not m:
        raise SystemExit(f"function not found in build_theme_matrix.py: {name}")
    start = m.start()
    nxt = re.search(r"^def ", src[m.end():], re.M)
    end = m.end() + nxt.start() if nxt else len(src)
    return src[start:end]


def main() -> int:
    src = BUILD.read_text(encoding="utf-8")
    manifest = json.loads(MANIFEST.read_text(encoding="utf-8"))
    icons = manifest["icons"]

    ns = {"json": json, "re": re, "HERE": HERE}
    for fn in ("_icon_root_attrs", "_inline_icons_into_shell"):
        code = extract_function(src, fn)
        check(f"build_theme_matrix.py defines {fn}()", bool(code.strip()))
        exec(compile(code, str(BUILD), "exec"), ns)

    icons_data = {}
    for ic in icons:
        p = HERE / ic["svgPath"]
        check(f"[{ic['name']}] svg file exists for the build", p.exists(), ic["svgPath"])
        if not p.exists():
            continue
        icons_data[str(ic["name"])] = {
            "svg": p.read_text(encoding="utf-8").strip(),
            "meaning": ic.get("meaning", ""),
            "ariaLabel": ic.get("ariaLabel"),
            "decorative": bool(ic.get("decorative")),
        }
    ns["ICONS_DATA"] = icons_data

    # 1. every manifest svg contributes its painting attributes
    n_with_color = 0
    for name, rec in icons_data.items():
        attrs = ns["_icon_root_attrs"](rec["svg"])
        if "currentColor" in attrs:
            n_with_color += 1
        check(f"[{name}] root attrs keep currentColor", "currentColor" in attrs, attrs)
        check(f"[{name}] root attrs drop viewBox (the call site emits its own)", "viewBox" not in attrs, attrs)
    check("all manifest svgs carry a currentColor root attribute", n_with_color == len(icons_data),
          f"{n_with_color}/{len(icons_data)}")

    # 2. the token substitution on the real shell
    shell = SHELL.read_text(encoding="utf-8")
    tokens = re.findall(r"__ICON:([a-z0-9\-]+)(?::(\d+))?__", shell)
    out = ns["_inline_icons_into_shell"](shell)
    check("shell tokens were inlined", len(tokens) >= 40, f"{len(tokens)} tokens")
    check("no __ICON: token survives the substitution", "__ICON:" not in out)
    tags = re.findall(r'<svg class="ic"[^>]*>', out)
    check("one <svg class=\"ic\"> per token", len(tags) == len(tokens), f"{len(tags)} tags vs {len(tokens)} tokens")
    unpainted = [t for t in tags if "currentColor" not in t]
    check("every emitted icon carries currentColor", not unpainted, f"{len(unpainted)} unpainted, e.g. {unpainted[:1]}")
    check("emitted icons keep the manifest's stroke width",
          all('stroke-width="1.4"' in t for t in tags), "stroke-width lost")
    check("a decorative icon is aria-hidden and not role=img",
          any('aria-hidden="true"' in t and "role=\"img\"" not in t for t in tags))
    check("a labelled icon carries role=img + aria-label",
          any('role="img" aria-label="Words"' in t for t in tags))
    # attribute names must not repeat (stroke-width contains "width=" as a substring,
    # so the boundary is asserted with a lookbehind rather than a plain count)
    dup_bad = []
    for t in tags:
        for attr in ("class", "width", "height", "viewBox", "style"):
            if len(re.findall(r'(?<![-\w])' + re.escape(attr) + r'="', t)) != 1:
                dup_bad.append(t)
                break
    check("duplicate attributes are not emitted", not dup_bad, f"{len(dup_bad)} tags, e.g. {dup_bad[:1]}")

    # 3. an unknown token must fail loudly, never ship as literal text
    try:
        ns["_inline_icons_into_shell"]("__ICON:not-a-real-icon:12__")
        check("an unknown token raises", False, "no exception")
    except SystemExit as e:
        check("an unknown token raises", "not in the manifest" in str(e), str(e))
    except Exception as e:  # noqa: BLE001
        check("an unknown token raises", False, f"{type(e).__name__}: {e}")

    print("")
    print(f"MEASURED: {len(icons_data)} icons tested | shell tokens {len(tokens)} | emitted svgs {len(tags)} "
          f"| all painted {not unpainted}")
    print(f"RECEIPT: {passed} passed, {failed} failed")
    if failed:
        print("FAILURES:")
        for f in failures:
            print("  - " + f)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
