from pathlib import Path
app = Path("ui/js/app.js")
txt = app.read_text(encoding="utf-8")
old = '''  const pack = trBeeCollectDots(doc, meta, state, shown);
  const w = Math.max(320, Math.min(980, (bee && bee.clientWidth) ? bee.clientWidth : 720));
  const h = 168;
  const layout = trBeeLayout(pack.dots, w, h);
  const dayLabel = meta ? ("day " + meta.date) : ("all " + shown.length + " days in filter");
  const html = trBeeSvgHtml(layout, { title: dayLabel + " · " + trackNum(pack.dots.length) + " calls" });
  trBeeFlip(bee, html);'''
new = '''  // Prefer the selected day. If that day has no closed-horizon R yet (common on
  // the newest published day), fall back to all shown-tier days so the beeswarm
  // is not an empty open-tray — labelled honestly below.
  let pack = trBeeCollectDots(doc, meta, state, shown);
  let scope = meta ? ("day " + meta.date) : ("all " + shown.length + " days in filter");
  let fellBack = false;
  const closedN = pack.dots.filter((d) => !d.openOnly).length;
  if (meta && closedN === 0 && shown && shown.length > 1) {
    pack = trBeeCollectDots(doc, null, state, shown);
    scope = "all " + shown.length + " days in filter (selected day has no closed horizon yet)";
    fellBack = true;
  }
  const w = Math.max(320, Math.min(980, (bee && bee.clientWidth) ? bee.clientWidth : 720));
  const h = 168;
  const layout = trBeeLayout(pack.dots, w, h);
  const html = trBeeSvgHtml(layout, { title: scope + " · " + trackNum(layout.placed.length) + " closed dots" });
  trBeeFlip(bee, html);'''
if old not in txt:
    raise SystemExit("pack block not found")
txt = txt.replace(old, new, 1)
# also mention fallback in note
old_note = '''    if (pack.capped) bits.push("capped at " + pack.cap + " of " + trackNum(pack.total) + " entries");'''
new_note = '''    if (pack.capped) bits.push("capped at " + pack.cap + " of " + trackNum(pack.total) + " entries");
    if (fellBack) bits.push("selected day open-only — beeswarm shows closed calls across the filter");'''
if old_note not in txt:
    raise SystemExit("note bit not found")
txt = txt.replace(old_note, new_note, 1)
app.write_text(txt, encoding="utf-8")
print("fallback ok")
# syntax
import subprocess
r=subprocess.run(["node","--check","ui/js/app.js"], capture_output=True, text=True)
print("check", r.returncode, (r.stderr or "ok")[:200])
