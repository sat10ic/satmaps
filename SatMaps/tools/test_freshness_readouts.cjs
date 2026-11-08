"use strict";

const assert = require("assert");
const fs = require("fs");
const vm = require("vm");
const path = require("path");
const app = fs.readFileSync(path.join(__dirname, "..", "ui/js/app.js"), "utf8");
const shell = fs.readFileSync(path.join(__dirname, "..", "ui/html/shell.html"), "utf8");
const css = fs.readFileSync(path.join(__dirname, "..", "ui/css/app.css"), "utf8");

function sourceFunction(name) {
  const match = app.match(new RegExp(`function ${name}\\([^\\n]*\\) \\{([\\s\\S]*?)\\n\\}`));
  assert(match, `${name} exists`);
  const signature = ({ directionReadoutModel: "payload", nl2FreshnessDisclosure: "identity, buildSession", renderDirectionReadout: "",
    nl2Identity: "", nl2StripHtml: "d, hostKey", nlEsc: "s", htmlEscape: "str", nlIsNum: "v" })[name];
  return `function ${name}(${signature}) {${match[1]}\n}`;
}

const sandbox = { Number, String, Date, isFinite };
vm.runInNewContext(sourceFunction("directionReadoutModel") + "\n" + sourceFunction("nl2FreshnessDisclosure") +
  "\nthis.api = { directionReadoutModel, nl2FreshnessDisclosure };", sandbox);
const api = sandbox.api;

const current = api.directionReadoutModel({
  session: "2026-10-01",
  regime: { medianReturn: 0.04, advCount: 649, decCount: 2243, netBreadth: -1594 }
});
assert.deepStrictEqual(JSON.parse(JSON.stringify(current)), {
  session: "2026-10-01", medianReturn: 0.04, advances: 649, declines: 2243, net: -1594,
  scope: "Instrument counts, including ETFs"
});
assert.strictEqual(api.directionReadoutModel({ session: "2026-10-01", regime: {
  advCount: 649, decCount: 2243, netBreadth: -1590
} }).net, -1590, "display uses the published net field instead of deriving a replacement");
assert.deepStrictEqual(JSON.parse(JSON.stringify(api.directionReadoutModel({
  session: "2026-10-01", regime: { medianReturn: 0, advCount: 0, decCount: 0, netBreadth: 0 }
}))), { session: "2026-10-01", medianReturn: 0, advances: 0, declines: 0, net: 0, scope: "Instrument counts, including ETFs" });
for (const [regime, expected] of [
  [null, [null, null, null]], [{}, [null, null, null]],
  [{ advCount: -1, decCount: 2, netBreadth: -3 }, [null, 2, -3]],
  [{ advCount: 1.2, decCount: 2, netBreadth: -0.8 }, [null, 2, null]],
  [{ advCount: "", decCount: 2, netBreadth: -2 }, [null, 2, -2]],
  [{ advCount: 1, decCount: 2, netBreadth: NaN }, [1, 2, null]],
  [{ advCount: true, decCount: 2, netBreadth: -2 }, [null, 2, -2]],
  [{ advCount: Number.MAX_SAFE_INTEGER + 1, decCount: 2, netBreadth: -2 }, [null, 2, -2]]
]) {
  const result = api.directionReadoutModel({ session: "2026-10-01", regime });
  assert.deepStrictEqual([result.advances, result.declines, result.net], expected, "invalid source fields stay unavailable independently");
}
assert.strictEqual(api.directionReadoutModel({ session: "not-a-date", regime: current }).session, null);

assert.strictEqual(api.nl2FreshnessDisclosure({ sourceAsOf: "2026-09-21", stale: true }, "2026-10-01"),
  "Identity source as of 2026-09-21; marked stale for build session 2026-10-01; fetch time not recorded.");
assert.strictEqual(api.nl2FreshnessDisclosure({ sourceAsOf: "2026-09-21", stale: false }, "2026-10-01"),
  "Identity source as of 2026-09-21; not marked stale for build session 2026-10-01; fetch time not recorded.");
assert.strictEqual(api.nl2FreshnessDisclosure({ sourceAsOf: null, stale: null }, "2026-10-01"),
  "Identity source date not reported; stale status not reported for build session 2026-10-01; fetch time not recorded.");
assert.strictEqual(api.nl2FreshnessDisclosure({ sourceAsOf: "2026-99-99", stale: true }, "bad-date"),
  "Identity source date not reported; marked stale; fetch time not recorded.");
