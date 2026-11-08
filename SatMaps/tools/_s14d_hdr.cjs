/* S-14d header geometry check. node tools/_s14d_hdr.cjs <artifact.html> */
"use strict";
const path = require("path");
const REPO = path.resolve(__dirname, "..");
const CAND = [path.join(REPO, "..", "unidesk_terminal", "node_modules", "playwright"), path.join(REPO, "node_modules", "playwright"), "playwright"];
(process.env.NODE_PATH || "").split(path.delimiter).filter(Boolean).forEach((p) => CAND.push(path.join(p, "playwright")));
function lp() { for (const c of CAND) { try { return require(c); } catch (_) {} } throw new Error("playwright not found"); }
const FILE = path.resolve(process.argv[2] || "market_map_preview_signal.html");
(async () => {
  const { chromium } = lp();
  const browser = await chromium.launch();
  const ctx = await browser.newContext({ viewport: { width: 1796, height: 900 }, deviceScaleFactor: 1 });
  const page = await ctx.newPage();
  await page.goto("file:///" + FILE.replace(/\\/g, "/"), { waitUntil: "load", timeout: 180000 });
  await page.waitForFunction(() => !!document.getElementById("today"), { timeout: 45000 }).catch(() => {});
  await page.waitForTimeout(2500);
  await page.evaluate(() => { try { window.openSettingsModal(); } catch (e) {} });
  await page.waitForTimeout(900);
  const out = await page.evaluate(() => {
    const d = document.getElementById("settings-dialog");
    const t = d.querySelector(".sm-title"), s = d.querySelector(".sm-sub"), tabs = d.querySelector(".sm-tabs"), hdr = d.querySelector(".sm-header");
    const R = (e) => { if (!e) return null; const b = e.getBoundingClientRect(); return [Math.round(b.x), Math.round(b.y), Math.round(b.width), Math.round(b.height)]; };
    const title = t ? { text: t.textContent.replace(/\s+/g, " ").trim(), rect: R(t), gear: !!t.querySelector("svg"), disp: getComputedStyle(t).display, vis: getComputedStyle(t).visibility, fs: getComputedStyle(t).fontSize, op: getComputedStyle(t).opacity } : null;
    const sub = s ? { text: s.textContent.replace(/\s+/g, " ").trim().slice(0, 90), rect: R(s), disp: getComputedStyle(s).display } : null;
    const tb = tabs ? { rect: R(tabs), disp: getComputedStyle(tabs).display } : null;
    const inter = (a, b) => (a && b) ? !(a[0] + a[2] <= b[0] || b[0] + b[2] <= a[0] || a[1] + a[3] <= b[1] || b[1] + b[3] <= a[1]) : null;
    return { title, sub, tabs: tb, header: R(hdr), overlapTitleTabs: inter(title && title.rect, tb && tb.rect), overlapSubTabs: inter(sub && sub.rect, tb && tb.rect) };
  });
  console.log(JSON.stringify(out, null, 1));
  await browser.close();
})().catch((e) => { console.error(e); process.exit(1); });
