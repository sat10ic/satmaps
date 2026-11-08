// Trader-lens review capture: walk the tool as a user, screenshot every major
// surface at two viewports, and measure load/interaction/fold/keyboard basics.
const { chromium } = require("playwright");
const path = require("path");
const fs = require("fs");

const OUT = path.resolve("views/trader_review");
fs.mkdirSync(OUT, { recursive: true });
const file = "file:///" + path.resolve(process.argv[2] || "market_map_2026-09-17.html").replace(/\\/g, "/");

(async () => {
  const browser = await chromium.launch();
  const metrics = { loadMs: 0, nodes: 0 };

  // --- 1920x1080 desktop pass ---
  const page = await (await browser.newContext({ viewport: { width: 1920, height: 1080 } })).newPage();
  const t0 = Date.now();
  await page.goto(file, { waitUntil: "domcontentloaded" });
  await page.waitForTimeout(3000);
  metrics.loadMs = Date.now() - t0;
  metrics.nodes = await page.evaluate(() => document.querySelectorAll("*").length);
  metrics.fold = await page.evaluate(() => {
    const chip = document.querySelector(".chip, .s1-setup-card");
    const head = document.querySelector(".tape-wrap") || document.querySelector("header");
    return { firstChipTop: chip ? Math.round(chip.getBoundingClientRect().top + window.scrollY) : null,
             headerH: head ? Math.round(head.getBoundingClientRect().height) : null,
             innerScroller: !!document.querySelector(".main, #content, .content") };
  });

  const shot = (n) => page.screenshot({ path: path.join(OUT, n + ".png"), fullPage: false });
  await shot("01-beginner-s1");
  // beginner steps via next buttons if present
  for (const [label, name] of [["Explore Market Map (Step 2)", "02-beginner-s2"]]) {
    const b = await page.$(`text=${label}`);
    if (b) { try { await b.click({ timeout: 2000 }); await page.waitForTimeout(1500); await shot(name); } catch (e) {} }
  }
  // pro mode
  const pro = await page.$("#btn-mode-pro");
  if (pro) { try { await pro.click(); } catch (e) {} await page.waitForTimeout(2000); }
  await shot("03-pro-cards");
  for (const v of ["matrix", "bubbles", "rrg", "radar"]) {
    const b = await page.$(`.viewmodes button[data-view="${v}"]`);
    if (b) { try { await b.click({ timeout: 2000 }); await page.waitForTimeout(1800); await shot("04-pro-" + v); } catch (e) {} }
  }
  // back to cards, open a drawer
  const cards = await page.$('.viewmodes button[data-view="cards"]');
  if (cards) { try { await cards.click(); } catch (e) {} await page.waitForTimeout(1200); }
  const chip = await page.$(".chip:not(.dimmed)");
  if (chip) { try { await chip.click({ timeout: 2000 }); await page.waitForTimeout(1500); await shot("05-drawer"); } catch (e) {} }
  await page.keyboard.press("Escape").catch(() => {});
  await page.waitForTimeout(400);
  // keyboard reachability probe
  metrics.tabStops = await page.evaluate(async () => {
    let stops = 0;
    for (let i = 0; i < 40; i++) {
      window.dispatchEvent(new KeyboardEvent("keydown", { key: "Tab" }));
      const el = document.activeElement;
      if (el && el !== document.body) stops++;
      const next = el && el.nextElementSibling;
      if (!next) break;
    }
    return stops;
  });
  // expand chart / workspace
  const expand = await page.$("#btn-expand-chart, #btn-expand, text=Expand Chart");
  if (expand) { try { await expand.click({ timeout: 2000 }); await page.waitForTimeout(2200); await shot("06-workspace"); } catch (e) {} }
  // settings
  const settings = await page.$("#btn-settings, #btn-settings-dialog, text=Settings & Gates");
  if (settings) { try { await settings.click({ timeout: 2000 }); await page.waitForTimeout(900); await shot("07-settings"); } catch (e) {} }
  // Escape really closes?
  await page.keyboard.press("Escape").catch(() => {});
  await page.waitForTimeout(500);
  metrics.dialogClosedByEsc = await page.evaluate(() => {
    const d = document.querySelector("dialog");
    return d ? (d.open === false && getComputedStyle(d).display === "none") : true;
  });
  await page.close();

  // --- 1366x768 laptop pass ---
  const page2 = await (await browser.newContext({ viewport: { width: 1366, height: 768 } })).newPage();
  await page2.goto(file, { waitUntil: "domcontentloaded" });
  await page2.waitForTimeout(2500);
  const pro2 = await page2.$("#btn-mode-pro");
  if (pro2) { try { await pro2.click(); } catch (e) {} await page2.waitForTimeout(1500); }
  await page2.screenshot({ path: path.join(OUT, "08-pro-cards-1366.png") });
  await page2.close();

  await browser.close();
  fs.writeFileSync(path.join(OUT, "metrics.json"), JSON.stringify(metrics, null, 1));
  console.log(JSON.stringify(metrics));
})();
