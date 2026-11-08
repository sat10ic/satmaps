const fs = require("fs");
const h = fs.readFileSync("market_map_preview_signal.html", "utf8");

// Locate key markers from the build
const styleOpen = h.indexOf("<style id=\"sm-fonts\">");
const cssEnd = h.indexOf("</style>", h.indexOf("__INLINE_CSS__") >= 0 ? 0 : h.indexOf("<style>\n")) ;
// Better: find first <style> after fonts that holds app css - actually build splices fonts then <style>\nCSS
const appStyleStart = h.indexOf("<style>\n", styleOpen >= 0 ? styleOpen : 0);
// After CSS comes rest of head/body from shell

// Simpler approach: extract body inner content related to drawer + everything from a known unique modern marker
const multi = h.indexOf('id="d-multi-clock"');
console.log("multi-clock at", multi);

// Find the shell's doctype/html start in preview - should be start of file
console.log("starts", h.slice(0, 80));

// Find where inlined app JS starts (usually <script> with STATE or openDrawer)
const appJsMarker = h.indexOf("function openDrawer(sym)");
console.log("openDrawer at", appJsMarker);

// Find scripts bundle start
const scriptsComment = h.indexOf("<!-- __INLINE_SCRIPTS__ -->");
console.log("scripts comment", scriptsComment);
const firstVendor = h.indexOf("<script>\nwindow.SATMapsCopy") >= 0 ? h.indexOf("<script>\nwindow.SATMapsCopy") : h.indexOf("<script>\nwindow.SATMAPS_ICONS");
console.log("first vendor-ish", firstVendor);

// DATA
const dataIdx = h.indexOf("window.DATA = ");
console.log("DATA", dataIdx);

// For reconstruction: take HTML from start until the big CSS style, replace CSS with placeholder,
// continue until scripts, etc.

// Find: after fonts+css </style>, shell continues. Count style tags.
let idx = 0, styles = [];
while (true) {
  const a = h.indexOf("<style", idx);
  if (a < 0) break;
  const b = h.indexOf("</style>", a);
  styles.push({ a, b, snip: h.slice(a, a + 60).replace(/\n/g, " ") });
  idx = b + 1;
  if (styles.length > 8) break;
}
console.log("styles", JSON.stringify(styles, null, 2));
