#!/usr/bin/env python
"""S-14c / DEC-113 static check: Themes and Matrix are DISTINCT routes.

Why this exists
---------------
design/FEATURE_UX_AUDIT_2026-10-10.md reported, for the Themes row: "Same
`matrixwrap`, `view:"matrix"` and renderer as Matrix. Current Themes/Matrix
screenshots have identical hashes; this is verified route aliasing, not just
visual resemblance."  A browser probe can only show the two screens differ after
a build; this check fails at the SOURCE level the moment the two registry
entries are pointed at one host again, which is the cheaper and earlier signal.

It is a static check on purpose: it needs no build, no artifact and no browser,
so it can guard every edit. The browser proof (real screenshots, different
capture hashes) is views/audit/s14c_dec113_20261010/dec113_task_probe.cjs.

Run:
    C:/Users/satta/AppData/Local/Programs/Python/Python314/python.exe \
        tools/test_s14c_themes_matrix_split.py
Exit 0 = all checks pass.
"""
from __future__ import annotations

import json
import re
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent

EXPLORE = ROOT / "ui" / "js" / "explore.js"
APP = ROOT / "ui" / "js" / "app.js"
SHELL = ROOT / "ui" / "html" / "shell.html"

results: list[tuple[str, bool, str]] = []


def check(name: str, ok: bool, detail: str = "") -> None:
    results.append((name, bool(ok), detail))
    print(f"  {'ok  ' if ok else 'FAIL'}  {name}" + (f"  [{detail}]" if detail else ""))


def registry_entry(src: str, key: str) -> str:
    """Return the single host:/view: line for SCREENS[key]."""
    m = re.search(
        r"^\s*" + re.escape(key) + r":\s*\{(.*?)\n\s*\},",
        src,
        re.S | re.M,
    )
    if not m:
        return ""
    return m.group(1)


def host_view(src: str, key: str) -> tuple[str, str]:
    body = registry_entry(src, key)
    h = re.search(r'host:\s*"([^"]+)"', body)
    v = re.search(r'view:\s*"([^"]+)"', body)
    return (h.group(1) if h else "", v.group(1) if v else "")


def main() -> int:
    explore = EXPLORE.read_text(encoding="utf-8")
    app = APP.read_text(encoding="utf-8")
    shell = SHELL.read_text(encoding="utf-8")

    print("\n=== S-14c / DEC-113: Themes vs Matrix route split ===")

    # 1. The registry must no longer alias: different host AND different view.
    th_host, th_view = host_view(explore, "themes")
    mx_host, mx_view = host_view(explore, "matrix")
    check("themes registry entry found", bool(th_host and th_view), f"{th_host}/{th_view}")
    check("matrix registry entry found", bool(mx_host and mx_view), f"{mx_host}/{mx_view}")
    check("Themes and Matrix use DIFFERENT hosts", th_host != mx_host, f"themes={th_host} matrix={mx_host}")
    check("Themes and Matrix use DIFFERENT legacy views", th_view != mx_view, f"themes={th_view} matrix={mx_view}")

    # 2. Themes' host must exist in the shell markup, else go() calls showMissing().
    check("themes host element exists in shell.html", f'id="{th_host}"' in shell, th_host)

    # 3. Exactly one tbody per id: a duplicate id makes getElementById return the
    #    first match and one of the two tables would silently never render.
    for tb in ("matrix-tbody", "themes-tbody"):
        n = shell.count(f'id="{tb}"')
        check(f"exactly one #{tb} in shell.html", n == 1, f"count={n}")

    # 4. The new host must be in ALL_HOSTS or hideAll() leaves the old screen up.
    all_hosts = re.search(r"const ALL_HOSTS\s*=\s*\[(.*?)\];", explore, re.S)
    check("ALL_HOSTS block found", bool(all_hosts))
    if all_hosts:
        check("themes host registered in ALL_HOSTS", f'"{th_host}"' in all_hosts.group(1), th_host)

    # 5. renderMatrix must pick the tbody by screen, or Themes renders Matrix's rows.
    check(
        "renderMatrix selects tbody by screen (themes vs matrix)",
        "themes-tbody" in app and "isThemes" in app,
    )

    # 6. The two column sets must actually differ, or the tables are still identical.
    # The two branches each contain NESTED template literals, so a lazy regex stops
    # at the inner backtick. Split on the literal " : `" separator instead - it only
    # occurs once, between the themes branch and the matrix branch.
    themes_block = None
    if "tr.innerHTML = isThemes ? `" in app:
        head, sep, rest = app.partition("tr.innerHTML = isThemes ? `")
        t_body, sep2, m_body = rest.partition("\n    ` : `")
        if sep2:
            # bound the matrix branch at the closing ";\n" that ends the assignment,
            # otherwise it swallows the rest of the function and the byte counts lie
            m_body = m_body.split("\n    `;", 1)[0]
            themes_block = (t_body, m_body)
    check("row template branches on isThemes", bool(themes_block))
    if themes_block:
        t_cols, m_cols = themes_block
        check(
            "themes and matrix rows are different markup",
            t_cols.strip() != m_cols.strip(),
            f"themes={len(t_cols)}B matrix={len(m_cols)}B",
        )
        check(
            "themes row drops the movement-label and rank-delta cells",
            "rkDeltaHtml" in m_cols and "rkDeltaHtml" not in t_cols,
        )
        check(
            "themes row drops the 1-day and 20-day columns",
            "medianRel1d" in m_cols and "medianRel1d" not in t_cols,
        )

    # 7. Routing: the themes view must reach the renderer and its own host.
    check(
        "themes view dispatches to renderMatrix",
        'STATE.view === "matrix" || STATE.view === "themes"' in app,
    )
    check("themes host visibility wired in render()", 'getElementById("themeswrap")' in app, "")
    check(
        "row click on Themes opens the member drawer (not a jump to Today)",
        re.search(r'if \(screen === "matrix" \|\| screen === "themes"\)', app) is not None,
    )
    check("themes view mapped back to the themes screen", re.search(r'themes:\s*"themes"', app) is not None)

    # 8. Nothing about membership/ranking may have changed: the guards that keep
    #    display order from redefining top/emerging membership must still be there.
    for guard in (
        "function matrixVisibleThemes",
        "function matrixCompare",
    ):
        check(f"ranking guard still present: {guard}", guard in app)

    passed = sum(1 for _, ok, _ in results if ok)
    failed = len(results) - passed
    print("\n" + "-" * 46)
    print(f"s14c_themes_matrix_split: {passed} passed, {failed} failed")

    out = {
        "check": "s14c_themes_matrix_split",
        "passed": passed,
        "failed": failed,
        "results": [{"name": n, "pass": ok, "detail": d} for n, ok, d in results],
    }
    dest = ROOT / "views" / "audit" / "s14c_dec113_20261010"
    dest.mkdir(parents=True, exist_ok=True)
    (dest / "themes_matrix_split.json").write_text(json.dumps(out, indent=2), encoding="utf-8")

    return 0 if failed == 0 else 1


if __name__ == "__main__":
    sys.exit(main())