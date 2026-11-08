const fs = require("fs");
const h = fs.readFileSync("market_map_preview_signal.html", "utf8");
const afterCss = h.indexOf("</style>", h.indexOf("<style>\r") > 0 ? h.indexOf("<style>\r") : h.indexOf("<style>\n")) ;
// find SECOND </style> (app css)
const firstStyle = h.indexOf("<style");
const firstEnd = h.indexOf("</style>", firstStyle);
const secondStyle = h.indexOf("<style", firstEnd);
const secondEnd = h.indexOf("</style>", secondStyle);
const bodyStart = secondEnd + "</style>".length;
const firstScript = h.indexOf("<script>", bodyStart);
console.log({ firstStyle, firstEnd, secondStyle, secondEnd, bodyStart, firstScript });

const headStart = h.slice(0, firstStyle); // doctype through before fonts
const bodyHtml = h.slice(bodyStart, firstScript);

// Find footer in remaining after app.js - or in body
const footerIdx = bodyHtml.indexOf("compliance-footer");
console.log("footer in body?", footerIdx);
console.log("body tail", bodyHtml.slice(-400));

// Check format placeholders remaining
const braces = bodyHtml.match(/\{[a-zA-Z_][a-zA-Z0-9_]*\}/g);
console.log("brace tokens", [...new Set(braces || [])].slice(0, 40));

// session stamped?
console.log("session mentions", (bodyHtml.match(/2026-09-25/g) || []).length);
console.log("headStart", headStart.slice(0, 200));
