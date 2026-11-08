"""W15-F purity check: prove the ui/ extraction is byte-pure.

Reconstructs the pre-extraction single-format template from the extracted files
(re-double braces = exact inverse of the migration's un-double), then runs the
builder's NEW assembly path with APP_CSS/APP_JS neutralised so the result is
what the OLD code path would have produced. Byte-compare against the real build.
"""
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(HERE))
sys.argv = ["verify", "--out", str(Path(sys.argv[1]))] if len(sys.argv) > 1 else ["verify"]

import build_theme_matrix as m


def reddouble(s: str) -> str:
    out = []
    for c in s:
        out.append("{{" if c == "{" else "}}" if c == "}" else c)
    return "".join(out)


css = (HERE / "ui" / "css" / "app.css").read_text(encoding="utf-8")
js = (HERE / "ui" / "js" / "app.js").read_text(encoding="utf-8")
shell = (HERE / "ui" / "html" / "shell.html").read_text(encoding="utf-8")

# braces -> doubled; payload marker -> brace-free token -> back to the marker
# BARE replacements: exactly mirror the real assembly path (no added newlines)
old_shell = shell.replace("__INLINE_CSS__", reddouble(css))
old_shell = old_shell.replace("__INLINE_APP_JS__", reddouble(js.replace("__PAYLOAD_JSON__", "@@P@@")))
old_shell = old_shell.replace("@@P@@", "__PAYLOAD_JSON__")

m.HTML_SHELL = old_shell
m.APP_CSS = ""
m.APP_JS = ""
raise SystemExit(m.main())
