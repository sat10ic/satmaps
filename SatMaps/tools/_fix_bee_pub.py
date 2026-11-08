from pathlib import Path
p = Path("ui/js/app.js")
t = p.read_text(encoding="utf-8")
old = """  if (meta && closedN === 0 && shown && shown.length > 1) {
    pack = trBeeCollectDots(doc, null, state, shown);
    scope = \"all \" + shown.length + \" days in filter (selected day has no closed horizon yet)\";
    fellBack = true;
  }"""
# try without escapes
old2 = """  if (meta && closedN === 0 && shown && shown.length > 1) {
    pack = trBeeCollectDots(doc, null, state, shown);
    scope = "all " + shown.length + " days in filter (selected day has no closed horizon yet)";
    fellBack = true;
  }"""
new = """  if (meta && closedN === 0 && shown && shown.length > 1) {
    const pub = shown.filter((d) => d.tier === "published");
    const pool = pub.length ? pub : shown;
    pack = trBeeCollectDots(doc, null, state, pool);
    scope = (pub.length ? ("published days (" + pub.length + ")") : ("all " + shown.length + " days in filter"))
      + " (selected day has no closed horizon yet)";
    fellBack = true;
  }"""
if old2 in t:
    t = t.replace(old2, new, 1)
    print("replaced fallback")
elif "published days (" in t:
    print("already patched")
else:
    idx = t.find("if (meta && closedN === 0")
    print("near", repr(t[idx:idx+280]) if idx>=0 else "missing")
    raise SystemExit(1)
p.write_text(t, encoding="utf-8")
import subprocess
r=subprocess.run(["node","--check","ui/js/app.js"], capture_output=True, text=True)
print("check", r.returncode, r.stderr[:200] if r.stderr else "ok")