assert.strictEqual(api.nl2FreshnessDisclosure(null, "2026-10-01"),
  "Source identity details are unavailable. Download time was not recorded.");

for (const id of ["tape-direction-session", "tape-direction-median", "tape-direction-net", "tape-direction-advdec", "tape-direction-scope"])
  assert(shell.includes(`id="${id}"`), `shell exposes ${id}`);
assert(/renderDirectionReadout\(\)/.test(app.slice(app.indexOf("function render()"), app.indexOf("function ", app.indexOf("function render()") + 1))));
assert(/Identity source as of|Identity source date not reported/.test(app), "IPO freshness text is visibly rendered from source metadata");
assert(/\.nl2-freshness\s*\{[^}]*font-size:\s*12px/s.test(css), "IPO freshness disclosure stays readable on PC/laptop");

const rendered = Object.fromEntries(["tape-direction-session", "tape-direction-median", "tape-direction-net", "tape-direction-advdec", "tape-direction-scope"]
  .map(id => [id, { textContent: "" }]));
sandbox.DATA = { session: "2026-10-01", regime: { medianReturn: 0.04, advCount: 649, decCount: 2243, netBreadth: -1594 } };
sandbox.document = { getElementById: id => rendered[id] || null };
vm.runInNewContext(sourceFunction("renderDirectionReadout") + "\nrenderDirectionReadout();", sandbox);
assert.strictEqual(rendered["tape-direction-session"].textContent, "2026-10-01");
assert.strictEqual(rendered["tape-direction-median"].textContent, "+0.04%");
assert.strictEqual(rendered["tape-direction-net"].textContent, "-1,594");
assert.strictEqual(rendered["tape-direction-advdec"].textContent, "649 / 2,243");
assert.strictEqual(rendered["tape-direction-scope"].textContent, "Instrument counts, including ETFs · 2026-10-01");

const stripSandbox = { Number, String, Date, isFinite, DATA: {
  session: "2026-10-01", ipoIdentity: { sourceFile: '<img src="x">', sourceAsOf: "2026-09-21", stale: true },
  ipoRadar: { capacityRule: {}, benchmark: { nifty50: 1 }, windowSessions: 10, lanes: {} }
},
  nlLaneKeys: () => [], nlActiveLane: () => null, nl2HeadlineHtml: () => "", nl2Copy: () => "", nl2LanePanelHtml: () => "" };
vm.runInNewContext([
  sourceFunction("htmlEscape"), sourceFunction("nlEsc"), sourceFunction("nlIsNum"), sourceFunction("nl2FreshnessDisclosure"), sourceFunction("nl2Identity"), sourceFunction("nl2StripHtml"),
  "this.renderedStrip = nl2StripHtml(DATA.ipoRadar, 'nl-test');"
].join("\n"), stripSandbox);
assert(stripSandbox.renderedStrip.includes('class="nl2-freshness" role="note">Identity source as of 2026-09-21; marked stale for build session 2026-10-01; fetch time not recorded.</div>'));
assert(stripSandbox.renderedStrip.includes("&lt;img src=&quot;x&quot;&gt;"), "actual strip title escapes identity source text");
assert(!stripSandbox.renderedStrip.includes('<img src="x">'), "untrusted source filename cannot create markup");
stripSandbox.DATA.ipoIdentity.stale = false;
vm.runInNewContext("this.renderedStrip = nl2StripHtml(DATA.ipoRadar, 'nl-test');", stripSandbox);
assert(stripSandbox.renderedStrip.includes("Identity source as of 2026-09-21; not marked stale for build session 2026-10-01; fetch time not recorded."));
stripSandbox.DATA.ipoIdentity = {};
vm.runInNewContext("this.renderedStrip = nl2StripHtml(DATA.ipoRadar, 'nl-test');", stripSandbox);
assert(stripSandbox.renderedStrip.includes("Identity source date not reported; stale status not reported for build session 2026-10-01; fetch time not recorded."));
stripSandbox.DATA.ipoIdentity = { sourceAsOf: "2026-09-21" };
vm.runInNewContext("this.renderedStrip = nl2StripHtml(DATA.ipoRadar, 'nl-test');", stripSandbox);
assert(stripSandbox.renderedStrip.includes("Identity source as of 2026-09-21; stale status not reported for build session 2026-10-01; fetch time not recorded."));

console.log("Freshness readout source contract fixtures passed");
