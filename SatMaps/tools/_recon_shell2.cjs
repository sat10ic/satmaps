const fs = require("fs");
const h = fs.readFileSync("market_map_preview_signal.html", "utf8");
const afterCss = 480033 + "</style>".length;
console.log("afterCss", afterCss, h.slice(afterCss, afterCss + 200));
const dataIdx = h.indexOf("window.DATA = ");
// Find last </script> or script starts before DATA
const bodyChunk = h.slice(afterCss, dataIdx);
console.log("bodyChunk len", bodyChunk.length);
// Find script tags in bodyChunk
const scriptStarts = [];
let i = 0;
while (i < bodyChunk.length) {
  const a = bodyChunk.indexOf("<script", i);
  if (a < 0) break;
  scriptStarts.push({ a: afterCss + a, snip: bodyChunk.slice(a, a + 80).replace(/\n/g, " ") });
  i = a + 1;
  if (scriptStarts.length > 30) break;
}
console.log("scripts before DATA", scriptStarts.length);
scriptStarts.slice(0, 15).forEach((s) => console.log(s.a, s.snip));
// Find bubtip / chart-workspace to know shell body end-ish
console.log("bubtip", h.indexOf('id="bubtip"'));
console.log("chart-workspace", h.indexOf('id="chart-workspace"'));
console.log("INLINE_APP", h.indexOf("__INLINE_APP_JS__"));
console.log("PAYLOAD", h.indexOf("__PAYLOAD_JSON__"));
// look near DATA for script wrapper
console.log("near DATA", h.slice(dataIdx - 100, dataIdx + 40).replace(/\n/g, " "));
