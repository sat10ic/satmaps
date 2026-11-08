#!/usr/bin/env node
"use strict";

// Real-control Night edition check. Every screenshot is tied to the explicit
// artifact SHA; missing routes/states, browser errors, remotes, or zero text nodes fail.
const fs = require("fs");
const path = require("path");
const crypto = require("crypto");
const vm = require("vm");
const REPO = path.resolve(__dirname, "..");
const argv = process.argv.slice(2);
const artifactArg = argv[0], wave = argv[1];
if (!artifactArg || !wave) {
  console.error("usage: node tools/sb_night_edition_check.cjs <artifact.html> <wave> [--sync-css]");
  process.exit(2);
}
const artifact = path.isAbsolute(artifactArg) ? artifactArg : path.join(REPO, artifactArg);
const sha = crypto.createHash("sha256").update(fs.readFileSync(artifact)).digest("hex").toUpperCase();
const viewports = [[1600, 1000], [1280, 800]];
const outRoot = path.join(REPO, "views", "audit", wave, "night-edition");
const syncCss = argv.includes("--sync-css");
let captureArtifact = artifact;
let captureSha = sha;
if (syncCss) {
  const html = fs.readFileSync(artifact, "utf8");
  const start = html.indexOf("<style>"), end = start < 0 ? -1 : html.indexOf("</style>", start);
  if (start < 0 || end < 0) { console.error("--sync-css: artifact has no inline style block"); process.exit(2); }
  const css = fs.readFileSync(path.join(REPO, "ui", "css", "app.css"), "utf8")
    + "\n/* ---- hero.css ---- */\n" + fs.readFileSync(path.join(REPO, "ui", "css", "hero.css"), "utf8");
  const synced = html.slice(0, start + "<style>".length) + css + html.slice(end);
  captureArtifact = path.join(REPO, ".sb_synccss", wave, path.basename(artifact));
  if (fs.existsSync(captureArtifact)) { console.error("--sync-css refuses to overwrite an existing capture artifact: " + captureArtifact); process.exit(2); }
  fs.mkdirSync(path.dirname(captureArtifact), { recursive: true });
  fs.writeFileSync(captureArtifact, synced);
  captureSha = crypto.createHash("sha256").update(synced).digest("hex").toUpperCase();
}
const candidates = [path.join(REPO, "..", "unidesk_terminal", "node_modules", "playwright"), path.join(REPO, "node_modules", "playwright"), "playwright"];
(process.env.NODE_PATH || "").split(path.delimiter).filter(Boolean).forEach((p) => candidates.push(path.join(p, "playwright")));
let pw;
for (const p of candidates) { try { pw = require(p); break; } catch (_) {} }
if (!pw) { console.error("playwright not found"); process.exit(2); }

const report = { artifact: path.resolve(captureArtifact), artifactSha256: captureSha,
  sourceArtifact: path.resolve(artifact), sourceArtifactSha256: sha, cssSynced: syncCss, wave, startedAt: new Date().toISOString(),
  states: {}, failures: [], consoleErrors: [], pageErrors: [], remoteRequests: [], limitations: [
    "Canvas glyphs and input-value text are not enumerated by the DOM contrast census; screenshots are included for manual paint review.",
    "Browser text contrast is a DOM/SVG sample, not an accessibility certification."
  ] };
const fail = (s) => report.failures.push(s);
const url = "file:///" + captureArtifact.replace(/\\/g, "/");
let browser = null;
const contexts = [];

