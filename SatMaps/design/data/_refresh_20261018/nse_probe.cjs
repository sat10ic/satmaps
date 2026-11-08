const fs=require('fs');
const UA='Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/129.0 Safari/537.36';
let jar={};
function ck(){return Object.entries(jar).map(([k,v])=>k+'='+v).join('; ');}
function take(r){for(const c of (r.headers.getSetCookie?.()??[])){const [kv]=c.split(';');const i=kv.indexOf('=');jar[kv.slice(0,i)]=kv.slice(i+1);}}
async function get(u,acc,ref){const r=await fetch(u,{headers:{'user-agent':UA,accept:acc,'accept-language':'en-US,en;q=0.9',referer:ref,cookie:ck()}});take(r);return r;}
const sleep=ms=>new Promise(r=>setTimeout(r,ms));
(async()=>{
 let r=await get('https://www.nseindia.com/','text/html','https://www.nseindia.com/');console.log('home',r.status);await sleep(800);
 r=await get('https://www.nseindia.com/ipo-tracker?type=ipo_year','text/html','https://www.nseindia.com/');console.log('page',r.status);
 const html=await r.text(); fs.writeFileSync('ipo_tracker_page.html',html); await sleep(800);
 for(const p of process.argv.slice(2)){try{r=await get('https://www.nseindia.com'+p,'application/json, text/plain, */*','https://www.nseindia.com/ipo-tracker?type=ipo_year');const t=await r.text();console.log(r.status,p,t.length,t.slice(0,250).replace(/\s+/g,' '));fs.writeFileSync(p.replace(/[^a-z0-9]+/gi,'_').slice(0,80)+'.raw',t);}catch(e){console.log('ERR',p,e.message)}await sleep(900);}
})();
