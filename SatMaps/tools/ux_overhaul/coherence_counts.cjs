// Independent second route: bucket each row once, then reconcile complete symbol sets with Python.
const fs=require('node:fs'),path=require('node:path'),assert=require('node:assert/strict');
const root=path.resolve(__dirname,'../..'), read=n=>JSON.parse(fs.readFileSync(path.join(root,'web/public/data',n+'.json'),'utf8'));
const s=read('setups'),t=read('today_slice'),expected=JSON.parse(fs.readFileSync(path.join(root,'design/ux_overhaul/briefs/_coherence_counts.json'),'utf8'));
const make=()=>Object.fromEntries(['tight','coiled','tightest_zone','ladder_strong','ladder_tight'].map(k=>[k,[]]));
const before=make(),after=make();
for(const r of s.flowCohort){
  const old=['ULTRA','TIGHT','NEAR','LOOSE'].indexOf(r.tightState);
  if(old>=0&&old<=1)before.tight.push(r.s);
  if(old>=0&&old<=2)before.coiled.push(r.s);
  if(r.primeCoil===true)before.tightest_zone.push(r.s);
  if(Number.isFinite(r.rmvTrue)){
    if(r.rmvTrue<=15){after.tight.push(r.s);if(r.rsPct>=85)after.tightest_zone.push(r.s);}
    if(r.rmvTrue<=25)after.coiled.push(r.s);
  }
}
for(const r of t.rows){
  if(!Number.isFinite(r.rmv)||!Number.isFinite(r.rs63Pctile)||!(r.adtvCr>=3))continue;
  if(r.rs63Pctile>=80){before.ladder_strong.push(r.s);if(r.rmv<=25)before.ladder_tight.push(r.s);}
  if(r.rs63Pctile>=75){after.ladder_strong.push(r.s);if(r.rmv<=15)after.ladder_tight.push(r.s);}
}
for(const [side,data] of Object.entries({before,after}))for(const [k,names]of Object.entries(data)){assert.deepEqual(names.sort(),expected[side][k].names,side+'/'+k);assert.equal(names.length,expected[side][k].count);}
console.log('PASS: independent JS buckets equal Python counts and complete name sets for all five measures, before and after.');
