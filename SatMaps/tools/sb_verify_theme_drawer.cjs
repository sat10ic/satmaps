/* Cold-load verify §6.2 theme drawer small multiples on market_map_preview_signal.html */
const { chromium } = require("playwright");
const path = require("path");
const fs = require("fs");

const REPO = path.resolve(__dirname, "..");
const ART = path.join(REPO, "market_map_preview_signal.html");
const OUT_DIR = path.join(REPO, "views", "audit", "_map_probe");
fs.mkdirSync(OUT_DIR, { recursive: true });

(async () => {
  const browser = await chromium.launch({ headless: true });
  const page = await browser.newPage({ viewport: { width: 1600, height: 1000 } });
  const errors = [];
  page.on("pageerror", (e) => errors.push(String(e)));
  page.on("console", (msg) => {
    if (msg.type() === "error") errors.push("console:" + msg.text());
  });

  const fileUrl = "file:///" + ART.replace(/\\/g, "/");
  await page.goto(fileUrl, { waitUntil: "domcontentloaded", timeout: 120000 });
  await page.waitForFunction(() => {
    return !!(window.DATA && Array.isArray(window.DATA.themes) && document.querySelector(".card, #map"));
  }, { timeout: 90000 }).catch(() => {});

  // Switch to Cards / Map view if needed
  await page.evaluate(() => {
    try {
      if (window.STATE) STATE.view = "cards";
      const btn = [...document.querySelectorAll("[data-view]")].find((b) => b.getAttribute("data-view") === "cards");
      if (btn) btn.click();
      else if (typeof render === "function") render();
      // Also try nav
      const nav = document.getElementById("nav-map") || document.querySelector("[data-screen='map'], [data-nav='map']");
      if (nav) nav.click();
    } catch (_) {}
  });
  await page.waitForTimeout(1500);

  // Ensure cards exist
  let cardCount = await page.evaluate(() => document.querySelectorAll(".card .cardhead .row1").length);
  if (cardCount < 1) {
    await page.evaluate(() => {
      try {
        if (window.SATMAPS_EXPLORE && SATMAPS_EXPLORE.go) SATMAPS_EXPLORE.go("map");
        if (typeof render === "function") { STATE.view = "cards"; render(); }
      } catch (_) {}
    });
    await page.waitForTimeout(2000);
    cardCount = await page.evaluate(() => document.querySelectorAll(".card .cardhead .row1").length);
  }

  // Pick a theme with >= 8 members if possible
  const pick = await page.evaluate(() => {
    const cards = [...document.querySelectorAll(".card")];
    let best = null, bestN = -1;
    for (const c of cards) {
      const name = decodeURIComponent((c.id || "").replace(/^card-/, ""));
      const meta = (DATA.themes || []).find((t) => t.name === name);
      const n = meta ? meta.count : 0;
      if (n > bestN) { bestN = n; best = { id: c.id, name, n }; }
    }
    return best;
  });

  let openRep = { opened: false };
  if (pick) {
    await page.evaluate((id) => {
      const card = document.getElementById(id);
      const flag = card && card.querySelector(".cardhead .row1");
      if (flag) flag.click();
      else if (typeof openThemeDrawer === "function") openThemeDrawer(decodeURIComponent(id.replace(/^card-/, "")));
    }, pick.id);
    await page.waitForTimeout(900);
    openRep = await page.evaluate(() => {
      const d = document.getElementById("theme-drawer");
      const body = document.getElementById("td-body");
      const secs = body ? [...body.querySelectorAll(".td-sec")] : [];
      const flags = secs.map((s) => (s.querySelector(".td-flag") || {}).textContent || "");
      const rs = document.querySelectorAll(".td-rs-cell").length;
      const waffles = document.querySelectorAll(".td-waffle-grid").length;
      const won = document.querySelectorAll(".td-waffle-grid > i.w-on").length;
      const dots = document.querySelectorAll(".td-dot").length;
      const stack = !!document.querySelector(".td-setup-stack");
      const slope = !!document.querySelector(".td-slope svg");
      const rrg = !!document.querySelector(".td-rrg svg");
      const seasonNote = ((document.getElementById("td-footer") || {}).textContent || "") +
        (body ? body.innerText : "");
      const fonts = [...document.querySelectorAll(".td-waffle-lab, .td-rs-ranks, .td-flag, .td-footer")]
        .map((el) => parseFloat(getComputedStyle(el).fontSize))
        .filter((n) => isFinite(n));
      return {
        opened: !!(d && d.classList.contains("open") && !d.hidden),
        title: (document.getElementById("td-title") || {}).textContent || "",
        flags,
        rs,
        waffles,
        won,
        dots,
        stack,
        slope,
        rrg,
        seasonOmitted: /row 83|Seasonality/i.test(seasonNote),
        minFont: fonts.length ? Math.min(...fonts) : null,
        warnVisible: !!(document.getElementById("td-warn") && !document.getElementById("td-warn").hidden),
      };
    });
  }

  // Screenshot theme drawer
  const td = await page.$("#theme-drawer");
  if (td) {
    await td.screenshot({ path: path.join(OUT_DIR, "theme_drawer.png") });
  }
  await page.screenshot({ path: path.join(OUT_DIR, "theme_drawer_full.png"), fullPage: false });

  // Click a member dot → stock drawer if dots exist
  let navRep = { tried: false };
  if (openRep.dots > 0) {
    navRep.tried = true;
    await page.evaluate(() => {
      const dot = document.querySelector(".td-dot[data-sym]");
      if (dot) dot.dispatchEvent(new MouseEvent("click", { bubbles: true }));
    });
    await page.waitForTimeout(600);
    navRep = await page.evaluate(() => {
      const sd = document.getElementById("drawer");
      const back = document.getElementById("d-theme-back");
      return {
        tried: true,
        stockOpen: !!(sd && sd.classList.contains("open")),
        backVisible: !!(back && !back.hidden),
        backText: back ? back.textContent : null,
        symbol: (document.getElementById("d-symbol") || {}).textContent || "",
      };
    });
    // Back to theme
    if (navRep.backVisible) {
      await page.click("#d-theme-back");
      await page.waitForTimeout(500);
      navRep.backRestored = await page.evaluate(() => {
        const td = document.getElementById("theme-drawer");
        return !!(td && td.classList.contains("open") && !td.hidden);
      });
    }
  }

  const report = {
    cardCount,
    pick,
    openRep,
    navRep,
    consoleErrors: errors.slice(0, 20),
  };
  fs.writeFileSync(path.join(OUT_DIR, "theme_drawer_verify.json"), JSON.stringify(report, null, 2));
  console.log(JSON.stringify(report, null, 2));

  const pass = openRep.opened && openRep.rs === 4 && openRep.stack && openRep.slope &&
    openRep.seasonOmitted && (openRep.minFont == null || openRep.minFont >= 11) && errors.length === 0;
  console.log(pass ? "PASS" : "FAIL");
  await browser.close();
  process.exit(pass ? 0 : 1);
})().catch((e) => { console.error(e); process.exit(2); });
