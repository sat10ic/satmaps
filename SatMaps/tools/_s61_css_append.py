"""S-61: append the IPO-parity CSS block to ui/css/lab.css (idempotent guard)."""
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
LAB_CSS = ROOT / "ui" / "css" / "lab.css"
BLOCK = ROOT / "tools" / "_s61_css_append.css"

css = LAB_CSS.read_text(encoding="utf-8")
block = BLOCK.read_text(encoding="utf-8")
marker = "S-61: IPO Lab graphic parity"
if marker in css:
    print("ALREADY PRESENT: no change")
else:
    LAB_CSS.write_text(css.rstrip() + "\n" + block, encoding="utf-8")
    print(f"OK: lab.css {len(css)} -> {len(css.rstrip()) + 1 + len(block)} bytes")
