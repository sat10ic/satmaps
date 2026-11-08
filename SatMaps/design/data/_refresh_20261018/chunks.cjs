const fs=require('fs');const h=fs.readFileSync('ipo_tracker_page.html','utf8');
const srcs=[...new Set([...h.matchAll(/\/_next\/static\/chunks\/[a-z0-9\-]+\.js/g)].map(m=>m[0]))];
(async()=>{let out=new Set();for(const s of srcs){try{const r=await fetch('https://www.nseindia.com'+s,{headers:{'user-agent':'Mozilla/5.0'}});const t=await r.text();for(const m of t.matchAll(/["'`]([^"'`]{0,80}(?:ipo|IPO|Ipo|listing)[^"'`]{0,80})["'`]/g)){if(/api|function|type=|Name/.test(m[1]))out.add(s.slice(-12)+' '+m[1]);}}catch(e){console.log('ERR',s)}}
console.log(srcs.length);console.log([...out].slice(0,80).join('\n'));})();
