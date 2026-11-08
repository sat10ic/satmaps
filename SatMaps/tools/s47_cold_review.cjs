"use strict";
// S-47 cold desktop review of the actual staged artifact at 1600x1000: settings
// dialog / card (Stock Story) / drawer / chart-workspace calculator, in VALID and
// REFUSAL states — true-viewport screenshots + DOM assertions + console capture.
// The refusal states are driven through the product's own controls (native typing
// + Tab so the real change handlers run); the one hidden-field case records that
// it used the product's change event on the same handler.
// Usage: node tools/s47_cold_review.cjs <artifact.html>
// Attribution-ID: attr-satmaps-s47-sizing-input-safety-20261004-hermes-sub01
const assert = require("node:assert/strict");
const path = require("node:path");
const fs = require("node:fs");
const { pathToFileURL } = require("node:url");
const { chromium } = require("C:/Users/satta/.cache/codex-runtimes/codex-primary-runtime/dependencies/node/node_modules/playwright");
const root = path.resolve(__dirname, "..");
const target = path.resolve(process.argv[2]);
const SHOTS = path.join(root, "views/audit/s47");
const report = { artifact: path.basename(target), viewport: "1600x1000", checks: [], notes: [], errors: [], shots: [] };

async function typeInto(page, sel, value) {
  const el = page.locator(sel).first();
  const visible = await el.isVisible().catch(() => false);
  if (visible) {
    await el.click();
    await el.press("Control+a");
    await el.pressSequentially(String(value));
    await el.press("Tab");
  } else {
    await page.evaluate(([s, v]) => {
      const node = document.querySelector(s);
      node.value = v;
      node.dispatchEvent(new Event("change", { bubbles: true }));
    }, [sel, value]);
    report.notes.push(`input set via the product's own change event (field hidden at this point): ${sel}=${value}`);
  }
  await page.waitForTimeout(550);
}
async function openDrawerFor(page, sym) {
  await page.locator("#header-search-button").click();
  await page.keyboard.press("Escape");
  const search = page.locator("#fb-search");
  await search.fill(sym);
  await search.press("Enter");
  await page.locator("#drawer.open").waitFor({ timeout: 10000 });
  await page.waitForTimeout(650);
}

