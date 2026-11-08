"""Guard the Python-format shell template against unescaped JS/CSS braces."""
from pathlib import Path
from string import Formatter


ROOT = Path(__file__).resolve().parents[1]
SHELL = ROOT / "ui" / "html" / "shell.html"


source = SHELL.read_text(encoding="utf-8")
fields = {name for _, name, _, _ in Formatter().parse(source) if name}
expected = {"session"}
assert fields == expected, f"unexpected shell format fields: {sorted(fields ^ expected)}"
rendered = source.format(session="2026-09-30")
assert 'try{if(localStorage.getItem("satmaps_edition")==="night")document.documentElement.dataset.edition="night";}catch(_){}' in rendered

# Model the regression: one unescaped JS brace must fail instead of being
# accepted as an accidental Python format field.
bad_source = source.replace("try{{if(localStorage", "try{if(localStorage", 1)
assert bad_source != source, "startup-script fixture did not match"
try:
    bad_fields = {name for _, name, _, _ in Formatter().parse(bad_source) if name}
    assert bad_fields == expected, f"unexpected format fields: {sorted(bad_fields ^ expected)}"
    bad_source.format(session="2026-09-30")
except (ValueError, KeyError, AssertionError):
    pass
else:
    raise AssertionError("unescaped startup-script brace was accepted")

print("PASS: exact shell fields format and preserve Night startup script; unescaped-brace mutation is rejected")