function alphaOver(f, b) {
  const alpha = f[3] + b[3] * (1 - f[3]);
  if (!alpha) return [0, 0, 0, 0];
  return [0, 1, 2].map(i => (f[i] * f[3] + b[i] * b[3] * (1 - f[3])) / alpha).concat(alpha);
}
function parseCssColor(s) {
  const value = String(s || "").trim();
  const srgb = value.match(/^color\(\s*srgb\s+([\d.]+)\s+([\d.]+)\s+([\d.]+)(?:\s*\/\s*([\d.]+))?\s*\)$/i);
  if (srgb) {
    const channels = [+srgb[1], +srgb[2], +srgb[3]];
    if (channels.some((channel) => !Number.isFinite(channel) || channel < 0 || channel > 1)) return null;
    return channels.map((channel) => channel * 255).concat(srgb[4] === undefined ? 1 : +srgb[4]);
  }
  const rgb = value.match(/^rgba?\(\s*([\d.]+)[,\s]+([\d.]+)[,\s]+([\d.]+)(?:\s*[,/]\s*([\d.]+))?\s*\)$/i);
  return rgb ? [+rgb[1], +rgb[2], +rgb[3], rgb[4] === undefined ? 1 : +rgb[4]] : null;
}
function canvasTextAuditBootstrap() {
  const proto = window.CanvasRenderingContext2D && window.CanvasRenderingContext2D.prototype;
  if (!proto || proto.__nightTextAuditInstalled) return;
  Object.defineProperty(proto, "__nightTextAuditInstalled", { value: true });
  window.__nightCanvasTextAudit = [];
  window.__nightCanvasTextAuditDropped = 0;
  for (const method of ["fillText", "strokeText"]) {
    const original = proto[method];
    if (typeof original !== "function") continue;
    proto[method] = function (...args) {
      const calls = window.__nightCanvasTextAudit;
      if (calls.length < 12000) {
        const canvas = this.canvas;
        const rect = canvas && canvas.getBoundingClientRect ? canvas.getBoundingClientRect() : null;
        let transform = null, metrics = null;
        try { const m=this.getTransform(); transform=[m.a,m.b,m.c,m.d,m.e,m.f].map(Number); } catch (_) {}
        try { const m=this.measureText(String(args[0])); metrics={width:m.width,ascent:m.actualBoundingBoxAscent,
          descent:m.actualBoundingBoxDescent,left:m.actualBoundingBoxLeft,right:m.actualBoundingBoxRight}; } catch (_) {}
        const style=method==="fillText"?this.fillStyle:this.strokeStyle;
        calls.push({method,surface:window.__nightAuditSurface||null,
          canvas:{id:canvas&&canvas.id||"",className:String(canvas&&canvas.className||""),
            auditKey:canvas&&canvas.dataset&&canvas.dataset.nightAuditCanvas||null,
            backing:{width:canvas&&canvas.width||0,height:canvas&&canvas.height||0},
            css:rect?{x:+rect.x.toFixed(1),y:+rect.y.toFixed(1),width:+rect.width.toFixed(1),height:+rect.height.toFixed(1)}:null},
          text:String(args[0]).slice(0,160),x:Number(args[1]),y:Number(args[2]),maxWidth:args[3]===undefined?null:Number(args[3]),
          font:this.font,textAlign:this.textAlign,textBaseline:this.textBaseline,direction:this.direction,
          paintStyle:typeof style==="string"?style:Object.prototype.toString.call(style),globalAlpha:Number(this.globalAlpha),
          lineWidth:method==="strokeText"?Number(this.lineWidth):null,transform,metrics});
      } else window.__nightCanvasTextAuditDropped++;
      return original.apply(this,args);
    };
  }
}
function summarizeCanvasTextCalls(calls) {
  const groups=new Map();
  for(const call of calls){
    const key=JSON.stringify([call.method,call.canvas.auditKey,call.canvas.id,call.canvas.className,
      call.canvas.backing,call.canvas.css&&[call.canvas.css.width,call.canvas.css.height],call.text,call.font,
      call.paintStyle,call.globalAlpha,call.lineWidth,call.transform,call.textAlign,call.textBaseline,
      call.direction,call.maxWidth]);
    const old=groups.get(key);
    if(old){
      old.count++;
      old.positionRange.xMin=Math.min(old.positionRange.xMin,call.x);old.positionRange.xMax=Math.max(old.positionRange.xMax,call.x);
      old.positionRange.yMin=Math.min(old.positionRange.yMin,call.y);old.positionRange.yMax=Math.max(old.positionRange.yMax,call.y);
      if(call.canvas.css){old.positionRange.cssXMin=Math.min(old.positionRange.cssXMin,call.canvas.css.x);old.positionRange.cssXMax=Math.max(old.positionRange.cssXMax,call.canvas.css.x);
        old.positionRange.cssYMin=Math.min(old.positionRange.cssYMin,call.canvas.css.y);old.positionRange.cssYMax=Math.max(old.positionRange.cssYMax,call.canvas.css.y);}
    } else groups.set(key,{method:call.method,canvas:call.canvas,text:call.text,font:call.font,paintStyle:call.paintStyle,
      globalAlpha:call.globalAlpha,lineWidth:call.lineWidth,transform:call.transform,textAlign:call.textAlign,
      textBaseline:call.textBaseline,direction:call.direction,maxWidth:call.maxWidth,metrics:call.metrics,count:1,
      positionRange:{xMin:call.x,xMax:call.x,yMin:call.y,yMax:call.y,
        cssXMin:call.canvas.css?call.canvas.css.x:null,cssXMax:call.canvas.css?call.canvas.css.x:null,
        cssYMin:call.canvas.css?call.canvas.css.y:null,cssYMax:call.canvas.css?call.canvas.css.y:null}});
  }
  return [...groups.values()];
}
function canvasCallsForState(calls, start, surfaceName) {
  const stateCalls = calls.slice(start);
  return { calls: stateCalls, observedCalls: stateCalls.length, label:surfaceName, contracts: summarizeCanvasTextCalls(stateCalls) };
}
function canvasAuditFixture() {
  class Context {
    constructor(){this.canvas={id:"fixture",className:"plot",width:200,height:100,dataset:{},getBoundingClientRect:()=>({x:0,y:0,width:100,height:50})};
      this.fillStyle="#121212";this.strokeStyle="#fff";this.globalAlpha=.8;this.font="12px mono";this.textAlign="left";this.textBaseline="alphabetic";this.direction="ltr";this.lineWidth=2;this.calls=[];}
    getTransform(){return{a:2,b:0,c:0,d:2,e:0,f:0};}
    measureText(text){return{width:text.length*6,actualBoundingBoxAscent:9,actualBoundingBoxDescent:2,actualBoundingBoxLeft:0,actualBoundingBoxRight:text.length*6};}
    fillText(...args){this.calls.push(["fill",...args]);return"fill-result";}
    strokeText(...args){this.calls.push(["stroke",...args]);return"stroke-result";}
  }
  const win={CanvasRenderingContext2D:Context,__nightAuditSurface:"fixture-route"};
  vm.runInNewContext(`(${canvasTextAuditBootstrap.toString()})()`,{window:win,Object,Number,String});
  const ctx=new Context(),fill=ctx.fillText("Axis",4,8),stroke=ctx.strokeText("Tick",10,12),calls=win.__nightCanvasTextAudit;
  return calls.length===2&&fill==="fill-result"&&stroke==="stroke-result"&&ctx.calls.length===2&&
    calls[0].paintStyle==="#121212"&&calls[0].globalAlpha===.8&&calls[0].transform[0]===2&&
    calls[0].canvas.backing.width===200&&calls[0].canvas.css.width===100&&calls[1].method==="strokeText";
}
function canvasStateHandoffFixture() {
  const captured=[
    {surface:"route-flow",method:"fillText",text:"Flow axis",canvas:{id:"flow-canvas",className:"",backing:{width:320,height:180}},font:"12px mono",paintStyle:"#121212",globalAlpha:1,transform:[1,0,0,1,0,0]},
    {surface:"route-flow",method:"strokeText",text:"Flow tick",canvas:{id:"flow-canvas",className:"",backing:{width:320,height:180}},font:"12px mono",paintStyle:"#fff",globalAlpha:1,transform:[1,0,0,1,0,0]},
    {surface:"route-breadth",method:"fillText",text:"Breadth value",canvas:{id:"breadth-canvas",className:"",backing:{width:320,height:180}},font:"12px mono",paintStyle:"#121212",globalAlpha:1,transform:[1,0,0,1,0,0]}
  ];
  const flow=canvasCallsForState(captured.slice(0,2),0,"route-flow");
  const breadth=canvasCallsForState(captured.slice(2),0,"route-breadth");
  return flow.observedCalls===2&&flow.contracts.length===2&&flow.label==="route-flow"&&flow.calls.every(c=>c.surface==="route-flow")&&
    breadth.observedCalls===1&&breadth.contracts.length===1&&breadth.label==="route-breadth"&&breadth.calls[0].text==="Breadth value";
}
function canvasContractGroupingFixture() {
  const base={method:"fillText",canvas:{id:"plot",className:"",auditKey:"plot-a",backing:{width:200,height:100},css:{x:0,y:0,width:100,height:50}},
    text:"axis",x:4,y:8,maxWidth:null,font:"11px mono",textAlign:"left",textBaseline:"alphabetic",direction:"ltr",
    paintStyle:"#121212",globalAlpha:1,lineWidth:null,transform:[1,0,0,1,0,0],metrics:{width:20,ascent:8,descent:2}};
  const calls=[base,{...base,x:12,y:18},{...base,canvas:{...base.canvas,css:{...base.canvas.css,width:80}}},{...base,textAlign:"right"}];
  const groups=summarizeCanvasTextCalls(calls);
  const repeated=groups.find(g=>g.count===2);
  return groups.length===3&&!!repeated&&repeated.positionRange.xMin===4&&repeated.positionRange.xMax===12&&
    repeated.positionRange.yMin===8&&repeated.positionRange.yMax===18&&groups.some(g=>g.canvas.css.width===80)&&groups.some(g=>g.textAlign==="right");
}
const canvasAuditPass=canvasAuditFixture();
report.canvasAuditFixture={pass:canvasAuditPass,delegatesOriginalDrawCalls:true,capturesPaintTransformAndDimensions:true};
if(!canvasAuditPass)report.failures.push("canvas text audit fixture failed");
const canvasStateHandoffPass=canvasStateHandoffFixture();
report.canvasStateHandoffFixture={pass:canvasStateHandoffPass,requiresVisibleSurfaceCallsInStateReport:true};
if(!canvasStateHandoffPass)report.failures.push("canvas text calls did not survive capture-to-state handoff fixture");
const canvasContractGroupingPass=canvasContractGroupingFixture();
report.canvasContractGroupingFixture={pass:canvasContractGroupingPass,keysIncludeCssGeometryAndAlignment:true};
if(!canvasContractGroupingPass)report.failures.push("canvas paint-contract grouping merged distinct geometry/alignment fixtures");
function flattenText(fg, bg, groups) {
  const over = (f, b) => {
    const alpha = f[3] + b[3] * (1 - f[3]);
    if (!alpha) return [0, 0, 0, 0];
    return [0, 1, 2].map(i => (f[i] * f[3] + b[i] * b[3] * (1 - f[3])) / alpha).concat(alpha);
  };
  let finalFg = over(fg, bg), finalBg = bg;
  for (let i = groups.length - 1; i >= 0; i--) {
    const { opacity, backdrop } = groups[i];
    finalFg = over([finalFg[0], finalFg[1], finalFg[2], finalFg[3] * opacity], backdrop);
    finalBg = over([finalBg[0], finalBg[1], finalBg[2], finalBg[3] * opacity], backdrop);
  }
  return { foreground: finalFg, background: finalBg };
}
function linearLuminance(c) { const f=x=>{x/=255;return x<=0.04045?x/12.92:((x+0.055)/1.055)**2.4;}; return .2126*f(c[0])+.7152*f(c[1])+.0722*f(c[2]); }
const groupFixture = flattenText([255,255,255,1],[0,0,0,1],[{opacity:.5,backdrop:[255,255,255,1]}]);
const groupRatio=(Math.max(linearLuminance(groupFixture.foreground),linearLuminance(groupFixture.background))+.05)/(Math.min(linearLuminance(groupFixture.foreground),linearLuminance(groupFixture.background))+.05);
const compositingFixture = alphaOver([255, 0, 0, 0.5], alphaOver([0, 0, 0, 0.5], [255, 255, 255, 1]));
const srgbFixtureForeground=parseCssColor("color(srgb .0705882 .0705882 .0705882 / .76)");
const srgbFixtureBackground=parseCssColor("rgb(244, 241, 234)");
const srgbFixtureComposite=srgbFixtureForeground&&srgbFixtureBackground?alphaOver(srgbFixtureForeground,srgbFixtureBackground):null;
const srgbFixtureRatio=srgbFixtureComposite?(Math.max(linearLuminance(srgbFixtureComposite),linearLuminance(srgbFixtureBackground))+.05)/(Math.min(linearLuminance(srgbFixtureComposite),linearLuminance(srgbFixtureBackground))+.05):null;
const compositingPass = compositingFixture.every((value, index) => Math.abs(value - [191.25, 63.75, 63.75, 1][index]) < 1e-8) && Math.abs(groupRatio - 3.976653024912438) < 1e-9 && !!srgbFixtureComposite && srgbFixtureRatio >= 4.5 && Math.abs(srgbFixtureRatio-8.165249857927607)<0.001 && parseCssColor("color(display-p3 1 0 0)")===null;
report.compositingFixture = { pass: compositingPass, nestedAlpha: compositingFixture, groupOpacityContrast: groupRatio, expectedGroupOpacityContrast: 3.976653024912438,
  normalizedSrgbAlpha: { parsedForeground: srgbFixtureForeground, background: srgbFixtureBackground, composite: srgbFixtureComposite, contrast: srgbFixtureRatio, expectedContrast: 8.165249857927607 }, unsupportedColorSpaceRemainsUnparsed: parseCssColor("color(display-p3 1 0 0)")===null };
