#!/usr/bin/env python3
"""V1-C: wire the theme ribbon to the build's generated pills.

`build_theme_matrix.py` computes `hot_pills` from `payload["themes"][:8]` and passes
it as `hot_theme_pills=` into `HTML_SHELL.format(...)` (line ~11656), but
`ui/html/shell.html` never consumed it: the template shipped eight hard-coded
`<div class="themepill">` blocks carrying another session's numbers. The measured
result on the 2026-10-06 build was a ribbon reading "Printing Inks +35.2pp RS /
0.32x Vol" while that build's own top theme was "Data Processing Services" at
groupRs 18.88, themeRvol 1.97 — a wrong number on Themes, Matrix and Flow.

This script replaces the static pills with the placeholder, once. It rewrites only
the single line that carries `class="themepill"`; everything around it is untouched.
The icon pass (`_inline_icons_into_shell`) runs after `.format()`, so the
`__ICON:bolt:10__` token inside the generated pills is substituted normally.

Usage: python tools/_v1c_wire_ribbon.py [--check]
"""
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SHELL = ROOT / "ui" / "html" / "shell.html"
PLACEHOLDER = "{hot_theme_pills}"

check_only = "--check" in sys.argv
text = SHELL.read_text(encoding="utf-8")

if PLACEHOLDER in text:
    print("already wired: the placeholder is present")
    sys.exit(0)

lines = text.split("\n")
target = None
for i, line in enumerate(lines):
    if 'class="themeribbon"' in line:
        # the pills live on the next line that carries a themepill div
        for j in range(i + 1, min(i + 8, len(lines))):
            if 'class="themepill"' in lines[j]:
                target = j
                break
        break

if target is None:
    print("FAIL: could not find the static themepill line in ui/html/shell.html")
    sys.exit(1)

before = lines[target]
if before.count('class="themepill"') != 8:
    print(f"FAIL: expected 8 static pills on the target line, found {before.count('class=\"themepill\"')}")
    sys.exit(1)

if check_only:
    print(f"would replace line {target + 1} ({len(before)} chars, 8 pills) with {PLACEHOLDER}")
    sys.exit(0)

lines[target] = "  " + PLACEHOLDER
SHELL.write_text("\n".join(lines), encoding="utf-8")
print(f"wired: replaced line {target + 1} ({len(before)} chars, 8 hard-coded pills) with {PLACEHOLDER}")
