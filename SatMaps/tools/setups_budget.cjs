/* tools/setups_budget.cjs — what is the 4,972px of the All-setups screen made of?
 *
 * Desk V2 §5 gives the screen ONE job: "pick a name, then open its plan". The
 * page-height budget is 3,000px and it measures 4,972px. Before cutting anything,
 * measure the composition - the last three times in this build a height problem
 * was guessed at, the guess was wrong (rows were NOT the bulk; the Focus Zone
 * was; and then a hidden host turned out to be 0px).
 *
 * This reports every direct child of the host with its height, and the row shape,
 * so the budget question is answered with a breakdown rather than an opinion.
 */
const fs = require("fs");
const path = require("path");
const { chromium } = require("C:/Users/satta/Downloads/koreanguy/unidesk_terminal/node_modules/playwright");

const ROOT = path.resolve(__dirname, "..");
const ART = path.join(ROOT, "market_map_2026-09-25.html");
const OUT = path.join(ROOT, "design", "data");

(async () => {
  const browser = await chromium.launch();
  const page = await browser.newPage({ viewport: { width: 1600, height: 1000 } });
  await page.goto("file:///" + ART.replace(/\\/g, "/"), { waitUntil: "load" });
  await page.waitForTimeout(3500);
  await page.evaluate(() => window.SATMAPS_EXPLORE.go("setups"));
  await page.waitForTimeout(2500);

  const r = await page.evaluate(() => {
    const host = document.getElementById("radarwrap");
    const pageH = Math.round(document.body.scrollHeight);
    const H = (e) => Math.round(e.getBoundingClientRect().height);
    // direct children of the host, in order
    const kids = [...host.children].map((e) => ({
      tag: e.tagName.toLowerCase(),
      id: e.id || null,
      cls: (e.className || "").toString().slice(0, 60),
      h: H(e),
      kids: e.children.length,
    }));
    const rows = [...host.querySelectorAll(".cand-row")];
    const buckets = [...host.querySelectorAll(".pa-bucket")];
    const visibleRows = rows.filter((e) => e.getBoundingClientRect().height > 0);
    // the Focus Zone block, measured where it actually is on THIS screen
    const fz = document.getElementById("fz-zone");
    const fzR = fz ? fz.getBoundingClientRect() : null;
    return {
      page_height: pageH,
      budget: 3000,
      over_by: pageH - 3000,
      host_height: H(host),
      children: kids,
      child_h_sum: kids.reduce((a, b) => a + b.h, 0),
      total_rows: rows.length,
      visible_rows: visibleRows.length,
      row_height: visibleRows.length ? H(visibleRows[0]) : 0,
      rows_px: visibleRows.length ? H(visibleRows[0]) * visibleRows.length : 0,
      buckets: buckets.length,
      bucket_rows: buckets.map((b) => b.querySelectorAll(".cand-row").length),
      fz_zone_h: fzR ? Math.round(fzR.height) : 0,
      fz_zone_display: fz ? getComputedStyle(fz).display : null,
      // what a collapsed row WOULD cost
      row_min_estimate: 44,
      // WHY is a row 110px when .cand-row says 76px? Measure the real content.
      row_detail: visibleRows.slice(0, 3).map((row) => ({
        row_h: H(row),
        classes: (row.className || "").toString().slice(0, 90),
        has_pa_class: row.classList.contains("cr-has-pa"),
        computed_height: getComputedStyle(row).height,
        computed_min: getComputedStyle(row).minHeight,
        children: [...row.children].map((c) => ({
          tag: c.tagName.toLowerCase(), cls: (c.className || "").toString().slice(0, 34), h: H(c),
        })),
      })),
      // the tallest single child, which is what actually sets the row height
      tallest_child: (() => {
        let best = { h: 0, cls: null };
        for (const row of visibleRows.slice(0, 6)) {
          for (const c of row.children) {
            const hh = H(c);
            if (hh > best.h) best = { h: hh, cls: (c.className || "").toString().slice(0, 50), tag: c.tagName.toLowerCase() };
          }
        }
        return best;
      })(),
      scroll_in_row: visibleRows.slice(0, 1).map((row) => ({
        client_h: row.clientHeight, scroll_h: row.scrollHeight,
        overflowing: row.scrollHeight > row.clientHeight + 2,
        overflow_children: [...row.querySelectorAll("*")].filter((e) => e.scrollHeight > e.clientHeight + 2)
          .slice(0, 4).map((e) => ({ cls: (e.className || "").toString().slice(0, 40), ch: e.clientHeight, sh: e.scrollHeight })),
      })),
    };
  });

  r.artifact_bytes = fs.statSync(ART).size;
  r.generated_at = new Date().toISOString();
  fs.mkdirSync(OUT, { recursive: true });
  fs.writeFileSync(path.join(OUT, "SETUPS_BUDGET.json"), JSON.stringify(r, null, 1));
  console.log(JSON.stringify(r, null, 1));
  await browser.close();
})();