if (!compositingPass) report.failures.push("alpha compositing fixture failed");
if (argv.includes("--self-test")) {
  console.log(JSON.stringify({ compositingFixture: report.compositingFixture, canvasAuditFixture:report.canvasAuditFixture,
    canvasStateHandoffFixture:report.canvasStateHandoffFixture,canvasContractGroupingFixture:report.canvasContractGroupingFixture,
    pass: compositingPass&&canvasAuditPass&&canvasStateHandoffPass&&canvasContractGroupingPass }, null, 2));
  process.exit(compositingPass&&canvasAuditPass&&canvasStateHandoffPass&&canvasContractGroupingPass ? 0 : 1);
}

async function visible(locator) {
  return locator.count().then(async (n) => n > 0 && locator.first().isVisible().catch(() => false));
}
async function settle(page) {
  await page.waitForFunction(() => {
    const cards = [...document.querySelectorAll("#cards-map-slot .card")];
    return cards.some((e) => { const r=e.getBoundingClientRect(); return r.width>0 && r.height>0 && getComputedStyle(e).visibility!=="hidden"; });
  }, null, { timeout: 180000 });
  await page.waitForTimeout(900);
}
async function screenshot(page, vp, name) {
  const width = Array.isArray(vp) ? vp[0] : vp.width;
  const height = Array.isArray(vp) ? vp[1] : vp.height;
  const dir = path.join(outRoot, `${width}x${height}`);
  fs.mkdirSync(dir, { recursive: true });
  const p = path.join(dir, name + ".png");
  await page.screenshot({ path: p, fullPage: false });
  return path.relative(REPO, p).replace(/\\/g, "/");
}
async function settleDrawer(page, id) {
  await page.waitForFunction((drawerId) => {
    const d=document.getElementById(drawerId), r=d&&d.getBoundingClientRect();
    if(!d||d.hidden||!d.classList.contains("open")||!r||r.width<=0||r.height<=0||document.querySelector("[data-satmaps-morph]")) return false;
    const box=[r.x,r.y,r.width,r.height].map(v=>Math.round(v*10)/10).join(":");
    const prev=window.__nightStableDrawer||{};
    const count=prev.id===drawerId&&prev.box===box?(prev.count||0)+1:0;
    window.__nightStableDrawer={id:drawerId,box,count};
    return count>=2;
  },id,{timeout:20000});
  await page.waitForTimeout(750);
  await page.evaluate(()=>new Promise(resolve=>requestAnimationFrame(()=>requestAnimationFrame(resolve))));
}
async function expandDetails(page, hostSelector) {
  await page.evaluate((host) => { window.__nightAuditSurface = host.includes("theme-drawer") ? "theme-drawer-details" : "stock-drawer-details"; }, hostSelector);
  const selector=`${hostSelector} details`,details=page.locator(selector),opened=[];
  for(let i=0;i<await details.count();i++){
    const item=details.nth(i),summary=item.locator("summary").first();
    if(!(await summary.count())||!(await summary.isVisible().catch(()=>false))){opened.push({index:i,opened:false,reason:"no visible native summary"});continue;}
    let isOpen=await item.evaluate(el=>el.open);
    if(!isOpen){await summary.click();await page.waitForFunction(({selector,index})=>document.querySelectorAll(selector)[index]?.open,{selector,index:i},{timeout:10000});isOpen=true;}
    await page.waitForTimeout(200);
    await page.evaluate(()=>new Promise(resolve=>requestAnimationFrame(()=>requestAnimationFrame(resolve))));
    opened.push({index:i,summary:(await summary.innerText()).trim(),opened:isOpen});
  }
  return opened;
}
async function census(page, name) {
  await page.evaluate((surface) => { window.__nightAuditSurface = surface; }, name);
  // Retain calls painted during route transitions since the preceding census.
  // Reading the current length here discarded precisely those paint calls.
  const canvasTextStart = page.__nightCanvasCursor || 0;
  const data = await page.evaluate(({ overSource, flattenSource, parseSource, surfaceName }) => {
    const parse = eval("(" + parseSource + ")");
    const over = eval("(" + overSource + ")");
    const flatten = eval("(" + flattenSource + ")");
    const lum = (c) => { const f=(x)=>{x/=255;return x<=0.04045?x/12.92:((x+0.055)/1.055)**2.4;}; return .2126*f(c[0])+.7152*f(c[1])+.0722*f(c[2]); };
    const ratio = (a,b) => {const x=lum(a),y=lum(b);return (Math.max(x,y)+.05)/(Math.min(x,y)+.05);};
    const closedDisclosure=(el)=>{for(let n=el;n&&n.nodeType===1;n=n.parentElement){if(n.tagName==="DETAILS"&&!n.open&&el!==n&&!el.matches("summary"))return n;}return null;};
    const renderable=(el)=>{if(!el.getClientRects().length||closedDisclosure(el))return false;for(let n=el;n&&n.nodeType===1;n=n.parentElement){const s=getComputedStyle(n);if(s.display==="none"||s.visibility==="hidden"||Number(s.opacity)===0)return false;}return true;};
    const surfaces=[...document.querySelectorAll('[role="dialog"][aria-modal="true"],dialog[open],#settings-dialog[open],.theme-drawer.open:not([hidden]),#drawer.open:not([hidden])')];
    const modal=surfaces.find(el=>renderable(el)&&!el.hidden&&(el.tagName.toLowerCase()==="dialog"||el.open||el.getAttribute("aria-modal")==="true"||el.classList.contains("open")))||null;
    const nonvisualAccessibleText=[];
    const collapsedDisclosureText=[...document.querySelectorAll("details:not([open])")].filter(renderable).map(el=>({summary:el.querySelector("summary")?.textContent.trim()||"",text:el.textContent.trim().replace(/\s+/g," ").slice(0,120),reason:"native details disclosure is collapsed; content is not painted until activation"}));
    const candidates=[...document.querySelectorAll("body *")].filter(el=>renderable(el)&&[...el.childNodes].some(n=>n.nodeType===3&&n.textContent.trim()));
    const paintCandidates=candidates.filter(el=>{
      const knownNonvisual=el.matches(".explain-def")||!!el.closest(".explain-defs")||(el.matches(".skip-link")&&!el.matches(":focus"));
      if(knownNonvisual){nonvisualAccessibleText.push({tag:el.tagName.toLowerCase(),cls:String(el.className||"").slice(0,48),text:el.textContent.trim().replace(/\s+/g," ").slice(0,80),reason:el.matches(".skip-link")?"keyboard-focus-only skip link":"off-canvas aria-describedby definition"});return false;}
      return true;
    });
    const elems=paintCandidates.filter(el=>!modal||modal.contains(el));
    const rows=[], unresolved=[],offscreenUnmeasured=[],scrollRegions=new Set(),svgPaintTargets=[],svgPaintKeys=new Map(),svgPaintTargetByRoot=new Map();
    const originalScroll={x:window.scrollX,y:window.scrollY};
    const scrollables=[...document.querySelectorAll("body,body *")].filter(el=>{
      const s=getComputedStyle(el);return /(auto|scroll|overlay)/.test(s.overflowY)&&el.scrollHeight>el.clientHeight+2;
    }).map((el,index)=>{el.dataset.nightScrollAudit=String(index);return{el,top:el.scrollTop,left:el.scrollLeft,index};});
    const backgroundFor=(el,fg)=>{
      const chain=[];for(let n=el;n&&n.nodeType===1;n=n.parentElement)chain.push(n);chain.reverse();
      let bg=[255,255,255,1],hasImage=false;const groups=[],layers=[];
      for(const n of chain){const s=getComputedStyle(n),opacity=Number(s.opacity),c=parse(s.backgroundColor);layers.push({tag:n.tagName.toLowerCase(),id:n.id,cls:String(n.className||"").slice(0,48),background:s.backgroundColor,opacity,backgroundImage:s.backgroundImage});if(opacity<1){groups.push({opacity,backdrop:bg});bg=[0,0,0,0];}if(c&&c[3]>0)bg=over(c,bg);if(s.backgroundImage!=="none")hasImage=true;}
      const composite=fg?flatten(fg,bg,groups):null;
      return {bg:composite?composite.background:bg,fg:composite?composite.foreground:fg,hasImage,groups,layers,ratio:fg?ratio(composite.foreground,composite.background):null};
    };
    let textAuditIndex=0;
    for(const el of elems){
      const auditKey=surfaceName+"-"+(textAuditIndex++);
      el.dataset.nightTextAudit=auditKey;
      const initialRect=el.getBoundingClientRect();
      const initiallyOffscreen=initialRect.bottom<=0||initialRect.right<=0||initialRect.top>=innerHeight||initialRect.left>=innerWidth;
      if(initiallyOffscreen)el.scrollIntoView({block:"center",inline:"nearest",behavior:"instant"});
      const rect=el.getBoundingClientRect(),offscreen=rect.bottom<=0||rect.right<=0||rect.top>=innerHeight||rect.left>=innerWidth;
      if(offscreen){offscreenUnmeasured.push({auditKey,tag:el.tagName.toLowerCase(),cls:String(el.className||"").slice(0,48),text:el.textContent.trim().replace(/\s+/g," ").slice(0,60),rect:{x:rect.x,y:rect.y,w:rect.width,h:rect.height}});continue;}
      if(initiallyOffscreen){
        const scroller=scrollables.map(item=>item.el).find(candidate=>candidate!==document.body&&candidate!==document.documentElement&&candidate.contains(el));
        const regionName=scroller?.id||String(scroller?.className||"").slice(0,48)||"document";
        const regionTop=scroller?scroller.scrollTop:window.scrollY,regionHeight=scroller?scroller.clientHeight:innerHeight;
        scrollRegions.add(String(regionName)+":"+Math.floor(Math.max(0,regionTop)/Math.max(1,regionHeight)));
      }
      const cs=getComputedStyle(el), svg=el.namespaceURI==="http://www.w3.org/2000/svg";
      const foreground=svg ? cs.fill : cs.color;
      const fg=parse(foreground); if(!fg) { unresolved.push({auditKey,reason:"unparsed foreground",tag:el.tagName.toLowerCase(),cls:String(el.className||"").slice(0,48),text:el.textContent.trim().replace(/\s+/g," ").slice(0,60),foreground,color:cs.color,fill:cs.fill,fillOpacity:cs.fillOpacity,opacity:cs.opacity,fontSize:cs.fontSize,rect:{x:+rect.x.toFixed(1),y:+rect.y.toFixed(1),w:+rect.width.toFixed(1),h:+rect.height.toFixed(1)},offscreen:false}); continue; }
      const paint=backgroundFor(el,fg),bg=paint.bg;
      if(paint.hasImage||svg){
        const svgRoot=svg?el.closest("svg"):null;
        let svgAuditKey=null;
        let svgTarget=null;
        if(svgRoot){
          svgAuditKey=svgPaintKeys.get(svgRoot);
          if(!svgAuditKey){svgAuditKey=surfaceName+"-svg-"+svgPaintKeys.size;svgPaintKeys.set(svgRoot,svgAuditKey);svgRoot.dataset.nightSvgAudit=svgAuditKey;svgTarget={key:svgAuditKey,tag:el.tagName.toLowerCase(),samples:[]};svgPaintTargetByRoot.set(svgRoot,svgTarget);svgPaintTargets.push(svgTarget);}
          else svgTarget=svgPaintTargetByRoot.get(svgRoot);
          if(svgTarget)svgTarget.samples.push({auditKey,text:el.textContent.trim().replace(/\s+/g," ").slice(0,60),scrollX,scrollY,rect:{x:+rect.x.toFixed(1),y:+rect.y.toFixed(1),w:+rect.width.toFixed(1),h:+rect.height.toFixed(1)}});
        }
        unresolved.push({auditKey,svgAuditKey,reason:paint.hasImage?"background image compositing":"SVG foreground/background paint",tag:el.tagName.toLowerCase(),text:el.textContent.trim().replace(/\s+/g," ").slice(0,60),rect:{x:+rect.x.toFixed(1),y:+rect.y.toFixed(1),w:+rect.width.toFixed(1),h:+rect.height.toFixed(1)},offscreen:false});continue;
      }
      rows.push({auditKey,text:el.textContent.trim().replace(/\s+/g," ").slice(0,72),tag:el.tagName.toLowerCase(),cls:String(el.className||"").slice(0,48),fg:cs.color,bg:cs.backgroundColor,compositedBackground:paint.bg,backgroundLayers:paint.layers,opacityGroups:paint.groups.length,ratio:+paint.ratio.toFixed(3),offscreen:false,initiallyOffscreen,rect:{x:+rect.x.toFixed(1),y:+rect.y.toFixed(1),w:+rect.width.toFixed(1),h:+rect.height.toFixed(1)},backgroundImage:paint.hasImage});
    }
    const valueElements=[...document.querySelectorAll("input:not([type=hidden]),textarea,select")].filter(e=>renderable(e)&&(!modal||modal.contains(e)));
    const values=valueElements.map(e=>{
      const r=e.getBoundingClientRect(),initiallyOffscreen=r.bottom<=0||r.right<=0||r.top>=innerHeight||r.left>=innerWidth;
      if(initiallyOffscreen)e.scrollIntoView({block:"center",inline:"nearest",behavior:"instant"});
      const finalRect=e.getBoundingClientRect();
      const s=getComputedStyle(e),p=getComputedStyle(e,"::placeholder"),fg=parse(s.color),ph=parse(p.color),paint=backgroundFor(e,fg),placeholderPaint=backgroundFor(e,ph);
      return{tag:e.tagName.toLowerCase(),id:e.id,value:(e.value||e.placeholder||"").slice(0,80),color:s.color,placeholderColor:p.color,background:s.backgroundColor,ratio:paint.ratio===null?null:+paint.ratio.toFixed(3),placeholderRatio:placeholderPaint.ratio===null?null:+placeholderPaint.ratio.toFixed(3),offscreen:finalRect.bottom<=0||finalRect.right<=0||finalRect.top>=innerHeight||finalRect.left>=innerWidth,initiallyOffscreen,unresolved:paint.groups.length>0||paint.hasImage||placeholderPaint.groups.length>0||placeholderPaint.hasImage};
    });
    const generatedText=[], generatedPaints=[], unresolvedGenerated=[];
    for(const el of (modal?modal.querySelectorAll("*"):document.querySelectorAll("body *"))) if(renderable(el)&&(!modal||modal.contains(el))) for(const pseudo of ["::before","::after"]){
      const firstRect=el.getBoundingClientRect(),initiallyOffscreen=firstRect.bottom<=0||firstRect.right<=0||firstRect.top>=innerHeight||firstRect.left>=innerWidth;
      if(initiallyOffscreen)el.scrollIntoView({block:"center",inline:"nearest",behavior:"instant"});
      const c=getComputedStyle(el,pseudo).content;
      if(c&&c!=="none"&&c!=="normal"&&c!=="\"\"") {
        const ps=getComputedStyle(el,pseudo), txt=c.replace(/^['\"]|['\"]$/g,"");
        const iconOnly=/^[\p{S}\p{P}\s]+$/u.test(txt), fg=parse(ps.color), er=el.getBoundingClientRect();
        const paint=backgroundFor(el,fg),pseudoBg=parse(ps.backgroundColor);
        const bg=pseudoBg&&pseudoBg[3]>0?over(pseudoBg,paint.bg):paint.bg;
        const groupOpacity=paint.groups.length>0||Number(ps.opacity)<1,hasImage=paint.hasImage||ps.backgroundImage!=="none";
        const ratioValue=fg?ratio(over(fg,bg),bg):null;
        const item={tag:el.tagName.toLowerCase(),id:el.id,pseudo,content:txt.slice(0,80),ariaHidden:!!el.closest('[aria-hidden="true"]'),iconOnly,fg:ps.color,background:ps.backgroundColor,compositedBackground:bg,ratio:ratioValue===null?null:+ratioValue.toFixed(3),offscreen:er.bottom<=0||er.right<=0||er.top>=innerHeight||er.left>=innerWidth,initiallyOffscreen,compositingUnresolved:groupOpacity||hasImage};
        generatedText.push(item);
        if(groupOpacity||hasImage||!fg)unresolvedGenerated.push(item);
        else if(iconOnly)generatedPaints.push(item);
        else if(ratioValue!==null&&ratioValue<4.5)unresolvedGenerated.push({...item,reason:"generated essential text below 4.5:1"});
      }
    }
    const svgTextSizes=[...(modal||document).querySelectorAll("svg text")].filter(el=>el.getClientRects().length&&getComputedStyle(el).visibility!=="hidden").map(el=>{
      const r=el.getBoundingClientRect(),m=el.getScreenCTM(),declared=parseFloat(getComputedStyle(el).fontSize)||0;
      const scale=m?Math.hypot(m.a,m.b):1;
      return{text:el.textContent.trim().slice(0,50),declaredPx:declared,screenPx:+(declared*scale).toFixed(2),rect:{x:+r.x.toFixed(1),y:+r.y.toFixed(1),w:+r.width.toFixed(1),h:+r.height.toFixed(1)}};
    });
    const svgTextOverlaps=[];
    for(let i=0;i<svgTextSizes.length;i++)for(let j=i+1;j<svgTextSizes.length;j++){
      const a=svgTextSizes[i].rect,b=svgTextSizes[j].rect;
      if(a.x<b.x+b.w&&a.x+a.w>b.x&&a.y<b.y+b.h&&a.y+a.h>b.y)svgTextOverlaps.push([svgTextSizes[i].text,svgTextSizes[j].text]);
    }
    const canvases=[...(modal||document).querySelectorAll("canvas")].filter(c=>c.getBoundingClientRect().width>0).map((c,index)=>{c.dataset.nightAuditCanvas=surfaceName+"-"+index;return{id:c.id,index,width:c.width,height:c.height,rect:(()=>{const r=c.getBoundingClientRect();return{x:r.x,y:r.y,w:r.width,h:r.height};})()};});
    const activeRects=modal?{type:"owned-surface",id:modal.id||modal.className,activeTextNodes:elems.length,occludedTextNodes:paintCandidates.length-elems.length}:{type:"page",activeTextNodes:elems.length,occludedTextNodes:0};
    for(const item of scrollables.reverse()){if(item.el.isConnected){item.el.scrollTop=item.top;item.el.scrollLeft=item.left;}}
    window.scrollTo(originalScroll.x,originalScroll.y);
    const offscreenInputs=values.filter(v=>v.offscreen),offscreenGenerated=generatedText.filter(v=>v.offscreen),offscreenSvg=svgTextSizes.filter(v=>v.rect.y+v.rect.h<=0||v.rect.y>=innerHeight||v.rect.x+v.rect.w<=0||v.rect.x>=innerWidth);
    return {edition:document.documentElement.dataset.edition||"signal",theme:document.documentElement.dataset.theme,activeRects,nonvisualAccessibleTextCount:nonvisualAccessibleText.length,nonvisualAccessibleText:nonvisualAccessibleText.slice(0,40),collapsedDisclosureText,textNodes:rows.length,offscreenTextNodes:offscreenUnmeasured.length,offscreenUnmeasured:offscreenUnmeasured.slice(0,60),scrollRegionCount:scrollRegions.size,unresolvedPaintPairs:unresolved.length,unresolvedPaintSamples:unresolved.slice(0,40),unresolvedSvgTargets:svgPaintTargets,inputValues:values,offscreenInputCount:offscreenInputs.length,generatedText,offscreenGeneratedCount:offscreenGenerated.length,generatedPaints,unresolvedGenerated,svgTextSizes,offscreenSvgCount:offscreenSvg.length,svgTextOverlaps,
      canvasCount:canvases.length,canvases,offscreenCanvasCount:canvases.filter(c=>c.rect.y+c.rect.h<=0||c.rect.y>=innerHeight||c.rect.x+c.rect.w<=0||c.rect.x>=innerWidth).length,
      failures:rows.filter(r=>r.ratio<4.5),inputFailures:values.filter(v=>!v.unresolved&&((v.ratio!==null&&v.ratio<4.5)||(v.placeholderRatio!==null&&v.placeholderRatio<4.5))),rows};
  }, { overSource: alphaOver.toString(), flattenSource: flattenText.toString(), parseSource: parseCssColor.toString(), surfaceName: name });
  const canvasScreenshots=[];
  if(data.canvases.length){
    const saved=await page.evaluate(()=>({x:scrollX,y:scrollY,scrollers:[...document.querySelectorAll("[data-night-scroll-audit]")].map(el=>({index:el.dataset.nightScrollAudit,top:el.scrollTop,left:el.scrollLeft}))}));
    for(const canvas of data.canvases){
      const locator=page.locator(`[data-night-audit-canvas="${name}-${canvas.index}"]`);
      if(!(await locator.count()))continue;
      await locator.scrollIntoViewIfNeeded();
      const dir=path.join(outRoot,`${page.viewportSize().width}x${page.viewportSize().height}`);
      fs.mkdirSync(dir,{recursive:true});
      const file=path.join(dir,`${name}-canvas-${canvas.index}.png`);
      await locator.screenshot({path:file});
      canvasScreenshots.push(path.relative(REPO,file).replace(/\\/g,"/"));
    }
    await page.evaluate(saved=>{
      for(const item of saved.scrollers){const el=document.querySelector(`[data-night-scroll-audit="${item.index}"]`);if(el){el.scrollTop=item.top;el.scrollLeft=item.left;}}
      window.scrollTo(saved.x,saved.y);
    },saved);
  }
  const svgContextShots=[];
  for(const target of data.unresolvedSvgTargets){
    const sample=target.samples[0];
    const locator=sample&&page.locator(`[data-night-text-audit="${sample.auditKey}"]`);
    if(!locator)continue;
    if(!(await locator.count()))continue;
    await locator.scrollIntoViewIfNeeded();
    await page.evaluate(()=>new Promise(resolve=>requestAnimationFrame(()=>requestAnimationFrame(resolve))));
    const geometry=await page.evaluate(key=>{const el=document.querySelector(`[data-night-text-audit="${key}"]`);if(!el)return null;const r=el.getBoundingClientRect(),svg=el.closest("svg"),sr=svg&&svg.getBoundingClientRect(),x=Math.min(innerWidth-1,Math.max(0,r.left+r.width/2)),y=Math.min(innerHeight-1,Math.max(0,r.top+r.height/2)),hit=document.elementFromPoint(x,y);return{scrollX,scrollY,rect:{x:r.x,y:r.y,w:r.width,h:r.height},svgRect:sr?{x:sr.x,y:sr.y,w:sr.width,h:sr.height}:null,hitTag:hit?.tagName?.toLowerCase()||null,hitClass:String(hit?.className||"").slice(0,64),hitContainsTarget:!!(hit&&(hit===el||hit.contains(el)||el.contains(hit))) };},sample.auditKey);
    const dir=path.join(outRoot,`${page.viewportSize().width}x${page.viewportSize().height}`,"unresolved-paint-context");fs.mkdirSync(dir,{recursive:true});
    const file=path.join(dir,`${target.key.replace(/[^a-z0-9_-]/gi,"_")}.png`);
    await page.screenshot({path:file,fullPage:false});
    svgContextShots.push({...target,representative:sample,measurementContext:geometry,screenshot:path.relative(REPO,file).replace(/\\/g,"/")});
  }
  const contrastContextShots=[];
  if(data.failures.length){
    const start=await page.evaluate(()=>({x:scrollX,y:scrollY,scrollers:[...document.querySelectorAll("[data-night-scroll-audit]")].map(el=>({key:el.dataset.nightScrollAudit,top:el.scrollTop,left:el.scrollLeft}))}));
    const dir=path.join(outRoot,`${page.viewportSize().width}x${page.viewportSize().height}`,"contrast-context");fs.mkdirSync(dir,{recursive:true});
    for(let i=0;i<data.failures.length;i++){
      const row=data.failures[i],locator=page.locator(`[data-night-text-audit="${row.auditKey}"]`);
      if(!(await locator.count()))continue;
      await locator.scrollIntoViewIfNeeded();
      await page.evaluate(()=>new Promise(resolve=>requestAnimationFrame(()=>requestAnimationFrame(resolve))));
      const geometry=await page.evaluate(key=>{const el=document.querySelector(`[data-night-text-audit="${key}"]`);if(!el)return null;const r=el.getBoundingClientRect(),x=Math.min(innerWidth-1,Math.max(0,r.left+r.width/2)),y=Math.min(innerHeight-1,Math.max(0,r.top+r.height/2)),hit=document.elementFromPoint(x,y);return{scrollX,scrollY,rect:{x:r.x,y:r.y,w:r.width,h:r.height},hitTag:hit?.tagName?.toLowerCase()||null,hitClass:String(hit?.className||"").slice(0,64),hitContainsTarget:!!(hit&&(hit===el||hit.contains(el)||el.contains(hit))) };},row.auditKey);
      const file=path.join(dir,`${String(i+1).padStart(2,"0")}-${row.cls.replace(/[^a-z0-9_-]/gi,"_")||row.tag}.png`);
      await page.screenshot({path:file,fullPage:false});
      contrastContextShots.push({text:row.text,tag:row.tag,cls:row.cls,ratio:row.ratio,compositedBackground:row.compositedBackground,reportedRect:row.rect,measurementContext:geometry,screenshot:path.relative(REPO,file).replace(/\\/g,"/")});
      await page.evaluate(saved=>{for(const item of saved.scrollers){const el=document.querySelector(`[data-night-scroll-audit="${item.key}"]`);if(el){el.scrollTop=item.top;el.scrollLeft=item.left;}}window.scrollTo(saved.x,saved.y);},start);
    }
  }
  const canvasTextDelta=await page.evaluate((start)=>{
    const calls=window.__nightCanvasTextAudit||[];
    return {calls:calls.slice(start),total:calls.length,dropped:window.__nightCanvasTextAuditDropped||0};
  },canvasTextStart);
  page.__nightCanvasCursor = canvasTextDelta.total;
  const canvasStateCalls=canvasCallsForState(canvasTextDelta.calls,0,name);
  const canvasTextSummary=canvasStateCalls.contracts;
  report.states[name] = { ...data, canvasScreenshots, svgContextShots, contrastContextShots,
    canvasTextAudit:{stateLabel:canvasStateCalls.label,observedCalls:canvasStateCalls.observedCalls,totalObservedCalls:canvasTextDelta.total,dropped:canvasTextDelta.dropped,
      uniquePaintContracts:canvasTextSummary.length,contracts:canvasTextSummary},
    screenshot: await screenshot(page, page.viewportSize(), name) };
  if (data.textNodes === 0) fail(`${name}: no visible DOM/SVG text nodes on the selected surface`);
  if (data.edition !== "night") fail(`${name}: root data-edition is ${data.edition}, expected night`);
  if (data.failures.length) fail(`${name}: ${data.failures.length} visible text pairs below 4.5:1`);
  if (data.offscreenTextNodes) fail(`${name}: ${data.offscreenTextNodes} rendered text nodes could not be brought into viewport for audit`);
  if (data.unresolvedPaintPairs) fail(`${name}: ${data.unresolvedPaintPairs} text paint pairs remain unresolved (SVG, opacity groups, or background images)`);
  if (data.canvasCount) fail(`${name}: ${data.canvasCount} visible canvases need screenshot/pixel paint audit`);
  if (data.inputFailures.length) fail(`${name}: ${data.inputFailures.length} input-value/placeholder pairs below 4.5:1`);
  if(data.offscreenInputCount||data.offscreenGeneratedCount||data.offscreenSvgCount)fail(`${name}: offscreen paint remains unmeasured (inputs ${data.offscreenInputCount}, pseudo ${data.offscreenGeneratedCount}, SVG ${data.offscreenSvgCount}; scroll regions visited ${data.scrollRegionCount})`);
  if (data.inputValues.some(v=>v.unresolved)) fail(`${name}: ${data.inputValues.filter(v=>v.unresolved).length} input-value/placeholder pairs have unresolved compositing`);
  const weakGenerated=data.generatedPaints.filter(x=>x.ratio<3);
  if (weakGenerated.length) fail(`${name}: ${weakGenerated.length} non-text generated marks are below 3:1`);
  if (data.unresolvedGenerated.length) fail(`${name}: ${data.unresolvedGenerated.length} generated text/mark paints remain unresolved`);
  if (data.svgTextSizes.some(x=>x.screenPx<11)) fail(`${name}: SVG text has screen-space font below 11px`);
  if (data.svgTextOverlaps.length) fail(`${name}: ${data.svgTextOverlaps.length} SVG text boxes overlap`);
  return data;
}
async function openSettings(page) {
  const b=page.locator("#btn-open-settings");
  if(!(await visible(b))) throw new Error("visible Settings button is missing");
  await b.click();
  await page.waitForFunction(()=>{const d=document.getElementById("settings-dialog"),r=d&&d.getBoundingClientRect();return !!(d&&d.open&&r&&r.width>0&&r.height>0);},null,{timeout:10000});
}
async function switchToNight(page) {
  await openSettings(page);
  const toggle=page.locator("#dr-night-edition");
  if(!(await visible(toggle))) throw new Error("visible Night edition control is missing from Display & Risk");
  if(!(await toggle.isChecked())) await toggle.check();
  const save=page.locator("#dr-save");
  if(!(await visible(save))) throw new Error("visible Display & Risk Save button is missing");
  const reload=page.waitForFunction(()=>document.documentElement.dataset.edition==="night" && [...document.querySelectorAll("#cards-map-slot .card")].some(e=>e.getBoundingClientRect().width>0),null,{timeout:180000});
  await save.click();
  await reload;
  await settle(page);
  await openSettings(page);
  if(!(await page.locator("#dr-night-edition").isChecked())) throw new Error("Night toggle did not remain selected after full reload");
  return await screenshot(page,page.viewportSize(),"settings-night");
}
async function clickView(page, view) {
  await page.evaluate((surface) => { window.__nightAuditSurface = `route-${surface}`; }, view);
  const routeName=view==="flow"?"flow":view;
  const viewAttr=view==="flow"?"bubbles":view;
  const selectors=[`#satmaps-primary-nav .satmaps-primary-tabs button[data-view="${viewAttr}"]`, `.viewmodes button[data-view="${viewAttr}"]`, `#satmaps-primary-nav [data-screen="${routeName}"]`, `#nav-more-menu [data-screen="${routeName}"]`];
  for(const sel of selectors){ const l=page.locator(sel+":visible"); if(await l.count()){ await l.first().click(); await page.waitForTimeout(1800); await page.waitForFunction(()=>!document.querySelector("[data-satmaps-morph]"),null,{timeout:15000}); await page.waitForTimeout(1600); await page.evaluate(()=>new Promise(resolve=>requestAnimationFrame(()=>requestAnimationFrame(resolve)))); return sel; } }
  const more=page.locator("#nav-more");
  if(await visible(more)) {
    await more.click();
    const selector=`#nav-more-menu button[data-screen="${routeName}"]`, menu=page.locator(selector);
    if(await visible(menu)){await menu.first().click();await page.waitForTimeout(1800);await page.waitForFunction(()=>!document.querySelector("[data-satmaps-morph]"),null,{timeout:15000});await page.waitForTimeout(1600);await page.evaluate(()=>new Promise(resolve=>requestAnimationFrame(()=>requestAnimationFrame(resolve))));return selector;}
  }
  throw new Error(`no visible user control navigates to ${view}`);
}

(async()=>{
  try {
    fs.mkdirSync(outRoot,{recursive:true});
    browser=await pw.chromium.launch({headless:true});
    for(const vp of viewports){
      const context=await browser.newContext({viewport:{width:vp[0],height:vp[1]},deviceScaleFactor:1}); contexts.push(context);
      const page=await context.newPage();
      await page.addInitScript(canvasTextAuditBootstrap);
      page.on("console",m=>{if(m.type()==="error")report.consoleErrors.push(`${vp.join("x")}: ${m.text()}`);});
      page.on("pageerror",e=>report.pageErrors.push(`${vp.join("x")}: ${e.message}`));
      page.on("request",r=>{if(!/^(file:|data:|blob:)/.test(r.url()))report.remoteRequests.push(r.url());});
      await page.goto(url,{waitUntil:"load",timeout:180000}); await settle(page);
      const facts=await page.evaluate(()=>({requested:{width:innerWidth,height:innerHeight},root:{width:document.documentElement.clientWidth,height:document.documentElement.clientHeight},cards:document.querySelectorAll("#cards-map-slot .card").length}));
      report.states[`pre-night-${vp[0]}x${vp[1]}`]={...facts,screenshot:await screenshot(page,vp,"today-signal")};
      await switchToNight(page);
      await page.keyboard.press("Escape");
      await census(page,`today-night-${vp[0]}x${vp[1]}`);
      await openSettings(page); await census(page,`settings-night-${vp[0]}x${vp[1]}`); await page.keyboard.press("Escape");
      const flag=page.locator("#cards-map-slot .cardhead .row1").first();
      if(!(await visible(flag))) throw new Error(`visible card header unavailable for Theme drawer control at ${vp[0]}px`);
      await page.evaluate(()=>{window.__nightAuditSurface="theme-drawer-open";});
      await flag.scrollIntoViewIfNeeded(); await flag.click();
      await page.waitForFunction(()=>{const d=document.getElementById("theme-drawer"),r=d&&d.getBoundingClientRect();return !!(d&&!d.hidden&&d.classList.contains("open")&&r&&r.width>0);},null,{timeout:15000});
      await page.waitForFunction(()=>!document.querySelector("[data-satmaps-morph]"),null,{timeout:15000});
      await settleDrawer(page,"theme-drawer");
      report.states[`theme-drawer-details-${vp[0]}x${vp[1]}`]=await expandDetails(page,"#theme-drawer");
      await census(page,`theme-drawer-night-${vp[0]}x${vp[1]}`); await page.keyboard.press("Escape");
      for(const view of ["breadth","flow","rrg","matrix","map","radar","track","health"]){
          const control=await clickView(page,view);
          const shot=await screenshot(page,vp,view+"-night");
          const host=await page.evaluate((v)=>{const map={flow:"bubblewrap",track:"trackwrap",map:"map",radar:"radarwrap",health:"datahealthwrap"};const id=map[v]||v+"wrap";const e=document.getElementById(id),r=e&&e.getBoundingClientRect();return {id,visible:!!(e&&r&&r.width>0&&r.height>0),canvasCount:e?e.querySelectorAll("canvas").length:0,route:window.SATMAPS_EXPLORE&&window.SATMAPS_EXPLORE.currentScreen(),expectedRoute:({map:"market",radar:"setups",track:"record"})[v]||v,todayHidden:getComputedStyle(document.getElementById("today")).display==="none",breadthBlocks:v==="breadth"&&e?e.querySelectorAll(".bc-blocks .bc-block").length:null};},view);
          const routeKey=view+"-night-"+vp[0]+"x"+vp[1];
          report.states[routeKey]={control,host,screenshot:shot};
          if(!host.visible) fail(`${view}-night: routed host ${host.id} not visible`);
          if(host.route!==host.expectedRoute) fail(`${view}-night: primary control left route at ${host.route}, expected ${host.expectedRoute}`);
          if(view==="breadth"&&(!host.todayHidden||!(host.breadthBlocks>0))) fail("Breadth primary control did not replace Today with rendered Breadth blocks");
          await census(page,routeKey+"-contrast");
      }
      await clickView(page,"today").catch(async()=>{const b=page.locator("#nav-today");if(await visible(b))await b.click();else throw new Error("visible Today control unavailable");});
      await settle(page);
      const chip=page.locator("#cards-map-slot .chip").first();
      if(!(await visible(chip))) throw new Error("visible chip unavailable for stock drawer");
      await page.evaluate(()=>{window.__nightAuditSurface="stock-drawer-open";}); await chip.click();
      await page.waitForFunction(()=>{const d=document.getElementById("drawer"),r=d&&d.getBoundingClientRect();return !!(d&&d.classList.contains("open")&&r&&r.width>0);},null,{timeout:15000});
      await page.waitForFunction(()=>!document.querySelector("[data-satmaps-morph]"),null,{timeout:15000});
      await settleDrawer(page,"drawer");
      report.states[`stock-drawer-details-${vp[0]}x${vp[1]}`]=await expandDetails(page,"#drawer");
      await census(page,"stock-drawer-night-"+vp[0]+"x"+vp[1]);
      await context.close();
    }
  } catch(e) { fail(e && e.stack || String(e)); }
  finally {
    for(const c of contexts){try{await c.close();}catch(_){}}
    if(browser){try{await browser.close();}catch(_){}}
    report.finishedAt=new Date().toISOString();
    report.passed=report.failures.length===0&&report.consoleErrors.length===0&&report.pageErrors.length===0&&report.remoteRequests.length===0;
    const p=path.join(outRoot,"report.json"); fs.writeFileSync(p,JSON.stringify(report,null,2));
    console.log(JSON.stringify({artifactSha256:captureSha,sourceArtifactSha256:sha,cssSynced:syncCss,wave,states:Object.keys(report.states),failures:report.failures,consoleErrors:report.consoleErrors.length,pageErrors:report.pageErrors.length,remoteRequests:report.remoteRequests.length,report:path.relative(REPO,p).replace(/\\/g,"/")},null,2));
    process.exitCode=report.passed?0:1;
  }
})();
