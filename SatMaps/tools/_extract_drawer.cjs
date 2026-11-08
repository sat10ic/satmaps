const fs = require("fs");
const h = fs.readFileSync("market_map_preview_signal.html", "utf8");
// Find drawer block in built artifact
const start = h.indexOf('<aside class="drawer" id="drawer"');
const end = h.indexOf("</aside>", start) + "</aside>".length;
console.log("drawer start", start, "end", end, "len", end - start);
const drawer = h.slice(start, end);
fs.writeFileSync("views/audit/_map_probe/_good_drawer.html", drawer);
console.log("drawer lines", drawer.split(/\n/).length);
console.log("has multi-clock", drawer.includes("d-multi-clock"));
console.log("has why", drawer.includes("drawer-why"));
console.log("has theme-drawer", drawer.includes("theme-drawer"));
// Also find how much of shell is recoverable: look for body content before first big script with DATA
const bodyStart = h.indexOf("<body");
const dataIdx = h.indexOf("window.DATA = ");
console.log("body", bodyStart, "data", dataIdx);
