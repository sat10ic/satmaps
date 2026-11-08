const {chromium}=require('C:/Users/satta/AppData/Roaming/npm/node_modules/playwright');
const {coherenceChecks}=require('./coherence_checks.cjs');
const assert=require('node:assert/strict');
(async()=>{
  const b=await chromium.connectOverCDP(process.env.UX_CDP || 'http://127.0.0.1:9226');
  const c=await b.newContext(),p=await c.newPage();
  try {
    await p.setContent('<p>36 of 100 rose</p><h2 data-rank-header>Best names</h2><p>unusual buying</p><span>◆</span><div data-share="1" data-n="1">1 of 1</div><div data-rank="1" data-weak="true">Weak strength</div>');
    const bad=await p.evaluate(coherenceChecks,'command');
    for(const key of ['windowless','rankBasis','explainers','glyphMeanings','minN','weakReasons']) assert.ok(bad[key].count>0,key+' must detect the broken fixture');
    await p.setContent('<p>36 of 100 rose today</p><h2 data-rank-header>Ranked by signs today</h2><p class="coherence-explainer">unusual buying = stock-specific signs today</p><span class="coil-edge">◆</span><div data-share="1" data-n="1" data-unranked="true">n too small</div><div data-rank="1" data-weak="true" data-weak-reason="Ranked by signs; strength weak">Ranked by signs; strength weak</div>');
    const good=await p.evaluate(coherenceChecks,'command');
    for(const key of Object.keys(good)) assert.equal(good[key].count,0,key);
    console.log('PASS: all six coherence checks reject broken fixtures and accept corrected fixtures.');
  } finally {await c.close();}
  process.exit(0);
})().catch(e=>{console.error(e);process.exit(1)});
