#!/usr/bin/env node
"use strict";

// Focused, real-control paint-family sampling for a built SatMaps artifact.
// This is diagnostic evidence, not a blanket Night contrast certification.
const fs = require("fs");
const path = require("path");
const crypto = require("crypto");
const root = path.resolve(__dirname, "..");
const [artifactArg, wave] = process.argv.slice(2);
if (!artifactArg || !wave) {
  console.error("usage: node tools/sb_night_family_probe.cjs <artifact.html> <wave>");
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
const report = { artifact: path.resolve(artifact), artifactSha256, wave, startedAt: new Date().toISOString(), states: {}, failures: [], pageErrors: [], consoleErrors: [], remoteRequests: [], limitations: [
  "Focused sampled paint evidence only; this report does not certify all visible text or all canvas pixels.",
  "Canvas text calls and correlated screenshots are recorded; pixel-level glyph/background contrast is not automatically inferred."
] };
const url = "file:///" + artifact.replace(/\\/g, "/");
let browser;
const contexts = [];
const wait = ms => new Promise(resolve => setTimeout(resolve, ms));
const stable = async page => {
  await page.waitForFunction(() => !document.querySelector("[data-satmaps-morph]"), null, { timeout: 20000 });
  await page.waitForFunction(() => [...document.querySelectorAll("#cards-map-slot .card")].some(e => { const r=e.getBoundingClientRect(); return r.width>0&&r.height>0; }), null, { timeout: 180000 });
  await wait(1000);
};
const canvasProbe = () => {
  const proto = window.CanvasRenderingContext2D && window.CanvasRenderingContext2D.prototype;
  if (!proto || proto.__familyProbe) return;
  Object.defineProperty(proto, "__familyProbe", { value: true });
  window.__familyCalls = [];
  window.__familyCanvasSeq = 0;
  for (const method of ["fillText", "strokeText"]) {
    const original = proto[method];
    proto[method] = function (...args) {
      if (window.__familyCalls.length < 30000) {
        if(!this.canvas.dataset.familyCanvasId)this.canvas.dataset.familyCanvasId=`canvas-${window.__familyCanvasSeq++}`;
        let m = null, rect = null;
        try { m=this.getTransform(); m=[m.a,m.b,m.c,m.d,m.e,m.f]; } catch (_) {}
        try { const r=this.canvas.getBoundingClientRect(); rect={x:r.x,y:r.y,w:r.width,h:r.height}; } catch (_) {}
        window.__familyCalls.push({method,surface:window.__familySurface||null,canvas:{id:this.canvas.id,probeId:this.canvas.dataset.familyCanvasId,cls:String(this.canvas.className||""),w:this.canvas.width,h:this.canvas.height,rect},text:String(args[0]).slice(0,120),x:+args[1],y:+args[2],font:this.font,paint:typeof this[method==="fillText"?"fillStyle":"strokeStyle"]==="string"?this[method==="fillText"?"fillStyle":"strokeStyle"]:"gradient/pattern",alpha:this.globalAlpha,transform:m,textAlign:this.textAlign,textBaseline:this.textBaseline,maxWidth:args[3]===undefined?null:+args[3]});
      }
      return original.apply(this,args);
    };
  }
};
async function screenshot(page, name, locator) {
  const file=path.join(out, `${name}.png`);
  if(locator) await locator.screenshot({path:file}); else await page.screenshot({path:file,fullPage:false});
  return path.relative(root,file).replace(/\\/g,"/");
}
async function openSettings(page) {
  await page.locator("#btn-open-settings").click();
  await page.waitForFunction(()=>document.getElementById("settings-dialog")?.open,null,{timeout:10000});
}
async function ensureNight(page) {
  await openSettings(page);
  const toggle=page.locator("#dr-night-edition");
  if(!(await toggle.isChecked())) {
    const ready=page.waitForFunction(()=>document.documentElement.dataset.edition==="night"&&document.querySelector("#cards-map-slot .card"),null,{timeout:180000});
    await toggle.check(); await page.locator("#dr-save").click(); await ready; await stable(page); await openSettings(page);
  }
  if(!(await page.locator("#dr-night-edition").isChecked())) throw new Error("Night did not persist through Settings Save");
  await page.keyboard.press("Escape"); await stable(page);
}
async function ensureDay(page) {
  await openSettings(page);
  const toggle=page.locator("#dr-night-edition");
  if(await toggle.isChecked()) {
   const ready=page.waitForFunction(()=>document.documentElement.dataset.edition==="day"&&document.querySelector("#cards-map-slot .card"),null,{timeout:180000});
   await toggle.uncheck(); await page.locator("#dr-save").click(); await ready; await stable(page); await openSettings(page);
  }
  if(await toggle.isChecked()) throw new Error("Day did not persist through Settings Save");
  await page.keyboard.press("Escape"); await stable(page);
}
async function route(page, view) {
  await page.evaluate(v=>{window.__familySurface=v;},view);
  const attr=view==="flow"?"bubbles":view;
  const names={today:"today",flow:"flow",rrg:"rrg",breadth:"breadth",matrix:"matrix",map:"market",radar:"setups",track:"record",health:"health"};
  const candidates=[`#satmaps-primary-nav .satmaps-primary-tabs button[data-view="${attr}"]`,`.viewmodes button[data-view="${attr}"]`,`#satmaps-primary-nav [data-screen="${names[view]}"]`,`#nav-more-menu [data-screen="${names[view]}"]`];
  for(const selector of candidates){const b=page.locator(selector+":visible");if(await b.count()){await b.first().click();await wait(1800);await page.waitForFunction(()=>!document.querySelector("[data-satmaps-morph]"),null,{timeout:20000});await wait(1000);return;}}
  const more=page.locator("#nav-more"); if(await more.isVisible().catch(()=>false)){await more.click();const b=page.locator(`#nav-more-menu [data-screen="${names[view]}"]`);if(await b.isVisible().catch(()=>false)){await b.click();await wait(1800);await page.waitForFunction(()=>!document.querySelector("[data-satmaps-morph]"),null,{timeout:20000});return;}}
  throw new Error(`no real visible route control for ${view}`);
}
async function sample(page, name, hostSelector) {
  await page.evaluate(n=>{window.__familySurface=n;},name);
  const host=page.locator(hostSelector).first();
  if(!(await host.count())) { report.failures.push(`${name}: host not found ${hostSelector}`); return; }
  const facts=await host.evaluate(el=>{
    const visible=e=>{const r=e.getBoundingClientRect(),s=getComputedStyle(e);return r.width>0&&r.height>0&&s.display!=="none"&&s.visibility!=="hidden"&&Number(s.opacity)>0;};
    const ancestors=e=>{const a=[];for(let n=e;n&&n.nodeType===1;n=n.parentElement){const s=getComputedStyle(n),r=n.getBoundingClientRect();a.push({tag:n.tagName.toLowerCase(),id:n.id,cls:String(n.className||"").slice(0,80),bg:s.backgroundColor,image:s.backgroundImage,opacity:s.opacity,rect:{x:+r.x.toFixed(1),y:+r.y.toFixed(1),w:+r.width.toFixed(1),h:+r.height.toFixed(1)}});if(n===el)break;}return a;};
    const svgTexts=[...el.querySelectorAll("svg text")].filter(visible).map(t=>{const s=getComputedStyle(t),r=t.getBoundingClientRect(),m=t.getScreenCTM();return{text:t.textContent.trim().replace(/\\s+/g," ").slice(0,100),fill:s.fill,fillOpacity:s.fillOpacity,opacity:s.opacity,stroke:s.stroke,fontSize:s.fontSize,fontFamily:s.fontFamily,screenPx:+((parseFloat(s.fontSize)||0)*(m?Math.hypot(m.a,m.b):1)).toFixed(2),rect:{x:+r.x.toFixed(1),y:+r.y.toFixed(1),w:+r.width.toFixed(1),h:+r.height.toFixed(1)},ancestors:ancestors(t),svgShapes:[...t.closest("svg").querySelectorAll("rect,path,polygon,circle,line")].filter(visible).slice(0,80).map(sh=>{const q=getComputedStyle(sh),b=sh.getBoundingClientRect();return{tag:sh.tagName.toLowerCase(),fill:q.fill,fillOpacity:q.fillOpacity,stroke:q.stroke,strokeOpacity:q.strokeOpacity,opacity:q.opacity,rect:{x:+b.x.toFixed(1),y:+b.y.toFixed(1),w:+b.width.toFixed(1),h:+b.height.toFixed(1)}};})};});
    const inputs=[...el.querySelectorAll("select,input:not([type=hidden]),textarea")].filter(visible).map(e=>{const s=getComputedStyle(e),r=e.getBoundingClientRect(),o=e.options&&e.selectedIndex>=0?e.options[e.selectedIndex]:null;return{tag:e.tagName.toLowerCase(),id:e.id,value:e.value,selectedText:o?.textContent.trim()||null,color:s.color,bg:s.backgroundColor,fontSize:s.fontSize,rect:{x:+r.x.toFixed(1),y:+r.y.toFixed(1),w:+r.width.toFixed(1),h:+r.height.toFixed(1)},ancestors:ancestors(e)};});
    return{visible:visible(el),host:{id:el.id,cls:String(el.className||"")},scroll:{windowY:scrollY,windowH:innerHeight},svgTexts,inputs,canvases:[...el.querySelectorAll("canvas")].filter(visible).map((c,i)=>{const r=c.getBoundingClientRect(),probeId=c.dataset.familyProbeId||`${el.id||el.className||"surface"}-${i}`;c.dataset.familyProbeId=probeId;return{id:c.id,probeId,canvasId:c.dataset.familyCanvasId||null,cls:String(c.className||""),backing:{w:c.width,h:c.height},rect:{x:+r.x.toFixed(1),y:+r.y.toFixed(1),w:+r.width.toFixed(1),h:+r.height.toFixed(1)}};})};
  });
  const calls=await page.evaluate(n=>(window.__familyCalls||[]).filter(c=>c.surface===n),name.split("-")[0]);
  const radarCandles=facts.canvases.filter(c=>c.cls.split(/\s+/).includes("rc-candles-cv"));
  let radarMountedCandles=null;
  if(name.startsWith("radar-")){
    const uniqueIds=new Set(radarCandles.map(c=>c.canvasId).filter(Boolean));
    const mounted=radarCandles.length>0&&uniqueIds.size===radarCandles.length&&radarCandles.every(c=>c.rect.w>0&&c.rect.h>0&&c.backing.w>0&&c.backing.h>0);
    radarMountedCandles={count:radarCandles.length,uniqueCanvasIdentities:uniqueIds.size,
      mountedNonzeroRects:mounted,items:radarCandles.map(c=>({id:c.id,canvasId:c.canvasId,backing:c.backing,rect:c.rect,
        matchedTextCalls:calls.filter(call=>call.canvas&&call.canvas.probeId===c.canvasId).length}))};
    if(!mounted) report.failures.push(`${name}: mounted .rc-candles-cv identity/rect contract failed (${radarCandles.length} canvases, ${uniqueIds.size} identities)`);
  }
  const file=await screenshot(page,name);
  const canvasShots=[];
  const chosen=facts.canvases.length>40?[...new Set([0,Math.floor(facts.canvases.length/2),facts.canvases.length-1])]:facts.canvases.map((_,i)=>i);
  for(const i of chosen){const info=facts.canvases[i],loc=page.locator(`[data-family-probe-id="${info.probeId}"]`);if(!(await loc.count()))continue;await loc.scrollIntoViewIfNeeded();await page.evaluate(()=>new Promise(r=>requestAnimationFrame(()=>requestAnimationFrame(r))));const p=path.join(out,`${name}-canvas-${String(i).padStart(3,"0")}.png`);await loc.screenshot({path:p});canvasShots.push({index:i,probeId:info.probeId,canvasId:info.canvasId,scrollY:await page.evaluate(()=>scrollY),screenshot:path.relative(root,p).replace(/\\/g,"/")});}
  report.states[name]={...facts,canvasCalls:calls,canvasScreenshots:canvasShots,screenshot:file,
    ...(radarMountedCandles?{radarMountedCandles}:{})};
}
(async()=>{
 try {
  browser=await pw.chromium.launch({headless:true});
  for(const [width,height] of [[1600,1000],[1280,800]]){
   const context=await browser.newContext({viewport:{width,height},deviceScaleFactor:1});contexts.push(context);
   const page=await context.newPage();await page.addInitScript(canvasProbe);
   page.on("pageerror",e=>report.pageErrors.push(`${width}x${height}: ${e.message}`));
   page.on("console",m=>{if(m.type()==="error")report.consoleErrors.push(`${width}x${height}: ${m.text()}`);});
   page.on("request",r=>{if(!/^(file:|data:|blob:)/.test(r.url()))report.remoteRequests.push(r.url());});
   await page.goto(url,{waitUntil:"load",timeout:180000});await stable(page);await ensureDay(page);
   await route(page,"today");await stable(page);const dayChip=page.locator("#cards-map-slot .chip").first();await page.evaluate(()=>{window.__familySurface="stock";});await dayChip.scrollIntoViewIfNeeded();await dayChip.click();
   await page.waitForFunction(()=>{const d=document.getElementById("drawer"),r=d?.getBoundingClientRect();return d?.classList.contains("open")&&r?.width>0;},null,{timeout:20000});await page.waitForFunction(()=>!document.querySelector("[data-satmaps-morph]"),null,{timeout:20000});await wait(600);
   await sample(page,`stock-day-${width}`,"#drawer");await page.keyboard.press("Escape");await stable(page);await ensureNight(page);
   await route(page,"matrix");await sample(page,`matrix-${width}`,"#matrixwrap");
   await route(page,"today");await stable(page);
   const card=page.locator("#cards-map-slot .card .cardhead .row1").first();await page.evaluate(()=>{window.__familySurface="theme";});await card.scrollIntoViewIfNeeded();await card.click();
   await page.waitForFunction(()=>{const d=document.getElementById("theme-drawer"),r=d?.getBoundingClientRect();return d&&!d.hidden&&d.classList.contains("open")&&r?.width>0;},null,{timeout:20000});
   await page.waitForFunction(()=>!document.querySelector("[data-satmaps-morph]"),null,{timeout:20000});await wait(700);
   await sample(page,`theme-${width}`,"#theme-drawer");
   // Scroll each measured SVG label into view and retain a correlated crop and exact state.
   const svgRows=page.locator("#theme-drawer svg text");
   const svgCount=await svgRows.count();
   for(let i=0;i<Math.min(svgCount,8);i++){
    const textLoc=page.locator("#theme-drawer svg text").nth(i);await textLoc.scrollIntoViewIfNeeded();await page.evaluate(()=>new Promise(r=>requestAnimationFrame(()=>requestAnimationFrame(r))));
    const detail=await textLoc.evaluate(e=>{const s=getComputedStyle(e),r=e.getBoundingClientRect(),m=e.getScreenCTM();return{text:e.textContent.trim(),fill:s.fill,fillOpacity:s.fillOpacity,opacity:s.opacity,font:s.fontSize,screenPx:(parseFloat(s.fontSize)||0)*(m?Math.hypot(m.a,m.b):1),rect:{x:r.x,y:r.y,w:r.width,h:r.height},ancestor:[e,e.parentElement,e.closest("svg")].filter(Boolean).map(n=>{const q=getComputedStyle(n);return{tag:n.tagName,id:n.id,cls:String(n.className?.baseVal||n.className||""),bg:q.backgroundColor,fill:q.fill,opacity:q.opacity}})};});
    const p=path.join(out,`${width}x${height}-theme-svg-${String(i+1).padStart(2,"0")}.png`);await page.screenshot({path:p,fullPage:false});report.states[`theme-svg-${width}-${i+1}`]={...detail,screenshot:path.relative(root,p).replace(/\\/g,"/")};
   }
   await page.keyboard.press("Escape");await route(page,"breadth");await sample(page,`breadth-${width}`,"#breadthwrap");
   await route(page,"flow");await sample(page,`flow-${width}`,"#bubblewrap");
   await route(page,"rrg");await sample(page,`rrg-${width}`,"#rrgwrap");
   await route(page,"map");await sample(page,`map-${width}`,"#map");
   await route(page,"radar");await sample(page,`radar-${width}`,"#radarwrap");
   await route(page,"track");await sample(page,`track-${width}`,"#trackwrap");
   await route(page,"health");await sample(page,`health-${width}`,"#datahealthwrap");
   await route(page,"today");await stable(page);const chip=page.locator("#cards-map-slot .chip").first();await page.evaluate(()=>{window.__familySurface="stock";});await chip.scrollIntoViewIfNeeded();await chip.click();
   await page.waitForFunction(()=>{const d=document.getElementById("drawer"),r=d?.getBoundingClientRect();return d?.classList.contains("open")&&r?.width>0;},null,{timeout:20000});await page.waitForFunction(()=>!document.querySelector("[data-satmaps-morph]"),null,{timeout:20000});await wait(600);
   await sample(page,`stock-${width}`,"#drawer");await page.close();
  }
 }catch(e){report.failures.push(e?.stack||String(e));}
 finally{for(const c of contexts){try{await c.close();}catch(_){}}if(browser){try{await browser.close();}catch(_){}}
  report.finishedAt=new Date().toISOString();report.passed=report.failures.length===0&&!report.pageErrors.length&&!report.consoleErrors.length&&!report.remoteRequests.length;
  fs.writeFileSync(path.join(out,"report.json"),JSON.stringify(report,null,2));console.log(JSON.stringify({artifactSha256,states:Object.keys(report.states),failures:report.failures,consoleErrors:report.consoleErrors.length,pageErrors:report.pageErrors.length,remoteRequests:report.remoteRequests.length,report:path.relative(root,path.join(out,"report.json")).replace(/\\/g,"/")},null,2));process.exitCode=report.passed?0:1;
 }
})();
