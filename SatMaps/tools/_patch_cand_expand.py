from pathlib import Path
card = Path("ui/js/card.js")
ct = card.read_text(encoding="utf-8")

# 1) Family glyph in identity line1
old = '''    `<div class="cr-line1" title="${scEsc(`last close ${pxTxt} · ${ind} · ${patternRaw}`)}"><b class="cr-sym">${scEsc(crSymTrunc(r.s))}</b> <span class="cr-px num">${pxTxt}</span>` +
      (fresh ? `<span class="cr-d1" title="${scEsc(freshTitle)}">${scEsc(fresh)}</span>` : "") + `</div>` +'''
new = '''    `<div class="cr-line1" title="${scEsc(`last close ${pxTxt} · ${ind} · ${patternRaw}`)}">` +
      (typeof scFamilyGlyphHtml === "function" ? scFamilyGlyphHtml(r) : "") +
      `<b class="cr-sym">${scEsc(crSymTrunc(r.s))}</b> <span class="cr-px num">${pxTxt}</span>` +
      (fresh ? `<span class="cr-d1" title="${scEsc(freshTitle)}">${scEsc(fresh)}</span>` : "") + `</div>` +'''
if old not in ct:
    raise SystemExit("cr-line1 splice missing")
ct = ct.replace(old, new, 1)
print("identity glyph ok")

# 2) paintCandSpark accepts height/width opts; 10px -> 11px
old_paint = '''function paintCandSpark(el, r) {
  try {
    if (!el || typeof el.querySelector !== "function") return false;
    const cv = el.querySelector("canvas.cr-spark");
    if (!cv || typeof cv.getContext !== "function") return false;
    const bars = crSparkBars(r);
    if (!bars.length) return false;
    const plan = g1PlanFor(r);
    const pivot = (plan.ok && plan.pivot !== null && plan.pivot !== undefined) ? Number(plan.pivot) : null;
    const stop = (plan.ok && plan.stop !== null && plan.stop !== undefined) ? Number(plan.stop) : null;
    const dpr = (typeof window !== "undefined" && window.devicePixelRatio) ? window.devicePixelRatio : 1;
    const cssW = CR_SPARK_W, cssH = CR_SPARK_H;'''
new_paint = '''function paintCandSpark(el, r, opts) {
  try {
    if (!el || typeof el.querySelector !== "function") return false;
    const cv = el.querySelector("canvas.cr-spark");
    if (!cv || typeof cv.getContext !== "function") return false;
    const bars = crSparkBars(r);
    if (!bars.length) return false;
    const plan = g1PlanFor(r);
    const pivot = (plan.ok && plan.pivot !== null && plan.pivot !== undefined) ? Number(plan.pivot) : null;
    const stop = (plan.ok && plan.stop !== null && plan.stop !== undefined) ? Number(plan.stop) : null;
    const dpr = (typeof window !== "undefined" && window.devicePixelRatio) ? window.devicePixelRatio : 1;
    const o = opts || {};
    const cssW = Math.max(CR_SPARK_W, Number(o.width) || CR_SPARK_W);
    const cssH = Math.max(CR_SPARK_H, Number(o.height) || CR_SPARK_H);
    try { cv.style.width = cssW + "px"; cv.style.height = cssH + "px"; } catch (_) {}'''
if old_paint not in ct:
    raise SystemExit("paintCandSpark header missing")
ct = ct.replace(old_paint, new_paint, 1)
ct = ct.replace('ctx.font = "10px ui-monospace, SFMono-Regular, Menlo, Consolas, monospace";',
                'ctx.font = "11px ui-monospace, SFMono-Regular, Menlo, Consolas, monospace";', 1)
print("paintCandSpark opts + 11px")

# 3) Wire hover expand on makeCandRow
if "scWireCandSparkExpand" not in ct:
    fn = '''
// §6.2 Setups row hover expands the mini-candle spark (re-paint; reduced-motion snaps).
const CR_SPARK_EXPAND_H = 72;
const CR_SPARK_EXPAND_W = 160;
function scWireCandSparkExpand(el, r) {
  if (!el || !r) return;
  if (!el.querySelector("canvas.cr-spark")) return;
  if (el.dataset.sparkExpandWired === "1") return;
  el.dataset.sparkExpandWired = "1";
  const paint = (h, w) => { try { paintCandSpark(el, r, { height: h, width: w }); } catch (_) {} };
  el.addEventListener("mouseenter", () => {
    el.classList.add("cr-spark-exp");
    paint(CR_SPARK_EXPAND_H, CR_SPARK_EXPAND_W);
  });
  el.addEventListener("mouseleave", () => {
    el.classList.remove("cr-spark-exp");
    paint(CR_SPARK_H, CR_SPARK_W);
  });
}
'''
    ct = ct.replace("function makeCandRow(row, opts) {", fn + "\nfunction makeCandRow(row, opts) {", 1)
    old_m = '''  if (o.paint !== false) { try { mountCandSpark(el, r); } catch (_) {} }
  return el;
}'''
    new_m = '''  if (o.paint !== false) { try { mountCandSpark(el, r); } catch (_) {} }
  try { scWireCandSparkExpand(el, r); } catch (_) {}
  return el;
}'''
    if old_m not in ct:
        raise SystemExit("makeCandRow end missing")
    ct = ct.replace(old_m, new_m, 1)
    print("cand-row hover expand wired")
else:
    print("cand expand already present")

card.write_text(ct, encoding="utf-8")

# hero.css for cand-row glyph + expand
hero = Path("ui/css/hero.css")
ht = hero.read_text(encoding="utf-8")
extra = r'''
html[data-theme="signal"] .cand-row .sc-fam-glyph { margin-right: 4px; }
html[data-theme="signal"] .cand-row.cr-spark-exp canvas.cr-spark {
  box-shadow: 0 0 0 2px #0B3D91;
}
html[data-theme="signal"] .cand-row canvas.cr-spark {
  transition: height 160ms steps(4), width 160ms steps(4);
}
'''
if "cr-spark-exp" not in ht:
    hero.write_text(ht.rstrip() + "\n" + extra, encoding="utf-8")
    print("hero cand expand css")
else:
    print("hero cand css exists")

# syntax
import subprocess
r = subprocess.run(["node", "--check", "ui/js/card.js"], capture_output=True, text=True)
print("card check", r.returncode, r.stderr[:300] if r.stderr else "ok")
