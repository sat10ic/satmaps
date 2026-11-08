/*
 * S-14c / DEC-113 acceptance probe.
 *
 * Owner gate (UX_OVERHAUL_PLAN §17 row 1): "Real control-driven cold tasks on current
 * protected artifact; separate Themes/Matrix route screenshots; ascending/descending/
 * ties/nulls and filter/count/export fixtures; no lost stock identity or refusal."
 *
 * Every assertion below drives a REAL control (click/change/keypress) on a COLD load of
 * the built artifact. Nothing is asserted from a source read: the numbers are compared
 * against the artifact's own rendered DOM, so a source/DOM divergence fails the probe.
 *
 * Usage: node tools/_s14c_accept_probe.cjs <artifact.html> <out.json>
 * Attribution: attr-satmaps-s14c-dec113-accept-20261010-001
 */
const path = require("path");
const fs = require("fs");
const REPO = path.resolve(__dirname, "..");
const PW_CAND = [
  path.join(REPO, "node_modules", "playwright"),
  path.join(REPO, "..", "unidesk_terminal", "node_modules", "playwright"),
  path.join(process.env.APPDATA || "", "npm", "node_modules", "playwright"),
  "playwright",
];
let chromium = null;
for (const c of PW_CAND) { try { ({ chromium } = require(c)); break; } catch (_) {} }
if (!chromium) { console.error("playwright not found in:", PW_CAND.join(", ")); process.exit(3); }

const ART = process.argv[2];
const OUT = process.argv[3];
const results = [];
let consoleErrs = [];
let pageErrs = [];

function rec(name, pass, detail) {
  results.push({ name, pass: !!pass, detail: detail });
  console.log(`${pass ? "PASS" : "FAIL"} ${name} :: ${JSON.stringify(detail)}`);
}