(async () => {
  const browser = await chromium.launch({ headless: true });
  try {
    const page = await browser.newPage({ viewport: { width: 1600, height: 1000 } });
    page.setDefaultTimeout(20000);
    page.on("pageerror", (e) => report.errors.push(`pageerror: ${e.message}`));
    page.on("console", (m) => { if (m.type() === "error") report.errors.push(`console: ${m.text()}`); });
    await page.goto(pathToFileURL(target).href);
    await page.waitForFunction(() => typeof DATA !== "undefined" && DATA && DATA.rows, null, { timeout: 60000 });
    const shot = async (name) => { await page.screenshot({ path: path.join(SHOTS, name) }); report.shots.push(name); };
    const sym = await page.evaluate(() => allActiveRows().filter((r) => r && r.planPivot > 0 && r.planStop > 0 && r.planStop < r.planPivot && r.adr20 > 0)[0].s);
    report.symbol = sym;

    // ── 1. SETUPS list (the card component's list) — VALID ──────────────────
    await page.locator('#satmaps-view-nav button[data-view="radar"]').first().click();
    await page.waitForTimeout(900);
    await page.evaluate(() => { const d = document.getElementById("radar-sizing-details"); if (d) d.open = true; });
    await page.waitForTimeout(250);
    const valid = await page.evaluate(() => ({
      radar: getComputedStyle(document.getElementById("radarwrap")).display,
      candRows: document.querySelectorAll("#radarwrap .cand-row").length,
      status: document.getElementById("sizing-input-status").textContent,
      stateCapital: String(STATE.capital),
      capRaw: document.getElementById("inp-capital").value,
    }));
    assert.equal(valid.radar, "block");
    assert.ok(valid.candRows > 100, "list cards render: " + valid.candRows);
    assert.equal(valid.status, "", "no refusal while settings are valid");
    await shot("s47_setups_valid_1600.png");
    report.checks.push({ step: "setups-valid", ...valid });

    // ── 2. SETUPS list — REFUSAL (entered capital 0) ────────────────────────
    await typeInto(page, "#inp-capital", "0");
    const invalid = await page.evaluate(() => ({
      status: document.getElementById("sizing-input-status").textContent,
      capRaw: document.getElementById("inp-capital").value,
      stateCapital: String(STATE.capital),
      heads: [...document.querySelectorAll("#radarwrap .pa-bucket-head")].map((h) => h.textContent.replace(/\s+/g, " ").trim()),
      readyVisible: [...document.querySelectorAll("#radarwrap .pa-bucket-ready .cand-row")].filter((r) => r.getClientRects().length).length,
      heat: (document.getElementById("pa-heat") || {}).textContent,
    }));
    assert.match(invalid.status, /withheld/i, "named refusal status");
    assert.equal(invalid.capRaw, "0", "the entered value is kept visible, not replaced");
    assert.equal(invalid.stateCapital, "null");
    assert.ok(invalid.heads.some((h) => /withheld because a Settings input is invalid/.test(h)), JSON.stringify(invalid.heads));
    assert.equal(invalid.readyVisible, 0, "no actionable card remains visible");
    await shot("s47_setups_invalid_1600.png");
    report.checks.push({ step: "setups-invalid", ...invalid, heads: undefined });
    await typeInto(page, "#inp-capital", "150000");
    const restored = await page.evaluate(() => ({ status: document.getElementById("sizing-input-status").textContent, stateCapital: String(STATE.capital) }));
    assert.equal(restored.status, "");
    assert.equal(restored.stateCapital, "150000");
    report.checks.push({ step: "setups-restored", ...restored });

    // ── 3. CARD (Stock Story) — VALID then REFUSAL ──────────────────────────
    const s3Visible = await page.locator('.step-btn[data-step="s3"]').first().isVisible().catch(() => false);
    if (s3Visible) { await page.locator('.step-btn[data-step="s3"]').first().click(); }
    else { await page.evaluate(() => setBeginnerStep("s3")); report.notes.push("s3 opened via the product's setBeginnerStep (stepper hidden)"); }
    await page.waitForTimeout(900);
    const cardValid = await page.evaluate(() => {
      const c = document.getElementById("screen-s3");
      return { visible: getComputedStyle(c).display, text: c.textContent.replace(/\s+/g, " ").slice(0, 1600) };
    });
    assert.equal(cardValid.visible, "block");
    assert.match(cardValid.text, /Risk if stopped/);
    assert.match(cardValid.text, /\d+ shares/, "valid card carries a size");
    await shot("s47_card_valid_1600.png");
    report.checks.push({ step: "card-valid", sizeLine: (cardValid.text.match(/Risk if stopped[^·]*·[^·]*·/) || [""])[0] });

    await typeInto(page, "#inp-capital", "0");
    if (s3Visible) { await page.locator('.step-btn[data-step="s3"]').first().click(); }
    else { await page.evaluate(() => setBeginnerStep("s3")); }
    await page.waitForTimeout(900);
    const cardInvalid = await page.evaluate(() => {
      const c = document.getElementById("screen-s3");
      return { text: c.textContent.replace(/\s+/g, " ").slice(0, 1800) };
    });
    assert.match(cardInvalid.text, /position size withheld/i, "card names the refusal");
    assert.match(cardInvalid.text, /no plan — Capital/i, "card plan block refuses by name");
    assert.doesNotMatch(cardInvalid.text, /[1-9][0-9]* shares/, "no positive actionable size on the card");
    await shot("s47_card_invalid_1600.png");
    report.checks.push({ step: "card-invalid", refusal: (cardInvalid.text.match(/no plan — Capital[^·]*/) || [""])[0] });
    await typeInto(page, "#inp-capital", "150000");

    // ── 4. DRAWER — VALID ───────────────────────────────────────────────────
    await page.locator("#nav-today").click();
    await page.waitForTimeout(700);
    await openDrawerFor(page, sym);
    const drawerValid = await page.evaluate(() => ({
      symbol: document.getElementById("d-symbol").textContent,
      sizeHud: (document.getElementById("tp-size-hud") || {}).textContent,
      planSize: (document.getElementById("d-plan-size-val") || {}).textContent,
    }));
    assert.equal(drawerValid.symbol, sym);
    assert.match(drawerValid.sizeHud, /POSITION AT/, "drawer shows the live sizing line");
    assert.match(drawerValid.sizeHud, /shares/);
    assert.match(drawerValid.sizeHud, /Capital ₹1,50,000/);
    await shot("s47_drawer_valid_1600.png");
    report.checks.push({ step: "drawer-valid", sizeHud: drawerValid.sizeHud.slice(0, 220) });

    // ── 5. SETTINGS DIALOG — VALID then REFUSAL ─────────────────────────────
    await page.locator("#drawerclose").click();
    await page.waitForTimeout(500);
    await page.locator("#btn-open-settings").click();
    await page.waitForTimeout(800);
    const settingsValid = await page.evaluate(() => ({
      open: !!document.querySelector("#settings-dialog[open]"),
      risk: document.getElementById("dr-risk-pct").value,
      max: document.getElementById("dr-max-exp").value,
      saved: (document.getElementById("dr-saved") || {}).textContent,
    }));
    assert.equal(settingsValid.open, true);
    assert.equal(settingsValid.risk, "2");
    assert.equal(settingsValid.max, "25");
    await shot("s47_settings_valid_1600.png");
    report.checks.push({ step: "settings-valid", ...settingsValid });

    await typeInto(page, "#dr-risk-pct", "0");
    await page.locator("#dr-save").click();
    await page.waitForTimeout(650);
    const settingsInvalid = await page.evaluate(() => ({
      saved: (document.getElementById("dr-saved") || {}).textContent,
      status: (document.getElementById("sizing-input-status") || {}).textContent,
      riskRaw: document.getElementById("dr-risk-pct").value,
    }));
    assert.match(settingsInvalid.saved, /withheld/i, "settings dialog names the refusal");
    assert.match(settingsInvalid.status, /withheld/i);
    assert.equal(settingsInvalid.riskRaw, "0", "entered 0 kept visible");
    await shot("s47_settings_invalid_1600.png");
    report.checks.push({ step: "settings-invalid", ...settingsInvalid });

    // ── 6. DRAWER — REFUSAL (settings invalid) ──────────────────────────────
    await page.locator(".sm-close-btn").click();
    await page.waitForTimeout(500);
    await openDrawerFor(page, sym);
    const drawerInvalid = await page.evaluate(() => ({
      sizeHud: (document.getElementById("tp-size-hud") || {}).textContent,
      planSize: (document.getElementById("d-plan-size-val") || {}).textContent,
    }));
    assert.match(drawerInvalid.sizeHud, /NO SIZE TAKEN/, "drawer withholds the size");
    assert.match(drawerInvalid.sizeHud, /withheld/i);
    assert.match(drawerInvalid.planSize, /Withheld/);
    await shot("s47_drawer_invalid_1600.png");
    report.checks.push({ step: "drawer-invalid", sizeHud: drawerInvalid.sizeHud.slice(0, 220) });

    // ── 7. restore via the settings dialog, then CALCULATOR ─────────────────
    await page.locator("#drawerclose").click();
    await page.waitForTimeout(400);
    await page.locator("#btn-open-settings").click();
    await page.waitForTimeout(600);
    await typeInto(page, "#dr-risk-pct", "2");
    await page.locator("#dr-save").click();
    await page.waitForTimeout(500);
    const restored2 = await page.evaluate(() => ({ saved: (document.getElementById("dr-saved") || {}).textContent, status: (document.getElementById("sizing-input-status") || {}).textContent }));
    assert.match(restored2.saved, /Saved/);
    assert.equal(restored2.status, "");
    await page.locator(".sm-close-btn").click();
    await page.waitForTimeout(400);
    // The workspace opens from the Stock Story card's own "Expand Interactive
    // Chart" button (the drawer's HUD strip with its Expand button is hidden by
    // CSS in this build — observed, pre-existing; the s3 route is the visible
    // product path and was probe-verified before this script was finalised).
    await page.evaluate(() => setBeginnerStep("s3"));
    await page.waitForTimeout(900);
    await page.locator("#screen-s3 .btn-cw-expand").first().click();
    await page.waitForTimeout(2200);
    const calcValid = await page.evaluate(() => ({
      open: !!document.querySelector("#chart-workspace[open]"),
      calcRes: (document.getElementById("cw-calc-res") || {}).textContent,
      levels: (document.getElementById("cw-levels-list") || {}).textContent.replace(/\s+/g, " ").slice(0, 300),
      cap: document.getElementById("cw-inp-cap").value,
    }));
    assert.equal(calcValid.open, true);
    assert.match(calcValid.calcRes, /Position Size: \d+ shares/, "calculator shows a size with valid inputs");
    assert.match(calcValid.levels, /Entry Trigger/, "calculator shows the plan levels");
    await shot("s47_calc_valid_1600.png");
    report.checks.push({ step: "calc-valid", levels: calcValid.levels.slice(0, 200) });

    await typeInto(page, "#cw-inp-cap", "0");
    const calcInvalid = await page.evaluate(() => ({
      calcRes: (document.getElementById("cw-calc-res") || {}).textContent,
      levels: (document.getElementById("cw-levels-list") || {}).textContent.replace(/\s+/g, " ").slice(0, 300),
      capRaw: document.getElementById("cw-inp-cap").value,
    }));
    assert.match(calcInvalid.calcRes, /withheld/i, "calculator refuses the entered invalid capital");
    assert.match(calcInvalid.levels, /withheld/i);
    await shot("s47_calc_invalid_1600.png");
    report.checks.push({ step: "calc-invalid", calcRes: calcInvalid.calcRes.slice(0, 220) });
    await typeInto(page, "#cw-inp-cap", "150000");
    const calcRestored = await page.evaluate(() => (document.getElementById("cw-calc-res") || {}).textContent.replace(/\s+/g, " "));
    assert.match(calcRestored, /Position Size: \d+ shares/, "valid inputs size again");
    report.checks.push({ step: "calc-restored", ok: true });

    assert.deepEqual(report.errors, [], "no console/page errors");
    fs.writeFileSync(path.join(SHOTS, "s47_cold_review_report.json"), JSON.stringify(report, null, 1));
    console.log(JSON.stringify({ ok: true, shots: report.shots, notes: report.notes, errors: report.errors, checks: report.checks.length }, null, 1));
  } finally {
    await browser.close();
  }
})().catch((e) => {
  report.failure = e.message;
  try { fs.writeFileSync(path.join(SHOTS, "s47_cold_review_report.json"), JSON.stringify(report, null, 1)); } catch (_) {}
  console.error(JSON.stringify({ failure: e.stack, report }, null, 1));
  process.exitCode = 1;
});
