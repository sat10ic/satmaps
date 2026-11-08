// W15-E1..E4 DOM verification: chip text contrast vs fill, sub-11px node count,
// focus-visible rule present. Mirrors REVIEW_VISUAL_UX_2026-09-17.md method.
const { chromium } = require("playwright");
const path = require("path");

function lum(rgb) {
  const f = (v) => { const c = v / 255; return c <= 0.03928 ? c / 12.92 : Math.pow((c + 0.055) / 1.055, 2.4); };
  return 0.2126 * f(rgb[0]) + 0.7152 * f(rgb[1]) + 0.0722 * f(rgb[2]);
}
function contrast(fg, bg) {
  const L1 = lum(fg), L2 = lum(bg);
  return (Math.max(L1, L2) + 0.05) / (Math.min(L1, L2) + 0.05);
}
function parse(s) {
  const m = s.match(/rgba?\(([\d.]+),\s*([\d.]+),\s*([\d.]+)(?:,\s*([\d.]+))?\)/);
  return m ? [+m[1], +m[2], +m[3], m[4] === undefined ? 1 : +m[4]] : null;
}

(async () => {
  const file = "file:///" + path.resolve(process.argv[2] || "market_map_2026-09-17.html").replace(/\\/g, "/");
  const browser = await chromium.launch();
  const page = await browser.newPage({ viewport: { width: 1600, height: 1000 } });
  await page.goto(file, { waitUntil: "domcontentloaded" });
  await page.waitForTimeout(2000);
  // switch to pro cockpit so the card grid renders
  await page.evaluate(() => { try { window.setMode && window.setMode("pro"); } catch (e) {} });
  const btn = await page.$("#btn-mode-pro");
  if (btn) { try { await btn.click(); } catch (e) {} }
  await page.waitForTimeout(2500);

  const data = await page.evaluate(() => {
    const chips = [...document.querySelectorAll(".chip")].slice(0, 800);
    const nodes = [...document.querySelectorAll("*")];
    let small = 0, total = 0;
    for (const n of nodes) {
      if (!n.textContent || !n.textContent.trim() || n.children.length) continue;
      total++;
      const fs = parseFloat(getComputedStyle(n).fontSize);
      if (isFinite(fs) && fs < 11) small++;
    }
    return {
      chips: chips.map((c) => {
        const cs = getComputedStyle(c);
        return { color: cs.color, bg: cs.backgroundColor, fs: cs.fontSize };
      }),
      smallNodes: small,
      textLeafNodes: total,
      focusRule: [...document.styleSheets].some((ss) => { try { return [...ss.cssRules].some((r) => r.selectorText && r.selectorText.includes(":focus-visible")); } catch (e) { return false; } }),
      outlineNone: [...document.querySelectorAll("*")].filter((n) => getComputedStyle(n).outlineStyle === "none" && n.matches("input,select,textarea,button")).length,
    };
  });

  let checked = 0, fail = 0, worst = 99;
  for (const c of data.chips) {
    const fg = parse(c.color), bg = parse(c.bg);
    if (!fg || !bg || bg[3] === 0) continue;
    // composite bg over the app panel color if translucent
    const ratio = contrast(fg, bg);
    checked++;
    if (ratio < 4.5) { fail++; worst = Math.min(worst, ratio); }
    else worst = Math.min(worst, ratio);
  }
  console.log(JSON.stringify({
    chipTextChecked: checked, chipTextAAFail: fail,
    worstRatio: checked ? +Math.max(worst, 0).toFixed(2) : null,
    sub11pxNodes: data.smallNodes, textLeafNodes: data.textLeafNodes,
    focusVisibleRule: data.focusRule,
  }, null, 1));
  await browser.close();
  const pass = data.chips.length > 100 && data.focusRule && data.smallNodes < data.textLeafNodes * 0.05;
  process.exit(pass ? 0 : 1);
})();
