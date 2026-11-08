// tools/semantic_fingerprint.cjs - V04 clause 1: semantic equivalence across module extraction.
//
// Captures a deterministic semantic digest of every route: for each visible element, the tag,
// its data-* attributes, its class list, and its trimmed text — hashed (sha256) per route plus
// a whole-desk digest. Extraction refactors (monolith -> modules) must reproduce this digest
// exactly; volatile state (timestamps, decision records) is excluded by never recording
// decisions during capture and by hashing structure/attrs, not inline styles.
//
//   node tools/semantic_fingerprint.cjs                      -> prints digests
//   node tools/semantic_fingerprint.cjs --save <file>        -> save baseline
//   node tools/semantic_fingerprint.cjs --check <file>       -> compare against baseline (exit 1 on drift)
"use strict";
const path = require("path");
const fs = require("fs");
const crypto = require("crypto");
const SATMAPS = path.resolve(__dirname, "..");
const NM = path.resolve(SATMAPS, "..", "unidesk_terminal", "node_modules");
const { chromium } = require(path.join(NM, "playwright"));

const ROUTES = ["stack", "map", "dossier", "quadrant", "dispatch"];

(async () => {
  const browser = await chromium.launch();
  const page = await browser.newPage({ viewport: { width: 1816, height: 950 }, colorScheme: "light" });
  const errs = [];
  page.on("pageerror", (e) => errs.push(e.message));
  await page.goto("file:///" + path.join(SATMAPS, "design/prototype/rts_game.html").split(path.sep).join("/"), { waitUntil: "load" });
  await page.waitForSelector('body[data-ready="true"]', { timeout: 8000 });

  const digests = {};
  for (const route of ROUTES) {
    await page.evaluate((r) => window.__RTS_API.setScreen(r), route);
    await page.waitForTimeout(120);
    const sem = await page.evaluate((rt) => {
      const root = document.getElementById("screen-" + rt);
      const rows = [];
      root.querySelectorAll("*").forEach((el) => {
        const attrs = Array.from(el.attributes)
          .filter((a) => a.name.startsWith("data-") || a.name === "role" || a.name === "aria-label")
          .sort((a, b) => a.name.localeCompare(b.name))
          .map((a) => a.name + "=" + a.value)
          .join("|");
        const text = (el.childNodes.length && Array.from(el.childNodes).some((n) => n.nodeType === 3))
          ? (el.textContent || "").replace(/\s+/g, " ").trim().slice(0, 120)
          : "";
        rows.push(el.tagName + "[" + (el.className || "") + "]{" + attrs + "}(" + text + ")");
      });
      const workflow = document.body.getAttribute("data-workflow");
      const mode = document.body.getAttribute("data-mode");
      return rows.join("\n") + "\n##workflow=" + workflow + ",mode=" + mode;
    }, route);
    digests[route] = crypto.createHash("sha256").update(sem, "utf8").digest("hex");
  }
  const whole = crypto.createHash("sha256").update(ROUTES.map((r) => digests[r]).join("|"), "utf8").digest("hex");
  const out = { captured: "semantic-fingerprint-v1", routes: ROUTES, digests, whole, errors: errs };
  console.log(JSON.stringify(out, null, 1));

  const argv = process.argv.slice(2);
  if (argv[0] === "--save" && argv[1]) {
    fs.writeFileSync(path.resolve(argv[1]), JSON.stringify(out, null, 1) + "\n");
    console.log("baseline -> " + argv[1]);
  } else if (argv[0] === "--check" && argv[1]) {
    const base = JSON.parse(fs.readFileSync(path.resolve(argv[1]), "utf8"));
    const drift = ROUTES.filter((r) => base.digests[r] !== digests[r]);
    console.log(drift.length === 0 && !errs.length ? "SEMANTICALLY IDENTICAL" : "DRIFT: " + drift.join(","));
    process.exit(drift.length === 0 && !errs.length ? 0 : 1);
  }
  await browser.close();
})().catch((e) => { console.error(e); process.exit(2); });
