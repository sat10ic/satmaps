// tools/build_desk.cjs - V04 clause 2: deterministic offline single-file build.
//
// Inlines every referenced css/js into one self-contained HTML (no network fetch at runtime),
// emits a deterministic asset/version manifest (sorted, sha256, no timestamps), and smoke-tests
// the build in Chromium (boots, ready, zero non-file network requests). Run twice -> identical
// bytes (determinism is the contract; the tool asserts it when passed --twice).
//
//   node tools/build_desk.cjs [--twice]
"use strict";
const path = require("path");
const fs = require("fs");
const crypto = require("crypto");
const SATMAPS = path.resolve(__dirname, "..");
const NM = path.resolve(SATMAPS, "..", "unidesk_terminal", "node_modules");
const { chromium } = require(path.join(NM, "playwright"));

const SRC = path.join(SATMAPS, "design", "prototype", "rts_game.html");
const OUTDIR = path.join(SATMAPS, "design", "build");
const OUT = path.join(OUTDIR, "desk.html");
const MANIFEST = path.join(OUTDIR, "manifest.json");

function sha(buf) { return crypto.createHash("sha256").update(buf).digest("hex"); }

function build() {
  let html = fs.readFileSync(SRC, "utf8");
  const files = [];
  const proto = (f) => path.join(SATMAPS, "design", "prototype", f);
  const root = (f) => path.join(SATMAPS, f);

  // inline local css/js by rewriting their tags; vendored + module scripts inlined in order
  html = html.replace(/<link rel="stylesheet" href="([^"]+)"><\/link>|<link rel="stylesheet" href="([^"]+)">/g, (m, a, b) => {
    const rel = a || b;
    const p = path.join(SATMAPS, "design", "prototype", rel);
    let css = fs.readFileSync(p, "utf8");
    const fontPath = path.join(SATMAPS, "design", "prototype", "fonts", "PressStart2P-Regular.ttf");
    if (fs.existsSync(fontPath) && css.indexOf("fonts/PressStart2P-Regular.ttf") !== -1) {
      const b64 = fs.readFileSync(fontPath).toString("base64");
      css = css.split("url('fonts/PressStart2P-Regular.ttf')").join("url('data:font/ttf;base64," + b64 + "')");
    }
    files.push(rel);
    return "<style>\n" + css + "\n</style>";
  });
  html = html.replace(/<script src="([^"]+)"><\/script>/g, (m, rel) => {
    const p = rel.startsWith("..")
      ? path.join(SATMAPS, "design", "prototype", rel)
      : path.join(SATMAPS, "design", "prototype", rel);
    const js = fs.readFileSync(p, "utf8");
    files.push(rel);
    return "<script>\n" + js + "\n</script>";
  });

  files.sort();
  const manifest = {
    manifest_id: "satmaps.desk-build",
    manifest_version: "1.0.0",
    built_by: "tools/build_desk.cjs (attr-satmaps-v04-build-20260920-100)",
    entry: "design/build/desk.html",
    offline: "self-contained single HTML; zero runtime network fetches",
    determinism: "byte-identical across builds of the same inputs; no timestamps in this manifest",
    assets: files.map((f) => {
      const p = path.join(SATMAPS, "design", "prototype", f);
      return { file: f, bytes: fs.statSync(p).size, sha256: sha(fs.readFileSync(p)) };
    }),
    output_sha256: null
  };
  manifest.output_sha256 = sha(Buffer.from(html, "utf8"));
  fs.mkdirSync(OUTDIR, { recursive: true });
  fs.writeFileSync(OUT, html, "utf8");
  fs.writeFileSync(MANIFEST, JSON.stringify(manifest, null, 1) + "\n", "utf8");
  return { bytes: Buffer.byteLength(html), outSha: manifest.output_sha256, n: files.length };
}

const first = build();
console.log("build -> design/build/desk.html (" + first.bytes + " bytes, " + first.n + " assets inlined), sha " + first.outSha.slice(0, 16) + "...");

(async () => {
  const second = build();
  if (second.outSha !== first.outSha) { console.error("NOT DETERMINISTIC"); process.exit(1); }
  console.log("determinism: second build byte-identical");

  // smoke: the build boots offline, ready, and issues zero non-file network requests
  const browser = await chromium.launch();
  const page = await browser.newPage({ viewport: { width: 1440, height: 900 }, colorScheme: "light" });
  const net = [];
  page.on("request", (r) => { if (!r.url().startsWith("file://")) net.push(r.url()); });
  const errs = [];
  page.on("pageerror", (e) => errs.push(e.message));
  await page.goto("file:///" + OUT.split(path.sep).join("/"), { waitUntil: "load" });
  await page.waitForSelector('body[data-ready="true"]', { timeout: 8000 });
  const smoke = await page.evaluate(() => ({
    workflow: document.body.getAttribute("data-workflow"),
    roster: document.querySelectorAll("#roster .roster-row").length,
    commands: document.querySelectorAll("#commandbar .cmdbtn").length
  }));
  console.log("smoke:", JSON.stringify(smoke), "network:", net.length, "pageErrors:", errs.length);
  if (net.length || errs.length || smoke.roster < 1 || smoke.commands !== 3) process.exit(1);
  await browser.close();
})().catch((e) => { console.error(e); process.exit(1); });
