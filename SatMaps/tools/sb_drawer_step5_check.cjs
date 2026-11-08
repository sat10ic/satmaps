#!/usr/bin/env node
/* Current-artifact drawer graphics probe. Uses real chip and close-button clicks,
 * fresh browser context, explicit artifact/wave, and always writes a partial report. */
"use strict";
const fs = require("fs");
const path = require("path");
const crypto = require("crypto");
const REPO = path.resolve(__dirname, "..");
const argv = process.argv.slice(2);
const artifactArg = argv[0], wave = argv[1];
if (!artifactArg || !wave) { console.error("usage: node tools/sb_drawer_step5_check.cjs <artifact.html> <wave>"); process.exit(2); }
const artifact = path.isAbsolute(artifactArg) ? artifactArg : path.join(REPO, artifactArg);
const outDir = path.join(REPO, "views", "audit", wave, "drawer-states");
const reportPath = path.join(outDir, "report.json");
const url = "file:///" + artifact.replace(/\\/g, "/");
const candidates = [path.join(REPO, "..", "unidesk_terminal", "node_modules", "playwright"), "playwright"];
(process.env.NODE_PATH || "").split(path.delimiter).filter(Boolean).forEach((p) => candidates.push(path.join(p, "playwright")));
let pw;
for (const p of candidates) { try { pw = require(p); break; } catch (_) {} }
if (!pw) { console.error("playwright not found"); process.exit(2); }

