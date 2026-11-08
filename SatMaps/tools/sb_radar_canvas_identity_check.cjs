#!/usr/bin/env node
"use strict";

// Focused cold-browser receipt for the canvases that actually paint Setup cards.
// `.rc-candles-cv` is a retained, currently unmounted renderer; this probe checks
// the visible `.cr-spark` owner path instead of treating hidden descendants as UI.
const fs = require("fs");
const path = require("path");
const crypto = require("crypto");
const installCanvasProbe = require("./canvas_probe_installer.cjs");
const root = path.resolve(__dirname, "..");
const [artifactArg, wave] = process.argv.slice(2);
if (!artifactArg || !wave) {
  console.error("usage: node tools/sb_radar_canvas_identity_check.cjs <artifact.html> <wave>");
  process.exit(2);
}
const artifact = path.isAbsolute(artifactArg) ? artifactArg : path.join(root, artifactArg);
if (!fs.existsSync(artifact)) throw new Error(`artifact not found: ${artifact}`);
const artifactSha256 = crypto.createHash("sha256").update(fs.readFileSync(artifact)).digest("hex").toUpperCase();
const candidates = [path.join(root, "..", "unidesk_terminal", "node_modules", "playwright"), path.join(root, "node_modules", "playwright"), "playwright"];
let pw;
for (const candidate of candidates) { try { pw = require(candidate); break; } catch (_) {} }
if (!pw) throw new Error("Playwright not found");
const out = path.join(root, "views", "audit", wave);
if (fs.existsSync(out)) throw new Error(`refusing to overwrite existing wave: ${out}`);
fs.mkdirSync(out, { recursive: true });
const url = "file:///" + artifact.replace(/\\/g, "/");
const report = { artifact: path.resolve(artifact), artifactSha256, wave, startedAt: new Date().toISOString(), viewports: {}, errors: [], consoleErrors: [], remotes: [], limitations: [
  "Checks visible Setup `.cr-spark` identity and geometry only; does not certify all canvas paint contrast.",
  "The retained `.rc-candles-cv` renderer is recorded separately and is not required to be mounted on this route."
] };
let browser;
const contexts = [];
const wait = ms => new Promise(resolve => setTimeout(resolve, ms));

