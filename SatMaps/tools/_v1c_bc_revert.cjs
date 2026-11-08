#!/usr/bin/env node
/* V1-C scratch tool: revert the three breadth_command.js hunks in place so the
 * pre-change baseline can be measured, then restore. Not a product tool. */
const fs = require("fs");
const P = "ui/js/breadth_command.js";
const mode = process.argv[2];
const MINE = "/tmp/bc.mine.js";
const ORIG = "/tmp/bc.orig.js";

const pairs = [
  [
    '      /* V1-C (2026-10-07, amateur-comprehension pass): "DMA" is an abbreviation an\n' +
    '         amateur reader has no way to expand from this screen. Key names are unchanged;\n' +
    '         only the words the reader sees become plain. Same three measures, same order. */\n' +
    '      var name = key === "above20dma" ? "Above 20-day average" : key === "above50dma" ? "Above 50-day average" : "Above 200-day average";',
    '      var name = key === "above20dma" ? "Above 20 DMA" : key === "above50dma" ? "Above 50 DMA" : "Above 200 DMA";',
  ],
  [
    '      /* V1-C (2026-10-07, amateur-comprehension pass): a date range is not a middle-dot\n' +
    '         chain and the "\u2192" is a frontend-design tell. Same count, same two dates. */\n' +
    '      text: dates.length + " recorded sessions, from " + (dates[0] || "\u2014") + " to " + (dates[dates.length - 1] || "\u2014")',
    '      text: dates.length + " sessions \u00b7 " + (dates[0] || "\u2014") + " \u2192 " + (dates[dates.length - 1] || "\u2014")',
  ],
  [
    '    /* V1-C (2026-10-07, amateur-comprehension pass): "BREADTH COMMAND" was an all-caps\n' +
    '       internal name for the screen, and the screen header directly above it already says\n' +
    '       "Breadth" with a one-sentence purpose. frontend-design\'s tell list rules out\n' +
    '       all-caps labels that carry no information. The anchor stays, at the same size and\n' +
    '       weight; only the shouting goes. */\n' +
    '    head.appendChild(el("span", "bc-title", { text: "Market breadth" }));',
    '    head.appendChild(el("span", "bc-title", { text: "BREADTH COMMAND" }));',
  ],
];

if (mode === "save") {
  fs.copyFileSync(P, MINE);
  console.log("saved current breadth_command.js to " + MINE);
  process.exit(0);
}

if (mode === "revert") {
  let s = fs.readFileSync(P, "utf8");
  let n = 0;
  for (const [mine, orig] of pairs) {
    if (s.includes(mine)) { s = s.split(mine).join(orig); n++; }
    else console.log("NOT FOUND (already reverted?): " + mine.slice(0, 70));
  }
  fs.writeFileSync(P, s);
  console.log("reverted " + n + "/" + pairs.length + " hunks");
  process.exit(0);
}

if (mode === "restore") {
  fs.copyFileSync(MINE, P);
  console.log("restored from " + MINE);
  process.exit(0);
}

console.error("usage: node tools/_v1c_bc_revert.cjs save|revert|restore");
process.exit(2);
