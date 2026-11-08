/* ui/js/icons.js — the inline-SVG icon helper (V1 redesign, Appendix B).
 *
 * One source of truth: ui/icons.manifest.json + ui/icons/<name>.svg. The build
 * (build_theme_matrix.py) inlines both into `window.SATMAPS_ICONS` and registers
 * THIS file in the scripts_bundle before app.js, so the artifact stays one
 * self-contained offline HTML file — no network, no sprite fetch.
 *
 * Rules (Appendix B):
 *   · every icon is inline SVG that paints in `currentColor`, so it takes the
 *     colour of the text it sits beside;
 *   · decorative icons are aria-hidden (they repeat the label next to them);
 *   · a meaningful icon carries role="img" + aria-label from the manifest;
 *   · an unknown name renders NOTHING ("" ) — a missing icon is never a
 *     substitute glyph and never a broken box.
 *
 * Usage:  iconSvg("bolt", 12)      -> '<svg class="ic" width="12" height="12" …>'
 *         iconLabel("leaf", 14, "Words") -> the same svg, label overridden
 */
(function () {
  "use strict";

  function table() {
    try {
      if (typeof window !== "undefined" && window.SATMAPS_ICONS) return window.SATMAPS_ICONS;
    } catch (_) { /* no window (node harness) */ }
    return {};
  }

  function names() {
    return Object.keys(table());
  }

  function has(name) {
    return !!table()[String(name)];
  }

  // The svg markup for `name`, sized `size` px (default 12), with the class
  // `cls` (default "ic") and the manifest's accessibility attributes.
  function iconSvg(name, size, opts) {
    const o = opts || {};
    const rec = table()[String(name)];
    if (!rec || !rec.svg) return "";
    const px = Number(size) > 0 ? Number(size) : 12;
    const cls = o.cls ? String(o.cls) : "ic";
    const label = (o.label !== undefined && o.label !== null && o.label !== "")
      ? String(o.label)
      : (rec.ariaLabel ? String(rec.ariaLabel) : "");
    const a11y = label
      ? ` role="img" aria-label="${escapeAttr(label)}"`
      : ` aria-hidden="true" focusable="false"`;
    return `<svg class="${escapeAttr(cls)}" width="${px}" height="${px}" viewBox="0 0 16 16"${rootAttrs(rec.svg)}${a11y} style="vertical-align:-0.14em;">${innerOf(rec.svg)}</svg>`;
  }

  // The manifest svg files carry their own <svg …> wrapper; the helper re-emits
  // only the inside so the caller controls size, class and a11y attributes.
  function innerOf(svg) {
    const s = String(svg);
    const open = s.indexOf(">");
    const close = s.lastIndexOf("</svg>");
    if (open === -1 || close === -1) return s;
    return s.slice(open + 1, close);
  }

  // …but the wrapper is where the painting lives (`fill="none" stroke="currentColor"
  // stroke-width="1.4"`). Dropping it left every icon on SVG's default black fill —
  // invisible on the dark UI (measured 2026-09-22, tools/_p8_iconcolor_probe.cjs:
  // 11/11 visible icons fill rgb(0,0,0), stroke none). So the root's presentation
  // attributes are carried forward; only the ones the call site owns are dropped.
  const OWNED = { class: 1, width: 1, height: 1, viewbox: 1, role: 1, "aria-label": 1, "aria-hidden": 1, focusable: 1, style: 1, id: 1 };
  function rootAttrs(svg) {
    const s = String(svg);
    const m = /<svg\b([^>]*)>/i.exec(s);
    if (!m) return "";
    const re = /([a-zA-Z-:]+)\s*=\s*"([^"]*)"/g;
    const keep = [];
    let a;
    while ((a = re.exec(m[1]))) {
      if (OWNED[a[1].toLowerCase()]) continue;
      keep.push(`${a[1]}="${escapeAttr(a[2])}"`);
    }
    return keep.length ? " " + keep.join(" ") : "";
  }

  function escapeAttr(v) {
    return String(v).replace(/&/g, "&amp;").replace(/"/g, "&quot;").replace(/</g, "&lt;").replace(/>/g, "&gt;");
  }

  // The meaning text from the manifest — used in title= attributes so a hover
  // explains the glyph instead of leaving it ambiguous.
  function meaning(name) {
    const rec = table()[String(name)];
    return rec && rec.meaning ? String(rec.meaning) : "";
  }

  window.SatMapsIcons = { svg: iconSvg, markup: iconSvg, has: has, names: names, meaning: meaning };
})();
