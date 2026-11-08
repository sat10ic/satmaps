/* Extract the rendered "Moves worth inspection" strip order from an artifact.
 *
 * CLI: node tools/sb_extract_strip.cjs <artifact.html> --out <json path> [--no-expand]
 *
 * Used by the S-05 new/moved-arrow mechanism: the builder embeds `discPrev`
 * (symbol -> previous published position) extracted from the PRIOR artifact, and
 * the strip prints new / moved up / moved down against it. Nothing here is
 * invented: rows come from the artifact's own rendered DOM; the compared session
 * is printed from the artifact's own header.
 */
"use strict";

const fs = require("fs");
const path = require("path");

const REPO = path.resolve(__dirname, "..");
const CANDIDATES = [
  path.join(REPO, "..", "unidesk_terminal", "node_modules", "playwright"),
  path.join(REPO, "node_modules", "playwright"),
  "playwright",
];
(process.env.NODE_PATH || "").split(path.delimiter).filter(Boolean)
  .forEach((p) => CANDIDATES.push(path.join(p, "playwright")));
function loadPlaywright() {
  for (const c of CANDIDATES) { try { return require(c); } catch (_) {} }
  throw new Error("playwright not found");
}

const argv = process.argv.slice(2);
const FILE = argv.find((a) => !a.startsWith("--"));
if (!FILE) { console.error("usage: node tools/sb_extract_strip.cjs <artifact.html> --out <json>"); process.exit(2); }
const arg = (n, d) => { const i = argv.indexOf("--" + n); return i >= 0 && argv[i + 1] ? argv[i + 1] : d; };
const OUT = arg("out", "");
const EXPAND = !argv.includes("--no-expand");
const ART = path.isAbsolute(FILE) ? FILE : path.join(REPO, FILE);
if (!fs.existsSync(ART)) { console.error("no such artifact: " + ART); process.exit(2); }

(async () => {
  const { chromium } = loadPlaywright();
  const browser = await chromium.launch();
  const page = await browser.newPage({ viewport: { width: 1600, height: 1200 } });
  const errs = [];
  page.on("pageerror", (e) => errs.push(String(e.message).slice(0, 200)));
  page.on("console", (m) => { if (m.type() === "error") errs.push(m.text().slice(0, 200)); });
  await page.goto("file:///" + ART.replace(/\\/g, "/"), { waitUntil: "load", timeout: 300000 });
  await page.waitForFunction(() => !!document.querySelector("#today"), { timeout: 120000 }).catch(() => {});
  await page.evaluate(() => {
    const cands = [document.querySelector("#nav-today"),
      document.querySelector('[data-screen="today"]'),
      document.querySelector('[data-view="today"]')];
    for (const n of cands) { if (n) { try { n.click(); return; } catch (_) {} } }
    const t = [...document.querySelectorAll("button,a")].find((b) => /^\s*today\s*$/i.test(b.textContent || "") && b.offsetParent !== null);
    if (t) t.click();
  });
  await page.waitForTimeout(4000);
  const ok = await page.evaluate(() => {
    const t = document.getElementById("today");
    return !!t && getComputedStyle(t).display !== "none";
  });
  if (!ok || !(await page.$(".today-disc-head"))) {
    await page.evaluate(() => {
      const t = document.getElementById("today");
      if (t) { t.style.display = ""; document.querySelectorAll("#today .is-explore").forEach((n) => n.classList.remove("is-explore")); }
      if (typeof window.renderToday === "function") window.renderToday(t);
    });
    await page.waitForTimeout(3000);
  }
  await page.waitForFunction(() => {
    const h = document.querySelector(".today-disc-head");
    return h && h.textContent.length > 0;
  }, { timeout: 120000 }).catch(() => {});

  if (EXPAND) {
    const more = await page.$(".today-disc-more, button.disc-more");
    if (more) { try { await more.click(); await page.waitForTimeout(1500); } catch (_) {} }
  }

  const data = await page.evaluate(() => {
    const txt = (e) => (e ? e.textContent.replace(/\s+/g, " ").trim() : "");
    const header = txt(document.querySelector(".today-disc-head"));
    const msess = header.match(/as of (\d{4}-\d{2}-\d{2})/);
    const rows = [...document.querySelectorAll(".disc-row")].map((r, i) => {
      const sym = txt(r.querySelector(".disc-sym"));
      const kind = r.querySelector(".disc-badge.disc-burst") ? "theme"
        : (r.querySelector(".disc-badge.disc-ipo") ? "ipo" : "stock");
      const why = txt(r.querySelector(".disc-why"));
      const m = why.match(/^(\d)\/3 evidenced/);
      return { pos: i + 1, sym, kind, have: m ? parseInt(m[1], 10) : null };
    });
    return { header, session: msess ? msess[1] : null, rows };
  });
  await browser.close();

  const payload = {
    source_artifact: path.basename(ART),
    artifact_sha256_at_extract_time: null,
    compared_session: data.session,
    extracted_at: new Date().toISOString(),
    console_errors: errs.slice(0, 3),
    rows: data.rows,
  };
  if (OUT) {
    const p = path.isAbsolute(OUT) ? OUT : path.join(REPO, OUT);
    fs.mkdirSync(path.dirname(p), { recursive: true });
    fs.writeFileSync(p, JSON.stringify(payload, null, 2));
    console.log("wrote " + p + " · " + data.rows.length + " rows · compared session " + data.session);
  } else {
    console.log(JSON.stringify(payload, null, 2));
  }
  process.exit(errs.length ? 1 : 0);
})().catch((e) => { console.error(e); process.exit(1); });