const report = {
  artifact: path.resolve(artifact), wave, startedAt: new Date().toISOString(),
  states: {}, skippedStates: [], consoleErrors: [], pageErrors: [], remoteRequests: [], failures: [],
};
try { report.artifactSha256 = crypto.createHash("sha256").update(fs.readFileSync(artifact)).digest("hex").toUpperCase(); }
catch (e) { report.failures.push(`artifact hash failed: ${e.message}`); }
let browser = null, context = null;
function fail(message) { report.failures.push(message); }
async function main() {
  fs.mkdirSync(outDir, { recursive: true });
  browser = await pw.chromium.launch({ headless: true });
  context = await browser.newContext({ viewport: { width: 1600, height: 1000 }, deviceScaleFactor: 1 });
  const page = await context.newPage();
  page.on("console", (m) => { if (m.type() === "error") report.consoleErrors.push(m.text()); });
  page.on("pageerror", (e) => report.pageErrors.push(String(e && e.message || e)));
  page.on("request", (r) => { if (!/^(file:|data:|blob:)/.test(r.url())) report.remoteRequests.push(r.url()); });
  await page.goto(url, { waitUntil: "domcontentloaded", timeout: 180000 });
  await page.waitForFunction(() => {
    const chips = [...document.querySelectorAll(".chip")];
    return chips.some((e) => { const r=e.getBoundingClientRect(); return r.width>0 && r.height>0 && getComputedStyle(e).visibility!=="hidden"; });
  }, null, { timeout: 180000 });
  report.startMode = await page.evaluate(() => typeof STATE !== "undefined" ? STATE.mode : null);
  if (report.startMode !== "pro") {
    const modeButton = page.locator("#btn-mode-pro");
    if (!(await modeButton.count())) throw new Error("Numbers mode control is absent; cannot reach card-to-drawer click path");
    await modeButton.click();
    await page.waitForFunction(() => typeof STATE !== "undefined" && STATE.mode === "pro", null, { timeout: 10000 });
  }
  report.modeAfterControlClick = await page.evaluate(() => typeof STATE !== "undefined" ? STATE.mode : null);
  await page.evaluate(() => window.SATMAPS_EXPLORE && window.SATMAPS_EXPLORE.goToday && window.SATMAPS_EXPLORE.goToday());
  await page.waitForFunction(() => document.querySelectorAll("#cards-map-slot .chip, .chip[data-symbol]").length > 0, null, { timeout: 60000 });
  await page.waitForTimeout(800);
  const options = await page.evaluate(() => {
    const rows = typeof allActiveRows === "function" ? allActiveRows() : (window.DATA && window.DATA.rows) || [];
    const chips = [...document.querySelectorAll(".chip")];
    const states = { current: null, gated: null, unavailable: null, hazard: null, refused: null };
    const refusedCandidates = [];
    chips.forEach((el, index) => {
      const sym = el.dataset.symbol || el.dataset.sym || (el.querySelector("[data-symbol]") || {}).dataset?.symbol;
      const row = rows.find((r) => r && r.s === sym);
      if (!row || typeof planFor !== "function") return;
      const p = planFor(row);
      if (Array.isArray(row.hazards) && row.hazards.length && !states.hazard) states.hazard = { index, sym, hazards:row.hazards.slice(), hasLevels:!!(p&&p.lv), withheld:!!(p&&p.withheld) };
      if (p && p.lv && p.lv.stopBand === "refuse") {
        const refused = { index, sym, hasLevels:true, withheld:!!p.withheld,
          gateReason:p.withheldReason||null, sizingReason:p.lv.refuseReason||null };
        refusedCandidates.push(refused);
        if (!states.refused) states.refused = refused;
      }
      if (p && p.lv && !p.withheld && p.lv.stopBand !== "refuse" && !states.current) states.current = { index, sym, hasLevels: true, withheld: false };
      if (p && p.lv && p.withheld) {
        const next = { index, sym, hasLevels: true, withheld: true, stopBand:p.lv.stopBand||null,
          gateReason:p.withheldReason||null, sizingReason:p.lv.refuseReason||null, shares:p.lv.shares,
          distAdr:p.lv.distAdr, clRange:row.clRange, stopAdr:p.lv.stopAdr, stopPct:p.lv.stopPct };
        const score = (candidate) => (candidate.stopBand === "refuse" ? 2 : 0)
          + (candidate.distAdr !== null && candidate.distAdr !== undefined && Number.isFinite(Number(candidate.distAdr)) ? 1 : 0)
          + (candidate.clRange !== null && candidate.clRange !== undefined && Number.isFinite(Number(candidate.clRange)) ? 1 : 0)
          + (candidate.stopAdr !== null && candidate.stopAdr !== undefined && Number.isFinite(Number(candidate.stopAdr)) ? 1 : 0);
        if (!states.gated || score(next) > score(states.gated)) states.gated = next;
      }
      if ((!p || !p.lv) && !(p && p.withheld) && !states.unavailable) states.unavailable = { index, sym, hasLevels: false, withheld: false };
    });
    // Gated and structural-refusal are different test cases. Do not silently
    // count the same symbol twice as independent visual coverage.
    if (states.gated && states.refused && states.gated.sym === states.refused.sym) {
      states.refused = refusedCandidates.find((candidate) => candidate.sym !== states.gated.sym) || null;
    }
    return states;
  });
  report.candidates = options;
  for (const state of ["current", "gated", "unavailable", "hazard", "refused"]) {
    const candidate = options[state];
    if (!candidate) {
      const evidence = { attempted: false, reason: "no eligible chip in current rendered card set" };
      report.states[state] = evidence;
      if (state === "unavailable") report.skippedStates.push({ state, ...evidence });
      else fail(`No rendered chip candidate for ${state} state`);
      continue;
    }
    // Start every capture from a closed drawer. A reused symbol can otherwise
    // leave old selected content behind and make a toggle/click look like a new
    // state even when the page is still closing it.
    const alreadyOpen = page.locator("#drawer.open");
    if (await alreadyOpen.count()) {
      const closeBefore = page.locator("#drawer.open .drawer-close");
      if (await closeBefore.count()) await closeBefore.first().click();
      await page.waitForFunction(() => {
        const d=document.getElementById("drawer");
        return !d || !d.classList.contains("open");
      }, null, { timeout:10000 });
    }
    const chip = page.locator(".chip").nth(candidate.index);
    await chip.scrollIntoViewIfNeeded();
    await chip.click();
    await page.waitForFunction((sym) => {
      const d = document.getElementById("drawer");
      return !!(d && d.classList.contains("open") && getComputedStyle(d).visibility !== "hidden" &&
        d.getBoundingClientRect().width > 0 && (typeof STATE !== "undefined" && STATE.selectedSymbol === sym));
    }, candidate.sym, { timeout: 15000 });
    // The shared morph is a temporary full-screen slab. Do not capture it as
    // settled drawer evidence; wait for the actual transition node to be gone.
    await page.waitForFunction(() => !document.querySelector("[data-satmaps-morph]"), null, { timeout: 15000 });
    await page.waitForFunction(() => {
      const d=document.getElementById("drawer"), r=d&&d.getBoundingClientRect();
      const s=d&&getComputedStyle(d), h=document.getElementById("d-symbol");
      return !!(d&&d.classList.contains("open")&&r&&r.width>0&&r.height>0&&s.display!=="none"&&s.visibility!=="hidden"&&Number(s.opacity)>0&&h&&h.textContent.trim());
    }, null, { timeout: 10000 });
    const ticket = page.locator("#drawer.open .ticket-viz").first();
    if (!(await ticket.count())) fail(`${state}: no ticket graphic exists inside the active open drawer`);
    else {
      await ticket.scrollIntoViewIfNeeded();
      await page.waitForFunction(() => new Promise(resolve => requestAnimationFrame(() => requestAnimationFrame(resolve))), null, { timeout:5000 });
    }
    const screenshot = path.join(outDir, `${state}.png`);
    await page.screenshot({ path: screenshot, fullPage: false });
    const ticketScreenshot = path.join(outDir, `${state}-ticket.png`);
    if (await ticket.count()) await ticket.screenshot({ path:ticketScreenshot });
    const facts = await page.evaluate(() => {
      const drawer = document.getElementById("drawer");
      const dr=drawer?.getBoundingClientRect();
      const ticket=[...document.querySelectorAll("#drawer.open .ticket-viz")].find(e=>{const r=e.getBoundingClientRect();return r.width>0&&r.height>0;});
      const tr=ticket?.getBoundingClientRect();
      const intersects=(r)=>!!r&&r.width>0&&r.height>0&&r.right>0&&r.bottom>0&&r.left<innerWidth&&r.top<innerHeight;
      const text = (id) => (document.getElementById(id) || {}).textContent || "";
      const viz = [...drawer.querySelectorAll(".ticket-viz")].map((e) => {
        const r=e.getBoundingClientRect(); return { label:e.querySelector(".ticket-viz-label")?.textContent||"", text:e.textContent.trim(),
          rect:{x:r.x,y:r.y,w:r.width,h:r.height}, scrollW:e.scrollWidth, clientW:e.clientWidth, scrollH:e.scrollHeight, clientH:e.clientHeight,
          ariaHidden:e.getAttribute("aria-hidden"), hasSizingTrack:!!e.querySelector(".ticket-track"),
          tracks:[...e.querySelectorAll(".ticket-track")].map(t=>({className:String(t.className),fillWidth:t.querySelector("i")?.style.width||null,fillLeft:t.querySelector("i")?.style.left||null,markerLeft:t.querySelector("b")?.style.left||null})) };
      });
      const color=(s)=>{
        const srgb=String(s).match(/color\(srgb\s+([\d.]+)\s+([\d.]+)\s+([\d.]+)(?:\s*\/\s*([\d.]+))?\)/i);
        if(srgb)return [Number(srgb[1])*255,Number(srgb[2])*255,Number(srgb[3])*255,srgb[4]===undefined?1:Number(srgb[4])];
        const hex=String(s).match(/^#([\da-f]{3}|[\da-f]{6})$/i);
        if(hex){const h=hex[1].length===3?hex[1].split("").map(x=>x+x).join(""):hex[1];return [parseInt(h.slice(0,2),16),parseInt(h.slice(2,4),16),parseInt(h.slice(4,6),16),1];}
        const m=String(s).match(/[\d.]+/g)||[];
        return [Number(m[0]||0),Number(m[1]||0),Number(m[2]||0),m.length>3?Number(m[3]):1];
      };
      const blend=(front,back)=>{const a=front[3];return [0,1,2].map((i)=>front[i]*a+back[i]*(1-a)).concat([1]);};
      const bgFor=(el)=>{const chain=[];for(let n=el;n&&n.nodeType===1;n=n.parentElement)chain.push(n);let bg=[255,255,255,1];chain.reverse().forEach((n)=>{const c=color(getComputedStyle(n).backgroundColor);if(c[3]>0)bg=blend(c,bg);});return bg;};
      const contrast=(fg,bg)=>{
        const lin=(v)=>{v/=255;return v<=.04045?v/12.92:((v+.055)/1.055)**2.4;};
        const l=(c)=>.2126*lin(c[0])+.7152*lin(c[1])+.0722*lin(c[2]);
        const a=l(fg),b=l(bg);return (Math.max(a,b)+.05)/(Math.min(a,b)+.05);
      };
      const warnings=[...drawer.querySelectorAll(".hazard-alert")].map((e)=>{const fg=blend(color(getComputedStyle(e).color),bgFor(e));const bg=bgFor(e);return {text:e.innerText.trim(),color:getComputedStyle(e).color,background:getComputedStyle(e).backgroundColor,contrast:contrast(fg,bg)};});
      const warningContainer=document.getElementById("d-hazards-wrap");
      const warningRect=warningContainer?.getBoundingClientRect();
      const warningContainerVisible=!!(warningContainer&&warningRect&&warningRect.width>0&&warningRect.height>0&&getComputedStyle(warningContainer).display!=="none"&&getComputedStyle(warningContainer).visibility!=="hidden");
      const scrollables=[drawer,...drawer.querySelectorAll("*")].filter((e)=>e.scrollHeight>e.clientHeight+4&&["auto","scroll"].includes(getComputedStyle(e).overflowY));
      let chart=null;
      try { if (typeof DRAWER_TV_CHART !== "undefined" && DRAWER_TV_CHART) chart={tagLaneClipped:DRAWER_TV_CHART.tagLaneClipped,
        containerWidth:DRAWER_TV_CHART.container?.clientWidth||null,levelTags:DRAWER_TV_CHART.levelTagRects||[]}; } catch (_) {}
      const priceAxisNodes=[...drawer.querySelectorAll(".tv-lightweight-charts [class*='price-axis'], .tv-lightweight-charts [class*='axis-label']")];
      const axisRects=priceAxisNodes.map(e=>{const r=e.getBoundingClientRect();return{x:r.x,y:r.y,w:r.width,h:r.height,cls:e.className};}).filter(r=>r.w>0&&r.h>0);
      const ruler=document.getElementById("d-price-ruler");
      return {symbol:typeof STATE !== "undefined" ? STATE.selectedSymbol : null, headerSymbol:text("d-symbol").trim(), mode:typeof STATE !== "undefined" ? STATE.mode : null,
        visualCapture:{drawerOpen:!!drawer?.classList.contains("open"),drawerVisible:!!drawer&&getComputedStyle(drawer).display!=="none"&&getComputedStyle(drawer).visibility!=="hidden"&&Number(getComputedStyle(drawer).opacity)>0,
          drawerRect:dr?{x:dr.x,y:dr.y,w:dr.width,h:dr.height}:null,drawerIntersectsViewport:intersects(dr),ticketCount:drawer?.querySelectorAll(".ticket-viz").length||0,
          ticketRect:tr?{x:tr.x,y:tr.y,w:tr.width,h:tr.height}:null,ticketIntersectsViewport:intersects(tr),morphCount:document.querySelectorAll("[data-satmaps-morph]").length,scrollY},
      selectedPlan: (()=>{try{const row=(typeof allActiveRows==="function"?allActiveRows():[]).find(r=>r.s===STATE.selectedSymbol);const p=row&&planFor(row);const lv=p&&p.lv;return p?{withheld:!!p.withheld,hasLevels:!!lv,stopBand:lv&&lv.stopBand||null,gateReason:p.withheldReason||null,refuseReason:lv&&lv.refuseReason||null,flags:lv&&lv.flags||[],riskPerShare:lv&&lv.riskPerShare,shares:lv&&lv.shares,sharesLiq:lv&&lv.sharesLiq,liqCapPct:lv&&lv.liqCapPct,rr:lv&&lv.rr,distAdr:lv&&lv.distAdr,stopAdr:lv&&lv.stopAdr,stopPct:lv&&lv.stopPct,clRange:row&&row.clRange}:null;}catch(_){return null;}})(), gate:text("d-tiered-gate"),
        entry:text("d-plan-entry-val"),stop:text("d-plan-stop-val"),size:text("d-plan-size-val"),exit:text("d-plan-exit-val"),
        rulerText:ruler?.innerText||"", rulerSizingStatus:ruler?.querySelector(".sig-ruler")?.dataset.sizingStatus||null, planSizeText:text("d-plan-size-val"), viz, warnings, warningContainerVisible,
        drawerHeight:drawer?.scrollHeight||0, drawerClientHeight:drawer?.clientHeight||0,
        scrollables:scrollables.map(e=>({id:e.id,cls:e.className,scrollH:e.scrollHeight,clientH:e.clientHeight})), chart,
        priceAxisDomRects:axisRects, priceAxisAudit:axisRects.length ? "DOM label geometry checked" : "not measurable: price axis is canvas-painted/no axis-label DOM nodes" };
    });
    facts.screenshot = path.relative(REPO, screenshot).replace(/\\/g,"/");
    facts.ticketScreenshot = path.relative(REPO, ticketScreenshot).replace(/\\/g,"/");
    report.states[state] = facts;
    if (!facts.symbol || facts.symbol !== candidate.sym) fail(`${state}: clicked symbol did not become drawer selection`);
    if (facts.headerSymbol !== candidate.sym) fail(`${state}: visible drawer header does not match the clicked symbol`);
    if (!facts.visualCapture?.drawerOpen || !facts.visualCapture?.drawerVisible || !facts.visualCapture?.drawerIntersectsViewport) fail(`${state}: screenshot is not correlated to a visible active drawer`);
    if (!facts.visualCapture?.ticketCount || !facts.visualCapture?.ticketIntersectsViewport || facts.visualCapture?.morphCount) fail(`${state}: ticket crop was not captured from a settled, viewport-visible drawer`);
    if (facts.viz.some((v)=>v.scrollW>v.clientW+2||v.scrollH>v.clientH+24)) fail(`${state}: ticket graphic content overflows its cell`);
    if (state === "gated" && !/Hypothetical configured sizing only/.test(facts.rulerText)) fail("gated: ruler lacks explicit hypothetical/non-executable disclosure");
    if (state === "gated" && facts.rulerSizingStatus !== "withheld") fail("gated: cash ruler does not explicitly mark position sizing withheld");
    if (state === "gated" && candidate.gateReason && !facts.entry.includes(candidate.gateReason)) fail("gated: entry graphic does not preserve the published entry-gate reason");
    if (state === "gated" && candidate.distAdr !== null && candidate.distAdr !== undefined && Number.isFinite(Number(candidate.distAdr))) {
      const viz=facts.viz.find(v=>v.label.includes("Close ↔ trigger · context only · ±4 ADR"));
      const position=Math.max(0,Math.min(100,50-Number(candidate.distAdr)/4*50));
      const width=Math.abs(position-50);
      const actual=viz?.tracks?.find(t=>t.className.includes("is-entry"));
      if(!viz||!/context only|reference/i.test(viz.text)||!actual||Math.abs(parseFloat(actual.fillWidth)-width)>0.15||Math.abs(parseFloat(actual.fillLeft)-Math.min(position,50))>0.15) fail("gated: close-to-trigger context bar is missing, mislabeled, or differs from the source distance");
    }
    if (state === "gated" && candidate.clRange !== null && candidate.clRange !== undefined && Number.isFinite(Number(candidate.clRange))) {
      const viz=facts.viz.find(v=>v.label.includes("Close location · bar-range context only"));
      const expected=Number(candidate.clRange)*100;
      const actual=viz?.tracks?.find(t=>t.className.includes("is-close"));
      if(!viz||!/context only|not the gate verdict/i.test(viz.text)||!actual||Math.abs(parseFloat(actual.fillWidth)-expected)>0.15) fail("gated: close-location context bar is missing, mislabeled, or differs from source clRange");
    }
    if ((state === "gated" || state === "refused") && Number.isFinite(facts.selectedPlan?.stopAdr)) {
      const viz=facts.viz.find(v=>v.label.includes("Stop distance · reference only · 0–4 ADR"));
      const expected=Math.max(0,Math.min(100,facts.selectedPlan.stopAdr/4*100));
      const actual=viz?.tracks?.find(t=>t.className.includes("is-stop-reference"));
      if(!viz||!/not an active stop order/i.test(viz.text)||!actual||Math.abs(parseFloat(actual.fillWidth)-expected)>0.15) fail(`${state}: non-executable stop reference is absent or differs from source stopAdr`);
    }
    if ((state === "gated" || state === "refused") && facts.selectedPlan?.stopBand === "refuse" && facts.selectedPlan?.refuseReason && !facts.stop.includes(facts.selectedPlan.refuseReason)) fail(`${state}: stop graphic omits the separate published plan-refusal reason`);
    if ((state === "gated" || state === "refused") && Number.isFinite(facts.selectedPlan?.sharesLiq) &&
      !facts.size.includes(`Configured ADTV cap permits ${facts.selectedPlan.sharesLiq} shares`)) fail(`${state}: size axis omits the published ADTV share capacity`);
    if ((state === "gated" || state === "refused") && !facts.size.includes("No executable share quantity")) fail(`${state}: size axis does not clearly state that no executable quantity is set`);
    if ((state === "gated" || state === "refused") && !/not an executable position size|capacity unavailable/i.test(facts.size)) fail(`${state}: size axis does not distinguish capacity from executable shares`);
    if (state === "gated" && /\b0\s*shares\b/i.test(facts.size + " " + facts.planSizeText) && facts.selectedPlan?.shares !== 0) fail("gated: zero-share capacity appears without a source-backed zero-share value");
    if (state === "gated" && /−₹\s*0(?:\.00)?\s*·\s*1R|\+₹\s*0(?:\.00)?\s*·/i.test(facts.rulerText)) fail("gated: ruler presents zero position-risk/reward cash amounts");
    if (state === "refused" && facts.selectedPlan?.stopBand !== "refuse") fail("refused: selected plan is not source-marked refused");
    if (state === "refused" && facts.selectedPlan?.gateReason && !facts.entry.includes(facts.selectedPlan.gateReason)) fail("refused: entry axis omits the actual entry-gate reason");
    if (state === "refused" && facts.selectedPlan?.refuseReason && facts.selectedPlan.refuseReason !== facts.selectedPlan.gateReason && facts.entry.includes(facts.selectedPlan.refuseReason)) fail("refused: stop-plan refusal is incorrectly copied onto the entry-gate axis");
    if (state === "refused" && facts.rulerSizingStatus !== "withheld") fail("refused: position-risk ruler does not mark sizing withheld");
    if (state === "refused" && /−₹\s*0(?:\.00)?\s*·\s*1R|\+₹\s*0(?:\.00)?\s*·/i.test(facts.rulerText)) fail("refused: ruler presents zero position-risk/reward cash amounts");
    if (state === "unavailable") {
      if (candidate.hasLevels || candidate.withheld || facts.selectedPlan?.hasLevels || facts.selectedPlan?.withheld) fail("unavailable: candidate is not genuinely unwithheld/no-levels");
      if (!/unavailable|no published/i.test(facts.entry + " " + facts.size)) fail("unavailable: no named unavailable-state copy");
      if (/\b0\s*shares\b|sizing withheld|risk\s*[₹$]\s*0\b/i.test(facts.entry + " " + facts.size)) fail("unavailable: zero-share/withheld sizing falsely implies a computed plan");
      if (/\b0\s*shares\b|sizing withheld|risk\s*[₹$]\s*0\b/i.test(facts.planSizeText)) fail("unavailable: base size field still implies zero/withheld sizing");
      if (facts.viz.some(v=>/\b0\s*shares\b|risk\s*[₹$]\s*0\b/i.test(v.text))) fail("unavailable: ticket graphic paints zero-share sizing instead of unavailable");
      if (facts.viz.some(v=>v.hasSizingTrack)) fail("unavailable: sizing graphic paints a fill despite missing levels");
    }
    if (facts.chart && facts.chart.tagLaneClipped !== 0) fail(`${state}: chart price-tag lane clipped ${facts.chart.tagLaneClipped} label(s)`);
    if (facts.chart) {
      const tags=facts.chart.levelTags||[];
      if (tags.some(t=>!t.lane||t.overCandles||t.x<t.plotRight+t.axisTextReserve||t.h<15||!facts.chart.containerWidth||t.x+t.w>facts.chart.containerWidth-1||!Number.isFinite(t.axisLaneEnd)||t.x<t.axisLaneEnd)) fail(`${state}: a chart level tag violates plot/gutter/native-axis bounds`);
      for(let i=0;i<tags.length;i++) for(let j=i+1;j<tags.length;j++) {
        const a=tags[i],b=tags[j];
        if(a.x<b.x+b.w&&b.x<a.x+a.w&&a.y<b.y+b.h&&b.y<a.y+a.h) fail(`${state}: chart level tags overlap (${a.name}/${b.name})`);
      }
    }
    if (facts.warnings.some((w)=>w.contrast<4.5)) fail(`${state}: a visible hazard alert text pair is below 4.5:1`);
    if (state === "hazard" && (!facts.warningContainerVisible || !facts.warnings.length || facts.warnings.some(w=>w.contrast<4.5))) fail("hazard: no readable visible hazard warning was captured");
    const close = page.locator("#drawer .drawer-close");
    if (await close.count()) await close.first().click();
    await page.waitForFunction(()=>{const d=document.getElementById("drawer");return !d||!d.classList.contains("open");},null,{timeout:10000});
  }
}
main().catch((e) => { fail(String(e && e.stack || e)); }).finally(async () => {
  report.finishedAt = new Date().toISOString();
  report.verdict = report.failures.length || report.consoleErrors.length || report.pageErrors.length || report.remoteRequests.length
    ? "FAIL" : report.skippedStates.length ? "PARTIAL" : "PASS";
  try { fs.mkdirSync(outDir, { recursive:true }); fs.writeFileSync(reportPath, JSON.stringify(report,null,2)+"\n"); } catch(e) { console.error("report write failed: "+e); }
  try { if (context) await context.close(); } catch (_) {}
  try { if (browser) await browser.close(); } catch (_) {}
  console.log("drawer probe report: "+path.relative(REPO,reportPath).replace(/\\/g,"/"));
  console.log(`${report.verdict}; states=${Object.keys(report.states).length}; skipped=${report.skippedStates.length}; errors=${report.consoleErrors.length+report.pageErrors.length}; remotes=${report.remoteRequests.length}; failures=${report.failures.length}`);
  if (report.failures.length || report.skippedStates.length) process.exitCode=1;
});