(async () => {
  try {
    browser = await pw.chromium.launch({ headless: true });
    for (const [width, height] of [[1600, 1000], [1280, 800]]) {
      const context = await browser.newContext({ viewport: { width, height }, deviceScaleFactor: 1 });
      contexts.push(context);
      const page = await context.newPage();
      page.on("pageerror", error => report.errors.push(`${width}x${height}: ${error.message}`));
      page.on("console", message => { if (message.type() === "error") report.consoleErrors.push(`${width}x${height}: ${message.text()}`); });
      page.on("request", request => { if (!request.url().startsWith("file:")) report.remotes.push(request.url()); });
      await page.addInitScript(installCanvasProbe, { targetClass: "cr-spark" });
      await page.goto(url, { waitUntil: "domcontentloaded" });
      const route = page.locator('#satmaps-primary-nav .satmaps-primary-tabs button[data-view="radar"]:visible, .viewmodes button[data-view="radar"]:visible').first();
      await route.waitFor({ state: "visible", timeout: 30000 });
      await route.click();
      await page.waitForFunction(() => !document.querySelector("[data-satmaps-morph]"), null, { timeout: 30000 });
      await page.waitForFunction(() => {
        const host = document.querySelector("#radarwrap");
        const r = host?.getBoundingClientRect();
        return host && getComputedStyle(host).display !== "none" && r && r.width > 0 && [...host.querySelectorAll("canvas.cr-spark")].some(c => { const x=c.getBoundingClientRect(); return x.width>0&&x.height>0; });
      }, null, { timeout: 30000 });
      await wait(600);
      const state = await page.locator("#radarwrap").evaluate(host => {
        const visible = el => { const r=el.getBoundingClientRect(),s=getComputedStyle(el); return el.isConnected&&r.width>0&&r.height>0&&s.display!=="none"&&s.visibility!=="hidden"&&Number(s.opacity)>0; };
        const canvases = [...host.querySelectorAll("canvas.cr-spark")];
        const details = canvases.map((canvas,index) => {
          const r=canvas.getBoundingClientRect();
          const owner=[];
          for(let n=canvas.parentElement;n&&n!==host;n=n.parentElement){
            const attrs={tag:n.tagName.toLowerCase(),id:n.id||null,className:String(n.className||"").slice(0,100),
              symbol:n.getAttribute("data-symbol")||n.getAttribute("data-sym")||null,
              text:(n.querySelector(".chip-ticker,.cr-symbol,[data-symbol]")?.textContent||"").trim().slice(0,40)};
            owner.push(attrs);
            if(attrs.symbol||attrs.text)break;
          }
          const intersectsViewport=r.bottom>0&&r.top<window.innerHeight&&r.right>0&&r.left<window.innerWidth;
          return {index,canvasId:window.__setupSparkIdFor?window.__setupSparkIdFor(canvas):null,connected:canvas.isConnected,visible:visible(canvas),intersectsViewport,
            ownerSymbol:owner.find(v=>v.symbol)?.symbol||null,backing:{w:canvas.width,h:canvas.height},
            rect:{x:+r.x.toFixed(1),y:+r.y.toFixed(1),w:+r.width.toFixed(1),h:+r.height.toFixed(1)},owner};
        });
        const retained=[...host.querySelectorAll("canvas.rc-candles-cv")].map(c=>{const r=c.getBoundingClientRect();return {connected:c.isConnected,backing:{w:c.width,h:c.height},rect:{w:+r.width.toFixed(1),h:+r.height.toFixed(1)},visible:visible(c)};});
        const r=host.getBoundingClientRect();
        const visibleList=details.filter(x=>x.visible);
        const ownerSymbols=visibleList.map(x=>x.ownerSymbol).filter(Boolean);
        return {host:{display:getComputedStyle(host).display,rect:{x:+r.x.toFixed(1),y:+r.y.toFixed(1),w:+r.width.toFixed(1),h:+r.height.toFixed(1)}},
          visibleSparkCount:visibleList.length,positiveGeometryCount:visibleList.filter(x=>x.rect.w>0&&x.rect.h>0).length,
          viewportIntersectingCount:visibleList.filter(x=>x.intersectsViewport).length,
          visibleOwnerCount:ownerSymbols.length,uniqueVisibleOwnerCount:new Set(ownerSymbols).size,
          sparkCanvases:details,retainedRcCandles:retained};
      });
      const drawRecords=await page.evaluate(()=>window.__setupSparkRecords||[]);
      const visibleSparks=state.sparkCanvases.filter(x=>x.visible);
      const recordsByCanvas=new Map();
      for(const record of drawRecords){if(!recordsByCanvas.has(record.canvasId))recordsByCanvas.set(record.canvasId,[]);recordsByCanvas.get(record.canvasId).push(record);}
      state.visibleSparkCanvases=visibleSparks.map(canvas=>{
        const records=recordsByCanvas.get(canvas.canvasId)||[];
        return {...canvas,drawRecordCount:records.length,drawRecordOwners:[...new Set(records.map(r=>r.ownerSymbol).filter(Boolean))],
          stopTextCalls:records.filter(r=>(r.method==="fillText"||r.method==="strokeText")&&/^stop\b/i.test(r.text||""))};
      });
      const visibleOwnerSymbols=visibleSparks.map(x=>x.ownerSymbol).filter(Boolean);
      const uniqueOwners=visibleOwnerSymbols.length===visibleSparks.length&&new Set(visibleOwnerSymbols).size===visibleOwnerSymbols.length;
      const drawVisible=state.visibleSparkCanvases.filter(canvas=>canvas.intersectsViewport);
      const offscreenWithoutDraw=state.visibleSparkCanvases.filter(canvas=>!canvas.intersectsViewport&&canvas.drawRecordCount===0).length;
      const recordsCorrelated=drawVisible.length>0&&drawVisible.every(canvas=>canvas.drawRecordCount>0&&canvas.drawRecordOwners.length===1&&canvas.drawRecordOwners[0]===canvas.ownerSymbol);
      const valid=state.visibleSparkCount>0&&uniqueOwners&&recordsCorrelated&&state.positiveGeometryCount===state.visibleSparkCount&&
        state.viewportIntersectingCount>0&&visibleSparks.every(x=>x.connected&&x.backing.w>0&&x.backing.h>0&&x.rect.w>0&&x.rect.h>0);
      const key=`${width}x${height}`;
      const shot=path.join(out,`${key}-setups-sparks.png`);
      await page.screenshot({path:shot,fullPage:false});
      report.viewports[key]={...state,drawObservedViewportCount:drawVisible.length,offscreenWithoutDrawCount:offscreenWithoutDraw,
        valid,screenshot:path.relative(root,shot).replace(/\\/g,"/")};
      if(!valid)report.errors.push(`${key}: visible Setup spark identity/geometry contract failed`);
      await page.close();
    }
  } catch (error) {
    report.errors.push(error&&error.stack||String(error));
  } finally {
    for(const context of contexts){try{await context.close();}catch(_){}}
    if(browser){try{await browser.close();}catch(_){}}
    report.finishedAt=new Date().toISOString();
    report.ok=report.errors.length===0&&report.consoleErrors.length===0&&report.remotes.length===0;
    fs.writeFileSync(path.join(out,"report.json"),JSON.stringify(report,null,2));
    console.log(JSON.stringify({artifactSha256,viewports:Object.keys(report.viewports),errors:report.errors,consoleErrors:report.consoleErrors,remotes:report.remotes.length,
      report:path.relative(root,path.join(out,"report.json")).replace(/\\/g,"/")},null,2));
    process.exitCode=report.ok?0:1;
  }
})();
