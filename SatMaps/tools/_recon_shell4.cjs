const fs = require("fs");
const h = fs.readFileSync("market_map_preview_signal.html", "utf8");
const fi = h.indexOf("compliance-footer");
console.log("footer at", fi);
console.log(h.slice(fi - 80, fi + 300));
console.log("file end", h.slice(-200));
// Reconstruct shell
const firstStyle = h.indexOf("<style");
const firstEnd = h.indexOf("</style>", firstStyle);
const secondStyle = h.indexOf("<style", firstEnd);
const secondEnd = h.indexOf("</style>", secondStyle);
const bodyStart = secondEnd + "</style>".length;
const firstScript = h.indexOf("<script>", bodyStart);
const headStart = h.slice(0, firstStyle);
let bodyHtml = h.slice(bodyStart, firstScript);
// Put back {session} in title if stamped
let head = headStart.replace(/SatMaps · 2026-09-25/g, "SatMaps · {session}");
bodyHtml = bodyHtml.replace(/2026-09-25/g, "{session}");
// Footer from preview
const footerMatch = h.slice(fi - 20).match(/<footer id="compliance-footer">[\s\S]*?<\/footer>/);
const footer = footerMatch ? footerMatch[0] : '<footer id="compliance-footer">Analytics tool — not investment advice.</footer>';
const shell = head
  + "<style>\n__INLINE_CSS__</style>\n"
  + bodyHtml
  + "\n<!-- __INLINE_SCRIPTS__ -->\n\n<script>\n__INLINE_APP_JS__</script>\n  "
  + footer
  + "\n</body></html>\n";
fs.writeFileSync("ui/html/shell.html", shell);
console.log("wrote shell", shell.length, "lines", shell.split(/\n/).length);
console.log("has multi-clock", shell.includes("d-multi-clock"));
console.log("has satmaps-topbar", shell.includes("satmaps-topbar"));
console.log("has INLINE", shell.includes("__INLINE_CSS__") && shell.includes("__INLINE_APP_JS__"));
console.log("brace count", (shell.match(/\{[a-zA-Z_]+\s*\}/g) || []).length);
