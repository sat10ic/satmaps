from pathlib import Path
import hashlib
ROOT = Path(r"C:\Users\satta\Downloads\koreanguy\SatMaps")
APP = ROOT / "ui" / "js" / "app.js"
PREV = ROOT / "market_map_preview_signal.html"
app = APP.read_text(encoding="utf-8")
old_call = "pulseSparkSvg(m.spark, 56, 14)"
new_call = "pulseSparkSvg(m.spark, 100, 14)"
assert app.count(old_call) == 1, app.count(old_call)
app = app.replace(old_call, new_call)
old_bar = """  const slot = w / n;
  const barW = Math.max(1, slot - 2);
  const yOf = (v) => (h - ((v - lo) / span) * (h - 2) - 1);
  const bars = vals.map((v, i) => {
    const x = i * slot + (slot - barW) / 2;"""
new_bar = """  const slot = w / n;
  // Prefer bar >= 60% of slot; use 2px gaps only when the slot is wide enough.
  const gap = (slot >= 5) ? 2 : Math.max(0.35, slot * 0.3);
  const barW = Math.max(1, slot - gap);
  const yOf = (v) => (h - ((v - lo) / span) * (h - 2) - 1);
  const bars = vals.map((v, i) => {
    const x = i * slot + (slot - barW) / 2;"""
assert old_bar in app
app = app.replace(old_bar, new_bar, 1)
APP.write_text(app, encoding="utf-8")
print("app.js source updated")

prev = PREV.read_text(encoding="utf-8")
print("preview call56", prev.count(old_call), "call100", prev.count(new_call))
if old_call in prev:
    prev = prev.replace(old_call, new_call)
if old_bar in prev:
    prev = prev.replace(old_bar, new_bar, 1)
    print("exact bar splice ok")
else:
    ob2 = "const barW = Math.max(1, slot - 2);\n  const yOf = (v) => (h - ((v - lo) / span) * (h - 2) - 1);\n  const bars = vals.map((v, i) => {\n    const x = i * slot + (slot - barW) / 2;"
    nb2 = "const gap = (slot >= 5) ? 2 : Math.max(0.35, slot * 0.3);\n  const barW = Math.max(1, slot - gap);\n  const yOf = (v) => (h - ((v - lo) / span) * (h - 2) - 1);\n  const bars = vals.map((v, i) => {\n    const x = i * slot + (slot - barW) / 2;"
    # Only replace inside pulseSparkSvg — count occurrences
    print("loose bar count", prev.count(ob2))
    if prev.count(ob2) == 1:
        prev = prev.replace(ob2, nb2, 1)
        print("loose bar splice ok")
    else:
        # pulse-specific: look for pulseSparkSvg function body
        idx = prev.find("function pulseSparkSvg")
        assert idx > 0
        end = prev.find("function pulse", idx + 10)
        if end < 0:
            end = prev.find("\nfunction ", idx + 10)
        body = prev[idx:end]
        if "slot - 2" in body and "slot >= 5" not in body:
            body2 = body.replace(
                "const barW = Math.max(1, slot - 2);",
                "const gap = (slot >= 5) ? 2 : Math.max(0.35, slot * 0.3);\n  const barW = Math.max(1, slot - gap);",
                1,
            )
            prev = prev[:idx] + body2 + prev[end:]
            print("function-scoped bar splice ok")
        else:
            print("WARN could not splice bar formula")
PREV.write_text(prev, encoding="utf-8")
h = hashlib.sha256()
with open(PREV, "rb") as f:
    for chunk in iter(lambda: f.read(8 * 1024 * 1024), b""):
        h.update(chunk)
print("SHA256", h.hexdigest().upper())
print("bytes", PREV.stat().st_size)
p2 = PREV.read_text(encoding="utf-8")
print("confirm call100", p2.count(new_call), "call56", p2.count(old_call), "gap", p2.count("slot >= 5) ? 2"))
