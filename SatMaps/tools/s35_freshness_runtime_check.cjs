const path = require("path");
const fs = require("fs");
const { chromium } = require(path.resolve(__dirname, "../../unidesk_terminal/node_modules/playwright"));

const artifact = path.resolve(__dirname, "../views/staging/market_map_s35_no_persist_20261002.html");
const out = process.env.S35_CAPTURE_DIR || path.resolve(__dirname, "../views/audit/s35_runtime_20261002_luna01");
const url = `file:///${artifact.replace(/\\/g, "/")}`;

async function main() {
  const browser = await chromium.launch({ headless: true });
  const page = await browser.newPage({ viewport: { width: 1600, height: 1000 }, timeout: 8000 });
  const errors = [];
  const failedRequests = [];
  page.on("pageerror", error => errors.push(String(error)));
  page.on("requestfailed", request => failedRequests.push(request.url()));
  await page.goto(url);
  await page.waitForTimeout(1400);

  const today = await page.locator("body").innerText();
  const directionReadout = await page.locator("#tape-direction-session, #tape-direction-median, #tape-direction-advdec, #tape-direction-net, #tape-direction-scope").evaluateAll(elements =>
    elements.map(element => {
      const rect = element.getBoundingClientRect();
      return { id: element.id, text: element.innerText, visible: !!(rect.width && rect.height), parentId: element.parentElement?.parentElement?.id || "" };
    })
  );
  await page.screenshot({ path: path.join(out, "today.png") });

  await page.getByRole("button", { name: "RECORD" }).click();
  await page.waitForTimeout(700);
  const record = await page.locator("body").innerText();
  await page.screenshot({ path: path.join(out, "record.png") });

  await page.locator("#nav-more").click();
  await page.waitForTimeout(250);
  const menuItems = await page.locator('[role="menuitem"]:visible').allTextContents();
  await page.locator('[role="menuitem"]:visible').filter({ hasText: "Lab" }).click();
  await page.waitForTimeout(900);
  const lab = await page.locator("body").innerText();
  await page.screenshot({ path: path.join(out, "lab.png") });

  await page.getByRole("button", { name: "SETUPS" }).click();
  await page.waitForTimeout(700);
  await page.getByRole("tab", { name: "New listings" }).click();
  await page.waitForTimeout(1600);
  const newListings = await page.locator("body").innerText();
  await page.screenshot({ path: path.join(out, "new-listings.png") });

  await page.locator("#nav-more").click();
  await page.waitForTimeout(200);
  await page.locator('[role="menuitem"]:visible').filter({ hasText: "Data health" }).click();
  await page.waitForTimeout(500);
  const health = await page.locator("body").innerText();
  await page.screenshot({ path: path.join(out, "health.png") });

  await page.getByRole("button", { name: "MAP" }).click();
  await page.waitForTimeout(1100);
  const mapText = await page.locator("body").innerText();
  await page.screenshot({ path: path.join(out, "map.png") });

  await page.locator('.satmaps-primary-tabs button[data-view="breadth"]').click();
  await page.waitForTimeout(1300);
  const breadthText = await page.locator("body").innerText();
  await page.screenshot({ path: path.join(out, "breadth.png") });

  await page.getByRole("button", { name: "TODAY" }).click();
  await page.waitForTimeout(700);
  const symbol = page.getByText("KMCSHIL", { exact: true }).first();
  const symbolBefore = await symbol.evaluate(element => {
    const rect = element.getBoundingClientRect();
    return { tag: element.tagName, className: String(element.className), x: rect.x, y: rect.y, width: rect.width, height: rect.height };
  });
  await symbol.click();
  await page.waitForTimeout(700);
  const drawerText = await page.locator("body").innerText();
  const drawerNodes = await page.locator('[id*="drawer"], [class*="drawer"]').evaluateAll(elements =>
    elements.map(element => ({
      id: element.id,
      className: typeof element.className === "string" ? element.className : "",
      display: getComputedStyle(element).display,
      visibility: getComputedStyle(element).visibility,
      text: (element.innerText || "").slice(0, 160),
    })).filter(element => element.display !== "none" && element.visibility !== "hidden")
  );
  await page.screenshot({ path: path.join(out, "drawer-kmcshil.png") });

  const receipt = {
    artifact,
    title: await page.title(),
    todayChecks: {
      session: today.includes("2026-10-01"),
      netBreadth: today.includes("-1594"),
      visibleMedianReturn: today.includes("-1.26%"),
      visibleRoundedBreadthCounts: today.includes("649") && today.includes("2,243"),
      directionReadout,
    },
    recordChecks: {
      cacheEnd: record.includes("2026-09-22"),
      staleBanner: record.includes("STALE"),
      recordRows: record.match(/\d+ entries/g)?.slice(0, 8) || [],
    },
    menuItems,
    labChecks: {
      queue85: lab.includes("85 ROWS"),
      ledger2: lab.includes("2 RUNS"),
      provisional: lab.includes("PROVISIONAL"),
    },
    ipoIdentityChecks: {
      actualNewListingsTab: newListings.includes("NEW LISTINGS"),
      sourceAsOf: newListings.includes("Identity source as of 2026-09-21"),
      staleAgainstBuild: newListings.includes("marked stale for build session 2026-10-01"),
      fetchTimeUnknown: newListings.includes("fetch time not recorded"),
      dataHealthDates: health.match(/IPO identity[\s\S]{0,80}/)?.[0] || "",
    },
    map: { excerpt: mapText.slice(0, 1300) },
    breadth: { excerpt: breadthText.slice(0, 2200) },
    drawer: {
      symbolBefore,
      symbolAppears: drawerText.includes("KMCSHIL"),
      nodes: drawerNodes,
      context: drawerText.slice(Math.max(0, drawerText.indexOf("KMCSHIL") - 160), drawerText.indexOf("KMCSHIL") + 1200),
    },
    newListingsText: newListings.slice(Math.max(0, newListings.indexOf("NEW LISTINGS") - 120), newListings.indexOf("NEW LISTINGS") + 1100),
    errors,
    failedRequests,
  };
  fs.writeFileSync(path.join(out, "runtime.json"), JSON.stringify(receipt, null, 2) + "\n", "utf8");
  console.log(JSON.stringify(receipt, null, 2));
  await browser.close();
}

main().catch(error => { console.error(error); process.exit(1); });
