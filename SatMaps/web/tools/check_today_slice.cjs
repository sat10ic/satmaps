// Count check: today_slice.json must match the legacy counts recorded at export and the expected Today numbers.
const fs = require('fs'), path = require('path');
const P = path.join(__dirname, '..', 'public', 'data', 'today_slice.json');
const s = JSON.parse(fs.readFileSync(P, 'utf8'));
const EXPECT = { themes: 185, stocks: 2593, moves: 943, plans: 3, healthDays: 60 };
const got = { themes: s.groups.theme.length, stocks: s.rows.length, moves: s.moves.length, plans: s.plans.length, healthDays: s.mbiDays.length };
let ok = true; const lines = [];
for (const k of Object.keys(EXPECT)) { const pass = got[k] === s.legacyCounts[k] && (s.session !== '2026-10-07' || got[k] === EXPECT[k]); /* fixed numbers only pin the 7 Oct reference day */ ok = ok && pass;
  lines.push(`${pass ? 'PASS' : 'FAIL'} ${k}: slice=${got[k]} legacy=${s.legacyCounts[k]} expected=${EXPECT[k]}`); }
const memberSum = s.groups.theme.reduce((a, g) => a + g.members.length, 0);
const mPass = memberSum <= s.rows.length; ok = ok && mPass;
lines.push(`${mPass ? 'PASS' : 'FAIL'} theme members mapped: ${memberSum} of ${s.rows.length} stocks`);
const cDir = path.join(path.dirname(P), 'candles'); const nC = fs.existsSync(cDir) ? fs.readdirSync(cDir).filter((n) => !n.startsWith('_')).length : 0;
const cPass = nC === s.rows.length; ok = ok && cPass; lines.push(`${cPass ? 'PASS' : 'FAIL'} candle files: ${nC}`);
// Edge build (build_edge.py): every theme; every stock either evaluated or listed in edge.missing with a reason; one series file per evaluated stock.
const EP = path.join(path.dirname(P), 'edge.json');
const EJ = fs.existsSync(EP) ? JSON.parse(fs.readFileSync(EP, 'utf8')) : null;
if (EJ && EJ.session !== s.session) lines.push(`SKIP edge checks: edge.json is for ${EJ.session}, slice for ${s.session} (refresh_all.py rebuilds edge next)`);
else if (EJ) { const e = EJ; const keys = Object.keys(e.stocks), nS = keys.length, nT = Object.keys(e.themes).length; const rs = new Set(s.rows.map((r) => r.s));
  const nI = Object.keys(e.industries || {}).length, iP = nI === s.groups.industry.length;
       const tP = nT === s.groups.theme.length, mS = Object.keys(e.missing || {}), sP = nS + mS.length === s.rows.length && keys.every((k) => rs.has(k)) && mS.every((k) => rs.has(k) && !e.stocks[k]);
  const sD = path.join(path.dirname(P), 'edge_series'), nE = fs.existsSync(sD) ? fs.readdirSync(sD).filter((n) => !n.startsWith('_')).length : 0, eP = nE === nS;
  ok = ok && tP && iP && sP && eP; lines.push(`${iP ? 'PASS' : 'FAIL'} edge industries: ${nI} of ${s.groups.industry.length}`); lines.push(`${tP ? 'PASS' : 'FAIL'} edge themes: ${nT} of ${s.groups.theme.length}`, `${sP ? 'PASS' : 'FAIL'} edge stocks: ${nS} evaluated + ${mS.length} missing (reason recorded) = ${s.rows.length}`, `${eP ? 'PASS' : 'FAIL'} edge series files: ${nE}`); }
console.log(lines.join('\n')); console.log(ok ? 'COUNT CHECK OK' : 'COUNT CHECK FAILED');
if (!ok) process.exitCode = 1;
