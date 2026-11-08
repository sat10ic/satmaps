// tools/capture_full_audit.cjs
// Captures all screens and key UI components across SatMaps build graph and previews.
"use strict";
const path = require("path");
const fs = require("fs");
const SATMAPS = path.resolve(__dirname, "..");
const NODE_MODULES = path.resolve(SATMAPS, "..", "unidesk_terminal", "node_modules");
const { chromium } = require(path.join(NODE_MODULES, "playwright"));

const OUT_DIR = path.join(SATMAPS, "views", "audit", "full_graph_audit_20261004");
if (!fs.existsSync(OUT_DIR)) fs.mkdirSync(OUT_DIR, { recursive: true });

const TARGETS = [
  // --- SCREENS ---
  { id: "screen_01_today_hero", file: "design/previews/newsprint_screens.html", w: 1600, h: 1050, selector: ".sm-screen:nth-of-type(1)" },
  { id: "screen_01b_moves_strip", file: "design/previews/newsprint_screens.html", w: 1600, h: 1050, selector: ".sm-screen:nth-of-type(2)" },
  { id: "screen_03_stock_drawer", file: "design/previews/newsprint_screens.html", w: 1600, h: 1050, selector: ".sm-screen:nth-of-type(4)" },
  { id: "screen_05_map_treemap", file: "design/previews/newsprint_screens.html", w: 1600, h: 1050, selector: ".sm-screen:nth-of-type(6)" },
  { id: "screen_06_flow_violin", file: "design/previews/newsprint_screens.html", w: 1600, h: 1050, selector: ".sm-screen:nth-of-type(7)" },
  { id: "screen_07_breadth", file: "design/previews/newsprint_screens.html", w: 1600, h: 1050, selector: ".sm-screen:nth-of-type(9)" },
  { id: "screen_08_setups", file: "design/previews/newsprint_screens.html", w: 1600, h: 1050, selector: ".sm-screen:nth-of-type(10)" },
  { id: "screen_15_today_night", file: "design/previews/newsprint_screens.html", w: 1600, h: 1050, selector: ".sm-screen:nth-of-type(16)" },
  
  // --- LAB ARTBOARDS (G5 S-16) ---
  { id: "lab_s20_identifiers", file: "design/previews/newsprint_lab.html", w: 1600, h: 1200, selector: "#s20" },
  { id: "lab_18a_overview_board", file: "design/previews/newsprint_lab.html", w: 1600, h: 1050, selector: "#ab-18a" },
  { id: "lab_18b_row_result_cell", file: "design/previews/newsprint_lab.html", w: 1600, h: 1050, selector: "#ab-18b" },
  { id: "lab_18c_policy_compare", file: "design/previews/newsprint_lab.html", w: 1600, h: 1050, selector: "#ab-18c" },
  { id: "lab_18e_heatmap", file: "design/previews/newsprint_lab.html", w: 1600, h: 1050, selector: "#ab-18e" },
  
  // --- SPECIALIZED LAB PREVIEWS ---
  { id: "lab_ep_news_driven", file: "design/previews/newsprint_ep_lab.html", w: 1600, h: 1100, selector: ".lab-ab" },
  { id: "lab_ipo_overview_map", file: "design/previews/newsprint_ipo_lab.html", w: 1600, h: 1100, selector: ".lab-ab" },
  
  // --- STAGING CLOSURES (LIVE / G6) ---
  { id: "staging_s32_shortlist", file: "views/staging/s32_live_shortlist_20261004_luna01.html", w: 1600, h: 900, selector: "" },
  { id: "staging_s36_ipo_lab", file: "views/staging/s36_ipo_plain_acceptance_20261004_luna02.html", w: 1600, h: 1050, selector: "" },
  { id: "staging_s43_hypothesis", file: "views/staging/s43_hypothesis_registration_20261003_luna03.html", w: 1600, h: 1100, selector: "" },
  { id: "staging_s44_breadth", file: "views/staging/s44_breadth_detail_20261003_luna01.html", w: 1600, h: 1100, selector: "" },

  // --- KEY COMPONENTS ---
  { id: "comp_masthead_today", file: "design/previews/newsprint_screens.html", w: 1600, h: 300, selector: ".sm-screen:nth-of-type(1) .sm-masthead" },
  { id: "comp_market_health_bear", file: "design/previews/newsprint_screens.html", w: 1600, h: 600, selector: ".sm-screen:nth-of-type(1) .sm-right" },
  { id: "comp_lab_ladder", file: "design/previews/newsprint_lab.html", w: 1600, h: 200, selector: "#ab-18a .lab-ladder" },
  { id: "comp_lab_queue_cards", file: "design/previews/newsprint_lab.html", w: 1600, h: 400, selector: "#ab-18a .lad-states" },
  { id: "comp_id_glyph_catalogue", file: "design/previews/newsprint_lab.html", w: 1600, h: 500, selector: "#s20 .id-cat" },
  { id: "comp_id_chips_surface", file: "design/previews/newsprint_lab.html", w: 1600, h: 350, selector: "#s20 .id-chips" }
];

(async () => {
  const browser = await chromium.launch({ headless: true });
  const manifest = [];
  
  for (const t of TARGETS) {
    const fullPath = path.join(SATMAPS, t.file);
    if (!fs.existsSync(fullPath)) {
      console.warn("File missing:", t.file);
      continue;
    }
    const url = "file:///" + fullPath.replace(/\\/g, "/");
    const ctx = await browser.newContext({
      viewport: { width: t.w, height: t.h },
      deviceScaleFactor: 1,
      colorScheme: "light"
    });
    const page = await ctx.newPage();
    const errs = [];
    page.on("pageerror", e => errs.push(String(e)));
    page.on("console", m => { if (m.type() === "error") errs.push(m.text()); });

    try {
      await page.goto(url, { waitUntil: "domcontentloaded", timeout: 15000 });
      await page.waitForTimeout(600);
      const outPng = `${t.id}.png`;
      const outFull = path.join(OUT_DIR, outPng);
      
      let target = page;
      if (t.selector) {
        const el = await page.$(t.selector);
        if (el) target = el;
      }
      await target.screenshot({ path: outFull });
      console.log(`[OK] ${t.id} -> ${outPng}`);
      manifest.push({
        id: t.id,
        file: t.file,
        selector: t.selector || "(viewport)",
        png: outPng,
        errors: errs
      });
    } catch (err) {
      console.error(`[FAIL] ${t.id}:`, err.message);
    } finally {
      await ctx.close();
    }
  }

  await browser.close();
  fs.writeFileSync(path.join(OUT_DIR, "manifest.json"), JSON.stringify(manifest, null, 2));
  console.log(`Finished ${manifest.length} captures.`);
})().catch(e => { console.error(e); process.exit(1); });