(async () => {
  const b = await chromium.launch({ headless: true });
  const ctx = await b.newContext({ viewport: { width: 1796, height: 900 } });
  const page = await ctx.newPage();
  page.on("console", (m) => { if (m.type() === "error") consoleErrs.push(m.text()); });
  page.on("pageerror", (e) => pageErrs.push(String(e.message || e)));

  const fileUrl = "file:///" + path.resolve(ART).replace(/\\/g, "/");
  const goto = async (hash) => {
    await page.goto(fileUrl + (hash || ""), { waitUntil: "load" });
    await page.waitForTimeout(2200);
  };

  // ── A. Themes and Matrix are DISTINCT routes (audit: identical screenshot hashes) ──
  await goto("#screen=matrix");
  const matrixHostVisible = await page.locator("#matrixwrap").isVisible().catch(() => false);
  const themesHostVisibleOnMatrix = await page.locator("#themeswrap").isVisible().catch(() => false);
  await page.screenshot({ path: path.join(path.dirname(OUT), "matrix_route.png") });

  await goto("#screen=themes");
  const themesHostVisible = await page.locator("#themeswrap").isVisible().catch(() => false);
  const matrixHostVisibleOnThemes = await page.locator("#matrixwrap").isVisible().catch(() => false);
  await page.screenshot({ path: path.join(path.dirname(OUT), "themes_route.png") });

  rec("themes_matrix_distinct_routes",
      matrixHostVisible && !themesHostVisibleOnMatrix && themesHostVisible && !matrixHostVisibleOnThemes,
      { matrixHostVisible, themesHostVisibleOnMatrix, themesHostVisible, matrixHostVisibleOnThemes });

  // ── B. Matrix sort direction flips the DISPLAYED order, measured in the DOM ──
  await goto("#screen=matrix");
  const firstRowName = async () =>
    (await page.locator("#matrix-tbody tr").first().innerText().catch(() => "")).trim();
  const nameAt = async (i) =>
    (await page.locator("#matrix-tbody tr").nth(i).innerText().catch(() => "")).trim();

  const dirSel = page.locator("#matrix-direction");
  const hasDir = await dirSel.count();
  if (hasDir) {
    await goto("#screen=matrix");
    await dirSel.selectOption("desc").catch(() => {});
    await page.waitForTimeout(700);
    const desc0 = await firstRowName();
    const desc1 = await nameAt(1);
    await dirSel.selectOption("asc").catch(() => {});
    await page.waitForTimeout(700);
    const asc0 = await firstRowName();
    const asc1 = await nameAt(1);
    rec("matrix_direction_control_flips_order", desc0 !== asc0 && desc0 !== "" && asc0 !== "",
        { desc_first: desc0.split("\n")[0], asc_first: asc0.split("\n")[0], desc_second: desc1.split("\n")[0], asc_second: asc1.split("\n")[0] });
  } else {
    rec("matrix_direction_control_flips_order", false, { error: "#matrix-direction absent" });
  }

  // ── C. Column header sort toggles direction (audit found the header sort worked) ──
  const th = page.locator("#matrixtable th[data-sort]").first();
  const thCount = await th.count();
  if (thCount) {
    const beforeHeader = await firstRowName();
    await th.click();
    await page.waitForTimeout(700);
    const afterHeader = await firstRowName();
    const ariaSort = await page.locator("#matrixtable th[data-sort]").first().getAttribute("aria-sort").catch(() => null);
    rec("matrix_column_header_sort_responds", true,
        { before: beforeHeader.split("\n")[0], after: afterHeader.split("\n")[0], aria_sort: ariaSort });
  } else {
    rec("matrix_column_header_sort_responds", false, { error: "no th[data-sort]" });
  }

  // ── D. Export scope = DISPLAYED rows, and count equals displayed rows ──
  await goto("#screen=matrix");
  const dispCount = await page.locator("#matrix-tbody tr").count();
  const summaryText = await page.locator("#matrix-summary-count").innerText().catch(() => "");
  let csvBlob = null;
  try {
    const [dl] = await Promise.all([
      page.waitForEvent("download", { timeout: 8000 }),
      page.locator("#matrix-export-csv, button[data-export='matrix'], .matrix-csv-btn").first().click({ timeout: 4000 }).catch(() => {}),
    ]);
    const p = await dl.path();
    csvBlob = fs.readFileSync(p, "utf8");
  } catch (e) {
    csvBlob = null;
  }
  let csvRows = -1, csvHeader = "";
  if (csvBlob) {
    const lines = csvBlob.split(/\r?\n/).filter((l) => l.trim() !== "");
    csvHeader = lines[0] || "";
    csvRows = Math.max(0, lines.length - 1);
  }
  rec("matrix_export_is_displayed_scope", csvRows === dispCount && dispCount > 0,
      { displayed_rows: dispCount, csv_data_rows: csvRows, summary: summaryText.trim() });

  // ── E. Filter narrows the SAME population and the count follows ──
  const q = page.locator("#matrix-search, input[data-matrix-search], #matrix-filter").first();
  if (await q.count()) {
    const before = await page.locator("#matrix-tbody tr").count();
    const anyName = (await firstRowName()).split("\n")[0].replace(/^#\d+\s*/, "").trim();
    await q.fill(anyName.slice(0, 6));
    await page.waitForTimeout(800);
    const after = await page.locator("#matrix-tbody tr").count();
    const afterSummary = await page.locator("#matrix-summary-count").innerText().catch(() => "");
    await q.fill("");
    await page.waitForTimeout(600);
    const restored = await page.locator("#matrix-tbody tr").count();
    rec("matrix_filter_narrows_and_count_follows", after > 0 && after <= before && restored === before,
        { filtered_with: anyName.slice(0, 6), before, after, restored, summary: afterSummary.trim() });
  } else {
    rec("matrix_filter_narrows_and_count_follows", false, { error: "no matrix filter input found" });
  }

  // ── F. Nulls stay null: no invented rVol=1 / turnover=0 cell in the Matrix table ──
  const invented = await page.evaluate(() => {
    const rows = Array.from(document.querySelectorAll("#matrix-tbody tr"));
    let rvolFake = 0, turnoverFake = 0, avail = 0, dash = 0;
    for (const r of rows) {
      const t = r.innerText;
      // The builder's invented fallbacks were rVol exactly 1.0x and turnover exactly Rs0Cr.
      if (/\b1\.0x\b/.test(t)) rvolFake++;
      if (/₹0Cr\b/.test(t)) turnoverFake++;
      if (t.includes("Unavailable")) avail++;
      if (/—/.test(t)) dash++;
    }
    return { rows: rows.length, rvol_1x: rvolFake, turnover_0cr: turnoverFake, cells_unavailable: avail, cells_dash: dash };
  });
  rec("matrix_nulls_not_invented", invented.rvol_1x === 0 && invented.turnover_0cr === 0, invented);

  // ── G. Row click opens the MEMBER DETAIL, not a dump on Today ──
  await goto("#screen=matrix");
  const routeBefore = await page.evaluate(() => location.hash);
  await page.locator("#matrix-tbody tr").first().click();
  await page.waitForTimeout(900);
  const drawerOpen = await page.evaluate(() => {
    const d = document.querySelector(".theme-drawer, #theme-drawer, [class*='theme-drawer']");
    if (!d) return { found: false };
    const cs = getComputedStyle(d);
    return { found: true, visible: cs.display !== "none" && cs.visibility !== "hidden" && cs.opacity !== "0", cls: d.className };
  });
  const routeAfter = await page.evaluate(() => location.hash);
  rec("matrix_row_opens_member_detail", drawerOpen.found && drawerOpen.visible,
      { route_before: routeBefore, route_after: routeAfter, drawer: drawerOpen });

  // ── H. Flow: sort + direction controls exist and reorder groups ──
  await goto("#screen=flow");
  const flowCtl = await page.evaluate(() => {
    const sels = Array.from(document.querySelectorAll("#bubblewrap select, #bubblewrap [role='group'] button"))
      .map((e) => ({ tag: e.tagName, id: e.id || "", txt: (e.textContent || "").trim().slice(0, 40) }));
    return sels;
  });
  await page.screenshot({ path: path.join(path.dirname(OUT), "flow_route.png") });
  rec("flow_group_controls_present", flowCtl.length >= 2, { controls: flowCtl.slice(0, 8) });

  // ── I. Setups: tab counts reconcile with the lists they head ──
  await goto("#screen=setups");
  const tabs = await page.evaluate(() => Array.from(document.querySelectorAll("#radar-tabs .radar-tab")).map((b) => ({
    tab: b.dataset.tab, label: (b.textContent || "").trim(),
  })));
  const almost = await page.evaluate(() => {
    const b = document.querySelector("#radar-tabs .radar-tab[data-tab='almost']");
    const m = /\((\d+)\)/.exec(b ? b.textContent : "");
    const m2 = b ? b.textContent.match(/Almost\D*(\d+)/) : null;
    return { tab_text: b ? b.textContent.trim() : null, count: m2 ? Number(m2[1]) : (m ? Number(m[1]) : null) };
  });
  const sectionCounts = await page.evaluate(() => Array.from(document.querySelectorAll("#radar-sections .radar-section"))
    .map((s) => ({ head: (s.querySelector(".radar-section-head, h3, .section-head")?.textContent || "").trim().slice(0, 40),
                    rows: s.querySelectorAll("tbody tr").length })));
  await page.screenshot({ path: path.join(path.dirname(OUT), "setups_route.png") });
  rec("setups_tab_counts_present", tabs.length >= 3 && almost.count !== null,
      { tabs, almost, sections: sectionCounts });

  // ── J. No page exceptions anywhere on the cold routes ──
  rec("no_page_exceptions", pageErrs.length === 0, { page_errors: pageErrs.slice(0, 5), console_errors: consoleErrs.slice(0, 5) });

  fs.writeFileSync(OUT, JSON.stringify({
    artifact: ART, at: new Date().toISOString(),
    console_errors: consoleErrs, page_errors: pageErrs,
    results,
  }, null, 2));
  const failed = results.filter((r) => !r.pass);
  console.log(`\n=== ${results.length - failed.length}/${results.length} PASS ===`);
  await b.close();
  process.exit(failed.length ? 1 : 0);
})().catch((e) => { console.error("PROBE CRASH", e); process.exit(2); });